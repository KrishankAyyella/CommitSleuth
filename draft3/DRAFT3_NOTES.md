# Draft 3

Third rendering of the same paper. `../paper/` and `../draft2/` are untouched.

**Science unchanged.** No experiment, number, table, figure, equation,
statistical test, citation, or conclusion differs. Automated checks confirm all
67 headline values and all 20 citations are present.

**Build:** `latexmk -pdf paper.tex` — exit 0, 0 errors, 0 undefined references,
0 overfull boxes.

| Version | Pages | Character |
|---|---|---|
| `../paper/` | 12 | Labelled Question/Hypothesis/Setup/Result scaffolding |
| `../draft2/` | 13 | Same, plus recaps and section bridges |
| **`draft3/`** | **11** | Prose-driven; tighter; central insight foregrounded |

Draft 3 is the shortest *and*, in our judgement, the clearest. The reduction
comes from two decisions below, not from removing content.

---

## The two substantive editorial decisions

### 1. The labelled paragraph scaffolding was removed

Drafts 1 and 2 tagged nearly every paragraph `\paragraph{Question}`,
`\paragraph{Hypothesis}`, `\paragraph{Setup}`, `\paragraph{Result}`. That made
the structure explicit, but it read as a lab report rather than as a top-tier
conference paper, and it consumed roughly a page in headings alone.

Draft 3 keeps the same underlying progression and lets prose carry it. Each
subsection still opens by stating what is being asked and why it matters, states
the expectation where one existed, reports the result, and closes with the
consequence — but as continuous argument. Where a label genuinely aids
navigation it is retained, for instance *Interpretation: an entry point, not a
ranking criterion*.

This is the change most likely to be contested, so the reasoning is stated
plainly: papers that read as excellently communicated do not label their
paragraphs by function. They make the function obvious from the prose.

### 2. Discussion and Conclusion were cut hard

The Discussion had grown to four subsections, most restating results already
given in §5 and §7. It is now three short paragraphs carrying only implications
that do not follow from any single result:

- a single accuracy figure is the wrong unit of comparison;
- reasoning improvements have a bounded reach, and why;
- weak signals should be added conservatively.

The Conclusion no longer re-lists findings the Discussion just discussed. It
states the diagnosis, the mechanism, the remedy, and the methodological
implication once each. Together these cut roughly 400 words of repetition.

---

## Making the central insight unmistakable

The requirement was that the reader cannot miss the entry-point finding. Four
changes serve it:

1. **The abstract states it as a resolution rather than a fact.** "Agents
   nonetheless are not matching text... Text similarity appears to serve as an
   entry point for exploration rather than as a ranking criterion."
2. **The introduction has a dedicated subsection, *The central finding*,** which
   presents RQ2 and RQ3 as apparently contradictory, then resolves them in a
   bolded sentence. A reviewer reading only §1 encounters the paper's main claim
   in full.
3. **The phrase is used consistently** — "entry point, not a ranking criterion"
   — in the abstract, §1, §5.2, §6, and the Discussion, so the idea accumulates
   rather than being re-derived.
4. **Contribution 3 names it directly** as "the entry-point finding" rather than
   describing the measurement.

## Method sections rewritten for clarity

**Temporal safety** (§6.3) is now titled by what it prevents rather than what it
is: *not letting the prior read the answer*. It opens with the failure mode —
every bug's fix is a commit in the mined history, and its subject often
paraphrases the report — then gives the remedy, then names the term.

**Cascade fusion** (§7.1) is now shown concretely: if the agent ranked
$a_1 \ldots a_k$, the fused ranking is $a_1 \ldots a_k$ followed by the prior's
unnamed candidates. The guarantee that top-1 cannot fall then follows visibly
from the construction rather than being asserted.

---

## Replication versus contribution

Table 1 (unchanged from the previous draft) classifies each finding as
Replication, New, or established-technique-in-a-new-setting, and appears in §1
before any result. §2 additionally names which of our sections corresponds to
which prior result, and §6.1 concedes the history idea is established at the
moment it is introduced.

---

## Unchanged

The open issue is scientific rather than editorial and is untouched in all three
drafts: Table 3 implies 21/56/40 bugs across the reachability bands while Table
5 states 18/56/43. Both sum to 117 and the middle band agrees.
