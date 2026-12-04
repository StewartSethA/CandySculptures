# Recognizability loop: brief for the iterating agent (Opus, on manticore)

You are one iteration of a loop run by `recog/loop.sh`. You start with no memory:
read this file, `recog/PROGRESS.md` (newest entry first), `AGENTS.md` and
`coordination/jaden.md`, then do ONE focused improvement, measure it, log it, land it, exit.

## Goal (Jaden's, 2026-12-03)
Generated candy sculptures should "actually look like something" to brief blind
spot-checks by Sonnet ("Sol") agents. Pass bar: on renders the system makes for a
name, a blind checker names the object unprompted (open answer) at least **50%**
of the time, both on the 15 training families and on held-out names (below).
Baseline 2026-12-03: 7% open, 13% forced choice (see `ratings/spotcheck/`).

## What the system must provide (the interface the validator calls)
`python recog/render.py OUTDIR NAME [NAME ...]` must write `OUTDIR/<slug>-<k>.png`
(k = 1..3; slug = name lowercased, spaces to `-`): the system's best candy sculptures
for each NAME, rendered by the lab's renderer (Seth's meshes). It must work for
**any noun phrase**, not just the 15 families: e.g. by having a planner (an LLM call
via `claude -p --model sonnet`, or a library of part templates) turn a name into a
template in the `grammars` tuple format `[parent, axis, sign, offset, role(, size)]`,
then generating with the lab engine headless (Playwright Chromium on this box; see
the scratch helpers described in `coordination/jaden.md` if any, or write your own).
Until render.py exists and works, building it IS the next improvement.

## Held-out validation (you never see it)
Every few iterations the loop runs a validator you cannot read. It calls render.py
on secret held-out names (different everyday objects, not the 15 families) and
has Sol agents name the renders blind. You get only the aggregate score, appended
to `recog/VALIDATION.log`. **Do not try to find, guess-list, or special-case the
held-out names**; do not read anything under `~/candy-heldout/`. Improve the
general method. Overfitting to the 15 families shows up as a gap between your
own spot-check and VALIDATION.log.

## Your own measurement
`rating/spotcheck.py` (make / score) plus blind Sonnet subagents (Agent tool,
model sonnet): give each checker only PNGs + families.txt, never key.json; open
answer first, then pick. Use >= 30 renders. Record numbers in PROGRESS.md.

## Levers you may pull (Jaden approved 2026-12-03)
- Templates (`blueprints.js`), a per-part size factor relative to its parent,
  material-selection weights (`T.materialSelection`: sizeWeight up, rarityWeight
  and explore down), camera/render choices for the spot-check renders.
- **Bigger candy budget** for hard objects.
- **More candies** in the catalog, e.g. candy canes, licorice ropes, gumdrops,
  marshmallows, wafer sticks, pretzel rods: APPEND new items with new IDs to
  `assets/candy/catalog.json`; never renumber or edit existing items (votes key on IDs).
- Seth owns `browser-engine.js`, `browser.html`, `index.html`, `assets/`. Jaden
  has OK'd changes needed for this goal, under the AGENTS.md rules: prefer new
  files and opt-in hooks (`?blueprints` style) over rewriting his code; mark every
  edit in his files `// COORD(jaden)`; list it in `coordination/jaden.md`; never
  change his default behaviour without a flag unless it is clearly a fix.

## Every iteration, in order
1. `git fetch && git merge origin/main` on branch `jaden` (on conflict keep Seth's
   version and re-apply ours). Note anything new from Seth in PROGRESS.md.
2. Pick one change. Make it. Measure it (spot-check, >= 30 renders).
3. Prepend to `recog/PROGRESS.md`: date, change, numbers (open / forced, per family
   worst 3), what you learned, what the next iteration should try.
4. Commit small, push `jaden`, `gh pr create` + `gh pr merge --merge`, fast-forward
   `jaden` to main. Commit trailer: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
5. If your own spot-check is >= 50% open AND the last VALIDATION.log line says PASS,
   write `recog/DONE` with a summary. Then exit.

Keep iterations short (well under an hour). Do not poll or sleep waiting for things.
