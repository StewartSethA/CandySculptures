# Recognizability loop: brief for the iterating agent (Sonnet by default, on manticore)

You are one iteration of a loop run by `recog/loop.sh`. You start with no memory:
read this file, `recog/IDEAS.md` (the idea tree: what to try, in what order, how to test
it, how to spend little quota), `recog/PROGRESS.md` (newest entry first), `AGENTS.md` and
`coordination/jaden.md`, then do ONE focused improvement, measure it, log it, land it, exit.

Since 2026-12-03 evening the iterating agent is Sonnet, to spare Jaden's usage quota. You
are not expected to invent the research direction: `IDEAS.md` holds a worked-out tree.
Your job is to carry out one leaf carefully, measure it honestly and write down what
happened so the next iteration (which remembers nothing) can build on it.

## Goal (Jaden's, 2026-12-03)
Generated candy sculptures should "actually look like something" to brief blind spot-checks by Sol (OpenAI gpt-5.6-sol via
opencode, on manticore). Pass bar: on renders the system makes for a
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
has Sol name the renders blind. You get only the aggregate score, appended
to `recog/VALIDATION.log`. **Do not try to find, guess-list, or special-case the
held-out names**; do not read anything under `~/candy-heldout/`. Improve the
general method. Overfitting to the 15 families shows up as a gap between your
own spot-check and VALIDATION.log.

## Your own measurement
`rating/spotcheck.py make EXPORT.json ratings/spotcheck/NAME --per-family 2`, then
`bash recog/solcheck.sh ratings/spotcheck/NAME` (Sol via opencode, blind: it gets only
PNGs + families list, answers open-then-pick, then the script scores). Use >= 30
renders; Sol is the judge of record (Jaden). Do not use Claude subagents as checkers.
Record numbers in PROGRESS.md.

## Levers you may pull (Jaden approved 2026-12-03)
- Templates (`blueprints.js`), a per-part size factor relative to its parent,
  material-selection weights (`T.materialSelection`: sizeWeight up, rarityWeight
  and explore down), camera/render choices for the spot-check renders.
- **Bigger candy budget** for hard objects.
- **More candies** in the catalog, e.g. candy canes, licorice ropes, gumdrops,
  marshmallows, wafer sticks, pretzel rods: APPEND new items with new IDs to
  `assets/candy/catalog.json`; never renumber or edit existing items (votes key on IDs).
- **Anything in the repo is open** (Jaden, 2026-12-03; see "Who owns what" in
  AGENTS.md): you may change Seth's engine, grammars, renderer, catalog and UI
  directly, not just through opt-in hooks. Hard rules: votes/pool data and
  existing catalog IDs are append-only; keep the GitHub Pages demo working;
  log edits to Seth's files in `coordination/jaden.md`.

## Every iteration, in order
0. `git status`. Uncommitted changes under `recog/` with no PROGRESS.md entry mean the last
   iteration was cut off (usually by the usage limit). Finish THAT work first: check it
   runs, measure it, log it, land it. Do not start a new leaf on top of it.
1. `git fetch && git merge origin/main` on branch `jaden` (on conflict keep Seth's
   version and re-apply ours). Note anything new from Seth in PROGRESS.md.
2. Pick one leaf from `recog/IDEAS.md` by its rules. Make it. Measure it the way the
   leaf says (spot-check, >= 30 renders unless the leaf says otherwise). If `render.py`
   exits 75 ("QUOTA"), stop there: score nothing, log what was finished, exit.
3. Prepend to `recog/PROGRESS.md`: date, leaf id, change, numbers (open / forced, per family
   worst 3), what you learned, what the next iteration should try. Mark the leaf in
   `recog/IDEAS.md` (kept / reverted / partial, with numbers) and add any new leaves.
4. Commit small, push `jaden`, `gh pr create` + `gh pr merge --merge`, fast-forward
   `jaden` to main. Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`
   (or the model you actually are).
5. If your own spot-check is >= 50% open AND the last VALIDATION.log line says PASS,
   write `recog/DONE` with a summary. Then exit.

Keep iterations short (well under an hour). Do not poll or sleep waiting for things.
