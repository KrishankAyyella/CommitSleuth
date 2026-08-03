#!/usr/bin/env python3
"""
HUMAN-VERIFIED leakage audit.

Replaces the automatic leakage detector with Krishank's manual Y/N labels for
the 38 flagged bugs, then recomputes every published system's accuracy on
leaked vs. clean bugs.

Also reports detector precision (how often the automatic flag was right), which
is itself a result: it tells future users how much to trust the cheap detector.

Run: python3 audit/verified_audit.py
"""
import json, os, re, csv, glob
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES  = os.path.join(ROOT, "data/LinuxFLBench/results")
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
LBL  = "/tmp/labels_clean.csv"           # filled-in by hand
OUTJ = os.path.join(ROOT, "audit/results/verified_audit.json")


def load_labels(strict_ig=False):
    """bug_id -> True (really names the file) / False.

    'Y IG' = 'yes, I guess' -> counted as Y by default; strict_ig=True drops it,
    for a sensitivity check.
    """
    labels = {}
    with open(LBL, encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f):
            key = [k for k in row if "REALLY" in k.upper()][0]
            v = (row[key] or "").strip().upper()
            if not v:
                continue
            if v.startswith("Y"):
                if v != "Y" and strict_ig:
                    continue
                labels[str(row["bug_id"])] = True
            elif v.startswith("N"):
                labels[str(row["bug_id"])] = False
    return labels


def hit(preds, truths, k=1):
    return 1.0 if any(p in truths for p in preds[:k]) else 0.0


def boot_gap(a, b, iters=5000, seed=0):
    if len(a) < 3 or len(b) < 3:
        return None, None, None
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    da = a[rng.integers(0, len(a), (iters, len(a)))].mean(1)
    db = b[rng.integers(0, len(b), (iters, len(b)))].mean(1)
    d = (da - db) * 100
    return float((a.mean() - b.mean()) * 100), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def run(labels, tag):
    bugs = {str(json.loads(l)["id"]): json.loads(l) for l in open(DATA)}
    leaked_ids = {b for b, v in labels.items() if v}

    rows = []
    for fp in sorted(glob.glob(os.path.join(RES, "**", "*.jsonl"), recursive=True)):
        name = os.path.relpath(fp, RES).replace(".jsonl", "")
        L, C, allh = [], [], []
        for line in open(fp):
            try:
                d = json.loads(line)
            except Exception:
                continue
            bid = str(d.get("id"))
            truths = d.get("paths") or []
            if bid not in bugs or not truths:
                continue
            preds = d.get("reranked_files") or d.get("predicts") or []
            h = hit(preds, truths)
            allh.append(h)
            (L if bid in leaked_ids else C).append(h)
        if not allh:
            continue
        gap, lo, hi = boot_gap(L, C)
        rows.append({"system": name, "n": len(allh),
                     "R1_overall": np.mean(allh) * 100,
                     "R1_leaked": np.mean(L) * 100 if L else None,
                     "R1_clean": np.mean(C) * 100 if C else None,
                     "n_leaked": len(L), "n_clean": len(C),
                     "gap": gap, "ci": [lo, hi]})
    rows.sort(key=lambda r: -r["R1_overall"])

    print("=" * 82)
    print(f"HUMAN-VERIFIED LEAKAGE AUDIT  [{tag}]   leaked bugs = {len(leaked_ids)}/250")
    print("=" * 82)
    print(f"{'system':<44}{'overall':>8}{'leaked':>8}{'clean':>8}{'gap':>8}")
    print("-" * 82)
    for r in rows:
        print(f"{r['system'][:43]:<44}{r['R1_overall']:>7.1f}%{r['R1_leaked']:>7.1f}%"
              f"{r['R1_clean']:>7.1f}%{r['gap']:>+7.1f}")
    ls = [r["R1_leaked"] for r in rows]
    cs = [r["R1_clean"] for r in rows]
    print("-" * 82)
    print(f"{'MEAN ACROSS ALL SYSTEMS':<44}{'':>8}{np.mean(ls):>7.1f}%{np.mean(cs):>7.1f}%"
          f"{np.mean(ls)-np.mean(cs):>+7.1f}")
    return rows


def main():
    labels = load_labels()
    n_y = sum(labels.values())
    n_n = len(labels) - n_y
    print(f"Detector precision: {n_y}/{len(labels)} flags confirmed = {n_y/len(labels)*100:.1f}%")
    print(f"  (false positives: {n_n})\n")

    rows = run(labels, "Y IG counted as Y")
    print()
    rows_strict = run(load_labels(strict_ig=True), "sensitivity: Y IG dropped")

    json.dump({"detector_precision": n_y / len(labels),
               "n_leaked_verified": n_y, "main": rows, "strict": rows_strict},
              open(OUTJ, "w"), indent=2)
    print(f"\nsaved -> {OUTJ}")


if __name__ == "__main__":
    main()
