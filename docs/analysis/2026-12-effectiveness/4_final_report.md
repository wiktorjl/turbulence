# How effective is the turbulence algorithm? Final report

Independent review of the [theory](1_theory_report.md), [literature](2_literature_report.md) and [empirical](3_empirical_report.md) reports, called R1, R2 and R3 below. I recomputed the main numbers with separate code (Appendix B).

**Review status:** an independent skeptic reviewed this report over two rounds and a final check, and agreed with it subject to minor edits, all now made; neither of us rechecked the stop and momentum tests, R1's and R3's simulations, R3's placebo calibration and 420-variant grid, or the measured size of defects 7 and 8.

## 1. Verdict

**It works as a daily gauge of how volatile US stocks are compared with the past year. It knows a little that the level of VIX does not, but a one-line VIX rule captures most or all of that. No test here shows that acting on its size, stop or strategy advice pays.**

- **In 2025-26 the score did rank coming volatility**, about as well as VIX over the next 5 to 21 days and worse over the next day.
- **It adds to the level of VIX, but not measurably to VIX's own one-year rank.** Among days with similar VIX, a higher score still went with higher volatility over the next 1, 5 and 10 days, in 2025-26 and in 2009-24. Once today's VIX is also ranked against its past year, nothing further is shown. That is why the score does not earn its complexity.
- **Cutting size on the label lowered volatility but did not improve results** over holding the same average position all the time. The documents give ranges, so any single rule is an interpretation:
  - 62.5% size in "elevated" and 25% in "extreme", the test fixed in advance: return gap of -5.1 points a year in 2025-26 [-11.5, +0.6].
  - 62.5% and 50%, the most direct reading of the README: -2.5 [-6.9, +1.7].
  - Six sensible readings gave -2.5 to -7.7. That is no benefit shown, not proof of harm.

**The algorithm in brief.** The score (0 to 1) averages five inputs: VIX (25%), a one-day cross-asset "turbulence" index (25%), 30-day realised volatility (20%) and a GARCH volatility estimate (15%), each ranked against the past year, plus the ratio of VIX to three-month VIX, written VIX/VIX3M (15%). Cut-offs at 0.25, 0.50 and 0.75 give the labels low, normal, elevated and extreme.

| Claim | Verdict | Strength of evidence |
|---|---|---|
| Measures current volatility relative to the past year | Holds | Strong |
| Uses no future data | Holds | Strong |
| Ranks SPY volatility over the next 1 to 21 days | Holds, but it is a low bar | Strong |
| Beats VIX at ranking absolute volatility | No. Worse at 1 day; level at 5 to 21 days in 2025-26, well behind in 2009-24 | Strong at 1 day, moderate beyond |
| Adds to the level of VIX | Holds, but small: better ranking at 1, 5 and 10 days, lower forecast error at 1 day only | Moderate |
| Adds to VIX plus VIX's one-year rank | Not shown | Moderate |
| Adds to VIX plus VIX/VIX3M | Suggested for ranking at 5 days; no lower forecast error shown | Weak |
| Cutting size on the label improves results | No better return or Sharpe shown; volatility is lower | Weak on returns, strong on volatility |
| Warns of falling prices | Not shown. Large falls are likelier on flagged days, but so are large rises | Moderate |
| Wider stops, momentum or premium selling suit high regimes | No benefit shown on daily data; the intended intraday and options uses were not testable | Weak |
| Mahalanobis turbulence "outperforms VIX" (`TURBULENCE.md:185`) | Contradicted for the S&P 500 | Moderate |
| Code does what the documents say | False in several places | Strong |

**Three kinds of statement.** *Shown*: a fact of the code, a result that survives correction for multiple tests, or one whose interval excludes zero in both 2025-26 and 2009-24. *Suggested*: points one way but could be luck, or comes from an analysis chosen after seeing results, which I mark *exploratory*. *Not testable*: this data cannot answer it. Brackets are 95% intervals, from resampling blocks of days unless noted, because neighbouring days are related.

## 2. What to use it for

**Good for**
- A quick daily check on how unusual volatility is. In 2025-26, SPY volatility over the next 5 days averaged 10.8% after "low", 12.3% after "normal", 20.1% after "elevated" and 28.7% after "extreme".

**Not for**
- **Direction.** It is not a sell signal.
- **Switching position size, stop width or strategy.**
- **Comparing risk across years.** In 2009 VIX averaged 31.5 and the label was never "extreme".
- **Telling "low" from "normal".** At 21 days their later volatility cannot be told apart (ratio 1.08 [0.93, 1.19], 2025-26, R3).

## 3. What theory and code say

**Shown**

- **The calculation is causal.** I rebuilt all 4,609 daily scores from prices, using only past and same-day data, and matched the stored values exactly. I took the GARCH input as stored; the theory team refitted it and got the same values, as did the skeptic for 2025-26. The label needs the day's close, so it can be traded from the next session.
- **The score is relative.** Four of five inputs are ranks against the past year (`composite.py:360-369`), so the level of risk is lost. From 2008 to 2026, the label was "low" or "normal" on 225 of the 813 days with VIX at 25 or more. In 2025-26 this happened on none of 44.
- **One noisy input drives the daily moves.** The turbulence index (Kritzman-Li) measures how unusual one day's returns are across five ETFs. It has 25% of the weight and causes 78% of the variance in daily score changes.
- **The HMM, Hamilton, absorption-ratio and clustering models do not affect the score**, although `README.md:34-47` says they do.

**Suggested**

- **The design has real merits.** Its inputs are recognised, two of them look forward, and it has few settings to overfit.
- The five inputs behave like about 2.3 separate signals (R1), not independent ones as `README.md:11` says.
- "Correlation breakdown" is mostly the size of moves. A version of the index that ignores correlations explains 90% of its variation (log scale, 2008-2026, R1).

## 4. How professionals do it

I opened the two sources marked †. The skeptic opened every source linked here and confirmed the figures quoted.

- **They size from a volatility forecast, not a regime label.** [MSCI's risk-control indexes](https://www.msci.com/eqb/methodology/meth_docs/MSCI_Risk_Control_Indexes_Methodology_Sept2022.pdf) add a cap and a small no-trade buffer. [Carver's open-source system](https://raw.githubusercontent.com/robcarver17/pysystemtrade/develop/sysdata/config/defaults.yaml)† has a 10% buffer and caps its forecasts, not its positions. [Two Sigma](https://www.twosigma.com/wp-content/uploads/2021/10/Machine-Learning-Approach-to-Regime-Modeling_.pdf) says of its own four-regime model: "this model is not predictive".
- **The dependable effect is smaller extremes in both directions, not higher returns.** In [Man Group's study](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf) of US equities (1927-2017), the average of the worst 1% of months improved from -11.4% to between -8.3% and -10.1%, and the best 1% shrank from 11.8% to between 7.3% and 7.7%. Sharpe rose from 0.40 to 0.48-0.51. A [broader retest](https://www.lehigh.edu/~xuy219/research/COWY.pdf) found that 53 of 103 strategies improved and 50 did not.
- **Turbulence against VIX.** The claim in the docs comes from one currency trade. In a [comparison on the S&P 500](https://arxiv.org/pdf/2203.05603)† (337 months, 1991-2019), VIX had the higher Sharpe in five of six pairings and the smaller drawdown in all six. The table is second-hand and mentions no costs or significance tests.

The one-year ranks, the unsmoothed one-day turbulence reading and the stop table are not standard. No source tested this combination, so applying any of them to it is inference.

## 5. Predictive power in 2025-26

![Rank correlation of each signal with later volatility](figures/C1_rank_correlation.png)

### Does it rank volatility, and does it beat VIX?

Rank correlation runs from 0 (no relation) to 1 (perfect ordering).

| Correlation with SPY volatility over the next | 1 day | 5 days | 10 days | 21 days |
|---|---|---|---|---|
| **Score, 2025-26** | 0.59 [0.47, 0.67] | 0.69 [0.52, 0.78] | 0.67 [0.46, 0.76] | 0.62 [0.36, 0.75] |
| VIX, 2025-26 | 0.63 [0.53, 0.72] | 0.67 [0.50, 0.77] | 0.62 [0.40, 0.74] | 0.55 [0.31, 0.69] |
| VIX's one-year rank, 2025-26 | 0.66 | 0.72 | 0.69 | 0.65 |
| Score minus VIX, 2025-26 | -0.04 [-0.10, -0.01] | +0.02 [-0.07, +0.11] | +0.05 [-0.07, +0.15] | +0.08 [-0.09, +0.21] |
| Score minus VIX's rank, 2025-26 | -0.07 [-0.11, -0.03] | -0.03 [-0.10, +0.02] | -0.02 [-0.11, +0.05] | -0.03 [-0.13, +0.04] |
| *Score / VIX / VIX's rank, 2009-24* | *0.47 / 0.72 / 0.51* | *0.49 / 0.80 / 0.53* | *0.46 / 0.78 / 0.50* | *0.41 / 0.73 / 0.44* |

- **Shown: the score ranks volatility.** This was planned in advance and passes R3's strictest correction, over all 18 planned tests. The bar is low, because volatility clusters and most volatility measures would pass.
- **Shown: it is worse than VIX at 1 day.** Used alone, its forecast error was 22% higher in 2025-26 [12, 32] and 76% higher in 2010-24 [58, 93].
- **The 2009-24 row flatters VIX**, because the score is built to measure volatility *relative to the past year*. On that target, at 5 days in 2009-24, the score had 0.65 [0.57, 0.71], VIX's rank 0.64 [0.55, 0.70] and VIX 0.22 [0.08, 0.37]. In 2025-26 they had 0.68, 0.67 and 0.57.

### Does it add to VIX?

Holding extra ranking information, making a better forecast and paying off (section 6) are three separate questions.

**1. Extra ranking information.** The table gives the score's rank correlation with later volatility while the measures in the first column are held fixed. Zero means the score adds nothing to them. It is fitted within each period, so it is not a forecast test.

| Held fixed | Period | 1 day | 5 days | 10 days | 21 days |
|---|---|---|---|---|---|
| **VIX** (planned) | 2025-26 | +0.16 [0.02, 0.25] | +0.33 [0.08, 0.47] | +0.36 [0.09, 0.50] | +0.37 [0.05, 0.56] |
| | 2009-24 | +0.20 [0.14, 0.26] | +0.20 [0.12, 0.27] | +0.15 [0.06, 0.23] | +0.10 [-0.01, 0.21] |
| VIX, VIX/VIX3M (chosen later) | 2025-26 | +0.10 [-0.03, 0.19] | +0.26 [0.06, 0.37] | +0.28 [0.05, 0.40] | +0.26 [-0.00, 0.42] |
| | 2009-24 | +0.08 [0.03, 0.12] | +0.08 [0.01, 0.14] | +0.07 [-0.02, 0.14] | +0.06 [-0.04, 0.15] |
| VIX, VIX's one-year rank (chosen later) | 2025-26 | +0.04 [-0.10, 0.15] | +0.15 [-0.04, 0.27] | +0.16 [-0.05, 0.30] | +0.09 [-0.10, 0.26] |
| | 2009-24 | +0.04 [-0.01, 0.09] | +0.06 [-0.01, 0.12] | +0.04 [-0.04, 0.12] | +0.04 [-0.04, 0.13] |

- **Shown: at 1, 5 and 10 days the score ranks volatility beyond what the level of VIX tells you**, in both periods. The other planned baseline, VIX plus past 21-day volatility, gives the same answer (5 days: +0.30 [0.09, 0.41] and +0.19 [0.11, 0.26]). R3's matching regression test passed its 18-test correction as planned at these horizons. It fails under a stricter calibration added after results were seen (lowest p = 0.077).
- **Not shown: that it adds to VIX's own rank.** Every interval in the last two rows includes zero, and holding VIX/VIX3M fixed as well changes little. The rank alone adds as much to VIX as the score does: +0.39 [0.21, 0.52] at 5 days in 2025-26 and +0.20 [0.10, 0.28] in 2009-24. So the score's extra information looks like "where VIX stands against its past year". The 2025-26 intervals could still hide a modest extra contribution.
- **Suggested:** beyond VIX and VIX/VIX3M, a trace remains at 5 days. Its interval excludes zero in both periods, but I chose that baseline later (exploratory).

**2. A better forecast.** Change in forecast error from adding the score, with forecasts refitted daily on past data only. Negative is better. "Recent volatility" is the past 1, 5 and 21 days. The brackets are 1.96 standard errors either side.

| Score added to | Period | 1 day | 5 days | 10 days | 21 days |
|---|---|---|---|---|---|
| **VIX** (planned) | 2025-26 | -5.7% [-10.9, -0.6] | -10.9% [-24.2, +2.5] | -10.2% [-23.9, +3.6] | -8.0% [-20.6, +4.7] |
| | 2010-24 | -4.6% [-7.6, -1.6] | -5.7% [-10.4, -1.0] | -4.3% [-9.2, +0.7] | -1.6% [-5.5, +2.3] |
| **Recent volatility, VIX** (planned) | 2025-26 | -2.8% [-5.6, -0.0] | -6.4% [-14.0, +1.2] | -5.2% [-12.9, +2.5] | -3.7% [-10.3, +2.9] |
| | 2010-24 | -2.5% [-4.5, -0.5] | -2.7% [-5.7, +0.2] | -1.9% [-4.9, +1.1] | -0.3% [-2.1, +1.4] |

- **Shown, narrowly: a small gain at 1 day over both planned baselines.** The second only just qualifies, and neither 2025-26 figure survives correction over the four horizons.
- **Not shown: a gain at 5 to 21 days.** In 2025-26 it came mostly from one year: at 5 days over VIX, -16.4% [-34.8, +2.0] in 2025 and -0.8% [-12.4, +10.7] in 2026.
- **Not shown: any gain over the stronger VIX baselines.** Every interval includes zero. With VIX and VIX/VIX3M in the baseline, the change was between -0.6% and -2.9% in 2025-26 and between -0.4% and +0.7% in 2010-24. With VIX and its one-year rank, it was between -0.7% and -2.6%, then between -0.4% and +0.7%. At 5 days in 2025-26 the two were -2.2% [-5.2, +0.8] and -2.3% [-5.9, +1.2].
- **Those two baselines were chosen later, not planned.** I still use them for the practical decision, because these measures are free and need one line each. VIX's rank added to VIX gives most of the first row's gain: -5.5%, -8.8%, -7.7% and -5.2%.

The first forecast needs 504 earlier days, so these figures start in September 2010, not 2009.

### Was 2025 a clean test?

**No, and tuning cannot be ruled out.** The first commit is dated 11 February 2026 and the label rule changed on 23 February (`1e7d744`), so the author could already see 2025.
- **For concern:** what the score adds given VIX was larger in 2025 than in any other year since 2009: +0.48 at 5 days, against +0.32 in 2011, the next best, and +0.12 in 2026.
- **Against:** equal weights give the same +0.48, so the choice of weights did not produce it. The choice of inputs could have. On Sharpe in 2025, the documented setup beat 41% of the 420 variants sharing its size rule, about average (R3's log).
- **Exploratory:** only the 211 days from 24 February 2026 are new to the current rules. Score minus VIX there was -0.03 [-0.13, +0.03], -0.04 [-0.18, +0.09], -0.02 [-0.18, +0.13] and -0.09 [-0.27, +0.09] at the four horizons. That is too little data to separate them.

### Direction and tails

- *Not shown:* any link with later returns. The correlation was slightly positive (+0.08 to +0.11, 2025-26, R3).
- *Shown: large moves are likelier on flagged days, in both directions.* In 2025-26, a fall of 1.75% or more followed 7.5% of elevated or extreme days (15 of 201) and 1.4% of others, a difference of 6.1 points [+1.0, +11.1]. A rise of 1.61% or more followed 9.0% and 1.0% (+7.9 [+4.5, +11.5]). The pattern was the same in 2009-24: falls 10.6% against 2.5%, rises 11.1% against 2.3%. This is volatility, not a warning of falls.
- A VIX cut-off flagging as many days did as well: falls followed 7.0% of its days in 2025-26 and 11.1% in 2009-24.

## 6. Does acting on it pay?

**Test.** Hold SPY, cut size by label, and trade at the next open for 1 basis point. Compare with a constant position of the same average size, so that simply holding less earns no credit. 1/VIX is scaled to the label's average size. Cash earns nothing.

![Label sizing against a constant position](figures/C2_vs_matched_constant.png)

In the figure, "mid" is 62.5/25, "light" is 75/50 and "heavy" is 50/0.

| Gap against a constant of equal average size | Return, points a year | Sharpe | Volatility, points |
|---|---|---|---|
| **Label 62.5/25, 2025-26 (planned)** | -5.1 [-11.5, +0.6] | -0.23 [-0.76, +0.23] | -3.2 [-5.8, -0.7] |
| **Label 62.5/50 (`README.md:268`), 2025-26** | -2.5 [-6.9, +1.7] | -0.03 [-0.39, +0.27] | -2.6 [-4.4, -0.6] |
| Size by 1/VIX, 2025-26 | -4.6 [-8.7, -1.3] | -0.21 [-0.50, +0.02] | -2.6 [-5.2, -0.6] |
| *Label 62.5/25, 2009-24* | *-0.7 [-3.2, +1.9]* | *+0.11 [-0.09, +0.33]* | *-2.6 [-4.2, -1.3]* |
| *Label 62.5/50, 2009-24* | *-0.2 [-2.0, +1.7]* | *+0.12 [-0.02, +0.26]* | *-2.2 [-3.4, -1.2]* |
| *Size by 1/VIX, 2009-24* | *-2.0 [-4.3, +0.4]* | *+0.06 [-0.12, +0.25]* | *-3.2 [-4.8, -1.9]* |

- **The sizes are readings, not quotations.** 62.5% is the midpoint of "cut 25-50%". 25% appears once, in a worked example (`USAGE.md:517`); `README.md:268` says "half size". The other readings of elevated/extreme gave -3.4 [-7.6, +0.4] for 75/50, -4.3 [-10.6, +1.7] for 50/25, -6.9 [-15.4, +0.8] for 50/0 and -7.7 [-16.7, +0.3] for 62.5/0, all 2025-26. Holding less in "extreme" did worse. The contradictory table in defect 1, read literally, holds more there and gave +1.7 in 2025-26 [-4.8, +8.8] (R3).
- **Shown:** lower volatility, in both periods, under every reading.
- **Not shown:** a better return or Sharpe. Two years could only detect a gap of about 8 points a year (R3). If cash earned 4%, the Sharpe gaps in the first two rows would be -0.29 and -0.08.
- **1/VIX has no return advantage either.** It is the only rule in the table whose 2025-26 shortfall excludes zero. Label 62.5/25 minus 1/VIX was -0.5 points a year [-4.6, +3.3] in 2025-26 and +1.3 [-0.8, +3.4] in 2009-24, so neither is shown to be better.
- **What 1/VIX does better is steady the risk.** Against constant size it narrowed the spread of realised risk by 0.063 [0.019, 0.095] in 2025-26 and 0.121 [0.076, 0.162] in 2009-24. Label 62.5/50 did so only in 2009-24, by 0.046 [0.007, 0.080]; label 62.5/25 did so in neither. Head to head, 1/VIX was steadier than label 62.5/50 in 2009-24 but not in 2025-26.
- **Why sizing down lagged (suggested):** SPY gained 0.40% on average the day after an "extreme" close [+0.06%, +0.82%, R3]. These 59 days fall within four episodes, all of which rebounded.
- **The most favourable result I found:** from September 2008, label 62.5/50 raised Sharpe by 0.16 [0.02, 0.29]. It is one of many uncorrected comparisons, and sizing by past volatility gave about the same (+0.17 [-0.04, +0.39]).

**Other advice (R3; only the premium figures were rechecked, by the skeptic), 2025-26**
- **Stops.** Regime multiples gained 0.5 basis points a trade over one fixed multiple [-5.9, +7.2].
- **Momentum.** After elevated or extreme closes, daily returns leaned towards reversal (autocorrelation -0.13 [-0.25, +0.05]).
- **Selling premium.** VIX minus later volatility averaged 2.6 points in "elevated" [-2.9, +7.1] and 0.2 in "extreme" [-10.1, +10.6], against 4.7 in "normal". The 5th percentile, which one case in 20 fell below, was -24 to -30 points after both, against -4 to -5 after "low" and "normal" (R3 words this as "the worst 5% of cases"). Avoiding naked short premium in both fits the numbers.
- **Not testable:** intraday stops, support and resistance setups, and option profits.

## 7. Defects, ranked by consequence

Paths are relative to `src/turbulence/` for code and `docs/` for documents, except `README.md` at the root.

| # | Defect | Where | Consequence |
|---|---|---|---|
| 1 | Size advice contradicts itself. One table prints "50-75% reduced" for elevated and "0-50% reduced" for extreme | `USAGE.md:289-290` against `USAGE.md:188-189`, `README.md:27-28` | Read literally, you hold more in the worst regime |
| 2 | The wider stop cancels the size cut: 2 contracts x 4 points becomes 1 x 8 | `USAGE.md:473-475`, `497-499`; same in `report.py:92-93` (half size, double stop) | Money at risk is unchanged when the guide says cut it |
| 3 | One missing TLT, GLD, UUP, HYG or VIX row blanks the score for 252 trading days (a missing VIX3M row costs one). `status` then shows the last old regime with its old "As of" date and no warning | `composite.py:85,98`; `cli_compute.py:52`; `cli_analysis.py:50,180` | Easily missed outage. It has not happened in the frozen data |
| 4 | `backtest` never compares the score with later returns or volatility | `backtest.py:201-224`; claimed at `README.md:189-191` | False reassurance |
| 5 | The "3-day" filter switches on the second day, and the two days need not agree | `composite.py:212,227-232` | 698 of 4,607 labels differ from the documented rule; 485 changes against 303 |
| 6 | The docs advise sizing on HMM probabilities that are never computed. One helper, `fit_gaussian_hmm`, returns smoothed values, which use later data; `rolling_hmm_probabilities` keeps only the last day, so it does not look ahead, but it leaves gaps where a fit fails (R1) | `TURBULENCE.md:140`, `USAGE.md:180`; `tier2.py:87-89`, `263` | None today; look-ahead if the first helper is used for history |
| 7 | `compute --start-date` overwrites stored history | `storage.py:149-150` | Small: 4 labels changed in R1's test |
| 8 | GARCH input omits the current day's shock | `tier2.py:149,307` | Small: 3.7% of labels |

R1 section 8 and R2 section 6 list the remaining documentation errors.

## 8. Recommendations, in order

| # | Do this | Why | Effort | How to tell it worked |
|---|---|---|---|---|
| 1 | **Stop using the label to switch size, stops or strategy.** Say so in the docs and in `report.py`. One exception is worth keeping as a caution: no naked short premium in "elevated" or "extreme" (section 6) | No better return or Sharpe shown under any reading (section 6); defects 1 and 2 | Small: text only | Apart from that caution, no document or report gives an action per regime |
| 2 | **Set contracts from money at risk:** risk budget divided by stop distance, with one ATR multiple | Defect 2. ATR widens when volatility rises, so this already cuts contracts then. At best expect steadier risk, not more return: against constant size, sizing by past 21-day volatility had a return gap of -3.4 points a year in 2025-26 [-8.5, +1.3] | Small | Every worked example risks the stated amount |
| 3 | **Tag your own trades** with the previous close's label and VIX | Only your records can test the intraday use | Small, then ongoing | Results and stop-outs differ by label more than by VIX alone |
| 4 | **Tolerate short data gaps and warn when the score is stale** | Defect 3 | Small, plus a test | Delete one TLT row: the score continues, or `status` warns |
| 5 | **Make the filter explicit.** Either document two days, or use a ±0.10 deadband (switch only once the score is 0.10 past a cut-off) | Defect 5. The deadband made 292 changes instead of 485 over 2008-2026 (*exploratory:* R1 chose its width on that history). Its effect on returns is unclear: shipped filter minus deadband was -0.4 points a year [-4.3, +3.4] in 2025-26 | Small | New tests cover two-day blips and disagreeing days |
| 6 | **Show VIX, its one-year rank and VIX/VIX3M beside the score.** If you size from a stop (recommendation 2), size already falls when volatility rises, so do not add 1/VIX on top. If you do not, hold a constant size, or size by 1/VIX with a cap and a buffer if steadier risk is worth a possible cost in return | The rank carries most or all of what the score adds to VIX. 1/VIX steadied risk in both periods, but its return gap to constant size was -4.6 points a year in 2025-26 [-8.7, -1.3], and it did not beat the label on return | Medium | Only one rule sets your size. If it is 1/VIX, realised risk varies less than with constant size, at a return cost you accepted beforehand |
| 7 | **Rebuild `backtest` around one question:** does the score cut forecast error beyond VIX, its one-year rank and VIX/VIX3M? Save each day's score unaltered from now on | Defect 4; section 5. Beating the level of VIX alone is too easy, since its rank does that | Medium | On new data, over a period fixed in advance, the interval for the 5-day gain excludes zero. Two years can detect a gain of about 2% (about 4% if the baseline leaves out the rank); 2025-26 gave 0.7% [-0.8, 2.3]. Until it passes, read volatility from the VIX measures |
| 8 | **Remove what does nothing:** HMM, Hamilton, absorption ratio, clustering. Consider dropping the turbulence input | They never reach the score. *Exploratory:* without the turbulence input, 5-day rank correlation changed by +0.02 [-0.03, +0.05] in 2025-26 and +0.05 [+0.03, +0.08] in 2009-24, and the score added as much to VIX | Medium | `compute` runs faster with identical scores; test the input change on new data |

Do not tune the weights. Equal weights correlate 0.997 with the current score (R1).

## 9. Limitations, and what would change the verdict

- **Two years, about five volatility episodes, all followed by rebounds.** A long, slow bear market could reverse the sizing result.
- **Shared data.** All the project-specific evidence comes from one price set and one signal, so agreement between the teams is not independent confirmation.
- **Order of work.** The teams say they fixed their main tests before seeing results. Nothing in git confirms it. I chose the VIX-rank and VIX/VIX3M baselines knowing the results.
- **A stand-in for your trading.** The tests hold SPY and act once a day. You trade ES intraday with judgement.
- **Reproducibility.** `.gitignore:42` excludes the frozen data, so a commit of this folder will not carry it, and a fresh download will differ slightly.

**I would change my mind if** new data showed the score reducing forecast error beyond VIX, its rank and VIX/VIX3M, if your trade log showed the label separating good trades from bad better than VIX does, or if label sizing beat both constant size and 1/VIX through a long bear market. Returns alone will not settle it soon: the simulation log behind R3 puts the wait for a clear Sharpe result at decades.

---

## Appendix A. Conflicts between the reports, and how I resolved them

| Issue | Resolution |
|---|---|
| R1 (line 15) calls 2025-26 "out of sample" | Only partly right. The forecasts used past data only, but the design dates from February 2026 |
| R1: the two-day filter does "no measurable harm". R3: a true three-day filter narrows the sizing gap from -5.1 to -1.9 | Different criteria. Directly compared, two days trailed three by 3.4 points a year in 2025-26 [-7.1, -0.1], but not in 2009-24 (+0.3 [-0.7, +1.4]). One of several variants tried, uncorrected. Neither rule is shown to be better for trading |
| R1 asks for an economic test of the ±0.10 deadband; R3 did not run it | I did: no measurable difference in 2025-26 (recommendation 5) or in 2009-24 (0.0 [-1.1, +1.1]) |
| R1 and R2 recommend sizing from volatility; R3 says simple rules "did about as well" | True, but R3's text does not say they also lagged the constant. The 1/VIX shortfall excludes zero in 2025-26. I recommend sizing from the stop to keep money at risk consistent, and 1/VIX only for steadier risk |
| VIX far ahead of the score (R1, 2008-2026), or level with it (R3, 2025-26) | Both right. VIX wins on absolute volatility when its typical level differs between years; the score wins on volatility relative to the past year. R2 cites the 225 high-VIX days without saying that none fell in 2025-26 |
| R1 and R2 suggest averaging the turbulence input; the note behind R3 found dropping it helps | *Exploratory:* at 5 days in 2009-24, averaging over 10 days lowered the rank correlation by 0.03 [0.01, 0.05] and dropping the input raised it by 0.05 [0.03, 0.08]. In 2025-26 neither was distinguishable at 5 days |
| VIX's one-year rank against the score | A tie beyond 1 day in 2025-26. In 2009-24 the rank was ahead by 0.05 [0.01, 0.09] at 5 and 10 days. The score's forecast error was 5-8% lower in 2025-26, but p was 0.21 or more |
| The note behind R3 passes "adds to VIX" in sample at 5 and 10 days; R3 fails it | Same calibrated p-values, corrected over 4 tests or over 18. Without calibration it passes at 1, 5 and 10 days. I count it as shown against the level of VIX |

**Overstated**
- R3's "negative in every one" of 230 size ladders. They share one label history, so this is one result, not 230.
- R3's "not supported" for stops and momentum. The docs mean intraday trading, which daily bars cannot test.
- R2's "fails" for turbulence against VIX: one second-hand table. The project's data points the same way.

## Appendix B. Recheck results

Script: [`scripts/R_recheck.py`](scripts/R_recheck.py), about a minute. It shares no code with the teams, the skeptic or the package and rebuilds the score from prices, except for the stored GARCH input. All rows agree with the figures they check.

| Quantity | Reported | Mine |
|---|---|---|
| Score rebuilt from prices, 4,609 days | n/a | Largest difference 0 |
| Rank correlations of score and VIX, all four horizons, 2025-26; at 5 days, 2009-24 | Section 5 | Same |
| Error change from adding the score to VIX, and to recent volatility and VIX, 2025-26 | Section 5 | Same |
| Score's correlation given VIX, 5 days, 2025-26 and 2009-24 | +0.33 [0.05, 0.44]; +0.20 [0.12, 0.27] | +0.33 [0.08, 0.47]; +0.20 [0.12, 0.27] |
| Sizing gap 62.5/25, 2025-26 | -5.1 [-11.4, +0.4]; Sharpe -0.23 [-0.78, +0.21] | -5.1 [-11.5, +0.6]; -0.23 [-0.76, +0.23] |
| Label sizing minus 1/VIX, 2025-26 | -0.5 [-4.7, +3.4] | -0.5 [-4.6, +3.3] |
| Label changes: stored, documented rule; labels that differ | 485, 303; 698 | Same |
| Risk spread 2008-2026: constant, label 62.5/50, 1/VIX | 0.517, 0.452, 0.356 | 0.516, 0.450, 0.355 (starts a week later) |
| Turbulence input's share of daily score-change variance | 78% | 78% |

**A further check on "adds to VIX".** I replaced the score with copies of itself shifted in time. At 1, 5 and 10 days, 1.2% of shifted copies or fewer did as well as the real score given VIX, in each period. At 21 days, 12% and 16% did. Copies from the same two years overlap, so this is a rough test.

**Not rechecked:** the stop, momentum and premium tests, R1's and R3's simulations, R3's power and placebo calculations and its 420-variant grid, the measured size of defects 7 and 8, and other figures marked R1 or R3 in the text.

**Review record.** [The skeptic's two reviews](5_skeptic_review.md) and [my response to each point](notes/R_response_to_skeptic.md).
