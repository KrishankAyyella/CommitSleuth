#!/usr/bin/env python3
"""
Honest full-kernel evaluation + differential ablation.

Two things this establishes:
 1. FULL-KERNEL TASK: ranks over every kernel .c/.h file (~55k), instead of the
    ~205-file "answer key" candidate set the original code used.
 2. DIFFERENTIAL ABLATION: holds the model, the bugs and the scoring constant
    and removes one information source at a time, measuring the DROP.
    This design needs no assumption that the ground truth is "correct" --
    the drop itself is the finding. (Answers the circularity objection.)

Implementation note: BM25 is implemented directly as a numpy inverted index
(precomputed term->doc weights) rather than via rank_bm25, because the bug
descriptions contain large crash dumps and rank_bm25 scores per query term in
Python, which is far too slow at this scale.

Run: python3 preflight/honest_eval.py
"""
import json, re, os, math, time
import numpy as np
from collections import defaultdict

KERNEL = "data/linux"
DATA   = "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl"
K1, B  = 1.5, 0.75

t0 = time.time()
bugs = [json.loads(l) for l in open(DATA)]

# ---------- candidate set: the real task ----------
all_files = []
for root, dirs, files in os.walk(KERNEL):
    dirs[:] = [d for d in dirs if d != '.git']
    for fn in files:
        if fn.endswith(('.c', '.h')):
            all_files.append(os.path.relpath(os.path.join(root, fn), KERNEL))
all_files.sort()
N = len(all_files)
truth_idx = {f: i for i, f in enumerate(all_files)}
print(f"candidate files: {N}")

valid = [b for b in bugs if b['paths'][0] in truth_idx]
print(f"bugs usable with this kernel version: {len(valid)}/{len(bugs)}")

def tok_path(p):
    return [t for t in re.split(r'[/._-]', p.lower()) if t]

# ---------- BM25 inverted index over file paths ----------
docs = [tok_path(f) for f in all_files]
dl = np.array([len(d) for d in docs], dtype=np.float64)
avgdl = dl.mean()

postings = defaultdict(list)      # term -> [(doc, tf), ...]
for i, d in enumerate(docs):
    tf = defaultdict(int)
    for t in d:
        tf[t] += 1
    for t, c in tf.items():
        postings[t].append((i, c))

# precompute BM25 weight arrays per term
term_docs, term_wts = {}, {}
for t, plist in postings.items():
    idx = np.fromiter((p[0] for p in plist), dtype=np.int64, count=len(plist))
    tf  = np.fromiter((p[1] for p in plist), dtype=np.float64, count=len(plist))
    df  = len(plist)
    idf = math.log((N - df + 0.5) / (df + 0.5) + 1.0)
    denom = tf + K1 * (1.0 - B + B * dl[idx] / avgdl)
    term_docs[t] = idx
    term_wts[t]  = idf * (tf * (K1 + 1.0)) / denom

# token -> doc indices (for the structural component boost)
tok2idx = {t: term_docs[t] for t in term_docs}
print(f"index built in {time.time()-t0:.1f}s ({len(term_docs)} terms)")

STOP = set(('the a an is was are were be been being of to in on for with and or not it this that '
            'i my me we you your he she they at as by from can could would should but if then so '
            'have has had do does did there here when what which who how all any some no nor '
            'only own same than too very just also').split())

def tok_query(t):
    seen, out = set(), []
    for w in re.split(r'[^a-zA-Z0-9]+', (t or '').lower()):
        if w and w not in STOP and len(w) > 2 and w not in seen:
            seen.add(w)
            out.append(w)
    return out

def score(query_terms):
    s = np.zeros(N, dtype=np.float64)
    for t in query_terms:
        idx = term_docs.get(t)
        if idx is not None:
            s[idx] += term_wts[t]
    return s

def evaluate(query_fn, use_component_boost, label):
    h1 = h5 = h10 = 0
    rr = 0.0
    for b in valid:
        q = tok_query(query_fn(b))
        s = score(q)
        if use_component_boost:
            comp = {c for c in re.split(r'[^a-z0-9]+', (b.get('Component', '') or '').lower())
                    if len(c) > 2}
            if comp:
                mx = s.max() if s.max() > 0 else 1.0
                for c in comp:
                    idx = tok2idx.get(c)
                    if idx is not None:
                        s[idx] += 0.5 * mx
        ti = truth_idx[b['paths'][0]]
        rank = int((s > s[ti]).sum()) + 1      # pessimistic tie-breaking
        if rank <= 1:  h1 += 1
        if rank <= 5:  h5 += 1
        if rank <= 10: h10 += 1
        rr += 1.0 / rank
    n = len(valid)
    r = dict(label=label, R1=h1/n*100, R5=h5/n*100, R10=h10/n*100, MRR=rr/n)
    print(f"  {label:<44} R@1={r['R1']:5.2f}%  R@5={r['R5']:5.2f}%  R@10={r['R10']:5.2f}%  MRR={r['MRR']:.4f}")
    return r

print("\n=== DIFFERENTIAL ABLATION (same model, same bugs, one change at a time) ===")
res = []
res.append(evaluate(lambda b: f"{b['title']} {b['description']} {b.get('Component','')}", True,
                    "FULL (report + metadata tag + boost)"))
res.append(evaluate(lambda b: f"{b['title']} {b['description']} {b.get('Component','')}", False,
                    "  -- structural component boost removed"))
res.append(evaluate(lambda b: f"{b['title']} {b['description']}", False,
                    "  -- metadata tag ALSO removed (report only)"))
res.append(evaluate(lambda b: b['title'], False,
                    "  -- description removed (title only)"))

json.dump({"n_bugs": len(valid), "n_candidates": N,
           "kernel_note": "single v7.0-rc3 tree; version-matched sources needed for all 250 bugs",
           "results": res},
          open("preflight/honest_eval_results.json", "w"), indent=2)

full, noboost, nometa = res[0], res[1], res[2]
print(f"\n  drop, structural boost removed : {full['R1']-noboost['R1']:+.2f} pp R@1")
d = full['R1'] - nometa['R1']
print(f"  drop, all metadata removed     : {d:+.2f} pp R@1 "
      f"({d/max(full['R1'],1e-9)*100:.0f}% of full performance)")
print(f"\ntotal runtime {time.time()-t0:.1f}s -> preflight/honest_eval_results.json")
