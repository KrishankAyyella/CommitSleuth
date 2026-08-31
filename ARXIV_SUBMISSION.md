# arXiv Submission Guide

Post `draft3/`. It is the corrected, venue-neutral version. Ten minutes of work,
and it gives you a citable link for MS applications straight away.

---

## What to upload

arXiv wants LaTeX source, not a PDF. Make a flat tarball — arXiv does not run
`latexmk`, so `\input` paths must resolve and figures must sit where the
document expects them.

```bash
cd draft3
mkdir -p /tmp/arxiv && cp -r paper.tex sections tables references.bib /tmp/arxiv/
cp figures/*.pdf /tmp/arxiv/          # \graphicspath{{figures/}} also works if you keep the dir
cd /tmp/arxiv
# arXiv compiles the .bbl, it does not run bibtex — include it:
cp /path/to/build/paper.bbl .
tar czf ../arxiv-submission.tar.gz .
```

Two things that trip people up:

- **Include `paper.bbl`.** arXiv runs LaTeX but not BibTeX. Without the `.bbl`
  every citation renders as `[?]`.
- **IEEEtran.cls is not on arXiv's TeX Live by default in older streams** —
  it generally is now, but include the `.cls` alongside your source if the
  build fails. Your preamble's `\IfFileExists` fallback means it will compile
  either way, just in the wrong format, so check the generated PDF before
  announcing.

---

## Metadata

**Primary category:** `cs.SE` (Software Engineering).
**Cross-list:** `cs.IR` (Information Retrieval). Optionally `cs.LG`.

**Title.** Use draft3's:

> What Do LLM Agents Actually Localize in the Linux Kernel? Classical
> Bug-Localization Biases at Kernel Scale, and a Temporally-Safe Historical Prior

Keep draft4's title (*Diagnosing and Mitigating Lexical Blind Spots…*) in
reserve for the conference submission. MSR's double-anonymous policy asks that a
preprint not share the submitted title, so having two is convenient rather than
redundant.

**Abstract.** Paste from `draft3/sections/abstract.tex`, stripping LaTeX markup.
arXiv's field accepts plain text with basic `$...$` math.

**Licence.** `CC BY 4.0` unless you have a reason to prefer otherwise. It is the
most permissive standard option and does not affect your ability to publish the
work at a conference later.

**Comments field.** Say what the artifact is and where it lives, e.g.
"12 pages, 7 figures. Artifact, labels and verification suite: <repo URL>."
Do **not** write "submitted to MSR 2027" — that breaks double-anonymity.

---

## Before you press submit

- [ ] Rebuild `draft3` and confirm 0 errors, 0 undefined references, 0 overfull boxes
- [ ] Read the generated PDF end to end — this becomes permanent and versioned
- [ ] Confirm author names, affiliations and the ORCID for each author
- [ ] Confirm Prof. Bollavarapu has approved the submission and the author order
- [ ] Add the acknowledgments paragraph, including the AI-use disclosure
- [ ] Make the artifact repository public, or have a Zenodo DOI ready to cite

---

## Two things worth knowing

**arXiv is permanent and versioned.** You can post v2, v3 and so on, but you
cannot withdraw v1. Reviewers and admissions committees can read every version.
That is an argument for reading the PDF carefully once, not for delaying — the
current draft is in good shape and has just been verified.

**It does not compromise any venue.** MSR, ICSE, ASE, FSE and SANER all permit
preprints. CINS has no stated policy either way; regional IEEE conferences
essentially never object to arXiv preprints, but if you go that route it is worth
one email to the organisers to confirm.

---

## Why do this first

For MS applications, the thing that moves an admissions committee is the work
being **readable**. A conference acceptance arriving in January is a line on a CV;
an arXiv link they can click in November is the paper itself. And it gives you
something concrete to point to in a statement of purpose or an email to a
prospective advisor, months before any review process concludes.
