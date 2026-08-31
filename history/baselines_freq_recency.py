#!/usr/bin/env python3
"""
Frequency-only and recency-only baselines for the historical-prior comparison.

Requested by reviewer-simulator critique: "need stronger frequency-only,
recency-only, churn, and subsystem baselines" to show the word-co-occurrence
prior (history/prior.py) beats the obvious simpler alternatives, not just a
strawman.

Both baselines reuse the exact same temporally-gated sweep as prior.py (same
commit corpus, same date cutoff per bug, same candidate set, same evaluable
bug list) so the comparison isolates the *scoring rule*, holding everything
else fixed:

  FREQUENCY: score(file) = number of commits touching `file` strictly before
             the bug's report date. Ignores report text entirely.
  RECENCY:   score(file) = -days since the file's most recent pre-report
             commit (more recent = higher score). Also ignores report text.

Neither uses the bug report at all -- they rank every bug identically except
for the temporal cutoff, which is the standard "popularity prior" baseline in
version-history localization work (Sisman & Kak 2012 and follow-ups use
recency/frequency as components, not sole rankers, which is exactly why they
are worth reporting alone here).

Churn (lines added+removed per file) is NOT included: computing it requires a
full `git log --numstat` pass over the 1.46M-commit linux-history repo, which
timed out at ~180 commits per 120s in a test run here (~800+ hours
extrapolated for the full history) -- infeasible in this environment. Would
need to be computed offline with a incremental/cached approach before
inclusion in the paper.

Run: python3 history/baselines_freq_recency.py
"""
import os, re, csv, json, gzip, glob, pickle
from collections import defaultdict
from datetime import date
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
HIST = os.path.join(ROOT, "history/data")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
LBL = "/tmp/labels_clean.csv"
OUT_FREQ = os.path.join(ROOT, "history/freq_ranks.json")
OUT_REC = os.path.join(ROOT, "history/recency_ranks.json")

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
print(f"bugs evaluable: {len(evaluable)}/{len(bugs)}")

print("loading commit history (dates + changed files only)...", flush=True)
commits = []
for fp in sorted(glob.glob(os.path.join(HIST, "commits_*.jsonl.gz"))):
    with gzip.open(fp, "rt") as f:
        for line in f:
            c = json.loads(line)
            fs = [fidx[x] for x in c["f"] if x in fidx]
            if fs:
                commits.append((c["d"], fs))
commits.sort(key=lambda x: x[0])
print(f"usable commits (touch a candidate file): {len(commits)}")


def to_ord(d):
    y, m, dd = (int(x) for x in d.split("-"))
    return date(y, m, dd).toordinal()


freq_ranks, rec_ranks = {}, {}
freq_count = np.zeros(N, dtype=np.int64)
last_touch = np.full(N, -1, dtype=np.int64)  # ordinal day of last commit, -1 = never touched

ci = 0
print("sweeping bugs in date order (frequency + recency, no future commits)...", flush=True)
for b in evaluable:
    d = bug_date(b)
    while ci < len(commits) and commits[ci][0] < d:
        cd, fs = commits[ci]
        o = to_ord(cd)
        for i in fs:
            freq_count[i] += 1
            if o > last_touch[i]:
                last_touch[i] = o
        ci += 1

    ti = fidx[b["paths"][0]]
    bug_ord = to_ord(d)

    # frequency: higher count = better; rank = # strictly-more-frequent + ties (incl. self)
    fc = freq_count
    frank = int((fc > fc[ti]).sum()) + int((fc == fc[ti]).sum())
    ftop_idx = np.argsort(-fc, kind="stable")[:1000]
    ftop = [int(i) for i in ftop_idx if fc[i] > 0]
    freq_ranks[str(b["id"])] = {"rank": frank, "date": d,
                                 "leaked": str(b["id"]) in leaked, "top": ftop}

    # recency: smaller (bug_ord - last_touch) = better, "never touched" = worst (score -inf)
    recency_score = np.where(last_touch >= 0, -(bug_ord - last_touch), -(10**9))
    rs = recency_score
    rrank = int((rs > rs[ti]).sum()) + int((rs == rs[ti]).sum())
    rtop_idx = np.argsort(-rs, kind="stable")[:1000]
    rtop = [int(i) for i in rtop_idx if rs[i] > -(10**9)]
    rec_ranks[str(b["id"])] = {"rank": rrank, "date": d,
                                "leaked": str(b["id"]) in leaked, "top": rtop}

json.dump(freq_ranks, open(OUT_FREQ, "w"))
json.dump(rec_ranks, open(OUT_REC, "w"))


def summ(ranks, sel, label):
    sel = [i for i in sel if i in ranks]
    if not sel:
        return
    r = np.array([ranks[i]["rank"] for i in sel])
    print(f"  {label:<30} n={len(sel):>4}  R@1={(r<=1).mean()*100:5.1f}%  "
          f"R@5={(r<=5).mean()*100:5.1f}%  R@10={(r<=10).mean()*100:5.1f}%  "
          f"MRR={(1.0/r).mean():.3f}")


for name, ranks in [("FREQUENCY-ONLY", freq_ranks), ("RECENCY-ONLY", rec_ranks)]:
    print()
    print("=" * 78)
    print(f"{name} BASELINE (no report text, no code, no LLM)")
    print("=" * 78)
    allids = list(ranks)
    summ(ranks, allids, "all evaluable")
    summ(ranks, [i for i in allids if not ranks[i]["leaked"]], "clean (no report leakage)")

print()
print("Compare directly against history/prior.py's own printed numbers")
print("(word co-occurrence prior, same bugs, same temporal protocol).")
print(f"\nsaved -> {OUT_FREQ}\nsaved -> {OUT_REC}")
