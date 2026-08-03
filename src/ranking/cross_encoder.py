"""
Cross-encoder reranker — replaces the generative LLM approach.

A cross-encoder takes a (query, document) pair and outputs a relevance
score directly. Unlike bi-encoders (embedding similarity), it performs
full attention across both texts — much higher precision.

Model options (all work with sentence-transformers):
  - cross-encoder/ms-marco-MiniLM-L-6-v2   (fast, general IR)
  - cross-encoder/ms-marco-MiniLM-L-12-v2  (slower, better)
  - jinaai/jina-reranker-v1-tiny-en         (very fast)

For kernel code, the general cross-encoder works surprisingly well because
it's trained to match natural language queries to technical passages.

Usage:
    from src.ranking.cross_encoder import CrossEncoderReranker
    reranker = CrossEncoderReranker()
    ranked = reranker.rerank(bug_report, candidate_files, file_content_cache, top_k=10)
"""

import os
import re

MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"
MAX_PASSAGE_CHARS = 512    # truncate code snippets fed to cross-encoder
MAX_QUERY_CHARS   = 256    # truncate bug report


def _build_passage(filepath: str, content: str) -> str:
    """
    Build a passage string for a file: path header + most relevant content.
    We take the first MAX_PASSAGE_CHARS chars of the file content, which
    typically includes the file header comment and first few functions.
    """
    # Strip includes and blank lines from top for cleaner context
    lines = content.split('\n')
    filtered = [l for l in lines if not l.strip().startswith('#include')]
    clean = '\n'.join(filtered[:30])   # first 30 non-include lines
    return f"File: {filepath}\n{clean[:MAX_PASSAGE_CHARS]}"


class CrossEncoderReranker:
    """
    Reranks candidate files using a cross-encoder model.

    At inference: for each candidate file, scores (bug_report, file_content)
    and returns files sorted by score descending.

    The cross-encoder is ~50ms per pair on CPU (vs 8s/pair for llama3.2).
    For top-10 reranking: ~500ms per bug.
    """

    def __init__(self, model_name: str = MODEL_NAME):
        self.model_name  = model_name
        self._model      = None

    def _load(self):
        if self._model is None:
            from sentence_transformers.cross_encoder import CrossEncoder
            self._model = CrossEncoder(self.model_name)
        return self._model

    def rerank(self, bug_report: str, candidate_files: list,
               file_content_cache: dict, top_k: int = 10) -> list:
        """
        Rerank top_k candidate files using the cross-encoder.

        Args:
            bug_report:         Bug title + description string
            candidate_files:    Ranked list from upstream retriever
            file_content_cache: Dict {filepath: content_string}
            top_k:              Number of candidates to rerank

        Returns:
            Reranked list (top_k reranked + remainder from original order)
        """
        model      = self._load()
        to_rerank  = candidate_files[:top_k]
        query_text = bug_report[:MAX_QUERY_CHARS]

        # Build (query, passage) pairs
        pairs = []
        for fp in to_rerank:
            content = file_content_cache.get(fp, '')
            passage = _build_passage(fp, content)
            pairs.append((query_text, passage))

        # Score all pairs in one batch
        scores = model.predict(pairs)

        # Sort by score descending
        ranked = [fp for fp, _ in sorted(zip(to_rerank, scores),
                                          key=lambda x: x[1], reverse=True)]

        # Append files beyond top_k from original order
        tail = [f for f in candidate_files[top_k:] if f not in ranked]
        return ranked + tail

    def evaluate(self, bugs: list, retrieval_fn, file_content_cache: dict,
                 top_k: int = 10, n_bugs: int = None) -> dict:
        """Evaluate cross-encoder reranking on a list of bugs."""
        import time
        hits = {'@1': 0, '@5': 0, '@10': 0}
        rr   = []
        times = []

        n = n_bugs or len(bugs)
        for i, bug in enumerate(bugs[:n]):
            query = bug['title'] + ' ' + bug['description']
            truth = bug['paths'][0]

            t0         = time.time()
            candidates = retrieval_fn(query)
            reranked   = self.rerank(query, candidates, file_content_cache, top_k)
            times.append(time.time() - t0)

            if truth in reranked[:1]:  hits['@1']  += 1
            if truth in reranked[:5]:  hits['@5']  += 1
            if truth in reranked[:10]: hits['@10'] += 1
            rr.append(1 / (reranked.index(truth) + 1) if truth in reranked else 0)

            if (i + 1) % 10 == 0:
                r1   = hits['@1'] / (i + 1) * 100
                mrr_ = sum(rr) / (i + 1)
                print(f"  [{i+1:3d}/{n}]  R@1={r1:.1f}%  MRR={mrr_:.4f}  "
                      f"avg {sum(times)/len(times):.2f}s/bug")

        total = n
        return {
            'recall@1':  hits['@1']  / total,
            'recall@5':  hits['@5']  / total,
            'recall@10': hits['@10'] / total,
            'mrr':       sum(rr) / total,
            'avg_time':  sum(times) / total,
        }
