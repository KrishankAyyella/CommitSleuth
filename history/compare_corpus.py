#!/usr/bin/env python3
"""
Head-to-head: commit SUBJECTS vs FULL COMMIT MESSAGES as the history corpus.

Motivation (measured): bodies carry ~5.4x more text per commit than subjects,
and that text describes the SYMPTOM and MECHANISM -- the vocabulary a user bug
report actually uses.

Everything else is held identical: same temporal cutoff, same scoring, same
bugs, same candidate set. Only the corpus changes.

Run: python3 history/compare_corpus.py
"""
import os, re, csv, json, gzip, glob, math, pickle, sys
from collections import defaultdict, Counter
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
LBL = "/tmp/labels_clean.csv"
MAX_TERMS_PER_COMMIT = 30      # cap so bodies don't explode the index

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
signed off by cc stable review acked reviewed tested reported suggested also would like just
one two now then than into out its it's we've don't doesn't isn't can't""".split())

def tok(t):
    return [w for w in re.split(r"[^a-zA-Z0-9]+", (t or "").lower())
            if w and w not in STOP and 2 < len(w) < 30]

def uniq(s, cap=None):
    seen, o = set(), []
    for x in s:
        if x not in seen:
            seen.add(x); o.append(x)
            if cap and len(o) >= cap: break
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
clean_ids = {str(b["id"]) for b in ev if str(b["id"]) not in leaked}


def load_corpus(d):
    out = []
    for fp in sorted(glob.glob(os.path.join(d, "commits_*.jsonl.gz"))):
        with gzip.open(fp, "rt") as f:
            for line in f:
                c = json.loads(line)
                fs = [fidx[x] for x in c["f"] if x in fidx]
                if not fs: continue
                ts = [t for t in uniq(tok(c["s"]), MAX_TERMS_PER_COMMIT) if t in qterms]
                if ts: out.append((c["d"], ts, fs, _ord(c["d"])))
    out.sort(key=lambda x: x[0])
    return out


def score(commits, half_life=None):
    # fast path: when no recency decay is needed we only need COUNTS, not the
    # full date list -- far lighter for the large full-message corpus.
    post = defaultdict(Counter) if half_life is None else defaultdict(dict)
    docfreq = Counter(); out = {}
    ci = 0
    for b in ev:
        d = bdate(b); dord = _ord(d)
        while ci < len(commits) and commits[ci][0] < d:
            _, ts, fs, cord = commits[ci]
            for t in ts:
                c = post[t]
                if half_life is None:
                    for i in fs:
                        if c[i] == 0: docfreq[t] += 1
                        c[i] += 1
                else:
                    for i in fs:
                        if i not in c:
                            docfreq[t] += 1; c[i] = []
                        c[i].append(cord)
            ci += 1
        s = np.zeros(N, np.float32)
        for t in uniq(tok(f"{b.get('title','')} {b.get('description','')}")):
            c = post.get(t)
            if not c: continue
            df = docfreq[t]
            if df == 0 or df > N * 0.25: continue
            idf = math.log(N / df)
            for i, dates in c.items():
                if half_life is None:
                    w = math.log1p(dates)
                else:
                    acc = sum(0.5 ** ((dord - cd) / half_life) for cd in dates)
                    if acc <= 0: continue
                    w = math.log1p(acc)
                s[i] += idf * w
        ti = fidx[b["paths"][0]]
        K = 1000
        top = np.argpartition(-s, K)[:K]
        top = top[np.argsort(-s[top], kind="stable")]
        out[str(b["id"])] = {
            "rank": int((s > s[ti]).sum()) + int((s == s[ti]).sum()),
            "top": [int(i) for i in top if s[i] > 0],
        }
    return out


def rep(res, label):
    sel = [i for i in res if i in clean_ids]
    r = np.array([res[i]["rank"] for i in sel])
    print(f"  {label:<32} R@1={(r<=1).mean()*100:5.1f}%  R@5={(r<=5).mean()*100:5.1f}%  "
          f"R@10={(r<=10).mean()*100:5.1f}%  MRR={(1.0/r).mean():.3f}")
    return r


def boot(a, b, iters=5000, seed=0):
    rng = np.random.default_rng(seed)
    d = np.asarray(a, float) - np.asarray(b, float)
    m = d[rng.integers(0, len(d), (iters, len(d)))].mean(1) * 100
    return d.mean() * 100, float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


which = sys.argv[1] if len(sys.argv) > 1 else "both"

print("=" * 80)
print("CORPUS COMPARISON: subjects vs full commit messages")
print("=" * 80)

results = {}
if which in ("both", "subj"):
    c = load_corpus(os.path.join(ROOT, "history/data"))
    print(f"  subject corpus : {len(c)} usable commits", flush=True)
    results["subj"] = score(c)
    rep(results["subj"], "SUBJECTS only")
    json.dump(results["subj"], open(os.path.join(ROOT, "history/ranks_subj.json"), "w"))

if which in ("both", "full"):
    c = load_corpus(os.path.join(ROOT, "history/data_full"))
    print(f"  full-message corpus: {len(c)} usable commits", flush=True)
    results["full"] = score(c)
    rep(results["full"], "FULL MESSAGES")
    json.dump(results["full"], open(os.path.join(ROOT, "history/ranks_full.json"), "w"))
    r = score(c, half_life=365)
    rep(r, "FULL + 1y decay")
    json.dump(r, open(os.path.join(ROOT, "history/ranks_full_decay.json"), "w"))

if len(results) == 2:
    sel = [i for i in results["subj"] if i in clean_ids]
    a = [results["full"][i]["rank"] <= 10 for i in sel]
    b = [results["subj"][i]["rank"] <= 10 for i in sel]
    d, lo, hi = boot(a, b)
    print(f"\n  full vs subjects  dR@10 = {d:+.1f} [{lo:+.1f},{hi:+.1f}]"
          f"{'  SIGNIFICANT' if lo > 0 else ''}")
