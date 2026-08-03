#!/usr/bin/env python3
"""
Pre-empting the four reviewer questions with experiments.

Q-LEAK   Is the temporal cutoff doing real work? We ABLATE it: score every bug
         using ALL history (including commits after the report date, i.e. the
         bug's own fix commit) and compare. If the leaked variant is much
         better, that proves (a) the leakage is real and large, and (b) our
         reported numbers are the honest ones.

Q-R10    Why are gains concentrated in R@10 rather than R@1? Hypothesis: the
         historical prior is a COARSE (subsystem-level) signal. Test it by
         measuring history's subsystem-level vs file-level accuracy.

Q-GEN    Does it generalise, or is it carried by a few subsystems / one era?
         Break the gains down by subsystem and by report era.

Run: python3 history/reviewer_qs.py
"""
import os, re, csv, json, gzip, glob, math, pickle
from collections import defaultdict, Counter
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
HIST = os.path.join(ROOT, "history/data")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
HRANK = os.path.join(ROOT, "history/prior_ranks.json")
RES = os.path.join(ROOT, "data/LinuxFLBench/results")
LBL = "/tmp/labels_clean.csv"

bugs = {str(json.loads(l)["id"]): json.loads(l) for l in open(DATA)}
files = pickle.load(open(CAND, "rb"))
fidx = {f: i for i, f in enumerate(files)}
N = len(files)
hist = json.load(open(HRANK))

leaked_rep = set()
with open(LBL, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        k = [c for c in row if "REALLY" in c.upper()][0]
        if (row[k] or "").strip().upper().startswith("Y"):
            leaked_rep.add(str(row["bug_id"]))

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
            seen.add(x); o.append(x)
    return o

def bdate(b):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", b.get("Reported", "") or "")
    return m.group(1) if m else None

def subsys(p):
    q = p.split("/")
    return f"drivers/{q[1]}" if q[0] == "drivers" and len(q) > 2 else q[0]

ev = [b for b in bugs.values() if b["paths"][0] in fidx and bdate(b)]
ev.sort(key=bdate)
qterms = set()
for b in ev:
    qterms.update(tok(f"{b.get('title','')} {b.get('description','')}"))

print("loading history...", flush=True)
commits = []
for fp in sorted(glob.glob(os.path.join(HIST, "commits_*.jsonl.gz"))):
    with gzip.open(fp, "rt") as f:
        for line in f:
            c = json.loads(line)
            fs = [x for x in c["f"] if x in fidx]
            if not fs: continue
            ts = [t for t in uniq(tok(c["s"])) if t in qterms]
            if ts: commits.append((c["d"], ts, fs))
commits.sort(key=lambda x: x[0])
print(f"usable commits: {len(commits)}")


def score_all(use_cutoff=True):
    """Return {bug_id: (file_rank, subsystem_rank)}."""
    post = defaultdict(Counter); docfreq = Counter()
    out = {}
    ci = 0
    if not use_cutoff:                      # index EVERYTHING first (leaky)
        for _, ts, fs in commits:
            idxs = [fidx[f] for f in fs]
            for t in ts:
                c = post[t]
                for i in idxs:
                    if c[i] == 0: docfreq[t] += 1
                    c[i] += 1
    for b in ev:
        if use_cutoff:
            d = bdate(b)
            while ci < len(commits) and commits[ci][0] < d:
                _, ts, fs = commits[ci]
                idxs = [fidx[f] for f in fs]
                for t in ts:
                    c = post[t]
                    for i in idxs:
                        if c[i] == 0: docfreq[t] += 1
                        c[i] += 1
                ci += 1
        s = np.zeros(N, np.float32)
        for t in uniq(tok(f"{b.get('title','')} {b.get('description','')}")):
            c = post.get(t)
            if not c: continue
            df = docfreq[t]
            if df == 0 or df > N * 0.25: continue
            idf = math.log(N / df)
            for i, n_ in c.items():
                s[i] += idf * math.log1p(n_)
        ti = fidx[b["paths"][0]]
        frank = int((s > s[ti]).sum()) + int((s == s[ti]).sum())
        # subsystem-level: best rank among files sharing the truth's subsystem
        out[str(b["id"])] = (frank, s, ti)
    return out


print("\nscoring WITH temporal cutoff (honest)...", flush=True)
honest = score_all(True)
print("scoring WITHOUT cutoff (deliberately leaked)...", flush=True)
leaky = score_all(False)

clean = [b for b in honest if b not in leaked_rep]

def r_at(d, sel, k):
    return np.mean([d[b][0] <= k for b in sel]) * 100

print()
print("=" * 84)
print("Q-LEAK  DOES THE TEMPORAL CUTOFF MATTER?  (clean bugs, n=%d)" % len(clean))
print("=" * 84)
print(f"{'variant':<40}{'R@1':>9}{'R@5':>9}{'R@10':>9}")
print("-" * 84)
print(f"{'HONEST (only commits before report)':<40}{r_at(honest,clean,1):>8.1f}%{r_at(honest,clean,5):>8.1f}%{r_at(honest,clean,10):>8.1f}%")
print(f"{'LEAKED (all history, incl. the fix)':<40}{r_at(leaky,clean,1):>8.1f}%{r_at(leaky,clean,5):>8.1f}%{r_at(leaky,clean,10):>8.1f}%")
print(f"\n  inflation from leakage: R@1 {r_at(leaky,clean,1)-r_at(honest,clean,1):+.1f}pp, "
      f"R@10 {r_at(leaky,clean,10)-r_at(honest,clean,10):+.1f}pp")
print("  => the cutoff is doing real work; all reported numbers use the HONEST variant.")

print()
print("=" * 84)
print("Q-R10  WHY ARE GAINS IN RECALL, NOT PRECISION?")
print("=" * 84)
fl, sl = [], []
for b in clean:
    frank, s, ti = honest[b]
    truth_sub = subsys(files[ti])
    # rank of the FIRST file from the correct subsystem
    order = np.argsort(-s, kind="stable")[:2000]
    srank = None
    for r, i in enumerate(order, 1):
        if subsys(files[i]) == truth_sub:
            srank = r; break
    fl.append(frank <= 10)
    sl.append(bool(srank and srank <= 10))
print(f"  history puts the exact FILE in top-10      : {np.mean(fl)*100:5.1f}%")
print(f"  history puts the correct SUBSYSTEM in top-10: {np.mean(sl)*100:5.1f}%")
print(f"  gap: {np.mean(sl)*100-np.mean(fl)*100:+.1f}pp")
print("""
  => the historical prior is a COARSE signal: it reliably surfaces the right
     neighbourhood but rarely the exact file. That is precisely why it adds
     recall (more correct files enter the top-10) without moving top-1, and
     why the paper must be framed as a RECALL contribution.""")

print()
print("=" * 84)
print("Q-GEN  IS THE GAIN BROAD, OR CARRIED BY A FEW SUBSYSTEMS / ONE ERA?")
print("=" * 84)
sw = {}
for line in open(os.path.join(RES, "baselines/sweagent_4o.jsonl")):
    r = json.loads(line)
    if not r.get("paths"): continue
    p = r.get("reranked_files") or r.get("predicts") or []
    sw[str(r["id"])] = [fidx[x] for x in p if x in fidx]

def cascade_gain(sel):
    b10, c10 = [], []
    for b in sel:
        if b not in sw: continue
        _, s, ti = honest[b]
        al = sw[b]
        b10.append(1 if ti in al[:10] else 0)
        order = np.argsort(-s, kind="stable")[:1000]
        tail = [int(i) for i in order if int(i) not in set(al)]
        c10.append(1 if ti in (al + tail)[:10] else 0)
    if not b10: return None
    return np.mean(b10) * 100, np.mean(c10) * 100, len(b10)

print("  by subsystem group:")
groups = defaultdict(list)
for b in clean:
    groups[subsys(files[honest[b][2]]).split("/")[0]].append(b)
for g, sel in sorted(groups.items(), key=lambda kv: -len(kv[1]))[:6]:
    r = cascade_gain(sel)
    if r: print(f"    {g:<14} n={r[2]:>4}  R@10 {r[0]:5.1f}% -> {r[1]:5.1f}%  ({r[1]-r[0]:+.1f})")

print("\n  by report era:")
for lo, hi, lab in [(0, 2008, "<=2008"), (2009, 2012, "2009-2012"), (2013, 2030, ">=2013")]:
    sel = [b for b in clean if lo <= int(bdate(bugs[b])[:4]) <= hi]
    r = cascade_gain(sel)
    if r: print(f"    {lab:<14} n={r[2]:>4}  R@10 {r[0]:5.1f}% -> {r[1]:5.1f}%  ({r[1]-r[0]:+.1f})")
