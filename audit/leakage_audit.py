#!/usr/bin/env python3
"""
DEFINITIVE leakage audit of published LinuxFLBench predictions.

Answers: how much of each system's reported accuracy comes from bugs whose
report already NAMES the answer file?

Fixes over the first pass:
  * uses `reranked_files` (the LinuxFL+ enhanced output) when present,
    falling back to `predicts` (the raw agent baseline)
  * tightened leakage tiers, separating strong from weak stem evidence
  * two-sample bootstrap CIs on leaked-vs-clean gaps
  * file-level AND method-level
  * temporal split (report year) as a contamination probe

Run: python3 audit/leakage_audit.py
"""
import json, os, re, glob
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES  = os.path.join(ROOT, "data/LinuxFLBench/results")
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
OUTJ = os.path.join(ROOT, "audit/results/leakage_audit.json")

# generic stems that would match by coincidence rather than by naming the file
GENERIC = {"core","main","file","time","init","base","test","util","utils","data",
           "list","hash","lock","page","node","port","link","user","mode","type",
           "info","name","addr","size","stat","proc","dev","driver","drivers",
           "sound","video","audio","input","power","net","tree","table","queue",
           "event","timer","clock","cache","debug","error","print","string"}


def load_bugs():
    return {str(json.loads(l)["id"]): json.loads(l) for l in open(DATA)}


def leak_tier(report, truth_path):
    """Evidence that the report names the ground-truth file."""
    r = (report or "").lower()
    p = truth_path.lower()
    if p in r:
        return "FULL"
    base = p.split("/")[-1]
    if base in r:
        return "BASE"
    stem = base.rsplit(".", 1)[0]
    if len(stem) >= 4 and stem not in GENERIC:
        if re.search(r"(?<![a-z0-9_])" + re.escape(stem) + r"(?![a-z0-9_])", r):
            # compound identifiers (foo_bar) or long stems are unlikely coincidences
            return "STEM_STRONG" if ("_" in stem or len(stem) >= 8) else "STEM_WEAK"
    return "NONE"


def method_leak(report, methods):
    r = (report or "").lower()
    for m in (methods or []):
        m = m.lower()
        if len(m) >= 4 and re.search(r"(?<![a-z0-9_])" + re.escape(m) + r"(?![a-z0-9_])", r):
            return "MENTIONED"
    return "NONE"


def hit(preds, truths, k):
    return 1.0 if any(p in truths for p in preds[:k]) else 0.0


def boot_gap(a, b, iters=5000, seed=0):
    """Two-sample bootstrap CI for mean(a) - mean(b), in percentage points."""
    if len(a) < 3 or len(b) < 3:
        return None, None, None
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    da = a[rng.integers(0, len(a), (iters, len(a)))].mean(1)
    db = b[rng.integers(0, len(b), (iters, len(b)))].mean(1)
    d = (da - db) * 100
    return float((a.mean() - b.mean()) * 100), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def main():
    bugs = load_bugs()

    # ---------- leakage profile of the benchmark ----------
    dist, mdist, years = defaultdict(int), defaultdict(int), defaultdict(int)
    for b in bugs.values():
        rep = f"{b.get('title','')}\n{b.get('description','')}"
        dist[leak_tier(rep, b["paths"][0])] += 1
        mdist[method_leak(rep, b.get("methods"))] += 1
        y = re.search(r"(20\d\d)", b.get("Reported", "") or "")
        if y:
            years[int(y.group(1))] += 1
    n = len(bugs)

    print("=" * 80)
    print("A. LEAKAGE PROFILE OF LinuxFLBench (250 bugs)")
    print("=" * 80)
    order = ["FULL", "BASE", "STEM_STRONG", "STEM_WEAK", "NONE"]
    for t in order:
        print(f"   {t:<12} {dist[t]:>4}  ({dist[t]/n*100:5.1f}%)")
    strong = dist["FULL"] + dist["BASE"] + dist["STEM_STRONG"]
    print(f"   -> STRONG leakage (file named): {strong}/{n} ({strong/n*100:.1f}%)")
    print(f"   -> method name appears in report: {mdist['MENTIONED']}/{n} "
          f"({mdist['MENTIONED']/n*100:.1f}%)")

    # ---------- per-system stratified re-evaluation ----------
    rows = []
    for fp in sorted(glob.glob(os.path.join(RES, "**", "*.jsonl"), recursive=True)):
        name = os.path.relpath(fp, RES).replace(".jsonl", "")
        buckets = defaultdict(list)      # tier -> [hit@1]
        allh1, allh10, ntok = [], [], []
        uses_rerank = False
        for line in open(fp):
            try:
                d = json.loads(line)
            except Exception:
                continue
            bid = str(d.get("id"))
            if bid not in bugs:
                continue
            truths = d.get("paths") or []
            if not truths:
                continue
            preds = d.get("reranked_files") or d.get("predicts") or []
            if d.get("reranked_files"):
                uses_rerank = True
            rep = f"{bugs[bid].get('title','')}\n{bugs[bid].get('description','')}"
            tier = leak_tier(rep, truths[0])
            h = hit(preds, truths, 1)
            buckets[tier].append(h)
            allh1.append(h)
            allh10.append(hit(preds, truths, 10))
            t = (d.get("input_tokens") or 0) + (d.get("output_tokens") or 0)
            if t:
                ntok.append(t)
        if not allh1:
            continue
        leaked = buckets["FULL"] + buckets["BASE"] + buckets["STEM_STRONG"]
        clean = buckets["NONE"] + buckets["STEM_WEAK"]
        gap, lo, hi = boot_gap(leaked, clean)
        rows.append({
            "system": name, "field": "reranked_files" if uses_rerank else "predicts",
            "n": len(allh1),
            "R1_overall": np.mean(allh1) * 100,
            "R10_overall": np.mean(allh10) * 100,
            "R1_leaked": (np.mean(leaked) * 100) if leaked else None,
            "R1_clean": (np.mean(clean) * 100) if clean else None,
            "n_leaked": len(leaked), "n_clean": len(clean),
            "gap_pp": gap, "gap_ci": [lo, hi],
            "mean_tokens": float(np.mean(ntok)) if ntok else None,
        })

    rows.sort(key=lambda r: -r["R1_overall"])
    print()
    print("=" * 80)
    print("B. PUBLISHED SYSTEMS — OVERALL vs CLEAN (report does NOT name the file)")
    print("=" * 80)
    print(f"{'system':<46}{'overall':>8}{'clean':>8}{'Δ':>8}  {'95% CI':>16}")
    print("-" * 80)
    for r in rows:
        if r["R1_clean"] is None:
            continue
        ci = f"[{r['gap_ci'][0]:+.1f},{r['gap_ci'][1]:+.1f}]" if r["gap_ci"][0] is not None else ""
        sig = "*" if r["gap_ci"][0] is not None and r["gap_ci"][0] > 0 else " "
        print(f"{r['system']:<46}{r['R1_overall']:>7.1f}%{r['R1_clean']:>7.1f}%"
              f"{r['R1_clean']-r['R1_overall']:>+7.1f} {ci:>16}{sig}")

    # ---------- temporal probe ----------
    print()
    print("=" * 80)
    print("C. TEMPORAL PROFILE (contamination risk)")
    print("=" * 80)
    ys = sorted(years)
    old = sum(v for k, v in years.items() if k <= 2012)
    print(f"   report years: {ys[0]}-{ys[-1]};  <=2012: {old}/{n} ({old/n*100:.1f}%)")
    print("   -> every bug predates all current model cutoffs; a clean temporal")
    print("      control REQUIRES fresh bugs (syzbot), which is deliverable B.")

    json.dump({"leak_distribution": dict(dist), "method_leak": dict(mdist),
               "years": dict(years), "systems": rows}, open(OUTJ, "w"), indent=2)
    print(f"\nsaved -> {OUTJ}")


if __name__ == "__main__":
    main()
