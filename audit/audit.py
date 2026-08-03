#!/usr/bin/env python3
"""
CrashLocator Audit Harness
==========================
Measures HOW MUCH of a fault-localization system's reported accuracy comes from
shortcuts rather than from locating the fault.

Design (this is the part that answers the circularity objection):
  We never assert which file is "really" buggy. We hold the system, the bugs and
  the scoring fixed, remove ONE information source at a time, and measure the
  DROP. The drop is internally valid regardless of whether the benchmark's
  ground truth is the right target.

Two axes:
  SYSTEMS       - the things being audited (bm25_path, bm25_content, hybrid, ...)
  INTERVENTIONS - semantic-preserving removals applied to the bug report

Methodological note (important, and worth stating in the paper):
  BM25 is a bag-of-words model, so interventions that preserve vocabulary
  (word-order shuffling, syntactic paraphrase) are NO-OPS for it by construction.
  Only vocabulary-level interventions bite. Paraphrase//mutation interventions are
  therefore reserved for the dense-retriever and LLM systems, where they are
  meaningful. Applying them to BM25 and reporting "no effect" would be a
  methodological error.

Run:  python3 audit/audit.py --systems bm25_path --quick
"""
from __future__ import annotations
import json, re, os, math, time, argparse, pickle
from collections import defaultdict
import numpy as np

ROOT     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KERNEL   = os.path.join(ROOT, "data/linux")
DATA     = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
CACHE    = os.path.join(ROOT, "audit/.cache")
RESULTS  = os.path.join(ROOT, "audit/results")
os.makedirs(CACHE, exist_ok=True)
os.makedirs(RESULTS, exist_ok=True)

K1, B = 1.5, 0.75

STOP = set(("""the a an is was are were be been being of to in on for with and or not it this that
i my me we you your he she they at as by from can could would should but if then so have has had
do does did there here when what which who how all any some no nor only own same than too very
just also about after again before both during each few more most other out over under only""").split())


# ────────────────────────────────────────────────────────────── data

def load_bugs():
    return [json.loads(l) for l in open(DATA)]


def load_candidates():
    """Every .c/.h in the kernel tree -- the real task, not the answer key."""
    cache = os.path.join(CACHE, "candidates.pkl")
    if os.path.exists(cache):
        return pickle.load(open(cache, "rb"))
    files = []
    for root, dirs, fnames in os.walk(KERNEL):
        dirs[:] = [d for d in dirs if d != ".git"]
        for fn in fnames:
            if fn.endswith((".c", ".h")):
                files.append(os.path.relpath(os.path.join(root, fn), KERNEL))
    files.sort()
    pickle.dump(files, open(cache, "wb"))
    return files


def tok_path(p):
    return [t for t in re.split(r"[/._-]", p.lower()) if t]


def tok_text(t):
    seen, out = set(), []
    for w in re.split(r"[^a-zA-Z0-9]+", (t or "").lower()):
        if w and w not in STOP and len(w) > 2 and w not in seen:
            seen.add(w)
            out.append(w)
    return out


# ────────────────────────────────────────────────────────── BM25 core

class BM25:
    """Inverted-index BM25. Fast enough to run the whole matrix interactively."""

    def __init__(self, docs):
        self.N = len(docs)
        dl = np.array([len(d) for d in docs], dtype=np.float64)
        dl[dl == 0] = 1.0
        avgdl = dl.mean()
        postings = defaultdict(list)
        for i, d in enumerate(docs):
            tf = defaultdict(int)
            for t in d:
                tf[t] += 1
            for t, c in tf.items():
                postings[t].append((i, c))
        self.docs_of, self.wts = {}, {}
        for t, pl in postings.items():
            idx = np.fromiter((p[0] for p in pl), dtype=np.int64, count=len(pl))
            tf  = np.fromiter((p[1] for p in pl), dtype=np.float64, count=len(pl))
            idf = math.log((self.N - len(pl) + 0.5) / (len(pl) + 0.5) + 1.0)
            self.docs_of[t] = idx
            self.wts[t] = idf * (tf * (K1 + 1.0)) / (tf + K1 * (1 - B + B * dl[idx] / avgdl))

    def score(self, terms):
        s = np.zeros(self.N, dtype=np.float64)
        for t in terms:
            idx = self.docs_of.get(t)
            if idx is not None:
                s[idx] += self.wts[t]
        return s


def build_content_index(files, max_bytes=200_000):
    """BM25 over identifiers/comments extracted from file contents. Cached."""
    cache = os.path.join(CACHE, "content_docs.pkl")
    if os.path.exists(cache):
        docs = pickle.load(open(cache, "rb"))
    else:
        ident = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
        docs = []
        for f in files:
            p = os.path.join(KERNEL, f)
            try:
                with open(p, "rb") as fh:
                    raw = fh.read(max_bytes).decode("utf-8", "ignore")
            except Exception:
                docs.append([])
                continue
            seen, toks = set(), []
            for m in ident.finditer(raw.lower()):
                w = m.group(0)
                if w not in seen and w not in STOP:
                    seen.add(w)
                    toks.append(w)
                    if len(toks) >= 400:
                        break
            docs.append(toks)
        pickle.dump(docs, open(cache, "wb"))
    return docs


# ─────────────────────────────────────────────────────── interventions
# Each returns the text the system is allowed to see.

CRASH_PAT = re.compile(
    r"(call trace|BUG:|WARNING:|Oops|kernel panic|RIP:|EIP:|\[<[0-9a-f]+>\]|"
    r"Modules linked in|general protection fault|unable to handle kernel|"
    r"KASAN|stack backtrace)", re.I)


def _strip_crash(desc):
    """Drop lines belonging to crash dumps / register dumps / module lists."""
    out, in_dump = [], False
    for line in (desc or "").splitlines():
        if CRASH_PAT.search(line):
            in_dump = True
            continue
        if in_dump:
            # dump lines are hex-heavy / symbol+offset / indented frames
            if (re.search(r"0x[0-9a-f]{4,}|\+0x[0-9a-f]+|^\s*\[?<?[0-9a-f]{8,}", line)
                    or re.match(r"^\s*\[?\s*\d+\.\d+", line)
                    or re.match(r"^\s*[A-Z]{2,3}:\s", line)):
                continue
            in_dump = False
        out.append(line)
    return "\n".join(out)


def _crash_only(desc):
    keep, in_dump = [], False
    for line in (desc or "").splitlines():
        if CRASH_PAT.search(line):
            in_dump = True
        if in_dump:
            keep.append(line)
    return "\n".join(keep)


def _mask_answer_tokens(text, truth_path):
    """Remove query tokens that literally appear in the ground-truth path.

    This isolates pure lexical-overlap dependence: how much of the score comes
    from the report simply *naming* the answer. Semantic content is preserved
    everywhere else.
    """
    banned = set(tok_path(truth_path))
    kept = [w for w in re.split(r"(\W+)", text or "")
            if w.strip() == "" or w.lower() not in banned]
    return "".join(kept)


INTERVENTIONS = {
    # name: fn(bug) -> query text
    "full":            lambda b: f"{b['title']} {b['description']} {b.get('Component','')}",
    "no_metadata":     lambda b: f"{b['title']} {b['description']}",
    "no_crash":        lambda b: f"{b['title']} {_strip_crash(b['description'])} {b.get('Component','')}",
    "no_meta_no_crash":lambda b: f"{b['title']} {_strip_crash(b['description'])}",
    "crash_only":      lambda b: _crash_only(b['description']),
    "title_only":      lambda b: b['title'],
    "desc_only":       lambda b: b['description'],
    "mask_answer_tokens": lambda b: _mask_answer_tokens(
                              f"{b['title']} {b['description']} {b.get('Component','')}", b['paths'][0]),
}


# ─────────────────────────────────────────────────────────── systems

class System:
    name = "base"
    uses_component_boost = False

    def rank_scores(self, bug, query_text):
        raise NotImplementedError


class BM25Path(System):
    name = "bm25_path"

    def __init__(self, files):
        self.files = files
        self.bm25 = BM25([tok_path(f) for f in files])

    def rank_scores(self, bug, query_text):
        return self.bm25.score(tok_text(query_text))


class _FlatBM25:
    """BM25 over the compact flat-array cache (see build_bm25_cache.py)."""

    def __init__(self, d):
        meta = pickle.load(open(os.path.join(d, "terms.pkl"), "rb"))
        self.term_pos = meta["term_pos"]
        self.N = meta["N"]
        self.offsets = np.load(os.path.join(d, "offsets.npy"))
        self.idx = np.load(os.path.join(d, "idx.npy"), mmap_mode="r")
        self.wt = np.load(os.path.join(d, "wt.npy"), mmap_mode="r")

    def score(self, terms):
        s = np.zeros(self.N, dtype=np.float64)
        for t in terms:
            k = self.term_pos.get(t)
            if k is None:
                continue
            a, b = self.offsets[k], self.offsets[k + 1]
            np.add.at(s, self.idx[a:b], self.wt[a:b])
        return s


class BM25Content(System):
    name = "bm25_content"

    def __init__(self, files):
        self.files = files
        d = os.path.join(CACHE, "cidx")
        if not os.path.exists(os.path.join(d, "wt.npy")):
            raise SystemExit("content index cache missing -- run: "
                             "python3 audit/build_content_cache.py && "
                             "python3 audit/build_bm25_cache.py")
        self.bm25 = _FlatBM25(d)

    def rank_scores(self, bug, query_text):
        return self.bm25.score(tok_text(query_text))


class BM25Hybrid(System):
    name = "bm25_hybrid"

    def __init__(self, files, path_sys, content_sys, w=0.6):
        self.files, self.p, self.c, self.w = files, path_sys, content_sys, w

    def rank_scores(self, bug, query_text):
        a = self.p.rank_scores(bug, query_text)
        b = self.c.rank_scores(bug, query_text)
        na = a / (a.max() or 1.0)
        nb = b / (b.max() or 1.0)
        return self.w * na + (1 - self.w) * nb


class ComponentBoosted(System):
    """Wraps any system with the structural Component->path prefix boost."""

    def __init__(self, inner, files, alpha=0.5):
        self.inner, self.files, self.alpha = inner, files, alpha
        self.name = inner.name + "+comp"
        self.tok2idx = defaultdict(list)
        for i, f in enumerate(files):
            for t in set(tok_path(f)):
                self.tok2idx[t].append(i)
        self.tok2idx = {t: np.array(v, dtype=np.int64) for t, v in self.tok2idx.items()}

    def rank_scores(self, bug, query_text):
        s = self.inner.rank_scores(bug, query_text).copy()
        comp = {c for c in re.split(r"[^a-z0-9]+", (bug.get("Component", "") or "").lower())
                if len(c) > 2}
        if comp:
            mx = s.max() or 1.0
            for c in comp:
                idx = self.tok2idx.get(c)
                if idx is not None:
                    s[idx] += self.alpha * mx
        return s


# ───────────────────────────────────────────────────────── evaluation

def evaluate(system, bugs, truth_idx, intervention_name, return_per_bug=False):
    fn = INTERVENTIONS[intervention_name]
    h1 = h5 = h10 = 0
    rr = 0.0
    per_h1, per_rr = [], []
    for b in bugs:
        s = system.rank_scores(b, fn(b))
        ti = truth_idx[b["paths"][0]]
        # Pessimistic tie-breaking: every file tied with the truth counts as
        # ranked AHEAD of it. Critical -- otherwise a degenerate all-zero score
        # vector (e.g. an intervention that empties the query) makes every tie a
        # rank-1 hit and manufactures a perfect score.
        rank = int((s > s[ti]).sum()) + int((s == s[ti]).sum())
        if rank <= 1:  h1 += 1
        if rank <= 5:  h5 += 1
        if rank <= 10: h10 += 1
        rr += 1.0 / rank
        per_h1.append(1.0 if rank <= 1 else 0.0)
        per_rr.append(1.0 / rank)
    n = len(bugs)
    out = dict(system=system.name, intervention=intervention_name, n=n,
               R1=h1/n*100, R5=h5/n*100, R10=h10/n*100, MRR=rr/n)
    if return_per_bug:
        out["_per_h1"] = np.array(per_h1)
        out["_per_rr"] = np.array(per_rr)
    return out


def paired_bootstrap(base_per, cond_per, iters=5000, seed=0):
    """95% CI on the paired difference (cond - base), in percentage points.

    Resamples BUGS (not predictions), preserving pairing, which is the right
    unit of analysis: the same bug is scored under both conditions.
    """
    rng = np.random.default_rng(seed)
    n = len(base_per)
    diff = cond_per - base_per
    idx = rng.integers(0, n, size=(iters, n))
    means = diff[idx].mean(axis=1) * 100
    lo, hi = np.percentile(means, [2.5, 97.5])
    obs = diff.mean() * 100
    return obs, lo, hi, float((means * np.sign(obs or 1) <= 0).mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", nargs="*", default=["bm25_path"])
    ap.add_argument("--interventions", nargs="*", default=list(INTERVENTIONS))
    ap.add_argument("--out", default="audit_results.json")
    args = ap.parse_args()

    t0 = time.time()
    bugs = load_bugs()
    files = load_candidates()
    truth_idx = {f: i for i, f in enumerate(files)}
    usable = [b for b in bugs if b["paths"][0] in truth_idx]
    print(f"candidates={len(files)}  usable_bugs={len(usable)}/{len(bugs)}  ({time.time()-t0:.1f}s)")

    registry = {}
    if {"bm25_path", "bm25_path+comp", "bm25_hybrid", "bm25_hybrid+comp"} & set(args.systems):
        registry["bm25_path"] = BM25Path(files)
    if {"bm25_content", "bm25_hybrid", "bm25_hybrid+comp"} & set(args.systems):
        print("building content index (first run is slow, then cached)...", flush=True)
        registry["bm25_content"] = BM25Content(files)
    if {"bm25_hybrid", "bm25_hybrid+comp"} & set(args.systems):
        registry["bm25_hybrid"] = BM25Hybrid(files, registry["bm25_path"], registry["bm25_content"])
    for base in ("bm25_path", "bm25_hybrid"):
        if f"{base}+comp" in args.systems and base in registry:
            registry[f"{base}+comp"] = ComponentBoosted(registry[base], files)

    rows = []
    for sname in args.systems:
        sys_obj = registry.get(sname)
        if sys_obj is None:
            print(f"  !! unknown/unbuilt system: {sname}")
            continue
        print(f"\n=== {sname} ===", flush=True)
        base = evaluate(sys_obj, usable, truth_idx, "full", return_per_bug=True)
        print(f"  {'full':<20} R@1={base['R1']:5.2f}%  R@5={base['R5']:5.2f}%  "
              f"R@10={base['R10']:5.2f}%  MRR={base['MRR']:.4f}", flush=True)
        rows.append({k: v for k, v in base.items() if not k.startswith("_")})
        for iname in args.interventions:
            if iname == "full":
                continue
            r = evaluate(sys_obj, usable, truth_idx, iname, return_per_bug=True)
            obs, lo, hi, p = paired_bootstrap(base["_per_h1"], r["_per_h1"])
            sig = "*" if (lo > 0 or hi < 0) else " "
            r["delta_R1_vs_full"] = r["R1"] - base["R1"]
            r["ci95_R1"] = [lo, hi]
            r["significant"] = bool(lo > 0 or hi < 0)
            rows.append({k: v for k, v in r.items() if not k.startswith("_")})
            print(f"  {iname:<20} R@1={r['R1']:5.2f}%  R@5={r['R5']:5.2f}%  "
                  f"R@10={r['R10']:5.2f}%  MRR={r['MRR']:.4f}   "
                  f"Δ={obs:+.2f}pp [{lo:+.2f},{hi:+.2f}]{sig}", flush=True)

    out = os.path.join(RESULTS, args.out)
    json.dump({"n_candidates": len(files), "n_bugs": len(usable),
               "kernel": "v7.0-rc3 (single tree; see limitations)",
               "rows": rows}, open(out, "w"), indent=2)
    print(f"\nsaved -> {out}   ({time.time()-t0:.1f}s total)")


if __name__ == "__main__":
    main()
