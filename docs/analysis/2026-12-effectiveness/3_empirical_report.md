# Empirical report: did the turbulence composite work in 2025-26?

This merges `notes/C1_predictive.md` (forecasting) and `notes/C2_economic.md` (trading use). Where they differ, this report replaces them; section 11 lists the corrections. Brackets are 95% block-bootstrap intervals.

## 1. Verdict

1. **The score does rank future volatility.** Its rank correlation with SPY volatility over the next 1, 5, 10 and 21 days was 0.59, 0.69, 0.67 and 0.62. This is the only result that survives a joint correction across all our pre-specified tests, once p-values are calibrated.
2. **It was not better than VIX, and it is not proven to add to VIX.** VIX alone scored 0.63, 0.67, 0.62 and 0.55. Adding the score to VIX cut out-of-sample forecast loss by 6-11%, which 497 days cannot tell from luck. Nearly all of the 5-day gain came in 2025.
3. **Sizing by the label did not help.** Under our main reading of the docs it earned 5.1 points a year less than a constant position of the same average size [-11.4, +0.4], with a Sharpe ratio of 0.59 against 0.82 (gap -0.23 [-0.78, +0.21]). It did lower volatility.
4. **That is not proof that it hurts.** The size of the gap depends on how the docs are read, and two years could only detect a gap of about 8 points a year.
5. **The advice on stops, momentum and selling premium was not supported** by simple daily tests.

For a trader: treat the label as a description of current volatility. On this evidence it is not a reason to change size beyond what VIX or recent volatility already tells you.

## 2. Data and method

- **Data.** Frozen yfinance prices and the composite as the code computes it. The primary sample is 2025-01-01 to 2026-12-24, 497 days. 2009-24 is context: its results are in section 9, and elsewhere it only supplies thresholds, placebos and simulation inputs.
- **Timing.** Signal at close t. Forecast outcomes start at t+1; trades fill at the next open.
- **Volatility** includes overnight moves (overnight squared plus Garman-Klass for the session).
- **Forecast maps** are refitted daily on past data only. Loss is QLIKE, a standard volatility forecast loss; lower is better.
- **Sizing comparator:** a constant position with the same average exposure, so the test measures timing and not simply holding less.

**What was fixed in advance.** Both notes wrote their tests down before computing results. The conclusions above rest on those 18 tests; everything else is descriptive or exploratory.

| Pre-specified test | Result after joint Holm correction over all 18 |
|---|---|
| Score ranks future volatility (4 horizons) | Passes at all four (p = 0.009) |
| Score adds to VIX, in sample (4) | Passes at 1, 5 and 10 days as specified (p ≤ 0.010). Fails when calibrated on placebos (lowest p = 0.077) |
| Score adds to VIX, out of sample (4) | Fails at all four (p ≥ 0.27) |
| Score predicts return direction (4) | Fails at all four (p ≥ 0.077) |
| Sizing against matched constant: return, Sharpe | Fails (uncorrected p = 0.08 and 0.31) |

The placebo calibration was added after seeing results. We keep it because it is the stricter reading: score histories from unrelated periods passed the standard 5% test 17-22% of the time.

**Power.** This is the smallest effect 497 days would find 80% of the time at the 5% level, before any correction:

| Quantity | Detectable | Observed |
|---|---|---|
| Rank correlation with volatility, 1 / 5 / 10 / 21 days | 0.34 / 0.46 / 0.50 / 0.56 | 0.59 / 0.69 / 0.67 / 0.62 |
| Partial correlation given VIX | 0.25 / 0.39 / 0.44 / 0.54 | 0.16 / 0.33 / 0.36 / 0.37 |
| Loss reduction from adding the score to VIX | 7 / 19 / 20 / 19% | 6 / 11 / 10 / 8% |
| AUC for a large down day | 0.81 | 0.73 |
| Sizing gap: return, points a year | 8.4 | -5.1 |
| Sizing gap: Sharpe | 0.72 | -0.23 |

So the sample is large enough to confirm the volatility ranking. It is too small to settle the added value over VIX or the sizing question.

## 3. Volatility

![Rank correlations](figures/C1_rank_correlation.png)

The top row is the primary sample; the bottom row is the 2009-24 context discussed in section 9.

- **Mostly a description.** The score correlates 0.84 with the past 5 days of volatility and 0.69 with the next 5. It still carries forward information once past 21-day volatility is held fixed (0.53 [0.40, 0.62]).
- **Elevated and extreme labels separate clearly; low and normal barely do.** Volatility over the next 5 days was 1.47 times higher after elevated than after normal [1.27, 1.74], and 1.40 times higher after extreme than after elevated [1.23, 1.74]. Normal against low is 1.16 [1.02, 1.27], and 1.08 [0.93, 1.19] at 21 days.

| Label | Days | Vol next 5d | Vol next 21d | Large down day next | Avg. max drawdown, 21d |
|---|---|---|---|---|---|
| Low | 106 | 10.8% | 12.0% | 3 (2.8%) | -2.7% |
| Normal | 190 | 12.3% | 13.6% | 1 (0.5%) | -3.3% |
| Elevated | 142 | 20.1% | 19.6% | 8 (5.6%) | -4.5% |
| Extreme | 59 | 28.7% | 28.4% | 7 (11.9%) | -6.6% |

**Timing around the five largest volatility episodes.** The label reached elevated before volatility peaked in all five, but a plain VIX cutoff of 20.7 did so at about the same time. In June 2026 the price fall was already over. Of 17 switches into elevated, 10 were not in or near one of these episodes.

**The persistence filter.** From 2008-09-03 to 2026-12-24 the published label changed 485 times. Every change came on the second consecutive day away from the old label, not the third as documented (`composite.py:212`, `229`). In 466 cases the new label had appeared on both days; in 19 it had appeared only on the last. In 2025-26 there were 68 changes, 62 and 6.

## 4. Tails

A large down day is a log return of -1.75% or worse (19 cases). AUC is the chance that such a day had a higher signal the evening before than an ordinary day; 0.5 is no skill.

- Score 0.73 [0.39, 0.84]; VIX 0.72 [0.44, 0.83].
- Elevated or extreme preceded 15 of the 19, but it was also on for 39% of the other days. Only 7% of flagged days were followed by a large down day, against 3.8% of all days.
- For falls beyond what VIX already priced (17 cases) the score has no visible skill: 0.57 [0.25, 0.70].

## 5. Direction

The correlation with later returns was +0.08 to +0.11, not reliably different from zero. The sign is positive: a high score did **not** precede losses on average. The 59 days after an extreme close averaged +40 bp [+6, +82].

## 6. Value beyond VIX

| Out-of-sample loss relative to VIX alone | 1d | 5d | 10d | 21d |
|---|---|---|---|---|
| Composite alone | 1.22 | 1.11 | 0.91 | 0.90 |
| VIX/VIX3M alone | 0.91 | 0.82 | 0.79 | 0.78 |
| VIX + VIX/VIX3M | 0.91 | 0.88 | 0.92 | 0.93 |
| VIX + composite | 0.94 | 0.89 | 0.90 | 0.92 |
| VIX + VIX/VIX3M + composite | 0.90 | 0.86 | 0.89 | 0.91 |

- **Once VIX/VIX3M is included, the composite adds 1-3%**, not significant at any horizon.
- **The non-VIX inputs, 60% of the weight, add nothing we can detect** beyond VIX level, percentile and term structure (5-day loss -0.6%, p = 0.44; exploratory). The turbulence index is the weakest input.

## 7. Sizing

![Equity and exposure](figures/C2_equity_exposure.png)

**The headline re-derived.** Separate share-based accounting and a different bootstrap give the same result as C2: strategy 6.5% a year at 11.1% volatility, constant 80% position 11.7% at 14.3%. The gap is -5.1 points [-11.4, +0.4] against C2's -5.2 [-11.5, +0.7]. Maximum drawdown was 12.2% against 15.3%. A constant 62% position, which has the same volatility, returned 9.1%, so 2.5 points of the gap remain at equal risk (exploratory). With an assumed 4% cash rate the Sharpe ratios are 0.30 and 0.59.

Simple rules did about as well: the gap was -1.2 points [-6.4, +4.1] against inverse volatility and -0.5 [-4.7, +3.4] against sizing by 1/VIX (C2).

**The answer depends on how the docs are read.** They contradict each other, and only C2's ladder was fixed in advance. Low and normal are 100% throughout.

| Reading (elevated / extreme) | Source | Return gap | Sharpe gap |
|---|---|---|---|
| 75 / 50, mildest | `README.md:27-28` | -3.4 [-7.6, +0.3] | -0.11 [-0.42, +0.16] |
| 62.5 / 50, "half size when > 0.75" | `README.md:268` | -2.6 [-6.8, +1.2] | -0.04 [-0.38, +0.26] |
| **62.5 / 25, C2 primary** | midpoints of `USAGE.md:188-189` | **-5.1 [-11.4, +0.4]** | **-0.23 [-0.78, +0.21]** |
| 50 / 25, worked examples | `USAGE.md:490`, `517` | -4.3 [-10.4, +1.1] | -0.16 [-0.73, +0.33] |
| 62.5 / 0, stand aside in extreme | `USAGE.md:361-362`, `QUICKREF.md:29` | -7.7 [-16.6, -0.1] | -0.49 [-1.32, +0.14] |
| 50 / 0, strictest | `USAGE.md:188-189` | -6.9 [-15.3, +0.5] | -0.43 [-1.25, +0.20] |
| 41.7 / 25, risk cut plus wider stop | 37.5% and 50% risk cuts, 1.5x and 2x stops | -3.7 [-10.1, +2.1] | -0.11 [-0.73, +0.41] |
| 37.5 / 75, table read literally | `USAGE.md:289-290` | +1.7 [-4.8, +8.8] | +0.20 [-0.39, +0.62] |

- **The most direct reading of the README halves the headline.** The less you hold in extreme, the worse the result.
- **Only the literal table reverses the sign**, because it holds more in extreme than in elevated. It says "50-75% reduced", then "0-50% reduced", which looks like a drafting error.
- **Across all 230 ladders that never hold more in extreme than in elevated**, the return gap is negative in every one and the Sharpe gap in 90%. The best Sharpe gap is +0.04.
- **The filter matters too.** With a true three-day filter the primary ladder's gap is -1.9 points [-6.8, +2.6] and +0.04 Sharpe (exploratory).

**How much rests on a few days?** For sizing, the days are removed from both the strategy and its constant. The last two columns repeat the exercise for forecasting: the April rows remove those days' volatility from every outcome window, and the episode rows drop the signal dates.

| Left out | Days | Sizing gap, points a year | Sharpe gap | Partial corr. given VIX, 5d | Loss change from adding score, 5d / 21d |
|---|---|---|---|---|---|
| Nothing | 0 | -5.1 [-11.4, +0.4] | -0.23 | 0.33 [0.05, 0.44] | -10.9% / -8.0% |
| 2025-04-09 | 1 | -2.2 [-8.5, +3.8] | -0.10 | 0.33 [0.05, 0.44] | -11.0% / -7.8% |
| 3-10 April 2025 | 6 | -5.1 [-10.6, +0.1] | -0.31 | 0.33 [0.05, 0.43] | -5.5% / -2.6% |
| Spring episode, 26 Feb-19 May 2025 | 58 | -4.5 [-9.5, +0.3] | -0.28 | 0.31 [-0.00, 0.40] | -5.4% / -2.7% |
| Each other episode in turn | 20-39 | -6.2 to -3.7 | -0.31 to -0.06 | 0.31 to 0.35 | -12.3 to -10.4% / -9.2 to -7.3% |
| All five episodes | 174 | -2.8 [-5.2, -0.7] | -0.27 | 0.27 [-0.09, 0.38] | -5.4% / -4.1% |

- **Sizing:** 2025-04-09 (SPY +10.5%, position 25%) cost 2.9 points a year. But the falls on 3 and 10 April gave back 2.3, so removing the whole week leaves the gap unchanged. The result does not depend on that episode.
- **Forecasting:** the volatility ranking survives every exclusion (5-day correlation 0.61 without the spring, 0.45 without all five episodes). The gain over VIX leans on one week: without 3-10 April it halves at 5 days and falls by two thirds at 21. Signal dates in the spring episode supplied 67% and 81% of it, from 12% of the days.

**Why a good volatility ranking gave no sizing benefit** (exploratory, but each step is measured):

1. **Lower volatility helped, and missed return cost more.** Taking the lower volatility alone would have raised Sharpe by 0.23. The return given up took away 0.45. (Close-to-close timing, no costs.)
2. **The cost came from extreme days.** Cutting a position pays only if that day's expected return is low for its variance. For extreme days the break-even was about 20 bp; they earned 40. For elevated days it was 7 bp; they earned -4 [-29, +20]. Cutting only elevated added 2.6 points a year [-2.2, +8.1]; cutting only extreme lost 7.8 [-17.3, -0.4].
3. **Returns fall with volatility surprises, not with volatility you can forecast.** Over the next 5 days, returns correlated -0.38 [-0.50, -0.23] with the part of volatility the score missed, and +0.10 [-0.05, +0.28] with the part it predicted. Perfect foresight of 5-day volatility would have added 9.8 points a year at the same position sizes. My inference is that most of that gain comes from the surprises, which no forecast captures.
4. **Two years are too noisy to show the benefit anyway.** I resampled 2009-24 days, keeping each label's real volatility but giving every day the same expected return. The true Sharpe gain is then only about 0.12, against sampling noise of 0.25 over 497 days. It would look as bad as -0.23 in 11% of 497-day samples, and a test would detect it 8% of the time.

## 8. Stops and options-style claims

These tests use daily bars and no option prices, so they test the direction of the advice, not a trade. I reproduced C2's point estimates with separate code; the intervals for momentum and premium are C2's.

- **Regime stop multiples (1.0 / 1.0 / 1.5 / 2.0 x ATR).** Against one fixed multiple with the same average, the difference is +0.5 bp a trade [-5.9, +7.2] (long, 5-day hold). ATR already widens the stop when volatility rises. The docs seem to mean an intraday ATR, which daily bars cannot test.
- **"Favour momentum in high volatility."** After elevated or extreme closes, daily returns tended to reverse, not continue (autocorrelation -0.13 [-0.25, +0.05]).
- **"Sell premium when elevated."** VIX minus the next 21 days' realized volatility averaged 3.7 points after low, 4.7 after normal, 2.6 [-2.9, 7.1] after elevated and 0.2 [-10.1, 10.6] after extreme. The worst 5% of cases were -4 to -5 points after low and normal, and -24 to -30 after elevated and extreme. The advice to avoid naked short premium in extreme fits these numbers.

## 9. 2025 against 2026

| | 2025 (250 days) | 2026 (247 days) |
|---|---|---|
| Rank correlation with next 5d volatility | 0.75 [0.45, 0.84] | 0.61 [0.40, 0.70] |
| Same, VIX alone | 0.67 | 0.65 |
| Partial correlation given VIX, 5d | 0.48 [0.15, 0.56] | 0.12 [-0.16, 0.35] |
| Loss change from adding score to VIX, 5d | -16% | -1% |
| Sizing gap, points a year | -4.0 [-13.3, +4.1] | -6.3 [-14.0, +1.1] |
| Sharpe gap | +0.01 [-0.76, +0.54] | -0.45 [-1.18, +0.22] |

2025 flattered the score as a forecaster. 2026 looks ordinary for forecasting and weaker for sizing. The sizing gap does not differ reliably between the years (2026 minus 2025: -2.2 points [-13.7, +9.2]).

### Context only: 2009-24 (4,026 days)

None of the numbers in this subsection feed the verdict.

| | Composite | Comparison |
|---|---|---|
| Rank correlation with next 5d volatility | 0.49 [0.36, 0.58] | VIX 0.80 [0.74, 0.84] |
| Partial correlation given VIX, 5d | 0.20 [0.12, 0.27] | Average of single years: 0.11 |
| Loss change from adding score to VIX, 1 / 5 / 10 / 21d | -4.9 / -5.5 / -4.1 / -1.3% | With VIX/VIX3M included: within ±0.5% |
| AUC, large down day | 0.72 [0.67, 0.77] | VIX 0.78 [0.73, 0.81] |
| Sizing return gap, points a year | -0.7 [-3.1, +1.7] | Inverse volatility: -1.1 |
| Sizing Sharpe gap | +0.11 [-0.10, +0.32] | Inverse volatility: +0.12 |

- **The score is relative to the past year, so it loses the level.** That matters over 16 years and hid itself in 2025-26, when VIX averaged about 19 in both years.
- **Sizing looked as the literature expects:** less risk, slightly less return, a small and unproven Sharpe gain. Inverse volatility gave the same with about half the turnover. Extreme days earned 15 bp against a break-even of 24, so cutting was not penalised as it was in 2025-26.
- **2025 was the best of the 18 years since 2009** for the score's partial correlation given VIX.
- **"90% of VIX spikes above 30 resolve in 3 months"** (2006-26, spikes counted anew once VIX has closed below 20): 18 of 19 closed back below 30 within 63 trading days, but only 13 of 19 closed below 20. The literature report counts episodes by another rule (22 of them) and gets the same picture: 95% and 64%.

## 10. Limitations

- Two years hold about five volatility episodes, all followed by rebounds. A slow bear market could reverse the sizing result.
- A long-only SPY overlay tests the size advice, not a discretionary intraday ES trader's own setups. C2's roll-adjusted ES result is similar (-4.5 points [-11.1, +1.7]); I did not re-derive it.
- All tests share the same 497 days and are not independent. Only the 18 tests in section 2 are corrected for multiplicity.
- Removing days after seeing their returns is a sensitivity check, not a fair estimate.
- **One odd price does not matter.** SPY's close on 2026-06-26 fell 0.7% more than the S&P 500. Moving it to the index-implied level and rebuilding the signal changed five published labels, no 2025-26 correlation by more than 0.002, and the sizing gap from -5.1 to -5.2.

## 11. Corrections to the two notes

| Note | It says | Use instead |
|---|---|---|
| C1 | 486 of 487 label changes took two days | 485 of 485. My count included two start-up days that have no label |
| C1 | June 2026 SPY close left uncorrected | Tested; no headline changes |
| C2 | 463 and 19 label changes | Right for 2009 onwards; 466 and 19 for the full history |
| C2 | One day accounts for more than half the shortfall | True alone, but misleading: its neighbours offset it, and dropping 3-10 April leaves -5.1 |
| C2 | A 4% cash yield does not change the gap | True for return. Measured on returns above cash, the Sharpe gap widens from -0.23 to -0.29 |
| C2 | "Documented cuts" earned 6.6% | True of one reading of the docs. The eight readings give gaps from -7.7 to +1.7 points |

## 12. Reproducing this

`scripts/README.md` has the exact run order, about six minutes in total. Data and working folders come from environment variables and default to `data/` here. Rerun from that folder, every C1 and C2 log with a saved original gave the same results, and rebuilding the signal from the frozen prices reproduces it exactly. The checks new to this report are in `scripts/C_merge_checks.py`.
