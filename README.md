# Candy Sculptures

A Wiggins-inspired computational creativity experiment: 40 candy sculpture candidates per generation, exact quality-diversity selection of five, and meta-level evolution of R, T and E under a fixed independent audit.

## Run

```sh
python -m pip install numpy Pillow
mkdir -p renders
python run.py
```

Requires DejaVu Sans fonts (on Debian/Ubuntu: `sudo apt install fonts-dejavu-core`). Open `index.html` for the generated gallery and `RULESETS.md` for the rule specification and transformation audit. The experiment uses approximate geometry and numerical evaluation proxies, not a physical or human evaluation. All permanent connections are intended to be hot glue on intact candy wrappers. Do not eat glued candy.

## Recorded experiment

- [Complete experiment gallery](experiment.html) — original report with 180 embedded PNG views (160 candidates and 20 reverse views), ingredient lists, instructions, estimates and scores. Download the HTML and open it in a browser.
- [Rule evolution log](RULESETS.md)
- [Candy inventory](inventory.csv) — estimated dimensions, mass, package count and prices used by the simulation; not local store stock.

Running `run.py` recreates the separate PNGs, `results.json`, the linked HTML gallery and the finalist contact sheet. The recorded gallery is self-contained.

## Browser visual evolution lab (new)

- [Open the browser lab](browser.html) (use static HTTP/HTTPS; not GitHub's code viewer).
- [Browser rules and limitations](BROWSER_RULESETS.md)
- [Expanded modeled asset library](assets/candy/catalog.json)

For local use: `python -m http.server 8000`, then open `http://localhost:8000/browser.html`. The original `run.py` regenerates `index.html`; `browser.html` is the stable browser-lab entry point. GitHub Pages source: main, root. The browser lab does not require ChatGPT; model weights download on first use. Visual inference has not been tested in a real browser in this session.

## Human rating UI

`rating/` is a pairwise rating game for people: two sculptures side by side, press ← or → for the one you prefer. It works on browser-lab exports and on `run.py` output, hides the family label and machine score until after each pick, and appends every pick to `ratings/votes.jsonl` so the automatic judges can be checked against (and later trained on) real preferences.

![Candy Sculpture Showdown](rating/screenshot.jpg)

```sh
# in the browser lab, press Export and save the file into ratings/runs/  (or: python run.py)
python rating/server.py        # standard library only
# open http://localhost:8765
```

Opened from that server (`http://localhost:8765/browser.html`), the lab sends candidates over as it makes them, and a judge trained on the picks feeds its score back into selection once it predicts held-out picks better than the lab's own score.

Keys: ← / → pick, ↓ can't decide, U undo, L leaderboard, drag to spin. It needs the small Python server (to save votes), so it does not run from GitHub Pages. Details, data format and how pairs are chosen: [rating/README.md](rating/README.md).
