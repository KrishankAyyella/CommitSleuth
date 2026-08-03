# Historical Prior — Results

Reproduce: `python3 history/mine.py` (×several) → `python3 history/prior.py` → `python3 history/fuse.py`

**Data:** 874,211 non-merge commits mined from Linux git history (2005–2021), 564,356 usable (touch a candidate file and share vocabulary with a bug report).

**Temporal safety:** commits are swept in date order and each bug is scored using **only commits strictly before its own report date**. This is essential — the commit that *fixes* each benchmark bug is in this history and its message often paraphrases the report. Without the cutoff the result would be pure leakage.

---

## 1. The prior alone is weak — stated plainly

| | R@1 | R@5 | R@10 | MRR |
|---|---|---|---|---|
| Historical prior, all bugs (n=136) | 8.8% | 21.3% | 27.9% | 0.154 |
| Clean bugs only (n=117) | 10.3% | 19.7% | 27.4% | 0.161 |

Weaker than path-lexical BM25 (13.2% R@1) and far weaker than SWE-Agent (30.9%). **As a standalone localizer it is not competitive, and we do not claim it is.**

---

## 2. But it is COMPLEMENTARY — and that is the finding

Stratified by whether the true file is lexically reachable from the report (clean bugs only):

| Band | n | lexical R@10 | **history R@10** | SWE-Agent R@10 |
|---|---|---|---|---|
| A — true file in lexical top-10 | 18 | 100.0% | 50.0% | 66.7% |
| B — lexical rank 11–1000 | 56 | **0.0%** | **32.1%** | 51.8% |
| C — lexical rank >1000 (no bridge) | 43 | **0.0%** | **11.6%** | 32.6% |

In bands B and C the lexical signal is, by construction, useless. **History recovers 32.1% and 11.6% of those bugs anyway.**

### Rescue rate — the headline

| | count | rate |
|---|---|---|
| Clean bugs where **lexical** misses top-10 | 99 | — |
| …of which history puts truth in top-10 | 23 | **23.2%** |
| Clean bugs where **SWE-Agent (GPT-4o) also** misses top-10 | 56 | — |
| …of which history puts truth in top-10 | **11** | **19.6%** |

> **Roughly one in five bugs that a GPT-4o agent completely fails to localize are recoverable by a signal that reads no source code, runs no model, and costs nothing.**

Examples rescued: `alps.c`, `inode.c`, `cpufreq.c`, `hid-input.c`, `clnt.c`, `quirks.c`.

### Signals are near-independent
Rank correlation between the lexical and historical rank of the true file: **+0.178**. They fail on different bugs — which is exactly what makes fusion worthwhile.

---

## 3. Why this matters for the paper

It closes the loop on the whole project:

1. **We measured** that agents succeed only where a report→path lexical bridge exists (42.9% → 12.5% across bands).
2. **We identified** a signal that is orthogonal to that bridge — what developers historically *said* when changing each file.
3. **The benchmark's own authors said they couldn't use it:** *"we do not leverage this historical bug fix feature of BugLocator due to the unavailability of the necessary data."*
4. **It works exactly where predicted** — nowhere near the top in aggregate, but rescuing ~20% of agent failures in the no-bridge regime.

That is a diagnosis followed by a targeted, cheap intervention — the structure of a complete paper.

---

## 4. Honest limitations

1. **Not a system yet.** This shows complementarity, not an end-to-end ranker that beats SWE-Agent. Building and evaluating the fused ranker is the next step.
2. **n=136** bugs (ground truth must exist in our kernel tree); 56 agent failures in the key cell.
3. **Early bugs have little history.** Git history starts 2005; a 2006 bug has ~1 year of prior commits. Performance by history volume: <50k commits → 8.6% R@1, 50–200k → 10.5%, >200k → 4.8% (the last is confounded with later bugs being harder).
4. **Subjects only.** We use commit subject lines, not full messages or diffs — deliberately cheap, but leaves signal on the table.
5. **Single benchmark.**

---

## 5. Next

- [ ] Build the fused ranker (lexical + history + component prior) and evaluate end-to-end vs published baselines
- [ ] Ablate: subjects vs full commit bodies; recency weighting; per-subsystem priors
- [ ] Report with bootstrap CIs
- [ ] Rerun on all 250 bugs if version-matched sources arrive
