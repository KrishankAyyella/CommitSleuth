# START HERE
*Ignore every other document. This is the whole thing.*

---

## The project in one sentence

> Everyone is building AI to find bugs in the Linux kernel, and they measure success with a test set called LinuxFLBench. **We found that a chunk of their scores comes from bug reports that already contain the answer** — so the AI looks smarter than it is.

That's it. That's the project.

---

## What we found (the one number that matters)

We took the **already-published results** of the top AI systems and split them into two groups:

| Bug reports that... | AI accuracy |
|---|---|
| ...mention the faulty file's name | **84%** |
| ...don't | **37%** |

Same AI. Same benchmark. The only difference is whether the report gave the answer away.

The best system in the world on this benchmark reports **52.4%**. On bugs that don't give the answer away, it's **44.8%**.

We proved our analysis is correct by reproducing their published numbers exactly (41.6% and 52.4%).

---

## Your ONE job right now

Open **`CHECK_THIS.csv`** (in the project folder). It has **38 rows**. Each row shows:

- a **word** we found in the bug report
- the **file** that was actually buggy
- the **sentence** where that word appeared

**Your job:** for each row, put **Y** or **N** in the last column.

- **Y** = the report is genuinely pointing at that file
- **N** = coincidence, the word just happens to appear

**Example (row 2):** the answer file is `net/core/dev_ioctl.c`, and the report says *"the problem is that **dev_ioctl()** does a copy_from_user..."* → that's clearly pointing at the file → **Y**

**Example (row 1):** the answer file is `.../mvm/mac80211.c`, and the word **mac80211** appears inside a crash dump as a module name → that's naming a *module*, not the file → probably **N**. Your call.

**Time: about 30 minutes.** No coding. Just reading.

**Why it matters:** our headline number depends on those 38 bugs being real. If most are Y, our finding holds. If most are N, we report a smaller number. Either way we need the truth.

> Forget `preflight/labeling_worksheet.csv` for now. That was for a different task. **`CHECK_THIS.csv` is the one.**

---

## API key

**You don't need it yet.** Nothing is blocked on it. Just rotate the old one (delete it in Google AI Studio, make a new one) because you pasted it in chat.

When we do need it, create a file called `.env` in the project folder containing:

```
GEMINI_API_KEY=your_new_key_here
```

and add `.env` to `.gitignore`. That's all.

---

## What to tell your professor tomorrow

Say these four things. Nothing more.

**1. The finding**
> "I found that the benchmark everyone uses ships the actual predictions of the top AI systems. So I re-analysed them for free. When you separate bugs whose report already names the faulty file from bugs that don't, the systems score 84% on the first group and 37% on the second. The state-of-the-art drops from 52.4% to 44.8%. This holds for all 16 published system configurations I tested."

**2. Why it's trustworthy**
> "I validated my analysis by reproducing two of their published numbers exactly — 41.6% and 52.4%. And it needs no API calls, so anyone can re-run it in seconds."

**3. What's next**
> "I'm hand-checking the 38 flagged bugs to make sure the detection is right, then extending the analysis to a second benchmark."

**4. The ask**
> "Does this methodology look sound to you? And would you be willing to supervise this toward a paper?"

**If she asks the hard question** — *"you're using the benchmark to criticise the benchmark, isn't that circular?"*:

> "No, because I never claim which file is truly buggy. I take the same systems, the same bugs, the same scoring, and only split them into two groups. Any difference between the groups can only come from the leakage. It's like spotting a student who memorised the answer key — you don't need to know the answers, you just reword the questions and see if the score collapses."

**Be honest about limits if asked:** one benchmark so far, 38 flagged bugs is small, and the detection is word-matching that you're hand-verifying this week.

---

## What's done (for your own confidence)

**High level:** we tried to build a bug-finder, found our own evaluation was broken, fixed it, and in fixing it discovered the whole field's evaluation has a problem. That discovery is now the project.

**Low level:**
- Rebuilt the evaluation to search all 55,054 kernel files (it was cheating on 205 before)
- Ran 5 systems × 8 experiments with proper statistics
- Found and fixed a bug in our own code that had inflated our numbers — and retracted the claim it produced
- Re-analysed 16 published AI systems; validated against 2 published numbers
- Read and compared against the competing 2026 papers

**You are ahead of schedule.** The hard part — finding something real — is done.
