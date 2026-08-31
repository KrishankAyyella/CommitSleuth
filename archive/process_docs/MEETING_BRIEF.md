# CrashLocator — Full Brief for Advisor Meeting
*Everything done, the workflow, and Q&A prep. One document.*

---

## 1. The project in five sentences

The Linux kernel is 28M lines across ~69,000 files. When a bug is reported, someone must find *which file* is at fault — that task is **fault localization**, and there is a research race to automate it with LLMs, scored on a benchmark called **LinuxFLBench** (250 real kernel bugs, Fudan University, 2025).

We audited that benchmark and found evidence the scores reward **shortcuts** rather than fault understanding. So the project is now: **(A)** rigorously measure how much of reported accuracy is shortcut, and **(B)** build a corrected evaluation. We are not replacing LinuxFLBench — we are measuring what it actually rewards.

---

## 2. How the project changed (be honest about this — it's the strongest part of the story)

| | Original | Now |
|---|---|---|
| Goal | Build a better ranker; beat the baseline | Audit what the benchmark rewards; build a valid measurement |
| Contribution | Feature engineering (+7pp) | Measurement validity + corrected evaluation |
| Ceiling | Incremental, scoopable | Recontextualizes others' results |

**Why we pivoted:** the original evaluation ranked each bug against only ~205 files — *and every one of those files was the correct answer to some bug.* Not a haystack; a pile of needles. Every original number was invalid. Fixing that honestly forced the deeper question: **is the whole field measuring the right thing?**

---

## 3. Work completed

### 3.1 Fixed the evaluation
- Candidate set: **205 → 55,054** files (every `.c`/`.h` in the kernel tree). The real task.
- Built a fast BM25 (inverted index, numpy) + a content index (**648k terms, 7.4M postings**), cached and reproducible.
- **Found and fixed a bug in our own evaluation** (see §5).

### 3.2 Pre-flight audit — is the thesis even true? (**GO**)

| Measurement | Result | What it undermines |
|---|---|---|
| Crash text names a file, but fix is elsewhere | **94%** (17/18) | "The crash points to the fault" |
| Fixed function absent from crash trace | **67%** (32/48) | Crash frames mislead |
| Ground-truth fixes that are single-file | **100%** (250/250) | Multi-site bugs can't be represented |
| Fix path contains the Component tag verbatim | **48%** (121/250) | Answer partly leaked in metadata |
| Bug report dates | mostly **2003–2011** | Likely memorized by LLMs |

### 3.3 The differential audit (5 systems × 8 interventions, 95% CIs, paired bootstrap)

**Findings that survive statistical testing** (`*` = significant, n=136, 1 bug = 0.74pp):

1. **Lexical overlap with the answer path dominates.** Masking only query tokens that literally appear in the ground-truth path: hybrid **−8.82pp** [−13.97, −3.68]*, content **−4.41*, path **−3.68*.
2. **The crash dump alone is nearly useless.** `crash_only` collapses every system to **0.74–2.94% R@1** (hybrid −9.56pp*). Converges with the 94%/67% pre-flight numbers.
3. **The description helps or hurts depending on the system.** Title-only *beats* the full report for path-BM25 (**+7.35pp***) but *loses* for content-BM25 (**−6.62pp***). A blanket claim would have been wrong.
4. **Metadata in query text: not significant** on any system.

### 3.4 Calibration

| | R@1 | MRR |
|---|---|---|
| Published BM25 (full task) | 16.8% | 0.231 |
| **Ours (best: hybrid)** | 12.5% | **0.214** |
| SWE-Agent (GPT-4o) | 41.6% | 0.476 |
| SWE-Agent + LinuxFL+ | 52.4% | — |

MRR is close; R@1 lower. **We are not claiming reproduction yet** — that's the exit gate for the current phase.

---

## 4. The workflow

```
BUG REPORT ──► [SYSTEM] ──► ranked files ──► scored vs ground truth
                  ▲
                  │  we remove ONE information source at a time
                  │
   INTERVENTIONS: full · no_metadata · no_crash · crash_only
                  title_only · desc_only · mask_answer_tokens
```

**Systems audited:** bm25_path · bm25_content · bm25_hybrid · +component-boost variants. *(Next: dense code retriever, then an LLM.)*

**Pipeline:** index kernel → apply intervention to the report → rank 55,054 files → compute R@1/5/10, MRR → paired bootstrap CI on the *drop* vs. baseline.

---

## 5. The self-correction (lead with this — it demonstrates rigor)

We reported "metadata = 47% of performance." **It was wrong, and we retracted it.**

Rank was computed as `(scores > truth).sum() + 1`. When an intervention emptied the query, every file tied at score 0 — nothing was *strictly* greater — so the truth was awarded **rank 1**. Degenerate conditions scored *perfectly*; `crash_only` showed a fake **67.65%**.

Fix: `rank = (s > s_truth).sum() + (s == s_truth).sum()` (ties count as ahead). After the fix, **the metadata claim did not survive**. Found by asking "this number is implausible — why?"

---

## 6. Q&A prep

**Q: If you're questioning the benchmark, how do you know you're right?** *(her question)*
The audit is **differential** — we never assert which file is truly buggy. Same system, same bugs, same scoring; we remove one crutch and measure the **drop**. The drop is valid regardless of whether the ground truth is the right target. Analogy: to detect a student who memorized the answer key, you don't need the answers — you reword the questions and see if the score collapses. For the *new* benchmark, ground truth comes from mechanical evidence (`git bisect`, KASAN sanitizer reports), not opinion, plus two-labeler agreement (Cohen's κ).

**Q: Aren't you just criticizing others' work?**
No — critique **plus** a fix. And the framing is "measures something narrower than it appears," never "wrong." Their benchmark created the task; our work depends on it existing.

**Q: Has this been done?**
The method exists for code-*generation* benchmarks and general fault localization (ICST 2026 showed LLMs fail on 78% of faults under semantic-preserving mutations). **Nobody has applied it to the kernel**, where all three assumptions break hardest. That's our slice — a real but *incremental* novelty, not a paradigm shift.

**Q: What if the effects vanish with more data?**
A null result is still publishable ("we stress-tested it; it holds"). And the corrected evaluation stands regardless.

**Q: Why is your R@1 below published BM25?**
Two known deviations: single kernel version (v7.0-rc3 vs. 120 versions → only 136/250 bugs usable) and path/content BM25 only. Closing that gap is the current exit gate.

**Q: Isn't n=136 too small?**
Yes for small effects — 1 bug = 0.74pp, so we treat anything under ~2pp as noise and report bootstrap CIs. Only large effects are claimed. Version-matched sources restore all 250.

**Q: Is any of this used in the real world?**
Yes. Google's OSS-Fuzz runs an agentic LLM for vulnerability patching — plausible patches for 61–72% of historical vulnerabilities, ~15% resolved end-to-end, patches merged into production open source. If our measurement of "does it understand bugs" is inflated, we deploy mis-measured security tooling.

---

## 7. Known limitations (state these before anyone else does)

1. **Version mismatch** → 136/250 bugs; survivorship bias toward long-lived subsystems.
2. **n = 136** → only large effects detectable.
3. **Retrieval systems only so far** — no dense retriever or LLM yet, so nothing generalizes to agents.
4. **`mask_answer_tokens` is near-tautological for path-BM25** (paths are all it can match); it is informative for content-BM25 and will be the key control for dense/LLM systems.

---

## 8. Next steps

| Who | Task |
|---|---|
| **Krishank** | Label 30 bugs (root cause vs. fix file); download per-version kernel sources; verify citations |
| **Assistant** | Add dense code retriever, then an LLM system; temporal contamination split; bug-class stratification |
| **Advisor** | Sign off on the causal-labeling protocol; review intervention fairness |

**Target:** arXiv preprint + reproducible GitHub + workshop submission (LLM4Code / DL4C / APR) by late November.

---

## 9. The ask

Supervision at four checkpoints (labeling protocol → intervention design → validity of the new eval set → paper draft), biweekly updates from me, co-authorship, and a recommendation letter for Fall-2027 MS applications (due December 2026).
