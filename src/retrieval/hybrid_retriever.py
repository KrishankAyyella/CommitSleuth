import json
import re
from rank_bm25 import BM25Okapi
import chromadb
from sentence_transformers import SentenceTransformer
from collections import defaultdict

# Load data
with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(line) for line in f]

# Get all unique file paths
all_files = list(set(b['paths'][0] for b in bugs))

# BM25 setup
def tokenize_path(path):
    return re.split(r'[/._]', path.lower())

def tokenize_query(text):
    return text.lower().split()

tokenized_corpus = [tokenize_path(f) for f in all_files]
bm25 = BM25Okapi(tokenized_corpus)

# Embedding setup
model = SentenceTransformer('all-MiniLM-L6-v2')
client = chromadb.PersistentClient(path="data/chroma_db")
collection = client.get_or_create_collection("kernel_files")

def hybrid_retrieve(query, n_chunks=20, alpha=0.5):
    """
    Combine BM25 and embedding scores.
    alpha=0.5 means equal weight to both.
    alpha=1.0 means BM25 only, alpha=0.0 means embeddings only.
    """
    # BM25 scores
    tokens = tokenize_query(query)
    bm25_scores = bm25.get_scores(tokens)
    
    # Normalize BM25 scores to 0-1
    max_bm25 = max(bm25_scores) if max(bm25_scores) > 0 else 1
    bm25_normalized = {all_files[i]: bm25_scores[i]/max_bm25 
                       for i in range(len(all_files))}
    
    # Embedding scores
    query_vector = model.encode(query).tolist()
    results = collection.query(query_embeddings=[query_vector], n_results=n_chunks)
    
    embed_scores = defaultdict(float)
    for meta, distance in zip(results['metadatas'][0], results['distances'][0]):
        embed_scores[meta['file']] += (1 - distance)
    
    # Normalize embedding scores to 0-1
    max_embed = max(embed_scores.values()) if embed_scores else 1
    embed_normalized = {f: s/max_embed for f, s in embed_scores.items()}
    
    # Combine scores
    all_candidate_files = set(bm25_normalized.keys()) | set(embed_normalized.keys())
    combined = {}
    for f in all_candidate_files:
        bm25_s = bm25_normalized.get(f, 0)
        embed_s = embed_normalized.get(f, 0)
        combined[f] = alpha * bm25_s + (1 - alpha) * embed_s
    
    ranked = sorted(combined.items(), key=lambda x: x[1], reverse=True)
    return [f for f, _ in ranked]

def evaluate(alpha=0.5):
    hits = {"@1": 0, "@5": 0, "@10": 0}
    reciprocal_ranks = []

    for bug in bugs:
        query = bug['title'] + " " + bug['description']
        ranked_files = hybrid_retrieve(query, alpha=alpha)
        truth = bug['paths'][0]

        if truth in ranked_files[:1]:  hits["@1"] += 1
        if truth in ranked_files[:5]:  hits["@5"] += 1
        if truth in ranked_files[:10]: hits["@10"] += 1

        if truth in ranked_files:
            rank = ranked_files.index(truth) + 1
            reciprocal_ranks.append(1 / rank)
        else:
            reciprocal_ranks.append(0)

    total = len(bugs)
    print(f"\nalpha={alpha} (BM25 weight)")
    print(f"Recall@1:  {hits['@1']/total*100:.2f}%")
    print(f"Recall@5:  {hits['@5']/total*100:.2f}%")
    print(f"Recall@10: {hits['@10']/total*100:.2f}%")
    print(f"MRR:       {sum(reciprocal_ranks)/total:.4f}")

# Try different alpha values
for alpha in [0.3, 0.5, 0.7, 0.9]:
    evaluate(alpha=alpha)