# Recognizability loop: idea tree (Jaden's supervising agent; rewritten 2026-12-03 late evening)

`PROGRAM.md` says how an iteration runs and what the goal is. This file says WHAT to try.
It is a living tree: tick leaves off, write the result on the leaf, add leaves you
discover, never delete one.

## How to use this file
1. Take the first unticked leaf in "Order of play". Take another only if the newest
   evidence clearly points there, and say why in PROGRESS.md.
2. One leaf per iteration. Each leaf names its hypothesis, the change, the test and its
   cost. Do the test it names; do not invent a bigger one. A leaf marked "may take 2
   iterations" may be landed half done if what is landed works and is marked `[~]`.
3. Mark the leaf in place afterwards: `[x] kept: <numbers>`, `[-] reverted: <why>` or
   `[~] partial: <what is left>`, with the iteration number.
4. Keep or revert rule. One name is 7 points on a 30-render set, so small moves are
   noise. Keep a change when the combined 60 renders (families + dev) do not go down AND
   its target objects visibly improved in a montage you looked at. Otherwise revert and
   record why. Never stack a second change on an unmeasured first one.
5. Quota. Rendering (`render.py`, `spot.py`) and Sol cost no Claude quota: measure
   freely. `author.py` costs about 3 to 7 Sonnet calls per name: try an authoring idea on
   the 4 to 6 names it targets, re-author all 30 at most once per iteration, and never
   re-author just to see if the dice roll better.

## State of play
- **The direction changed** (see PROGRAM.md): no LLM when a sculpture is made. The old
  `recog/render.py` was split: `recog/author.py` is the offline LLM tool that writes
  templates; `recog/render.py` builds from `assets/templates/<slug>.json` with no model
  call (5 seconds for 3 names). 30 templates are checked in: the final plans of
  iteration 6 (15 families + 15 dev objects). Rendering them reproduces iteration 6's
  PNGs byte for byte.
- **The lab does not use any of this yet.** `browser-engine.js` still generates from its
  `grammars` tuples; `template-engine.js` (was `recog/assemble.js`) is reached only through render.py's headless `?recog` page. The
  rating game still shows the old piles. Closing that gap (leaves T1 to T3) is the main job.
- Numbers so far (Sol, open answer): families 83%, dev 73% on the iteration 6 plans. Ten
  of those 30 plans were only half critiqued (the usage limit cut the critic off).
- Dev misses are partly scoring: Sol said "lidded mug" (coffee mug), "Christmas tree"
  (pine tree), "lighthouse" (tower), all counted as misses by the substring scorer. Real
  misses: bicycle ("exercise bike"), teapot ("blue submarine"), one dog ("horse"),
  abstract sculpture (cannot be named; caps families at 93%).
- What the real misses look like: bicycle wheels are fat discs facing the wrong way and
  no diagonal frame exists; the teapot spout is a level cylinder and its handle a square
  bracket of three sticks; the mug is cropped by the frame and has a lid; the house roof
  is one flat sheet. So templates cannot yet say tilted, triangular, ring or hook shapes.
- Human votes: 66 so far, mostly between two unrecognizable piles, so they say little yet.

## Order of play
T0, T1, T2, T4, HE, H3, H4, H1, H2, T3, then M2+M3, D1, A2, C2, B2+B3, A1, D2, C1, B1, B4, A3, A4, E1, L1, M1, M4.
**Jaden, 2026-12-03 22:00: build the full working human-in-the-loop setup first.** That is the T and H
leaves in the order above; everything after "then" waits until HE passes.
Reorder only with a reason.

## T. Get it into the lab (the point of the whole loop)
- [x] **T0 baseline under the new rule.** (iteration 1 kept: 80% / 80% open, 100% forced; dirs `ratings/spotcheck/recog-t0*`) `spot.py` on the 15 families and the 15 dev
  names from `assets/templates`, Sol on both. Should match iteration 6 (83% / 73%) within
  Sol's noise. Zero Claude calls. Record it as the line every later change is compared to.
- [x] **T1 a template engine module the lab can load** (iteration 2 kept: `template-engine.js` + `assets/templates/index.json`; render.py and author.py use it; PNGs of teapot, dog, bicycle, house byte-identical to T0. Not yet loaded by browser.html: that is T2). Move the
  assembler out of `recog/` into a plain browser module at the repo root (say
  `template-engine.js`) plus `assets/templates/index.json` listing the templates. It must
  return candidates in the lab's OWN candidate format (read how `browser-engine.js`
  builds, renders, scores and exports a candidate, around its `grammars[family]` use), so
  rendering, scoring, Export and `human-link.js` work on them unchanged. `recog/assemble.js`
  becomes a thin wrapper or goes away. Test: a headless script loads `browser.html`,
  builds every template through the module, and the PNGs equal T0's.
- [x] **T2 the lab generates from templates** (iteration 3 kept: lab `generate()` builds from templates, render.py drives the Generate button; Sol 80% families / 67% dev open, 44/60 vs T0 48/60, noise; `?notemplates` restores the old path) (may take 2 iterations). When the chosen
  family has a template, the lab's normal generate step builds candidates with the
  template engine instead of the `grammars` tuples; the family picker lists every
  template; families without one behave exactly as before. One `COORD(jaden)` line per
  touch in Seth's file. Then change `recog/render.py` to drive that same step (what the
  Generate button runs), not a private call. Tests: no console errors on load; in a
  headless lab choose "teapot", generate, and the best candidate is the teapot; Sol
  numbers on both sets not below T0. After this the Pages site makes these objects.
- [x] **T3 evolution that keeps the object.** (iteration 4 kept: genome + `mutate` in template-engine.js, `recog/evo_test.py`; Sol open 70% g0 -> 90% last gen, mismatch 1.11 -> 0.87, 39-48/48 distinct; colour mutation not done) The lab evolves candidates over
  generations. For template candidates the mutations act on the template instance:
  overall scale, per-part size jitter up to 15%, swapping a candy for another of its
  top-5 fits, mirrored parts stay mirrored, colours only within a small Lab distance.
  Test: Sol naming at generation 0 versus the last generation (must not drop), the lab
  score rising, and candidates differing (count distinct candy sets).
- [x] **T4 into the rating game.** (iteration 5 kept: `State.pair` draws the opponent from the same family, 300/300 same-family in a synthetic test; live GPU run untested) Template runs flow through `human-link.js` to the
  rating server (read `rating/README.md`; pool and votes are append-only), and the game
  pairs two candidates of the SAME object, so a pick means "the better teapot".

## H. Human picks as ground truth (Jaden: ground truth, not one more criterion)
"Full working" means all of this, in the lab opened through the rating server
(`http://100.69.177.68:8765/browser.html`): Jaden picks an object that has a template, the
lab generates recognizable candidates with no LLM (T1, T2); they stream to the rating game
while the run evolves, and the game pairs candidates of the same object (T4); each pick is
saved; the learned judge refits as picks arrive; among candidates that pass the
recognizability floor the judge's score steers which ones the lab keeps and breeds (H3);
the game asks about the pairs the judge is least sure of (H4). Parts of this exist
(`rating/server.py`, `human-link.js`, `rating/judge.py`); read them and `rating/README.md`
first, reuse them, and find out by running them what really works.
- [x] **HE closed-loop proof with a simulated rater** (2026-12-04: SUPERSEDED by `recog/hitl_live.py`, the lab's real CLIP loop: 5/5 seeds after three selection/refit fixes, see PROGRESS.md. The note below overstated it.) (iteration 6 kept: `recog/hitl_e2e.py` ALL PASS, judge 78% held-out / 90% on fresh, judge-steered +147% vs control; step 4 re-implements the evolution loop in the page because the lab's loop needs CLIP) A headless
  script `recog/hitl_e2e.py`: start the rating server on a spare port with TEMPORARY
  votes and pool files (never the real `ratings/` data); open the lab through it; generate
  template candidates for one object and see them arrive in the pool; a simulated rater
  with a hidden rule (say: prefers the larger overall scale, or one candy colour) casts
  150 picks through the server's own HTTP API; the judge refits and predicts held-out
  simulated picks above 70%; the lab evolves 5 more generations with the judge steering,
  and the hidden quantity moves the rater's way compared with a control run without the
  judge. Print PASS or FAIL per step. This proves the loop closes without waiting for
  Jaden. Then tell him in PROGRESS.md and `coordination/jaden.md` exactly what to open
  and click, and restart the real server if its code changed (`bash /tmp/serve.sh`).
- [~] **H2 (iteration 9 partial: `recog/h2_proxies.py`; judge 0.56 on 66 real votes = chance, lab score/CLIP not in pool so untestable; next: store them per candidate)** check the proxies against the votes.** For the votes that exist, how often
  does each proxy agree with the human pick: the lab's score, its CLIP recognizability,
  the learned judge (held-out folds)? Print a table with vote counts and intervals
  (`rating/judge.py` has most of this). With 66 votes the honest answer may be "cannot
  tell yet"; say so. Zero Claude calls.
- [ ] **H1 an A/B queue Jaden can vote on.** When a change alters what sculptures look
  like, put blinded before/after pairs of the same object into the rating game, tagged
  with the leaf id. `rating/ab_report.py` prints wins, losses and an interval per tag.
  Read that report at the start of every iteration. A change with at least 10 votes and
  under 40% wins gets reverted even if Sol liked it; note it on its leaf. Never wait for
  votes: Jaden votes when he feels like it.
- [x] **H3 (iteration 7 kept: `judgeWeight` in human-link.js, 0.3 to 0.9 by accuracy and votes, floor-gated; hitl_e2e ALL PASS)** the judge's weight follows the evidence.** Today the learned judge's score is
  blended into the lab score with a fixed weight (`E.human`, 0.3) once it beats the lab
  score on held-out votes. Change that: among candidates that pass the recognizability
  floor, rank by the learned judge with a weight that grows with its held-out accuracy
  and vote count, up to deciding the order outright; below the floor recognizability
  still gates. Needs H2 and enough votes to mean anything; until then leave 0.3.
- [x] **H4 (iteration 8 kept: judge-active pairs 80% nearest-5 by judge score, hitl_e2e ALL PASS)** ask about the pairs the judge is unsure of** (already planned in AGENTS.md).

## A. Shapes a template cannot express (the visible cause of the real misses)
- [ ] **A2 new meshes with real candies behind them** (like `dome` in iteration 5: one
  COORD(jaden) line in `partMesh()` each, candies appended with new IDs):
  `prism` (triangular bar; Toblerone is exactly this): pitched roofs, ramps, fins.
  `ring` (Life Savers, gummy rings, mini doughnuts, pretzel rings): wheels with a hole,
  handles, buoys. `hook` (candy canes in several sizes and colours): mug and teapot
  handles, umbrella handles, tails, spouts. Then teach the planner brief in `author.py`
  the new shape words and re-author teapot, coffee mug, house, bicycle, umbrella first.
- [ ] **A1 tilted parts** (may take 2 iterations). Optional `tilt` on a template part:
  degrees about one horizontal axis through its glue point, 15 degree steps. Check
  whether the lab's part format can carry a rotation; if not, rotate mesh vertices in the
  template engine. Collisions: the tilted part's bounding box shrunk 10%. Unlocks spouts
  that point up, roof halves, bicycle frame diagonals, sails. Test on teapot, bicycle,
  house, sailboat, then both sets.
- [ ] **A3 wheel axes.** A wheel is a disc whose THIN dimension is y (it rolls along x).
  Put the rule in the planner brief and add a template lint that warns when a part named
  wheel or tyre breaks it; `author.py` hands lint warnings to its critic.
- [ ] **A4 slide instead of drop.** Colliding parts are dropped. Try sliding the part
  along its face in 8 steps first. Test: dropped-part count over all templates, before
  and after.

## B and C. The offline authoring tool (`recog/author.py`)
- [ ] **C2 Sol as the blind guesser inside author.py. Approved by Jaden 2026-12-03.**
  One batched opencode call per critique round (all names' PNGs in one temp folder, as
  `solcheck.sh` stage 1 does) instead of a Sonnet guess per name: matches the judge of
  record and saves Claude quota. Keep the Claude guess as fallback (`--guesser
  sol|claude`). Say in PROGRESS.md that the held-out check then partly measures Sol
  agreeing with itself.
- [ ] **B2 think before the parts.** A `sketch` object FIRST in the plan JSON, so the
  model reasons before it commits: the 5 to 8 parts anyone would draw, the one feature
  that tells this object from its nearest look-alike (teapot vs watering can vs
  submarine), its best viewing side, its usual colours.
- [ ] **B3 caricature and restraint** (with B2, one re-authoring of both sets): defining
  parts 1.3 to 1.5 times larger than life; 6 to 10 parts; strong colour contrast between
  touching parts; NO extras that suggest something else (the mug's lid; eyes on the truck
  made it a "toy truck with eyes").
- [ ] **B1 more worked examples.** The brief has one ("dog"). Add three that are in
  neither set: a thin side-on machine, a vessel with handle and spout, a tall plant; use
  the A shapes once they exist. Check unrelated plans do not copy example parts.
- [ ] **B4 best of K drafts.** Three independent first drafts per name, keep the one a
  blind guess names (tie: lower mismatch). Compare with the critic at equal call count on
  8 hard names before a full run.
- [ ] **C1 all three renders must be good.** The validator scores renders 1 to 3 of every
  name; 2 and 3 are other scale variants. Measure first: Sol on all 3 renders of the 15
  dev names, hit rate by k. If 2 and 3 are worse, fix the engine's variant ranking.
- [ ] **M1 does the critic help?** Same first drafts (`*.plan0.json` under
  `ratings/spotcheck/recog-i6*/work`), authored with `--rounds 0` and `--rounds 2`, Sol on
  both. About 150 Sonnet calls: do it only once C2 has made the critic cheap.

## D. Views and drawing (engine work, zero Claude calls)
- [ ] **D1 framing.** The coffee mug is cut off by the frame. Fit every sculpture to the
  frame with an 8% margin. Sol re-judges both sets; expect small gains, no losses.
- [ ] **D2 a side-on panel.** Bicycles, fish, guitars, boats and trains are known from
  the side: look along the sculpture's shortest horizontal extent for one of the two
  panels, slightly from above; keep the 3/4 view as the other.
- [ ] **D3 legibility.** Thin dark part outlines, a soft ground shadow, 512 px panels.
  One at a time, Sol on the same parts.

## E, L, M. Catalog, library, measurement hygiene
- [ ] **M2 Sol's noise floor.** `solcheck.sh DIR sol2` on one existing set; count answers
  that flip against `answers-sol.json`, then move sol2's file aside so scores are not
  pooled. Write the flip rate at the top of this file: smaller claims are noise.
- [ ] **M3 fair scoring.** `recog/synonyms.json` with true synonyms and specific kinds
  only ("christmas tree" for pine tree, "mug" for coffee mug; "lighthouse" is NOT a
  tower), and `rating/spotcheck.py score` prints strict and lenient rates side by side.
  Never widen a list to rescue a miss you could fix in the engine.
- [ ] **E1 mismatch census.** Over all `*.parts.json`, the 20 parts with the worst
  candy-to-part mismatch and the size x shape x colour cells with no candy; append real
  candies for the worst holes with new IDs.
- [ ] **L1 grow the library** to about 60 objects with `author.py`, only after the B and
  A leaves have improved authoring. A template ships only if Sol names at least 2 of its
  3 renders; otherwise it is marked `"weak": true` and left out of the lab's picker.
- [ ] **M4 a second dev set you do not look at.** 15 new everyday objects, authored once;
  score it every third iteration, record ONLY the total, never open its renders.

## Found along the way (add leaves here)
