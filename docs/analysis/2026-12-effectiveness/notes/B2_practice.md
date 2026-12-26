# B2 - How quants and practitioners use volatility and regime information

Scope: practice, not academic evidence (that is B1). "[n]" refers to the source table at the end, which says what I actually opened. "Own check" means I ran it on the frozen signal (4,609 days, 2008-08-29 to 2026-12-24). Statements marked *Inference* are my reading.

## 1. Conclusions

1. **Practice sizes on a volatility forecast, continuously.** The sizing rules I could open (MSCI, Man, Carver) scale exposure as target volatility divided by estimated volatility, often with a cap or a small no-trade buffer. None steps between labels.
2. **Regime information is used as a modest second layer, for stress tests, or as a dashboard.** Two Sigma says of its own four-regime model: "this model is not predictive" [6].
3. **The project's ingredients are standard; the way they are combined is not.** The main departures are discrete sizing, a 1-year percentile in place of a volatility level, and an unsmoothed one-day turbulence reading with a 25% weight.
4. **That one-day reading causes most of the label noise.** It accounts for 78% of the variance of daily changes in the score, against 19% of the variance of its level (own check).
5. **Two documented rules differ from the code or from practice.** The "3-day" filter confirms after two days. The stop table widens the ATR multiple when ATR has already widened.
6. **2025 and 2026 were hard years for any slow de-risking rule**: fast spikes, then fast rebounds.

## 2. What practitioners do

| Who | Volatility input | Rule | Trading friction control |
|---|---|---|---|
| MSCI Risk Control indexes [1] | Higher of 20-day and 60-day realised vol | Target vol / vol, capped at 150% | Vol from two days earlier; trade only if leverage changes by more than 5% |
| S&P Risk Control 2.0 [2] | Higher of two EWMAs, decay 0.94 and 0.97 (half-lives of about 11 and 23 days, my arithmetic) | Target vol / vol | Not seen |
| Man / Harvey et al. [3] | EWMA, half-lives of 10 to 90 days tested | Target vol / vol | Turnover 4.7x a year at 10 days, 2.4x at 20, 0.6x at 90 |
| Carver, pysystemtrade [4] | EWMA span 35 days (half-life about 12) blended 70/30 with a 10-year average | Target vol / vol | 10% position buffer |
| MSCI Barra USE4 risk model [5] | 84-day volatility half-life, then a volatility-regime multiplier with a 42-day half-life | Continuous multiplier, about 0.7 to 1.45 in 2008-09 | n/a |

Three patterns matter here:

- **Cut fast, re-risk slowly.** Taking the higher of a short and a long estimate does this by design. Its price is missed rebounds.
- **The estimator matters less than having one.** For US equities 1927-2017, Sharpe rose from 0.40 unscaled to 0.48-0.51 for every half-life from 10 to 90 days. The mean loss in the worst 1% of one-month periods fell from -11.4% to between -8.3% and -10.1% [3]. The authors manage or advise volatility-targeted money, and the gain did not extend to bonds, currencies or commodities.
- **It is not a free lunch.** Bongaerts, Kang and van Dijk report that conventional targeting "fails to consistently improve performance in global equity markets" and can deepen drawdowns. Acting only in volatility extremes worked better, with less turnover [7, abstract only].

**Discrete buckets appear mostly in research.** Carver [8] is the most relevant example. He divides current vol by its 10-year average and splits it into quantile buckets, for futures trend and carry rules. After costs, a 16/64 trend rule had a Sharpe of 0.48 in low vol, 0.38 in medium and 0.04 in high. He then did *not* trade the buckets. He used a smooth multiplier, 2 - 1.5 x quantile, with 10-day smoothing, on top of normal volatility sizing. The gain was small: system Sharpe 1.01 to 1.07 for that rule. This is the best practitioner support I found for a percentile overlay. It covers diversified futures, not long ES.

**Stress indices are monitors, and use long reference windows.**

- The ECB's CISS ranks each input against an expanding history, then weights by time-varying cross-correlation, so stress counts more when it is widespread [9].
- The OFR index standardises 33 inputs against all data to date and lets a factor model set the weights [10].
- The St. Louis Fed index uses 18 weekly series, with zero as normal [11].
- State Street markets its turbulence indices as a complement to volatility measures. It argues that turbulence persists, so exposure can be scaled to it [12].

## 3. VIX/VIX3M

- **The usual line is 1.0**, used mainly to decide whether to hold short-volatility positions. A 2016-2026 replication of a published strategy pairs VIX vs VIX3M with "VIX minus recent realised vol". It reports a Sharpe of 0.73 against 0.58 for SPY [13]. Much of that may be equity beta, because idle capital sits in SPY.
- **Only inversion carries information.** For the VIX futures curve in 2010-2017, contango did not predict S&P 500 returns. Inversion predicted *higher* later returns, with R-squared of only 1-4% [14]. Cboe also says backwardation is not a reliable sign of a falling market [15].
- **So the ratio suits risk and short-vol decisions, not direction** (*inference*).
- **High VIX is not the same as rich premium.** On 30 November 2026 Cboe put one-month realised S&P vol at 33% with VIX near 24 [16]. Its PutWrite index lost 2.8% that month, against 3.1% for the S&P 500 [17]. "High vol: sell premium" (`docs/TURBULENCE.md:146`) omits this check.

## 4. Stops

Practitioner convention is a **fixed multiple of current volatility**, with size cut in proportion, so money at risk stays constant.

- Carver's starter system trails at 0.5 x annual volatility. Capital at risk is the risk target times that fraction [18, secondary summary].
- The Turtle rules used a 2N stop, N being a 20-day ATR, with size set from N [19, search snippets only].

`docs/USAGE.md:287-290` instead raises the multiple from 1.0x to 1.5x to 2.0x ATR as the regime worsens. ATR has already risen by then. *Inference:* if ATR doubles and the label is extreme, the stop is four times as wide in points. At half risk, that means one eighth of the contracts.

## 5. Known failure modes

| Episode | What happened | Project label (own check, SPY) |
|---|---|---|
| Feb 2018 | VIX up 20 points in a day, amplified by volatility products rebalancing near the close [20] | Extreme on 2 Feb, 3.9% below the high; the low was 10.1% below. Left extreme 7.4% off the low |
| Mar 2020 | ECB model: a risk-parity rule would have sold assets worth nearly 225% of capital [21] | Extreme on 24 Feb at -4.7%; low -33.7%. Left extreme 26.9% off the low |
| Aug 2024 | Largest one-day VIX rise on record, partly caused by wide option quotes rather than trades [22]. Trend index lost 4.2% in 10 days [23] | Extreme on 1 Aug at -3.9%; low -8.4%. Left 6.9% off the low |
| Apr 2025 | VIX peaked at 60.1 intraday in five days and was back to its start 14 days later [24] | Dropped *out* of extreme on 2 Apr. Back on 4 Apr, after falls of 4.9% and 5.9%. Left 11.0% off the low |

- **Favourable to the project:** in three of the four episodes "extreme" came before most of the fall.
- **Unfavourable:** exits came 7-27% off the low every time.
- **Crowding is disputed.** AQR, an interested party, put risk parity's equity holdings at about $70 billion in 2018 and called its selling minor [25]. The ECB cites up to $2 trillion in volatility strategies of all kinds, and calls the market effect hard to quantify [21].

## 6. Reading results for 2025 and 2026

Levels below are from the frozen data and match [26] where both give a figure.

| | 2025 | 2026 |
|---|---|---|
| SPY realised vol | 19.3% | 16.0% |
| VIX average / highest close | 19.0 / 52.3 (8 Apr) | 18.7 / 35.9 (20 Nov) |
| Days with VIX at or above VIX3M | 29 | 21 |
| Label changes | 29 | 39 |

- **April 2025** was a policy shock and a policy reversal. The BIS says the S&P 500 recovered its early-April losses by month end [27]. A trailing rule can only be late in that pattern.
- **October 2025** (highest VIX close 25.3) and **November 2025** (26.4) were moderate. The project labelled both elevated, not extreme.
- **March 2026** was an oil and rates shock tied to the Middle East conflict [26, 28]. It built slowly, and VIX peaked at only 31.1. Nomura estimated $108 billion of systematic selling from the start of March to early April [28].
- **November 2026** was a tech-led equity selloff, in which the S&P 500 fell nearly 9% and then rose 7% in the last week [17]. Citadel's 10% vol-target model cut equity from 96% on 15 October to 35%, including 47.5 points in five sessions. It was projected to be back to only 38% by 4 December [29, repost]. **So at least one professional rule was slow to re-risk too.**
- **December 2026:** the raw score was extreme on 10 and 14 December, but the label turned extreme only on 15 December, the closing low. It left on 21 December, 6.6% higher.
- **It was equity stress, not systemic stress.** The St. Louis Fed index was -0.24 (below-average stress) for the week ending 18 December 2026 [11], while the project read "extreme" on 15-18 December.

*Inference:* two years contain about four independent large episodes, so conclusions drawn from them alone are weak.

## 7. The project against standard practice

**In line with practice**

- VIX, VIX/VIX3M, range-based volatility, GJR-GARCH and Mahalanobis turbulence are all recognised inputs.
- Rolling, backward-looking windows; no smoothing with future data.
- Ranking inputs before averaging resembles the CISS.
- Cutting risk when volatility is high.

**Departures, most important first**

| # | Project | Practice | Why it matters (own check unless cited) |
|---|---|---|---|
| 1 | Four labels map to size bands | Continuous sizing with a buffer | One reading of the docs (100/100/62.5/50%) trades 4.4x a year. A 20-day EWMA target with a 10% buffer trades 2.0x with a similar number of changes (14 vs 16 a year) |
| 2 | One-day turbulence percentile, 25% weight, unsmoothed | Smooth noisy inputs | Lag-1 autocorrelation is 0.30, against 0.90-0.99 for the other four. Smoothing it (5-day half-life) cuts raw label changes from 76 to 33 a year, and filtered ones from 27 to 20 |
| 3 | 1-year percentile (`composite.py:296`) | Vol level, or ranks over 5 years [30], 10 years [8] or all history [9] | The label is not a risk level. On 225 of 813 days with VIX at 25 or more the label was low or normal (112 of them in 2009, none in 2025-26). On 66 of 451 extreme days VIX was below 20 |
| 4 | Fixed thresholds plus a day counter (`composite.py:51`) | Deadband, buffer or switching penalty [31] | The design doc recommends hysteresis (`TURBULENCE.md:136`), but the code has none. A +/-0.10 deadband alone gives 16 changes a year, against 27 now |
| 5 | Three of five inputs measure much the same thing | Weights reflect co-movement [9, 10] | VIX, Garman-Klass and GARCH percentiles have rank correlations of 0.67-0.75, and carry 60% of the weight |
| 6 | One score for size, stops and options | Separate signals per decision | VIX/VIX3M has only 15% weight, so inversion cannot drive a short-vol decision |
| 7 | Garman-Klass on SPY cash hours | Include overnight gaps for a 23-hour future | Overnight moves are 40% of SPY variance since 2009. On 1 Dec 2026 Garman-Klass read 16.0% against 26.7% close-to-close (both 30-day). Ranking hides most of this bias, but not when gaps dominate |

**The filter confirms in two days, not three.** `composite.py:212` starts the counter at 1, so the second consecutive differing day reaches the threshold of 3. I confirmed this by calling the function. The two days need not agree with each other, only differ from the current label. README line 30 and CLAUDE.md both say three.

**What a professional would change first**

1. Set contracts from a volatility forecast (EWMA with a 10-30 day half-life, VIX, or the higher of the two), with a cap and a buffer of about 10%.
2. Demote the composite to a mild, smooth multiplier, or use it only at extremes, and keep it only if it beats VIX alone after costs. (C1 and C2 test this.)
3. Smooth the turbulence input before ranking it.
4. Replace the day counter with a deadband, or fix the counter and the documentation.
5. Use one ATR multiple for stops and let size absorb volatility.
6. Give short-vol decisions their own rule: VIX vs VIX3M, plus implied minus forecast realised vol.

Items 3 and 4 reduce noise. I did not test whether they improve forecasts or returns, and smoothing adds delay.

## 8. Claims in the docs that did not check out

- **Two Sigma's regimes** are Crisis, Steady State, Inflation and Walking on Ice [6]. `docs/TURBULENCE.md:118` lists "Recovery" instead of Inflation.
- **Turbulence inputs:** the doc includes VIX changes (line 84). The code uses five ETFs only (`cli_compute.py:252`).
- **Probabilistic sizing** from an HMM is recommended (line 140), but `compute` never runs an HMM.

## 9. Limits

- **Blocked sites:** S&P, Citadel, Alpha Architect and Macrosynergy refused automated access, and QuantStart did not resolve. I use S&P only through search extracts and Citadel only through a broker's repost. The other three support no claim here.
- **Not found:** Sinclair's own views on VIX term structure; BlackRock material; a sourced estimate of vol-control selling in April 2025; any practitioner test of 1-year percentile against level.
- **Rejected:** a blog claim that VIX peaked at 42.3 on 10 November 2026. The frozen data show a close of 19.5 that day.
- **Bias:** many of these sources sell volatility-managed products or trade them.

## Sources

Grades: A = primary methodology or full paper read; B = reputable, or author shows data; C = secondary, repost or abstract only; D = search snippets only.

| # | Source | Date | Opened | Grade |
|---|---|---|---|---|
| 1 | [MSCI Risk Control Indexes Methodology](https://www.msci.com/eqb/methodology/meth_docs/MSCI_Risk_Control_Indexes_Methodology_Sept2022.pdf) | Sep 2022 (a later version exists) | PDF, relevant sections | A |
| 2 | [S&P Risk Control 2.0 Methodology](https://spglobal.com/spdji/zh/documents/methodologies/methodology-sp-risk-control-2-indices.pdf) | n/a | Search extract only | D |
| 3 | [Harvey et al., The Impact of Volatility Targeting, JPM](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf) | Fall 2018 | PDF: equity results, Exhibit 5, conclusion | A |
| 4 | [Carver, pysystemtrade defaults.yaml](https://raw.githubusercontent.com/robcarver17/pysystemtrade/develop/sysdata/config/defaults.yaml) | Accessed Dec 2026 | File | A |
| 5 | [MSCI Barra USE4 Methodology Notes](https://www.top1000funds.com/wp-content/uploads/2011/09/USE4_Methodology_Notes_August_2011.pdf) | Aug 2011 | PDF: Table 4.1, section 4.3 | A |
| 6 | [Two Sigma, A Machine Learning Approach to Regime Modeling](https://www.twosigma.com/articles/a-machine-learning-approach-to-regime-modeling) | Oct 2021 | Article and PDF | A |
| 7 | [Bongaerts, Kang, van Dijk, Conditional Volatility Targeting, FAJ](https://rpc.cfainstitute.org/research/financial-analysts-journal/2020/0015198x-2020-1790853) | 2020 | Abstract | C |
| 8 | [Carver, does it make sense to change your trading behaviour (vol regimes)](https://qoppac.blogspot.com/2021/03/does-it-make-sense-to-change-your.html) | Mar 2021 | Post | B |
| 9 | [Hollo, Kremer, Lo Duca, CISS, ECB WP 1426](https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp1426.pdf) | 2012 | PDF: method sections | A |
| 10 | [OFR Financial Stress Index, WP 17-04](https://www.financialresearch.gov/working-papers/files/OFRwp-17-04_The-OFR-Financial-Stress-Index.pdf) | 2017 | PDF: method sections | A |
| 11 | [St. Louis Fed STLFSI4 on FRED](https://fred.stlouisfed.org/series/STLFSI4) | Updated 23 Dec 2026 | Series page | A |
| 12 | [Global Finance on State Street's turbulence indices](https://gfmag.com/news/turbulence-indices-provide-risk-insight/) | Sep 2010 | Article; marketing in tone | C |
| 13 | [QuantConnect replication of Zarattini, Mele, Aziz](https://www.quantconnect.com/research/21143/harvesting-the-volatility-risk-premium-with-a-dual-vix-signal/p1) | Backtest to Jul 2026 | Post; no drawdown given | C |
| 14 | [Fassas, Hourvouliades, VIX futures as a market timing indicator, JRFM](https://mdpi.com/1911-8074/12/3/113) | 2019 | Article | B |
| 15 | [Cboe, Is VIX Backwardation Necessarily a Sign of a Future Down Market?](https://www.cboe.com/insights/posts/inside-volatility-trading-is-vix-backwardation-necessarily-a-sign-of-a-future-down-market) | Jul 2022 | Post; chart not readable | B |
| 16 | [Cboe, Week of 11/30/2026](https://www.cboe.com/insights/posts/week-of-11-30-2026-vix-falls-but-the-options-market-isnt-buying-the-rebound) | 30 Nov 2026 | Post | B |
| 17 | [Cboe, Index Insights November 2026](https://www.cboe.com/insights/posts/index-insights-november-2026) | Dec 2026 | Post | B |
| 18 | [7 Circles summary of Carver, Leveraged Trading](https://the7circles.uk/?p=27861) | n/a | Post; not the book | C |
| 19 | Turtle rules, e.g. [Bitsgap summary](https://bitsgap.com/academy/strategies/turtle-trading) | n/a | Search extract only | D |
| 20 | [BIS Quarterly Review, 5 February 2018](https://www.bis.org/publ/qtrpdf/r_qt1803t.htm) | Mar 2018 | Box | A |
| 21 | [ECB Financial Stability Review box, volatility targeting](https://www.ecb.europa.eu/press/financial-stability-publications/fsr/focus/2020/html/ecb.fsrbox202005_02~f6616db9be.en.html) | May 2020 | Box; stylised model | B |
| 22 | [BIS Bulletin 95, Anatomy of the VIX spike](https://www.bis.org/publ/bisbull95.htm) | 2024 | Summary page | B |
| 23 | [Man Institute, Loading the Dice](https://www.man.com/maninstitute/trend-following-loading-the-dice) | Nov 2024 | Article; manager's own | B |
| 24 | [OptionMetrics via Investing.com](https://www.investing.com/news/stock-market-news/tariffs-turmoil-and-the-vix-how-april-2025-compares-to-past-crises-4075899) | Jun 2025 | Article | C |
| 25 | [AQR, Not Risk Parity Funds](https://www.aqr.com/insights/research/white-papers/not-risk-parity-funds) | Feb 2018 | Page; interested party | B |
| 26 | [CrossVol Research, Volatility in 2026](https://crossvolresearch.com/notes/volatility-in-2026/) | 25 Dec 2026 | Post; VIX levels match our data, causes are one author's view | C |
| 27 | [BIS Quarterly Review, recovery after the April 2025 tariff shock](https://www.bis.org/publ/qtrpdf/r_qt2509w.htm) | Sep 2025 | Box | A |
| 28 | [Reuters on volatility-linked funds](https://www.investing.com/news/stock-market-news/volatilitylinked-funds-put-march-us-stock-selling-spree-in-the-rearview-mirror-4602422) | 8 Apr 2026 | Article; Nomura estimates | B |
| 29 | [Citadel Securities note, reposted by Tickmill](https://www.tickmill.com/blog/institutional-insights-citadel-december-technical-are-healing) | Dec 2026 | Repost; original blocked | C |
| 30 | [James, VIX vs. Policy Uncertainty, CFA Institute blog](https://rpc.cfainstitute.org/blogs/enterprising-investor/2026/vix-policy-uncertainty-risk-signal) | Apr 2026 | Post | B |
| 31 | [Shu, Yu, Mulvey, statistical jump model](https://arxiv.org/abs/2402.05272) | 2024 | Abstract | C |

Own-check scripts (temporary folder): `scripts/B2_check.py`, `scripts/B2_check2.py`, `scripts/B2_check3.py`. The volatility-target comparison uses a 15% target, a 1.5x cap and a one-day lag.
