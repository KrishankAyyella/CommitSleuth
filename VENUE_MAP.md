# Venue Map

Compiled 11 August 2026. Deadlines read from primary sources; verify before
relying on any of them.

---

## The finding that changes the plan

**MSR 2027 closes on 23 October 2026 — ten weeks away — and it is the right
venue for this paper.**

I went looking for fallbacks in case CINS had closed and found something better
than a fallback.

| | MSR 2027 |
|---|---|
| Deadline | **Abstract Tue 20 Oct 2026 · Paper Fri 23 Oct 2026** (AoE) |
| Notification | 8 Jan 2027 (early reject 3 Dec; author response 4–8 Dec) |
| Camera ready | 26 Jan 2027 |
| Where | Dublin, 26–27 April 2027, **co-located with ICSE 2027** |
| Length | **10 pages + 2 for references** |
| Format | ACM `sigconf`, double-anonymous |
| Submission | msr2027.hotcrp.com |
| PC chairs | Preetha Chatterjee (Drexel), Gregorio Robles (URJC) |

### Why the fit is unusually good

**The call describes this paper.** MSR invites "studies applying existing DS/ML/AI
techniques to better understand the practice of software engineering." That is
precisely what the diagnosis half is — re-analysing 16 published systems'
predictions to understand what LLM agents actually use.

**Replicability is an explicit scoring criterion.** Your artifact — pinned SHA,
committed labels, an independent verification suite with 24 assertions, a single
reproduction script that aborts on a candidate-set mismatch — is unusual and will
be read as a strength rather than as boilerplate. Few submissions can say a
second implementation reproduces four published anchors.

**Replication is explicitly welcomed.** The novelty criterion states: "this
doesn't discourage well-motivated replication studies." Your framing — Kochhar
and Mills extended to LLM agents at kernel scale — is exactly the kind of
contribution this sentence protects. At CINS that framing is a liability; here
it is an asset.

**The length fits.** 10 + 2 pages. draft3 will land near 10 in ACM `sigconf`.
No amputation required.

**A negative result is publishable here.** The RRF finding and the borderline
fourth system are the sort of honesty MSR reviewers reward. They are what a
CINS reviewer is most likely to mark down.

**Best papers go to an EMSE special issue.** A journal path from the same work.

### What it would cost

Reformatting from IEEEtran to ACM `sigconf`, anonymising for double-blind, and
adding the data-availability statement. Perhaps a day of work. The science is
done and now verified.

### One caveat worth naming

MSR is genuinely competitive — acceptance typically sits around 25–30%. This
paper might not get in. But a rejection there comes with three substantive
reviews from people who know the field, which is worth more to your development
as a researcher than an acceptance from reviewers who do not.

---

## Other options, ranked

| Venue | Deadline | Fit | Note |
|---|---|---|---|
| **MSR 2027 Technical** | 23 Oct 2026 | ★★★★★ | See above. The recommendation. |
| **MSR 2027 Data & Tool Showcase** | ~23 Oct 2026 | ★★★★ | Shorter track. A natural home for the artifact and labels if the technical track feels like a stretch. Check the track page for its own deadline. |
| **SANER 2027 Research** | ~Oct–Nov 2026 | ★★★★ | IEEE, explicitly wants empirical and tool-oriented software analysis work. Registered Report track: abstract 30 Oct, report 6 Nov 2026. |
| **SANER 2027 Registered Reports** | Abstract 30 Oct 2026 | ★★★ | Wrong instrument — your study is complete, and registered reports are for studies not yet run. |
| **CINS 2026** | 15 Jul 2026 (**apparently passed**) | ★★ | Legitimate, IEEE-indexed, but an applied-CI audience with no fault-localization expertise. See `CINS_2026_VENUE_ANALYSIS.md`. |
| ICSE 2027 Research | 30 Jun 2026 (passed) | ★★★★ | Closed for this cycle. |

---

## The sequencing that keeps everything open

1. **Post to arXiv now** (cs.SE). Costs nothing, blocks nothing, gives you a
   citable link for MS applications immediately, and establishes your priority
   on the entry-point finding.

   MSR permits this explicitly, with two conditions worth honouring: do not
   state in the preprint that it was submitted to MSR, and use a different
   title on arXiv from the submitted one. Convenient here — you now have two
   titles, draft3's and draft4's.

2. **Target MSR 2027, 23 October.** Ten weeks is comfortable given the science
   is frozen and verified.

3. **Hold CINS as the fallback.** If MSR rejects in January, CINS 2027 or SANER
   will still be there, and you will have three expert reviews to strengthen the
   paper with first.

**The one thing not to do** is submit to CINS now and to MSR later. Publication
in the CINS proceedings makes the MSR submission a double-submission violation,
which the MSR call describes as "a serious breach of scientific ethics." If you
want CINS, submit to CINS and stop there. The choice is exclusive, and it should
be made deliberately rather than by whichever deadline arrives first.

---

## AI-use disclosure, at every venue

Both ACM and IEEE require the same thing and neither prohibits the use:

> "The use of artificial intelligence (AI)–generated text in an article shall be
> disclosed in the acknowledgments section... The sections of the paper that use
> AI-generated text shall have a citation to the AI system used." — IEEE

ACM adds that pure grammar and spelling assistance needs no disclosure, but that
generated content does, and advises erring toward disclosing.

Draft an acknowledgments paragraph naming the system, the sections, and the level
of use. I can write it once you tell me how you would characterise the split —
you own the research design, the experiments, and the conclusions; the drafting
assistance is what needs declaring.

---

## Sources

- [MSR 2027 Technical Papers CFP](https://2027.msrconf.org/track/msr-2027-technical-papers)
- [MSR 2027 home](https://2027.msrconf.org/)
- [SANER 2027 Research Track](https://conf.researchr.org/track/saner-2027/saner-2027-papers)
- [SANER 2027 Registered Reports](https://conf.researchr.org/track/saner-2027/saner-2027-registered-report-track)
- [ICSE 2027 Research Track](https://conf.researchr.org/track/icse-2027/icse-2027-research-track)
