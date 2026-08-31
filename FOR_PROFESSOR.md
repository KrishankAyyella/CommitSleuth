# Project Status — Everything Done, Why It Changed, Where It Stands

*Written to be read by your professor. Honest about novelty, including the uncomfortable parts.*

---

# PART 1 — THE NOVELTY CHECK (read this first)

You asked me to verify nothing like this exists. I searched properly. Here is the truth.

## What already exists — and is close to us

| Prior work | What it does | How close? |
|---|---|---|
| **AmaLgam** (ICPC 2014) — *"Version history, similar report, and structure: putting them together for improved bug localization"* | Fuses **version history** + similar reports + code structure for bug localization | ⚠️ **Closest.** Our technique class is essentially this |
| **BugLocator** (ICSE 2012) — SimiScore | Uses historical similar bug reports → file bugginess score | ⚠️ Established since 2012 |
| **Sisman & Kak** (2012) | Version histories in IR-based bug localization | ⚠️ Established |
| **Code Researcher** (Microsoft, 2025/26) | Deep research agent reasoning over systems code **and commit history**, on Linux kernel (kBenchSyz), 48% CRR vs SWE-agent 31.5% | ⚠️ Uses kernel commit history — but for **crash resolution (patch generation)**, not FL ranking |
| **HAFixAgent** (2026) | History-aware **program repair** agent | Adjacent task |

## The honest verdict

**The technique — using version/commit history as a prior for bug localization — is NOT novel. It dates to 2012–2014.**

If we present "we used history for bug localization" as our contribution, a reviewer who knows AmaLgam will reject it immediately.

## What is genuinely still ours

1. **It has never been applied to the Linux kernel FL benchmark** — and the benchmark's own authors say why: *"we do not leverage this historical bug fix feature of BugLocator due to the unavailability of the necessary data."* We built that data (874k commits).
2. **Fusion with LLM-agent output**, not just IR. AmaLgam (2014) predates agents. Code Researcher uses history *inside* an agent's search; we use it as a cheap external prior fused with any agent's ranking.
3. **The diagnostic motivation.** We first *measured* why agents fail (no report→path lexical bridge), then chose an orthogonal signal to target it. AmaLgam did not have that diagnosis.
4. **Temporal-safety protocol** with an explicit leakage ablation.
5. **The analysis half is not scooped at all** (see Part 3).

**Realistic grade: a solid empirical paper with a modest, incremental method component.** Workshop-level, possibly a conference short/empirical track. **Not a breakthrough.** I have told you this consistently and it has not changed — but it is real, defensible work, and it is finishable.

**What must NOT be claimed:** "novel history-based localization." **What CAN be claimed:** "first application to kernel FL, fused with LLM agents, motivated by a measured failure mode, with a temporal-safety protocol."

---

# PART 2 — HOW WE DRIFTED FROM THE ORIGINAL PITCH, AND WHY

## The original pitch
> Build a better fault localizer for Linux kernel bugs, combining BM25, embeddings, component metadata and call traces. Beat the baseline.

## What changed, in three steps

**Step 1 — We found our own evaluation was invalid.**
The original code ranked each bug against only ~205 candidate files — and every one of those files was the correct answer to *some* bug. Not a haystack; a pile of needles. **Every original number was meaningless.** We rebuilt it to rank against all 55,054 kernel files.

*Why this justifies a change:* we could not honestly continue building on numbers we knew were wrong.

**Step 2 — Fixing it revealed something more interesting than the original goal.**
On the honest task we found the field's reported accuracy is inflated by bug reports that name the answer, and that success depends almost entirely on whether the answer is lexically reachable from the report. That is a finding about the *whole field*, not just our system.

*Why this justifies a change:* a measured, general finding is worth more than another incremental ranker.

**Step 3 — The competitive landscape closed the original path.**
Between May 2025 and July 2026, six papers landed on kernel FL (LinuxFLBench/ACL, CoHiKer, AutoKFL, KernelDiag, kAgent, Live-kBench). **All of them require a runnable reproducer and QEMU infrastructure we do not have.** Competing head-on was not feasible in four months.

*Why this justifies a change:* the original plan would have been scooped and out-resourced.

## What did NOT change
- **Topic:** Linux kernel fault localization
- **Benchmark:** LinuxFLBench
- **Base paper:** the same Fudan paper (now an ACL 2026 long paper)
- **Goal:** improve localization

**One sentence for her:** *"Same problem, same benchmark, same base paper. What changed is that I discovered my evaluation was invalid, fixed it, and the fix revealed a measurable failure mode in the whole field — so the project became: diagnose why these systems fail, then target that failure with a cheap orthogonal signal."*

---

# PART 3 — WHAT WE HAVE ACTUALLY DONE

## A. The analysis (complete, verified, NOT scooped)

| Finding | Result |
|---|---|
| Report leakage inflates accuracy | 89.0% vs 35.1% R@1 across 16 published configurations |
| Statistical validation | Holm-corrected (p=0.0002 ×4 families); permutation p=0.0001; 200 negative-control random splits (mean +0.29pp vs real +53.9pp) |
| Balance check | leaked vs clean identical on era, subsystem, metadata |
| Lexical reachability governs success | 42.9% → 21.4% → 12.5% across bands; 34% of bugs have no lexical bridge |
| Mechanism | agents are *not* lexical retrievers (median pick rank 46) yet depend on lexical reachability |
| Code-blind baseline | recovers 43–62% of agent accuracy without reading any source |
| Base-rate correction | caught a confound in our own headline before publication |

**Verification:** `VERIFY.py` — an independent re-implementation importing none of the analysis code. 24 assertions, **0 failures**. Reproduces four published numbers *exactly* (41.6 / 36.8 / 38.8 / 52.4).

## B. The method (complete, incremental)

- Mined **874,211** commits (2005–2021) from Linux git history
- Built a historical prior: file → terms developers used when changing it
- **Temporally safe:** each bug scored using only commits *strictly before its report date*

**Results (clean bugs, n=117):**

| System | R@10 before | after | Δ [95% CI] |
|---|---|---|---|
| SWE-Agent | 47.0% | 58.1% | +11.1 [+6.0,+17.1] ✓ |
| Agentless | 39.3% | 49.6% | +10.3 [+5.1,+16.2] ✓ |
| AutoCodeRover | 35.9% | 51.3% | +15.4 [+9.4,+22.2] ✓ |
| SWE-Agent + LinuxFL+ (SOTA) | 70.9% | 73.5% | +2.6 [+0.0,+6.0] borderline (CI touches 0) |

Standalone retriever (no LLM, no API cost): lex+content+history = **18.8% R@1 / 47.9% R@10** vs lexical alone 4.3% / 17.9%.

## C. Reviewer questions, pre-answered with experiments

- **Leakage:** ablating the temporal cutoff *lowers* results (10.3% → 5.1% R@1), so gains cannot come from leakage
- **Why recall not precision:** the prior is coarse — 67.5% subsystem-level vs 27.4% file-level accuracy (+40.2pp gap)
- **Generalization:** gains hold across drivers (+10.5), fs (+8.3), net (+16.7) and all three eras

---

# PART 4 — THE EXACT DIRECTION

**Title:** *Historical Priors for Linux Kernel Fault Localization: Diagnosis and a Complementary Signal*

**Claim (deliberately narrow):** a temporally-safe historical prior mined from commit messages is complementary to lexical and agent-based retrieval, adding significant **recall** at near-zero cost — *because* the prior is coarse by construction.

**Explicitly NOT claimed:** beating SOTA; novel history-based localization.

## Workflow
```
1. Mine        874k commits -> (message terms, changed files)
2. Prior       file -> historical term profile, TEMPORAL CUTOFF per bug
3. Diagnose    measure where agents fail (lexical reachability bands)
4. Fuse        cascade: agent ranking preserved, history appended below
5. Evaluate    R@1/5/10, paired bootstrap CIs, vs 4 published systems
6. Verify      independent re-implementation; leakage ablation; confounds
```

## Evaluation & verification
- **Metrics:** R@1/5/10, MRR; paired bootstrap 95% CIs (5,000 resamples)
- **Baselines:** 16 published system configurations, reproduced exactly
- **Controls:** leakage ablation, negative controls, base-rate correction, Holm-Bonferroni, balance tables
- **Reproducibility:** deterministic, fixed seeds, parameter-free fusion, no GPU/API/kernel builds — reruns in ~10 minutes

---

# PART 5 — HONEST LIMITATIONS

1. **Technique is not novel** (AmaLgam 2014); novelty is application + framing + protocol
2. **Single benchmark** — cross-benchmark generalization untested
3. **n=136** bugs (ground truth must exist in our kernel tree); 117 clean
4. **Recall, not precision** — top-1 on SOTA unchanged
5. **Commit subjects only** — bodies and diffs unexploited
6. **Contamination probe is confounded** — reported as a footnote, not a claim

---

# PART 6 — WHAT TO ASK HER

1. Is the **drift justified**, given the original evaluation was invalid?
2. Is **"application + diagnosis + protocol"** enough novelty given AmaLgam (2014), or should we position purely as an empirical study?
3. **Venue:** workshop (LLM4Code / DL4C) vs conference short/empirical track vs MSR?
4. Co-authorship and a recommendation letter (applications due December 2026)

**Bring her:** this document, `VERIFY.py` output, and `history/FUSION_RESULTS.md`.
