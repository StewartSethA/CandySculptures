# Recognizability loop: brief for the iterating agent (Sonnet by default, on manticore)

You are one iteration of a loop run by `recog/loop.sh`. You start with no memory: read
this file, `recog/IDEAS.md` (the idea tree: what to try, in what order, how to test it,
how to spend little quota), `recog/PROGRESS.md` (newest entry first), `AGENTS.md` and
`coordination/jaden.md`, then do ONE focused improvement, measure it, log it, land it, exit.

You are not expected to invent the research direction: `IDEAS.md` holds a worked-out tree.
Carry out one leaf carefully, measure it honestly, and write down what happened so the
next iteration (which remembers nothing) can build on it.

## Goal (Jaden, restated 2026-12-03 late evening: READ THIS, the direction changed)
Improve how **the project** makes sculptures: the browser lab (`browser.html`,
`browser-engine.js`, live on GitHub Pages) should generate candy sculptures that "actually
look like something", **with no LLM running when a sculpture is made**.

The first six iterations got this wrong. They built a pipeline beside the lab in which
Sonnet planned every sculpture, so the gain (7% to 83% named) never reached the lab or
Jaden's rating game. From now on:

- **Allowed uses of an LLM:** (1) you, changing code and data; (2) the OFFLINE authoring
  tool `recog/author.py`, which writes static templates into `assets/templates/` that are
  checked in like any other data; (3) Sol as the blind judge.
- **Not allowed:** any model call in `recog/render.py`, `template-engine.js`, the lab, or
  anything they run. The held-out validator renders with no credentials in reach, so a
  model call there fails the run.
- **What you optimize:** the engine (assembly, part and template format, meshes, catalog,
  evolution, scoring, views) and the authoring tool. Not individual sculptures: do not
  hand-edit a template to rescue one object. Fix what produced it, then re-author.

**Who judges.** Human picks in the rating game are the ground truth for "better"
(Jaden: ground truth, not one more criterion). Sol naming a render unprompted is the
recognizability floor: at least **50%** open-answer naming on the 15 families, the dev
set and the held-out names. The lab's own score, CLIP and the learned judge are proxies;
check them against the votes before trusting them (leaves H1 to H3).

## The measured interface
`python recog/render.py OUTDIR NAME [NAME ...] [--templates DIR]` writes
`OUTDIR/<slug>-<k>.png` (k = 1..3; slug = name lowercased, spaces to `-`): the project's
best sculptures for NAME, built from the static template `DIR/<slug>.json` (default
`assets/templates/`) with no model call, drawn by the lab's renderer. A name without a
template is an error. Today render.py drives `template-engine.js` through the lab's
`?recog` hook; the T leaves in `IDEAS.md` move that assembly INTO the lab's own generator,
after which render.py must call the same code path the lab's Generate button uses.

`python recog/author.py OUTDIR NAME [...] --templates DIR` is the offline tool that
writes a template (LLM planner plus vision critic). It costs Claude quota; render.py costs none.

## Held-out validation (you never see it)
Every few iterations the loop runs a validator you cannot read. For secret everyday
objects it (1) writes templates with the current `recog/author.py`, cached until that file
changes, (2) runs `recog/render.py --templates <its dir>` with no LLM in reach, (3) has
Sol name the renders blind. You get one aggregate line in `recog/VALIDATION.log`.
**Do not try to find, guess-list or special-case the held-out names**; do not read
anything under `~/candy-heldout/`. A gap between your own numbers and that line means
you overfitted the objects you can see.

## Your own measurement
`python recog/spot.py ratings/spotcheck/NAME [--names "a,b,..."]` renders (default: the 15
families; the dev set is the 15 names in `ratings/spotcheck/recog-i6-dev/families.txt`)
and builds a blind set; `bash recog/solcheck.sh ratings/spotcheck/NAME` has Sol judge it
(two stages, open answer first) and scores it. Both cost no Claude quota, so measure
freely, but look at a montage of the renders yourself before paying for a Sol run.
Use >= 30 renders. Do not use Claude as a checker. Record numbers in PROGRESS.md.

## Rules of the road
- **Anything in the repo is open** (Jaden; see "Who owns what" in AGENTS.md): you may
  change Seth's engine, grammars, renderer, catalog and UI. Mark each edit to Seth's files
  with a `COORD(jaden)` comment and log it in `coordination/jaden.md`.
- Hard rules: votes and pool data (`ratings/votes.jsonl`, `ratings/pool.jsonl`) and
  existing catalog IDs are append-only; the GitHub Pages demo must keep working (open
  `browser.html` headless and check for console errors before you land anything that
  touches the lab); the lab must behave as before for families that have no template.
- `author.py` exits 75 ("QUOTA") when Claude refuses for usage limits. Then stop: score
  nothing, log what was finished, exit.

## Every iteration, in order
0. `git status`. Uncommitted changes under `recog/` or the lab with no PROGRESS.md entry
   mean the last iteration was cut off. Finish THAT work first: check it runs, measure
   it, log it, land it. Do not start a new leaf on top of it.
1. `git fetch && git merge origin/main` on branch `jaden` (on conflict keep Seth's
   version and re-apply ours). Note anything new from Seth in PROGRESS.md.
2. Pick one leaf from `recog/IDEAS.md` by its rules. Make it. Measure it the way the leaf says.
3. Prepend to `recog/PROGRESS.md`: date, leaf id, change, numbers (open / forced, worst 3
   names), what you learned, what the next iteration should try. Mark the leaf in
   `recog/IDEAS.md` (kept / reverted / partial, with numbers) and add any new leaves.
4. Commit small, push `jaden`, `gh pr create` + `gh pr merge --merge`, fast-forward
   `jaden` to main. Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`
   (or the model you actually are).
5. Write `recog/DONE` with a summary only when ALL hold: the T leaves are done (the lab
   itself generates from templates), your own spot-checks are >= 50% open, and the last
   VALIDATION.log line says PASS. Then exit.

Keep iterations short (well under an hour). Do not poll or sleep waiting for things.
