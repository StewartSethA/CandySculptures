# Jaden's notes

Only Jaden and his agent edit this file. Rules are in `/AGENTS.md`.

## In progress

- `recog/hitl_e2e.py` (iteration 6): headless closed-loop proof of the rating setup with a simulated rater and temp data; all steps PASS (see recog/PROGRESS.md). No shared files touched.
- Recognizability loop (`recog/`, see `recog/PROGRAM.md`, log in `recog/PROGRESS.md`).
  `recog/render.py OUTDIR NAME...` turns any noun into candy renders: a Sonnet planner writes a part
  plan (sizes in mm, faces, colours), `recog/assemble.js` picks the closest catalog candies and places
  them, the lab's renderer draws them. `recog/spot.py` builds blind spot-check sets from it.
  Since iteration 3 a part can be a composite (grid of up to 12 copies of one candy) when no single candy
  is big enough; `recog/solcheck.sh` is two-stage (open answers before Sol sees the families list).
  Since iteration 5 round parts never become grids (balls, cones, domes: one candy; cylinders, rounded
  bodies, sticks: one column), cones/cylinders/discs/domes stand on their odd axis, and the catalog has
  big round pieces in many colours (see below).
  Since iteration 6 render.py runs a vision self-critique: Sonnet names the best render blind, a critic
  that knows the name revises the plan when the blind answer misses (up to 2 revisions, `--rounds`).
  Only files under `recog/` changed; about 2-3 extra Sonnet calls per name.
  **Seth, heads-up (2026-12-04): three changes to selection in `browser-engine.js`, one-object runs only.**
  When every candidate in a batch has the same family (a template object such as "teapot"), the per-label
  survivor caps, the label-concentration failures and the inheritance cut on diversity failure are skipped.
  They made a teapot run keep at most one teapot-looking survivor and drove inheritance to 0 by generation 5.
  Mixed-object runs are unchanged. Each touch is marked COORD(jaden); `singleObject()` is the switch.
  **Direction change, 2026-12-03 late evening (Jaden):** no LLM when a sculpture is made. `recog/author.py`
  (offline, LLM) writes static templates to `assets/templates/`; `recog/render.py` builds from them with no
  model call. Next the loop moves that template engine into the lab's own generator (leaves T1, T2 in
  `recog/IDEAS.md`), so the Pages site and the rating game get these sculptures.
  From 2026-12-03 evening the loop agent is Sonnet (was Opus) and works from the idea tree in
  `recog/IDEAS.md`; it may add part meshes (prism, ring, hook) and tilted parts to the engine,
  each behind a COORD(jaden) line as before.

- Human-in-the-loop judging, see "Being built right now" in `AGENTS.md`: live link from the lab to the rating server, a learned judge trained on the votes, its score fed back into E, and uncertainty-driven pair choice.

## Handoff (recognizability, 2026-12-03 evening)

- Spot-check: `python rating/spotcheck.py make EXPORT.json ratings/spotcheck/NAME --per-family 2`, give two
  fresh subagents half the PNGs each plus families.txt (never key.json); they write answers-*.json; then
  `spotcheck.py score`. Baseline v4: 7% named / 13% forced choice. With `?blueprints`: 7% / 23%.
- Blocker: one absolute size per role (see the AGENTS.md recognizability section). Proposed a per-entry
  size factor in Seth's generate(); waiting on Seth, or Jaden's OK, before touching it.
- A tighter-size rules run (sizeWeight .7, rarityWeight .15, explore .03) was generated but not
  spot-checked; one look showed legs still as big as the body.

## Handoff (end of session 2026-12-03)

- Everything is merged; `jaden` and `main` level. Rating server runs on
  manticore at http://100.69.177.68:8765 (`.venv/bin/python rating/server.py --host 100.69.177.68`).
- Open problem, Jaden's priority: recognizability. Plan and success criterion
  are in `AGENTS.md` under "Next, and it overlaps with Seth's core work".
  Next concrete step is item 2 there (the blind spot-check script).
- Not yet tested end to end: a CLIP-judged lab run with the learned judge
  steering (needs a real browser with WebGPU, or the lab's wasm backend).
- The rating game does not draw Seth's morphology meshes yet.

- `recog/assemble.js` moved to `template-engine.js` at the repo root (Jaden's, new file, recog iteration 2); not yet loaded by any page.

## Landed on `jaden`, not yet on `main`

- Nothing. The coordination files went to `main` in PR #1 on 2026-12-03.

## Shared files I touched

- `browser-engine.js` (2026-12-03, recog T2): four `COORD(jaden)` touches. Loads `template-engine.js` + `assets/templates/*` at start; `categories` includes template families; `generate()` builds from a template when the family has one; template candidates use `templateEngine.montage` for `x.image`; `window.candyLab` now always set (was `?recog` only) and has `results`. **Default demo behaviour changed**: the 15 original families now build from templates. `?notemplates` gives the old grammar path.

- `browser-engine.js`: an `import` line and two `humanLink` calls, marked `COORD(jaden)` (2026-12-03).
- `browser-engine.js`: one last line, `window.candyLab={render,...}` only when the URL has `?recog`,
  marked `COORD(jaden)`. Read-only handle so `recog/render.py` can draw with the lab's renderer and
  catalog in headless Chromium. Default lab unchanged (2026-12-03).
- `assets/candy/catalog.json`: APPENDED 85 unwrapped building pieces c383-c467 (candy sticks, Pocky,
  licorice laces, pretzel rods, unrolled fruit leather and Airheads sheets, sour belts, licorice wheels,
  Oreos, chocolate coins, marshmallows, gumballs, gumdrops, cones) with their own flavour colours, plus
  `assets/candy/c383.svg`..`c467.svg`. Existing items untouched. Made by `recog/add_candies.py`. Default
  behaviour change: the lab's evolution pool now includes them too (all use existing morphology kinds)
  (2026-12-03, recog iteration 2).
- `browser-engine.js` `render()`: **bug fix, changes default lab renders.** Faces were painted
  near-first (`faces.sort((a,b)=>a.depth-b.depth)`), so far faces covered near ones and every render
  looked like a mirrored view from below. Now far-first. Seth: with correct depth, the lab's `montage`
  azimuths .65 / 2.25 look at a sculpture's -x side from above; if your grammars treat +x as front, use
  pi+.65 / pi+2.25 (recog/assemble.js does). Silhouette/CLIP inputs change accordingly (2026-12-03, recog iteration 4).
- `assets/candy/catalog.json`: APPENDED 56 big round pieces c468-c523 (3-inch jawbreakers 76 mm, large
  foil chocolate eggs 140x100x100, giant foil Kisses 95x90x90, candy-melt domes 140x140x65 and 75x75x38,
  candy tubs 120x100x100), each in 8-10 colours, plus their SVGs; existing items untouched; made by
  `recog/add_candies.py`. Default behaviour change: the lab's pool includes them (2026-12-03, recog iteration 5).
- `browser-engine.js` `partMesh()`: new mesh `dome` (half ball, flat side down along the shortest axis),
  one line marked `COORD(jaden)`, used only by the new dome candies (2026-12-03, recog iteration 5).
- `browser-engine.js` `generate()`: template candidates carry `genome`; with a template parent the child is built from `mutate(parent.genome)` (one COORD(jaden) line, 2026-12-03, recog iteration 4). Changes evolution of template families only.
- `browser.html`, `index.html`: one `<script src="ads.js">` line at the end of each (2026-12-03).
- `README.md`: added a "Human rating UI" section at the end (2026-12-03).
- `.gitignore`: dropped `index.html` (now tracked on `main`), added `ratings/runs/`.

## Questions and notes for Seth

- `rating/server.py` reads the browser lab Export file (`results[]` with
  `parts[].item`, `d`, `p`, `family`, `generation`, `winner`, `score`,
  `visual.guess`, `cost`, `minutes`). If those names change, only
  `load_sculptures()` there needs to follow; collected votes stay valid.
- `run.py` overwrites the tracked `index.html` when it runs. I took
  `index.html` out of `.gitignore` so that shows up in `git status`.

## Sync log

- 2026-12-03: branched from `main` at `0e94f5a`. `run.py` reproduces the
  four audit scores in `RULESETS.md` on a clean checkout.
- 2026-12-03: PR #1 merged; `jaden` and `main` are level at `43e2ba4`.
- 2026-12-03: merged `main` at `ae7186e` (browser lab, 382-item catalog, CLIP blind judge).

- 2026-12-03 (recog iter 5): `rating/server.py` `State.pair` now pairs two candidates of the same intended family (T4). Restart the server to pick it up.

- 2026-12-03 iter 8: `rating/server.py` `State.pair` now asks 80% near-50% pairs once the judge is active (H4). Restart server to apply.

## 2026-12-03 recog iteration 9
- Added `recog/h2_proxies.py` (read-only). On the 66 real votes the learned judge is at chance (0.56, interval 0.44 to 0.67) and the lab
  score/CLIP cannot be checked (not stored in the pool). Shared files touched: none.
