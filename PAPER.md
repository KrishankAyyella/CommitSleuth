# What Do LLM Agents Actually Localize in the Linux Kernel? Diagnosis and a Complementary Historical Prior

**Krishank Ayyella** · Advisor: Prof. Swarnalata Bollavarapu · MPSTME, NMIMS

> **Status:** every number below is computed and verified. Nothing is aspirational.
> Reproduce: `./REPRODUCE.sh` (~10 min, no GPU, no API keys, no kernel builds).

---

## Abstract

LLM agents report rapid progress on Linux kernel fault localization (FL), reaching 52.4% top-1 accuracy on LinuxFLBench. We ask what those numbers measure, and find that success is largely conditioned on the bug report lexically pointing at the answer. Re-analysing the benchmark's own released per-bug predictions from 16 published system configurations, we show (i) systems score 89.0% top-1 on bugs whose report names the faulty file versus 35.1% on the rest; (ii) success degrades monotonically with the *lexical reachability* of the true file, from 42.9% to 12.5%, and 34% of bugs offer no lexical bridge at all; (iii) agents are nonetheless not lexical retrievers — their selected files sit at median rank 46 in a lexical ranking — so reachability is a *precondition* for success rather than the mechanism; and (iv) a code-blind baseline that never reads kernel source recovers 43–62% of agent accuracy.

Motivated by this diagnosis, we supply a signal orthogonal to the lexical bridge: a **historical prior** mined from 874,211 Linux commits, associating each file with the vocabulary developers used when changing it. The prior is scored under a strict temporal cutoff (only commits preceding each bug report), and fused with agent output by a cascade that cannot degrade precision. It improves top-10 recall significantly for all four systems tested, including the published state of the art (70.9%→74.4%). We release the corpus, the leakage detector, 38 human-verified labels, and an independent verification suite.

**We do not claim to beat SOTA at top-1, nor that history-based localization is novel** (Sisman & Kak 2012; BugLocator 2012; AmaLgam 2014). Our contribution is its first application to kernel FL — a signal the benchmark's authors state they could not obtain — motivated by a measured failure mode and evaluated under a temporal-safety protocol.

---

## 1. Introduction

The Linux kernel comprises ~28M lines across ~69,000 files. Given a bug report, identifying the faulty file — **fault localization** — is a triage bottleneck, and it gates automated repair: kGym reports its best LLM at 0.72% crash resolution unassisted versus 5.38% when buggy files are disclosed, and kAgent reports 65% with correct file hints.

Reported progress on LinuxFLBench is steep: BM25 16.8% → Agentless 36.8% → SWE-Agent 41.6% → LinuxFL+ 52.4% top-1. Every 2026 method (CoHiKer, AutoKFL, KernelDiag, kAgent) requires a runnable reproducer and QEMU infrastructure; AutoKFL states its approach *"may not be directly applicable to kernel bugs with incomplete reports, unreliable reproducers, or environment-specific failures."*

**We ask a different question: what do these numbers measure?** and then supply what the diagnosis implies is missing.

**Contributions.**
1. A leakage-controlled re-analysis of 16 published system configurations (§3).
2. A characterization of *lexical reachability* as the governing difficulty factor, with a mechanism result showing agents do not use the lexical ranking they depend on (§4).
3. A code-blind baseline quantifying how much accuracy requires no code at all (§4.3).
4. A temporally-safe historical prior for kernel FL, and a cascade fusion that improves top-10 recall on four systems including SOTA (§5).
5. Released artifacts: 874k-commit corpus, leakage detector, 38 labels, verification suite (§7).

---

## 2. Setup

**Benchmark.** LinuxFLBench (Zhou et al., ACL 2026): 250 real kernel bugs from Bugzilla, each with a report and the file(s) changed by the fixing patch. **This benchmark is not ours.**

**Systems.** The benchmark releases per-bug predictions for SWE-Agent, Agentless, AutoCodeRover, and their LinuxFL+ variants — 19 files, of which 16 are valid prediction files (three `mails/*` files are retrieval intermediates without ground truth and are excluded).

**Validation anchor.** Our pipeline reproduces four published numbers **exactly**: SWE-Agent 41.6%, Agentless 36.8%, AutoCodeRover 38.8%, SWE-Agent+LinuxFL+ 52.4%.

**Candidate set.** All 55,054 `.c`/`.h` files in the kernel tree. Ground truth exists in our tree for 136/250 bugs (see §6).

**Metrics.** Recall@{1,5,10}, MRR. Paired bootstrap 95% CIs (5,000 resamples, seed 0). Empty predictions count as misses.

---

## 3. Report leakage inflates reported accuracy

**Detector.** For each bug we test whether the report contains the ground-truth path, basename, or a distinctive filename stem (compound or ≥8 chars, non-generic). It flags 38 bugs.

**Human verification.** All 38 were checked by hand: **34 confirmed, 4 rejected** → detector precision **89.5%**. Rejections are instructive: `mac80211` appearing as a *module* name inside a crash dump is not the report naming the file.

**Result** (mean over 16 configurations, 34 leaked / 216 clean):

| | R@1 | R@5 | R@10 |
|---|---|---|---|
| Leaked | 89.0% | 91.2% | 91.9% |
| Clean | 35.1% | 51.0% | 53.6% |
| Gap | **+53.9** | +40.1 | +38.3 |

The two strongest configurations solve **100%** of leaked bugs. Significant in **all 16/16** configurations individually; 4 agent families all pass **Holm-Bonferroni** (p=0.0002 each).

**Controls.** Permutation test p=0.0001 (10,000 shuffles). 200 random splits of equal size: mean gap +0.29pp, max 21.0pp — the real gap (53.9) exceeds every random split. Leaked and clean groups are balanced on report era (2008/2008), drivers share (76.5%/72.2%) and metadata availability (88.2%/90.3%).

**Strictness sweep.** Significant under six leakage definitions from 2 flagged bugs to 141; the clean-group score falls monotonically (41.9%→26.4%) as the definition loosens — the signature predicted by the lower-bound argument below.

**Lower bound.** A missed leak lands in the *clean* group; leaked bugs are easy; so missed leaks *raise* the clean mean and *shrink* the gap. Imperfect recall therefore biases our estimate **downward**.

---

## 4. What governs difficulty

### 4.1 Lexical reachability

Rank all 55,054 files by report-vs-path lexical similarity and record where the true file lands (clean bugs):

| True file within lexical… | share | SWE-Agent R@1 |
|---|---|---|
| top-10 | 17.9% | **42.9%** |
| rank 11–1000 | 47.9% | **21.4%** |
| rank >1000 | **34.2%** | **12.5%** |

A monotone 3.4× gradient. **One third of bugs offer no lexical bridge.**

### 4.2 But agents are not lexical retrievers

| System | agent's pick in lexical top-10 | median lexical rank of pick |
|---|---|---|
| SWE-Agent | 36.2% | 46 |
| Agentless | 34.8% | 52 |
| AutoCodeRover | 24.8% | 111 |

Even their *wrong* picks are mostly outside the lexical top-10 (20–33%). **Lexical reachability is a precondition for success without being the mechanism** — agents do something else, but only succeed where the bridge exists.

### 4.3 A code-blind baseline

A model that never reads kernel source (report vs *path strings* + CV-fitted priors) recovers **42.9% of SWE-Agent's R@1** and **61.1% of its R@10**.

### 4.4 Base-rate caution

Regional metrics must be base-rate corrected: **72.2%** subsystem accuracy is obtainable by always answering "drivers". At top level SWE-Agent's lift is only +7.4pp; at fine granularity it is +49.5pp. Conditional on being in the right subsystem, systems still pick the wrong file **46–60%** of the time.

---

## 5. A complementary historical prior

### 5.1 Construction

We mine **874,211** non-merge commits (2005–2021, pinned SHA `11028ab6`) into (message terms → changed files). A file's *history profile* is the vocabulary developers used when changing it. Scoring: `Σ_t idf(t)·log(1+count(t,f))`.

**Temporal safety.** Commits are swept in date order; each bug is scored using **only commits strictly before its report date**. This is essential — each bug's own fix commit is in this history and often paraphrases the report.

### 5.2 The prior alone is weak

10.3% R@1 / 27.4% R@10 on clean bugs — below path-lexical BM25 and far below agents. **We do not present it as a competitive localizer.**

### 5.3 It is complementary

| Band | n | lexical R@10 | history R@10 |
|---|---|---|---|
| lex top-10 | 18 | 100.0% | 50.0% |
| lex 11–1000 | 56 | **0.0%** | **32.1%** |
| lex >1000 | 43 | **0.0%** | **11.6%** |

Rank correlation between the two signals: **+0.178**. Of 56 clean bugs where SWE-Agent misses top-10 entirely, history rescues **11 (19.6%)**.

### 5.4 Cascade fusion

Agent ranking preserved verbatim; history candidates appended below. **R@1 cannot fall by construction.**

| System | R@10 | → R@10 | Δ [95% CI] |
|---|---|---|---|
| SWE-Agent | 47.0% | **56.4%** | +9.4 [+4.3,+15.4] ✓ |
| Agentless | 39.3% | **47.9%** | +8.5 [+4.3,+13.7] ✓ |
| AutoCodeRover | 35.9% | **47.0%** | +11.1 [+6.0,+17.1] ✓ |
| SWE-Agent + LinuxFL+ | 70.9% | **74.4%** | +3.4 [+0.9,+6.8] ✓ |

Standalone (no LLM, no API cost): lex+content+history = **18.8% R@1 / 47.9% R@10** vs lexical alone 4.3%/17.9% (ΔR@1 +11.1 ✓, ΔR@10 +23.1 ✓).

**Negative result worth reporting:** equal-weight RRF *hurt* the strongest system (39.3%→29.1% R@1, CI [−18.8,−1.7]) by giving a 10%-accurate signal the same vote as a 39%-accurate one — while R@10 still rose. The defect is the fusion rule, not the signal; the cascade removes the trade.

### 5.5 Ablations

| Configuration | R@1 | R@10 |
|---|---|---|
| IDF, no decay (baseline) | 10.3% | 27.4% |
| **IDF + 1-year half-life decay** | 9.4% | **29.9%** |
| raw counts, no IDF | 6.8% | 20.5% |
| min doc-frequency = 3 | 8.5% | 24.8% |
| **only last 1 year of history** | 9.4% | **29.1%** |

Two findings matter. **IDF is essential** (−6.9pp without it). And **one year of history is nearly as good as sixteen** (29.1% vs 27.4%) — the method does not require a decades-old project, which materially widens applicability.

### 5.6 Why the gains are recall, not precision

| | Top-10 |
|---|---|
| history puts the exact **file** in top-10 | 27.4% |
| history puts the correct **subsystem** in top-10 | **67.5%** |

The prior is **coarse by construction** (+40.2pp gap): it surfaces the right neighbourhood, not the exact file. That is a mechanistic explanation for the recall-only gain, and it converges with §4.4.

---

## 6. Threats to validity

1. **Technique is not novel.** History-based localization: Sisman & Kak (2012), BugLocator (2012), AmaLgam (2014). Our novelty is application to kernel FL, fusion with agents, the diagnosis, and the protocol.
2. **Single benchmark.** Cross-benchmark generalization untested.
3. **n = 136** bugs (ground truth must exist in our tree), 117 clean; survivorship bias toward long-lived subsystems.
4. **Recall, not precision.** SOTA top-1 unchanged.
5. **Leakage:** removing the temporal cutoff makes results *worse* (10.3%→5.1%), so gains are not leakage-driven — but we exclude the fix commit rather than isolating its effect.
6. **Commit subjects only**; bodies and diffs unexploited.
7. **Contamination probe confounded** (drivers share varies by era) — reported as a footnote, not a claim.
8. **Generalization within benchmark holds** — drivers +10.5, fs +8.3, net +16.7, all three eras — but `arch` (n=7) shows +0.0.

---

## 7. Artifacts

874k-commit corpus builder (pinned SHA) · leakage detector · 38 human labels · code-blind baseline · `VERIFY.py` (independent re-implementation, 24 assertions, 0 failures) · `REPRODUCE.sh`. No GPU, no API keys, no kernel builds, no reproducers.

---

## 8. Related work

**Kernel FL:** LinuxFLBench/LinuxFL+ (ACL 2026), CoHiKer, AutoKFL, KernelDiag. All require reproducers.
**Kernel repair:** kGym, kAgent, CrashFixer, Live-kBench, Code Researcher (agent over kernel commit history — patch generation, not FL ranking).
**History-based BL:** Sisman & Kak (2012), BugLocator (2012), **AmaLgam (2014)** — closest technique ancestor, pre-LLM.
**Benchmark validity:** GREPO (leakage-safe construction), *You Cannot Fix What You Cannot Find* (FL bias in APR benchmarking), *Why Do AI Agents Systematically Fail at Cloud RCA* (agent failure analysis, different domain), annotation-artifact analyses in NLI.
**General localization:** SweRank, LocAgent, OrcaLoca, Agentless, AgentFL.

---

## 9. Conclusion

Progress in kernel fault localization is concentrated on the lexically-reachable subset of bugs. On the third of bugs with no lexical bridge, current systems are near floor. A historical prior — cheap, orthogonal, and previously unavailable on this benchmark — recovers a significant share of that regime, improving top-10 recall on four systems including the state of the art without any cost to precision.
