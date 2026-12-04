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
template-engine.js picks the catalog candy closest to each part and places it; candidates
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


# T2: this drives the lab's OWN generate step (the Generate button on browser.html, in the
# unjudged preview mode), which builds from assets/templates/ through template-engine.js.
RUN = """async ([name, n, seed]) => {
  const $ = id => document.getElementById(id);
  $("prompt").value = name; $("judge").value = "preview"; $("population").value = n; $("survivors").value = 3;
  $("iterations").value = 1; $("seed").value = seed;
  $("start").click();
  await new Promise(ok => { const t = setInterval(() => { if (!$("start").disabled) { clearInterval(t); ok(); } }, 100); });
  const L = window.candyLab, out = L.results.filter(r => r.family === name && r.template);
  out.sort((a, b) => a.failed - b.failed || a.err - b.err);
  return out.slice(0, 3).map(r => ({image: templateEngine.montage(r.parts), dropped: r.failed, err: r.err, cost: r.cost, scale: r.scale,
    parts: r.parts.map(p => ({what: p.what, item: p.item.id, name: p.item.name, d: p.d, p: p.p}))}));
}"""


class Lab:
    """The browser lab, headless. build(name) runs its Generate button for family NAME -> best renders."""

    def __init__(self, variants=24, keep=3, budget=30.0, templates=None):
        from playwright.sync_api import sync_playwright
        self.n = variants
        self.httpd = serve(REPO)
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch()
        self.page = self.browser.new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        if templates and os.path.abspath(templates) != TEMPLATES:  # held-out validator: serve its own templates
            import shutil, tempfile
            self.tmp = tempfile.mkdtemp()
            for f in os.listdir(REPO):
                if f not in ("renders", ".git", "ratings", "recog") and not f.startswith("."):
                    src = os.path.join(REPO, f)
                    os.symlink(src, os.path.join(self.tmp, f))
            os.remove(os.path.join(self.tmp, "assets"))
            os.makedirs(os.path.join(self.tmp, "assets"))
            for f in os.listdir(os.path.join(REPO, "assets")):
                if f != "templates":
                    os.symlink(os.path.join(REPO, "assets", f), os.path.join(self.tmp, "assets", f))
            os.makedirs(os.path.join(self.tmp, "assets", "templates"))
            for f in os.listdir(templates):
                shutil.copy(os.path.join(templates, f), os.path.join(self.tmp, "assets", "templates", f))
            idx = [{"slug": f[:-5], "file": f} for f in sorted(os.listdir(templates)) if f.endswith(".json") and f != "index.json"]
            json.dump({"templates": idx}, open(os.path.join(self.tmp, "assets", "templates", "index.json"), "w"))
            self.httpd.shutdown()
            self.httpd = serve(self.tmp)
        self.page.goto(f"http://127.0.0.1:{self.httpd.server_port}/browser.html")
        self.page.wait_for_function("window.candyLab && window.candyLab.inventory.length > 0", timeout=60000)

    def build(self, name):
        return self.page.evaluate(RUN, [name, self.n, 1])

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
    ap.add_argument("--variants", type=int, default=48)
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
    lab = Lab(a.variants, a.keep, a.budget, a.templates)
    try:
        for name in a.names:
            write_renders(a.outdir, name, lab.build(json.load(open(paths[name]))["name"]), a.work)
    finally:
        lab.close()


if __name__ == "__main__":
    main()
