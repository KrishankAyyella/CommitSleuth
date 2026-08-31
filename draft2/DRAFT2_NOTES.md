# Draft 2 — Reviewer-Flow Rewrite

An alternative rendering of the same paper, optimized for first-pass
comprehension by a reviewer reading under time pressure. The original remains
untouched in `../paper/`.

**Science unchanged.** No experiment, number, table, figure, equation,
statistical test, or conclusion differs from `../paper/`. An automated check
confirms all 64 headline values are present. Both drafts share the same
`references.bib`, `figures/`, and `tables/`.

**Build:** `latexmk -pdf paper.tex` — exit 0, 0 errors, 0 undefined references,
0 overfull boxes. 13 pages under the `article` fallback.

---

## What distinguishes Draft 2 from `../paper/`

The previous draft already introduced intuition before terminology and labelled
each empirical section Question → Hypothesis → Setup → Result → Interpretation →
Takeaway. Draft 2 keeps all of that and adds four things aimed specifically at a
reviewer who is skimming and will not page backwards.

### 1. No claim depends on the reviewer's memory

Wherever a section relies on a fact established earlier, the fact is restated in
a clause rather than cited by section number alone.

| Location | Reminder now supplied |
|---|---|
| §5 opening | "Section 4 removed the reports that give the answer away, leaving 117 bugs where localization is genuinely required." |
| §6.1 | Restates both diagnosis findings before deriving the design requirement from them. |
| §6.6 | "lexical reachability, the measure defined in §5.1" rather than assuming recall. |
| §7.3 | "consistent with the code-blind result in §5.3" rather than a bare cross-reference. |
| §7.3 | "not temporally safe in the sense of §6.3" — names what the safety property was. |
| §8 opening | "The preceding sections established four results." |

### 2. Every section ends by creating the question the next section answers

The paper now reads as one argument rather than as ten independent sections.

- §1 → "The next section reviews what is already known about these two biases,
  so that the results can be read against the correct baseline."
- §2 → a closing subsection, "What remains open," which states the gap in one
  paragraph and hands off to the study design.
- §3 → "With the scoring established, we can turn to RQ1."
- §4 → "Removing these 34 reports leaves 117 scorable bugs, and the next
  question is what makes those hard."
- §5.1 → "The obvious explanation for this pattern is examined next."
- §5.2 → "Section 6 takes that as a design requirement."
- §5.4 → "Section 7.6 shows that our proposed signal has the same shape, which
  is why the two combine as they do."
- §6 → "That is what makes combining the two worth testing, which is the subject
  of the next section."

### 3. Paragraphs carry one idea each

Overloaded paragraphs were split at the point where the second idea began. The
clearest cases:

- §4 Result: the headline gap and the evidence that it is consistent across
  systems are now two paragraphs, because they answer different objections.
- §4 Sensitivity: the sweep design and its outcome are separated.
- §5.1 Result: the gradient and the distribution are separated, since the second
  is what makes the first consequential.
- §6.4 Problem: the mechanism of the leak and its consequence for the numbers
  are separated.
- §7.4 Rejected hypothesis: the expectation, the result, and the explanation are
  now three paragraphs rather than one.

### 4. Section titles state what is being asked

§6 is titled "Designing a Signal That Does Not Depend on Text Overlap" and §7
"RQ4: Does the Prior Recover the Failure Regime?" A reviewer scanning the table
of contents learns the argument, not the apparatus.

---

## Which draft to submit

`../paper/` is more compact at 12 pages. Draft 2 is 13 and is easier to read in
one pass. If the venue limit is 10 pages excluding references, both need cutting
and Draft 2 needs slightly more.

The recap sentences in Draft 2 are the cheapest thing to remove if space is
tight, since each is one clause. The section-ending bridges are the most
valuable per line and should be kept: they are what make the paper feel
continuous rather than assembled.

---

## Unchanged in both drafts

The open issue is scientific rather than editorial, so neither draft addresses
it: Table 3 implies 21/56/40 bugs across the reachability bands while Table 5
states 18/56/43. Both sum to 117 and the middle band agrees.
