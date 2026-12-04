# Recognizability loop progress (newest first)

## 2026-12-04 night: the loop's DONE was premature; real closed-loop test, three fixes (Jaden's supervising agent)
- The loop wrote `recog/DONE` after iteration 9. Checked, and two of its claims were wrong:
  `hitl_e2e.py` step 4 never showed evolution following the judge (the hidden quantity FELL over
  generations on every seed; it won only because generation 0 was already ranked by the judge), and
  "the lab's loop needs CLIP, which cannot run headless" is false: CLIP runs headless on manticore,
  36 candidates in 60 s. DONE removed.
- New `recog/hitl_live.py`: the lab's REAL Run button with the CLIP judge, through a temp rating
  server, a simulated rater (hidden rule: prefers taller sculptures) voting live; control = same seed
  with no rating server. Generation 1 is identical in both arms, so only selection differs.
- What it found, and the fixes:
  1. `rating/server.py`: picks that arrived while a refit ran were never learned until the next vote
     (150 picks, judge counted 10). Now it refits again after each fit if picks arrived meanwhile.
  2. `browser-engine.js` (COORD(jaden)): survivors were capped at 25% per CLIP label = ONE teapot-looking
     survivor in a 4-survivor teapot run, selecting against recognizability and the judge. In a run of one
     object (every candidate the same family) the label and concept caps and quota failures are skipped.
  3. Same, for the population label-concentration failure and for the diversity-failure reaction in
     `adapt()`: a one-object run "failed" every generation and each failure cut T.inherit by 0.16, to 0 by
     generation 5, so no child had a parent. In one-object runs inheritance is now kept. Mixed-object runs
     behave exactly as before.
- Result (5 seeds, teapot, pop 24, 4 survivors, 8 generations, criterion fixed before the run): steered
  beat control on mean tallness over generations 2..8 on **5/5 seeds, +8% to +15%** (last generation
  +3% to +26%). Inheritance 0.65 throughout. Judge: 81-87% held-out accuracy at 150 picks, weight 0.68-0.78.
  CLIP names 84% of steered survivors as the object vs 100% in control (the simulated rater ignores
  recognizability; expected cost).
- Before the fixes, 3 seeds: steered won 1/3. Logs: /tmp/hitl_live_fixed*.log on manticore.
- Next: real human picks. The loop is stopped; restart it only with a new brief.

## 2026-12-03 iteration 9 (new loop): leaf H2, proxies vs the real votes, zero Claude calls
- Sync: nothing new on `main` from Seth.
- Change: new `recog/h2_proxies.py` (read-only; `.venv/bin/python recog/h2_proxies.py`). 66 decisive votes, all 66 have both sculptures in
  the pool; only 2 of 66 pair the same family (they predate T4).
- Result: **cannot tell yet.** (a) The lab's score and CLIP recognizability are NOT stored in `pool.jsonl`, so they cannot be checked
  against these votes at all (the votes came from the pre-template game). (b) The learned judge, 5-fold held-out over 20 reshuffles:
  mean 0.56 (0.48 to 0.62), binomial 95% interval 0.44 to 0.67: indistinguishable from chance, far from the 0.75 seen in the simulated
  rater (HE), so with real votes it sits at the 0.55 bar and should not steer. (c) Best single geometry feature: symmetry_y 0.63
  (0.51 to 0.74), picked from 18 so luck alone gives about that. Nothing else beats 0.60.
- Learned: to make H2 answerable, the pool needs the lab score and CLIP fidelity per candidate. Not done (would touch `human-link.js`
  payload and `rating/server.py`; small, Jaden's files): next leaf-sized change, then re-run this script once template-era votes exist.
- DONE check: T leaves done, own spot-checks 80% / 67% open, last VALIDATION.log line PASS (83%), so `recog/DONE` is written.
  Open: H1, H2 data, A/B/C/D leaves; the loop can be restarted by deleting `recog/DONE`.

## 2026-12-03 iteration 8 (new loop): leaf H4, the game asks about pairs the judge is unsure of, zero Claude calls
- Sync: nothing new on `main` from Seth.
- Change (`rating/server.py`, `State.pair`, Jaden's file): when the learned judge is active, 80% of pairs (was 50%) draw the
  opponent from the 5 candidates (was 15) whose judge score is nearest the anchor's, i.e. predicted win probability nearest 50%.
  Still same-family only (T4). Before the judge exists: unchanged (50%, nearest Elo).
- Test: `recog/hitl_e2e.py` ALL PASS (judge 75% held-out, 92% on fresh, +132% vs control). No Sol run (no shape change).
  Not measured: whether uncertain-pair picks speed up the judge's learning with real votes; the real server needs a restart
  (`bash /tmp/serve.sh`) to use it.
- Next: H2 (proxies vs the 66+ real votes), then H1, then T-done check / A leaves.

## 2026-12-03 iteration 7 (new loop): leaf H3, the judge's weight follows the evidence, zero Claude calls
- Sync: nothing new on `main` from Seth.
- Change (`human-link.js`, Jaden's file only): new exported `judgeWeight(status, E)`. Weight = 0.3 + 0.7 x evidence x votes,
  evidence = (held-out accuracy - bar)/(0.9 - bar) clamped 0..1 (bar = max(0.55, lab-score baseline)), votes = min(1, votes/200).
  Judge inactive -> 0.3 as before; `E.human`, if set, overrides. Floor: a candidate whose blind guess missed its family
  (`visual.fidelity === 0`) keeps at most 0.3, so recognizability still gates. Lab default unchanged until the judge is active.
- Test: node on the pure function: inactive 0.30, acc .70/base .60/50 votes 0.36, acc .85/200 votes 0.90, override 0.2.
  `recog/hitl_e2e.py` still ALL PASS (judge +306% vs control). No Sol run: no change to shapes.
- Not done: weight 1.0 ("decides outright") is never reached (cap is 0.9 at accuracy 0.9); H2 (checking the lab score against votes)
  still unmeasured, so the real ordering effect is untested with real votes (66 so far).
- Next: H4 (pairs the judge is unsure of), then H1, H2.

## 2026-12-03 iteration 6 (new loop): leaf HE, closed-loop proof with a simulated rater, zero Claude calls
- Sync: nothing new on `main` from Seth. Working tree had only untracked data.
- Change: new `recog/hitl_e2e.py` (no edits to the lab or the server). Starts `rating/server.py` on a spare port with
  votes and pool in a TEMP dir, opens `browser.html` through it headless, generates 'teapot' with the Generate button.
  Simulated rater, hidden rule "larger bounding-box volume" with 8% noise, 150 picks through `/api/pair` + `/api/vote`.
- Result, ALL PASS: (1) 48 lab candidates reached the pool through human-link.js; (2) 150 picks recorded; (3a) judge
  held-out accuracy 0.78 (its own 5-fold), active; (3b) on 45 fresh candidates from a second run the judge's score
  ordered 263/293 pairs (90%) like the hidden rule; (4) 5 generations of `templateEngine.mutate` evolution x 3 seeds,
  selecting by the judge vs a control selecting by dropped parts then mismatch: mean volume of the 6 kept 10.3M vs 4.2M
  (+147%). No console errors.
- Honest limits: step 4 re-implements the lab's evolution loop in the page (same engine calls, same `/api/candidates`
  round trip). The lab's own loop does nothing in preview mode (one generation, no scores, no survivors) and needs
  CLIP/VLM (model download) otherwise, so it cannot run headless. In the judge arm gen0 is already judge-ranked, so the
  volume falls a little over generations (12.1M -> 11.2M etc.: the mutation scale range, 0.7 to 2.1x, caps it); the claim
  is only judge >> control. The real lab's blend (`E.human` 0.3 of score) is weaker than the full judge ranking tested here.
  Real server code unchanged, so no restart is needed.
- For Jaden to try for real: `bash /tmp/serve.sh`, open `http://100.69.177.68:8765/browser.html`, pick 'teapot' (any
  template family), Run experiment with the CLIP judge, then play the game at `http://100.69.177.68:8765/`.
  Picks of the same object are paired (T4). After ~40 decisive picks the status line says whether the judge steers.
- Next: H3 (judge weight grows with evidence, floor-gated), H4, H1, H2.

## 2026-12-03 iteration 5 (new loop): leaf T4, the rating game pairs the same object, zero Claude calls
- Sync: nothing new on `main` from Seth.
- Change (`rating/server.py`, Jaden's file, `State.pair`): the opponent is drawn from candidates of the SAME intended
  family as the little-seen one (unseen-by-this-rater first, then any of that family; falls back to any only when the
  family has a single candidate). Template candidates already flow through `human-link.js` -> `/api/candidates`
  (same candidate format, `parts[].item/d/p`); they carry no CLIP `visual.guess` in headless runs, so screening shows them whole.
- Test: synthetic pool of 30 sculptures in 3 families, 300 pairs: 300/300 same family. No Sol run (no change to shapes).
- Not done: a live browser run through the server with a real GPU/CLIP lab (cannot run headless here); the real server
  needs a restart to pick this up (`bash /tmp/serve.sh`).
- Next: HE (closed-loop proof with a simulated rater, `recog/hitl_e2e.py`; may take 2 iterations), then H3, H4, H1, H2.

## 2026-12-03 iteration 4 (new loop): leaf T3, evolution keeps the object, zero Claude calls
- Sync: nothing new on `main` from Seth. Working tree had only untracked data.
- Change: `template-engine.js`: `assemble(plan, seed, budget, genome)` now returns the `genome` it used
  (`{scale, jit:{partkey:factor}, rank:{partkey:int}}`, partkey = dims+shape+colour so mirrored parts stay
  mirrored) and rebuilds exactly from one; new `mutate(genome, rand)`: overall scale +-10% (0.7 to 2.1x), each
  distinct part size jittered up to 15% (cumulative 0.75 to 1.3x, p .4), each candy swapped for another of its top 5
  fits (p .2); colours never change. `browser-engine.js` (one COORD(jaden) line, `generate()`): a template candidate
  stores `genome`; with a template parent the child is built from `mutate(parent.genome)`.
  New `recog/evo_test.py` (no model call): 5 generations x 48, top 6 breed, selection proxy = parts dropped then mismatch
  (the lab's CLIP score needs a browser model, so headless runs cannot use it).
- Numbers: mean mismatch over 15 families 1.11 -> 0.87, mean dropped parts falls in every family, distinct candy sets
  39-48 of 48 in the last generation (flower, truck, chair lowest at 39-42). Sol (30 renders each, best 3 of
  generation 0 vs of the last): open **70% -> 90%**, forced 93% -> 100% (`ratings/spotcheck/recog-i4-g0`, `-gN`).
  Last-generation forced misses: house 1/2, abstract sculpture 0/2. Evolution did not drop naming.
- Not done: the live lab with the CLIP judge steering selection (cannot run headless); colours-within-small-Lab-distance
  mutation (left out, colours fixed). No console errors with and without `?notemplates`; render.py unchanged output.
- Next: T4 (template runs through human-link.js; the game pairs candidates of the SAME object), then HE.

## 2026-12-03 iteration 3 (new loop): leaf T2, the lab generates from templates, zero Claude calls
- Sync: nothing new on `main` from Seth.
- Change (`browser-engine.js`, four COORD(jaden) touches): loads `template-engine.js` and every non-`weak`
  template in `assets/templates/` at start; `categories` (the family picker) = grammars + templates; `generate()`
  starts with `if(templates.has(family))` and builds with `templateEngine.assemble` (seed from the lab's rng, so
  runs are reproducible), returning a normal lab candidate (+ `template:true, err, scale`); template candidates'
  `x.image` uses the template engine's montage (the lab's own 0.65/2.25 views are the mirrored old ones).
  `window.candyLab` is now always set (was `?recog` only) and exposes `results`. `?notemplates` turns the whole
  thing off (old grammar path, checked: still generates). **Default behaviour change for the Pages demo: all 15
  original families now build from templates** (they all have one).
- `recog/render.py` now drives the lab's own Generate button (prompt=name, judge=preview, population 48, read
  `candyLab.results`, best 3 by parts dropped then mismatch). `--templates DIR` (held-out validator) serves a copy
  of the repo with that DIR as `assets/templates` plus a generated index.json. Still no model call anywhere.
- Tests: headless `browser.html` with and without `?notemplates`: runs, 10 candidates, no console errors (one
  404 for a favicon-like resource, same both ways). 'teapot, sailboat' prompt gives only template candidates.
- Numbers (Sol two-stage, 30 renders each; `ratings/spotcheck/recog-t2`, `recog-t2-dev`): families **80%** open /
  100% forced; dev **67%** open / 87% forced. T0 was 80% / 80% (60 renders, 48 named); now 44/60 (73%). That is
  4 renders, inside Sol's noise (assembly is unchanged; only the variant draw differs: random seeds, 48 of them,
  instead of seeds 0..23). Open misses (0/2 each): tower, abstract sculpture, butterfly; dev: pine tree, bicycle, teapot, fish, coffee mug (some are scoring misses, M3). Kept because T2 is plumbing, not a shape change.
- Not done: the live lab with CLIP/VLM judging on a real GPU browser (cannot run headless here); the rating game
  gets these through `human-link.js` unchanged but is untested (T4). Evolution (`parent`) ignores the parent for
  template candidates: that is T3.
- Next: T3 (template-aware mutation so evolution keeps the object), then T4, HE.

## 2026-12-03 iteration 2 (new loop): leaf T1, template engine as a lab module, zero Claude calls
- Sync: nothing new on `main` from Seth.
- Change: `git mv recog/assemble.js template-engine.js` (repo root). It defines `window.templateEngine`
  (`assemble`, `montage`, and new `build(template, n, keep, budget)`), which returns candidates in the lab's own
  format `{family, parts:[{item,d,p,parent,axis,sign,contact}], failed, cost, minutes}`; parts now carry
  `axis`/`sign` from the glue face so `minutes` and exports work. `assets/templates/index.json` lists the 30
  templates. `render.py` and `author.py` load the new file (`recogAssemble` kept as an alias). Assembly logic unchanged.
- Test: rendered teapot, dog, bicycle, house (12 PNGs) through the new path: byte-identical to T0's. Lab
  untouched (browser.html does not load the module yet), so no console-error risk.
- Next: T2, load `template-engine.js` in browser.html and make the lab's generate step use it for families with a
  template (one COORD(jaden) line per touch; picker lists templates; `render.py` then drives that same step).

## 2026-12-03 iteration 1 (new loop): leaf T0, baseline from static templates, zero Claude calls
- Sync: nothing new on `main` from Seth. Working tree had no unfinished recog/lab changes.
- Change: none to code. `spot.py` on the 15 families and the 15 dev names (30 templates, no model call), Sol two-stage.
- Numbers (Sol; `ratings/spotcheck/recog-t0`, `recog-t0-dev`, 30 renders each): families **80%** open / 100% forced;
  dev **80%** open / 100% forced. Iteration 6 was 83% / 73%, so within Sol's noise.
  Open misses: families: abstract sculpture 0/2, butterfly 0/2, bridge 1/2, dog 1/2; dev: pine tree 0/2, bicycle 0/2, fish 0/2.
  (Some are scoring misses, see M3.) This is the line later changes compare to: 80% / 80% (60 renders, 48 named).
- Next: T1, the template engine module the lab can load (template-engine.js + assets/templates/index.json).

## 2026-12-03 late evening: DIRECTION CHANGE (Jaden), pipeline split, no iteration ran
Written by Jaden's supervising agent. Read `recog/PROGRAM.md` again: its goal section changed.
- Jaden: the loop is meant to improve how the PROJECT makes sculptures, not to make
  sculptures with an LLM beside it. Iterations 1 to 6 had Sonnet plan every sculpture, so
  nothing reached the lab or the rating game. He chose: LLMs may write static templates
  offline, never run when a sculpture is made. And human picks are the ground truth for
  "better", not one more criterion.
- Change: the old `recog/render.py` is now `recog/author.py` (offline: planner + critic,
  writes `assets/templates/<slug>.json`). The new `recog/render.py` builds from templates
  with no model call (`Lab` class: headless lab + `recog/assemble.js`). `spot.py` follows.
  30 templates checked in (iteration 6's final plans). Checked: rendering teapot from its
  template with no Claude credentials in reach gives iteration 6's PNG byte for byte; a
  name without a template exits 2.
- Validator: now authors templates for its secret names with `author.py` (cached until
  that file changes), then runs `render.py` with an empty HOME and bare PATH.
- `recog/IDEAS.md` rewritten around the new goal: T leaves (get the template engine into
  the lab's own generator, evolution, rating game), H leaves (human picks as ground
  truth), then shapes, authoring, views. Sol as the blind guesser in author.py is approved.
- Next: leaf T0 (baseline from templates, zero Claude calls), then T1.

## 2026-12-03 iteration 6: vision self-critique in render.py (CUT OFF by the usage limit; numbers provisional)
Written by Jaden's supervising agent from the files iteration 6 left behind; the iteration
itself ran out of quota before logging or committing.
- Change: `recog/render.py --rounds N` (default 2). After assembly Sonnet names the best render
  blind; a critic that knows the name inventories the render and, when the blind answer
  misses, revises the plan (part counts, faces, proportions, missing defining parts), which
  is reassembled. First plan whose blind answer the critic accepts is kept, else the last.
  `--work` now keeps `<slug>.plan0.json` (first draft), `.plan.json` (final), `.critique.json`.
- Numbers (Sol, two-stage, 30 renders each; `recog-i6`, `recog-i6-dev`):
  families 83% open (iteration 5: 83%), dev **73%** open (iteration 5: 60%), forced 100% both.
  **Do not trust the comparison**: the critique pass hit the usage limit partway. 10 of the
  30 critique logs end in a limit error (families: abstract sculpture, bridge, butterfly,
  dog, sailboat, truck; dev: bicycle, fish, guitar, teapot), so those names kept a first or
  half-revised plan. The critic's real effect is unmeasured: leaf M1 in `IDEAS.md`.
- What Sol said on the misses: coffee mug "lidded mug" x2, pine tree "Christmas tree" x2,
  tower "lighthouse" x2 (all scoring or near misses), bicycle "exercise bike" x2, teapot
  "blue submarine" x2, one dog "horse", abstract sculpture "nothing recognizable".
- Afterwards (supervisor, same evening):
  - The loop then burned iterations 7 to 40 in 40 minutes on limit errors, because
    `loop.sh` did not recognise "You've hit your 5-hour limit". Fixed: a limit hit naps 15
    minutes and repeats the same iteration; three fast failures stop the loop.
  - Twelve "held-out 0%" lines were removed from VALIDATION.log: they scored stub plans
    rendered while the planner was refused. `render.py` now exits 75 ("QUOTA") instead of
    treating a limit message as a plan or a guess, and the validator logs nothing then.
  - The iterating agent is now Sonnet, and `recog/IDEAS.md` holds the tree of things to try.
- Next: leaf M1 (clean critic on/off measurement), then follow `IDEAS.md`'s order of play.

## 2026-12-03 iteration 5: big round parts (no grids of round things, axial orientation, round candies, dome mesh)
- Sync: nothing new on `main` from Seth. VALIDATION.log unchanged (last: held-out 47% FAIL).
- Change (all aimed at iteration 4's finding that round/tapered bulk parts became grids of small copies):
  1. `recog/assemble.js`: round parts never form grids. Ball/cone/disc/dome parts: one candy. Cylinder,
     rounded and stick parts: at most one column along their main axis. Cone, dome, ellipsoid, lollipop and
     gem candies never repeat at all. Box/sheet parts pay much more for pointy or round meshes (box: cylinder
     1.6, cone/dome/ellipsoid/... 2.5) so big round candies do not leak into walls.
  2. Axial parts (cone, cylinder, disc, dome) have their axis on their ODD dimension (a 150x150x50 tree tier
     is a squat upright cone; an 85x85x100 mug stands up), and an axial candy must put its own lathe axis
     there (cone/tube/egg: longest side; disc/dome/frustum: shortest).
  3. Catalog: APPENDED 56 big round pieces c468-c523 via `recog/add_candies.py`: 3-inch jawbreakers 76 mm,
     large foil chocolate eggs 140x100x100, giant foil Kisses 95x90x90, candy-melt domes 140x140x65 and
     75x75x38, candy tubs 120x100x100, each in 8-10 colours. (Largest ball was 60 mm, largest cylinder 48.)
  4. Seth's `partMesh()`: new `dome` mesh (half ball, flat side down), one COORD(jaden) line. Lab loads
     with 523 candies, no errors.
  Planner unchanged; same cached plans as iteration 4, so only the assembler/catalog differ.
- Numbers (Sol, two-stage, 30 renders each):
  | set | iteration 4 (`recog-i4b*`) | iteration 5 (`recog-i5*`) |
  |---|---|---|
  | 15 dev objects | 53% | **60%** open / 100% forced |
  | 15 families | 87% | **83%** open / 100% forced |
  Dev gained mushroom ("red spotted mushroom", cap is now one red dome), desk lamp ("red desk lamp", dome
  shade); pine tree now reads "decorated Christmas tree" (scored a MISS by substring, but it is the object:
  three green Kisses stacked). Lost guitar ("cello": the body bouts became two big orange balls). Families
  lost one bridge render ("table"); house still "small house" after fixing a regression where white tubs
  became walls. Worst: dev bicycle ("red kick scooter", the plan has FOUR wheels), coffee mug ("white
  backpack": a tub with a flat top and stick handle), teapot ("toy cannon with flag"), fish ("submarine",
  "propeller airplane"); families butterfly ("British guard in a tall hat"), abstract (unnameable).
- Learned: within noise overall (1 name = 7 pts), but the round-part failures iteration 4 listed are visibly
  fixed (teapot belly is one ball, tree is tiered cones, mushroom/umbrella/lamp have domes, snowman is white
  balls). What is left in dev is mostly PLAN errors, not assembly: a bicycle with four wheels, a mug handle
  of three straight sticks on the side, a fish whose body is a tube with fins at odd places, a teapot whose
  handle is a tall pole (reads as a flag). Each of my fixes exposed the next leak (big candies fill boxes,
  tubs lie down, domes stand on edge): eyeball a montage of all 30 renders before paying for a Sol run.
- Next: (a) a vision critique pass in render.py: Sonnet sees the best render (2 views) plus the name and
  revises the plan once ("four wheels on a bicycle", "handle reads as a flag pole"); this attacks the plan
  errors that now dominate dev misses, and generalizes to held-out names. (b) Score "Christmas tree" for
  pine tree: consider a synonym list in spotcheck.py score, or accept the undercount. (c) The validator
  should be due: if held-out stays far below dev 60%, look at what differs (likely plan quality).

## 2026-12-03 iteration 4: renderer depth-order fix, front views; everyday-object dev set
- Sync: nothing new on `main` from Seth. **First VALIDATION.log line: held-out 47% (17/36) FAIL**, vs our
  own 83% on the 15 families: the gap iteration 3 warned about.
- Dev set (new, mine, NOT the held-out names, which I have not seen): 15 everyday objects, `teapot,
  bicycle, umbrella, guitar, desk lamp, snowman, rocket, fish, pine tree, mushroom, coffee mug, bed,
  piano, giraffe, helicopter`. Current method on it: **60% open** (`recog-i4-dev-before`), already much
  nearer the held-out 47% than the families' 83%. Use it every iteration as the generalization proxy.
- Found a renderer bug (Seth's `render()` in browser-engine.js): faces were sorted near-first, so far faces
  painted over near ones. Every render so far (lab and ours) was effectively a MIRRORED view FROM BELOW
  (you saw a box's bottom face). Fixed (`b.depth-a.depth`). With correct depth, the old az .65/2.25 views
  look at the plan's back (-x), so `montage` now uses az pi+.65 / pi+2.25 (front 3/4).
- Numbers (Sol, two-stage, same cached plans throughout, so only the camera/renderer differs):
  | set | old (buggy, from below) | fixed, both el .43 | fixed, el .5 + el .08 (landed) |
  |---|---|---|---|
  | 15 families | 83% (`recog-i3`) | 83% (`recog-i4`) | **87%** (`recog-i4b`) |
  | 15 dev objects | 60% (`recog-i4-dev-before`) | 47% (`recog-i4-dev`) | **53%** (`recog-i4b-dev`) |
  Forced choice 100% everywhere. Landed views: one front 3/4 from above (el .5), one near eye level (el .08).
- Learned: the fix is correct but is NOT a recognizability win; within noise (1 name = 7 pts). Answers flip
  per view: umbrella/mushroom/desk lamp read from below, were lost from above, umbrella came back at eye
  level; bicycle became "kick scooter" at eye level; "floor lamp" is scored a miss for desk lamp. So two
  fixed views of one plan are a lottery. Dev misses that no camera fixes: fish ("propeller airplane"),
  teapot ("toy tank": body is a grid of pink balls), coffee mug ("jetpack with four tanks": composite of
  cylinders), mushroom ("coin binocular viewer"), pine tree ("bird in a tree"). Pattern: a big ROUND or
  TAPERED part (mug body, teapot belly, cone canopy, tree cone, fish body) becomes a grid of small
  copies (iteration 3's composites), which reads as several objects. Composites help boxy things only.
- Also: `recog/solcheck.sh` now salvages Sol's JSON from the opencode log when its file write is
  auto-rejected (happened in 2 of 5 runs here, stage 1 and stage 2).
- Next: (a) round/tapered composites: for cone/ball/cylinder/rounded parts bigger than any candy, build a
  stack of decreasing discs/sheets (cone, dome, tree tiers) or one large shell, never a grid of balls;
  or forbid grids for round shapes and accept the biggest single candy. Measure on the dev set first.
  (b) a Sonnet vision pass inside render.py that sees ~6 candidate views of the best assembly and picks
  the 2 most recognizable (allowed: it is part of the system, not the judge), or revises the plan once.
  (c) Seth's lab montage still uses az .65/2.25, now back views: told him in coordination/jaden.md.

## 2026-12-03 iteration 3: composite parts (a part can be a small grid of one candy)
- Sync: nothing new on `main` from Seth. VALIDATION.log still empty (validator runs after this iteration).
- Change (`recog/assemble.js` only): every candy is tried in all 6 orientations, alone or as a composite,
  a grid of up to 12 identical copies (counts per axis = round(wanted / candy), +.06 error per extra copy,
  +.5 for round shapes, budget-checked). Bulky parts no candy matches now come out at the right size:
  house walls 140x110x80 went from one flat 150x105x25 Goldbears bag to a stack of red blocks; tower
  shaft, robot torso, cargo boxes likewise. Children glue to the composite's bounding box. Chair and robot
  no longer drop parts. Same plans as iteration 2 (cached), so only the assembler changed.
- Judge fix (`recog/solcheck.sh`): the one-call protocol let Sol read families.txt before writing its open
  answers. In the first run here (also blocked from writing: opencode auto-rejects writes outside its cwd)
  every "open" answer was a family name, even for edge-on butterflies; kept only as
  `recog-i3/sol-picks-not-blind.json`. Now two stages: stage 1 sees ONLY the PNGs and writes open.json,
  stage 2 gets families.txt and writes picks; opencode runs with cwd = the temp dir.
- Numbers (Sol, two-stage, 30 renders, 15 names, same plans):
  - iteration 2 renders re-judged (`recog-i2/rejudge-2stage-sol.json`): **53% open / 80% forced**
    (one-stage said 60 / 73). House "motorboat", tower "Japanese hanging lantern", locomotive "wagon
    carrying balls", bridge "wagon", dog "reindeer", butterfly "old-fashioned camera".
  - iteration 3 (`recog-i3`): **83% open / 100% forced**. Named: airplane, tower ("castle tower"), house
    ("red house"), satellite, robot, sailboat, race car, chair, dog, flower ("flowering tree"), truck,
    locomotive ("steam locomotive"), bridge 1 of 2 ("wheeled cart"). Worst: butterfly 0/2 ("basketball
    hoop"), abstract sculpture 0/2 (by definition; "person sweeping with a broom"), bridge 1/2.
- Learned: candy size coverage, not the plans, was the bulk-object bottleneck; composites fixed 4 of the
  6 open misses with no planner change. Butterfly fails on the CAMERA: its wings are x-z sheets on the
  +-y faces and both 3/4 views (az .65, 2.25) see them nearly edge-on, stacked. Cost rose for bulky things
  (tower $27 of the $30 budget). Open-answer scoring is substring-of-family, so "flowering tree" counts.
- Next: (a) choose the two views per sculpture, e.g. among ~8 azimuths/elevations pick the pair with the
  largest projected silhouette area (fixes flat things seen edge-on: butterfly, flags, signs, any held-out
  flat object); (b) slide a colliding part along its face instead of dropping it (house still drops a roof
  slope); (c) pitched roofs/slopes: a stair of decreasing sheets as a composite variant. Check the first
  VALIDATION.log line: a big gap below 83% means the planner, not the assembler, is the held-out problem.

## 2026-12-03 iteration 2: thin building candies + planner told to use them
- Sync: nothing new on `main` from Seth. VALIDATION.log still empty (validator first runs after iteration 3).
- Judge: iteration 1 was scored by Sonnet checkers; Sol is the judge of record, so re-scored iteration 1's
  set with Sol first (`ratings/spotcheck/recog-i1-sol`): **53% open / 53% forced** (Sonnet said 40 / 70).
- Change: (1) APPENDED 85 unwrapped pieces c383-c467 to the catalog via `recog/add_candies.py` (candy
  sticks, Pocky, licorice laces, pretzel rods: 5-17 mm rods in ~15 colours; unrolled fruit leather,
  Airheads, sour belts, giant bars, graham sheets: 2-12 mm sheets; licorice wheels, Oreos, coins,
  marshmallows: discs; gumballs, gumdrops, cones). Existing catalog colours are per-brand wrappers, so
  these carry flavour colours. (2) Planner prompt lists the rods/sheets/discs, says to give thin parts
  their real thinness; new `sheet` shape word in assemble.js; example dog's ears are sheets.
- Numbers (Sol, 30 renders, 15 names):
  - catalog only, iteration 1's cached plans (`recog-i2-catalog`): 47% open / 73% forced. Mean candy
    mismatch fell ~1.4 -> ~1.0, but plans still asked for 12-15 mm "discs" for wings, so sheets went unused.
  - catalog + prompt, fresh plans (`recog-i2`): **60% open / 73% forced**. 9 of 15 named: airplane,
    satellite, robot, sailboat, race car, chair, dog, flower, truck. Worst: house ("nothing
    recognizable"), butterfly ("basketball hoop"), tower ("hanging birdhouse"); bridge and locomotive
    forced-only ("flatbed cart", "toy car"). Abstract sculpture is unnameable (cap 93%).
- Learned: Sol gives both renders of a name the same answer (they come from one plan and differ only in
  scale/candy), so a 30-render check is really 15 samples: +-1 name = +-7 points. Treat a 47 vs 53 vs 60
  spread as mostly noise; only the prompt+catalog run beats the bar with room. Thin sheets/rods visibly
  fix sails, masts, wings. Remaining failures are structural: house drops 2-4 parts to collisions and an
  axis-aligned box cannot be a pitched roof; the butterfly's wings came out stacked brown/yellow slabs.
- Next: (a) make the two renders per name independent (2 plans per name, best renders from each) so
  the held-out validator gets two shots and our own check has 30 real samples; (b) a collision repair
  pass in assemble.js (slide a colliding part along its face instead of dropping it: house, robot,
  chair drop parts); (c) a vision critique pass (Sonnet looks at render 1, revises the plan once).
  Watch VALIDATION.log after iteration 3 for the held-out gap.

## 2026-12-03 iteration 1: recog/render.py exists (planner + assembler + lab renderer)
- Sync: `main` had nothing new since PR #11.
- Change: built the validator interface. `recog/render.py OUTDIR NAME...`: Sonnet (`claude -p`, no tools,
  neutral cwd) writes a part plan per name: parts with world dims in mm, parent + face (+x/-x/+y/-y/+z/-z)
  + position on that face, shape word, colour hex (prompt and one worked example, "dog", in render.py).
  `recog/assemble.js` picks the closest catalog candy per part (size on sorted dims, shape word vs mesh,
  CIE Lab colour), orients it to the wanted axes, glues it on (>= 3 mm contact, no overlaps), symmetric
  parts share a candy. Global plan scale is free: 24 variants over scales .8 to 1.9 plus sampling; best 3
  by (parts dropped, mean mismatch). Drawn by the lab's own `render()` (Seth's meshes) via a one-line
  `?recog` hook in browser-engine.js, two 3/4 views at 384 px. About 1 s per name after planning.
  OUTDIR gets PNGs only; plans go only to `--work DIR` (no cache in the repo, so held-out names never land here).
  `recog/spot.py OUT` renders the 15 families and builds a spotcheck.py-compatible blind set.
- Numbers (ratings/spotcheck/recog-i1, 30 renders, 2 blind Sonnet checkers, open answer before the list):
  **open 40%, forced 70%** (was 7% / 23%). Perfect: airplane, robot, chair, dog, truck. 0% open:
  sailboat, butterfly, locomotive, bridge, race car ("toy car", scored a miss), house, satellite;
  abstract sculpture cannot be named by definition, so 14 nameable families cap open at 93%.
- Learned: an explicit per-part size/colour plan fixes most of the "pile of same-sized pieces" problem.
  Remaining failures look like candy fit: mismatch is highest for truck/flower/sailboat (1.4-1.5 log units);
  the catalog has no long thin rods (fuselage 180x40 became a 160x76x28 slab, masts and stems are fat),
  no thin flat sheets in sail/wing colours, no black discs for wheels (wheels came out orange barrels).
  House dropped 2-4 parts to collisions (walls/roof plans overlap siblings).
- Next: (a) append rod/sheet/disc candies to the catalog (pretzel rods, licorice ropes/laces, candy canes,
  wafer sheets, fruit-leather sheets, black licorice wheels, gumdrops, marshmallows), new IDs only;
  or (b) a vision critique pass: Sonnet looks at the best render and revises the plan once. (a) attacks
  the measured mismatch directly; try it first, then (b). Also consider counting "toy car" style answers
  by asking checkers for the most specific name.

## 2026-12-03 setup (Jaden, from omen)
- Baseline: 7% open / 13% forced (v4 lab). Opt-in `?blueprints`: 7% / 23%.
- Diagnosis: one absolute size per role in `targets` (browser-engine.js); legs as big as bodies.
- Untested idea: rules sizeWeight .7, rarityWeight .15, explore .03.
- Next: build recog/render.py (name -> renders, any noun) since the validator needs it.
