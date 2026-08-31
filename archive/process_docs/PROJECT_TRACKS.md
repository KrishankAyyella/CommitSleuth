# The Project, Split Into Two Tracks

**We are doing both.** Track 1 guarantees you have a paper. Track 2 is the shot at something bigger. Track 1 also *tells us where to aim* Track 2 — so it genuinely goes first.

| | Track 1 — THE MEASUREMENT STUDY | Track 2 — THE METHOD |
|---|---|---|
| Role | Floor (safety) | Ceiling (ambition) |
| Risk | Low — mostly built | High — may fail |
| Question | *Are we measuring kernel FL correctly?* | *Can we beat the state of the art where it's weakest?* |
| Deliverable | Paper sections 1–4 + released tool | Paper sections 5–6 |
| If it fails | Can't really — results already exist | Track 1 still ships |
| Timeline | Aug → mid-Sep | mid-Sep → Oct |

---

# TRACK 1 — THE MEASUREMENT STUDY *(floor)*

**Claim:** the two kernel FL benchmarks measure different tasks, and conclusions drawn on one do not transfer. Reported accuracy is inflated by answer leakage, and by different amounts in each.

**Why it's novel:** CoHiKer showed leakage on kGym. We show it on LinuxFLBench *and* compare the two populations. **Nobody has compared them.** The comparison reframes published claims — e.g. CoHiKer's "agents fail completely (0%) without mentions" is a *syzbot* statement; on Bugzilla bugs agents reach 34–45% with no mention.

### Sub-parts

**1.1 — Leakage audit (LinuxFLBench)** ✅ DONE
88.8% vs 36.7% across 16 systems; human-verified labels; detector precision 89.5%; within-subsystem confound control.

**1.2 — Leakage audit (kGym)** ⏳ *blocked on data*
Replicate on CoHiKer's benchmark. Establishes the effect isn't dataset-specific.

**1.3 — Population comparison** ⏳ *the novel core*
Bugzilla vs syzbot: which signals work where, why the crash site predicts in one and not the other, why agents score 35–45% vs 0–6%.

**1.4 — Contamination analysis** ⏳ *untouched by anyone*
LinuxFLBench bugs are 2003–2011 and sit inside every model's training data. Do systems do better on older/more-discussed bugs?

**1.5 — The leakage detector tool** ⏳
Package as a small released utility so any benchmark can be screened without hand-labelling. This is the reusable artifact.

### Kill criteria
None — the results exist. Worst case it's a shorter paper.

---

# TRACK 2 — THE METHOD *(ceiling)*

**Goal:** beat the published state of the art on the regime where it's weakest, using only text (no runnable reproducer — CoHiKer's requirement, met by only ~25% of bugs).

**Target is chosen by Track 1**, not guessed. That's the point of doing 1.3 first.

### Sub-parts

**2.1 — Headroom analysis** ⏳ *cheap, do first*
We hold predictions from 3+ agents. Do they fail on the *same* bugs or different ones? If errors are uncorrelated, an oracle picking the best per bug scores far higher — that number *is* the available headroom, and it motivates a combiner. Costs nothing; data already in hand.

**2.2 — Signal inventory** ⏳
For bugs everyone gets wrong, what information would have been needed? Categorize: cross-subsystem causality, timing/race, hardware-specific, missing runtime state. Produces a failure taxonomy even if no method works.

**2.3 — Candidate methods** ⏳ *pick 2, test cheap*
- **Historical priors** — mine kernel git history for (symptom → fix location) pairs; learn where bugs described *this way* usually live.
- **Nearest-neighbour retrieval** — "this report resembles bug X, fixed in subsystem Y."
- **Two-stage decomposition** — predict subsystem first, then file within it.
- ~~Crash-site heuristic~~ ❌ **tested, failed (0% Top-1)**

**2.4 — Evaluation** ⏳
Against published baselines on the leak-controlled subset, with CIs.

### Kill criteria
If no candidate beats baselines by mid-October, **stop** and convert 2.1+2.2 into a failure-characterization section of Track 1. That is still publishable — nobody has explained why systems fail here.

---

# CHECKLISTS

## ✅ Track 1 — Krishank
- [ ] **Download kGym dataset** (CoHiKer's base; KGym NeurIPS 2024 repo / arXiv 2407.02680) — **blocks 1.2 and 1.3, the novel core**
- [ ] **Download per-version kernel sources** (Drive link in `data/LinuxFLBench/README.md`)
- [ ] Fill `CHECK_THIS_ROUND2.csv` (30 bugs, ~30 min) — measures detector *recall*
- [ ] Read CoHiKer §4.1.1 + Table 4 properly
- [ ] Stop quoting "94%" — use "crash rarely points at the fixed file (n=15)"
- [ ] Delete the leaked Gemini key

## ✅ Track 1 — Me
- [x] Leakage audit + human-verified re-scoring
- [x] Confound controls (length, subsystem, within-subsystem)
- [x] Recheck the 94% claim
- [ ] Contamination analysis (1.4) — **starting now, unblocked**
- [ ] kGym replication (1.2) — *waiting on data*
- [ ] Population comparison (1.3) — *waiting on data*
- [ ] Package the detector tool (1.5)

## ✅ Track 2 — Me
- [ ] Headroom / oracle-combination analysis (2.1) — **unblocked, doing after 1.4**
- [ ] Failure taxonomy sample (2.2)
- [ ] Prototype 2 candidate methods (2.3)

## ✅ Track 2 — Krishank
- [ ] Help label the failure taxonomy (2.2) — ~30 bugs, needs your judgement
- [ ] Decide GPU/API budget if a method needs training

## ✅ For Prof. Bollavarapu
- [ ] Confirm the **two-track split** is sound supervision-wise
- [ ] Sanity-check the **population-comparison claim** (1.3) — is "different benchmarks measure different tasks" a fair conclusion?
- [ ] Advise on **venue**: workshop (LLM4Code / DL4C) vs conference short paper
- [ ] Agree the **mid-October kill date** for Track 2
- [ ] Confirm co-authorship + recommendation letter (applications due Dec 2026)

---

# TIMELINE

| When | Track 1 | Track 2 |
|---|---|---|
| **Aug** | 1.2–1.4 (kGym, population, contamination) | 2.1 headroom analysis |
| **Sep** | 1.5 tool + write up | 2.2–2.3 taxonomy + prototypes |
| **mid-Oct** | — | **KILL DATE** — ship or fold into Track 1 |
| **Nov** | Paper draft → arXiv → workshop submission | |
| **Dec** | MS applications citing the preprint | |

---

# WHAT TO SAY IN ONE LINE

> *"Track 1 asks whether the field is measuring kernel bug localization correctly — I've shown reported accuracy is inflated by answer leakage, and that two standard benchmarks actually measure different tasks. Track 2 uses that to target the regime where systems are weakest. Track 1 guarantees a paper; Track 2 is the upside."*
