#!/usr/bin/env python3
"""
TWO QUESTIONS THAT REQUIRE PER-BUG OUTPUTS OF MULTIPLE SYSTEMS.

Q1  MECHANISM / OUTPUT PREDICTABILITY.
    Everyone measures whether an agent is RIGHT. Nobody measures whether its
    CHOICE is predictable. If a code-blind lexical model predicts the exact
    file a GPT-4o agent will name -- including when both are WRONG -- then the
    agent is effectively performing lexical retrieval with extra steps.
    Accuracy parity is weak evidence; OUTPUT AGREEMENT is mechanism evidence.

Q2  IRREDUCIBLE CEILING.
    For each bug, what is the best rank ANY report-vs-path lexical method could
    give the true file? If the ground truth has no lexical connection to the
    report, the bug is unsolvable from the report alone. Estimating how many
    such bugs exist bounds the achievable accuracy of the whole benchmark.

Run: python3 audit/mechanism.py
"""
import json, os, re, csv, math, pickle
from collections import defaultdict, Counter
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
RES  = os.path.join(ROOT, "data/LinuxFLBench/results")
CACHE = os.path.join(ROOT, "audit/.cache/candidates.pkl")
LBL = "/tmp/labels_clean.csv"

raw = [json.loads(l) for l in open(DATA)]
bugs = {str(b["id"]): b for b in raw}
files = pickle.load(open(CACHE, "rb"))
fidx = {f: i for i, f in enumerate(files)}
N = len(files)

leaked = set()
with open(LBL, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        k = [c for c in row if "REALLY" in c.upper()][0]
        if (row[k] or "").strip().upper().startswith("Y"):
            leaked.add(str(row["bug_id"]))

STOP = set("""the a an is was are were be been of to in on for with and or not it this that i my we
you he she they at as by from can could would should but if then so have has had do does did there
when what which who how all any some no only own same than too very just also""".split())

def tok(t):
    seen, out = set(), []
    for w in re.split(r"[^a-zA-Z0-9]+", (t or "").lower()):
        if w and w not in STOP and len(w) > 2 and w not in seen:
            seen.add(w); out.append(w)
    return out

def ptok(p):
    return [t for t in re.split(r"[/._-]", p.lower()) if t]

# ---- code-blind lexical scorer over file PATHS ----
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

def lex(report):
    s = np.zeros(N, np.float32)
    for t in tok(report):
        i = T_IDX.get(t)
        if i is not None:
            s[i] += T_W[t]
    return s

def preds_of(name):
    out = {}
    for line in open(os.path.join(RES, name + ".jsonl")):
        r = json.loads(line)
        if not r.get("paths"):
            continue
        out[str(r["id"])] = (r.get("reranked_files") or r.get("predicts") or [], r["paths"][0])
    return out

SYS = ["baselines/sweagent_4o", "baselines/agentless_4o",
       "baselines/autocoderover_4o", "merging_results/sweagent_rerank"]
P = {s: preds_of(s) for s in SYS}
evaluable = [b for b in bugs if bugs[b]["paths"][0] in fidx]

print("=" * 80)
print("Q1  IS THE AGENT'S CHOICE PREDICTABLE BY A CODE-BLIND LEXICAL MODEL?")
print("=" * 80)
print("  For each bug we rank all 55k files by report-vs-path lexical score,")
print("  then ask: where does the AGENT'S CHOSEN file sit in that ranking?")
print("  If agents were reasoning over code, their picks should be unrelated")
print("  to a path-only lexical ranking.\n")
print(f"  {'system':<28}{'top1 match':>12}{'agent pick in':>16}{'median rank':>13}")
print(f"  {'':<28}{'with lexical':>12}{'lexical top-10':>16}{'of agent pick':>13}")
print("  " + "-" * 70)

for s in SYS:
    same = intop10 = n = 0
    rks = []
    for b in evaluable:
        pr, tr = P[s][b]
        if not pr:
            continue
        pick = pr[0]
        if pick not in fidx:
            continue
        sc = lex(f"{bugs[b].get('title','')} {bugs[b].get('description','')}")
        order_rank = int((sc > sc[fidx[pick]]).sum()) + 1
        lex_top = int(np.argmax(sc))
        n += 1
        same += (files[lex_top] == pick)
        intop10 += (order_rank <= 10)
        rks.append(order_rank)
    print(f"  {s.split('/')[-1][:27]:<28}{same/n*100:>11.1f}%{intop10/n*100:>15.1f}%"
          f"{np.median(rks):>13.0f}")

print("""
  READING: 'agent pick in lexical top-10' is the mechanism number. A high value
  means the agent is choosing among the same handful of files a path-only
  lexical model would surface -- i.e. it is doing retrieval, not code reasoning.""")

# agreement on WRONG answers is the sharpest evidence
print()
print("  Restricted to bugs where the agent is WRONG (no leakage):")
for s in SYS:
    n = intop10 = 0
    for b in evaluable:
        if b in leaked:
            continue
        pr, tr = P[s][b]
        if not pr or pr[0] == tr or pr[0] not in fidx:
            continue
        sc = lex(f"{bugs[b].get('title','')} {bugs[b].get('description','')}")
        r = int((sc > sc[fidx[pr[0]]]).sum()) + 1
        n += 1
        intop10 += (r <= 10)
    print(f"    {s.split('/')[-1][:27]:<29} wrong picks in lexical top-10: "
          f"{intop10/max(n,1)*100:5.1f}%  (n={n})")
print("""    => if the agent's MISTAKES are also lexically top-ranked, the errors
       are retrieval errors, not reasoning errors.""")

# ---------------------------------------------------------------- Q2
print()
print("=" * 80)
print("Q2  IRREDUCIBLE CEILING: is the true file reachable from the report?")
print("=" * 80)
ranks_true = {}
for b in evaluable:
    sc = lex(f"{bugs[b].get('title','')} {bugs[b].get('description','')}")
    ti = fidx[bugs[b]["paths"][0]]
    ranks_true[b] = int((sc > sc[ti]).sum()) + 1

clean_ev = [b for b in evaluable if b not in leaked]
arr = np.array([ranks_true[b] for b in clean_ev])
zero_signal = int((arr > 10000).sum())
print(f"  clean evaluable bugs: {len(clean_ev)}")
for k in (1, 10, 100, 1000, 10000):
    print(f"    true file within lexical top-{k:<6}: {(arr<=k).mean()*100:5.1f}%")
print(f"    effectively NO lexical signal (rank > 10000): {zero_signal} "
      f"({zero_signal/len(clean_ev)*100:.1f}%)")

print("""
  READING: this is a LOWER bound on solvability, not a true ceiling -- a system
  with real code understanding could still find files the lexical view misses.
  But it tells us what fraction of bugs offer the retrieval-style signal that
  current systems appear to rely on (see Q1).""")

# cross-tab: does lexical reachability predict agent success?
print()
print("  Does lexical reachability of the TRUE file predict agent success?")
s = "baselines/sweagent_4o"
for lo, hi, lab in [(1, 10, "true file in lex top-10"),
                    (11, 1000, "rank 11-1000"),
                    (1001, 10**9, "rank > 1000")]:
    sel = [b for b in clean_ev if lo <= ranks_true[b] <= hi]
    if not sel:
        continue
    acc = np.mean([1.0 if P[s][b][0][:1] == [P[s][b][1]] else 0.0 for b in sel]) * 100
    print(f"    {lab:<26} n={len(sel):>4}  SWE-Agent R@1={acc:5.1f}%")
