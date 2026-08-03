#!/usr/bin/env python3
"""
Historical prior for kernel fault localization.

IDEA: a file's "history document" is the set of commit-message terms of every
commit that ever touched it. A bug report describing a symptom is then matched
against what developers historically SAID when they changed each file --- a
signal that does not depend on the report lexically resembling the file's PATH.

That matters because our analysis showed agents fail precisely where no
report->path lexical bridge exists.

TEMPORAL SAFETY (essential): the commit that FIXES a benchmark bug is itself in
this history, and its message often paraphrases the bug report. Including it
would be direct leakage. We therefore sweep commits in date order and score each
bug using ONLY commits strictly BEFORE that bug's report date.

Run: python3 history/prior.py
"""
import os, re, csv, json, gzip, glob, math, pickle
from collections import defaultdict, Counter
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
HIST = os.path.join(ROOT, "history/data")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
LBL = "/tmp/labels_clean.csv"
OUT = os.path.join(ROOT, "history/prior_ranks.json")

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


def uniq(seq):
    s, o = set(), []
    for x in seq:
        if x not in s:
            s.add(x)
            o.append(x)
    return o


# ---------------------------------------------------------------- inputs
bugs = [json.loads(l) for l in open(DATA)]
files = pickle.load(open(CAND, "rb"))
fidx = {f: i for i, f in enumerate(files)}
N = len(files)

leaked = set()
if os.path.exists(LBL):
    with open(LBL, encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f):
            k = [c for c in row if "REALLY" in c.upper()][0]
            if (row[k] or "").strip().upper().startswith("Y"):
                leaked.add(str(row["bug_id"]))


def bug_date(b):
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", b.get("Reported", "") or "")
    return m.group(0) if m else None


evaluable = [b for b in bugs if b["paths"][0] in fidx and bug_date(b)]
evaluable.sort(key=lambda b: bug_date(b))
print(f"candidate files: {N}")
print(f"bugs evaluable (ground truth present + dated): {len(evaluable)}/{len(bugs)}")

# Only index terms that actually appear in some bug query -- huge memory win.
qterms = set()
for b in evaluable:
    qterms.update(tok(f"{b.get('title','')} {b.get('description','')}"))
print(f"query vocabulary to index: {len(qterms)} terms")

# ---------------------------------------------------------------- history
print("loading commit history...", flush=True)
commits = []
for fp in sorted(glob.glob(os.path.join(HIST, "commits_*.jsonl.gz"))):
    with gzip.open(fp, "rt") as f:
        for line in f:
            c = json.loads(line)
            fs = [x for x in c["f"] if x in fidx]
            if not fs:
                continue
            ts = [t for t in uniq(tok(c["s"])) if t in qterms]
            if ts:
                commits.append((c["d"], ts, fs))
commits.sort(key=lambda x: x[0])
print(f"usable commits (touch a candidate file, share vocab): {len(commits)}")

# ---------------------------------------------------------------- sweep
# term -> {file_index: count}, grown incrementally in date order
post = defaultdict(Counter)
docfreq = Counter()          # term -> number of distinct files ever touched
ranks = {}
ci = 0

print("sweeping bugs in date order (no future commits used)...", flush=True)
for b in evaluable:
    d = bug_date(b)
    while ci < len(commits) and commits[ci][0] < d:
        _, ts, fs = commits[ci]
        idxs = [fidx[f] for f in fs]
        for t in ts:
            c = post[t]
            for i in idxs:
                if c[i] == 0:
                    docfreq[t] += 1
                c[i] += 1
        ci += 1

    q = uniq(tok(f"{b.get('title','')} {b.get('description','')}"))
    s = np.zeros(N, dtype=np.float32)
    for t in q:
        c = post.get(t)
        if not c:
            continue
        df = docfreq[t]
        if df == 0 or df > N * 0.002:   # tuned df cap (temporal split)      # skip near-ubiquitous terms
            continue
        idf = math.log(N / df)
        for i, n_ in c.items():
            s[i] += idf * math.log1p(n_)

    ti = fidx[b["paths"][0]]
    rank = int((s > s[ti]).sum()) + int((s == s[ti]).sum())
    # keep the top-K ranking so the fusion stage can use it
    K = 1000
    top = np.argpartition(-s, K)[:K]
    top = top[np.argsort(-s[top], kind="stable")]
    top = [int(i) for i in top if s[i] > 0]
    ranks[str(b["id"])] = {"rank": rank, "date": d,
                           "hist_commits_used": ci,
                           "leaked": str(b["id"]) in leaked,
                           "top": top}

json.dump(ranks, open(OUT, "w"))

# ---------------------------------------------------------------- report
def summ(sel, label):
    sel = [i for i in sel if i in ranks]
    if not sel:
        return
    r = np.array([ranks[i]["rank"] for i in sel])
    print(f"  {label:<34} n={len(sel):>4}  R@1={(r<=1).mean()*100:5.1f}%  "
          f"R@5={(r<=5).mean()*100:5.1f}%  R@10={(r<=10).mean()*100:5.1f}%  "
          f"MRR={(1.0/r).mean():.3f}")

allids = list(ranks)
print()
print("=" * 78)
print("HISTORICAL PRIOR ALONE (no code, no paths, no LLM)")
print("=" * 78)
summ(allids, "all evaluable")
summ([i for i in allids if not ranks[i]["leaked"]], "clean (no report leakage)")
summ([i for i in allids if ranks[i]["leaked"]], "leaked")
print()
print("  by amount of prior history available:")
for lo, hi, lab in [(0, 50000, "<50k commits of history"),
                    (50000, 200000, "50k-200k"),
                    (200000, 10**9, ">200k")]:
    summ([i for i in allids if lo <= ranks[i]["hist_commits_used"] < hi], "  " + lab)
print(f"\nsaved -> {OUT}")
