# Gap Analysis — Every Paper's Own Stated Limitations

*All quotes are verbatim from the papers. Nothing inferred.*

---

## PAPER-BY-PAPER

### 1. AutoKFL (Sensors, 2026) — ReAct multi-agent kernel FL

> *"AutoKFL performs analysis **based solely on static artifacts without runtime instrumentation**. Therefore, accurate localization may be difficult for crashes in which **timing dependency at execution time is the core cause of the fault, such as race conditions**."*

> *"AutoKFL currently **assumes the availability of Syzkaller/Syzbot-style crash artifacts**, including a reproducing program, stack trace, and crash-time context. This assumption is a limitation... AutoKFL **may not be directly applicable to kernel bugs with incomplete reports, unreliable reproducers, or environment-specific failures that cannot be reconstructed in QEMU**."*

> *"Future work should evaluate AutoKFL on **additional kernel bug sources and broader subsystem distributions**."*

**Gaps:** ① race/timing bugs ② **bugs without reproducers or with incomplete reports** ③ generalization beyond syzbot

---

### 2. CoHiKer (2026) — contrastive reasoning + hierarchical context

> *"LinuxFL+ incorporates **only limited kernel-specific knowledge** (such as incorporating filenames extracted from bug-related emails to expand suspicious file sets)."*

Plus (from §4.1.1): reproduced only **88/279** and **122/684** bugs — a ~25% reproduction rate. Their method **requires a runnable failing test to mutate.**

**Gaps:** ① everything non-reproducible ② kernel-specific knowledge beyond filenames

---

### 3. KernelDiag (2026) — agent root-cause diagnosis

> *"Future work could combine our approach with **lightweight dynamic analysis** (e.g., breakpoints or targeted logging) to capture missing execution details."*

> *"The main internal threat is **potential data leakage from LLM pre-training**, since the bugs in KGYM were fixed before the release of DeepSeek-V3."*

**Gaps:** ① contamination acknowledged but only partially mitigated ② missing execution detail

---

### 4. LinuxFLBench / "Taming System Complexity" (ACL 2026) — **our base paper**

> *"we **do not leverage this historical bug fix feature** of BugLocator **due to the unavailability of the necessary data**."*

> *"Future work could explore more sophisticated approaches to effectively **utilize mailing list knowledge**."*

> *"only **146 bugs out of 250** can be successfully localized (i.e., 58.4% top-1 recall)."*

**Gaps:** ① historical bug-fix signal — explicitly unused ② mailing-list knowledge — explicitly underused ③ 104/250 bugs unsolved by *any* agent

---

### 5. Live-kBench (2026) — live crash-resolution benchmark

> *"current agents resolve **74% of kernel crashes** in the first try (plausible patches), with only **~20% of the patches being exactly equivalent** to the ground truth."*

> *"Future work: (a) defining a **new metric** (other than CRR and EPR) to accurately measure patch efficacy; (b) **extracting execution information**..."*

> *"compiling and testing a single kernel patch can take **at least 30 minutes**."*

**Gaps:** ① huge plausible-vs-correct validity gap ② metrics inadequate ③ evaluation cost

---

### 6. kAgent / CrashFixer / kGym (Columbia + Google)

> kGym: best LLM achieves **0.72% unassisted** and **5.38% assisted** (buggy files disclosed).
> kAgent: *"...crashes without localization and **65% with correct file hints**."*

**Gap:** knowing the location is worth a 7×–90× multiplier — **localization is the bottleneck for repair**, and both papers treat it as an input they wish they had.

---

## THE CONVERGENT GAP

Line up what every 2026 method paper requires:

| Paper | Requires reproducer? | Requires kernel build/QEMU? | Bug source |
|---|---|---|---|
| AutoKFL | ✅ yes | ✅ yes | syzbot |
| CoHiKer | ✅ yes | ✅ yes | kGym/syzbot |
| KernelDiag | ✅ yes | ✅ yes | kGym/syzbot |
| kAgent / CrashFixer | ✅ yes | ✅ yes | syzbot |
| Live-kBench | ✅ yes | ✅ yes | syzbot |
| **LinuxFLBench** | ❌ **no** | ❌ **no** | **Bugzilla user reports** |

> **Every method paper in the 2026 wave requires a runnable reproducer, and AutoKFL states outright that its approach "may not be directly applicable to kernel bugs with incomplete reports, unreliable reproducers, or environment-specific failures."**

That excluded population — **user-reported kernel bugs with no reproducer** — is exactly what LinuxFLBench contains, and exactly what we have already analysed. It is neglected by the method wave *because those methods structurally cannot run on it*, not because it's unimportant. Most real kernel bug reports look like this.

### Why this is the right gap for us
- **No infrastructure needed** — that's why it's open, and it's the one thing we can do that they can't
- **We already have all the data and results**
- **Stated by a competitor**, not invented by us — the most defensible kind of gap
- **Consistent with our findings**: we showed agents fail on this population precisely where no lexical bridge exists

---

## RANKED GAPS BY REACHABILITY

| Gap | Source | Can we do it? |
|---|---|---|
| **Bugs without reproducers / incomplete reports** | AutoKFL, CoHiKer | ✅ **yes — already doing it** |
| Historical bug-fix signal | LinuxFLBench (explicit) | ✅ yes — git history, needs one download |
| Mailing-list knowledge | LinuxFLBench (explicit) | 🟡 partially — needs their mail corpus |
| Contamination-controlled *localization* | KernelDiag threat, Live-kBench for repair | 🟡 needs fresh post-cutoff bugs |
| Race/timing bugs | AutoKFL (explicit) | ❌ needs dynamic instrumentation |
| Plausible-vs-correct metrics | Live-kBench | ❌ repair task, needs builds |
| Execution information | KernelDiag, Live-kBench | ❌ needs QEMU |

---

## THE PAPER THIS SUPPORTS

**"Localizing Kernel Bugs Without a Reproducer: Characterizing the Population Current Methods Exclude"**

1. **Motivation, quoted from competitors:** every 2026 kernel FL method requires reproducers; AutoKFL explicitly excludes incomplete-report bugs. Yet that's the bulk of human-filed kernel bugs.
2. **Characterization (done):** on this population, reported accuracy is inflated by leakage (89.0% vs 35.1%); success depends on lexical reachability (42.9% → 12.5%); agents aren't lexical retrievers yet depend on lexical bridges; 43–62% of accuracy needs no code reading.
3. **Optional method half:** historical priors — the signal the benchmark authors said they couldn't obtain.

This keeps your topic, your benchmark, your base paper, and your professor's understanding **completely unchanged**, while grounding the novelty in limitations the competing papers state about themselves.
