"""H2: how often does each proxy agree with the human pick? Zero Claude calls, read-only.
Usage: python recog/h2_proxies.py [votes.jsonl] [pool.jsonl]"""
import json, math, random, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "rating"))
import numpy as np, judge as J

vf = sys.argv[1] if len(sys.argv) > 1 else "ratings/votes.jsonl"
pf = sys.argv[2] if len(sys.argv) > 2 else "ratings/pool.jsonl"
pool = {}
for l in open(pf):
    d = json.loads(l); pool[d["id"]] = d
rows = []
for l in open(vf):
    v = json.loads(l)
    if v.get("type") != "vote" or v.get("winner") not in (v["left"], v["right"]): continue
    w = v["winner"]; lo = v["right"] if w == v["left"] else v["left"]
    if w in pool and lo in pool: rows.append((w, lo))
n = len(rows)
phi = {i: np.array(J.features(s)) for i, s in pool.items()}

def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n
    c = p + z * z / (2 * n); r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)

print(f"{n} decisive votes with both sculptures in the pool; families paired same: "
      f"{sum(pool[w]['family']==pool[l]['family'] for w,l in rows)}")
print("Lab score / CLIP recognizability: NOT in pool.jsonl (no field), so untestable on these votes.\n")
print(f"{'proxy':<16}{'agree':>6}{'of':>5}{'rate':>7}   95% interval")
res = []
for j, name in enumerate(J.GEOMETRY):
    # a proxy is only informative when it differs; ties count half
    k = sum(1.0 if phi[w][j] > phi[l][j] else .5 if phi[w][j] == phi[l][j] else 0 for w, l in rows)
    res.append((name, k))
for name, k in sorted(res, key=lambda t: -abs(t[1] / n - .5)):
    lo, hi = wilson(k, n)
    print(f"{name:<16}{k:>6.1f}{n:>5}{k/n:>7.2f}   {lo:.2f}-{hi:.2f}")
# learned judge, repeated 5-fold with different shuffles
accs = []
for seed in range(20):
    jd = J.Judge(); random.seed(seed)
    ids = list(pool)
    votes = [dict(left=w, right=l, winner=w) for w, l in rows]
    # Judge shuffles with Random(0) internally; vary by shuffling the vote order instead
    random.Random(seed).shuffle(votes)
    st = jd.fit(votes, phi, {})
    accs.append(st["accuracy"])
m = float(np.mean(accs)); lo, hi = wilson(m * n, n)
print(f"\nlearned judge, 5-fold held-out (20 reshuffles): mean {m:.2f} (min {min(accs):.2f}, max {max(accs):.2f}); "
      f"binomial 95% interval for {n} votes {lo:.2f}-{hi:.2f}")
print("Chance is 0.50. A single-feature row is 'cherry-picked' from 18: expect the top one near 0.60 by luck alone.")
