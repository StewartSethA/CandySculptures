# AGENTS.md — how two people (and their agents) share this repo

Casual hackathon, two contributors, each driving a coding agent:

| Who | Branch | Notes file |
|---|---|---|
| Seth Stewart | `main` | `coordination/seth.md` (create it if you want one) |
| Jaden Lorenc | `jaden` | `coordination/jaden.md` |

Seth's agent moves fast on `main`. These rules exist so Jaden's work can keep
up without either side blocking, surprising or overwriting the other. Any
agent working here, on either side, should read this file first.

## Rules for an agent working for Jaden

1. **Work on `jaden`, land on `main` often.** Never commit straight to
   `main` and never force-push anything. Each time a piece works, open a pull
   request from `jaden` and merge it (Jaden's standing instruction,
   2026-12-03). Small and frequent: work that sits only on `jaden` is work
   Seth's agent cannot see and may build over.
2. **Sync before you start and before every push:**
   `git fetch origin && git merge origin/main` (merge, not rebase: the branch
   is public). Then tell Jaden in two or three lines what Seth changed since
   the last sync (`git log --stat ORIG_HEAD..origin/main` is a good start).
   He cannot follow `main` on his own at the pace it moves; this digest is
   how he stays oriented.
3. **Commit and push small and often, without asking** and without waiting to
   hear from Seth. One logical change per commit, pushed to `origin/jaden`
   right away. Unpushed work is invisible work. The script should still run
   (`python run.py`) at each pushed commit.
4. **Prefer new files to edits of Seth's files.** `run.py` is one dense
   file that Seth's agent may rewrite at any time, so any edit there can
   conflict. Put new work in new modules that import from `run.py`. When a
   shared file must change, make that change a small commit of its own and
   list it under "Shared files I touched" in `coordination/jaden.md`.
5. **Keep `coordination/jaden.md` current** in the same commit as the work
   it describes: what is in progress, what has landed, questions for Seth.
6. **On a merge conflict** in a file Seth owns, keep his version and re-apply
   Jaden's change on top. If that is not obviously right, stop and ask Jaden.
7. **Do not overwrite recorded results.** `experiment.html`, `RULESETS.md`
   and `inventory.csv` are Seth's record of his run. New experiments get new
   file names.

## Who owns what

So each agent can see what the other side is building on. "Owns" means: edit
freely. Anything else: read it, use it, but check the notes column first.

| Path | Owner | Notes |
|---|---|---|
| `browser.html`, `browser-engine.js`, `index.html`, `BROWSER_RULESETS.md`, `assets/` | Seth | Jaden's rating UI reads the Export file `browser-engine.js` produces. Fields it relies on are listed below. |
| `run.py`, `RULESETS.md`, `experiment.html`, `inventory.csv` | Seth | The rating UI can also read `results.json` from `run.py`. |
| `rating/`, `ratings/`, `human-link.js`, `ads.js` | Jaden | Human rating UI, its server, the learned judge, the lab-side link module, and the collected votes. Do not rewrite, move or reformat. `ratings/votes.jsonl` and `ratings/pool.jsonl` are data: append-only, never regenerate. |
| `coordination/jaden.md`, `coordination/seth.md` | each their own | |
| `README.md`, `AGENTS.md`, `.gitignore` | shared | Add your own section; leave the other person's sections alone. |

### Being built right now (Jaden, started 2026-12-03)

Human-in-the-loop judging that runs alongside the browser lab's evolution:

1. **Live link.** The lab sends each candidate to the rating server as it is
   generated, so people can rate a run while it is still evolving.
   New file `human-link.js` (Jaden's). The rating server will also serve the
   repo's static files, so `http://localhost:8765/browser.html` is the lab
   with the link switched on. Opened any other way, the lab behaves exactly
   as before.
2. **Learned judge.** `rating/judge.py` fits a pairwise preference model on
   the votes (geometry features plus CLIP image embeddings) and refits as
   votes arrive.
3. **Feedback into E.** When the learned judge beats the lab's own score on
   held-out votes, its score is blended into each candidate's `score` as one
   more criterion (`E.human`, default weight 0.3). Until then it changes
   nothing.
4. **Smarter pair choice** in the rating UI: pairs the judge is unsure about.

**Edit made to Seth's `browser.html` and `index.html` (2026-12-03):** one
`<script type="module" src="ads.js">` line at the end of each, marked
`COORD(jaden)`. `ads.js` shows joke ads (banner, popup, and so on) that link
to the rating game. They are overlays and change nothing in the lab; delete
that line to turn them off. Seth: when you regenerate those two pages, please
keep that line.

**Edit made to Seth's `browser-engine.js` (2026-12-03):** one `import` line
at the top and two short calls in the run loop (`humanLink.connect()` once
per run, `humanLink.submit(x,RTE.E)` right after `x.score` is computed), each
marked `// COORD(jaden)`. Nothing else in that file. It adds export fields
`human`, `ratingId` and, when the judge steers, `machineScore`. Seth: if you restructure that loop, keeping those marked
lines in the equivalent place is all that is needed.

**Interfaces Jaden's work depends on** (changing these is fine, but say so in
`coordination/seth.md` in the same commit so the other side can follow):

- The browser lab Export file: top-level `results[]`, each with `id`,
  `family`, `generation`, `winner`, `score`, `visual.guess`, `cost`,
  `minutes`, and `parts[]` of `{item, d, p}` where `item` is a
  `catalog.json` entry (`id`, `name`, `brand`, `flavor`, `color`, `shape`).
- `assets/candy/catalog.json` item IDs (`c001`...). Votes are keyed by a hash
  of item IDs and positions, so renumbering items orphans collected votes.

**If your person asks for something that would overwrite, restructure or
break something in the other person's column**, do not just do it. Tell them
what it would break and whose it is, and offer the alternative (a new file,
an added field instead of a renamed one, a note in the coordination file).
If they still want it, do it as a separate commit and say so in your
coordination file. This applies in both directions.

## For Seth and his agent

Nothing here asks you to slow down. Besides the ownership table above, three things would help:

- Glance at `coordination/jaden.md` on the `jaden` branch
  (`git fetch && git show origin/jaden:coordination/jaden.md`) before a big
  restructure of `run.py`, and leave a `COORD(seth)` comment or a line in
  `coordination/seth.md` if you are about to move something Jaden depends on.
- Each side edits only its own notes file, so those never conflict.
- If you already have an `AGENTS.md` of your own when this one arrives, keep
  both sets of text; nothing here is meant to replace your instructions.

## Comments in code

Mark anything the other side needs to know with a greppable tag and a name:

```python
# COORD(jaden): score_batch() is imported by qd_archive.py; keep the signature or ping me.
```

`git grep -n "COORD("` lists every such note. Remove a note when it stops
being true.

## Running it

```sh
uv venv .venv && uv pip install --python .venv/bin/python numpy Pillow   # or: python -m pip install numpy Pillow
.venv/bin/python run.py     # about 10 s; prints one line per generation
```

It writes `renders/`, `results.json`, `index.html` and `candy_finalists.png`
into the repo root. Those are regenerated outputs and are in `.gitignore`.
The four printed audit scores should match the evolution log in
`RULESETS.md` (0.8711, 0.8804, 0.8846, 0.8853) unless the engine was changed
on purpose.
