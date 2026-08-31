
## 2026-08-11 — Science audit, freeze lifted

Full re-execution of every analysis script against the reported numbers.
Seven corrections; every central finding survives, two get stronger.
See `SCIENCE_AUDIT.md` for cause-and-evidence on each.

- Tie-breaking convention unified (pessimistic) — Table 3 rebanded 18/56/43
- Table 4 recomputed on the 117 clean bugs (was 136 incl. leaked)
- Table 5 history column regenerated at the deployed tuned cap
- Signal correlation +0.178 -> +0.305
- Standalone retriever figures corrected and re-attributed
- Ablation row "bodies + tight cap" corrected; missing control added
- RRF interval regenerated

New: `audit/band_reconcile.py`, `audit/rank_convention.py`,
`history/corpus_sweep.py`. Extended: `history/dfcap_tuned.py` (R@1 CI).
`paper/` and `draft2/` marked SUPERSEDED. `draft3/` corrected. `draft4/` added
(CINS-targeted). New: `SCIENCE_AUDIT.md`, `VENUE_MAP.md`,
`CINS_2026_VENUE_ANALYSIS.md`, `ARXIV_SUBMISSION.md`.
