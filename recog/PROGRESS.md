# Recognizability loop progress (newest first)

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
