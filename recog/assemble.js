// Plan -> candy sculpture assembler for recog/render.py (Jaden's). Runs inside browser.html?recog
// and uses the lab's own catalog and renderer (window.candyLab, a COORD(jaden) hook in browser-engine.js).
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
      box: m === "box" ? 0 : m === "rounded" ? .35 : 1,
      rounded: m === "rounded" || m === "ellipsoid" ? 0 : m === "box" ? .4 : .6,
      cylinder: m === "cylinder" || m === "frustum" ? 0 : k === "tube" || k === "twist-roll" ? .2 : .8,
      disc: k === "disc" || k === "cup" || (m === "cylinder" && d[2] < .5 * d[0]) ? 0 : .8,
      ball: m === "ellipsoid" || k === "sphere" ? (d[2] > .7 * d[0] ? 0 : .3) : m === "lollipop" ? .6 : 1,
      cone: m === "cone" ? 0 : m === "frustum" || m === "gem" ? .4 : 1,
      lollipop: m === "lollipop" ? 0 : 1,
      stick: m === "lollipop" ? .4 : (d[1] < .3 * d[0] ? 0 : .7),
      sheet: m === "box" && d[2] < .15 * d[1] ? 0 : d[2] < .3 * d[1] ? .4 : 1,
    }[shape];
    return ok ?? 0;
  }
  function candidates(inv, spec, budgetLeft, scale) {
    const t = [...spec.dims].map(v => Math.max(6, (+v || 20) * scale)).sort((a, b) => b - a);
    const want = spec.color ? lab(hex(spec.color)) : null;
    return inv.filter(i => i.unit_cost_usd <= budgetLeft).map(item => {
      const c = [...item.dimensions_mm].sort((a, b) => b - a);
      const size = [1, .85, .75].reduce((s, w, j) => s + w * Math.abs(Math.log(c[j] / t[j])), 0);
      let colour = 0;
      if (want) { const h = lab(hex(item.color)); colour = Math.min(1, Math.hypot(h[0] - want[0], h[1] - want[1], h[2] - want[2]) / 100); }
      return { item, err: size + .7 * shapeMiss(item, spec.shape) + 1.5 * colour };
    }).sort((a, b) => a.err - b.err);
  }
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function overlaps(a, b, tol) { return a.p.every((x, i) => Math.abs(x - b.p[i]) < (a.d[i] + b.d[i]) / 2 - tol); }

  // Candies come in fixed sizes, so the plan's overall scale is free: each seed tries one of
  // SCALES (seed 0..4 greedy, later seeds also sample among the closest candies for variety).
  const SCALES = [1, .8, 1.25, 1.55, 1.9];
  function assemble(plan, seed = 0, budget = 30) {
    const scale = SCALES[seed % SCALES.length];
    const L = window.candyLab, inv = L.inventory, rand = rng(seed * 7919 + 17), parts = [], map = new Map(), same = new Map();
    let err = 0, dropped = 0, spent = 0;
    plan.parts.forEach((spec, i) => {
      const parentIdx = i === 0 ? -1 : map.get(spec.parent);
      if (i > 0 && parentIdx === undefined) { dropped++; return; }
      const key = JSON.stringify([spec.dims, spec.shape, spec.color]);
      let list = candidates(inv, spec, budget - spent, scale);
      if (same.has(key)) list = [list.find(c => c.item.id === same.get(key)) || list[0], ...list];  // symmetric parts share a candy
      else if (seed >= SCALES.length) { const top = list.slice(0, 8); const w = top.map(c => Math.exp(-(c.err - top[0].err) / .25)); let r = rand() * w.reduce((a, b) => a + b, 0); const k = w.findIndex(x => (r -= x) <= 0); list = [top[Math.max(0, k)], ...list]; }
      const order = [0, 1, 2].sort((a, b) => spec.dims[b] - spec.dims[a]);
      for (const c of list.slice(0, 10)) {
        const s = [...c.item.dimensions_mm].sort((a, b) => b - a), d = [0, 0, 0];
        order.forEach((ax, j) => d[ax] = s[j]);
        let p = [0, 0, 0];
        if (i > 0) {
          const a = parts[parentIdx], f = String(spec.face || "+z"), axis = AX[f[1]] ?? 2, sign = f[0] === "-" ? -1 : 1;
          const others = [0, 1, 2].filter(k => k !== axis), at = spec.at || [0, 0];
          p = [...a.p]; p[axis] += sign * (a.d[axis] + d[axis]) / 2;
          others.forEach((k, j) => {
            const room = Math.max(0, (a.d[k] + d[k]) / 2 - 3);  // keep >= 3 mm of glue contact
            p[k] += Math.max(-room, Math.min(room, (+at[j] || 0) * a.d[k] / 2));
          });
        }
        const part = { item: c.item, d, p, parent: parentIdx, what: spec.what };
        if (parts.some((b, j) => j !== parentIdx && overlaps(b, part, 1.5))) continue;
        map.set(i, parts.length); parts.push(part); same.set(key, c.item.id); err += c.err; spent += c.item.unit_cost_usd; break;
      }
      if (!map.has(i)) dropped++;
    });
    return { parts, dropped, scale, err: parts.length ? err / parts.length : 9, cost: L.cost(parts, L.defaults.R) };
  }
  function montage(parts, size = 384, views = [[.65, .43], [2.25, .43]]) {
    const c = document.createElement("canvas"); c.width = size * views.length; c.height = size; const x = c.getContext("2d");
    views.forEach(([az, el], i) => x.drawImage(window.candyLab.render(parts, az, el, size), i * size, 0));
    return c.toDataURL("image/png");
  }
  window.recogAssemble = { assemble, montage };
})();
