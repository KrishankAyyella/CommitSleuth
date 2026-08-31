# How To Make This Meaningfully Better — Ranked, With Honest Effort/Risk

*Direct answer on API keys first, then the ranked plan.*

---

# THE API KEY QUESTION

**Short answer: yes, provide one — but it is NOT the bottleneck, and it is not the top priority.**

There is exactly **one** place where an LLM would materially strengthen the paper:

### The one high-value API use: convert recall into precision

Our stated weakness is that gains are **recall-only** — top-1 on SOTA is unchanged (39.3% → 39.3%). The cascade puts more correct files into the top-10 but can't reorder them.

**An LLM reranker over the fused top-30 candidates could turn that recall into precision.** The candidates are already there; the LLM only has to pick among 30, which is a far easier task than searching 55,054 files. If it works, the headline changes from *"improves recall"* to *"improves both recall and top-1 accuracy"* — a materially stronger paper.

- **Cost:** ~117 bugs × 1 call ≈ **$2–15** with a cheap model. Trivial.
- **Risk:** moderate — LLM reranking failed in our very first experiments months ago, though on a much worse candidate set.
- **Priority:** #5 on the list below. Do the free things first.

**Where API keys do NOT help:** cross-project generalization, richer history, semantic matching, learned fusion. All the biggest wins are free.

---

# THE RANKED PLAN

## 🥇 #1 — Full commit bodies instead of subject lines *(no API)*

**Measured:** commit bodies contain **18.5× more text** than subjects (1.71M vs 92.7K chars per 1,500 commits). We are currently using **~5%** of the available signal.

Subjects say *"iwlwifi: fix queue handling"*. Bodies say *why* — the symptom, the trigger, the mechanism. That's exactly the vocabulary a **user bug report** uses, which is precisely the matching problem we're solving.

- **Expected gain:** the largest single improvement available. Plausibly several points of R@10, possibly R@1.
- **Effort:** re-mine (~15 min), rerun pipeline. Straightforward.
- **Risk:** low. Bodies also contain boilerplate (`Signed-off-by`, `Cc:`, `Reviewed-by`) that must be stripped or it becomes noise.
- **Do this first.**

## 🥈 #2 — Cross-project generalization *(no API)*

The paper's **#1 stated limitation** is single-benchmark. The same trick that made this project cheap works elsewhere: **public benchmarks publish per-bug predictions, and repo git history is public.**

Apply the identical pipeline to a non-kernel benchmark (SWE-bench-lite: 300 bugs, 11 Python repos, public leaderboard predictions). If the historical prior helps there too, the claim upgrades from *"works on Linux"* to *"works on software generally"*.

- **Expected gain:** doesn't improve numbers — **removes the biggest reviewer objection**. Strategically the highest-value item.
- **Effort:** moderate — clone ~11 repos (small), adapt the miner.
- **Risk:** it might not generalize. **That is still publishable** ("kernel-specific because kernel history is unusually descriptive") and is an honest finding either way.

## 🥉 #3 — Semantic history matching *(no API, local model)*

Today we match report terms to commit terms **lexically**. But the entire diagnosis says lexical matching is what fails. Embedding both sides with a local code/text model would let *"system freezes on resume"* match a commit saying *"fix suspend path deadlock"* — no shared words.

- **Expected gain:** potentially large, since it attacks the exact failure mode we identified.
- **Effort:** moderate — embed ~874k commit messages once (local sentence-transformers, no API).
- **Risk:** medium. Our earlier finding was that general embeddings underperform on kernel text; a code-specific model may do better.

## #4 — Learned fusion instead of cascade *(no API)*

The cascade is deliberately conservative (R@1 can't fall, but also can't rise). A small learning-to-rank model over features (lexical rank, history rank, agent rank, subsystem prior) with cross-validation could improve **R@1 too**.

- **Expected gain:** modest R@1 improvement; makes it a fuller method contribution.
- **Effort:** low — features already exist.
- **Risk:** low, but must use proper CV or reviewers will cry overfitting. Report cascade as the safe variant alongside.

## #5 — LLM reranking *(needs API — see top)*

## #6 — Method-level localization *(no API)*

LinuxFLBench has a `methods` field. Extending to function-level would add a whole results dimension — and CoHiKer reports method-level, so it enables direct comparison.

- **Effort:** high — requires mining commit **diffs** (not just file lists) to attribute changes to functions.
- **Risk:** high effort, uncertain payoff. **Defer.**

---

# WHAT I'D ACTUALLY DO, IN ORDER

| Order | Item | API? | Why |
|---|---|---|---|
| 1 | Full commit bodies | ❌ | 18.5× more signal, cheap, likely biggest numeric gain |
| 2 | Learned fusion | ❌ | Cheap; may finally move R@1 |
| 3 | Cross-project (SWE-bench) | ❌ | Removes the biggest reviewer objection |
| 4 | Semantic matching | ❌ | Attacks the identified failure mode directly |
| 5 | LLM reranking | ✅ | Converts recall→precision; do once the candidate set is best |
| 6 | Method-level | ❌ | Defer — high effort |

**Note the ordering logic:** LLM reranking is *last among the active items* on purpose. Reranking a better candidate list gives a better result, so it should come after #1–#4 have improved what it reranks.

---

# SHOULD YOU CHANGE DIRECTION TO MAKE IT BETTER?

**No.** The direction is now sound and verified. Everything above is *deepening* the same contribution, not pivoting. You have pivoted enough — further pivots cost more than they gain, and your December deadline is real.

**What would actually change the paper's tier:** #1 + #2 together. Richer history plausibly lifts the numbers; cross-project removes the objection that most limits the claim. Those two turn a solid workshop paper into a credible conference-short submission.

---

# WHAT TO SEND ME

1. **A rotated Gemini key in `.env`** (gitignored) — for item #5 later. Not urgent.
2. **Nothing else.** Items #1–#4 need nothing from you.

I'll start on #1 (full commit bodies) next — it's the highest expected gain and costs nothing.
