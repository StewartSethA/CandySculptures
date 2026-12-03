#!/usr/bin/env python3
"""Pairwise human rating server for the candy sculptures. Standard library only.

    python rating/server.py            # then open http://localhost:8765

Shows two sculptures at a time and records which one the rater prefers.
Sculptures come from the browser lab's Export file or from run.py's
results.json. Votes are appended to ratings/votes.jsonl (one JSON object per
line, never rewritten). See rating/README.md.
"""
import argparse
import collections
import hashlib
import json
import random
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MAX_BODY = 4096


def _run_py_pieces(x, catalog):
    """Pieces from run.py's results.json (catalog value: name, dims, price, count, mass, color, shape, url)."""
    out = []
    for p in x["pieces"]:
        name, color, shape = catalog[p["k"]][0], catalog[p["k"]][5], catalog[p["k"]][6]
        out.append(dict(
            k=p["k"], name=name, short=re.sub(r" (snack-size|theater box|bar|roll)\b.*", "", name), color=color,
            shape="box" if shape == "box" else "cyl",
            style="mint" if shape == "mint" else p["k"] if p["k"] in ("life", "smart") else None,
            axis={"x": 0, "y": 1}.get(p["o"], 2), c=p["c"], d=p["d"]))
    return out


def _browser_pieces(x):
    """Pieces from the browser lab's exported candy-run.json (parts[].item is a catalog.json entry)."""
    out = []
    for p in x["parts"]:
        it, d = p["item"], p["d"]
        # The lab draws everything as a box. A catalog cylinder is drawn round
        # here when its axis is unambiguous (two equal sides, one odd one out).
        axis = next((i for i in range(3) if d[(i + 1) % 3] == d[(i + 2) % 3] != d[i]), None)
        cyl = it.get("shape") == "cylinder" and axis is not None
        words = (it.get("brand", "") + " " + it.get("flavor", "")).lower()
        style = None
        if cyl:
            style = "life" if "life savers" in words else "smart" if "smarties" in words else "mint" if "peppermint" in words else None
        out.append(dict(k=it["id"], name=it["name"], short=it.get("brand") or it["name"], color=it["color"],
                        shape="cyl" if cyl else "box", style=style, axis=axis if cyl else 0, c=p["p"], d=d))
    return out


def geometry_id(pieces):
    """Stable ID for a sculpture: a hash of which candy sits where. The same
    build gets the same ID in every run, so votes carry over between runs."""
    canon = sorted((p["k"], [round(v, 2) for v in p["c"]], [round(v, 2) for v in p["d"]]) for p in pieces)
    return "s" + hashlib.sha1(json.dumps(canon).encode()).hexdigest()[:10]


def load_sculptures(paths):
    """Read one or more result files and return the distinct sculptures in them.

    COORD(jaden): two input shapes are understood, and this function (with the
    two helpers above) is the only place that depends on them:
      * run.py's results.json: generations[].batch[] with id, family, selected,
        cost, minutes, difficulty, pieces[{k, o, c, d}], plus catalog.
      * browser-engine.js's Export file: results[] with id, family, generation,
        winner, score, visual, cost, minutes, parts[{item, d, p}].
    If either shape changes, votes already collected stay valid (they are keyed
    by geometry_id and ratings/pool.jsonl keeps each definition).
    """
    by_id = {}
    for path in paths:
        data = json.loads(path.read_text())
        if "generations" in data:
            rows = [(x, g["generation"], _run_py_pieces(x, data["catalog"]), x["selected"], None, None)
                    for g in data["generations"] for x in g["batch"]]
        elif "results" in data:
            rows = [(x, x["generation"], _browser_pieces(x), bool(x.get("winner")), x.get("score"),
                     (x.get("visual") or {}).get("guess")) for x in data["results"]]
        else:
            sys.exit(f"{path}: not a run.py results.json or a browser lab export")
        for x, gen, pieces, selected, score, guess in rows:
            # Identical builds turn up in several generations. A person cannot
            # tell those apart, so each is rated once and remembers every
            # candidate ID that produced it.
            alias = dict(id=x["id"], source=path.name, family=x["family"], generation=gen, selected=selected,
                         machine_score=score, machine_guess=guess)
            sid = geometry_id(pieces)
            if sid in by_id:
                by_id[sid]["aliases"].append(alias)
                continue
            by_id[sid] = dict(id=sid, family=x["family"], cost=round(x["cost"], 2), minutes=x["minutes"],
                              difficulty=x.get("difficulty"), pieces=pieces, aliases=[alias])
    return list(by_id.values())


class State:
    def __init__(self, sculptures, votes_path):
        self.sculptures = sculptures
        self.ids = [s["id"] for s in sculptures]
        self.idset = set(self.ids)
        self.path = votes_path
        self.lock = threading.Lock()
        self.votes = []  # votes still in force (undone ones removed), for every sculpture ever rated
        votes_path.parent.mkdir(parents=True, exist_ok=True)
        # pool.jsonl keeps the definition of every sculpture ever offered for
        # rating, so old votes stay readable after the result files are gone.
        pool = votes_path.parent / "pool.jsonl"
        known = {json.loads(l)["id"] for l in pool.read_text().splitlines() if l.strip()} if pool.exists() else set()
        with pool.open("a") as f:
            for s in sculptures:
                if s["id"] not in known:
                    f.write(json.dumps({k: s[k] for k in ("id", "family", "cost", "minutes", "difficulty", "pieces")}) + "\n")
        if votes_path.exists():
            for line in votes_path.read_text().splitlines():
                if line.strip():
                    self._apply(json.loads(line))

    def _apply(self, rec):
        if rec.get("type") == "undo":
            for i in range(len(self.votes) - 1, -1, -1):
                if self.votes[i]["rater"] == rec["rater"]:
                    return self.votes.pop(i)
            return None
        self.votes.append(rec)
        return rec

    def record(self, rec):
        rec = dict(rec, t=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
        with self.path.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        return self._apply(rec)

    def elo(self):
        r = collections.defaultdict(lambda: 1000.0)
        wins = collections.Counter()
        losses = collections.Counter()
        for v in self.votes:
            w = v["winner"]
            if w is None:
                continue
            l = v["right"] if w == v["left"] else v["left"]
            expect = 1 / (1 + 10 ** ((r[l] - r[w]) / 400))
            r[w] += 24 * (1 - expect)
            r[l] -= 24 * (1 - expect)
            wins[w] += 1
            losses[l] += 1
        return r, wins, losses

    def stats(self, rater):
        return dict(
            mine=sum(v["rater"] == rater and v["winner"] is not None for v in self.votes),
            total=sum(v["winner"] is not None for v in self.votes),
            raters=len({v["rater"] for v in self.votes}),
            sculptures=len(self.ids),
        )

    def pair(self, rater):
        """Pick the next pair: a little-seen sculpture against a fresh opponent,
        half the time one of similar current rating (closer calls tell us more)."""
        shown = dict.fromkeys(self.ids, 0)
        seen = set()
        for v in self.votes:
            for i in (v["left"], v["right"]):
                if i in shown:
                    shown[i] += 1
            if v["rater"] == rater:
                seen.add(frozenset((v["left"], v["right"])))
        order = sorted(self.ids, key=lambda i: (shown[i], random.random()))
        a = random.choice(order[:8])
        fresh = [i for i in self.ids if i != a and frozenset((a, i)) not in seen]
        pool = fresh or [i for i in self.ids if i != a]
        if random.random() < 0.5:
            r = self.elo()[0]
            pool = sorted(pool, key=lambda i: abs(r[i] - r[a]))[:15]
        b = random.choice(pool)
        left, right = random.sample([a, b], 2)
        return dict(left=left, right=right)

    def leaderboard(self):
        r, wins, losses = self.elo()
        by_id = {s["id"]: s for s in self.sculptures}
        rows = [
            dict(id=i, family=by_id[i]["family"], rating=round(r[i]), wins=wins[i], losses=losses[i],
                 aliases=[a["id"] for a in by_id[i]["aliases"]], pieces=len(by_id[i]["pieces"]),
                 survivor=any(a["selected"] for a in by_id[i]["aliases"]))
            for i in self.ids
        ]
        rows.sort(key=lambda x: -x["rating"])
        per_rater = {}
        for v in self.votes:
            per_rater[v["rater"]] = per_rater.get(v["rater"], 0) + 1
        return dict(rows=rows, raters=per_rater)


def make_handler(state):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            url = urlparse(self.path)
            q = parse_qs(url.query)
            rater = clean_rater(q.get("rater", [""])[0])
            if url.path in ("/", "/index.html"):
                return self.send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
            if url.path == "/api/sculptures":
                return self.send(200, dict(sculptures=state.sculptures))
            with state.lock:
                if url.path == "/api/pair":
                    return self.send(200, dict(next=state.pair(rater), stats=state.stats(rater)))
                if url.path == "/api/leaderboard":
                    return self.send(200, state.leaderboard())
            self.send(404, dict(error="not found"))

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 < n <= MAX_BODY:
                return self.send(400, dict(error="bad body size"))
            try:
                body = json.loads(self.rfile.read(n))
                rater = clean_rater(body.get("rater", ""))
            except (ValueError, AttributeError):
                return self.send(400, dict(error="bad json"))
            if not rater:
                return self.send(400, dict(error="rater required"))
            with state.lock:
                if self.path == "/api/vote":
                    left, right, winner = body.get("left"), body.get("right"), body.get("winner")
                    if left not in state.idset or right not in state.idset or left == right or winner not in (left, right, None):
                        return self.send(400, dict(error="bad vote"))
                    ms = body.get("ms")
                    state.record(dict(type="vote", rater=rater, left=left, right=right, winner=winner,
                                      ms=ms if isinstance(ms, int) and 0 <= ms < 3_600_000 else None))
                    return self.send(200, dict(next=state.pair(rater), stats=state.stats(rater)))
                if self.path == "/api/undo":
                    undone = state.record(dict(type="undo", rater=rater))
                    ok = undone and undone["left"] in state.idset and undone["right"] in state.idset
                    nxt = dict(left=undone["left"], right=undone["right"]) if ok else state.pair(rater) if undone else None
                    return self.send(200, dict(next=nxt, stats=state.stats(rater)))
            self.send(404, dict(error="not found"))

    return Handler


def clean_rater(name):
    return " ".join(str(name).split())[:40]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to let other machines rate (no login, trusted networks only)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--results", type=Path, nargs="*", help="result files to rate: browser lab exports and/or run.py's results.json "
                    "(default: every .json in ratings/runs/, else results.json)")
    ap.add_argument("--votes", type=Path, default=ROOT / "ratings" / "votes.jsonl", help="append-only vote log")
    args = ap.parse_args()
    paths = args.results or sorted((ROOT / "ratings" / "runs").glob("*.json")) or [ROOT / "results.json"]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        sys.exit(f"Nothing to rate: {', '.join(missing)} not found.\n"
                 "Export a run from the browser lab (browser.html, Export button) into ratings/runs/, "
                 "or run `python run.py` to create results.json.")
    sculptures = load_sculptures(paths)
    state = State(sculptures, args.votes)
    print(f"{len(sculptures)} distinct sculptures from {', '.join(p.name for p in paths)}; "
          f"{len(state.votes)} votes on file in {args.votes}")
    print(f"Rate at http://{args.host}:{args.port}", flush=True)
    ThreadingHTTPServer((args.host, args.port), make_handler(state)).serve_forever()


if __name__ == "__main__":
    main()
