# Adversarial Literature Audit — Reviewer Perspective

**Date:** 2026-08-05
**Framing:** written as a senior IEEE/ACM SE reviewer *attempting to reject this paper on grounds
of incomplete related work.* Only omissions meeting all three bars are reported: direct overlap
with a claim we make, reasonably expected by a reviewer, and materially damaging to novelty.

**Verdict: the literature review is NOT saturated.** Three omissions found. One is serious enough
that, left uncited, I would recommend major revision — not because the work is wrong, but because
the paper would appear to rediscover a known result without attribution.

---

## Summary

| # | Missing work | Threatens which claim | Severity |
|---|---|---|---|
| 1 | Kochhar, Tian, Lo — *Potential Biases in Bug Localization: Do They Matter?* ASE 2014 | Leakage diagnosis (§3) — our headline | **Critical** |
| 2 | Ye, Bunescu, Liu — *Learning to Rank Relevant Files for Bug Reports Using Domain Knowledge*, FSE 2014 (+ TSE 2016 extension) | Historical prior + fusion (§5) — our method | **High** |
| 3 | Mills, Pantiuchina, Parra, Bavota, Haiduc — *Are Bug Reports Enough for Text Retrieval-Based Bug Localization?* ICSME 2018 | Lexical reachability (§4.1) and code-blind baseline (§4.3) | **High** |

Also noted, lower severity: Kim & Lee, EMSE 2021 (dataset trustworthiness) — see §4.

---

## 1. Kochhar, Tian & Lo, ASE 2014 — **Critical**

**Full citation.** Pavneet Singh Kochhar, Yuan Tian, David Lo. "Potential Biases in Bug
Localization: Do They Matter?" *ASE 2014*, doi:10.1145/2642937.2642997.

**Why it matters.** From their abstract, verbatim: *"bug reports might already explicitly specify
the buggy program files and for these reports bug localization techniques are not needed."*

That is our §3, stated in 2014. They name the phenomenon **"already localized reports"** and study
it as one of three biases (alongside misclassified reports and incorrect ground truth) that
threaten the validity of IR-based bug localization evaluation.

**The reviewer's reaction if omitted.** This is the single most dangerous omission in the paper.
Our abstract leads with leakage inflation as though it is a new observation about FL benchmarks.
A reviewer who knows this paper — and anyone who reviews IR-BL work knows it, it is a
foundational validity paper from David Lo's group — will read our framing as either ignorance of
the subfield or, worse, as an appropriation of a known result. Reviewers forgive gaps in novelty;
they do not forgive the appearance of reinventing a cited-hundreds-of-times paper in silence.

**Does it change the novelty claim? Yes — it narrows it, and the narrowed version must be stated
explicitly.** What remains genuinely ours after Kochhar:

- Kochhar studied **Java projects** with **classical IR techniques** (2014). We study **kernel-scale
  C** with **LLM agents** (2026). The question "does this bias persist for agents that read code
  and reason?" was open — an agent could plausibly have been immune, since it does not rely on
  surface lexical matching. We show it is not immune, and that the gap is *larger* (53.9pp).
- Kochhar removed biased reports and re-measured. We go further mechanistically: leakage is not
  just a subset to be excluded but a **continuum** (lexical reachability, §4.1), and we show
  agents' success tracks that continuum while their picks do not come from it (§4.2).
- Our quantification spans **16 published system configurations** with Holm correction,
  permutation tests, and negative controls — a stronger statistical treatment than the original.

**Where to cite.** Three places, non-negotiable:
1. **Abstract** — one clause acknowledging the bias is known for classical IR-BL, positioning our
   contribution as the agent-era and kernel-scale replication plus mechanism.
2. **§3 opening**, before presenting the 89.0/35.1 result. The result should be introduced as
   *"we ask whether Kochhar et al.'s already-localized-report bias persists for LLM agents"* —
   which is a strong, honest framing that makes the finding *more* interesting, not less.
3. **§8 Related work**, under a new "Benchmark validity in IR-BL" heading, alongside CoHiKer.

**Framing advice.** Do not bury this. Leading with *"a bias identified for classical IR in 2014
persists — and widens — for LLM agents in 2026"* is a better paper than *"we found a bias."* The
first is a result about the field's trajectory; the second is a claim a reviewer can falsify with
one citation.

---

## 2. Ye, Bunescu & Liu, FSE 2014 — **High**

**Full citation.** Xin Ye, Razvan Bunescu, Chang Liu. "Learning to Rank Relevant Files for Bug
Reports Using Domain Knowledge." *FSE 2014*. Extended as "Mapping Bug Reports to Relevant Files:
A Ranking Model, a Fine-Grained Benchmark, and Feature Evaluation," *TSE 2016*.

**Why it matters.** Their learning-to-rank model fuses lexical similarity with, among other
features, **bug-fixing recency** and **bug-fixing frequency** — features derived from the project's
change history — and evaluates the contribution of each. That is *history as a prior, fused with
lexical retrieval, with an ablation of which components matter.* Structurally, that is our §5.

Our related-work section currently cites Sisman & Kak (2012), BugLocator (2012) and AmaLgam (2014)
as the history-based lineage. Ye et al. is at least as close as AmaLgam and arguably closer,
because AmaLgam composes history with *similar reports and structure*, whereas Ye et al. does the
thing we do: **treat history as a scoring signal and combine it with lexical retrieval.** The TSE
2016 extension's feature-evaluation section is the direct ancestor of our §5.5 ablation.

**The reviewer's reaction if omitted.** "The authors position their historical prior against
AmaLgam but omit Ye et al., which fuses bug-fixing history with lexical similarity and ablates the
features. The claimed novelty of 'fusing a historical prior with retrieval' is not novel."

**Does it change the novelty claim? It sharpens what is left.** Our defensible remainder:
- Ye et al. fuse history with **classical IR**; we fuse with **LLM-agent output**, and we show the
  fusion *rule* matters (equal-weight RRF actively harms a strong agent; cascade does not).
- Ye et al. have no **temporal-safety protocol** of the kind we impose. Our §6 result — removing
  the cutoff makes performance *worse* — is a contribution about evaluation hygiene, not ranking.
- Our history signal is **term→file co-occurrence from commit messages**, not recency/frequency
  counts. That is a different signal, and our ablation shows IDF weighting is what carries it.

**Where to cite.**
- **§5 opening**, in the sentence that currently concedes prior art. Change "history-based BL is
  not new (Sisman & Kak; BugLocator; AmaLgam)" to include Ye et al. explicitly as the
  learning-to-rank fusion precedent.
- **§5.5**, when introducing the ablation — acknowledge the TSE 2016 feature evaluation as
  precedent for the methodology.
- **§8 Related work**, History-based BL line.

---

## 3. Mills et al., ICSME 2018 — **High**

**Full citation.** Chris Mills, Jevgenija Pantiuchina, Esteban Parra, Gabriele Bavota, Sonia
Haiduc. "Are Bug Reports Enough for Text Retrieval-Based Bug Localization?" *ICSME 2018.*
**IEEE TCSE Distinguished Paper Award.**

**Why it matters.** Their finding: text-retrieval BL performs poorly when the full bug report is
used as a query, **particularly when "localization hints" are absent** — and there exists a
near-optimal query within the report's own vocabulary that performs far better.

"Localization hints" is their term for what we call the **lexical bridge**. Their result is the
direct precedent for our §4.1 (success degrades as the true file becomes lexically unreachable)
and bears on §4.3 (a code-blind, report-only localizer recovers 43–62% of agent accuracy — i.e.
much of the signal is in the report's vocabulary, which is precisely their point).

**The reviewer's reaction if omitted.** "The authors' 'lexical reachability' is Mills et al.'s
'localization hints,' renamed. Their §4.3 also re-derives the observation that the report
vocabulary alone carries much of the signal." That reads as a terminology-level contribution,
which is fatal for a paper whose best idea lives in §4.

**Does it change the novelty claim? Partially — and it demands we defend our terminology.** What
survives:
- Mills et al. ask whether a *better query* exists inside the report. We ask a different question:
  **does the agent exploit the bridge at all?** Our §4.2 answer — median lexical rank 46, so
  agents depend on reachability without performing lexical retrieval — has no counterpart in their
  work and remains, in my assessment, the paper's most original finding.
- They operate on classical TR-based BL over Java; we operate on agents over the kernel.
- We stratify a *published leaderboard* by reachability; they do not.

**Where to cite.** §4.1, at the definition of lexical reachability — and you should explicitly
say the construct corresponds to their "localization hints." Adopting their terminology, or at
minimum acknowledging the mapping, converts a plagiarism-adjacent risk into evidence of
scholarship. Also §4.3 and §8.

---

## 4. Lower severity, worth one line

**Kim & Lee, EMSE 2021** — "Are datasets for information retrieval-based bug localization
techniques trustworthy?" Surveyed 50 studies and 41,754 bug reports; found ~18.6% of reports
linked to non-buggy files as ground truth. Relevant to our §6 threat about ground-truth quality
(the fix commit may touch files that do not contain the fault). One citation in §6 is sufficient.
It does not threaten novelty; omitting it is a completeness gap, not an attribution problem.

**Not recommended for inclusion** (fails the bar despite surface relevance): query-reformulation
work (Rahman & Roy; Haiduc et al.), RLocator, D&C, DigBug, and the various IRBL surveys. These are
adjacent method papers; none overlap a claim we make, and padding related work with them will read
as citation-stuffing.

---

## 5. What this does to the paper's position

The three omissions share a pattern worth naming: **every one is from the classical IR-based bug
localization literature, and all three precede the LLM era.** The project's reading has been
thorough on kernel FL and on LLM agents, and thin on the 2012–2018 IR-BL foundations that our
diagnosis half actually sits on.

That is the specific failure mode a senior SE reviewer is most likely to catch, because that
literature is their formative reading.

**The good news, and I want to be precise rather than reassuring:** none of these invalidate a
result. Every number in the paper stands. What they do is **compress the novelty envelope** of
the diagnosis half from "we discovered that benchmarks leak and lexical reachability governs
success" to "**we show that two biases known for classical IR-BL persist, and widen, for LLM
agents at kernel scale — and we identify a mechanism (agents depend on the lexical bridge without
using it) that has no precedent.**"

The second framing is narrower. It is also more defensible, more interesting to a reviewer who
knows the field, and — critically — it is the framing you can survive cross-examination on.

**My recommendation:** cite all three prominently and rewrite the abstract and §3–§4 openings
around the "persists and widens in the agent era" framing before writing anything else. This is a
framing change, not an experiment, and it is the highest-value hour of work remaining on this
paper.

---

## Sources

- Kochhar, Tian, Lo — *Potential Biases in Bug Localization: Do They Matter?*, ASE 2014: https://dl.acm.org/doi/10.1145/2642937.2642997 · PDF: http://www.mysmu.edu/faculty/davidlo/papers/ase14-bias.pdf
- Ye, Bunescu, Liu — *Learning to Rank Relevant Files for Bug Reports Using Domain Knowledge*, FSE 2014: https://www.semanticscholar.org/paper/c50761807f96df2d694839c94f331831d66a4f0a · TSE 2016 extension: https://www.semanticscholar.org/paper/ec038a483fa933dbfd9670ccb0b42ddbcec19904
- Mills, Pantiuchina, Parra, Bavota, Haiduc — *Are Bug Reports Enough for Text Retrieval-Based Bug Localization?*, ICSME 2018: https://www.cs.fsu.edu/~serene/wp-content/uploads/2018/07/PID5473225.pdf
- Kim & Lee — *Are datasets for IR-based bug localization techniques trustworthy?*, EMSE 2021: https://link.springer.com/article/10.1007/s10664-021-09946-8
