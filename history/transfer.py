#!/usr/bin/env python3
"""
TRANSFER TESTS: does the method survive a change of regime within the kernel?

WHAT THIS IS NOT. This is not cross-project validation. The sandbox this was
produced in has no network access, so no second benchmark could be obtained.
Cross-project generalisation remains untested and is stated as such in the
paper's threats section. Nothing here should be read as a substitute.

WHAT THIS IS. The single-benchmark objection has two separable parts:

  (i)  does the method generalise to other PROJECTS?           -- untested
  (ii) is the result an artefact of one code region, one era,  -- testable here
       or one tuned parameter fitted to the whole sample?

The Linux kernel is internally heterogeneous: drivers/, fs/, net/ and mm/ have
different maintainers, review cultures, commit-message conventions and code
styles, and the 2005 kernel differs substantially from the 2015 one. Holding one
of these out is a weak proxy for a change of project, but a real test of (ii).

Three experiments:

  A. SUBSYSTEM TRANSFER OF THE HYPERPARAMETER
     Tune the df cap on drivers/ bugs only, apply unchanged to non-drivers, and
     vice versa. If the cap selected on one region also wins on a disjoint one,
     it is a property of the signal rather than a fit to a code region.

  B. ERA TRANSFER OF THE HYPERPARAMETER
     Same, splitting on report era instead of subsystem.

  C. LEAVE-ONE-REGION-OUT CASCADE FUSION
     Recompute the fusion gain with each subsystem held out in turn. If the
     headline gain is carried by one region, removing it should collapse it.

Run: python3 history/transfer.py
"""
import os, re, csv, json, gzip, glob, math, pickle
from collections import defaultdict, Counter
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
HIST = os.path.join(ROOT, "history/data")
RES = os.path.join(ROOT, "data/LinuxFLBench/results")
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

STOP = set("""the a an is was are were be been being of to in on for with and or not it this that
i my me we you your he she they at as by from can could would should but if then so have has had
do does did there here when what which who how all any some no nor only own same than too very
just also about after again before both during each few more most other out over under fix fixes
fixed add adds added remove removes removed use uses used update updates updated support make
makes making set sets setting get gets getting new old patch driver kernel linux merge revert
signed off by cc stable review acked reviewed tested reported suggested""".split())


def tok(t):
    return [w for w in re.split(r"[^a-zA-Z0-9]+", (t or "").lower())
            if w and w not in STOP and 2 < len(w) < 30]


def uniq(s):
    seen, o = set(), []
    for x in s:
        if x not in seen:
            seen.add(x)
            o.append(x)
    return o


def bdate(b):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", b.get("Reported", "") or "")
    return m.group(1) if m else None


def region(path):
    q = path.split("/")
    return q[0]


ev = [b for b in bugs.values() if b["paths"][0] in fidx and bdate(b)]
ev.sort(key=bdate)
qterms = set()
for b in ev:
    qterms.update(tok(f"{b.get('title','')} {b.get('description','')}"))

commits = []
for fp in sorted(glob.glob(os.path.join(HIST, "commits_*.jsonl.gz"))):
    with gzip.open(fp, "rt") as f:
        for line in f:
            c = json.loads(line)
            fs = [fidx[x] for x in c["f"] if x in fidx]
            if not fs:
                continue
            ts = [t for t in uniq(tok(c["s"])) if t in qterms]
            if ts:
                commits.append((c["d"], ts, fs))
commits.sort(key=lambda x: x[0])
print(f"usable commits: {len(commits)}")

CAPS = [0.25, 0.02, 0.005, 0.002, 0.001, 0.0005]


def score_all():
    """Temporally-gated sweep over all caps at once -> {cap: {bug: rank}}."""
    post = defaultdict(Counter)
    docfreq = Counter()
    out = {c: {} for c in CAPS}
    ci = 0
    for b in ev:
        d = bdate(b)
        while ci < len(commits) and commits[ci][0] < d:
            _, ts, fs = commits[ci]
            for t in ts:
                cc = post[t]
                for i in fs:
                    if cc[i] == 0:
                        docfreq[t] += 1
                    cc[i] += 1
            ci += 1
        qs = uniq(tok(f"{b.get('title','')} {b.get('description','')}"))
        ti = fidx[b["paths"][0]]
        for cap in CAPS:
            lim = N * cap
            s = np.zeros(N, np.float32)
            for t in qs:
                cc = post.get(t)
                if not cc:
                    continue
                df = docfreq[t]
                if df == 0 or df > lim:
                    continue
                idf = math.log(N / df)
                for i, n_ in cc.items():
                    s[i] += idf * math.log1p(n_)
            # pessimistic tie convention, matching the rest of the pipeline
            out[cap][str(b["id"])] = int((s > s[ti]).sum()) + int((s == s[ti]).sum())
    return out


print("scoring (one temporal pass, all caps)...", flush=True)
res = score_all()

clean = [str(b["id"]) for b in ev if str(b["id"]) not in leaked]
reg = {i: region(bugs[i]["paths"][0]) for i in clean}
yr = {i: int(bdate(bugs[i])[:4]) for i in clean}
rng = np.random.default_rng(0)


def rec(ids, cap, k):
    r = np.array([res[cap][i] for i in ids], float)
    return (r <= k).mean() * 100


def pick_cap(ids, k=10):
    return max(CAPS, key=lambda c: rec(ids, c, k))


def boot(ids, cap_a, cap_b, k):
    a = np.array([res[cap_a][i] <= k for i in ids], float)
    b = np.array([res[cap_b][i] <= k for i in ids], float)
    d = a - b
    m = d[rng.integers(0, len(d), (5000, len(d)))].mean(1) * 100
    return d.mean() * 100, np.percentile(m, 2.5), np.percentile(m, 97.5)


def transfer(name, split_fn):
    A = [i for i in clean if split_fn(i)]
    B = [i for i in clean if not split_fn(i)]
    print("\n" + "=" * 86)
    print(f"{name}   |A|={len(A)}  |B|={len(B)}")
    print("=" * 86)
    for src, dst, ls, ld in ((A, B, "A", "B"), (B, A, "B", "A")):
        if len(src) < 10 or len(dst) < 10:
            print(f"  {ls}->{ld}: too few bugs, skipped")
            continue
        cap = pick_cap(src)
        own = pick_cap(dst)
        d1, lo1, hi1 = boot(dst, cap, 0.25, 1)
        d10, lo10, hi10 = boot(dst, cap, 0.25, 10)
        print(f"  tuned on {ls} (n={len(src)}) -> evaluated on {ld} (n={len(dst)})")
        print(f"    cap chosen on {ls}: {cap*100:g}%   "
              f"cap {ld} would have chosen for itself: {own*100:g}%   "
              f"{'SAME' if cap == own else 'DIFFERENT'}")
        print(f"    held-out R@1  {rec(dst,0.25,1):5.1f}% -> {rec(dst,cap,1):5.1f}%   "
              f"d={d1:+.1f} [{lo1:+.1f},{hi1:+.1f}]"
              f"{'  SIG' if lo1 > 0 else ''}")
        print(f"    held-out R@10 {rec(dst,0.25,10):5.1f}% -> {rec(dst,cap,10):5.1f}%   "
              f"d={d10:+.1f} [{lo10:+.1f},{hi10:+.1f}]"
              f"{'  SIG' if lo10 > 0 else ''}")


transfer("A.  SUBSYSTEM TRANSFER   A = drivers/   B = everything else",
         lambda i: reg[i] == "drivers")
transfer("B.  ERA TRANSFER         A = reported <= 2008   B = reported >= 2009",
         lambda i: yr[i] <= 2008)

# ------------------------------------------------------------------ C
print("\n" + "=" * 86)
print("C.  LEAVE-ONE-REGION-OUT CASCADE FUSION")
print("=" * 86)
print("  Uses history/prior_ranks.json -- the SAME prior the deployed pipeline")
print("  uses -- and the identical cascade rule as history/fusion_v2.py, so the")
print("  '(none)' row must reproduce the published numbers exactly.")

HRANK = os.path.join(ROOT, "history/prior_ranks.json")
hist = json.load(open(HRANK))


def agent_lists(name):
    """Identical to fusion_v2.agent_lists: index space, and predictions outside
    the candidate set are dropped (which is what frees top-10 slots)."""
    out = {}
    for line in open(os.path.join(RES, name + ".jsonl")):
        r = json.loads(line)
        if not r.get("paths"):
            continue
        p_ = r.get("reranked_files") or r.get("predicts") or []
        out[str(r["id"])] = [fidx[x] for x in p_ if x in fidx]
    return out


SYS = {"SWE-Agent": "baselines/sweagent_4o",
       "Agentless": "baselines/agentless_4o",
       "AutoCodeRover": "baselines/autocoderover_4o",
       "SWE-Agent+LinuxFL+": "merging_results/sweagent_rerank"}
AG = {k: agent_lists(v) for k, v in SYS.items()}
TRUTH = {i: fidx[bugs[i]["paths"][0]] for i in clean}
HTOP = {b: {int(f): r + 1 for r, f in enumerate(hist[b]["top"])}
        for b in hist if b in bugs}


def hit(order, t, k):
    return 1 if t in order[:k] else 0


def pair(sysname, b):
    al = AG[sysname][b]
    seen = set(al)
    tail = [f for f, _ in sorted(HTOP[b].items(), key=lambda kv: kv[1])
            if f not in seen]
    return al, al + tail, TRUTH[b]


regions = sorted({reg[i] for i in clean},
                 key=lambda r: -sum(1 for i in clean if reg[i] == r))

for sysname in SYS:
    ids = [i for i in clean if i in AG[sysname] and i in HTOP]
    print(f"\n  {sysname}  (n={len(ids)})")
    print(f"    {'held out':<12}{'n kept':>7}{'base R@10':>11}{'fused R@10':>12}"
          f"{'delta':>8}   95% CI")

    def row(label, keep):
        b = np.array([hit(pair(sysname, i)[0], pair(sysname, i)[2], 10)
                      for i in keep], float)
        f = np.array([hit(pair(sysname, i)[1], pair(sysname, i)[2], 10)
                      for i in keep], float)
        d = f - b
        m = d[rng.integers(0, len(d), (5000, len(d)))].mean(1) * 100
        lo, hi = np.percentile(m, [2.5, 97.5])
        print(f"    {label:<12}{len(keep):>7}{b.mean()*100:>10.1f}%"
              f"{f.mean()*100:>11.1f}%{d.mean()*100:>+8.1f}   [{lo:+.1f},{hi:+.1f}]"
              f"{'  SIG' if lo > 0 else ''}")

    row("(none)", ids)
    for r in regions:
        keep = [i for i in ids if reg[i] != r]
        if len(keep) < 20 or len(keep) == len(ids):
            continue
        row(r, keep)

print("""
  READING. drivers/ is 74% of the clean bugs. If the gain survives removing it,
  the effect is not carried by one code region. Neither this nor A/B above
  speaks to other projects; cross-project transfer remains untested.""")

out = os.path.join(ROOT, "history/transfer_results.json")
json.dump({"caps": CAPS,
           "ranks_by_cap": {str(c): res[c] for c in CAPS}},
          open(out, "w"))
print(f"\n  wrote {out}")
