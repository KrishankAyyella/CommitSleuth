#!/usr/bin/env python3
"""
RECONCILE THE TWO LEXICAL-BAND POPULATIONS.

audit/mechanism.py (Table 3, reachability) and history/fuse.py (Table 5,
complementarity) both partition the clean bugs by the lexical rank of the true
file, and they disagree: 21/56/40 versus 18/56/43.

Both scripts build the SAME BM25 index over the SAME 55,054 file paths. The
disagreement therefore has to come from how they turn scores into a rank, or
from which bugs they include. This script computes every variant side by side on
one population so the cause is unambiguous, and reports which convention the
paper should use.

Two candidate causes, both visible in the source:

  1. TIE-BREAKING.
       mechanism.py :  rank = (# strictly better) + 1          [optimistic]
       fuse.py      :  rank = (# strictly better) + (# tied)   [pessimistic]
     BM25 over short path strings produces large tie groups, so these differ.

  2. STOPWORD LIST.
     fuse.py additionally removes "me", "your", "here". The tokenizer already
     drops words of length <= 2, so "me" is inert; "your" and "here" are not.

Run: python3 audit/band_reconcile.py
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

# --- the two stopword lists, verbatim from each script -----------------------
STOP_MECH = set("""the a an is was are were be been of to in on for with and or not it this that i my we
you he she they at as by from can could would should but if then so have has had do does did there
when what which who how all any some no only own same than too very just also""".split())

STOP_FUSE = set("""the a an is was are were be been of to in on for with and or not it this that i my me
we you your he she they at as by from can could would should but if then so have has had do does
did there here when what which who how all any some no only own same than too very just also""".split())


def make_tok(stop):
    def tok(t):
        seen, out = set(), []
        for w in re.split(r"[^a-zA-Z0-9]+", (t or "").lower()):
            if w and w not in stop and len(w) > 2 and w not in seen:
                seen.add(w)
                out.append(w)
        return out
    return tok


def ptok(p):
    return [t for t in re.split(r"[/._-]", p.lower()) if t]


# --- BM25 over file paths (identical in both scripts) ------------------------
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


def lex_scores(report, tok):
    s = np.zeros(N, np.float32)
    for t in tok(report):
        i = T_IDX.get(t)
        if i is not None:
            s[i] += T_W[t]
    return s


def report_of(b):
    return f"{bugs[b].get('title','')} {bugs[b].get('description','')}"


# --- populations -------------------------------------------------------------
evaluable = [b for b in bugs if bugs[b]["paths"][0] in fidx]
pop_mech = [b for b in evaluable if b not in leaked]          # mechanism.py
ids_hist = [i for i in hist if i in bugs]
pop_fuse = [b for b in ids_hist if b not in leaked]           # fuse.py

print("=" * 78)
print("POPULATIONS")
print("=" * 78)
print(f"  mechanism.py clean evaluable      : {len(pop_mech)}")
print(f"  fuse.py      clean w/ history rank: {len(pop_fuse)}")
same = set(pop_mech) == set(pop_fuse)
print(f"  identical sets                    : {same}")
if not same:
    only_m = set(pop_mech) - set(pop_fuse)
    only_f = set(pop_fuse) - set(pop_mech)
    print(f"    only in mechanism: {len(only_m)} {sorted(only_m)[:10]}")
    print(f"    only in fuse     : {len(only_f)} {sorted(only_f)[:10]}")

pop = sorted(set(pop_mech) & set(pop_fuse))
print(f"  intersection used below           : {len(pop)}")

# --- compute all four rank variants on the shared population -----------------
tok_m, tok_f = make_tok(STOP_MECH), make_tok(STOP_FUSE)
variants = {}
for stop_name, tok in (("mechSTOP", tok_m), ("fuseSTOP", tok_f)):
    opt, pess, tiegrp = {}, {}, {}
    for b in pop:
        sc = lex_scores(report_of(b), tok)
        ti = fidx[bugs[b]["paths"][0]]
        better = int((sc > sc[ti]).sum())
        tied = int((sc == sc[ti]).sum())          # includes the truth itself
        opt[b] = better + 1
        pess[b] = better + tied
        tiegrp[b] = tied
    variants[(stop_name, "optimistic")] = opt
    variants[(stop_name, "pessimistic")] = pess
    variants[(stop_name, "_tiegroup")] = tiegrp


def band(r):
    if r <= 10:
        return 0
    if r <= 1000:
        return 1
    return 2


print()
print("=" * 78)
print("BAND POPULATIONS UNDER EACH CONVENTION   (top-10 / 11-1000 / >1000)")
print("=" * 78)
print(f"  {'stopwords':<12}{'tie-break':<14}{'A':>5}{'B':>5}{'C':>5}   shares")
print("  " + "-" * 62)
for (sn, tb), d in sorted(variants.items()):
    if tb.startswith("_"):
        continue
    c = [0, 0, 0]
    for b in pop:
        c[band(d[b])] += 1
    sh = "/".join(f"{x/len(pop)*100:.1f}" for x in c)
    print(f"  {sn:<12}{tb:<14}{c[0]:>5}{c[1]:>5}{c[2]:>5}   {sh}")

print()
print("  Paper Table 3 (reachability)   : 21 / 56 / 40   (17.9 / 47.9 / 34.2)")
print("  Paper Table 5 (complementarity): 18 / 56 / 43")

# --- how large are the tie groups? -------------------------------------------
print()
print("=" * 78)
print("WHY THE CONVENTIONS DIFFER: TIE-GROUP SIZE AT THE TRUE FILE")
print("=" * 78)
for sn in ("mechSTOP", "fuseSTOP"):
    tg = np.array([variants[(sn, "_tiegroup")][b] for b in pop])
    print(f"  {sn}: median tie group = {np.median(tg):.0f}, "
          f"mean = {tg.mean():.1f}, max = {tg.max()}, "
          f"share with ties>1 = {(tg > 1).mean()*100:.1f}%")

print()
print("  A tie group of size k means k files share the true file's exact BM25")
print("  score. Optimistic ranking credits the best position in that group,")
print("  pessimistic ranking the worst. Neither is wrong a priori, but the two")
print("  must not be mixed across tables describing the same partition.")

# --- which bugs move, and by how much ----------------------------------------
print()
print("=" * 78)
print("BUGS THAT CHANGE BAND BETWEEN THE TWO CONVENTIONS (fuseSTOP fixed)")
print("=" * 78)
o = variants[("fuseSTOP", "optimistic")]
p = variants[("fuseSTOP", "pessimistic")]
moved = [b for b in pop if band(o[b]) != band(p[b])]
print(f"  {len(moved)} of {len(pop)} bugs change band")
print(f"  {'bug':>9}{'opt':>8}{'pess':>8}  {'band shift':<14} file")
for b in sorted(moved, key=lambda x: o[x]):
    print(f"  {b:>9}{o[b]:>8}{p[b]:>8}  "
          f"{'ABC'[band(o[b])]} -> {'ABC'[band(p[b])]:<9} "
          f"{bugs[b]['paths'][0]}")

# --- does the choice change any reported conclusion? -------------------------
print()
print("=" * 78)
print("DOES THE CONVENTION CHANGE THE PAPER'S CONCLUSIONS?")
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
for label, d in (("optimistic (Table 3 convention)", o),
                 ("pessimistic (Table 5 convention)", p)):
    print(f"\n  {label}")
    print(f"    {'band':<16}{'n':>5}{'SWE R@1':>10}{'hist R@10':>11}")
    prev = None
    mono = True
    for k, lab in enumerate(("lex top-10", "lex 11-1000", "lex >1000")):
        sel = [b for b in pop if band(d[b]) == k]
        if not sel:
            continue
        r1 = np.mean([sw[b][0] for b in sel if b in sw]) * 100
        h10 = np.mean([hist[b]["rank"] <= 10 for b in sel]) * 100
        print(f"    {lab:<16}{len(sel):>5}{r1:>9.1f}%{h10:>10.1f}%")
        if prev is not None and r1 > prev:
            mono = False
        prev = r1
    print(f"    accuracy still falls monotonically across bands: {mono}")

print()
print("  If both conventions give a monotone decline and a history signal that")
print("  survives in band C, the paper's claims hold either way and the fix is")
print("  purely one of internal consistency.")
