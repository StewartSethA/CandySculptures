"""Append building-shape candies to assets/candy/catalog.json (recog loop, iteration 2; Jaden's).

  python recog/add_candies.py          # appends any of the items below not already present (by name)

Why: iteration 1's assembler had no long thin rods (masts, stems, legs, antennae), no thin flat
sheets in sail/wing/wall colours, no black discs for wheels, and catalog colours are per-brand
wrapper colours. These are unwrapped pieces in their own colours. Append-only: new IDs after the
current last one, existing items are never touched (votes key on IDs).
"""
import json
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = os.path.join(REPO, "assets", "candy", "catalog.json")

M = {  # kind -> (mesh, roundness, flatness, rigidity)
    "tube": ("cylinder", .9, .1, .8),
    "lace": ("cylinder", .95, .05, .2),
    "slab": ("box", .05, .95, .5),
    "disc": ("cylinder", .9, .7, .8),
    "sphere": ("ellipsoid", 1, .03, .9),
    "cup": ("frustum", .7, .3, .4),
    "cone": ("cone", .6, .1, .7),
    "brick": ("box", .1, .4, .8),
    "egg": ("ellipsoid", 1, .1, .6),
    "tub": ("cylinder", .9, .2, .9),
    "dome": ("dome", .9, .4, .7),
}
# (brand, flavor, format, type, kind, dims mm, unit cost $, colour)
ROWS = []
for fl, col in [("peppermint", "#f1e4e2"), ("cherry", "#c8202f"), ("lemon", "#f2d33c"), ("lime", "#55b83a"),
                ("blue raspberry", "#2f6ccf"), ("grape", "#6a3a9a"), ("orange", "#f08a24"), ("root beer", "#7a4a28"),
                ("licorice", "#1d1a1a")]:
    ROWS.append(("Old-fashioned candy sticks", fl, "single stick", "hard", "tube", [127, 10, 10], .25, col))
for fl, col in [("chocolate", "#4b2a1c"), ("strawberry", "#e98fa8"), ("matcha", "#8fb46b"), ("cookies and cream", "#ece6d8")]:
    ROWS.append(("Pocky", fl, "single stick", "bar", "tube", [135, 5, 5], .08, col))
for fl, col in [("strawberry", "#d8263a"), ("blue raspberry", "#2c79d6"), ("green apple", "#6cc23c"), ("lemonade", "#f4d84a")]:
    ROWS.append(("Sour Punch straws", fl, "single straw", "roll", "tube", [140, 10, 10], .12, col))
for fl, col in [("red", "#c81e2c"), ("black", "#1b1717"), ("blue", "#2a62c8"), ("green", "#3fa83a")]:
    ROWS.append(("Gustaf's licorice laces", fl, "single lace", "roll", "lace", [240, 5, 5], .06, col))
ROWS += [
    ("Twizzlers", "strawberry twist", "single twist", "roll", "tube", [175, 14, 14], .1, "#c8202a"),
    ("Twizzlers", "black licorice twist", "single twist", "roll", "tube", [175, 14, 14], .1, "#1e1a1a"),
    ("Snyder's", "pretzel rod", "single rod", "bar", "tube", [200, 13, 13], .12, "#b8763a"),
    ("Snyder's", "milk chocolate dipped pretzel rod", "single rod", "bar", "tube", [200, 17, 17], .55, "#5a3420"),
    ("Snyder's", "white fudge dipped pretzel rod", "single rod", "bar", "tube", [200, 17, 17], .55, "#f1ece0"),
    ("Pirouline", "vanilla wafer roll", "single roll", "roll", "tube", [120, 13, 13], .2, "#dcb676"),
    ("Bob's", "candy cane", "single cane", "hard", "tube", [150, 12, 12], .2, "#e05a5a"),
    ("Bob's", "mini candy cane", "single cane", "hard", "tube", [62, 6, 6], .06, "#e05a5a"),
]
for fl, col in [("strawberry", "#d0213a"), ("blue raspberry", "#2b6fd1"), ("lemon", "#f2d23a"), ("green apple", "#5cb83c"),
                ("grape", "#6a2f8a"), ("tropical orange", "#f2862a")]:
    ROWS.append(("Fruit Roll-Ups", fl, "unrolled sheet", "bar", "slab", [125, 125, 2], .3, col))
for fl, col in [("apricot", "#e0922f"), ("grape", "#5c2a5a"), ("cherry", "#8a1a2a")]:
    ROWS.append(("Stretch Island fruit leather", fl, "single strip", "bar", "slab", [190, 75, 2], .45, col))
for fl, col in [("strawberry", "#d42a3a"), ("blue raspberry", "#2a72d8"), ("green apple", "#64c03a"), ("rainbow", "#e8548a")]:
    ROWS.append(("Sour Punch", fl + " belt", "single belt", "bar", "slab", [200, 25, 3], .15, col))
for fl, col in [("cherry", "#d42a3a"), ("blue raspberry", "#2a62c8"), ("white mystery", "#f2efe8"), ("watermelon", "#57b84a"),
                ("orange", "#f39a2c"), ("grape", "#6b3f9e"), ("lemon", "#f3d63c"), ("black", "#222020")]:
    ROWS.append(("Airheads", fl, "unwrapped bar", "bar", "slab", [114, 29, 5], .25, col))
ROWS += [
    ("After Eight", "dark chocolate thin mint", "single thin", "bar", "slab", [75, 75, 4], .15, "#3a2218"),
    ("Lindt Classic Recipe", "white chocolate", "large bar", "bar", "slab", [180, 80, 9], 2.5, "#f1ead6"),
    ("Hershey's", "cookies 'n' creme giant bar", "unwrapped giant bar", "bar", "slab", [230, 95, 12], 3.5, "#e9e3d6"),
    ("Hershey's", "milk chocolate giant bar", "unwrapped giant bar", "bar", "slab", [230, 95, 12], 3.5, "#5b3322"),
    ("Peppermint bark", "white chocolate peppermint", "slab", "bar", "slab", [150, 100, 6], 2.0, "#f3eee6"),
    ("Honey Maid", "graham cracker", "full sheet", "bar", "slab", [125, 62, 4], .1, "#c9935a"),
    ("Keebler", "chocolate graham cracker", "full sheet", "bar", "slab", [125, 62, 4], .1, "#5a3826"),
    ("Rice Krispies Treats", "original", "unwrapped bar", "bar", "brick", [95, 55, 20], .4, "#e8cf98"),
    ("Haribo", "black licorice wheel", "single wheel", "roll", "disc", [45, 45, 10], .12, "#1c1818"),
    ("Haribo", "red licorice wheel", "single wheel", "roll", "disc", [45, 45, 10], .12, "#c4202e"),
    ("Oreo", "original cookie", "single cookie", "bar", "disc", [45, 45, 10], .1, "#2a201c"),
    ("Oreo", "mini cookie", "single cookie", "bar", "disc", [30, 30, 8], .05, "#2a201c"),
    ("Golden Oreo", "golden cookie", "single cookie", "bar", "disc", [45, 45, 10], .1, "#d8b26a"),
    ("Chocolate coins", "gold foil large", "single coin", "bar", "disc", [38, 38, 4], .2, "#d4af37"),
    ("Chocolate coins", "silver foil", "single coin", "bar", "disc", [30, 30, 3], .15, "#c4c7cc"),
    ("Necco", "lemon wafer", "single wafer", "hard", "disc", [30, 30, 3], .03, "#f1e08a"),
    ("Necco", "lime wafer", "single wafer", "hard", "disc", [30, 30, 3], .03, "#a8d48a"),
    ("Necco", "wintergreen wafer", "single wafer", "hard", "disc", [30, 30, 3], .03, "#f1c6d0"),
    ("Jet-Puffed", "marshmallow", "single regular", "pouch", "disc", [32, 32, 28], .04, "#f6f3ee"),
    ("Jet-Puffed", "campfire jumbo marshmallow", "single jumbo", "pouch", "disc", [48, 48, 40], .1, "#f6f3ee"),
    ("Jawbreaker", "giant", "single ball", "hard", "sphere", [60, 60, 60], 1.0, "#e64a8a"),
]
for fl, col in [("red", "#d42a2a"), ("blue", "#2a6ad4"), ("yellow", "#f2cf2a"), ("green", "#3fae4a"), ("white", "#f4f2ec"),
                ("black", "#1e1c1c")]:
    ROWS.append(("Gumballs", fl, "single gumball", "hard", "sphere", [25, 25, 25], .05, col))
for fl, col in [("cherry", "#d02a34"), ("lime", "#4fb440"), ("lemon", "#f0d03a"), ("orange", "#f08a2a"), ("grape", "#6a3592")]:
    ROWS.append(("Brach's gumdrops", fl, "single drop", "pouch", "cup", [22, 22, 20], .04, col))
ROWS += [
    ("Joy", "sugar cone", "single cone", "box", "cone", [120, 50, 50], .25, "#c8873e"),
    ("Joy", "cake cup cone", "single cone", "box", "cup", [70, 50, 50], .2, "#e8c98a"),
    ("Hershey's Kisses", "milk chocolate unwrapped", "single kiss", "pouch", "cone", [24, 24, 22], .05, "#4a2a1c"),
]

# Iteration 5: big round pieces. The largest ball was 60 mm and the largest cylinder 48 mm, so a mug
# body, teapot belly, fish body, mushroom cap or umbrella canopy became a grid of small copies (read as
# "jetpack with four tanks", "toy tank"). Each comes in several colours.
SOLID = [("red", "#d22a2e"), ("blue", "#2a62c8"), ("yellow", "#f2cf2a"), ("green", "#2f9e44"), ("white", "#f4f2ec"),
         ("black", "#1e1c1c"), ("orange", "#f0862a"), ("purple", "#6a3a9a"), ("pink", "#ec8fb4"), ("brown", "#6b4226")]
FOIL = [("red", "#c8202e"), ("blue", "#2a5cc0"), ("green", "#2a8a40"), ("gold", "#d4af37"), ("silver", "#c4c7cc"),
        ("purple", "#6a3592"), ("pink", "#e8789e"), ("orange", "#ec7a22")]
for fl, col in SOLID:
    ROWS.append(("Jawbreaker", "3-inch " + fl, "single ball", "hard", "sphere", [76, 76, 76], 2.0, col))
for fl, col in FOIL:
    ROWS.append(("Hollow chocolate egg", fl + " foil large", "single egg", "pouch", "egg", [140, 100, 100], 4.0, col))
    ROWS.append(("Hershey's Kisses", "giant " + fl + " foil", "single giant kiss", "pouch", "cone", [95, 90, 90], 3.0, col))
for fl, col in SOLID:
    ROWS.append(("Candy melts", "molded dome " + fl, "large dome", "bar", "dome", [140, 140, 65], 4.0, col))
    ROWS.append(("Candy melts", "molded dome " + fl + " small", "small dome", "bar", "dome", [75, 75, 38], 1.5, col))
    ROWS.append(("Candy tub", fl + " canister", "single tub", "box", "tub", [120, 100, 100], 5.0, col))


def main():
    cat = json.load(open(CAT))
    have = {i["name"] for i in cat["items"]}
    n = max(int(i["id"][1:]) for i in cat["items"])
    added = []
    for brand, flavor, fmt, typ, kind, dims, cost, color in ROWS:
        name = f"{brand} {flavor} — {fmt}"
        if name in have:
            continue
        n += 1
        mesh, rnd, flat, rig = M[kind]
        iid = f"c{n:03d}"
        item = dict(id=iid, brand=brand, flavor=flavor, format=fmt, type=typ, name=name, dimensions_mm=dims,
                    unit_cost_usd=cost, color=color, shape="cylinder" if mesh in ("cylinder", "cone", "frustum", "ellipsoid", "dome") else "box",
                    image=f"assets/candy/{iid}.svg", source="https://www.walmart.com/search?q=" + "%20".join(f"{brand} {flavor}".split()),
                    verification="unverified modeled candidate (recog loop, building piece); variant/format may not exist",
                    morphology=dict(kind={"lace": "tube", "egg": "sphere", "tub": "tube"}.get(kind, kind), mesh=mesh,
                                    roundness=rnd, flatness=flat, rigidity=rig), geometry_version=2)
        cat["items"].append(item)
        added.append(item)
        d = "×".join(map(str, dims))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 150"><rect width="240" height="150" rx="12" fill="#f4f1eb"/>'
               f'<rect x="24" y="40" width="192" height="76" rx="4" fill="{color}"/><rect x="52" y="65" width="136" height="31" rx="5" fill="#fff" opacity=".91"/>'
               f'<text x="120" y="78" font-size="11" font-family="sans-serif" font-weight="bold" text-anchor="middle">{brand.replace("&", "&amp;")}</text>'
               f'<text x="120" y="90" font-size="8" font-family="sans-serif" text-anchor="middle">{flavor.replace("&", "&amp;")}</text>'
               f'<text x="120" y="136" font-size="9" font-family="sans-serif" text-anchor="middle">{item["morphology"]["kind"]} · {d} mm · est.</text></svg>')
        open(os.path.join(REPO, item["image"]), "w").write(svg)
    open(CAT, "w").write(json.dumps(cat, indent=2, ensure_ascii=False))  # the file's existing format, so the diff is a pure append
    print(f"added {len(added)} items: {added[0]['id'] if added else '-'} .. {added[-1]['id'] if added else '-'}; total {len(cat['items'])}")


if __name__ == "__main__":
    main()
