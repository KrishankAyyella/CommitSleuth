# Search Kit — Verify What's Taken, Hunt What Isn't

**Where to search:** Google Scholar (set *Since 2024*), arXiv, DBLP, ACL Anthology, Papers With Code, OpenReview.

**The single most useful trick:** on Scholar, find LinuxFLBench / CoHiKer / LocAgent and click **"Cited by"**. Everything citing them is the live frontier. Sort by date. This finds work my keyword searches miss.

---

# A. VERIFY THE SPACE IS CROWDED (check my claims)

Run these. If you find *few* recent results, I'm wrong and we have more room than I said.

```
Linux kernel fault localization LLM
kernel bug localization benchmark
LLM agent fault localization 2026
syzkaller crash localization LLM
kernel crash root cause LLM agent
repository-level bug localization agent
issue localization code ranking
```

**How to judge:** if 2025–2026 papers from named labs dominate, it's crowded. If results are mostly pre-2023 or low-tier journals, it's open.

---

# B. VERIFY THE SPECIFIC TECHNIQUES ARE TAKEN

These are the directions I claimed are occupied. Check me.

```
history-based bug localization version history           -> Sisman & Kak 2012, ABLoTS
difficulty stratification bug localization retrievability -> LocAgent hop-distance
annotation artifacts benchmark shortcut baseline          -> Gururangan 2018 (NLI)
data contamination code benchmark evaluation
bug report quality localizability missing information     -> Chaparro ICSE'17
LLM cascade routing abstention coding agent               -> CodeRescue 2026
call graph suspicion propagation crash stack              -> CrashLocator 2014
contrastive reasoning fault localization                  -> CoHiKer 2026
```

---

# C. HUNT FOR GAPS — angles I have NOT checked

**This is where you might find something I missed.** Each is kernel-specific, so general-SE papers won't cover it.

### C1 — Kernel-specific structure
```
Kconfig configuration dependent bug localization
kernel build configuration fault localization
cross-architecture kernel bug ARM x86 localization
device tree driver bug localization
kernel module out-of-tree bug localization
```

### C2 — Who, not where
```
bug triage maintainer recommendation Linux kernel MAINTAINERS
reviewer recommendation kernel patch
bug assignment developer recommendation kernel
```
*(Localization asks "which file." Nobody in this wave asks "which maintainer" — and MAINTAINERS is a strong, structured, unused signal.)*

### C3 — Bug classes everyone skips
```
race condition localization concurrency bug kernel
use-after-free localization kernel
memory leak localization kernel
performance regression localization kernel
silent security fix identification Linux kernel
```

### C4 — Regression / temporal
```
bug-inducing commit identification SZZ Linux kernel
regression localization git bisect automation LLM
backport stable tree bug localization
```

### C5 — Evaluation / methodology
```
reproducibility study fault localization
negative results software engineering LLM
benchmark validity construct validity software engineering
leakage-controlled evaluation code benchmark
```

---

# D. VENUE / FRAMING SEARCHES

```
MSR mining software repositories reproducibility track
ICSE registered reports software engineering
empirical software engineering journal EMSE benchmark study
LLM4Code workshop
DL4C deep learning for code workshop
```

---

# HOW TO READ WHAT YOU FIND

For each promising paper, extract four things:

1. **What data did they need?** If it needs kernel builds / QEMU / reproducers → we can't compete there.
2. **What did they explicitly NOT do?** Read *Limitations* and *Future Work*. Stated gaps are the most defensible targets — that's how we found the "historical bug-fix data unavailable" line in the ACL paper.
3. **What's their n?** Small n = room for a larger study.
4. **Is it a method or a measurement paper?** We are resourced for measurement, not method.

**Red flag (occupied):** 2025–2026 paper from a funded lab, with infrastructure, doing exactly the thing.
**Green flag (open):** the idea appears only as a *limitation* or *future work* sentence in someone else's paper, and needs data rather than compute.

---

# WHAT I'D BET ON, HONESTLY

If anything in section C is open, my money is on:

- **C2 (maintainer/reviewer recommendation)** — the MAINTAINERS file is a rich, structured, kernel-specific signal, and this wave of papers is entirely focused on files, not people. It also needs *no* execution infrastructure.
- **C1 (Kconfig / configuration-dependent bugs)** — deeply kernel-specific; a bug that only manifests under a config is invisible to every current method, and config data is static and free.
- **C4 (bug-inducing commit / SZZ for kernel)** — needs git history only, and SZZ quality on the kernel is a known problem.

Check those three first. If they're occupied too, then my recommendation stands: we publish the measurement work, and stop hunting.

---

# WHAT TO DO WITH RESULTS

Send me any paper that looks like it occupies — or *opens* — a direction. I'll read it properly and tell you honestly whether it kills the idea or leaves room. **Do not take my "this is novel" at face value again** — I've been wrong three times. Make me show the search that supports it.
