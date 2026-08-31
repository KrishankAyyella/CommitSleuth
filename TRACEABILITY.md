# Traceability Matrix — Claim → Experiment → Artifact

*Generated during the pre-publication integrity pass, 2026-08-05. Every claim the paper makes is
listed here with the script that produces it, the canonical number, and the figure/table that
carries it. A claim with no experiment, or an experiment with no figure, is flagged.*

Legend: ✅ complete · ⚠️ gap to close before submission · ➖ intentionally not claimed

---

## Part I — Diagnosis

| # | Claim (paper §) | Experiment / script | Canonical number | Figure / Table |
|---|---|---|---|---|
| D1 | Pipeline reproduces four published numbers exactly (§2) | `audit/VERIFY.py` | 41.6 / 36.8 / 38.8 / 52.4 | `Graphs/1_validation_anchor.png` · PAPER Tbl §2 | ✅ |
| D2 | Report leakage inflates accuracy (§3) | `audit/verified_audit.py` | R@1 89.0% leaked vs 35.1% clean | `Graphs/2_leakage_r1_r5_r10.png` · PAPER Tbl §3 | ✅ |
| D3 | Effect holds under 6 leakage definitions (§3) | `audit/no_label_robustness.py` | direction holds D1–D6 | ⚠️ **no figure** — table only |
| D4 | Effect survives multiple-comparison correction (§3) | `audit/verified_audit.py` | Holm p=0.0002; permutation p=0.0001 | footnote only ✅ |
| D5 | Negative controls show no artifact (§3) | `audit/VERIFY.py` V10 | random splits mean +0.29pp, max 21.0pp < 53.9pp | ⚠️ **no figure** — strong result, would benefit |
| D6 | Lexical reachability governs difficulty (§4.1) | `audit/failure_geometry.py` | 42.9% → 21.4% → 12.5% | `Graphs/3_reachability_tiers.png` · PAPER Tbl §4.1 | ✅ |
| D7 | Agents are not lexical retrievers (§4.2) | `audit/mechanism.py` | median pick rank 46 / 52 / 111 | `Graphs/4_agent_lexical_usage.png` | ✅ |
| D8 | Code-blind baseline recovers much of accuracy (§4.3) | `audit/codeblind.py` | 42.9% of R@1, 61.1% of R@10 | `Graphs/5_codeblind_baserate.png` | ✅ |
| D9 | Regional metrics are base-rate confounded (§4.4) | `audit/CRITIQUE.py` | 72.2% from "always drivers"; 46–60% wrong file given right subsystem | `Graphs/5_codeblind_baserate.png` | ✅ |
| D10 | Era/contamination effect is confounded (§6) | `audit/VERIFY.py` V9 | drivers-share 67.6→93.1% across eras | ➖ reported as footnote, **not a claim** ✅ |

## Part II — Method

| # | Claim (paper §) | Experiment / script | Canonical number | Figure / Table |
|---|---|---|---|---|
| M1 | Corpus of 874,211 commits, temporally gated (§5.1) | `history/mine.py` + `history/prior.py` | 874,211 mined; 564,356 usable | prose ✅ |
| M2 | Single hyperparameter tuned on temporal split (§5.2.1) | `history/dfcap_tuned.py` | R@1 21.3% vs 8.5%, Δ+12.8 [+4.3,+23.4] | ⚠️ **no figure** — newly added §, needs one |
| M3 | Prior alone is weak (§5.2) | `history/prior.py` | 19.1% R@1 / 40.4% R@10 (tuned, n=136) | prose ✅ |
| M4 | Signals are complementary (§5.3) | `history/fusion_v2.py` (C) | rank corr +0.178; 11/56 rescued | `Graphs/9_complementarity.png` | ✅ |
| M5 | Cascade fusion improves R@10 (§5.4) | `history/fusion_v2.py` (A) | 58.1 / 49.6 / 51.3 / 73.5 | `Graphs/6_fusion_before_after.png` · PAPER Tbl §5.4 | ✅ |
| M6 | SOTA gain is borderline (§5.4) | `history/fusion_v2.py` (A) | +2.6 [+0.0,+6.0] | stated in every table ✅ |
| M7 | Equal-weight RRF hurts SOTA (§5.4) | `history/rank_fusion.py` | 39.3% → 29.1% R@1, CI [−18.8,−1.7] | `Graphs/8_rrf_vs_cascade.png` | ✅ |
| M8 | IDF essential; 1 year ≈ 16 years (§5.5) | `history/ablate2.py` | −6.9pp without IDF; 29.1% vs 27.4% | `Graphs/7_ablation_sweep.png` | ✅ |
| M9 | Commit bodies do not help (§5.5) | `history/compare_corpus.py` | 28.2% → 17.1% monotone | `Graphs/7_ablation_sweep.png` | ✅ |
| M10 | Gains are recall because prior is coarse (§5.6) | `history/reviewer_qs.py` | 67.5% subsystem vs 27.4% file | ⚠️ **no figure** — table only |
| M11 | Removing temporal cutoff makes results *worse* (§6) | `history/reviewer_qs.py` | 10.3% → 5.1% R@1 | ⚠️ **no figure** — important anti-leakage evidence |

---

## Gaps to close before submission

**Figures still missing (5).** None block the science; all are presentation gaps.

1. **M2 — df-cap temporal split.** The newly added §5.2.1 is the paper's cleanest methodological
   result and currently has no visual. Suggested: tune/test timeline split beside the R@1 bars.
2. **M11 — temporal-cutoff ablation.** This is the single strongest rebuttal to "your gains are
   just leakage." It deserves a figure, not a sentence.
3. **D5 — negative controls.** A histogram of the 200 random-split gaps with the real gap marked
   far outside it is persuasive and cheap to produce.
4. **D3 — strictness sweep.** Six leakage definitions, effect direction stable; a small line chart
   would pre-empt "your threshold is arbitrary."
5. **M10 — subsystem vs file coarseness.** Currently a two-row table; fine to leave as a table.

**Recommendation:** build 1, 2, and 3. Items 4 and 5 are defensible as tables.

---

## Claims with no supporting experiment

**None found.** Every assertion in `PAPER.md` traces to a script in this repository.

## Experiments with no paper section

**None remaining.** The df-cap tuning experiment (`history/dfcap_tuned.py`) was the sole orphan —
it existed only in `RESULTS.md` §2.2 and is now written up as §5.2.1.

Two experiments are deliberately excluded from the paper and retained only in the repo:
`audit/crash_signal.py` (crash-site heuristic, 0% Top-1 — rejected hypothesis) and
`audit/contamination_headroom.py` (confounded probe). Both are mentioned in §6 as negative or
confounded results without being presented as findings. That is the correct treatment.
