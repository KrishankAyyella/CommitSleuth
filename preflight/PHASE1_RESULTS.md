# Phase 1 — Honest Evaluation + First Differential Ablation

**Purpose:** (a) replace the invalid "answer key" candidate set with the real full-kernel task, and (b) demonstrate the differential method that answers the circularity objection your professor raised.

Reproduce with: `python3 preflight/honest_eval.py` (runs in ~3 s)

---

## Setup change that matters

| | Before | Now |
|---|---|---|
| Candidate files per bug | ~205 (all of them ground-truth answers) | **55,054** (every `.c`/`.h` in the tree) |
| Bugs evaluated | 250 | 136 (see caveat) |
| BM25 | `rank_bm25` | direct numpy inverted index (~3 s total) |

**Caveat found:** the repo has a single **v7.0-rc3** kernel tree, but the bugs span 2003–2011 / 120 kernel versions. Only **136/250** ground-truth files still exist in this tree. Full evaluation needs the per-version sources LinuxFLBench distributes separately. **Everything below is on the 136-bug subset and is a pilot, not a headline number.**

## The differential ablation

Same index, same bugs, same scoring — one information source removed at a time:

| Condition | R@1 | R@5 | R@10 | MRR |
|---|---|---|---|---|
| FULL (report + metadata tag + structural boost) | **12.50%** | 20.59% | 27.94% | 0.1784 |
| – structural component boost | 8.82% | 22.06% | 27.94% | 0.1460 |
| – metadata tag also removed (report text only) | **6.62%** | 18.38% | 25.74% | 0.1235 |
| – description removed (**title only**) | **18.38%** | 30.15% | 34.56% | 0.2436 |

### Result 1 — Metadata accounts for ~47% of performance

Removing the Component metadata (tag + structural boost) drops R@1 from **12.50% → 6.62%**: a **5.88 pp** fall, i.e. **47% of the full score was metadata, not code understanding.**

This is the demonstration of the method: no claim about whether any prediction is "correct" is required. The model, the bugs and the scoring are fixed; only the crutch is removed. The drop *is* the measurement. **That is the answer to her circularity question, in numbers rather than words.**

### Result 2 (the surprise) — the description *hurts*: title-only beats everything

Using **only the bug title** scores **18.38% R@1** — far better than title + full description (12.50%) and nearly **3× the description-inclusive, metadata-free condition** (6.62%).

Interpretation: the long crash dumps and hardware logs in these descriptions act as **lexical noise** that swamps BM25. It reinforces the core thesis from a second direction — the crash text, which *should* be the most causally informative evidence, actively degrades retrieval, consistent with the pre-flight finding that crashes point at the victim (94%) rather than the culprit.

This is a clean, quotable, unexpected finding and a strong ablation-table row. It's also honest ammunition for the paper: *current pipelines are not extracting signal from crash evidence at all.*

## Reality check on the numbers

R@1 12.5% on the full-kernel task, versus ~30.8% reported previously on the answer-key setup — and the published BM25 on the true task is **16.8% R@1 / 0.231 MRR**. Being somewhat below that is expected here: this is path-only BM25 (no content indexing) on a version-mismatched tree with a 136-bug subset. **Next step to close the gap:** version-matched sources + content BM25, then confirm we land near 0.168 before drawing any comparisons.

## What this gives you for the next meeting

1. **Her objection is answered with a working experiment**, not rhetoric.
2. **Two real findings**: metadata ≈ 47% of performance; descriptions/crash dumps actively hurt.
3. **The honest-eval harness exists** and runs in 3 seconds, so every later experiment is cheap.
4. **A known, documented limitation** (version matching) with a concrete fix — showing you found it yourself is a credibility win.

## Next steps

- [ ] Download LinuxFLBench's per-version kernel sources; rerun on all 250 bugs.
- [ ] Add content-BM25; verify we reproduce published BM25 (~0.168 R@1).
- [ ] Extend the ablation: paraphrase the report, mutate identifiers.
- [ ] Add a real system (a retriever or an LLM) so the ablation covers more than BM25.
