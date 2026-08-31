# Krishank's Checklist — what only you can do

Updated as work progresses. Items marked 🔴 are blocking.

---

## 🔴 Blocking right now

| # | Task | Why it blocks | Effort |
|---|---|---|---|
| 1 | **Rotate the Gemini API key** you pasted in chat. Delete it in Google AI Studio, make a new one, put it in `.env` (gitignored). Never paste it again. | It is compromised. Also blocks me building the LLM system safely. | 5 min |
| 2 | **Fill `preflight/labeling_worksheet.csv`** (30 bugs; packets in `labeling_packets.md`). Key column: does the true root cause equal the fixed file? | Gates the entire fix≠fault analysis and bug-class stratification — the human core of the paper. | 2–3 days |
| 3 | **Download LinuxFLBench's per-version kernel sources** (Google Drive link in `data/LinuxFLBench/README.md`). I cannot fetch these. | Only 136/250 bugs are usable without them; blocks reproducing the published BM25 baseline. | 1–2 hrs |

## 🟡 Soon

| # | Task | Why |
|---|---|---|
| 4 | **Correct the retracted "47% metadata" claim** if you told your professor. Say: *"I found a tie-breaking bug in my own evaluation, fixed it, and the claim didn't survive."* | Integrity + it's a credibility gain. See `audit/AUDIT_FINDINGS.md`. |
| 5 | **Read the 5 papers** in `REFERENCES.md` reading order — especially arXiv 2607.00562 (published this month, closest competitor). | You must be able to say how your work differs. |
| 6 | **Verify the ⚠️ citations** in `REFERENCES.md` and fix the fabricated references in `paper_draft.md`. | The old draft has invented citations. Fix before anyone reads it. |
| 7 | **Decide LLM budget** (~$50–150) or confirm Gemini-only. | Determines how strong the audit's LLM claims can be. |
| 8 | Set up the GitHub repo (private for now), add `.gitignore` for `.env`, `data/linux/`, `audit/.cache/`. | Needed for the eventual public release. |

## 🔵 Ongoing — monitor weekly

- **arXiv alerts** for: `fault localization`, `issue localization`, `kernel bug`, `benchmark contamination`. This field moves monthly — you must know if someone scoops the audit angle.
- **"Cited by"** on LinuxFLBench + SweRank + LocAgent in Google Scholar — the fastest scoop-detector.
- **Send your professor a 3-line update every 2 weeks.** Specific, factual. This is what makes a strong December letter possible.

## 📚 Study list — concepts you must be able to defend

You will be asked about these. Don't just recognize them — be able to explain each in your own words:

1. **BM25** — why it's bag-of-words, and why that means word-order paraphrase can't affect it (this shaped our intervention design).
2. **Recall@k and MRR** — and why tie-breaking convention changes them (the bug that cost us a headline claim).
3. **Paired bootstrap CIs** — why we resample *bugs*, and why n=136 makes any effect under ~2pp noise.
4. **Differential/ablation validity** — why measuring a *drop* needs no ground-truth correctness. ← *your professor's question*
5. **Construct validity** — why no benchmark is ever "proven correct," only argued for.
6. **Selection/survivorship bias** — why using only bugs whose files still exist in a modern kernel skews results.
7. **Data contamination** — why 2003–2011 bugs are suspect for LLM evaluation, and how a temporal split controls it.
8. **KASAN / git bisect** — what evidence they give about *causal* origin vs. crash site.

## ✅ Done

- Pre-flight audit + go/no-go (94% crash≠fix, 67% fn-not-in-trace, 100% single-file, 48% component-token leak)
- Honest full-kernel evaluation harness (55,054 candidates)
- Audit harness: 5 systems × 8 interventions, paired bootstrap CIs
- Content-BM25 index (648k terms, 7.4M postings), cached and reproducible
- Found and fixed a tie-breaking bug that had inflated all earlier numbers
- `REFERENCES.md` with verification status; fabricated citations in the old draft identified
