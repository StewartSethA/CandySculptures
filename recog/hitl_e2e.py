"""HE: closed-loop proof of the human-in-the-loop setup with a SIMULATED rater. No model call, no real data.

  python recog/hitl_e2e.py [--name teapot] [--picks 150] [--port 0]

Starts rating/server.py on a spare port with votes and pool in a TEMP dir (never ratings/), opens the lab
through it in a headless browser, and checks, printing PASS/FAIL per step:
  1 lab -> server     template candidates made by the lab's Generate button arrive in the pool (live link)
  2 votes             a simulated rater (hidden rule: prefers the larger bounding-box volume, 8% noise) casts
                      N picks through the server's own HTTP API (/api/pair, /api/vote)
  3 judge             the judge fits and reports held-out accuracy > 70% (its own 5-fold) AND predicts fresh
                      pairs from a second, unseen run > 70% against the hidden rule
  4 steering          5 generations of template evolution (templateEngine.mutate), selection by the learned
                      judge vs a control selecting by the lab's proxy (dropped parts, mismatch): the hidden
                      quantity must move the rater's way, i.e. judge mean > control mean over 3 seeds.
Limit: the lab's own evolution loop only runs with a CLIP/VLM judge (preview mode makes one generation and no
scores), which needs a model download a headless run cannot do, so step 4 re-implements the loop in the page
with the same engine calls and the same /api/candidates round trip that human-link.js uses.
"""
import argparse, json, os, random, subprocess, sys, tempfile, time, urllib.request

sys.path.insert(0, os.path.dirname(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ok_all = True


def check(label, ok, detail=""):
    global ok_all
    ok_all &= bool(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {label}  {detail}", flush=True)


def get(base, path):
    return json.load(urllib.request.urlopen(base + path, timeout=30))


def post(base, path, body):
    r = urllib.request.Request(base + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=60))


def volume(s):
    lo = [min(p["c"][i] - p["d"][i] / 2 for p in s["pieces"]) for i in range(3)]
    hi = [max(p["c"][i] + p["d"][i] / 2 for p in s["pieces"]) for i in range(3)]
    return (hi[0] - lo[0]) * (hi[1] - lo[1]) * (hi[2] - lo[2])


# Evolution in the page: same engine calls as the lab's generate(), every candidate sent to /api/candidates like
# human-link.js does. mode "judge": rank by the server's learned score; "control": rank by dropped parts, mismatch.
EVO = """async ([base, name, G, N, seed, mode]) => {
  const T = await (await fetch('assets/templates/'+name.replace(/ /g,'-')+'.json')).json(), E = templateEngine;
  let s = seed; const r = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  let n = 0; const run = 'e2e-' + mode + '-' + seed;
  const score = async pop => {
    const cands = pop.map(x => ({id: 'e' + (n++), family: name, generation: 0, cost: x.cost, minutes: 0, parts: x.parts.map(p => ({item: p.item, d: p.d, p: p.p}))}));
    const d = await (await fetch(base + '/api/candidates', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({run, candidates: cands})})).json();
    pop.forEach((x, i) => { x.sid = d.results[i].id; x.h = d.results[i].human; });
    return d.judge;
  };
  const rank = pop => pop.sort(mode === 'judge'
    ? (a, b) => (b.h.active ? b.h.score : 0) - (a.h.active ? a.h.score : 0) || a.dropped - b.dropped || a.err - b.err
    : (a, b) => a.dropped - b.dropped || a.err - b.err);
  let pop = Array.from({length: N}, () => E.assemble(T, Math.floor(r()*1e9), 30, null)), judge = await score(pop), hist = [];
  rank(pop); hist.push(pop.slice(0, 6).map(x => x.sid));
  for (let g = 1; g <= G; g++) {
    const par = pop.slice(0, 6);
    pop = Array.from({length: N}, () => E.assemble(T, Math.floor(r()*1e9), 30, E.mutate(par[Math.floor(r()*par.length)].genome, r)));
    judge = await score(pop); rank(pop); hist.push(pop.slice(0, 6).map(x => x.sid));
  }
  return {hist, judge, active: pop.filter(x => x.h.active).length};
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="teapot")
    ap.add_argument("--picks", type=int, default=150)
    ap.add_argument("--port", type=int, default=0)
    a = ap.parse_args()
    import socket
    port = a.port or (lambda s: (s.bind(("127.0.0.1", 0)), s.getsockname()[1])[1])(socket.socket())
    tmp = tempfile.mkdtemp(prefix="hitl-e2e-")
    votes = os.path.join(tmp, "votes.jsonl")
    srv = subprocess.Popen([sys.executable, os.path.join(REPO, "rating", "server.py"), "--port", str(port), "--results", "--votes", votes],
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    base = f"http://127.0.0.1:{port}"
    lab = None
    try:
        for _ in range(50):
            try:
                get(base, "/api/judge"); break
            except Exception:
                time.sleep(0.2)
        else:
            sys.exit("server did not start: " + srv.stderr.read().decode())
        check("server on temp data", not os.path.abspath(votes).startswith(os.path.join(REPO, "ratings")), tmp)

        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        browser = pw.chromium.launch()
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/browser.html")
        page.wait_for_function("window.candyLab && window.candyLab.inventory.length > 0", timeout=60000)

        def generate(seed):
            page.evaluate("""async ([name, seed]) => { const $ = id => document.getElementById(id);
              $("prompt").value = name; $("judge").value = "preview"; $("population").value = 48; $("survivors").value = 3;
              $("iterations").value = 1; $("seed").value = seed; $("start").click();
              await new Promise(ok => { const t = setInterval(() => { if (!$("start").disabled) { clearInterval(t); ok(); } }, 100); }); }""", [a.name, seed])
        generate(11)
        sc = get(base, "/api/sculptures")["sculptures"]
        check("1 lab candidates arrive in the pool via the live link", len(sc) >= 30 and all(s["family"] == a.name for s in sc),
              f"{len(sc)} sculptures of '{a.name}', pool file {os.path.getsize(os.path.join(tmp, 'pool.jsonl'))} bytes")
        vol = {s["id"]: volume(s) for s in sc}

        rng = random.Random(5)
        cast = 0
        nxt = get(base, f"/api/pair?rater=sim")["next"]
        while cast < a.picks and nxt:
            l, r = nxt["left"], nxt["right"]
            better = l if vol[l] > vol[r] else r
            worse = r if better == l else l
            win = worse if rng.random() < 0.08 else better
            res = post(base, "/api/vote", dict(rater="sim", left=l, right=r, winner=win, ms=800))
            nxt, cast = res["next"], cast + 1
        j = get(base, "/api/judge")
        time.sleep(1.0)  # refit runs off to the side
        j = get(base, "/api/judge")
        check("2 simulated rater cast picks through the HTTP API", cast == a.picks and
              sum(1 for _ in open(votes)) == a.picks, f"{cast} picks, {j['votes']} counted")
        check("3a judge held-out accuracy (its own 5-fold) > 70%", (j.get("accuracy") or 0) > 0.70,
              f"accuracy {j.get('accuracy')}, active={j['active']}: {j['reason']}")

        generate(97)  # a second run the judge never saw
        sc2 = [s for s in get(base, "/api/sculptures")["sculptures"] if s["id"] not in vol]
        vol.update({s["id"]: volume(s) for s in sc2})
        lb = {row["id"]: row["human"] for row in get(base, "/api/leaderboard")["rows"]}
        fresh = [s["id"] for s in sc2 if lb.get(s["id"]) is not None]
        hit = tot = 0
        for _ in range(300):
            x, y = rng.sample(fresh, 2) if len(fresh) > 1 else (None, None)
            if x is None or vol[x] == vol[y]:
                continue
            tot += 1
            hit += (lb[x] > lb[y]) == (vol[x] > vol[y])
        check("3b judge predicts the hidden rule on fresh unseen candidates > 70%", tot >= 50 and hit / tot > 0.70,
              f"{hit}/{tot} = {hit / max(tot, 1):.0%} over {len(fresh)} new candidates")

        out = {}
        for mode in ("judge", "control"):
            out[mode] = []
            for seed in (3, 7, 11):
                res = page.evaluate(EVO, [base, a.name, 5, 48, seed, mode])
                sv = {s["id"]: volume(s) for s in get(base, "/api/sculptures")["sculptures"]}
                f = lambda ids: sum(sv[i] for i in ids) / len(ids)
                out[mode].append((f(res["hist"][0]), f(res["hist"][-1]), res["active"]))
        mj = sum(x[1] for x in out["judge"]) / 3
        mc = sum(x[1] for x in out["control"]) / 3
        print("     hidden quantity (mean bbox volume of the 6 kept), gen0 -> gen5, per seed:")
        for mode in out:
            print("      ", mode, [f"{g0:,.0f} -> {g5:,.0f}" for g0, g5, _ in out[mode]], "judge active on", [x[2] for x in out[mode]], "of 48")
        check("4 judge-steered evolution moves the hidden quantity the rater's way vs control", mj > mc * 1.05,
              f"judge {mj:,.0f} vs control {mc:,.0f} ({mj / mc - 1:+.0%})")
        check("lab page had no console errors", not errors, str(errors[:2]))
        browser.close(); pw.stop()
    finally:
        srv.terminate()
    print("ALL PASS" if ok_all else "SOME FAILED")
    sys.exit(0 if ok_all else 1)


main()
