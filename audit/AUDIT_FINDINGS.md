# Audit Phase — Findings (supersedes preflight/PHASE1_RESULTS.md)

Reproduce: `python3 audit/audit.py --systems bm25_hybrid bm25_path bm25_content`

Setup: 55,054 candidate files (full kernel tree), 136 usable bugs, paired bootstrap (5,000 resamples) for 95% CIs on ΔR@1. `*` = significant.

---

## ⚠️ CORRECTION — a claim I previously reported is retracted

**Earlier claim (WRONG): "metadata accounts for ~47% of performance."**

That came from a **tie-breaking bug**. Rank was computed as `(scores > truth_score).sum() + 1`, so when an intervention emptied the query, every file tied at score 0, nothing was *strictly* greater, and the truth was awarded **rank 1**. Degenerate conditions scored *perfectly*. `crash_only` showed a fake **67.65% R@1**.

**Fix:** pessimistic tie-breaking — every tied file counts as ranked ahead:
`rank = (s > s_truth).sum() + (s == s_truth).sum()`

**After the fix, the metadata effect is not statistically significant on any system.** The retracted claim does not survive. If you quoted the 47% number to your professor, correct it — self-correcting on the record is a credibility *gain*, not a loss.

---

## What survives (the real findings)

### 1. Lexical overlap with the answer path dominates — significant on every system

Removing only query tokens that literally appear in the ground-truth path (`mask_answer_tokens`), while preserving all other content:

| System | full R@1 | masked R@1 | Δ (95% CI) |
|---|---|---|---|
| bm25_hybrid | 12.50% | 3.68% | **−8.82** [−13.97, −3.68]* |
| bm25_path | 4.41% | 0.74% | **−3.68** [−7.35, −0.74]* |
| bm25_content | 9.56% | 5.15% | **−4.41** [−8.09, −1.47]* |

Interpretation: performance is largely driven by the report *naming* parts of the answer, not by reasoning about the fault. **Caveat:** for `bm25_path` this is close to tautological (paths are all it can match). It is genuinely informative for `bm25_content`, which retains 54% of its accuracy without the overlap, and it becomes the key control for dense retrievers and LLMs.

### 2. The crash dump alone is nearly useless — significant

`crash_only` collapses every system to **0.74–2.94% R@1** (hybrid: −9.56pp [−15.44, −4.41]*).

This is the strongest support for the project's thesis, and it converges with the pre-flight evidence (94% of crash-naming bugs are fixed in a *different* file; 67% of fixed functions never appear in the trace). **The most causally-relevant artifact in a kernel bug report carries almost no signal for current retrieval methods.**

### 3. The description helps or hurts depending on the system

- `bm25_path`: **title only** *beats* the full report, +7.35pp [+2.21, +13.24]*
- `bm25_content`: **title only** is *worse*, −6.62pp [−12.50, −1.47]*

Long crash/hardware text is lexical noise for path matching, but useful vocabulary for content matching. A single "descriptions hurt" claim would be wrong — the effect is system-dependent.

### 4. Metadata (Component) — no significant effect on query text

`no_metadata` Δ is within noise on all systems. The *structural* boost (Component→path prefix) does raise `bm25_path` 4.41%→8.09%, but that is a system-design change, not a query ablation, and is not significance-tested here.

---

## Calibration against published numbers

| | R@1 | MRR |
|---|---|---|
| Published BM25 on LinuxFLBench (full task) | 16.8% | 0.231 |
| Our best (bm25_hybrid, full) | 12.5% | 0.214 |

MRR is close; R@1 is lower. Expected, given the two known deviations below. **Do not claim a reproduction yet** — closing this gap is the Phase-1 exit gate.

## Limitations (state these before anyone else does)

1. **Version mismatch.** One v7.0-rc3 tree vs. bugs from 2003–2011 across 120 kernel versions → only **136/250** bugs usable. Survivorship bias: files that still exist favour long-lived subsystems. *Fix: the benchmark's per-version sources.*
2. **n = 136** → 1 bug = 0.74pp. Only large effects are detectable; treat sub-2pp deltas as noise.
3. **Retrieval systems only.** No dense retriever or LLM yet, so nothing here generalises to agents.
4. **Single tie-breaking convention.** Pessimistic; optimistic ties would raise all numbers.

## Next experiments

- [ ] Dense retriever (open code-embedding model) — makes `mask_answer_tokens` non-tautological
- [ ] Gemini as an LLM system — paraphrase + identifier-mutation interventions become meaningful
- [ ] Temporal split (pre/post model cutoff) as a contamination probe
- [ ] Per-bug-class stratification once the 30-bug labels land
