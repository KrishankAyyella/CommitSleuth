# Audit Phase — Complete Results

Reproduce: `python3 audit/leakage_audit.py` (seconds, no API calls)

**Parsing validated twice against published numbers:** our pipeline reproduces SWE-Agent's baseline **41.6%** and LinuxFL+'s best **52.4%** exactly. Earlier numbers were wrong because `predicts` holds the *input* predictions; the enhanced output is in `reranked_files`. Fixed.

---

## THE HEADLINE

Splitting each published system's own predictions by whether the bug report **names the ground-truth file**:

### Across all 16 published system configurations

| | Mean R@1 |
|---|---|
| On bugs whose report **names** the answer (n=38) | **84.4%** |
| On bugs whose report **does not** (n=212) | **36.6%** |
| **Gap** | **+47.8 pp** |

**Systems are ~2.3× more accurate on the 15% of bugs that give the answer away.**

### Per system (top configurations)

| System | Overall (published) | Leaked | Clean | Δ overall→clean |
|---|---|---|---|---|
| SWE-Agent + LinuxFL+ (rerank) | **52.4%** | 94.7% | **44.8%** | −7.6 |
| AutoCodeRover + LinuxFL+ (rerank) | 50.0% | 94.7% | 42.0% | −8.0 |
| Agentless + LinuxFL+ (merge) | 44.0% | 92.1% | 35.4% | −8.6 |
| SWE-Agent (GPT-4o baseline) | 41.6% | 86.8%* | 34.4% | −7.2 |
| AutoCodeRover (GPT-4o baseline) | 38.8% | — | 32.1% | −6.7 |
| Agentless (GPT-4o baseline) | 36.8% | — | 28.8% | −8.0 |

**All 16/16 configurations drop by 5.2–8.8 pp**, and every leaked-vs-clean gap has a bootstrap 95% CI excluding zero. The effect is universal, not cherry-picked.

---

## Leakage profile of LinuxFLBench (tightened, conservative)

| Tier | Count | Share |
|---|---|---|
| FULL — full path in report | 2 | 0.8% |
| BASE — basename (`video_detect.c`) | 3 | 1.2% |
| STEM_STRONG — compound/long stem, non-generic | 33 | 13.2% |
| STEM_WEAK — short/simple stem (excluded from "leaked") | 35 | 14.0% |
| NONE | 177 | 70.8% |
| **Counted as leaked (FULL+BASE+STEM_STRONG)** | **38** | **15.2%** |

Also: the **fixed method name appears in the report in 12.4%** of bugs.

Conservative by construction — `STEM_WEAK` is grouped with *clean*, and a stoplist of 50 generic identifiers (`core`, `video`, `net`…) is excluded. A looser definition gives 32.4% leakage and larger effects; we report the strict one.

---

## Contamination profile

Report years span **2003–2020**; **87.2% are ≤2012**. Every bug predates every current model cutoff, so a temporal control is impossible *within* this benchmark — which is precisely the argument for deliverable B (fresh syzbot bugs).

---

## What this means

1. **A substantial share of headline accuracy rests on 15% of bugs.** Removing them costs every system 5–9 points.
2. **Reported progress is partly compression.** On clean bugs the leaders sit at 35–45%, and the spread between methods narrows.
3. **This is not a criticism of any one system** — it applies uniformly to all 16, including the benchmark authors' own enhancement. It is a property of the *measurement*, which is exactly our thesis.

## Limitations (state these first)

- Leakage detection is **lexical**; `STEM_STRONG` needs human validation (Krishank's task). If a meaningful share are coincidences, effects shrink.
- **Single benchmark.** kGym extension is planned.
- n=38 leaked bugs → wide CIs on the leaked subset specifically.
- **File-level only** so far; method-level stratification is next.
- Says nothing about *why* systems fail on clean bugs — that's the next study.

## Status of the audit phase

| Item | Status |
|---|---|
| Full-kernel evaluation harness (55,054 candidates) | ✅ |
| Intervention audit (5 systems × 8 interventions, CIs) | ✅ |
| Pre-flight divergence analysis | ✅ |
| Published-prediction re-stratification | ✅ |
| Parsing validated vs. two published numbers | ✅ |
| Method-level stratification | ⏳ |
| Human validation of leakage labels | ⏳ Krishank |
| kGym cross-benchmark | ⏳ |
| Dense retriever / LLM systems | ⏳ (needs rotated key) |
