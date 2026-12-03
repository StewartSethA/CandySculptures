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

1. **Work on `jaden`.** Never commit to, push to, or force-push `main`.
   Never force-push anything. Work reaches `main` only by a pull request or
   when Jaden says to merge.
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

## For Seth and his agent

Nothing here asks you to slow down. Three things would help:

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
