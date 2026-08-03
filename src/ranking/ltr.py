"""
Learning-to-Rank (LTR) model for CrashLocator.

Trains a pointwise ranker (LightGBM or Logistic Regression fallback)
that takes a feature vector for each (bug, candidate_file) pair and
outputs a relevance score.

Features per (bug, file) pair:
  1.  bm25_path_score       — normalized BM25 score over path tokens
  2.  bm25_content_score    — normalized BM25 score over file content tokens
  3.  embed_score           — embedding cosine similarity (from ChromaDB)
  4.  component_match       — 1.0 if file prefix matches Component field
  5.  call_trace_match      — fraction of call trace funcs found in file
  6.  mentioned_path_match  — 1.0 if file explicitly mentioned in description
  7.  subsystem_clf_match   — 1.0 if subsystem classifier predicts this file's subsystem
  8.  path_depth            — number of path components (deeper = more specific)
  9.  is_driver             — 1.0 if path starts with "drivers/"
  10. is_fs                 — 1.0 if path starts with "fs/"

Training:
  - For each bug, correct file = positive (label=1), all others = negative (label=0)
  - Evaluated with leave-one-out or 5-fold CV on the 250 bugs
  - Uses LightGBM LambdaRank if available, else LightGBM binary, else LogReg

Usage:
    from src.ranking.ltr import LTRRanker
    ltr = LTRRanker(retrieval_fn, feature_fns)
    ltr.fit(bugs)
    ranked = ltr.rank(bug, candidate_files)
"""

import numpy as np
import os
import pickle
from typing import Callable

LTR_CACHE = "data/ltr_model.pkl"


def build_feature_vector(filepath: str,
                         bm25_path_scores: dict,
                         bm25_content_scores: dict,
                         embed_scores: dict,
                         query_features: dict,
                         file_content_cache: dict,
                         clf_predicted_subsystems: list) -> np.ndarray:
    """
    Build feature vector for a single (bug, candidate_file) pair.

    Args:
        filepath:                  Candidate file path
        bm25_path_scores:          Dict {filepath: normalized_score}
        bm25_content_scores:       Dict {filepath: normalized_score}
        embed_scores:              Dict {filepath: normalized_score}
        query_features:            Output of extract_features(bug)
        file_content_cache:        Dict {filepath: content_string}
        clf_predicted_subsystems:  List of predicted subsystem strings
    """
    from src.features.query_features import (
        component_match_score, call_trace_match_score, mentioned_path_score
    )

    content = file_content_cache.get(filepath, '')

    # Core retrieval scores (all normalized 0-1)
    f1 = bm25_path_scores.get(filepath, 0.0)
    f2 = bm25_content_scores.get(filepath, 0.0)
    f3 = embed_scores.get(filepath, 0.0)

    # Structured feature signals
    f4 = component_match_score(filepath, query_features['component_paths'])
    f5 = call_trace_match_score(filepath, content, query_features['call_trace_funcs'])
    f6 = mentioned_path_score(filepath, query_features['mentioned_paths'])

    # Subsystem classifier match
    parts = filepath.split('/')
    file_subsystem = parts[1] if len(parts) >= 2 and parts[0] == 'drivers' else parts[0]
    f7 = 1.0 if file_subsystem in clf_predicted_subsystems else 0.0

    # File structure features
    f8  = min(len(parts) / 6.0, 1.0)          # path depth, normalized
    f9  = 1.0 if filepath.startswith('drivers/') else 0.0
    f10 = 1.0 if filepath.startswith('fs/') else 0.0

    # Interaction features
    f11 = f1 * f4   # bm25_path × component_match
    f12 = f3 * f7   # embed × subsystem_clf
    f13 = max(f4, f5, f6)  # best structured signal

    return np.array([f1, f2, f3, f4, f5, f6, f7, f8, f9, f10, f11, f12, f13],
                    dtype=np.float32)

FEATURE_NAMES = [
    'bm25_path', 'bm25_content', 'embed_score',
    'component_match', 'call_trace_match', 'mentioned_path',
    'subsystem_clf_match', 'path_depth', 'is_driver', 'is_fs',
    'bm25_path_x_component', 'embed_x_subsystem', 'best_structured'
]


class LTRRanker:
    """
    Pointwise LTR ranker.

    The ranker is trained on feature vectors of (bug, file) pairs,
    with label=1 for the ground-truth file and label=0 for all others.
    At inference, all candidate files are scored and ranked.
    """

    def __init__(self):
        self.model = None
        self.model_type = None

    def _get_model(self):
        """Return best available model."""
        try:
            import lightgbm as lgb
            model = lgb.LGBMClassifier(
                n_estimators=200,
                learning_rate=0.05,
                max_depth=4,
                num_leaves=15,
                min_child_samples=3,
                class_weight='balanced',
                random_state=42,
                verbose=-1
            )
            self.model_type = 'lightgbm'
            return model
        except ImportError:
            pass

        from sklearn.linear_model import LogisticRegression
        self.model_type = 'logreg'
        return LogisticRegression(
            C=1.0, max_iter=1000,
            class_weight='balanced',
            solver='lbfgs'
        )

    def fit(self, X: np.ndarray, y: np.ndarray):
        """Train on feature matrix X and binary labels y."""
        self.model = self._get_model()
        self.model.fit(X, y)
        print(f"  LTR model trained: {self.model_type} on {X.shape[0]} samples, "
              f"{X.shape[1]} features, {y.sum():.0f} positives")

    def predict_scores(self, X: np.ndarray) -> np.ndarray:
        """Return probability of positive class for each row."""
        if hasattr(self.model, 'predict_proba'):
            return self.model.predict_proba(X)[:, 1]
        return self.model.decision_function(X)

    def save(self, path: str = LTR_CACHE):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump({'model': self.model, 'type': self.model_type}, f)

    def load(self, path: str = LTR_CACHE) -> bool:
        if not os.path.exists(path):
            return False
        with open(path, 'rb') as f:
            data = pickle.load(f)
        self.model      = data['model']
        self.model_type = data['type']
        return True

    def feature_importance(self) -> dict:
        """Return feature importances if available."""
        if self.model_type == 'lightgbm':
            imps = self.model.feature_importances_
        elif hasattr(self.model, 'coef_'):
            imps = np.abs(self.model.coef_[0])
        else:
            return {}
        return dict(sorted(zip(FEATURE_NAMES, imps),
                            key=lambda x: x[1], reverse=True))
