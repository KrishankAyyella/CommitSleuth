# The Direction: Artifacts Analysis for Fault Localization

*Literature-checked before claiming novelty. Result computed, not projected.*

---

## THE FRAMING

In NLP there is a classic, heavily-cited paper — **Annotation Artifacts in Natural Language Inference** (Gururangan et al., 2018). Its move: build a model that is *structurally incapable* of the task (predict the label from the hypothesis alone, never seeing the premise), and show it still scores far above chance. Conclusion: much of the benchmark is solvable without doing the thing the benchmark claims to measure. It reframed a subfield.

**Nobody has done this for fault localization.** I searched: the FL space is full of *method* papers (LocAgent, BLAgent, GenLoc, CoHiKer, Reformulate-Retrieve-Localize) and empty of artifact analyses.

**So: build a code-blind fault localizer.** A system that never reads a single line of kernel source — only the report text against *file path strings*, plus dataset priors learned by cross-validation. Then ask how much of GPT-4o-agent accuracy it recovers.

---

## THE RESULT (measured, 5-fold CV, ranking over all 55,054 kernel files)

| | Code-blind | SWE-Agent | Recovered |
|---|---|---|---|
| R@1, all bugs | 13.2% | 30.9% | **42.9%** |
| R@10, all bugs | 32.4% | 52.9% | **61.1%** |
| R@1, clean bugs | 13.7% | 22.2% | **61.5%** |

> **A model that never reads source code recovers 43–62% of state-of-the-art kernel fault-localization accuracy.**

Also note the leakage signature inside the baseline itself: on leaked bugs it reaches **63.2% R@10** vs **27.4%** on clean ones — the artifact is visible even to a code-blind model.

### Honest reading

This is **not** "a trivial baseline beats GPT-4o." The agents genuinely add value — they roughly double R@1. The claim is narrower and defensible: *a substantial minority-to-majority of reported performance does not require reading code.* That is a real, quotable, well-scoped finding.

---

## THE PAPER THIS MAKES

**Title:** *How Much of Kernel Fault Localization Requires Reading Code?*

1. **Report leakage inflates accuracy** — 89.0% vs 35.1%, 4 agent families, Holm-corrected, balance-checked, negative-controlled *(replication of CoHiKer's observation, on a second benchmark, with far more rigor)*
2. **A code-blind baseline recovers 43–62% of SOTA** — **new**; the artifacts framing applied to FL for the first time
3. **Conditional file accuracy** — even when already in the right subsystem, SOTA picks the wrong file 46–60% of the time — **new**, base-rate immune
4. **Base-rate correction as methodology** — subsystem accuracy is 72.2% *by guessing "drivers"*; the field reports uncorrected regional metrics
5. **Released artifacts** — leakage detector, code-blind baseline, evaluation protocol

**Why this is stronger than what we had:** the leakage result alone was a scooped replication. Reframed as an *artifacts analysis with a code-blind baseline*, leakage becomes one component of a bigger, unclaimed question — and the code-blind baseline is a **method contribution**, not just analysis, which fixes the "technical depth" weakness.

---

## HONEST NOVELTY CALIBRATION

- ❌ The **genre** is not novel — Gururangan et al. defined it in 2018.
- ✅ The **application to fault localization** appears genuinely unclaimed.
- ✅ The code-blind baseline, the conditional-accuracy metric, and the base-rate correction are each new *in this setting*.
- ⚠️ Expect the reviewer question: *"isn't this just the NLI artifacts paper applied to code?"* — **Answer honestly: yes, and that is the contribution.** Transferring a validated methodology to a domain where it has never been applied, and finding a large effect, is a legitimate empirical contribution. Do not oversell it as a new paradigm.

**Realistic venue:** solid workshop paper; genuine shot at a short conference paper if the cross-benchmark half lands.

---

## THE ONE THING THAT WOULD MATERIALLY STRENGTHEN IT

**136 of 250 bugs.** Everything above is computed on the subset whose ground-truth files still exist in our single modern kernel tree. With the benchmark's **per-version kernel sources**, this runs on all 250 — roughly doubling statistical power and removing a survivorship-bias caveat that a reviewer will otherwise raise.

That is now the highest-value thing you can do, and it is a download, not labelling.

---

## NEXT STEPS (mine)

- [ ] Strengthen the code-blind baseline (better priors, tuned by CV) — it is an *upper bound on artifact exploitability*, so making it stronger makes the claim stronger
- [ ] Add an ablation: which artifact contributes what (path lexical / component prior / file prior)
- [ ] Re-run on all 250 once sources land
- [ ] Draft the paper around this framing
