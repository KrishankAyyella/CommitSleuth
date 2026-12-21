# CrashLocator — Diagnosing and Assisting LLM Fault Localization in the Linux Kernel

> **What do LLM agents actually localize in the Linux kernel — and can a cheap historical signal help where they fail?**

Reproduce everything: `./REPRODUCE.sh` — ~10 minutes, **no GPU, no API keys, no kernel builds, no reproducers.**

---

## Headline

**Diagnosis.** Re-analysing the released per-bug predictions of 16 published system configurations on [LinuxFLBench](https://arxiv.org/abs/2505.19489):

| | R@1 |
|---|---|
| Bugs whose report names the faulty file (n=34) | **89.0%** |
| Bugs whose report does not (n=216) | **35.1%** |

Success tracks whether the answer is **lexically reachable** from the report (42.9% → 21.4% → 12.5% across bands). **34% of bugs have no lexical bridge at all.** Yet agents are *not* lexical retrievers — their picks sit at median rank 46 in a lexical ranking. Reachability is a *precondition*, not the mechanism.

**Assistance.** A historical prior mined from **874,211** Linux commits — what developers *said* when they changed each file — is orthogonal to that bridge (rank correlation +0.178) and improves top-10 recall on every system tested:

| System | R@10 | → R@10 | Δ [95% CI] |
|---|---|---|---|
| SWE-Agent | 47.0% | **58.1%** | +11.1 [+6.0,+17.1] ✓ |
| Agentless | 39.3% | **49.6%** | +10.3 [+5.1,+16.2] ✓ |
| AutoCodeRover | 35.9% | **51.3%** | +15.4 [+9.4,+22.2] ✓ |
| SWE-Agent + LinuxFL+ (SOTA) | 70.9% | **73.5%** | +2.6 [+0.0,+6.0] **borderline** |

✓ = 95% paired bootstrap interval excludes zero. **The gain on the strongest system is
borderline — its interval touches zero, and we do not describe it as significant.**
R@1 cannot fall by construction, so every gain above is pure recall.

Full numbers: [`RESULTS.md`](RESULTS.md). Reproduction caveats, including a candidate-set
discrepancy affecting the population these fusion numbers are computed on:
[`REPRODUCTION_DELTA.md`](REPRODUCTION_DELTA.md).

---

## What this is not

- **Not a novel technique.** History-based bug localization dates to Sisman & Kak (2012), BugLocator (2012), and AmaLgam (2014). Our contribution is its **first application to kernel FL** — a signal the benchmark's own authors state they could not obtain — motivated by a measured failure mode and evaluated under a temporal-safety protocol.
- **Not "beating SOTA".** The gain is **recall**, because the prior is coarse by construction (67.5% subsystem-level vs 27.4% file-level).
- **Not our benchmark.** LinuxFLBench is by Zhou et al. (ACL 2026).

---

## Why the results are trustworthy

- **Reproduces four published numbers exactly** (41.6 / 36.8 / 38.8 / 52.4)
- **`VERIFY.py`** — independent re-implementation importing none of the analysis code; 24 assertions, 0 failures
- **Temporal safety** — each bug scored using only commits strictly *before* its report date; removing the cutoff makes results *worse*, proving gains aren't leakage
- **Statistics** — paired bootstrap CIs, Holm-Bonferroni, permutation tests, 200 negative-control random splits
- **Honest tuning** — the df cap is selected on a *temporal split* (earlier 60% tune, later 40% held out)
- **Negative results reported** — crash-site heuristic (failed), full commit bodies (failed), equal-weight RRF (hurt SOTA)

---

## Repository layout

```
audit/          diagnosis: leakage, reachability, mechanism, code-blind baseline
  VERIFY.py       independent verification suite (run this first)
history/        the method: mining, prior, fusion, ablations
  mine.py         mine commit subjects  -> history/data/
  prior.py        temporally-safe historical prior
  fusion_v2.py    cascade + weighted fusion vs 4 published systems
  dfcap_tuned.py  honest (temporal-split) selection of the df cap
RESULTS.md      canonical results
PAPER.md        paper draft
REPRODUCE.sh    end-to-end
```

## Released artifacts

- 874k-commit history corpus builder (pinned SHA `11028ab6`)
- Leakage detector + **38 human-verified labels**
- Code-blind baseline
- Independent verification suite

## Data required

```bash
git clone --filter=blob:none --no-checkout https://github.com/torvalds/linux linux-history
git clone https://github.com/FudanSELab/LinuxFLBench data/LinuxFLBench
```

## Citation of the benchmark

Zhou et al., *Taming System Complexity: Demystifying Software Engineering Agents in Diagnosing Linux Kernel Faults*, ACL 2026. arXiv:2505.19489
