#!/usr/bin/env python3
"""
Resumable builder for the content-BM25 index.

Reading 55k kernel files exceeds a single interactive timeout, so this writes
partial progress and can be re-run until complete.

Run repeatedly until it prints DONE:
    python3 audit/build_content_cache.py
"""
import os, re, sys, pickle, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit import load_candidates, KERNEL, CACHE, STOP

PART = os.path.join(CACHE, "content_docs.part.pkl")
FINAL = os.path.join(CACHE, "content_docs.pkl")
MAX_BYTES = 60_000
MAX_TOKS = 300
BUDGET_S = 35

ident = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")


def main():
    files = load_candidates()
    if os.path.exists(FINAL):
        print("DONE (final cache already exists)")
        return
    docs = pickle.load(open(PART, "rb")) if os.path.exists(PART) else []
    start = len(docs)
    t0 = time.time()
    i = start
    while i < len(files) and time.time() - t0 < BUDGET_S:
        try:
            with open(os.path.join(KERNEL, files[i]), "rb") as fh:
                raw = fh.read(MAX_BYTES).decode("utf-8", "ignore")
        except Exception:
            docs.append([])
            i += 1
            continue
        seen, toks = set(), []
        for m in ident.finditer(raw.lower()):
            w = m.group(0)
            if w not in seen and w not in STOP:
                seen.add(w)
                toks.append(w)
                if len(toks) >= MAX_TOKS:
                    break
        docs.append(toks)
        i += 1
    pickle.dump(docs, open(PART, "wb"))
    if len(docs) >= len(files):
        os.replace(PART, FINAL)
        print(f"DONE  ({len(docs)} docs)")
    else:
        print(f"progress {len(docs)}/{len(files)}  ({len(docs)/len(files)*100:.1f}%) "
              f"- run again")


if __name__ == "__main__":
    main()
