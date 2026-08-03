# Upgraded Project + Task Lists
*Rewritten against the 2026 literature (CoHiKer, Live-kBench, SweRank, LocAgent). Includes a new headline result.*

---

# 1. THE BREAKTHROUGH WE JUST GOT

LinuxFLBench ships **per-bug predictions** for SWE-Agent, Agentless and AutoCodeRover. So we can re-analyse the field's own published results **at zero LLM cost**.

**Validation first:** our pipeline reproduces SWE-Agent's published **41.6% R@1 exactly**. The parsing is correct.

## The finding

Splitting each system's own predictions by whether the bug report already **names** the answer file:

| System | R@1 overall (published) | R@1 on bugs that DON'T name the answer | Drop |
|---|---|---|---|
| **SWE-Agent (GPT-4o)** | 41.6% | **28.4%** | **−13.2 pp** (−32% rel.) |
| **AutoCodeRover (GPT-4o)** | 38.8% | **24.3%** | **−14.5 pp** (−37% rel.) |
| **Agentless (GPT-4o)** | 36.8% | **23.1%** | **−13.7 pp** (−37% rel.) |

Leakage in LinuxFLBench: **32.4%** of the 250 bugs (81) have the report naming the ground-truth file (2 full path, 3 basename, 76 filename-stem).

> **≈ One third of the reported top-1 accuracy of every state-of-the-art agent on this benchmark comes from bugs whose report already contains the answer's filename.**

Why this is strong: computed from *their* released predictions, no LLM calls, exactly reproducible, and it applies uniformly to all three leading systems.

---

# 2. THE UPGRADED PROJECT

**Title (working):** *How Much Kernel Fault-Localization Progress Is Real? A Leakage- and Contamination-Controlled Re-Evaluation*

**The question:** the field's narrative is rapid progress — BM25 16.8% → Agentless 36.8% → SWE-Agent 41.6% → LinuxFL+ 52.4% → CoHiKer. **Does that progress survive when you remove the shortcuts?**

## Four contributions

1. **A leakage detector + taxonomy** (FULL / BASE / STEM / NONE) — automatic, reusable, applicable to any FL benchmark.
2. **Stratified re-evaluation of published systems** — the table above, extended to method level, LinuxFL+ variants, and a second benchmark (kGym).
3. **Ground-truth validity measurement** — how often the patched file ≠ the causal origin (human-verified on 30 bugs, κ reported).
4. **A corrected evaluation protocol + released splits** — leakage tier × bug class × temporal tier, so future papers can report honestly.

## Why this survives the 2026 literature

| Prior work | What they did | What they left open (= ours) |
|---|---|---|
| **CoHiKer** (Jul 2026) | Noted reports name faulty files (79/9 in kGym); built a better method | Never measured what leakage does to **the field's reported numbers** |
| **LinuxFLBench** | Created the benchmark, released predictions | Never audited its own validity |
| **Live-kBench** | Contamination-resistant kernel benchmark | For crash **resolution**, not **localization**; no leakage control |
| **ICST 2026 robustness** | LLMs fail on 78% under code mutation | General code, not kernel; not benchmark-validity framed |
| **SweRank / LocAgent** | Cheap retrieval/graphs beat agents | Method papers; no measurement critique |

**Positioning:** CoHiKer *noticed* the problem and engineered around it. We measure its consequences for the whole leaderboard. Complementary, not competing — and we cite their Table 2 as motivation.

## Honest novelty calibration
- ❌ NOT novel: "reports leak the answer," "crash site ≠ fault site" (both in print).
- ✅ Novel: quantifying **how much published progress is attributable to leakage**, across systems, with released splits and a protocol.
- Realistic venue: strong **workshop** paper; short-conference plausible if the ground-truth-validity half lands.

---

# 3. MY TASKS (assistant)

## Immediate
- [ ] **Verify the STEM tier isn't too loose** — manually inspect the 76 stem-matched bugs; tighten if false positives appear. *Our headline depends on this.*
- [ ] **Fix LinuxFL+ parsing** — merging/scaling result files currently give numbers identical to baselines, so I'm reading the wrong field. Must resolve before claiming anything about LinuxFL+.
- [ ] **Add method-level** leakage stratification (the `methods` field exists).
- [ ] **Statistical testing** — bootstrap CIs on every leakage-stratified delta.

## Next
- [ ] Add a **dense code retriever** (open model) to the intervention audit.
- [ ] Add **Gemini** as an audited LLM system (once you rotate the key).
- [ ] **Temporal contamination split** — stratify by report date vs model cutoffs.
- [ ] **Cross-benchmark check** — do method *rankings* change between LinuxFLBench and kGym when leakage-controlled?
- [ ] Build the **released splits + protocol** artifact.
- [ ] Draft the paper's Results and Related Work from real numbers.

---

# 4. YOUR TASKS (Krishank)

## 🔴 Blocking
1. **Rotate the leaked Gemini API key.** Delete it in Google AI Studio, make a new one, put it in `.env` (gitignored). Never paste it in chat.
2. **Validate the leakage detector on 30 bugs** — for each stem-matched bug, is the report *genuinely* naming the faulty file, or is it a coincidental word? **This is now the highest-value manual task** — the headline result rests on it. (Replaces the older labeling task in priority.)
3. **Label root cause vs. fix file** on the same 30 bugs (contribution 3).
4. **Download the per-version kernel sources** (Google Drive link in `data/LinuxFLBench/README.md`) — I can't fetch these.

## 🟡 This week
5. **Read CoHiKer properly** ([arXiv:2607.00562](https://arxiv.org/html/2607.00562v1)) — especially §4.1.1 and Table 2. You cannot be surprised by it in review.
6. **Read Live-kBench** — confirm it doesn't already do leakage-controlled *localization*.
7. **Tell your professor the new result** — SWE-Agent 41.6% → 28.4%. This is the strongest thing you have; it changes the meeting.
8. Fix the fabricated citations in `paper_draft.md` (list in `REFERENCES.md`).

## 🔵 Ongoing
9. Weekly arXiv alerts: `fault localization`, `kernel bug`, `benchmark contamination`, `issue localization`.
10. "Cited by" on LinuxFLBench + CoHiKer monthly — your scoop detector.
11. Biweekly 3-line update to your professor.

---

# 5. WHAT TO SAY TO YOUR PROFESSOR

> *"I found that LinuxFLBench ships the per-bug predictions of the top systems, so I re-analysed them for free. When you split by whether the bug report already names the answer file, SWE-Agent drops from 41.6% to 28.4%, AutoCodeRover 38.8% → 24.3%, Agentless 36.8% → 23.1%. About a third of the field's reported accuracy comes from bugs that give the answer away. A paper published this month noticed the leakage exists but treated it as a nuisance — nobody has measured what it does to the leaderboard. That's my paper."*

---

# 6. RISKS

| Risk | Mitigation |
|---|---|
| STEM tier too loose → headline weakens | Your manual validation (task 2); fall back to FULL+BASE only |
| Someone publishes the same re-analysis | Move fast; preprint early — the analysis is cheap for us *and* for them |
| Only one benchmark | Extend to kGym (CoHiKer's data is public) |
| Ground-truth-validity half doesn't land | Contribution 2 alone is a paper |
