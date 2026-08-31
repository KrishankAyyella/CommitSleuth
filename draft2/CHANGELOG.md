# Changelog

Editorial history of the LaTeX submission package. No experiment was run and no
reported number recomputed. Corrections are limited to restoring agreement with
`../RESULTS.md`, the canonical results file.

---

## Pass 2 — Final publication pass (2026-08-05)

### Consistency audit

Every numerical value, percentage, confidence interval, table cell, figure
value, citation, cross-reference, contribution statement, and limitation was
checked against `RESULTS.md` and against the figure source, which hard-codes the
same values independently of the prose.

**Verified consistent:** the four validation anchors (41.6 / 36.8 / 38.8 /
52.4); the leakage triple (89.0 / 91.2 / 91.9 against 35.1 / 51.0 / 53.6) and
its 53.9-point gap; detector counts (38 flagged, 34 confirmed, 89.5% precision);
the reachability gradient (42.9 / 21.4 / 12.5) and its stated 3.4× ratio; the
dissociation values (36.2 / 34.8 / 24.8 and ranks 46 / 52 / 111); the code-blind
recovery (42.9% of R@1, 61.1% of R@10); the base-rate figures (72.2%, +7.4,
+49.5, 46–60%); corpus sizes (874,211 mined, 564,356 usable); the df-cap table
including the interval [+4.3, +23.4]; complementarity (+0.178, 11 of 56); all
four fusion rows with their intervals; the RRF negative result (39.3 → 29.1, CI
[−18.8, −1.7]); every ablation row; and the temporal-cutoff figure (10.3 → 5.1).

**One discrepancy found and reported rather than changed** — see *Blocking
issue* below. It concerns band populations between two tables and is scientific
rather than editorial.

### Overclaim audit

| Location | Was | Now |
|---|---|---|
| §7.5 | "a 40.2-point gap" | "a gap of over 40 points" — the displayed operands (67.5, 27.4) subtract to 40.1, so the precise figure invited an arithmetic objection that the underlying unrounded values would have answered but the table could not. |
| §9 | "Any comparison between systems that does not stratify…" | "A comparison between systems that does not stratify…" — the universal quantifier overstated a claim that holds generally but not universally. |

No other novelty statement required weakening. The claims moderated in Pass 1
("first application", "to our knowledge unreported") remain in their cautious
form and were re-checked against the evidence.

### Presentation

- §7.5 and §9 tightened; two sentences shortened without loss of content.
- No section was rewritten for style alone. Sentences already serving the
  argument were left as written.

### Package

Added `Makefile` (targets: `all`, `figures`, `check`, `clean`, `distclean`) and
`README.md` documenting the build, Overleaf usage, the IEEEtran fallback, and the
provenance of every number.

Added `REVIEW.md` (adversarial self-review) and `CAMERA_READY_CHECKLIST.md`.

### Build status

`latexmk -pdf paper.tex` exits 0 with **0 errors, 0 undefined references, 0
undefined citations, 0 overfull boxes**. Nine pages under the `article`
fallback; the IEEEtran page count must be confirmed separately.

### Blocking issue

**Band populations disagree between Table 2 and Table 5.** Table 2 reports
reachability band shares of 17.9 / 47.9 / 34.2%, which over the 117 clean bugs
implies 21 / 56 / 40 bugs. Table 5 reports 18 / 56 / 43 for what the text
describes as the same partition by lexical rank. Both sum to 117 and the middle
band agrees exactly; the outer boundaries differ.

Neither result is invalidated — the reachability gradient and the
complementarity finding both stand — but the two tables cannot both describe the
same partition. The likely explanation is that the two analyses use different
lexical rankings (for example path-only versus path-and-content), which would
require one clarifying sentence. Confirming that requires reading
`audit/failure_geometry.py` against `history/fusion_v2.py`, which is a scientific
check and outside the scope of a presentation pass. Reported rather than
silently altered.

---

## Pass 1 — LaTeX conversion (2026-08-05)

### Writing

Diary-style narration removed throughout; methodological safeguards retained and
restated as protocol. Examples: the test-set-tuning disclosure became "selecting
on the evaluation set would inflate the reported gain and is avoided by
construction"; "we caught this before drawing conclusions" and "an earlier
version of this analysis" were removed entirely; "one caveat we flag rather than
resolve" became "one qualification applies to this configuration".

Novelty language moderated: "to our knowledge, unreported" became "we did not
find this dissociation reported in the prior work surveyed in §2", a checkable
statement about a defined corpus; the word "first" was dropped from the
abstract's contribution sentence, with priority implied by the related-work
positioning instead.

Structure: related work moved before the study, so replications are identified
before they are read; a Discussion section was added, separating interpretation
from results; threats reorganized into the construct / internal / external /
statistical taxonomy; the scoring function became a numbered equation with its
terms defined.

Repetition removed: the borderline SOTA result appeared five times and now
appears once per section that needs it; the coarseness explanation was stated in
two sections and now cross-references rather than repeats.

### Corrections

1. **Temporal-cutoff direction was inverted (§6.2).** The draft stated that
   removing the cutoff "improves" performance and contradicted itself within the
   same sentence. The canonical result is that removal *degrades* top-1 from
   10.3% to 5.1%. Corrected, with the mechanism added, since the direction is
   what makes the result a rebuttal to the leakage objection.
2. **Stale cross-reference in §8** to a numbered threats item that no longer
   existed after the section was reorganized.
3. **Three inherited overstatements** describing the fusion as improving "four
   systems including the state of the art", contradicting the borderline result
   reported elsewhere in the same document. All now read "three of four", with
   the fourth described as borderline.

### Figures

Six vector PDFs generated by `figures/make_figures.py`. Defects found during
figure QA and fixed: LaTeX escapes rendering literally as `\%` in axis labels
(matplotlib not in `usetex` mode); legends overlapping bars in two figures; a
data label colliding with the twin-axis line; `--` rendering as two hyphens
rather than an en-dash.

### LaTeX

IEEEtran conference class with an `article` fallback so the source compiles
without the IEEEtran bundle installed. `siunitx` evaluated and removed — it added
a dependency for percent formatting alone. All tables converted to booktabs.
Three overfull boxes (44.4pt, 24.8pt, 1.6pt), all in tables, fixed by tightening
`\tabcolsep`, shortening headers, and moving a confidence interval to a footnote
row.

### BibTeX

20 entries created. Nine marked VERIFIED, meaning author list, venue, year, and
pages were checked against a primary source. Preprints carry arXiv identifiers
and a note to update on publication.
