# Archive — superseded material

Nothing in this folder should be cited, quoted, or reused. It is retained for provenance and
audit trail only. Canonical results live in `../RESULTS.md`; canonical claims in `../PAPER.md`.

| Folder | Contents | Why archived |
|---|---|---|
| `process_docs/` | 24 planning, pivot and triage documents from the exploration phase | Several contain **retracted numbers** (e.g. 88.8%/36.7% leakage, superseded by 89.0%/35.1%) that would contradict the paper if quoted. |
| `deprecated_drafts/` | The original `paper_draft.md` | Contains a fabricated benchmark-ownership claim, fabricated citations, and an invalid evaluation methodology. **Do not cite or reuse.** |
| `superseded_results/` | `v1_equalweight_RRF_results.json` | Output of a *different* experiment (v1 equal-weight RRF) repeatedly mistaken for cascade fusion results. See that folder's README. |
| `cancelled_worksheets/` | *(removed 2026-12-21)* | Held `CHECK_THIS_ROUND2.csv` and `TAXONOMY_SHEET.csv`, blank worksheets for two cancelled labelling rounds, plus `CHECK_THIS_original_provenance.csv`. All three are deleted. **No labels were lost:** the provenance copy was byte-identical (md5 `707eb0f2322b21173afb73af4b02857e`) to both `../labels/labels_verified.csv` and `../audit/human_labels.csv`, which are tracked and staged by `REPRODUCE.sh`. The three scripts that used to regenerate these worksheets in the repo root — `audit/make_check_sheet.py`, `audit/confound_check.py`, `audit/contamination_headroom.py` — no longer write them; their analyses are unchanged. |
