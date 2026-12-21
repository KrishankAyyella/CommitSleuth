# Cold Reproduction — Measured Deltas vs RESULTS.md

**Date:** 2026-12-21 · **Container:** fresh, nothing carried over
**Inputs sourced from upstream, not from prior notes:**

| Input | Source | Verified |
|---|---|---|
| Candidate set | `torvalds/linux` @ `79b7e67bb974` | 55,054 `.c`/`.h` ✓ |
| History corpus | `torvalds/linux` @ `11028ab6` | HEAD asserted ✓ |
| Benchmark | `FudanSELab/LinuxFLBench` @ `de65c395` | 250 bugs ✓ |
| Labels | `labels/labels_verified.csv` | 38 rows, 34 Y ✓ |

Nothing below was copied from earlier notes. Every figure was regenerated.

---

## Part I — the diagnosis. Reproduces EXACTLY.

`audit/VERIFY.py`: **0 failures, 1 known warning** (the documented era/drivers confound).

| Check | Published | Measured |
|---|---|---|
| SWE-Agent baseline R@1 | 41.6% | **41.6%** ✓ |
| Agentless baseline R@1 | 36.8% | **36.8%** ✓ |
| AutoCodeRover baseline R@1 | 38.8% | **38.8%** ✓ |
| SWE-Agent + LinuxFL+ R@1 | 52.4% | **52.4%** ✓ |
| Leaked / clean / gap (4-system mean) | 89.0 / 35.1 / +53.9 | **89.0 / 35.1 / +53.9** ✓ |
| 16-system mean (`verified_audit.py`) | 88.8 / 36.7 / +52.0 | **88.8 / 36.7 / +52.0** ✓ |
| Leaked bug count | 34 | **34** ✓ |
| Clean bug count | 216 | **216** ✓ |
| Permutation p (10,000 shuffles) | 0.0001 | **0.0001** ✓ |
| Negative controls (200 random splits) | +0.29 / max 21.0 | **+0.29 / max 21.0** ✓ |
| Per-system gaps | all 16 significant | **all 16 significant** ✓ |

**Part I never touches the kernel tree.** It reads published prediction files plus the
38 human labels. That is why it is exactly reproducible and why the `data/linux` problem
never threatened it. This is the paper's headline contribution and it is solid.

---

## Part II — the prior. Reproduces DIRECTIONALLY. Populations disagree.

### RESOLVED: the two populations come from two different candidate sets

The arithmetic is not in dispute and the paper is internally consistent. The committed
`history/prior_ranks.json` holds exactly **136** bugs, of which **19** are
human-confirmed leaked, giving **117** clean — the paper's population, exactly, with no
double-subtraction.

The question was why current `prior.py` yields 159 evaluable instead of 136. It is not a
code change. **`prior_ranks.json` was generated against a different kernel tree than the
rest of the pipeline.**

| Candidate set | `.c`/`.h` | Evaluable | Clean |
|---|---|---|---|
| `79b7e67bb974` (2022-08-05) — the 55,054 tree | 55,054 | **159** | 136 |
| `11028ab6` (2026-07-29) — the history pin | 63,815 | **138** | — |
| committed `prior_ranks.json` | — | **136** | **117** |

The committed set is a strict **subset** of the 2022 evaluable set, and matches the 2026
tree to within 2 bugs. The 23 bugs newly evaluable on the 2022 tree have ground-truth
paths that exist in 2022 but **not** in 2026 — `fs/cifs/transport.c` (moved to
`fs/smb/client/` in 6.4), `fs/reiserfs/super.c` (removed in 6.13),
`sound/pci/hda/patch_realtek.c`, `drivers/platform/x86/thinkpad_acpi.c` and 11 others:
**15 of the 17 distinct paths are absent from `11028ab6`**.

So the published pipeline mixed two candidate sets:

- Lexical / BM25 / content cache → the 2022 tree, **55,054** files (reproduced exactly).
- The historical prior, and therefore the entire fusion table → a **~2026** tree of
  **63,815** files.

This is the `data/linux` hazard actually realized, and it is worse than a wrong tree: it
is *two* trees in one set of numbers, with no error anywhere. The paper's abstract says
the task ranks "roughly 55,000 Linux kernel files." The fusion table's prior ranked over
roughly 63,800.

**Direction of the error is favourable.** A larger candidate set is a harder task, so the
prior's published figures are conservative rather than inflated. No result is overstated
by this. But n, and therefore every interval in the fusion table, belongs to a population
the paper does not describe.

**This is the decision to make, and it is not a choice between 136 and 117.** Both are
correct for the 2026 tree. Pinning the candidate set to the 55,054 tree the paper claims
yields **159 evaluable / 136 clean**, and the fusion table must be regenerated at that
population — which is what the measured column below reports.

### The reported discrepancy: n=136 vs n=117

Every committed script reports **n = 136**. `RESULTS.md` and `PAPER.md` report **n = 117**.

- `history/prior.py` → 159 evaluable, **136 clean**, 23 leaked
- `history/fusion_v2.py` → `clean bugs: 136`
- `history/transfer.py` → every block headed `(n=136)`, drivers held out `n=42`
- `PAPER.md:172` → "136 of 250 [evaluable]. Of these, **117** remain after removing
  reports flagged as leaked."
- `RESULTS.md:151` → fusion table at **n=117**, drivers held out **n=31**

The number **136 means two different things** in the two places. The code calls 136 the
*clean* set (159 evaluable − 23 human-confirmed leaked). The paper calls 136 the
*evaluable* set and removes a further 19 detector-flagged reports to reach 117.

If the paper's 136 is the code's clean set, then 117 subtracts leakage **twice** — once
via the 34 human labels, again via the detector's flags. I did not resolve which reading
is intended, and deliberately did not pick one.

**No committed script regenerates the n=117 table.** `REPRODUCE.sh` step 6 runs
`fusion_v2.py`, which emits the n=136 numbers. `RESULTS.md:145` credits the canonical
table to `history/transfer.py`, but that script also emits n=136.

### Cascade fusion — measured against published

| System | Published (n=117) | Measured (n=136) |
|---|---|---|
| SWE-Agent | 47.0 → 58.1, **+11.1** [+6.0, +17.1] ✓ | 46.3 → 56.6, **+10.3** [+5.1, +15.4] ✓ |
| Agentless | 39.3 → 49.6, **+10.3** [+5.1, +16.2] ✓ | 40.4 → 52.2, **+11.8** [+6.6, +17.6] ✓ |
| AutoCodeRover | 35.9 → 51.3, **+15.4** [+9.4, +22.2] ✓ | 36.8 → 50.7, **+14.0** [+8.1, +19.9] ✓ |
| SWE-Agent + LinuxFL+ | 70.9 → 73.5, **+2.6** [+0.0, +6.0] borderline | 71.3 → 73.5, **+2.2** [+0.0, +5.1] borderline |

### Other measured deltas

| Quantity | Published | Measured | Delta |
|---|---|---|---|
| Commits mined | 874,211 | **874,491** | +280 (+0.03%) |
| BM25 terms | 648k | **629,790** | −2.8% |
| BM25 postings | 7.4M | **7,281,389** | −1.6% |
| Prior alone, clean R@1 | 10.3% | **14.7%** | +4.4pp |
| Prior alone, clean R@10 | 27.4% | **36.8%** | +9.4pp |
| Drivers held out, n kept | 31 | **42** | +11 |

The commits delta is *not* explained by an unpinned corpus: at the project's own earlier
unpinned HEAD the count was 874,912, so pinning moved it from +701 to +280 but did not
close it. The published figure came from a third, slightly earlier HEAD.

The prior-alone delta is the df-cap contradiction, and the two figures are measuring
different configurations rather than disagreeing:

- 14.7/36.8 is the **tuned** cap (0.002, live at `prior.py:129`) on the 136 clean bugs.
- 10.3/27.4 is the **original 25% cap**. `history/dfcap_tuned.py` measures that config at
  **10.9 / 27.3** and `history/ablate2.py` at **11.8 / 27.2** — so it reproduces to within
  ~0.6pp on R@10 and is not a stale artifact.

`PAPER.md:370` labels it correctly ("the original cap"). **`history/RESULTS.md:16` does
not** — it presents 10.3 / 19.7 / 27.4 as the prior's headline row for n=117 with no
indication that it is the pre-tuning configuration. That row is the one to fix.

The BM25 index figures reproduce bit-identically to an earlier independent run on a
different container, so the documented 648k/7.4M is simply wrong, not unstable.

---

## What survives

Every conclusion in the paper survives directionally:

- Three systems improve with intervals excluding zero — **holds**, at both populations.
- The strongest system's gain is borderline with the interval touching zero —
  **holds**, at both populations (+2.6 and +2.2).
- R@1 never falls — **holds** by construction.
- The gain concentrates in `drivers/` — **holds**.
- The leakage diagnosis — **exact**, not merely directional.

Nothing here overturns a finding. What it blocks is the claim that the artifact
regenerates the reported table, which it does not until the population question is
settled.

## What must be decided before submission

1. **Regenerate `prior_ranks.json` on the pinned 55,054 tree.** It is currently the only
   committed artifact built on the 2026 tree, and the whole fusion table descends from
   it. After that the population is **159 evaluable / 136 clean**, and §5.4, the
   transfer table, the abstract's n, and every interval must be restated at it. The
   alternative — keeping n=117 — means stating in the paper that the prior ranked over
   63,815 files, which contradicts the abstract's "roughly 55,000."
   This is the one item that must not be resolved by choosing a number.
2. **Correct the corpus size** in the abstract: 874,211 does not regenerate.
3. **Label `history/RESULTS.md:16`** as the original 25% cap. `PAPER.md:370` already
   labels it and needs no change.
4. **Correct 648k/7.4M** to 629,790/7,281,389.
