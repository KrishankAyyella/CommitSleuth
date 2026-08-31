# Honest Assessment: CoHiKer Has Published Our Core Finding

*Read this before the next meeting. It changes the plan.*

---

## 1. What CoHiKer is

**CoHiKer** (Tianjin University, 2026) is a **method** paper — it builds a better kernel fault localizer. Two ideas:

1. **Contrastive reasoning** — take a failing test case, mutate it until it passes, and have an LLM reason about *what changed*. The difference reveals the root cause. (Requires a runnable reproducer.)
2. **Hierarchical context analysis** — narrow file → method in stages, using crash reports, syscall meanings, and file dependencies, instead of dumping all the code into the model.

Evaluated on **210 bugs** extended from kGym (syzbot-derived). Beats prior work; uses 8.8–28.9× fewer tokens.

---

## 2. The problem: their Table 4 is our result

They split their dataset into bugs whose report **mentions** the faulty file (MN) and bugs where it **doesn't** (UN), then report both:

| Group | Technique | **Top-1** |
|---|---|---|
| **All bugs** | Agentless | 52.86% |
| | LinuxFL+ | 43.60% |
| | CoHiKer | 55.24% |
| **Report NAMES the file (MN)** | Agentless | **68.52%** |
| | CoHiKer | **69.75%** |
| **Report does NOT (UN)** | Agentless | **0.00%** |
| | LinuxFL+ | 4.08% |
| | CoHiKer | **6.12%** |

And they state the interpretation explicitly:

> *"Notably, Agentless fails completely in Top@1 due to its **reliance on surface-level report-code correlations**, which fails without explicit mentions."*

**That is our finding, published, with a more dramatic version of it.** Ours: 88.8% vs 36.7%. Theirs: 68.52% vs **0%**.

## 3. What this means for our project — plainly

Our headline — *"systems score far higher on bugs whose report names the answer"* — is **no longer a novel discovery**. Presenting it as one would be rejected by any reviewer who has read this paper.

What we still hold, honestly:

| What we have | Honest status |
|---|---|
| Same finding on **LinuxFLBench** (they used kGym) | **Replication in a new setting** — real value, but not discovery |
| An **automatic leakage detector** with measured precision (89.5%) | They hand-labelled. Ours is a **reusable tool** — small but genuine contribution |
| **Within-subsystem confound control** | They didn't do this. Methodological rigor, minor novelty |
| 16 system configurations audited | Breadth, not novelty |

**Verdict: what we have now is a solid replication-and-extension, not a discovery paper.** That is publishable at a workshop, but it is below the bar you set.

---

## 4. The good news — they revealed where the real problem is

Look again at the UN row. When the report does **not** name the file, the **best system in the world gets 6.12% Top-1.** Agentless gets **zero**.

> **Kernel fault localization, in the honest setting, is essentially unsolved.**

CoHiKer measured this and moved on — their paper is about their method's average win. Nobody has asked the obvious follow-up:

**Why do these systems fail on the 94% of the problem that isn't leaked, and what would it actually take to fix it?**

That question is wide open, and it is a *better* project than the one we had.

---

## 5. The upgraded project

**Title (working):** *Kernel Fault Localization Is Unsolved: Characterizing the No-Leakage Regime*

**Contributions:**

1. **Cross-benchmark replication.** Show the leakage effect on **LinuxFLBench** (done) *and* kGym (CoHiKer's data is public). Establishes it as a property of the task, not one dataset. Also: our 16-system audit is broader than theirs.
2. **A reusable leakage detector.** Automatic, precision-validated (89.5%), released as a tool so any future benchmark can be screened without hand-labelling.
3. **Contamination analysis — completely untouched by CoHiKer.** LinuxFLBench bugs are from 2003–2011 and sit inside every model's training data. Do systems do better on memorized bugs? Nobody has checked.
4. **The core new contribution — a failure taxonomy of the no-leak regime.** Take the bugs where every system fails and categorize *what kind of reasoning was actually required*: cross-subsystem causality, timing/race, hardware-specific behaviour, missing runtime state. This turns "systems get 6%" into "here is precisely what they cannot do."
5. **Implication.** Reported progress is dominated by the leaked subset; on the honest subset the field is near zero and the ranking between methods is unstable.

**Why this survives CoHiKer:** they showed *that* systems fail without mentions. We explain *why*, across benchmarks, with contamination controlled, and we release the tooling. That is a different paper and it cites theirs as motivation.

---

## 6. Recalibrated expectations (honest)

- **Publishable?** Yes — workshop paper is realistic; short conference paper is possible if the failure taxonomy is strong.
- **Is it the "breakthrough" you wanted?** No. That option effectively closed when CoHiKer published this month. Chasing it now means competing with a full lab that has runnable-reproducer infrastructure.
- **Does it still help admissions?** **Yes, and more than you'd think** — but for a different reason than you assumed. What committees actually read is *research judgment*. Your record now shows: you found your own evaluation was invalid and fixed it; you found and retracted your own inflated claim; you hand-verified labels rather than trusting a script; you ran confound controls; and when a competing paper appeared you read it and honestly reassessed your novelty instead of ignoring it. **That is exactly what a research-capable student looks like.** A perfect-sounding project with none of that scar tissue is less convincing.

**What to say if asked in an interview:** *"Midway through, a paper published our core observation. I reassessed, found the open question they'd left behind, and repositioned. The final contribution is X."* That answer is better than never having been scooped.

---

## 7. What to tell your professor

> *"A paper published this month has the same core observation I found — that systems do far better when the bug report names the faulty file. They report it as a sub-analysis on a different benchmark. So I've repositioned: my finding is now a cross-benchmark replication plus a reusable detection tool, and the new contribution is explaining **why** systems fail when the report doesn't name the file — where even their best system gets 6% top-1. That's the open problem they left."*

Then ask her: *is that repositioning sound, and is it enough for a workshop submission?*
