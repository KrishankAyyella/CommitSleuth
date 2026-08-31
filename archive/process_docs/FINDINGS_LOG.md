# Findings Log
*Running record of what we tested, what held, what didn't. Negative results included on purpose.*

---

## ✅ HOLDS — Leakage effect (LinuxFLBench)

Systems score far higher on bugs whose report names the faulty file.
Mean over 16 published configurations: **88.8% vs 36.7%** (n=34 leaked / 216 clean).
Human-verified labels, detector precision 89.5%, confound-controlled (within-subsystem gap +49.1pp, 14/18 subsystems).

**Status:** solid, but **scooped** — CoHiKer (arXiv 2607.00562) Table 4 reports the same effect on kGym (68.52% → 0% for Agentless). Ours is now a *replication in a different setting*.

---

## ⚠️ REVISED — "94% of fixes are in a different file than the crash"

**Original claim:** 94% (17/18), from a loose regex over the whole report.

**Recheck** with proper crash-block extraction (ignoring incidental file mentions): of 15 bugs whose crash block names a file, **0% fix that file**, 26.7% fix in the same directory, 73.3% elsewhere.

So the direction holds on LinuxFLBench — but **n=15**, and the precise number changes. **Use "the crash rarely points at the fixed file, on Bugzilla-style reports (n=15)" — never the bare 94%.**

**Apparent contradiction resolved:** Beyond Crash-to-Patch (arXiv 2604.03851, n=4,986) reports the *opposite* — 77.5% of fixes land in the crash file. Both can be right, because the populations differ:

| | LinuxFLBench | syzbot / kGym |
|---|---|---|
| Source | Bugzilla user reports | Automated fuzzer crashes |
| Typical bug | behavioural, hardware, regression | memory safety (KASAN etc.) |
| Crash → cause distance | far | near (sanitizer fires at/near the bug) |

**This is itself a finding:** *the crash site's predictive value depends on where the bug came from.*

---

## ❌ FAILED — "Agents under-use the crash signal"

**Hypothesis:** if crash sites are predictive, a trivial "rank the files named in the crash" heuristic should be competitive with GPT-4o agents on no-leak bugs.

**Result on LinuxFLBench no-leak bugs with a crash block (n=14):**

| Method | Top-1 |
|---|---|
| Crash-site heuristic | **0.0%** |
| Agentless | 14.3% |
| SWE-Agent | 21.4% |
| SWE-Agent + LinuxFL+ | 28.6% |

**Hypothesis rejected.** On this population the crash signal is genuinely weak, and agents are *not* leaving it on the table. Cost: ~10 minutes. Value: avoided building a method on a false premise.

---

## 🔑 EMERGING DIRECTION — benchmark-population effects

The two kernel FL benchmarks are not measuring the same task:

| | LinuxFLBench (Bugzilla) | kGym / syzbot |
|---|---|---|
| Agents on no-mention bugs | **~34–45% Top-1** | **0–6% Top-1** |
| Useful signals | Component metadata, prose description | crash dump, reproducer |
| Crash site predictive? | No (0/15) | Yes (77.5% same file) |
| Reproducer available? | Almost never | ~25% |

**Implication:** conclusions drawn on one do not transfer to the other. CoHiKer's headline — *"agents fail completely (0%) without explicit mentions"* — is a statement about **syzbot bugs**, not kernel FL in general. On Bugzilla bugs, agents reach 35–45% with no mention at all.

Nobody has made this comparison. It is squarely available to us, it costs almost nothing (both benchmarks are public and ship predictions), and it reframes several published claims.

---

## Next actions

**Floor (safe, nearly done):** cross-benchmark audit — leakage replication + population effects + released detector + contamination analysis.

**Ceiling (ambitious):** target whichever population has real headroom, informed by the comparison above rather than by guesswork.

**Blocking:** kGym data needed for the cross-benchmark half → Krishank to download.
