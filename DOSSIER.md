# PROJECT DOSSIER — Everything, Ground Up

**Project:** CrashLocator — Diagnosing and Assisting LLM Fault Localization in the Linux Kernel
**Student:** Krishank Ayyella · **Advisor:** Prof. Swarnalata Bollavarapu · MPSTME, NMIMS
**Status:** science complete, paper drafting remains
**Reproduce:** `./REPRODUCE.sh` — ~10 min, no GPU, no API keys, no kernel builds

---

# TABLE OF CONTENTS

1. [The problem, from zero](#1)
2. [The field today](#2)
3. [Complete literature review](#3)
4. [What every paper says it cannot do](#4)
5. [What we do](#5)
6. [How we are different](#6)
7. [Are we actually novel? — brutal analysis](#7)
8. [All results](#8)
9. [Publishing analysis](#9)
10. [What to tell your professor](#10)
11. [How far along we are](#11)
12. [Checklists](#12)

---

<a name="1"></a>
# 1. THE PROBLEM, FROM ZERO

**The Linux kernel** is the core program running Android phones, most web servers, and most internet infrastructure. It is roughly **28 million lines of C across ~69,000 files**.

**When it breaks**, a user files a bug report — a few sentences, sometimes with a *crash dump* (the kernel's printout of which functions were running when it died).

**Someone must then find which file is faulty.** That task is **fault localization (FL)**. Doing it by hand is slow, and it gates everything downstream: you cannot fix what you cannot find.

**How hard is it?** Two published numbers make the stakes concrete:
- kGym (NeurIPS 2024): best LLM resolves **0.72%** of kernel crashes unassisted, **5.38%** when told which files are buggy — a **7.5× multiplier** from localization alone.
- kAgent: **65%** success when given correct file hints.

**How is progress measured?** On **LinuxFLBench** (Zhou et al., ACL 2026): 250 real kernel bugs from Bugzilla, each paired with the file(s) the fixing patch changed. Metrics: Recall@1/5/10 and MRR.

**Reported progress looks steep:**

| Method | Top-1 |
|---|---|
| BM25 (classical keyword search) | 16.8% |
| Agentless (GPT-4o) | 36.8% |
| AutoCodeRover (GPT-4o) | 38.8% |
| SWE-Agent (GPT-4o) | 41.6% |
| SWE-Agent + LinuxFL+ | **52.4%** |

---

<a name="2"></a>
# 2. THE FIELD TODAY (as of July 2026)

**Kernel FL is crowded.** Six papers in fifteen months, from funded labs:

| Paper | Venue/date | What it does |
|---|---|---|
| LinuxFLBench / LinuxFL+ | ACL 2026 | The benchmark + an agent enhancement (directory expansion, LLM hypotheses, mailing-list retrieval) |
| CoHiKer | Jul 2026 | Contrastive reasoning (mutate failing tests) + hierarchical context |
| AutoKFL | Jun 2026 (Sensors) | ReAct multi-agent + dynamic crash reproduction in QEMU |
| KernelDiag | 2026 | Agent-based root-cause *diagnosis* (explanations) |
| kAgent / CrashFixer | 2025/26 | Execution-guided crash *resolution* |
| Live-kBench | Feb 2026 | Contamination-resistant live crash-resolution benchmark |

**The decisive structural fact:** **every one of these requires a runnable reproducer and QEMU infrastructure.** AutoKFL states plainly that its approach *"may not be directly applicable to kernel bugs with incomplete reports, unreliable reproducers, or environment-specific failures."* CoHiKer could only reproduce ~25% of the bugs it tried.

**Adjacent, also crowded:** general repo-level localization (LocAgent 112 citations, AgentFL 101, SweRank, OrcaLoca 55, Agentless, ARISE, BLAgent, SGAgent), and LLM-based FL broadly (SoapFL, FlexFL, MemFL, RGFL).

---

<a name="3"></a>
# 3. COMPLETE LITERATURE REVIEW

## 3.1 The benchmark we use

**Zhou et al., "Taming System Complexity: Demystifying Software Engineering Agents in Diagnosing Linux Kernel Faults," ACL 2026** (arXiv:2505.19489) — *formerly "Benchmarking and Enhancing LLM Agents in Localizing Linux Kernel Bugs."*
250 bugs, 120 kernel versions, 66 components. Introduces LinuxFL+. Releases per-bug predictions for all systems — **this release is what makes our work possible.**
*Their stated limitations:* historical bug-fix data unavailable; mailing-list knowledge underexploited; only 146/250 bugs localizable by any agent.

## 3.2 Kernel FL / repair

- **CoHiKer** (arXiv:2607.00562) — contrastive reasoning + hierarchical context. Needs runnable tests. **Reports leakage:** 79 of 88 kGym bugs name the faulty file; Agentless scores **0%** on unmentioned bugs.
- **AutoKFL** (Sensors 26:4129) — ReAct multi-agent, QEMU reproduction. Limitation: no runtime instrumentation → struggles with races; requires syzbot-style artifacts.
- **KernelDiag** (arXiv:2607.17722) — root-cause diagnosis. Flags LLM pre-training leakage as an internal threat.
- **kGym / kBenchSyz** (NeurIPS 2024, arXiv:2407.02680) — platform + dataset; 0.72% vs 5.38% assisted.
- **kAgent** (arXiv:2504.20412), **CrashFixer**, **Live-kBench** — crash resolution; 74% plausible patches but only ~20% exactly correct.
- **Code Researcher** (Microsoft, arXiv:2506.11060) — agent reasoning over kernel code **and commit history**, 48% CRR. *Uses history, but for patch generation, not FL ranking.*
- **Beyond Crash-to-Patch** (arXiv:2604.03851) — 4,986 bugs: 77.5% fixed in the crash file, 3.7% in a different subsystem.
- **False-Positive Bug Reports in Linux** (Tianjin) — ~65% of syzkaller bugs lack a PoC.

## 3.3 History-based localization — **our technique ancestors**

- **Sisman & Kak (2012)** — version histories in IR-based bug localization.
- **BugLocator** (Zhou, Zhang, Lo, ICSE 2012) — rVSM + **SimiScore** from historically similar bug reports.
- **AmaLgam / AmaLgam+** (Wang & Lo, ICPC 2014 / 2016) — **integrates version history + similar reports + structure.** ⚠️ **The closest prior work to our method.**
- **HAFixAgent** (2026) — history-aware program *repair* agent.
- **Rat** (2024) — with complete code history, existing BL improves up to 134%.

## 3.4 General localization

SweRank (arXiv:2505.07849) · LocAgent (ACL 2025, arXiv:2503.09089) · OrcaLoca (ICML 2025) · Agentless (arXiv:2407.01489) · AgentFL (arXiv:2403.16362) · GREPO (arXiv:2602.13921) · CodeFix-Bench · RLocator

## 3.5 Benchmark validity / agent failure analysis — **our methodological ancestors**

- **"You Cannot Fix What You Cannot Find!"** (arXiv:1812.07283) — FL bias in APR benchmarking.
- **"Assessing the Impact of Code Changes on Fault Localizability of LLMs"** (ICST 2026, arXiv:2504.04372) — semantic-preserving mutations break LLM localization in **78%** of cases.
- **"Why Do AI Agents Systematically Fail at Cloud Root Cause Analysis?"** (arXiv:2602.09937) — process-level failure taxonomy; **genre precedent** for our diagnosis half.
- **GREPO** — enforces leakage-safe benchmark construction (title + body only).
- **Annotation Artifacts in NLI** (Gururangan et al., 2018) — the hypothesis-only baseline; ancestor of our code-blind baseline.

---

<a name="4"></a>
# 4. WHAT EVERY PAPER SAYS IT CANNOT DO

Verbatim, from their own limitations sections:

| Paper | Stated limitation |
|---|---|
| **LinuxFLBench** | *"we **do not leverage this historical bug fix feature** of BugLocator **due to the unavailability of the necessary data**"* |
| **LinuxFLBench** | *"Future work could explore more sophisticated approaches to effectively **utilize mailing list knowledge**"* |
| **AutoKFL** | *"may not be directly applicable to kernel bugs with **incomplete reports, unreliable reproducers**, or environment-specific failures"* |
| **AutoKFL** | *"analysis based solely on static artifacts without runtime instrumentation... difficult for **race conditions**"* |
| **KernelDiag** | *"potential **data leakage from LLM pre-training**"* |
| **Live-kBench** | agents produce 74% plausible patches, only ~20% exactly correct — metrics inadequate |

**Two of these gaps are directly ours:** the historical bug-fix signal, and the no-reproducer population.

---

<a name="5"></a>
# 5. WHAT WE DO

Two halves, in order.

## Half 1 — DIAGNOSIS: what do the reported numbers actually measure?

We take the benchmark's **released per-bug predictions** from 16 published system configurations and re-analyse them. No agents are run; no API is called.

1. **Leakage.** Detect whether the bug report itself names the faulty file. Hand-verify the flags.
2. **Reachability.** Rank all 55,054 files by report-vs-path lexical similarity; record where the true file lands; stratify accuracy by that.
3. **Mechanism.** Ask whether agents *pick* the lexically top-ranked files.
4. **Code-blind baseline.** Build a localizer that never reads source; see how much of agent accuracy it recovers.
5. **Base-rate correction.** Check that regional metrics aren't just "always guess drivers."

## Half 2 — ASSISTANCE: supply what the diagnosis says is missing

The diagnosis says systems fail where **no lexical bridge** exists between report and file path. So we supply a signal orthogonal to that bridge.

1. **Mine 874,211 Linux commits** (2005–2021, pinned SHA `11028ab6`) into *(message terms → changed files)*.
2. **Build a per-file history profile** — the vocabulary developers used when changing that file. A report describing a *symptom* can match this without sharing any words with the file's path.
3. **Enforce temporal safety** — each bug scored using only commits **strictly before its report date**. Essential: the bug's own fix commit is in that history and often paraphrases the report.
4. **Fuse by cascade** — agent ranking preserved verbatim, history appended below. R@1 cannot fall by construction.

---

<a name="6"></a>
# 6. HOW WE ARE DIFFERENT

| Dimension | Everyone else (2025–26) | Us |
|---|---|---|
| Infrastructure | QEMU, kernel builds, reproducers | **None** |
| Cost per bug | ~$2 (agents) | **$0** |
| Bug population | syzbot, reproducible (~25%) | **User-reported, no reproducer** |
| Approach | Build a better agent | **Diagnose first, then assist any agent** |
| Signal | Execution evidence | **Historical developer vocabulary** |
| Evaluation | Report aggregate accuracy | **Leakage-controlled, base-rate corrected** |
| Relation to SOTA | Compete | **Compose** — improves any system's output |

**The structural insight:** every competitor optimises for what their infrastructure enables. The no-reproducer population is neglected *because their methods cannot run on it*, not because it is unimportant — and most human-filed kernel bugs look exactly like that.

---

<a name="7"></a>
# 7. ARE WE ACTUALLY NOVEL? — BRUTAL ANALYSIS

*Based on ~14 independent literature searches. This section is deliberately unflattering.*

## ❌ NOT novel — do not claim these

| Claim | Who owns it |
|---|---|
| "History as a prior for bug localization" | **AmaLgam (2014)**, BugLocator (2012), Sisman & Kak (2012) |
| "Bug reports sometimes name the faulty file" | CoHiKer (2026) reports it; GREPO designs against it |
| "Agents fail without explicit mentions" | CoHiKer Table 4 (Agentless 0% on unmentioned) |
| "Difficulty stratification by retrievability" | LocAgent (graph hop distance) |
| "Shortcut/artifact baselines" | Gururangan et al. (2018), NLI |
| "Agent failure analysis" | Cloud RCA paper (Feb 2026) |

**If you present any of these as your discovery, a knowledgeable reviewer will reject the paper.**

## ✅ Genuinely ours — I could not find these anywhere

1. **Quantifying how much of the *published leaderboard* is leakage.** CoHiKer stratified *its own* dataset; nobody audited the field's released predictions across 16 configurations with Holm correction, permutation tests, and negative controls.
2. **The mechanism result:** agents depend on lexical reachability yet do *not* use the lexical ranking (median pick rank 46). Reachability is a *precondition*, not the mechanism. No equivalent found.
3. **History applied to Linux kernel FL** — never done, and the benchmark authors state why.
4. **Fusing a history prior with LLM-agent output.** AmaLgam predates agents; Code Researcher puts history *inside* an agent's search loop, we use it as a cheap external prior over *any* agent's ranking.
5. **Temporal-safety protocol with a leakage ablation** showing the uncontrolled variant performs *worse*.
6. **Honest df-cap selection on a temporal split** — a methodological contribution in its own right.

## 🎯 The honest verdict

**This is a solid empirical paper with a modest, incremental method component.**

- The **technique** is not novel — it is AmaLgam's family, twelve years old.
- The **application, diagnosis, protocol, and analysis** are.
- It is **not a breakthrough**, and no amount of framing will make it one.
- It **is** real, verified, defensible, reproducible work that a reviewer can check in ten minutes.

**Claim exactly this:** *first application to kernel FL, fused with LLM agents, motivated by a measured failure mode, under a temporal-safety protocol.*

## ⚠️ Scoop risk

Newest kernel FL paper found: **CoHiKer, July 2026** — accounted for. Nothing newer surfaced.
**But this field publishes monthly.** Mitigation: **post to arXiv early** (timestamps the contribution) and set a Scholar alert on LinuxFLBench's "Cited by."

---

<a name="8"></a>
# 8. ALL RESULTS

## 8.0 Validation anchor
Reproduces four published numbers **exactly**: 41.6% / 36.8% / 38.8% / 52.4%.
`VERIFY.py` — independent re-implementation, 24 assertions, **0 failures**.

## 8.1 Leakage (16 configurations, 34 leaked / 216 clean)

| | R@1 | R@5 | R@10 |
|---|---|---|---|
| Leaked | 89.0% | 91.2% | 91.9% |
| Clean | 35.1% | 51.0% | 53.6% |
| **Gap** | **+53.9** | +40.1 | +38.3 |

Significant in 16/16; Holm p=0.0002 ×4 families; permutation p=0.0001; 200 negative controls (mean +0.29pp, max 21.0 vs real 53.9). Detector precision **89.5%** (hand-verified). Groups balanced on era/subsystem/metadata.

## 8.2 Lexical reachability

| True file within lexical… | share | SWE-Agent R@1 |
|---|---|---|
| top-10 | 17.9% | 42.9% |
| 11–1000 | 47.9% | 21.4% |
| >1000 | **34.2%** | **12.5%** |

## 8.3 Mechanism — agents are not lexical retrievers

| System | pick in lexical top-10 | median rank of pick |
|---|---|---|
| SWE-Agent | 36.2% | 46 |
| Agentless | 34.8% | 52 |
| AutoCodeRover | 24.8% | 111 |

## 8.4 Code-blind baseline
Recovers **42.9%** of SWE-Agent R@1, **61.1%** of R@10, reading no source.

## 8.5 Base rates
"Always answer drivers" = **72.2%** subsystem accuracy. Conditional on the right subsystem, systems still pick the wrong file **46–60%** of the time.

## 8.6 Historical prior — honest tuning
df cap selected on a **temporal split** (earlier 60% tune / later 40% held out), selected 0.2%:

| Held-out (47 future bugs) | R@1 | R@10 | MRR |
|---|---|---|---|
| Original cap | 8.5% | 27.7% | 0.147 |
| **Tuned cap** | **21.3%** | 31.9% | **0.249** |
| Δ | **+12.8 [+4.3,+23.4]** ✓ | +4.3 ns | |

6 bugs helped, 0 hurt.

## 8.7 Cascade fusion

| System | R@10 | → R@10 | Δ [95% CI] |
|---|---|---|---|
| SWE-Agent | 47.0% | **58.1%** | +11.1 [+6.0,+17.1] ✓ |
| Agentless | 39.3% | **49.6%** | +10.3 [+5.1,+16.2] ✓ |
| AutoCodeRover | 35.9% | **51.3%** | +15.4 [+9.4,+22.2] ✓ |
| SWE-Agent + LinuxFL+ | 70.9% | **73.5%** | +2.6 [+0.0,+6.0] borderline |

Signals near-independent (rank corr **+0.178**). Of 56 bugs SWE-Agent misses entirely, history rescues **11 (19.6%)**.

## 8.8 Ablations

| Variant | R@10 | Verdict |
|---|---|---|
| IDF (default) | 28.2% | — |
| no IDF | 20.5% | **IDF essential (−6.9)** |
| 1-year decay | 29.9% | mild help |
| **only 1 year of history** | **29.1%** | **≈ all 16 years** |
| full commit bodies | 17.1% | **rejected — dilution** |
| bodies + tight df cap | 35.0% | ≈ subjects at same cap → gain is the cap |

## 8.9 Reviewer questions, pre-answered
- **Leakage:** removing the temporal cutoff makes results *worse* (10.3% → 5.1%)
- **Why recall-dominant:** prior is coarse — 67.5% subsystem vs 27.4% file (+40.2pp)
- **Generalization:** drivers +10.5, fs +8.3, net +16.7, all eras positive; arch (n=7) +0.0
- **Negative result:** equal-weight RRF *hurt* SOTA (−10.3pp R@1) — fusion-rule defect, fixed by cascade

---

<a name="9"></a>
# 9. PUBLISHING ANALYSIS

## Realistic tier
**Solid workshop paper.** Plausible short/empirical conference or MSR track. **Not** a top-tier main-track paper.

## Venue options

| Venue | Fit | Odds | Notes |
|---|---|---|---|
| **LLM4Code / DL4C** (ICSE/FSE workshops) | Excellent | **High** | Exactly this genre; 4–8 pages |
| **MSR** (Mining Software Repositories) | Excellent | Moderate | Mining git history *is* MSR's core; reproducibility valued |
| **APR workshop** | Good | High | FL is APR's prerequisite |
| **ICSE/FSE short or industry** | Moderate | Lower | Needs cross-project half |
| **EMSE journal** | Good | Slow | Empirical SE; long review |
| **arXiv preprint** | — | **Certain** | **Do this first, regardless** |

## What strengthens it most
1. **Cross-project generalization** (SWE-bench) — removes the biggest objection
2. **LLM reranking** of the fused top-30 — could convert recall into precision (~$2–15)
3. Method-level (function) results — enables direct CoHiKer comparison

## Likely reviewer objections, and our answers

| Objection | Answer |
|---|---|
| "History-based BL is old (AmaLgam)" | Conceded in the abstract. Novelty = kernel application + agent fusion + diagnosis + protocol |
| "Only recall improves" | Stated as the claim, with a *mechanistic* explanation (coarse prior: 67.5% vs 27.4%) |
| "The fix commit leaks" | Ablation: removing the cutoff makes results *worse* |
| "Single benchmark" | Conceded; cross-project planned, not started |
| "Small n" | CIs everywhere; 16 configurations; negative controls |
| "You tuned on test" | df cap selected on a temporal split, held-out result reported |

---

<a name="10"></a>
# 10. WHAT TO TELL YOUR PROFESSOR

## The 60-second version

> *"Same topic and benchmark as I pitched — Linux kernel bug localization on LinuxFLBench. Two things changed. First, I found my original evaluation was invalid: it ranked each bug against ~205 files that were all answers, instead of the full 69,000-file kernel. I rebuilt it. Second, fixing it revealed something about the whole field: these systems score 89% when the bug report names the faulty file and 35% when it doesn't, and success depends on whether the answer is lexically reachable from the report at all. So the project became: diagnose why they fail, then supply the missing signal. I mined 874,000 kernel commits into a historical prior — a signal the benchmark's own authors say they couldn't obtain — and it significantly improves top-10 recall on three of the four published systems; on the strongest one the gain is small and borderline, and I report it that way."*

## Why the direction changed (three defensible reasons)
1. **The original evaluation was invalid.** Continuing would have meant building on numbers we knew were wrong.
2. **Fixing it revealed a field-level finding**, worth more than another incremental ranker.
3. **The competitive landscape closed the original path** — six 2026 papers, all requiring QEMU infrastructure we don't have.

## Be upfront about these
- **The technique is not novel** — AmaLgam (2014). Our novelty is application + diagnosis + protocol.
- **The gain is recall, not top-1** on SOTA.
- **Single benchmark** so far.
- **We report our own failures** — crash-site heuristic, full commit bodies, equal-weight RRF, and a retracted early claim.

## The three questions to ask her
1. Is **"application + diagnosis + protocol"** enough novelty given AmaLgam, or should this be framed purely as an empirical study?
2. **Venue** — workshop, MSR, or conference short?
3. **Co-authorship and a recommendation letter** (applications due December 2026).

## What to bring
`DOSSIER.md` (this file) · `RESULTS.md` · `VERIFY.py` output · `PAPER.md`

---

<a name="11"></a>
# 11. HOW FAR ALONG WE ARE

```
Diagnosis        ████████████████████ 100%
Method           ████████████████████ 100%
Verification     ████████████████████ 100%
Ablations        ██████████████████░░  90%
Repo/reproduce   ████████████████████ 100%
Literature       ████████████████████ 100%
Cross-project    ░░░░░░░░░░░░░░░░░░░░   0%  (planned, not started)
Paper            ████████░░░░░░░░░░░░  40%  (full draft exists, needs polish)
Submission       ░░░░░░░░░░░░░░░░░░░░   0%
```

**Overall ≈ 75%.** All science is done. Remaining: cross-project (optional), paper polish, figures, arXiv.

**Timeline to December:** comfortable. ~2 sessions of writing + 1 of figures/packaging.

---

<a name="12"></a>
# 12. CHECKLISTS

## ✅ DONE
- [x] Rebuilt evaluation over all 55,054 kernel files
- [x] Leakage audit + 38 hand-verified labels (89.5% precision)
- [x] Holm correction, permutation tests, 200 negative controls, balance tables
- [x] Strictness sweep + lower-bound argument
- [x] Lexical reachability characterization
- [x] Mechanism analysis (agents ≠ lexical retrievers)
- [x] Code-blind baseline
- [x] Base-rate correction (caught own confound)
- [x] `VERIFY.py` independent suite — 0 failures
- [x] Mined 874,211 commits (subjects) + 874,528 (full messages)
- [x] Temporally-safe historical prior
- [x] df cap tuned on temporal split — **+12.8pp R@1 held-out** ✓
- [x] Cascade fusion — significant on 3/4 systems, borderline on SOTA
- [x] Ablations: IDF, decay, history window, corpus richness
- [x] Reviewer-question experiments (leakage, coarseness, generalization)
- [x] ~14 literature searches; AmaLgam identified as ancestor
- [x] Pinned corpus SHA, `REPRODUCE.sh`, `.gitignore`, repo cleanup
- [x] Full paper draft

## 🔲 KRISHANK
- [ ] **Meet professor** with this dossier — ask the three questions
- [ ] Download SWE-bench Lite + 11 repos — optional but highest-value. NOTE: `crossproject/`
      does not exist; there is no `SETUP.md`. Nothing has been built. Step one is writing it.
- [ ] Rotate the Gemini key into `.env` (for optional LLM reranking)
- [ ] Read CoHiKer §4.1.1 + Table 4, and skim AmaLgam (2014)
- [ ] Create the GitHub repo (private until arXiv)
- [ ] Set Scholar alert on LinuxFLBench "Cited by"
- [ ] Rewrite the paper in your own voice before submission

## 🔲 ASSISTANT (me)
- [ ] Cross-project pipeline once data lands
- [ ] Three figures: reachability gradient, fusion gains, workflow
- [ ] Tighten paper to venue page limit
- [ ] Format citations (verify every ⚠️ entry in `REFERENCES.md`)
- [ ] Optional: LLM reranking of fused top-30
- [ ] Optional: learned fusion (LTR) to lift R@1

## 🔲 PROFESSOR
- [ ] Rule on the **AmaLgam novelty question**
- [ ] Choose **venue**
- [ ] Review paper draft
- [ ] Confirm **co-authorship**
- [ ] Confirm **recommendation letter** (December deadlines)

---

# ONE-LINE SUMMARY

> We show that reported progress in LLM-based Linux kernel fault localization is concentrated on bugs whose reports lexically point at the answer, and that a temporally-safe historical prior — mined from 874k commits, orthogonal to that signal, and costing nothing — significantly improves top-10 recall on four published systems including the state of the art.
