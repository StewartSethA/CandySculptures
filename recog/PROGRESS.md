# Recognizability loop progress (newest first)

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
