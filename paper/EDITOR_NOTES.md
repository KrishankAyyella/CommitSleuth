# Editor's Notes — Readability Pass

Scope: communication only. No experiment, number, statistic, table, figure, or
conclusion was altered. Every value was re-verified against `../RESULTS.md`
after rewriting; a check confirms all 54 headline figures still appear in the
source.

**One consequence to decide on:** the paper grew from 9 to 11 pages under the
`article` fallback. Clarity costs space — explaining a concept before naming it
takes sentences that compression avoided. If the venue limit binds, §2
(Background) and §9 (Discussion) are the safest places to recover space; the
diagnosis and method sections are where the added explanation does the most work.

---

## Abstract

**Changed.** Opened with the plain question fault localization answers, then the
two concerns, then why they might not transfer to agents, then results. Replaced
"already localized reports" and "localization hints" with descriptions of what
they mean; the technical terms now appear in the body where there is room to
define them. Split the single dense results sentence into four.

**Why this reads better.** The original required the reader to hold two cited
findings, a regime shift, and four numeric results in mind before reaching the
contribution. The rewrite delivers one idea per sentence and states the surprise
("both concerns turn out to apply, and more strongly") before the numbers that
support it.

**Preserved.** All figures, the borderline framing of the fourth system, and the
explicit disclaimer that history-based localization is not new.

---

## §1 Introduction

**Changed.** Opens with a developer facing a crash report and 69,000 files
rather than with a statistic. The two prior findings are each introduced by a
concrete example — a report that says "panics in `dev_ioctl.c`" — before the
formal name. Added a subsection break separating motivation from the study.
Research questions were rephrased from technical to plain form: RQ1 now reads
"Do reports that name the faulty file inflate the measured accuracy of LLM
agents?" instead of naming the bias.

**Why this reads better.** A reader unfamiliar with the subfield now
understands *why* each concern matters before encountering its label. The
argument for why the transfer to agents was uncertain is stated explicitly
rather than assumed.

**Preserved.** All citations, the kGym and kAgent figures, the accuracy
trajectory, and all five contributions with their section pointers.

---

## §2 Background and Related Work

**Changed.** Added an opening sentence explaining why related work precedes the
study. Grouped prior work under descriptive headings ("How bug localization has
been evaluated") rather than topic labels. Expanded the distinction between
within-report leakage and training-data contamination, which was previously one
compressed clause.

**Why this reads better.** The section now reads as an argument about what is
known and what remains open, rather than as a list. The leakage/contamination
distinction is one a reviewer may otherwise conflate, and it now gets the space
to be unambiguous.

**Preserved.** Every citation and every attribution, including the concession
that the fusion strategy belongs to the prior literature.

---

## §3 Study Design

**Changed.** Added a framing sentence stating that we re-use published
predictions rather than running agents. Replaced the terse "Candidate set"
paragraph with an explanation of why pinning matters and what happens if it is
wrong. Renamed "Validation anchor" to "Establishing that the pipeline is
correct" and stated its purpose before its result.

**Why this reads better.** Each design decision now carries its rationale.
Readers previously had to infer why the candidate-set assertion exists.

**Preserved.** All four reproduced anchors, the 24 assertions, the population
counts (250 / 136 / 117), and the metric definitions.

---

## §4 RQ1 (leakage)

**Changed.** Opens with an example of a report that states its own answer, and
with why counting such a case as a success is misleading. The `mac80211`
rejection is now explained rather than asserted. Retitled the lower-bound
argument to "Why an imperfect detector still yields a usable estimate" and led
with the problem it solves. Grouped the three statistical controls under a
heading that says what they are for.

**Why this reads better.** The lower-bound argument is the subtlest reasoning in
the paper and previously appeared as a terse paragraph. It now states the
objection, then the structural reason it does not apply.

**Preserved.** 89.0/35.1, the 53.9-point gap, 38/34/89.5%, Holm–Bonferroni
*p*=0.0002, permutation *p*=0.0001, the 200-split control, all balance figures,
and the six-definition sweep.

---

## §5 RQ2 and RQ3 (difficulty and mechanism)

**Changed.** *Lexical reachability* is now motivated by a concrete example — a
USB report and a path containing `usb` — and defined in plain terms ("rank 1
means the answer is the closest textual match") before being used. The
dissociation subsection now states the competing hypothesis first, gives it a
fair reading, then falsifies it with a one-line paragraph: "They are not."
The precondition-versus-procedure interpretation is spelled out concretely
(a file worth opening, a symbol worth grepping).

**Why this reads better.** This is the paper's most important and least
intuitive result. The rewrite makes the surprise explicit before interpreting
it, which was requirement 8 of the brief.

**Preserved.** 42.9/21.4/12.5, the 3.4× ratio, band shares, 36.2/34.8/24.8, the
median ranks 46/52/111, 42.9% and 61.1% for the code-blind baseline, and all
base-rate figures.

---

## §6 The historical prior

**Changed.** Retitled to "Supplying a Second Route to the Answer" so the section
name states its purpose. The intuition now precedes the construction, with a
concrete contrast: a path contains `drivers/net/wireless/` while the same file's
commit subjects contain `deadlock`, `firmware`, `scan`. Equation terms are now
explained in words (why the logarithm, why IDF). The temporal-safety subsection
opens by naming the failure it prevents before describing the mechanism.

**Why this reads better.** A reader can now see why the prior should work before
being shown how it is computed. The temporal cutoff reads as a necessity rather
than as a precaution.

**Preserved.** 874,211 and 564,356, Eq. 1 unchanged, the 10.3→5.1 cutoff result
and its direction, the 60/40 split with n=70 and n=47, the 0.2% cap, and the
complementarity figures (+0.178, 11 of 56).

---

## §7 Fusion results

**Changed.** The cascade design is now justified before it is described: because
§5.2 showed agents do something the prior cannot imitate, a rule that lets the
prior displace them risks discarding the better signal. The borderline result
gets its own paragraph beginning "The fourth is different, and we state it
plainly." The RRF negative result is framed as "we tried the conventional choice
first, and it is worth reporting what happened."

**Why this reads better.** Design choices now read as consequences of earlier
findings rather than as arbitrary decisions, which is the paper's central
rhetorical asset.

**Preserved.** All four fusion rows and intervals, the borderline framing, the
RRF drop with CI [−18.8, −1.7], the standalone retriever figures with the
temporal-safety qualification intact, every ablation row, and the coarseness
gap.

---

## §8 Discussion · §9 Threats · §10 Conclusion

**Changed.** Discussion converted from `\paragraph` runs to subsections with
descriptive titles. Threats given subsection headings matching the standard
taxonomy. The conclusion now follows the same narrative order as the paper
(question → finding → mechanism → remedy → implication) rather than summarizing
section by section.

**Why this reads better.** A reader skimming the last page now encounters the
argument in the order the paper made it.

**Preserved.** Every limitation, including the single-benchmark restriction, the
unmeasured detector recall, the era confound with its counts, the n=7 `arch`
subgroup we decline to interpret, and the borderline SOTA gain.

---

## Still outstanding

The blocking issue from the previous pass is unchanged, since it is scientific
rather than editorial: **Table 2 implies 21/56/40 bugs across the reachability
bands while Table 5 states 18/56/43.** Both sum to 117 and the middle band
agrees. This rewrite did not touch either table.

---

# Second Readability Pass — Camera-Ready Rewrite

Same constraint as before: no experiment, number, table, figure, statistical
test, or conclusion changed. All 60 headline values re-verified present after
rewriting.

## What this pass added beyond the first

**1. A novelty-classification table (Table 1, §1).** Every finding is labelled
Replication / New / Established-technique-new-setting, with its prior work, in a
single table placed *before* any result appears. This directly forecloses the
reviewer reaction "wasn't this already known?" — the answer is stated for each
claim in advance rather than discovered in §2 or the threats section.

**2. Explicit argumentative scaffolding in every empirical section.** Each now
carries labelled paragraphs: Question → Why it matters → Hypothesis → Setup →
Result → Interpretation → Takeaway. A reviewer skimming can locate any one of
these without reading the surrounding prose. The requirement was that the reader
never has to infer which paragraph does which job; the labels make it literal.

**3. Stated hypotheses that the data then refutes.** §4 and §5.2 now state the
expected outcome before the result. §4: "The bias does *not* persist... a
reasoning-based system might be expected to perform similarly on both groups,"
followed by "The hypothesis is wrong." §5.2 does the same for text matching. This
makes both results legible as surprises rather than as assertions, which is what
gives them their force.

**4. Takeaway sentences closing each subsection.** Each states the single
consequence a reader should carry forward, so the argument accumulates instead of
resetting at each section boundary.

**5. Prior-art concession moved into the method section itself.** §6.1 now
concedes that history-based localization dates to Sisman and Kak and Ye et al.
*at the moment the idea is introduced*, rather than leaving the concession to
related work. A reader encountering the idea learns immediately that it is not
being claimed as new.

**6. §7 retitled to a question.** "RQ4: Does the Prior Recover the Failure
Regime?" rather than "Fusion Results", so the section announces what it is
testing.

## Cost

Page count is now 12, up from 9 at the first LaTeX draft. Roughly one page came
from the novelty table and per-section takeaways; the rest from explanatory
sentences that compression previously omitted. This is the direct trade the
brief requested, but it must be reconciled against the venue limit.

If space must be recovered, in order of least damage: the §9 Discussion
subsections restate points already made in §5 and §7 and could be compressed to
a single page; §2.4 (localization outside the kernel) can lose half its length;
and the Question/Why-it-matters pairs in §5.3 and §5.4 can merge, since those
subsections are short enough not to need the scaffolding. We would not cut the
novelty table or the hypothesis statements — they carry the most reviewer value
per line.

## Unchanged

The blocking issue remains open, being scientific rather than editorial:
Table 3 implies 21/56/40 bugs across the reachability bands while Table 5 states
18/56/43. Neither table was touched in either pass.
