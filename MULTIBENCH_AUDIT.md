# Multi-Benchmark Expansion: Feasibility Audit, Executed Experiments, and Implementation Protocol

**Scope.** Response to the request to expand the empirical evaluation beyond LinuxFLBench to every
benchmark discussed in the paper. This document reports (1) what is actually obtainable, (2) what was
run and what it showed, (3) an implementable protocol for the benchmarks that are not obtainable here.

**Bottom line up front.** Of the five benchmarks named in the paper, **exactly one — LinuxFLBench — is
available in this project.** No second benchmark can be obtained in the current environment: the
sandbox has no outbound network access (verified: `curl` to GitHub, HuggingFace, and the GitHub API all
return connection failure). Therefore the literal request — replicate all twelve analyses across kGym,
Live-kBench, AutoKFL's and KernelDiag's datasets — **cannot be executed**, and this document does not
pretend otherwise. What *was* possible, and was done, is a set of genuine robustness replications along
axes that exist inside the available data, plus one new negative result that materially sharpens the
paper's central limitation.

---

## 1. Benchmark audit

| Benchmark | Status | Evidence | Usable for replication? |
|---|---|---|---|
| **LinuxFLBench** | **Present, complete** | `data/LinuxFLBench/` — 250-bug dataset + 16 published per-bug prediction files | **Yes — the paper's basis** |
| **kGym / KGYM** | Absent | No files match `*kgym*` anywhere outside the kernel source tree; no network | No |
| **Live-kBench** | Absent | Same | No |
| **AutoKFL dataset** (208 Syzbot crashes) | Absent | Same; paper's own PDF only | No |
| **KernelDiag dataset** (279 KGYM crashes) | Absent | Same; arXiv PDF only | No |
| **RGym** (143 reproducible bugs) | Absent | Same | No |
| Linux kernel source | Present | `data/linux/` @ pinned SHA `11028ab6` | Supporting data, not a benchmark |
| Linux commit history | Present | `linux-history/.git`, 1.46M commits | Supporting data (the prior's corpus) |

### 1.1 Why the absent benchmarks are *also* not straightforwardly substitutable

Even with network access, three of the four are **not apples-to-apples** with this paper's task, and
forcing a comparison would be invalid. This matters independently of availability:

- **kGym, Live-kBench, RGym** evaluate **crash resolution / repair**, keyed on a *reproducer* and a
  crash log, not a human-filed bug report. Their ground truth is a fix commit reached through
  execution. This paper's entire diagnostic — leakage in *report prose*, and lexical reachability from
  *report text* to *file path* — has no direct analogue when the input is a stack trace. A stack trace
  names symbols and files *by construction*, so "does the report leak the filename?" is trivially
  "almost always yes," which is a different question, not a replication.
- **AutoKFL** requires a reconstructed Syzkaller reproducer plus QEMU per bug. Its 208 crashes are
  Syzbot-sourced; the paper's population is human-filed Bugzilla reports. As the paper already argues
  (§2.3), these are different populations, and AutoKFL's authors say so themselves.
- **KernelDiag** runs on KGYM crashes with an explicit `NoHint` condition — the closest external
  analogue to this paper's *clean* subset, and the single most valuable external replication target.
  See §4.1 for the exact protocol.

**Conclusion for the paper:** the honest framing is not "we did not have time to run other benchmarks."
It is that **the report-based localization task this paper studies has exactly one public benchmark**,
and the crash-reproducer benchmarks measure a different task. That is a much stronger position, and it
is defensible — but it must be *argued*, not merely asserted (see §5).

---

## 2. What replication *is* available inside LinuxFLBench — and what was run

The 16 configurations are not a single pool. They divide into **four input-condition families** that
differ in what the system actually receives:

| Family | n configs | Input condition |
|---|---|---|
| A `baselines/` | 3 | bug report only |
| B `merging_results/` | 6 | report + merge/rerank stage |
| C `scaling_results/dir/` | 3 | directory-scaling protocol |
| D `scaling_results/guess/` | 4 | report + **mailing-list summary** + cause guesses |

Family **D receives strictly more input text** than family A. This is a real, previously unexploited
robustness axis: if the paper's diagnoses are artefacts of thin input, they must weaken in D.

> **Statistical caveat, stated up front and preserved in the paper text:** all four families score the
> *same 250 bugs*. They are correlated by construction and are **not independent samples**. These are
> robustness replications within one benchmark, and no cross-family significance test is performed.
> This is exactly the distinction the request asks to preserve, and it is why none of this is described
> as "multi-benchmark."

### 2.1 Experiment A — leakage gap by input family (`history/crossconfig_replication.py`)

**RQ:** does the leakage inflation (paper §4.1) hold within every input condition?

| Family | n leaked | n clean | acc leaked | acc clean | gap [95% CI] |
|---|---|---|---|---|---|
| A baselines (report only) | 57 | 351 | 82.5% | 25.9% | **+56.5 [+45.4, +66.8]** |
| B merging (+rerank) | 114 | 702 | 94.7% | 36.8% | **+58.0 [+52.3, +63.1]** |
| C scaling-dir | 57 | 351 | 84.2% | 30.5% | **+53.7 [+43.0, +64.1]** |
| D scaling-guess (+mails+cause) | 76 | 468 | 85.5% | 35.9% | **+49.6 [+40.4, +58.3]** |

**Result: replicates in all four families**, every CI excluding zero. The gap is *slightly attenuated*
in D (+49.6 vs +56.5 in A) — consistent with richer input partially compensating — but nowhere near
eliminated. **The leakage finding is not an artefact of thin input.**

### 2.2 Experiment B — reachability gradient by input family (same script)

**RQ:** does accuracy decline monotonically with lexical rank of the true file, in every family?

| Family | rank 1–100 | rank 101–1000 | rank >1000 | monotonic? |
|---|---|---|---|---|
| A baselines | 38.9% (n=108) | 27.2% (n=114) | 14.0% (n=129) | **yes** |
| B merging | 55.1% (n=216) | 40.4% (n=228) | 18.2% (n=258) | **yes** |
| C scaling-dir | 49.1% (n=108) | 31.6% (n=114) | 14.0% (n=129) | **yes** |
| D scaling-guess | 50.0% (n=144) | 42.1% (n=152) | 18.6% (n=172) | **yes** |

**Result: replicates in all four families.** Family D — with mailing-list context added — still shows a
2.7× decline across bands. **The reachability finding is not an artefact of thin input either.**

### 2.3 Experiment C — orthogonal taxonomy test of the concentration limitation (`history/orthogonal_taxonomy.py`)

**RQ:** is "the gain concentrates in `drivers/`" an artefact of grouping by *path prefix* — a variable
derived from the answer — rather than a property of the method?

LinuxFLBench carries Bugzilla `Product`, assigned by triagers **from the report side**, independent in
provenance from the fix path. Grouping by Product instead:

| Grouping | n (non-driver) | sweagent | agentless | autocoderover | sweagent+LinuxFL+ |
|---|---|---|---|---|---|
| non-`Drivers` **Product** | 82 | **+9.8 [+3.7,+17.1]** | **+9.8 [+3.7,+17.1]** | **+12.2 [+6.1,+19.5]** | +1.2 [+0.0,+3.7] |
| non-`drivers/` **path** | 31 | +3.2 [+0.0,+9.7] | +3.2 [+0.0,+9.7] | +9.7 [+0.0,+19.4] | +0.0 [+0.0,+0.0] |
| **STRICT (both)** | **28** | +3.6 [+0.0,+10.7] | +3.6 [+0.0,+10.7] | +7.1 [+0.0,+17.9] | +0.0 [+0.0,+0.0] |

**The Product grouping initially looks like it rescues the limitation — and it does not.** Of the 82
non-`Drivers`-Product bugs, **54 are still under a `drivers/` path** (ACPI is a separate Bugzilla
Product but 97% of ACPI bugs are fixed in `drivers/`). On the **strict intersection (n=28)** — bugs that
are non-driver under *both* groupings — **no system reaches significance.**

**Result: the paper's existing limitation is CONFIRMED, not weakened.** This is a negative result and
it should be reported as one. Its value is that the limitation has now been tested two ways instead of
asserted once, and the *characterisation* sharpens: the gain is confined to **driver-adjacent
hardware-facing code**, not to one arbitrary path prefix — a more precise and more defensible claim
than the current text makes.

---

## 3. Where each change belongs in the paper

| # | Location | Change | Status |
|---|---|---|---|
| 1 | §5 Results, new subsec. after `sec:popularity` | **New:** input-condition replication (Exp. A+B), new Table `tab_crossconfig` | **implemented in draft7** |
| 2 | §5.6 `sec:transfer` | **Revise:** add orthogonal-taxonomy test (Exp. C); state the strict-n=28 negative result | **implemented in draft7** |
| 3 | §7 `sec:threats`, External validity | **Rewrite:** replace bare acknowledgement with the §1.1 argument + Exp. A/B/C evidence | **implemented in draft7** |
| 4 | §2 Related work | **Add:** one sentence noting kGym/Live-kBench/AutoKFL measure a *different task*, cross-ref threats | **implemented in draft7** |
| 5 | Abstract | **Revise:** "16 configurations" → note replication across four input conditions | **implemented in draft7** |
| 6 | §8 Artifacts | **Add:** the two new scripts | **implemented in draft7** |
| 7 | Table `tab_transfer` | **Extend:** add Product-grouping and strict-intersection rows | *proposed, needs data regen* |
| 8 | New Fig. `fig_crossconfig` | Forest plot: leakage gap per family with CIs | *proposed, not built* |

---

## 4. Implementation protocol for the external benchmarks (for when data is obtainable)

### 4.1 KernelDiag / KGYM `NoHint` — **highest value, do this first**

- **Why:** its `NoHint` condition withholds explicit file mentions — a direct external analogue of this
  paper's *clean* subset, and the only external setting where the leakage diagnosis transfers cleanly.
- **Hypothesis:** H1 — the accuracy gap between KGYM's default and `NoHint` conditions is of the same
  order as this paper's 53.9-point leaked/clean gap.
- **Inputs to hold fixed:** candidate-set definition (all `.c`/`.h` files at the pinned SHA); top-1 as
  primary metric; conservative tie convention for lexical rank.
- **Baselines:** BM25 over paths; the code-blind localizer; frequency/recency (already implemented in
  `history/baselines_freq_recency.py`, benchmark-agnostic given a bug list + candidate set).
- **Metrics/tests:** R@1/R@5/R@10, MRR; bug-level bootstrap CIs (5,000 resamples); permutation test for
  the group gap; Holm–Bonferroni across systems.
- **Deliverable:** new columns in `tab_leakage`; a `replicates / partially / fails` column.
- **Blocker:** requires the KGYM crash corpus + per-bug predictions, and a decision on whether stack
  frames count as "leakage" (they should be scored separately — see §1.1).

### 4.2 AutoKFL's 208 Syzbot crashes

- **Valid experiment:** *not* a leakage replication. The closest valid design is the **reachability**
  analysis only: rank the true file by BM25 over the crash trace and test whether AutoKFL's accuracy
  tracks that rank. Tests whether the reproducer buys a lexical entry point (the paper's §2.3 claim).
- **Do NOT** compare AutoKFL's R@1 0.77 against this paper's numbers — different population, different
  inputs, no shared bugs.

### 4.3 Live-kBench

- **Valid experiment:** contamination control only. Its post-cutoff bugs are the clean test the paper
  says it lacks (§7, internal validity, era effect). Re-run the era analysis with genuinely post-cutoff
  bugs to settle whether the era decline is contamination or the `drivers/` confound.

### 4.4 Churn baseline (local, currently blocked)

- Requires `git log --numstat` over 1.46M commits; measured throughput ~180 commits/2 min ⇒ infeasible
  here. **Implementation note:** run once offline, cache per-file `(date, insertions, deletions)` to a
  gzipped JSONL keyed by year, then reuse `baselines_freq_recency.py`'s sweep verbatim.

---

## 5. Revised empirical story

The strongest defensible contribution **changes shape** after this work, and improves:

> **Before:** "We diagnose two biases and propose a prior, on one benchmark." — vulnerable to
> *"single benchmark, therefore weak."*
>
> **After:** "We diagnose two biases in the *only public benchmark for report-based kernel fault
> localization*, show both survive across four input conditions including one with substantially
> enriched context, show the proposed prior's gain is real but confined to driver-adjacent code under
> **two independent groupings**, and show it operates by rescuing early-stopped agent searches rather
> than by re-ranking complete ones."

Three specific strengthenings:

1. **The single-benchmark criticism is now answerable rather than conceded.** The reply is: the other
   named benchmarks measure crash-reproducer-driven repair, not report-based localization; the
   diagnosis does not have a valid analogue there; and within the one benchmark that *does* measure
   this task, both findings replicate across four input conditions.
2. **The concentration limitation is now evidence of rigour rather than a weakness.** It has been
   tested under a grouping derived from the answer *and* one derived from the report, and it holds
   under both. A limitation that survives an honest attempt to overturn it is a finding.
3. **Novelty is unchanged and correctly scoped.** Version-history localization remains established
   prior work (Sisman & Kak; BugLocator; Ye et al.; AmaLgam). New here: the leakage/reachability
   diagnosis for *LLM agents at kernel scale*, the temporal-safety protocol, the cascade construction,
   the gap-filling mechanism result, and the negative results (RRF, popularity controls, concentration).

**What must still be said plainly:** cross-*project* and cross-*language* generalization remains
untested, and no amount of within-LinuxFLBench work can address it. That sentence stays in the paper.
