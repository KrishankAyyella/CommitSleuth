#!/usr/bin/env python3
"""
CODE-BLIND BASELINE for kernel fault localization.

Analogue of the "hypothesis-only" baseline from Annotation Artifacts in NLI:
build a predictor that is structurally incapable of the task, and measure how
much of state-of-the-art accuracy it nonetheless recovers. Whatever it recovers
is attributable to dataset artifacts rather than to understanding code.

This model NEVER reads kernel source. It sees only:
   S1  the bug report text vs the FILE PATH STRING (lexical overlap)
   S2  P(directory | Component) learned from OTHER bugs   (5-fold CV)
   S3  global prior over which files are ever fixed       (5-fold CV)

Ranks over the full kernel tree, exactly like the agents.
Compared against the agents on the identical bug subset.

Run: python3 audit/codeblind.py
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
print(f"candidate files: {N}")

usable = [str(b["id"]) for b in raw if b["paths"][0] in fidx]
print(f"bugs evaluable in this tree: {len(usable)}/{len(raw)}")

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

def directory(p):
    return "/".join(p.split("/")[:-1])

# ---- S1: BM25 over FILE PATH STRINGS only (no source code) ----
print("building path index (no source code read)...")
docs = [ptok(f) for f in files]
dl = np.array([max(len(d), 1) for d in docs], float)
avg = dl.mean()
post = defaultdict(list)
for i, d in enumerate(docs):
    for t in set(d):
        post[t].append(i)
K1, B = 1.5, 0.75
term_idx, term_w = {}, {}
for t, pl in post.items():
    idx = np.array(pl, dtype=np.int32)
    idf = math.log((N - len(pl) + 0.5) / (len(pl) + 0.5) + 1.0)
    term_idx[t] = idx
    term_w[t] = (idf * (K1 + 1.0) / (1.0 + K1 * (1 - B + B * dl[idx] / avg))).astype(np.float32)

def s1(report):
    s = np.zeros(N, np.float32)
    for t in tok(report):
        i = term_idx.get(t)
        if i is not None:
            s[i] += term_w[t]
    return s

# ---- 5-fold CV so priors never see the test bug ----
rng = np.random.default_rng(0)
order = list(usable)
rng.shuffle(order)
folds = [order[i::5] for i in range(5)]

dir_of_file = np.array([fidx[f] for f in files])  # placeholder
file_dirs = [directory(f) for f in files]
dirs_unique = sorted(set(file_dirs))
dir_id = {d: i for i, d in enumerate(dirs_unique)}
file_dir_id = np.array([dir_id[d] for d in file_dirs], dtype=np.int32)

results = {}
ranks = {}

for k in range(5):
    test = set(folds[k])
    train = [b for b in usable if b not in test]

    # S2: P(directory | Component)
    comp_dir = defaultdict(Counter)
    for b in train:
        c = (bugs[b].get("Component") or "").strip().lower()
        comp_dir[c][directory(bugs[b]["paths"][0])] += 1
    # S3: global file prior
    gfile = Counter(bugs[b]["paths"][0] for b in train)
    gprior = np.zeros(N, np.float32)
    for f, c in gfile.items():
        if f in fidx:
            gprior[fidx[f]] = c
    if gprior.max() > 0:
        gprior /= gprior.max()

    for b in test:
        rep = f"{bugs[b].get('title','')} {bugs[b].get('description','')}"
        sc = s1(rep)
        sc = sc / (sc.max() or 1.0)

        c = (bugs[b].get("Component") or "").strip().lower()
        if comp_dir.get(c):
            tot = sum(comp_dir[c].values())
            dscore = np.zeros(len(dirs_unique), np.float32)
            for d, n_ in comp_dir[c].items():
                if d in dir_id:
                    dscore[dir_id[d]] = n_ / tot
            sc = sc + 0.6 * dscore[file_dir_id]

        sc = sc + 0.25 * gprior

        ti = fidx[bugs[b]["paths"][0]]
        r = int((sc > sc[ti]).sum()) + int((sc == sc[ti]).sum())
        ranks[b] = r

def metrics(sel):
    sel = [b for b in sel if b in ranks]
    if not sel:
        return None
    r = np.array([ranks[b] for b in sel])
    return dict(n=len(sel), R1=(r <= 1).mean()*100, R5=(r <= 5).mean()*100,
                R10=(r <= 10).mean()*100, MRR=(1.0/r).mean())

print()
print("=" * 78)
print("CODE-BLIND BASELINE  (never reads kernel source)")
print("=" * 78)
m = metrics(usable)
print(f"  all evaluable bugs   n={m['n']:>4}  R@1={m['R1']:5.1f}%  R@5={m['R5']:5.1f}%  "
      f"R@10={m['R10']:5.1f}%  MRR={m['MRR']:.3f}")
mc = metrics([b for b in usable if b not in leaked])
ml = metrics([b for b in usable if b in leaked])
print(f"  clean (no leakage)   n={mc['n']:>4}  R@1={mc['R1']:5.1f}%  R@10={mc['R10']:5.1f}%")
if ml:
    print(f"  leaked               n={ml['n']:>4}  R@1={ml['R1']:5.1f}%  R@10={ml['R10']:5.1f}%")

# ---- agents on the SAME bugs ----
print()
print("=" * 78)
print("GPT-4o AGENTS ON THE IDENTICAL BUG SUBSET")
print("=" * 78)

def agent(name, sel):
    hits1 = hits10 = n = 0
    for line in open(os.path.join(RES, name + ".jsonl")):
        r = json.loads(line)
        if not r.get("paths"):
            continue
        b = str(r["id"])
        if b not in sel:
            continue
        p = r.get("reranked_files") or r.get("predicts") or []
        t = r["paths"][0]
        n += 1
        hits1 += t in p[:1]
        hits10 += t in p[:10]
    return n, hits1 / max(n, 1) * 100, hits10 / max(n, 1) * 100

sel_all = set(usable)
sel_clean = {b for b in usable if b not in leaked}
for name in ["baselines/agentless_4o", "baselines/autocoderover_4o",
             "baselines/sweagent_4o", "merging_results/sweagent_rerank"]:
    n, a1, a10 = agent(name, sel_all)
    _, c1, c10 = agent(name, sel_clean)
    print(f"  {name.split('/')[-1][:28]:<30} all: R@1={a1:5.1f}% R@10={a10:5.1f}%   "
          f"clean: R@1={c1:5.1f}% R@10={c10:5.1f}%")

print()
print("=" * 78)
print("HOW MUCH OF AGENT ACCURACY IS RECOVERABLE WITHOUT READING CODE?")
print("=" * 78)
n, sa1, sa10 = agent("baselines/sweagent_4o", sel_all)
_, sc1, sc10 = agent("baselines/sweagent_4o", sel_clean)
print(f"  R@1  : code-blind {m['R1']:5.1f}%  vs SWE-Agent {sa1:5.1f}%   "
      f"=> {m['R1']/max(sa1,1e-9)*100:5.1f}% of agent performance")
print(f"  R@10 : code-blind {m['R10']:5.1f}%  vs SWE-Agent {sa10:5.1f}%   "
      f"=> {m['R10']/max(sa10,1e-9)*100:5.1f}% of agent performance")
print(f"  clean R@1: code-blind {mc['R1']:5.1f}%  vs SWE-Agent {sc1:5.1f}%   "
      f"=> {mc['R1']/max(sc1,1e-9)*100:5.1f}%")
