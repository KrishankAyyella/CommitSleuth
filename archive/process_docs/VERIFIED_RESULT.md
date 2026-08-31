# The Verified Result
*Human-labelled by Krishank. Reproduce: `python3 audit/verified_audit.py`*

---

## The headline

Across **all 16 published system configurations** on LinuxFLBench, using **human-verified** leakage labels:

| | Mean R@1 |
|---|---|
| Bugs whose report names the faulty file (**n=34**) | **88.8%** |
| Bugs whose report does not (**n=216**) | **36.7%** |
| **Gap** | **+52.0 pp** |

## The single most quotable fact

**The two best systems solve 100% of the leaked bugs.**

| System | Published R@1 | On leaked bugs | On clean bugs |
|---|---|---|---|
| SWE-Agent + LinuxFL+ | **52.4%** | **100.0%** | **44.9%** |
| AutoCodeRover + LinuxFL+ | 50.0% | **100.0%** | 42.1% |
| Agentless + LinuxFL+ | 44.0% | 97.1% | 35.6% |
| SWE-Agent (GPT-4o) | 41.6% | 88.2% | 34.3% |
| AutoCodeRover (GPT-4o) | 38.8% | 79.4% | 32.4% |
| Agentless (GPT-4o) | 36.8% | 88.2% | 28.7% |

> State-of-the-art kernel fault localization is **perfect** on the bugs whose report contains the answer, and **below 45%** on the rest.

## Why this is credible

1. **Detector precision measured by hand: 34/38 = 89.5%.** We report it rather than assuming it.
2. **Validated against published numbers twice** — our pipeline reproduces SWE-Agent 41.6% and LinuxFL+ 52.4% exactly.
3. **Sensitivity check passes.** Dropping the one uncertain label ("Y IG") changes the gap from +52.0 to +51.6 pp — the conclusion is not label-sensitive.
4. **Universal, not cherry-picked.** All 16/16 configurations show the effect (gaps +36.9 to +61.4 pp).
5. **Zero API cost.** Anyone can re-run it in seconds from the benchmark's own released files.

## The four false positives (honest reporting)

Krishank rejected 4 of 38 automatic flags:

| Bug | Word | Why it was a coincidence |
|---|---|---|
| 196743 | `mac80211` | Names a *module* inside a crash dump, not the file |
| 15903 | `resource` | Generic English word |
| 7201 | `rndis_host` | Appears, but not as a pointer to the faulty file |
| 4312 | `tridentfb` | Coincidental mention |

Note `rndis_host` was labelled **Y** for bug 10590 and **N** for 7201 — context matters, which is exactly why the human pass was necessary and why we report detector precision.

## What we can now claim

- ✅ A substantial part of reported kernel-FL accuracy comes from bugs that give the answer away.
- ✅ On bugs that don't, the leaders sit at **~35–45%**, not 52%.
- ✅ The cheap lexical detector is ~90% precise, so it is usable as a screening tool by others.

## What we cannot claim yet

- ❌ That this generalises beyond LinuxFLBench (kGym extension is next).
- ❌ Anything about *recall* of the detector — there may be leaked bugs it never flagged. **Next task: sample ~30 bugs it marked clean and check for missed leakage.**
- ❌ Any statement about method-level localization (file-level only so far).
- ❌ Any causal claim about *why* systems fail on clean bugs.
