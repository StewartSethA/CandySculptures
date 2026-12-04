"""Name -> candy sculpture renders, for any noun phrase (Jaden's; see recog/PROGRAM.md).

  python recog/render.py OUTDIR NAME [NAME ...] [--variants 24] [--work DIR] [--jobs 6]

Writes OUTDIR/<slug>-1.png .. <slug>-3.png (slug = name lowercased, spaces to '-'), the
best three of --variants candy assemblies for each name, drawn by the lab's own renderer
(Seth's meshes, browser.html?recog in headless Chromium). OUTDIR gets PNGs only.

Pipeline: a planner (Sonnet via `claude -p`) turns the name into a part plan (what each
part is, its size in mm, which face of which parent it is glued to, its shape and colour);
recog/assemble.js picks the catalog candy closest to each part and places it; candidates
are ranked by parts dropped (collisions, budget) then by mean candy-to-part mismatch.
--work DIR keeps the plans and part lists (DIR/<slug>.plan.json, DIR/<slug>.parts.json)
and reuses cached plans from it.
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


def slug(name):
    return re.sub(r"\s+", "-", name.strip().lower())


def claude_bin():
    return shutil.which("claude") or os.path.expanduser("~/.local/bin/claude")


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
                out = subprocess.run([claude_bin(), "-p", "--model", "sonnet", "--tools", "", "--no-session-persistence",
                                      PLANNER + json.dumps(name)], cwd=tmp, capture_output=True, text=True,
                                     timeout=300, stdin=subprocess.DEVNULL)
            return parse_plan(out.stdout)
        except Exception as e:  # malformed JSON or a CLI hiccup: ask again
            last = e
    print(f"planner failed for {name!r}: {last}; using a plain stack", file=sys.stderr)
    return {"name": name, "parts": [{"what": "body", "parent": -1, "dims": [100, 60, 50], "shape": "any"},
                                    {"what": "top", "parent": 0, "face": "+z", "dims": [60, 40, 40], "shape": "any"}]}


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
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--budget", type=float, default=30.0)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    if a.work:
        os.makedirs(a.work, exist_ok=True)

    def plan_for(name):
        path = a.work and os.path.join(a.work, slug(name) + ".plan.json")
        if path and os.path.exists(path):
            return json.load(open(path))
        plan = make_plan(name)
        if path:
            json.dump(plan, open(path, "w"), indent=1)
        return plan

    with ThreadPoolExecutor(a.jobs) as ex:
        plans = dict(zip(a.names, ex.map(plan_for, a.names)))

    from playwright.sync_api import sync_playwright
    httpd = serve(REPO)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.goto(f"http://127.0.0.1:{httpd.server_port}/browser.html?recog")
            page.wait_for_function("window.candyLab && window.candyLab.inventory.length > 0", timeout=60000)
            page.add_script_tag(path=os.path.join(REPO, "recog", "assemble.js"))
            for name in a.names:
                res = page.evaluate("""([plan, n, keep, budget]) => {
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
                }""", [plans[name], a.variants, a.keep, a.budget])
                for k, r in enumerate(res, 1):
                    open(os.path.join(a.outdir, f"{slug(name)}-{k}.png"), "wb").write(
                        base64.b64decode(r.pop("image").split(",", 1)[1]))
                if a.work:
                    json.dump(res, open(os.path.join(a.work, slug(name) + ".parts.json"), "w"), indent=1)
                print(f"{name}: {len(res)} renders, dropped {[r['dropped'] for r in res]}, "
                      f"mismatch {[round(r['err'], 2) for r in res]}, scale {[r['scale'] for r in res]}, cost ${res[0]['cost']:.2f}" if res else f"{name}: nothing")
            browser.close()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main()
