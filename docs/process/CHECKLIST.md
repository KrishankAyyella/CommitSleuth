# Current Checklist
*Taxonomy dropped. Replaced with objective analysis — which produced a better result.*

---

## THE NEW HEADLINE FINDING (objective, no labelling required)

**Systems know roughly where to look, and fail at the last step.**

| System | Right **file** | Right **subsystem** | Gap |
|---|---|---|---|
| SWE-Agent | 34.3% | **72.7%** | **+38.4 pp** |
| Agentless | 28.7% | **72.7%** | **+44.0 pp** |
| AutoCodeRover | 32.4% | 63.9% | +31.5 pp |
| SWE-Agent + LinuxFL+ | 44.9% | **82.9%** | +38.0 pp |

Where wrong answers land (SWE-Agent, leak-free bugs): 34.3% exactly right, 25.0% right *directory* wrong file, 13.4% right subsystem wrong directory, only 27.3% completely elsewhere.

**Why this matters more than the taxonomy would have:** it is computed, reproducible, needs no expert judgement — and it points directly at a method. There is ~38 points sitting in the final within-subsystem choice.

### Supporting objective correlates
- Crash dump present → **worse** (27.9% vs 33.6%) — independently confirms our earlier crash-signal result
- `Regression = Yes` → worse (25.6% vs 35.7%)
- Component missing/"Other" → worse (22.2% vs 32.8%)
- `net` (12.5%) and `fs` (25.0%) much harder than `drivers` (34.8%)
- Directory size barely matters (28.9% / 33.9% / 32.6%) — **the haystack isn't the problem; discrimination is**

### Plus, from the headroom analysis
Oracle picking the best agent per bug: **51.9%** vs best single agent **34.3%** → **+17.6 pp** available from selection alone. Agents disagree on 22–30% of bugs.

**Two objectively-motivated Track 2 targets now exist, both derived from measurement rather than guesswork.**

---

## ✅ DONE
- [x] Leakage audit, human-verified (88.8% vs 36.7%, 16 systems)
- [x] Confound controls (length, subsystem, within-subsystem +49.1pp)
- [x] Retracted the inflated metadata claim; fixed the tie-breaking bug
- [x] Revised the 94% crash claim (now: 0/15, n small — never quote 94%)
- [x] Killed the crash-site heuristic hypothesis (0% Top-1) — 10 minutes, saved weeks
- [x] Contamination probe (older bugs score higher: 35.2% → 30.0% → 24.1%)
- [x] Headroom / oracle analysis (+17.6pp)
- [x] **Failure geometry — replaces the taxonomy** (+38pp granularity gap)
- [x] ~~Manual failure taxonomy~~ **DROPPED** — no expert validation available
- [x] **Strictness sweep + lower-bound argument** — removes all remaining labelling needs

### Strictness sweep result (why no more labelling is needed)

| Leakage definition | n leaked | leaked | clean | gap | 95% CI |
|---|---|---|---|---|---|
| D1 full path only | 2 | 100.0% | 41.9% | +58.1 | — |
| D2 + basename | 5 | 95.0% | 41.3% | +53.7 | [+42.9,+62.1]* |
| **D3 + strong stem** *(paper)* | 38 | 83.6% | 35.0% | **+48.5** | [+38.8,+57.1]* |
| D4 + any stem | 72 | 75.7% | 28.9% | +46.8 | [+38.1,+54.5]* |
| D5 + method name | 93 | 66.9% | 27.9% | +39.1 | [+30.4,+48.0]* |
| D6 + any path component | 141 | 54.8% | 26.4% | +28.4 | [+19.5,+37.5]* |

**Significant under every definition.** And the clean column falls monotonically
(41.9 → 26.4%) as the definition loosens — exactly the signature the lower-bound
argument predicts, which is empirical support for it.

---

## 🔴 KRISHANK — do these

**NO LABELLING REQUIRED. NONE. From you or your professor.**
The 38 labels you already did are sufficient and final — they fix detector
precision at 89.5%. Everything else is now computed. `CHECK_THIS_ROUND2.csv`
and `TAXONOMY_SHEET.csv` are **cancelled** — delete them.

**Optional downloads** (they strengthen the paper; the paper works without them):
- [ ] kGym dataset (KGym NeurIPS 2024 / arXiv 2407.02680) — adds cross-benchmark generality
- [ ] Per-version kernel sources (Drive link in `data/LinuxFLBench/README.md`) — unlocks 250 bugs instead of 136

**Housekeeping (5 minutes):**
- [ ] Delete the leaked Gemini key
- [ ] Read CoHiKer §4.1.1 + Table 4
- [ ] Set up the GitHub repo (private), `.gitignore` for `data/linux/`, `audit/.cache/`, `.env`

---

## 🔵 ME — next up

**Track 1 (floor):**
- [ ] Package the leakage detector as a released tool (your reusable artifact)
- [ ] kGym replication — *waiting on data*
- [ ] Population comparison Bugzilla vs syzbot — *waiting on data*
- [ ] Fold recall results in once Round-2 labels land
- [ ] Method-level (not just file-level) analysis

**Track 2 (ceiling) — now objectively motivated:**
- [ ] **Two-stage localization**: exploit the +38pp granularity gap — predict subsystem, then discriminate within it
- [ ] **Agent selector**: exploit the +17.6pp oracle gap — learn which system to trust per bug
- [ ] Test both against published baselines on the leak-controlled subset, with CIs

---

## 🟣 PROF. BOLLAVARAPU — asks (no labelling work)

- [ ] Sign off on **dropping the manual taxonomy** in favour of objective failure geometry
- [ ] Sanity-check the **lower-bound argument**: missed leaks land in the clean group and shrink the gap, so the reported gap is a lower bound and recall need not be measured. Is that sound?
- [ ] Sanity-check the **granularity-gap interpretation**: does "right subsystem, wrong file 38% of the time" fairly motivate a two-stage method?
- [ ] **Venue**: workshop (LLM4Code / DL4C) or conference short paper?
- [ ] Agree the **mid-October kill date** for Track 2
- [ ] Co-authorship + recommendation letter (applications due Dec 2026)

---

## One line for the meeting

> *"I dropped the part of the plan that depended on my own subjective judgement, and replaced it with a computed analysis — which turned out stronger. Systems pick the right subsystem 73% of the time but the right file only 34% of the time. That 38-point gap is measurable, reproducible, and tells us exactly where to build."*
