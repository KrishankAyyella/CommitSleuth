#!/usr/bin/env python3
"""
THE DECISIVE TEST: is the historical prior COMPLEMENTARY to lexical retrieval?

History alone is weaker than path-lexical matching. That is not the question.
Our analysis said agents fail where no report->path lexical bridge exists.
So the question is:

    In the band where the lexical signal is absent, does history help?

We therefore stratify by LEXICAL REACHABILITY of the true file and compare:
    lexical only  |  history only  |  fused
inside each band.

Run: python3 history/fuse.py
"""
import os, re, csv, json, math, pickle
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
HRANK = os.path.join(ROOT, "history/prior_ranks.json")
RES = os.path.join(ROOT, "data/LinuxFLBench/results")
LBL = "/tmp/labels_clean.csv"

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
            seen.add(w); out.append(w)
    return out

def ptok(p):
    return [t for t in re.split(r"[/._-]", p.lower()) if t]

# ---- lexical path BM25 ----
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

def lex_scores(report):
    s = np.zeros(N, np.float32)
    for t in tok(report):
        i = T_IDX.get(t)
        if i is not None:
            s[i] += T_W[t]
    return s

ids = [i for i in hist if i in bugs]
print(f"bugs with both signals: {len(ids)}")

# ---- per-bug: lexical rank of truth, history rank of truth, fused rank ----
rows = {}
for b in ids:
    rep = f"{bugs[b].get('title','')} {bugs[b].get('description','')}"
    ls = lex_scores(rep)
    ti = fidx[bugs[b]["paths"][0]]
    lrank = int((ls > ls[ti]).sum()) + int((ls == ls[ti]).sum())
    hrank = hist[b]["rank"]
    # reciprocal-rank fusion of the two rankings (rank-based => scale-free)
    # we only need the truth's fused rank, so compute RRF over full vectors
    lo = np.argsort(-ls, kind="stable")
    lpos = np.empty(N, np.int32); lpos[lo] = np.arange(N)
    rows[b] = {"lex": lrank, "hist": hrank, "lpos_truth": int(lpos[ti])}

def band(l):
    if l <= 10: return "A lex top-10"
    if l <= 1000: return "B lex 11-1000"
    return "C lex >1000"

# ---- agents on same bugs ----
def agent_hits(name):
    out = {}
    for line in open(os.path.join(RES, name + ".jsonl")):
        r = json.loads(line)
        if not r.get("paths"): continue
        bid = str(r["id"])
        p = r.get("reranked_files") or r.get("predicts") or []
        out[bid] = (1 if p[:1] and p[0] == r["paths"][0] else 0,
                    1 if r["paths"][0] in p[:10] else 0)
    return out
sw = agent_hits("baselines/sweagent_4o")

clean = [b for b in ids if b not in leaked]

print()
print("=" * 84)
print("COMPLEMENTARITY BY LEXICAL REACHABILITY BAND (clean bugs only)")
print("=" * 84)
print(f"{'band':<18}{'n':>5}{'lexical R@10':>15}{'history R@10':>15}{'EITHER R@10':>14}{'SWE-Agent R@10':>16}")
print("-" * 84)
for lab in ["A lex top-10", "B lex 11-1000", "C lex >1000"]:
    sel = [b for b in clean if band(rows[b]["lex"]) == lab]
    if not sel: continue
    lex10 = np.mean([rows[b]["lex"] <= 10 for b in sel]) * 100
    his10 = np.mean([rows[b]["hist"] <= 10 for b in sel]) * 100
    either = np.mean([(rows[b]["lex"] <= 10) or (rows[b]["hist"] <= 10) for b in sel]) * 100
    ag = np.mean([sw[b][1] for b in sel if b in sw]) * 100
    print(f"{lab:<18}{len(sel):>5}{lex10:>14.1f}%{his10:>14.1f}%{either:>13.1f}%{ag:>15.1f}%")

print()
print("  KEY ROW is band C: bugs with NO lexical bridge. If history recovers")
print("  anything there, it is supplying signal lexical retrieval cannot.")

print()
print("=" * 84)
print("HOW OFTEN DOES HISTORY RESCUE A BUG LEXICAL RETRIEVAL MISSES?")
print("=" * 84)
lex_miss = [b for b in clean if rows[b]["lex"] > 10]
resc = [b for b in lex_miss if rows[b]["hist"] <= 10]
print(f"  clean bugs where lexical misses top-10 : {len(lex_miss)}")
print(f"  of those, history puts truth in top-10 : {len(resc)} ({len(resc)/max(len(lex_miss),1)*100:.1f}%)")
ag_miss = [b for b in lex_miss if b in sw and sw[b][1] == 0]
resc2 = [b for b in ag_miss if rows[b]["hist"] <= 10]
print(f"  clean bugs SWE-Agent ALSO misses top-10: {len(ag_miss)}")
print(f"  of those, history puts truth in top-10 : {len(resc2)} ({len(resc2)/max(len(ag_miss),1)*100:.1f}%)")
if resc2:
    print("  examples:", ", ".join(f"{b}({bugs[b]['paths'][0].split('/')[-1]})" for b in resc2[:6]))

print()
print("=" * 84)
print("CORRELATION OF THE TWO SIGNALS (low = complementary)")
print("=" * 84)
lr = np.array([min(rows[b]["lex"], 5000) for b in clean], float)
hr = np.array([min(rows[b]["hist"], 5000) for b in clean], float)
print(f"  Spearman-ish (rank corr of truth ranks): {np.corrcoef(np.argsort(np.argsort(lr)), np.argsort(np.argsort(hr)))[0,1]:+.3f}")
