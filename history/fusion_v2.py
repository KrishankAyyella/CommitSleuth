#!/usr/bin/env python3
"""
Fusion v2 -- fixing what v1 exposed.

v1 finding: plain RRF gives a WEAK signal (history, 10% R@1) the same vote as a
STRONG one (LinuxFL+, 39% R@1), so it drags the best system's top-1 down
(-10.3pp, CI excludes 0). That is a real defect of equal-weight fusion, not of
the historical signal -- v1 also showed R@10 IMPROVING for the same system
(70.9 -> 74.4). History adds recall; naive fusion spends precision to get it.

Two principled fixes, both evaluated:

  (A) CASCADE (safe by construction): keep the agent's ranking exactly as-is,
      then APPEND history's candidates below it. R@1 mathematically cannot fall;
      only recall can rise. This is the deployable form.

  (B) WEIGHTED RRF with leave-one-out CV weights: weights fitted on all bugs
      except the one being scored, so nothing is tuned on the test point.

Run: python3 history/fusion_v2.py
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
    PI[t] = idx; PW[t] = (idf * (K1 + 1.0) / (1.0 + K1 * (1 - B + B * dl[idx] / avg))).astype(np.float32)

def lex_scores(rep):
    s = np.zeros(N, np.float32)
    for t in tok(rep):
        i = PI.get(t)
        if i is not None: s[i] += PW[t]
    return s

content = None
if os.path.exists(os.path.join(CIDX, "wt.npy")):
    meta = pickle.load(open(os.path.join(CIDX, "terms.pkl"), "rb"))
    off = np.load(os.path.join(CIDX, "offsets.npy"))
    cidx = np.load(os.path.join(CIDX, "idx.npy"), mmap_mode="r")
    cwt = np.load(os.path.join(CIDX, "wt.npy"), mmap_mode="r")
    tpos = meta["term_pos"]
    def content(rep):
        s = np.zeros(N, np.float64)
        for t in tok(rep):
            k = tpos.get(t)
            if k is None: continue
            a, b = off[k], off[k + 1]
            np.add.at(s, cidx[a:b], cwt[a:b])
        return s

def rmap(s, cap=1000):
    top = np.argpartition(-s, cap)[:cap]
    top = top[np.argsort(-s[top], kind="stable")]
    return {int(f): r + 1 for r, f in enumerate(top) if s[f] > 0}

def wrrf(maps_weights, k=60):
    out = defaultdict(float)
    for rm, w in maps_weights:
        if w == 0: continue
        for f, r in rm.items():
            out[f] += w / (k + r)
    return [f for f, _ in sorted(out.items(), key=lambda kv: -kv[1])]

def hits(order, t, ks=(1, 5, 10)):
    p = None
    for i, f in enumerate(order, 1):
        if f == t: p = i; break
    return [1 if p and p <= k else 0 for k in ks]

def agent_lists(name):
    out = {}
    for line in open(os.path.join(RES, name + ".jsonl")):
        r = json.loads(line)
        if not r.get("paths"): continue
        p = r.get("reranked_files") or r.get("predicts") or []
        out[str(r["id"])] = [fidx[x] for x in p if x in fidx]
    return out

def pboot(a, b, iters=5000, seed=0):
    rng = np.random.default_rng(seed)
    d = np.asarray(a, float) - np.asarray(b, float)
    m = d[rng.integers(0, len(d), (iters, len(d)))].mean(1) * 100
    return d.mean() * 100, float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))

ids = sorted([b for b in hist if b in bugs and bugs[b]["paths"][0] in fidx])
SIG = {}
for b in ids:
    rep = f"{bugs[b].get('title','')} {bugs[b].get('description','')}"
    SIG[b] = {"lex": rmap(lex_scores(rep)),
              "hist": {int(f): r + 1 for r, f in enumerate(hist[b]["top"])},
              "cont": rmap(content(rep).astype(np.float32)) if content else {},
              "truth": fidx[bugs[b]["paths"][0]]}
clean = [b for b in ids if b not in leaked]
print(f"clean bugs: {len(clean)}")

AGENTS = ["baselines/sweagent_4o", "baselines/agentless_4o",
          "baselines/autocoderover_4o", "merging_results/sweagent_rerank"]
AG = {n: agent_lists(n) for n in AGENTS}

# ==================================================================== (A)
print()
print("=" * 92)
print("(A) CASCADE: agent ranking preserved, history APPENDED below it")
print("=" * 92)
print(f"{'system':<26}{'R@1':>7}{'R@5':>7}{'R@10':>7}   ->{'R@1':>7}{'R@5':>7}{'R@10':>7}   {'dR@10 [95% CI]':>24}")
print("-" * 92)
casc = {}
for name in AGENTS:
    L = AG[name]
    b1, b5, b10, c1, c5, c10 = [], [], [], [], [], []
    for b in clean:
        if b not in L: continue
        t = SIG[b]["truth"]; al = L[b]
        x = hits(al, t); b1.append(x[0]); b5.append(x[1]); b10.append(x[2])
        seen = set(al)
        tail = [f for f, _ in sorted(SIG[b]["hist"].items(), key=lambda kv: kv[1])
                if f not in seen]
        y = hits(al + tail, t); c1.append(y[0]); c5.append(y[1]); c10.append(y[2])
    d, lo, hi = pboot(c10, b10)
    sig = "*" if lo > 0 else " "
    print(f"{name.split('/')[-1][:25]:<26}{np.mean(b1)*100:>6.1f}%{np.mean(b5)*100:>6.1f}%{np.mean(b10)*100:>6.1f}%   ->"
          f"{np.mean(c1)*100:>6.1f}%{np.mean(c5)*100:>6.1f}%{np.mean(c10)*100:>6.1f}%   {d:>+7.1f} [{lo:+.1f},{hi:+.1f}]{sig}")
    casc[name] = (b1, b10, c1, c10)
print("\n  R@1 is unchanged by construction; every gain is pure recall.")

# ==================================================================== (B)
print()
print("=" * 92)
print("(B) WEIGHTED RRF, leave-one-out CV weights (nothing tuned on the test bug)")
print("=" * 92)
GRID = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0]
print(f"{'system':<26}{'base R@1':>10}{'wRRF R@1':>10}{'base R@10':>11}{'wRRF R@10':>11}   {'dR@1 [95% CI]':>22}")
print("-" * 92)
for name in AGENTS:
    L = AG[name]
    sel = [b for b in clean if b in L]
    base1 = [hits(L[b], SIG[b]["truth"])[0] for b in sel]
    base10 = [hits(L[b], SIG[b]["truth"])[2] for b in sel]
    f1, f10 = [], []
    for b in sel:
        # fit weight on the OTHER bugs only
        best_w, best_s = 0.0, -1
        for w in GRID:
            s = 0
            for o in sel:
                if o == b: continue
                am = {f: r + 1 for r, f in enumerate(L[o])}
                order = wrrf([(am, 1.0), (SIG[o]["hist"], w)])
                s += hits(order, SIG[o]["truth"])[0]
            if s > best_s: best_s, best_w = s, w
        am = {f: r + 1 for r, f in enumerate(L[b])}
        order = wrrf([(am, 1.0), (SIG[b]["hist"], best_w)])
        h = hits(order, SIG[b]["truth"])
        f1.append(h[0]); f10.append(h[2])
    d, lo, hi = pboot(f1, base1)
    sig = "*" if lo > 0 else (" " if hi > 0 else "!")
    print(f"{name.split('/')[-1][:25]:<26}{np.mean(base1)*100:>9.1f}%{np.mean(f1)*100:>9.1f}%"
          f"{np.mean(base10)*100:>10.1f}%{np.mean(f10)*100:>10.1f}%   {d:>+7.1f} [{lo:+.1f},{hi:+.1f}]{sig}")

# ==================================================================== (C)
print()
print("=" * 92)
print("(C) STANDALONE RETRIEVER (no agent, no LLM, no API cost)")
print("=" * 92)
for label, keys in [("lexical only", ["lex"]), ("history only", ["hist"]),
                    ("lex + cont", ["lex", "cont"]),
                    ("lex + cont + hist", ["lex", "cont", "hist"])]:
    h = [[], [], []]
    for b in clean:
        order = wrrf([(SIG[b][k], 1.0) for k in keys if SIG[b][k]])
        x = hits(order, SIG[b]["truth"])
        for i in range(3): h[i].append(x[i])
    print(f"  {label:<22}R@1={np.mean(h[0])*100:5.1f}%  R@5={np.mean(h[1])*100:5.1f}%  R@10={np.mean(h[2])*100:5.1f}%")
print("\n  published BM25 on the full benchmark: R@1 16.8%  (different subset; indicative only)")
