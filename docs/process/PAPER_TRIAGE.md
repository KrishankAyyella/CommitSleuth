# Triage of All 14 Uploaded Papers — and the Gap They Reveal

---

## PART 1 — WHAT EACH PAPER IS, AND WHETHER IT HELPS US

### 🔴 Direct competitors (same task — read closely)

| Paper | What it is | Threat level |
|---|---|---|
| **LinuxFLBench / "Taming System Complexity"** (Fudan) — now **ACL 2026** (`2026.acl-long.862`, `2505.19489v2`) | *Our base paper.* 250-bug FL benchmark + LinuxFL+ enhancement. Note: **renamed and upgraded to an ACL long paper** since we last looked | ⭐ base paper |
| **CoHiKer** (`2607.00562`, Tianjin) | Contrastive reasoning + hierarchical context. Needs runnable reproducers | High — scooped our leakage observation |
| **AutoKFL** (`sensors-26-04129`, MDPI Sensors, Jun 2026) | **ReAct multi-agent kernel FL with dynamic crash reproduction.** Directly our task | High — I had not seen this |
| **KernelDiag** (`2607.17722`, Tianjin) | Agent-based *root-cause diagnosis* (explanations, not ranking) | Medium — adjacent task |

### 🟡 Related infrastructure (cite, don't compete)

| Paper | Note |
|---|---|
| **kGym / kBenchSyz** (NeurIPS 2024, ×3 copies) | Crash **resolution** platform. 0.72% unassisted → 5.38% when buggy files disclosed — great citation for our leakage argument |
| **kAgent** (`2504.20412`) | Execution-guided crash *resolution* agent. Needs kernel builds |
| **Live-kBench** (`28707_Outrunning_LLM_Cutoffs`) | Contamination-resistant live benchmark, for resolution |
| **False-Positive Bug Reports** (`3797082`, Tianjin) | ~65% of syzkaller bugs lack PoC — ground-truth quality caveat |

### ⚪ Not useful for us

| Paper | Why |
|---|---|
| **Directed Kernel Fuzzing** (`3691620`) | Bug *finding*, not localization |
| **LTR Bug Localization for Hardware Code** (`3779450`) | Verilog/hardware domain |
| **Adaptive Bug Localization Framework** (`1832_VTSE`) | Low-tier journal, generic, no kernel |
| **DL_Exp2B009.docx** | Coursework file, unrelated |

---

## PART 2 — 🎯 THE GAP, STATED BY THE BENCHMARK AUTHORS THEMSELVES

This is the important part. In the **ACL 2026 LinuxFLBench paper**, describing their own baselines, the authors write:

> *"In this work, we **do not leverage this historical bug fix feature** of BugLocator **due to the unavailability of the necessary data**."*

And in their future work:

> *"**Future work could explore more sophisticated approaches to effectively utilize mailing list knowledge** for improved software maintenance tasks on the Linux kernel."*

**Two signals the field's own benchmark paper says it could not use:**

1. **Historical bug-fix data** — which files have historically been fixed for which kinds of symptoms
2. **Mailing-list knowledge** — underexploited by their own admission

These are *stated, published, unexploited gaps* in the exact paper your professor knows as your base paper.

### Why this is the right target

**It fits our own diagnosis perfectly.** Our analysis found that agents fail precisely where there is **no lexical bridge** from report to answer (12.5% R@1 when the true file ranks beyond 1000 lexically; 34% of bugs are in that band). Historical priors are exactly the kind of **non-lexical** signal that could work there — you don't need the report to *name* `fs/ext4/super.c`; you need to know that reports describing *this kind of symptom* have historically been fixed in ext4's superblock code.

**It is feasible with what you have.** Linux git history is public and gives millions of (commit message → changed files) pairs. You can fetch history metadata **without blobs**:

```
git clone --filter=blob:none --no-checkout https://github.com/torvalds/linux
```

That's commit messages + file lists only — no kernel builds, no QEMU, no reproducers, no GCP. This is the one thing CoHiKer/AutoKFL/kAgent all require and you can't do; the historical route sidesteps it entirely.

**It keeps your direction identical.** Same topic, same benchmark, same base paper. Your professor sees continuity, not a pivot.

---

## PART 3 — THE PROJECT

**Title:** *Historical Priors for Linux Kernel Fault Localization: Exploiting the Signal the Benchmark Left Behind*

**Contribution 1 (analysis — done, verified):** current systems succeed only where a lexical bridge exists; leakage inflates reported accuracy; 34% of bugs have no lexical signal at all.

**Contribution 2 (method — the new work):** a historical-prior localizer mined from ~20 years of kernel git history — P(file | symptom vocabulary), P(file | subsystem, symptom), file-level bug proneness — fused with the existing pipeline, **targeted at the no-lexical-bridge regime**.

**Contribution 3 (evaluation):** does it beat LinuxFL+ (52.4%) overall, and specifically on the band where everyone sits at 12.5%?

**Why it's publishable:** the benchmark authors explicitly flagged this signal as unused; nobody in the 2026 wave (CoHiKer, AutoKFL, KernelDiag, kAgent) uses history either — they all chase execution-based evidence. You'd be filling a stated gap with an orthogonal signal, motivated by your own measured failure analysis.

**Honest risk:** historical priors may not transfer well — kernel code churns, and old bugs may not predict new ones. If it fails, that is still a reportable negative result *and* Contribution 1 stands alone as the paper we already have.

---

## PART 4 — WHAT THIS MEANS FOR YOUR PROFESSOR

Nothing changes in how you describe the project:

> *"Kernel bug localization on LinuxFLBench. Phase 1 measured why current systems fail — they only succeed when the bug report lexically points at the answer. Phase 2 fixes that using historical bug-fix data from kernel git history, which the benchmark authors themselves listed as unused. Same benchmark, same direction, and the gap is quoted from their own paper."*

That is a continuous, defensible story with no pivot.

---

## PART 5 — ONE THING FROM YOU

```
git clone --filter=blob:none --no-checkout https://github.com/torvalds/linux linux-history
```

~1–2 GB, no build, no compile. That unlocks Contribution 2. I cannot download it from my sandbox.

Everything else — mining, priors, fusion, evaluation — is mine.
