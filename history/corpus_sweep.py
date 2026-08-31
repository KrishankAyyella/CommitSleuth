#!/usr/bin/env python3
"""
PARAMETERISED CORPUS / CAP SWEEP  -- makes every claimed ablation row reproducible.

history/compare_corpus.py hard-codes two constants:

    MAX_TERMS_PER_COMMIT = 30
    df > N * 0.25                     (the document-frequency cap)

It can therefore produce only three of the rows the paper reports. Two claimed
rows have had no reproducing script at all:

    "full messages, <=8 terms"        -> R@10 21.4%   (needs MAX_TERMS = 8)
    "full messages, tight df cap"     -> R@1 13.7%, R@10 35.0%   (needs cap 0.2%)

The second is load-bearing: the paper argues the apparent benefit of body text
"belongs to the cap, not the extra words". That argument needs full-messages and
subjects measured at the SAME tight cap, which nothing in the repository did.

This script parameterises both constants and runs every configuration the
argument requires, so each row is either confirmed or withdrawn.

Usage:
    python3 history/corpus_sweep.py            # all configurations
    python3 history/corpus_sweep.py quick      # subjects only (fast)
"""
import os, re, csv, json, gzip, glob, math, pickle, sys
from collections import defaultdict, Counter
from datetime import date as _date
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
LBL = os.path.join(ROOT, "labels/labels_verified.csv")

bugs = {str(json.loads(l)["id"]): json.loads(l) for l in open(DATA)}
files = pickle.load(open(CAND, "rb"))
fidx = {f: i for i, f in enumerate(files)}
N = len(files)

leaked = set()
with open(LBL, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        k = [c for c in row if "REALLY" in c.upper()][0]
        if (row[k] or "").strip().upper().startswith("Y"):
            leaked.add(str(row["bug_id"]))

# stopword list copied verbatim from compare_corpus.py so the only differences
# between this script and that one are the two swept constants
STOP = set("""the a an is was are were be been being of to in on for with and or not it this that
i my me we you your he she they at as by from can could would should but if then so have has had
do does did there here when what which who how all any some no nor only own same than too very
just also about after again before both during each few more most other out over under fix fixes
fixed add adds added remove removes removed use uses used update updates updated support make
makes making set sets setting get gets getting new old patch driver kernel linux merge revert
signed off by cc stable review acked reviewed tested reported suggested also would like just
one two now then than into out its it's we've don't doesn't isn't can't""".split())


def tok(t):
    return [w for w in re.split(r"[^a-zA-Z0-9]+", (t or "").lower())
            if w and w not in STOP and 2 < len(w) < 30]


def uniq(s, cap=None):
    seen, o = set(), []
    for x in s:
        if x not in seen:
            seen.add(x)
            o.append(x)
            if cap and len(o) >= cap:
                break
    return o


def bdate(b):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", b.get("Reported", "") or "")
    return m.group(1) if m else None


def _ord(s):
    y, m, d = map(int, s.split("-"))
    return _date(y, m, d).toordinal()


ev = [b for b in bugs.values() if b["paths"][0] in fidx and bdate(b)]
ev.sort(key=bdate)
qterms = set()
for b in ev:
    qterms.update(tok(f"{b.get('title','')} {b.get('description','')}"))
clean_ids = {str(b["id"]) for b in ev if str(b["id"]) not in leaked}


def load_corpus(d, max_terms):
    out = []
    for fp in sorted(glob.glob(os.path.join(d, "commits_*.jsonl.gz"))):
        with gzip.open(fp, "rt") as f:
            for line in f:
                c = json.loads(line)
                fs = [fidx[x] for x in c["f"] if x in fidx]
                if not fs:
                    continue
                ts = [t for t in uniq(tok(c["s"]), max_terms) if t in qterms]
                if ts:
                    out.append((c["d"], ts, fs))
    out.sort(key=lambda x: x[0])
    return out


def score(commits, df_cap):
    """Temporally-gated scoring, identical to compare_corpus.py apart from df_cap."""
    post = defaultdict(Counter)
    docfreq = Counter()
    out = {}
    ci = 0
    lim = N * df_cap
    for b in ev:
        d = bdate(b)
        while ci < len(commits) and commits[ci][0] < d:
            _, ts, fs = commits[ci]
            for t in ts:
                c = post[t]
                for i in fs:
                    if c[i] == 0:
                        docfreq[t] += 1
                    c[i] += 1
            ci += 1
        s = np.zeros(N, np.float32)
        for t in uniq(tok(f"{b.get('title','')} {b.get('description','')}")):
            c = post.get(t)
            if not c:
                continue
            df = docfreq[t]
            if df == 0 or df > lim:
                continue
            idf = math.log(N / df)
            for i, n_ in c.items():
                s[i] += idf * math.log1p(n_)
        ti = fidx[b["paths"][0]]
        # pessimistic tie-breaking, matching prior.py / dfcap_tuned.py
        out[str(b["id"])] = int((s > s[ti]).sum()) + int((s == s[ti]).sum())
    return out


def rep(res, label):
    sel = [i for i in res if i in clean_ids]
    r = np.array([res[i] for i in sel], float)
    print(f"  {label:<44} n={len(sel):>4}  R@1={(r<=1).mean()*100:5.1f}%  "
          f"R@5={(r<=5).mean()*100:5.1f}%  R@10={(r<=10).mean()*100:5.1f}%  "
          f"MRR={(1.0/r).mean():.3f}", flush=True)
    return res


SUBJ = os.path.join(ROOT, "history/data")
FULL = os.path.join(ROOT, "history/data_full")

CONFIGS = [
    ("subjects",      SUBJ, 30, 0.25,  "compare_corpus baseline -> expect 10.3 / 28.2"),
    ("subjects",      SUBJ, 30, 0.002, "subjects at the TIGHT cap (the missing control)"),
    ("full messages", FULL, 30, 0.25,  "compare_corpus full     -> expect  2.6 / 17.1"),
    ("full messages", FULL,  8, 0.25,  "claimed <=8 terms       -> expect  3.4 / 21.4"),
    ("full messages", FULL, 30, 0.002, "CLAIMED 13.7 / 35.0     -> under test"),
]

if len(sys.argv) > 1 and sys.argv[1] == "quick":
    CONFIGS = [c for c in CONFIGS if c[1] == SUBJ]

print("=" * 96)
print("CORPUS x TERM-CAP x DF-CAP SWEEP   (clean bugs, temporally gated)")
print("=" * 96)

results = {}
loaded = {}
for corpus, path, maxt, cap, note in CONFIGS:
    key = (path, maxt)
    if key not in loaded:
        loaded[key] = load_corpus(path, maxt)
        print(f"\n  loaded {corpus} corpus @ <={maxt} terms/commit: "
              f"{len(loaded[key])} usable commits", flush=True)
    label = f"{corpus}, <={maxt} terms, df cap {cap*100:g}%"
    results[label] = rep(score(loaded[key], cap), label)
    print(f"      {note}")

print()
print("=" * 96)
print("DOES THE BENEFIT BELONG TO THE CAP OR TO THE BODY TEXT?")
print("=" * 96)
print("  The paper claims: applying the tight cap to bodies recovers the loss,")
print("  therefore the gain is the cap, not the extra words. That requires")
print("  subjects and full messages compared AT THE SAME TIGHT CAP.")

a = f"subjects, <=30 terms, df cap 0.2%"
b = f"full messages, <=30 terms, df cap 0.2%"
if a in results and b in results:
    sel = sorted(set(results[a]) & set(results[b]) & clean_ids)
    ra = np.array([results[a][i] for i in sel], float)
    rb = np.array([results[b][i] for i in sel], float)
    rng = np.random.default_rng(0)
    for k in (1, 10):
        d = (rb <= k).astype(float) - (ra <= k).astype(float)
        mm = d[rng.integers(0, len(d), (5000, len(d)))].mean(1) * 100
        lo, hi = np.percentile(mm, [2.5, 97.5])
        verdict = ("bodies BETTER" if lo > 0 else
                   "bodies WORSE" if hi < 0 else "no difference")
        print(f"\n  at the tight cap, full-vs-subjects dR@{k} = {d.mean()*100:+.1f} "
              f"[{lo:+.1f},{hi:+.1f}]   -> {verdict}")

dest = os.path.join(ROOT, "history/corpus_sweep.json")
json.dump({k: {i: int(v) for i, v in r.items()} for k, r in results.items()},
          open(dest, "w"))
print(f"\n  wrote {dest}")
