"""Live closed-loop test of the human-in-the-loop setup, through the lab's REAL evolution (CLIP judge).

  python recog/hitl_live.py [--name teapot] [--seeds 3,7,11] [--gens 8] [--pop 24] [--survivors 4]

Unlike recog/hitl_e2e.py (whose step 4 re-implements evolution in the page), this drives the
lab's own Run button with the CLIP judge, so selection, diversity rules, rule adaptation and the
human-link blend are all the real ones. No real data is touched: the rating server runs on a
temp votes/pool dir. No LLM is called; CLIP runs in the page (WASM), as on the site.

Per seed:
  warm-up   one 48-candidate generation through the rating server; a simulated rater with a
            hidden rule (prefers TALLER sculptures: height / largest footprint side, 8% noise)
            casts --picks votes; the judge fits.
  steered   the lab evolves --gens generations through the rating server while the rater keeps
            voting live on new candidates (a few picks every few seconds).
  control   the same seed and settings, served without a rating server: the human link is off.
Generation 1 should be identical in both arms (same seed); after that only selection differs.
Prints per-generation mean tallness (all candidates and survivors) for both arms, the judge's
status and weight, and PASS when steered beats control at the last generation on most seeds.
"""
import argparse, functools, http.server, json, os, random, socket, subprocess, sys, tempfile, threading, time, urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get(base, path):
    return json.load(urllib.request.urlopen(base + path, timeout=30))


def post(base, path, body):
    r = urllib.request.Request(base + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=60))


def tall(boxes):
    """boxes: list of (centre, dims). Height over the larger footprint side."""
    lo = [min(c[i] - d[i] / 2 for c, d in boxes) for i in range(3)]
    hi = [max(c[i] + d[i] / 2 for c, d in boxes) for i in range(3)]
    return (hi[2] - lo[2]) / max(hi[0] - lo[0], hi[1] - lo[1], 1)


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


class Rater:
    """Votes through the server's own API by the hidden rule. Thread-safe enough for one voter."""

    def __init__(self, base, seed):
        self.base, self.rng, self.t, self.cast = base, random.Random(seed), {}, 0

    def refresh(self):
        for s in get(self.base, "/api/sculptures")["sculptures"]:
            if s["id"] not in self.t:
                self.t[s["id"]] = tall([(p["c"], p["d"]) for p in s["pieces"]])

    def vote(self, n):
        self.refresh()
        nxt = get(self.base, "/api/pair?rater=sim")["next"]
        for _ in range(n):
            if not nxt:
                return
            l, r = nxt["left"], nxt["right"]
            if l not in self.t or r not in self.t:
                self.refresh()
            better = l if self.t.get(l, 0) > self.t.get(r, 0) else r
            worse = r if better == l else l
            win = worse if self.rng.random() < 0.08 else better
            nxt = post(self.base, "/api/vote", dict(rater="sim", left=l, right=r, winner=win, ms=800))["next"]
            self.cast += 1


RUN = """([name, pop, surv, gens, seed]) => { const $ = id => document.getElementById(id);
  $("prompt").value = name; $("judge").value = "clip"; $("device").value = "wasm";
  $("population").value = pop; $("survivors").value = surv; $("iterations").value = gens; $("seed").value = seed;
  $("start").click(); }"""
RESULTS = """() => window.candyLab.results.map(x => ({g: x.generation ?? +String(x.id).slice(1).split('-')[0], win: !!x.winner,
  score: x.score, machine: x.machineScore ?? null, human: x.human ? x.human.score : null, active: !!(x.human && x.human.active),
  fid: x.visual ? x.visual.fidelity : null, boxes: x.parts.map(p => [p.p, p.d])}))"""


def run_lab(page, args, gens, pop, seed, during=None):
    page.evaluate(RUN, [args.name, pop, args.survivors, gens, seed])
    t0 = time.time()
    time.sleep(3)
    while page.evaluate("() => document.getElementById('start').disabled"):
        if during:
            during()
        time.sleep(3)
        if time.time() - t0 > 1800:
            raise SystemExit("lab run did not finish in 30 min")
    status = page.evaluate("() => (document.getElementById('status')||{}).textContent||''")
    audit = json.loads(page.evaluate("() => document.getElementById('audit').textContent || '[]'") or "[]")
    inh = [round(x.get('after', {}).get('T', {}).get('inherit', -1), 2) for x in audit]
    fails = sorted({f.split(':')[0] for x in audit for f in (x.get('diversity') or {}).get('failures', [])})
    return page.evaluate(RESULTS), f"{status} | inherit per gen {inh} | failures seen {fails}"


def summarize(res):
    by = {}
    for r in res:
        by.setdefault(r["g"], []).append(r)
    rows = []
    for g in sorted(by):
        xs = by[g]; w = [x for x in xs if x["win"]] or xs
        rows.append((g, sum(tall(x["boxes"]) for x in xs) / len(xs), sum(tall(x["boxes"]) for x in w) / len(w),
                     sum(x["active"] for x in xs), len(xs), sum(1 for x in w if (x["fid"] or 0) >= 1), len(w)))
    return rows


def open_lab(pw, url):
    b = pw.chromium.launch(); p = b.new_page(); errs = []
    p.on("pageerror", lambda e: errs.append(str(e)[:200]))
    p.goto(url); p.wait_for_function("window.candyLab && window.candyLab.inventory.length > 0", timeout=60000)
    return b, p, errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="teapot")
    ap.add_argument("--seeds", default="3,7,11")
    ap.add_argument("--gens", type=int, default=8)
    ap.add_argument("--pop", type=int, default=24)
    ap.add_argument("--survivors", type=int, default=4)
    ap.add_argument("--picks", type=int, default=150)
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright

    q = type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *x: None})
    static = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(q, directory=REPO))
    threading.Thread(target=static.serve_forever, daemon=True).start()
    wins, lastwins = [], []  # criterion fixed 2026-12-04 before the 5-seed run: mean over generations 2..G, majority of seeds
    with sync_playwright() as pw:
        for seed in [int(s) for s in a.seeds.split(",")]:
            tmp = tempfile.mkdtemp(prefix="hitl-live-"); port = free_port(); base = f"http://127.0.0.1:{port}"
            srv = subprocess.Popen([sys.executable, os.path.join(REPO, "rating", "server.py"), "--port", str(port), "--results",
                                    "--votes", os.path.join(tmp, "votes.jsonl")], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            try:
                for _ in range(50):
                    try:
                        get(base, "/api/judge"); break
                    except Exception:
                        time.sleep(0.2)
                print(f"\n=== seed {seed}  (temp data {tmp})", flush=True)
                b, page, errs = open_lab(pw, base + "/browser.html")
                _, st = run_lab(page, a, 1, 48, 1000 + seed)
                rater = Rater(base, seed)
                rater.vote(a.picks)
                time.sleep(1.5)
                j = get(base, "/api/judge")
                w = page.evaluate("async j => (await import('./human-link.js')).judgeWeight(j, {})", j)
                print(f"warm-up: {st[:80]} | {rater.cast} picks | judge active={j.get('active')} accuracy={j.get('accuracy')} "
                      f"votes={j.get('votes')} weight={w:.2f} | {j.get('reason')}", flush=True)
                before = rater.cast
                steered, st1 = run_lab(page, a, a.gens, a.pop, seed, during=lambda: rater.vote(4))
                print(f"steered: {st1[:400]} | {rater.cast - before} live picks during the run", flush=True)
                b.close()
                b, page, errs2 = open_lab(pw, f"http://127.0.0.1:{static.server_port}/browser.html")
                control, st2 = run_lab(page, a, a.gens, a.pop, seed)
                print(f"control: {st2[:400]}", flush=True)
                b.close()
            finally:
                srv.terminate()
            S, C = summarize(steered), summarize(control)
            same1 = [round(tall(x["boxes"]), 6) for x in steered if x["g"] == 1] == [round(tall(x["boxes"]), 6) for x in control if x["g"] == 1]
            print(f"generation 1 identical in both arms: {same1}")
            print("  gen | steered: all  survivors  judge-active  named-by-CLIP | control: all  survivors  named-by-CLIP")
            for s, c in zip(S, C):
                print(f"  {s[0]:3} |          {s[1]:.3f}   {s[2]:.3f}      {s[3]:2}/{s[4]:<2}         {s[5]}/{s[6]}     |          {c[1]:.3f}   {c[2]:.3f}      {c[5]}/{c[6]}")
            last_s, last_c = S[-1][1], C[-1][1]
            avg_s = sum(r[1] for r in S[1:]) / max(1, len(S) - 1); avg_c = sum(r[1] for r in C[1:]) / max(1, len(C) - 1)
            wins.append(avg_s > avg_c); lastwins.append(last_s > last_c)
            print(f"  PRIMARY mean tallness over generations 2..{len(S)}: steered {avg_s:.3f} vs control {avg_c:.3f} ({avg_s / avg_c - 1:+.0%})")
            print(f"  last generation mean tallness: steered {last_s:.3f} vs control {last_c:.3f} ({last_s / last_c - 1:+.0%}); "
                  f"page errors {errs[:1] + errs2[:1]}", flush=True)
    static.shutdown()
    ok = sum(wins) > len(wins) / 2
    print(f"\n{'PASS' if ok else 'FAIL'}: steered beat control on mean tallness over generations 2..G on {sum(wins)}/{len(wins)} seeds "
          f"(last generation alone: {sum(lastwins)}/{len(lastwins)})")
    sys.exit(0 if ok else 1)


main()
