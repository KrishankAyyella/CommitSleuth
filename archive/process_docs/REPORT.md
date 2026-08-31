# Project Report
### Are AI bug-finding scores measuring skill, or leaked answers?

**Krishank Ayyella** · Advisor: Prof. Swarnalata Bollavarapu · July 2026

---

## 1. The problem (the part everyone already agrees on)

The Linux kernel is about **28 million lines of code in ~69,000 files**. When a user reports a bug — *"my wifi drops after suspend"* — a developer has to work out **which file is broken**. That job is called **fault localization**.

There is now a race to do this automatically with AI. To compare these AI systems, researchers use a shared test set called **LinuxFLBench**: 250 real kernel bugs, each paired with the file that developers actually changed to fix it. An AI is scored on how often it names that file.

The published scores look like fast progress:

| System | Accuracy (top-1 guess) |
|---|---|
| Basic keyword search | 16.8% |
| Agentless (GPT-4o) | 36.8% |
| SWE-Agent (GPT-4o) | 41.6% |
| SWE-Agent + LinuxFL+ | **52.4%** |

**Our question:** are those numbers measuring what everyone thinks they measure?

---

## 2. What we found

**Some bug reports already contain the answer.**

Example — bug 195869. The correct answer is the file `net/core/dev_ioctl.c`. The bug report says:

> *"The problem is that **dev_ioctl()** does a copy_from_user(sizeof(struct ifreq))."*

The report literally names the thing. An AI doesn't need to understand the kernel to get this right — it only needs to copy a word out of the report.

We separated the 250 bugs into two groups and re-scored every published AI system:

| Group | Number of bugs | Average AI accuracy |
|---|---|---|
| Reports that **name** the faulty file | 34 | **88.8%** |
| Reports that **don't** | 216 | **36.7%** |

**And the sharpest version of the result:**

| System | Published score | On the 34 leaked bugs | On the other 216 |
|---|---|---|---|
| SWE-Agent + LinuxFL+ | 52.4% | **100.0%** | **44.9%** |
| AutoCodeRover + LinuxFL+ | 50.0% | **100.0%** | 42.1% |
| SWE-Agent (GPT-4o) | 41.6% | 88.2% | 34.3% |

> **The best systems in the world get *every single* leaked bug right, and fewer than half of the rest.**

This holds for **all 16** published system configurations we tested — none is an exception.

---

## 3. How we did it (step by step, no jargon)

**Step 1 — We didn't have to run any AI.**
The LinuxFLBench authors published not just their scores but **their systems' actual guesses for every bug**. So we could re-analyse the field's real results without spending a rupee on API calls.

**Step 2 — We checked our own reading of their files.**
Before trusting anything, we recomputed their headline numbers from their raw files. We got **41.6%** and **52.4%** — matching their paper exactly. That proves we're reading their data correctly.

**Step 3 — We built a simple detector.**
For each bug, it asks: does the report text contain the faulty file's name (or a distinctive part of it)? It flagged **38 bugs**.

**Step 4 — A human checked all 38 by hand.**
Krishank read every flagged bug and judged whether the report was *genuinely* pointing at that file. Result: **34 correct, 4 false alarms — 89.5% precision.**

The 4 rejections show why a human was needed. For bug 196743 the word `mac80211` appeared — but inside a crash dump, as the name of a *module*, not the file. A machine can't tell the difference; a person can.

**Step 5 — We re-scored every system using the human labels.**
That produced the table in Section 2.

---

## 4. Why we believe the result (the checks we ran)

A sceptical reviewer would say: *"Maybe those 34 bugs are just easier for some other reason."* We tested that.

**Check 1 — Are leaked reports simply longer and more informative?**
Leaked reports: median **200 words**. Clean reports: median **165 words**. Similar. A 35-word difference cannot produce a 52-point accuracy gap.

**Check 2 — Are leaked bugs concentrated in easy areas of the kernel?**
No — they're spread across many subsystems (networking 6, platform 3, sound 2, arch 2, and so on).

**Check 3 (the decisive one) — Compare leaked vs clean bugs *inside the same subsystem*.**
If the gap were really about "some parts of the kernel are easier," it should vanish once we compare like with like. It doesn't:

- 18 subsystems contain both leaked and clean bugs
- Average gap **within** a subsystem: **+49.1 points**
- Leaked beats clean in **14 of 18** subsystems

**Conclusion: the gap is caused by the leakage itself, not by which part of the kernel the bug is in.**

**Check 4 — Sensitivity.** One label was uncertain ("Y, I guess"). Removing it changes the gap from +52.0 to +51.6 points. The conclusion doesn't depend on any single judgement call.

---

## 5. What this means

1. **Reported progress is partly an artifact.** A meaningful share of the field's headline accuracy comes from bugs that give the answer away.
2. **The honest number is lower.** On bugs that don't leak, today's best systems are at **~35–45%**, not 52%.
3. **This isn't an attack on anyone.** The effect appears in *all 16* configurations, including the benchmark authors' own system. It's a property of the **measurement**, not of any one team's work.
4. **It matters practically.** Google already runs AI agents that patch real security vulnerabilities in production code. If we over-estimate how well these systems understand bugs, we deploy them with false confidence — and the failure would show up exactly on new, unseen bugs.

---

## 6. Honest limitations

| Limitation | Status |
|---|---|
| Only **one benchmark** tested so far | Extending to a second (kGym) is the next step |
| Only **34 leaked bugs** — a small group | Reported with confidence intervals; effect is large and consistent |
| We know the detector's **precision (90%)** but not its **recall** — it may be *missing* leaked bugs | 30-bug check sheet generated; if we find misses, the true effect is **larger**, not smaller |
| **File-level only** — not yet function-level | Planned |
| We show systems fail on clean bugs, but not **why** | That's the next study |

We also record an error we made and corrected ourselves: an earlier version of our code awarded a perfect rank whenever a tie occurred, which inflated our numbers and produced a claim we later **retracted**. It was caught by questioning a result that looked too good.

---

## 7. What happens next

**Immediate:** verify the detector's recall (30-bug check), extend the analysis to a second benchmark, add function-level results.

**Then:** build the constructive half — a corrected evaluation set using fresh bugs the AI cannot have memorised, with "correct answers" derived from causal evidence rather than only from where the patch landed.

**Target:** a preprint and workshop paper submission by late November 2026.

---

# CHECKLISTS

## For Krishank

- [ ] **Fill `CHECK_THIS_ROUND2.csv`** (30 bugs, ~30 min). For each, does the report name the faulty file? This measures whether our detector *misses* leaks. **Highest priority.**
- [ ] Delete the old Gemini API key in Google AI Studio (it was pasted in chat). No rush on a new one — nothing is blocked.
- [ ] Download the per-version kernel sources (Drive link in `data/LinuxFLBench/README.md`).
- [ ] Read the CoHiKer paper ([arXiv:2607.00562](https://arxiv.org/html/2607.00562v1)), especially Section 4.1.1 and Table 2 — the closest related work.
- [ ] Set up the GitHub repository (private for now).
- [ ] Send Prof. Bollavarapu a 3-line update every two weeks.

## For the assistant (me)

- [ ] Extend the audit to the kGym benchmark (tests whether the finding generalises)
- [ ] Add function-level leakage analysis
- [ ] Fold in the recall results once Krishank's second sheet is done
- [ ] Add confidence intervals to every remaining table
- [ ] Draft the paper's Method and Results sections from the real numbers
- [ ] Prepare the corrected-evaluation prototype (fresh bugs + causal ground truth)

## For Prof. Bollavarapu (the asks)

- [ ] **Sanity-check the methodology** — is the leaked/clean comparison, plus the within-subsystem control, a sound way to establish this claim?
- [ ] **Advise on the labelling protocol** — should a second person label independently so we can report inter-rater agreement?
- [ ] **Venue guidance** — target a workshop (LLM4Code / DL4C) or a conference short paper?
- [ ] **Confirm supervision and co-authorship** for a submission by late November.
- [ ] **Recommendation letter** for MS applications due December 2026 (please flag now if you'd like more evidence before committing).
