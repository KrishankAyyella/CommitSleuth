# Reference Papers — CrashLocator

Living list. **Verification status is explicit** so nothing enters the paper unchecked.

- ✅ **verified** — I retrieved this via search this session; title/venue/ID as shown.
- ⚠️ **from memory** — believed correct but *not* verified this session. **Krishank must confirm** ID, authors, venue, year before citing.

> Rule: never cite a ⚠️ entry until you have opened it yourself. Bad citations are the fastest way to lose a reviewer.

---

## Tier 1 — Base papers (the project stands directly on these)

| Paper | ID | Why it matters | Status |
|---|---|---|---|
| **Benchmarking and Enhancing LLM Agents in Localizing Linux Kernel Bugs** (LinuxFLBench + LinuxFL+), FudanSELab | [arXiv:2505.19489](https://arxiv.org/abs/2505.19489) | **The benchmark we audit.** Source of SWE-Agent R@1 0.416, BM25 0.168/MRR 0.231, LinuxFL+ 0.524. Read in full. | ✅ |
| **Assessing the Impact of Code Changes on the Fault Localizability of LLMs**, ICST 2026 | [arXiv:2504.04372](https://arxiv.org/abs/2504.04372) | The robustness gap: semantic-preserving mutations break LLM localization in **78%** of cases. Closest methodological sibling. | ✅ |
| **SweRank: Software Issue Localization with Code Ranking** | [arXiv:2505.07849](https://arxiv.org/abs/2505.07849) | Cheap retrieval matching agents (general repos). Defines what our kernel angle must differ from. | ✅ |
| **LocAgent: Graph-Guided LLM Agents for Code Localization**, ACL 2025 | [arXiv:2503.09089](https://arxiv.org/abs/2503.09089) | Code-graph localization at ~86% lower cost; 92.7% file-level. The graph idea, already done for Python. | ✅ |

## Tier 2 — Kernel-specific

| Paper | ID | Note | Status |
|---|---|---|---|
| Towards Better Linux Kernel Fault Localization (contrastive reasoning + hierarchical context) | [arXiv:2607.00562](https://arxiv.org/html/2607.00562) | **Published Jul 2026 — closest competitor.** Read early; differentiate deliberately. | ✅ |
| KGym / CrashFixer: platform + dataset for kernel crash resolution, NeurIPS 2024 | [arXiv:2407.02680](https://arxiv.org/pdf/2407.02680) | syzbot-derived kernel bug dataset; GCP-dependent. | ✅ |
| Live-kBench: self-evolving kernel crash benchmark | [arXiv:2602.02690](https://arxiv.org/html/2602.02690v3) | **Contamination-resistant, time-aware.** Does for *resolution* what we propose for *localization*. Must cite + differentiate. | ✅ |
| RGym: Rethinking Kernel Program Repair | [arXiv:2511.15757](https://arxiv.org/html/2511.15757) | Kernel repair benchmark without GCP lock-in. | ✅ |
| KernelGPT: Enhanced Kernel Fuzzing via LLMs, ASPLOS 2025 | [PDF](https://yangchenyuan.github.io/files/ASPLOS25-KernelGPT.pdf) | 24 new kernel bugs, 11 CVEs. Evidence the area is real. | ✅ |
| Patch-to-PoC: agentic LLM systems for kernel N-day reproduction | [arXiv:2602.07287](https://arxiv.org/html/2602.07287) | Agentic kernel security. | ✅ |
| Characterizing and Mitigating False-Positive Bug Reports in the Linux Kernel | [arXiv:2605.07678](https://arxiv.org/html/2605.07678) | ~65% of syzkaller bugs lack PoC — relevant to ground-truth quality. | ✅ |
| CMind: An AI Agent for Localizing C Memory Bugs | [arXiv:2601.14434](https://arxiv.org/pdf/2601.14434) | C memory-bug localization; adjacent method. | ✅ |

## Tier 3 — Validity, contamination, robustness (our methodology)

| Paper | ID | Note | Status |
|---|---|---|---|
| You Cannot Fix What You Cannot Find! FL bias in APR benchmarking | [IEEE 8730164](https://ieeexplore.ieee.org/document/8730164/) | Precedent that FL setup biases conclusions. Anchors our validity argument. | ✅ |
| AutoCrashFL: industrial-scale crash **root cause** localization | [arXiv:2510.22530](https://arxiv.org/html/2510.22530) | Crash root-cause ≠ crash site. Directly supports our fix≠fault thesis. | ✅ |
| SemLoc: Structured Grounding of Free-Form LLM Reasoning for FL | [arXiv:2603.29109](https://arxiv.org/pdf/2603.29109) | Grounding LLM reasoning in code structure. | ✅ |
| Fixing Security Vulnerabilities with AI in OSS-Fuzz, ICSE-SEIP | [arXiv:2411.03346](https://arxiv.org/abs/2411.03346) | **Real deployment**: 61–72% plausible patches, ~15% resolved, patches merged. Our "why it matters." | ✅ |
| CLARC: C/C++ Benchmark for Robust Code Search | [arXiv:2603.04484](https://arxiv.org/pdf/2603.04484) | C-language retrieval robustness. | ✅ |

## Tier 4 — Agents & retrieval context

| Paper | ID | Status |
|---|---|---|
| OrcaLoca: LLM agent framework for issue localization, ICML 2025 | [arXiv:2502.00350](https://arxiv.org/html/2502.00350) | ✅ |
| AgentFL: scaling LLM-based FL to project-level context | [arXiv:2403.16362](https://arxiv.org/pdf/2403.16362) | ✅ |
| CORE-Bench: code retrieval in the era of agentic coding | [arXiv:2606.11864](https://arxiv.org/pdf/2606.11864) | ✅ |
| Adoption of CLI AI coding agents (Microsoft rollout study) | [arXiv:2607.01418](https://arxiv.org/pdf/2607.01418) | ✅ |
| AwesomeLLM4SE — survey/link collection | [GitHub](https://github.com/iSEngLab/AwesomeLLM4SE) | ✅ |

## Tier 0 — MUST CITE (found in adversarial lit audit, 2026-08-05 — see `LIT_AUDIT.md`)

*These are classical IR-BL papers that directly precede our claims. Omitting them is the most
likely cause of a "the authors missed the key prior work" rejection.*

| Paper | Overlaps | Where to cite | Status |
|---|---|---|---|
| **Potential Biases in Bug Localization: Do They Matter?** — Pavneet Singh Kochhar, Yuan Tian, David Lo, **ASE 2014**, doi:10.1145/2642937.2642997 | **Our §3 leakage finding.** Names "already localized reports" — bug reports that explicitly specify the buggy file. **Critical.** | Abstract, §3 opening, §8 | ✅ |
| **Learning to Rank Relevant Files for Bug Reports Using Domain Knowledge** — Xin Ye, Razvan Bunescu, Chang Liu, **FSE 2014**; extended as *Mapping Bug Reports to Relevant Files*, **TSE 2016** | **Our §5 method.** LTR fusing lexical similarity with bug-fixing recency/frequency (history features) + feature ablation. | §5 opening, §5.5, §8 | ✅ |
| **Are Bug Reports Enough for Text Retrieval-Based Bug Localization?** — Chris Mills, Jevgenija Pantiuchina, Esteban Parra, Gabriele Bavota, Sonia Haiduc, **ICSME 2018** (TCSE Distinguished Paper) | **Our §4.1 lexical reachability** = their "localization hints"; also bears on §4.3 code-blind. | §4.1 definition, §4.3, §8 | ✅ |
| Are datasets for IR-based bug localization techniques trustworthy? — Kim & Lee, **EMSE 2021** | Ground-truth quality (~18.6% of reports linked to non-buggy files). Supports our §6 threat. Lower severity. | §6 | ✅ |

## Tier 5 — Classics (verified 2026-08-05)

| Paper | Note | Status |
|---|---|---|
| **CrashLocator: Locating Crashing Faults Based on Crash Stacks** — Rongxin Wu, Hongyu Zhang, Shing-Chi Cheung, **Sunghun Kim**, ISSTA 2014, doi:10.1145/2610384.2610386 | Call-graph expansion from crash stacks; ACM SIGSOFT Distinguished Paper. **Corrected:** the fourth author was previously listed as "Lyu" — that was wrong. It is **Sunghun Kim**. | ✅ |
| **BugLocator** — Jian Zhou, Hongyu Zhang, David Lo, "Where should the bugs be fixed? More accurate information retrieval-based bug localization based on bug reports", **ICSE 2012, pp. 14–24** | Canonical IR-based FL baseline (rVSM + similar-bug evidence). Venue/authors confirmed. | ✅ |
| **BLUiR** — Ripon K. Saha, Matthew Lease, Sarfraz Khurshid, Dewayne E. Perry, "Improving bug localization using structured information retrieval", **ASE 2013** | Structured IR baseline used by LinuxFLBench. Full author list confirmed. | ✅ |
| Okapi BM25 — Robertson & Walker, SIGIR 1994, "Some simple effective approximations to the 2-Poisson model for probabilistic weighted retrieval" | Scoring function. Standard citation; confirm exact page range at typesetting time. | ✅ |
| **AmaLgam** — Shaowei Wang, David Lo, "Version history, similar report, and structure: putting them together for improved bug localization", **ICPC 2014, pp. 53–63** | **The closest prior art to our method.** Must be cited prominently and conceded in the abstract. | ✅ |

---

## Known citation errors to fix in `paper_draft.md`

The existing draft contains fabricated/garbled references — **delete or correct all of these**:

- "BLIM ... Sinha, Chandra, Gehani — fault localization using value replacement" — conflated/incorrect.
- "Le, Nishi, Su — Deep specification mining, ICSE 2015" — cited for neural ranking; wrong paper for that claim.
- "ChromaDB ... arXiv:2304.12602" with a long invented author list — **fabricated**.
- "Sentence-BERT ... EMNLP-CONLL" — venue is EMNLP-IJCNLP 2019.
- BugLocator attributed to ISSTA with wrong author list — it is Zhou, Zhang, Lo, ICSE 2012.

## Reading order for Krishank

1. LinuxFLBench (2505.19489) — the benchmark you're auditing
2. Towards Better Linux Kernel FL (2607.00562) — closest competitor
3. Fault Localizability under code changes (2504.04372) — our methodology's sibling
4. Live-kBench (2602.02690) — contamination-resistant design
5. SweRank + LocAgent — what "cheap beats agents" already established
