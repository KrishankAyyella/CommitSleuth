#!/usr/bin/env python3
"""
FULL RECOMPUTATION OF EVERY LEXICAL-RANK NUMBER UNDER ALL THREE TIE CONVENTIONS.

audit/band_reconcile.py established that the Table 3 / Table 5 disagreement is
caused entirely by tie-breaking, and that BM25 over 55,054 short path strings
produces very large tie groups (median 37, mean 8,261, 82% of bugs affected).

Any statistic built on "the lexical rank of file X" is therefore convention-
dependent, and the paper must (a) pick one, (b) say which, and (c) show the
conclusions do not depend on the choice. This script produces the evidence for
all three.

Conventions, where `better` = #files strictly outscoring X and `tied` = size of
X's tie group including X:

    optimistic   rank = better + 1              best position in the tie group
    average      rank = better + (tied+1)/2     the standard IR convention
    pessimistic  rank = better + tied           worst position in the tie group

Everything reported here is recomputed from the dataset; nothing is copied from
a previous run.

Run: python3 audit/rank_convention.py
"""
import os, re, csv, json, math, pickle
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
HRANK = os.path.join(ROOT, "history/prior_ranks.json")
RES = os.path.join(ROOT, "data/LinuxFLBench/results")
LBL = os.path.join(ROOT, "labels/labels_verified.csv")

bugs = {str(json.loads(l)["id"]): json.loads(l) for l in open(DATA)}
files = pickle.load(open(CAND, "rb"))
fidx = {f: i for i, f in enumerate(files)}
N = len(files)
hist = json.load(open(HRANK))

leaked = set()
with open(LBL, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        k = [c for c in row if "REALLY" in c.upper()][0]
        if (row[k] or "").strip().upper().startswith("Y"):
            leaked.add(str(row["bug_id"]))

STOP = set("""the a an is was are were be been of to in on for with and or not it this that i my me
we you your he she they at as by from can could would should but if then so have has had do does
did there here when what which who how all any some no only own same than too very just also""".split())


def tok(t):
    seen, out = set(), []
    for w in re.split(r"[^a-zA-Z0-9]+", (t or "").lower()):
        if w and w not in STOP and len(w) > 2 and w not in seen:
            seen.add(w)
            out.append(w)
    return out


def ptok(p):
    return [t for t in re.split(r"[/._-]", p.lower()) if t]


docs = [ptok(f) for f in files]
dl = np.array([max(len(d), 1) for d in docs], float)
avg = dl.mean()
post = defaultdict(list)
for i, d in enumerate(docs):
    for t in set(d):
        post[t].append(i)
K1, B = 1.5, 0.75
T_IDX, T_W = {}, {}
for t, pl in post.items():
    idx = np.array(pl, np.int32)
    idf = math.log((N - len(pl) + 0.5) / (len(pl) + 0.5) + 1.0)
    T_IDX[t] = idx
    T_W[t] = (idf * (K1 + 1.0) / (1.0 + K1 * (1 - B + B * dl[idx] / avg))).astype(np.float32)


def lex_scores(b):
    s = np.zeros(N, np.float32)
    for t in tok(f"{bugs[b].get('title','')} {bugs[b].get('description','')}"):
        i = T_IDX.get(t)
        if i is not None:
            s[i] += T_W[t]
    return s


def ranks_of(sc, i):
    """(optimistic, average, pessimistic) rank of index i under scores sc."""
    better = int((sc > sc[i]).sum())
    tied = int((sc == sc[i]).sum())
    return better + 1, better + (tied + 1) / 2.0, better + tied


SYS = ["baselines/sweagent_4o", "baselines/agentless_4o",
       "baselines/autocoderover_4o", "merging_results/sweagent_rerank"]


def preds_of(name):
    out = {}
    for line in open(os.path.join(RES, name + ".jsonl")):
        r = json.loads(line)
        if not r.get("paths"):
            continue
        out[str(r["id"])] = (r.get("reranked_files") or r.get("predicts") or [], r["paths"][0])
    return out


P = {s: preds_of(s) for s in SYS}
evaluable = [b for b in bugs if bugs[b]["paths"][0] in fidx]
clean = sorted(b for b in evaluable if b not in leaked)

# one pass: cache scores per bug, extract every rank we need
truth_r = {}
pick_r = {s: {} for s in SYS}
zero_frac = []
for b in clean:
    sc = lex_scores(b)
    truth_r[b] = ranks_of(sc, fidx[bugs[b]["paths"][0]])
    zero_frac.append(float((sc == 0).mean()))
    for s in SYS:
        pr, _ = P[s][b]
        if pr and pr[0] in fidx:
            pick_r[s][b] = ranks_of(sc, fidx[pr[0]])

CONV = [("optimistic", 0), ("average", 1), ("pessimistic", 2)]

print("=" * 78)
print("HOW COARSE IS THE LEXICAL RANKING?   (n=%d clean bugs)" % len(clean))
print("=" * 78)
zf = np.array(zero_frac)
print(f"  mean share of the 55,054 files scoring exactly zero : {zf.mean()*100:.1f}%")
print(f"  median                                              : {np.median(zf)*100:.1f}%")
print("  A file scoring zero shares no token with the report. Ranking within")
print("  that mass is arbitrary, which is why the convention matters.")

print()
print("=" * 78)
print("TABLE 3 — REACHABILITY BANDS AND AGENT ACCURACY")
print("=" * 78)


def agent_hits(name):
    out = {}
    for line in open(os.path.join(RES, name + ".jsonl")):
        r = json.loads(line)
        if not r.get("paths"):
            continue
        pr = r.get("reranked_files") or r.get("predicts") or []
        out[str(r["id"])] = (1 if pr[:1] == [r["paths"][0]] else 0,
                             1 if r["paths"][0] in pr[:10] else 0)
    return out


sw = agent_hits("baselines/sweagent_4o")

for cname, ci in CONV:
    print(f"\n  {cname}")
    print(f"    {'band':<16}{'n':>5}{'share':>9}{'SWE R@1':>10}{'hist R@10':>11}")
    accs = []
    for lo, hi, lab in [(0, 10, "lex top-10"), (10, 1000, "lex 11-1000"),
                        (1000, 10**9, "lex >1000")]:
        sel = [b for b in clean if lo < truth_r[b][ci] <= hi]
        if not sel:
            continue
        r1 = np.mean([sw[b][0] for b in sel if b in sw]) * 100
        h10 = np.mean([hist[b]["rank"] <= 10 for b in sel if b in hist]) * 100
        accs.append(r1)
        print(f"    {lab:<16}{len(sel):>5}{len(sel)/len(clean)*100:>8.1f}%"
              f"{r1:>9.1f}%{h10:>10.1f}%")
    mono = all(accs[i] >= accs[i + 1] for i in range(len(accs) - 1))
    ratio = accs[0] / accs[-1] if accs[-1] else float("inf")
    print(f"    monotone decline: {mono}    first/last ratio: {ratio:.1f}x")

print()
print("=" * 78)
print("TABLE 4 — DISSOCIATION: WHERE THE AGENT'S OWN PICK SITS")
print("=" * 78)
for cname, ci in CONV:
    print(f"\n  {cname}")
    print(f"    {'system':<26}{'pick in top-10':>16}{'median rank':>13}")
    for s in SYS[:3]:
        rs = [pick_r[s][b][ci] for b in clean if b in pick_r[s]]
        if not rs:
            continue
        top10 = np.mean([r <= 10 for r in rs]) * 100
        print(f"    {s.split('/')[-1][:25]:<26}{top10:>15.1f}%{np.median(rs):>13.0f}")

print()
print("=" * 78)
print("IS THE DISSOCIATION CONVENTION-DEPENDENT?")
print("=" * 78)
print("  The claim is: success tracks the truth's lexical rank, yet the agent's")
print("  own pick sits far down that ranking. It survives iff, under every")
print("  convention, band accuracy declines monotonically AND the median pick")
print("  rank stays well outside the top 10.")
ok = True
for cname, ci in CONV:
    accs = []
    for lo, hi in [(0, 10), (10, 1000), (1000, 10**9)]:
        sel = [b for b in clean if lo < truth_r[b][ci] <= hi]
        if sel:
            accs.append(np.mean([sw[b][0] for b in sel if b in sw]) * 100)
    mono = all(accs[i] >= accs[i + 1] for i in range(len(accs) - 1))
    med = np.median([pick_r[SYS[0]][b][ci] for b in clean if b in pick_r[SYS[0]]])
    holds = mono and med > 10
    ok &= holds
    print(f"    {cname:<14} monotone={mono!s:<6} median pick rank={med:>7.0f}  holds={holds}")
print(f"\n  CENTRAL FINDING SURVIVES ALL THREE CONVENTIONS: {ok}")

# ------------------------------------------------------------------ ceiling
print()
print("=" * 78)
print("REACHABILITY CDF (pessimistic — the convention we adopt)")
print("=" * 78)
arr = np.array([truth_r[b][2] for b in clean], float)
for k in (1, 10, 100, 1000, 10000):
    print(f"    true file within lexical top-{k:<6}: {(arr <= k).mean()*100:5.1f}%")
print(f"    no usable lexical signal (rank > 10000): "
      f"{(arr > 10000).sum()} ({(arr > 10000).mean()*100:.1f}%)")

out = {
    "n_clean": len(clean),
    "zero_score_share_mean": float(zf.mean()),
    "conventions": {},
}
for cname, ci in CONV:
    bands = []
    for lo, hi, lab in [(0, 10, "top10"), (10, 1000, "mid"), (1000, 10**9, "far")]:
        sel = [b for b in clean if lo < truth_r[b][ci] <= hi]
        bands.append({
            "band": lab, "n": len(sel),
            "share": round(len(sel) / len(clean) * 100, 1),
            "swe_r1": round(np.mean([sw[b][0] for b in sel if b in sw]) * 100, 1),
            "hist_r10": round(np.mean([hist[b]["rank"] <= 10 for b in sel if b in hist]) * 100, 1),
        })
    diss = {}
    for s in SYS[:3]:
        rs = [pick_r[s][b][ci] for b in clean if b in pick_r[s]]
        diss[s.split("/")[-1]] = {
            "in_top10": round(np.mean([r <= 10 for r in rs]) * 100, 1),
            "median_rank": float(np.median(rs)),
        }
    out["conventions"][cname] = {"bands": bands, "dissociation": diss}

dest = os.path.join(ROOT, "audit/results/rank_convention.json")
os.makedirs(os.path.dirname(dest), exist_ok=True)
json.dump(out, open(dest, "w"), indent=2)
print(f"\n  wrote {dest}")
