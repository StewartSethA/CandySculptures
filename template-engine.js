// Template engine (Jaden's; moved from recog/assemble.js in recog iteration 2, leaf T1). NO model call
// here, ever: templates are static data written offline by recog/author.py (assets/templates/*.json,
// listed in assets/templates/index.json). A plain script: loaded into browser.html, it defines
// window.templateEngine and uses the lab's own catalog and renderer through window.candyLab
// (a COORD(jaden) hook in browser-engine.js). templateEngine.build(template, n, keep, budget) returns
// candidates in the lab's own candidate format {family, parts:[{item,d,p,parent,axis,sign,contact}],
// failed, cost, minutes}, best first, so scoring, Export and human-link.js work on them unchanged.
//
// A plan is {parts:[{what, parent, face, at, dims, shape, color}, ...]} in world mm, x = front,
// y = left, z = up. parts[0] is the root (parent -1) at the origin. Every other part is glued
// on face ("+x","-x","+y","-y","+z","-z") of its parent; at = [u, v] in -1..1 is where its centre
// sits on that face along the remaining two axes in x, y, z order (+-1 = the face's edges).
// dims = wanted size [x, y, z]; each part becomes the catalog candy that best matches its size,
// shape and colour, oriented so its longest side lies along the longest wanted axis.
(() => {
  const AX = { x: 0, y: 1, z: 2 };
  const hex = h => { const v = parseInt(String(h || "#888888").replace("#", "").slice(0, 6), 16); return [v >> 16 & 255, v >> 8 & 255, v & 255]; };
  // sRGB -> CIE Lab, so "brown vs red" counts as different the way people see it.
  function lab(rgb) {
    const [r, g, b] = rgb.map(v => { v /= 255; return v > .04045 ? ((v + .055) / 1.055) ** 2.4 : v / 12.92; });
    const f = t => t > .008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116;
    const X = f((.4124 * r + .3576 * g + .1805 * b) / .9505), Y = f(.2126 * r + .7152 * g + .0722 * b), Z = f((.0193 * r + .1192 * g + .9505 * b) / 1.089);
    return [116 * Y - 16, 500 * (X - Y), 200 * (Y - Z)];
  }
  const meshOf = item => window.candyLab.morphology(item).mesh;
  const kindOf = item => window.candyLab.morphology(item).kind;
  // How well a candy's mesh suits a requested shape word (0 = perfect, 1 = wrong).
  function shapeMiss(item, shape) {
    const m = meshOf(item), k = kindOf(item), d = [...item.dimensions_mm].sort((a, b) => b - a);
    const ok = {
      box: m === "box" ? 0 : m === "rounded" ? .35 : m === "cylinder" ? 1.6 : 2.5,
      rounded: m === "rounded" || m === "ellipsoid" ? 0 : m === "box" || m === "dome" ? .4 : m === "cone" || m === "gem" || m === "lollipop" ? 1 : .6,
      cylinder: m === "cylinder" || m === "frustum" ? 0 : k === "tube" || k === "twist-roll" ? .2 : .8,
      disc: k === "disc" || k === "cup" || (m === "cylinder" && d[2] < .5 * d[0]) ? 0 : .8,
      ball: m === "ellipsoid" || k === "sphere" ? (d[2] > .7 * d[0] ? 0 : .3) : m === "dome" ? .35 : m === "lollipop" ? .6 : 1,
      cone: m === "cone" ? 0 : m === "frustum" || m === "gem" || m === "dome" ? .4 : 1,
      lollipop: m === "lollipop" ? 0 : 1,
      stick: m === "lollipop" ? .4 : (d[1] < .3 * d[0] ? 0 : .7),
      sheet: m === "box" && d[2] < .15 * d[1] ? 0 : d[2] < .3 * d[1] ? .4 : m === "box" || m === "rounded" || m === "cylinder" ? 1 : 2.5,
      dome: m === "dome" ? 0 : m === "ellipsoid" ? .4 : m === "frustum" || m === "cone" ? .6 : 1,
    }[shape];
    return ok ?? 0;
  }
  // Every candy is tried in all 6 orientations, alone or as a composite: a small grid of
  // identical copies (stacked bars, a row of wheels) when the part is bigger than any one candy,
  // e.g. house walls 140x110x80 = three 150x105x25 bags stacked. Copies cost a little error each.
  // Target axes, longest first. Exception: an axial part (cone, cylinder, disc, dome) has its axis
  // on its odd dimension (a 150x150x50 tree tier is a squat upright cone, not a 150 mm cone on its
  // side; an 85x85x100 mug stands up), so the odd axis goes first, and an axial candy must put its
  // own axis there (candyAxis: which of its sorted extents the lab's mesh lathes around).
  const AXIAL = { cone: 1, cylinder: 1, disc: 1, dome: 1 };
  function candyAxis(item) {
    const m = meshOf(item);
    if (m === "cone" || m === "ellipsoid" || m === "lollipop" || (m === "cylinder" && kindOf(item) !== "disc")) return 0;
    if (m === "cylinder" || m === "dome" || m === "frustum") return 2;
    return -1;
  }
  function axisOrder(spec) {
    const d = spec.dims.map(v => Math.max(6, +v || 20)), order = [0, 1, 2].sort((a, b) => d[b] - d[a]);
    if (!AXIAL[spec.shape]) return order;
    const L = d.map(Math.log), odd = [0, 1, 2].sort((a, b) => Math.abs(L[b] - (L[0] + L[1] + L[2] - L[b]) / 2) - Math.abs(L[a] - (L[0] + L[1] + L[2] - L[a]) / 2))[0];
    return [odd, ...order.filter(k => k !== odd)];
  }
  const PERMS = [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]];
  const MAXN = 12, PER_COPY = .06;
  function candidates(inv, spec, budgetLeft, scale) {
    const t = axisOrder(spec).map(k => Math.max(6, (+spec.dims[k] || 20) * scale));
    const want = spec.color ? lab(hex(spec.color)) : null;
    const round = { ball: 1, cone: 1, lollipop: 1, disc: 1, dome: 1, cylinder: 1, rounded: 1, stick: 1 }[spec.shape];
    const column = { cylinder: 1, rounded: 1, stick: 1 }[spec.shape];
    const out = [];
    for (const item of inv) {
      if (item.unit_cost_usd > budgetLeft) continue;
      const c = [...item.dimensions_mm].sort((a, b) => b - a);
      let colour = 0;
      if (want) { const h = lab(hex(item.color)); colour = Math.min(1, Math.hypot(h[0] - want[0], h[1] - want[1], h[2] - want[2]) / 100); }
      const base = .7 * shapeMiss(item, spec.shape) + 1.5 * colour;
      let best = null;
      const ax = AXIAL[spec.shape] ? candyAxis(item) : -1, single = { cone: 1, dome: 1, ellipsoid: 1, lollipop: 1, gem: 1 }[meshOf(item)];
      for (const perm of PERMS) {
        if (ax >= 0 && perm[0] !== ax) continue;  // the candy's own axis lies along the part's axis
        const e = perm.map(k => c[k]);  // candy extent along the target's 1st, 2nd, 3rd longest axis
        // Round parts never become grids (iteration 4: a 2x2x3 block of marshmallows read as "a jetpack
        // with four tanks", 8 jawbreakers as "a toy tank"). Balls, cones, discs: one candy. Cylinders and
        // rounded bodies and sticks may only stack into a single column along their main axis.
        // Cones, domes, balls, lollipops and gems never repeat at all: a grid of them reads as a heap.
        const n = e.map((v, j) => (!round || (column && j === 0)) && !single ? Math.max(1, Math.min(6, Math.round(t[j] / v))) : 1);
        let N = n[0] * n[1] * n[2];
        while (N > MAXN || N * item.unit_cost_usd > budgetLeft) { const j = n.indexOf(Math.max(...n)); if (n[j] === 1) break; n[j]--; N = n[0] * n[1] * n[2]; }
        if (N * item.unit_cost_usd > budgetLeft) continue;
        const size = [1, .85, .75].reduce((s, w, j) => s + w * Math.abs(Math.log(n[j] * e[j] / t[j])), 0);
        const err = size + base + PER_COPY * (N - 1);
        if (!best || err < best.err) best = { item, e, n, N, err };
      }
      if (best) out.push(best);
    }
    return out.sort((a, b) => a.err - b.err);
  }
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function overlaps(a, b, tol) { return a.p.every((x, i) => Math.abs(x - b.p[i]) < (a.d[i] + b.d[i]) / 2 - tol); }

  // Candies come in fixed sizes, so the plan's overall scale is free: each seed tries one of
  // SCALES (seed 0..4 greedy, later seeds also sample among the closest candies for variety).
  const SCALES = [1, .8, 1.25, 1.55, 1.9];
  // T3: a genome = {scale, jit:{key:factor}, rank:{key:int}} fully determines an assembly (key = the part's
  // [dims, shape, color], so mirrored parts share one entry and stay mirrored). assemble() returns the genome it
  // used; mutate() perturbs one; passing it back reproduces the build, so evolution acts on the template instance.
  function assemble(plan, seed = 0, budget = 30, genome = null) {
    const scale = genome ? genome.scale : SCALES[seed % SCALES.length], used = { scale, jit: {}, rank: {} };
    const L = window.candyLab, inv = L.inventory, rand = rng(seed * 7919 + 17), groups = [], map = new Map(), same = new Map();
    let err = 0, dropped = 0, spent = 0;
    plan.parts.forEach((spec, i) => {
      const parentIdx = i === 0 ? -1 : map.get(spec.parent);
      if (i > 0 && parentIdx === undefined) { dropped++; return; }
      const key = JSON.stringify([spec.dims, spec.shape, spec.color]), jf = genome ? (genome.jit[key] ?? 1) : 1;
      if (jf !== 1) spec = { ...spec, dims: spec.dims.map(v => v * jf) };
      used.jit[key] = jf;
      let list = candidates(inv, spec, budget - spent, scale);
      if (same.has(key)) list = [same.get(key), ...list];  // symmetric parts share a candy
      else if (genome) { const k = Math.min(genome.rank[key] || 0, list.length - 1); used.rank[key] = k; if (k > 0) list = [list[k], ...list]; }
      else if (seed >= SCALES.length) { const top = list.slice(0, 8); const w = top.map(c => Math.exp(-(c.err - top[0].err) / .25)); let r = rand() * w.reduce((a, b) => a + b, 0); const k = w.findIndex(x => (r -= x) <= 0); used.rank[key] = Math.max(0, k); list = [top[Math.max(0, k)], ...list]; }
      const order = axisOrder(spec);
      for (const c of list.filter(Boolean).slice(0, 10)) {
        if (c.N * c.item.unit_cost_usd > budget - spent) continue;
        const d = [0, 0, 0], one = [0, 0, 0], cnt = [1, 1, 1];
        order.forEach((ax, j) => { one[ax] = c.e[j]; cnt[ax] = c.n[j]; d[ax] = c.e[j] * c.n[j]; });
        let p = [0, 0, 0];
        if (i > 0) {
          const a = groups[parentIdx], f = String(spec.face || "+z"), axis = AX[f[1]] ?? 2, sign = f[0] === "-" ? -1 : 1;
          const others = [0, 1, 2].filter(k => k !== axis), at = spec.at || [0, 0];
          p = [...a.p]; p[axis] += sign * (a.d[axis] + d[axis]) / 2;
          others.forEach((k, j) => {
            const room = Math.max(0, (a.d[k] + d[k]) / 2 - 3);  // keep >= 3 mm of glue contact
            p[k] += Math.max(-room, Math.min(room, (+at[j] || 0) * a.d[k] / 2));
          });
        }
        const fa = String(spec.face || "+z");
        const g = { item: c.item, d, p, one, cnt, parent: parentIdx, what: spec.what, axis: i === 0 ? 0 : (AX[fa[1]] ?? 2), sign: fa[0] === "-" ? -1 : 1 };
        if (groups.some((b, j) => j !== parentIdx && overlaps(b, g, 1.5))) continue;
        map.set(i, groups.length); groups.push(g); same.set(key, c); err += c.err; spent += c.N * c.item.unit_cost_usd; break;
      }
      if (!map.has(i)) dropped++;
    });
    // Expand each group into its copies (grid inside the group's box); a composite's copies glue to its first copy.
    const parts = [], firstOf = [];
    for (const g of groups) {
      const first = parts.length; firstOf.push(first);
      for (let a = 0; a < g.cnt[0]; a++) for (let b = 0; b < g.cnt[1]; b++) for (let c = 0; c < g.cnt[2]; c++) {
        const p = [a, b, c].map((k, ax) => g.p[ax] - g.d[ax] / 2 + g.one[ax] * (k + .5));
        const root = parts.length === first;
        parts.push({ item: g.item, d: [...g.one], p, parent: root ? (g.parent < 0 ? -1 : firstOf[g.parent]) : first, what: g.what,
          axis: root ? g.axis : 2, sign: root ? g.sign : 1, contact: null });
      }
    }
    return { parts, genome: used, groups: groups.length, dropped, scale, err: groups.length ? err / groups.length : 9, cost: L.cost(parts, L.defaults.R) };
  }
  // Two front 3/4 views from above: the camera sits at -(sin az, cos az) horizontally, so az in
  // (pi, 2pi) sees the plan's front (+x). (Before iteration 4 the lab renderer painted far faces
  // over near ones, so the old .65 / 2.25 views looked like mirrored front views from below.)
  function montage(parts, size = 384, views = [[Math.PI + .65, .5], [Math.PI + 2.25, .08]]) {
    const c = document.createElement("canvas"); c.width = size * views.length; c.height = size; const x = c.getContext("2d");
    views.forEach(([az, el], i) => x.drawImage(window.candyLab.render(parts, az, el, size), i * size, 0));
    return c.toDataURL("image/png");
  }
  // Best `keep` distinct candidates over `n` variants (seeds), ranked by parts dropped then mean mismatch,
  // in the lab's candidate format. `template` is a parsed assets/templates/<slug>.json.
  function build(template, n = 24, keep = 3, budget = 30, family = template.name) {
    const all = [];
    for (let s = 0; s < n; s++) all.push(assemble(template, s, budget));
    all.sort((x, y) => x.dropped - y.dropped || x.err - y.err);
    const out = [], seen = new Set();
    for (const r of all) {
      const sig = r.parts.map(p => p.item.id).join(",");
      if (seen.has(sig) || !r.parts.length) continue;
      seen.add(sig);
      out.push({ family, parts: r.parts, genome: r.genome, failed: r.dropped, cost: r.cost, err: r.err, scale: r.scale,
        minutes: 2 + 1.25 * (r.parts.length - 1) + .35 * r.parts.filter(p => p.axis === 2 && p.sign < 0).length });
      if (out.length === keep) break;
    }
    return out;
  }
  // Child genome: overall scale +-10% (kept in .7-2.1x), each distinct part size jittered up to 15% (cumulative
  // .75-1.3x) with p .4, each candy swapped for another of its top 5 fits with p .2. Colours are never changed.
  function mutate(g, r = Math.random) {
    const c = { scale: Math.min(2.1, Math.max(.7, g.scale * (1 + (r() * .2 - .1)))), jit: { ...g.jit }, rank: { ...g.rank } };
    for (const k of Object.keys(c.jit)) if (r() < .4) c.jit[k] = Math.min(1.3, Math.max(.75, c.jit[k] * (1 + (r() * .3 - .15))));
    for (const k of Object.keys(c.jit)) if (r() < .2) c.rank[k] = Math.floor(r() * 5);
    return c;
  }
  window.templateEngine = { assemble, build, montage, mutate };
  window.recogAssemble = window.templateEngine;  // alias for recog/author.py
})();
