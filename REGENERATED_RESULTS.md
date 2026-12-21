# Regenerated Results — on the pinned 55,054-file candidate set

**Date:** 2026-12-21 · **Status:** regenerated, not yet adopted into the paper

`RESULTS.md` is **left untouched**. Its numbers rest on a ~2026 kernel tree of ~63,815
files (see `REPRODUCTION_DELTA.md`), which contradicts the paper's own "roughly 55,000
files". The table below is what the pipeline produces on the tree the paper actually
claims. Deciding which goes in the paper is an editorial call, not mine.

## Provenance

| Input | Pin | Verified |
|---|---|---|
| Candidate set | `79b7e67bb9747e621ff1b646a125fbea26e08d56` | 55,054 `.c`/`.h`, HEAD asserted |
| History corpus | `11028ab62899e4191e074ee364c712b77823a9c4` | HEAD asserted, 874,491 commits |
| Benchmark | `FudanSELab/LinuxFLBench` @ `de65c395` | 250 bugs |
| Labels | `labels/labels_verified.csv` | 38 rows, 34 Y |
| df cap | 0.002 (tuned, temporal split) | `prior.py:129` |

**Population: 159 evaluable, 136 clean, 23 leaked.** Every figure below is on the 136
clean bugs.

## 1. Historical prior alone

| Population | n | R@1 | R@5 | R@10 | MRR |
|---|---|---|---|---|---|
| all evaluable | 159 | 18.9% | 34.6% | 40.3% | 0.264 |
| **clean** | **136** | **14.7%** | **30.9%** | **36.8%** | **0.226** |
| leaked | 23 | 43.5% | 56.5% | 60.9% | 0.485 |

## 2. Cascade fusion (agent ranking preserved, history appended)

| System | R@1 | R@10 | → R@1 | → R@10 | ΔR@10 [95% CI] |
|---|---|---|---|---|---|
| SWE-Agent | 25.7% | 46.3% | 29.4% | **56.6%** | **+10.3** [+5.1, +15.4] ✓ |
| Agentless | 25.0% | 40.4% | 25.0% | **52.2%** | **+11.8** [+6.6, +17.6] ✓ |
| AutoCodeRover | 27.2% | 36.8% | 28.7% | **50.7%** | **+14.0** [+8.1, +19.9] ✓ |
| SWE-Agent + LinuxFL+ | 39.7% | 71.3% | 39.7% | **73.5%** | **+2.2** [+0.0, +5.1] borderline |

R@1 cannot fall by construction. Every gain is pure recall. The strongest system's
interval touches zero and is **not** claimed as significant — unchanged from the paper.

## 3. Weighted RRF (leave-one-out CV weights)

| System | base R@1 | wRRF R@1 | ΔR@1 [95% CI] |
|---|---|---|---|
| SWE-Agent | 25.7% | 29.4% | +3.7 [−2.2, +9.6] |
| Agentless | 25.0% | 25.0% | +0.0 |
| AutoCodeRover | 27.2% | 30.1% | +2.9 [−1.5, +7.4] |
| SWE-Agent + LinuxFL+ | 39.7% | 39.7% | +0.0 |

RRF buys no significant R@1 anywhere, which is why the cascade is the deployed design.

## 4. Standalone retriever (no agent, no LLM, no API cost)

| Configuration | R@1 | R@5 | R@10 |
|---|---|---|---|
| lexical only | 4.4% | 10.3% | 15.4% |
| history only | 14.7% | 30.9% | 36.8% |
| lex + cont | 12.5% | 19.1% | 22.8% |
| **lex + cont + hist** | **17.6%** | **33.8%** | **41.9%** |

## 5. Leave-one-region-out — THIS CHANGES A CONCESSION

| System | (none), n=136 | drivers held out, n=42 |
|---|---|---|
| SWE-Agent | +10.3 [+5.9, +15.4] ✓ | **+9.5** [+2.4, +19.0] ✓ |
| Agentless | +11.8 [+6.6, +17.6] ✓ | **+11.9** [+2.4, +21.4] ✓ |
| AutoCodeRover | +14.0 [+8.8, +19.9] ✓ | **+9.5** [+2.4, +19.0] ✓ |
| SWE-Agent + LinuxFL+ | +2.2 [+0.0, +5.1] | +2.4 [+0.0, +7.1] |

**The paper's non-driver concession is now too conservative.** `RESULTS.md` and the
abstract state that on the 31 non-driver bugs "no system's gain is significant, and
LinuxFL+'s is exactly zero." On the pinned 55,054 tree there are **42** non-driver bugs
and **all three agent systems retain significant gains** (+9.5, +11.9, +9.5, every
interval excluding zero). LinuxFL+ is +2.4, borderline, not zero.

This is the one place where correcting the tree makes the paper's claim *stronger*. It
should not be adopted silently either: it changes a stated limitation in the abstract,
and the abstract's "31 non-driver bugs" becomes 42.

## What is unchanged

- Part I, the diagnosis, is untouched by any of this — it never reads the kernel tree.
- Three systems significant, strongest borderline: **holds**.
- R@1 never falls: **holds**.
- Gain concentrates in `drivers/` (74% of clean bugs): **holds**, but no longer
  exclusively — it now survives their removal with significance.
