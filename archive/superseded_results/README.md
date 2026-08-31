# Superseded results

## `v1_equalweight_RRF_results.json`
Output of `history/rank_fusion.py` — the **v1 equal-weight RRF** experiment, *not* the cascade
fusion reported in the paper. Its `fused_R10` values (56.4 / 48.7 / 47.0 / 74.4) were repeatedly
mistaken for cascade results and propagated into `PAPER.md`, `FOR_PROFESSOR.md` and
`history/FUSION_RESULTS.md`. Corrected 2026-08-05.

The v1 RRF finding that *is* real and still reported: equal-weight RRF **hurt** the strongest
system's R@1 (39.3% → 29.1%, CI [−18.8, −1.7]). That negative result stands and motivates the
cascade design. Only the R@10 figures were mislabeled.

Canonical cascade numbers live in `RESULTS.md` §2.3 and regenerate from `history/fusion_v2.py`.
