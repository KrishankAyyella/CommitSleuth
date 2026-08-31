# CINS 2026 — Venue Analysis and Submission Strategy

Compiled 11 August 2026. Everything below is sourced; links at the end.
Where I could not verify something, it is marked **UNVERIFIED** rather than guessed.

---

## 1. Which conference this is

**CINS 2026 — 4th International Conference on Computational Intelligence and
Network Systems**, Department of Computer Science, BITS Pilani Dubai Campus,
29–30 October 2026, hybrid. Official site `cins2026.com`.

There is a second, unrelated "CINS" run by Sigma Xplore. It is not this one.
Confirm any link you follow points at `cins2026.com` or a BITS Pilani domain.

### Legitimacy: it is a real conference

- Peer review runs on **Microsoft CMT**, the same system used by NeurIPS and
  many ACM/IEEE venues. Pay-to-publish mills do not use CMT.
- **CINS 2023** proceedings: Springer, *Communications in Computer and
  Information Science*, volume 1978. Real DOI, real ISBN.
- **CINS 2024** proceedings: **IEEE**, catalogue CFP24ZZ3, ISBN
  979-8-3315-0410-6, indexed in IEEE Xplore.
- **CINS 2025** was technically sponsored by IEEE and IEEE Digital Privacy.

So: a genuine, IEEE-affiliated, Scopus-track regional conference in its fourth
edition. Not predatory. Also not a top-tier venue — which matters below.

### One caution

`cins2024.com` has lapsed and the domain now serves a gambling site. Do not
follow old CINS links. This tells you the organisers do not maintain a
persistent web presence, which is normal for university-run conferences but
means archival links to your own paper should point at IEEE Xplore, not the
conference site.

---

## 2. Two hard problems to resolve before anything else

### 2.1 The advertised deadline has passed

Every listing I found gives **15 July 2026** as the submission deadline. Today
is 11 August. The conference is still 11 weeks out, and regional conferences
extend deadlines routinely — often two or three times — but I could not read
`cins2026.com` to confirm, because it is a JavaScript app that returns an empty
shell to a plain fetch, and the Chrome extension that would render it is not
connected on this machine.

**You need to open `cins2026.com` yourself and check the Important Dates page.**
If it is closed, tell me and the whole plan changes — there are better-fitting
venues with later deadlines and I will find them.

### 2.2 The page limit is unknown

From the CINS 2024 IEEE proceedings table of contents, accepted papers run
**6 to 10 pages**, clustering at 6–8. `draft3` is 11 pages under the `article`
fallback, which will compress to roughly 9–10 under real IEEEtran.

That probably fits. But if CINS 2026 imposes a hard 6-page limit, this paper
cannot go in without losing the diagnosis that makes it worth reading, and we
should talk before I start cutting.

**Check the author guidelines for the page limit and the template.**

---

## 3. What CINS actually publishes

This is the most important section, and the news is mixed.

I read the full table of contents of the CINS 2024 IEEE proceedings — 76 papers.
Here is the distribution:

| Cluster | Approximate share | Representative titles |
|---|---|---|
| Applied deep learning on medical data | ~25% | Alzheimer's detection, lung cancer classification, mitotic cell segmentation, EEG speech decoding |
| IoT / network / security | ~20% | CNN intrusion detection on NBA-IoT, zero-trust hypergraph micro-segmentation, cache side-channel detection |
| Computer vision applications | ~15% | Mango ripeness estimation, sugarcane internode counting, solar panel fault detection |
| Wireless / signal processing | ~10% | Hybrid beamforming for MIMO, automatic modulation classification |
| LLM / generative AI applications | ~8% | LLM FAQ chatbots, generative-AI tourism guide, multimodal emotion-cause extraction |
| Everything else | ~22% | Quantum Grover password recovery, Rust database systems, forex trading review |

**Software engineering papers in 76: essentially one.** "Domain-Specific Software
System Testing by Using Intelligent Approaches." There is no fault localization,
no program analysis, no repository mining, no benchmark-validity work anywhere in
the volume.

### The modal CINS paper

> *We propose [named architecture] for [application task]. Experiments on
> [dataset] show it outperforms [3–5 baselines], achieving [accuracy/F1].*

Six to eight pages. A system diagram. A results table with your method bolded in
the last row. Improvement over baselines is the unit of merit.

### Your paper is a different species

Yours is an empirical software engineering paper. Its contribution is a
*diagnosis*: the benchmark is inflated by report leakage, difficulty tracks
lexical reachability, and agents depend on that signal without using it as a
ranking criterion. The method that follows is deliberately modest and you report
honestly that on the strongest system the gain is not significant.

At ICSE, MSR, or ASE that honesty is the paper's greatest asset. At CINS it is a
liability, because the reviewer pool is not trained to score diagnostic work.

---

## 4. Who will review it

The CINS committee across editions is drawn from network security, IoT,
blockchain, wireless, and applied deep learning. Recurring names and their areas:

| Person | Affiliation | Area |
|---|---|---|
| Raja Muthalagu | BITS Pilani Dubai (Assoc. Prof.) | Network security, IoT, blockchain |
| Pranav M. Pawar | BITS Pilani Dubai | Networks, IoT |
| Tamizharasan P S | BITS Pilani Dubai | Systems |
| Elakkiya R | BITS Pilani Dubai | Deep learning, ML applications |
| Neeli Rashmi Prasad | TrustedMobi, USA | Wireless, security |
| Michele Fiorentino | Politecnico di Bari | AR/VR, HCI |
| Siddhartha Bhattacharyya | Florida Tech | Computational intelligence |
| Ahcene Bounceur | Univ. Sharjah | Networks, quantum algorithms |
| Zakaria Maamar, Richard Ikuesan | Zayed University | Services computing, digital forensics |

**Assume your reviewer has never read a fault-localization paper.** Assume they
do not know what LinuxFLBench is, have not read Kochhar et al., and have no
intuition for why top-10 recall on 117 bugs is a meaningful number.

This assumption should drive every editing decision below.

---

## 5. Predicted review outcomes, and what to do about each

### Risk 1 — "The improvement is small and partly insignificant." (highest risk)

A reviewer scoring on improvement-over-baseline sees: +2.6 points on the
strongest system, interval touching zero, top-1 unchanged. That reads as a weak
result to someone who does not understand that you are deliberately not
overclaiming.

**Fix, without touching a number.** Lead every summary with the significant
result — *three of four systems gain 10.3 to 15.4 points of top-10 recall* —
and place the borderline fourth immediately after, still stated plainly, but not
first. Right now `draft3`'s abstract and §7 both surface the caveat early, which
is correct for a top-tier venue and wrong for this one. Reordering two sentences
changes the reviewer's first impression without changing a single claim.

### Risk 2 — "Out of scope."

Fault localization is not in the CINS theme list. But **Explainable AI is**, and
so are Generative AI, Intelligent Automation, and Machine Learning.

**Fix, and this is the highest-leverage move available.** Your RQ3 dissociation
result *is* an interpretability finding: you measured what signal LLM agents
actually use and showed it is not the one their success correlates with. That is
XAI, accurately described, not spin. Reframing the paper's framing sentence and
keywords around "understanding what LLM agents actually use" puts it squarely
inside a listed theme without altering the science.

Suggested keyword set: `explainable AI, LLM agents, software fault localization,
benchmark validity, information retrieval, mining software repositories`.

### Risk 3 — "No system diagram."

Every applied paper in that proceedings has an architecture figure. You have six
excellent figures and not one of them shows the pipeline.

**Fix.** Add a single-column block diagram: bug report → (lexical path retrieval
‖ historical prior over 874k commits, temporally gated) → cascade fusion → ranked
file list. Half a column, no new science, and it is the first thing a skimming
reviewer looks for.

### Risk 4 — The title reads like a philosophy question.

"What Do LLM Agents Actually Localize in the Linux Kernel?" is a good ICSE title.
At CINS it signals "no method inside."

**Fix.** Something that carries problem, diagnosis, and remedy:

> *Why LLM Agents Fail at Linux Kernel Fault Localization, and a
> Temporally-Safe Commit-History Prior That Helps*

or, more conventional for this venue:

> *Diagnosing and Mitigating Lexical Blind Spots in LLM-Based Fault Localization
> for the Linux Kernel*

### Risk 5 — Practical value is buried.

"No GPU, no API keys, no kernel builds, no reproducers" is currently one line in
§Artifacts. For an applied audience this is a headline feature, and it genuinely
distinguishes you from kGym/kAgent-style work that needs virtualization.

**Fix.** Promote it into the abstract and into a short "Deployment cost"
paragraph in §7.

### Risk 6 — Density in §5.

The code-blind baseline and base-rate correction are two of the sharpest things
in the paper, and they are the two most likely to lose a non-SE reviewer.
Keep both — they are load-bearing — but each needs one added plain sentence
saying why it exists before the numbers arrive.

---

## 6. The decision you should make deliberately

**Publishing at CINS is archival.** IEEE Xplore, Scopus-indexed, permanent.
Once this work is in those proceedings, you cannot submit substantially the same
paper to MSR, ICSE, ASE, or FSE. That is not a CINS quirk; it is standard
prior-publication policy everywhere.

Weigh that against the stated goal. For competitive MS admissions:

- A fourth-edition regional IEEE conference paper is a **real but modest**
  credential. It demonstrates follow-through and gives you a citable DOI. It is
  not, by itself, what distinguishes an application.
- What actually moves the needle is the work being **readable** by an admissions
  committee, and a strong letter from Prof. Bollavarapu attesting that you did it
  independently.
- **arXiv gives you the first of those immediately, for free, and does not count
  as prior publication anywhere.** You can post `draft3` this week, cite it on
  applications, and still submit to CINS or to MSR later.

My recommendation, stated plainly because you asked for the best result rather
than the most agreeable one:

1. **Post to arXiv now** (cs.SE). Zero cost, zero risk, immediate citable
   artifact, establishes your priority on the entry-point finding.
2. **Then decide the venue on its merits**, not on the deadline. If CINS is still
   open and you want the conference experience and the line on your CV, submit —
   with the adaptations in §5. If it has closed, MSR 2027 and the ICSE 2027
   workshops are a far better fit for this specific paper, and I will map those
   deadlines out for you.

If you want the CINS submission regardless, that is a legitimate choice and I
will build the adapted draft. I want you making it with the archival tradeoff in
full view.

---

## 7. What I can do next, in priority order

| # | Task | Depends on |
|---|---|---|
| 1 | Build `draft4/` — CINS-tailored: retitled, resequenced abstract, XAI framing, pipeline diagram, deployment paragraph, trimmed to page limit | Knowing the page limit |
| 2 | Real IEEEtran build of whichever draft you pick, with overfull-box and figure QA redone at true column width | You dropping `IEEEtran.cls` + `.bst` into the folder, or using Overleaf |
| 3 | Resolve the Table 3 / Table 5 band discrepancy (21/56/40 vs 18/56/43) | Your authorisation — it needs reading `audit/failure_geometry.py` against `history/fusion_v2.py`, which touches the frozen science |
| 4 | arXiv submission package | Your go-ahead |
| 5 | Alternative venue map with deadlines, if CINS is closed | Your check of the CFP |

Item 3 is the only genuine scientific defect outstanding. A CINS reviewer will
almost certainly not catch it. An MSR reviewer will. That asymmetry is worth
knowing when you choose.

---

## Sources

- [CINS 2026 CFP listing (SetuVidhya)](https://setuvidhya.com/call-for-paper/conference/cins-2026-4th-international-conference-on-computational-intelligence-and-network-systems-bits-pilani-dubai-campus)
- [CINS 2026 official site](https://www.cins2026.com/)
- [CINS conference series on Springer](https://link.springer.com/conference/cins)
- [CINS 2023 proceedings, Springer CCIS 1978](https://link.springer.com/book/10.1007/978-3-031-48984-6)
- [CINS 2024 IEEE proceedings, full table of contents](https://www.proceedings.com/content/078/078756webtoc.pdf)
- [CINS 2024 on IEEE Xplore](https://ieeexplore.ieee.org/xpl/conhome/10862984/proceeding)
- [CINS 2025 announcement, BITS Pilani Dubai](https://www.linkedin.com/posts/bitspilanidubai_cins2025-bitspilanidubai-computationalintelligence-activity-7400057841253761024-BlNb)
- [CINS 2025 listing](https://www.conferencelists.org/event/3rd-international-conference-on-computational-intelligence-and-network-systems-cins/)
- [Dr. Raja Muthalagu, BITS Pilani Dubai](https://www.bits-pilani.ac.in/dubai/raja-muthalagu/)
