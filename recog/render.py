"""Template -> candy sculpture renders, with NO model call (Jaden's; see recog/PROGRAM.md).

  python recog/render.py OUTDIR NAME [NAME ...] [--templates DIR] [--variants 24] [--work DIR]

Writes OUTDIR/<slug>-1.png .. <slug>-3.png (slug = name lowercased, spaces to '-'): the best
three candy assemblies the project makes for each NAME from its static template
DIR/<slug>.json (default DIR: assets/templates/). This is the measured interface: it must
show what the shipped project produces, so nothing here, or in anything it runs, may call
an LLM. The held-out validator runs it with no Claude or opencode credentials in reach.

A template is a part plan (what each part is, its size in mm, which face of which parent it
is glued to, its shape and colour). Templates are written OFFLINE by recog/author.py, which
is where the LLM planner and critic live, and are checked in as static data.
recog/assemble.js picks the catalog candy closest to each part and places it; candidates
are ranked by parts dropped (collisions, budget) then by mean candy-to-part mismatch, and
drawn by the lab's own renderer. A NAME with no template is an error (exit 2), not a guess.
--work DIR keeps the part lists (DIR/<slug>.parts.json).
"""
import argparse
import base64
import functools
import http.server
import json
import os
import re
import sys
import threading

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES = os.path.join(REPO, "assets", "templates")


def slug(name):
    return re.sub(r"\s+", "-", name.strip().lower())


def serve(root):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=root)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


BUILD = """([plan, n, keep, budget]) => {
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
}"""


class Lab:
    """The browser lab, headless, with recog/assemble.js loaded. build(plan) -> ranked renders."""

    def __init__(self, variants=24, keep=3, budget=30.0):
        from playwright.sync_api import sync_playwright
        self.args = [variants, keep, budget]
        self.httpd = serve(REPO)
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch()
        self.page = self.browser.new_page()
        self.page.goto(f"http://127.0.0.1:{self.httpd.server_port}/browser.html?recog")
        self.page.wait_for_function("window.candyLab && window.candyLab.inventory.length > 0", timeout=60000)
        self.page.add_script_tag(path=os.path.join(REPO, "recog", "assemble.js"))

    def build(self, plan):
        return self.page.evaluate(BUILD, [plan] + self.args)

    def close(self):
        try:
            self.browser.close()
            self.pw.stop()
        finally:
            self.httpd.shutdown()


def write_renders(outdir, name, res, work=None):
    for k, r in enumerate(res, 1):
        open(os.path.join(outdir, f"{slug(name)}-{k}.png"), "wb").write(base64.b64decode(r.pop("image").split(",", 1)[1]))
    if work:
        json.dump(res, open(os.path.join(work, slug(name) + ".parts.json"), "w"), indent=1)
    print(f"{name}: {len(res)} renders, dropped {[r['dropped'] for r in res]}, mismatch {[round(r['err'], 2) for r in res]}, "
          f"scale {[r['scale'] for r in res]}, cost ${res[0]['cost']:.2f}" if res else f"{name}: nothing")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("names", nargs="+")
    ap.add_argument("--templates", default=TEMPLATES)
    ap.add_argument("--variants", type=int, default=24)
    ap.add_argument("--keep", type=int, default=3)
    ap.add_argument("--work")
    ap.add_argument("--budget", type=float, default=30.0)
    a = ap.parse_args()
    paths = {n: os.path.join(a.templates, slug(n) + ".json") for n in a.names}
    missing = [n for n, p in paths.items() if not os.path.exists(p)]
    if missing:
        print(f"no template in {a.templates} for: {', '.join(missing)} (write one offline with recog/author.py)", file=sys.stderr)
        sys.exit(2)
    os.makedirs(a.outdir, exist_ok=True)
    if a.work:
        os.makedirs(a.work, exist_ok=True)
    lab = Lab(a.variants, a.keep, a.budget)
    try:
        for name in a.names:
            write_renders(a.outdir, name, lab.build(json.load(open(paths[name]))), a.work)
    finally:
        lab.close()


if __name__ == "__main__":
    main()
