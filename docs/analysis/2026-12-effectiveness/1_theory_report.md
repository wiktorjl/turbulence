# Theory report: design and implementation of the turbulence composite

This merges `notes/A1_design.md` (design) and `notes/A2_implementation.md` (implementation). Where they differ, this report replaces them (section 9).

## 1. Verdict

**The composite is a sound, causal gauge of how high equity volatility is relative to the past year. It is not a measure of risk level, a regime model or a leading signal.**

- **The code computes what it intends, with no look-ahead.** The defects found have changed little in the historical signal, apart from the persistence filter, which acts after two days instead of the documented three.
- **That mismatch does no measurable harm.** Two days tracks volatility better than three over the next one to five days, at the cost of 60% more label changes.
- **The larger problems are design choices.** Ranking against one year discards the level of risk, and a noisy one-day reading drives most daily movement.
- **The score suits context better than sizing or stops.** For those, a plain volatility measure does as well or better.

**Evidence tags.** **[F]** fact: read in the code or counted, and reproduced. **[E]** estimate on historical data. **[S]** simulation. **[J]** judgement.
Unless stated, [E] figures are **in-sample over 2008-08-29 to 2026-12-24** (4,609 scored days, overlapping outcomes, 95% block-bootstrap intervals). The empirical team tests 2025-26 out of sample in `notes/C1_predictive.md`; its results take precedence on prediction.

## 2. What the signal is

- **Five inputs, one weighted sum, three fixed cuts, one filter [F].** The inputs are the VIX, Garman-Klass, Kritzman-Li and GARCH percentiles, plus a clipped VIX/VIX3M ratio. The HMM, Hamilton model, absorption ratio, GMM and five VIX levels do not affect the score.
- **Relative, not absolute [E].** Log VIX minus its own 252-day mean explains 77% of the score; log VIX itself explains 34%.
- **Coincident [E].** The score fits 21-day volatility centred five days in the past best (correlation 0.79). The fit is 0.64 at 15 days behind and 0.48 at 15 days ahead.
- **Known only after the close [F].** The label for day *t* uses that day's high, low and close, so it can be acted on from the next session.

## 3. Design weaknesses, ranked

| # | Weakness | Evidence | Severity | Confidence |
|---|---|---|---|---|
| 1 | **Ranking discards the level of risk** | 2009 (mean VIX 31.5) scored 0.30 with no "extreme" day; 2017 (mean VIX 11.1) scored 0.26 [F]. In-sample 2008-2026 R² for the next 21 days' volatility: log VIX 0.53, composite 0.26 [E]. See the limits below | High | High |
| 2 | **One-day Kritzman-Li reading is mostly noise** | It supplies 78% of day-to-day score variance and has in-sample R² of 0.02. A 10-day average cuts raw label changes from 76 to 32 a year [E] | High | High |
| 3 | **The score forgets a lasting crisis** | If volatility doubles for good, the expected score falls below 0.75 after about 60 days and 0.50 after about 208 [S, matches the formula] | High | High |
| 4 | **Labels are fragile and their frequency drifts** | On 37% of days the score is within 0.05 of a cut-off [F]. "Extreme" would occur on 0.8% to 18% of days depending only on how closely components move together [S] | Medium-high | High |
| 5 | **ATR multipliers double-count volatility** | In "extreme", the average true range over the next day is 1.13x current ATR, and over 21 days 0.98x [E]. The docs use 2.0x. Stop-hit rates were not tested here | Medium | Medium |
| 6 | **VIX/VIX3M acts as a gate** | It is exactly 0 on 56% of days, capping the score at 0.8466. Only 5 of those 2,574 days were raw "extreme", against 460 of the other 2,035 [F] | Medium | High |
| 7 | **About 2.3 effective signals, not five** | Eigenvalue measure, interval 2.2 to 2.6 [E] | Medium | High |
| 8 | **"Correlation breakdown" is mostly move size** | A version of the index that ignores correlations explains 90% of its log variance [E] | Medium | High |
| 9 | **GARCH is fitted on 252 days** | Estimated half-life runs from 4 days to effectively infinite when the truth is 37. Today's volatility estimate survives (error about 13%) [S] | Low-medium | Medium-high |

**Limits on weakness 1.** VIX's advantage comes from differences *between* years. Three checks narrow the claim [E]:

| In-sample R², next 21 days' volatility | Composite | log VIX | log VIX minus 252-day mean |
|---|---|---|---|
| Absolute, 2008-2026 (n = 4,588) | 0.26 | 0.53 | 0.32 |
| Relative to the past year, 2008-2026 | 0.31 | 0.04 | 0.29 |
| Absolute, 2025-26 only (n = 476, fitted inside the period) | 0.32 | 0.28 | not run |

So the composite does its own job about as well as a one-line VIX measure. It loses when the absolute level matters and typical volatility differs across years, which was not the case in 2025-26. Adding it to log VIX lifts the 2008-2026 in-sample R² from 0.526 to 0.537 (gain 0.001 to 0.026).

## 4. Design strengths, ranked

| # | Strength | Evidence | Value | Confidence |
|---|---|---|---|---|
| 1 | No look-ahead | Section 5 [F] | High | High |
| 2 | Sensible inputs, two of them forward-looking (VIX, VIX/VIX3M) | [J] | High | High |
| 3 | Adapts to a drifting baseline | With drift, the composite analogue caught 62% of turbulent days against 56% for a fixed level, at equal false alarms. A ratio to the past-year mean caught 80% [S] | Medium-high | Medium |
| 4 | Insensitive to weights, so little to overfit | Equal weights correlate 0.997 with the score [E] | Medium | High |
| 5 | A short filter removes most flicker cheaply | Changes fall from 76 to 27 a year [F] | Medium | High |
| 6 | Label sizing steadies risk compared with constant size | Spread of realised risk 0.45 against 0.52 (difference -0.07, interval -0.09 to -0.02) [E] | Low-medium | Medium-high |

## 5. Implementation defects, ranked by measured effect

All of these come from A2's audit. I re-derived 1, 2 and the failure rate in 6 with separate code, and reproduced the rest by rerunning A2's scripts.

| # | Defect | Where | Measured effect |
|---|---|---|---|
| 1 | "3-day" filter acts on the second day, and the two days need not agree | `composite.py:212,227-232` | 698 of 4,607 labels (15.2%) differ from the documented rule; 485 changes against 303 [F] |
| 2 | One missing TLT, HYG or VIX row blanks the score for 252 trading days, and `status` shows the old regime without a warning | `composite.py:85,98`; `cli_compute.py:52` | None so far: the frozen data has no gaps. A missing VIX3M row costs one day [F] |
| 3 | `compute --start-date` overwrites stored history | `storage.py:149-150` | From 2024-01-02: 102 scores moved by at most 0.005, and 4 labels changed [F] |
| 4 | First two scored days have no label, and `chart` fails on them | `composite.py:217-220` | 2 days [F] |
| 5 | Partial refetch mixes dividend adjustments | `storage.py:84-85` | A false -0.5% return in a constructed case; effect on real data not measured |
| 6 | HMM helper returns smoothed, not filtered, probabilities and often fails | `tier2.py:87-89` | None on the score, because nothing calls it [F] |

**Look-ahead.** A2 deleted all data after 12 dates; its log shows every compared value matching. I instead corrupted all prices after 8 random dates and compared the 5 days before each. All 40 scores and labels matched exactly, while scores after the cut moved by up to 0.86, which shows the test can detect a change [F]. Neither test covers vendor revisions or a VIX close that is not final when the job runs.

**Choices that differ from the design document** are not bugs, but they move labels [F]:

| Choice | Labels that change if swapped |
|---|---|
| VIX/VIX3M on a fixed map instead of a percentile (`composite.py:124`) | 21.6% |
| Garman-Klass without the overnight gap (`tier1.py:142`) | 4.6% |
| Kritzman-Li with shrinkage and today included (`tier3.py:74,86`) | 3.8% |
| GARCH volatility for day *t*, not the forecast for *t*+1 (`tier2.py:149,307`) | 3.7% |
| Percentile counts strictly lower values (`composite.py:93`) | 2.0% |

The first is the only large one. Whether it is an error depends on intent, since the docstring describes the fixed map.

## 6. The filter: two questions settled

### Is two days worse than the documented three?

**No. On this evidence two days is the better tracker, and three days is the quieter label.**

| | Two days (shipped) | Three days (documented) | Two minus three |
|---|---|---|---|
| R², next-day volatility [E] | 0.282 | 0.243 | +0.040 (+0.015 to +0.058) |
| R², next 5 days [E] | 0.319 | 0.278 | +0.041 (+0.013 to +0.065) |
| R², next 21 days [E] | 0.263 | 0.235 | +0.028 (-0.001 to +0.050) |
| Turbulent days caught, equal false alarms [S] | 61-74% | 58-73% | +1.5 to +2.3 points in all three worlds |
| Median delay after a lasting move [E] | 1 day | 2 days | 1 day faster |
| Label changes per year [F] | 26.5 | 16.6 | 60% more |
| Changes undone within 5 days [F] | 38% | 17% | |
| Spread of risk under label sizing [E] | 0.432 | 0.438 | -0.006 (-0.013 to +0.002) |

R² here is for the label alone, in-sample, against log volatility that includes overnight gaps. At 21 days, and for steadying risk, the two are indistinguishable. Whether faster tracking pays for the extra trading is a question for the economic test. The mismatch should be corrected by making the choice explicit, not by assuming three was right.

### Does the persistence filter beat hysteresis?

**Not in general. A1's statement was too broad, and I withdraw it.**

- **What A1 compared.** The shipped filter against *one-sided* hysteresis: enter at 0.25/0.50/0.75, leave 0.10 or 0.15 lower.
- **On what criterion.** Label changes per year against closeness to the *raw* label. That criterion penalises any smoothing and favours copying noise.
- **In what sample.** The full 2008-2026 history, with no holdout. A1's own simulation showed a rough tie, which the note did not say.

Adding a symmetric deadband (enter above the cut-off, leave below it) and fairer criteria changes the answer:

| Rule | Changes/yr | Differs from an 11-day centred average | R², next 5 days |
|---|---|---|---|
| Shipped filter | 26.5 | 19.1% | 0.319 |
| Three-day filter | 16.6 | 21.1% | 0.278 |
| One-sided, exit 0.15 lower | 22.7 | 34.3% | 0.320 |
| Symmetric ±0.05 | 33.3 | 17.6% | 0.343 |
| Symmetric ±0.10 | 16.0 | 16.2% | 0.334 |
| `TURBULENCE.md:136` (0.75/0.60 on "extreme" only) plus shipped filter | 27.0 | 22.7% | 0.309 |

- **The practice review is right.** Its 16 changes a year reproduces; A1's 37 was for a band half as wide.
- **±0.10 clearly beats the three-day filter** at the same change rate (R² +0.056 at 5 days, interval +0.026 to +0.083). Against the shipped filter it has 40% fewer changes with no detectable loss of R² (+0.015, interval -0.006 to +0.038).
- **Split sample.** I set the width on 2008-2016 to match the shipped change rate (0.12 in total) and tested 2017-2026. The deadband had higher R² (0.41 against 0.38, for volatility relative to the past year) but slightly more changes (30.5 against 28.4 a year).
- **In simulation the gap is small.** A 0.20-wide band catches about one point fewer turbulent days than the two-day filter, with 36-41% fewer changes. The rules sit close to one trade-off curve.
- **The document's own 0.75/0.60 suggestion does not help,** because most flips happen at the lower cut-offs.
- **Reach.** This covers this score, at daily closes, for tracking volatility. It says nothing about returns, costs, intraday use or another score. The centred average uses future days, so it serves only to grade rules.

Commit `1e7d744` (February 2026) removed an earlier hysteresis rule so that the "same score always produces same regime". That aim was not met: the filter also depends on the path, and 20% of labels fall outside their own score's band [F].

## 7. What theory says it can and cannot predict

| Target | Expectation | Basis |
|---|---|---|
| Volatility, days to weeks | Yes, because volatility clusters. No clear gain over VIX-based measures | [E] in-sample, [J] |
| Tail risk | Only through the scale of volatility; no input measures skew or jumps | [J] |
| Return direction | Little or none. Score changes mirror the same week's return (correlation -0.48), so charts flatter it | [E], [J] |
| Cross-asset correlation | No: -0.15 with average absolute correlation over the past 63 days | [E] |
| Crisis onset | Little: only the two VIX inputs look ahead | [J] |
| Which strategy to trade | No basis: nothing measures trend or mean reversion | [F] |

**Position size.** Over 2008-2026, sizing by 1/VIX steadied risk better than the documented labels (spread 0.36 against 0.45; difference 0.10, interval 0.05 to 0.14). In 2025-26 they tied (0.367 against 0.364, n = 476) [E]. This is about steadiness of risk, not profit.

## 8. Documentation that contradicts the code

| Document | Says | Code |
|---|---|---|
| `README.md:30`, `CLAUDE.md:61`, `composite.py:20-21` | 3 consecutive days in the new state | 2 days, any differing labels |
| `README.md:34-47` | HMM, Hamilton, absorption ratio and GMM feed the score | They do not |
| `README.md:11` | "Multiple independent signals" | About 2.3 effective signals |
| `README.md:190-191` | The backtest evaluates "out-of-sample predictions" | It compares the signal with no later return or volatility |
| `TURBULENCE.md:122`, `README.md:49` | Every component is a percentile | VIX/VIX3M is a fixed map |
| `TURBULENCE.md:84` | VIX changes are among the turbulence assets | Five ETFs only |
| `TURBULENCE.md:136,185`, `USAGE.md:178` | Hysteresis | None since February 2026 |
| `TURBULENCE.md:140`, `USAGE.md:180` | Size on filtered HMM probabilities | Never computed |
| `TIER_GUIDE.md:123-126`, `USAGE.md:416` | `--retrain` refreshes the models | Prints a line; GARCH refits daily anyway |
| `USAGE.md:289-290` | Elevated "50-75% reduced", extreme "0-50% reduced" | Contradicts `README.md:27-28` and reverses the order of caution |
| `QUICKREF.md:7`, `TIER_GUIDE.md:185,206` | 0.597 and 0.72 are "EXTREME" | Both are in the elevated band |

## 9. Corrections to the two notes

**A1 (design)**
- "The filter beats the documented hysteresis" (section 5, strength S5) is withdrawn; see section 6.
- The VIX advantage (0.53 against 0.26) is in-sample, comes from differences between years, and does not hold within 2025-26. The same applies to 1/VIX sizing.
- The score cap with VIX/VIX3M at 0 is 0.8466, not 0.85.

**A2 (implementation)**
- "Half of 3-state HMM fits raise an error" reproduces (60 of 120 random windows) only when the range is divided by price. With the dollar range used in `TURBULENCE.md:42`, it is 16 of 120. `rolling_hmm_probabilities` catches the error and leaves a gap.
- The filter is a bug against the documents, but "fixing" it to three days would track volatility less well. Changing the counter by one, which still accepts differing labels, gives 316 changes rather than 303.
- A2's 37% overnight share of SPY variance and A1's 39% use different denominators; both are right.

## 10. Recommended changes, in order [J]

1. **Make missing data visible.** Tolerate a few gaps in the percentile window, and have `status` warn when the score is stale. Cheap, and it prevents a silent year-long outage.
2. **Correct the documents** in section 8, starting with the reversed size table and the two-day rule.
3. **Show the level of risk beside the label, and size from a continuous volatility measure.** 1/VIX is the benchmark to beat.
4. **Average Kritzman-Li over 5-10 days** before ranking.
5. **Test a symmetric ±0.10 deadband against the two-day filter** in the economic test. Until then keep two days; do not move to three for accuracy.
6. **Decide what VIX/VIX3M should do.** Ranking it would raise the "extreme" share from 9.8% to 15.2%; whether that helps is untested.
7. **Use the GARCH forecast for *t*+1 and add the overnight gap.** Correct, but small.
8. **Remove the HMM and Hamilton code, or fix and test it** before anyone sizes from it.

Changes 3 to 7 were each examined alone, on data already seen. Test any combination on new data.

## 11. Scripts

In `scripts/`: `A1_merge_checks.py` (modes `verify`, `rules`, `sim`, `r2`) holds this report's new checks. `A1_signal_checks.py`, `A1_sims.py` and the `A2_*.py` files support the notes. Simulations use a simplified composite without VIX/VIX3M, and smoothed volatility in place of VIX. This report cites no outside source; the notes list theirs.
