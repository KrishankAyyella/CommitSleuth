#!/usr/bin/env python3
"""
Objective replacement for the (dropped) manual failure taxonomy.

Instead of asking a human "why is this bug hard?", we measure WHERE the systems
land when they are wrong, and which measurable properties predict failure.
Everything here is computed -- no judgement calls, so nothing depends on
non-expert labelling.

  A. NEAR-MISS GEOMETRY   how far off is a wrong answer? same directory?
                          same subsystem? completely elsewhere?
  B. GRANULARITY GAP      subsystem-level vs file-level accuracy. A large gap
                          means the systems know roughly where to look and fail
                          at the last step -> motivates two-stage localization.
  C. DIFFICULTY CORRELATES which objective properties predict failure
                          (subsystem size, metadata presence, crash presence,
                          regression flag, report length).
  D. METADATA BUG CLASSES classes derived from objective markers (KASAN, oops,
                          warning, regression flag) rather than human opinion.

Run: python3 audit/failure_geometry.py
"""
import json, os, re, csv
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
RES  = os.path.join(ROOT, "data/LinuxFLBench/results")
LBL  = "/tmp/labels_clean.csv"
KERNEL = os.path.join(ROOT, "data/linux")

bugs = {str(json.loads(l)["id"]): json.loads(l) for l in open(DATA)}

leaked = set()
with open(LBL, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        k = [c for c in row if "REALLY" in c.upper()][0]
        if (row[k] or "").strip().upper().startswith("Y"):
            leaked.add(str(row["bug_id"]))

SYSTEMS = ["baselines/sweagent_4o", "baselines/agentless_4o",
           "baselines/autocoderover_4o", "merging_results/sweagent_rerank"]

def load(name):
    out = {}
    for line in open(os.path.join(RES, name + ".jsonl")):
        d = json.loads(line)
        bid = str(d.get("id"))
        tr = d.get("paths") or []
        pr = d.get("reranked_files") or d.get("predicts") or []
        if tr:
            out[bid] = (pr, tr)
    return out

preds = {n: load(n) for n in SYSTEMS}
clean = [b for b in bugs if b not in leaked and b in preds[SYSTEMS[0]]]

def subsys(p):
    q = p.split("/")
    if q[0] == "drivers" and len(q) > 2:
        return f"drivers/{q[1]}"
    return q[0]

def directory(p):
    return "/".join(p.split("/")[:-1])

# ---------------------------------------------------------------- A + B
print("=" * 78)
print("A/B.  WHERE DO WRONG ANSWERS LAND?   (leak-free bugs, n=%d)" % len(clean))
print("=" * 78)
print(f"{'system':<26}{'file':>8}{'dir':>8}{'subsys':>9}{'nowhere':>9}")
print("-" * 78)
for n in SYSTEMS:
    f_ok = d_ok = s_ok = none = 0
    for b in clean:
        pr, tr = preds[n][b]
        if not pr:
            none += 1
            continue
        top, truth = pr[0], tr[0]
        if top in tr:
            f_ok += 1
        elif directory(top) == directory(truth):
            d_ok += 1
        elif subsys(top) == subsys(truth):
            s_ok += 1
        else:
            none += 1
    t = len(clean)
    print(f"{n.split('/')[-1][:25]:<26}{f_ok/t*100:>7.1f}%{d_ok/t*100:>7.1f}%"
          f"{s_ok/t*100:>8.1f}%{none/t*100:>8.1f}%")

print()
print("   file    = exactly right (Top-1 hit)")
print("   dir     = wrong file, right directory")
print("   subsys  = wrong directory, right subsystem")
print("   nowhere = wrong subsystem entirely")
print()
print("   GRANULARITY GAP = file vs (file+dir+subsys). A big gap means systems")
print("   locate the right region and fail at the final choice -> a two-stage")
print("   method has room. A small gap means they are lost entirely.")

for n in SYSTEMS:
    f_ok = sum(1 for b in clean if preds[n][b][0] and preds[n][b][0][0] in preds[n][b][1])
    reg = 0
    for b in clean:
        pr, tr = preds[n][b]
        if pr and subsys(pr[0]) == subsys(tr[0]):
            reg += 1
    print(f"   {n.split('/')[-1][:25]:<26} file={f_ok/len(clean)*100:5.1f}%  "
          f"subsystem={reg/len(clean)*100:5.1f}%  gap={(reg-f_ok)/len(clean)*100:+5.1f}pp")

# ---------------------------------------------------------------- C
print()
print("=" * 78)
print("C.  OBJECTIVE DIFFICULTY CORRELATES (mean Top-1 over 3 baseline agents)")
print("=" * 78)

def score(b):
    return np.mean([1.0 if preds[n][b][0] and preds[n][b][0][0] in preds[n][b][1] else 0.0
                    for n in SYSTEMS[:3]])

# subsystem size = number of files in the truth file's directory (proxy for haystack)
dirsize = {}
for b in clean:
    d = os.path.join(KERNEL, directory(bugs[b]["paths"][0]))
    try:
        dirsize[b] = len([x for x in os.listdir(d) if x.endswith((".c", ".h"))])
    except Exception:
        dirsize[b] = None

def bucket_report(name, keyfn, buckets):
    print(f"\n   {name}")
    for label, test in buckets:
        sel = [b for b in clean if test(keyfn(b))]
        if sel:
            print(f"     {label:<26} n={len(sel):>4}  Top-1={np.mean([score(b) for b in sel])*100:5.1f}%")

bucket_report("directory size (candidate haystack)", lambda b: dirsize[b],
              [("small (<20 files)", lambda v: v is not None and v < 20),
               ("medium (20-80)", lambda v: v is not None and 20 <= v < 80),
               ("large (>=80)", lambda v: v is not None and v >= 80)])

bucket_report("Component metadata present?", lambda b: (bugs[b].get("Component") or "").strip().lower(),
              [("useful component", lambda v: v not in ("", "other")),
               ("missing / 'Other'", lambda v: v in ("", "other"))])

CRASH = re.compile(r"call trace|BUG:|WARNING:|Oops|panic|KASAN|RIP:", re.I)
bucket_report("crash dump present?", lambda b: bugs[b].get("description", ""),
              [("has crash text", lambda v: bool(CRASH.search(v))),
               ("no crash text", lambda v: not CRASH.search(v))])

bucket_report("regression flag", lambda b: (bugs[b].get("Regression") or "").strip().lower(),
              [("Regression = Yes", lambda v: v == "yes"),
               ("Regression = No", lambda v: v == "no")])

bucket_report("top-level area", lambda b: subsys(bugs[b]["paths"][0]).split("/")[0],
              [("drivers", lambda v: v == "drivers"),
               ("net", lambda v: v == "net"),
               ("fs", lambda v: v == "fs"),
               ("kernel/mm/arch", lambda v: v in ("kernel", "mm", "arch"))])

# ---------------------------------------------------------------- D
print()
print("=" * 78)
print("D.  METADATA-DERIVED BUG CLASSES (objective markers, no human labelling)")
print("=" * 78)
MARK = [("KASAN / memory-safety", re.compile(r"KASAN|use-after-free|out-of-bounds|slab-out", re.I)),
        ("oops / null-deref", re.compile(r"Oops|null pointer dereference|BUG: unable to handle", re.I)),
        ("WARNING / assertion", re.compile(r"WARNING: (CPU|at)", re.I)),
        ("hang / lockup", re.compile(r"soft lockup|hung task|deadlock|stall", re.I)),
        ("no failure marker", None)]
for label, rx in MARK:
    if rx is None:
        sel = [b for b in clean if not any(r.search(bugs[b].get("description", ""))
                                           for _, r in MARK if r is not None)]
    else:
        sel = [b for b in clean if rx.search(bugs[b].get("description", ""))]
    if sel:
        print(f"   {label:<26} n={len(sel):>4}  Top-1={np.mean([score(b) for b in sel])*100:5.1f}%")

print()
print("   These classes come from regex over failure markers the kernel itself")
print("   printed -- reproducible and defensible without expert labelling.")
