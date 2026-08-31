#!/usr/bin/env python3
"""
Within-benchmark replication across input-condition families.

MOTIVATION. The paper pools 16 published LinuxFLBench configurations when
reporting the leakage gap and the reachability gradient. Two criticisms follow:
(a) the 16 configurations are not statistically independent (same 250 bugs), and
(b) a pooled effect can be produced by one family of systems.

This script re-runs the paper's two diagnostic findings SEPARATELY within each
input-condition family, so replication can be assessed across conditions that
differ in what the system is actually given as input:

  A. baselines        (3 configs) -- bug report only
  B. merging          (6 configs) -- report + merge/rerank stage
  C. scaling-dir      (3 configs) -- directory-scaling protocol
  D. scaling-guess    (4 configs) -- report + mailing-list summary + cause guesses

Family D is the important one: it supplies STRICTLY MORE input text than family
A. If the leakage gap and the reachability gradient are artefacts of thin input,
they should shrink in D. If they persist, the findings are robust to how much
context the system receives.

This is a robustness analysis WITHIN one benchmark. It is NOT a second
benchmark and is not reported as one: every family scores the same 250 bugs
against the same ground truth, so the families share bug-level variance and
their effects are correlated by construction. Bug-level bootstrap CIs are
reported per family; no cross-family significance test is performed, because
the families are not independent samples.

Run: python3 history/crossconfig_replication.py
"""
import os, re, csv, json, math, pickle
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
CAND = os.path.join(ROOT, "audit/.cache/candidates.pkl")
RES = os.path.join(ROOT, "data/LinuxFLBench/results")
LBL = "/tmp/labels_clean.csv"
OUT = os.path.join(ROOT, "history/crossconfig_results.json")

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

FAMILIES = {
    "A baselines (report only)": [
        "baselines/sweagent_4o", "baselines/agentless_4o",
        "baselines/autocoderover_4o"],
    "B merging (+rerank)": [
        "merging_results/sweagent_rerank", "merging_results/agentless_rerank",
        "merging_results/autocoderover_rerank",
        "merging_results/sweagent_merge_results_filtered",
        "merging_results/agentless_merge_results_filtered",
        "merging_results/autocoderover_merge_results_filtered"],
    "C scaling-dir": [
        "scaling_results/dir/sweagent_scaling",
        "scaling_results/dir/agentless_scaling",
        "scaling_results/dir/autocoderover_scaling"],
    "D scaling-guess (+mails+cause)": [
        "scaling_results/guess/sweagent_scale_with_guess_with_mails",
        "scaling_results/guess/agentless_scale_with_guess_with_mails",
        "scaling_results/guess/autocoderover_scale_with_guess_with_mails",
        "scaling_results/guess/gpt_scale_with_guess"],
}

# ------------------------------------------------------- lexical reachability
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
    PI[t] = idx
    PW[t] = (idf * (K1 + 1.0) / (1.0 + K1 * (1 - B + B * dl[idx] / avg))).astype(np.float32)


def lex_scores(rep):
    s = np.zeros(N, np.float32)
    for t in tok(rep):
        i = PI.get(t)
        if i is not None:
            s[i] += PW[t]
    return s


def load(name):
    out = {}
    for line in open(os.path.join(RES, name + ".jsonl")):
        r = json.loads(line)
        if not r.get("paths"):
            continue
        p = r.get("reranked_files") or r.get("predicts") or []
        out[str(r["id"])] = [fidx[x] for x in p if x in fidx]
    return out


def top1(lst, t):
    return 1 if lst and lst[0] == t else 0


def boot_diff(a, b, iters=5000, seed=0):
    """bug-level bootstrap on a difference of two independent group means"""
    if len(a) < 3 or len(b) < 3:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = a.mean() - b.mean()
    ms = (a[rng.integers(0, len(a), (iters, len(a)))].mean(1)
          - b[rng.integers(0, len(b), (iters, len(b)))].mean(1)) * 100
    return d * 100, float(np.percentile(ms, 2.5)), float(np.percentile(ms, 97.5))


# reachability rank of the true file, conservative tie convention (paper's)
print("computing lexical reachability for all evaluable bugs...", flush=True)
REACH, TRUTH = {}, {}
for b, rec in bugs.items():
    if not rec.get("paths") or rec["paths"][0] not in fidx:
        continue
    t = fidx[rec["paths"][0]]
    s = lex_scores(f"{rec.get('title','')} {rec.get('description','')}")
    REACH[b] = int((s > s[t]).sum()) + int((s == s[t]).sum())
    TRUTH[b] = t

BANDS = [(1, 100, "rank 1-100"), (101, 1000, "rank 101-1000"), (1001, 10**9, "rank >1000")]
results = {}

print()
print("=" * 104)
print("EXPERIMENT A -- LEAKAGE GAP, REPLICATED WITHIN EACH INPUT-CONDITION FAMILY")
print("=" * 104)
print("H: reports naming the faulty file inflate top-1 accuracy in every family,")
print("   including family D which receives strictly more input context.")
print()
print(f"{'family':<32}{'cfgs':>5}{'n_leak':>8}{'n_clean':>9}{'acc_leak':>10}{'acc_clean':>11}   {'gap [95% CI]':>24}")
print("-" * 104)
for fam, cfgs in FAMILIES.items():
    L, C = [], []
    for c in cfgs:
        d = load(c)
        for b, lst in d.items():
            if b not in TRUTH:
                continue
            h = top1(lst, TRUTH[b])
            (L if b in leaked else C).append(h)
    g, lo, hi = boot_diff(L, C)
    sig = "*" if lo == lo and lo > 0 else " "
    results[fam] = {"leak_n": len(L), "clean_n": len(C),
                    "acc_leak": float(np.mean(L)) * 100, "acc_clean": float(np.mean(C)) * 100,
                    "gap": g, "lo": lo, "hi": hi}
    print(f"{fam:<32}{len(cfgs):>5}{len(L):>8}{len(C):>9}{np.mean(L)*100:>9.1f}%{np.mean(C)*100:>10.1f}%   "
          f"{g:>+7.1f} [{lo:+.1f},{hi:+.1f}]{sig}")

print()
print("=" * 104)
print("EXPERIMENT B -- REACHABILITY GRADIENT, REPLICATED WITHIN EACH FAMILY (clean bugs only)")
print("=" * 104)
print("H: accuracy declines monotonically as the true file's lexical rank worsens,")
print("   in every family. Monotonic decline in D too => not an artefact of thin input.")
print()
print(f"{'family':<32}" + "".join(f"{lab:>18}" for _, _, lab in BANDS) + f"{'monotonic?':>13}")
print("-" * 104)
for fam, cfgs in FAMILIES.items():
    band_hits = {lab: [] for _, _, lab in BANDS}
    for c in cfgs:
        d = load(c)
        for b, lst in d.items():
            if b not in TRUTH or b in leaked:
                continue
            r = REACH[b]
            for lo_, hi_, lab in BANDS:
                if lo_ <= r <= hi_:
                    band_hits[lab].append(top1(lst, TRUTH[b]))
                    break
    means = []
    cells = ""
    for _, _, lab in BANDS:
        v = band_hits[lab]
        m = np.mean(v) * 100 if v else float("nan")
        means.append(m)
        cells += f"{m:>13.1f}% (n={len(v)})".rjust(18) if v else f"{'n/a':>18}"
    mono = all(means[i] >= means[i + 1] for i in range(len(means) - 1))
    results[fam]["bands"] = means
    results[fam]["monotonic"] = bool(mono)
    print(f"{fam:<32}{cells}{('YES' if mono else 'no'):>13}")

json.dump(results, open(OUT, "w"), indent=2)
print()
print("NOTE: families share the same 250 bugs and are therefore correlated;")
print("      these are robustness replications, not independent samples.")
print(f"\nsaved -> {OUT}")
