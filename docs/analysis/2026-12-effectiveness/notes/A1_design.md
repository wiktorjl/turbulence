# A1: statistical design of the turbulence composite

Scope: design merits only. Forward volatility appears only to measure what a transform throws away.
Data: frozen canonical signal, 4,609 days, 2008-08-29 to 2026-12-24. Intervals are 95% block bootstrap (63-day blocks). R² values are in-sample on overlapping windows.
Scripts: `scripts/A1_signal_checks.py` (real data), `scripts/A1_sims.py` (simulations with known truth).

## Conclusion

The composite is a reasonable, causal answer to "how high is equity volatility today compared with the past year?" It is coincident, not leading.
It does not measure the level of risk, does not isolate correlation breakdown, and contains no regime model. The docs' uses (size, stops) need the level, which the ranking step discards.
The most useful design changes are to size on a continuous volatility level, replace bounded ranks with an unbounded relative measure, and average the one-day turbulence reading.

## 1. What the score estimates

- **Relative, not absolute.** The score is 77% explained by log VIX minus its own 252-day mean, and only 34% by log VIX itself.
- **Coincident, slightly lagging.** The score correlates best with 21-day realised volatility centred 5 days in the past (0.79). The fit is 0.64 at 15 days behind and 0.48 at 15 days ahead.
- **It moves with the selloff.** 5-day score changes correlate -0.48 with the same five days' SPY return, so charts flatter it.
- **"Regimes" are bins.** The labels are fixed cuts of a continuous score. The HMM, Hamilton model, absorption ratio and GMM do not enter it (`composite.py:43-49`), and `compute` never fits an HMM. So the advice to size on HMM probabilities (`TURBULENCE.md:140`) has no output behind it.

## 2. Components

| Component (weight) | Measures | Design verdict |
|---|---|---|
| VIX pct (25%) | 30-day implied vol, forward-looking | Best input, weakened by ranking |
| VIX/VIX3M (15%) | Slope of implied vol | Good signal, poor map: 0.9-1.1 clip (`composite.py:124-126`) gives exactly 0 on 56% of days. "Neutral" 1.0 is really the 90th percentile (median 0.889) |
| Garman-Klass 30d pct (20%) | Intraday range vol | Efficient but slow (average data age about 15 days), and blind to gaps |
| Kritzman-Li pct (25%) | One day's joint outlier size | Valid statistic, far too noisy at one day |
| GJR-GARCH-t pct (15%) | Conditional vol with leverage effect | Unreliable parameters, usable level |

**Garman-Klass.** The estimator assumes no opening jump and zero drift [1]. Overnight moves are 39% of SPY variance here (overnight over overnight plus open-to-close), and GK captures only 65% of close-to-close variance. The level is therefore unfit for stops or sizing, but the *rank* survives: it correlates 0.97 with a gap-inclusive version. GK on `ES=F` captures 88%.

**GARCH on 252 days.** Published guidance suggests at least 500 observations for GARCH(1,1) [2]. I simulated 600 paths from the full-sample SPY fit (true half-life 37 days):

| Sample | Half-life, 5th / 50th / 95th pct | Error in today's log vol (RMSE) |
|---|---|---|
| 252 | 4d / 29d / effectively infinite | 0.13 |
| 1,000 | 13d / 36d / effectively infinite | 0.06 |

The parameters mean little, but the current volatility estimate is tolerable, and that is all the composite uses. This assumes GARCH is the true model, so real errors are larger. The value used is the fitted volatility *for* day t, which excludes day t's shock; the t+1 forecast would include it at no cost.

**One-day Mahalanobis distance.** With five assets, one reading separates a day with 1.5x volatility from a calm day with AUC 0.80 (normal tails) or 0.72 (t5 tails). A 10-day mean gives 1.00 and 0.93. On real data the percentile's one-day autocorrelation is 0.30, against 0.93-0.99 for the other ranked components.

It is also mostly a volatility measure. A version that ignores all correlations explains 90% of its log variance (rank correlation 0.94). The claim that "turbulence is not just high volatility — it's correlation breakdown across assets" (`TURBULENCE.md:185`, similarly `README.md:17`) is therefore largely unsupported for this index. Kinlaw and Turkington separate out a "correlation surprise" term for this purpose [3]; the composite does not.

## 3. What 252-day ranking does

**It discards the level.**

| Year | Mean VIX | Mean score | Days "low" | Days "extreme" |
|---|---|---|---|---|
| 2009 | 31.5 | 0.30 | 50% | 0% |
| 2017 | 11.1 | 0.26 | 52% | 0% |
| 2018 | 16.6 | 0.60 | 1% | 25% |

In the first half of 2009 VIX averaged 38.9 and no day was labelled extreme; 47% were "normal" and 8% "low". Across 2009-2026, yearly mean VIX and mean score correlate only 0.24. Of the 444 days with VIX at 30 or more, 14% were labelled normal or low.

**It forgets.** If volatility doubles permanently, the expected rank falls linearly from 1 to 0.5 over 252 days. With VIX/VIX3M at or below 0.9 the score then drops below 0.75 after about 60 days and below 0.50 after about 208, with no change in risk. The turbulence index forgets twice, because its covariance matrix also absorbs the new volatility.

**It costs information.** R² with the next 21 days' log realised volatility:

| Input | Level (log) | 252-day percentile |
|---|---|---|
| VIX | 0.53 | 0.25 |
| Garman-Klass | 0.42 | 0.17 |
| GARCH | 0.43 | 0.19 |
| Kritzman-Li | 0.07 | 0.02 |
| Composite | n/a | 0.26 |

Log VIX beats the composite by 0.27 (CI 0.17 to 0.39). Adding the composite to log VIX lifts R² from 0.526 to 0.537.

**Adapting is defensible; the bounded rank is the problem.** A rank saturates: VIX at 30 and at 80 can both score 0.99. Section 5 shows an unbounded ratio to the trailing-year mean detecting much better at the same false-alarm rate. On real data its gain over the rank is small (R² 0.31 against 0.25, CI for the gain 0.00 to 0.12).

## 4. Weights, redundancy and cut-offs

| Component | Nominal weight | Share of score variance | Share of day-to-day change variance |
|---|---|---|---|
| VIX pct | 25% | 31% | 12% |
| Term structure | 15% | 11% | 7% |
| Garman-Klass pct | 20% | 23% | 2% |
| Kritzman-Li pct | 25% | 19% | **78%** |
| GARCH pct | 15% | 17% | 1% |

- **About 2.3 effective signals, not 5** (CI 2.2 to 2.6, eigenvalue participation ratio). Four components are one volatility factor, whose first component holds 74% of their variance; Kritzman-Li is the other. "Multiple independent signals" (`README.md:11`) is wrong.
- **The weights barely matter.** Equal weights correlate 0.997 with the actual score; random weights have a median of 0.955. No derivation is documented, but tuning them would achieve little.
- **The noisiest input drives daily moves.** Averaging Kritzman-Li over 10 days before ranking halves the daily score change (0.102 to 0.050) and cuts raw label switches from 76 to 32 a year.
- **The cut-offs have no fixed meaning.** They read like quartiles but are not. Ranks of persistent series pile up at the ends (VIX is in its bottom decile on 19% of days). With uniform ranks, "extreme" would occur on 0.8% of days if components were independent, 9% under the observed dependence and 18% if they moved as one. A change in co-movement changes label frequency even if risk does not.
- **Labels are fragile.** On 37% of days the score is within 0.05 of a cut-off, while the standard deviation of its daily change is 0.10.
- **The term structure gates "extreme".** With VIX/VIX3M at or below 0.9 the score is capped at 0.85, so extreme needs a mean rank of at least 0.88 elsewhere; 177 of 465 raw extreme days needed the term-structure contribution.

## 5. Persistence filter, delay and alternatives

The documented 3-day filter confirms on the **second** consecutive day, because the counter starts at 1 (`composite.py:212, 227-229`). It matches a strict 2-day rule on 99.3% of days and a 3-day rule on 85%.

| Rule on the actual score | Switches/yr | Reversed within 5 days | Days differing from raw label |
|---|---|---|---|
| No filter | 76 | 75% | 0% |
| Shipped filter | 27 | 38% | 20% |
| True 3-day filter | 17 | 17% | 29% |
| Hysteresis, exit 0.10 lower | 37 | 55% | 19% |
| Hysteresis, exit 0.15 lower | 23 | 36% | 32% |
| 2-day half-life average | 23 | 41% | 21% |

The filter is a sound choice for this score. It beats the hysteresis that the docs recommend (`TURBULENCE.md:136`) at similar disagreement with the raw label, because the noise is fast spikes rather than hovering. But much of what it removes is noise the design injects, and it delays risk cuts as much as risk increases.

**Known-truth simulation.** Every rule is tuned to flag 10% of calm days; cells show turbulent days caught / median delay in days (40 paths of 5,000 days per world; standard errors of the percentages: 0.3 to 4.4 points).

| Rule | Two-state switching | Smooth volatility | Switching plus slow baseline drift |
|---|---|---|---|
| Composite analogue, 2-day filter | 74% / 3 | 62% / 2 | 62% / 4 |
| Smoothed vol, fixed level | 96% / 1 | 88% / 0 | 56% / 7 |
| Smoothed vol minus 252-day mean | 93% / 1 | 71% / 1 | **80% / 2** |
| HMM filtered probability | 94% / 1 | 74% / 0 | 51% / 3 |

- The composite trails a simple relative-volatility measure in all three worlds. It is ahead of the fixed level and the HMM only when the baseline drifts, by roughly two standard errors.
- Caveats: the analogue omits the term structure and uses smoothed volatility in place of VIX, so it understates VIX's forward information. The HMM was fitted once, on 1,000 days. My CUSUM could not be tuned to the same false-alarm rate in two worlds, so I draw no conclusion on it.

## 6. Fit to the documented uses

**Position size: weak fit.** Within "elevated", next-21-day volatility runs from 9% to 32% (10th to 90th percentile), yet every such day gets the same cut. Spread of realised risk (standard deviation of log size x volatility; lower is steadier):

| Sizing | Spread |
|---|---|
| Constant | 0.517 |
| Docs' labels (midpoints: 100/100/62.5/50%) | 0.452 |
| 1/GARCH vol | 0.421 |
| 1/VIX | **0.356** |

Labels beat constant size (difference -0.065, CI -0.094 to -0.021). 1/VIX beats labels by 0.096 (CI 0.055 to 0.139). This concerns risk stability, not returns.

**Stop width: double-counting.** ATR already scales with volatility. In "extreme", the average true range over the next day is 1.13x the current ATR14, over 5 days 1.06x, and over 21 days 0.98x. Averages do not support 1.5-2.0x ATR (`USAGE.md:285-290`). I did not test stop-hit rates, which depend on tails.

**Strategy choice: no basis in the design.** No input measures trend, mean reversion or order flow.

**Documentation conflict.** `USAGE.md:289-290` lists elevated as "50-75% reduced" and extreme as "0-50% reduced", the reverse of the intended order.

## 7. What theory says it can and cannot predict

| Target | Expectation (inference unless marked) |
|---|---|
| Volatility, days to weeks | Yes, because volatility clusters. But less well than VIX alone (measured, section 3) |
| Tail risk | Only through volatility scale. No input measures skew or jump risk |
| Return direction | Little or none. A high score mixes a higher risk premium with ongoing stress. Scaling by volatility has a mixed record: one study of 103 strategies found no systematic outperformance in direct comparisons [4] |
| Correlation | No. The score correlates -0.15 with trailing 63-day average absolute cross-asset correlation |
| Crisis onset | Little. Only the two VIX inputs look forward; the rest react to past prices |

Kritzman and Li report that turbulence persists for weeks and that returns to risk are lower during it [5]. That supports the raw index as a state variable, not a one-day percentile of it.

## 8. Ranked strengths and weaknesses

| # | Weakness | Severity | Confidence |
|---|---|---|---|
| W1 | Ranking discards the volatility level that sizing and stops need | High | High |
| W2 | One-day Kritzman-Li supplies 78% of daily score movement and little volatility information | High | High |
| W3 | Score forgets a sustained crisis within months (2009) | High | High |
| W4 | Fixed labels are fragile and their frequency depends on co-movement | Medium-high | High |
| W5 | ATR multipliers double-count volatility | Medium | Medium |
| W6 | About 2.3 effective signals presented as five independent ones | Medium | High |
| W7 | "Correlation breakdown" claim: the index is about 90% magnitude | Medium | High |
| W8 | Term-structure map is zero on 56% of days and mis-centred | Medium | High |
| W9 | Symmetric filter delays risk cuts; 2 days, not the documented 3 | Medium-low | High |
| W10 | GARCH on 252 observations; day t's shock excluded | Low-medium | Medium-high |
| W11 | GK omits overnight variance (minor after ranking) | Low | High |

| # | Strength | Value | Confidence |
|---|---|---|---|
| S1 | Trailing windows throughout; no look-ahead found in the design of the five components | High | Medium-high (A2 to confirm) |
| S2 | Sensible inputs: implied, realised and cross-asset views, with VIX and term structure forward-looking | High | High |
| S3 | Adapts to a drifting volatility baseline, where fixed levels degrade | Medium-high | Medium (simulation) |
| S4 | Insensitive to weights, so low overfitting risk; few tuned parameters | Medium | High |
| S5 | Persistence filter suits this noise and beats the documented hysteresis | Medium | Medium-high |
| S6 | Bounded, simple and decomposable; one bad input cannot dominate the level | Medium | High |
| S7 | Label sizing does steady risk compared with constant size | Low-medium | Medium-high |

## 9. Design changes, in order of expected value

1. Size on a continuous volatility forecast (1/VIX is a strong baseline); keep the score as context.
2. Average Kritzman-Li over 5-10 days, or split it into magnitude and correlation surprise.
3. Replace ranks with log ratios to a trailing mean, and show the absolute level beside the score.
4. Re-centre the term-structure map on its own history.
5. Use a fast-up, slow-down filter. I have not tested this.

## Sources

I read only abstracts, documentation or search excerpts, not the full papers.
1. [TTR `volatility` documentation](https://search.r-project.org/CRAN/refmans/TTR/html/volatility.html): Garman-Klass assumptions (search excerpt).
2. [Hwang and Valls Pereira (2006)](https://ideas.repec.org/a/taf/eurjfi/v12y2006i6-7p473-494.html), small-sample GARCH (abstract, via search).
3. [Kinlaw and Turkington, "Correlation Surprise"](https://globalmarkets.statestreet.com/research/portal/insights/article/fe990b27-a4be-4f31-98f7-b28ae6700161) (abstract page opened).
4. [Cederburg, O'Doherty, Wang and Yan (2020)](https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117) (abstract, via search).
5. [Kritzman and Li (2010)](https://ideas.repec.org/a/taf/ufajxx/v66y2010i5p30-41.html) (secondary summary, via search).
