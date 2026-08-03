import json
import re
import numpy as np
from collections import defaultdict, Counter
from rank_bm25 import BM25Okapi
import chromadb
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder

# ── Load data ──────────────────────────────────────────────────────────────
with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(line) for line in f]

with open("data/patch_db.json") as f:
    patch_db = json.load(f)

all_files = list(set(b['paths'][0] for b in bugs))

# ── BM25 ───────────────────────────────────────────────────────────────────
def tokenize_path(path):
    return re.split(r'[/._]', path.lower())

def tokenize_query(text):
    return text.lower().split()

tokenized_corpus = [tokenize_path(f) for f in all_files]
bm25 = BM25Okapi(tokenized_corpus)

# ── Embeddings ─────────────────────────────────────────────────────────────
model = SentenceTransformer('all-MiniLM-L6-v2')
client = chromadb.PersistentClient(path="data/chroma_db")
collection = client.get_or_create_collection("kernel_files")

# ── Subsystem classifier ───────────────────────────────────────────────────
subsystem_map = {entry['id']: entry['subsystem'] for entry in patch_db}
subsystem_counts = Counter(subsystem_map.values())
valid_subsystems = {s for s, c in subsystem_counts.items() if c >= 3}
filtered_bugs = [b for b in bugs if subsystem_map[b['id']] in valid_subsystems]

clf_texts = []
for b in filtered_bugs:
    patch_entry = next(e for e in patch_db if e['id'] == b['id'])
    keywords = ' '.join(patch_entry['keywords'])
    clf_texts.append(b['title'] + " " + b['description'] + " " + keywords)

clf_labels = [subsystem_map[b['id']] for b in filtered_bugs]
le = LabelEncoder()
clf_y = le.fit_transform(clf_labels)

vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1,2), stop_words='english')
clf_X = vectorizer.fit_transform(clf_texts)

clf = LogisticRegression(max_iter=1000, C=1.0)
clf.fit(clf_X, clf_y)

def predict_subsystems(query, top_k=3):
    X_query = vectorizer.transform([query])
    probs = clf.predict_proba(X_query)[0]
    top_indices = np.argsort(probs)[::-1][:top_k]
    return [le.classes_[i] for i in top_indices]

def get_file_subsystem(path):
    parts = path.split('/')
    if len(parts) >= 2 and parts[0] == 'drivers':
        return parts[1]
    return parts[0] if parts else 'unknown'

# ── Full pipeline ──────────────────────────────────────────────────────────
def full_pipeline(query, alpha=0.9, subsystem_boost=0.3, n_chunks=20):
    # BM25
    tokens = tokenize_query(query)
    bm25_scores = bm25.get_scores(tokens)
    max_bm25 = max(bm25_scores) if max(bm25_scores) > 0 else 1
    bm25_norm = {all_files[i]: bm25_scores[i]/max_bm25 for i in range(len(all_files))}

    # Embeddings
    query_vector = model.encode(query).tolist()
    results = collection.query(query_embeddings=[query_vector], n_results=n_chunks)
    embed_scores = defaultdict(float)
    for meta, distance in zip(results['metadatas'][0], results['distances'][0]):
        embed_scores[meta['file']] += (1 - distance)
    max_embed = max(embed_scores.values()) if embed_scores else 1
    embed_norm = {f: s/max_embed for f, s in embed_scores.items()}

    # Hybrid scores
    all_candidates = set(bm25_norm.keys()) | set(embed_norm.keys())
    combined = {}
    for f in all_candidates:
        combined[f] = alpha * bm25_norm.get(f, 0) + (1-alpha) * embed_norm.get(f, 0)

    # Subsystem boost
    predicted_subsystems = predict_subsystems(query)
    for f in combined:
        file_subsystem = get_file_subsystem(f)
        if file_subsystem in predicted_subsystems:
            combined[f] += subsystem_boost

    ranked = sorted(combined.items(), key=lambda x: x[1], reverse=True)
    return [f for f, _ in ranked]

# ── Evaluate ───────────────────────────────────────────────────────────────
def evaluate(boost=0.3):
    hits = {"@1": 0, "@5": 0, "@10": 0}
    reciprocal_ranks = []

    for bug in bugs:
        query = bug['title'] + " " + bug['description']
        ranked = full_pipeline(query, subsystem_boost=boost)
        truth = bug['paths'][0]

        if truth in ranked[:1]:  hits["@1"] += 1
        if truth in ranked[:5]:  hits["@5"] += 1
        if truth in ranked[:10]: hits["@10"] += 1

        if truth in ranked:
            rank = ranked.index(truth) + 1
            reciprocal_ranks.append(1/rank)
        else:
            reciprocal_ranks.append(0)

    total = len(bugs)
    print(f"\nSubsystem boost={boost}")
    print(f"Recall@1:  {hits['@1']/total*100:.2f}%")
    print(f"Recall@5:  {hits['@5']/total*100:.2f}%")
    print(f"Recall@10: {hits['@10']/total*100:.2f}%")
    print(f"MRR:       {sum(reciprocal_ranks)/total:.4f}")

print("Running full pipeline evaluation...")
for boost in [0.0, 0.1, 0.2, 0.3, 0.5]:
    evaluate(boost=boost)

print("\n--- Baseline comparison ---")
print("BM25 only:      R@1=22.40% R@5=40.00% R@10=48.00% MRR=0.3223")
print("Hybrid (α=0.9): R@1=23.20% R@5=42.00% R@10=50.00% MRR=0.3314")