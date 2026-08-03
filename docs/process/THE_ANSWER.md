# Where The Gap Actually Is
*Three hypotheses tested and killed today. What survived is the paper.*

---

## What I tested and what died

| Hypothesis | Verdict |
|---|---|
| Agents under-use the crash signal | ❌ dead — crash heuristic scores 0% |
| Bug-report quality / localizability prediction is open | ❌ occupied — Chaparro ICSE'17, missing-info detection |
| Agent routing / abstention is open | ❌ occupied — CodeRescue (Jul 2026), LLM cascades |
| **Agents are "retrieval in disguise"** | ❌ **dead — see below** |
| Artifacts / code-blind baseline | 🟡 alive, 43–62% recovery, but modest |
| **Lexical reachability determines difficulty** | ✅ **alive and strong** |

### The retrieval-in-disguise hypothesis died — informatively

I predicted agents were doing lexical matching with extra steps. If so, their chosen file should sit near the top of a path-only lexical ranking. It doesn't:

| System | Agent's pick in lexical top-10 | Median lexical rank of pick |
|---|---|---|
| SWE-Agent | 36.2% | 46 |
| Agentless | 34.8% | 52 |
| AutoCodeRover | 24.8% | 111 |

Even their **wrong** answers are mostly outside the lexical top-10 (20–33%). **Agents are genuinely doing something other than path-lexical retrieval.** Good — that's a real negative result, and it kills the cheap cynical story.

---

## ✅ THE FINDING THAT SURVIVED — and it's the strongest thing we have

**Agent success is governed by whether the answer is lexically reachable from the report — even though agents don't use the lexical ranking.**

For each bug, rank all 55,054 files by report-vs-path lexical similarity, and record where the *true* file lands. Then measure agent accuracy in each band:

| Lexical reachability of the true file | n | SWE-Agent R@1 |
|---|---|---|
| in lexical top-10 | 21 | **42.9%** |
| rank 11–1000 | 56 | **21.4%** |
| rank > 1000 | 40 | **12.5%** |

A clean monotone gradient — **3.4× accuracy difference** across bands.

And the reachability distribution itself is brutal (clean bugs):

| True file within lexical… | share |
|---|---|
| top-1 | 5.1% |
| top-10 | 17.9% |
| top-100 | 32.5% |
| top-1000 | 65.8% |
| **rank > 1000** | **34.2%** |

### Why this combination is genuinely interesting

Put the two together and you get a **non-obvious, testable claim about mechanism**:

> Agents do **not** select the lexically top-ranked files (median rank 46), yet they succeed almost exclusively where a lexical connection between report and answer **exists**. Lexical reachability is a *precondition* for agent success without being the agent's *mechanism*.

That is a real scientific statement about what determines difficulty in this task, and it is not something the method papers report. It also explains our other results: leakage is the extreme case of reachability (rank 1), and the code-blind baseline recovers 43–62% because it exploits the same precondition by a different route.

---

## THE PAPER

**Title:** *What Determines Whether an LLM Agent Can Localize a Kernel Bug?*

An empirical characterization of difficulty, with five converging measurements, all on published predictions of 16 system configurations:

1. **Leakage** — reports naming the file: 89.0% vs 35.1% (Holm-corrected, balance-checked, negative-controlled)
2. **Lexical reachability gradient** — 42.9% / 21.4% / 12.5% across bands; 34% of clean bugs have the answer beyond lexical rank 1000
3. **Mechanism negative** — agents are *not* doing lexical retrieval (median pick rank 46), yet depend on lexical reachability
4. **Conditional failure** — even inside the correct subsystem, SOTA picks the wrong file 46–60% of the time
5. **Code-blind baseline** — 43–62% of agent accuracy recoverable without reading any source

Plus: base-rate correction methodology and released tooling.

**The thesis:** reported progress in kernel FL is largely progress on the *reachable* subset. On the third of bugs with no lexical bridge from report to answer, systems are near-floor — and no current method addresses that regime.

---

## HONEST ASSESSMENT — read this part carefully

**Is this novel?** The *individual* pieces are modest. The *combination and the mechanism claim* are, as far as I can find, unclaimed. This is an **empirical characterization paper**, in the genre of "what are these systems actually doing." Those papers get published and cited when the measurements are careful — and ours are unusually careful.

**Is it a breakthrough?** No. I've now proposed and killed four "breakthrough" candidates in one session, three because someone published first or the field already occupies the space. That pattern is information: **kernel FL is a mature, crowded subfield, and a solo undergrad on a 4-month clock is not going to produce a paradigm shift in it.** Anyone who tells you otherwise is not being straight with you.

**What this realistically is:** a strong workshop paper, with a real shot at a conference short/empirical track if the cross-benchmark half lands. That is a genuinely good outcome for a capstone, and it is *far* above the median.

**The thing that would most increase novelty from here** is not another analysis — it's **attacking the unreachable regime with a method**. That's Track 2, and it's now precisely targeted: build a localizer for bugs where no lexical bridge exists, using structure (call graphs, subsystem semantics, historical bug→file priors) rather than text overlap. If it moves the >1000-rank band from 12.5% to even 20%, that is a *method contribution on the regime everyone fails at*, and it converts this from an analysis paper into an analysis-plus-method paper.

**My recommendation:** lock the analysis (it's done and verified), and spend everything remaining on the unreachable regime.

---

## What I need from you

1. **Per-version kernel sources** — 136/250 bugs is the single biggest weakness in every number above. This is a download.
2. **A decision:** lock the analysis and go all-in on the unreachable-regime method, or keep broadening the analysis?

I'd choose the method. The analysis is at diminishing returns; the method is where the remaining novelty is.
