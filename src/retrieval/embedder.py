"""
embedder.py — Build/update ChromaDB vector index for kernel source
==================================================================
Indexes ALL available .c/.h files under data/linux/ (not just drivers/).
After running expand_kernel_source.sh to add more sparse-checkout dirs,
re-run this or rebuild_chromadb.py to update the index.

Usage:
    python3 -m src.retrieval.embedder               # index everything present
    python3 -m src.retrieval.embedder --gt-only     # only 205 gt files
    python3 -m src.retrieval.embedder --clear       # wipe + rebuild
"""

import os
import sys
import json
from sentence_transformers import SentenceTransformer
import chromadb

# ── Config ─────────────────────────────────────────────────────────────────
LINUX_DIR   = "data/linux"
CHROMA_DIR  = "data/chroma_db"
COLLECTION  = "kernel_files"
CHUNK_LINES = 50
BATCH_SIZE  = 200
MODEL_NAME  = "all-MiniLM-L6-v2"

# Directories to skip when walking the kernel tree
SKIP_DIRS = {
    '.git', 'tools', 'Documentation', 'scripts',
    'samples', 'usr', 'virt',
}

# ── Load model and DB ──────────────────────────────────────────────────────
model      = SentenceTransformer(MODEL_NAME)
client     = chromadb.PersistentClient(path=CHROMA_DIR)
collection = client.get_or_create_collection(COLLECTION)


def chunk_file(filepath: str, content: str, chunk_size: int = CHUNK_LINES):
    """Split a file into overlapping chunks of `chunk_size` lines."""
    lines  = content.split('\n')
    chunks = []
    for i in range(0, len(lines), chunk_size):
        text = '\n'.join(lines[i:i+chunk_size])
        if text.strip():
            chunks.append({
                "text":       text,
                "file":       filepath,
                "start_line": i,
            })
    return chunks


def walk_all_dirs(root: str = LINUX_DIR, extensions=('.c', '.h')):
    """
    Walk ALL subdirectories of `root` (respecting SKIP_DIRS).
    Returns sorted list of relative paths.
    """
    result = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs
                         if d not in SKIP_DIRS and not d.startswith('.'))
        for fname in files:
            if fname.endswith(extensions):
                fpath    = os.path.join(dirpath, fname)
                rel_path = os.path.relpath(fpath, root)
                result.append(rel_path)
    return sorted(result)


def index_kernel_files(
    kernel_path: str = LINUX_DIR,
    target_files=None,
    clear: bool = False,
    extensions=('.c', '.h'),
):
    """
    Walk kernel source and index all found files.

    Args:
        kernel_path:  Root of kernel source tree.
        target_files: If given, only index these relative paths (still skips
                      those not present on disk).
        clear:        If True, wipe existing collection before indexing.
        extensions:   File extensions to index.
    """
    global collection

    if clear:
        try:
            client.delete_collection(COLLECTION)
            print("  Cleared existing ChromaDB collection.")
        except Exception:
            pass
        collection = client.get_or_create_collection(COLLECTION)

    if target_files is None:
        files = walk_all_dirs(kernel_path, extensions)
        print(f"  Walking {kernel_path}  →  {len(files)} .c/.h files found")
    else:
        files = [f for f in target_files
                 if os.path.exists(os.path.join(kernel_path, f))]
        print(f"  Target-file mode: {len(files)}/{len(target_files)} files present")

    total        = 0
    chunk_id_ctr = collection.count()
    batch_texts  = []
    batch_ids    = []
    batch_metas  = []

    for idx, fp in enumerate(files):
        fpath = os.path.join(kernel_path, fp)
        try:
            with open(fpath, 'r', errors='ignore') as f:
                content = f.read()
        except Exception:
            continue

        if not content.strip():
            continue

        for ch in chunk_file(fp, content):
            batch_texts.append(ch['text'])
            batch_ids.append(str(chunk_id_ctr))
            batch_metas.append({"file": fp, "start_line": ch['start_line']})
            chunk_id_ctr += 1

            if len(batch_texts) >= BATCH_SIZE:
                embeddings = model.encode(batch_texts).tolist()
                collection.add(
                    embeddings=embeddings,
                    documents=batch_texts,
                    ids=batch_ids,
                    metadatas=batch_metas,
                )
                total += len(batch_texts)
                batch_texts, batch_ids, batch_metas = [], [], []

        if (idx + 1) % 500 == 0:
            print(f"  {idx+1}/{len(files)} files processed  "
                  f"({total} chunks indexed)")

    # Final batch
    if batch_texts:
        embeddings = model.encode(batch_texts).tolist()
        collection.add(
            embeddings=embeddings,
            documents=batch_texts,
            ids=batch_ids,
            metadatas=batch_metas,
        )
        total += len(batch_texts)

    print(f"\nDone. Total chunks in collection: {collection.count()}")

    # Report subsystem coverage
    present_dirs = [d for d in
                    ['drivers', 'fs', 'mm', 'net', 'arch', 'kernel',
                     'include', 'block', 'lib', 'security']
                    if os.path.isdir(os.path.join(kernel_path, d))]
    if present_dirs:
        print("Indexed subsystems:", " ".join(present_dirs))

    return collection.count()


if __name__ == "__main__":
    clear    = "--clear"   in sys.argv
    gt_only  = "--gt-only" in sys.argv

    if gt_only:
        with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
            bugs = [json.loads(l) for l in f]
        target = sorted(set(b['paths'][0] for b in bugs))
        print(f"GT-only mode: targeting {len(target)} ground-truth files")
        index_kernel_files(target_files=target, clear=clear)
    else:
        print("Indexing all available kernel source under data/linux/")
        index_kernel_files(clear=clear)
