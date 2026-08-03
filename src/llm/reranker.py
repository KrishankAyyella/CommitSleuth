"""
LLM Reranker v2 — Per-file independent 1-10 scoring
====================================================
Key changes from v1:
  - Scores each candidate file INDEPENDENTLY (1-10) rather than batch-ranking
  - Fetches top-3 most relevant ChromaDB chunks per file using bug report as query
  - Shorter per-file prompts → llama3.1 8B no longer times out
  - Score parsed with simple regex; graceful fallback per file
  - Reranks by score descending; tail from hybrid appended unchanged

Usage:
    python -m src.llm.reranker          # evaluate on 50 bugs
    python -m src.llm.reranker 250      # evaluate on all 250 bugs
    python -m src.llm.reranker 50 --verbose
"""

import json
import re
import time
import requests
from collections import defaultdict

import chromadb
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi

# ── Config ─────────────────────────────────────────────────────────────────
OLLAMA_URL        = "http://localhost:11434/api/generate"
OLLAMA_MODEL      = "llama3.1"        # 8B — better kernel knowledge than 3B
N_RERANK          = 10                # Score top-10 candidates independently
N_CHUNKS_PER_FILE = 3                 # Top-3 semantically relevant chunks per file
MAX_CHUNK_CHARS   = 400               # Characters per chunk
MAX_BUG_CHARS     = 500               # Bug report fed to LLM
OLLAMA_TIMEOUT    = 30                # Per-file call is short; 30s is plenty
SCORE_FALLBACK    = 5.0               # Default score if LLM parse fails

# ── Load data ──────────────────────────────────────────────────────────────
with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(line) for line in f]

all_files = sorted(set(b['paths'][0] for b in bugs))

# ── BM25 setup ─────────────────────────────────────────────────────────────
def tokenize_path(path):
    return re.split(r'[/._]', path.lower())

def tokenize_query(text):
    return text.lower().split()

tokenized_corpus = [tokenize_path(f) for f in all_files]
bm25 = BM25Okapi(tokenized_corpus)

# ── Embedding + ChromaDB setup ─────────────────────────────────────────────
embed_model = SentenceTransformer('all-MiniLM-L6-v2')
client      = chromadb.PersistentClient(path="data/chroma_db")
collection  = client.get_or_create_collection("kernel_files")

# ── Hybrid retrieval (α=0.9 from prior experiments) ─────────────────────────
def hybrid_retrieve(query: str, alpha: float = 0.9, n_chunks: int = 20) -> list:
    tokens     = tokenize_query(query)
    bm25_scores = bm25.get_scores(tokens)
    max_bm25   = max(bm25_scores) if max(bm25_scores) > 0 else 1
    bm25_norm  = {all_files[i]: bm25_scores[i] / max_bm25
                  for i in range(len(all_files))}

    qvec    = embed_model.encode(query).tolist()
    results = collection.query(query_embeddings=[qvec], n_results=n_chunks)

    embed_scores = defaultdict(float)
    for meta, dist in zip(results['metadatas'][0], results['distances'][0]):
        embed_scores[meta['file']] += (1 - dist)
    max_embed  = max(embed_scores.values()) if embed_scores else 1
    embed_norm = {f: s / max_embed for f, s in embed_scores.items()}

    all_candidates = set(bm25_norm) | set(embed_norm)
    combined = {
        f: alpha * bm25_norm.get(f, 0) + (1 - alpha) * embed_norm.get(f, 0)
        for f in all_candidates
    }
    return [f for f, _ in sorted(combined.items(), key=lambda x: x[1], reverse=True)]


# ── Fetch relevant code chunks for a specific file ─────────────────────────
def get_code_chunks_for_file(query: str, filepath: str,
                              n: int = N_CHUNKS_PER_FILE) -> list:
    """
    Query ChromaDB for the top-n most semantically relevant chunks within
    `filepath` given the bug report `query`. Uses metadata filter to stay
    within the file. Returns list of text strings (may be empty).
    """
    qvec = embed_model.encode(query).tolist()
    try:
        results = collection.query(
            query_embeddings=[qvec],
            n_results=n,
            where={"file": filepath}
        )
        return results.get('documents', [[]])[0]
    except Exception:
        return []


# ── Per-file scoring prompt ────────────────────────────────────────────────
def _build_per_file_prompt(bug_report: str, filepath: str, chunks: list) -> str:
    """
    Short, focused prompt asking the LLM to score ONE file 1-10.
    Keeps token count low so llama3.1 8B responds in <30s.
    """
    bug_text = bug_report[:MAX_BUG_CHARS]

    if chunks:
        code_section = "\n---\n".join(ch[:MAX_CHUNK_CHARS] for ch in chunks)
        code_block = f"```c\n{code_section}\n```"
    else:
        code_block = "(no source preview available — file not indexed)"

    return f"""You are a Linux kernel bug analyst.

Bug report:
{bug_text}

File under review: {filepath}
Relevant code excerpt:
{code_block}

How likely is it that {filepath} contains the bug described above?
Reply with ONLY a single integer from 1 to 10.
(1 = very unlikely, 10 = very likely)
No explanation. Just the number."""


# ── Call Ollama for a single file ──────────────────────────────────────────
def _score_one_file(bug_report: str, filepath: str, chunks: list,
                    verbose: bool = False) -> float:
    """
    Ask the LLM to score this file. Returns float in [1,10].
    Falls back to SCORE_FALLBACK if Ollama unavailable or parse fails.
    """
    prompt = _build_per_file_prompt(bug_report, filepath, chunks)

    try:
        resp = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=OLLAMA_TIMEOUT
        )
        resp.raise_for_status()
        raw = resp.json().get("response", "").strip()
    except requests.exceptions.Timeout:
        if verbose:
            print(f"    [reranker] timeout for {filepath} — using fallback {SCORE_FALLBACK}")
        return SCORE_FALLBACK
    except Exception as e:
        if verbose:
            print(f"    [reranker] Ollama error for {filepath}: {e} — fallback")
        return SCORE_FALLBACK

    # Parse: accept "8", "Score: 8", "8/10", "8." etc.
    # First try a bare integer on its own line (most common llama output)
    match = re.search(r'(?:^|\s)(10|[1-9])(?:\s|$|[/.])', raw)
    if match:
        return float(match.group(1))

    # Fallback: any standalone digit 1-10
    match = re.search(r'\b(10|[1-9])\b', raw)
    if match:
        return float(match.group(1))

    if verbose:
        print(f"    [reranker] parse failed for {filepath} (raw: {raw!r}) — fallback")
    return SCORE_FALLBACK


# ── LLM reranker: per-file independent scoring ────────────────────────────
def llm_rerank(bug_report: str, candidate_files: list,
               top_k: int = N_RERANK, verbose: bool = False) -> list:
    """
    Score candidate_files[:top_k] independently with the LLM.
    Returns a full reranked list: scored files first (by LLM score desc),
    then remaining candidates from hybrid appended unchanged.
    """
    to_score = candidate_files[:top_k]
    scored = []

    for fp in to_score:
        chunks = get_code_chunks_for_file(bug_report, fp, N_CHUNKS_PER_FILE)
        score  = _score_one_file(bug_report, fp, chunks, verbose=verbose)
        scored.append((fp, score))
        if verbose:
            has_chunks = f"{len(chunks)} chunks" if chunks else "no chunks"
            print(f"    score={score:.0f}  [{has_chunks}]  {fp}")

    # Sort by score descending; use original hybrid position as tiebreaker
    scored.sort(key=lambda x: x[1], reverse=True)
    reranked = [fp for fp, _ in scored]

    # Append remaining candidates (beyond top_k) in original hybrid order
    tail = [f for f in candidate_files[top_k:] if f not in reranked]
    return reranked + tail


# ── Full pipeline: hybrid → per-file LLM rerank ───────────────────────────
def full_pipeline_with_rerank(query: str, verbose: bool = False) -> list:
    hybrid_ranked = hybrid_retrieve(query)
    return llm_rerank(query, hybrid_ranked, top_k=N_RERANK, verbose=verbose)


# ── Evaluation ─────────────────────────────────────────────────────────────
def evaluate(n_bugs: int = 50, verbose: bool = False) -> dict:
    """Evaluate full pipeline with LLM reranker on first `n_bugs` bugs."""
    hits = {"@1": 0, "@5": 0, "@10": 0}
    reciprocal_ranks = []
    times = []

    for i, bug in enumerate(bugs[:n_bugs]):
        query = bug['title'] + " " + bug['description']
        truth = bug['paths'][0]

        if verbose:
            print(f"\n[{i+1}/{n_bugs}] {bug['title'][:60]}")
            print(f"  truth: {truth}")

        t0      = time.time()
        ranked  = full_pipeline_with_rerank(query, verbose=verbose)
        elapsed = time.time() - t0
        times.append(elapsed)

        rank = ranked.index(truth) + 1 if truth in ranked else None
        if rank and rank <= 1:  hits["@1"]  += 1
        if rank and rank <= 5:  hits["@5"]  += 1
        if rank and rank <= 10: hits["@10"] += 1
        reciprocal_ranks.append(1 / rank if rank else 0)

        if (i + 1) % 5 == 0 or verbose:
            avg_t = sum(times) / len(times)
            r1    = hits['@1'] / (i + 1) * 100
            mrr_  = sum(reciprocal_ranks) / (i + 1)
            print(f"  [{i+1:3d}/{n_bugs}]  R@1={r1:.1f}%  MRR={mrr_:.4f}"
                  f"  {elapsed:.1f}s  (avg {avg_t:.1f}s/bug)")

    total = n_bugs
    mrr   = sum(reciprocal_ranks) / total
    r1    = hits['@1']  / total * 100
    r5    = hits['@5']  / total * 100
    r10   = hits['@10'] / total * 100

    print(f"\n{'='*60}")
    print(f"LLM Reranker v2 — Per-file Scoring Results ({n_bugs} bugs)")
    print(f"{'='*60}")
    print(f"Model:     {OLLAMA_MODEL}  (top-{N_RERANK} candidates scored)")
    print(f"R@1  = {r1:.2f}%")
    print(f"R@5  = {r5:.2f}%")
    print(f"R@10 = {r10:.2f}%")
    print(f"MRR  = {mrr:.4f}")
    print(f"Avg  = {sum(times)/len(times):.1f}s/bug")
    print(f"\n--- Baseline comparison ---")
    print(f"BM25 only (250 bugs):  R@1=23.60%  R@10=48.40%  MRR=0.3260")
    print(f"Best Lexical (250 b):  R@1=30.80%  R@10=67.60%  MRR=0.4178")
    print(f"Hybrid α=0.9 (250 b):  R@1=23.60%  R@10=48.40%  MRR=0.3260")
    print(f"Targets:               R@1>50.0%   R@10>90.0%   MRR>0.65")

    return {
        "label": f"LLM-perfile-{OLLAMA_MODEL}",
        "n":     n_bugs,
        "R@1":   r1,
        "R@5":   r5,
        "R@10":  r10,
        "MRR":   mrr,
        "avg_time_s": sum(times) / len(times),
    }


if __name__ == "__main__":
    import sys
    n       = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    verbose = "--verbose" in sys.argv or "-v" in sys.argv

    print(f"LLM Reranker v2 — per-file 1-10 scoring")
    print(f"Model: {OLLAMA_MODEL}  |  Top-{N_RERANK} scored  |  "
          f"{N_CHUNKS_PER_FILE} chunks/file  |  {OLLAMA_TIMEOUT}s timeout")
    print(f"Evaluating on {n} bugs...\n")

    result = evaluate(n_bugs=n, verbose=verbose)

    # Save result
    import os
    os.makedirs("results", exist_ok=True)
    try:
        with open("results/ablation_results.json") as f:
            all_results = json.load(f)
    except Exception:
        all_results = []

    label = result["label"]
    all_results = [r for r in all_results if r.get("label") != label]
    all_results.append(result)
    with open("results/ablation_results.json", "w") as f:
        json.dump(all_results, f, indent=2)
    print(f"\nSaved to results/ablation_results.json")
