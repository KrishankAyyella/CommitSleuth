# The Workflow, Narrated — and How We Differ from CoHiKer

*Two things: (1) the diagram explained line by line so you can talk through it, (2) an honest comparison against the July-2026 kernel FL paper.*

---

# PART A — READ THE DIAGRAM OUT LOUD

The diagram has **two boxes** because there are **two different workflows**. Mixing them is what makes this confusing.

## Box 1 (top) — "What a bug-finding system does"

This is **not our work**. This is what already exists — what everyone in the field builds. Four steps, left to right:

1. **Bug report** — a user's complaint ("wifi crashes on resume"), sometimes with a crash log.
2. **Search 55,054 kernel files** — the system matches words from the report against files.
3. **Ranked guesses** — output is an ordered list: file #1, #2, #3...
4. **Score it** — was the correct file in the top 1, top 5, top 10?

Underneath is a **real example, bug 196743**:
- The crash log points at `iwlwifi/pcie/tx.c`
- The file actually fixed was `iwlwifi/mvm/mac80211.c`
- **Different files.** This happens in **94%** of the bugs where the crash log names a file.

> **Say to your professor:** *"The top box is the thing everyone builds. It's the object of study, not my contribution."*

## Box 2 (bottom, highlighted) — "What WE do"

We take that same system and run it **over and over on the same bugs**, deleting **one piece of the report each time**, then compare scores.

| Run | What the system gets | Score | Meaning |
|---|---|---|---|
| 1 | Everything | **12.5%** | baseline |
| 2 | Everything except the metadata tag | 12.5% | unchanged → wasn't relying on it |
| 3 | Only the crash log | **2.9%** | collapse → crash log nearly useless |
| 4 | Everything minus words appearing in the answer's filename | **3.7%** | collapse → **this** was the crutch |

**The green conclusion bar:** ~70% of the score vanishes when the report can no longer *name* the answer. The system was largely matching filename words, not understanding the bug.

**The italic line is the punchline:** *we never needed to know which file is "really" buggy — we only compared scores to each other.*

> **Say to your professor:** *"Box 1 is the microscope's subject. Box 2 is the microscope."*

---

# PART B — OUR WORKFLOW, START TO END

## Stage 0 — Fix the foundation ✅ done
Replace the broken candidate set (205 files, all of them answers) with the real one (**55,054** files). Build fast BM25 + a content index (648k terms, 7.4M postings), cached and reproducible.

## Stage 1 — Pre-flight: is the thesis even true? ✅ done → GO
Measured on the benchmark's own data: 94% crash≠fix · 67% fixed function absent from trace · 100% single-file ground truth · 48% component-tag leakage · reports mostly 2003–2011.

## Stage 2 — The differential audit 🔄 in progress
For each **system** × each **intervention**, run all bugs and record R@1/5/10 + MRR, with **paired bootstrap 95% CIs** (5,000 resamples).
- **Systems:** BM25-path · BM25-content · hybrid · +component-boost *(next: dense code retriever, then an LLM)*
- **Interventions:** full · no-metadata · no-crash · crash-only · title-only · description-only · mask-answer-words
- **Output:** which information each system actually depends on.

## Stage 3 — Human causal labeling ⏳ waiting on you
For 30 bugs, read the report + patch + discussion and judge the **true root cause**, then compare with the patched file. Two labelers, report Cohen's κ. This converts "94% by regex" into a human-verified claim.

## Stage 4 — Contamination control ⏳ planned
Split bugs by date relative to model training cutoffs; re-run. Old bugs may be memorized; fresh ones can't be.

## Stage 5 — The honest evaluation set ⏳ planned
Fresh syzbot bugs, ground truth from **`git bisect` + KASAN sanitizer output** (causal origin, not just patch location), metadata stripped, stratified by bug class (race / UAF / logic).

## Stage 6 — Write and release ⏳ Nov
arXiv preprint + reproducible GitHub + workshop submission.

**One sentence:** *fix the measurement → prove the shortcuts exist → verify with humans → control for memorization → publish a corrected way to measure.*

---

# PART C — COHIKER: THE HONEST COMPARISON

**Paper:** *Towards Better Linux Kernel Fault Localization: Contrastive Reasoning and Hierarchical Context Analysis* (CoHiKer), Tianjin University, 2026. [arXiv:2607.00562](https://arxiv.org/html/2607.00562v1)

## C.1 What they built

An **LLM-based method** with two parts:
1. **Contrastive reasoning** — mutate a failing test case until it passes, then have the LLM reason about the behavioral difference to infer the root cause.
2. **Hierarchical context analysis** — narrow file → method using crash reports, syscall semantics, inter-file dependencies.

**Results:** +26% Top-1 at file level, +57% at method level over LLM baselines; 8.8×–28.9× fewer tokens. Evaluated on **210 bugs extended from kGym** (syzbot-derived), **not LinuxFLBench**. Also generalizes to SWE-bench-lite.

## C.2 ⚠️ The part you must know — they partially found our leakage result

Section 4.1.1, verbatim:

> *"while manually checking the quality and correctness of the datasets, we found that some bug reports may **explicitly reference the faulty files or methods, which can significantly reduce the difficulty of fault localization**."*

And their Table 2, for the kGym subset: of **88** reproducible bugs, **79 mention the faulty file** in the report, only **9 don't** (`MN/UN = 79/9`). At method level, `50/38`.

**That is ~90% leakage, reported by a method paper, in passing.**

They also state the symptom-vs-root-cause gap as their motivation:
> *"The pronounced gap between bug symptoms and root causes… a file-system bug triggers a crash in memory management through shared states, with the faulty file absent from the bug report."*

**What this means for us — be honest:** "bug reports leak the answer" and "the crash site isn't the fault site" are **no longer novel observations**. They are now in print. If you claim to have discovered either, a reviewer who has read CoHiKer will reject you.

## C.3 What is still genuinely ours

CoHiKer *noticed* these problems and worked around them **for its own method**. Nobody has treated them as a **measurement-validity problem for the field**. Specifically, still open:

| Open problem | CoHiKer | Us |
|---|---|---|
| How much of **reported accuracy across systems** is shortcut? | not measured | **the audit** — controlled interventions, multiple systems, CIs |
| Is **patch location** the right ground truth at all? | still validates against the official patch | we measure fix-vs-causal-origin divergence directly |
| **Contamination** (bugs in training data) | not addressed | temporal split as a control |
| **LinuxFLBench's** validity specifically | moved to kGym; LinuxFLBench unaudited | we audit the benchmark LinuxFL+ and others report on |
| **Multi-site bugs** (races, UAF) | single fault location assumed | we show 100% single-file ground truth structurally excludes them |
| A **contamination-resistant, causally-grounded** eval set for *localization* | no | our deliverable B |

## C.4 How CoHiKer actually **helps** us

**Their Table 2 is a gift.** We can now write:

> *A concurrent method paper reports that ~90% of reproducible kernel-FL benchmark instances explicitly name the faulty file in the bug report — yet aggregate accuracy continues to be reported without controlling for this. We quantify the consequences.*

That's a strong motivating hook backed by someone else's data, which is far more persuasive than our own.

Also note: CoHiKer needs **reproducible bugs with runnable test cases** (they could only reproduce 88/279 and 122/684 — a ~25% reproduction rate). Our audit works on **report-only** bugs, which is the far larger population and the realistic triage setting. Different scope, not competing.

## C.5 What you must do about it

1. **Read CoHiKer properly** — you cannot be surprised by it in a review.
2. **Cite it as motivation**, not as a competitor.
3. **Stop claiming leakage/symptom-gap as discoveries.** Claim: *we measure their consequences for benchmark validity.*
4. **Recheck our own framing** in every doc for over-claiming.

## C.6 The one-liner for your professor

> *"A paper this month, CoHiKer, builds a better kernel localizer — and in passing reports that ~90% of the benchmark's bug reports literally name the faulty file. They treat that as a nuisance to work around. We treat it as the finding: if the reports name the answer, what exactly have the field's accuracy numbers been measuring? That's our paper, and it doesn't compete with theirs — it recontextualizes it."*
