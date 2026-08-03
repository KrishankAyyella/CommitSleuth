# PAPER — What Determines Whether an LLM Agent Can Localize a Kernel Bug?

**Status: all results below are computed and verified. Nothing here is aspirational.**
Target: workshop (LLM4Code / DL4C / APR). Draft by mid-September.

---

## Abstract (draft)

LLM agents report rapid progress on Linux kernel fault localization, reaching 52.4% top-1 accuracy on LinuxFLBench. We ask what these numbers measure. Using the benchmark's own released per-bug predictions from 16 published system configurations, we show that (i) accuracy is strongly inflated by bug reports that name the faulty file — systems score 89.0% on such bugs versus 35.1% on the rest; (ii) success is governed by whether the answer is lexically reachable from the report at all, with accuracy falling monotonically from 42.9% to 12.5% as reachability degrades, and 34% of bugs offering essentially no lexical bridge; (iii) agents nonetheless are not performing lexical retrieval — their selected files sit at median rank 46 in a lexical ranking — so reachability is a precondition for success without being the mechanism; and (iv) a code-blind baseline that never reads kernel source recovers 43–62% of agent accuracy. We further show that commonly-reported regional metrics are confounded by base rates: 72.2% subsystem accuracy is obtainable by always answering "drivers". We release a leakage detector, the code-blind baseline, and a corrected evaluation protocol.

---

## 1. Introduction
- Kernel FL matters (28M LOC; Google OSS-Fuzz agents patch real CVEs in production)
- Reported progress: BM25 16.8% → Agentless 36.8% → SWE-Agent 41.6% → +LinuxFL+ 52.4%
- Question: what is being measured?
- Contributions (5, listed)

## 2. Setup
- LinuxFLBench (Fudan) — 250 bugs, cite properly, **not ours**
- 16 published configurations, 4 agent families
- **Validation:** we reproduce 41.6 / 36.8 / 38.8 / 52.4 exactly ← credibility anchor
- 55,054-file candidate set; 136 bugs evaluable in our tree (limitation, §7)

## 3. Report leakage
- Detector (FULL / BASE / STEM), precision 89.5% by hand-check (n=38)
- **89.0% vs 35.1%**, all 4 families, Holm-corrected (p=0.0002 each)
- Balance table: leaked vs clean identical on era (2008/2008), drivers share (76.5/72.2), Component (88.2/90.3)
- Within-subsystem control: +49.1pp, 14/18 subsystems
- Negative controls: 200 random splits, mean +0.29pp, max 21.0 < 53.9
- Strictness sweep D1–D6: significant throughout; clean column falls 41.9→26.4 monotonically
- **Lower-bound argument:** missed leaks land in clean → gap shrinks → reported value is a floor

## 4. Lexical reachability governs difficulty
| True file in lexical… | n | SWE-Agent R@1 |
|---|---|---|
| top-10 | 21 | 42.9% |
| 11–1000 | 56 | 21.4% |
| >1000 | 40 | 12.5% |

Distribution: top-1 5.1%, top-10 17.9%, top-100 32.5%, top-1000 65.8%, **>1000 34.2%**

## 5. But agents are not lexical retrievers
| System | pick in lexical top-10 | median rank of pick |
|---|---|---|
| SWE-Agent | 36.2% | 46 |
| Agentless | 34.8% | 52 |
| AutoCodeRover | 24.8% | 111 |

Wrong picks also mostly outside lexical top-10 (20–33%).
**Claim: reachability is a precondition, not the mechanism.**

## 6. Two further measurements
- **Code-blind baseline** (5-fold CV, 55k candidates, never reads source): 13.2% R@1 / 32.4% R@10 = **43% / 61%** of SWE-Agent
- **Conditional file accuracy:** given the right subsystem, file-correct only 39.5–54.2%
- **Base-rate warning:** "always guess drivers" = 72.2% subsystem accuracy; agents' lift is +7.4pp at top level, +49.5pp at fine granularity. Regional metrics must be base-rate corrected.

## 7. Threats to validity (state before reviewers do)
1. Single benchmark
2. 136/250 bugs (version mismatch, survivorship bias)
3. n=34 leaked bugs
4. Leakage observation itself is not novel — CoHiKer reports it on kGym; ours is a replication with added rigor
5. Lexical reachability is a lower bound on solvability, not a true ceiling
6. Subsystem granularity is a researcher degree of freedom (3 definitions reported)
7. Contamination probe confounded — reported as a footnote only

## 8. Related work
LinuxFLBench · CoHiKer · SweRank · LocAgent · OrcaLoca · Agentless · kGym · Live-kBench ·
Annotation Artifacts in NLI (methodological ancestor) · You Cannot Fix What You Cannot Find

## 9. Conclusion
Progress in kernel FL is concentrated on the lexically-reachable subset. On the third of bugs with no lexical bridge, systems are near floor and no current method targets that regime.

---

## Artifacts to release
- `leakage detector` + 38 hand labels
- `code-blind baseline`
- `VERIFY.py` — independent verification suite (0 failures)
- corrected evaluation protocol + splits

---

## Writing plan
| Week | Deliverable |
|---|---|
| 1 | §2 Setup, §3 Leakage (results exist — just prose) |
| 2 | §4, §5, §6 (results exist — just prose) |
| 3 | §1, §7, §8, §9 + all figures |
| 4 | Polish, repo cleanup, arXiv |

**No new experiments required to submit.** Anything further is optional strengthening.
