"""
Standalone LTR evaluation — no ChromaDB, no embeddings.
Builds features from BM25-path + content-BM25 + structured signals only.
Uses LogReg with n_jobs=1 to avoid segfault on Python 3.14.

Usage: python3 run_ltr.py
"""

import json, re, os, sys, random, warnings
import numpy as np
from collections import defaultdict, Counter

warnings.filterwarnings('ignore')
random.seed(42)
np.random.seed(42)

# ── Load data ──────────────────────────────────────────────────────────────
print("Loading data...")
with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(l) for l in f]
with open("data/patch_db.json") as f:
    patch_db = json.load(f)

all_files = sorted(set(b['paths'][0] for b in bugs))
N = len(bugs)
print(f"  {N} bugs, {len(all_files)} files")

# ── Kernel source content ──────────────────────────────────────────────────
print("Loading source content...")
file_content_cache = {}
for fp in all_files:
    try:
        with open(os.path.join("data/linux", fp), 'r', errors='ignore') as f:
            file_content_cache[fp] = f.read()
    except Exception:
        file_content_cache[fp] = ''
print(f"  {sum(1 for v in file_content_cache.values() if v)}/{len(all_files)} files loaded")

# ── BM25 path ─────────────────────────────────────────────────────────────
from rank_bm25 import BM25Okapi
print("Building BM25-path...")
def tok_path(p): return re.split(r'[/._]', p.lower())
def tok_query(t): return t.lower().split()
bm25_path = BM25Okapi([tok_path(f) for f in all_files])

def path_scores(q):
    sc = bm25_path.get_scores(tok_query(q))
    mx = max(sc) if max(sc) > 0 else 1
    return {all_files[i]: sc[i]/mx for i in range(len(all_files))}

# ── Content-BM25 ───────────────────────────────────────────────────────────
from src.retrieval.content_bm25 import ContentBM25
print("Loading content-BM25...")
cbm25 = ContentBM25()
if not cbm25.load():
    print("  Building cache...")
    cbm25.build(target_files=all_files)

# ── Subsystem classifier ───────────────────────────────────────────────────
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder
print("Training subsystem classifier...")
subsystem_map = {e['id']: e['subsystem'] for e in patch_db}
valid_ss = {s for s,c in Counter(subsystem_map.values()).items() if c >= 3}
clf_bugs = [b for b in bugs if subsystem_map.get(b['id']) in valid_ss]
clf_texts = []
for b in clf_bugs:
    e = next((x for x in patch_db if x['id'] == b['id']), None)
    kw = ' '.join(e['keywords']) if e else ''
    clf_texts.append(b['title'] + ' ' + b['description'] + ' ' + kw)
le = LabelEncoder()
clf_y = le.fit_transform([subsystem_map[b['id']] for b in clf_bugs])
tvec = TfidfVectorizer(max_features=5000, ngram_range=(1,2), stop_words='english')
clf_X = tvec.fit_transform(clf_texts)
clf = LogisticRegression(max_iter=1000, C=1.0, n_jobs=1)
clf.fit(clf_X, clf_y)

def predict_ss(q, k=3):
    p = clf.predict_proba(tvec.transform([q]))[0]
    return [le.classes_[i] for i in np.argsort(p)[::-1][:k]]

def file_ss(path):
    parts = path.split('/')
    return parts[1] if len(parts)>=2 and parts[0]=='drivers' else parts[0]

# ── Structured features ────────────────────────────────────────────────────
from src.features.query_features import (
    extract_features, component_match_score,
    call_trace_match_score, mentioned_path_score
)

# ── Feature vector ─────────────────────────────────────────────────────────
FEAT_NAMES = [
    'bm25_path', 'bm25_content', 'component_match',
    'call_trace_match', 'mentioned_path', 'subsystem_clf',
    'path_depth', 'is_driver', 'is_fs',
    'bm25p_x_comp', 'best_structured'
]

def make_fv(fp, p_sc, c_sc, feats, clf_ss):
    content = file_content_cache.get(fp, '')
    f1 = p_sc.get(fp, 0.0)
    f2 = c_sc.get(fp, 0.0)
    f3 = component_match_score(fp, feats['component_paths'])
    f4 = call_trace_match_score(fp, content, feats['call_trace_funcs'])
    f5 = mentioned_path_score(fp, feats['mentioned_paths'])
    f6 = 1.0 if file_ss(fp) in clf_ss else 0.0
    parts = fp.split('/')
    f7  = min(len(parts)/6.0, 1.0)
    f8  = 1.0 if fp.startswith('drivers/') else 0.0
    f9  = 1.0 if fp.startswith('fs/') else 0.0
    f10 = f1 * f3
    f11 = max(f3, f4, f5)
    return np.array([f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11], dtype=np.float32)

# ── 5-fold LTR ────────────────────────────────────────────────────────────
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler

print(f"\nRunning 5-fold LTR on {N} bugs...")
kf = KFold(n_splits=5, shuffle=True, random_state=42)
metrics = []
coef_list = []

def hrr(ranked, truth):
    return {
        'h1': int(truth in ranked[:1]),
        'h5': int(truth in ranked[:5]),
        'h10': int(truth in ranked[:10]),
        'rr': 1/(ranked.index(truth)+1) if truth in ranked else 0
    }

for fold, (tr_idx, te_idx) in enumerate(kf.split(bugs)):
    print(f"  Fold {fold+1}/5 — {len(tr_idx)} train, {len(te_idx)} test")

    X_tr, y_tr = [], []
    for i in tr_idx:
        b = bugs[i]; q = b['title']+' '+b['description']; truth = b['paths'][0]
        feats = extract_features(b)
        p_sc  = path_scores(q)
        c_sc  = cbm25.get_scores(q)
        clf_ss = predict_ss(q)

        # Positive
        X_tr.append(make_fv(truth, p_sc, c_sc, feats, clf_ss)); y_tr.append(1)

        # Hard negatives (top BM25) + random negatives
        neg_pool = [f for f in all_files if f != truth]
        hard = sorted(neg_pool, key=lambda f: p_sc.get(f,0), reverse=True)[:15]
        rand = random.sample([f for f in neg_pool if f not in hard],
                             min(15, len(neg_pool)-15))
        for fp in hard + rand:
            X_tr.append(make_fv(fp, p_sc, c_sc, feats, clf_ss)); y_tr.append(0)

    X_tr = np.array(X_tr, dtype=np.float32)
    y_tr = np.array(y_tr, dtype=np.int32)
    scaler = StandardScaler()
    X_tr = scaler.fit_transform(X_tr)

    model = LogisticRegression(C=1.0, max_iter=500, solver='lbfgs',
                                class_weight='balanced', n_jobs=1)
    model.fit(X_tr, y_tr)
    coef_list.append(np.abs(model.coef_[0]))

    # Test
    for i in te_idx:
        b = bugs[i]; q = b['title']+' '+b['description']; truth = b['paths'][0]
        feats = extract_features(b)
        p_sc  = path_scores(q)
        c_sc  = cbm25.get_scores(q)
        clf_ss = predict_ss(q)

        X_te = np.array([make_fv(fp, p_sc, c_sc, feats, clf_ss)
                         for fp in all_files], dtype=np.float32)
        X_te = scaler.transform(X_te)
        sc   = model.predict_proba(X_te)[:, 1]
        ranked = [fp for fp,_ in sorted(zip(all_files, sc),
                                         key=lambda x: x[1], reverse=True)]
        metrics.append(hrr(ranked, truth))

    r1 = sum(m['h1'] for m in metrics)/len(metrics)*100
    mrr = sum(m['rr'] for m in metrics)/len(metrics)
    print(f"    Running: R@1={r1:.1f}%  MRR={mrr:.4f}")

# ── Results ────────────────────────────────────────────────────────────────
n = len(metrics)
r1  = sum(m['h1']  for m in metrics)/n*100
r5  = sum(m['h5']  for m in metrics)/n*100
r10 = sum(m['h10'] for m in metrics)/n*100
mrr = sum(m['rr']  for m in metrics)/n

print(f"\n{'='*60}")
print(f"LTR LogReg 5-fold CV Results ({n} bugs)")
print(f"{'='*60}")
print(f"R@1  = {r1:.2f}%")
print(f"R@5  = {r5:.2f}%")
print(f"R@10 = {r10:.2f}%")
print(f"MRR  = {mrr:.4f}")

print(f"\n--- vs Best Lexical Pipeline ---")
print(f"BM25 only:             R@1=23.60%  R@10=48.40%  MRR=0.3260")
print(f"Best Lexical:          R@1=30.80%  R@10=67.60%  MRR=0.4178")
print(f"LTR:                   R@1={r1:.2f}%  R@10={r10:.2f}%  MRR={mrr:.4f}")

# Feature importance
avg_coef = np.mean(coef_list, axis=0)
print(f"\n--- Feature importances ---")
for feat, imp in sorted(zip(FEAT_NAMES, avg_coef), key=lambda x: x[1], reverse=True):
    bar = '█' * int(imp/max(avg_coef)*20)
    print(f"  {feat:<22} {imp:.4f}  {bar}")

# Append to results file
import os
os.makedirs("results", exist_ok=True)
result = {"label": "LTR LogReg (5-fold CV)", "n": n,
          "R@1": r1, "R@5": r5, "R@10": r10, "MRR": mrr}
try:
    with open("results/ablation_results.json") as f:
        all_results = json.load(f)
except Exception:
    all_results = []
all_results = [r for r in all_results if "LTR" not in r["label"]]
all_results.append(result)
with open("results/ablation_results.json", "w") as f:
    json.dump(all_results, f, indent=2)
print(f"\nAppended to results/ablation_results.json")
