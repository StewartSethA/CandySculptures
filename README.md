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
