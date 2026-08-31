# Track 1 — Complete, Verified, and Honestly Assessed

Reproduce everything: `python3 audit/VERIFY.py` (independent re-implementation, 0 failures)

---

# PART 1 — WHAT THE VERIFICATION FOUND

I wrote `VERIFY.py` as a **separate implementation that imports none of the earlier code**, so agreement is real evidence rather than a shared bug. 10 check groups, 24 assertions.

**Result: 0 failures, 1 warning.**

### Two real problems it caught (now fixed)

**1. Three files in the results directory are not prediction files at all.** The `mails/*` files have no ground truth, no predictions, and 249 duplicate IDs — they're mail-retrieval intermediates. My earlier code skipped them implicitly (because it required a `paths` field), which is why "16 systems" was correct — but by luck, not by design. Now explicit: **19 files → 16 valid.**

**2. Empty predictions exist and matter.** SWE-Agent produces no answer for 19/250 bugs, AutoCodeRover for 23, Agentless for 1. These are scored as **misses**, which is correct (a system that refuses to answer hasn't localized anything) — but it needed stating, because silently skipping them would have inflated every number.

### The warning worth knowing

The contamination/era result is **confounded**. `drivers`-share rises across eras (67.6% → 70.9% → 93.1%), and drivers bugs are easier. But note the direction: the *most recent* era has the *most* drivers bugs (93.1%) and still the *lowest* accuracy (28.4%). So the confound pushes against the trend — the era effect survives, but n=29 for the recent bucket and "era" correlates with everything. **Treat this as suggestive only. It is not a publishable claim on its own.**

---

# PART 2 — THE VERIFIED RESULTS

### 2.1 Exact reproduction of published numbers ✅

| System | We compute | Published |
|---|---|---|
| SWE-Agent | **41.6%** | 41.6% |
| Agentless | **36.8%** | 36.8% |
| AutoCodeRover | **38.8%** | 38.8% |
| SWE-Agent + LinuxFL+ | **52.4%** | 52.4% |

Four for four, exact. Our reading of their data is correct.

### 2.2 The leakage effect ✅

Mean over 4 headline systems, human-verified labels (34 leaked / 216 clean):

| | R@1 | R@5 | R@10 |
|---|---|---|---|
| Leaked | 89.0% | 91.2% | 91.9% |
| Clean | 35.1% | 51.0% | 53.6% |
| **Gap** | **+53.9pp** | +40.1pp | +38.3pp |

**Significant in all 16/16 configurations individually** (gaps +38.3 to +61.4, every CI excluding zero).

### 2.3 Statistical validation ✅

- **Permutation test** (10,000 shuffles): p = 0.0001 — agrees with the bootstrap
- **Negative controls** (200 random splits of the same size): mean gap +0.29pp, max |gap| 21.0pp. The real gap (53.9pp) exceeds every random split. **No pipeline artifact.**
- **Strictness sweep**: significant under all 6 leakage definitions, from 2 flagged bugs to 141
- **Lower-bound argument**: missed leaks land in the clean group and shrink the gap ⇒ reported gap is a floor

### 2.4 The granularity gap ✅ *(most interesting finding)*

| Subsystem definition | SWE-Agent | SWE-Agent + LinuxFL+ |
|---|---|---|
| top-level | file 34.3% / subsys 79.6% → **+45.4** | 44.9% / 87.5% → **+42.6** |
| first-two-levels | 34.3% / 70.8% → **+36.6** | 44.9% / 80.1% → **+35.2** |
| drivers-aware | 34.3% / 72.7% → **+38.4** | 44.9% / 82.9% → **+38.0** |

Robust to how you define a subsystem. **Systems locate the right region ~73–88% of the time and the right file ~34–45% of the time.** Only ~27% of wrong answers are in a completely wrong subsystem.

### 2.5 Objective difficulty correlates ✅
Crash dump present → **worse** (27.9% vs 33.6%) · Regression=Yes → worse (25.6% vs 35.7%) · Component missing → worse (22.2% vs 32.8%) · `net` 12.5% / `fs` 25.0% vs `drivers` 34.8% · **directory size barely matters** (28.9/33.9/32.6%) — the haystack isn't the bottleneck, discrimination is.

### 2.6 Independent external support
kGym (NeurIPS 2024) reports its best LLM at **0.72% unassisted vs 5.38% when buggy files are disclosed** — a 7.5× multiplier from knowing the location, on a different task and dataset. Independent corroboration that location knowledge dominates.

---

# PART 3 — IS IT GOOD? IS IT NOVEL? (brutally honest)

### Claim-by-claim novelty

| Finding | Novel? | Honest status |
|---|---|---|
| Leakage inflates scores | ❌ **No** | CoHiKer published this (kGym, 68.5%→0%). Ours is a **replication on a second benchmark** — worth reporting, not a discovery |
| Strictness sweep + lower-bound argument | 🟡 **Mildly** | I've not seen this done for FL benchmarks. Real methodological rigor, small contribution |
| **Granularity gap (+38pp subsystem vs file)** | 🟡 **Probably yes** | The strongest candidate. CoHiKer does file→method hierarchy so they know granularity matters, but I have **not** seen the subsystem-vs-file gap *quantified for published systems*. **Needs a literature check before claiming.** |
| Objective difficulty correlates | 🟡 **Mildly** | Useful, descriptive, not surprising |
| Contamination probe | ❌ **No** | Confounded, n=29 in the key bucket. Not a claim |
| Detector tool | 🟡 | Minor but genuinely reusable artifact |
| Verification suite | ❌ | Good practice, not a contribution |

### The honest verdict

**Quality: high. Novelty: incremental.**

The work is *unusually well-verified for a capstone* — exact reproduction of four published numbers, permutation tests, negative controls, per-system CIs, a strictness sweep, and a self-caught data-integrity bug. I'd defend every number in Part 2.

But Track 1's headline is a **replication**, and one paper already owns the discovery. As it stands this is:

- ✅ A credible **workshop paper** — with the granularity gap as the lead, leakage replication as support, and the verification rigor as the differentiator
- ❌ **Not** a conference paper on its own
- ❌ **Not** the breakthrough you wanted

### What would change that

**The granularity gap is the asset, not the leakage finding.** Reframe the paper around it: *systems find the right neighbourhood and fail at the last step* — measurable, robust, and it directly implies a method. That's what makes Track 2 (two-stage localization) well-motivated rather than speculative, and a Track-1-plus-Track-2 paper is a genuinely different proposition from Track 1 alone.

**My recommendation:** stop adding to Track 1. It is done and verified. Put everything into Track 2, aimed at the +38pp gap. If a two-stage method converts even a third of that gap, you have a real result and the audit becomes its motivation section.

---

# PART 4 — WHAT'S LEFT IN TRACK 1 (all optional)

- [ ] Literature check on the granularity gap — **do this before claiming novelty**
- [ ] Cross-benchmark replication (needs CoHiKer's extended kGym FL data; raw kGym is a *resolution* benchmark and doesn't have FL ground truth in the form we need)
- [ ] Package the detector as a released tool
- [ ] Method-level (not just file-level) analysis

**Nothing here is blocking. Track 1 is complete and defensible as-is.**
