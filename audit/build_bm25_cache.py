#!/usr/bin/env python3
"""
Build and cache the content-BM25 index in a compact flat-array format.

A single 160MB pickle was too slow to write inside interactive timeouts, so the
index is stored as three numpy arrays + a term table:

    terms.pkl    term -> position
    offsets.npy  int64[len(terms)+1]   slice bounds into the flat arrays
    idx.npy      int32[total_postings]  document ids
    wt.npy       float32[total_postings] precomputed BM25 weights

Vocabulary pruning (standard IR practice, and it keeps the index small):
    df < 2                 -> dropped (matches a single file; noise)
    df > 20% of documents  -> dropped (near-stopword identifiers, ~zero idf)

Run repeatedly until it prints DONE:
    python3 audit/build_bm25_cache.py
"""
import os, sys, pickle, time, math
from collections import defaultdict
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit import CACHE, K1, B

DOCS  = os.path.join(CACHE, "content_docs.pkl")
STATE = os.path.join(CACHE, "bm25_state2.pkl")
OUT   = os.path.join(CACHE, "cidx")
SHARD = 8000
BUDGET = 30

MIN_DF = 2
MAX_DF_FRAC = 0.20


def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(os.path.join(OUT, "wt.npy")):
        print("DONE (cache exists)")
        return

    docs = pickle.load(open(DOCS, "rb"))
    N = len(docs)

    if os.path.exists(STATE):
        st = pickle.load(open(STATE, "rb"))
        postings = st["postings"]
        i = st["i"]
        dl = st["dl"]
    else:
        postings = defaultdict(list)
        i = 0
        dl = np.array([max(len(d), 1) for d in docs], dtype=np.float64)

    t0 = time.time()
    while i < N and time.time() - t0 < BUDGET:
        hi = min(i + SHARD, N)
        for j in range(i, hi):
            for t in docs[j]:
                postings[t].append(j)
        i = hi

    if i < N:
        pickle.dump({"postings": postings, "i": i, "dl": dl},
                    open(STATE, "wb"), protocol=4)
        print(f"postings {i}/{N} ({i/N*100:.1f}%) - run again")
        return

    # ---- finalize: prune, flatten, save ----
    avgdl = float(dl.mean())
    max_df = int(MAX_DF_FRAC * N)
    kept = [(t, p) for t, p in postings.items() if MIN_DF <= len(p) <= max_df]
    kept.sort(key=lambda kv: kv[0])
    total = sum(len(p) for _, p in kept)
    print(f"terms kept {len(kept)}/{len(postings)}   postings {total}", flush=True)

    term_pos = {}
    offsets = np.zeros(len(kept) + 1, dtype=np.int64)
    flat_idx = np.empty(total, dtype=np.int32)
    flat_wt = np.empty(total, dtype=np.float32)

    pos = 0
    for k, (t, plist) in enumerate(kept):
        term_pos[t] = k
        idx = np.asarray(plist, dtype=np.int64)
        df = len(plist)
        idf = math.log((N - df + 0.5) / (df + 0.5) + 1.0)
        denom = 1.0 + K1 * (1 - B + B * dl[idx] / avgdl)   # tf==1, docs deduped
        w = (idf * (K1 + 1.0) / denom).astype(np.float32)
        flat_idx[pos:pos + df] = idx.astype(np.int32)
        flat_wt[pos:pos + df] = w
        pos += df
        offsets[k + 1] = pos

    np.save(os.path.join(OUT, "offsets.npy"), offsets)
    np.save(os.path.join(OUT, "idx.npy"), flat_idx)
    pickle.dump({"term_pos": term_pos, "N": N}, open(os.path.join(OUT, "terms.pkl"), "wb"), protocol=4)
    np.save(os.path.join(OUT, "wt.npy"), flat_wt)      # written last = completion marker
    if os.path.exists(STATE):
        os.remove(STATE)
    print(f"DONE ({len(kept)} terms, {total} postings)")


if __name__ == "__main__":
    main()
