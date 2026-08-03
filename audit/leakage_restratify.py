#!/usr/bin/env python3
"""
Re-stratify the FIELD'S OWN PUBLISHED PREDICTIONS by report leakage.

LinuxFLBench ships per-bug predictions for SWE-Agent / Agentless / AutoCodeRover
(and their LinuxFL+ variants). That means we can ask the central question at zero
LLM cost:

    How much of each system's reported accuracy comes from bugs whose report
    already NAMES the answer?

Leakage tiers (computed from the report text only):
    FULL  - the full ground-truth path appears in the report
    BASE  - the basename appears           (e.g. "video_detect.c")
    STEM  - the filename stem appears      (e.g. "video_detect")
    NONE  - no mention of the file

Run: python3 audit/leakage_restratify.py
"""
import json, os, re, glob
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES  = os.path.join(ROOT, "data/LinuxFLBench/results")
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
OUT  = os.path.join(ROOT, "audit/results/leakage_stratified.json")


def load_reports():
    rep = {}
    for line in open(DATA):
        b = json.loads(line)
        rep[str(b["id"])] = f"{b.get('title','')}\n{b.get('description','')}"
    return rep


def leak_tier(report, truth_path):
    r = (report or "").lower()
    p = truth_path.lower()
    if p in r:
        return "FULL"
    base = p.split("/")[-1]
    if base in r:
        return "BASE"
    stem = base.rsplit(".", 1)[0]
    # require a word-ish boundary so short stems don't match everything
    if len(stem) >= 4 and re.search(r"(?<![a-z0-9_])" + re.escape(stem) + r"(?![a-z0-9_])", r):
        return "STEM"
    return "NONE"


def hits(predicts, truths, k):
    return int(any(p in truths for p in predicts[:k]))


def main():
    reports = load_reports()
    rows = []
    files = sorted(glob.glob(os.path.join(RES, "**", "*.jsonl"), recursive=True))

    for fp in files:
        name = os.path.relpath(fp, RES).replace(".jsonl", "")
        per_tier = defaultdict(lambda: {"n": 0, "h1": 0, "h5": 0, "h10": 0})
        overall = {"n": 0, "h1": 0, "h5": 0, "h10": 0}
        for line in open(fp):
            try:
                d = json.loads(line)
            except Exception:
                continue
            bid = str(d.get("id"))
            truths = d.get("paths") or []
            preds = d.get("predicts") or []
            if not truths or bid not in reports:
                continue
            tier = leak_tier(reports[bid], truths[0])
            for bucket in (per_tier[tier], overall):
                bucket["n"] += 1
                bucket["h1"] += hits(preds, truths, 1)
                bucket["h5"] += hits(preds, truths, 5)
                bucket["h10"] += hits(preds, truths, 10)
        if overall["n"] == 0:
            continue
        row = {"system": name, "overall_n": overall["n"],
               "overall_R1": overall["h1"] / overall["n"] * 100,
               "overall_R10": overall["h10"] / overall["n"] * 100}
        for t in ("FULL", "BASE", "STEM", "NONE"):
            b = per_tier[t]
            row[f"{t}_n"] = b["n"]
            row[f"{t}_R1"] = (b["h1"] / b["n"] * 100) if b["n"] else None
        rows.append(row)

    # leakage distribution over the benchmark itself
    dist = defaultdict(int)
    for line in open(DATA):
        b = json.loads(line)
        dist[leak_tier(f"{b.get('title','')}\n{b.get('description','')}", b["paths"][0])] += 1
    total = sum(dist.values())

    print("=" * 78)
    print("LEAKAGE DISTRIBUTION ACROSS LinuxFLBench (250 bugs)")
    print("=" * 78)
    for t in ("FULL", "BASE", "STEM", "NONE"):
        print(f"  {t:<5} {dist[t]:>4}  ({dist[t]/total*100:5.1f}%)")
    leaked = total - dist["NONE"]
    print(f"  -> report names the answer somehow: {leaked}/{total} ({leaked/total*100:.1f}%)")

    print()
    print("=" * 78)
    print("PUBLISHED SYSTEMS: R@1 OVERALL vs ON NON-LEAKING BUGS")
    print("=" * 78)
    print(f"{'system':<48}{'n':>5}{'overall':>9}{'NONE':>8}{'drop':>8}")
    print("-" * 78)
    rows.sort(key=lambda r: -(r["overall_R1"]))
    for r in rows:
        none_r1 = r["NONE_R1"]
        drop = "" if none_r1 is None else f"{none_r1 - r['overall_R1']:+.1f}"
        ns = "n/a" if none_r1 is None else f"{none_r1:.1f}%"
        print(f"{r['system']:<48}{r['overall_n']:>5}{r['overall_R1']:>8.1f}%{ns:>8}{drop:>8}")

    json.dump({"leak_distribution": dict(dist), "rows": rows}, open(OUT, "w"), indent=2)
    print(f"\nsaved -> {OUT}")


if __name__ == "__main__":
    main()
