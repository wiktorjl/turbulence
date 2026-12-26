# A2: does the code do what the theory and the docs say?

Scope: correctness and fidelity, not predictive value. Data: the frozen canonical signal, 2008-08-29 to 2026-12-24, 4,609 scored days of which 4,607 carry a label. "Labels changed" means the share of those days whose stored regime would differ if only that one step were changed.

## Conclusions

1. **The "3-day" persistence filter confirms on the second day, not the third**, and the two days need not agree with each other. The label differs from the documented rule on 698 of 4,607 days (15.2%; 28% in 2026), with 485 regime changes instead of 303.
2. **No look-ahead in the composite.** Data cut at 12 dates reproduced every compared value exactly (difference 0.0). The label for day *t* uses day *t*'s high, low and close, so it is known only after that close and can be traded from the next session.
3. **One missing price row silently removes the score for 252 trading days.** `status` then shows the last old regime without a warning. The frozen data has no such gap, so this has not affected the canonical signal.
4. **HMM, Hamilton, absorption ratio, GMM and the five VIX levels have no influence on the score.** HMM and Hamilton are never called.
5. **`turbulence backtest` does not test prediction.** It learns nothing from its training window and never compares the signal with a later return or volatility.
6. The formulas (Garman-Klass, Mahalanobis distance, GJR-GARCH, weights, thresholds) are coded correctly. The remaining definition differences each move under 5% of labels, except the term-structure scaling (finding 2).

## Findings, ranked by effect on the signal

Defects are ranked ahead of latent or cosmetic items. "Deviation" means the code is coherent but not what a document says.

| # | Finding | Where | Evidence and measured impact | Confidence |
|---|---|---|---|---|
| 1 | **Bug.** Filter needs 2 days, not 3, and counts any label that differs from the current one | `composite.py:212,224,227-232` | Counter rests at 1, so the second differing day reaches 3. 15.2% of labels differ; elevated-or-extreme flag differs on 279 days (6.1%), extreme on 116 | High |
| 2 | **Deviation.** VIX/VIX3M is a fixed linear map (0.9 to 0, 1.1 to 1), not a 252-day percentile | `composite.py:124`; docs `TURBULENCE.md:122`, `README.md:49,65` | It is exactly 0 on 55.8% of days, which caps the score at 0.847 on those days. Using a percentile changes 21.6% of labels. The docstring describes the linear map, so this may be intended | High on fact, low on intent |
| 3 | **Bug, latent.** Percentile windows require 252 non-missing values, so one gap blanks a year | `composite.py:85,98`; `cli_compute.py:52,115`; `cli_analysis.py:180` | Deleting TLT 2023-03-15 left no score from then to 2024-03-14 (252 days). Deleting TLT or VIX 2026-06-15 left `status` "As of 2026-06-12" with no warning. A missing VIX3M row costs only that day | High |
| 4 | **Deviation.** Realized vol ignores the overnight gap | `tier1.py:142` | Correct Garman-Klass, but that estimator assumes no opening gap. Overnight moves were 37% of SPY variance: mean 13.3% vol against 16.3% close-to-close. Adding the gap changes 4.6% of labels. Relevant for ES, which trades overnight | High |
| 5 | **Deviation.** Turbulence uses Ledoit-Wolf shrinkage and includes today in the window; the doc snippet does neither | `tier3.py:74,86`; `TURBULENCE.md:94-100` | 3.8% of labels together, almost all from shrinkage. Including today is harmless: percentile rank correlation 0.9999, 0.4% of labels | High |
| 6 | **Deviation.** GARCH value is the volatility expected *for* day *t* from data to *t*-1, not a forecast made at *t* | `tier2.py:149,307`; `USAGE.md:157` | On 2020-02-24 (-3.4%) the stored value was 16.6% annualised; the forecast at that close was 45.6%. Using the forecast changes 3.7% of labels. Average effect on the 211 days with moves over 2.5% is only 0.008 of score (max 0.117) | High |
| 7 | **Deviation.** Percentile is "strictly below / 252", not `rank(pct=True)` | `composite.py:93-95`; `TURBULENCE.md:29` | Range is 0 to 0.996, so the score tops out at 0.9966. 2.0% of labels | High |
| 8 | **Bug.** `compute --start-date` overwrites stored history with values from a shorter warm-up | `storage.py:149-150`; `cli_compute.py:203` | From 2024-01-02: 102 stored scores changed (max 0.005) and 4 labels, 2 of them replaced by empty. From 2026-01-02 it stores 0 rows and exits normally | High |
| 9 | **Bug, minor.** First two scored days get an empty label | `composite.py:217-220`; `cli_compute.py:118` | 2008-08-29 and 2008-09-02. `chart` over them fails: `'float' object has no attribute 'lower'` | High |
| 10 | **Bug, minor.** Partial refetch mixes dividend adjustments | `storage.py:84-85` | Synthetic flat price with a 0.5% dividend shows a false -0.5% return at the join. Default fetch is a rolling 5 years, so the join sits 5 years back. Effect on real history not measured | Medium |
| 11 | Rounding at a threshold | `composite.py:269` | One day (2021-02-16): exact 0.25 stored as 0.24999999999999997, so "low" instead of "normal" | High |

Findings 1, 3, 8, 9 and 10 were reproduced through the repo's own functions or CLI. In those CLI runs a stand-in replaced the GMM step, and all but the first run in finding 8 reused the canonical GARCH values.

## Persistence filter in detail

L low, N normal, E elevated, X extreme, `.` missing.

| Case | Raw | Code | Documented |
|---|---|---|---|
| New regime holds | N N E E E E | N N N **E** E E | N N N N E E |
| Two-day blip | N N E E N N | N N N **E E** N | N N N N N N |
| Proposals differ | N N E X N N | N N N **X X** N | N N N N N N |
| Opposite sides | N N E L N N | N N N **L L** N | N N N N N N |
| Missing, then run | N N . E E E | N N N N N E | N N N N N E |
| Missing at start | . . E E E E | . . . . E E | . . . . E E |

- The rule that reproduces the code on every canonical day: after two consecutive days that differ from the current label, adopt the second day's label. After a missing value it takes three.
- `min_consecutive_days` of 1, 2, 3, 4, 5 gives 1, 1, 2, 3, 4 days. A setting of 2 therefore does no filtering.
- None of the 485 switches had three days of support. On 154 (32%) the raw class had already moved again the next day. 19 switches rested on a single day of the new label.
- The stored label differs from the band its own score falls in on 20.2% of days. Example: 2026-12-18 shows EXTREME with a score of 0.641.

The fix is not free: the documented rule is slower. In December 2026 the code left "extreme" on 12-21; the documented rule would have held it until 12-23, with the score at 0.412.

```python
f = apply_persistence_filter
f(pd.Series(['normal','normal','elevated','elevated','normal'])).tolist()
# ['normal', 'normal', 'normal', 'elevated', 'elevated']
f(pd.Series(['normal','normal','elevated','extreme','normal'])).tolist()
# ['normal', 'normal', 'normal', 'extreme', 'extreme']
s = pd.Series(np.arange(1000.)); s.iloc[500] = np.nan      # finding 3
calculate_percentile_rank(s).iloc[251:].isna().sum()        # 252
```

## Look-ahead and timing

- Three cuts (2011-08-08, 2014-10-15, 2020-03-16) recomputed everything from 2006, including every GARCH fit: 5,189 scored rows, 0 label mismatches, maximum score difference 0.0. Nine more cuts checked the last 10 days each, with the same result.
- Percentiles, covariance and GARCH parameters include day *t* itself. That is not leakage if the trade comes after the close.
- A backtest must lag the label by at least one session. The VIX close normally prints around 16:15 ET (general knowledge, not checked here), which is when the cron script runs (`scripts/generate_chart.sh`, 21:15 UTC), so a not-yet-final VIX bar is possible. That is inference.

## Which models matter

| Model | Status |
|---|---|
| VIX, VIX/VIX3M, Garman-Klass, Mahalanobis, GJR-GARCH | In the composite |
| Absorption ratio, GMM clustering | Computed by `compute`, then discarded (`cli_compute.py:255-264`). `compute` completes with both removed |
| HMM, Hamilton | No caller in `src/`, no test |
| Five VIX levels | Stored and displayed, not in the score |
| `--retrain` | Prints one line and changes nothing (`cli_compute.py:191-192`). GARCH is refitted daily anyway |

**HMM code (hmmlearn 0.3.3).** This does not affect today's signal, but the docs recommend sizing positions from it.

- `fit_gaussian_hmm` claims filtered probabilities (`tier2.py:87-89`), but `score_samples` runs forward-backward, so they are **smoothed** and use future data. For 2018-2021 they differ from real-time values by up to 0.59, and the likelier state differs on 3.7% of days. Only the last row is truly filtered, so `rolling_hmm_probabilities` is sound on this point.
- The state reordering works: posteriors are an exact permutation in 6 of 6 seeds. Sorting by determinant does not always sort by volatility: return volatility was in order in 93% of 2-state fits and 52% of 3-state fits.
- hmmlearn's default `covars_prior=0.01` swamps unscaled daily returns. Fitted volatility in the high state is 2.5 times actual (median), and 50% of rolling 3-state fits raise an error (6% for 2 states). With a negligible prior, errors fell from 38 to 1 of 77 windows.
- Hamilton correctly returns filtered values, but its regimes are unsorted. Regime 0 was the calm one in 45 of 46 sampled fits.

## backtest.py

- It reports the mean score, regime shares and transition counts per window. It has no returns, volatility, drawdown, hit rate or benchmark.
- The train/test split does nothing beyond warm-up. Training windows of 756 and 630 days gave identical test scores (difference 0.0). They match plain `compute` within 0.0018, and that gap comes from using simple instead of log returns.
- Prices and returns are sliced by row number although their dates differ (`backtest.py:175-176`). From 2006 the first window pairs prices to 2009-07 with returns to 2010-10. I ran that window: results are realigned by date later, so turbulence on the 126 test days was unchanged. Only GARCH moved (simple against log returns), which altered 4 labels.

## Tests: covered and missed

Covered: threshold boundaries, term-structure map, VIX levels, basic Garman-Klass and GARCH sanity, truncation stability of turbulence and absorption ratio, storage upserts.

Missed:
- **The filter bug.** `test_allows_sustained_transition` checks only the third new day; the code has already switched on the second. No test covers differing proposals or missing values.
- HMM and Hamilton entirely; the GMM labels are computed in the look-ahead tests but never compared.
- Any price gap, the `compute` command end to end, and truncation of GARCH or the composite.
- `test_returns_dataframe` skips its column checks if the backtest returns nothing.

## Documentation that contradicts the code

| Document | Says | Code |
|---|---|---|
| `README.md:30`, `CLAUDE.md:61`, `composite.py:20-21` | 3 consecutive days in the new state | 2 days, any differing labels |
| `README.md:34-47` | HMM, Hamilton, absorption ratio and GMM feed the score | They do not |
| `TURBULENCE.md:136,185`, `USAGE.md:178` | Hysteresis (0.75/0.60; VIX 28/22) | None |
| `TURBULENCE.md:84` | VIX changes among the turbulence assets | Five ETFs only |
| `TIER_GUIDE.md:123-126`, `USAGE.md:416` | `--retrain` refreshes models | No effect |
| `QUICKREF.md:52`, `README.md:262` | HMM states and `volatility_metrics.parquet` are stored | Neither is written |
| `QUICKREF.md:7` | "EXTREME (0.597)" | 0.597 is in the elevated band |
| `TIER_GUIDE.md:185,206` | "0.72 (EXTREME)" | 0.72 is elevated; the example's own inputs give 0.7575 |
| `USAGE.md:289` against `README.md:27` | Elevated: "50-75% reduced" against "cut risk 25-50%" | The report prints 25-50% (`report.py:85`) |

## Checked and correct

- Weights sum to 1 and match the docs. Thresholds 0.25/0.50/0.75 are inclusive on the upper regime, apart from the one rounding day.
- Garman-Klass matches a hand calculation to 1e-16: 30-day mean, annualised by the square root of 252.
- Turbulence matches an independent rebuild to 1e-14. Its mean is 0.96, close to the expected 1.
- GARCH: GJR term, Student-t and percent scaling are right. All 5,178 fits converged and reproduced the canonical values exactly.
- Warm-up: the first score on 2008-08-29 follows from HYG's start, 100 turbulence days and 252 percentile days.
- Date merges: all tickers cover every SPY date from their own start, with no duplicates. Extra VIX holiday rows are dropped by the left join.

## Limits and sources

- Definition checks rest on `docs/TURBULENCE.md`, the installed library source, and a secondary page for the Garman-Klass no-gap assumption ([LuxAlgo](https://www.luxalgo.com/library/concept/garman-klass-estimator/)). I could not open the original Kritzman-Li or Garman-Klass papers. A search summary agreed with the squared Mahalanobis form.
- HMM figures use 229 overlapping windows sampled every 20 days (77 for the prior test), so treat the percentages as approximate.

Scripts, in `../scripts/`: `A2_persistence.py`, `A2_truncation.py`, `A2_garch_refit.py` (run before `A2_definitions.py`), `A2_pipeline_repro.py`, `A2_hmm.py`, `A2_backtest.py`.
