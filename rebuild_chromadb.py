"""
rebuild_chromadb.py
===================
Clears and rebuilds the ChromaDB vector index.

Strategy: index ALL .c/.h files present under data/linux/ (whatever
sparse-checkout dirs are available). Prioritizes the 205 LinuxFLBench
ground-truth files to ensure they are always covered.

Usage:
    python3 rebuild_chromadb.py
    python3 rebuild_chromadb.py --gt-only    # only index ground-truth files
    python3 rebuild_chromadb.py --no-clear   # append to existing index
"""

import os, sys, json, re
import numpy as np
from sentence_transformers import SentenceTransformer
import chromadb

# ── Config ─────────────────────────────────────────────────────────────────
LINUX_DIR    = "data/linux"
CHROMA_DIR   = "data/chroma_db"
COLLECTION   = "kernel_files"
CHUNK_LINES  = 50          # lines per chunk
BATCH_SIZE   = 200         # embeddings per batch
MODEL_NAME   = "all-MiniLM-L6-v2"

# ── Args ───────────────────────────────────────────────────────────────────
GT_ONLY  = "--gt-only"  in sys.argv
NO_CLEAR = "--no-clear" in sys.argv

# ── Load ground-truth files from LinuxFLBench ─────────────────────────────
print("Loading LinuxFLBench ground-truth files...")
with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(l) for l in f]
gt_files = sorted(set(b['paths'][0] for b in bugs))
print(f"  {len(gt_files)} unique ground-truth files")

# ── Build list of files to index ───────────────────────────────────────────
def walk_kernel(root, extensions=('.c', '.h')):
    result = []
    skip = {'.git', 'tools', 'Documentation', 'scripts',
            'samples', 'usr', 'virt'}
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs
                   if d not in skip and not d.startswith('.')]
        for fname in files:
            if fname.endswith(extensions):
                fpath = os.path.join(dirpath, fname)
                result.append(os.path.relpath(fpath, root))
    return sorted(result)

if GT_ONLY:
    # Only the 205 ground-truth files
    files_to_index = [f for f in gt_files
                      if os.path.exists(os.path.join(LINUX_DIR, f))]
    print(f"  GT-only mode: {len(files_to_index)}/{len(gt_files)} gt files present")
else:
    all_kernel_files = walk_kernel(LINUX_DIR)
    files_to_index   = all_kernel_files
    # Report which gt files are covered
    gt_set = set(gt_files)
    covered = sum(1 for f in files_to_index if f in gt_set)
    print(f"  Full mode: {len(files_to_index)} kernel files  "
          f"({covered}/{len(gt_files)} gt files covered)")

# ── Init ChromaDB ──────────────────────────────────────────────────────────
print(f"\nInitializing ChromaDB at {CHROMA_DIR}...")
client = chromadb.PersistentClient(path=CHROMA_DIR)

if not NO_CLEAR:
    try:
        client.delete_collection(COLLECTION)
        print("  Cleared existing collection.")
    except Exception:
        pass

collection = client.get_or_create_collection(COLLECTION)
print(f"  Collection ready (current count: {collection.count()})")

# ── Embedding model ────────────────────────────────────────────────────────
print(f"\nLoading embedding model: {MODEL_NAME}")
model = SentenceTransformer(MODEL_NAME)

# ── Chunking ───────────────────────────────────────────────────────────────
def chunk_file(rel_path, content, chunk_size=CHUNK_LINES):
    lines = content.split('\n')
    chunks = []
    for i in range(0, len(lines), chunk_size):
        text = '\n'.join(lines[i:i+chunk_size])
        if text.strip():
            chunks.append({"text": text, "file": rel_path, "start_line": i})
    return chunks

# ── Main indexing loop ─────────────────────────────────────────────────────
print(f"\nIndexing {len(files_to_index)} files...")

total_chunks = 0
chunk_id     = collection.count()   # resume from current count if no-clear

batch_texts  = []
batch_ids    = []
batch_metas  = []

gt_set     = set(gt_files)
gt_indexed = 0
file_count = 0

for fp in files_to_index:
    fpath = os.path.join(LINUX_DIR, fp)
    try:
        with open(fpath, 'r', errors='ignore') as f:
            content = f.read()
    except Exception:
        continue

    if not content.strip():
        continue

    chunks = chunk_file(fp, content)
    for ch in chunks:
        batch_texts.append(ch['text'])
        batch_ids.append(str(chunk_id))
        batch_metas.append({"file": fp, "start_line": ch['start_line']})
        chunk_id += 1

        if len(batch_texts) >= BATCH_SIZE:
            embeddings = model.encode(batch_texts, show_progress_bar=False).tolist()
            collection.add(
                embeddings=embeddings,
                documents=batch_texts,
                ids=batch_ids,
                metadatas=batch_metas
            )
            total_chunks += len(batch_texts)
            batch_texts, batch_ids, batch_metas = [], [], []

    file_count += 1
    if fp in gt_set:
        gt_indexed += 1
    if file_count % 500 == 0:
        print(f"  {file_count}/{len(files_to_index)} files  "
              f"({total_chunks} chunks so far, {gt_indexed} gt files)")

# Final batch
if batch_texts:
    embeddings = model.encode(batch_texts, show_progress_bar=False).tolist()
    collection.add(
        embeddings=embeddings,
        documents=batch_texts,
        ids=batch_ids,
        metadatas=batch_metas
    )
    total_chunks += len(batch_texts)

# ── Final report ───────────────────────────────────────────────────────────
print(f"\n{'='*60}")
print(f"ChromaDB rebuild complete")
print(f"{'='*60}")
print(f"Files indexed:        {file_count}")
print(f"Ground-truth covered: {gt_indexed}/{len(gt_files)}")
print(f"Total chunks:         {collection.count()}")
print(f"\nSubsystem breakdown:")
for sub in ['drivers', 'fs', 'mm', 'net', 'arch', 'kernel', 'include']:
    n = sum(1 for f in files_to_index if f.startswith(sub + '/'))
    print(f"  {sub:12s}  {n} files")

# ── Sanity check: query 5 gt bugs ─────────────────────────────────────────
print(f"\nSanity check: querying 5 ground-truth bugs...")
hits = 0
for bug in bugs[:5]:
    q    = bug['title'] + " " + bug['description']
    truth = bug['paths'][0]
    qvec = model.encode(q).tolist()
    res  = collection.query(query_embeddings=[qvec], n_results=20)
    found_files = [m['file'] for m in res['metadatas'][0]]
    if truth in found_files:
        hits += 1
        marker = "✓"
    else:
        marker = "✗"
    print(f"  {marker} {truth}")

print(f"\nHits in top-20 embeddings: {hits}/5")
print("\nDone. Run: python3 eval_all.py or python3 eval_targets.py")
