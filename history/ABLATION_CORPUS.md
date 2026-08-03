# Ablation: Commit Subjects vs Full Commit Messages

**Hypothesis (rejected):** commit bodies contain 5.4× more text per commit than subjects, describing the *symptom* and *mechanism* — the vocabulary a user bug report uses. More of that text should improve the historical prior.

**Result: it does not. More body text is monotonically worse.**

Reproduce: `python3 history/compare_corpus.py subj` / `... full`

---

## The measurement

Identical pipeline throughout — same temporal cutoff, same scoring, same bugs, same 55,054-file candidate set. Only the text used to build each file's history profile changes.

| Corpus | terms/commit admitted | R@1 | R@5 | R@10 | MRR |
|---|---|---|---|---|---|
| **Subjects only** | ~5 | **10.3%** | **18.8%** | **28.2%** | **0.162** |
| Full messages | ≤8 | 3.4% | 12.8% | 21.4% | 0.095 |
| Full messages | ≤30 | 2.6% | 6.0% | 17.1% | 0.059 |

Corpus sizes are comparable (564k vs 575k usable commits), so this is not a coverage effect. Boilerplate (`Signed-off-by`, `Cc:`, `Reviewed-by`, `Fixes:`, quoted diffs) was already stripped before tokenization, so it is not a boilerplate effect either.

---

## Why (the explanation that makes this worth reporting)

**A commit subject is a curated, human-written one-line summary.** Kernel maintainers enforce this convention rigorously: `subsystem: what changed`. It is dense, deliberate, and almost pure signal.

**Commit bodies are explanatory prose.** They contain design rationale, review discussion, reproduction steps, and hedging language. Admitting them:

1. **Inflates document frequency**, collapsing IDF — terms that were discriminative across ~5-term subjects become common across ~30-term bodies, so the weighting that carries the method (removing IDF costs 6.9pp) is undermined.
2. **Creates spurious term–file associations** — a body mentioning `dma` in passing links that file to `dma` as strongly as a commit actually about DMA.

The monotone trend (28.2% → 21.4% → 17.1% as more body text is admitted) is exactly what dilution predicts.

---

## Why this belongs in the paper

1. **It justifies a design choice with evidence rather than assumption.** Reviewers will ask "why only subjects?" — now there is a measured answer.
2. **It is counterintuitive.** "More data is better" is the default expectation; here it is wrong, and the mechanism is explainable.
3. **It generalizes as a caution** for anyone mining commit history as a retrieval signal: *curation beats volume*. That is a transferable lesson, not a kernel quirk.
4. **It pairs with the IDF ablation** — both show the method depends on term discriminativeness, not corpus size.

---

## Honest scope

- We tested a **first-N-unique-terms** admission rule. A smarter rule — e.g. admitting only *rare* body terms, or weighting subject terms above body terms — might recover some benefit. We did not test that, and say so.
- This is one project. Projects with terse subjects and informative bodies could behave differently. The claim is about the Linux kernel's commit culture, where subject discipline is unusually strong.

---

## Status of improvement #1

**Tested and rejected.** Cost: ~1 hour, including the full re-mine of 874,528 commits with bodies. The corpus is retained (`history/data_full/`) and released, since a smarter admission rule is an obvious follow-up.

**The paper keeps subjects, now with evidence.**
