# CrashLocator — Everything, Explained From Zero

*Assumes you know nothing. Read top to bottom. Written so you can defend every sentence.*

---

# PART 1 — THE PROBLEM

## 1.1 What is the Linux kernel?

The core program that runs Android phones, most web servers, and most of the internet's infrastructure. It is **~28 million lines of C code in ~69,000 files**. Thousands of people contribute to it.

## 1.2 What goes wrong

Users file **bug reports**: "my wifi disconnects after suspend," "system freezes when I plug in a USB drive." Sometimes the kernel also prints a **crash log** (called an *oops* or *panic*) — a technical dump listing which functions were running at the moment it died.

## 1.3 The task: fault localization

A developer must figure out **which of the 69,000 files contains the bug**. That job is called **fault localization** (FL). Doing it by hand is slow, so there's a research race to automate it.

## 1.4 Why this is hard

- 69,000 files is an enormous search space.
- Bug reports are written by users, not developers — vague, inconsistent.
- The crash log tells you where the program *died*, which is often **not** where the bug *is* (more on this — it's the heart of our project).

---

# PART 2 — HOW PEOPLE MEASURE PROGRESS

## 2.1 The benchmark

**LinuxFLBench** (Fudan University, 2025) is a test set of **250 real kernel bugs**. For each bug it records the report and the **file that developers actually changed to fix it**. That fixed file is treated as "the right answer."

Everyone building kernel-FL systems scores themselves on this. It is the scoreboard of the field. **We did not create it. It is not ours.**

## 2.2 The scores

- **Recall@1 (R@1)** — how often the system's *top* guess is the right file.
- **Recall@5 / @10** — how often the right file is anywhere in the top 5 / top 10.
- **MRR (Mean Reciprocal Rank)** — average of 1/(position of right answer). If it's always #1, MRR = 1.0. Always #2 → 0.5. Rewards ranking the answer high.

## 2.3 Current published scores (the leaderboard we're auditing)

| Method | R@1 | MRR |
|---|---|---|
| BM25 (basic word matching) | 16.8% | 0.231 |
| Agentless (GPT-4o) | 36.8% | 0.419 |
| SWE-Agent (GPT-4o) | 41.6% | 0.476 |
| SWE-Agent + LinuxFL+ | **52.4%** | — |

"Agents" = an LLM that explores the codebase over many steps. Accurate, but costs roughly **$2 and minutes per bug**.

---

# PART 3 — WHAT WE ORIGINALLY BUILT, AND WHY IT WAS BROKEN

## 3.1 The original project

Build a better ranker by combining signals: word-matching on file paths, word-matching on file contents, a boost for files matching the bug's "Component" tag, and a boost for functions named in the crash log. It scored ~30% R@1 and looked good.

## 3.2 The fatal flaw

The code built its list of candidate files like this:

```python
all_files = set(bug['paths'][0] for bug in bugs)   # ≈205 files
```

It ranked each bug against only **205 files — and every one of those 205 was the correct answer to some bug in the set.**

**Analogy:** the real task is finding one specific person in a city of 69,000. The code was finding them in a room of 205 people, where everyone in the room was somebody's answer. Not a haystack — a small pile of needles.

**Consequence:** every original number was meaningless and not comparable to anyone else's. Fixing this was mandatory.

## 3.3 Two more problems in the old write-up

1. It claimed **LinuxFLBench was our contribution** ("a new public dataset"). It is Fudan's. That alone could get a paper desk-rejected.
2. It contained **fabricated citations** — including an invented ChromaDB arXiv paper with a made-up author list.

Both are now flagged and being fixed.

---

# PART 4 — THE SUSPICION THAT BECAME THE PROJECT

Fixing the evaluation forced a deeper question: **is the whole field measuring the right thing?** We found three cracks.

## 4.1 Crack 1 — graded on the wrong location

The "right answer" is the file developers *patched*. But the bug's actual **root cause** is often somewhere else. A developer may add a safety check at the point of failure, while the true culprit is three layers deeper.

**We measured it.** Of the bugs whose crash log names a file, in **94% (17 of 18)** the file actually fixed was a **different** file.

Real example — **bug 196743**:
- Crash log points at: `drivers/net/wireless/intel/iwlwifi/pcie/tx.c`
- File actually fixed: `drivers/net/wireless/intel/iwlwifi/mvm/mac80211.c`

Also: in **67% (32 of 48)** of bugs with a readable crash trace, the function that got fixed **never appears in the trace at all**.

**Why it happens:** a crash is detected at the *victim*, not the *culprit*. If code corrupts memory, the crash happens later, when something else touches that memory.

## 4.2 Crack 2 — the answer is partly leaked

Every bug carries a **Component** tag from the bug tracker (e.g. "network-wireless"). We found that in **48% (121 of 250)** of bugs, that tag's words **literally appear in the correct file's path**. A system can score by string-matching, with zero understanding of code.

## 4.3 Crack 3 — the bugs are old and public

The reports are mostly from **2003–2011** (only 2 after 2019). They've been on the public internet for over a decade — so they're almost certainly inside every LLM's training data. The model may be *remembering*, not reasoning.

## 4.4 Crack 4 (bonus) — one bug, one file

**100% (250 of 250)** of the ground-truth answers are a **single file**. But the bugs that matter most in the kernel — race conditions, use-after-free, memory corruption — are *interactions between multiple places*. The benchmark structurally cannot represent them. "Which file?" is the wrong question for exactly the bugs security people care about.

---

# PART 5 — WHAT WE ARE BUILDING (two deliverables)

**A · The Audit** — a measurement study. *How much of the reported accuracy is shortcuts rather than fault understanding?*

**B · The Honest Evaluation Set** — a corrected way to measure: fresh bugs the models can't have memorized, with "right answers" based on the actual root cause instead of just where the patch landed.

They work together: the audit **earns the right** to propose the fix. A pure critique makes enemies; a new benchmark with no motivation gets ignored.

**We are NOT saying LinuxFLBench is wrong.** We say it **measures something narrower than it appears**. It created the task; our work depends on it existing. Use that phrasing always.

---

# PART 6 — THE TWO WORKFLOWS (this is what confused you)

There are **two different workflows** and mixing them is what makes this confusing.

## 6.1 Workflow 1 — what a bug-finding system does

```
Bug report ──► search 55,054 kernel files ──► ranked list of guesses ──► score it
```

This already exists. It's what everyone builds. It runs once per bug.

## 6.2 Workflow 2 — what OUR RESEARCH does

We run Workflow 1 **many times over the same bugs**, and each time we **delete one piece of the bug report** before handing it over. Then we compare the scores.

| Run | What the system is given | Score (R@1) | What it tells us |
|---|---|---|---|
| 1 | Everything | **12.5%** | baseline |
| 2 | Everything except the metadata tag | 12.5% | no change → it wasn't relying on the tag |
| 3 | Only the crash log | **2.9%** | collapse → the crash log is nearly useless |
| 4 | Everything, minus words that appear in the answer's filename | **3.7%** | collapse → **this** was the crutch |

**The finding:** ~70% of the score disappears when the report can no longer *name* the answer. The system was mostly matching filename words — not understanding the bug.

**That's the whole method.** Workflow 1 is the thing under the microscope. Workflow 2 is the microscope.

---

# PART 7 — "HOW CAN YOU EVALUATE WITHOUT A BENCHMARK?" (the professor's question)

This is the most important idea in the project. Three explanations — read all three; one will click.

## 7.1 The worry

*"You're saying the benchmark is unreliable. But you use that same benchmark to measure things. Isn't that circular — using a broken ruler to prove the ruler is broken?"*

## 7.2 Answer 1 — the broken thermometer

Suppose you have a thermometer and you don't know whether it's calibrated. It might read 5° too high.

- **Can you answer "is the room exactly 20°C?"** No. You'd need a correct thermometer.
- **Can you answer "did the room get warmer when I turned the heater on?"** **Yes — easily.** Read it before, read it after, compare. If it's consistently 5° off, that error is in *both* readings and **cancels out in the difference.**

**Our audit only ever asks the second kind of question.** We never ask "is this prediction correct?" We ask "did the score *drop* when I removed this information?" A miscalibrated benchmark still answers that perfectly, as long as it's *consistently* miscalibrated — and it is, because it's the same benchmark, same bugs, same scoring, every run.

## 7.3 Answer 2 — catching a cheating student

A student scores 90% on an exam. Did he understand the material, or memorize a leaked answer key?

**You do not need to know the correct answers to find out.** Reword the questions — same content, different phrasing — and re-test:
- Understood it → still ~90%.
- Memorized the key → collapses to 30%.

The **drop** reveals what was going on. You never graded anything yourself.

## 7.4 Answer 3 — the actual numbers

From our run: 12.5% → 3.7% when we remove words that overlap the answer's filename. Everything else was held fixed — same system, same 136 bugs, same scoring, same ground truth. **The only thing that changed was the information available.** So the 8.8-point fall can only be caused by that. This is a **controlled experiment**, not a leaderboard.

## 7.5 But part B *does* need ground truth — here's where it comes from

For the new benchmark we must say where the bug really is. We avoid opinion by using **mechanical evidence**:

| Source | What it gives | Why it's trustworthy |
|---|---|---|
| `git bisect` | The commit that introduced the bug | An automated procedure; anyone can re-run it |
| **KASAN** sanitizer reports | Where memory was allocated and freed — the *causal* site | The kernel prints it; not a judgment call |
| Maintainer discussion | The developer stating the root cause | The person who fixed it said so |
| Two independent labelers | Agreement score (Cohen's κ) | Subjectivity gets *quantified*, not hidden |
| Report date > model cutoff | Contamination control | A date comparison; objectively checkable |

## 7.6 The honest limit (say this yourself, out loud)

No benchmark is ever *proven* correct. Benchmarks are argued for through **construct validity** — does the measurement match the concept it claims to measure? We are not claiming a perfect ruler. We claim **a demonstrably better-aligned one, with its assumptions written down**. Admitting this makes you sound like a researcher, not a salesperson.

---

# PART 8 — EVERYTHING WE'VE ACTUALLY DONE

## 8.1 Fixed the evaluation
- Candidate set **205 → 55,054** files (every `.c`/`.h` in the kernel tree).
- Built fast BM25 (numpy inverted index) + a content index (**648k terms, 7.4M postings**), cached and reproducible.

## 8.2 Pre-flight audit (the go/no-go)

| Measurement | Result |
|---|---|
| Crash names a file, but fix is elsewhere | **94%** (17/18) |
| Fixed function absent from crash trace | **67%** (32/48) |
| Ground truth that is single-file | **100%** (250/250) |
| Fix path contains the Component tag verbatim | **48%** (121/250) |
| Report dates | mostly **2003–2011** |

## 8.3 The differential audit

5 systems × 8 interventions, with **paired bootstrap 95% confidence intervals** (5,000 resamples). `*` = statistically significant.

**Result 1 — filename overlap dominates (significant everywhere)**

| System | Full | Words-masked | Drop (95% CI) |
|---|---|---|---|
| hybrid | 12.50% | 3.68% | **−8.82** [−13.97, −3.68]* |
| path | 4.41% | 0.74% | **−3.68** [−7.35, −0.74]* |
| content | 9.56% | 5.15% | **−4.41** [−8.09, −1.47]* |

**Result 2 — the crash log alone is nearly useless.** Every system falls to **0.74–2.94%** (hybrid −9.56pp*). This matches the 94%/67% findings from a completely different direction.

**Result 3 — descriptions help or hurt depending on system.** Title-only *beats* the full report for path-matching (**+7.35pp***) but *loses* for content-matching (**−6.62pp***). A blanket "descriptions hurt" claim would have been wrong.

**Result 4 — metadata in the query text: not significant** on any system.

## 8.4 Where we stand vs. published numbers

| | R@1 | MRR |
|---|---|---|
| Published BM25 | 16.8% | 0.231 |
| **Ours (best)** | 12.5% | **0.214** |

MRR close, R@1 lower — explained by the version mismatch below. **We are not claiming reproduction yet.**

---

# PART 9 — THE SELF-CORRECTION (tell this story; it's your credibility)

We reported **"metadata accounts for ~47% of performance."** **It was wrong. We retracted it.**

**The bug:** rank was computed as `(scores > truth_score).sum() + 1`. When an intervention emptied the query, every file tied at score 0 — nothing was *strictly* greater — so the true file was awarded **rank 1**. Degenerate conditions scored **perfectly**. `crash_only` showed a fake **67.65%**.

**The fix:** `rank = (s > s_truth).sum() + (s == s_truth).sum()` — every tied file counts as ahead.

**After the fix, the metadata claim did not survive.**

**How it was caught:** the 67.65% looked implausible, so we asked why instead of celebrating. That instinct — distrusting your own good news — is the single most important research habit.

---

# PART 10 — LIMITATIONS (state these before anyone else does)

1. **Version mismatch.** We have one kernel tree (v7.0-rc3); the bugs span 120 versions from 2003–2011. Only **136/250** bugs are usable. Worse, this creates **survivorship bias** — files that still exist today belong to long-lived subsystems. *Fix: download the benchmark's per-version sources.*
2. **Small n.** 136 bugs → 1 bug = 0.74pp. Anything under ~2pp is noise. Only large effects are claimed.
3. **Retrieval systems only.** No dense retriever or LLM audited yet — so **nothing here generalizes to agents** like SWE-Agent. This is the biggest gap.
4. **One intervention is near-tautological.** Masking filename words for a *path*-matching system is almost circular (paths are all it can match). It's informative for content-matching, and becomes the real control for dense/LLM systems.
5. **Crash-log measurements have small n** — only 18 bugs name a file, 48 have parseable traces.
6. **Heuristic parsing.** Crash sites and fix sites are extracted by regex; your manual labeling verifies a sample.
7. **One tie-breaking convention.** We chose pessimistic; optimistic would raise all numbers.

---

# PART 11 — THE REFERENCE PAPERS AND WHAT WE LEARNED FROM EACH

## Tier 1 — the papers we stand on

**LinuxFLBench** — *Benchmarking and Enhancing LLM Agents in Localizing Linux Kernel Bugs*, Fudan, [arXiv:2505.19489](https://arxiv.org/abs/2505.19489)
> **What it is:** the benchmark we audit — 250 kernel bugs, plus "LinuxFL+," their enhancement.
> **What we learned:** the real task is full-kernel (69k files); agents beat classical IR (SWE-Agent 41.6% vs BM25 16.8%); LinuxFL+ pushes to 52.4%. Also that they *do* use directory/component structure — which is why our old draft's claim that the Component field was "ignored by prior work" was false.
> **How we use it:** it's our object of study and our source of baseline numbers.

**Assessing the Impact of Code Changes on Fault Localizability of LLMs** — ICST 2026, [arXiv:2504.04372](https://arxiv.org/abs/2504.04372)
> **What we learned:** semantic-preserving code changes make LLMs fail on **78%** of faults they previously localized — they key on surface syntax, not meaning.
> **How we use it:** this is our methodological sibling and proof the field takes this style of result seriously. Our differentiation: they did general code, we do the kernel + crash evidence.

**SweRank** — *Software Issue Localization with Code Ranking*, [arXiv:2505.07849](https://arxiv.org/abs/2505.07849)
> **What we learned:** a trained retriever beats costly agents on general repos — "cheap beats expensive" is already established.
> **How we use it:** it kills the naive version of our old plan and tells us to stay in the kernel niche.

**LocAgent** — *Graph-Guided LLM Agents for Code Localization*, ACL 2025, [arXiv:2503.09089](https://arxiv.org/abs/2503.09089)
> **What we learned:** turning a repo into a dependency graph gets **92.7%** file-level accuracy at **~86% lower cost**.
> **How we use it:** it's exactly the call-graph idea we once planned — already done for Python. Confirms the pivot to auditing was right.

## Tier 2 — kernel-specific

**Towards Better Linux Kernel Fault Localization** — [arXiv:2607.00562](https://arxiv.org/html/2607.00562)
> Published **this month**; closest competitor. Read it first and differentiate deliberately.

**Live-kBench** — [arXiv:2602.02690](https://arxiv.org/html/2602.02690v3)
> **What we learned:** a self-evolving, contamination-resistant kernel benchmark fed by fresh syzbot bugs already exists — for crash **resolution**.
> **How we use it:** we must cite it and be precise that our contribution is **localization** with **causal** ground truth, not resolution.

**KGym / CrashFixer** — NeurIPS 2024, [arXiv:2407.02680](https://arxiv.org/pdf/2407.02680) · **RGym** — [arXiv:2511.15757](https://arxiv.org/html/2511.15757)
> Kernel crash/repair platforms + syzbot datasets. Sources of fresh bugs; RGym removes the Google-Cloud dependency.

**KernelGPT** — ASPLOS 2025
> LLM-guided kernel fuzzing found **24 new bugs, 11 CVEs**. Evidence the area is real and high-stakes.

**Characterizing False-Positive Bug Reports in the Linux Kernel** — [arXiv:2605.07678](https://arxiv.org/html/2605.07678)
> ~65% of syzkaller bugs lack a proof-of-concept — a warning about ground-truth quality in any syzbot-derived set.

## Tier 3 — methodology and stakes

**You Cannot Fix What You Cannot Find!** — IEEE, [8730164](https://ieeexplore.ieee.org/document/8730164/)
> Precedent that fault-localization setup **biases** downstream conclusions. Anchors our validity argument in accepted prior work.

**AutoCrashFL** — [arXiv:2510.22530](https://arxiv.org/html/2510.22530)
> Industrial crash **root-cause** localization: crash site ≠ root cause. Direct external support for our central claim.

**Fixing Security Vulnerabilities with AI in OSS-Fuzz** — ICSE-SEIP, [arXiv:2411.03346](https://arxiv.org/abs/2411.03346)
> **What we learned:** Google runs an agentic LLM that produces plausible patches for **61–72%** of historical vulnerabilities, resolves **~15%** end-to-end, and has merged patches into production open source.
> **How we use it:** this is our "why it matters." Mis-measured tools are being deployed on **security** code.

> ⚠️ **Classics still to verify before citing:** CrashLocator (Wu et al., ISSTA 2014), BugLocator (Zhou et al., ICSE 2012), BLUiR (Saha et al., ASE 2013), BM25 (Robertson & Walker, SIGIR 1994). Confirm every detail — the old draft got BugLocator's venue and authors wrong.

---

# PART 12 — EVERY QUESTION, ANSWERED

**Q (prof): If you question the benchmark, how do you know you're right?**
→ Part 7. Short version: the audit is *differential* — we compare scores to each other, never to truth. Broken thermometer still measures change.

**Q: Aren't you just criticizing other people's work?**
→ No. Critique **plus** a fix. And the framing is "measures something narrower than it appears," never "wrong." Their benchmark created the task.

**Q: Has this been done before?**
→ The method exists for code-*generation* benchmarks and for general FL (ICST 2026's 78% result). **Nobody has applied it to the kernel**, where all the assumptions break hardest, and nobody has combined it with crash-evidence analysis. That's our slice — real but *incremental* novelty. Do not claim a paradigm shift.

**Q: What if the effect disappears with more data?**
→ A null result is still publishable ("we stress-tested it; it holds up"). And deliverable B stands regardless.

**Q: Why is your R@1 below the published BM25?**
→ Two known deviations: one kernel version instead of 120 (only 136/250 bugs usable) and path/content matching only. Closing that gap is the current exit gate.

**Q: Is n=136 enough?**
→ Not for small effects — 1 bug = 0.74pp, so we treat <2pp as noise and report bootstrap CIs. Only large effects are claimed. Version-matched sources restore all 250.

**Q: Is any of this actually used in the real world?**
→ Yes — Google OSS-Fuzz's agentic patcher (61–72% plausible patches, ~15% resolved, merged into production). Also Copilot/Cursor/Devin in industry. Agents cost ~$2/bug.

**Q: Isn't "mask the answer words" rigged? Of course it drops.**
→ Fair for *path* matching — near-tautological, and we say so. Not for content matching, which keeps 54% of its accuracy without the overlap. It becomes the essential control once we add dense retrievers and LLMs.

**Q: Why not just build a better localizer?**
→ Because SweRank and LocAgent already own "cheap beats agents," a kernel-FL paper appeared this month, and those groups have far more compute. Competing head-on loses. Auditing turns their crowding into our advantage.

**Q: What's the deliverable, a benchmark or a study?**
→ Both. The study motivates the benchmark; the benchmark makes the study durable. If time runs short, the study alone is a paper.

**Q: What could make this fail?**
→ (1) Effects shrink on version-matched data; (2) someone publishes the same audit first; (3) the labeling takes too long. Mitigations: the corrected evaluation is valuable regardless; we move fast and post a preprint; labeling is 30 bugs, not 250.

**Q: What do you need from me (the professor)?**
→ Sign-off at four checkpoints (labeling protocol, intervention design, validity of the new set, paper draft), co-authorship, and a letter for December applications.

---

# PART 13 — WHAT'S NEXT

| Who | Task |
|---|---|
| **Krishank** | Rotate the leaked API key · label the 30 bugs · download per-version kernel sources · verify ⚠️ citations |
| **Assistant** | Add a dense code retriever, then an LLM system · temporal contamination split · bug-class stratification |
| **Advisor** | Approve the labeling protocol and intervention fairness |

**Target:** arXiv preprint + reproducible GitHub + workshop submission (LLM4Code / DL4C / APR) by **late November 2026**, ahead of December MS deadlines.

---

# GLOSSARY

| Term | Meaning |
|---|---|
| **Fault localization (FL)** | Finding which file/function contains a bug |
| **BM25** | Classic word-matching search algorithm; a smarter Ctrl-F. Bag-of-words: it ignores word order |
| **R@1 / R@5 / R@10** | How often the right file is in the top 1 / 5 / 10 guesses |
| **MRR** | Average of 1/(rank of the right answer) |
| **Agent** | An LLM that explores a codebase over many steps |
| **Oops / panic / crash log** | The kernel's printout when it dies |
| **KASAN** | Kernel tool that reports memory errors, including where memory was allocated/freed |
| **git bisect** | Automated search through history for the commit that introduced a bug |
| **syzbot / syzkaller** | Google's automated kernel bug-finding system; produces fresh bugs daily |
| **Ablation / intervention** | Removing one input to see how much it mattered |
| **Differential measurement** | Comparing two measurements to each other so systematic error cancels |
| **Paired bootstrap** | Resampling the same bugs many times to get a confidence interval |
| **Confidence interval (95%)** | Range of plausible values; if it excludes 0, the effect is significant |
| **Construct validity** | Whether a measurement actually captures the concept it claims to |
| **Data contamination** | The test data was in the model's training data |
| **Survivorship bias** | Skew from only analyzing things that survived (e.g. files still in modern kernels) |
