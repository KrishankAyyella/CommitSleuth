#!/usr/bin/env python3
"""
Orthogonal-taxonomy check on the concentration limitation.

MOTIVATION. The paper's transfer analysis groups bugs by PATH PREFIX
(drivers/, fs/, net/, ...) and finds the cascade gain concentrated in
drivers/, which supplies 74% of clean bugs. A reviewer can reasonably ask
whether "concentrated in drivers/" is a property of the method or an artefact
of the grouping variable: path prefix is derived from the ground-truth file,
i.e. from the answer itself.

LinuxFLBench carries Bugzilla metadata that provides an INDEPENDENT taxonomy,
assigned by bug triagers from the report, not derived from the fix location:
  Product        (e.g. Drivers, File System, Networking, Memory Management)
  Component      (finer-grained, within Product)
  Classification
Grouping by Product is therefore orthogonal to path prefix in provenance,
though the two are correlated in content -- a bug triaged under Product
"Drivers" usually is fixed under drivers/. The value of the check is that the
label comes from the report side, so a concentration that appears under BOTH
groupings cannot be an artefact of reading the answer.

We report, per Product: n, cascade dR@10, bug-level bootstrap CI, and the
agreement rate between Product and path prefix.

Run: python3 history/orthogonal_taxonomy.py
"""
import os, csv, json, pickle
from collections import Counter, defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
HRANK = os.path.join(ROOT, "history/prior_ranks.json")
RES = os.path.join(ROOT, "data/LinuxFLBench/results")
LBL = "/tmp/labels_clean.csv"
OUT = os.path.join(ROOT, "history/orthogonal_taxonomy_results.json")

bugs = {str(json.loads(l)["id"]): json.loads(l) for l in open(DATA)}
files = pickle.load(open(CAND, "rb"))
fidx = {f: i for i, f in enumerate(files)}
hist = json.load(open(HRANK))

leaked = set()
with open(LBL, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        k = [c for c in row if "REALLY" in c.upper()][0]
        if (row[k] or "").strip().upper().startswith("Y"):
            leaked.add(str(row["bug_id"]))


def agent_lists(name):
    out = {}
    for line in open(os.path.join(RES, name + ".jsonl")):
        r = json.loads(line)
        if not r.get("paths"):
            continue
        p = r.get("reranked_files") or r.get("predicts") or []
        out[str(r["id"])] = [fidx[x] for x in p if x in fidx]
    return out


def hits10(order, t):
    for i, f in enumerate(order, 1):
        if f == t:
            return 1 if i <= 10 else 0
    return 0


def pboot(a, b, iters=5000, seed=0):
    if len(a) < 5:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    d = np.asarray(a, float) - np.asarray(b, float)
    m = d[rng.integers(0, len(d), (iters, len(d)))].mean(1) * 100
    return d.mean() * 100, float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


ids = sorted([b for b in hist if b in bugs and bugs[b]["paths"][0] in fidx])
clean = [b for b in ids if b not in leaked]
TRUTH = {b: fidx[bugs[b]["paths"][0]] for b in clean}
HISTMAP = {b: {int(f): r + 1 for r, f in enumerate(hist[b]["top"])} for b in clean}

AGENTS = ["baselines/sweagent_4o", "baselines/agentless_4o",
          "baselines/autocoderover_4o", "merging_results/sweagent_rerank"]
AG = {n: agent_lists(n) for n in AGENTS}


def prefix(b):
    return bugs[b]["paths"][0].split("/")[0]


def product(b):
    return (bugs[b].get("Product") or "").strip() or "(blank)"


# ------------------------------------------------- agreement between groupings
print("=" * 96)
print("STEP 1: do the two groupings agree? (Bugzilla Product vs ground-truth path prefix)")
print("=" * 96)
pairs = Counter((product(b), prefix(b)) for b in clean)
prod_n = Counter(product(b) for b in clean)
pref_n = Counter(prefix(b) for b in clean)
print(f"{'Bugzilla Product':<26}{'n':>5}   dominant path prefix (share)")
print("-" * 96)
for p, n in prod_n.most_common():
    sub = [(pf, c) for (pp, pf), c in pairs.items() if pp == p]
    sub.sort(key=lambda kv: -kv[1])
    top, c = sub[0]
    print(f"{p[:25]:<26}{n:>5}   {top}/ {c}/{n} ({c/n*100:.0f}%)")
print()
print(f"path-prefix distribution: {dict(pref_n.most_common())}")
drivers_share = pref_n.get("drivers", 0) / len(clean) * 100
print(f"drivers/ share of clean bugs: {drivers_share:.1f}%")

# ------------------------------------------------- cascade gain by Product
print()
print("=" * 96)
print("STEP 2: cascade dR@10 grouped by Bugzilla Product (report-side label)")
print("=" * 96)
print("H: if the gain is genuinely concentrated, it concentrates under BOTH groupings.")
print()
results = {}
BIG = [p for p, n in prod_n.most_common() if n >= 10]
for name in AGENTS:
    L = AG[name]
    print(f"  {name.split('/')[-1]}")
    print(f"    {'Product':<26}{'n':>5}{'base':>9}{'casc':>9}   {'dR@10 [95% CI]':>22}")
    for p in BIG:
        sel = [b for b in clean if product(b) == p and b in L]
        if len(sel) < 5:
            continue
        base, casc = [], []
        for b in sel:
            t = TRUTH[b]; al = L[b]
            base.append(hits10(al, t))
            seen = set(al)
            tail = [f for f, _ in sorted(HISTMAP[b].items(), key=lambda kv: kv[1]) if f not in seen]
            casc.append(hits10(al + tail, t))
        d, lo, hi = pboot(casc, base)
        sig = "*" if lo == lo and lo > 0 else " "
        results.setdefault(name, {})[p] = {"n": len(sel), "d": d, "lo": lo, "hi": hi}
        print(f"    {p[:25]:<26}{len(sel):>5}{np.mean(base)*100:>8.1f}%{np.mean(casc)*100:>8.1f}%   "
              f"{d:>+7.1f} [{lo:+.1f},{hi:+.1f}]{sig}")
    print()

# ------------------------------------------------- non-Drivers pooled
print("=" * 96)
print("STEP 3: pooled NON-'Drivers' Product bugs (the orthogonal analogue of the 31 non-driver bugs)")
print("=" * 96)
print(f"{'system':<28}{'n':>5}{'base':>9}{'casc':>9}   {'dR@10 [95% CI]':>22}")
print("-" * 96)
for name in AGENTS:
    L = AG[name]
    sel = [b for b in clean if product(b) != "Drivers" and b in L]
    base, casc = [], []
    for b in sel:
        t = TRUTH[b]; al = L[b]
        base.append(hits10(al, t))
        seen = set(al)
        tail = [f for f, _ in sorted(HISTMAP[b].items(), key=lambda kv: kv[1]) if f not in seen]
        casc.append(hits10(al + tail, t))
    d, lo, hi = pboot(casc, base)
    sig = "*" if lo == lo and lo > 0 else " "
    results.setdefault(name, {})["NON-Drivers"] = {"n": len(sel), "d": d, "lo": lo, "hi": hi}
    print(f"{name.split('/')[-1][:27]:<28}{len(sel):>5}{np.mean(base)*100:>8.1f}%{np.mean(casc)*100:>8.1f}%   "
          f"{d:>+7.1f} [{lo:+.1f},{hi:+.1f}]{sig}")

json.dump({"drivers_path_share": drivers_share, "by_system": results},
          open(OUT, "w"), indent=2, default=float)
print(f"\nsaved -> {OUT}")
