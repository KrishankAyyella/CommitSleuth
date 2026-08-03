"""
CrashLocator — Full Multi-Signal Ablation Evaluation
======================================================
Runs 7 pipeline configurations on all 250 LinuxFLBench bugs.

Configurations:
  1. BM25-path only                    (baseline)
  2. BM25-path + Component boost       (structured signal)
  3. BM25-path + Content-BM25 fusion   (lexical code signal)
  4. BM25-path + Subsystem Classifier  (learned subsystem)
  5. BM25 + Component + Content (best lexical)
  6. Hybrid BM25 + Code Embeddings     (neural signal)
  7. LTR: all signals combined         (full model, 5-fold CV)
  [8. Cross-encoder rerank on top-10]  (optional, slow)

Usage:
    python3 eval_all.py              # all stages, skip cross-encoder
    python3 eval_all.py --with-ce    # include cross-encoder (slow)
    python3 eval_all.py --stage 1-5  # only run stages 1-5

Outputs:
    results/ablation_results.json
    results/ablation_results.txt
"""

import sys
import json
import re
import os
import time
import warnings
import numpy as np
from collections import defaultdict, Counter

warnings.filterwarnings('ignore')

# ── Parse args ─────────────────────────────────────────────────────────────
WITH_CE    = '--with-ce' in sys.argv
STAGE_RANGE = None
try:
    idx = sys.argv.index('--stage')
    val = sys.argv[idx + 1]
    parts = val.split('-')
    STAGE_RANGE = (int(parts[0]), int(parts[-1]))
except (ValueError, IndexError):
    pass

def run_stage(n):
    if STAGE_RANGE is None:
        return True
    return STAGE_RANGE[0] <= n <= STAGE_RANGE[1]

# ── Load data ──────────────────────────────────────────────────────────────
print("=" * 60)
print("CrashLocator — Full Ablation Evaluation")
print("=" * 60)
print("\nLoading data...")

with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(l) for l in f]

with open("data/patch_db.json") as f:
    patch_db = json.load(f)

all_files = sorted(set(b['paths'][0] for b in bugs))
N = len(bugs)
print(f"  {N} bugs, {len(all_files)} unique candidate files")

# ── Load kernel source content for scoring ─────────────────────────────────
print("Loading kernel source content...")
KERNEL_PATH = "data/linux"
file_content_cache = {}
for fp in all_files:
    abs_path = os.path.join(KERNEL_PATH, fp)
    try:
        with open(abs_path, 'r', errors='ignore') as f:
            file_content_cache[fp] = f.read()
    except Exception:
        file_content_cache[fp] = ''
n_loaded = sum(1 for v in file_content_cache.values() if v)
print(f"  Loaded content for {n_loaded}/{len(all_files)} files")

# ── BM25 path index ────────────────────────────────────────────────────────
from rank_bm25 import BM25Okapi

print("Building BM25-path index...")
def tokenize_path(p): return re.split(r'[/._]', p.lower())
def tokenize_query(t): return t.lower().split()

bm25_path = BM25Okapi([tokenize_path(f) for f in all_files])

def get_bm25_path_scores(query):
    scores  = bm25_path.get_scores(tokenize_query(query))
    max_s   = max(scores) if max(scores) > 0 else 1
    return {all_files[i]: scores[i] / max_s for i in range(len(all_files))}

# ── Content-BM25 index ─────────────────────────────────────────────────────
print("Building content-BM25 index...")
from src.retrieval.content_bm25 import ContentBM25

cbm25 = ContentBM25()
if not cbm25.load():
    print("  Cache miss — building content index (one-time, ~30s)...")
    cbm25.build(target_files=all_files)
else:
    print("  Loaded from cache.")

def get_bm25_content_scores(query):
    return cbm25.get_scores(query)

# ── Embeddings (ChromaDB) ──────────────────────────────────────────────────
print("Loading embedding model + ChromaDB...")
import chromadb
from sentence_transformers import SentenceTransformer

embed_model = SentenceTransformer('all-MiniLM-L6-v2')
client      = chromadb.PersistentClient(path="data/chroma_db")
collection  = client.get_or_create_collection("kernel_files")

def get_embed_scores(query, n_chunks=20):
    qvec    = embed_model.encode(query).tolist()
    results = collection.query(query_embeddings=[qvec], n_results=n_chunks)
    scores  = defaultdict(float)
    for meta, dist in zip(results['metadatas'][0], results['distances'][0]):
        scores[meta['file']] += (1 - dist)
    max_s = max(scores.values()) if scores else 1
    return {f: s / max_s for f, s in scores.items()}

# ── Subsystem classifier ───────────────────────────────────────────────────
print("Training subsystem classifier...")
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder

subsystem_map    = {e['id']: e['subsystem'] for e in patch_db}
valid_subsystems = {s for s, c in Counter(subsystem_map.values()).items() if c >= 3}
clf_bugs         = [b for b in bugs if subsystem_map.get(b['id']) in valid_subsystems]

clf_texts = []
for b in clf_bugs:
    e = next((x for x in patch_db if x['id'] == b['id']), None)
    kw = ' '.join(e['keywords']) if e else ''
    clf_texts.append(b['title'] + ' ' + b['description'] + ' ' + kw)

le  = LabelEncoder()
clf_y = le.fit_transform([subsystem_map[b['id']] for b in clf_bugs])
vec   = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), stop_words='english')
clf_X = vec.fit_transform(clf_texts)
clf   = LogisticRegression(max_iter=1000, C=1.0)
clf.fit(clf_X, clf_y)

def predict_subsystems(query, top_k=3):
    probs = clf.predict_proba(vec.transform([query]))[0]
    return [le.classes_[i] for i in np.argsort(probs)[::-1][:top_k]]

def get_file_subsystem(path):
    parts = path.split('/')
    return parts[1] if len(parts) >= 2 and parts[0] == 'drivers' else parts[0]

# ── Structured feature extractor ───────────────────────────────────────────
print("Preparing feature extractor...")
from src.features.query_features import (
    extract_features, component_match_score,
    call_trace_match_score, mentioned_path_score
)

# ── Metrics ────────────────────────────────────────────────────────────────
def hits_and_rr(ranked, truth):
    return {
        'h1':  int(truth in ranked[:1]),
        'h5':  int(truth in ranked[:5]),
        'h10': int(truth in ranked[:10]),
        'rr':  1 / (ranked.index(truth) + 1) if truth in ranked else 0,
    }

def aggregate(metrics, label, t=None):
    n   = len(metrics)
    r1  = sum(m['h1']  for m in metrics) / n * 100
    r5  = sum(m['h5']  for m in metrics) / n * 100
    r10 = sum(m['h10'] for m in metrics) / n * 100
    mrr = sum(m['rr']  for m in metrics) / n
    row = {'label': label, 'n': n, 'R@1': r1, 'R@5': r5, 'R@10': r10, 'MRR': mrr}
    if t: row['time_s'] = t
    return row

def rank_by_scores(score_dict, files=None):
    files = files or all_files
    return [f for f, _ in sorted(
        ((f, score_dict.get(f, 0)) for f in files),
        key=lambda x: x[1], reverse=True
    )]

# ── Results container ──────────────────────────────────────────────────────
results = []
os.makedirs("results", exist_ok=True)

def print_row(r):
    print(f"  R@1={r['R@1']:.2f}%  R@5={r['R@5']:.2f}%  "
          f"R@10={r['R@10']:.2f}%  MRR={r['MRR']:.4f}")

# ══════════════════════════════════════════════════════════════════════════
# Stage 1: BM25-path only
# ══════════════════════════════════════════════════════════════════════════
if run_stage(1):
    print(f"\n[1/7] BM25-path only ({N} bugs)...")
    t0, metrics = time.time(), []
    for b in bugs:
        scores = get_bm25_path_scores(b['title'] + ' ' + b['description'])
        metrics.append(hits_and_rr(rank_by_scores(scores), b['paths'][0]))
    results.append(aggregate(metrics, "BM25-path only", time.time()-t0))
    print_row(results[-1])

# ══════════════════════════════════════════════════════════════════════════
# Stage 2: BM25-path + Component field boost
# ══════════════════════════════════════════════════════════════════════════
if run_stage(2):
    print(f"\n[2/7] BM25-path + Component boost ({N} bugs)...")
    t0, metrics = time.time(), []
    for b in bugs:
        q      = b['title'] + ' ' + b['description']
        scores = get_bm25_path_scores(q).copy()
        feats  = extract_features(b)
        for fp in all_files:
            scores[fp] += 0.5 * component_match_score(fp, feats['component_paths'])
            scores[fp] += 0.8 * mentioned_path_score(fp, feats['mentioned_paths'])
        metrics.append(hits_and_rr(rank_by_scores(scores), b['paths'][0]))
    results.append(aggregate(metrics, "BM25-path + Component", time.time()-t0))
    print_row(results[-1])

# ══════════════════════════════════════════════════════════════════════════
# Stage 3: BM25-path + Call Trace boost
# ══════════════════════════════════════════════════════════════════════════
if run_stage(3):
    print(f"\n[3/7] BM25-path + Call Trace boost ({N} bugs)...")
    t0, metrics = time.time(), []
    for b in bugs:
        q      = b['title'] + ' ' + b['description']
        scores = get_bm25_path_scores(q).copy()
        feats  = extract_features(b)
        if feats['call_trace_funcs']:
            for fp in all_files:
                ct_score = call_trace_match_score(
                    fp, file_content_cache.get(fp, ''),
                    feats['call_trace_funcs']
                )
                scores[fp] += 2.0 * ct_score    # high weight — very precise
        metrics.append(hits_and_rr(rank_by_scores(scores), b['paths'][0]))
    results.append(aggregate(metrics, "BM25-path + Call Trace", time.time()-t0))
    print_row(results[-1])

# ══════════════════════════════════════════════════════════════════════════
# Stage 4: BM25-path + Content-BM25 fusion
# ══════════════════════════════════════════════════════════════════════════
if run_stage(4):
    print(f"\n[4/7] BM25-path + Content-BM25 ({N} bugs)...")
    t0, metrics = time.time(), []
    for i, b in enumerate(bugs):
        q      = b['title'] + ' ' + b['description']
        p_sc   = get_bm25_path_scores(q)
        c_sc   = get_bm25_content_scores(q)
        # Equal weight fusion — tune if needed
        scores = {fp: 0.6 * p_sc.get(fp, 0) + 0.4 * c_sc.get(fp, 0)
                  for fp in all_files}
        metrics.append(hits_and_rr(rank_by_scores(scores), b['paths'][0]))
        if (i+1) % 50 == 0: print(f"  {i+1}/{N}")
    results.append(aggregate(metrics, "BM25-path + Content-BM25", time.time()-t0))
    print_row(results[-1])

# ══════════════════════════════════════════════════════════════════════════
# Stage 5: Best lexical combo (BM25-path + Content + Component + CallTrace)
# ══════════════════════════════════════════════════════════════════════════
if run_stage(5):
    print(f"\n[5/7] Best Lexical: BM25 + Content + Component + CallTrace ({N} bugs)...")
    t0, metrics = time.time(), []
    for i, b in enumerate(bugs):
        q      = b['title'] + ' ' + b['description']
        p_sc   = get_bm25_path_scores(q)
        c_sc   = get_bm25_content_scores(q)
        feats  = extract_features(b)

        scores = {}
        for fp in all_files:
            s  = 0.6 * p_sc.get(fp, 0)
            s += 0.4 * c_sc.get(fp, 0)
            s += 0.5 * component_match_score(fp, feats['component_paths'])
            s += 0.8 * mentioned_path_score(fp, feats['mentioned_paths'])
            if feats['call_trace_funcs']:
                s += 2.0 * call_trace_match_score(
                    fp, file_content_cache.get(fp, ''),
                    feats['call_trace_funcs']
                )
            scores[fp] = s

        metrics.append(hits_and_rr(rank_by_scores(scores), b['paths'][0]))
        if (i+1) % 50 == 0: print(f"  {i+1}/{N}")
    results.append(aggregate(metrics, "Best Lexical Pipeline", time.time()-t0))
    print_row(results[-1])

# ══════════════════════════════════════════════════════════════════════════
# Stage 6: Hybrid BM25 + Code Embeddings (updated model check)
# ══════════════════════════════════════════════════════════════════════════
if run_stage(6):
    print(f"\n[6/7] Hybrid BM25 + Embeddings ({N} bugs)...")
    t0, metrics = time.time(), []
    for i, b in enumerate(bugs):
        q    = b['title'] + ' ' + b['description']
        p_sc = get_bm25_path_scores(q)
        e_sc = get_embed_scores(q)
        scores = {fp: 0.9 * p_sc.get(fp, 0) + 0.1 * e_sc.get(fp, 0)
                  for fp in all_files}
        metrics.append(hits_and_rr(rank_by_scores(scores), b['paths'][0]))
        if (i+1) % 50 == 0: print(f"  {i+1}/{N}")
    results.append(aggregate(metrics, "Hybrid BM25+Embed (α=0.9)", time.time()-t0))
    print_row(results[-1])

# ══════════════════════════════════════════════════════════════════════════
# Stage 7: LTR — 5-fold cross-validation
# Uses LogReg (stable on Python 3.14, no multiprocessing)
# Negative sampling: 30 random negatives per bug (not all 204)
# ══════════════════════════════════════════════════════════════════════════
if run_stage(7):
    print(f"\n[7/7] LTR: Learning-to-Rank 5-fold CV ({N} bugs)...")
    import random
    from sklearn.model_selection import KFold
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from src.ranking.ltr import build_feature_vector, FEATURE_NAMES

    random.seed(42)
    N_NEG = 30   # negatives sampled per bug during training

    kf           = KFold(n_splits=5, shuffle=True, random_state=42)
    ltr_metrics  = []
    coef_list    = []

    for fold, (train_idx, test_idx) in enumerate(kf.split(bugs)):
        print(f"  Fold {fold+1}/5 — building features ({len(train_idx)} train bugs)...")

        X_train, y_train = [], []
        for i in train_idx:
            b      = bugs[i]
            q      = b['title'] + ' ' + b['description']
            truth  = b['paths'][0]
            feats  = extract_features(b)
            p_sc   = get_bm25_path_scores(q)
            c_sc   = get_bm25_content_scores(q)
            e_sc   = get_embed_scores(q)
            clf_s  = predict_subsystems(q)

            # Positive example
            X_train.append(build_feature_vector(
                truth, p_sc, c_sc, e_sc, feats, file_content_cache, clf_s))
            y_train.append(1)

            # Sampled negatives (hard negatives: top-scored non-truth files)
            neg_pool = [f for f in all_files if f != truth]
            # Include top BM25 negatives (hard) + random negatives
            top_neg = sorted(neg_pool, key=lambda f: p_sc.get(f, 0), reverse=True)[:15]
            rand_neg = random.sample([f for f in neg_pool if f not in top_neg],
                                     min(N_NEG - 15, len(neg_pool) - 15))
            for fp in top_neg + rand_neg:
                X_train.append(build_feature_vector(
                    fp, p_sc, c_sc, e_sc, feats, file_content_cache, clf_s))
                y_train.append(0)

        X_train = np.array(X_train, dtype=np.float32)
        y_train = np.array(y_train, dtype=np.int32)

        scaler  = StandardScaler()
        X_train = scaler.fit_transform(X_train)

        model = LogisticRegression(
            C=1.0, max_iter=500, solver='lbfgs',
            class_weight='balanced', n_jobs=1   # n_jobs=1 avoids segfault
        )
        model.fit(X_train, y_train)
        coef_list.append(np.abs(model.coef_[0]))

        # Evaluate on test fold (score all files)
        for i in test_idx:
            b      = bugs[i]
            q      = b['title'] + ' ' + b['description']
            truth  = b['paths'][0]
            feats  = extract_features(b)
            p_sc   = get_bm25_path_scores(q)
            c_sc   = get_bm25_content_scores(q)
            e_sc   = get_embed_scores(q)
            clf_s  = predict_subsystems(q)

            X_test = np.array([
                build_feature_vector(fp, p_sc, c_sc, e_sc, feats,
                                     file_content_cache, clf_s)
                for fp in all_files
            ], dtype=np.float32)
            X_test  = scaler.transform(X_test)
            scores  = model.predict_proba(X_test)[:, 1]
            ranked  = [fp for fp, _ in sorted(zip(all_files, scores),
                                               key=lambda x: x[1], reverse=True)]
            ltr_metrics.append(hits_and_rr(ranked, truth))

        print(f"    Fold {fold+1} done — running R@1="
              f"{sum(m['h1'] for m in ltr_metrics)/len(ltr_metrics)*100:.1f}%")

    results.append(aggregate(ltr_metrics, "LTR LogReg (5-fold CV)", None))
    print_row(results[-1])

    # Feature importance
    avg_coef = np.mean(coef_list, axis=0)
    print("\n  Feature importances (avg |coef| across folds):")
    for feat, imp in sorted(zip(FEATURE_NAMES, avg_coef),
                             key=lambda x: x[1], reverse=True):
        bar = '█' * int(imp / max(avg_coef) * 25)
        print(f"    {feat:<28} {imp:.4f}  {bar}")

# ══════════════════════════════════════════════════════════════════════════
# Stage 8: Cross-encoder (optional)
# ══════════════════════════════════════════════════════════════════════════
if WITH_CE:
    print(f"\n[8/8] Cross-encoder reranker (optional, slow)...")
    from src.ranking.cross_encoder import CrossEncoderReranker

    # Use best lexical pipeline as upstream retriever
    def best_retriever(query):
        feats = extract_features({'description': query, 'Component': ''})
        p_sc  = get_bm25_path_scores(query)
        c_sc  = get_bm25_content_scores(query)
        scores = {fp: 0.6*p_sc.get(fp,0) + 0.4*c_sc.get(fp,0) for fp in all_files}
        return rank_by_scores(scores)

    ce = CrossEncoderReranker()
    ce_metrics = []
    t0 = time.time()
    for i, b in enumerate(bugs):
        q      = b['title'] + ' ' + b['description']
        truth  = b['paths'][0]
        cands  = best_retriever(q)
        ranked = ce.rerank(q, cands, file_content_cache, top_k=10)
        ce_metrics.append(hits_and_rr(ranked, truth))
        if (i+1) % 25 == 0:
            print(f"  {i+1}/{N}  avg {(time.time()-t0)/(i+1):.2f}s/bug")
    results.append(aggregate(ce_metrics, "Best Lexical + CrossEncoder", time.time()-t0))
    print_row(results[-1])

# ══════════════════════════════════════════════════════════════════════════
# Save and print final table
# ══════════════════════════════════════════════════════════════════════════
with open("results/ablation_results.json", "w") as f:
    json.dump(results, f, indent=2)

lines = [
    "=" * 72,
    f"{'Method':<38} {'R@1':>6} {'R@5':>6} {'R@10':>6} {'MRR':>8}",
    "-" * 72,
]
for r in results:
    lines.append(
        f"{r['label']:<38} {r['R@1']:>5.2f}% {r['R@5']:>5.2f}% "
        f"{r['R@10']:>5.2f}% {r['MRR']:>8.4f}"
    )
lines.append("=" * 72)
lines.append(f"Evaluated on {N} bugs from LinuxFLBench.")

table = "\n".join(lines)
print("\n\n" + table)

with open("results/ablation_results.txt", "w") as f:
    f.write(table + "\n")

print(f"\nSaved to results/ablation_results.json and results/ablation_results.txt")
