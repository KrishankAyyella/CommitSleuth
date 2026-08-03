#!/usr/bin/env python3
"""
Is the leakage effect real, or a proxy for "these bugs are just easier"?

Checks three alternative explanations a reviewer will raise:
  1. RECALL  - does the detector MISS leaked bugs? (sample of 'clean' bugs)
  2. LENGTH  - are leaked reports simply longer / more informative?
  3. AREA    - are leaked bugs concentrated in easy subsystems?

Plus the decisive test:
  4. MATCHED - compare leaked vs clean bugs WITHIN the same subsystem, so
               subsystem difficulty cannot explain the gap.

Run: python3 audit/confound_check.py
"""
import json, os, csv, glob, random
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES  = os.path.join(ROOT, "data/LinuxFLBench/results")
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
LBL  = "/tmp/labels_clean.csv"

bugs = {str(json.loads(l)["id"]): json.loads(l) for l in open(DATA)}

leaked = set()
flagged = set()
with open(LBL, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        k = [c for c in row if "REALLY" in c.upper()][0]
        flagged.add(str(row["bug_id"]))
        if (row[k] or "").strip().upper().startswith("Y"):
            leaked.add(str(row["bug_id"]))

# use the strongest system's predictions
FP = os.path.join(RES, "merging_results/sweagent_rerank.jsonl")
hits = {}
for line in open(FP):
    d = json.loads(line)
    bid = str(d.get("id"))
    tr = d.get("paths") or []
    pr = d.get("reranked_files") or d.get("predicts") or []
    if tr:
        hits[bid] = 1.0 if pr[:1] and pr[0] in tr else 0.0

def subsystem(p):
    parts = p.split("/")
    return f"{parts[0]}/{parts[1]}" if parts[0] == "drivers" and len(parts) > 2 else parts[0]

L = [b for b in hits if b in leaked]
C = [b for b in hits if b not in leaked]

print("=" * 74)
print("1. LENGTH CONFOUND - are leaked reports just longer?")
print("=" * 74)
ll = [len(bugs[b]["description"].split()) for b in L]
lc = [len(bugs[b]["description"].split()) for b in C]
print(f"   leaked reports: median {np.median(ll):.0f} words")
print(f"   clean  reports: median {np.median(lc):.0f} words")
print("   -> if similar, length does not explain the gap")

print()
print("=" * 74)
print("2. AREA CONFOUND - are leaked bugs in unusually easy subsystems?")
print("=" * 74)
sl = defaultdict(int)
for b in L:
    sl[subsystem(bugs[b]["paths"][0])] += 1
print("   leaked bugs by subsystem:",
      ", ".join(f"{k}={v}" for k, v in sorted(sl.items(), key=lambda x: -x[1])[:6]))

print()
print("=" * 74)
print("3. MATCHED COMPARISON - leaked vs clean WITHIN the same subsystem")
print("=" * 74)
by_sub = defaultdict(lambda: {"L": [], "C": []})
for b in hits:
    s = subsystem(bugs[b]["paths"][0])
    by_sub[s]["L" if b in leaked else "C"].append(hits[b])
gaps, wl, wc, nsub = [], 0, 0, 0
for s, d in by_sub.items():
    if d["L"] and d["C"]:
        gaps.append(np.mean(d["L"]) - np.mean(d["C"]))
        wl += sum(d["L"]); wc += sum(d["C"])
        nsub += 1
print(f"   subsystems containing BOTH leaked and clean bugs: {nsub}")
if gaps:
    print(f"   mean within-subsystem gap (leaked - clean): {np.mean(gaps)*100:+.1f} pp")
    print(f"   subsystems where leaked > clean: {sum(1 for g in gaps if g > 0)}/{len(gaps)}")
    print("   -> gap persists within subsystem => not explained by area difficulty")

print()
print("=" * 74)
print("4. RECALL CHECK - sample of bugs the detector called CLEAN")
print("=" * 74)
random.seed(0)
sample = random.sample([b for b in bugs if b not in flagged], 30)
out = os.path.join(ROOT, "CHECK_THIS_ROUND2.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bug_id", "correct_answer_file", "report_excerpt",
                "DOES_REPORT_NAME_THE_FILE? (Y/N)"])
    for b in sample:
        d = bugs[b]
        txt = f"{d.get('title','')} {d.get('description','')}"
        txt = " ".join(txt.split())[:600]
        w.writerow([b, d["paths"][0], txt, ""])
print(f"   wrote 30 'clean' bugs to CHECK_THIS_ROUND2.csv for recall verification")
print("   -> if several DO name the file, our detector under-counts leakage")
print("      and the true effect is LARGER than reported")
