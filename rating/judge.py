"""Learned judge: predicts which of two sculptures a person will prefer.

A Bradley-Terry style model. Each sculpture gets a feature vector phi; the
probability that A is picked over B is sigmoid(w . (phi(A) - phi(B))). The
weights w are fitted to the recorded votes with ridge-regularised logistic
regression. Features are simple geometry statistics plus, when the browser lab
supplied one, the 512-number CLIP image embedding.

Needs numpy. The rating server works without it; it just has no learned judge.
"""
import math
import os
import random

# Tiny matrices: many BLAS threads only fight each other (a refit took 30 s on a 24-core box).
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

EMB = 512
MIN_VOTES = 40      # decisive votes needed before the judge may steer anything
MIN_ACCURACY = 0.55  # and it must predict held-out votes at least this well
RIDGE = 3.0
GEOMETRY = ["pieces", "kinds", "extent_x", "extent_y", "extent_z", "tallness", "cost", "minutes",
            "symmetry_x", "symmetry_y", "round_share", "grounded_share", "fill", "biggest_share",
            "red", "green", "blue", "colour_spread"]


def geometry_features(s):
    p = s["pieces"]
    c = np.array([q["c"] for q in p], float)
    d = np.array([q["d"] for q in p], float)
    lo, hi = (c - d / 2).min(0), (c + d / 2).max(0)
    ext = np.maximum(hi - lo, 1e-6)
    vol = d.prod(1)
    mid = (lo + hi) / 2
    rgb = np.array([[int(q["color"][i:i + 2], 16) / 255 for i in (1, 3, 5)] for q in p])
    w = vol / vol.sum()

    def symmetry(axis):  # 1 = volume balanced either side of the middle
        return 1 - abs(float((w * np.sign(c[:, axis] - mid[axis])).sum()))

    return [
        len(p) / 10, len({q["k"] for q in p}) / 6, ext[0] / 200, ext[1] / 200, ext[2] / 200,
        ext[2] / max(ext[0], ext[1]) / 3, s["cost"] / 5, s["minutes"] / 20, symmetry(0), symmetry(1),
        sum(q["shape"] == "cyl" for q in p) / len(p),
        float(np.mean(c[:, 2] - d[:, 2] / 2 <= lo[2] + 1)), float(vol.sum() / ext.prod()), float(w.max()),
        *(w @ rgb), float(rgb.std(0).mean()),
    ]


def features(s, embedding=None):
    emb = np.asarray(embedding, float) if embedding is not None and len(embedding) == EMB else np.zeros(EMB)
    return np.concatenate([geometry_features(s), emb * 4])  # x4: embedding coordinates are tiny next to the rest


def _fit(X, ridge=RIDGE, steps=25):
    """Logistic regression where every row of X is (winner - loser), so every label is 1."""
    n, k = X.shape
    w = np.zeros(k)
    for _ in range(steps):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        grad = X.T @ (p - 1) + ridge * w
        hess = (X * (p * (1 - p))[:, None]).T @ X + ridge * np.eye(k)
        step = np.linalg.solve(hess, grad)
        w -= step
        if np.abs(step).max() < 1e-6:
            break
    return w


class Judge:
    def __init__(self):
        self.w = None
        self.mean = self.scale = None
        self.center = 0.0
        self.spread = 1.0
        self.status = dict(fitted=False, active=False, votes=0, needed=MIN_VOTES, accuracy=None,
                           baseline=None, reason="no votes yet")

    def fit(self, votes, phi, machine_score):
        """votes: decisive votes (dicts with left/right/winner). phi: id -> feature vector.
        machine_score: id -> the lab's own score, where it gave one (the thing to beat)."""
        rows = []
        for v in votes:
            w = v["winner"]
            l = v["right"] if w == v["left"] else v["left"]
            if w in phi and l in phi:
                rows.append((w, l))
        n = len(rows)
        self.status = dict(fitted=False, active=False, votes=n, needed=MIN_VOTES, accuracy=None, baseline=None,
                           reason=f"learning: {n} of {MIN_VOTES} picks needed")
        if n < 8:
            return self.status
        allphi = np.array(list(phi.values()))
        keep = allphi.std(0) > 1e-9  # drop columns that never vary (e.g. the embedding block when no run sent one)
        names = [GEOMETRY[i] if i < len(GEOMETRY) else None for i in np.flatnonzero(keep)]
        self.keep, self.mean = keep, allphi[:, keep].mean(0)
        self.scale = np.maximum(allphi[:, keep].std(0), 1e-3)
        self.scale[[n is None for n in names]] = 1  # leave the embedding block on its own scale
        z = {i: (f[keep] - self.mean) / self.scale for i, f in phi.items()}
        X = np.array([z[w] - z[l] for w, l in rows])
        # Held-out accuracy: 5 folds, each predicted by a model that never saw it.
        order = list(range(n))
        random.Random(0).shuffle(order)
        hits = 0.0
        for f in range(5):
            test = order[f::5]
            train = [i for i in order if i not in set(test)]
            m = X[test] @ _fit(X[train])
            hits += float((m > 0).sum() + 0.5 * (m == 0).sum())
        accuracy = hits / n
        # What the lab's own score gets on the same question, where it has an opinion on both.
        scored = [(w, l) for w, l in rows if machine_score.get(w) is not None and machine_score.get(l) is not None]
        baseline = None
        if len(scored) >= 10:
            baseline = sum(1.0 if machine_score[w] > machine_score[l] else 0.5 if machine_score[w] == machine_score[l] else 0
                           for w, l in scored) / len(scored)
        self.w = _fit(X)
        raw = np.array([zi @ self.w for zi in z.values()])
        self.center, self.spread = float(raw.mean()), float(max(raw.std(), 1e-6))
        bar = max(MIN_ACCURACY, baseline or 0)
        active = n >= MIN_VOTES and accuracy > bar
        if n < MIN_VOTES:
            reason = f"learning: {n} of {MIN_VOTES} picks needed"
        elif active:
            reason = "steering: predicts held-out picks better than the lab's own score" if baseline is not None \
                else "steering: predicts held-out picks better than chance"
        else:
            reason = f"not steering: {accuracy:.0%} on held-out picks does not beat {bar:.0%}"
        top = sorted(((abs(v), n, v) for v, n in zip(self.w, names) if n), reverse=True)[:5]
        self.status = dict(fitted=True, active=bool(active), votes=n, needed=MIN_VOTES, accuracy=round(accuracy, 3),
                           baseline=None if baseline is None else round(baseline, 3), baseline_votes=len(scored),
                           reason=reason, leans=[dict(feature=name, weight=round(float(v), 3)) for _, name, v in top])
        return self.status

    def raw(self, f):
        return float(((f[self.keep] - self.mean) / self.scale) @ self.w)

    def score(self, f):
        """0..1: chance this sculpture is picked over a typical one in the pool. None before any fit."""
        if self.w is None:
            return None
        return 1 / (1 + math.exp(-max(-30, min(30, (self.raw(f) - self.center) / self.spread))))
