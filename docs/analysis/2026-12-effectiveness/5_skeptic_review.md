Final verdict: AGREED

I agree with the conclusions of both documents, subject to the six text edits below. None changes a conclusion about whether the algorithm works. Edit 1 widens one safety caution.

## Final sign-off

### What I checked

**`4_final_report.md`**
- **My ten edits are in.** Edit 1 is reworded into the report's own gap convention (-3.4 [-8.5, +1.3]) and means the same.
- **Recommendations 2, 6 and 7** no longer conflict. Only one rule sets size.
- **The literal reading of `USAGE.md:289-290` holds.** I get +1.7 points a year [-4.8, +9.2] in 2025-26, and +0.8 [-1.5, +3.2] in 2009-24. Volatility was lower in both periods, so "under every reading" is still true.
- **Section 4** says I opened every linked source and confirmed the figures quoted. That is true of all six.
- **Section 9** is stricter than before: label sizing must now beat constant size as well as 1/VIX.
- **The cuts lost nothing** a conclusion rests on. No reference to Appendix C is left, and every link works.
- **Recommendation 1's new exception** is too narrow (edit 1).

**`0_executive_summary.md`**
- Every number matches the final report, and the recommendations are in the same order (its 5 covers the report's 5 and 6, its 6 covers 7 and 8).
- Two table rows and one paragraph would mislead someone who reads only this page (edits 2 to 4).

My new figures come from `scripts/S_signoff.py`, with the log in `data/work/S_signoff.txt`.

### Edits

**1. SHOULD FIX. The naked-premium caution covers only "extreme", but the evidence is as strong for "elevated".** R3 found the worst 5% of cases were -24 to -30 points after both labels, against -4 to -5 after "low" and "normal". I get the same pattern in 2025-26: a 5th percentile of -22.9 after "elevated" and -28.8 after "extreme", against -3.9 and -5.1. The code already warns against naked short puts in "elevated" (`report.py:87`), and recommendation 1 as written would remove that warning. Section 6 also gives no figure for "extreme".

In `4_final_report.md`, find:
```
averaged 2.6 points in "elevated" [-2.9, +7.1], against 4.7 in "normal", with far worse bad cases. Avoiding naked short premium in "extreme" fits the numbers.
```
Replace with:
```
averaged 2.6 points in "elevated" [-2.9, +7.1] and 0.2 in "extreme" [-10.1, +10.6], against 4.7 in "normal". The worst 5% of cases were -24 to -30 points after both, against -4 to -5 after "low" and "normal". Avoiding naked short premium in both fits the numbers.
```

In `4_final_report.md`, find:
```
One exception is worth keeping as a caution: no naked short premium in "extreme" (section 6)
```
Replace with:
```
One exception is worth keeping as a caution: no naked short premium in "elevated" or "extreme" (section 6)
```

In `0_executive_summary.md`, find:
```
Keep one caution: no naked short premium in "extreme".
```
Replace with:
```
Keep one caution: no naked short premium in "elevated" or "extreme".
```

**2. SHOULD FIX. "Does it beat VIX?" repeats two faults I raised in round 1 (objections 3 and 4).** It leaves out that the score was worse at 1 day, and gives the 2009-24 result without its counterpart. It also prints 0.69 for the score and 0.67 for VIX beside the answer "No", without saying that this is a tie.

In `0_executive_summary.md`, find:
```
In 2025-26, VIX scored 0.67 and VIX ranked against its own past year 0.72. In 2009-24 the score had 0.49 and VIX 0.80
```
Replace with:
```
In 2025-26 it was level with VIX at 5 to 21 days (VIX had 0.67 at 5 days) and worse at 1 day. VIX ranked against its own past year had 0.72. In 2009-24 VIX was well ahead (0.80 against 0.49), except on volatility relative to the past year, where the score led VIX and tied with VIX's rank
```

**3. MINOR. "Does it add to VIX?" does not say that this is about ranking.** The report shows a lower forecast error at 1 day only.

In `0_executive_summary.md`, find:
```
It adds to the level of VIX at 1 to 10 days in both periods.
```
Replace with:
```
Beyond the level of VIX, it ranks volatility better at 1, 5 and 10 days in both periods, but lower forecast error is shown only at 1 day.
```

**4. SHOULD FIX. "In practice" suggests that sizing from a volatility forecast would have done better here.** It did not. 1/VIX is the only rule in the report's main sizing table whose 2025-26 shortfall excludes zero.

In `0_executive_summary.md`, find:
```
The dependable effect is smaller extremes in both directions, not higher returns.
```
Replace with:
```
The dependable effect is smaller extremes in both directions, not higher returns. Here, sizing by 1/VIX did not beat the label on return, and trailed constant size by 4.6 points a year in 2025-26 [1.3, 8.7].
```

**5. MINOR. Data gaps.** The report names four ETFs, not any ETF, and `status` does show the old date.

In `0_executive_summary.md`, find:
```
one missing ETF or VIX row would blank the score for 252 trading days with no warning.
```
Replace with:
```
one missing TLT, GLD, UUP, HYG or VIX row would blank the score for 252 trading days, with an old date as the only sign.
```

**6. MINOR. Review status.** I have now rechecked the premium figures, so the sentence would be out of date.

In `4_final_report.md`, find:
```
an independent skeptic reviewed this report over two rounds and accepted it subject to ten minor edits, all now made; neither of us rechecked the stop, momentum and premium tests,
```
Replace with:
```
an independent skeptic reviewed this report over two rounds and a final check, and agreed with it subject to minor edits, all now made; neither of us rechecked the stop and momentum tests,
```

The edits add about 80 words to the summary. The page has room for them, but `0_executive_summary.pdf` must be made again and checked to be one page.

**Still not checked by me:** the stop and momentum tests, R1's and R3's simulations, R3's placebo calibration and 420-variant grid, and the measured size of defects 7 and 8.

---

Round 2 verdict: ACCEPT WITH MINOR EDITS

The rework fixes the blocking item and the other 15. The new verdict follows from the evidence, and I reproduced the numbers it rests on with my own code. One new problem should be fixed: recommendations 2 and 6 now contradict each other. The rest is wording. Every edit is text only and none needs a new calculation.

"Mine" means `scripts/S_round2.py` (20 seconds, log in `data/work/S_round2.txt`), which uses only my own code. I also reran the reviewer's `R_recheck.py`: its output is identical to the saved log.

## Round 2

### 1. Are the 16 objections fixed in the text?

Yes, all of them, in the body and not only in Appendix C.

| # | Where the fix is | Status |
|---|---|---|
| 1 | Verdict, four scorecard rows, section 5 table | Fixed. Edit 4 corrects one sentence |
| 2 | Section 5: planned baselines first, others marked "chosen later" | Fixed |
| 3 | Verdict, scorecard, "Score minus VIX" row, 22% and 76% | Fixed |
| 4 | Section 5, relative volatility and the 2009-24 figures for VIX's rank | Fixed. Edits 5 and 6 |
| 5 | Verdict and section 6, all six readings | Fixed; partial acceptance is right |
| 6 | Section 6, both periods for 1/VIX | Fixed, but the new recommendation 6 causes edit 1 |
| 7 | Recommendation 7: 2%, or 4% without the rank | Fixed; I get the same |
| 8 | "Was 2025 a clean test?": 41%, +0.48, "tuning cannot be ruled out" | Fixed |
| 9 | Section 5 and recommendation 5, marked exploratory with intervals | Fixed |
| 10 | "Direction and tails" | Fixed; partial acceptance is right |
| 11 | Rows relabelled 2010-24, with a note | Fixed |
| 12 | Defect 3 | Fixed |
| 13 | Defect 6 | Fixed. Edit 9 |
| 14 | Defect 2 | Fixed |
| 15 | Section 4 | Fixed |
| 16 | "The algorithm in brief"; section 6 | Fixed |

**The two partial acceptances are justified.**
- **5.** I overstated this. `USAGE.md:517` does say "25% size only". Only the 62.5% is the team's own number.
- **10.** Large rises are also likelier after flagged days: 9.0% against 1.0% in 2025-26 (+7.9 points [+4.4, +11.4]) and 11.1% against 2.3% in 2009-24. A VIX cut-off flagging as many days caught falls as well (7.0% and 11.1%). "Volatility, not a warning of falls" is the better reading.

### 2. Reproduction

**The score's rank correlation with later volatility, other measures held fixed (mine).** Every estimate matches the report to two decimals, and interval ends differ by at most 0.02.

| Held fixed | Period | 1 day | 5 days | 10 days |
|---|---|---|---|---|
| VIX | 2025-26 | +0.16 [0.02, 0.24] | +0.33 [0.08, 0.46] | +0.36 [0.08, 0.51] |
| | 2009-24 | +0.20 [0.13, 0.26] | +0.20 [0.12, 0.27] | +0.15 [0.06, 0.23] |
| VIX, VIX/VIX3M | 2025-26 | +0.10 [-0.02, 0.18] | +0.26 [0.05, 0.37] | +0.28 [0.06, 0.40] |
| | 2009-24 | +0.08 [0.03, 0.12] | +0.08 [0.01, 0.14] | +0.07 [-0.01, 0.14] |
| VIX, VIX's one-year rank | 2025-26 | +0.04 [-0.09, 0.14] | +0.15 [-0.04, 0.27] | +0.16 [-0.03, 0.29] |
| | 2009-24 | +0.04 [-0.01, 0.10] | +0.06 [-0.01, 0.13] | +0.04 [-0.04, 0.12] |

**Change in forecast error from adding the score to recent volatility plus VIX (mine).** Identical to the report.

| Period | 1 day | 5 days | 10 days | 21 days |
|---|---|---|---|---|
| 2025-26 | -2.8% [-5.6, -0.0] | -6.4% [-14.0, +1.2] | -5.2% [-12.9, +2.5] | -3.7% [-10.3, +2.9] |
| 2010-24 | -2.5% [-4.5, -0.5] | -2.7% [-5.7, +0.2] | -1.9% [-4.9, +1.1] | -0.3% [-2.1, +1.4] |

**Also reproduced:** the VIX row and the later-baseline figures; equal weights giving +0.48 in 2025; the score without the turbulence input adding as much to VIX (+0.35 and +0.22 at 5 days); the sizing gaps; and the steadiness figures.

**The shifted-copies check holds, with one dependence.** With shifts of 63 days or more, as in the report, 1.2% of copies or fewer matched the real score at 1 to 10 days. Allowing shifts from 21 days raises that to 3.4%. The report already calls it a rough test.

### 3. Does the new verdict follow?

- **"Adds a little to the level of VIX": yes.** It meets the report's rule at 1, 5 and 10 days, and at 1 day for forecast error. "Small" and "moderate" are fair.
- **"Not shown once VIX's one-year rank is known": yes.** All eight intervals include zero, and so do all eight for forecast error. But 2025-26 at 5 days is +0.15 [-0.04, 0.27], and section 5 itself says a modest extra contribution could be hidden. The headline "captures that too" is a step too strong (edit 2).
- **5 days over VIX plus VIX/VIX3M as *suggested*: the right grade.** The interval excludes zero in both periods, but the baseline was chosen later and forecast error shows no gain (-2.2% [-5.2, +0.8] and -0.3% [-1.8, +1.2]).
- **Conditional wording on 1/VIX: supported by the numbers.** It steadied risk in both periods and lagged on return in 2025-26 (-4.6 [-8.3, -1.5]). The trouble is how it sits beside recommendation 2.

I found no overreach in the algorithm's favour. The exploratory results are labelled, with one exception (edit 7).

### 4. Edits

**Edit 1, SHOULD FIX. Recommendations 2 and 6 contradict each other.** Recommendation 2 sets contracts as risk budget divided by an ATR stop. That already cuts size when volatility rises. Recommendation 6 then says to hold a constant size unless you accept a cost in return, and does not say that recommendation 2 carries the same cost. Someone following both could cut twice, or not know which applies. In my test, sizing by 1/ATR(14) at the same average size trailed constant size by 2.9 points a year in 2025-26 [-1.3, 7.9] and 1.6 in 2009-24 [-0.6, 3.9]. It steadied risk clearly only in 2009-24. The figure in the first replacement is from the reviewer's own log (`R_recheck.txt`, "1/past 21d vol").

In recommendation 2:

Find:
```
| Defect 2; ATR already widens when volatility rises |
```
Replace with:
```
| Defect 2. ATR widens when volatility rises, so this already cuts contracts then. At best expect steadier risk, not more return: sizing by past 21-day volatility trailed constant size by 3.4 points a year in 2025-26 [-1.3, 8.5] |
```

In recommendation 6:

Find:
```
Size by 1/VIX, with a cap and a buffer, only if steadier risk is worth a possible cost in return. Otherwise hold a constant size |
```
Replace with:
```
If you size from a stop (recommendation 2), size already falls when volatility rises, so do not add 1/VIX on top. If you do not, hold a constant size, or size by 1/VIX with a cap and a buffer if steadier risk is worth a possible cost in return |
```

In Appendix C, row 6, if the appendix stays:

Find:
```
Section 6; recommendation 6 now offers constant size as the default
```
Replace with:
```
Section 6; recommendation 6 now offers constant size as the default where no stop sets the size
```

**Edit 2, MINOR. Headline.** Reason in part 3.

Find:
```
but a one-line VIX rule captures that too.
```
Replace with:
```
but a one-line VIX rule captures most or all of that.
```

**Edit 3, MINOR. Recommendation 1.** Section 6 shows lower volatility under every reading, so "no benefit" is too broad.

Find:
```
| No benefit shown under any reading (section 6); defects 1 and 2 |
```
Replace with:
```
| No better return or Sharpe shown under any reading (section 6); defects 1 and 2 |
```

**Edit 4, MINOR. Section 5.** The test that passed R3's correction was a regression coefficient given VIX, not the rank correlation in the table.

Find:
```
The result passed R3's 18-test correction as planned. It fails
```
Replace with:
```
R3's matching regression test passed its 18-test correction as planned at these horizons. It fails
```

**Edit 5, MINOR. Appendix A.** The tie holds only in 2025-26. The reviewer's log has the score behind VIX's rank by 0.05 [0.01, 0.09] in 2009-24.

Find:
```
| A tie beyond 1 day. The score's
```
Replace with:
```
| A tie beyond 1 day in 2025-26. In 2009-24 the rank was ahead by 0.05 [0.01, 0.09] at 5 and 10 days. The score's
```

**Edit 6, MINOR. Section 5.** VIX divided by past-year volatility is compared with a target that is also divided by past-year volatility, so part of the match is built in. The divisor alone, with no current information, scores 0.47 in 2025-26 and 0.32 in 2009-24. Nothing depends on this result, so cut it.

Find:
```
*Exploratory:* VIX divided by the past year's volatility did better than all three (0.76 [0.70, 0.80] and 0.77 [0.61, 0.84]).
```
Delete it.

In Appendix C, row 4, if the appendix stays:

Find:
```
**Accepted.** VIX divided by past-year volatility did better still (exploratory)
```
Replace with:
```
**Accepted**
```

**Edit 7, MINOR. Recommendation 8.** Dropping the turbulence input was tried after seeing results. The reviewer's script calls it exploratory; the report does not.

Find:
```
They never reach the score. Without the turbulence input,
```
Replace with:
```
They never reach the score. *Exploratory:* without the turbulence input,
```

**Edit 8, MINOR. Section 6 figure.** Its labels "mid", "light" and "heavy" are not explained anywhere.

Find:
```
![Label sizing against a constant position](figures/C2_vs_matched_constant.png)
```
Replace with:
```
![Label sizing against a constant position](figures/C2_vs_matched_constant.png)

In the figure, "mid" is 62.5/25, "light" is 75/50 and "heavy" is 50/0.
```

**Edit 9, MINOR. Defect 6.** "Safe" is too kind. R1 found that some fits raise an error (16 to 60 of 120 random windows, depending on the range input) and that this helper then leaves a gap.

Find:
```
keeps only the last day and is safe |
```
Replace with:
```
keeps only the last day, so it does not look ahead, but it leaves gaps where a fit fails (R1) |
```

**Edit 10, MINOR. Section 3.** I refitted GARCH for 2025-26 only.

Find:
```
the theory team and the skeptic refitted it and got the same values.
```
Replace with:
```
the theory team refitted it and got the same values, as did the skeptic for 2025-26.
```

### 5. Length

The report is about 5,600 words. Sections 1 to 9 take about 4,200 and read well: the verdict and scorecard stand alone. I would not cut section 5, because the changed verdict rests on it. About 700 words can go without losing evidence, leaving about 4,900:
- **Appendix C (580 words).** It is a record of this review, not something the owner needs. Move it to `notes/`, and delete the last sentence of the opening paragraph ("This version answers a skeptic's review..."). Edits 1 and 6 then need no change there.
- **Appendix A:** the sentence "My first version said...", the rows "Counts of label changes differ" and "R1: label sizing steadies risk", and the paragraph "Counted more than once".

This is a suggestion, not a condition of acceptance.

**Not checked in either round:** the stop, momentum and premium tests, R1's simulations, defects 7 and 8, and R3's placebo calibration.

---

Round 1 verdict: REWORK

One blocking item: a verdict row breaks the report's own evidence rule and hides the result that breaks it. Eight further items should be fixed, because they tilt the comparison with VIX or misplace a caveat. The arithmetic is sound, and the main practical conclusion survives: prefer a plain VIX rule, and do not switch size on the label.

"Mine" means computed with my own code: `scripts/S_recheck.py` (12 seconds), `S_defects.py` and `S_extra.py`, with logs in `data/work/S_*.txt`. None imports the teams' scripts; `S_defects.py` calls the repository's own functions on purpose. Brackets are 95% intervals. My p-values are uncorrected.

## Objections

### BLOCKING

**1. "Beats VIX, or adds to it: No benefit shown" (section 1 table) and "Not shown: that it adds to VIX" (section 5) contradict the report's own definition of *Shown*.**
- **The rule.** Section 1 calls a result *Shown* if its "interval excludes zero in both 2025-26 and 2009-24".
- **The result that meets it.** This is the score's rank correlation with later volatility once VIX is held fixed (mine):

| | 1 day | 5 days | 10 days | 21 days |
|---|---|---|---|---|
| 2025-26 | +0.16 [0.03, 0.24] | +0.33 [0.08, 0.47] | +0.36 [0.07, 0.50] | +0.37 [-0.01, 0.57] |
| 2009-24 | +0.20 [0.13, 0.26] | +0.20 [0.12, 0.27] | +0.15 [0.06, 0.23] | +0.10 [-0.01, 0.19] |

- **Loss agrees at 1 day.** Adding the score to VIX cut loss by 5.7% (p = 0.03) in 2025-26 and 4.6% (p = 0.003) in 2009-24. The report prints the first figure but not the second.
- **It is not disclosed.** The reviewer's own log has these numbers (`R_recheck.txt`, "given VIX"); the report never mentions them. It also omits that R3's pre-specified in-sample test passed the joint 18-test correction at 1, 5 and 10 days. That test fails only after a placebo calibration added once results were seen (R3 section 2).
- **Fix.** Split the row. "Beats VIX": not shown. "Adds to the VIX level alone": a small gain, *shown* under the stated rule, or *suggested* if the rule is tightened to require the calibration. "Adds to VIX plus VIX/VIX3M": not shown. If the rule changes, say so and apply it to every row. Report the table above. The recommendation need not change, because VIX's own one-year rank gives a similar gain.

### SHOULD FIX

**2. Section 5, "The last two rows matter most": the harshest baseline is shown and the pre-specified one is left out.**
- C1's plan named two baselines for this question: VIX, and recent volatility plus VIX. R2 calls the second "the bar". VIX plus VIX/VIX3M is not in that plan, and the report does not say so. Both of its parts also feed the score (40% of the weight).
- Loss change from adding the score to recent volatility plus VIX (mine; C1 has the same 2025-26 figures and 2009-24 figures within 0.4 points):

| | 1 day | 5 days | 10 days | 21 days |
|---|---|---|---|---|
| 2025-26 | -2.8% (p 0.05) | -6.4% (p 0.10) | -5.2% (p 0.19) | -3.7% (p 0.28) |
| 2009-24 | -2.5% (p 0.02) | -2.7% (p 0.07) | -1.9% (p 0.22) | -0.3% (p 0.70) |

- **Fix.** Add these rows and label the VIX/VIX3M baseline as chosen later. It may still be the best practical bar; say why.

**3. Section 1, "about as well as VIX did": too kind at one day.**
- The score was worse than VIX at 1 day in 2025-26: correlation difference -0.04 [-0.09, -0.01], and 22% higher forecast loss when used alone (p < 0.001). R3's table shows that loss as 1.22. The report gives neither figure and prints only the comparison with VIX's rank.
- **Fix.** Add a "score minus VIX" row, and write "about as well at 5 to 21 days, worse at 1 day".

**4. Section 5, 2009-24 row (0.49 against 0.80): too harsh without its counterpart.**
- The score is built to measure volatility relative to the past year. On that target the order reverses. At 5 days in 2009-24 the score has 0.65, VIX 0.22 and VIX's one-year rank 0.64 (mine; also in C1 and, as R², in R1).
- The "one-line rule" the report prefers has the same weakness as the score on absolute volatility: 0.53 in 2009-24. The table shows that rule for 2025-26 only.
- **Fix.** Add the relative-volatility result, and the 2009-24 figures for VIX's rank.

**5. Section 6, "cut to 62.5% in 'elevated' and 25% in 'extreme'": the reader is not told that no document states these sizes.**
- They are the team's midpoints of a range. The verdict quotes only their result (-5.1 points). The nearest thing to a stated rule, `README.md:268`, gives half of it: -2.6 [-6.8, +1.4], Sharpe -0.04. Across six sensible readings I get -2.6 to -7.7. R3 says plainly that "the most direct reading of the README halves the headline"; the final report drops that.
- **Fix.** Say the ladder is an interpretation, and give the range in the verdict.

**6. Recommendation 6 and "No gain over VIX" (section 6): the recommended 1/VIX sizing gets gentler treatment than the label.**
- 1/VIX is the rule whose 2025-26 shortfall excludes zero: -4.6 [-8.3, -1.5] (mine). The label's does not. The text says only that 1/VIX "also lagged".
- The report quotes label minus 1/VIX for 2025-26 (-0.5) but not for 2009-24, where the label was ahead: +1.3 points [-0.6, +3.4]. Its own log has that figure; a reader would have to subtract two table rows to see it.
- **Fix.** State both. The case for 1/VIX is steadier risk, and that part holds.

**7. Recommendation 7, "Two years can only detect a gain over VIX of about 19% at 5 days": wrong number for the test proposed.**
- The 19% belongs to VIX alone. The test proposed is against VIX plus VIX/VIX3M, which is far less noisy. There, two years can detect a gain of about 4% at 5 days, and 2009-24 about 2% (mine, same 2.8-standard-error rule as R3).
- As written, a workable test looks hopeless. It also undersells the finding: the added value is already bounded near zero.
- **Fix.** Replace 19% with about 4%, and set the success threshold from it.

**8. Section 5, "I found no sign of tuning": the main contrary hint is missing, and the evidence is from the wrong period.**
- R3 reports that 2025 was the best of the 18 years since 2009 for what the score adds given VIX. I confirm it: +0.48 at 5 days, against +0.32 for the next best year and +0.12 in 2026. That is what tuning, or luck, would look like.
- "Beat only 16% of the 420 variants" covers 2025-26, and the author could not see most of 2026. For 2025 alone the figure is 41% (`C2_robust.txt`). It also tests tuning on Sharpe, not on forecasting.
- **Fix.** Give the 41% figure and the 2025 fact, and write "tuning cannot be ruled out".

**9. Two analyses added after seeing results are not labelled as such where they are used.**
- *From 24 February 2026* (section 5): no intervals and no label. At 21 days the score's interval is [0.06, 0.64] on 191 days, so "no better than VIX at any horizon" is weak evidence.
- *The ±0.10 deadband* (recommendation 5): R1 chose the width on the full history, including 2025-26. "No detectable cost" rests on an interval of [-4.3, +3.4] points a year, which cannot rule out a real cost.
- The two-day against three-day comparison is labelled properly.
- **Fix.** Mark both as exploratory in the text and print the intervals.

### MINOR

**10. Section 5, "only 7% of flagged days were followed by such a fall": no base rate.** The rate was 7.5% after flagged days, 1.4% after others and 3.8% overall. Flagged days were about five times as likely to precede a large fall (2009-24: 10.6% against 2.5%). Add the comparison.

**11. Section 5, "including over 16 years" is wrong for the loss table.** The first forecast needs 504 earlier days, so the "2009-24" loss rows start in autumn 2010 and cover about 14 years. They leave out 2009. C1 says so; the report does not.

**12. Defect 3 is incomplete.** A missing GLD or UUP row blanks the score for 252 days too, as TLT, HYG and VIX do (reproduced). `status` gives no warning, but it does print the old date ("As of: 2026-09-14"). Say both.

**13. Defect 6 blames the wrong helper.** `fit_gaussian_hmm` returns smoothed values. The daily one, `rolling_hmm_probabilities`, keeps only the last row (`tier2.py:263`), which equals a forward-only filter to 1e-13 in my test. A2 says this too.

**14. Defect 2, "same advice in `report.py:85-86`": not quite.** That line says to reduce *risk* by 25-50%, which does not cancel. Lines 92-93 (half size, double stop) do.

**15. Section 4.** Carver's file has a 10% buffer but no position or leverage cap, only a cap on forecasts; "with a cap" fits MSCI. Man's table also shows the best 1% of months shrinking from 11.8% to 7.3-7.7%, which belongs next to "smaller losses".

**16. Standalone reading.** The report never lists the five inputs or the three cut-offs, and does not say its Sharpe ratios assume cash earns nothing (R3: the gap widens to -0.29 on returns above a 4% cash rate). Two lines would fix it.

## What I attacked that held up

**Numbers**

| Claim | Report | Mine |
|---|---|---|
| 2025-26 score rebuilt from prices, GARCH refitted rather than taken as stored | difference 0 | difference 0 on 497 days |
| Score, rank correlation at 1 / 5 / 10 / 21 days, 2025-26 | 0.59 / 0.69 / 0.67 / 0.62 | same |
| VIX, same | 0.63 / 0.67 / 0.62 / 0.55 | same |
| Score / VIX at 5 days, 2009-24 | 0.49 / 0.80 | same |
| Loss change, score added to VIX, 2025-26 | -5.7 / -10.9 / -10.2 / -8.0% | same |
| Same, with VIX/VIX3M in the baseline | -0.6 / -2.2 / -2.9 / -2.2% | same |
| Sizing gap, 2025-26 | -5.1 [-11.5, +0.6]; Sharpe -0.23 | -5.2 [-11.2, +0.3]; -0.23 |
| Sizing gap, 2009-24 | -0.7 [-3.2, +1.9]; Sharpe +0.11 | -0.7 [-3.0, +1.7]; +0.11 |
| Volatility change, 2025-26 / 2009-24 | -3.2 / -2.6 points | same, both intervals below zero |
| Label changes: stored / documented rule / deadband | 485 / 303 / 292 | same; 698 labels differ |
| VIX at 25 or more, label low or normal | 225 of 813; 0 of 44 | same |
| Extreme days, 2025-26 | 59 in four episodes, +0.40% next day | 59 in nine runs, four episodes, +0.40% |

I used share accounting, random block lengths and separately written forecasts. I found no error in timing, alignment, overlap, units or sample boundaries beyond item 11.

**Reasoning**
- **Look-ahead.** Signals use data to the close and trades fill at the next open.
- **"No benefit shown" is not turned into "does not work"** for sizing, stops, momentum or premium.
- **The long-only daily test** is disclosed as a stand-in, with intraday and options use called not testable.
- **Commit dates.** The first commit is 11 February 2026 and `1e7d744` is 23 February, both correct. The score's formula has not changed since the first commit, so its clean period could start on 12 February. The answer is the same (0.64 against 0.67 at 5 days).
- **Deadband.** Widths from ±0.05 to ±0.15 all give sizing results indistinguishable from the shipped filter. ±0.05 makes more changes (609), so the width matters for that.
- **Defects 1, 3, 4 and 5 are real**, with correct line references. Defect 2 is real in the guide's own examples.
- **Recommendations.** 1 to 5 stand even if the sizing result is wrong, because they rest on contradictory documents, contract arithmetic and code defects. I would not reorder them.

**Sources I opened**
- [Turbulence against VIX](https://arxiv.org/pdf/2203.05603), Table 1: VIX has the higher Sharpe in five of six pairings and the smaller drawdown in all six, over 337 months. The second-hand warning is right. Three of the six drawdown gaps are about one point or less.
- [Man Group](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf), Exhibit 5: every quoted figure matches.
- [The 103-strategy retest](https://www.lehigh.edu/~xuy219/research/COWY.pdf): 53 against 50 is right. Only 8 of the 53 and 4 of the 50 are significant.
- [Two Sigma](https://www.twosigma.com/wp-content/uploads/2021/10/Machine-Learning-Approach-to-Regime-Modeling_.pdf): the quotation is exact and in context.
- [Kritzman and Li](https://www.top1000funds.com/wp-content/uploads/2010/11/FAJskulls.pdf), Table 6: one carry trade, information ratio 0.92 against 0.50 for VIX.
- [MSCI](https://www.msci.com/eqb/methodology/meth_docs/MSCI_Risk_Control_Indexes_Methodology_Sept2022.pdf): 150% cap and 5% buffer confirmed.

**Not checked:** the stop, momentum and premium tests, R1's simulations, defects 7 and 8, and R3's placebo calibration.
