# Recognizability loop progress (newest first)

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
