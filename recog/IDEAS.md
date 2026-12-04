# Recognizability loop: idea tree (seeded by Jaden's supervising agent, 2026-12-03 evening)

`PROGRAM.md` says how an iteration runs. This file says WHAT to try. It is a living tree:
tick leaves off, write the result on the leaf, add leaves you discover, never delete one.

## How to use this file
1. Take the first unticked leaf in "Order of play". Take another one only if the newest
   evidence clearly points there, and say why in PROGRESS.md.
2. One leaf per iteration. Each leaf names its hypothesis, the change, the test and what
   it costs. Do the test it names; do not invent a bigger one.
3. Afterwards mark the leaf in place: `[x] kept: <numbers>`, `[-] reverted: <why>` or
   `[~] partial: <what is left>`, with the iteration number.
4. Keep or revert rule. One name is 7 points on a 30-render set, so small moves are noise.
   Keep a change when the combined 60 renders (families + dev) do not go down AND its
   target objects visibly improved in a montage you looked at. Otherwise revert it and
   record why. Do not stack a second change on an unmeasured first one.
5. Quota thrift (the loop shares Jaden's Claude quota; Sol runs on OpenAI's and is cheap):
   - A final plan cached in a `--work` dir is reused with no model call. Render-only and
     assembler-only changes therefore cost ZERO Claude calls: copy the `*.plan.json` files
     from the last measured `work/` dirs into the new ones and re-render.
   - Planner or critic changes: copy `*.plan0.json` only when the first draft is not what
     changed. Replan all 30 names at most once per iteration; try an idea on the 4 to 6
     names it targets first.
   - `--rounds 0` switches the critic off when the critic is not what you are testing.
   - `render.py` exits 75 with "QUOTA" when Claude refuses for usage limits. Then stop:
     do not score, do not log numbers, write what you had finished in PROGRESS.md and exit.

## State of play (evidence as of iteration 6)
- Held-out is the bar and it is stale: the only real line is 47% after iteration 3. The
  renderer depth fix, big round parts and the critic all came later.
- Iteration 6's numbers (families 83%, dev 73%) come from a critique pass that hit the
  usage limit halfway: 10 of 30 critique logs end in a limit error. Its effect is unknown.
- Dev misses are mostly scoring, not shape. Sol said "lidded mug" (coffee mug),
  "Christmas tree" (pine tree), "lighthouse" (tower): the substring scorer counts all
  three as misses. Real misses: bicycle ("exercise bike"), teapot ("blue submarine"),
  one dog ("horse"), abstract sculpture (cannot be named; caps families at 93%).
- What the real misses look like in the renders:
  - bicycle: wheels are fat black discs turned the wrong way, a third disc in the middle,
    the frame is a horizontal red rod with two vertical posts. No diagonals exist.
  - teapot: good round body, lid and knob, but the spout is a level cylinder (reads as a
    periscope or cannon) and the handle is a square bracket of three sticks.
  - coffee mug: cropped by the frame edge; a brown slab lid that a mug does not have;
    handle again three sticks.
  - house: the roof is one flat overhanging sheet. It still read as a house.
- So the open gaps are: (1) plans cannot say tilted, triangular, ring or hook shapes,
  (2) the planner adds parts that mislead and misses the one feature that disambiguates,
  (3) the self-check judges one render with a model that is not Sol, while the validator
  scores all three renders per name, (4) framing.

## Order of play
M1, C2, D1, C1, M2+M3, A2, B2+B3, D2, A1, B1, B4, C3, E1, A4, M4. Reorder only with a reason.

## M. Measurement first (trust the numbers before chasing them)
- [ ] **M1 clean re-measure of the critic.** Hypothesis: the critic helps dev by fixing
  plan errors. Test: new work dirs seeded with the `*.plan0.json` from
  `ratings/spotcheck/recog-i6/work` and `recog-i6-dev/work`; render twice, `--rounds 0`
  and `--rounds 2`; Sol on all four sets. Report critic on vs off per name, how many names
  the critic changed, and whether a revision ever made a named object worse. Cost: about
  150 Sonnet calls, 4 Sol runs. If the critic does not help, note it and make
  `--rounds 0` the default (it triples the validator's cost).
- [ ] **M2 Sol's noise floor.** Run `solcheck.sh DIR sol2` on one existing set and count
  answers that flip between `answers-sol.json` and `answers-sol2.json` (move sol2's file
  aside afterwards so scores are not pooled). Zero Claude calls. Every later claim smaller
  than this flip rate is noise; write the number at the top of this file.
- [ ] **M3 fair scoring.** Add `recog/synonyms.json` (true synonyms and specific kinds
  only: "christmas tree" for pine tree, "mug" for coffee mug, "lighthouse" is NOT a tower
  synonym) and have `rating/spotcheck.py score` print strict and lenient open rates side
  by side. Never widen a list to rescue a miss you could fix in the sculpture.
- [ ] **M4 a second dev set you do not look at.** Pick 15 new everyday objects across
  animals, vehicles, furniture, tools, food, buildings, instruments, clothing (in neither
  current set; do not try to guess the held-out names). Score it every third iteration,
  record ONLY the total, never open its renders. A gap between dev and this set is the
  early warning for the held-out gap.

## A. Shapes the plan cannot express (the visible cause of the real misses)
- [ ] **A2 new meshes with real candies behind them** (no rotation needed, like `dome` in
  iteration 5: one COORD(jaden) line in `partMesh()` each, candies appended with new IDs):
  - `prism` (triangular bar; Toblerone is exactly this): pitched roofs, ramps, fins.
  - `ring` (Life Savers, gummy rings, peach rings, mini doughnuts, pretzel rings):
    wheels with a hole, handles, buoys, glasses.
  - `hook` (candy canes, several sizes and colours): mug and teapot handles, umbrella
    handles, tails, spouts, swan necks.
  Then tell the planner these shape words exist and when to use them. Test: teapot,
  coffee mug, house, bicycle, umbrella first (5 names), then both full sets.
- [ ] **A1 tilted parts.** Optional `tilt` on a part: degrees about one horizontal axis
  through its glue point, in 15 degree steps. Check first whether the lab's `render()`
  part format can carry a rotation; if not, rotate the mesh vertices in `assemble.js`
  before handing parts over. Collisions: use the tilted part's bounding box, shrunk 10%.
  Unlocks: spout pointing up, roof halves at +-35 degrees, bicycle frame diagonals, sails,
  slides, guitar necks. Test: teapot, bicycle, house, sailboat, then the full sets.
  Bigger change than A2; split over two iterations if needed (assembler, then planner).
- [ ] **A3 wheel and disc axes.** In the bicycle the discs face the wrong way. Rule for the
  planner brief: a wheel is a disc whose THIN dimension is y (it rolls along x). Add a
  lint in render.py that prints a warning for a disc-like part named wheel/tyre whose thin
  axis is not y, and hand that warning to the critic.
- [ ] **A4 slide instead of drop.** Parts that collide are dropped (`dropped` in
  `assemble.js`). Try sliding the part along its face in 8 steps before dropping it. Test:
  count dropped parts over both sets before and after (zero Claude calls).

## B. Planner quality (this is what carries over to names nobody has seen)
- [ ] **B2 think before the parts.** Put a `sketch` object FIRST in the plan JSON, so the
  model reasons before it commits: the 5 to 8 parts anyone would draw, the one feature
  that tells this object from its nearest look-alike (teapot vs watering can vs
  submarine), its best viewing side, its usual colours. Parts follow from the sketch.
- [ ] **B3 caricature and restraint** (do together with B2, one replan of both sets):
  defining parts 1.3 to 1.5 times larger than life (handle, spout, ears, trunk, wheels);
  6 to 10 parts; strong colour contrast between touching parts; NO extras that suggest
  something else (the mug's lid, eyes on the truck made it a "toy truck with eyes").
- [ ] **B1 more worked examples.** The brief has one example ("dog"). Add three that are
  in neither set: a thin side-on machine, a vessel with handle and spout, a tall plant.
  Examples that use A1/A2 shapes once those exist. Watch for copying: check that plans
  for unrelated names do not inherit example parts.
- [ ] **B4 best of K plans.** Three independent first drafts per name (briefs worded
  "minimal", "caricature", "true to life"), render each, blind-guess each, keep the one
  that is named (tie: lower mismatch). Compare with the critic at equal call count on 8
  hard names before a full run. Parallel, and it does not depend on the critic being right.

## C. A self-check that agrees with the judge
- [ ] **C1 all three renders must be good.** The validator scores renders 1, 2 and 3 of
  every name; the self-check looks only at render 1, and 2 and 3 are other scale variants
  of the same plan. First measure (zero Claude calls): build a set from all 3 renders of
  the 15 dev names (45 PNGs), let Sol judge, tabulate hit rate by k. If 2 and 3 are
  worse, rank variants by a blind guess instead of by mismatch alone, or emit the best
  variant from slightly different camera angles.
- [ ] **C3 cheaper blind guesser.** The blind guess is a glance; Haiku may do. Replay the
  60 renders of iteration 6 through a Haiku guess and a Sonnet guess and count agreement
  with Sol's hit or miss. Use the cheapest one that agrees at least as well (add a
  `RECOG_GUESS_MODEL` variable next to `RECOG_MODEL`).
- [ ] **C4 two-glance acceptance.** Accept a plan only if two independent blind guesses
  both name it. Costs one more call per name per round; try only if M1 shows the critic
  accepting plans Sol then misses.
- [ ] **C2 Sol as the inner guesser. Approved by Jaden 2026-12-03 21:45.** One batched
  opencode call per critique round (all names' PNGs in one temp folder, as `solcheck.sh`
  stage 1 does) instead of a Sonnet guess per name: aligned with the judge of record and
  no Claude quota. Keep the Sonnet guess as fallback when opencode fails, behind a flag
  (`--guesser sol|claude`). Say plainly in PROGRESS.md that from then on the held-out
  check partly measures Sol agreeing with itself, and watch the validator's 1 hour
  render timeout. Do it right after M1 (it makes every later leaf cheaper).

## D. Views and drawing (re-render cached plans: zero Claude calls, Sol judges)
- [ ] **D1 framing.** The coffee mug is cut off by the frame. Fit every sculpture to the
  frame with an 8% margin in both panels. Re-render both sets from cached final plans,
  Sol re-judges; expect small gains and no losses.
- [ ] **D2 a side-on panel.** Bicycles, fish, guitars, boats and trains are known from the
  side. Either the planner names the best side in its sketch (B2) or pick it from
  geometry: look along the shortest horizontal extent of the whole sculpture. Make one of
  the two panels that view, slightly from above; keep the 3/4 view as the other.
- [ ] **D3 legibility.** Thin dark outlines on part edges, a soft ground shadow, 512 px
  panels. One at a time, Sol on the same parts.

## E. Candy fit
- [ ] **E1 mismatch census.** Over all cached `*.parts.json`, list the 20 parts with the
  worst candy-to-part mismatch and the size x shape x colour cells with no candy at all
  (rods, sheets, discs, balls in green, blue, white, grey, black). Append real candies
  for the worst holes with new IDs.
- [ ] **E2 key colours.** Let the planner flag the parts whose colour defines the object
  and weigh colour error more for those.

## Found along the way (add leaves here)
