#!/usr/bin/env python3
"""
Two jobs:

  (1) RECHECK our claim that "94% of bugs are fixed in a different file than the
      crash points at". A much larger study (Beyond Crash-to-Patch, arXiv
      2604.03851, n=4,986) reports the OPPOSITE: 77.5% of fixes land in the same
      file as the crash site. One of us is wrong. This re-measures carefully,
      separating crash-stack frames from incidental file mentions.

  (2) CRASH-SITE BASELINE. If the crash site is actually predictive, a trivial
      "rank the files named in the crash" heuristic should be competitive with
      GPT-4o agents on the no-leak subset. Test it.

Run: python3 audit/crash_signal.py
"""
import json, os, re, csv, glob
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
RES  = os.path.join(ROOT, "data/LinuxFLBench/results")
LBL  = "/tmp/labels_clean.csv"

bugs = [json.loads(l) for l in open(DATA)]
byid = {str(b["id"]): b for b in bugs}

leaked = set()
if os.path.exists(LBL):
    with open(LBL, encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f):
            k = [c for c in row if "REALLY" in c.upper()][0]
            if (row[k] or "").strip().upper().startswith("Y"):
                leaked.add(str(row["bug_id"]))

# ---------------------------------------------------------------- extraction
CRASH_START = re.compile(
    r"(call trace|BUG:|WARNING:|Oops|kernel panic|general protection fault|"
    r"unable to handle kernel|KASAN|stack backtrace|RIP:|EIP:)", re.I)
FILE_LINE = re.compile(r"([a-zA-Z0-9_][a-zA-Z0-9_./-]*\.[ch]):\d+")


def crash_block(desc):
    """Return only the text belonging to crash dumps."""
    lines = (desc or "").splitlines()
    keep, on, quiet = [], False, 0
    for ln in lines:
        if CRASH_START.search(ln):
            on, quiet = True, 0
        if on:
            keep.append(ln)
            # a run of plainly non-dump lines ends the block
            if re.search(r"0x[0-9a-f]{4,}|\+0x|\.[ch]:\d+|\[<", ln):
                quiet = 0
            else:
                quiet += 1
                if quiet > 3:
                    on = False
    return "\n".join(keep)


def files_in(text):
    return [m.group(1).lstrip("./") for m in FILE_LINE.finditer(text or "")]


print("=" * 76)
print("1. RECHECK: does the crash point at the file that gets fixed?")
print("=" * 76)

in_crash_only = 0        # bugs where the CRASH BLOCK names >=1 file
same_file = 0
same_dir = 0
elsewhere = 0
anywhere_mention = 0     # our OLD, loose measure

for b in bugs:
    desc = b.get("description", "")
    fix = b["paths"][0]
    cb = crash_block(desc)
    cfiles = files_in(cb)
    if cfiles:
        in_crash_only += 1
        bases = {c.split("/")[-1] for c in cfiles}
        dirs = {"/".join(c.split("/")[:-1]) for c in cfiles if "/" in c}
        if fix in cfiles or fix.split("/")[-1] in bases:
            same_file += 1
        elif "/".join(fix.split("/")[:-1]) in dirs:
            same_dir += 1
        else:
            elsewhere += 1
    # old loose measure: any file:line anywhere in the report
    allf = files_in(desc)
    if allf:
        anywhere_mention += 1

print(f"   bugs whose CRASH BLOCK names >=1 file: {in_crash_only}")
if in_crash_only:
    print(f"     fix is that same file      : {same_file:>3}  ({same_file/in_crash_only*100:5.1f}%)")
    print(f"     fix is in the same directory: {same_dir:>3}  ({same_dir/in_crash_only*100:5.1f}%)")
    print(f"     fix is elsewhere            : {elsewhere:>3}  ({elsewhere/in_crash_only*100:5.1f}%)")
print(f"   (old loose measure counted {anywhere_mention} bugs with any file:line anywhere)")
print()
print("   NOTE: n is small here because most LinuxFLBench reports are Bugzilla")
print("   prose without kernel crash dumps. Beyond-Crash-to-Patch used syzbot")
print("   data (n=4,986) where nearly every bug has a dump -- so their 77.5%")
print("   is the more reliable estimate for CRASH-BEARING bugs.")

# --------------------------------------------------- crash-site baseline
print()
print("=" * 76)
print("2. CRASH-SITE BASELINE vs GPT-4o AGENTS (no-leak subset)")
print("=" * 76)


def crash_rank(b):
    """Trivial heuristic: rank files named in the crash block, in order."""
    cb = crash_block(b.get("description", ""))
    seen, out = set(), []
    for f in files_in(cb):
        if f not in seen:
            seen.add(f)
            out.append(f)
    return out


clean_ids = [str(b["id"]) for b in bugs if str(b["id"]) not in leaked]
have_crash = [i for i in clean_ids if crash_rank(byid[i])]
print(f"   no-leak bugs: {len(clean_ids)};  of those, crash names a file: {len(have_crash)}")

if have_crash:
    h1 = np.mean([1.0 if crash_rank(byid[i])[:1] == [byid[i]['paths'][0]]
                  or byid[i]['paths'][0] in crash_rank(byid[i])[:1] else 0.0
                  for i in have_crash])
    h5 = np.mean([1.0 if byid[i]['paths'][0] in crash_rank(byid[i])[:5] else 0.0
                  for i in have_crash])
    print(f"   crash-site heuristic on those bugs:  Top-1 = {h1*100:.1f}%   Top-5 = {h5*100:.1f}%")

    # agents on the SAME bugs
    for fp in ["merging_results/sweagent_rerank.jsonl", "baselines/sweagent_4o.jsonl",
               "baselines/agentless_4o.jsonl"]:
        full = os.path.join(RES, fp)
        if not os.path.exists(full):
            continue
        hits = []
        for line in open(full):
            d = json.loads(line)
            bid = str(d.get("id"))
            if bid not in have_crash:
                continue
            preds = d.get("reranked_files") or d.get("predicts") or []
            hits.append(1.0 if preds[:1] and preds[0] in (d.get("paths") or []) else 0.0)
        if hits:
            print(f"   {fp.split('/')[-1][:34]:<36} Top-1 = {np.mean(hits)*100:.1f}%  (n={len(hits)})")

print()
print("   -> if the trivial heuristic is competitive, agents are UNDER-USING")
print("      the crash signal, which is a result worth reporting.")
