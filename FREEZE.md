# Science Freeze — Pre-Publication Integrity Report

**Date:** 2026-08-05 · **Status:** experiments frozen; ready to begin paper writing
**Verified by:** full pipeline re-execution from the repository, not from prior notes.

---

## 1. Reproducibility: verified, after fixing one blocking defect

I re-ran the pipeline end to end in a clean Linux container. Everything reproduces — **but only
after fixing a defect that would have made the artifact unreproducible for any reviewer.**

### The defect (now fixed)

**18 scripts — including `audit/VERIFY.py`, the verification suite itself — read the 38
human-verified leakage labels from `/tmp/labels_clean.csv`, a path outside the repository.**

`/tmp` does not survive a reboot and does not exist in a fresh clone. Any reviewer downloading
the artifact would have hit `FileNotFoundError` on the first analysis step. The labels are the
provenance of the headline leakage result, so nothing downstream could be checked.

**Fix applied:** labels are now committed at `labels/labels_verified.csv`, and `REPRODUCE.sh`
stages them to the expected path before any analysis runs. The 18 scripts were left untouched
deliberately — editing verified analysis code to fix a packaging problem would have invalidated
the verification. The staging step is the lower-risk fix.

### What reproduced, exactly

| Check | Result |
|---|---|
| Candidate set | **55,054** `.c`/`.h` files — matches the published evaluation exactly |
| Evaluable bugs | **136** with ground truth present and dated; **117** clean — matches |
| Labels | **38** hand-verified, **34** leaked — matches |
| `VERIFY.py` | **0 failures, 1 known warning** (the documented era/drivers confound) |
| Historical prior | ran clean; 874,211 mined → 564,356 usable commits |
| Cascade fusion | **58.1 / 49.6 / 51.3 / 73.5** with CIs identical to `RESULTS.md` to the decimal |
| Ablation sweep | reproduced 10.3 / 27.4 baseline, −6.9pp without IDF |

**`RESULTS.md` is confirmed canonical.** It is the only document whose numbers survived
independent regeneration.

### Two further reproducibility hardenings applied to `REPRODUCE.sh`

- **Candidate-set assertion.** The script now counts `.c`/`.h` files in `data/linux` and **aborts**
  unless it sees exactly 55,054. The kernel checkout was never pinned anywhere — if it drifts,
  every number shifts silently with no error. That hole is now closed in the script itself, not
  merely documented.
- **Mining loop.** `for i in 1..10; do mine.py; done` guessed an iteration count and used
  `|| true` on the cache builders, swallowing failures. It now loops until the miner reports
  completion and fails loudly otherwise.

> **Correction, 2026-12-21.** The hardening above was right, but the SHA it was later paired
> with was wrong. `REPRODUCE.sh` went on to instruct cloning *both* `data/linux` and
> `linux-history` at `11028ab6`, calling them "the SAME pinned commit". `11028ab6`
> (2026-07-29) contains **63,815** `.c`/`.h` files, so those instructions tripped the
> script's own 55,054 assertion — the script contradicted itself and could not have run for
> anyone following it. The candidate tree is actually **`79b7e67bb974`** (2022-08-05), the
> unique commit carrying exactly 55,054; no release tag matches (v5.19 = 54,499,
> v6.0 = 55,191). The two pins are now separate and individually asserted. Verified by
> `git ls-tree` on a fresh clone, not from these notes.
>
> The "Candidate set 55,054 — matches" row above therefore describes the tree that was on
> disk in August, which was correct; it does **not** certify the SHA that was later written
> into the script.

---

## 2. Number consistency: one contradiction found and resolved

The repository contained **two mutually exclusive sets of fusion results.** Both were presented
as "the" cascade numbers.

| System | Stale (in PAPER/FOR_PROFESSOR/FUSION_RESULTS) | Canonical (verified) |
|---|---|---|
| SWE-Agent R@10 | 56.4% | **58.1%** |
| Agentless | 47.9% | **49.6%** |
| AutoCodeRover | 47.0% | **51.3%** |
| SOTA | 74.4% — *claimed significant* | **73.5% — borderline, CI touches zero** |

**Root cause — two distinct errors compounding:**

1. `history/prior.py` was updated to the tuned df cap (0.002) but the dependent documents were
   never regenerated, so they described the pre-tuning run.
2. `history/fusion_results.json` was written by `rank_fusion.py` — the **v1 equal-weight RRF**
   experiment, a *different experiment entirely* — and its numbers were repeatedly mistaken for
   cascade results. It has been moved to `archive/superseded_results/` with an explanatory README,
   because leaving a plausible-looking JSON of wrong numbers in the working tree is how this
   error happened twice.

The last row mattered most: the paper claimed a **significant** SOTA gain where the verified
result is **borderline**. That has been corrected in every document.

### A subtler inconsistency, also fixed

`RESULTS.md` Part III presented one ablation table with a baseline of 28.2% R@10 alongside
comparison rows drawn from a script whose baseline is 27.4%. Two different harnesses
(`ablate2.py` and `compare_corpus.py`, the latter applying a per-commit term cap) were merged
into a single table as though from one experiment. They are now separated, each against its own
baseline, with the discrepancy explained.

**Also flagged in both `RESULTS.md` and `PAPER.md`:** the entire ablation sweep runs at the
*original* 25% df cap, not the tuned cap the shipped method uses. The ablations are valid
relative comparisons, but their absolute numbers are not comparable to the method section. A
reviewer would otherwise notice that the "default" prior in §5.5 (27.4% R@10) does not match the
prior in §5.4 (40.4% R@10). This is now stated explicitly rather than left to be discovered.

---

## 3. Archive

Created `archive/` with four categorised subfolders and a README explaining each:

- `archive/process_docs/` — 24 planning/pivot documents from the exploration phase. Several
  contain **retracted numbers** (88.8/36.7 leakage, the pre-correction figures) that would
  contradict the paper if quoted.
- `archive/deprecated_drafts/` — the original `paper_draft.md`, which contains a fabricated
  benchmark-ownership claim, fabricated citations, and an invalid evaluation. Do not cite.
- `archive/superseded_results/` — the v1 RRF JSON described above.
- `archive/cancelled_worksheets/` — `CHECK_THIS_ROUND2.csv` (never filled in) and
  `TAXONOMY_SHEET.csv` (cancelled labeling effort).

**One correction to earlier advice:** `CHECK_THIS.csv` was previously slated for deletion as a
"cancelled worksheet." It is not — it holds the 38 filled-in labels that the entire leakage
result depends on. Deleting it would have destroyed the provenance of the headline finding. It is
preserved both as `labels/labels_verified.csv` (live) and in the archive under its original name.

---

## 4. Claim ↔ experiment ↔ figure coverage

Full matrix in **`TRACEABILITY.md`**. Summary:

- **Claims with no supporting experiment: none.** Every assertion in `PAPER.md` traces to a script.
- **Experiments with no paper section: one, now fixed.** The df-cap temporal-split experiment
  (`dfcap_tuned.py`) existed only in `RESULTS.md`. It is the project's cleanest methodological
  result and is now written up as **§5.2.1**, including an explicit disclosure that an earlier
  version of the experiment tuned on the test set and was rebuilt.
- **Figures missing: five**, all presentation gaps rather than scientific ones. Recommended to
  build three: the df-cap temporal split, the temporal-cutoff ablation (the strongest rebuttal to
  "your gains are just leakage"), and the negative-control distribution. The other two are
  defensible as tables.

---

## 5. Literature: no change to the novelty claim — freeze approved

Searched for work post-dating CoHiKer that could affect our position. Findings:

| Paper | Threat | Verdict |
|---|---|---|
| CogniGent (ICPC '26, arXiv:2601.12522) | Agentic BL with causal reasoning | **No overlap.** 591 general bug reports, not kernel; no history, no leakage analysis. *Useful to us:* it asserts history-based methods "have not delivered significant improvements" — a claim our fusion result complicates in a specific setting. |
| Exploration Structure in LLM Agents (arXiv:2606.11976) | Notes lexical retrieval fails without rare identifiers | **No scoop.** Ansible repo, about exploration topology; the lexical remark is a passing observation, not a quantified reachability-vs-success study. |
| Outrunning LLM Cutoffs (arXiv:2602.02690) | Live kernel benchmark, contamination | **Adjacent, not overlapping.** Addresses training contamination; our leakage is *within-report* leakage. Worth citing to distinguish the two — a reviewer may conflate them. |
| kAgent (arXiv:2504.20412), BLAgent, SweRank+ | Kernel/repo-level agents | Method papers; none diagnose benchmark validity. |

**Novelty position is unchanged and stands as previously stated:** the technique is not new
(AmaLgam, Wang & Lo, ICPC 2014 — now verified and added to `REFERENCES.md` as closest prior art);
the kernel application, the fused-with-agents setting, the diagnosis-driven motivation, and the
temporal-safety protocol are ours. **Literature review is frozen.**

### Citations fixed

All four ⚠️ entries verified against primary sources. **One was factually wrong:** CrashLocator's
fourth author was listed as "Lyu"; it is **Sunghun Kim** (Wu, Zhang, Cheung, Kim, ISSTA 2014).
BugLocator (Zhou, Zhang, Lo, ICSE 2012 pp. 14–24) and BLUiR (Saha, Lease, Khurshid, Perry, ASE
2013) confirmed. AmaLgam added with full details.

---

## 6. Reviewer objections: what is answered, and what is not

### Answered — with evidence in the repo

| Objection | Answer |
|---|---|
| "Your pipeline is wrong" | `VERIFY.py` reproduces four published numbers exactly, 0 failures, independent implementation. |
| "The leakage effect is a threshold artifact" | Holds across 6 strictness definitions; missed leaks bias the estimate *down*, so it is a lower bound. |
| "It's a pipeline artifact" | 200 random splits: mean +0.29pp, max 21.0pp; real gap 53.9pp. |
| "You tuned on the test set" | Caught internally, rebuilt on a temporal split, disclosed in §5.2.1. |
| "Your gains are just leakage in the history" | Removing the temporal cutoff makes results **worse** (10.3%→5.1% R@1). |
| "Why not RRF?" | Tried; it *hurt* SOTA R@1. Reported as a negative result and motivates the cascade. |
| "Why only commit subjects?" | Measured; bodies are monotonically worse, mechanism explained (IDF dilution). |
| "History-based BL isn't new" | Conceded in our own abstract; AmaLgam cited as closest prior art. |
| "Regional accuracy is inflated" | We raised this ourselves — 72.2% from the majority class; we report the base-rate-immune metric. |

### Still unanswered — honestly

**1. Single benchmark. (Most serious.)** Every result comes from LinuxFLBench. The cross-project
check on SWE-bench Lite is *not started* — `crossproject/` does not exist in this repository
despite older documents implying setup was prepared. Any reviewer will ask about external
validity, and the current answer is "we did not test it."
*Options:* run it, or scope the paper's claims explicitly to the kernel and state the limitation
plainly. **For a workshop or MSR submission, scoping honestly is defensible.** For a full
conference, it is the objection most likely to be fatal.

**2. n = 136 (117 clean, 47 held-out).** Small. Mitigated by reporting CIs everywhere rather than
point estimates, but it is a real limit on what can be concluded, especially in subgroup
analyses like the per-subsystem breakdown (`arch` has n=7).
*Recommendation:* do not add experiments; state it, and avoid any claim that rests on a subgroup.

**3. The SOTA gain is borderline.** Now reported honestly everywhere, which converts it from a
credibility risk into a limitation. A reviewer may still say "the method doesn't help where it
matters most." The honest reply is that it helps three of four systems substantially and does not
hurt any — but this cannot be argued away.

**4. Ablations at a different operating point than the method.** Now disclosed. A thorough
reviewer may ask for the sweep re-run at the tuned cap. This is a *cheap* fix if you want it —
one constant in `ablate2.py` line 109 and a re-run — but it is not required for correctness, and
I have not run it because you asked me not to add experiments.

### My recommendation

Address **none** of these with new experiments except, optionally, #4 (a one-line change, not new
science). Objections #1–#3 are limitations to be **stated**, not solved, at this venue tier.
Attempting #1 properly means a second benchmark, new infrastructure, and weeks — that is a second
paper, not a revision to this one.

---

## 7. Freeze status

**Science: frozen.** No new experiments. Numbers are reproducible, mutually consistent, and
canonical.

**Ready to begin writing, section by section.** Suggested order: §5 Method (now that §5.2.1
exists), then §3–4 Diagnosis, then §6 Threats, then Abstract and Intro last — they are the only
sections that should change once the rest is fixed.

**Before submission, still outstanding (presentation, not science):**
- three figures (df-cap split, temporal-cutoff ablation, negative controls)
- LaTeX conversion and page-limit tightening
- rewrite in your own voice — required for academic integrity
