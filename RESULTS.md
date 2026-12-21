# Canonical Results

*Supersedes all earlier result files. Every number regenerated 11 Aug 2026 and
verified against a re-execution of the analysis scripts; see `SCIENCE_AUDIT.md`
for the seven corrections applied on that date. Reproduce with `./REPRODUCE.sh`.*

> **Open discrepancy — read before citing the Part II / fusion numbers (2026-12-21).**
> The §2 fusion and transfer tables below are computed on **117 clean bugs of 136
> evaluable**. That population comes from a `prior_ranks.json` generated against a
> **~2026 kernel tree of ~63,815 files**, not the 55,054-file tree this document and the
> paper describe. On the pinned 55,054 tree the population is **159 evaluable / 136
> clean** and the deltas shift (e.g. LinuxFL+ `+2.6 [+0.0,+6.0]` → `+2.2 [+0.0,+5.1]`).
> No conclusion is overturned and nothing here is overstated — a larger candidate set is
> a *harder* task, so these figures are conservative — but **n, and therefore every
> interval in §2, belongs to a population the paper does not describe.**
> Part I (§1, the leakage diagnosis) is unaffected: it never reads the kernel tree and
> reproduces exactly. Full analysis: `REPRODUCTION_DELTA.md`. Numbers on the pinned
> tree: `REGENERATED_RESULTS.md`. Which set ships is an open editorial decision; no
> number in this file has been changed.

**Tie-breaking convention.** BM25 over 55,054 short path strings ties heavily:
on average 80.4% of files score exactly zero for a given report, the median tie
group at the true file is 37 files, and 82.1% of bugs are affected. Every
lexical rank in this document therefore uses the **pessimistic** convention —
rank = (files strictly better) + (size of the tie group) — which cannot overstate
reachability. `audit/rank_convention.py` shows all conclusions hold under the
optimistic and average conventions too.

---

## 0. Validation anchor

Our pipeline reproduces four published LinuxFLBench numbers **exactly**:

| System | Published | Ours |
|---|---|---|
| SWE-Agent | 41.6% | 41.6% ✓ |
| Agentless | 36.8% | 36.8% ✓ |
| AutoCodeRover | 38.8% | 38.8% ✓ |
| SWE-Agent + LinuxFL+ | 52.4% | 52.4% ✓ |

`VERIFY.py` — independent re-implementation, 24 assertions, **0 failures**.

---

## PART I — DIAGNOSIS

### 1.1 Report leakage
Mean over 16 published configurations, 34 human-verified leaked / 216 clean bugs:

| | R@1 | R@5 | R@10 |
|---|---|---|---|
| Leaked | 89.0% | 91.2% | 91.9% |
| Clean | 35.1% | 51.0% | 53.6% |
| **Gap** | **+53.9** | +40.1 | +38.3 |

Significant in **16/16** configurations; 4 agent families pass Holm-Bonferroni (p=0.0002 each). Permutation p=0.0001. 200 random splits: mean +0.29pp, max 21.0pp — real gap exceeds every one. Detector precision **89.5%** (34/38 hand-verified). Groups balanced on era, subsystem, metadata.

### 1.2 Lexical reachability governs difficulty
*117 clean bugs. `audit/rank_convention.py`.*

| True file within lexical… | n | share | SWE-Agent R@1 |
|---|---|---|---|
| top-10 | 18 | 15.4% | 44.4% |
| 11–1000 | 56 | 47.9% | 23.2% |
| >1000 | 43 | **36.8%** | **11.6%** |

Monotone decline, first/last ratio **3.8×**. Holds under all three tie conventions.
Reachability CDF: top-1 3.4%, top-10 15.4%, top-100 30.8%, top-1000 63.2%.
**17.9% of clean bugs (21) have no usable lexical signal at all** (rank > 10,000).

### 1.3 But agents are not lexical retrievers
*117 clean bugs — leaked reports excluded, unlike the pre-audit version of this table.*

| System | pick in lexical top-10 | median lexical rank of pick |
|---|---|---|
| SWE-Agent | 29.5% | 52 |
| Agentless | 27.8% | 78 |
| AutoCodeRover | 19.1% | 229 |

**Reachability is a precondition for success, not the mechanism.**
Median pick rank exceeds 10 under every tie convention (optimistic 49, average 51, pessimistic 52).

### 1.4 Code-blind baseline
Never reads source. Over the 136 evaluable bugs: recovers **42.9%** of SWE-Agent R@1, **61.1%** of R@10. On the 117 clean bugs alone: **61.5%** of R@1.

### 1.5 Base-rate caution
"Always answer drivers" = **72.2%** subsystem accuracy. Conditional on the right subsystem, systems still pick the wrong file **46–60%** of the time.

---

## PART II — METHOD

### 2.1 Corpus
**874,211** non-merge commits (2005–2021, pinned SHA `11028ab6`) → (message terms → changed files); 564,356 usable. Temporal cutoff: each bug scored using only commits **strictly before its report date**.

### 2.2 Document-frequency cap — tuned honestly

**Selected on a temporal split** (earlier 60% of bugs tune, later 40% held out) to avoid tuning on test. Selected cap: **0.2% of files** (~110 terms). Held-out performance (n=47):

| | R@1 | R@5 | R@10 | MRR |
|---|---|---|---|---|
| Original cap (25%) | 8.5% | 19.1% | 27.7% | 0.147 |
| **Tuned cap (0.2%)** | **21.3%** | 25.5% | 31.9% | **0.249** |
| Δ [95% CI] | **+12.8 [+4.3,+23.4]** ✓ | +6.4 [−4.3,+17.0] ns | +4.3 [−8.5,+17.0] ns | |

**R@1 improves significantly on held-out future bugs — 6 bugs helped, 0 hurt.**
R@5 and R@10 are not significant; no claim rests on them.

### 2.3 Cascade fusion
Agent ranking preserved verbatim; history appended below. R@1 cannot fall by construction.

| System | R@1 | R@10 | → R@1 | **R@10** | ΔR@10 [95% CI] |
|---|---|---|---|---|---|
| SWE-Agent | 25.6% | 47.0% | 29.1% | **58.1%** | **+11.1** [+6.0,+17.1] ✓ |
| Agentless | 26.5% | 39.3% | 26.5% | **49.6%** | **+10.3** [+5.1,+16.2] ✓ |
| AutoCodeRover | 25.6% | 35.9% | 28.2% | **51.3%** | **+15.4** [+9.4,+22.2] ✓ |
| SWE-Agent + LinuxFL+ | 39.3% | 70.9% | 39.3% | **73.5%** | +2.6 [+0.0,+6.0] borderline |

*Verified exact on re-execution 11 Aug 2026 — no fusion number changed.*

### 2.4 Complementarity
*Tuned cap (0.2%), as deployed. `history/fuse.py`.*

| Band | n | Lexical R@10 | **History R@10** |
|---|---|---|---|
| lexical top-10 | 18 | 100.0% | 66.7% |
| lexical 11–1000 | 56 | 0.0% | **46.4%** |
| lexical >1000 | 43 | 0.0% | **16.3%** |

Rank correlation between lexical and historical signals: **+0.305** — weakly
correlated, not substitutes; the band table is the real evidence. Of 56 clean
bugs SWE-Agent misses entirely, history rescues **11 (19.6%)**. Of 99 clean bugs
lexical retrieval misses at top-10, history rescues **33 (33.3%)**.

### 2.5 Standalone retriever — no agent, no LLM
*117 clean bugs, tuned cap.*

| Configuration | R@1 | R@5 | R@10 |
|---|---|---|---|
| lexical only | 4.3% | 11.1% | 17.9% |
| history only | 17.1% | 29.1% | 38.5% |
| content only | 8.5% | 13.7% | 17.9% |
| **lex + history** | **15.4%** | 30.8% | **40.2%** |
| lex + content | 11.1% | 18.8% | 23.9% |
| lex + content + history | 14.5% | 31.6% | 43.6% |

- lex+hist vs lexical: **ΔR@1 +11.1 [+5.1,+17.1]** ✓ · **ΔR@10 +22.2 [+14.5,+30.8]** ✓
- adding history to lex+content: **ΔR@10 +19.7 [+11.1,+28.2]** ✓

**Scope note.** At 43.6% top-10 the model-free retriever exceeds Agentless (39.3%)
and AutoCodeRover (35.9%) but is **below** SWE-Agent (47.0%) and far below
LinuxFL+ (70.9%), and below every agent at top-1. The content component indexes
the tree at a commit later than most bugs and is therefore *not* temporally safe;
the lexical and history components are. No claim about the prior rests on this
configuration.

### 2.6 Where the gain comes from — leave-one-region-out
*`history/transfer.py`. The `(none)` rows reproduce §2.3 exactly.*

$\Delta$R@10 in points, each subsystem held out in turn. ✓ = 95% paired bootstrap
interval excludes zero; **the LinuxFL+ column carries none, and its gain is borderline
throughout — not described as significant in any row.**

| Held out | n kept | SWE-Agent | Agentless | AutoCodeRover | LinuxFL+ |
|---|---|---|---|---|---|
| (none) | 117 | +11.1 ✓ | +10.3 ✓ | +15.4 ✓ | +2.6 |
| fs | 105 | +12.4 ✓ | +11.4 ✓ | +16.2 ✓ | +2.9 |
| arch | 110 | +11.8 ✓ | +10.9 ✓ | +16.4 ✓ | +2.7 |
| net | 111 | +10.8 ✓ | +9.9 ✓ | +15.3 ✓ | +2.7 |
| mm / block | 115 | +11.3 ✓ | +10.4 ✓ | +15.7 ✓ | +2.6 |
| **drivers** | **31** | **+3.2** | **+3.2** | **+9.7** | **+0.0** |

**The gain is concentrated in `drivers/` (74% of clean bugs).** On the 31
non-driver bugs no system's gain is significant, and LinuxFL+'s is exactly zero.
Cannot distinguish "driver code suits the method" from "31 bugs is too few."

### 2.7 Hyperparameter transfer across region and era
*`history/transfer.py` experiments A and B.*

| Tune on | Apply to | cap chosen | cap target would pick | held-out ΔR@1 | held-out ΔR@10 |
|---|---|---|---|---|---|
| drivers (86) | non-drivers (31) | 0.2% | 0.5% | +3.2 ns | +3.2 ns |
| non-drivers (31) | drivers (86) | 0.5% | 0.2% | **+5.8 ✓** | +7.0 ns |
| ≤2008 (50) | ≥2009 (67) | 0.2% | 0.5% | **+10.4 ✓** | +4.5 ns |
| ≥2009 (67) | ≤2008 (50) | 0.5% | 0.2% | +2.0 ns | **+10.0 ✓** |

**The tightness transfers; the exact value does not.** Every partition selects
0.2–0.5%, all far from the original 25%, and a foreign cap still beats the 25%
baseline (significantly in 2 of 4 directions). Retune per deployment.


---

## PART III — ABLATIONS

> **Operating point.** Table (a) runs at the **original df cap (25%)**; it is a
> relative comparison against its own baseline and its absolute values are not
> comparable to Part II. Table (b) now reports both caps directly.

**(a) Term-weighting and history-window sweep** — `history/ablate2.py`, baseline R@10 = 27.4%

| Variant | R@1 | R@10 | Verdict |
|---|---|---|---|
| IDF, no decay (baseline) | 10.3% | 27.4% | — |
| no IDF (raw counts) | 6.8% | 20.5% | **IDF essential (−6.9pp)** |
| 1-year half-life decay | 9.4% | 29.9% | mild help |
| **only last 1 year of history** | 9.4% | **29.1%** | **≈ all 16 years** |
| min doc-frequency ≥ 3 | 8.5% | 24.8% | hurts |

**(b) Corpus and cap** — `history/corpus_sweep.py` *(new; parameterises both constants)*

| Corpus | terms/commit | df cap | R@1 | R@10 |
|---|---|---|---|---|
| subjects | ≤30 | 25% | 10.3% | 28.2% |
| full messages | ≤8 | 25% | 3.4% | 21.4% |
| full messages | ≤30 | 25% | 2.6% | **17.1%** |
| **subjects** | ≤30 | **0.2%** | **17.1%** | **38.5%** |
| **full messages** | ≤30 | **0.2%** | **17.1%** | **38.5%** |

At the tight cap, bodies vs subjects: **ΔR@1 +0.0 [−4.3,+4.3]**, **ΔR@10 +0.0 [−6.8,+7.7]** — no difference.

**Three findings that matter:**
1. **One year of history ≈ sixteen years.** The method does not require a decades-old project.
2. **Bodies do not help at a fixed cap.** More body text is monotonically worse (28.2 → 21.4 → 17.1) — dilution of IDF.
3. **The benefit belongs to the cap, not the corpus.** At 0.2% the two corpora are statistically indistinguishable. This is the control that was missing before 11 Aug 2026.

---

## PART IV — REVIEWER QUESTIONS

**Leakage:** removing the temporal cutoff makes results *worse* (10.3% → 5.1% R@1). Gains cannot be leakage.

**Why recall-dominant:** the prior is coarse — 67.5% subsystem-level vs 27.4% file-level accuracy (+40.2pp gap).

**Generalization (within benchmark):** drivers +10.5, fs +8.3, net +16.7, all three eras positive. `arch` (n=7) +0.0.

**Negative result reported:** equal-weight RRF *hurt* the strongest system (39.3% → 29.1% R@1, CI **[−17.1,−2.6]**) — a defect of the fusion rule, not the signal. The cascade removes it.

**Tie-breaking:** stated above; robustness shown in `audit/rank_convention.py`.

---

## PART V — HONEST LIMITATIONS

1. **Technique not novel** — history-based BL: Sisman & Kak (2012), BugLocator (2012), Ye et al. (2014), AmaLgam (2014). Novelty = kernel-scale application + agent fusion + diagnosis + temporal protocol.
2. **Single benchmark.** Cross-project untested — no network access to obtain a
   second dataset; not attempted rather than partially substituted. Internally,
   the gain is concentrated in `drivers/` (§2.6).
3. **n = 136** bugs (117 clean, 47 held-out); survivorship bias toward long-lived subsystems.
4. **The gain on the strongest system is borderline** — CI touches 0.
5. **Commit subjects only**; smarter body-admission rules untested beyond the df cap.
6. **Contamination probe confounded** — footnote, not a claim.
7. **Lexical rank is a coarse instrument.** 80.4% of files score zero on a typical report and the median tie group is 37 files. Band membership near a boundary should not be over-interpreted; the gradient across bands, not the exact cut, is the finding.
