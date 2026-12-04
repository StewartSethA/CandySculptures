"""T3 test (no model call): evolve template candidates with templateEngine.mutate and compare generation 0 with the last.
  python recog/evo_test.py OUTDIR NAME [...]   -> OUTDIR/<slug>-g0-k.png, <slug>-gN-k.png (3 random survivors each), stats.
Selection proxy = parts dropped, then mismatch (the lab's CLIP score needs a browser model); 5 generations of 48."""
import base64, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import render
EVO = """async ([name, G, N]) => {
  const T = await (await fetch('assets/templates/'+name.replace(/ /g,'-')+'.json')).json(), E = templateEngine;
  let s = 1; const r = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  const mk = (g, i) => { const x = E.assemble(T, Math.floor(r()*1e9), 30, g); return x; };
  const rank = a => a.sort((x, y) => x.dropped - y.dropped || x.err - y.err);
  let pop = rank(Array.from({length: N}, () => mk(null))), res = {};
  const snap = (p, tag) => { const seen = new Set(), out = []; for (const x of p) { const k = x.parts.map(q => q.item.id).join(); if (!seen.has(k)) { seen.add(k); out.push(x) } }
    const pick = out.slice(0, 3); res[tag] = {images: pick.map(x => E.montage(x.parts)), distinct: new Set(p.map(x => x.parts.map(q => q.item.id).join())).size, err: p.reduce((a, x) => a + x.err, 0) / p.length, dropped: p.reduce((a, x) => a + x.dropped, 0) / p.length}; };
  snap(pop, 'g0');
  for (let g = 1; g <= G; g++) { const par = pop.slice(0, 6); const kids = Array.from({length: N}, () => { const p = par[Math.floor(r()*par.length)]; return mk(E.mutate(p.genome, r)); }); pop = rank([...kids]); }
  snap(pop, 'gN'); return res; }"""
lab = render.Lab()
try:
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for name in sys.argv[2:]:
        res = lab.page.evaluate(EVO, [name, 5, 48])
        for tag, v in res.items():
            for k, im in enumerate(v["images"], 1):
                open(f"{out}/{render.slug(name)}-{tag}-{k}.png", "wb").write(base64.b64decode(im.split(",", 1)[1]))
        print(name, {t: {k: round(v[k], 2) for k in ("distinct", "err", "dropped")} for t, v in res.items()})
    print("errors", lab.errors)
finally:
    lab.close()
