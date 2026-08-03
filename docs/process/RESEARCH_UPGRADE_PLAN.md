# CrashLocator → Research-Grade: Honest Assessment & Upgrade Plan

*A review in the spirit of a capstone advisor who wants this to become a real paper and a real admissions asset. Blunt on purpose.*

---

## Part 0 — TL;DR

**Is the current project good enough? No — not yet, and in its current framing it would actively hurt you** if shown to a knowledgeable admissions reader or submitted anywhere. The engineering is real and the instincts are right, but the evaluation is invalid, the novelty claims are false, and your headline number is below a 2-year-old published SOTA *on an easier version of the task*.

**Should you throw it away? Absolutely not.** You are ~40% of the way to a genuinely strong project. Keep the topic (Linux-kernel crash/fault localization on LinuxFLBench), keep most of the plumbing, fix the evaluation, and pivot the contribution from "feature engineering + negative results" to **"crash-grounded, call-graph-aware localization that matches LLM-agent accuracy at a fraction of the cost."** That version is publishable and admissions-grade.

---

## Part 1 — Brutally honest audit of what you have

### The three things that would sink you today

**1. Your evaluation ranks against the answer key. This invalidates every number in the draft.**

In `bm25_retriever.py` and `eval_all.py`:

```python
all_files = sorted(set(b['paths'][0] for b in bugs))   # ~205 files
```

Every stage ranks each bug against **only the ~205 files that are ground-truth fixes for *some* bug in the benchmark**. The real task (as defined by the benchmark authors) is to localize within the **full kernel: >69,000 files, >28M lines**. You've replaced "find the needle in the kernel" with "find the needle in a pile of 205 needles." That is why:

- Your "Component field boost" looks magical (+7.2pp). In a 205-file pool, a subsystem prefix trivially isolates the answer. In the real 69K-file kernel, a subsystem match narrows 69K → a few thousand — a completely different problem.
- Your "embeddings don't help" result is an artifact: with 205 highly-distinct files, lexical signal is nearly sufficient, so nothing else can add much.

You also use only `paths[0]`, silently discarding multi-file bugs in both the candidate set *and* the metric.

**Consequence:** none of your reported numbers are comparable to the literature, and the effect is large, not marginal. This is the single most important thing to fix.

**2. You claim someone else's benchmark as your own contribution.**

`paper_draft.md` lists as contribution #5: *"LinuxFLBench is a new public dataset"* and states *"To our knowledge, LinuxFLBench is the first structured benchmark for kernel FL."* It is not yours. It is **FudanSELab's**, published as *"Benchmarking and Enhancing LLM Agents in Localizing Linux Kernel Bugs"* (arXiv 2505.19489, 2025). Your `data/LinuxFLBench/README.md` is literally their README. You also claim the Bugzilla Component field was *"completely ignored by prior work"* — the same paper explicitly uses component/directory structure and builds a directory-aware expansion around it.

Submitting a paper that reclaims another group's benchmark and misattributes prior work is not a small stylistic issue — it is the kind of thing that gets a desk reject and, worse, remembered. The benchmark authors are the natural reviewers.

**3. Your best number loses to a 2023–24-era baseline on an easier task.**

Published LinuxFLBench, **file-level, full-kernel** (their Table 3):

| Method | R@1 | R@5 | R@10 | MRR |
|---|---|---|---|---|
| BM25 (real task) | 0.168 | 0.328 | 0.396 | 0.231 |
| BLUiR (best IR) | — | — | — | 0.321 |
| Agentless (GPT-4o) | 0.368 | 0.492 | 0.504 | 0.419 |
| SWE-Agent (GPT-4o) | 0.416 | 0.552 | 0.584 | 0.476 |
| **SWE-Agent + LinuxFL+** | **0.524** | **0.720** | **0.768** | — |

Your "Best Lexical" on the **205-file** task: R@1 0.308, R@5 0.528, R@10 0.676. That is **below SWE-Agent (0.416 R@1)** even though your task is far easier, and it would fall toward the BM25-real row (~0.17 R@1) once you evaluate honestly over the full kernel.

### The under-powered "negative results"

Negative results *can* be publishable — but only when they're surprising and rigorously established. Yours are neither yet:

- *"General-purpose English MiniLM embeddings don't help on kernel C code"* is the expected outcome, not a finding. You tested **one** weak, non-code model. A reviewer reads this as "they didn't try code embeddings" (CodeT5+, GraphCodeBERT, bge-code, Qwen-code-embed, jina-code). You even admit this in your own threats-to-validity.
- *"LTR underperforms hand-tuned weights due to sampling bias"* describes a **bug in your training setup** (30 sampled negatives, evaluate on all), not a scientific result.
- *"LLM reranking is impractical"* is based on one 3B model with no retrieval grounding and no cost budget.

### What is genuinely good and worth keeping

This is real, non-trivial infrastructure — don't discard it:

- Working retrieval stack: BM25 over paths **and** content, ChromaDB vector index, hybrid fusion, cross-encoder reranker, LTR feature builder, a clean 7-stage ablation harness.
- Correct *instincts*: structured signals matter; call traces are high-precision; latency/cost matter. These are exactly the right things to care about — you just aimed them at the wrong task definition.
- You already parse call traces and map components to paths. That machinery becomes the seed of the upgraded, defensible contribution below.

**Bottom line:** the topic is excellent (kernel FL is hard, current, and respected in SE/ML), your code is a solid base, but the science is currently invalid and the framing is unpublishable. The fix is a genuine pivot in contribution, not a patch.

---

## Part 2 — The upgraded project (same idea, elevated)

> **Constraint honored:** this is *not* a new project. It is the same CrashLocator — Linux-kernel crash/fault localization on LinuxFLBench — with a real task setup, a novel method, and a defensible contribution.

### Title

**CrashLocator: Crash-Grounded, Call-Graph-Aware Fault Localization for the Linux Kernel at Agent-Level Accuracy and a Fraction of the Cost**

### Problem statement

Given a real kernel bug report (title, prose description, and — when present — an oops/panic dump with a call trace, RIP, and symbol+offset), rank the **full kernel's source files (and functions)** by likelihood of containing the fault. Do it accurately *and* cheaply enough to run on every incoming bug.

### Why it matters

The kernel gets thousands of bugs/year against 28M+ lines; triage is a real bottleneck. LLM agents (SWE-Agent, AutoCodeRover) now lead on accuracy but cost many dollars and minutes of GPT-4o per bug, with long, hallucination-prone trajectories. Nobody has shown that a **structured, retrieval-and-graph method can approach agent accuracy at 1–2 orders of magnitude lower cost.** A positive result there is directly useful and is the kind of efficiency/accuracy contribution that SE and ML-systems venues reward.

### Existing research

- **CrashLocator (Wu et al., ISSTA/TSE 2014):** the original idea you're named after — expand suspicious functions along a **static call graph** from crash-stack frames. Predates LLMs; not applied at modern-kernel scale.
- **IR-based FL:** BugLocator, BLUiR, BRTracer, Sentence-BERT rankers. Strong-ish, cheap, but plateau well below agents on the kernel.
- **LLM-agent FL / issue localization:** SWE-Agent, AutoCodeRover, Agentless, OrcaLoca, LocAgent. High accuracy, high cost, general-purpose (not crash- or kernel-aware).
- **LinuxFLBench + LinuxFL+ (FudanSELab, 2025):** the benchmark you use, plus their enhancement (directory-aware expansion + LLM cause hypotheses + LKML mail retrieval + rank fusion). SOTA: SWE-Agent+LinuxFL+ at R@1 0.524 / R@10 0.768.
- **Code retrieval encoders:** CodeT5+, GraphCodeBERT, UniXcoder, bge-code, Qwen-code-embedding — the code-specific models you never tried.

### The gap in current literature

1. **Cost is unmeasured and unoptimized.** Every accuracy gain in this space (including LinuxFL+) comes by *adding* GPT-4o calls. No one reports a **cost–accuracy Pareto frontier** for kernel FL, and no one has a near-SOTA *cheap* method.
2. **The crash signal is under-exploited.** Kernel oops dumps are richly *structured* (frames, RIP, offsets, tainted flags, module list). Prior work either ignores them or, like your current regex, uses only bare function names. No modern method turns the full crash dump + the **kernel call graph** into a suspicion signal at scale.
3. **No learned propagation over kernel structure.** Suspicion "spreads" along calls, includes, and Kbuild/MAINTAINERS subsystem structure. Prior kernel FL uses hand-weighted heuristics or an opaque agent — nobody learns propagation over the kernel's actual dependency graph.

### Our novel contribution (three, and you can ship a strong paper with the first two)

**C1 — A crash-grounded, code-aware retriever that dominates IR baselines.** Parse the oops/panic dump into a *typed crash representation* (frames, faulting symbol+offset, subsystem hints, tainted/module state). Fuse (a) BM25 path+content [you have this], (b) a **code-specific dense retriever** [drop-in replacement for MiniLM], and (c) an **official structural prior** from the kernel's `MAINTAINERS` file and Kbuild tree (keyword/path → subsystem — a principled replacement for your hand-built component map). Retrieve over the **full kernel**, not the answer key.

**C2 — Learned suspicion propagation on the kernel call graph (the algorithmic core).** Build a static call/include graph for the candidate region (via `clangd`/`cscope`/`ctags` + `#include` edges). Seed suspicion at crash-frame and retrieval-matched nodes, then learn to propagate it with either (i) a personalized-PageRank / graph-diffusion baseline or (ii) a small **GNN (GraphSAGE/GAT)** that takes node features [retrieval scores, crash-frame membership, subsystem prior, code-embedding] and predicts fault probability. This is the genuinely novel, name-aligned piece: *CrashLocator's 2014 call-graph idea, learned and combined with modern retrieval, at kernel scale.*

**C3 — A budgeted small-LLM reranker + verifier, and a full cost–accuracy Pareto.** Rerank only the graph-propagated top-k with an **open small model** (Qwen2.5-Coder-7B/32B) or a *strictly budgeted* number of frontier-model calls, plus a grounding check ("does this file plausibly touch the faulting symbol?"). Report accuracy **and dollars/latency per bug** against SWE-Agent, Agentless, and LinuxFL+. **Headline target: match Agentless/SWE-Agent-level R@1 (~0.37–0.42) at ~10–50× lower cost, and beat all IR baselines by a wide margin — with a shot at beating LinuxFL+ on the accuracy/cost trade-off.**

### Technical architecture

```
Bug report ─► Crash Parser ──────────────► typed crash repr (frames, RIP, symbol+offset,
   │            (oops/panic/trace/regs)      tainted flags, module list, subsystem hints)
   │
   ├─► Stage-1 Retrieval over FULL kernel
   │      • BM25 path + content            (reuse)
   │      • Code dense retriever + FAISS   (new: CodeT5+/bge-code/Qwen-code-embed)
   │      • MAINTAINERS/Kbuild subsystem prior (new; replaces hand map)
   │      → top-N candidate files/functions (N≈100–300)
   │
   ├─► Stage-2 Call-Graph Propagation
   │      • build static call+include graph for candidate region
   │      • seed = crash frames ∪ retrieval hits
   │      • PPR/diffusion  ─or─  GNN (GraphSAGE/GAT) → learned suspicion score
   │      → re-ranked top-k
   │
   └─► Stage-3 Budgeted Rerank + Verify
          • small/open LLM (Qwen2.5-Coder) or capped frontier calls
          • grounding check vs faulting symbol
          → final ranked files (+ function-level output)

Everywhere: report Recall@{1,5,10}, MRR, AND $ / latency per bug.
```

### Models to use

- **Retrieval encoders:** CodeT5+ (110M/embedding), GraphCodeBERT, `BAAI/bge-code`, `jina-embeddings-v2-code`, Qwen3-Embedding-code. Compare ≥3; this alone kills the "embeddings don't help" non-result honestly.
- **Reranker (cheap tier):** Qwen2.5-Coder-7B/32B-Instruct, Llama-3.1-8B; cross-encoder you already have as a non-LLM baseline.
- **Reranker (frontier tier, budgeted):** GPT-4o / Claude / a reasoning model — but with a hard call budget, to plot the Pareto against the agents.
- **GNN:** PyTorch Geometric — GraphSAGE / GAT, tiny by ML standards.

### Datasets

- **Primary:** LinuxFLBench (250 bugs) — **cited as FudanSELab's**, evaluated with **their** full-kernel protocol and their released kernel snapshots. No more ranking against the answer key.
- **Training data for the GNN/reranker (also a legit sub-contribution):** mine additional *(bug report → fixing commit → changed files/functions)* pairs from kernel git history + Bugzilla to build a larger *training* set (keep LinuxFLBench held out for test). This is real data, addresses the 250-bug small-data risk, and — unlike the current draft — is an *honest* dataset contribution.
- **Optional external validity:** a small cross-project probe (e.g., QEMU or Android kernel) to show the method isn't LinuxFLBench-specific.

### Evaluation metrics

- Recall@{1,5,10} and MRR (match the benchmark), reported **file-level and function-level**, and correctly handling **multi-file** bugs (`paths[*]`, not `paths[0]`).
- **Cost:** USD/bug and wall-clock/bug; number of LLM calls/tokens. Plot **accuracy vs cost** (the money figure of the paper).
- Ablations: crash parser on/off, code-embed vs MiniLM vs BM25, graph propagation on/off, GNN vs PPR, reranker tiers.
- Statistical rigor: report variance across seeds/folds; significance tests; no tuning on the test split.

### Baselines

BM25 / BLUiR / Sentence-BERT (from the paper), your own cross-encoder, Agentless, SWE-Agent, and **SWE-Agent+LinuxFL+** (use their reported numbers; rerun what you can afford). Include an ablated "your-pipeline-without-graph" to isolate C2's contribution.

### Research risks

- **Beating LinuxFL+ on raw accuracy is hard.** Mitigation: the honest, still-strong framing is *equal accuracy at far lower cost* + a novel learned-graph method. That's publishable even if you don't top the leaderboard.
- **GNN gains may be modest on 250 test bugs.** Mitigation: mined training data; report PPR/diffusion as a strong non-learned fallback so C2 stands even if the GNN is a wash.
- **Crash traces are sparse (~16%).** Mitigation: the method must degrade gracefully to retrieval+graph when no trace exists; measure the trace vs no-trace slices separately (that split is itself an interesting result).

### Engineering risks

- **Call-graph construction at kernel scale.** Mitigation: build the graph only for the Stage-1 candidate region per bug, not all 28M lines; use mature tools (clangd/cscope/ctags/cflow).
- **Reproducing agents is expensive.** Mitigation: cite their published numbers; spend your compute on *your* cheap pipeline and a *small* agent-rerun for sanity.
- **Full-kernel retrieval indexing.** Mitigation: FAISS + chunk-level embeddings; you already have the ChromaDB pattern.

### Timeline (12 weeks, 2 capable engineers)

- **W1–2:** Re-implement the **honest full-kernel protocol**; reproduce BM25-real (~0.168 R@1) to confirm you match the paper. This single step converts your work from invalid to credible.
- **W3–4:** Crash parser (typed representation) + MAINTAINERS/Kbuild subsystem prior. Swap in code embeddings; run the retriever comparison. **(C1 done → already a workshop-worthy result.)**
- **W5–7:** Call-graph builder + PPR/diffusion propagation; then the GNN. **(C2 — the algorithmic core.)**
- **W8:** Mine bug→commit training pairs; train GNN/reranker with LinuxFLBench held out.
- **W9–10:** Budgeted rerank tiers + verifier; produce the **cost–accuracy Pareto**. **(C3.)**
- **W11:** Ablations, function-level eval, multi-file handling, variance/significance, external-validity probe.
- **W12:** Write-up, clean repo, reproducibility (scripts, seeds, a leaderboard-style README).

### Expected difficulty: **8/10.** Retrieval + code-embeddings is easy; honest full-kernel eval is medium; scalable call-graph + GNN + a clean cost-Pareto is genuinely hard and is where the credit lives.

### Publication potential

- **Realistic:** strong **workshop paper** (LLM4Code / Deep Learning for Code (DL4C) / APR / ML4SE / ICSE-SEIP-adjacent) with C1+C2. **High probability** if the honest eval + code-embeddings + graph propagation land.
- **Reach:** **conference short/tool/industry paper** (ISSRE, ASE, SANER, FSE-Industry) if the cost–accuracy result is clean and C2 shows a real, significant lift. Full main-track ICSE/FSE is a stretch for a capstone in 12 weeks — aim workshop-first, extend later.
- **Do not** target where the current draft aims (a full ISSRE paper claiming the benchmark) — that framing is dead.

### Resume impact: **9/10.** "Matched LLM-agent kernel fault-localization accuracy at ~20× lower cost; novel learned call-graph propagation; open benchmark leaderboard" reads like an applied-research hire. Concrete, quantified, systems+ML.

### Admissions impact: **9/10 (with the pivot) vs 4/10 (as-is).** Committees reward (a) correct evaluation, (b) a real algorithmic idea (the GNN propagation), (c) engagement with SOTA, and (d) a workshop paper or arXiv preprint + a clean repo. The current version signals the opposite on (a) and (c). This is the difference between "did a class project" and "did research."

### Workshop or conference paper? **Both are in reach.** Plan for a workshop/arXiv submission at week 12 (C1+C2+cost-Pareto), then extend to a conference short/tool paper with function-level results and the external-validity study.

---

## Part 3 — Ranking the upgrade modules (your weighting)

*Weights: 25% novelty · 20% feasibility · 20% resume · 15% publishability · 10% eng-depth · 10% extensibility. Scores /10, weighted total /10. This tells you what to build first, not ten separate projects.*

| # | Module | Novelty | Feas. | Resume | Pub. | Eng. | Ext. | **Total** | Verdict |
|---|--------|:---:|:---:|:---:|:---:|:---:|:---:|:---:|---|
| 1 | **Honest full-kernel eval + protocol reproduction** | 4 | 10 | 7 | 9 | 6 | 8 | **6.9** | **Non-negotiable. Do first — nothing else counts without it.** |
| 2 | **Cost–accuracy Pareto vs agents** | 8 | 8 | 9 | 9 | 7 | 8 | **8.2** | **Your headline. Cheap to run, hard to argue with.** |
| 3 | **Learned call-graph propagation (GNN/PPR)** | 10 | 6 | 9 | 8 | 9 | 9 | **8.5** | **The algorithmic core / novelty. Highest ceiling.** |
| 4 | **Crash-dump structured parser + subsystem prior** | 8 | 8 | 8 | 7 | 7 | 8 | **7.7** | **On-brand ("CrashLocator"), high ROI, feeds #3.** |
| 5 | **Code-specific dense retrieval (kill the non-result)** | 6 | 9 | 7 | 7 | 6 | 7 | **6.9** | Turns a weak negative into an honest comparison. |
| 6 | **Mine bug→commit training data** | 6 | 7 | 7 | 7 | 7 | 9 | **6.9** | Enables #3; an *honest* data contribution. |
| 7 | **Function-level + multi-file localization** | 6 | 6 | 7 | 7 | 6 | 8 | **6.4** | Depth for the conference extension. |
| 8 | **Budgeted small-LLM reranker + verifier** | 6 | 7 | 8 | 6 | 7 | 7 | **6.6** | Makes the Pareto win concrete. |
| 9 | Cross-project external validity (QEMU/Android) | 5 | 5 | 6 | 7 | 5 | 8 | **5.8** | Nice-to-have; strengthens reviews. |

**Build order:** 1 → 4 → 5 → 2 → 3 → 6 → 8 → 7 → 9. Modules 1–5 alone = an honest workshop paper. Add 2+3 and you have the story. Everything else is the conference extension.

---

## Part 4 — Immediate next actions (this week)

1. **Delete the benchmark-ownership and "ignored by prior work" claims** from `paper_draft.md`. Re-cite LinuxFLBench as FudanSELab (arXiv 2505.19489). Non-negotiable, do it today.
2. **Re-run BM25 over the full kernel** and confirm you reproduce ≈0.168 R@1 / 0.231 MRR. The moment you match their BM25, your project is credible again.
3. **Swap MiniLM → one code embedding model** (CodeT5+ or bge-code) on the honest task and see the real delta.
4. Then start the crash parser (Module 4) — it's the highest-ROI, most on-brand next step.

---

### Sources
- FudanSELab, *Benchmarking and Enhancing LLM Agents in Localizing Linux Kernel Bugs* (LinuxFLBench, LinuxFL+): [arXiv:2505.19489](https://arxiv.org/abs/2505.19489) · [HTML](https://arxiv.org/html/2505.19489v1) · [OpenReview](https://openreview.net/forum?id=8sb8wAcD7F) · [GitHub](https://github.com/FudanSELab/LinuxFLBench)
- Wu et al., *CrashLocator: Locating Crashing Faults Based on Crash Stacks* (ISSTA 2014) — the call-graph-expansion idea this upgrade modernizes.
