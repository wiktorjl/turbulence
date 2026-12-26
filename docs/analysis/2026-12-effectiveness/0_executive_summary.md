# Does the turbulence algorithm work? Executive summary

*26 December 2026. Tested on SPY from 2 January 2025 to 24 December 2026 (497 trading days), with 2009-24 as context. Brackets are 95% intervals. Full detail: [final report](4_final_report.md).*

**Bottom line: keep it as a monitor, but don't let its label change your trades.** It is a sound daily gauge of how volatile US stocks are compared with the past year. A one-line VIX rule captures most or all of what it adds, and no test showed that acting on its size, stop or strategy advice pays.

| Question | Answer | Key evidence |
|---|---|---|
| Does it rank coming volatility? | **Yes** | Rank correlation with the next 5 days' volatility was 0.69 [0.52, 0.78] in 2025-26 (0 is no relation, 1 is perfect ordering) |
| Does it beat VIX? | **No** | In 2025-26 it was level with VIX at 5 to 21 days (VIX had 0.67 at 5 days) and worse at 1 day. VIX ranked against its own past year had 0.72. In 2009-24 VIX was well ahead (0.80 against 0.49), except on volatility relative to the past year, where the score led VIX and tied with VIX's rank |
| Does it add to VIX? | **A little** | Beyond the level of VIX, it ranks volatility better at 1, 5 and 10 days in both periods, but lower forecast error is shown only at 1 day. Once VIX's one-year rank is included, nothing further is shown |
| Does it warn of falls? | **Not shown** | After elevated or extreme days in 2025-26, large next-day falls were likelier (7.5% against 1.4%), but so were large rises (about 9% against 1%) |
| Does cutting size on the label pay? | **No benefit shown** | Return gap to a constant position of the same average size, 2025-26: -5.1 points a year [-11.5, +0.6], or -2.5 [-6.9, +1.7] on the most direct README reading. Volatility was lower |

**In theory,** the calculation is sound and uses no future data. Its main weakness is ranking against the past year, which discards the level of risk: in 2009, with VIX averaging 31.5, it never said "extreme". One noisy input, the one-day turbulence index, causes 78% of the variance in the score's daily changes. The HMM, Hamilton, absorption-ratio and clustering models never reach the score.

**In practice,** professionals size from a volatility forecast and treat regime labels as secondary. The dependable effect is smaller extremes in both directions, not higher returns. Here, sizing by 1/VIX did not beat the label on return, and trailed constant size by 4.6 points a year in 2025-26 [1.3, 8.7].

**What to do, in order**

1. **Stop using the label** to switch size, stops or strategy. The docs' own size tables contradict each other (`docs/USAGE.md:289-290`). Keep one caution: no naked short premium in "elevated" or "extreme".
2. **Set contracts from money at risk:** risk budget divided by stop distance, with one ATR multiple. Today the guide's wider stop cancels its size cut.
3. **Tag your own trades** with the previous close's label and VIX. Only your records can test the intraday use.
4. **Handle data gaps:** one missing TLT, GLD, UUP, HYG or VIX row would blank the score for 252 trading days, with an old date as the only sign. It has not happened in the data used here.
5. **Settle the "3-day" filter,** which switches on day two (`composite.py:212`), and show VIX and its one-year rank beside the score.
6. **Rebuild `backtest`,** which never measures predictive power, and remove the unused models.

**How sure is this?** Strong on the volatility ranking and the main code defects, weak on returns. Two years could only detect a sizing gap of about 8 points a year, and all five or so volatility episodes ended in rebounds, so a long bear market could change the sizing result. The rules date from February 2026, so 2025 was not a clean test. Daily SPY data stands in for intraday ES trading. Intraday stops and option profits could not be tested.
