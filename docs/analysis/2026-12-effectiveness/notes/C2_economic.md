# C2 - Does acting on the turbulence signal help? (economic test)

## Bottom line

- **Sizing: no evidence it helped in 2025-26, and the point estimate is negative.** Documented cuts on SPY earned 6.6% a year. A constant 80% position, the same average exposure, earned 11.7%. Difference -5.2 points a year, 95% CI [-11.5, +0.7]; Sharpe 0.59 against 0.82, difference -0.23 [-0.76, +0.24].
- **It did lower risk, but simpler rules lowered it as much.** Volatility was 11.1% against 14.3% for the matched constant. Inverse-volatility and VIX-based sizing gave statistically indistinguishable results.
- **One day accounts for more than half the shortfall.** On 2025-04-09 SPY rose 10.5% with the position at 25%. Without that day the gap is -2.2 points [-8.7, +3.9].
- **2009-2024 is kinder but not conclusive:** return -0.7 points a year [-3.3, +1.9], Sharpe +0.11 [-0.10, +0.34].
- **Regime stop multiples, "favour momentum in high volatility" and "sell premium when elevated" are not supported** by these simple daily tests. "90% of VIX>30 spikes resolve in 3 months" holds if resolved means back below 30 (or 25), not back to a normal level below 20.
- **The "3-day" filter confirms after 2 days** (`composite.py:212`, `224-232`).

This section was added after the results; the pre-specification below was not changed.

## Pre-specification (written 2026-12-26 12:56, before any result was computed; text unchanged)

**Signal.** `regime` in `signal_canonical.parquet` (filtered label), known at close t.

**Position rules taken from the docs.** The docs give ranges, so three ladders are fixed now (exposure as a fraction of a standard long):

| Ladder | Low | Normal | Elevated | Extreme | Source |
|---|---|---|---|---|---|
| Light | 100% | 100% | 75% | 50% | mildest reading of `README.md:268`, `docs/USAGE.md:188-189` |
| **Mid (primary)** | 100% | 100% | 62.5% | 25% | midpoints of "cut 25-50%" and "half size or stand aside"; 25% is the size used in `docs/USAGE.md:517` |
| Heavy | 100% | 100% | 50% | 0% | strictest reading of the same lines |

`docs/USAGE.md:289-290` prints "50-75% reduced" and "0-50% reduced"; read literally that contradicts lines 188-189 and 352, so I read it as "50-75% / 0-50% of standard size".

**Execution.** Signal at close t. Primary: trade at next open (t+1). Variant: trade at next close (t+1). Cash earns 0% (no bill series in the frozen data; an assumed 4% is a sensitivity).

**Costs, per side, on traded notional.** SPY 1.0 bp (about 0.1-0.2 bp half-spread plus open slippage). ES 0.5 bp (one 0.25-pt tick on 6000 is 0.42 bp, commission about 0.07 bp). Stress: 5 bp on both.

**ES roll.** Check ES=F against GSPC for basis jumps at quarterly expiry; if present, remove them and report both.

**Benchmarks.** (a) buy and hold; (b) *constant exposure equal to the strategy's sample-average exposure* (the main comparator); (c) inverse volatility, w = min(1, k/20-day realised vol); (d) VIX level, w = min(1, k/VIX); (e) VIX-level ladder and (f) VIX-252d-percentile ladder using the Mid exposures with cut-offs chosen so the number of days at each exposure equals the strategy's. k and the cut-offs are set ex post only to match average exposure.

**Primary test.** Mid ladder, SPY, next open, 1 bp, 2025-01-01 to 2026-12-24, minus (b): difference in annualised return and in Sharpe, 95% circular block bootstrap (block 20 days, 10,000 draws; blocks 5 and 60 as sensitivity), plus the percentile of the strategy among all circular shifts of its own exposure path. Everything else is secondary.

**Metrics.** Annualised mean return, volatility, Sharpe (zero risk-free), maximum drawdown, 5% daily expected shortfall, one-way turnover per year.

**Stops** (`docs/USAGE.md:287-290`, `README.md:269`, `report.py:86,93`): 1.0 / 1.0 / 1.5 / 2.0 x ATR(14, daily) for low / normal / elevated / extreme, against fixed 1.0x and against the fixed multiple equal to the average documented multiple. Enter at next open, long and short; horizons: same-day close and 5 days; gaps through the stop fill at the open.

**Options-style claims.** VIX(t) minus SPY realised vol over t+1..t+21 by regime; VIX>30 episodes (`README.md:274`, `docs/USAGE.md:212`): start = first close above 30, resolved = first close back below 30, and separately below 20, within 63 trading days, 2006-2026.

**Momentum vs mean reversion** (`README.md:270`): lag-1 autocorrelation of daily returns and the mean of sign(r_t) x r_{t+1}, conditional on regime at t.

**Labels.** Spell length, transitions per year, whipsaws (a spell of 5 days or fewer that returns to the previous label), raw versus filtered, delay around the 10 largest down days.

**Robustness grid.** Weights (default, equal, five leave-one-out) x threshold shift (-0.10, -0.05, 0, +0.05, +0.10) x percentile window (126, 252, 504) x persistence setting (1, 3, 5, 10) x ladder (3) = 1,260 cells; the whole distribution is reported.

**Samples.** 2025-01-01 to 2026-12-24 (primary), each year alone, then 2009-2024 as context. Anything not listed above is labelled exploratory.

## 1. Pipeline checks

| Check | Result |
|---|---|
| Always 100%, zero cost, against close-to-close SPY | largest daily gap 4e-16 |
| Timing: mid ladder Sharpe, zero cost, 2025-26 | one-day look-ahead 1.13; same close 0.59; next open 0.60; next close 0.59 |
| Timing probe: long only if day t was up | look-ahead +100% a year; next open -5% |
| Headline return, second method (vectorised leg sum) | 6.56% against 6.55% simulated |
| Timing effect, third method: 252 x cov(exposure, return), same-close timing | -5.03 points by both routes |
| My label code against the canonical labels | equal on all days from 2009 |

**ES roll.** `ES=F` jumps 72-92 bp at each of the eight rolls in 2025-26, about 3.5% a year of return nobody could earn. The expiry-day close is also stale. I replaced the expiry day and the next day with the S&P 500 price return less carry. ES buy and hold falls from 13.4% to 9.9% a year. The strategy-minus-constant gap barely moves (-4.9 raw, -4.5 adjusted).

**ES open.** The yfinance ES "open" is probably the prior evening's Globex open (my inference: its gap from the last close is half as volatile as SPY's). A 09:30 fill proxied from SPY gives -5.0 points [-11.2, +0.8] (exploratory).

## 2. Position sizing, 2025-01-01 to 2026-12-24 (497 days)

SPY, trade next open, 1 bp per side. "Matched" means average exposure of 80.3%. Returns are arithmetic annualised means.

| | Return | Vol | Sharpe | Max DD | 5% ES (day) | Turnover/yr | Avg exposure |
|---|---|---|---|---|---|---|---|
| **Turbulence, mid** | 6.6% | 11.1% | 0.59 | -12.2% | -1.72% | 10.2x | 80% |
| Turbulence, light | 9.2% | 12.9% | 0.71 | -14.4% | -1.94% | 6.9x | 87% |
| Turbulence, heavy | 3.9% | 10.0% | 0.39 | -11.6% | -1.62% | 13.5x | 74% |
| Buy and hold | 14.6% | 17.8% | 0.82 | -18.8% | -2.55% | 0 | 100% |
| **Constant, matched** | 11.7% | 14.3% | 0.82 | -15.3% | -2.05% | 0.3x | 80% |
| Inverse vol, matched | 7.7% | 11.8% | 0.66 | -12.6% | -1.81% | 4.8x | 80% |
| k/VIX, matched | 7.1% | 11.7% | 0.61 | -13.2% | -1.79% | 11.2x | 80% |
| VIX-level ladder, matched | 4.2% | 11.3% | 0.37 | -11.6% | -1.80% | 18.4x | 80% |
| VIX-percentile ladder, matched | 6.5% | 11.1% | 0.58 | -11.4% | -1.72% | 20.3x | 80% |
| ES: turbulence, mid | 3.4% | 11.0% | 0.31 | -13.0% | -1.74% | 10.3x | 80% |
| ES: constant, matched | 8.0% | 13.9% | 0.57 | -15.7% | -2.03% | 0.3x | 80% |

With cash at 0%, constant exposure has the same Sharpe as buy and hold. An assumed 4% cash yield adds 0.8 points to both the strategy and its matched constant, so the gap does not change.

**Difference from the matched constant** (95% block bootstrap):

| Case | Return, points/yr | Sharpe | Vol, points | Max DD, points |
|---|---|---|---|---|
| **SPY mid 2025-26 (primary)** | **-5.2 [-11.5, +0.7]** | **-0.23 [-0.76, +0.24]** | -3.2 [-5.8, -0.7] | +3.1 [-6.4, +4.2] |
| Same, 5-day / 60-day blocks | [-12.8, +2.3] / [-10.8, -0.3] | [-0.78, +0.32] / [-0.80, +0.20] | | |
| Trade next close | -5.3 [-11.4, +0.4] | -0.24 [-0.75, +0.22] | -3.2 | +3.7 |
| 5 bp cost | -5.6 [-12.0, +0.3] | -0.26 [-0.80, +0.20] | | |
| Light / heavy ladder | -3.4 [-7.7, +0.5] / -6.9 [-15.3, +1.0] | -0.11 / -0.43 | | |
| ES mid | -4.5 [-11.1, +1.7] | -0.26 [-0.82, +0.24] | -2.9 | +2.7 |
| SPY 2025 only | -4.0 [-13.6, +4.5] | +0.01 [-0.75, +0.60] | -4.4 | +2.9 |
| SPY 2026 only | -6.3 [-14.6, +1.2] | -0.45 [-1.18, +0.22] | -1.9 | -1.4 |
| ES 2025 / ES 2026 | -1.7 [-11.5, +7.3] / -7.3 [-15.8, 0.0] | +0.09 / -0.60 | | |

Only the volatility reduction is clearly different from zero; the return gap excludes zero only with 60-day blocks. In 2026 the drawdown was 1.4 points deeper than the constant's.

**Against the smarter benchmarks**, the return gap is -1.2 points [-6.4, +4.1] versus inverse volatility, -0.5 [-4.7, +3.4] versus k/VIX and +0.1 [-4.5, +4.3] versus the VIX-percentile ladder. Five components bought nothing measurable over one.

**Randomisation.** Among all 496 circular shifts of its own exposure path, the real path beats 6% on return, 22% on Sharpe, 80% on drawdown and 98% on low volatility. It finds the volatile days. Those days paid well:

| Label at the close, 2025-26 | Days | Next-day SPY return [95% CI] | Annualised vol |
|---|---|---|---|
| Low | 106 | -1 bp [-12, +7] | 10.7% |
| Normal | 190 | +6 bp [-3, +15] | 11.6% |
| Elevated | 142 | -4 bp [-31, +20] | 19.5% |
| Extreme | 59 | +40 bp [+3, +81] | 33.3% |

**Exploratory.** Holding a flat 62% all the time matched the strategy's volatility, returned 9.1% and had a similar drawdown (-12.0%).

![Equity and exposure](../figures/C2_equity_exposure.png)

![Difference from matched constant](../figures/C2_vs_matched_constant.png)

![Circular shifts](../figures/C2_circular_shifts.png)

## 3. Context: 2009-2024 (4,026 days, kept separate)

| SPY, next open | Return | Vol | Sharpe | Max DD | 5% ES | Turnover | Avg exposure |
|---|---|---|---|---|---|---|---|
| **Turbulence, mid** | 12.2% | 12.6% | 0.97 | -23.6% | -1.92% | 5.1x | 85% |
| Buy and hold | 15.2% | 17.8% | 0.85 | -33.7% | -2.74% | 0 | 100% |
| **Constant, matched** | 12.9% | 15.2% | 0.85 | -29.4% | -2.34% | 0.2x | 85% |
| Inverse vol, matched | 11.9% | 12.2% | 0.97 | -17.2% | -1.87% | 2.9x | 85% |
| k/VIX, matched | 10.9% | 12.0% | 0.91 | -19.4% | -1.83% | 6.1x | 85% |
| VIX-level ladder, matched | 10.0% | 11.9% | 0.85 | -22.7% | -1.84% | 7.1x | 85% |
| VIX-percentile ladder, matched | 12.4% | 12.6% | 0.99 | -20.6% | -1.89% | 10.4x | 85% |

Against the constant: return -0.7 [-3.3, +1.9], Sharpe +0.11 [-0.10, +0.34]. Against circular shifts it beats 97% on Sharpe and drawdown, but 23% on return. This is what volatility timing usually delivers: less risk, no extra return. Inverse volatility matched it with about half the turnover and a shallower drawdown. Timing added return in 5 of 16 years (exploratory).

## 4. Stop width

`USAGE.md:473` calls 4 ES points "1.0x ATR" at 4952. Daily ATR in the low regime was 0.8% of price in 2025-26, roughly 40 points at that level. The docs therefore appear to mean an intraday ATR, which daily bars cannot test. What follows tests the multiples on daily ATR(14).

| Long, 5-day hold | Hit rate | Loss when hit | Worst 1% | Mean P&L per trade |
|---|---|---|---|---|
| 2025-26: documented | 43% | -144 bp | -460 bp | +7.7 bp |
| 2025-26: fixed 1.0x | 52% | -129 bp | -406 bp | +0.5 bp |
| 2025-26: fixed 1.26x (same average) | 41% | -156 bp | -421 bp | +7.3 bp |
| 2009-24: documented | 41% | -148 bp | -644 bp | +18.4 bp |
| 2009-24: fixed 1.0x | 46% | -132 bp | -469 bp | +17.3 bp |
| 2009-24: fixed 1.20x (same average) | 39% | -157 bp | -523 bp | +18.9 bp |

- Documented minus the same-average fixed multiple: +0.5 bp a trade [-5.9, +7.5] in 2025-26 and -0.5 [-2.8, +1.9] in 2009-24. Shorts: +1.0 in both samples, also not significant. Against fixed 1.0x the only significant result is a loss: shorts in 2009-24, -2.6 bp [-4.9, -0.4].
- With a fixed 1.0x stop, hit rates in low / normal / elevated / extreme were 50 / 42 / 51 / 42% in 2009-24 (longs). ATR already widens the stop when volatility rises. I see no extra overshoot in stressed regimes that would justify a second widening.
- Wider multiples in the wildest regimes fatten the worst losses.
- The docs conflict on risk. `USAGE.md:495-499` halves contracts and doubles the stop from 4 to 8 points, which leaves dollar risk unchanged, not "cut 25-50%".
- Daily bars cannot show the order of high and low, intraday re-entry, support and resistance levels, or slippage through the stop. Same-day exits showed no significant difference.

## 5. Options-style claims (not an options backtest)

No option prices, skew, spreads or margin are used. The measure is VIX minus SPY realised volatility over the next 21 days, in vol points.

| Label | 2009-24 mean [95% CI] | 5th pct | Share > 0 | 2025-26 mean [95% CI] | 5th pct |
|---|---|---|---|---|---|
| Low | 4.1 [3.2, 4.9] | -2.7 | 88% | 3.7 [1.2, 5.2] | -4.1 |
| Normal | 4.0 [2.8, 5.1] | -4.5 | 85% | 4.7 [2.4, 6.4] | -4.8 |
| Elevated | 3.8 [2.3, 5.2] | -9.1 | 79% | 2.6 [-2.9, 7.1] | -24.0 |
| Extreme | 4.2 [-0.1, 7.4] | -8.9 | 81% | 0.2 [-10.1, 10.6] | -30.0 |

The average premium is no larger when the label is elevated or extreme, the bad tail is much worse, and as a share of VIX the premium shrinks (25% in low, 14% in extreme). "Sell premium when elevated" (`QUICKREF.md:28`) is not supported. Avoiding naked short premium in extreme is consistent with the tail.

**VIX>30 spikes, 2006-2026, within 63 trading days:**

| Episode starts after VIX was last below | Back below 30 | Back below 25 (added later) | Back below 20 |
|---|---|---|---|
| 30 (every fresh cross) | 53/54 = 98% [90, 100] | 52/54 = 96% [87, 100] | 29/54 = 54% [40, 67] |
| 20 (distinct episodes) | 18/19 = 95% [74, 100] | 17/19 = 89% [67, 99] | 13/19 = 68% [43, 87] |

The claim holds for "back below 30", a low bar (median 2 days), and roughly for "back below 25". It fails for a return below 20, the documented top of the normal band. Of all 450 days with VIX above 30, 76% saw a close below 30 in the next 63 days; the other 24% sit in long crises, which is where premium sellers get hurt.

## 6. Momentum or mean reversion?

| Label at t | 2009-24 lag-1 autocorrelation | 2025-26 |
|---|---|---|
| Low + normal | -0.03 [-0.07, +0.01] | -0.04 [-0.14, +0.05] |
| Elevated + extreme | -0.14 [-0.25, -0.01] | -0.13 [-0.25, +0.05] |

The docs say bounces in calm, momentum in stress (`README.md:270`). At a one-day horizon the sign is the opposite: stressed days tended to reverse. A few huge days drive it (rank correlation is only -0.04), so I would not trade the reverse either. Following yesterday's direction in stressed regimes lost 14 bp a day in 2025-26 [-30, +1]. Intraday breakouts are untested.

## 7. How the labels behave

| | Changes/yr 2025-26 | Median spell | Whipsaws | Changes/yr 2009-24 |
|---|---|---|---|---|
| Raw | 93 | 2 days | 148 | 75 |
| Filtered (code) | 34 | 5 days | 27 | 26 |
| True 3-day rule (exploratory) | 18 | 12 days | 5 | 17 |

- **The filter is weaker than documented.** The counter starts at 1, so two days suffice. Of 482 filtered changes since 2009, 463 followed two raw days in the new label and 19 followed one. It also counts any departure, so normal, elevated, extreme moves straight to extreme on one extreme day. `README.md:30` promises three.
- Filtered and raw labels differ on 25% of days in 2025-26. Median filtered spells are 4-5 days in normal, elevated and extreme, short for a "regime".
- **Largest moves.** Eight of the ten worst SPY days of 2025-26 came with the label already elevated or extreme. The misses were 2025-10-10 (label low) and 2026-06-05 (label low, filter turned 3 days late, raw turned that day). Average exposure was 55% into the ten worst days but 36% into the ten best. The signal sidesteps both.
- Cost of the filter against raw labels: -1.9 points a year [-5.4, +1.4] in 2025-26, +0.3 [-1.0, +1.5] in 2009-24. Neither is distinguishable from zero.

## 8. Robustness: the whole grid

Sharpe minus the matched constant over all 1,260 cells (the long sample starts in 2010 because the 504-day window needs warm-up):

| Sample | 5th pct | Median | 95th pct | Cells > 0 | Cells with return gap > 0 | Cells with shallower DD |
|---|---|---|---|---|---|---|
| 2025-26 | -0.42 | -0.06 | +0.20 | 32% | 5% | 97% |
| 2025 | -0.38 | +0.04 | +0.45 | 58% | 8% | 97% |
| 2026 | -0.58 | -0.14 | +0.17 | 20% | 10% | 74% |
| 2010-24 | -0.05 | +0.06 | +0.13 | 85% | 1% | 100% |

The documented mid cell sits at the 16th percentile in 2025-26 and the 75th in 2010-24. Fixing any one weight set, threshold shift, window, persistence or ladder leaves the 2025-26 median at or below +0.01. Cell rankings do not carry over (rank correlation between the two samples 0.01), so tuning on history would not have helped. Cells are highly correlated; the shares are not probabilities.

![Robustness grid](../figures/C2_robustness_grid.png)

## 9. Limits

- **Low power.** With 497 days, only a return gap near 9 points a year or a Sharpe gap near 0.7 would be detected 80% of the time. "No evidence it helped" is not proof it hurts.
- 2025-26 holds only a few stress episodes, all followed by sharp rebounds. A slow bear market could look different.
- The docs target discretionary intraday ES trading. A long-only overlay tests the sizing advice, not whether a trader's own setups fail more often in high regimes.
- Matched benchmarks set their scale after the fact. That equalises exposure; it is not a tradable rule.
- Drawdown intervals from a bootstrap are rough. Many secondary tests were run without a multiplicity correction; only the primary test should be read at face value.
- Added beyond the pre-specification: the distinct-episode rule and the below-25 test for VIX>30, pairwise intervals against the smarter benchmarks, and everything marked exploratory.

**Reproduce:** run `C2_position.py`, `C2_behaviour.py`, `C2_robust.py`, then `C2_figures.py` in `scripts/`, with `TURBULENCE_DATA_DIR` set as in the brief.
