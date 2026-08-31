# Review

**Paper:** What Do LLM Agents Actually Localize in the Linux Kernel? Classical
Bug-Localization Biases at Kernel Scale, and a Temporally-Safe Historical Prior

**Venue assumed:** ICSE / FSE / ASE technical track
**Reviewer role:** simulated anonymous PC member, written adversarially

---

## Summary

The paper re-analyses the released per-bug predictions of 16 published system
configurations on LinuxFLBench, a 250-bug Linux kernel fault-localization
benchmark. It reports that two validity problems established for classical
IR-based bug localization persist for LLM agents: reports that name their own
fix file inflate accuracy (89.0% vs 35.1% top-1, a 53.9-point gap), and on the
remaining reports accuracy is governed by whether the target file is lexically
reachable from the report (42.9% → 12.5% across three bands, with 34.2% of bugs
in the unreachable band). It then reports a dissociation: agents depend on
reachability but their selections sit at median lexical rank 46–111, so they are
not performing lexical retrieval. Motivated by this, the authors mine 874,211
kernel commits into a term-to-file historical prior, evaluate it under a strict
temporal cutoff, and fuse it with agent output by a cascade that cannot reduce
top-1. Top-10 recall improves by 10.3–15.4 points for three of four systems; the
fourth (the published SOTA) improves by 2.6 points with a confidence interval
touching zero, which the authors explicitly decline to call significant.

## Strengths

**S1. The measurement discipline is unusually good for this subfield.** Paired
bootstrap intervals throughout, Holm–Bonferroni correction across agent
families, a permutation test, and — most persuasively — 200 random splits used
as a negative control, with the observed effect exceeding every one. Many papers
in this space report point estimates only.

**S2. The lower-bound argument for the leakage detector is elegant and
correct.** Detector recall is unmeasured, which would normally be fatal to the
headline number. The authors observe that a missed leak lands in the clean group
and, since leaked bugs are easy, raises the clean mean and *shrinks* the gap.
The 53.9-point figure is therefore a lower bound. This converts an unmeasured
quantity into a directional guarantee, and the six-definition strictness sweep
confirms the predicted monotonicity. I would have asked for exhaustive labelling
of all 250 reports; this argument makes that unnecessary.

**S3. The dissociation (§5.2) is the paper's best idea.** That agent success
tracks lexical reachability while agent selections sit at median rank 46–111 in
that same ranking is a genuinely interesting negative constraint. It explains
why the field's reasoning-focused improvements have limited reach on the hard
third of bugs, and it motivates the method non-arbitrarily. I have not seen this
reported elsewhere.

**S4. The method's design constraints follow from the diagnosis rather than from
convenience.** Temporal safety is required because the fix commit is in the
mined history; the cascade is required because §5.2 shows agents do something
the prior cannot replicate. The negative result in §7.2 — equal-weight RRF
actively harms the strongest system — pre-empts the obvious reviewer experiment
and justifies the cascade empirically as well as structurally.

**S5. Honest reporting of the weak result.** The SOTA gain is borderline and is
labelled as such in the abstract, the table, the results text, and the threats
section. Papers that round this up are common; this one does not.

**S6. The artifact is strong.** Independent re-implementation reproducing four
published anchors with 24 assertions, a candidate-set assertion that aborts on a
mismatched kernel checkout, and no dependency on GPUs, API keys, or reproducers.

## Weaknesses

**W1. Single benchmark.** Every result derives from LinuxFLBench. The diagnosis
half is defensible on these grounds — it is explicitly an audit of one
benchmark — but the method half implicitly claims a general mechanism
("history supplies an entry point where lexical reachability fails") while
demonstrating it on one codebase with one commit culture. The kernel's commit
subject discipline is unusually strong, and §7.4 concedes the method depends on
it. This is the objection I would press hardest.

**W2. Sample size limits the subgroup analyses.** 136 evaluable bugs, 117 clean,
47 held out. The authors report intervals and decline to interpret the `arch`
subgroup (n=7), which is correct. But the per-subsystem generalization claim
rests on three subgroups, and the held-out hyperparameter result rests on 6 bugs
helped and 0 harmed. That is a sign test on six observations.

**W3. Two of four findings are replications.** The authors say so plainly, which
I credit. It nonetheless means the novel content is §5.2 (the dissociation) and
§6–§7 (a 2014-vintage technique applied to a new domain). For a technical track
this is on the thin side; the paper's value is more empirical than
methodological.

**W4. The recall/precision asymmetry limits practical impact.** Top-1 is
unchanged on the strongest system. §7.5 explains why (the prior is coarse), and
the explanation is convincing, but the paper does not demonstrate that improved
top-10 recall converts into a downstream benefit. Given that the introduction
motivates localization by its effect on repair, a reader may reasonably ask
whether a better top-10 list actually improves repair rates.

**W5. Band populations are inconsistent between two tables.** Table 2
(reachability) reports band shares of 17.9/47.9/34.2%, which over 117 clean bugs
implies 21/56/40 bugs. Table 5 (complementarity) reports 18/56/43 for what is
described as the same partition by lexical rank. The middle band agrees; the
outer bands do not. Either two different lexical rankings are in use, or one
table's boundaries differ. Neither claim is invalidated, but a paper whose
thesis is measurement rigour should not contain two tables that disagree about
how many bugs are in a band. **This requires a clarifying sentence or a
correction before publication.**

**W6. Minor: the standalone retriever result is under-defended.** §7.3 concedes
that its content-lexical component is not temporally safe because the kernel
tree post-dates most bugs. The authors correctly quarantine this result from
their main claims, but then still use it in the conclusion ("a retriever built
from these signals with no model in the loop matches one agent's top-10 recall").
If the component is not temporally safe, the conclusion should either drop the
claim or restrict it to the safe components.

## Novelty

Moderate. The leakage and reachability findings are replications, honestly
labelled, whose contribution is the transfer to LLM agents at kernel scale and
the larger observed effect. The dissociation appears novel and is the paper's
strongest claim to originality. The historical prior is a 2014 technique
(AmaLgam, Ye et al.) applied to a new domain and fused with a new partner; the
temporal-safety protocol is a genuine methodological contribution in that it is
required by this setting and absent from the classical work. The paper does not
overclaim on any of these points, which is rarer than it should be.

## Technical Soundness

High, with the exception of W5. The statistical treatment is careful and the
validation anchor is convincing. The lower-bound argument is correct. The
hyperparameter protocol (temporal split, selection on the earlier 60%) is the
right design and is stated as such rather than as a defence. I checked the
arithmetic of the headline claims and found them internally consistent apart
from the band-population discrepancy.

## Significance

Moderate to high for the benchmark-validity community, moderate for the kernel
FL community. The practical recommendation — stratify by leakage and
reachability before comparing systems — is cheap, actionable, and supported.
The method's significance is limited by W4.

## Presentation

Very good. Related work precedes the study, which is the right choice given that
two findings are replications. Tables use booktabs and are legible; figures are
grayscale and self-contained; captions carry enough information to be read
independently. The prose is compact and free of padding. Section 9's discussion
of what the leaderboard measures is the clearest statement of the paper's thesis
and might be promoted earlier.

## Questions for the Authors

1. **Table 2 versus Table 5:** why do the reachability bands imply 21/56/40 bugs
   while the complementarity bands are 18/56/43? Are two different lexical
   rankings in use?
2. Does the improved top-10 recall translate into any measurable downstream
   benefit, for example in a repair pipeline of the kind cited in §1?
3. §7.4 shows the method depends on the kernel's commit-subject discipline. What
   is your expectation for a project with terser subjects and more informative
   bodies, and what evidence supports it?
4. The held-out hyperparameter result rests on 6 bugs helped and 0 harmed. How
   sensitive is the selected cap to the 60/40 split point?
5. §7.3 concedes the content-lexical index is not temporally safe. Does the
   standalone retriever claim survive if that component is removed?

## Overall Recommendation

**Weak accept / minor revision.** The paper is careful, honest, and well
presented, and its diagnostic contribution is worth publishing. The novelty is
moderate and the method's impact is limited to recall, but the authors claim no
more than they demonstrate. W5 must be resolved before publication; W6 requires
one sentence. W1–W4 are limitations to be stated, not defects to be fixed, and
the paper already states them.

For a workshop or MSR-style venue I would recommend accept. For a top-tier
technical track this sits near the boundary, and my recommendation would depend
on the strength of the submission pool.

## Confidence

**4 / 5.** I know the IR-based bug localization literature well and verified the
positioning against Kochhar et al., Mills et al., Ye et al., and AmaLgam. I did
not execute the artifact, and my assessment of the statistical claims relies on
the reported procedures rather than re-analysis.
