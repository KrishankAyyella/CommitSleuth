# Camera-Ready Checklist

Status as of the final publication pass. `[x]` complete, `[ ]` outstanding,
`[!]` blocking.

---

## Reproducibility

- [x] `REPRODUCE.sh` runs end to end from a clean clone
- [x] Candidate-set assertion (55,054 files) aborts on a mismatched checkout
- [x] Human-verified labels committed at `labels/labels_verified.csv` and staged
      by the reproduction script
- [x] History corpus pinned to SHA `11028ab6`
- [x] Independent verification suite passes: 24 assertions, 0 failures, 1
      recorded warning (era confound, disclosed in threats)
- [x] No GPU, API key, kernel build, or reproducer required
- [ ] Artifact archived with a DOI (Zenodo or figshare) and the DOI inserted
      into §8 — required by most artifact tracks
- [ ] Repository made public at submission time (currently private)

## References

- [x] 20 BibTeX entries, no duplicates
- [x] Nine entries verified against primary sources during the literature audit
- [x] Author lists spot-checked; CrashLocator's fourth author corrected to
      Sunghun Kim
- [x] All four literature-audit papers cited at the specified locations
- [x] No citation used to support a claim its source does not make
- [ ] Preprint entries updated to published records if any appear before
      camera-ready (CoHiKer, Live-kBench, kAgent, RGym, SweRank, AutoKFL)
- [ ] `AutoKFL` entry currently has a placeholder author field
      (`{AutoKFL Authors}`) — replace with the real author list before
      submission
- [ ] DOIs added where available

## Figures

- [x] Six figures, all vector PDF
- [x] Generated reproducibly by `figures/make_figures.py`
- [x] Grayscale plus hatching; legible when printed in black and white
- [x] Typography matches document body (serif, 8–9pt)
- [x] No chart titles; captions carry the description
- [x] Captions self-contained
- [x] Every figure referenced in the text
- [x] Type-42 fonts embedded (avoids Type-3 rejection at submission)

## Tables

- [x] Seven tables, all booktabs, no vertical rules
- [x] Every table referenced in the text
- [x] Numbers in prose match the corresponding cells
- [x] Full-width fusion table uses `table*` with grouped headers and `\cmidrule`
- [x] Confidence intervals reported alongside every point estimate that carries a
      claim
- [!] Table 2 and Table 5 band populations disagree (21/56/40 implied versus
      18/56/43 stated) — see the blocking issue below

## Formatting

- [x] Compiles with `latexmk -pdf`, exit 0
- [x] 0 errors, 0 undefined references, 0 undefined citations
- [x] 0 overfull boxes
- [x] No duplicate package loads
- [x] No commented-out draft material, TODOs, or placeholder text in the source
- [x] Equation numbered and its terms defined
- [x] Labels on every section, subsection, figure, table, and equation
- [ ] Verify page count against the venue limit using the **IEEEtran** build,
      not the article fallback — column widths differ and the current 9 pages is
      the fallback figure
- [ ] Anonymize for double-blind venues: remove author block, adjust
      self-references to the artifact, and check the repository URL

## Consistency

- [x] Every number cross-checked against `RESULTS.md`
- [x] Figure source hard-codes the same values, so figures cannot drift from
      prose
- [x] All five contributions appear in the conclusion
- [x] Every limitation in the threats section is also acknowledged where the
      corresponding claim is made
- [x] Borderline SOTA result reported consistently in abstract, table, results,
      and threats
- [x] Population (136 evaluable / 117 clean / 47 held out) stated wherever it
      differs between analyses
- [!] One outstanding discrepancy — see blocking issue

## Artifact packaging

- [x] `archive/` separates superseded material with a README explaining each
      category
- [x] Deprecated draft quarantined and marked "do not cite"
- [x] Traceability matrix maps every claim to its script and figure
- [ ] Artifact README written for external reviewers rather than for the authors
- [ ] License chosen and added (the benchmark's own license must be checked
      before redistributing any derived data)

## Supplementary material

- [x] `CHANGELOG.md` — every editorial change in this pass
- [x] `REVIEW.md` — adversarial self-review
- [x] `CAMERA_READY_CHECKLIST.md` — this file
- [x] `TRACEABILITY.md` in the parent repository
- [ ] Decide what ships as supplementary material versus what stays in the
      repository

## Proofreading

- [x] Diary-style and confessional phrasing removed throughout
- [x] Novelty language moderated; "first" and "to our knowledge" replaced with
      checkable statements
- [x] Repetition removed; each result stated once per section that needs it
- [x] Transitions checked section to section
- [ ] Read aloud once end to end — the single most effective remaining check,
      and not something automation substitutes for
- [ ] Rewrite in the author's own voice before submission

## Submission readiness

- [ ] Resolve the blocking issue below
- [ ] Build with IEEEtran and confirm the page limit
- [ ] Anonymize if the venue is double-blind
- [ ] Confirm the venue's artifact-evaluation deadline, which often precedes the
      paper deadline

---

## Blocking issue

**Table 2 and Table 5 describe the same partition with different populations.**
Table 2 gives band shares of 17.9 / 47.9 / 34.2%, which over 117 clean bugs
implies 21 / 56 / 40 bugs. Table 5 gives 18 / 56 / 43. Both sum to 117 and the
middle band agrees, but the outer boundaries do not.

This does not invalidate either result: the reachability gradient and the
complementarity finding both stand. It requires either a clarifying sentence, if
the two analyses genuinely use different lexical rankings, or a correction to one
table. Resolving it needs a look at the two scripts, which is outside the scope
of a presentation pass.
