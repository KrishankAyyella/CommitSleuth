# Track 1 — After Hostile Review: What Broke, What Survived, What Got Stronger

Run: `python3 audit/CRITIQUE.py` · `python3 audit/VERIFY.py`

---

# ⚠️ THE FLAW I MISSED — base rates

**I reported a "+38 to +45pp granularity gap" (subsystem accuracy minus file accuracy). At top-level granularity that number is nearly meaningless.**

**72.2% of clean bugs live in `drivers/`.** So a system that blindly always answered "some file in drivers/" scores **72.2% subsystem accuracy** for free. SWE-Agent scores 79.6% — a lift of only **+7.4pp** over that trivial baseline.

| Granularity | Majority baseline | SWE-Agent | **Real lift** | Raw "gap" I reported |
|---|---|---|---|---|
| top-level (`drivers`, `net`, `fs`…) | **72.2%** | 79.6% | **+7.4pp** | +45.4pp ❌ misleading |
| drivers-aware (37 subsystems) | 23.1% | 72.7% | **+49.5pp** ✅ | +38.4pp |

**Verdict:** the raw gap was inflated by the base rate. At *fine* granularity the agents show genuine skill (+49.5pp over majority). At *coarse* granularity they barely beat "always say drivers." **Never report the raw gap alone again.**

A reviewer would have caught this in thirty seconds and it would have cost the paper's credibility.

---

# ✅ THE CORRECTED — AND STRONGER — CLAIM

Ask the base-rate-immune question instead: **when a system's top prediction is already in the right subsystem, how often does it pick the right file?**

| System | n in right subsystem | File-correct |
|---|---|---|
| SWE-Agent | 157 | **47.1%** |
| Agentless | 157 | **39.5%** |
| AutoCodeRover | 138 | **50.7%** |
| SWE-Agent + LinuxFL+ | 179 | **54.2%** |

> **Even when they are already in the correct subsystem, state-of-the-art systems pick the wrong file roughly half the time.**

This is immune to the base-rate attack (it conditions on being right at the coarse level), it isolates exactly where the error lives, and it motivates Track 2 without overclaiming. **This is the paper's lead finding, replacing the raw gap.**

---

# WHAT SURVIVED, AND GOT STRONGER

### The leakage effect — strengthened by balance checks ✅

The obvious attack is "leaked bugs are different in other ways." They aren't:

| | Leaked (n=34) | Clean (n=216) |
|---|---|---|
| Median report year | 2008 | 2008 |
| `drivers` share | 76.5% | 72.2% |
| Useful Component field | 88.2% | 90.3% |

Nearly identical on every measured axis. Combined with the within-subsystem control (+49.1pp) and negative controls (200 random splits: mean +0.29pp, max 21.0pp vs real 53.9pp), the leakage effect is **well-controlled**.

### Multiple comparisons — corrected ✅

The 16 "systems" are really **4 agent families × variants**. Claiming "16/16 significant" oversells independence. Corrected: **4 family representatives, all pass Holm-Bonferroni** (p = 0.0002 each, thresholds 0.0125–0.05).

**Report as:** *"4 agent families, all significant after Holm-Bonferroni correction; 16 configurations reported for completeness."*

### Multi-file ground truth — concern dismissed ✅

I worried the benchmark's single-file ground truth might mark correct predictions wrong. **It doesn't.** Of 151 parseable patches, **151 touch exactly one .c/.h file (100%)**, and of 126 wrong SWE-Agent top-1 predictions, **0 appear in the real patch**. Clean negative — the concern is closed.

*(Caveat: only 151/250 patches parse with `diff --git`; the rest are stored differently. State this.)*

---

# THE REMAINING WEAKNESSES (state these before a reviewer does)

1. **Single benchmark.** Everything is LinuxFLBench. Generality is unestablished.
2. **n=34 leaked bugs.** Large effect, small group.
3. **Leakage headline is a replication** — CoHiKer owns the discovery.
4. **Contamination analysis is confounded** and should be a footnote, not a claim.
5. **The conditional-accuracy finding needs a literature check** before being called novel. *I have been wrong twice by not checking early.*
6. **Subsystem granularity is a researcher degree of freedom** — we report three definitions, but the choice affects conclusions, as A1 showed.
7. **151/250 patches parsed** for the multi-file check.

---

# HONEST RE-ASSESSMENT AFTER CRITIQUE

**Did the critique help or hurt?** Both, and net strongly positive:

- **Hurt:** the headline I was about to lead with was substantially a base-rate artifact.
- **Helped:** the corrected version (conditional file accuracy) is *sharper*, harder to attack, and points more directly at a method. The balance table and Holm correction make the leakage half genuinely solid.

**Publication assessment — unchanged in level, improved in quality:** a credible **workshop paper**. Not a conference paper alone. The rigor (exact reproduction of 4 published numbers, permutation tests, negative controls, base-rate correction, self-caught errors) is above typical capstone standard and is the real differentiator.

**Admissions value:** this specific episode is the most valuable thing in the project. You now have a documented case of *finding a base-rate confound in your own headline result and correcting it before publication*. That is precisely the skill research training is meant to produce, and most applicants cannot demonstrate it.

---

# LEVELLED-UP FRAMING FOR THE PAPER

**Old (weak, attackable):**
> "Systems find the right subsystem 73% of the time but the right file only 34% — a 38-point gap."

**New (defensible):**
> "State-of-the-art kernel fault localization narrows to the correct subsystem effectively (+49.5pp over a majority baseline), but conditional on being in the correct subsystem it still selects the wrong file 46–60% of the time. The residual error is therefore concentrated in intra-subsystem discrimination, not in coarse localization — and this is invisible in aggregate accuracy, which is additionally inflated by report leakage (89.0% vs 35.1%, 4 agent families, Holm-corrected)."

That sentence is the paper.

---

# NEXT

- [ ] Literature check: has intra-subsystem discrimination been isolated before?
- [ ] Track 2: two-stage method targeting **intra-subsystem discrimination specifically** — now precisely motivated
- [ ] Update all earlier docs that quote the raw granularity gap
