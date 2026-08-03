#!/bin/bash
# CrashLocator — one-shot setup
# Run from project root: bash setup.sh

set -e
echo "======================================"
echo " CrashLocator Setup"
echo "======================================"

echo ""
echo "[1/4] Installing Python dependencies..."
pip3 install -q --break-system-packages lightgbm 2>/dev/null || \
    pip3 install -q lightgbm 2>/dev/null || \
    echo "  ⚠️  lightgbm install failed — will fall back to LogReg (still works)"

# Try to install code-specific embedding model (optional)
echo ""
echo "[2/4] Checking for code-specific embedding model..."
python3 -c "
from sentence_transformers import SentenceTransformer
try:
    m = SentenceTransformer('jinaai/jina-embeddings-v2-base-code', trust_remote_code=True)
    print('  ✅ jina-embeddings-v2-base-code available')
except Exception as e:
    print(f'  ⚠️  Could not load Jina code model: {e}')
    print('  Falling back to all-MiniLM-L6-v2')
"

echo ""
echo "[3/4] Building content-BM25 index (one-time, ~30s)..."
python3 -c "
import json
from src.retrieval.content_bm25 import ContentBM25
with open('data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl') as f:
    bugs = [json.loads(l) for l in f]
target_files = sorted(set(b['paths'][0] for b in bugs))
cbm25 = ContentBM25()
cbm25.build(target_files=target_files)
"

echo ""
echo "[4/4] Verifying setup..."
python3 -c "
import rank_bm25, chromadb, sklearn, numpy
print('  ✅ All dependencies OK')
import chromadb
client = chromadb.PersistentClient(path='data/chroma_db')
col = client.get_or_create_collection('kernel_files')
print(f'  ✅ ChromaDB has {col.count()} chunks indexed')
import os
print(f'  ✅ Content-BM25 cache:', 'FOUND' if os.path.exists('data/content_bm25.pkl') else 'MISSING')
"

echo ""
echo "======================================"
echo " Setup complete! Run: python3 eval_all.py"
echo "======================================"
