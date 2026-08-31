# JSS Submission Checklist — Status
**Journal of Systems and Software (Elsevier)**
Authors: Krishank Ayyella, Prof. Swarnalata Bollavarapu (MPSTME, NMIMS University, Mumbai)

*Updated 25 Aug 2026 after the third pass — a literature comparison against the project's GitHub
repo (DOSSIER.md) turned up two close, recent, relevant papers (AutoKFL, KernelDiag) that were missing
from Related Work; one of them (AutoKFL) had actually been in the paper earlier and was wrongly deleted
in a past pass over an unfounded fabrication concern — both are now restored/added with verified
citation data and a proper discussion. The real Data Availability URL and a Highlights file also landed
this pass. Manuscript recompiles clean (0 errors, 0 undefined references, 26 single-column pages).
Status legend: ✅ done · 🔧 still open, I can do it · ❗ needs something from you.*

---

## 1. Manuscript File
- ✅ Source is LaTeX (`.tex` + `.bib`)
- ✅ **Switched to single-column** (was two-column IEEEtran). Preamble now targets Elsevier's
  `elsarticle.cls` with a plain-`article` fallback for local compilation (`elsarticle.cls` isn't
  installed in this sandbox — open in Overleaf, which has it, for a true preview before submission)
- ✅ Compiles with 0 errors, 0 undefined references/citations

## 2. Title Page
- ✅ Title, author names, order
- ✅ **Full postal address added**: MPSTME, SVKM's NMIMS University, Bhakti Vedant Swami Marg, Near
  Cooper Hospital, JVPD Scheme, Vile Parle (West), Mumbai, Maharashtra 400056, India
- ✅ **Corresponding author designated** (Krishank Ayyella, marked with `\corref`), email
  `krishankayella001@gmail.com` added and rendering correctly on the compiled first page

## 3. Abstract
- ✅ **Trimmed to exactly 250 words** (was 372) — cut for density, not just word-shaving; all headline
  numbers preserved
- ✅ Stands alone, states purpose/results/conclusions, abbreviations defined at first use

## 4. Keywords
- ✅ 7 keywords, unchanged from last pass, rendering under the abstract as required

## 5. Highlights (separate file)
- ✅ **Drafted** as `draft4/highlights.txt` — 5 bullets, all ≤85 characters, one line per headline
  result. Copy into Editorial Manager's Highlights upload slot (or a one-page Word file if it insists).

## 6. Graphical Abstract
- ✅ **Built** — `graphical_abstract.pdf` (vector, submit this one) and `graphical_abstract.png`
  (300 dpi preview, 4001×1610 px, same 531:1328 aspect ratio as required) are in `draft4/figures/` and
  copied to the project root. Shows the two-row flow: diagnosis (report → lexical rank as entry point →
  agent's actual pick → leaked/clean gap) into the fix (commit corpus → cascade fusion → the R@10 gain).

## 7. Article Structure & Formatting
- ✅ Sections numbered, cross-references intact, equations/tables native LaTeX
- 🔧 Still no standalone "Acknowledgements" section — only relevant if you want to thank someone
  outside the author list; left out since "no external funding, no one to thank" seemed accurate

## 8. Figures / Artwork
- ✅ All prior figures unchanged; graphical abstract added this pass
- 🔧 DPI verification against Elsevier's raster minimums still not done for the empirical figures —
  low priority since they're vector PDFs from the plotting script

## 9. References
- ✅ **Two related-work gaps closed this pass.** Comparing draft4 against the project's own GitHub
  literature review (`DOSSIER.md`) surfaced AutoKFL (MDPI *Sensors* 2026, Park et al.) and KernelDiag
  (arXiv:2607.17722, Wang et al. 2026) as close, recent, directly relevant kernel fault-localization
  systems that weren't cited. **AutoKFL is a correction, not just an addition**: a prior pass on this
  project had deleted its citation and an accompanying quote as "potentially fabricated" because it
  couldn't be verified at the time. I read the full published PDF this pass and confirmed it's a real,
  peer-reviewed paper (DOI `10.3390/s26134129`) — the earlier deletion was overcautious and wrong. Both
  papers are now cited with verified bibliographic data and a discussion in `related_work.tex` explaining
  why their much higher reported accuracy (AutoKFL: R@1 0.77; KernelDiag: strong gains over LinuxFL+ and
  Agentless) doesn't contradict this paper's findings — both require a reconstructed crash trace or
  execution log per bug, which is itself a strong lexical entry point, consistent with (not against) the
  reachability argument in §4.2, rather than evidence the underlying search problem is solved for bare
  reports.
- ✅ **Citation style converted**: `natbib` + `plainnat`, all in-text citations now render as
  author–year, e.g. `(Mills et al. 2018)`, `(Kim and Lee 2021)`, `(Park et al. 2026)` — verified in the
  compiled PDF text
- ✅ **All references now have a DOI**, including the two added this pass. 15 were added in the prior
  pass: 5 via Crossref API lookups I could
  fully verify (mills2018, buglocator2012, ye2014, amalgam2014, bluir2013), 9 arXiv-only entries using
  arXiv's own registered `10.48550/arXiv.<id>` DOIs, 1 ACM SIGIR paper pointed at its Springer LNCS
  reprint DOI (the 1994 ACM DL record predates Crossref and only has a non-resolving `10.5555` handle),
  and 1 (`sisman2012`) inferred from IEEE Xplore's standard arnumber-based DOI pattern **without
  independent Crossref confirmation** because a rate limit hit mid-lookup — flagged in a `.bib` comment,
  worth a manual check before camera-ready but not blocking a submission draft
- ⚠️ **One judgment call worth knowing about:** switching to author-year is mechanical — I converted
  every `\cite{}` to `\citep{}` uniformly rather than hand-picking `\citet{}` where a sentence already
  names the author (e.g., "as Mills et al. show \citep{mills2018}" now reads with the name doubled).
  This is correct and compiles clean, but a careful read-through before submission to swap in `\citet{}`
  where it reads better would polish it further — didn't do this since it's a judgment/style pass, not a
  compliance requirement

## 10. Author Contributions (CRediT)
- ✅ Unchanged, already compliant

## 11. Declarations (via Elsevier Declarations Tool)
- ✅ Competing interests, funding — unchanged, already compliant
- ✅ **AI-use disclosure rewritten** to reflect what actually happened on this project rather than a
  generic template: names the specific role AI played (drafting, analysis-script implementation,
  literature/reference verification, LaTeX formatting), states explicitly that the independent
  24-assertion verification suite (which imports none of the AI-assisted analysis code) is what every
  reported number is checked against, and that the corresponding author takes responsibility for and can
  defend every claim. **Read this paragraph yourself before submission** — I wrote it from the project's
  actual development pattern as I understand it, but you're the one who has to stand behind it if asked.

## 12. Vitae
- ✅ **Drafted** as `draft4/sections/vitae.tex` — structured, ≤100-word bios for both authors, but with
  explicit `[FILL IN]` markers everywhere I didn't have verified facts (degree/year for Prof.
  Bollavarapu, your class year, either of your research-interest specifics, any prior publications).
  I did not invent credentials for either of you. **Needs your pass to fill the brackets**, then copy
  into a `.docx` — JSS wants Vitae specifically in Word, not LaTeX or PDF.

## 13. Data Availability
- ✅ **Real URL now in place**: `https://github.com/DevilHunter695/CommitSleuth`, confirmed live and
  matching the project (README, code, `RESULTS.md`/`REFERENCES.md`/`DOSSIER.md`).
- ❗ **Zenodo DOI still missing.** Elsevier expects a persistent, versioned archive alongside the live
  GitHub link, not the GitHub URL alone — a repo can change or disappear after publication. Tag a
  release and archive it on Zenodo (free, ~5 minutes via zenodo.org's GitHub integration), then drop the
  resulting DOI into the `%% TODO` comment I left in `backmatter.tex`.

## 14. Permissions
- ✅ Nothing to do here, unchanged.

## 15. Length Check
- ✅ **26 pages, single-column** — comfortably under the 36-page single-column limit (was 14 pages
  double-column under the old layout; the column-count change is why the page count roughly doubled,
  not new content).

## 16. Final Submission (via Editorial Manager)
- Still blocked on: your Vitae edits, your read-through of the AI-use paragraph, the AutoKFL/KernelDiag
  paragraph (new content — worth your own read), and a Zenodo DOI. Once those land, submission itself is
  mechanical.

---

## What's still needed from you

1. **Vitae brackets filled in** — your program/year, Prof. Bollavarapu's degree/title/research areas.
2. **A read of the AI-use paragraph in `backmatter.tex`** — confirm it's accurate or correct it.
3. **A read of the new AutoKFL/KernelDiag paragraph in `related_work.tex`** — it's new framing (their
   higher accuracy comes from reproducer/log inputs, not a stronger core technique), and since it's
   correcting a past error on this project, worth your own sanity check before it goes out.
4. **Tag a release and archive it on Zenodo**, then paste the DOI into the `%% TODO` in `backmatter.tex`.
5. Optional: a pass to convert some `\citep{}` back to `\citet{}` where a sentence already names the
   author — cosmetic, not required.
6. Lower priority / not yet done: several other papers named in your repo's `DOSSIER.md` (Code
   Researcher, GREPO, "Beyond Crash-to-Patch," "You Cannot Fix What You Cannot Find!," the ICST 2026
   mutation paper, the cloud-RCA failure paper, HAFixAgent) weren't read or verified this pass — I didn't
   want to add citations for papers I hadn't actually confirmed exist and match the described content.
   Say the word if you want these run down too.

Everything else on the checklist is done. Files delivered: `draft4/paper.tex`,
`draft4/sections/*.tex` (including `vitae.tex`, updated `related_work.tex` and `backmatter.tex`),
`draft4/references.bib`, `draft4/highlights.txt`, and `draft4/figures/graphical_abstract.{pdf,png}`.
