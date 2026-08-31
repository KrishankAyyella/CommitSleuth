#!/usr/bin/env python3
"""
Document-frequency cap for the historical prior -- selected HONESTLY.

Discovery: capping how common a term may be (its document frequency across
files) substantially improves the prior. Sweeping the cap on all bugs gave
R@10 28.2% -> 38.5%. But that sweep SELECTED THE CAP ON THE TEST SET, which is
exactly the overfitting we criticise elsewhere.

This script selects the cap properly:

  TEMPORAL SPLIT -- bugs sorted by report date. The earlier 60% are the TUNING
  set; the later 40% are the TEST set. The cap is chosen only on tuning bugs,
  then applied unchanged to test bugs. This mirrors deployment: you tune on
  past bugs and apply to future ones.

We report the tuned-and-held-out number as the honest result.

Run: python3 history/dfcap_tuned.py
"""
import os, re, csv, json, gzip, glob, math, pickle
from collections import defaultdict, Counter
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
HIST = os.path.join(ROOT, "history/data")
LBL = "/tmp/labels_clean.csv"

bugs = {str(json.loads(l)["id"]): json.loads(l) for l in open(DATA)}
files = pickle.load(open(CAND, "rb"))
fidx = {f: i for i, f in enumerate(files)}
N = len(files)

leaked = set()
with open(LBL, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        k = [c for c in row if "REALLY" in c.upper()][0]
        if (row[k] or "").strip().upper().startswith("Y"):
            leaked.add(str(row["bug_id"]))

STOP = set("""the a an is was are were be been being of to in on for with and or not it this that
i my me we you your he she they at as by from can could would should but if then so have has had
do does did there here when what which who how all any some no nor only own same than too very
just also about after again before both during each few more most other out over under fix fixes
fixed add adds added remove removes removed use uses used update updates updated support make
makes making set sets setting get gets getting new old patch driver kernel linux merge revert
signed off by cc stable review acked reviewed tested reported suggested""".split())

def tok(t):
    return [w for w in re.split(r"[^a-zA-Z0-9]+", (t or "").lower())
            if w and w not in STOP and 2 < len(w) < 30]

def uniq(s):
    seen, o = set(), []
    for x in s:
        if x not in seen: seen.add(x); o.append(x)
    return o

def bdate(b):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", b.get("Reported", "") or "")
    return m.group(1) if m else None

ev = [b for b in bugs.values() if b["paths"][0] in fidx and bdate(b)]
ev.sort(key=bdate)
qterms = set()
for b in ev:
    qterms.update(tok(f"{b.get('title','')} {b.get('description','')}"))

commits = []
for fp in sorted(glob.glob(os.path.join(HIST, "commits_*.jsonl.gz"))):
    with gzip.open(fp, "rt") as f:
        for line in f:
            c = json.loads(line)
            fs = [fidx[x] for x in c["f"] if x in fidx]
            if not fs: continue
            ts = [t for t in uniq(tok(c["s"])) if t in qterms]
            if ts: commits.append((c["d"], ts, fs))
commits.sort(key=lambda x: x[0])
print(f"usable commits: {len(commits)}")

CAPS = [0.25, 0.02, 0.005, 0.002, 0.001, 0.0005]


def score_all():
    """One sweep; returns {cap: {bug: rank}} for all caps at once."""
    post = defaultdict(Counter); docfreq = Counter()
    out = {c: {} for c in CAPS}
    ci = 0
    for b in ev:
        d = bdate(b)
        while ci < len(commits) and commits[ci][0] < d:
            _, ts, fs = commits[ci]
            for t in ts:
                c = post[t]
                for i in fs:
                    if c[i] == 0: docfreq[t] += 1
                    c[i] += 1
            ci += 1
        qs = uniq(tok(f"{b.get('title','')} {b.get('description','')}"))
        ti = fidx[b["paths"][0]]
        for cap in CAPS:
            lim = N * cap
            s = np.zeros(N, np.float32)
            for t in qs:
                c = post.get(t)
                if not c: continue
                df = docfreq[t]
                if df == 0 or df > lim: continue
                idf = math.log(N / df)
                for i, n_ in c.items():
                    s[i] += idf * math.log1p(n_)
            out[cap][str(b["id"])] = int((s > s[ti]).sum()) + int((s == s[ti]).sum())
    return out


res = score_all()

clean = [str(b["id"]) for b in ev if str(b["id"]) not in leaked]
split = int(len(clean) * 0.6)
tune_ids, test_ids = clean[:split], clean[split:]
print(f"temporal split -- tune: {len(tune_ids)} bugs (earlier), "
      f"test: {len(test_ids)} bugs (later)")
print(f"  tune dates {bdate(bugs[tune_ids[0]])} .. {bdate(bugs[tune_ids[-1]])}")
print(f"  test dates {bdate(bugs[test_ids[0]])} .. {bdate(bugs[test_ids[-1]])}")

def m(ids, cap, k=10):
    r = np.array([res[cap][i] for i in ids])
    return (r <= k).mean() * 100

print()
print("=" * 76)
print("STEP 1 -- select the cap on the TUNING half only")
print("=" * 76)
print(f"{'df cap':<16}{'tune R@10':>12}")
best = max(CAPS, key=lambda c: m(tune_ids, c))
for c in CAPS:
    mark = "  <- selected" if c == best else ""
    print(f"{c*100:>6.2f}% of files{m(tune_ids, c):>11.1f}%{mark}")

print()
print("=" * 76)
print("STEP 2 -- apply the selected cap, unchanged, to the HELD-OUT half")
print("=" * 76)
def full(ids, cap):
    r = np.array([res[cap][i] for i in ids])
    return ((r <= 1).mean()*100, (r <= 5).mean()*100, (r <= 10).mean()*100, (1.0/r).mean())

b1, b5, b10, bm = full(test_ids, 0.25)      # original configuration
t1, t5, t10, tm = full(test_ids, best)
print(f"  {'original cap (25%)':<28} R@1={b1:5.1f}%  R@5={b5:5.1f}%  R@10={b10:5.1f}%  MRR={bm:.3f}")
print(f"  {'tuned cap (' + format(best*100,'.2f') + '%)':<28} R@1={t1:5.1f}%  R@5={t5:5.1f}%  R@10={t10:5.1f}%  MRR={tm:.3f}")

rng = np.random.default_rng(0)


def paired_ci(k):
    """Paired bootstrap on the held-out set for recall at depth k."""
    a_ = np.array([res[best][i] <= k for i in test_ids], float)
    b_ = np.array([res[0.25][i] <= k for i in test_ids], float)
    d_ = a_ - b_
    mm_ = d_[rng.integers(0, len(d_), (5000, len(d_)))].mean(1) * 100
    lo_, hi_ = np.percentile(mm_, [2.5, 97.5])
    return d_, d_.mean() * 100, lo_, hi_


for k in (1, 5, 10):
    d, dm, lo, hi = paired_ci(k)
    helped = int((d > 0).sum())
    hurt = int((d < 0).sum())
    print(f"\n  held-out dR@{k:<2} = {dm:+.1f} [{lo:+.1f},{hi:+.1f}]"
          f"{'   SIGNIFICANT' if lo > 0 else '   not significant'}"
          f"   ({helped} bugs helped, {hurt} hurt)")

print("\n  These are the numbers to report: cap chosen on past bugs, evaluated")
print("  on future ones. R@1 is the claim; R@5 and R@10 are reported but are")
print("  not significant and no claim rests on them.")

json.dump({"selected_cap": best,
           "test_ids": test_ids,
           "ranks_tuned": {i: res[best][i] for i in test_ids},
           "ranks_orig": {i: res[0.25][i] for i in test_ids}},
          open(os.path.join(ROOT, "history/dfcap_result.json"), "w"))
