# Human rating UI ("Candy Sculpture Showdown")

Two sculptures side by side; press ← or → for the one you prefer. Every pick
is saved, so the pile of picks becomes ground truth that the automatic judges
(run.py's proxies, the browser lab's CLIP judge) can be checked against and
later trained on.

![Screenshot](screenshot.jpg)

## Run it

```sh
# 1. Get something to rate. Either:
#    - in the browser lab (browser.html) press Export and save the file into ratings/runs/
#    - or run `python run.py`, which writes results.json
# 2. Start the server (standard library only, no pip installs):
python rating/server.py
# 3. Open http://localhost:8765
```

With no arguments it rates every `.json` in `ratings/runs/`, or `results.json`
if that folder is empty. `--results a.json b.json` picks files by hand.
`--host 0.0.0.0` lets other machines on a trusted network rate too (there is
no login). `?rater=NAME` in the URL skips the name prompt.

| Key | Action |
|---|---|
| ← / → | pick the left / right sculpture |
| ↓ or space | can't decide (recorded as a skip, counts for neither) |
| U or Backspace | undo your last pick and see that pair again |
| L | leaderboard |
| M | mute |
| drag | spin both sculptures together |

## Live link and learned judge

Open the lab **from the rating server** (`http://localhost:8765/browser.html`)
and the two talk to each other while a run is going:

1. The lab sends every candidate to the server as it is made
   (`human-link.js` -> `POST /api/candidates`), so they show up for rating
   straight away. New arrivals are shown first.
2. `judge.py` (needs numpy) fits a model to the picks: the chance A is chosen
   over B from the difference of their features (18 geometry numbers plus the
   lab's 512-number CLIP embedding when it sent one). It refits every 5 picks.
3. The server tells the lab the judge's score for each candidate. The lab
   blends it into the candidate's score with weight `E.human` (default 0.3)
   only while the judge is "steering".
4. The judge steers only when it has at least 40 picks and predicts held-out
   picks (5-fold) better than both 55% and the lab's own score does on the
   same pairs. Otherwise it changes nothing. The rating page footer and the
   leaderboard show its current state.
5. Half of all pairs are chosen as close calls according to the judge, since
   those teach it most.

Tested so far: the judge on simulated picks, and the link with the lab in
"geometry preview" mode (candidates arrive, pairs are served). Not yet tested
end to end: a CLIP-judged run with a steering judge, because headless test
browsers here have no WebGPU.

A lab hosted elsewhere can use a rating server with
`browser.html?ratings=http://localhost:8765` (add `--allow-origin` on the
server for origins other than localhost).

## Without a server (the live demo)

Opened from a plain static host such as GitHub Pages (the joke ads in the
lab link here), the page finds no rating server and switches to demo mode:
it serves the bundled set in `demo-pool.json`, keeps picks in that browser's
localStorage, and offers a "download my picks" button. The downloaded file is
in the same format as `ratings/votes.jsonl`, so its lines can be appended
there.

## What the rater sees, and does not see

Shown: a 3D model of each sculpture, candy cost, build minutes, piece count,
difficulty (or number of candy kinds for browser-lab runs) and which candies
it uses. Not shown until after the pick: the family label ("sailboat"),
candidate ID, generation, machine score, and whether the machine picked it.
The point is to find out what people prefer without telling them what the
generator meant to build. The footer names both sculptures once you have
chosen.

Cylinders are drawn round here when the shape is unambiguous, while the
browser lab's own renderer (and so its CLIP judge) sees boxes. People are
rating a slightly nicer picture than the machine judge gets.

## Data

Everything lands in `ratings/` at the repo root.

- `votes.jsonl`: one line per action, appended, never rewritten. A vote looks
  like `{"type":"vote","rater":"jaden","left":"s5f83449ea4","right":"seec1369370","winner":"s5f83449ea4","ms":1822,"t":"2026-12-03T15:05:36-0700"}`.
  `winner` is `null` for a skip; `ms` is how long the pair was on screen.
  `{"type":"undo","rater":"jaden"}` cancels that rater's most recent vote.
- `pool.jsonl`: the definition (pieces, positions, cost) of every sculpture
  ever offered for rating, keyed by the same ID the votes use.
- `runs/`: browser-lab export files to rate. Not committed (they embed PNGs
  and run to several MB).

A sculpture's ID is a hash of which candy sits where, so the same build has
the same ID in every run and old votes keep counting when a new run contains
it again. Identical builds within the loaded files are shown once.

## How pairs are chosen

A sculpture that has been shown least so far, against one this rater has not
yet compared it with. Half the time the opponent is one with a similar current
rating, since close calls are the informative ones. Left/right is random.

The leaderboard is Elo (K = 24, start 1000) over all votes in file order. It
is a quick readout, not the final analysis.

## API

`GET /api/sculptures`, `GET /api/pair?rater=`, `GET /api/leaderboard`,
`POST /api/vote {rater,left,right,winner,ms}`, `POST /api/undo {rater}`.
