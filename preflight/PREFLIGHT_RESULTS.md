# Phase 0 — Pre-flight Results & Go/No-Go

*Question: before committing the capstone to the "audit + valid reformulation" direction, does the data actually support the thesis that current kernel FL measures a proxy (fix-site + metadata + memorization), not fault understanding?*

**Verdict: GO.** The automatable evidence already supports every pillar of the thesis, on LinuxFLBench's own data, before any manual labeling.

---

## What the data shows (run `preflight/analyze_preflight.py` to reproduce)

| Measurement | Result | Which assumption it dents |
|---|---|---|
| Bugs whose crash text names a file, but the **fix is in a different file** | **94%** (17/18) | "Crash points to the fault" — no, it points to the *victim* |
| Bugs where the **fixed function is absent from the crash trace** | **67%** (32/48) | Crash-frame propagation chases a misleading signal |
| Ground-truth fixes that are **single-file** | **100%** (250/250) | "A bug has *a* location" is hard-coded; multi-site bugs can't even be represented |
| Fix paths that contain the **Component metadata token verbatim** | **48%** (121/250) | Half the "skill" is a trivial metadata string match |
| Report-date distribution | mostly **2003–2011** (only 2 after 2019) | Reports are ancient & public → memorization/contamination is very plausible |

**Concrete examples of victim ≠ culprit** (from the run):
- Bug 196743: crash in `.../pcie/tx.c`, fix in `.../mvm/mac80211.c`
- Bug 50491: crash in `include/linux/kref.h`, fix in `drivers/edac/i7core_edac.c`
- Bug 90521: crash in `kernel/irq/handle.c`, fix in `drivers/gpio/gpio-crystalcove.c`

## Honest caveats (do not overclaim)

- **Small n on the crash metrics** (18 file-level, 48 function-level) — only 22% of LinuxFLBench bugs carry a crash trace. So these are a *strong preliminary signal*, not the final number. This is itself an argument for Phase 3: a **post-cutoff syzbot** set, where nearly every bug has a sanitizer crash, gives robust n *and* contamination control.
- Parsing is **heuristic** (regex on crash text / patch). The manual pass below verifies a sample by hand.
- The "single-file 100%" is how the benchmark *encodes* ground truth; the real fixes sometimes touched more files. That's exactly the point — the benchmark discards it.

## Decision criteria (met)

Proceed if (a) fix ≠ crash-site divergence is clearly common, and (b) a metadata ablation meaningfully moves accuracy. Both hold: 94%/67% divergence, and Component alone already accounts for +7.2pp R@1 in the existing README results plus a 48% verbatim leak. **→ Commit to the direction.**

---

## Division of labor — this week

### YOU (the irreplaceable part — ~2–3 focused days)
1. Open `preflight/labeling_worksheet.csv` (30 bugs; read the matching packet in `preflight/labeling_packets.md`). For each bug, fill the four `[FILL]` columns:
   - **root_cause_file** — after reading the description + patch, where does the defect *actually* originate?
   - **root_cause == fix_file?** (Y/N) — the key column. This is the human-verified version of the 94% number.
   - **bug_class** — simple / race / UAF / leak / logic / other.
   - **notes** — one line of reasoning (this is what makes it defensible research, and what your professor's letter can cite).
2. Spot-check 5 of my parsed crash/fix rows against the raw report (via the URL) to confirm my regexes aren't lying.
3. Ops: make the GitHub repo private-ready, and confirm you can spin up a cloud box (for Phase 3's syzbot + sanitizer work later).

### YOUR PROFESSOR (one 30-min checkpoint)
- Show her this memo + the worksheet design. Ask two things: *is the causal-origin labeling protocol defensible, and does the "measuring a proxy" framing hold up as a validity argument?* Her sign-off here is what makes the eventual critique credible — and gives her something specific to write about later.

### ME (next, on your green light)
- **Phase 1:** rewrite the evaluation to rank over the *full* kernel and reproduce the published BM25 (~0.168 R@1), so every later number is trustworthy.
- Then **Phase 2:** build the intervention suite (metadata ablation, paraphrase, identifier mutation) and start mining the post-cutoff syzbot set.

---

## Files in this folder
- `analyze_preflight.py` — reproducible analysis + worksheet generator
- `preflight_stats.json` — the numbers above, machine-readable
- `labeling_worksheet.csv` — your 30-bug labeling sheet (fill the `[FILL]` columns)
- `labeling_packets.md` — human-readable packet (title, description, patch, parsed crash) for each of the 30 bugs
- `PREFLIGHT_RESULTS.md` — this memo
