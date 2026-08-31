#!/usr/bin/env python3
"""
Fixed-k confound check for the cascade fusion result.

Critique: the reported top-10 recall gain from appending the historical prior
below an agent's ranking (history/fusion_v2.py, section A) might come mostly
from the prior filling in bugs where the agent returned a SHORT or EMPTY
candidate list, rather than from the prior adding genuinely useful ranked
candidates below a full top-10 an agent already produced. FUSION_RESULTS.md
already flags this qualitatively ("because history supplies an answer when
the agent returned a short or empty list") but does not quantify it.

This script:
  1. Reports, per agent system, how many of the 117 clean bugs have fewer
     than 10 candidates in the agent's own ranked list (predicts/reranked_files)
     before the cascade is applied.
  2. Recomputes the cascade's R@10 gain SEPARATELY for (a) bugs where the
     agent's own list already had >=10 candidates ("full-list subset") and
     (b) bugs where it did not ("short-list subset"), so the reported gain
     can be attributed to the right mechanism.

Run: python3 history/fixed_k_check.py
"""
import os, csv, json, pickle
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
HRANK = os.path.join(ROOT, "history/prior_ranks.json")
RES = os.path.join(ROOT, "data/LinuxFLBench/results")
LBL = "/tmp/labels_clean.csv"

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


def hits(order, t, ks=(1, 5, 10)):
    p = None
    for i, f in enumerate(order, 1):
        if f == t:
            p = i
            break
    return [1 if p and p <= k else 0 for k in ks]


def pboot(a, b, iters=5000, seed=0):
    if len(a) < 5:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    d = np.asarray(a, float) - np.asarray(b, float)
    m = d[rng.integers(0, len(d), (iters, len(d)))].mean(1) * 100
    return d.mean() * 100, float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


ids = sorted([b for b in hist if b in bugs and bugs[b]["paths"][0] in fidx])
clean = [b for b in ids if b not in leaked]
print(f"clean bugs: {len(clean)}")

AGENTS = ["baselines/sweagent_4o", "baselines/agentless_4o",
          "baselines/autocoderover_4o", "merging_results/sweagent_rerank"]
AG = {n: agent_lists(n) for n in AGENTS}
TRUTH = {b: fidx[bugs[b]["paths"][0]] for b in clean}
HISTMAP = {b: {int(f): r + 1 for r, f in enumerate(hist[b]["top"])} for b in clean}

print()
print("=" * 100)
print("STEP 1: agent list-length distribution over the 117 clean bugs")
print("=" * 100)
print(f"{'system':<26}{'n scored':>10}{'n < 10 cands':>14}{'n == 0 cands':>14}{'median len':>12}")
print("-" * 100)
lenstats = {}
for name in AGENTS:
    L = AG[name]
    sel = [b for b in clean if b in L]
    lens = np.array([len(L[b]) for b in sel])
    short = int((lens < 10).sum())
    empty = int((lens == 0).sum())
    lenstats[name] = (sel, lens)
    print(f"{name.split('/')[-1][:25]:<26}{len(sel):>10}{short:>14}{empty:>14}{int(np.median(lens)):>12}")

print()
print("=" * 100)
print("STEP 2: cascade R@10 gain, split by whether the agent's own list already had >=10 candidates")
print("=" * 100)
print(f"{'system':<26}{'subset':<12}{'n':>5}{'base R@10':>11}{'casc R@10':>11}   {'dR@10 [95% CI]':>22}")
print("-" * 100)
for name in AGENTS:
    L = AG[name]
    sel, lens = lenstats[name]
    full_ids = [b for b, n in zip(sel, lens) if n >= 10]
    short_ids = [b for b, n in zip(sel, lens) if n < 10]
    for label, subset in [("full (>=10)", full_ids), ("short (<10)", short_ids), ("all", sel)]:
        b10, c10 = [], []
        for b in subset:
            t = TRUTH[b]
            al = L[b]
            b10.append(hits(al, t)[2])
            seen = set(al)
            tail = [f for f, _ in sorted(HISTMAP[b].items(), key=lambda kv: kv[1]) if f not in seen]
            c10.append(hits(al + tail, t)[2])
        d, lo, hi = pboot(c10, b10)
        sig = "*" if (lo == lo and lo > 0) else " "
        base = f"{np.mean(b10)*100:>10.1f}%" if b10 else f"{'n/a':>11}"
        casc = f"{np.mean(c10)*100:>10.1f}%" if c10 else f"{'n/a':>11}"
        ci = f"{d:>+7.1f} [{lo:+.1f},{hi:+.1f}]{sig}" if d == d else "insufficient n"
        print(f"{name.split('/')[-1][:25]:<26}{label:<12}{len(subset):>5}{base}{casc}   {ci:>22}")
    print()

print("Interpretation: if the gain on the 'full (>=10)' subset is still positive and")
print("its CI excludes zero, the cascade is adding genuinely useful ranked candidates")
print("below what the agent already supplied, not just filling gaps in short lists.")
print("If the gain collapses to ~0 on the full-list subset, the reported R@10 lift is")
print("mostly a gap-filling effect and the paper's claim needs to be qualified.")
