import json
import chromadb
from sentence_transformers import SentenceTransformer
from collections import defaultdict

model = SentenceTransformer('all-MiniLM-L6-v2')
client = chromadb.PersistentClient(path="data/chroma_db")
collection = client.get_or_create_collection("kernel_files")

def retrieve_files(query, n_chunks=20):
    """Retrieve top files for a query by aggregating chunk scores."""
    query_vector = model.encode(query).tolist()
    results = collection.query(query_embeddings=[query_vector], n_results=n_chunks)
    
    # Aggregate scores by file
    file_scores = defaultdict(float)
    for meta, distance in zip(results['metadatas'][0], results['distances'][0]):
        file_scores[meta['file']] += (1 - distance)  # convert distance to similarity
    
    # Return files ranked by score
    ranked = sorted(file_scores.items(), key=lambda x: x[1], reverse=True)
    return [f for f, _ in ranked]

# Evaluate on all 250 bugs
with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(line) for line in f]

hits = {"@1": 0, "@5": 0, "@10": 0}
reciprocal_ranks = []

for i, bug in enumerate(bugs):
    query = bug['title'] + " " + bug['description']
    ranked_files = retrieve_files(query)
    truth = bug['paths'][0]
    
    if truth in ranked_files[:1]:  hits["@1"] += 1
    if truth in ranked_files[:5]:  hits["@5"] += 1
    if truth in ranked_files[:10]: hits["@10"] += 1
    
    if truth in ranked_files:
        rank = ranked_files.index(truth) + 1
        reciprocal_ranks.append(1 / rank)
    else:
        reciprocal_ranks.append(0)
    
    if (i+1) % 50 == 0:
        print(f"Progress: {i+1}/250")

total = len(bugs)
print(f"\n=== Embedding Retrieval Results ===")
print(f"Recall@1:  {hits['@1']/total*100:.2f}%")
print(f"Recall@5:  {hits['@5']/total*100:.2f}%")
print(f"Recall@10: {hits['@10']/total*100:.2f}%")
print(f"MRR:       {sum(reciprocal_ranks)/total:.4f}")
print(f"\nBM25 baseline: R@1=22.40%, R@5=40.00%, R@10=48.00%, MRR=0.3223")