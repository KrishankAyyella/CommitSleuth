#!/usr/bin/env python3
"""
Track 1.4 (contamination) + Track 2.1 (headroom) -- both run on data in hand.

1.4 CONTAMINATION: LinuxFLBench bugs are 2003-2020 and public for years, so
    they may sit in the models' training data. If systems do better on OLDER /
    more-discussed bugs (after controlling for leakage), memorisation is a
    plausible contributor.

2.1 HEADROOM: we hold predictions from several agents. Do they fail on the SAME
    bugs, or different ones? If errors are uncorrelated, an oracle that picks
    the best system per bug scores far above any single system -- and that gap
    is the headroom available to a smarter combiner.

Run: python3 audit/contamination_headroom.py
"""
import json, os, re, csv, glob
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
RES  = os.path.join(ROOT, "data/LinuxFLBench/results")
LBL  = "/tmp/labels_clean.csv"

bugs = {str(json.loads(l)["id"]): json.loads(l) for l in open(DATA)}

leaked = set()
with open(LBL, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        k = [c for c in row if "REALLY" in c.upper()][0]
        if (row[k] or "").strip().upper().startswith("Y"):
            leaked.add(str(row["bug_id"]))

BASE = ["baselines/sweagent_4o", "baselines/agentless_4o", "baselines/autocoderover_4o"]

def load(name):
    out = {}
    fp = os.path.join(RES, name + ".jsonl")
    for line in open(fp):
        d = json.loads(line)
        bid = str(d.get("id"))
        tr = d.get("paths") or []
        pr = d.get("reranked_files") or d.get("predicts") or []
        if tr:
            out[bid] = 1.0 if pr[:1] and pr[0] in tr else 0.0
    return out

sysres = {n: load(n) for n in BASE}
clean = [b for b in bugs if b not in leaked and b in sysres[BASE[0]]]

def year(b):
    m = re.search(r"(20\d\d)", bugs[b].get("Reported", "") or "")
    return int(m.group(1)) if m else None

print("=" * 76)
print("1.4  CONTAMINATION PROBE (leak-free bugs only, n=%d)" % len(clean))
print("=" * 76)
buckets = {"2003-2008": [], "2009-2012": [], "2013-2020": []}
for b in clean:
    y = year(b)
    if y is None:
        continue
    k = "2003-2008" if y <= 2008 else ("2009-2012" if y <= 2012 else "2013-2020")
    buckets[k].append(np.mean([sysres[n][b] for n in BASE]))
print(f"{'report era':<14}{'n':>5}{'mean Top-1 (3 agents)':>24}")
print("-" * 76)
for k, v in buckets.items():
    if v:
        print(f"{k:<14}{len(v):>5}{np.mean(v)*100:>23.1f}%")
print()
print("   Older bugs have been public longer -> more training exposure.")
print("   A rising trend toward older eras would be consistent with memorisation;")
print("   a flat/inverse trend argues against it. NOT proof either way --")
print("   confounds (bug style, kernel era) remain. A clean test needs")
print("   post-cutoff bugs, i.e. the fresh-syzbot set.")

# also: does report length predict success? (a plain difficulty proxy)
ln = [(len(bugs[b].get("description", "").split()),
       np.mean([sysres[n][b] for n in BASE])) for b in clean]
lo = [s for l, s in ln if l < 150]
hi = [s for l, s in ln if l >= 150]
print(f"\n   short reports (<150 w): {np.mean(lo)*100:5.1f}%  (n={len(lo)})")
print(f"   long  reports (>=150 w): {np.mean(hi)*100:5.1f}%  (n={len(hi)})")

print()
print("=" * 76)
print("2.1  HEADROOM: do agents fail on the SAME bugs?")
print("=" * 76)
for n in BASE:
    print(f"   {n.split('/')[-1]:<24} Top-1 = {np.mean([sysres[n][b] for b in clean])*100:5.1f}%")

oracle = np.mean([max(sysres[n][b] for n in BASE) for b in clean])
allthree = np.mean([min(sysres[n][b] for n in BASE) for b in clean])
best = max(np.mean([sysres[n][b] for b in clean]) for n in BASE)
print("-" * 76)
print(f"   ORACLE (best system per bug)   = {oracle*100:5.1f}%")
print(f"   ALL THREE correct              = {allthree*100:5.1f}%")
print(f"   best single system             = {best*100:5.1f}%")
print(f"   => HEADROOM from perfect selection: {(oracle-best)*100:+.1f} pp")

solved_by_any = sum(1 for b in clean if max(sysres[n][b] for n in BASE) > 0)
print(f"\n   bugs solved by at least one agent: {solved_by_any}/{len(clean)} "
      f"({solved_by_any/len(clean)*100:.1f}%)")
print(f"   bugs NO agent solves             : {len(clean)-solved_by_any}/{len(clean)} "
      f"({(len(clean)-solved_by_any)/len(clean)*100:.1f}%)  <- the hard core")

# pairwise disagreement
print("\n   pairwise: how often do two agents disagree on a bug?")
for i in range(len(BASE)):
    for j in range(i + 1, len(BASE)):
        d = np.mean([1.0 if sysres[BASE[i]][b] != sysres[BASE[j]][b] else 0.0 for b in clean])
        print(f"     {BASE[i].split('/')[-1][:18]:<20} vs {BASE[j].split('/')[-1][:18]:<20} {d*100:5.1f}%")

# save the hard core for the failure taxonomy (Track 2.2)
hard = [b for b in clean if max(sysres[n][b] for n in BASE) == 0]
out = os.path.join(ROOT, "TAXONOMY_SHEET.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["bug_id", "correct_answer_file", "component", "report_excerpt",
                "WHY_IS_THIS_HARD? (cross-subsystem/timing/hardware/vague/other)"])
    for b in hard[:40]:
        d = bugs[b]
        txt = " ".join(f"{d.get('title','')} {d.get('description','')}".split())[:500]
        w.writerow([b, d["paths"][0], d.get("Component", ""), txt, ""])
print(f"\n   wrote {min(len(hard),40)} unsolved bugs -> TAXONOMY_SHEET.csv (Track 2.2)")
