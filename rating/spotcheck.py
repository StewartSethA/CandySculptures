"""Blind recognizability spot-check (Jaden's side; see AGENTS.md, "recognizability").

  python rating/spotcheck.py make  EXPORT.json OUT_DIR [--per-family 3] [--seed 0]
  python rating/spotcheck.py score OUT_DIR

`make` takes a browser-lab Export file and writes a sample of its renders
(the lab's own PNGs, so exactly what its CLIP judge sees) as OUT_DIR/01.png,
02.png ... with no labels, plus OUT_DIR/key.json (code -> candidate id and
intended family) and OUT_DIR/families.txt (the list of possible families,
shuffled). Give a checker the PNGs and families.txt, never key.json.

A checker writes OUT_DIR/answers-NAME.json: {"01": {"open": "a dog", "pick": "dog"}, ...}
where "open" is what they would call it with no list and "pick" is their best
choice from families.txt. `score` reports, per family and overall, how often
the pick matched (forced choice; chance is 1/number of families) and how often
the open answer contained the family name. Success criterion (AGENTS.md):
a fresh agent names most renders, i.e. open-answer hit rate above 50%.
"""
import base64
import glob
import json
import os
import random
import sys
from collections import defaultdict


def make(export, out, per_family=3, seed=0):
    xs = [x for x in json.load(open(export))["results"] if (x.get("image") or "").startswith("data:image/png")]
    by = defaultdict(list)
    for x in xs:
        by[x["family"]].append(x)
    rng = random.Random(seed)
    pick = []
    for fam, group in sorted(by.items()):
        # Prefer the lab's best-scored, else the latest generation: the ones that would reach people.
        group.sort(key=lambda x: (x.get("score") is not None, x.get("score") or 0, x.get("generation", 0)), reverse=True)
        pick += group[:per_family]
    rng.shuffle(pick)
    os.makedirs(out, exist_ok=True)
    key = {}
    for i, x in enumerate(pick, 1):
        code = f"{i:02d}"
        open(os.path.join(out, code + ".png"), "wb").write(base64.b64decode(x["image"].split(",", 1)[1]))
        key[code] = dict(id=x["id"], family=x["family"], generation=x.get("generation"),
                         guess=(x.get("visual") or {}).get("guess"))
    json.dump(dict(export=os.path.basename(export), key=key), open(os.path.join(out, "key.json"), "w"), indent=1)
    fams = sorted(by)
    rng.shuffle(fams)
    open(os.path.join(out, "families.txt"), "w").write("\n".join(fams) + "\n")
    print(f"{len(pick)} renders from {len(fams)} families -> {out}")


def norm(s):
    return " ".join(str(s or "").lower().replace("_", " ").replace("-", " ").split())


def score(out):
    key = json.load(open(os.path.join(out, "key.json")))["key"]
    nfam = len(open(os.path.join(out, "families.txt")).read().splitlines())
    fam = defaultdict(lambda: [0, 0, 0])  # n, pick hits, open hits
    for path in sorted(glob.glob(os.path.join(out, "answers-*.json"))):
        for code, a in json.load(open(path)).items():
            if code not in key:
                continue
            f = norm(key[code]["family"])
            r = fam[f]
            r[0] += 1
            r[1] += norm(a.get("pick")) == f
            r[2] += f in norm(a.get("open")) or f.rstrip("s") in norm(a.get("open"))
    n = sum(r[0] for r in fam.values())
    if not n:
        return print("no answers yet")
    lines = [f"{'family':16} {'n':>3} {'pick':>6} {'open':>6}"]
    for f, (k, p, o) in sorted(fam.items(), key=lambda kv: -kv[1][2] / kv[1][0]):
        lines.append(f"{f:16} {k:3d} {p / k:6.0%} {o / k:6.0%}")
    P, O = sum(r[1] for r in fam.values()) / n, sum(r[2] for r in fam.values()) / n
    lines.append(f"{'ALL':16} {n:3d} {P:6.0%} {O:6.0%}   (forced-choice chance {1 / nfam:.0%}; pass = open > 50%)")
    report = "\n".join(lines)
    open(os.path.join(out, "report.txt"), "w").write(report + "\n")
    print(report)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["make"]:
        opts = dict(zip(a[3::2], a[4::2]))
        make(a[1], a[2], int(opts.get("--per-family", 3)), int(opts.get("--seed", 0)))
    elif a[:1] == ["score"]:
        score(a[1])
    else:
        print(__doc__)
