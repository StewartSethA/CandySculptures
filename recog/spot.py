"""Build a blind spot-check set from recog/render.py output (Jaden's).

  python recog/spot.py OUT [--per 2] [--names "a,b,..."] [--seed 0]

Runs render.py for the names (default: the lab's 15 families) into OUT/raw (PNGs) and
OUT/work (part lists), then copies <per> renders per name to OUT/01.png ... in
shuffled order with OUT/key.json and OUT/families.txt in the format that
`rating/spotcheck.py score OUT` reads. Give checkers the numbered PNGs and families.txt only.
"""
import argparse
import json
import os
import random
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FAMILIES = ["sailboat", "airplane", "robot", "race car", "locomotive", "tower", "butterfly", "bridge",
            "satellite", "house", "dog", "truck", "flower", "chair", "abstract sculpture"]


def slug(name):
    return "-".join(name.strip().lower().split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--per", type=int, default=2)
    ap.add_argument("--names")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--templates", help="template dir for render.py (default: assets/templates)")
    a = ap.parse_args()
    names = [n.strip() for n in a.names.split(",")] if a.names else FAMILIES
    raw, work = os.path.join(a.out, "raw"), os.path.join(a.out, "work")
    cmd = [sys.executable, os.path.join(HERE, "render.py"), raw, *names, "--work", work]
    subprocess.run(cmd + (["--templates", a.templates] if a.templates else []), check=True)
    rng = random.Random(a.seed)
    pick = [(n, k) for n in names for k in range(1, a.per + 1) if os.path.exists(os.path.join(raw, f"{slug(n)}-{k}.png"))]
    rng.shuffle(pick)
    key = {}
    for i, (n, k) in enumerate(pick, 1):
        code = f"{i:02d}"
        shutil.copy(os.path.join(raw, f"{slug(n)}-{k}.png"), os.path.join(a.out, code + ".png"))
        key[code] = dict(id=f"{slug(n)}-{k}", family=n)
    json.dump(dict(export="recog/render.py", key=key), open(os.path.join(a.out, "key.json"), "w"), indent=1)
    fams = list(names)
    rng.shuffle(fams)
    open(os.path.join(a.out, "families.txt"), "w").write("\n".join(fams) + "\n")
    print(f"{len(pick)} renders from {len(names)} names -> {a.out}")


if __name__ == "__main__":
    main()
