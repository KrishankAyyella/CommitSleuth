"""
eval_targets.py — Full pipeline evaluation against ambitious targets
====================================================================
Runs and compares every retrieval configuration, reporting against:
    R@1 > 50%   |   R@5 > 80%   |   R@10 > 90%   |   MRR > 0.65

Configurations tested:
  A. Best Lexical   (BM25+Comp+CT+Content)        — fast, no LLM
  B. Hybrid         (Lexical + Embeddings α=0.9)   — fast
  C. LLM-rerank-top10  (Hybrid → per-file LLM)    — slow, needs Ollama

Usage:
    python3 eval_targets.py              # all configs, all 250 bugs
    python3 eval_targets.py --n 50       # quick test on 50 bugs
    python3 eval_targets.py --skip-llm   # skip slow LLM stage
"""

import json, re, os, sys, time, warnings, pickle
from collections import defaultdict

import numpy as np

warnings.filterwarnings('ignore')

# ── Parse args ─────────────────────────────────────────────────────────────
N_BUGS    = 250
SKIP_LLM  = False
for i, arg in enumerate(sys.argv[1:], 1):
    if arg == '--n' and i < len(sys.argv):
        N_BUGS = int(sys.argv[i + 1])
    if arg == '--skip-llm':
        SKIP_LLM = True

TARGETS = {"R@1": 50.0, "R@5": 80.0, "R@10": 90.0, "MRR": 0.65}

# ── Load data ──────────────────────────────────────────────────────────────
print("Loading data...")
with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(l) for l in f][:N_BUGS]
with open("data/patch_db.json") as f:
    patch_db = json.load(f)

all_files = sorted(set(b['paths'][0] for b in bugs))
N = len(bugs)
print(f"  {N} bugs, {len(all_files)} candidate files")

# ── BM25-path ──────────────────────────────────────────────────────────────
from rank_bm25 import BM25Okapi
def tok_path(p):  return re.split(r'[/._]', p.lower())
def tok_query(t): return t.lower().split()
bm25_path = BM25Okapi([tok_path(f) for f in all_files])

def get_path_scores(q):
    sc = bm25_path.get_scores(tok_query(q))
    mx = max(sc) if max(sc) > 0 else 1
    return {all_files[i]: sc[i]/mx for i in range(len(all_files))}

# ── Content-BM25 ───────────────────────────────────────────────────────────
from src.retrieval.content_bm25 import ContentBM25
print("Loading content-BM25...")
cbm25 = ContentBM25()
if not cbm25.load():
    print("  Building content-BM25 cache...")
    cbm25.build(target_files=all_files)

# ── Structured features ────────────────────────────────────────────────────
from src.features.query_features import (
    extract_features, component_match_score,
    call_trace_match_score, mentioned_path_score
)

# ── Embeddings (optional — may be limited coverage) ───────────────────────
embed_available = False
try:
    import chromadb
    from sentence_transformers import SentenceTransformer
    embed_model  = SentenceTransformer('all-MiniLM-L6-v2')
    chroma_client = chromadb.PersistentClient(path="data/chroma_db")
    chroma_col    = chroma_client.get_or_create_collection("kernel_files")
    n_chunks = chroma_col.count()
    print(f"  ChromaDB: {n_chunks} chunks indexed")
    embed_available = (n_chunks > 0)
except Exception as e:
    print(f"  Embeddings unavailable: {e}")

def get_embed_scores(q):
    if not embed_available:
        return {}
    qvec    = embed_model.encode(q).tolist()
    results = chroma_col.query(query_embeddings=[qvec], n_results=50)
    scores  = defaultdict(float)
    for meta, dist in zip(results['metadatas'][0], results['distances'][0]):
        scores[meta['file']] += (1 - dist)
    mx = max(scores.values()) if scores else 1
    return {f: s/mx for f, s in scores.items()}

# ── File content cache ─────────────────────────────────────────────────────
print("Loading source content...")
file_content_cache = {}
for fp in all_files:
    try:
        with open(os.path.join("data/linux", fp), 'r', errors='ignore') as f:
            file_content_cache[fp] = f.read()
    except Exception:
        file_content_cache[fp] = ''
loaded = sum(1 for v in file_content_cache.values() if v)
print(f"  {loaded}/{len(all_files)} files with source")

# ── Metrics helper ─────────────────────────────────────────────────────────
def compute_metrics(ranked_lists, truths):
    n = len(truths)
    h1 = h5 = h10 = 0
    rr_sum = 0.0
    for ranked, truth in zip(ranked_lists, truths):
        if truth in ranked[:1]:  h1  += 1
        if truth in ranked[:5]:  h5  += 1
        if truth in ranked[:10]: h10 += 1
        rr_sum += 1/(ranked.index(truth)+1) if truth in ranked else 0
    return {
        "R@1":  h1  / n * 100,
        "R@5":  h5  / n * 100,
        "R@10": h10 / n * 100,
        "MRR":  rr_sum / n,
    }

def print_results(label, m, n):
    hits = {k: "✓" if m[k] >= TARGETS[k] else "✗"
            for k in TARGETS}
    print(f"\n  {'─'*56}")
    print(f"  {label}  (n={n})")
    print(f"  {'─'*56}")
    for k, tgt in TARGETS.items():
        val = m[k]
        sym = hits[k]
        fmt = f"{val:.2f}%" if '%' in k or k.startswith('R') else f"{val:.4f}"
        tgt_s = f"{tgt:.1f}%" if '%' in k or k.startswith('R') else f"{tgt:.2f}"
        print(f"    {k:<6} {fmt:>8}  (target {tgt_s}) {sym}")

def check_targets(m):
    return all(m[k] >= v for k, v in TARGETS.items())

all_results = []

# ══════════════════════════════════════════════════════════════════════════════
# CONFIG A: Best Lexical Pipeline
# ══════════════════════════════════════════════════════════════════════════════
print(f"\n{'='*60}")
print(f"CONFIG A: Best Lexical  (BM25+Comp+CT+Content)")
print(f"{'='*60}")

t0 = time.time()
ranked_a = []
for bug in bugs:
    q     = bug['title'] + ' ' + bug['description']
    feats = extract_features(bug)
    p_sc  = get_path_scores(q)
    c_sc  = cbm25.get_scores(q)

    scores = {}
    for fp in all_files:
        content = file_content_cache.get(fp, '')
        scores[fp] = (
            0.6  * p_sc.get(fp, 0)
          + 0.4  * c_sc.get(fp, 0)
          + 0.5  * component_match_score(fp, feats['component_paths'])
          + 0.8  * mentioned_path_score(fp, feats['mentioned_paths'])
          + 2.0  * call_trace_match_score(fp, content, feats['call_trace_funcs'])
        )
    ranked = sorted(all_files, key=lambda f: scores[f], reverse=True)
    ranked_a.append(ranked)

elapsed_a = time.time() - t0
m_a = compute_metrics(ranked_a, [b['paths'][0] for b in bugs])
print_results("Best Lexical", m_a, N)
print(f"\n  Time: {elapsed_a:.1f}s  ({elapsed_a/N:.2f}s/bug)")
all_results.append({"label": "Best Lexical", **m_a, "n": N})

# ══════════════════════════════════════════════════════════════════════════════
# CONFIG B: Hybrid  (Lexical + Embeddings α=0.9)
# ══════════════════════════════════════════════════════════════════════════════
print(f"\n{'='*60}")
print(f"CONFIG B: Hybrid Lexical+Embeddings (α=0.9)")
print(f"{'='*60}")

ALPHA = 0.9
t0 = time.time()
ranked_b = []
for bug in bugs:
    q     = bug['title'] + ' ' + bug['description']
    feats = extract_features(bug)
    p_sc  = get_path_scores(q)
    c_sc  = cbm25.get_scores(q)
    e_sc  = get_embed_scores(q)

    # Lexical score (normalized 0-1)
    lex = {}
    for fp in all_files:
        content = file_content_cache.get(fp, '')
        lex[fp] = (
            0.6  * p_sc.get(fp, 0)
          + 0.4  * c_sc.get(fp, 0)
          + 0.5  * component_match_score(fp, feats['component_paths'])
          + 0.8  * mentioned_path_score(fp, feats['mentioned_paths'])
          + 2.0  * call_trace_match_score(fp, content, feats['call_trace_funcs'])
        )
    mx_lex = max(lex.values()) if lex else 1

    scores = {}
    for fp in all_files:
        scores[fp] = (ALPHA * lex[fp]/mx_lex
                      + (1-ALPHA) * e_sc.get(fp, 0))
    ranked = sorted(all_files, key=lambda f: scores[f], reverse=True)
    ranked_b.append(ranked)

elapsed_b = time.time() - t0
m_b = compute_metrics(ranked_b, [b['paths'][0] for b in bugs])
print_results("Hybrid (α=0.9)", m_b, N)
print(f"\n  Time: {elapsed_b:.1f}s  ({elapsed_b/N:.2f}s/bug)")
all_results.append({"label": "Hybrid (α=0.9)", **m_b, "n": N})

# ══════════════════════════════════════════════════════════════════════════════
# CONFIG C: LLM Reranker  (Hybrid top-10 → per-file scoring)
# ══════════════════════════════════════════════════════════════════════════════
if not SKIP_LLM:
    print(f"\n{'='*60}")
    print(f"CONFIG C: LLM Reranker (per-file 1-10 scoring)")
    print(f"{'='*60}")

    import requests

    OLLAMA_URL    = "http://localhost:11434/api/generate"
    OLLAMA_MODEL  = "llama3.1"
    N_RERANK      = 10
    N_CHUNKS      = 3
    MAX_BUG_CHARS = 500
    MAX_CHUNK_CH  = 400
    LLM_TIMEOUT   = 30

    # Verify Ollama is running
    ollama_ok = False
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=5)
        ollama_ok = r.status_code == 200
    except Exception:
        pass

    if not ollama_ok:
        print("  Ollama not reachable — skipping LLM stage")
        print("  Start Ollama with: ollama serve")
        print("  Then pull the model: ollama pull llama3.1")
    else:
        def get_chunks_for_file(query, filepath, n=N_CHUNKS):
            if not embed_available:
                return []
            qvec = embed_model.encode(query).tolist()
            try:
                res = chroma_col.query(
                    query_embeddings=[qvec],
                    n_results=n,
                    where={"file": filepath}
                )
                return res.get('documents', [[]])[0]
            except Exception:
                return []

        def score_file_llm(bug_report, filepath, chunks):
            bug_text = bug_report[:MAX_BUG_CHARS]
            if chunks:
                code = "\n---\n".join(c[:MAX_CHUNK_CH] for c in chunks)
                code_block = f"```c\n{code}\n```"
            else:
                code_block = "(no source preview)"

            prompt = (
                f"You are a Linux kernel bug analyst.\n\n"
                f"Bug report:\n{bug_text}\n\n"
                f"File: {filepath}\n"
                f"Code excerpt:\n{code_block}\n\n"
                f"How likely is it that {filepath} contains the bug? "
                f"Reply with ONLY a single integer from 1 to 10. "
                f"No explanation."
            )
            try:
                resp = requests.post(
                    OLLAMA_URL,
                    json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
                    timeout=LLM_TIMEOUT
                )
                resp.raise_for_status()
                raw = resp.json().get("response", "").strip()
            except requests.exceptions.Timeout:
                return 5.0
            except Exception:
                return 5.0

            m = re.search(r'(?:^|\s)(10|[1-9])(?:\s|$|[/.])', raw)
            if m: return float(m.group(1))
            m = re.search(r'\b(10|[1-9])\b', raw)
            if m: return float(m.group(1))
            return 5.0

        t0 = time.time()
        ranked_c = []
        timeouts = 0

        for i, (bug, hybrid_ranked) in enumerate(zip(bugs, ranked_b)):
            q = bug['title'] + ' ' + bug['description']
            to_score = hybrid_ranked[:N_RERANK]
            scored = []
            for fp in to_score:
                chunks = get_chunks_for_file(q, fp, N_CHUNKS)
                t_file = time.time()
                score  = score_file_llm(q, fp, chunks)
                if time.time() - t_file > LLM_TIMEOUT - 1:
                    timeouts += 1
                scored.append((fp, score))

            scored.sort(key=lambda x: x[1], reverse=True)
            reranked  = [fp for fp, _ in scored]
            tail      = [f for f in hybrid_ranked[N_RERANK:] if f not in reranked]
            ranked_c.append(reranked + tail)

            if (i+1) % 5 == 0:
                m_partial = compute_metrics(ranked_c, [b['paths'][0] for b in bugs[:i+1]])
                elapsed = time.time() - t0
                print(f"  [{i+1:3d}/{N}] R@1={m_partial['R@1']:.1f}% "
                      f"MRR={m_partial['MRR']:.4f}  "
                      f"{elapsed/(i+1):.1f}s/bug  timeouts={timeouts}")

        elapsed_c = time.time() - t0
        m_c = compute_metrics(ranked_c, [b['paths'][0] for b in bugs])
        print_results(f"LLM-perfile ({OLLAMA_MODEL}, top-{N_RERANK})", m_c, N)
        print(f"\n  Time: {elapsed_c:.1f}s  ({elapsed_c/N:.1f}s/bug)")
        print(f"  Timeouts: {timeouts}/{N*N_RERANK} file calls")
        all_results.append({
            "label": f"LLM-perfile-{OLLAMA_MODEL}",
            **m_c, "n": N
        })

# ══════════════════════════════════════════════════════════════════════════════
# Summary
# ══════════════════════════════════════════════════════════════════════════════
print(f"\n\n{'═'*60}")
print(f"  SUMMARY  (n={N})")
print(f"{'═'*60}")
print(f"  {'Method':<40} {'R@1':>7} {'R@5':>7} {'R@10':>7} {'MRR':>7}")
print(f"  {'─'*40} {'─'*7} {'─'*7} {'─'*7} {'─'*7}")
for r in all_results:
    print(f"  {r['label']:<40} {r['R@1']:>6.1f}% {r['R@5']:>6.1f}% "
          f"{r['R@10']:>6.1f}% {r['MRR']:>7.4f}")

print(f"  {'─'*40} {'─'*7} {'─'*7} {'─'*7} {'─'*7}")
print(f"  {'TARGET':<40} {'50.0%':>7} {'80.0%':>7} {'90.0%':>7} {'0.6500':>7}")

# Best config
best = max(all_results, key=lambda r: r['MRR'])
print(f"\nBest config: {best['label']}")
print(f"  R@1={best['R@1']:.2f}%  R@5={best['R@5']:.2f}%  "
      f"R@10={best['R@10']:.2f}%  MRR={best['MRR']:.4f}")

met = check_targets(best)
if met:
    print("\n  ✓ ALL TARGETS MET!")
else:
    print("\n  Gap to targets:")
    for k, tgt in TARGETS.items():
        val = best[k]
        if val < tgt:
            gap = tgt - val
            fmt = f"{gap:.2f}pp" if k != 'MRR' else f"{gap:.4f}"
            print(f"    {k}: {val:.4f} → need {tgt}  (gap {fmt})")

# ── Save ───────────────────────────────────────────────────────────────────
os.makedirs("results", exist_ok=True)
try:
    with open("results/ablation_results.json") as f:
        existing = json.load(f)
except Exception:
    existing = []

existing_labels = {r['label'] for r in all_results}
existing = [r for r in existing if r['label'] not in existing_labels]
existing.extend(all_results)

with open("results/ablation_results.json", "w") as f:
    json.dump(existing, f, indent=2)

with open("results/target_eval_results.json", "w") as f:
    json.dump(all_results, f, indent=2)

print(f"\nResults saved to results/target_eval_results.json")
