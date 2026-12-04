"""OFFLINE authoring tool: name -> template (a part plan), for any noun phrase (Jaden's).

  python recog/author.py OUTDIR NAME [NAME ...] [--templates DIR] [--rounds 2] [--work DIR] [--jobs 6]

This is the ONLY place in the project where an LLM runs, and it never runs when the lab or
recog/render.py makes a sculpture. It writes DIR/<slug>.json (default DIR:
assets/templates/), static data that is checked in; OUTDIR gets preview PNGs of the result.

Pipeline: a planner (`claude -p`, model RECOG_MODEL, default sonnet) turns the name into a
part plan (what each part is, its size in mm, which face of which parent it is glued to,
its shape and colour); recog/assemble.js assembles it from catalog candies. Then up to
--rounds vision critique rounds: the model names the best render blind (no label); a critic
that knows the name inventories the render and, if the blind answer misses, revises the
plan, which is reassembled. The first plan whose blind answer the critic accepts is kept,
else the last. --work DIR keeps the first draft (DIR/<slug>.plan0.json), the final plan
(.plan.json), the critique log (.critique.json) and part lists (.parts.json). A cached
.plan.json is reused as final (no critique); a cached .plan0.json is critiqued.
Exits 75 ("QUOTA") without writing anything when Claude refuses for usage limits.
"""
import argparse
import base64
import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.environ.get("RECOG_MODEL", "sonnet")  # planner, blind guesser and critic
LIMIT = re.compile(r"hit your .{0,40}limit|usage limit|rate limit|limit reached|out of usage credits", re.I)


class Quota(BaseException):
    """The Claude CLI refused for usage limits. Not an Exception on purpose: no retry or
    fallback may swallow it. On 2026-12-03 limit messages were taken for blind guesses and
    stub plans were rendered and scored (the 0% lines once in VALIDATION.log)."""

PLANNER = r"""You design candy sculptures: real store-bought candies hot-glued together so the result
clearly looks like a named object. A blind viewer will see only two rendered 3/4 views (no
label) and must say what the object is. Make it unmistakable: build the object's defining
silhouette, the parts anyone would draw in a quick sketch, with realistic proportions, and
the part colours people associate with it.

Output ONLY a JSON object, no prose:
{"name": "...", "parts": [ {"what": "...", "parent": -1, "dims": [x, y, z], "shape": "...", "color": "#rrggbb"},
                           {"what": "...", "parent": 0, "face": "+z", "at": [u, v], "dims": [x, y, z], "shape": "...", "color": "#rrggbb"}, ... ]}

Geometry (millimetres, axis-aligned boxes): x = front/back (front is +x), y = left/right,
z = up. parts[0] is the main body, parent -1, at the origin. Every other part is glued
flush onto one face of an EARLIER part: parent = its index, face = "+x" "-x" "+y" "-y" "+z"
or "-z" (which side of the parent it sits on; "-z" = hanging below). at = [u, v], each in
-1..1, is where the part's centre sits on that face along the two other axes, in x,y,z
order (face +-x: u along y, v along z; face +-y: u along x, v along z; face +-z: u along x,
v along y); -1 and 1 are the face's edges, 0 its centre. dims = the part's size along
x, y, z. Parts must not overlap each other (other than touching their parent), so space out
siblings on the same face with at.

Candies are 20 to 240 mm long (most 40-150). Besides chunky bars, boxes and pouches there
are thin pieces in many colours, and thin things should use them:
- rods 5-17 mm thick, 60-240 mm long (licorice laces, Pocky, candy sticks, straws, pretzel
  rods): masts, poles, posts, thin legs, antennae, stems, rails, handles, cables;
- flat sheets 2-6 mm thick (fruit leather 125x125 and 190x75, Airheads 114x29, sour belts
  200x25, chocolate and graham sheets up to 230x95): sails, wings, walls, roofs, panels,
  fins, petals, leaves, screens, blades;
- discs 30-48 mm across, 3-10 mm thick (licorice wheels, cookies, coins): wheels, eyes, dials;
- balls 25-60 mm, gumdrops 22 mm, cones 24-120 mm.
Give thin parts their real thinness in dims (a wing or sail 2-5 mm thick, a mast 8-12 mm
across) so they become sheets and rods, not blocks. Make the main body 80-200 mm and every
part at least 20 mm in its longest dimension. shape is one of: box, rounded, cylinder,
disc, ball, cone, sheet (flat and thin), stick (long and thin), lollipop (a ball on a
stick), any.
Use 4 to 14 parts. Give symmetric parts (legs, wheels, wings) identical dims, shape and
color so they get the same candy. Prefer a few large, clear parts over many tiny ones.

Example, "dog": {"name":"dog","parts":[
{"what":"body","parent":-1,"dims":[130,55,50],"shape":"rounded","color":"#a0683a"},
{"what":"neck","parent":0,"face":"+x","at":[0,0.6],"dims":[30,30,45],"shape":"rounded","color":"#a0683a"},
{"what":"head","parent":1,"face":"+z","at":[0.3,0],"dims":[60,40,40],"shape":"rounded","color":"#a0683a"},
{"what":"snout","parent":2,"face":"+x","at":[0,-0.4],"dims":[30,25,22],"shape":"rounded","color":"#3a2418"},
{"what":"left ear","parent":2,"face":"+y","at":[-0.3,0.5],"dims":[20,4,35],"shape":"sheet","color":"#5a3a20"},
{"what":"right ear","parent":2,"face":"-y","at":[-0.3,0.5],"dims":[20,4,35],"shape":"sheet","color":"#5a3a20"},
{"what":"front left leg","parent":0,"face":"-z","at":[0.75,0.7],"dims":[18,18,70],"shape":"cylinder","color":"#a0683a"},
{"what":"front right leg","parent":0,"face":"-z","at":[0.75,-0.7],"dims":[18,18,70],"shape":"cylinder","color":"#a0683a"},
{"what":"back left leg","parent":0,"face":"-z","at":[-0.75,0.7],"dims":[18,18,70],"shape":"cylinder","color":"#a0683a"},
{"what":"back right leg","parent":0,"face":"-z","at":[-0.75,-0.7],"dims":[18,18,70],"shape":"cylinder","color":"#a0683a"},
{"what":"tail","parent":0,"face":"-x","at":[0,0.8],"dims":[45,12,12],"shape":"stick","color":"#a0683a"}]}

Now design: """

GUESS = """Read view.png. It shows a small sculpture made of candy pieces, two views of the same
sculpture side by side. As a person glancing at it would, say in a few words what object it
depicts, as specifically as you can, or 'nothing recognizable'. Reply with only that answer."""

CRITIC = """You improve candy-sculpture plans. A plan (format below) was built from real candies and
rendered; view.png shows the result: left half from the front 3/4 above, right half from the
front 3/4 near eye level (front is +x). The sculpture is meant to be: {name}
A blind viewer who saw only view.png said it depicts: {guess}

Look at view.png and inventory what is really there: each visible part, its colour, where it
sits, and COUNT the repeated parts (wheels, legs, wings, handles, eyes...). Then decide
whether the viewer's answer names the intended object: the same thing or a specific kind of
it, said with confidence. Be strict: an answer hedged between alternatives ("X or Y"), a
vaguer category, or a different object that merely shares a part counts as NOT named.
If named, output ONLY {{"seen": "...", "verdict": "named"}}.
{revise}

The plan that was rendered:
{plan}

Plan format and rules (the planner's brief):
{brief}"""

REVISE = """If not named, compare your inventory with what a real {name} has and find what makes it
read as {guess} or fail to read at all: wrong part count (four wheels where the object has
two), parts on the wrong face or pointing the wrong way, wrong proportions, a missing
defining part (spout, handle, fins, petals...), an extra part that suggests something else,
parts hidden or merged together, a defining part too small to notice. Note the geometry: a
part glued on a +-y face sits beside its parent, so a left and a right copy double the count
seen from the front; a part centred on the object's middle plane must hang off a +-x or +-z
face. Then output ONLY {{"seen": "...", "verdict": "not named", "problems": ["..."],
"plan": {{...the full revised plan, same format...}}}}. Keep what already works; change what
misleads. Every part is an axis-aligned box glued flush on one face of an earlier part and
must not overlap its siblings."""


def slug(name):
    return re.sub(r"\s+", "-", name.strip().lower())


def claude_bin():
    return shutil.which("claude") or os.path.expanduser("~/.local/bin/claude")


def claude(args, cwd, timeout):
    """One `claude -p` call; returns stdout, raises Quota on a usage-limit reply."""
    out = subprocess.run([claude_bin(), "-p", "--model", MODEL] + args, cwd=cwd, capture_output=True, text=True,
                         timeout=timeout, stdin=subprocess.DEVNULL)
    if len(out.stdout) < 600 and LIMIT.search(out.stdout + out.stderr[-600:]):
        raise Quota((out.stdout.strip() or out.stderr.strip())[-200:])
    return out.stdout


def parse_plan(text):
    m = re.search(r"\{.*\}", text, re.S)
    plan = json.loads(m.group(0))
    parts = plan["parts"]
    assert parts and parts[0].get("parent", -1) == -1
    for i, p in enumerate(parts):
        p["dims"] = [max(6.0, float(v)) for v in p["dims"]][:3]
        assert len(p["dims"]) == 3
        if i:
            assert 0 <= int(p["parent"]) < i, f"part {i} parent must be earlier"
            p["parent"] = int(p["parent"])
    return plan


def make_plan(name, tries=3):
    last = None
    for _ in range(tries):
        try:
            with tempfile.TemporaryDirectory() as tmp:  # neutral cwd: no repo CLAUDE.md in the planner's context
                text = claude(["--tools", "", "--no-session-persistence", PLANNER + json.dumps(name)], tmp, 300)
            return parse_plan(text)
        except Exception as e:  # malformed JSON or a CLI hiccup: ask again
            last = e
    print(f"planner failed for {name!r}: {last}; using a plain stack", file=sys.stderr)
    return {"name": name, "parts": [{"what": "body", "parent": -1, "dims": [100, 60, 50], "shape": "any"},
                                    {"what": "top", "parent": 0, "face": "+z", "dims": [60, 40, 40], "shape": "any"}]}


def ask_vision(prompt, png, timeout=300):
    """One model call that may Read view.png (a copy of png) in a neutral temp dir."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(png, os.path.join(tmp, "view.png"))
        return claude(["--tools", "Read", "--allowedTools", "Read", "--no-session-persistence", prompt], tmp, timeout).strip()


def critique(name, plan, png, last):
    """Blind self-check, then critic: returns (guess, verdict, problems, revised plan or None)."""
    try:
        guess = (ask_vision(GUESS, png, 180) or "nothing recognizable").splitlines()[0][:200]
    except Exception as e:
        return f"(guess failed: {e})", "error", [], None
    brief = PLANNER.rsplit("Now design:", 1)[0].strip()
    revise = ('If not named, output ONLY {"seen": "...", "verdict": "not named"}.' if last
              else REVISE.format(guess=json.dumps(guess), name=json.dumps(name)))
    prompt = CRITIC.format(name=json.dumps(name), guess=json.dumps(guess), revise=revise, plan=json.dumps(plan), brief=brief)
    for _ in range(2):
        try:
            text = ask_vision(prompt, png)
            m = re.search(r"\{.*\}", text, re.S)
            obj = json.loads(m.group(0))
            verdict = obj.get("verdict", "")
            seen = ["seen: " + str(obj.get("seen", ""))]
            if verdict == "named" or last:
                return guess, verdict, seen, None
            new = parse_plan(json.dumps(obj["plan"]))
            new["name"] = name
            return guess, verdict, seen + list(obj.get("problems", [])), new
        except Exception as e:
            err = e
    return guess, f"error: {err}", [], None


def serve(root):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=root)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("names", nargs="+")
    ap.add_argument("--variants", type=int, default=24)
    ap.add_argument("--keep", type=int, default=3)
    ap.add_argument("--work")
    ap.add_argument("--templates", default=os.path.join(REPO, "assets", "templates"), help="where <slug>.json templates are written")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--budget", type=float, default=30.0)
    ap.add_argument("--rounds", type=int, default=2, help="max plan revisions by the vision critic (0 = off)")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    if a.work:
        os.makedirs(a.work, exist_ok=True)

    def cached(name, ext):
        path = a.work and os.path.join(a.work, slug(name) + ext)
        return json.load(open(path)) if path and os.path.exists(path) else None

    def plan_for(name):
        # A cached final plan is reused as is (no critique); a cached first draft (.plan0.json) is critiqued.
        plan = cached(name, ".plan.json")
        if plan:
            return plan, True
        plan = cached(name, ".plan0.json") or make_plan(name)
        if a.work:
            json.dump(plan, open(os.path.join(a.work, slug(name) + ".plan0.json"), "w"), indent=1)
        return plan, False

    with ThreadPoolExecutor(a.jobs) as ex:
        plans = dict(zip(a.names, ex.map(plan_for, a.names)))

    from playwright.sync_api import sync_playwright
    httpd = serve(REPO)
    scratch = tempfile.mkdtemp(prefix="recog-")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.goto(f"http://127.0.0.1:{httpd.server_port}/browser.html?recog")
            page.wait_for_function("window.candyLab && window.candyLab.inventory.length > 0", timeout=60000)
            page.add_script_tag(path=os.path.join(REPO, "recog", "assemble.js"))

            def build(plan):
                return page.evaluate("""([plan, n, keep, budget]) => {
                    const all = [];
                    for (let s = 0; s < n; s++) all.push(recogAssemble.assemble(plan, s, budget));
                    all.sort((x, y) => x.dropped - y.dropped || x.err - y.err);
                    const out = [], seen = new Set();
                    for (const r of all) {
                      const sig = r.parts.map(p => p.item.id).join(",");
                      if (seen.has(sig) || !r.parts.length) continue;
                      seen.add(sig); out.push(r);
                      if (out.length === keep) break;
                    }
                    return out.map(r => ({image: recogAssemble.montage(r.parts), dropped: r.dropped, err: r.err, cost: r.cost, scale: r.scale,
                      parts: r.parts.map(p => ({what: p.what, item: p.item.id, name: p.item.name, d: p.d, p: p.p}))}));
                }""", [plan, a.variants, a.keep, a.budget])

            # Critique rounds: render each name's current plan, let Sonnet guess it blind and a critic
            # (who knows the name) revise the plan when the guess misses. Keep the first plan whose
            # blind guess was judged a hit, else the last one tried.
            state = {}
            for name in a.names:
                plan, final = plans[name]
                state[name] = dict(plan=plan, res=build(plan), done=final or a.rounds == 0, log=[])
            for rnd in range(a.rounds + 1):
                todo = [n for n in a.names if not state[n]["done"] and state[n]["res"]]
                if not todo:
                    break
                pngs = {}
                for n in todo:
                    pngs[n] = os.path.join(scratch, f"{slug(n)}-r{rnd}.png")
                    open(pngs[n], "wb").write(base64.b64decode(state[n]["res"][0]["image"].split(",", 1)[1]))
                with ThreadPoolExecutor(a.jobs) as ex:
                    outs = dict(zip(todo, ex.map(lambda n: critique(n, state[n]["plan"], pngs[n], rnd == a.rounds), todo)))
                for n in todo:
                    guess, verdict, problems, new = outs[n]
                    st = state[n]
                    st["log"].append(dict(round=rnd, guess=guess, verdict=verdict, problems=problems, plan=st["plan"]))
                    print(f"  {n} r{rnd}: {guess!r} -> {verdict}" + (f"; {len(problems) - 1} fixes" if new else ""))
                    if verdict == "named" or new is None:
                        st["done"] = True
                        continue
                    res = build(new)
                    if res:
                        st["plan"], st["res"] = new, res
                    else:
                        st["done"] = True

            for name in a.names:
                st = state[name]
                res = st["res"]
                for k, r in enumerate(res, 1):
                    open(os.path.join(a.outdir, f"{slug(name)}-{k}.png"), "wb").write(
                        base64.b64decode(r.pop("image").split(",", 1)[1]))
                os.makedirs(a.templates, exist_ok=True)
                json.dump(st["plan"], open(os.path.join(a.templates, slug(name) + ".json"), "w"), indent=1)
                if a.work:
                    json.dump(st["plan"], open(os.path.join(a.work, slug(name) + ".plan.json"), "w"), indent=1)
                    json.dump(res, open(os.path.join(a.work, slug(name) + ".parts.json"), "w"), indent=1)
                    if st["log"]:
                        json.dump(st["log"], open(os.path.join(a.work, slug(name) + ".critique.json"), "w"), indent=1)
                print(f"{name}: {len(res)} renders, dropped {[r['dropped'] for r in res]}, "
                      f"mismatch {[round(r['err'], 2) for r in res]}, scale {[r['scale'] for r in res]}, cost ${res[0]['cost']:.2f}" if res else f"{name}: nothing")
            browser.close()
    finally:
        httpd.shutdown()
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    try:
        main()
    except Quota as e:  # exit 75 before any PNG is written: callers must not score this run
        print(f"QUOTA: Claude usage limit, nothing written: {e}", file=sys.stderr)
        sys.exit(75)
