import json
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import LabelEncoder
from collections import Counter

with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(line) for line in f]

with open("data/patch_db.json") as f:
    patch_db = json.load(f)

subsystem_map = {entry['id']: entry['subsystem'] for entry in patch_db}
subsystem_counts = Counter(subsystem_map.values())
valid_subsystems = {s for s, c in subsystem_counts.items() if c >= 3}
filtered_bugs = [b for b in bugs if subsystem_map[b['id']] in valid_subsystems]

texts = []
for b in filtered_bugs:
    patch_entry = next(e for e in patch_db if e['id'] == b['id'])
    keywords = ' '.join(patch_entry['keywords'])
    text = b['title'] + " " + b['description'] + " " + keywords
    texts.append(text)

labels = [subsystem_map[b['id']] for b in filtered_bugs]
le = LabelEncoder()
y = le.fit_transform(labels)

vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1,2), stop_words='english')
X = vectorizer.fit_transform(texts)

clf = LogisticRegression(max_iter=1000, C=1.0)

skf = StratifiedKFold(n_splits=5)
top1 = top3 = 0
total = 0

for train_idx, test_idx in skf.split(X, y):
    clf.fit(X[train_idx], y[train_idx])
    probs = clf.predict_proba(X[test_idx])
    for i, idx in enumerate(test_idx):
        top3_preds = np.argsort(probs[i])[::-1][:3]
        if y[idx] in top3_preds:
            top3 += 1
        if y[idx] == top3_preds[0]:
            top1 += 1
        total += 1

print(f"Top-1 accuracy: {top1/total*100:.1f}%")
print(f"Top-3 accuracy: {top3/total*100:.1f}%")