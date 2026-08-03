#!/bin/bash
# Run from the project root directory (where data/ and src/ live)
# Usage:
#   bash run_reranker.sh          # test on 50 bugs
#   bash run_reranker.sh 250      # run on all 250 bugs

N=${1:-50}

echo "======================================"
echo " CrashLocator — LLM Reranker"
echo "======================================"
echo ""

# Step 1: Check Ollama
echo "[1/3] Checking Ollama..."
if ! curl -s http://localhost:11434/api/tags &>/dev/null; then
    echo "  ⚠️  Ollama server not running. Starting it in background..."
    ollama serve &>/dev/null &
    sleep 4
fi

MODELS=$(curl -s http://localhost:11434/api/tags | python3 -c "import json,sys; print('\n'.join(m['name'] for m in json.load(sys.stdin)['models']))" 2>/dev/null)
echo "  Available models:"
echo "$MODELS" | sed 's/^/    /'

if echo "$MODELS" | grep -q "llama3.2"; then
    echo "  ✅ llama3.2 is ready (fast 3B model)"
elif echo "$MODELS" | grep -q "llama3.1"; then
    echo "  ⚠️  llama3.2 not found, falling back to llama3.1..."
    sed -i '' 's/OLLAMA_MODEL = "llama3.2"/OLLAMA_MODEL = "llama3.1"/' src/llm/reranker.py
    echo "  ✅ Switched to llama3.1"
else
    echo "  ❌ No llama model found. Run: ollama pull llama3.2"
    exit 1
fi

echo ""
echo "[2/3] Running hybrid baseline for comparison..."
python3 -c "
import json, re
from collections import defaultdict
from rank_bm25 import BM25Okapi
import chromadb
from sentence_transformers import SentenceTransformer

with open('data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl') as f:
    bugs = [json.loads(line) for line in f]

all_files = list(set(b['paths'][0] for b in bugs))

def tokenize_path(path): return re.split(r'[/._]', path.lower())
def tokenize_query(text): return text.lower().split()

bm25 = BM25Okapi([tokenize_path(f) for f in all_files])
model = SentenceTransformer('all-MiniLM-L6-v2')
client = chromadb.PersistentClient(path='data/chroma_db')
collection = client.get_or_create_collection('kernel_files')

def hybrid_retrieve(query, alpha=0.9, n_chunks=20):
    bm25_scores = bm25.get_scores(tokenize_query(query))
    max_bm25 = max(bm25_scores) if max(bm25_scores) > 0 else 1
    bm25_norm = {all_files[i]: bm25_scores[i]/max_bm25 for i in range(len(all_files))}
    results = collection.query(query_embeddings=[model.encode(query).tolist()], n_results=n_chunks)
    embed_scores = defaultdict(float)
    for meta, dist in zip(results['metadatas'][0], results['distances'][0]):
        embed_scores[meta['file']] += (1 - dist)
    max_embed = max(embed_scores.values()) if embed_scores else 1
    embed_norm = {f: s/max_embed for f, s in embed_scores.items()}
    all_c = set(bm25_norm) | set(embed_norm)
    combined = {f: 0.9*bm25_norm.get(f,0) + 0.1*embed_norm.get(f,0) for f in all_c}
    return [f for f,_ in sorted(combined.items(), key=lambda x: x[1], reverse=True)]

hits = {'@1':0,'@5':0,'@10':0}; rr = []
for bug in bugs:
    ranked = hybrid_retrieve(bug['title']+' '+bug['description'])
    truth = bug['paths'][0]
    if truth in ranked[:1]: hits['@1']+=1
    if truth in ranked[:5]: hits['@5']+=1
    if truth in ranked[:10]: hits['@10']+=1
    rr.append(1/(ranked.index(truth)+1) if truth in ranked else 0)

t = len(bugs)
print(f'Hybrid baseline (all 250):  R@1={hits[\"@1\"]/t*100:.2f}%  R@5={hits[\"@5\"]/t*100:.2f}%  R@10={hits[\"@10\"]/t*100:.2f}%  MRR={sum(rr)/t:.4f}')
"

echo ""
echo "[3/3] Running LLM reranker on $N bugs..."
python3 -m src.llm.reranker $N

echo ""
echo "======================================"
echo " Done!"
echo "======================================"
