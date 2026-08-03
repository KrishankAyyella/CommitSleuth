# MASTER DOCUMENT — Novelty Verdict, Full Explanation, and Completion Checklist

*Last updated after ~12 independent literature searches. Everything below is grounded in papers I actually retrieved.*

---

# PART 0 — CAN THIS BE FINISHED IN ONE SESSION?

**No, and I won't pretend otherwise.** What remains is: 3 experiments (~1 session), a full paper draft (~2–3 sessions), and repo packaging (~1 session). Roughly 4–5 focused sessions. Rushing it would produce exactly the kind of weak work you're trying to avoid.

**What IS done:** all analysis, all method experiments, all verification. The science is complete. What's left is writing and polish.

---

# PART 1 — THE NOVELTY VERDICT (the honest answer)

## Every close prior work I found, named

| Prior work | Year | What it does | Overlap with us |
|---|---|---|---|
| **BugLocator** (SimiScore) | 2012 | Historical similar bug reports → file bugginess | Technique ancestor |
| **Sisman & Kak** | 2012 | Version histories in IR-based bug localization | Technique ancestor |
| **AmaLgam / AmaLgam+** (Wang & Lo) | 2014/16 | **Integrates IR + stack traces + version history for BL** | ⚠️ **Closest. Our technique class** |
| **LinuxFLBench / LinuxFL+** | ACL 2026 | The benchmark + agent enhancement | Our base paper |
| **CoHiKer** | Jul 2026 | Contrastive reasoning, needs reproducers | Competitor; scooped our leakage observation |
| **AutoKFL** | Jun 2026 | ReAct multi-agent, needs QEMU | Competitor |
| **KernelDiag** | 2026 | Agent root-cause diagnosis | Adjacent |
| **Code Researcher** (Microsoft) | 2025/26 | Agent reasoning over kernel code **+ commit history**, kBenchSyz | ⚠️ Uses kernel history — but for **patch generation**, not FL ranking |
| **HAFixAgent** | 2026 | History-aware **program repair** agent | Adjacent task |
| **GREPO** | 2026 | Benchmark that **enforces leakage-safe text** (issue title/body only) | ⚠️ Leakage-awareness exists in benchmark *design* |
| **Why AI Agents Fail at Cloud RCA** | Feb 2026 | Process-level failure analysis of agents | Genre precedent, different domain |

## Verdict, stated plainly

**❌ NOT novel:** "using version/commit history as a prior for bug localization." That is AmaLgam (2014). Claiming it would be rejected.

**❌ NOT novel:** "bug reports sometimes name the faulty file." CoHiKer reports it; GREPO designs against it.

**✅ Genuinely ours (verified unclaimed across all searches):**

1. **Quantifying how much of the *published* kernel-FL leaderboard is attributable to leakage** — using the benchmark's own released predictions, across 16 configurations, with Holm correction, permutation tests, and negative controls. CoHiKer stratified *its own* dataset; nobody audited the published leaderboard.
2. **The lexical-reachability characterization** — 42.9% → 21.4% → 12.5% across reachability bands, plus the mechanism result that agents are *not* lexical retrievers (median pick rank 46) yet depend on lexical reachability. I found no equivalent.
3. **Applying a history prior to Linux kernel FL** — never done, and the benchmark authors state why: *"we do not leverage this historical bug fix feature... due to the unavailability of the necessary data."* We built it (874k commits).
4. **Fusing a history prior with LLM-agent output** — AmaLgam predates agents; Code Researcher puts history *inside* an agent's search loop, we use it as a cheap external prior over *any* agent's ranking.
5. **Temporal-safety protocol with an explicit leakage ablation** showing the uncontrolled variant is *worse*.

## Honest grade

**A solid empirical paper with a modest, incremental method component.** Workshop-level (LLM4Code, DL4C, APR), with a plausible shot at a conference short/empirical track or MSR.

**It is not a breakthrough.** I have said this consistently. But it is genuine, defensible, verified work that is finishable before December — and the analysis half is genuinely unclaimed.

## Am I certain nothing appeared this month?

I searched July-2026 kernel FL specifically. The newest is **CoHiKer (2607.00562)**, which we have and have accounted for. Nothing newer on kernel FL surfaced.

**But I cannot promise nothing appears next month.** This field publishes monthly. Mitigation: **post to arXiv early** — that timestamps your contribution. Set a Google Scholar alert on LinuxFLBench's "Cited by."

---

# PART 2 — WHAT THIS PROJECT IS

## The problem
The Linux kernel is ~28M lines across ~69,000 files. When a bug is reported, someone must find *which file* is faulty. That's **fault localization (FL)**. The field benchmarks this on **LinuxFLBench** (250 real bugs, Fudan, ACL 2026).

## What the field is doing right now
A wave of LLM-agent methods — SWE-Agent, Agentless, AutoCodeRover, LinuxFL+, CoHiKer, AutoKFL, KernelDiag. Reported progress: BM25 16.8% → SWE-Agent 41.6% → LinuxFL+ 52.4% top-1.

**Critically: every 2026 method requires a runnable reproducer and QEMU.** AutoKFL says outright it *"may not be directly applicable to kernel bugs with incomplete reports, unreliable reproducers, or environment-specific failures."*

## The gap we found
Two-part:

**(a) Nobody had asked what those numbers measure.** We re-analysed the field's own released predictions and found accuracy is heavily conditioned on whether the bug report *names* the answer (89.0% vs 35.1%), and more fundamentally on whether the answer is *lexically reachable* from the report at all (42.9% → 12.5%). **34% of bugs have no lexical bridge.**

**(b) Nobody had supplied a non-lexical signal for that regime** — because the obvious one (history) required data the benchmark authors said they couldn't obtain, and because the whole field is racing on execution-based evidence instead.

## What we did differently
1. Used **published predictions** instead of running agents → no API cost, exact reproduction of 4 published numbers
2. **Diagnosed before intervening** — measured *why* systems fail, then chose a signal orthogonal to that failure
3. Built the **history corpus** the benchmark authors lacked (874,211 commits)
4. **Cascade fusion** so precision cannot degrade — a deliberately conservative design
5. **Temporal safety**, with an ablation proving it matters

## Why hasn't anyone done this?
- The analysis needs someone to assemble per-bug predictions from multiple papers — tedious, unglamorous, no new technique
- The history corpus is boring plumbing while everyone chases agents
- **And the reason it's reachable for you is the same reason it's open: it needs no infrastructure.** Every competitor is optimising for what their QEMU clusters enable.

---

# PART 3 — RESULTS (all verified)

## Diagnosis
| Finding | Value |
|---|---|
| Leakage gap (16 configs) | 89.0% vs 35.1% R@1 |
| Statistical validation | Holm p=0.0002 ×4 families; permutation p=0.0001; 200 negative controls |
| Reachability gradient | 42.9% / 21.4% / 12.5% |
| Bugs with no lexical bridge | 34% |
| Agents are lexical retrievers? | No — median pick rank 46 |
| Code-blind baseline | recovers 43–62% of agent accuracy |

## Method
| System | R@10 before | after | Δ [95% CI] |
|---|---|---|---|
| SWE-Agent | 47.0% | 56.4% | +9.4 [+4.3,+15.4] ✓ |
| Agentless | 39.3% | 47.9% | +8.5 [+4.3,+13.7] ✓ |
| AutoCodeRover | 35.9% | 47.0% | +11.1 [+6.0,+17.1] ✓ |
| **LinuxFL+ (SOTA)** | 70.9% | 74.4% | +3.4 [+0.9,+6.8] ✓ |

Standalone (no LLM): lex+content+history = **18.8% R@1 / 47.9% R@10** vs lexical 4.3% / 17.9%.

## Reviewer questions, pre-answered
- **Leakage:** removing the temporal cutoff makes results *worse* (10.3% → 5.1%)
- **Why recall not precision:** prior is coarse — 67.5% subsystem vs 27.4% file (+40.2pp)
- **Generalization:** holds across drivers (+10.5), fs (+8.3), net (+16.7), all three eras

## Verification
`VERIFY.py` — independent re-implementation, 24 assertions, **0 failures**, reproduces 41.6 / 36.8 / 38.8 / 52.4 exactly.

---

# PART 4 — COMPLETION CHECKLIST

## ✅ DONE
- [x] Honest full-kernel evaluation (55,054 candidates)
- [x] Leakage audit + 38 human-verified labels (89.5% detector precision)
- [x] Statistical validation (Holm, permutation, negative controls, balance table)
- [x] Strictness sweep + lower-bound argument
- [x] Lexical reachability characterization
- [x] Mechanism analysis (agents ≠ lexical retrievers)
- [x] Code-blind baseline
- [x] Base-rate correction (caught own confound)
- [x] Independent verification suite — 0 failures
- [x] Mine 874,211 commits
- [x] Temporally-safe historical prior
- [x] Cascade fusion — significant on 4 systems
- [x] Leakage ablation, coarseness explanation, subsystem/era generalization
- [x] Full literature check (~12 searches)

## 🔲 REMAINING — Experiments (1 session)
- [ ] Finish LOO-CV weighted fusion (make O(n), currently O(n²))
- [ ] Ablation: commit subjects vs full bodies
- [ ] Ablation: recency weighting of commits
- [ ] Pin `linux-history` commit SHA for reproducibility

## 🔲 REMAINING — Paper (2–3 sessions)
- [ ] §1 Introduction + contributions
- [ ] §2 Background & related work (**must cite AmaLgam, BugLocator, Sisman & Kak prominently**)
- [ ] §3 Diagnosis (leakage + reachability)
- [ ] §4 Method (history prior + cascade)
- [ ] §5 Evaluation
- [ ] §6 Threats to validity
- [ ] §7 Conclusion
- [ ] Figures: reachability gradient, fusion gains, workflow

## 🔲 REMAINING — Release (1 session)
- [ ] `reproduce.sh` end-to-end
- [ ] Clean README with results table
- [ ] Release 38 labels, prior ranks, verification suite
- [ ] arXiv submission (**do this early — it timestamps the work**)

## 🔲 YOUR TASKS
- [ ] Meet your professor with `FOR_PROFESSOR.md`
- [ ] Ask: is "application + diagnosis + protocol" enough novelty given AmaLgam?
- [ ] Ask: venue — workshop vs MSR vs conference short?
- [ ] Set Scholar alert on LinuxFLBench "Cited by"
- [ ] Confirm co-authorship + letter

---

# PART 5 — MY QUESTIONS FOR YOU

1. **Do you want me to write the paper next, or finish the remaining ablations first?** I'd do ablations first — they're quick and they close reviewer objections before writing sets the numbers in stone.
2. **Have you shown your professor any of this yet?** The AmaLgam question is genuinely hers to rule on, and it changes how we frame §1.
3. **Target venue?** It changes length, format, and tone. Workshop = 4–8 pages; MSR = full paper.
