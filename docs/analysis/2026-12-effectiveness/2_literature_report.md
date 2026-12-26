# Literature report: what research and practice say about the turbulence composite

This merges `notes/B1_academic.md` (academic) and `notes/B2_practice.md` (practice). Where they differ, this report replaces them (section 8).

**How to read the citations**

- **[4]**: I opened the source and found the figure.
- **[7, abstract]**: only the abstract page was read. **[29, repost]**, **[12, second-hand]**, **[34, secondary]**: seen through another document. Search-extract evidence appears only in the source table (33).
- ***Own check***: run on the frozen signal, 4,609 days, 2008-08-29 to 2026-12-24, unless stated.
- ***Inference***: our reading. No source tested this composite, so applying any paper to it is inference.

## 1. Conclusions

1. **The inputs are respectable volatility forecasters, not return forecasters.** Expect help with risk, not direction.
2. **Cutting exposure when volatility is high reliably reduces tail losses. Whether it raises Sharpe is disputed.**
3. **The claim that Mahalanobis turbulence beats VIX fails for the S&P 500 in the one test I found.** It held for a currency carry trade.
4. **Professionals size from a volatility forecast, with a cap and a no-trade buffer.** Regime scores are a mild overlay or a monitor.
5. **The largest departures are in how the score is built and used, not in the choice of inputs.** It discards the volatility level, gives a quarter of its weight to a noisy one-day reading, and feeds stops that can undo the size cut.
6. **The bar is VIX alone, then recent realized volatility plus VIX.** The literature gives no reason to assume the composite clears it.

## 2. What the evidence supports

**Forecasting volatility.** The most consistent of 31 models on 1990-2010 data combined VIX² with realized variance over a day, a week and a month (HAR): out-of-sample R² 0.555, against 0.357 for raw VIX² [1]. A review of 93 studies ranks implied volatility first [3, abstract]. Raw implied volatility is biased, though: for the S&P 500 at 22 days it was the worst of five models, and the best once corrected for its risk premium [2].

**Reducing tails.** Man Group's study of US equities, 1927-2017, compares both versions at 10% volatility [4]:

| | Unscaled | Volatility-scaled (10- to 90-day half-life) |
|---|---|---|
| Net Sharpe | 0.40 | 0.48 to 0.51 |
| Average of worst 1% of months | -11.4% | -8.3% to -10.1% |
| Average of best 1% of months | 11.8% | 7.3% to 7.7% |

Good months shrink too. There was no Sharpe gain in 1957-1987, and almost none in bonds, currencies or commodities [4].

**Switching on regimes.** The pattern is less risk for little or no extra return.

- S&P 500, 1990-2023, hidden Markov model: maximum drawdown -28.9% against -55.2%, return 8.5% against 10.2%, Sharpe 0.54 against 0.48 [9].
- Five indices: volatility down 41% on average, S&P 500 excess return only 0.185% a year [10].

**Turbulence has content.** It persists for weeks [11]. It improved volatility forecasts in most of seven markets, including the US [14]. Among 17 systemic-risk measures it was the best long-sample predictor of bad US industrial output, but it had no value in the UK or EU [15].

## 3. What it contradicts or leaves unproven

**Higher returns.** The headline result is a 25% higher Sharpe for the market [6]. In the broadest retest, 53 of 103 strategies improved and 50 did not. For the market, the version an investor could have run in real time earned 0.42 against 0.46 unmanaged [5]. Another study finds the market gain survives costs, but only in high-sentiment periods [7, abstract].

**Mahalanobis against VIX.** The original paper scaled a G-10 carry trade. The information ratio was 0.92 with turbulence, 0.50 with VIX and 0.51 unscaled [11]. An S&P 500 test (337 months, 1991-2019) points the other way [12, second-hand]:

| Rule | Buy and hold | Mahalanobis, 10 / 30 portfolios | VIX |
|---|---|---|---|
| Exit in the top fifth | 0.60 | 0.61 / 0.54 | 0.55 |
| Five-step exposure | 0.60 | 0.51 / 0.52 | 0.64 |
| Five-step with leverage | 0.60 | 0.55 / 0.54 | 0.62 |

*Sharpe ratios.* Mahalanobis beat VIX in one of six comparisons, and VIX had the smaller maximum drawdown in all six. The test used US industry portfolios, not our five ETFs, and I saw no significance test or cost treatment. A third index, proposed by the study's authors, did best.

**"Correlation breakdown" as the driver.** After the 20% most extreme US days, unusual correlations raised next-day turbulence only from 2.1 to 2.6 (t = 1.54). The gap was 0.1 over the next four days. Those extreme days were followed by *above-average* returns, 16.2% annualized against 7.2% [16]. C2 sees the same pattern after the project's extreme days in 2025-26.

**VIX/VIX3M as a sell signal.** In 2010-2017, backwardation was followed by *higher* S&P 500 returns, with adjusted R² of 0.01-0.035 [18]. The curve does help forecast volatility [19, abstract] and returns on variance trades [20, abstract]. It suits risk and short-volatility decisions, not direction (*inference*).

## 4. How professionals do it

| Who | Volatility estimate | Exposure rule | Friction control |
|---|---|---|---|
| MSCI Risk Control indexes [26] | Higher of 20- and 60-day realized | Target / estimate, capped at 150% | Trade only if leverage changes by more than 5%; two-day lag |
| Man Group study [4] | Exponentially weighted, 10- to 90-day half-life | Target / estimate | Turnover 4.7 a year at 10 days, 0.6 at 90 |
| Carver's open-source system [28] | 35-day exponential span, 70/30 with a 10-year average | Target / estimate | 10% buffer |
| Citadel's vol-target model [29, repost] | Not stated | 10% target; cut from 96% on 15 October 2026 to 35% | Projected only 38% by 4 December |

**Regime information comes second.**

- **Two Sigma** says of its four-regime model: "this model is not predictive" [25]. That describes one model, not all regime models.
- **Carver** tested volatility buckets, then rejected them for a smooth multiplier on top of normal volatility sizing. One trend rule (16/64) went from Sharpe 1.01 to 1.07. All seven rules improved by 0.04-0.09, four of them significantly at 5% [27]. This is the best practitioner support for a percentile overlay, but for diversified futures, not long ES.
- **Stress indices** standardize against long histories and weight inputs by how they move together [30][31].

**Discrete steps are not unheard of.** Both turbulence trading tests above used five exposure steps, on turbulence averaged over 30 or 60 days and ranked over three or five years [11][12, second-hand]. Acting only at volatility extremes also did better than constant targeting [8, abstract].

## 5. Where this project departs

| # | This project | Research or practice | Why it matters (*own check* unless cited) |
|---|---|---|---|
| 1 | Ranks inputs over one year (`composite.py:296`, `361-367`), losing the level | Volatility level, or ranks over 5 years [32], 10 years or more [27], or all history [30] | On 225 of 813 days with VIX at 25 or more, the label was low or normal (112 of them in 2009). On 66 of 451 extreme days VIX was below 20 |
| 2 | Ranks a single day's turbulence (`composite.py:364`) at 25% weight | 30-day average, ranked over three years [11] | Day-to-day autocorrelation is 0.30, against 0.90-0.99 for the other inputs. It drives 78% of the variance in daily score changes but 19% of the score's level |
| 3 | Label-based size bands, never above 100% | Volatility target with a buffer | One reading of the bands (100/100/62.5/50%) turns over 4.4 times a year. A 20-day volatility target does 4.0 without a buffer and 2.0 with one, so the buffer saves the turnover, not continuity |
| 4 | Four volatility inputs with 75% of the weight | Weights allow for co-movement [30][31] | Their rank correlations are 0.47-0.75. Turbulence is the only distinct input (0.23-0.28), and also the noisiest |
| 5 | Garman-Klass on the cash session (`tier1.py:138-142`) | ES trades nearly around the clock | Overnight moves are 37% of SPY variance since 2006. The estimator reads 15.6% against 19.3% close to close |
| 6 | GARCH fitted on 252 days, from as few as 100 (`cli_compute.py:246`) | At least 500 [22, abstract] | Biased estimates are more likely. Failed fits are not the problem here: A2 found that every fit converged |
| 7 | ATR multiple rises from 1.0 to 2.0 with the regime (`docs/USAGE.md:287-290`) | A fixed multiple, with size cut in proportion [34, secondary] | ATR has already risen, so volatility is counted twice |

**The stop table can cancel the size cut.** In the guide's own examples, a normal day risks 2 contracts x 4 points (`docs/USAGE.md:473-475`). An elevated day risks 1 contract x 8 points (`docs/USAGE.md:497-499`). That is 8 contract-points both times, although `docs/TURBULENCE.md:144` says to cut risk per trade by 25-50%. The persistence filter also differs from its documentation; see the code audit.

## 6. Documentation claims that fail or need limits

| Claim | Verdict | Correction |
|---|---|---|
| Mahalanobis "outperforms VIX alone" (`TURBULENCE.md:185`) | **Fails as a general claim** | True for one currency carry backtest [11]; contradicted for the S&P 500 [12, second-hand] |
| "Research consistently shows" regime-aware sizing outperforms (`TURBULENCE.md:3`) | **Fails as worded** | Lower risk is consistent; outperformance is not [5][9][10] |
| 90% of VIX spikes above 30 "resolve within 3 months" (`TURBULENCE.md:146`, `USAGE.md:212`, `README.md:274`) | **No source found; depends on the definition** | See below |
| Two Sigma's regimes include "Recovery" (`TURBULENCE.md:118`) | **Wrong** | Crisis, Steady State, **Inflation**, Walking on Ice [25] |
| Garman-Klass is "8x more efficient" and best for ES (`TURBULENCE.md:13`, `USAGE.md:68,134`) | **Overstated** | 7.4 times, in theory, with no overnight gaps [21] |
| Regime switching "dominates" static allocation (`TURBULENCE.md:181`) | **Partly supported** | Sharpe 1.07 against 0.90 in one global sample, 1985-2000 [24]. The 2002 paper calls the cost of ignoring regimes small for all-equity portfolios [23] |
| "Regime Switches in Interest Rates" (`USAGE.md:716`) | **Wrong paper** | "International Asset Allocation With Regime Shifts" [23] |
| VIX changes are a turbulence input (`TURBULENCE.md:84`) | **Not in the code** | Five ETFs only (`cli_compute.py:252`) |

Two claims hold as reported: returns are lower in turbulent periods [11], and absorption-ratio spikes preceded the worst months of 1998-2010 [17]. The first is not a forecast. The second had false positives, and the ratio is not in the composite.

**The 90% claim on our data** (22 episodes, 2006-2026, `scripts/B1_vix90.py`): within 63 trading days, VIX closed below 30 at least once in 95% of episodes. It stayed below for 21 days in 86%, and returned below 20 in 64% (95% interval 43-80%). After September 2008 it first rose to 2.55 times its starting level. That does not justify selling premium by itself.

## 7. What to change first

The order is our judgement. Items 1 and 2 rest on the strongest evidence; item 3 rests on the guide's own arithmetic.

1. **Set the bar.** Keep the composite only if it beats VIX alone, and HAR plus VIX, out of sample. Compare trading results at equal average exposure (see C1 and C2).
2. **Size from a volatility forecast**, with a cap and a buffer of about 10%. Use the composite as a mild overlay, if at all.
3. **Fix the stop table.** Use one ATR multiple and let size absorb volatility, or state the intended risk per trade and derive contracts from it.
4. **Correct the documentation claims** in section 6.
5. **Smooth turbulence before ranking it.** A 5-day half-life cuts raw label changes from 76 to 33 a year (*own check*). It adds delay and is not shown to improve results: the S&P 500 test in section 3 already used a 60-day average.
6. **Restore the volatility level**, for example by mapping the inputs to forecast volatility using past data only.
7. **Add the overnight term** to Garman-Klass, which brings it to 19.5% against 19.3% close to close.

Do not start by tuning the five weights: simple weights are hard to beat, and tuning invites overfitting (*inference* from the forecast-combination studies in B1).

## 8. Checks and corrections

**Spot checks of B2.** All five requested figures match what I opened.

- **Two Sigma** "not predictive": exact words, in the PDF.
- **MSCI** 150% cap: confirmed. **Man** 0.40 to 0.48-0.51: confirmed in Exhibit 5.
- **Carver** 1.01 to 1.07: confirmed, but for one trading rule, not a "system Sharpe".
- **Citadel** 96% to 35%, then 38%: confirmed only in a broker's repost, because the original was blocked. SPY's 20-day volatility rose from 9.6% to 22.3% between 15 October and 9 November, which makes such a cut plausible.

**Changes to B1**

- "Real-time tests are mostly unfavourable" leaned on a paper I could not open (Liu, Tang and Zhou). Its figures are dropped, and the point now reads "disputed", resting on [5].
- "No equity-index test" of Mahalanobis against VIX is out of date. I found one, and it goes against the claim.

**Changes to B2**

- **Discrete sizing** is no longer the top departure. Research uses steps too, and the turnover comparison set a buffered rule against unbuffered labels.
- **"Only inversion carries information"** holds for direction only (section 3).
- **Crisis timing.** The table showed four episodes, but B2's script also covers March and November 2026. In five of six, "extreme" came before half the fall, though in April 2025 it lapsed for two days. In March 2026 it came at -6.5% of an -8.9% fall. Exits were 3.8% to 26.9% above the low. Hindsight chose the episodes and false alarms are not counted, so this is not evidence of skill.
- **"High VIX is not the same as rich premium"** compared VIX near 24 with *past* volatility of 33%. Volatility over the next 19 sessions was 20.6%, below the VIX of 23.8. The caution is fair; the example does not show it.
- **"One eighth of the contracts"** assumes size is set by stop distance. The guide sets contracts directly, which leads to the problem in section 5.

## 9. Open gaps

- **No outside test** of this composite, of one-year percentiles against levels, or of regime labels for setting stops or choosing between bounce and breakout trades.
- **The S&P 500 turbulence test is second-hand.** The original [13, abstract] should be read in full.
- **Little evidence after 2020.** Most academic samples end before then, and 2025-26 has only a handful of large episodes.
- **Not checked by either note:** the Hamilton (1989), Akioyamen et al. (2021) and 2025 ensemble references at `TURBULENCE.md:181`.
- **Left out because not rechecked:** B2's remaining sources (BIS, ECB stability review, AQR, Nomura, QuantConnect and others).
- **Interested authors:** Man, MSCI, Citadel, State Street [11][16][17] and Two Sigma sell or trade related products.

## Sources

"Full" means the full text was available and I read the relevant sections. "Draft" means a working-paper version, whose figures may differ from print.

| # | Source | Status |
|---|---|---|
| 1 | [Bekaert & Hoerova (2014), J. Econometrics](https://business.columbia.edu/sites/default/files-efs/citation_file_upload/The%20VIX%2C%20the%20variance%20premium%20and%20stock%20market%20volatility.pdf) | Full |
| 2 | [Kourtis, Markellos & Symeonidis, implied, realized and GARCH forecasts](https://repository.essex.ac.uk/26581/1/An%20International%20Comparison%20of%20Implied%2C%20Realized%20and%20GARCH%20Volatility%20Forecasts.pdf) | Full |
| 3 | [Poon & Granger (2005), FAJ](https://econpapers.repec.org/RePEc:taf:ufajxx:v:61:y:2005:i:1:p:45-56) | **Abstract only** |
| 4 | [Harvey et al. (2018), The Impact of Volatility Targeting, JPM](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf) | Full |
| 5 | [Cederburg, O'Doherty, Wang & Yan (2020), JFE](https://www.lehigh.edu/~xuy219/research/COWY.pdf) | Full |
| 6 | [Moreira & Muir (2017), J. Finance](https://law.yale.edu/sites/default/files/area/workshop/leo/leo17_moreira.pdf) | Full, 2016 draft |
| 7 | [Barroso & Detzel (2021), JFE](https://econpapers.repec.org/RePEc:eee:jfinec:v:140:y:2021:i:3:p:744-767) | **Abstract only** |
| 8 | [Bongaerts, Kang & van Dijk (2020), FAJ](https://econpapers.repec.org/RePEc:taf:ufajxx:v:76:y:2020:i:4:p:54-71) | **Abstract only** |
| 9 | [Shu, Yu & Mulvey (2024)](https://arxiv.org/pdf/2402.05272) | Full; their own jump model did better than the HMM |
| 10 | [Bulla et al. (2010)](https://mpra.ub.uni-muenchen.de/21154/1/MPRA_paper_21154.pdf) | Full |
| 11 | [Kritzman & Li (2010), FAJ](https://www.top1000funds.com/wp-content/uploads/2010/11/FAJskulls.pdf) | Full |
| 12 | [Ruiz-Ortiz et al. (2023), arXiv 2203.05603, Table 1](https://arxiv.org/pdf/2203.05603) | Full, but **second-hand**: its table reports results from [13] |
| 13 | [Baitinger & Flegel (2021), The Better Turbulence Index?](https://ideas.repec.org/a/kap/fmktpm/v35y2021i3d10.1007_s11408-020-00377-x.html) | **Abstract only** |
| 14 | [Salisu, Demirer & Gupta (2022)](https://repository.up.ac.za/bitstream/handle/2263/84116/Salisu_Financial_2022.pdf?sequence=1) | Full |
| 15 | [Giglio, Kelly & Pruitt (2016), JFE](https://aeaweb.org/conference/2014/retrieve.php?pdfid=195) | Full, 2013 draft; turbulence built from financial stocks |
| 16 | [Kinlaw & Turkington (2014), J. Asset Management](https://d-nb.info/1088844413/34) | Full |
| 17 | [Kritzman, Li, Page & Rigobon (2011), JPM](https://web.mit.edu/finlunch/Fall10/PCASystemicRisk.pdf) | Full, MIT version |
| 18 | [Fassas & Hourvouliades (2019), JRFM](https://mdpi.com/1911-8074/12/3/113) | Full |
| 19 | [Wang, Chang, Yen & Hung (2019), J. Futures Markets](https://law-journals-books.vlex.com/vid/volatility-information-implied-in-855598696) | **Abstract and introduction only** |
| 20 | [Johnson (2017), JFQA](https://econpapers.repec.org/RePEc:cup:jfinqa:v:52:y:2017:i:06:p:2461-2490_00) | **Abstract only** |
| 21 | [Meilijson, Garman-Klass revisited](https://arxiv.org/pdf/0807.3492) | Full; the 1980 original was not opened |
| 22 | [Hwang & Valls Pereira (2006), European J. Finance](https://econpapers.repec.org/RePEc:taf:eurjfi:v:12:y:2006:i:6-7:p:473-494) | **Abstract only** |
| 23 | [Ang & Bekaert (2002), RFS](https://business.columbia.edu/sites/default/files-efs/imce-uploads/gbekaert/papers/international%20assel%20allocation.pdf) | Full |
| 24 | [Ang & Bekaert (2004), FAJ](https://business.columbia.edu/sites/default/files-efs/imce-uploads/gbekaert/papers/inquire.pdf) | Full, 2002 draft |
| 25 | [Botte & Bao, Two Sigma (2021)](https://www.twosigma.com/wp-content/uploads/2021/10/Machine-Learning-Approach-to-Regime-Modeling_.pdf) | Full |
| 26 | [MSCI Risk Control Indexes Methodology (Sep 2022)](https://www.msci.com/eqb/methodology/meth_docs/MSCI_Risk_Control_Indexes_Methodology_Sept2022.pdf) | Full; a later version exists |
| 27 | [Carver, trading behaviour and volatility regimes (Mar 2021)](https://qoppac.blogspot.com/2021/03/does-it-make-sense-to-change-your.html) | Full |
| 28 | [Carver, pysystemtrade defaults.yaml](https://raw.githubusercontent.com/robcarver17/pysystemtrade/develop/sysdata/config/defaults.yaml) | Full |
| 29 | [Citadel Securities note, reposted by Tickmill (Dec 2026)](https://www.tickmill.com/blog/institutional-insights-citadel-december-technical-are-healing) | **Repost only** |
| 30 | [Hollo, Kremer & Lo Duca (2012), CISS, ECB](https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp1426.pdf) | Full, method sections |
| 31 | [OFR Financial Stress Index (2017)](https://www.financialresearch.gov/working-papers/files/OFRwp-17-04_The-OFR-Financial-Stress-Index.pdf) | Full, method sections |
| 32 | [James (2026), CFA Institute blog](https://rpc.cfainstitute.org/blogs/enterprising-investor/2026/vix-policy-uncertainty-risk-signal) | Full |
| 33 | [S&P Risk Control 2.0](https://spglobal.com/spdji/zh/documents/methodologies/methodology-sp-risk-control-2-indices.pdf): target / higher of two weighted volatilities, as MSCI does | **Search extract only** (B2); supports no conclusion here |
| 34 | [7 Circles summary of Carver, Leveraged Trading](https://the7circles.uk/?p=27861) | **Secondary summary, read by B2 only** |

Own checks: `scripts/B1_vix90.py`, `scripts/B2_check.py` and `scripts/B2_check2.py` (all rerun for this report). The unbuffered-label, November 2026 and correlation checks are in `scripts/B1_merge.py`.
