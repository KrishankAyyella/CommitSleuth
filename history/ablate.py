#!/usr/bin/env python3
"""
Ablations that (a) close reviewer objections and (b) may improve the method.

  A1  RECENCY WEIGHTING -- should a commit from last year count more than one
      from 2006? Tests exponential decay with several half-lives.
  A2  HOW MUCH HISTORY IS NEEDED -- performance vs size of the prior window.
      Answers "does this only work for projects with 20 years of history?"
  A3  IDF vs RAW counts -- is the term weighting doing work?
  A4  MIN-DF FLOOR -- robustness to rare-term noise.

Run: python3 history/ablate.py
"""
import os, re, csv, json, gzip, glob, math, pickle
from collections import defaultdict, Counter
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
HIST = os.path.join(ROOT, "history/data")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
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

from datetime import date as _date
def _ord(s):
    y, m, d = map(int, s.split("-"))
    return _date(y, m, d).toordinal()

ev = [b for b in bugs.values() if b["paths"][0] in fidx and bdate(b)]
ev.sort(key=bdate)
qterms = set()
for b in ev:
    qterms.update(tok(f"{b.get('title','')} {b.get('description','')}"))

print("loading history...", flush=True)
commits = []
for fp in sorted(glob.glob(os.path.join(HIST, "commits_*.jsonl.gz"))):
    with gzip.open(fp, "rt") as f:
        for line in f:
            c = json.loads(line)
            fs = [fidx[x] for x in c["f"] if x in fidx]
            if not fs: continue
            ts = [t for t in uniq(tok(c["s"])) if t in qterms]
            if ts: commits.append((c["d"], ts, fs, _ord(c["d"])))
commits.sort(key=lambda x: x[0])
print(f"usable commits: {len(commits)}")

clean_ids = {str(b["id"]) for b in ev if str(b["id"]) not in leaked}


def run(half_life_days=None, use_idf=True, min_df=1, window_days=None):
    """Sweep bugs in date order; return {bug_id: rank}."""
    post = defaultdict(dict)     # term -> {file: weight}
    docfreq = Counter()
    out = {}
    ci = 0
    for b in ev:
        d = bdate(b)
        dord = _ord(d)
        while ci < len(commits) and commits[ci][0] < d:
            cd, ts, fs, cord = commits[ci]
            for t in ts:
                c = post[t]
                for i in fs:
                    if i not in c:
                        docfreq[t] += 1
                        c[i] = []
                    c[i].append(cord)
            ci += 1
        s = np.zeros(N, np.float32)
        for t in uniq(tok(f"{b.get('title','')} {b.get('description','')}")):
            c = post.get(t)
            if not c: continue
            df = docfreq[t]
            if df < min_df or df > N * 0.25: continue
            idf = math.log(N / df) if use_idf else 1.0
            for i, dates in c.items():
                if half_life_days is None and window_days is None:
                    w = math.log1p(len(dates))
                else:
                    acc = 0.0
                    for cord in dates:
                        age = dord - cord
                        if window_days is not None and age > window_days:
                            continue
                        acc += (0.5 ** (age / half_life_days)) if half_life_days else 1.0
                    if acc <= 0: continue
                    w = math.log1p(acc)
                s[i] += idf * w
        ti = fidx[b["paths"][0]]
        out[str(b["id"])] = int((s > s[ti]).sum()) + int((s == s[ti]).sum())
    return out


def rep(ranks, label):
    sel = [i for i in ranks if i in clean_ids]
    r = np.array([ranks[i] for i in sel])
    print(f"  {label:<34} R@1={(r<=1).mean()*100:5.1f}%  R@5={(r<=5).mean()*100:5.1f}%  "
          f"R@10={(r<=10).mean()*100:5.1f}%  MRR={(1.0/r).mean():.3f}")
    return (r <= 10).mean() * 100


print()
print("=" * 78)
print("A1  RECENCY WEIGHTING (exponential decay on commit age)")
print("=" * 78)
base = run()
b10 = rep(base, "no decay (baseline)")
best = (None, b10)
for hl in [365, 1095, 3650]:
    r = run(half_life_days=hl)
    v = rep(r, f"half-life {hl}d ({hl//365}y)")
    if v > best[1]: best = (hl, v)
print(f"\n  best: {'no decay' if best[0] is None else str(best[0])+'d half-life'} "
      f"(R@10 {best[1]:.1f}%)")

print()
print("=" * 78)
print("A2  HOW MUCH HISTORY IS NEEDED? (sliding window before the bug)")
print("=" * 78)
for w in [365, 1095, 1825]:
    rep(run(window_days=w), f"only last {w//365} year(s) of history")
rep(base, "all available history")
print("\n  => tells us whether a project needs decades of history for this to work")

print()
print("=" * 78)
print("A3/A4  TERM WEIGHTING")
print("=" * 78)
rep(base, "IDF weighting (default)")
rep(run(use_idf=False), "raw counts, no IDF")
rep(run(min_df=3), "min document frequency = 3")
