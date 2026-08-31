# Draft 4 — CINS 2026 submission version

Built from the **corrected** `draft3/`. Both reflect the 11 Aug 2026 science
audit; `paper/` and `draft2/` do not and are marked superseded.

**Build:** `latexmk -pdf paper.tex` — exit 0, 0 errors, 0 undefined references,
0 overfull boxes, 12 pages under the `article` fallback (expect ~10 under real
IEEEtran).

---

## What differs from draft3, and why

Every change below is presentational. No number, table, figure value, statistic,
equation, citation or conclusion differs between draft3 and draft4.

### 1. Title

> Diagnosing and Mitigating Lexical Blind Spots in LLM-Based Fault Localization
> for the Linux Kernel

draft3's title is a question ("What Do LLM Agents Actually Localize…"). That is
a good ICSE title and a bad one here: it signals no method inside. This title
carries a problem, a diagnosis and a remedy, which is the shape CINS reviewers
expect.

### 2. Abstract resequenced

draft3 opens with two prior findings and reaches the results last. draft4 leads
with what was measured and what was built, states the significant gains
**before** the borderline case, and closes on deployment cost. The borderline
fourth system is still stated plainly — it is simply no longer the first thing a
reviewer reads about the results.

### 3. Keywords reframed toward Explainable AI

`explainable AI` is now the first keyword. This is accurate rather than
strategic: RQ3 measures which signal LLM agents actually use versus which one
predicts their success, and finds the two dissociate. That is an interpretability
result. XAI is on the CINS theme list; fault localization is not.

### 4. Pipeline figure added (Fig. 1)

Every applied paper in the CINS 2024 proceedings has an architecture figure and
draft3 had none. The diagram deliberately **omits lexical retrieval**, because
lexical retrieval is the diagnostic instrument of §5, not a stage of the
deployed method — a distinction the caption states explicitly so the figure
cannot be misread as the system doing text retrieval.

### 5. New §7.5, "What it costs to run"

draft3 buried the deployment story in one line of the artifacts section. For an
applied audience it is a headline feature and it genuinely distinguishes this
work from kGym/kAgent-style approaches: no GPU, no API key, no kernel build, no
crash reproducer, minutes on one CPU core, and it composes with an existing
agent rather than replacing it.

---

## Open items

**Page limit unknown.** CINS 2024 accepted papers ran 6–10 IEEE pages. This will
land near 10. If the CFP imposes a hard 6-page limit, this paper cannot be cut
to fit without losing the diagnosis that makes it worth reading, and the venue
choice should be revisited rather than the paper mutilated. If the limit is 8,
the compressible material is §5.4 (base-rate), §2.4 (localization outside the
kernel) and §9 (threats), in that order — roughly two pages between them without
touching any result.

**IEEEtran not yet applied.** Both drafts still build through the `article`
fallback because IEEEtran.cls is not installed in the build environment used
here. Drop `IEEEtran.cls` and `IEEEtran.bst` into this folder and rebuild; the
preamble switches automatically. Re-check overfull boxes and figure legibility
afterwards, since column width changes.

**AI-use disclosure.** IEEE requires disclosure in the acknowledgments naming the
system, the sections involved, and the level of use. Not yet added — it needs
your account of what you used and where.
