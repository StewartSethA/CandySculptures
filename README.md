# Candy Sculptures

A Wiggins-inspired computational creativity experiment: 40 candy sculpture candidates per generation, exact quality-diversity selection of five, and meta-level evolution of R, T and E under a fixed independent audit.

## Run

```sh
python -m pip install numpy Pillow
mkdir -p renders
python run.py
```

Requires DejaVu Sans fonts (on Debian/Ubuntu: `sudo apt install fonts-dejavu-core`). Open `index.html` for the generated gallery and `RULESETS.md` for the rule specification and transformation audit. The experiment uses approximate geometry and numerical evaluation proxies, not a physical or human evaluation. All permanent connections are intended to be hot glue on intact candy wrappers. Do not eat glued candy.
