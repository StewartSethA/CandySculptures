#!/usr/bin/env python3
"""Pairwise human rating server for the candy sculptures.

Standard library only, plus numpy if you want the learned judge (judge.py).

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
import mimetypes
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
MAX_CANDIDATE_BODY = 8 << 20

try:
    sys.path.insert(0, str(HERE))
    import judge as judge_mod
except ImportError:  # no numpy: ratings still work, there is just no learned judge
    judge_mod = None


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


def from_browser(x, source):
    """One browser-lab candidate -> (sculpture, alias, embedding or None)."""
    pieces = _browser_pieces(x)
    visual = x.get("visual") or {}
    alias = dict(id=x["id"], source=source, family=x["family"], generation=x.get("generation"),
                 selected=bool(x.get("winner")), machine_score=x.get("score"), machine_guess=visual.get("guess"),
                 fidelity=visual.get("fidelity"), recognizability=visual.get("recognizability"))
    s = dict(id=geometry_id(pieces), family=x["family"], cost=round(x["cost"], 2), minutes=x["minutes"],
             difficulty=None, pieces=pieces, aliases=[alias])
    emb = visual.get("embedding")
    return s, alias, emb if isinstance(emb, list) and len(emb) == 512 else None


def load_sculptures(paths):
    """Read result files; yield (sculpture, alias, embedding) for every candidate in them.

    COORD(jaden): two input shapes are understood, and this function (with the
    helpers above) is the only place that depends on them:
      * run.py's results.json: generations[].batch[] with id, family, selected,
        cost, minutes, difficulty, pieces[{k, o, c, d}], plus catalog.
      * browser-engine.js's Export file: results[] with id, family, generation,
        winner, score, visual{guess, embedding}, cost, minutes, parts[{item, d, p}].
        The live link (human-link.js -> POST /api/candidates) sends the same shape.
    If either shape changes, votes already collected stay valid (they are keyed
    by geometry_id and ratings/pool.jsonl keeps each definition).
    """
    for path in paths:
        data = json.loads(path.read_text())
        if "generations" in data:
            for g in data["generations"]:
                for x in g["batch"]:
                    pieces = _run_py_pieces(x, data["catalog"])
                    alias = dict(id=x["id"], source=path.name, family=x["family"], generation=g["generation"],
                                 selected=x["selected"], machine_score=None, machine_guess=None)
                    yield dict(id=geometry_id(pieces), family=x["family"], cost=round(x["cost"], 2), minutes=x["minutes"],
                               difficulty=x.get("difficulty"), pieces=pieces, aliases=[alias]), alias, None
        elif "results" in data:
            for x in data["results"]:
                yield from_browser(x, path.name)
        else:
            sys.exit(f"{path}: not a run.py results.json or a browser lab export")


class State:
    def __init__(self, votes_path):
        self.by_id = {}       # sculptures on offer for rating right now, in arrival order
        self.emb = {}         # id -> CLIP image embedding, when the lab supplied one
        self.machine = {}     # id -> the lab's own score, when it gave one
        self.phi = {}         # id -> feature vector for the learned judge
        self.votes = []       # votes still in force (undone ones removed), for every sculpture ever rated
        self.judge = judge_mod.Judge() if judge_mod else None
        self.fitted_at = -1
        self.fitting = False
        self.meta = {}        # id -> what the lab's blind judge made of it (used to screen what people are shown)
        self.lock = threading.RLock()
        self.dir = votes_path.parent
        self.path = votes_path
        self.dir.mkdir(parents=True, exist_ok=True)
        # pool.jsonl keeps the definition of every sculpture ever offered for
        # rating, so old votes stay readable after the result files are gone.
        self.pool_path = self.dir / "pool.jsonl"
        self.known = set()
        if self.pool_path.exists():
            for line in self.pool_path.read_text().splitlines():
                if line.strip():
                    self.known.add(json.loads(line)["id"])
        self.emb_path = self.dir / "embeddings.jsonl"
        if self.emb_path.exists():
            for line in self.emb_path.read_text().splitlines():
                if line.strip():
                    rec = json.loads(line)
                    self.emb[rec["id"]] = rec["embedding"]
        if votes_path.exists():
            for line in votes_path.read_text().splitlines():
                if line.strip():
                    self._apply(json.loads(line))

    def add(self, s, alias, emb):
        """Offer a sculpture for rating (or note another candidate with the same geometry)."""
        sid = s["id"]
        if sid in self.by_id:
            if len(self.by_id[sid]["aliases"]) < 20:
                self.by_id[sid]["aliases"].append(alias)
        else:
            self.by_id[sid] = s
        if sid not in self.known:
            self.known.add(sid)
            with self.pool_path.open("a") as f:
                f.write(json.dumps({k: s[k] for k in ("id", "family", "cost", "minutes", "difficulty", "pieces")}) + "\n")
        if emb is not None and sid not in self.emb:
            self.emb[sid] = emb
            self.phi.pop(sid, None)
            with self.emb_path.open("a") as f:
                f.write(json.dumps(dict(id=sid, embedding=[round(v, 5) for v in emb])) + "\n")
        if alias.get("machine_score") is not None:
            self.machine[sid] = alias["machine_score"]
        if alias.get("machine_guess") is not None:
            self.meta[sid] = dict(match=bool(alias.get("fidelity")), recog=alias.get("recognizability") or 0)
        return sid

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

    # ---- learned judge ----
    def features(self, sid):
        if sid not in self.phi:
            self.phi[sid] = judge_mod.features(self.by_id[sid], self.emb.get(sid))
        return self.phi[sid]

    def refit(self, force=False, wait=False):
        """Refit the judge when enough new picks have arrived. Cheap (milliseconds)."""
        if not self.judge:
            return
        decisive = [v for v in self.votes if v["winner"] is not None and v["left"] in self.by_id and v["right"] in self.by_id]
        if not force and abs(len(decisive) - self.fitted_at) < 5:
            return
        if self.fitting:
            return
        self.fitted_at, self.fitting = len(decisive), True
        phi, machine = {i: self.features(i) for i in self.by_id}, dict(self.machine)

        def work():  # fit a fresh judge off to the side, then swap it in: picks never wait on this
            fresh = judge_mod.Judge()
            try:
                fresh.fit(decisive, phi, machine)
            finally:
                with self.lock:
                    if fresh.w is not None or self.judge.w is None:
                        self.judge = fresh
                    self.fitting = False
            # Picks that arrived while this fit ran were skipped above; without this they wait for the next vote,
            # so a burst of picks at the end of a session stayed unlearned (seen 2026-12-04: 150 picks, judge at 10).
            if not wait:
                self.refit()

        if wait:
            work()
        else:
            threading.Thread(target=work, daemon=True).start()

    def eligible(self):
        """Screening: which sculptures people are shown. If the lab's blind CLIP
        judge has looked at any, show only those whose blind guess matched what
        the generator meant to build; if fewer than 12 did, the most
        recognizable quarter instead. Unjudged runs are shown whole."""
        judged = [i for i in self.by_id if i in self.meta]
        if not judged:
            return list(self.by_id)
        match = [i for i in judged if self.meta[i]["match"]]
        if len(match) >= 12:
            return match
        judged.sort(key=lambda i: -self.meta[i]["recog"])
        return judged[:max(12, len(judged) // 4)]

    def judge_status(self):
        if not self.judge:
            return dict(fitted=False, active=False, reason="no learned judge: numpy is not installed on the rating server")
        return self.judge.status

    def human(self, sid):
        """What the lab gets back for a candidate: the learned score, and whether to use it."""
        st = self.judge_status()
        score = self.judge.score(self.features(sid)) if self.judge and st["fitted"] else None
        return dict(score=None if score is None else round(score, 4), active=bool(st["active"] and score is not None))

    # ---- ratings ----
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
            sculptures=len(self.eligible()),
            held_back=len(self.by_id) - len(self.eligible()),
            judge=self.judge_status()["reason"],
        )

    def pair(self, rater):
        """Pick the next pair: a little-seen sculpture (new arrivals from a live
        run come first) against one this rater has not compared it with. Half
        the time the opponent is the kind of close call that teaches the judge
        most: nearest in the learned judge's score, or in Elo before it exists."""
        ids = self.eligible()
        if len(ids) < 2:
            return None
        shown = dict.fromkeys(ids, 0)
        seen = set()
        for v in self.votes:
            for i in (v["left"], v["right"]):
                if i in shown:
                    shown[i] += 1
            if v["rater"] == rater:
                seen.add(frozenset((v["left"], v["right"])))
        order = sorted(ids, key=lambda i: (shown[i], random.random()))
        a = random.choice(order[:8])
        fresh = [i for i in ids if i != a and frozenset((a, i)) not in seen]
        pool = fresh or [i for i in ids if i != a]
        # T4: a pick should mean "the better teapot", so prefer an opponent of the same intended object.
        same = [i for i in pool if self.by_id[i]["family"] == self.by_id[a]["family"]]
        if not same:  # no unseen rival of a's family for this rater: any rival of that family
            same = [i for i in ids if i != a and self.by_id[i]["family"] == self.by_id[a]["family"]]
        pool = same or pool
        # H4: once the judge exists, ask mostly about the pairs it is least sure of
        # (smallest score gap = predicted win probability nearest 50%), from the 5 closest.
        judged = bool(self.judge and self.judge.w is not None)
        if random.random() < (0.8 if judged else 0.5):
            if judged:
                ra = self.judge.raw(self.features(a))
                pool = sorted(pool, key=lambda i: abs(self.judge.raw(self.features(i)) - ra))[:5]
            else:
                r = self.elo()[0]
                pool = sorted(pool, key=lambda i: abs(r[i] - r[a]))[:15]
        b = random.choice(pool)
        left, right = random.sample([a, b], 2)
        return dict(left=left, right=right, sculptures=[self.by_id[left], self.by_id[right]])

    def leaderboard(self):
        r, wins, losses = self.elo()
        rows = [
            dict(id=i, family=s["family"], rating=round(r[i]), wins=wins[i], losses=losses[i],
                 aliases=[a["id"] for a in s["aliases"]], pieces=len(s["pieces"]),
                 survivor=any(a["selected"] for a in s["aliases"]), human=self.human(i)["score"])
            for i, s in self.by_id.items()
        ]
        rows.sort(key=lambda x: -x["rating"])
        per_rater = {}
        for v in self.votes:
            per_rater[v["rater"]] = per_rater.get(v["rater"], 0) + 1
        return dict(rows=rows, raters=per_rater, judge=self.judge_status())


def make_handler(state, allow_origins):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def cors(self):
            # The lab may be served from somewhere else (python -m http.server, GitHub Pages).
            origin = self.headers.get("Origin")
            if origin and (urlparse(origin).hostname in ("localhost", "127.0.0.1") or origin in allow_origins):
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Vary", "Origin")

        def send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.cors()
            self.end_headers()
            self.wfile.write(data)

        def do_OPTIONS(self):
            self.send_response(204)
            self.cors()
            self.end_headers()

        def static(self, path):
            """Serve the repo's own files, so /browser.html is the lab with the live link on."""
            rel = path.lstrip("/")
            if any(part.startswith(".") for part in rel.split("/")):
                return self.send(404, dict(error="not found"))
            target = (ROOT / rel).resolve()
            if target.is_dir():
                target = target / "index.html"
            if ROOT not in target.parents or not target.is_file():
                return self.send(404, dict(error="not found"))
            ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype.endswith(("javascript", "json")):
                ctype += "; charset=utf-8"
            self.send(200, target.read_bytes(), ctype)

        def do_GET(self):
            url = urlparse(self.path)
            q = parse_qs(url.query)
            rater = clean_rater(q.get("rater", [""])[0])
            if url.path == "/":
                return self.send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
            if not url.path.startswith("/api/"):
                return self.static(url.path)
            with state.lock:
                if url.path == "/api/sculptures":
                    return self.send(200, dict(sculptures=list(state.by_id.values())))
                if url.path == "/api/pair":
                    return self.send(200, dict(next=state.pair(rater), stats=state.stats(rater)))
                if url.path == "/api/leaderboard":
                    return self.send(200, state.leaderboard())
                if url.path == "/api/judge":
                    return self.send(200, state.judge_status())
            self.send(404, dict(error="not found"))

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 < n <= (MAX_CANDIDATE_BODY if self.path == "/api/candidates" else MAX_BODY):
                return self.send(400, dict(error="bad body size"))
            try:
                body = json.loads(self.rfile.read(n))
                assert isinstance(body, dict)
            except (ValueError, AssertionError):
                return self.send(400, dict(error="bad json"))
            if self.path == "/api/candidates":
                # The live link: the lab sends candidates as it makes them and
                # gets back, for each, the learned judge's opinion.
                run = clean_rater(body.get("run", "")) or "live"
                try:
                    parsed = [from_browser(x, "live:" + run) for x in body.get("candidates", [])]
                except (KeyError, TypeError, ValueError, AttributeError) as e:
                    return self.send(400, dict(error=f"bad candidate: {e!r}"))
                with state.lock:
                    ids = [state.add(*p) for p in parsed]
                    state.refit()
                    return self.send(200, dict(results=[dict(id=i, human=state.human(i)) for i in ids],
                                               judge=state.judge_status()))
            rater = clean_rater(body.get("rater", ""))
            if not rater:
                return self.send(400, dict(error="rater required"))
            with state.lock:
                if self.path == "/api/vote":
                    left, right, winner = body.get("left"), body.get("right"), body.get("winner")
                    if left not in state.by_id or right not in state.by_id or left == right or winner not in (left, right, None):
                        return self.send(400, dict(error="bad vote"))
                    ms = body.get("ms")
                    state.record(dict(type="vote", rater=rater, left=left, right=right, winner=winner,
                                      ms=ms if isinstance(ms, int) and 0 <= ms < 3_600_000 else None))
                    state.refit()
                    return self.send(200, dict(next=state.pair(rater), stats=state.stats(rater)))
                if self.path == "/api/undo":
                    undone = state.record(dict(type="undo", rater=rater))
                    ok = undone and undone["left"] in state.by_id and undone["right"] in state.by_id
                    nxt = (dict(left=undone["left"], right=undone["right"],
                                sculptures=[state.by_id[undone["left"]], state.by_id[undone["right"]]])
                           if ok else state.pair(rater) if undone else None)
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
                    "(default: every .json in ratings/runs/, plus results.json if there is nothing else)")
    ap.add_argument("--votes", type=Path, default=ROOT / "ratings" / "votes.jsonl", help="append-only vote log")
    ap.add_argument("--allow-origin", action="append", default=[], metavar="URL",
                    help="another web origin allowed to use the live link, e.g. https://stewartsetha.github.io (localhost always is)")
    args = ap.parse_args()
    paths = args.results if args.results is not None else sorted((ROOT / "ratings" / "runs").glob("*.json"))
    if not paths and args.results is None and (ROOT / "results.json").exists():
        paths = [ROOT / "results.json"]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        sys.exit(f"Not found: {', '.join(missing)}")
    state = State(args.votes)
    for s, alias, emb in load_sculptures(paths):
        state.add(s, alias, emb)
    state.refit(force=True, wait=True)
    print(f"{len(state.by_id)} distinct sculptures from {', '.join(p.name for p in paths) or 'no files (waiting for the lab to send some)'}; "
          f"{len(state.votes)} votes on file in {args.votes}")
    print(f"Learned judge: {state.judge_status()['reason']}")
    print(f"Rate at http://{args.host}:{args.port}   ·   lab with live link at http://{args.host}:{args.port}/browser.html", flush=True)
    ThreadingHTTPServer((args.host, args.port), make_handler(state, set(args.allow_origin))).serve_forever()


if __name__ == "__main__":
    main()
