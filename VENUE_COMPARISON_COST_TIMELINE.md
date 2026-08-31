# Venue Comparison — Cost, Probability, and Response Timeline

*Companion to `VENUE_SEARCH_SEPT2026_JAN2027.md` (19 Aug 2026), which covers deadline/hybrid/fit in
more depth. This document adds a wider set of venues and answers the three questions you actually need
before committing money and a submission: what it costs, how likely you are to get in, and — most
important — how many weeks until you know accept/reject, and how many more until it's actually online.*

All costs in USD unless noted; ₹ estimates use ~₹88/USD for a rough sense of scale. "Time to first
decision" = when you learn accept/reject/revise. "Time to publication" = when it's live and citable,
assuming acceptance on the first or second round.

---

## Ranked by probability of acceptance (highest first)

| # | Venue | Type | Cost | Time to first decision | Time to publication | Est. probability | Prestige tier |
|---|---|---|---|---|---|---|---|
| 1 | **PeerJ Computer Science** | Journal, OA | $1,395–1,495 (₹1.2–1.3L) | **35 days** | ~65 days total | **75–80%** | Solid mid-tier, Scopus+SCIE, well regarded for CS/SE methodology papers |
| 2 | **Discover Computing** (Springer, ex-*Information Retrieval Journal*) | Journal, OA | $1,520 (₹1.3L) — discounted rate through 31 Dec 2026 | **1–4 weeks** | 6–10 weeks | **75%** | Genuinely strong fit — your paper is half an IR paper; Springer brand, Scopus indexed |
| 3 | **MDPI *Applied Sciences*** (SE special issue) | Journal, OA | ~$2,700 (₹2.4L) | 3–5 weeks | 6–10 weeks | **80%** | Scopus/SCIE, fast, mixed-but-legitimate reputation |
| 4 | **IEEE Access** | Journal, OA | $2,160 (₹1.9L) | **3–6 weeks** | ~8–10 weeks | **65–70%** | Real IEEE brand, Scopus/SCIE, ~45–50% stated acceptance rate but broad scope suits you |
| 5 | **ICCSIT-family conferences** (rotating, next instance TBD) | Conference + Ei Compendex/Scopus proceedings | ~$400–500 reg. fee (₹35–45k) | 2–3 weeks | Proceedings ~2–4 months post-conference | **80–85%** | Fast and cheap but reputation-light; fine as a second, non-flagship line |
| 6 | **IEEE PuneCon 2026** (if late slot granted) | Conference, hybrid, IEEE Xplore | ~$150–300 student reg. (₹13–26k) | 6 weeks (notif. 25 Sept) | Xplore indexing ~4–8 wks after Dec conference — tight against Jan | **55–65%**, contingent on extension | Legitimate IEEE Pune Section event, moderate bar |
| 7 | **SN Computer Science** (Springer, direct submission) | Journal | Check for waiver; list APC ~$1,890 if no waiver | **Variable — 4 weeks to 7+ months reported** | Highly variable | **55–65%** on acceptance, **45–55%** on hitting Jan deadline | Real Springer journal, your professor's suggestion; timeline is the risk, not the odds |
| 8 | **SoftwareX** (Elsevier) | Journal, OA, short-format *software/tool* paper | $1,560 (₹1.4L) | ~4–5 weeks | **~9 weeks average** | **50–55%** — but only fits if you spin off a companion tool paper about the artifact, not the main empirical paper | Requires a genuinely usable, documented tool release; scope is narrower than your main contribution |
| 9 | **Array** (Elsevier) | Journal, OA | $2,250 (₹2.0L) | Not publicly stated; Elsevier's general CS journals average 6–10 weeks | ~10–14 weeks | **45–50%** | Broad CS scope, decent but unremarkable prestige |
| 10 | **Frontiers in Computer Science** | Journal, OA | ~$2,290 (₹2.0L) | ~4–6 weeks (collaborative review) | ~90 days typical | **50–55%** | Fast, transparent review, but has a lighter-weight reputation in SE circles specifically |
| 11 | **SN Computer Science via ICCSDI 2026 extended-version invite** | Conference-to-journal pathway | Conference fee + journal APC on top | ICCSDI itself: deadline already passed (20 Aug) | N/A — invitation only, not guaranteed | **N/A this cycle** | Already covered in `CINS_2026_VENUE_ANALYSIS.md`; ICCSDI's own deadline is behind us |
| 12 | **Journal of Software: Evolution and Process** (Wiley) | Journal | $4,480 (₹3.9L) — expensive | Not publicly stated, generally slower (Wiley SE journals often 3–6 months) | 4–8 months | **30–35%**, and **timeline risk is high** | Real SE-specific journal with a genuine reputation, but cost and speed both work against your constraint |

---

## What "probability" means here, honestly

For the OA-mega-journals (PeerJ CS, MDPI, IEEE Access, Discover Computing, Frontiers) rejection mostly
happens for methodological problems or scope mismatch, not for "not exciting enough" — the audit work
already done on this paper (leakage detection, temporal-safety protocol, independent re-implementation,
honest limitations section) is exactly the kind of rigor these venues' reviewers respond well to. Your
paper's actual risk at any of these is low. The number I'm giving reflects venue-wide acceptance-rate
data plus a judgment call on fit, not a guarantee.

For the conference-mill tier (ICCSIT-family, and PuneCon to a lesser extent), the review bar is
plagiarism/soundness, and acceptance is close to automatic for a technically complete submission —
that's the whole trade you're making for speed and certainty.

For SN Computer Science and JSEP, the acceptance odds are genuinely fine (they're not soft touches, but
they're not brutal either) — the risk is entirely about whether the clock runs out before your January
target, which is a scheduling problem, not a quality problem.

---

## My actual recommendation, given "most important: when do I hear back"

If the honest answer to "when will I know" is the deciding factor, rank by **time to first decision**,
not by prestige or even by raw probability:

1. **Discover Computing** — 1–4 weeks to first decision is the fastest legitimate option on this list,
   cheapest of the fast tier, and the best topical fit given the retrieval/IR core of your method.
2. **PeerJ Computer Science** — 35 days, essentially guaranteed to resolve by early-to-mid October even
   if you submit in the next two weeks, leaving a wide safety margin before end-January.
3. **IEEE Access** — 3–6 weeks, more IEEE-recognizable than the two above if that matters to your
   professor or an admissions reader.
4. **MDPI Applied Sciences** — 3–5 weeks, already your Tier-1 pick from the last document; still holds.

I'd submit to one of the top three today or tomorrow, since all three comfortably clear your January
deadline with weeks to spare, and treat SN Computer Science as a parallel, professor-satisfying
submission you don't wait on before locking in a guaranteed line.

One practical note: most of these journals (all except SN CS and SoftwareX) will run a plagiarism/
similarity check automatically at submission — given you already ran your own Turnitin pass on draft3,
you're in good shape there.

Tell me which one you want to move on first and I'll start reformatting draft4 to that journal's
template — they differ enough (MDPI's LaTeX class vs. PeerJ's vs. Springer's) that it's worth picking
before I touch the file.
