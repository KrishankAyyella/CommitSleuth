# Science Audit — 11 August 2026

Triggered by the unresolved Table 3 / Table 5 discrepancy, then widened to a
full re-execution of every analysis script against the reported numbers, with
the freeze lifted.

**Headline: every central finding survives. Two get stronger. Seven reported
numbers were wrong and are corrected below.**

Nothing here was taken on trust from a previous run. Every value was regenerated
today from `data/LinuxFLBench` and `history/data*` on this machine.

---

## Part A — What reproduced exactly

| Claim | Script | Status |
|---|---|---|
| Validation anchors 41.6 / 36.8 / 38.8 / 52.4 | `audit/VERIFY.py` | ✅ 24 assertions, 0 failures |
| Leakage gap 89.0 vs 35.1 = +53.9pp | `audit/VERIFY.py` | ✅ |
| R@5 +40.1, R@10 +38.3 | `audit/VERIFY.py` | ✅ |
| Permutation *p* = 0.0001, 200 random splits mean +0.29 / max 21.0 | `audit/VERIFY.py` | ✅ |
| Detector precision 89.5% (34/38) | `labels/labels_verified.csv` | ✅ |
| Granularity gap under 3 subsystem definitions | `audit/VERIFY.py` | ✅ |
| Code-blind recovers 42.9% of R@1, 61.1% of R@10 | `audit/codeblind.py` | ✅ |
| df cap: 8.5% → 21.3% R@1 on held-out | `history/dfcap_tuned.py` | ✅ |
| ΔR@1 +12.8 [+4.3, +23.4], 6 helped 0 hurt | `history/dfcap_tuned.py` | ✅ *(now scripted — see C1)* |
| **Cascade fusion, all four rows and all four CIs** | `history/fusion_v2.py` | ✅ exact |
| Temporal cutoff: removing it drops R@1 10.3 → 5.1 | `history/reviewer_qs.py` | ✅ |
| Coarseness: 27.4% file vs 67.5% subsystem, +40.2pp | `history/reviewer_qs.py` | ✅ |
| Subsystem and era breakdown | `history/reviewer_qs.py` | ✅ |
| Ablation (a), all five rows | `history/ablate2.py` | ✅ |
| Corpus: subjects 28.2, full 17.1, ≤8 terms 21.4 | `history/corpus_sweep.py` | ✅ |
| RRF point estimate 39.3% → 29.1% | `history/rank_fusion.py` | ✅ |

The method — cascade fusion — is fully intact. Not one fusion number moved.

---

## Part B — Seven errors, with cause and correction

### E1 · Two different tie-breaking conventions were mixed

**The original question.** Table 3 implied 21/56/40 bugs across the reachability
bands; Table 5 stated 18/56/43.

**Cause, established by `audit/band_reconcile.py`.** Both tables rank the same
55,054 files with the same BM25 index over the same 117 bugs — the populations
are provably identical. They differ only in how a tie is scored:

```
audit/mechanism.py   rank = (# strictly better) + 1          optimistic
history/fuse.py      rank = (# strictly better) + (# tied)   pessimistic
```

This matters far more than it looks, because BM25 over short path strings ties
heavily: **median tie group 37 files, mean 8,261, and 82.1% of bugs affected.**
On average **80.4% of the 55,054 files score exactly zero** for a given report —
they share no token with it, so their relative order is arbitrary.

Six bugs change band, all in the same direction. `fs/nfs/dir.c` (bug 15789) is
the clearest: optimistic rank 180, pessimistic rank 55,054. Optimistic scoring
makes a file with no lexical connection whatsoever look reachable at rank 180.

**Correction: adopt pessimistic everywhere.** It is the convention already used
by `prior.py`, `dfcap_tuned.py` and `compare_corpus.py`, and it is the only one
that cannot overstate reachability — which is the property the paper's central
claim rests on.

| | old (optimistic) | **new (pessimistic)** |
|---|---|---|
| lex top-10 | 21 (17.9%), R@1 42.9% | **18 (15.4%), R@1 44.4%** |
| lex 11–1000 | 56 (47.9%), R@1 21.4% | **56 (47.9%), R@1 23.2%** |
| lex >1000 | 40 (34.2%), R@1 12.5% | **43 (36.8%), R@1 11.6%** |
| first/last ratio | 3.4× | **3.8×** |

`audit/rank_convention.py` confirms the decline is monotone and the median
agent pick stays far outside the top 10 under **all three** conventions
(optimistic, average, pessimistic). The finding is not an artefact of the choice.

### E2 · Table 4 was computed over the wrong population

**The dissociation table included the leaked bugs.** `audit/mechanism.py` loops
over `evaluable` (136 bugs) rather than `clean` (117), so the 19 leaked reports —
precisely the ones that name their own file, and therefore the most lexically
salient in the benchmark — were counted. Every neighbouring table uses the 117.

Verified directly: over `evaluable` the script reproduces the published
36.2 / 34.8 / 24.8 with medians 46 / 52 / 111 exactly.

**Correction (117 clean bugs, pessimistic):**

| System | in lexical top-10 | median rank |
|---|---|---|
| SWE-Agent | 36.2% → **29.5%** | 46 → **52** |
| Agentless | 34.8% → **27.8%** | 52 → **78** |
| AutoCodeRover | 24.8% → **19.1%** | 111 → **229** |

**This strengthens the paper.** Removing the reports that name the answer makes
agent selections look *less* lexically driven, not more. AutoCodeRover's median
pick more than doubles.

### E3 · Table 5's history column was pre-tuning

The complementarity table reported 50.0 / 32.1 / 11.6, generated when
`prior_ranks.json` held the original 25% cap. That file now holds the tuned
0.2% cap — the cap the deployed method actually uses, and the one
`fusion_v2.py` reads.

**Correction:** 50.0 / 32.1 / 11.6 → **66.7 / 46.4 / 16.3**.

This also strengthens the paper: in the hardest band, where the lexical signal is
exhausted, the prior recovers 16.3% rather than 11.6%.

### E4 · The signal correlation was stale

Same cause as E3. Rank correlation between the lexical and historical signals:
**+0.178 → +0.305**.

This one cuts against us. The paper says the correlation is "low enough that they
are not substitutes." At +0.305 that sentence needs softening — the signals are
still weakly correlated and the band analysis remains the real evidence for
complementarity, but the correlation is no longer negligible.

### E5 · The standalone retriever numbers were stale and mis-attributed

Two distinct problems in one table.

**Stale values** (all clean bugs, `history/fusion_v2.py` / `rank_fusion.py`):

| Configuration | published | **current** |
|---|---|---|
| history only | 10.3 / 19.8 / 27.6 | **17.1 / 29.1 / 38.5** |
| lex + content + history | 18.8 / 35.0 / 47.9 | **14.5 / 31.6 / 43.6** |
| lexical only | 4.3 / 11.1 / 17.9 | 4.3 / 11.1 / 17.9 ✅ |

**Mis-attribution.** The significant deltas "+11.1 R@1, +23.1 R@10" were
attached to *lex + content + history*. They belong to **lex + history**:

- lex+hist vs lexical: ΔR@1 **+11.1 [+5.1, +17.1]** ✓, ΔR@10 **+22.2 [+14.5, +30.8]** ✓
- adding history to lex+content: ΔR@10 **+19.7 [+11.1, +28.2]** ✓

**Consequence for a claim in §7.3.** The paper says the model-free retriever
"matches SWE-Agent (47.0%)" on top-10 recall. At 43.6% it does not. It still
exceeds Agentless (39.3%) and AutoCodeRover (35.9%), and the argument — that much
of what top-10 recall measures here is obtainable without a model — survives in
weaker form. The sentence must be rewritten.

### E6 · One ablation row had no reproducing script, and was wrong

`history/compare_corpus.py` hard-codes `MAX_TERMS_PER_COMMIT = 30` and a 25% df
cap. It therefore cannot produce the row "full messages, tight df cap →
13.7% R@1 / 35.0% R@10", which appears in `RESULTS.md`, `PAPER.md`, `DOSSIER.md`
and all three drafts. Nothing in the repository could produce it.

`history/corpus_sweep.py` (new) parameterises both constants and runs the
configuration properly. It also adds the control that was missing: subjects
measured at the *same* tight cap.

| Configuration | published | **measured** |
|---|---|---|
| subjects, 25% cap | 10.3 / 28.2 | 10.3 / 28.2 ✅ |
| full messages, 25% cap | 2.6 / 17.1 | 2.6 / 17.1 ✅ |
| full messages, ≤8 terms | 3.4 / 21.4 | 3.4 / 21.4 ✅ |
| full messages, **0.2% cap** | 13.7 / 35.0 | **17.1 / 38.5** |
| subjects, **0.2% cap** *(control, never run)* | — | **17.1 / 38.5** |

**The conclusion survives and is now better supported than before.** At the same
tight cap, bodies and subjects are statistically indistinguishable:
ΔR@1 **+0.0 [−4.3, +4.3]**, ΔR@10 **+0.0 [−6.8, +7.7]**. The benefit really does
belong to the cap and not to the extra words — which is exactly what the paper
argued, now with the control that proves it.

### E7 · The RRF confidence interval does not reproduce

Published [−18.8, −1.7]; `history/rank_fusion.py` today gives **[−17.1, −2.6]**.
The point estimate (39.3% → 29.1%) is exact, and both intervals exclude zero, so
the negative result stands. The published interval appears to come from a run
with a different bootstrap seed.

---

## Part C — Repository changes made

**C1 · `history/dfcap_tuned.py` extended.** It computed a bootstrap CI for R@10
only, so the paper's headline R@1 claim (+12.8 [+4.3, +23.4], 6 helped 0 hurt)
had no reproducing script. It now reports paired CIs and helped/hurt counts at
R@1, R@5 and R@10. The claim reproduces exactly.

**C2 · `audit/band_reconcile.py` added.** Isolates the tie-breaking cause,
proves the two populations are identical, and lists the six bugs that move.

**C3 · `audit/rank_convention.py` added.** Recomputes every lexical-rank
statistic under all three tie conventions and writes
`audit/results/rank_convention.json`. Demonstrates the central finding is
convention-independent.

**C4 · `history/corpus_sweep.py` added.** Parameterises corpus, term cap and df
cap; makes every claimed ablation row reproducible and supplies the missing
control.

**No analysis logic was altered.** The three new scripts read the same data and
reuse the existing scoring code verbatim; the one edit to an existing script adds
reporting only.

---

## Part D — What this means for the paper

**Nothing in the diagnosis or the method is retracted.** Specifically:

- The 53.9-point leakage gap is untouched and independently verified.
- The reachability gradient holds, and is steeper than reported (3.8× not 3.4×).
- The dissociation holds, and is stronger than reported under every convention.
- Cascade fusion's four rows and four intervals are exact.
- The temporal-safety result is exact.
- The subjects-over-bodies design choice is confirmed, with a better control.

**Three things must change in the writing beyond the numbers:**

1. The complementarity correlation is +0.305, not +0.178. "Not substitutes" is
   still defensible; "essentially uncorrelated" would not be.
2. The model-free retriever does not match SWE-Agent's top-10 recall.
3. The paper should state its tie-breaking convention explicitly and note the
   robustness check — reviewers who know IR will ask, and the answer is good.

**One thing became a strength.** The tie structure — 80.4% of files scoring zero,
median tie group 37 — is itself evidence for the paper's thesis that path-based
lexical matching is a very coarse instrument at kernel scale. It belongs in the
paper rather than in a footnote.

---

## Part E · Status of the other drafts

`paper/` and `draft2/` now contain superseded numbers. They are marked as such
rather than silently corrected, so no version is ambiguous about which record it
reflects. `draft3/` is corrected in place and is the basis for `draft4/`.

---

# Addendum — 11 Aug 2026, second pass

## Cross-project validation: attempted, not possible

The sandbox has no network access (DNS resolution fails for huggingface.co,
github.com, pypi.org). SWE-bench Lite could not be downloaded and no second
repository could be cloned. **Cross-project generalisation therefore remains
untested, and the paper says so without substitute.** This is recorded here so
that the absence is understood as a hard constraint rather than an oversight.

## What was tested instead: `history/transfer.py`

The single-benchmark objection has two parts. Part (i), other projects, is
untestable here. Part (ii) — is the result an artefact of one code region, one
era, or a parameter fitted to the whole sample — is testable, and was.

The `(none)` rows of experiment C reproduce the published cascade numbers
**exactly** (58.1 / 49.6 / 51.3 / 73.5, deltas +11.1 / +10.3 / +15.4 / +2.6),
which is the check that the harness is measuring the same thing the paper
reports. Two implementation traps had to be matched to get there: the pipeline
works in file-index space, and it silently drops agent predictions that fall
outside the 55,054-file candidate set, which is what frees slots in the top ten.

### Finding 1 — the gain is concentrated in `drivers/` (new limitation)

Holding out any smaller subsystem leaves the gain intact or slightly larger.
Holding out `drivers/`, which is 74% of the clean bugs, collapses it: on the 31
remaining bugs the gain is +3.2 (SWE-Agent), +3.2 (Agentless), +9.7
(AutoCodeRover) and +0.0 (LinuxFL+), none significant.

This **weakens** the paper and is now disclosed in §7.6 and the threats section.
Whether driver code genuinely suits the method — it is the most churn-heavy part
of the tree, so its files carry the richest commit vocabulary — or 31 bugs are
simply too few, cannot be separated with this data, and the paper says so.

### Finding 2 — the cap's tightness transfers, its value does not

Tuning the document-frequency cap on one partition and applying it unchanged to
a disjoint one: every partition selects 0.2–0.5%, all far from the original 25%,
but no two partitions select the same value. A foreign cap still beats the 25%
baseline, significantly in two of four directions (largest +10.4 R@1
[+3.0,+19.4]).

So the *finding* that a tight cap is necessary generalises across region and
era; the *setting* should be retuned per deployment. Also disclosed in §7.6.

## Net effect

This pass made the paper more honest rather than stronger. It adds one real
limitation, qualifies the headline, and supplies the leave-one-out analysis a
reviewer would otherwise demand. Nothing previously reported was found to be
wrong.
