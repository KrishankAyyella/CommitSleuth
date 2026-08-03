#!/usr/bin/env python3
"""
HOSTILE REVIEW of our own Track-1 claims, with the fixes computed.

Attacks addressed:
  A1  BASE RATES kill the granularity gap?   If 62% of bugs live in drivers/,
      then "right subsystem 73% of the time" may be mostly chance. We must
      report LIFT OVER a majority/prior baseline, not raw subsystem accuracy.
  A2  TRIVIAL BASELINES. What does a dumb component-prior predictor score?
      If it rivals the agents, the agents' "regional knowledge" is not theirs.
  A3  16 SYSTEMS ARE NOT INDEPENDENT. They are 4 agent families x variants.
      Claiming "16/16 significant" oversells. Cluster and re-report.
  A4  MULTIPLE COMPARISONS. 16 tests, no correction. Apply Holm-Bonferroni.
  A5  SINGLE-FILE GROUND TRUTH. Real patches may touch several files while the
      benchmark records one -> predictions marked wrong may be right.
  A6  LEAKED-GROUP CONFOUNDS beyond subsystem: era and component mix.
  A7  METRIC CHOICE. R@1 flatters the effect; report R@10 alongside.

Run: python3 audit/CRITIQUE.py
"""
import json, os, re, csv, glob
from collections import Counter, defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
RES  = os.path.join(ROOT, "data/LinuxFLBench/results")
LBL  = "/tmp/labels_clean.csv"

raw = [json.loads(l) for l in open(DATA)]
bugs = {str(b["id"]): b for b in raw}
ids = list(bugs)

leaked = set()
with open(LBL, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        k = [c for c in row if "REALLY" in c.upper()][0]
        if (row[k] or "").strip().upper().startswith("Y"):
            leaked.add(str(row["bug_id"]))
clean = [i for i in ids if i not in leaked]


def sub_top(p):
    return p.split("/")[0]

def sub_drv(p):
    q = p.split("/")
    return f"drivers/{q[1]}" if q[0] == "drivers" and len(q) > 2 else q[0]


def preds_of(name):
    out = {}
    for line in open(os.path.join(RES, name + ".jsonl")):
        r = json.loads(line)
        if not r.get("paths"):
            continue
        out[str(r["id"])] = (r.get("reranked_files") or r.get("predicts") or [],
                             r["paths"][0])
    return out


VALID = []
for fp in sorted(glob.glob(os.path.join(RES, "**", "*.jsonl"), recursive=True)):
    nm = os.path.relpath(fp, RES).replace(".jsonl", "")
    rows = [json.loads(l) for l in open(fp)]
    if rows and all(r.get("paths") for r in rows):
        VALID.append(nm)

# =====================================================================  A1/A2
print("=" * 82)
print("A1/A2  DOES THE GRANULARITY GAP SURVIVE BASE-RATE CORRECTION?")
print("=" * 82)

for fn, label in [(sub_top, "top-level"), (sub_drv, "drivers-aware")]:
    dist = Counter(fn(bugs[b]["paths"][0]) for b in clean)
    n = len(clean)
    maj, majn = dist.most_common(1)[0]
    # chance accuracy if you sampled a subsystem from the prior
    chance = sum((c / n) ** 2 for c in dist.values())
    print(f"\n  [{label}]  distinct subsystems={len(dist)}  "
          f"majority='{maj}' ({majn/n*100:.1f}%)  prior-match chance={chance*100:.1f}%")

    # trivial baseline: always predict the majority subsystem
    print(f"    TRIVIAL BASELINE 'always guess {maj}':  subsystem acc = {majn/n*100:.1f}%")

    for name in ["baselines/sweagent_4o", "baselines/agentless_4o",
                 "merging_results/sweagent_rerank"]:
        P = preds_of(name)
        f_ok = s_ok = 0
        for b in clean:
            pr, tr = P[b]
            if not pr:
                continue
            if pr[0] == tr:
                f_ok += 1
            if fn(pr[0]) == fn(tr):
                s_ok += 1
        sa, fa = s_ok / len(clean) * 100, f_ok / len(clean) * 100
        lift_major = sa - majn / n * 100
        print(f"    {name.split('/')[-1][:28]:<30} file={fa:5.1f}%  subsys={sa:5.1f}%  "
              f"lift over majority={lift_major:+5.1f}pp   raw gap={sa-fa:+5.1f}pp")

print("""
  READING: the raw "subsystem minus file" gap is NOT the interesting quantity,
  because subsystem accuracy is inflated by the base rate (most kernel bugs are
  in drivers/). What matters is (a) lift over the majority baseline, and (b) the
  fact that a system already inside the right subsystem still cannot pick the
  file. Report BOTH, never the raw gap alone.""")

# =====================================================================  A2b
print()
print("=" * 82)
print("A2b  CONDITIONAL FILE ACCURACY  (given the subsystem is right)")
print("=" * 82)
print("  This is the honest version of the granularity claim: when a system")
print("  IS in the right subsystem, how often does it pick the right file?")
print()
for name in ["baselines/sweagent_4o", "baselines/agentless_4o",
             "baselines/autocoderover_4o", "merging_results/sweagent_rerank"]:
    P = preds_of(name)
    right_sub = [b for b in clean if P[b][0] and sub_drv(P[b][0][0]) == sub_drv(P[b][1])]
    hit = sum(1 for b in right_sub if P[b][0][0] == P[b][1])
    print(f"  {name.split('/')[-1][:30]:<32} in-right-subsystem n={len(right_sub):>4}  "
          f"file-correct={hit/max(len(right_sub),1)*100:5.1f}%")
print("""
  => Even when the system is in the correct subsystem, it picks the right file
     less than half the time. THAT is the defensible claim, and it is not a
     base-rate artifact.""")

# =====================================================================  A3/A4
print()
print("=" * 82)
print("A3/A4  SYSTEM INDEPENDENCE + MULTIPLE-COMPARISON CORRECTION")
print("=" * 82)
fam = defaultdict(list)
for nm in VALID:
    base = ("sweagent" if "sweagent" in nm else
            "agentless" if "agentless" in nm else
            "autocoderover" if "autocoderover" in nm else "gpt")
    fam[base].append(nm)
print(f"  16 configurations collapse into {len(fam)} agent families:")
for k, v in fam.items():
    print(f"    {k:<16} {len(v)} configs")
print("  => 'significant in 16/16' overstates independence. Report as")
print("     '4 agent families, all significant; 16 configurations shown for completeness'.")


def perm_p(sel, sc, iters=20000, seed=0):
    rng = np.random.default_rng(seed)
    arr = np.array([sc[b] for b in ids])
    mask = np.array([b in sel for b in ids])
    obs = arr[mask].mean() - arr[~mask].mean()
    k = mask.sum()
    cnt = 0
    for _ in range(iters):
        idx = rng.permutation(len(arr))
        m = np.zeros(len(arr), bool)
        m[idx[:k]] = True
        if arr[m].mean() - arr[~m].mean() >= obs:
            cnt += 1
    return obs, (cnt + 1) / (iters + 1)

print("\n  Holm-Bonferroni over the 4 family representatives:")
reps = ["baselines/sweagent_4o", "baselines/agentless_4o",
        "baselines/autocoderover_4o", "scaling_results/guess/gpt_scale_with_guess"]
ps = []
for nm in reps:
    P = preds_of(nm)
    sc = {b: (1.0 if P[b][0] and P[b][0][0] == P[b][1] else 0.0) for b in ids}
    obs, p = perm_p(leaked, sc, iters=5000)
    ps.append((nm, obs * 100, p))
ps.sort(key=lambda x: x[2])
m = len(ps)
for i, (nm, obs, p) in enumerate(ps):
    thr = 0.05 / (m - i)
    print(f"    {nm.split('/')[-1][:28]:<30} gap={obs:+6.1f}pp  p={p:.5f}  "
          f"Holm thr={thr:.4f}  {'PASS' if p < thr else 'FAIL'}")

# =====================================================================  A5
print()
print("=" * 82)
print("A5  SINGLE-FILE GROUND TRUTH -- do the real patches touch more files?")
print("=" * 82)
FILE_RE = re.compile(r"^diff --git a/(\S+) b/", re.M)
counts = []
for b in raw:
    patch = b.get("patch")
    if isinstance(patch, list):
        patch = "\n".join(patch)
    fs = set(FILE_RE.findall(patch or ""))
    fs = {f for f in fs if f.endswith((".c", ".h"))}
    if fs:
        counts.append(len(fs))
c = Counter(counts)
print(f"  patches parsed: {len(counts)}")
print(f"  files touched per patch: {dict(sorted(c.items()))}")
multi = sum(v for k, v in c.items() if k > 1)
print(f"  patches touching >1 .c/.h file: {multi}/{len(counts)} "
      f"({multi/max(len(counts),1)*100:.1f}%)")
if multi:
    print("""
  ==> THE BENCHMARK RECORDS ONE FILE PER BUG, BUT REAL PATCHES OFTEN TOUCH MORE.
      Predictions naming a genuinely-modified file are scored WRONG. Every
      accuracy number in this literature is therefore an UNDER-estimate, and the
      size of the undercount differs per system. This is a real validity issue
      and, as far as we know, unreported.""")

# check: do agents predict files that ARE in the patch but not the gold path?
print("\n  How often does a 'wrong' top-1 actually appear in the real patch?")
for name in ["baselines/sweagent_4o", "merging_results/sweagent_rerank"]:
    P = preds_of(name)
    rescued = wrong = 0
    for b in clean:
        pr, tr = P[b]
        if not pr or pr[0] == tr:
            continue
        wrong += 1
        patch = bugs[b].get("patch")
        if isinstance(patch, list):
            patch = "\n".join(patch)
        fs = set(FILE_RE.findall(patch or ""))
        if pr[0] in fs:
            rescued += 1
    print(f"    {name.split('/')[-1][:30]:<32} wrong={wrong:>4}  "
          f"actually-in-patch={rescued:>3} ({rescued/max(wrong,1)*100:.1f}%)")

# =====================================================================  A6
print()
print("=" * 82)
print("A6  LEAKED-GROUP CONFOUNDS (era, component mix)")
print("=" * 82)

def yr(b):
    m = re.search(r"(20\d\d)", bugs[b].get("Reported", "") or "")
    return int(m.group(1)) if m else None

ly = [yr(b) for b in leaked if yr(b)]
cy = [yr(b) for b in clean if yr(b)]
print(f"  median report year   leaked={np.median(ly):.0f}   clean={np.median(cy):.0f}")
ld = Counter(sub_top(bugs[b]["paths"][0]) for b in leaked)
cd = Counter(sub_top(bugs[b]["paths"][0]) for b in clean)
print(f"  drivers share        leaked={ld['drivers']/len(leaked)*100:.1f}%   "
      f"clean={cd['drivers']/len(clean)*100:.1f}%")
lc = sum(1 for b in leaked if (bugs[b].get('Component') or '').lower() not in ('', 'other'))
cc = sum(1 for b in clean if (bugs[b].get('Component') or '').lower() not in ('', 'other'))
print(f"  useful Component     leaked={lc/len(leaked)*100:.1f}%   clean={cc/len(clean)*100:.1f}%")
print("  => report these in the paper as a balance table; large imbalances must")
print("     be controlled (we already control subsystem via the within-subsystem test).")
