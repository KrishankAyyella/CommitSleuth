import json
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.preprocessing import LabelEncoder
import numpy as np

with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(line) for line in f]

with open("data/patch_db.json") as f:
    patch_db = json.load(f)

# Build subsystem map
subsystem_map = {entry['id']: entry['subsystem'] for entry in patch_db}

# Keep only subsystems with 3+ bugs
from collections import Counter
subsystem_counts = Counter(subsystem_map.values())
valid_subsystems = {s for s, c in subsystem_counts.items() if c >= 3}

# Filter bugs to valid subsystems
filtered_bugs = [b for b in bugs if subsystem_map[b['id']] in valid_subsystems]
print(f"Bugs with valid subsystems: {len(filtered_bugs)}")
print(f"Valid subsystems: {len(valid_subsystems)}")

# Prepare features and labels
texts = [b['title'] + " " + b['description'] for b in filtered_bugs]
labels = [subsystem_map[b['id']] for b in filtered_bugs]

# Encode labels
le = LabelEncoder()
y = le.fit_transform(labels)

# TF-IDF features
vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1,2), stop_words='english')
X = vectorizer.fit_transform(texts)

# Train classifier
clf = LogisticRegression(max_iter=1000, C=1.0)

# Cross validation
scores = cross_val_score(clf, X, y, cv=5, scoring='accuracy')
print(f"\nCross-validation accuracy: {scores.mean()*100:.1f}% (+/- {scores.std()*100:.1f}%)")

# Train on full data
clf.fit(X, y)

def predict_subsystem(bug_report, top_k=3):
    """Predict top-k most likely subsystems for a bug report."""
    X_query = vectorizer.transform([bug_report])
    probs = clf.predict_proba(X_query)[0]
    top_indices = np.argsort(probs)[::-1][:top_k]
    return [(le.classes_[i], probs[i]) for i in top_indices]

# Test on a few examples
print("\n=== Sample Predictions ===")
for bug in bugs[:5]:
    query = bug['title'] + " " + bug['description']
    truth = subsystem_map[bug['id']]
    predictions = predict_subsystem(query)
    print(f"\nTrue: {truth}")
    print(f"Predicted: {predictions[0][0]} ({predictions[0][1]*100:.1f}%)")
    print(f"Top 3: {[(s, f'{p*100:.1f}%') for s,p in predictions]}")