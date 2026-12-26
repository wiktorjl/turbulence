# C1. Does the composite score predict anything?

SPY, signal at close t, outcomes from t+1 on. Primary sample 2025-01-01 to 2026-12-24. The pre-specification comes first and is unchanged since it was written; results follow.

## Pre-specification (written before any outcome was computed)

Seen beforehand: the code, the label counts, and the last three rows of the signal file. No outcome had been computed.

- **Samples.** Primary: signal dates 2025-01-01 to 2026-12-24 (497 days), plus 2025 and 2026 separately. Comparison: 2009-01-01 to 2024-12-31, never pooled with the primary sample. An h-day outcome needs h days of later data, so the last h dates drop out.
- **Timing.** Signal at close t; outcomes use only close t to close t+h.
- **Volatility target.** Daily variance = overnight² + Garman-Klass open-to-close variance; RV_h = its mean over t+1..t+h, annualised, h = 1, 5, 10, 21. Sensitivity: squared close-to-close returns, Yang-Zhang (h ≥ 5), intraday-only GK. Secondary: next-day range ln(H/L); RV_h relative to trailing 252-day RV (fairer to a score built from 1-year percentiles).
- **Tail targets.** Next-day large down day (return at or below the 5% quantile of 2009-2024) and large move (|return| at or above the 90% quantile of 2009-2024); any such down day within 5 and 21 days; forward max drawdown over 5, 10, 21 days; and next-day return divided by VIX/√252 at or below -1.5 (tail beyond what VIX priced).
- **Direction target.** Close-to-close return over h days.
- **Benchmarks.** log VIX; VIX 252-day percentile; VIX/VIX3M; trailing 21-day RV; log HAR-RV (1, 5, 21); the repo's `garch_vol`; a proper h-step GJR-GARCH forecast.
- **Out-of-sample mapping.** OLS of log variance on each predictor, refitted daily on an expanding window from 2008-08-29 (minimum 504 pairs), using only pairs whose outcome was complete by t, with lognormal bias correction. Sensitivity: rolling 1000 pairs. Losses: QLIKE (primary), MSE on variance. Diebold-Mariano with the Harvey-Leybourne-Newbold correction.
- **Does it add to VIX?** (a) log vol on log VIX + composite, then also + HAR terms; (b) partial Spearman given VIX, and given VIX + trailing RV; (c) out-of-sample loss of VIX + composite vs VIX, and HAR + VIX + composite vs HAR + VIX.
- **Labels.** Outcomes by label, episode counts, neighbour differences, AUC, hit and false-alarm rates for label ≥ elevated and = extreme, against a VIX cutoff that flagged the same share of days in 2009-2024.
- **Components.** Each alone; leave-one-out with remaining weights rescaled.
- **Events.** Peaks of trailing 5-day RV, largest first, at least 42 trading days apart: top 5 for 2025-26, top 15 for 2009-2024. Start = the day after 5-day RV was last at or below its trailing 252-day median before the peak; end = first return to that level.
- **Inference.** Bartlett HAC with lag max(2h, 1.3√T); moving-block bootstrap, block 42 days, 2000 draws, 95% percentile intervals (blocks 21 and 63 as sensitivity); effective N = T/(1+2Σρxρy).
- **Families for Holm correction (four horizons each).** F1 composite-RV rank correlation; F2 composite coefficient given VIX (the key test); F3 QLIKE of VIX + composite vs VIX; F4 rank correlation with forward return. Everything else is descriptive and counted.
- **Placebos.** Shuffled composite; composite lagged 252 days; circular-shift null. **Second method.** The headline rank correlation and headline loss difference re-derived with separate code.

---

## Findings

1. **It does forecast volatility.** In 2025-26 the score's rank correlation with SPY volatility over the next 1, 5, 10 and 21 days is 0.59, 0.69, 0.67 and 0.62. All four survive Holm correction.
2. **It is not better than VIX.** VIX alone scores 0.63, 0.67, 0.62 and 0.55, and VIX's own one-year percentile scores 0.66, 0.72, 0.69 and 0.65. In 2009-2024 VIX level is far better than the composite (0.80 against 0.49 at 5 days).
3. **It adds something to VIX in 2025, nothing measurable in 2026.** Out of sample, adding the score to VIX cuts forecast loss by 6-11% over the two years, but no horizon is significant after correction. Once VIX/VIX3M is also included, the gain is 1-3% and not significant.
4. **The 60% of the weight that is not VIX-based adds nothing I can detect** beyond VIX level, VIX percentile and VIX/VIX3M, in either sample.
5. **Elevated and extreme labels mean what they say; low and normal are nearly the same.** Three of the 19 large down days came out of "low", one out of "normal".
6. **In 2025-26 it shows no reliable information on direction, or on tails beyond what VIX already prices.** The longer history shows weak effects of both kinds; higher scores went with slightly higher returns.

## 1. Volatility

Spearman correlation with realized volatility, 95% block-bootstrap interval (`figures/C1_rank_correlation.png`):

| Signal | 2025-26, 5d | 2025-26, 21d | 2009-24, 5d | 2009-24, 21d |
|---|---|---|---|---|
| Composite | 0.69 [0.51, 0.78] | 0.62 [0.32, 0.75] | 0.49 [0.36, 0.58] | 0.41 [0.27, 0.52] |
| VIX level | 0.67 [0.51, 0.79] | 0.55 [0.31, 0.70] | 0.80 [0.74, 0.84] | 0.73 [0.64, 0.79] |
| VIX 1y percentile | 0.72 [0.56, 0.82] | 0.65 [0.38, 0.76] | 0.53 [0.42, 0.62] | 0.44 [0.32, 0.55] |
| VIX/VIX3M | 0.69 [0.50, 0.80] | 0.63 [0.33, 0.75] | 0.64 [0.56, 0.70] | 0.52 [0.41, 0.61] |
| Past 21d volatility | 0.52 [0.26, 0.67] | 0.40 [0.03, 0.64] | 0.69 [0.60, 0.75] | 0.64 [0.52, 0.72] |

- By year, the composite scores 0.75 (5d) and 0.73 (21d) in 2025, and 0.61 and 0.43 [-0.00, 0.59] in 2026.
- **Effective sample size** for the composite is about 58, 33, 27 and 22 independent observations at 1, 5, 10 and 21 days, not 497.
- **Estimator choice matters little** from 5 days up: 0.61-0.69 at 5 days and 0.54-0.62 at 21 days across four estimators. At 1 day, squared close-to-close return gives 0.29, because it is a very noisy measure.
- **Next-day range:** composite 0.58 [0.44, 0.69], VIX 0.62 [0.49, 0.71].

**Describing or predicting?** Mostly describing. The score's correlation is 0.84 with the past 5 days of volatility and 0.77 with the past 21, against 0.69 and 0.62 for the next 5 and 21. It peaks on the signal day (0.73) and drops to 0.59 the next day (`figures/C1_lead_lag.png`). It still carries forward information once past 21-day volatility is held fixed (partial correlation 0.53 [0.40, 0.62] at 5 days; 0.23 in 2009-24).

**Why 2009-24 looks different.** Four of the five inputs are one-year percentiles and the fifth is a ratio clipped to 0-1, so the score measures stress relative to the past year, not a level. From 2 January to 5 June 2009, with VIX averaging 40, the label was "normal" on 51 of 107 days and never "extreme". VIX averaged about 19 in both 2025 and 2026, so relative and absolute happened to agree. Judged on its own terms (next volatility relative to the past year's), the composite holds up in 2009-24: 0.65 against 0.22 for VIX level at 5 days. But VIX percentile alone gets 0.64.

## 2. Does it add to VIX?

| Sample | Partial rank corr. given VIX, 5d | 21d | Vol change per +0.1 score given VIX, 5d | Out-of-sample QLIKE, VIX + score vs VIX: 1 / 5 / 10 / 21d |
|---|---|---|---|---|
| 2025-26 | +0.33 [0.05, 0.44] | +0.37 [-0.01, 0.55] | +7.7% [2.9, 10.9] | -5.7 / -10.9 / -10.2 / -8.0% |
| 2025 | +0.48 [0.15, 0.56] | +0.58 [-0.01, 0.67] | +10.1% [5.7, 14.3] | -9.3 / -16.4 / -13.3 / -11.9% |
| 2026 | +0.12 [-0.16, 0.35] | -0.05 [-0.34, 0.14] | +3.8% [-3.1, 8.0] | -1.2 / -0.8 / -2.4 / +2.1% |
| 2025-26 without 26 Feb-19 May 2025 (exploratory) | +0.31 [-0.00, 0.40] | +0.32 [-0.09, 0.48] | +6.8% [0.5, 9.4] | -4.0 / -5.4 / -5.3 / -2.7% |
| 2009-24 | +0.20 [0.12, 0.27] | +0.10 [-0.02, 0.19] | +3.5% [2.3, 4.7] | -4.9 / -5.5 / -4.1 / -1.3% |

QLIKE is a volatility forecast loss; negative means adding the score helped.

- **In-sample test (F2).** Standard HAC p-values look strong (Holm 0.0004 or lower at 5 and 10 days), but they are too generous. Replacing the score with score histories from unrelated periods, a nominal 5% test rejected 17-22% of the time. With p-values calibrated on those placebos, Holm gives 0.077, 0.022, 0.041 and 0.080 at 1, 5, 10 and 21 days.
- **Out-of-sample test (F3).** Diebold-Mariano p = 0.03, 0.12, 0.16, 0.24; Holm 0.12 or higher. On squared error, no horizon is close. In 2009-24 only the 1-day gain survives Holm (p = 0.012).
- **Against VIX plus VIX/VIX3M,** adding the score changes QLIKE by -0.6, -2.2, -2.9 and -2.2% in 2025-26 (all p > 0.15) and by -0.4 to +0.5% in 2009-24.
- **Against HAR + VIX,** it changes QLIKE by -2.8, -6.4, -5.2 and -3.7% in 2025-26 (p = 0.05 to 0.30) and by -2.7, -2.6, -1.5 and -0.1% in 2009-24 (p = 0.02 to 0.85).
- **Non-VIX parts only (exploratory).** Given VIX, its percentile and VIX/VIX3M, the realized-vol, turbulence and GARCH block has a partial correlation of +0.14 [-0.03, 0.29] at 5 days and changes QLIKE by -0.6% (p = 0.44). In 2009-24: +0.05 [-0.01, 0.11] and +0.9% (p = 0.42).

Out-of-sample QLIKE relative to VIX alone (below 1 is better than VIX):

| Forecast | 2025-26: 1d | 5d | 21d | 2009-24: 1d | 5d | 21d |
|---|---|---|---|---|---|---|
| Composite | 1.22 | 1.11 | 0.90 | 1.76 | 2.00 | 1.37 |
| Composite + 1y average vol | 1.13 | 1.07 | 1.01 | 1.12 | 1.19 | 1.12 |
| Label only | 1.30 | 1.23 | 0.89 | 1.80 | 2.10 | 1.41 |
| VIX percentile | 1.29 | 1.21 | 0.96 | 1.81 | 2.08 | 1.40 |
| VIX/VIX3M | 0.91 | 0.82 | 0.78 | 1.31 | 1.44 | 1.13 |
| HAR-RV | 1.09 | 1.12 | 0.96 | 1.10 | 1.12 | 0.99 |
| Repo `garch_vol` | 1.18 | 1.21 | 0.95 | 1.20 | 1.35 | 1.19 |
| Proper GJR-GARCH forecast | 1.09 | 1.10 | 1.15 | 1.08 | 1.17 | 1.06 |
| VIX + VIX/VIX3M | 0.91 | 0.88 | 0.93 | 0.92 | 0.91 | 0.98 |
| VIX + composite | 0.94 | 0.89 | 0.92 | 0.95 | 0.94 | 0.99 |

The 1-day loss of the composite against VIX in 2025-26 is significant (+22% [12, 30]); its small 21-day edge is not (-10% [-79, +36]). The simple pair VIX + VIX/VIX3M beats VIX + composite at every horizon in 2009-24 and at 1 and 5 days in 2025-26; it is 1-2% behind at 10 and 21 days.

## 3. Labels

2025-26 (`figures/C1_outcomes_by_label.png`):

| Label | Days | Separate runs | Vol past 21d | Vol next 5d | Vol next 21d | Large down day next (log return ≤ -1.75%) | Large move next (≥ 1.68%) | Avg. max drawdown, 21d |
|---|---|---|---|---|---|---|---|---|
| low | 106 | 9 | 9.6% | 10.8% | 12.0% | 2.8% (3) | 2.8% | -2.7% |
| normal | 190 | 26 | 13.8% | 12.3% | 13.6% | 0.5% (1) | 3.2% | -3.3% |
| elevated | 142 | 25 | 19.5% | 20.1% | 19.6% | 5.6% (8) | 9.2% | -4.5% |
| extreme | 59 | 9 | 28.0% | 28.7% | 28.4% | 11.9% (7) | 30.5% | -6.6% |

In 2009-24 the large-down-day rates were 2.0, 2.9, 9.2 and 14.6%.

- **Neighbour ratios of next-5-day volatility:** normal/low 1.16 [1.02, 1.27], elevated/normal 1.47 [1.27, 1.74], extreme/elevated 1.40 [1.23, 1.74]. At 21 days, normal/low is 1.08 [0.93, 1.19]; 2009-24 gives the same 1.08. In 2026 alone, extreme/elevated at 21 days is also unclear (1.14 [0.96, 1.47]).
- **Few independent cases:** all 9 extreme runs fall inside four episodes, seven of them inside two.
- **Hits and false alarms.** Elevated-or-extreme was on 40% of days. It preceded 79% of large down days, but also 39% of the other days; only 7% of flagged days were followed by one (base rate 3.8%). For a high-volatility next 5 days (above the trailing one-year 75th percentile; target added later), it caught 82% with 21% false alarms. VIX percentile ≥ 0.69 caught 76% with 17%.
- **Cost of the label:** forecasting from the label instead of the score raises 5-day QLIKE by 15% (p = 0.03); 11% in 2009-24.

## 4. Tails and direction

AUC is the chance that a random event day had a higher signal than a random other day; 0.5 is no skill.

| Event | n | Composite | VIX | Composite, 2009-24 | VIX, 2009-24 |
|---|---|---|---|---|---|
| Large down day, next day | 19 | 0.73 [0.39, 0.84] | 0.72 [0.44, 0.83] | 0.72 [0.67, 0.77] | 0.78 [0.73, 0.81] |
| Large move, next day | 40 | 0.79 [0.67, 0.86] | 0.78 [0.66, 0.85] | 0.75 [0.69, 0.79] | 0.83 [0.80, 0.86] |
| Down day beyond 1.5 VIX-implied sigmas | 17 | 0.57 [0.25, 0.70] | 0.56 [0.32, 0.70] | 0.61 [0.55, 0.66] | 0.58 [0.53, 0.63] |

- **Drawdown.** Rank correlation with forward 21-day drawdown depth is +0.33 [0.03, 0.52] (VIX +0.24 [-0.05, 0.43]); given VIX it is +0.25 [-0.03, 0.46].
- **Direction.** Correlations with forward returns are +0.08, +0.10, +0.11 and +0.10. The 1-day bootstrap p passed Holm (0.028), but the interval was narrower than independence would allow, so I do not trust it: the circular-shift p is 0.056 before correction. In 2009-24 they are +0.03 to +0.11: distinguishable from zero, but smaller than VIX's (+0.05 to +0.22). The sign is positive, so a high score is not a sell signal.

## 5. Components

Spearman, and QLIKE change when added to VIX (5 days):

| Input | 2025-26: 5d | 21d | QLIKE | 2009-24: 5d | 21d | QLIKE |
|---|---|---|---|---|---|---|
| VIX percentile | 0.72 | 0.65 | -8.8% | 0.53 | 0.44 | -5.5% |
| VIX/VIX3M (scaled) | 0.67 | 0.60 | -10.7% | 0.60 | 0.48 | -6.3% |
| GK vol percentile | 0.54 | 0.42 | -7.8% | 0.40 | 0.37 | -2.5% |
| Turbulence percentile | 0.30 | 0.33 | -0.4% | 0.10 | 0.07 | -0.3% |
| GARCH percentile | 0.59 | 0.51 | -9.0% | 0.47 | 0.40 | -3.7% |
| **Full composite** | 0.69 | 0.62 | -10.9% | 0.49 | 0.41 | -5.7% |
| Without VIX percentile | 0.62 | 0.56 | -9.6% | 0.43 | 0.36 | -4.5% |
| Without VIX/VIX3M | 0.68 | 0.61 | -9.3% | 0.46 | 0.38 | -4.9% |
| Without GK | 0.67 | 0.63 | -9.3% | 0.48 | 0.39 | -5.6% |
| **Without turbulence** | 0.71 | 0.61 | -13.0% | 0.54 | 0.46 | -6.5% |
| Without GARCH | 0.68 | 0.62 | -9.8% | 0.47 | 0.39 | -5.3% |

The turbulence index has 25% of the weight and is the weakest input. Dropping it improves 5-day results in both samples (point estimates; I did not test the difference).

## 6. The five largest volatility episodes

Picked by rule from 5-day volatility (`figures/C1_event_timeline.png`). Day 0 is the first day above the one-year median. "Fall done" is the share of the peak-to-trough SPY fall already behind when the label turned elevated.

| Peak | Start | Peak 5d vol | SPY fall | Elevated on day | Fall done | Extreme, days before peak | VIX ≥ 20.7 on day | Left elevated, vs end |
|---|---|---|---|---|---|---|---|---|
| 2025-04-10 | 2025-02-26 | 74.5% | -18.8% | already on (24 Feb) | 16% | 28 | 1 | 1 day before |
| 2025-11-20 | 2025-11-04 | 23.5% | -5.1% | 8 | 44% | never | 9 | 3 before |
| 2026-04-08 | 2026-02-27 | 24.3% | -8.6% | 2 | 22% | 12 | 1 | 3 before |
| 2026-06-15 | 2026-06-05 | 24.3% | -4.5% | 3 | 100% | 3 | 0 | 17 before |
| 2026-11-25 | 2026-10-30 | 47.6% | -10.8% | 1 | 24% | 13 | 1 | 1 before |

- The label came on early in the three larger falls and before peak volatility in all five, but a plain VIX cutoff did so at about the same time. The score itself contains realized volatility, so early detection is partly built in.
- **False starts:** of 17 entries into elevated, 10 were neither inside nor within two days of one of these episodes.
- In 2009-24 (15 peaks, 13 distinct episodes) the label was already on in 5 cases and on by day 3 in the other 10.

## 7. Are 2025-26 typical?

- **2025 was unusually kind.** Its partial correlation given VIX (0.48 at 5 days, 0.58 at 21) is the highest of the 18 years from 2009. The 2009-24 yearly averages are 0.11 and 0.10.
- **2026 was ordinary:** 0.12 and -0.05.

## 8. Checks, code notes and limits

- **Placebos.** Shuffled score: mean correlation 0.00 (sd 0.05). Score lagged 252 days: 0.06 [-0.19, 0.35] at 5 days. Circular shifts: none of 350 reached the actual value at 5 or 21 days.
- **Second method.** Separate loop code reproduces the four correlations to four decimals (0.5903, 0.6901, 0.6678, 0.6241) and the 5-day QLIKE change (-10.87%). A different instrument and estimator (ES futures, high-low range) gives 0.59, 0.66, 0.62 and 0.54.
- **The persistence filter confirms after 2 days, not the documented 3.** `composite.py:212` starts the counter at 1, so the second differing day reaches 3 (line 229). 486 of 487 label changes since 2008 took two days.
- **`garch_vol` is one day stale.** `tier2.py:307` stores the fitted volatility for day t, which does not use day t's return. A proper next-day forecast lowers 1-day QLIKE by 7% in 2025-26 and 10% in 2009-24.
- **Multiple testing.** 16 pre-specified tests were Holm-corrected. Roughly 1,500 other intervals and p-values were printed and are uncorrected; treat them as descriptive.
- **Changes from the plan.** Added after seeing results: placebo-calibrated p-values, the episode exclusion, the non-VIX block, the high-volatility hit rate, paired correlation differences, the relative-volatility comparison with VIX percentile, and the circular-shift check on returns.
- **Limits.** Two years contain about five episodes. Block-bootstrap intervals rest on about 12 blocks and are themselves rough. Forecast maps are refitted from August 2008, so the 2009-24 loss results start on 2010-08-31. SPY's close on 2026-06-26 differs from the S&P 500 by about 0.7% and I left it uncorrected. Tail results rest on 17-40 events.

Scripts: `scripts/C1_*.py`. Run `C1_garch.py` (windows 252 and 1000), then `C1_main.py <sample>`, `C1_labels.py`, `C1_explore.py`, `C1_size.py`, `C1_extra.py`, `C1_verify.py`, `C1_figures.py`.
