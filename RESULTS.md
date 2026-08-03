# Canonical Results
*Supersedes all earlier scattered result files. Every number verified; reproduce with `./REPRODUCE.sh`.*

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

| True file within lexical… | share | SWE-Agent R@1 |
|---|---|---|
| top-10 | 17.9% | 42.9% |
| 11–1000 | 47.9% | 21.4% |
| >1000 | **34.2%** | **12.5%** |

### 1.3 But agents are not lexical retrievers

| System | pick in lexical top-10 | median lexical rank of pick |
|---|---|---|
| SWE-Agent | 36.2% | 46 |
| Agentless | 34.8% | 52 |
| AutoCodeRover | 24.8% | 111 |

**Reachability is a precondition for success, not the mechanism.**

### 1.4 Code-blind baseline
Never reads source: recovers **42.9%** of SWE-Agent R@1, **61.1%** of R@10.

### 1.5 Base-rate caution
"Always answer drivers" = **72.2%** subsystem accuracy. Conditional on the right subsystem, systems still pick the wrong file **46–60%** of the time.

---

## PART II — METHOD

### 2.1 Corpus
**874,211** non-merge commits (2005–2021, pinned SHA `11028ab6`) → (message terms → changed files). Temporal cutoff: each bug scored using only commits **strictly before its report date**.

### 2.2 Document-frequency cap — tuned honestly

Discovered while ablating: capping how common a term may be substantially improves the prior. **Selected on a temporal split** (earlier 60% of bugs tune, later 40% held out) to avoid tuning on test.

Selected cap: **0.2% of files** (~110). Held-out performance:

| | R@1 | R@5 | R@10 | MRR |
|---|---|---|---|---|
| Original cap (25%) | 8.5% | 19.1% | 27.7% | 0.147 |
| **Tuned cap (0.2%)** | **21.3%** | 25.5% | 31.9% | **0.249** |
| Δ [95% CI] | **+12.8 [+4.3,+23.4]** ✓ | +6.4 ns | +4.3 ns | |

**R@1 improves significantly on held-out future bugs — 6 bugs helped, 0 hurt.**

### 2.3 Cascade fusion
Agent ranking preserved verbatim; history appended below. R@1 cannot fall by construction.

| System | R@1 | R@10 | → R@1 | **R@10** | ΔR@10 [95% CI] |
|---|---|---|---|---|---|
| SWE-Agent | 25.6% | 47.0% | 29.1% | **58.1%** | **+11.1** [+6.0,+17.1] ✓ |
| Agentless | 26.5% | 39.3% | 26.5% | **49.6%** | **+10.3** [+5.1,+16.2] ✓ |
| AutoCodeRover | 25.6% | 35.9% | 28.2% | **51.3%** | **+15.4** [+9.4,+22.2] ✓ |
| SWE-Agent + LinuxFL+ | 39.3% | 70.9% | 39.3% | **73.5%** | +2.6 [+0.0,+6.0] borderline |

### 2.4 Complementarity
Rank correlation between lexical and historical signals: **+0.178**. Of 56 clean bugs SWE-Agent misses entirely, history rescues **11 (19.6%)**.

---

## PART III — ABLATIONS

| Variant | R@1 | R@10 | Verdict |
|---|---|---|---|
| IDF weighting (default) | 10.3% | 28.2% | — |
| no IDF | 6.8% | 20.5% | **IDF essential (−6.9pp)** |
| 1-year half-life decay | 9.4% | 29.9% | mild help |
| **only last 1 year of history** | 9.4% | **29.1%** | **≈ all 16 years** |
| min doc-frequency ≥ 3 | 8.5% | 24.8% | hurts |
| **full commit messages** | 2.6% | 17.1% | **rejected — dilution** |
| full messages, tight df cap | 13.7% | 35.0% | ≈ subjects at same cap → **gain is the cap, not the bodies** |

**Two findings that matter:**
1. **One year of history ≈ sixteen years.** The method does not require a decades-old project.
2. **Bodies do not help.** Subjects are curated, high-signal summaries; body prose dilutes IDF. The apparent gain from bodies disappears once the df cap is applied to subjects too.

---

## PART IV — REVIEWER QUESTIONS

**Leakage:** removing the temporal cutoff makes results *worse* (10.3% → 5.1% R@1). Gains cannot be leakage.

**Why recall-dominant:** the prior is coarse — 67.5% subsystem-level vs 27.4% file-level accuracy (+40.2pp gap).

**Generalization (within benchmark):** drivers +10.5, fs +8.3, net +16.7, all three eras positive. `arch` (n=7) +0.0.

**Negative result reported:** equal-weight RRF *hurt* SOTA (39.3%→29.1% R@1, CI [−18.8,−1.7]) — a defect of the fusion rule, not the signal. The cascade removes it.

---

## PART V — HONEST LIMITATIONS

1. **Technique not novel** — history-based BL: Sisman & Kak (2012), BugLocator (2012), AmaLgam (2014). Novelty = first kernel application + agent fusion + diagnosis + protocol.
2. **Single benchmark.** Cross-project untested (SWE-bench setup prepared, awaiting data).
3. **n = 136** bugs (117 clean, 47 held-out); survivorship bias toward long-lived subsystems.
4. **SOTA gain is borderline** after retuning (CI touches 0).
5. **Commit subjects only**; smarter body-admission rules untested beyond the df cap.
6. **Contamination probe confounded** — footnote, not a claim.
