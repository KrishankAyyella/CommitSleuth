import json
from rank_bm25 import BM25Okapi

# Load data
with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(line) for line in f]

# Get all unique file paths in the dataset (these are your "documents")
all_files = list(set(b['paths'][0] for b in bugs))

# Tokenize file paths as documents
# e.g. "drivers/acpi/video_detect.c" → ["drivers", "acpi", "video", "detect", "c"]
def tokenize_path(path):
    import re
    return re.split(r'[/._]', path.lower())

tokenized_corpus = [tokenize_path(f) for f in all_files]
bm25 = BM25Okapi(tokenized_corpus)

# For each bug, query BM25 with title + description, get ranked files
def tokenize_query(text):
    return text.lower().split()

hits = {"@1": 0, "@5": 0, "@10": 0}
reciprocal_ranks = []

for bug in bugs:
    query = bug['title'] + " " + bug['description']
    tokens = tokenize_query(query)
    scores = bm25.get_scores(tokens)
    ranked = sorted(zip(all_files, scores), key=lambda x: x[1], reverse=True)
    ranked_files = [f for f, _ in ranked]
    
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
print(f"Recall@1:  {hits['@1']/total*100:.2f}%")
print(f"Recall@5:  {hits['@5']/total*100:.2f}%")
print(f"Recall@10: {hits['@10']/total*100:.2f}%")
print(f"MRR:       {sum(reciprocal_ranks)/total:.4f}")