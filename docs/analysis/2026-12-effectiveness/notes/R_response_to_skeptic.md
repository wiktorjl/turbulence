# Response to the skeptic's review

Record of how [the final report](../4_final_report.md) changed after each round of [the skeptic's review](../5_skeptic_review.md). Section and recommendation numbers refer to the final report.

## Round 1: 16 objections

I reproduced the numbers behind each objection before accepting it, with two exceptions: the 41% in objection 8, which I read in R3's log, and the HMM test in objection 13, which I confirmed by reading the code.

| # | Objection | Response | What changed |
|---|---|---|---|
| 1 | "Adds to VIX: no benefit shown" breaks my own rule for *Shown* | **Accepted.** It was in my log and I had not reported it. The 1-day forecast gain meets the rule too. The extra information is no longer shown once VIX's rank is known | Verdict; scorecard row split into four; section 5; recommendations 6 to 8 |
| 2 | Planned baseline left out, a later one called decisive | **Accepted** | Planned baselines first; the others marked "chosen later", with the reason for using them |
| 3 | "About as well as VIX" is too kind at 1 day | **Accepted** | Verdict, scorecard, a score-minus-VIX row, and the 22% and 76% higher errors |
| 4 | 2009-24 row is too harsh without relative volatility | **Accepted** | Section 5; 2009-24 figures for VIX's rank |
| 5 | The 62.5/25 sizes are not in any document | **Partly accepted.** 62.5% is not, but 25% is: "Stand aside or 25% size only" (`USAGE.md:517`). It is still an interpretation, and the headline depends on it | README reading beside the headline; all six readings with intervals |
| 6 | 1/VIX is treated more gently than the label | **Accepted.** I also found 1/VIX no steadier than label 62.5/50 in 2025-26 | Section 6; recommendation 6 now offers constant size as the default where no stop sets the size |
| 7 | 19% is the wrong detectable gain | **Accepted.** It is about 4% over VIX and VIX/VIX3M, and 2% with VIX's rank included | Recommendation 7 |
| 8 | Evidence on tuning is incomplete and from the wrong period | **Accepted.** I add that equal weights give the same 2025 result, which clears the weights but not the choice of inputs | "Was 2025 a clean test?" |
| 9 | Two later analyses are not labelled | **Accepted** | Both marked exploratory, with intervals |
| 10 | No base rate for large falls | **Partly accepted.** The rates are right, but on their own they suggest a warning of falls. Large rises became likelier by as much, and a VIX cut-off did as well | Falls, rises and the VIX comparison in section 5; scorecard row |
| 11 | "16 years" is wrong for the error table | **Accepted.** The first forecast is in September 2010 | Rows relabelled 2010-24, with a note |
| 12 | Defect 3 is incomplete | **Accepted** | GLD, UUP, the VIX3M case and the "As of" date added |
| 13 | Defect 6 blames the wrong helper | **Accepted** from the code (`tier2.py:263`) | Defect 6 names both helpers |
| 14 | `report.py:85-86` does not cancel | **Accepted.** It cuts risk, not contracts | Reference removed; `92-93` kept |
| 15 | Carver has no position cap; Man's best months shrink too | **Accepted.** I opened Carver's file; the Man figures are R2's | Section 4 |
| 16 | Inputs, cut-offs and the cash assumption are missing | **Accepted** | "The algorithm in brief"; section 6 |

## Round 2: 10 edits

All ten were applied.

| # | Edit | Note |
|---|---|---|
| 1 | Recommendations 2 and 6 contradicted each other | Applied, with the figure in the report's gap convention: -3.4 points a year [-8.5, +1.3]. It matches `R_recheck.txt`, "1/past 21d vol" |
| 2 | Headline: "captures most or all of that" | Applied |
| 3 | Recommendation 1: "no better return or Sharpe shown" | Applied, and in the scorecard row on sizing |
| 4 | It was R3's regression test that passed the 18-test correction, not the rank correlation | Applied. My sentence was wrong |
| 5 | VIX's rank was ahead of the score in 2009-24 | Applied |
| 6 | Cut VIX divided by past-year volatility, since the target shares its divisor | Applied |
| 7 | Mark dropping the turbulence input as exploratory | Applied. One correction to the reason: dropping each input in turn was in the forecasting team's written plan (`C1_predictive.md:18`). Singling out this input, and my intervals for the difference, came after its results were seen, so the label is still right |
| 8 | Explain "mid", "light" and "heavy" in the sizing figure | Applied |
| 9 | The daily HMM helper leaves gaps where a fit fails | Applied |
| 10 | The skeptic refitted GARCH for 2025-26 only | Applied |

**Also changed for consistency, after the skeptic's second review:**
- Recommendation 1 keeps one exception, no naked short premium in "extreme", because section 6 says that advice fits the numbers.
- Recommendation 6 says only one rule should set size, and that VIX's rank carries "most or all" of what the score adds.
- Recommendation 7 says to read volatility from the VIX measures until the score passes, since sizing now has its own rule.
- Section 6 reports R3's result for the contradictory size table read literally: +1.7 points a year in 2025-26 [-4.8, +8.8].
- Section 9 asks label sizing to beat constant size as well as 1/VIX.
- Section 4 credits the skeptic's source checks. Appendix B lists more of what I did not recheck.
