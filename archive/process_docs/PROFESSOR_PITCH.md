# Advisor Recruitment Pitch — CrashLocator

*Two pieces: (1) a short cold email to open the door, (2) a one-page project brief to attach. Fill in every `[bracket]`. Keep the email under ~180 words — professors skim.*

---

## 1 · Cold email (paste, customize, send)

**Subject:** Undergrad research — cheap, robust fault localization for the Linux kernel

Dear Professor [Last Name],

I'm [Your Name], a [year, e.g. final-year] [major] student at [University]. I'm building a capstone research project on **automated fault localization for the Linux kernel** and I'd value your guidance — I think it's close to a workshop paper and I'd like to do it properly.

Short version: the best kernel bug-localization systems today are LLM agents (SWE-Agent, AutoCodeRover) that are accurate but cost dollars and minutes per bug. Recent work (SweRank, LocAgent) shows cheap retrieval/graph methods can match agents — but only on general Python repos, and none of them use the kernel's **crash dumps**. I'm testing whether a crash-grounded, call-graph method can match agent accuracy on the LinuxFLBench benchmark at ~10–50× lower cost, and whether it's more **robust** to code perturbations that break current LLM localizers (a known open problem).

I already have a working prototype and results. A one-page brief is attached. Could I get 20 minutes to hear whether this is worth pursuing and whether you'd be open to advising it?

Thank you for your time,
[Your Name] · [email] · [GitHub link]

---

## 2 · One-page project brief (attach as PDF or paste below the email)

### CrashLocator: Robust, crash-grounded kernel fault localization at a fraction of agent cost

**Problem.** Given a Linux-kernel bug report (and, when present, an oops/panic crash dump), rank the kernel's ~69,000 source files by likelihood of containing the fault. This is the triage bottleneck in kernel development, and the benchmark for it — LinuxFLBench (Fudan, 2025) — is almost untouched outside its creators.

**State of the art & the gap.**
- *Agents* (SWE-Agent, AutoCodeRover + LinuxFL+) lead on accuracy (R@1 ≈ 0.42–0.52) but are expensive (~$2/bug budgets) and slow.
- *Cheap retrieval/graph methods* (SweRank, LocAgent) now match agents at ~86% lower cost — **but only for general Python repositories.**
- **Nobody has:** (a) ported the cheap-retriever + code-graph recipe to the kernel's C code at scale, (b) exploited the **crash dump** as a localization signal, or (c) tested robustness — despite the 2026 finding that LLM localizers fail on 78% of faults under semantic-preserving code changes.

**Approach (3 parts).**
1. **Crash-grounded retrieval** — parse the oops/panic dump into a typed representation; fuse BM25 + a code-specific embedding model + an official subsystem prior (kernel `MAINTAINERS`/Kbuild). Full-kernel candidate set, not a shortlist.
2. **Learned suspicion propagation on the call graph** — seed suspicion at crash frames + retrieval hits; propagate via personalized-PageRank, then a small GNN. *(The algorithmic core.)*
3. **Budgeted rerank + cost–accuracy Pareto** — a small/open LLM reranker, reported against agents on both **accuracy and dollars/latency**, plus a **robustness** evaluation under code perturbations.

**Why it's feasible in one term.** The benchmark and kernel sources are public; everything runs on a single GPU / a modest API budget. A working prototype (BM25 + retrieval + reranker + evaluation harness) already exists.

**Target outcome.** A workshop paper / arXiv preprint (LLM4Code, DL4C, APR, or ISSRE/ASE short) with a reproducible open-source release.

**What I'm asking of you.** Light supervision — periodic feedback on framing and evaluation, and a sanity check before submission. I'm hoping this can lead to a co-authored preprint and, if the work merits it, a recommendation letter for my MS applications (due December 2026).

**Key references.**
- FudanSELab, *Benchmarking and Enhancing LLM Agents in Localizing Linux Kernel Bugs* (LinuxFLBench), arXiv:2505.19489
- *SweRank: Software Issue Localization with Code Ranking*, arXiv:2505.07849
- *LocAgent: Graph-Guided LLM Agents for Code Localization*, ACL 2025 (arXiv:2503.09089)
- *Assessing the Impact of Code Changes on the Fault Localizability of LLMs*, ICST 2026 (arXiv:2504.04372)

---

### Tips for using this
- **Target 2–3 professors**, not one — pick faculty in software engineering, systems, or ML-for-code. Check they've published something adjacent (bug detection, program repair, code LLMs, kernel/systems).
- **Personalize one sentence** per professor: "I read your work on [X] and think the [graph/robustness] angle connects."
- Send **now.** A professor who's seen three months of your work writes a far stronger December letter than one you meet in November.
- If they say yes: ask for a recurring 30-min check-in. Regular contact is what turns "advisor" into "letter writer who can say something specific."
