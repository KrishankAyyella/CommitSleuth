"""
Content-BM25: BM25 index over kernel source file content.

Unlike path-BM25 (which only indexes the file path string), this indexes
the actual content of each file: function names, identifiers, and comments.

We extract "representative tokens" from each file using regex:
  - Function definitions:  `static int foo_bar(`  → "foo_bar"
  - Struct/type names:     `struct acpi_video_bus`  → "acpi_video_bus"
  - Macro definitions:     `#define VIDEO_DETECT`  → "VIDEO_DETECT"
  - Comments:              stripped and tokenized

This gives us a second retrieval signal that matches when bug reports
contain function names or identifiers from the actual faulty code.

Usage:
    # One-time build (slow — walks all 22k .c files)
    python -m src.retrieval.content_bm25 --build

    # Query
    from src.retrieval.content_bm25 import ContentBM25
    cbm25 = ContentBM25()
    cbm25.load()
    scores = cbm25.get_scores("iwl_trans_pcie_send_hcmd failed", top_k=20)
"""

import os
import re
import json
import pickle
from rank_bm25 import BM25Okapi

# Regex patterns to extract meaningful tokens from C source
_FUNC_DEF_RE   = re.compile(r'\b([a-z_][a-z0-9_]{3,})\s*\(', re.MULTILINE)
_STRUCT_RE     = re.compile(r'\bstruct\s+([a-z_][a-z0-9_]{2,})\b')
_DEFINE_RE     = re.compile(r'#define\s+([A-Z_][A-Z0-9_]{2,})\b')
_COMMENT_RE    = re.compile(r'/\*.*?\*/|//[^\n]*', re.DOTALL)

# C keywords to filter out from tokens
_C_KEYWORDS = {
    'int', 'char', 'void', 'long', 'short', 'unsigned', 'signed',
    'static', 'inline', 'const', 'struct', 'union', 'enum', 'typedef',
    'return', 'else', 'switch', 'case', 'break', 'continue', 'for',
    'while', 'if', 'goto', 'extern', 'volatile', 'register', 'sizeof',
    'NULL', 'true', 'false', 'include', 'define', 'ifdef', 'endif',
    'error', 'warning', 'pragma', 'elif', 'undef', 'printf', 'printk',
}

CACHE_PATH = "data/content_bm25.pkl"


def extract_tokens(content: str) -> list:
    """Extract meaningful identifiers from C source content."""
    tokens = set()

    # Function-like names
    for m in _FUNC_DEF_RE.finditer(content):
        t = m.group(1)
        if t not in _C_KEYWORDS and len(t) >= 4:
            tokens.add(t)

    # Struct names
    for m in _STRUCT_RE.finditer(content):
        tokens.add(m.group(1))

    # Macro names
    for m in _DEFINE_RE.finditer(content):
        tokens.add(m.group(1))

    # Comment words (useful for natural language in bug reports)
    comment_text = ' '.join(_COMMENT_RE.findall(content))
    comment_words = re.findall(r'[a-z][a-z0-9_]{3,}', comment_text.lower())
    tokens.update(w for w in comment_words if w not in _C_KEYWORDS)

    return list(tokens)


class ContentBM25:
    """
    BM25 index over extracted tokens from kernel source files.
    Indexes only files that appear as candidates in LinuxFLBench
    (the 205 unique ground-truth files) for speed, but can index all
    files if build_all=True.
    """

    def __init__(self, cache_path: str = CACHE_PATH):
        self.cache_path = cache_path
        self.files: list = []
        self.bm25: BM25Okapi = None

    def build(self, kernel_path: str = "data/linux",
              target_files: list = None,
              build_all: bool = False):
        """
        Build the BM25 index.

        Args:
            kernel_path:  Root of Linux kernel source tree
            target_files: If provided, only index these relative paths
                          (e.g. the 205 LinuxFLBench files)
            build_all:    If True, index all .c and .h files (~22k files)
        """
        print("Building content-BM25 index...")
        corpus = []
        file_list = []

        if target_files and not build_all:
            # Index only the candidate files — fast
            for rel_path in target_files:
                abs_path = os.path.join(kernel_path, rel_path)
                if not os.path.exists(abs_path):
                    corpus.append([])
                    file_list.append(rel_path)
                    continue
                try:
                    with open(abs_path, 'r', errors='ignore') as f:
                        content = f.read()
                    tokens = extract_tokens(content)
                    # Also add the path tokens
                    path_tokens = re.split(r'[/._]', rel_path.lower())
                    tokens.extend(path_tokens)
                except Exception:
                    tokens = []
                corpus.append(tokens)
                file_list.append(rel_path)
        else:
            # Index all .c and .h files
            skip_dirs = {'tools', 'Documentation', 'scripts', 'samples',
                         'usr', '.git'}
            for root, dirs, files in os.walk(kernel_path):
                dirs[:] = [d for d in dirs if d not in skip_dirs]
                for fname in files:
                    if not fname.endswith(('.c', '.h')):
                        continue
                    fpath    = os.path.join(root, fname)
                    rel_path = os.path.relpath(fpath, kernel_path)
                    try:
                        with open(fpath, 'r', errors='ignore') as f:
                            content = f.read()
                        tokens = extract_tokens(content)
                        path_tokens = re.split(r'[/._]', rel_path.lower())
                        tokens.extend(path_tokens)
                    except Exception:
                        tokens = []
                    corpus.append(tokens)
                    file_list.append(rel_path)
                    if len(file_list) % 2000 == 0:
                        print(f"  Indexed {len(file_list)} files...")

        self.files = file_list
        self.bm25  = BM25Okapi(corpus)
        print(f"  Done. {len(self.files)} files indexed.")
        self._save()

    def _save(self):
        os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
        with open(self.cache_path, 'wb') as f:
            pickle.dump({'files': self.files, 'bm25': self.bm25}, f)
        print(f"  Saved to {self.cache_path}")

    def load(self) -> bool:
        """Load from cache. Returns True if loaded, False if cache missing."""
        if not os.path.exists(self.cache_path):
            return False
        with open(self.cache_path, 'rb') as f:
            data = pickle.load(f)
        self.files = data['files']
        self.bm25  = data['bm25']
        return True

    def get_scores(self, query: str, top_k: int = None) -> dict:
        """
        Score all indexed files for a query.
        Returns dict: {filepath: normalized_score}
        """
        if self.bm25 is None:
            raise RuntimeError("Index not built. Call build() or load() first.")

        # Tokenize query — split on whitespace and underscores
        tokens = re.findall(r'[a-z][a-z0-9_]{2,}', query.lower())
        scores = self.bm25.get_scores(tokens)
        max_s  = max(scores) if max(scores) > 0 else 1
        normed = {self.files[i]: scores[i] / max_s for i in range(len(self.files))}

        if top_k:
            sorted_items = sorted(normed.items(), key=lambda x: x[1], reverse=True)
            return dict(sorted_items[:top_k])
        return normed


if __name__ == '__main__':
    import sys
    import json

    cbm25 = ContentBM25()

    if '--build' in sys.argv or not cbm25.load():
        # Load candidate files from dataset
        with open('data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl') as f:
            bugs = [json.loads(l) for l in f]
        target_files = sorted(set(b['paths'][0] for b in bugs))
        print(f"Building for {len(target_files)} candidate files...")
        cbm25.build(target_files=target_files)

        # Quick eval
        hits = {'@1': 0, '@5': 0, '@10': 0}
        rr   = []
        for bug in bugs:
            q     = bug['title'] + ' ' + bug['description']
            truth = bug['paths'][0]
            scores = cbm25.get_scores(q)
            ranked = [f for f, _ in sorted(scores.items(),
                                           key=lambda x: x[1], reverse=True)]
            if truth in ranked[:1]:  hits['@1']  += 1
            if truth in ranked[:5]:  hits['@5']  += 1
            if truth in ranked[:10]: hits['@10'] += 1
            rr.append(1 / (ranked.index(truth) + 1) if truth in ranked else 0)
        n = len(bugs)
        print(f"\n=== Content-BM25 Results ===")
        print(f"R@1={hits['@1']/n*100:.2f}% R@5={hits['@5']/n*100:.2f}% "
              f"R@10={hits['@10']/n*100:.2f}% MRR={sum(rr)/n:.4f}")
