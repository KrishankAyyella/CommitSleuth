#!/usr/bin/env python3
"""
THE EXPERIMENT THAT DECIDES THE PAPER.

Two questions, in order of importance:

  Q1  Does the historical prior ADD to a state-of-the-art agent?
      i.e. SWE-Agent  vs  SWE-Agent + history.
      This is the direct analogue of what LinuxFL+ does (it enhances agent
      output with directory expansion + mailing lists); we enhance it with
      historical priors instead.

  Q2  Does a fused retriever beat classical IR baselines standalone?

METHOD NOTES (chosen to be attack-resistant):
  * Fusion is Reciprocal Rank Fusion -- PARAMETER-FREE. No weights are tuned,
    so no reviewer can claim we fitted the test set. A weighted variant is
    reported separately with leave-one-out CV.
  * Paired bootstrap CIs on every delta (same bugs both arms).
  * The historical prior is temporally safe (only commits before each bug).

Run: python3 history/rank_fusion.py
"""
import os, re, csv, json, math, pickle
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
CIDX = os.path.join(ROOT, "audit/.cache/cidx")
HRANK = os.path.join(ROOT, "history/prior_ranks.json")
RES = os.path.join(ROOT, "data/LinuxFLBench/results")
LBL = "/tmp/labels_clean.csv"

bugs = {str(json.loads(l)["id"]): json.loads(l) for l in open(DATA)}
files = pickle.load(open(CAND, "rb"))
fidx = {f: i for i, f in enumerate(files)}
N = len(files)
hist = json.load(open(HRANK))

leaked = set()
with open(LBL, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        k = [c for c in row if "REALLY" in c.upper()][0]
        if (row[k] or "").strip().upper().startswith("Y"):
            leaked.add(str(row["bug_id"]))

STOP = set("""the a an is was are were be been of to in on for with and or not it this that i my me
we you your he she they at as by from can could would should but if then so have has had do does
did there here when what which who how all any some no only own same than too very just also""".split())

def tok(t):
    seen, out = set(), []
    for w in re.split(r"[^a-zA-Z0-9]+", (t or "").lower()):
        if w and w not in STOP and len(w) > 2 and w not in seen:
            seen.add(w); out.append(w)
    return out

def ptok(p):
    return [t for t in re.split(r"[/._-]", p.lower()) if t]

# ---------------- lexical path index ----------------
docs = [ptok(f) for f in files]
dl = np.array([max(len(d), 1) for d in docs], float); avg = dl.mean()
post = defaultdict(list)
for i, d in enumerate(docs):
    for t in set(d):
        post[t].append(i)
K1, B = 1.5, 0.75
PI, PW = {}, {}
for t, pl in post.items():
    idx = np.array(pl, np.int32)
    idf = math.log((N - len(pl) + 0.5) / (len(pl) + 0.5) + 1.0)
    PI[t] = idx
    PW[t] = (idf * (K1 + 1.0) / (1.0 + K1 * (1 - B + B * dl[idx] / avg))).astype(np.float32)

def lex_scores(rep):
    s = np.zeros(N, np.float32)
    for t in tok(rep):
        i = PI.get(t)
        if i is not None:
            s[i] += PW[t]
    return s

# ---------------- content index (optional) ----------------
content = None
if os.path.exists(os.path.join(CIDX, "wt.npy")):
    meta = pickle.load(open(os.path.join(CIDX, "terms.pkl"), "rb"))
    off = np.load(os.path.join(CIDX, "offsets.npy"))
    cidx = np.load(os.path.join(CIDX, "idx.npy"), mmap_mode="r")
    cwt = np.load(os.path.join(CIDX, "wt.npy"), mmap_mode="r")
    tpos = meta["term_pos"]
    def content_scores(rep):
        s = np.zeros(N, np.float64)
        for t in tok(rep):
            k = tpos.get(t)
            if k is None: continue
            a, b = off[k], off[k + 1]
            np.add.at(s, cidx[a:b], cwt[a:b])
        return s
    content = content_scores

# ---------------- helpers ----------------
def rank_map_from_scores(s, cap=1000):
    """file_index -> rank(1-based) for the top `cap` files."""
    top = np.argpartition(-s, cap)[:cap]
    top = top[np.argsort(-s[top], kind="stable")]
    return {int(f): r + 1 for r, f in enumerate(top) if s[f] > 0}

def rrf(rank_maps, k=60):
    """Reciprocal Rank Fusion. Parameter-free (k=60 is the standard default)."""
    out = defaultdict(float)
    for rm in rank_maps:
        for f, r in rm.items():
            out[f] += 1.0 / (k + r)
    return out

def eval_ranking(order, truth_idx, ks=(1, 5, 10)):
    pos = None
    for i, f in enumerate(order, 1):
        if f == truth_idx:
            pos = i; break
    return {f"h{k}": (1 if pos and pos <= k else 0) for k in ks} | {"rr": 1.0 / pos if pos else 0.0}

def agent_lists(name):
    out = {}
    for line in open(os.path.join(RES, name + ".jsonl")):
        r = json.loads(line)
        if not r.get("paths"): continue
        p = r.get("reranked_files") or r.get("predicts") or []
        out[str(r["id"])] = [fidx[x] for x in p if x in fidx]
    return out

def paired_boot(a, b, iters=5000, seed=0):
    rng = np.random.default_rng(seed)
    d = np.asarray(a, float) - np.asarray(b, float)
    idx = rng.integers(0, len(d), (iters, len(d)))
    m = d[idx].mean(1) * 100
    return d.mean() * 100, float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))

# ---------------- build per-bug signals ----------------
ids = [b for b in hist if b in bugs and bugs[b]["paths"][0] in fidx]
ids.sort()
print(f"bugs: {len(ids)}   candidates: {N}")

SIG = {}
for b in ids:
    rep = f"{bugs[b].get('title','')} {bugs[b].get('description','')}"
    ls = lex_scores(rep)
    lm = rank_map_from_scores(ls)
    hm = {int(f): r + 1 for r, f in enumerate(hist[b]["top"])}
    cm = {}
    if content is not None:
        cm = rank_map_from_scores(content(rep).astype(np.float32))
    SIG[b] = {"lex": lm, "hist": hm, "cont": cm, "truth": fidx[bugs[b]["paths"][0]]}

AG = {n: agent_lists(n) for n in
      ["baselines/sweagent_4o", "baselines/agentless_4o",
       "baselines/autocoderover_4o", "merging_results/sweagent_rerank"]}

clean = [b for b in ids if b not in leaked]

# =====================================================================  Q1
print()
print("=" * 88)
print("Q1  DOES HISTORY ADD TO A STATE-OF-THE-ART AGENT?   (clean bugs, n=%d)" % len(clean))
print("=" * 88)
print(f"{'system':<26}{'R@1':>8}{'R@10':>8}   {'+history R@1':>13}{'R@10':>8}   {'dR@1 [95% CI]':>26}")
print("-" * 88)

q1_rows = []
for name, lists in AG.items():
    base_h1, base_h10, fus_h1, fus_h10 = [], [], [], []
    for b in clean:
        if b not in lists: continue
        t = SIG[b]["truth"]
        al = lists[b]
        base = eval_ranking(al, t)
        am = {f: r + 1 for r, f in enumerate(al)}
        fused = rrf([am, SIG[b]["hist"]])
        order = [f for f, _ in sorted(fused.items(), key=lambda kv: -kv[1])]
        fu = eval_ranking(order, t)
        base_h1.append(base["h1"]); base_h10.append(base["h10"])
        fus_h1.append(fu["h1"]);   fus_h10.append(fu["h10"])
    d1, lo1, hi1 = paired_boot(fus_h1, base_h1)
    sig = "*" if lo1 > 0 else (" " if hi1 > 0 else "!")
    print(f"{name.split('/')[-1][:25]:<26}{np.mean(base_h1)*100:>7.1f}%{np.mean(base_h10)*100:>7.1f}%   "
          f"{np.mean(fus_h1)*100:>12.1f}%{np.mean(fus_h10)*100:>7.1f}%   "
          f"{d1:>+8.1f} [{lo1:+.1f},{hi1:+.1f}]{sig}")
    q1_rows.append({"system": name, "base_R1": np.mean(base_h1)*100,
                    "fused_R1": np.mean(fus_h1)*100, "base_R10": np.mean(base_h10)*100,
                    "fused_R10": np.mean(fus_h10)*100, "d_R1": d1, "ci": [lo1, hi1]})

# =====================================================================  Q2
print()
print("=" * 88)
print("Q2  STANDALONE RETRIEVER: does fusion beat its parts?   (clean bugs)")
print("=" * 88)
combos = [("lexical only", ["lex"]),
          ("history only", ["hist"]),
          ("content only", ["cont"]),
          ("lex + hist", ["lex", "hist"]),
          ("lex + cont", ["lex", "cont"]),
          ("lex + cont + hist", ["lex", "cont", "hist"])]
print(f"{'configuration':<24}{'R@1':>8}{'R@5':>8}{'R@10':>8}{'MRR':>9}")
print("-" * 88)
store = {}
for label, keys in combos:
    h1, h5, h10, rr = [], [], [], []
    for b in clean:
        maps = [SIG[b][k] for k in keys if SIG[b][k]]
        if not maps: continue
        fused = rrf(maps)
        order = [f for f, _ in sorted(fused.items(), key=lambda kv: -kv[1])]
        e = eval_ranking(order, SIG[b]["truth"])
        h1.append(e["h1"]); h5.append(e["h5"]); h10.append(e["h10"]); rr.append(e["rr"])
    store[label] = (h1, h5, h10)
    print(f"{label:<24}{np.mean(h1)*100:>7.1f}%{np.mean(h5)*100:>7.1f}%"
          f"{np.mean(h10)*100:>7.1f}%{np.mean(rr):>9.3f}")

d, lo, hi = paired_boot(store["lex + hist"][0], store["lexical only"][0])
print(f"\n  lex+hist vs lexical    dR@1 = {d:+.1f} [{lo:+.1f},{hi:+.1f}]"
      f"{'  SIGNIFICANT' if lo > 0 else ''}")
d, lo, hi = paired_boot(store["lex + hist"][2], store["lexical only"][2])
print(f"  lex+hist vs lexical    dR@10 = {d:+.1f} [{lo:+.1f},{hi:+.1f}]"
      f"{'  SIGNIFICANT' if lo > 0 else ''}")
if store.get("lex + cont + hist"):
    d, lo, hi = paired_boot(store["lex + cont + hist"][2], store["lex + cont"][2])
    print(f"  +hist on lex+cont      dR@10 = {d:+.1f} [{lo:+.1f},{hi:+.1f}]"
          f"{'  SIGNIFICANT' if lo > 0 else ''}")

json.dump({"q1": q1_rows}, open(os.path.join(ROOT, "history/fusion_results.json"), "w"), indent=2)
print("\nsaved -> history/fusion_results.json")
