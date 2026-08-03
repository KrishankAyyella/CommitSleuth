# Pitch Cheat Sheet — keep open during the meeting

## The one-liner
There's a gold rush to build AI that finds bugs in the Linux kernel. I found evidence the benchmark everyone trusts is misleading — the AI scores high via metadata leaks + memorized old bugs, not code understanding. I want to prove it and build an honest benchmark.

## Open with this (adapt to your voice)
"Professor, you taught me OS — so you know finding which file has a bug in a million-line kernel is brutal. There's a wave of AI claiming to do it automatically, all scored on one benchmark. I spent a week auditing it, and I think it's misleading: 94% of the time the crash points to a *different* file than the one that gets fixed, and half the answers are leaked in the metadata."

## The 3 numbers (your credibility — show the memo)
- **94%** — crash-naming bugs are fixed in a *different* file than the crash points to → graded on the wrong thing
- **48%** — fix paths literally contain the Component metadata tag → the answer is leaked
- **2003–2011** — most bugs are old + public → the AI likely memorized them
- (Backup: **67%** of fixed functions never appear in the crash trace; benchmark is **100%** single-file → can't represent hard bugs)

## The plan — two moves
1. **Deconstruct:** controlled experiments (hide metadata, reword report, use unseen bugs) → measure how much "accuracy" is real vs. shortcut.
2. **Reconstruct:** an honest benchmark — recent unseen bugs (syzbot) + ground truth based on true root cause, not patch location.

## Why it's for HER
Kernel fault localization = **vulnerability triage** (security) + a question of whether the **ML evaluation is even valid** (applied ML). Her exact intersection.

## The ask (say it explicitly)
"I'd like you to supervise this. I do the work and update you every 2 weeks; I need your methodology feedback at 4 checkpoints. I'm hoping for a co-authored paper and a recommendation letter for Fall-2027 applications."

## Q&A ready
- *Just criticizing others?* → Critique **+ a fix**: first rigorous measurement in kernel FL + a corrected benchmark.
- *Been done?* → Method exists for code-gen benchmarks / general FL; nobody applied it to the kernel, where effects are strongest. That's my novel slice.
- *Effect disappears with data?* → Null result is still publishable; pre-flight says it won't; the honest benchmark stands regardless.
- *Feasible?* → Yes — analysis + curation, not huge compute; prototype + pre-flight already done.

## Don't
- Don't say "AI is useless" or "I'll revolutionize the field." Say **inflated / misleading**, never "fraud."
- Don't wing the ask. State supervision + letter out loud.

## Bring
- `PREFLIGHT_RESULTS.md` (the numbers) · `labeling_worksheet.csv` (shows you're already executing) · the phase plan.
