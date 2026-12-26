# B1: What the academic evidence says

Scope: published and working-paper evidence on the composite's ingredients, on trading with them, on how to weight them and on how to test them, plus a check of the research claims in `docs/TURBULENCE.md`. Practitioner evidence is in B2. No study I found tests this composite, so applying these papers to it is my inference.

## Conclusions

1. **The ingredients can forecast volatility. They are poor at forecasting returns.** Implied volatility, recent realized volatility and GARCH-type models all carry information about the next day to month of volatility. VIX alone does not predict S&P 500 returns [2][5].
2. **The best-supported benefit is smaller tails and steadier risk, not higher returns.** For S&P 500 futures (1988-2017), volatility scaling cut the average of the worst 1% of one-month returns from -11.2% to between -7.8% and -9.6%, with both versions set to 10% volatility [9]. Whether it raises Sharpe is disputed, and real-time tests are mostly unfavourable [11][13].
3. **The benchmark to beat is simple:** past realized volatility over a day, a week and a month (the HAR model) plus VIX. If the composite does not beat that, or plain VIX, its complexity is not earning anything.
4. **"Mahalanobis outperforms VIX" rests on one currency-carry backtest.** I opened no equity-index test that supports it; one paper with a relevant comparison could not be opened (section 6).
5. **Fixed weights are defensible, but averaging percentile ranks is not what the literature tested.** Studies combine forecasts in the same units; ranks discard the level of volatility.
6. **Four of the documents' claims need correcting** (section 5).

## 1. How well each ingredient predicts

| Ingredient | Evidence for | Evidence against or limits | Reading for this algorithm |
|---|---|---|---|
| VIX level | A review of 93 studies ranks implied volatility first [1]. In 1990-2010 data, HAR plus VIX² was the most consistent of 31 models: out-of-sample R² 0.555, against 0.357 for raw VIX² [2]. | Raw implied volatility is biased. For the S&P 500 at 22 days it was the worst of five models; corrected for the risk premium it was the best [3]. Another S&P 500 study found it inferior to combined model forecasts [4]. | Useful, but needs calibration. |
| VIX term structure | Adds to VIX level in forecasting realized volatility: up to 6.02% better out of sample, metric not defined in what I read [6]. | Its shape reflects the price of variance risk rather than expected VIX changes [7]. Backwardation was followed by *higher* S&P returns in 2010-2017, adjusted R² only 0.01-0.035 [8]. | A stress gauge. Cutting longs in backwardation may cost return. |
| Garman-Klass range | In theory 7.4 times as efficient as a one-day squared return [16]. | That is measurement precision, not forecasting skill. It assumes zero drift and ignores overnight gaps. | See the check below. |
| GARCH versus HAR | GJR-type asymmetry helps for equities: GARCH(1,1) was clearly beaten by leverage models on IBM returns [17]. | GJR-GARCH was among the weaker models across 13 indices, though not significantly worse than the best for the S&P 500 at 22 days [3]. HAR did much better than short-memory models [18]. | Probably the most replaceable component. |
| Kritzman-Li turbulence | Persistent for weeks [19]. Improved volatility forecasts over a GARCH-MIDAS benchmark in most of seven markets, including the US [20]. The strongest long-sample US predictor among 17 systemic-risk measures for bad industrial-production outcomes [21]. | No predictive value in the UK or EU in the same study [21]. Neither [20] nor [21] tests it against VIX. | Has content; its value beyond VIX is unproven. |
| Absorption ratio | All of the worst 1% of months in 1998-2010 followed a one-sigma spike [22]. | The authors say a spike is "not a sufficient condition". It did not improve US volatility forecasts [20] and had negative out-of-sample R² for US output [21]. | Not in the composite. I see no case for adding it. |
| Markov / HMM regimes | A 2026 Federal Reserve paper finds Markov-switching HAR best at one day for S&P 500 volatility [23]. | At 22 days a long-memory model leads [23]. | Regimes help most at short horizons. Also not in the composite. |

**Tail risk.** One US study finds asymmetric GARCH forecasts dominate the previous day's VIX in predicting S&P 500 downside risk [24, abstract only]. That conflicts with the ranking in [1], so the answer depends on target and horizon.

**Is it correlation breakdown, not just volatility?** Kinlaw and Turkington split turbulence into a size part and a correlation part [25]. After the 20% most extreme US equity days, unusual correlations meant higher next-day turbulence (2.6 against 2.1), but the t-statistic was 1.54, and the gap fell to 0.1 over days 2-5. The extreme-size days on their own were followed by *above-average* US returns (16.2% annualized against 7.2%). The correlation effect is modest and short-lived.

**Where the code departs from the papers**
- Kritzman and Li's trading test used a **30-day average** of turbulence ranked over **three years** [19]. The code ranks a **single day's** value over 252 days (`composite.py:364`). A quarter of the composite is therefore a one-day reading, likely noisier than what was tested (inference).
- The window includes the day being scored (`tier3.py:73-74`), so a shock inflates its own baseline and is damped. This is not look-ahead.
- GARCH is fitted on 252 days, starting from 100 (`cli_compute.py:246`). Simulation work recommends at least 500 for GARCH(1,1) because of bias and convergence failures [26].
- Garman-Klass uses SPY's open-to-close session only (`tier1.py:138-142`). In our frozen data (5,277 days) it averages 15.6% annualized against 19.3% close to close, because 37% of variance is overnight. Adding the overnight term gives 19.5%. ES trades overnight, so this gap matters.

## 2. Does scaling exposure add value?

**For**
- Moreira and Muir (2017): the volatility-managed market portfolio earns 4.9% alpha and a 25% higher Sharpe [10].
- Harvey et al. (2018), S&P 500 futures, 1988-2017: Sharpe 0.50 unscaled, 0.56-0.60 scaled, net of estimated costs. Tails improved throughout; Sharpe did not improve in 1957-1987 [9].
- Bongaerts et al. (2020): adjusting **only at volatility extremes** improves Sharpe and drawdowns with low turnover [14, abstract]. This is the finding closest to a four-regime design.
- DeMiguel et al. (2024): a multifactor version gains 13% in Sharpe, out of sample and net of costs [15]. It is not a single-index result.

**Against**
- Cederburg et al. (2020): 53 of 103 strategies improve and 50 do not. For the market factor, the real-time combination earns Sharpe 0.42 against 0.46 for the unmanaged market. The direct gain (0.51 against 0.42, 1926-2016) has p = 0.30, and the strength is concentrated around the Great Depression [11].
- Barroso and Detzel (2021): costs erase the gains for factors other than the market. The market version survives costs but works only when sentiment is high [12, abstract].
- Liu, Tang and Zhou (2019): the original scaling has look-ahead bias. Corrected, drawdowns are 68-93% in almost all cases [13, search extract only].
- Conventional volatility targeting "fails to consistently improve performance in global equity markets" [14].

**Regime switching in and out of stocks**

| Study | Sample | Result after 10 bp one-way costs |
|---|---|---|
| Shu et al. [27] | S&P 500, 1990-2023 | HMM: Sharpe 0.54 against 0.48, maximum drawdown -28.9% against -55.2%, but return 8.5% against 10.2% |
| Bulla et al. [28] | Five indices, about 40 years of data | Volatility down 41% on average; S&P 500 excess return only 0.185% a year |

Bulla et al. also cite earlier studies where costs removed the advantage. As with volatility targeting: less risk, little extra return.

**Gap.** I found nothing academic testing regime labels for stop widths or for switching between bounce and breakout trading, but I did not search for it specifically. Treat those uses as untested.

## 3. Fixed or fitted weights?

- Simple averages often beat estimated weights, a result known as the forecast combination puzzle. The usual explanation is estimation error [29][30][31]. A review adds that structural breaks favour simple averages further [31].
- **Counter-evidence for volatility.** In [2], a fixed 50/50 mix of VIX² and realized variance had out-of-sample R² 0.432. Regression weights on the same two inputs gave 0.491, and HAR plus VIX² gave 0.555. VIX² is biased upward, so calibration paid off.
- **Reading (inference).** The 25/15/20/25/15 weights are not the main weakness, and tuning them invites overfitting. A better test is a small regression that maps the inputs to future volatility, compared with equal weights and with VIX alone.

## 4. How to test signals like this

1. **Forecast target.** Test against future realized volatility first. Returns are far noisier.
2. **Loss function.** Use QLIKE or mean squared error: both rank forecasts correctly even when volatility is measured with noise [32]. QLIKE needs a volatility forecast, so map the score to volatility using past data only.
3. **Comparing two forecasts.** Use the Diebold-Mariano test on the loss difference. It compares forecasts, not models, and out-of-sample testing is not a complete guard against overfitting [33].
4. **Overlapping horizons.** Daily 21-day-ahead outcomes share 20 days, so ordinary t-statistics are far too large. Use Newey-West errors with lags at least as long as the horizon; [2] uses 44 lags for a 22-day target. In small samples the variance estimate can turn negative and needs an adjusted test [34].
5. **Persistent predictors.** Longer horizons make R² rise mechanically even with no predictability [35].
6. **Block bootstrap.** Resample blocks, not days [36, search extract]. Make blocks longer than the horizon, and report the number of separate stress episodes.
7. **Multiple testing.** Count every variant tried. Harvey, Liu and Zhu suggest a t-statistic above 3.0 for new factors [37]. Of new return predictors still significant in-sample, half do poorly out of sample [38].
8. **Baselines.** Compare with VIX alone, 21-day realized volatility and HAR plus VIX. For trading tests, match average exposure; otherwise holding less looks like skill.

## 5. Claims in the documents

| Claim (`docs/TURBULENCE.md`) | Verdict | What the source shows |
|---|---|---|
| Kritzman & Li (2010): turbulence marks crises, with lower returns (line 181) | **Supported**, with a limit | Returns are "substantially lower" in turbulent periods and turbulence persists for weeks. Both use full-sample means and covariances, and the return result describes the same period. It is not a forecast. |
| Kritzman et al. (2011): crashes preceded by 1-sigma absorption-ratio spikes (lines 103, 181) | **Supported as reported** | 100% of the worst 1% of months, 89.4% of the worst 5%; 84.9% of the worst 1% of days. One sample, 51 US industries, and the authors report false positives. The code computes the ratio's level with one component from five ETFs, not the standardized shift the paper tested. |
| Ang & Bekaert: correlations rise in bear markets (line 181) | **Supported** | Stated in both papers [40][41]. |
| Ang & Bekaert: regime switching dominates static allocation out of sample (line 181) | **Partly supported** | True in the 2004 paper [41]: Sharpe 1.07 against 0.90 (static) for global equities, 1985-2000. The authors credit strong US and weak Japanese returns, and the regime model lost in-sample. The 2002 paper [40] says the cost of ignoring regimes is *small* for all-equity portfolios. |
| Garman-Klass is "roughly 8x more efficient" than close-to-close (line 13) | **Partly supported** | The figure is 7.4, under zero drift and continuous trading. 8.47 is a theoretical ceiling that cannot be reached. "Best estimator for an ES trader" is not supported, given the overnight gap. |
| "90% of VIX spikes above 30 resolve within 3 months" (line 146) | **Unverifiable** as cited | No source is given and I found none. Our own check is below. |
| Two Sigma's four regimes: "Crisis, Recovery, Steady State, Walking on Ice" (line 118) | **Partly supported** | The four are Crisis, Steady State, **Inflation** and Walking on Ice. There is no "Recovery". The method (Gaussian mixture) is right. |
| "Mahalanobis distance outperforms VIX alone" (line 185) | **Partly supported**, FX carry only | Scaling a G-10 carry trade by turbulence gave an information ratio of 0.92, against 0.50 using VIX and 0.51 unscaled. One strategy, no significance test shown, currency data. The stated reason, correlation breakdown, was not isolated. |
| "Research consistently shows" regime-aware sizing outperforms (line 3) | **Partly supported** | Risk reduction is consistent. Outperformance is not (section 2). |

`docs/USAGE.md:716` also cites the wrong paper. "Regime Switches in Interest Rates" is about interest rates; the allocation paper is "International Asset Allocation With Regime Shifts".

**The 90% claim on our data.** VIX daily closes, January 2006 to December 2026. An episode starts at the first close above 30 after at least 21 days at or below it (22 episodes).

| Meaning of "resolve" within 63 trading days | Episodes | 95% interval |
|---|---|---|
| Any close below 30 | 21 of 22 (95%) | 78-99% |
| Below 30 and staying there for 21 days | 19 of 22 (86%) | 67-95% |
| Back below 20 | 14 of 22 (64%) | 43-80% |

The figure is plausible only under the loosest meaning, where the median "resolution" takes two days. It also hides the path: after the September 2008 start, VIX rose to 2.55 times its starting level within 63 days. Of all 449 days with VIX above 30, only 63% had VIX below 30 exactly 63 days later. It does not by itself support selling premium.

## 6. Limits

- Paywalls and blocked sites meant some papers were read only as abstracts or search extracts; the table says which.
- One unopened paper compares turbulence indices with VIX in trading strategies: "The Better Turbulence Index? Forecasting Adverse Financial Markets Regimes with Persistent Homology" ([DOI](https://doi.org/10.1007/s11408-020-00377-x)). A search extract says its new index beat the other turbulence measures but that VIX did best on worst monthly return. Read it before settling the VIX question.
- Working-paper versions were used for [10], [17], [21], [32] and the 2004 Ang and Bekaert paper. Published figures may differ. The published version of [21] covers 19 measures, not 17.
- Most samples end before 2018, so evidence for 2020-2026 is thin.
- Several authors sell or manage related products: State Street [19][22][25], Man Group [9] and Two Sigma [39].

## Sources

"Full" means I had the full text and read the relevant sections and tables, not every page.

| # | Source | Opened | Finding used and sample |
|---|---|---|---|
| 1 | Poon & Granger (2005), FAJ 61(1). [link](https://econpapers.repec.org/RePEc:taf:ufajxx:v:61:y:2005:i:1:p:45-56) | Abstract page | Implied volatility ranked first across 93 studies; historical and GARCH roughly equal |
| 2 | Bekaert & Hoerova (2014), J. Econometrics 183. [link](https://business.columbia.edu/sites/default/files-efs/citation_file_upload/The%20VIX%2C%20the%20variance%20premium%20and%20stock%20market%20volatility.pdf) | Full | 31 models, 1990-2010; variance premium predicts returns, VIX itself does not |
| 3 | Kourtis, Markellos & Symeonidis, international comparison of implied, realized and GARCH forecasts. [link](https://repository.essex.ac.uk/26581/1/An%20International%20Comparison%20of%20Implied%2C%20Realized%20and%20GARCH%20Volatility%20Forecasts.pdf) | Full (accepted version) | 13 indices, 2000-2012; HAR best daily, corrected implied volatility best monthly |
| 4 | Becker & Clements (2008), IJF 24(1). [link](https://econpapers.repec.org/RePEc:eee:intfor:v:24:y:2008:i:1:p:122-133) | Abstract page | Combined model forecasts beat implied volatility for the S&P 500 |
| 5 | Johnson (2011), job-market draft. [link](https://www.bauer.uh.edu/departments/finance/documents/seminars/Johnson_020712.pdf) | Full, abstract used | VIX alone has little power for S&P returns; term structure gives 5.2% adjusted R² next quarter |
| 6 | Wang, Chang, Yen & Hung (2019), J. Futures Markets 39(1). [link](https://law-journals-books.vlex.com/vid/volatility-information-implied-in-855598696) | Abstract and introduction | Term structure improves realized-volatility forecasts |
| 7 | Johnson (2017), JFQA 52(6). [link](https://econpapers.repec.org/RePEc:cup:jfinqa:v:52:y:2017:i:06:p:2461-2490_00) | Abstract page | Slope predicts variance-asset returns, not VIX changes |
| 8 | Fassas & Hourvouliades (2019), JRFM 12(3). [link](https://mdpi.com/1911-8074/12/3/113) | Full | VIX futures slope and S&P returns, 2010-2017 |
| 9 | Harvey et al. (2018), JPM 45(1). [link](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf) | Full | Exhibits 5 and 8; US equities 1927-2017, S&P futures 1988-2017 |
| 10 | Moreira & Muir (2017), J. Finance; October 2016 draft. [link](https://law.yale.edu/sites/default/files/area/workshop/leo/leo17_moreira.pdf) | Full (draft) | Market alpha 4.9%, Sharpe up 25% |
| 11 | Cederburg, O'Doherty, Wang & Yan (2020), JFE 138. [link](https://www.lehigh.edu/~xuy219/research/COWY.pdf) | Full | 103 strategies; market data 1926-2016 |
| 12 | Barroso & Detzel (2021), JFE 140(3). [link](https://econpapers.repec.org/RePEc:eee:jfinec:v:140:y:2021:i:3:p:744-767) | Abstract page | Gains net of costs survive only for the market |
| 13 | Liu, Tang & Zhou (2019), JPM 46(1). [link](https://profiles.wustl.edu/en/publications/volatility-managed-portfolio-does-it-really-work/) | Search extract only; page blocked, and a second search did not reproduce the figures | Look-ahead bias; drawdowns 68-93% |
| 14 | Bongaerts, Kang & van Dijk (2020), FAJ 76(4). [link](https://econpapers.repec.org/RePEc:taf:ufajxx:v:76:y:2020:i:4:p:54-71) | Abstract page | Scaling only at extremes works better |
| 15 | DeMiguel, Martin-Utrera & Uppal (2024), J. Finance 79(6). [link](https://lbsresearch.london.edu/id/eprint/3716) | Full, introduction used | Net Sharpe 13% higher, significant at 1% |
| 16 | Meilijson, Garman-Klass revisited. [link](https://arxiv.org/pdf/0807.3492) | Full, abstract used | Efficiency 7.4; bound 8.471. Garman & Klass (1980) itself not opened |
| 17 | Hansen & Lunde (2005), J. Applied Econometrics 20(7). [link](https://econpapers.repec.org/RePEc:jae:japmet:v:20:y:2005:i:7:p:873-889) | Abstract page; 2001 draft | 330 models. The 2001 draft found no significant winner over GARCH(1,1); the published version did for IBM |
| 18 | Corsi (2009), J. Financial Econometrics 7(2). [link](https://statmath.wu.ac.at/~hauser/LVs/FinEtricsQF/References/Corsi2009JFinEtrics_LMmodelRealizedVola.pdf) | Full | HAR beats short-memory models, matches ARFIMA; S&P futures 1990-2007 |
| 19 | Kritzman & Li (2010), FAJ 66(5). [link](https://www.top1000funds.com/wp-content/uploads/2010/11/FAJskulls.pdf) | Full | Tables 1, 5, 6 and Figure 5 |
| 20 | Salisu, Demirer & Gupta (2022). [link](https://repository.up.ac.za/bitstream/handle/2263/84116/Salisu_Financial_2022.pdf?sequence=1) | Full | Seven markets, horizons 5, 10 and 20 days; results vary by market and test |
| 21 | Giglio, Kelly & Pruitt (2016), JFE 119; 2013 draft. [link](https://aeaweb.org/conference/2014/retrieve.php?pdfid=195) | Full (draft) | US 1946-2011; turbulence built from financial-sector stocks, not multi-asset |
| 22 | Kritzman, Li, Page & Rigobon (2011), JPM 37(4). [link](https://globalmarkets.statestreet.com/research/service/public/v1/article/insights/pdf/v2/275a6997-b913-47da-b487-948d83f7765e/jpm_principal_components_as_a_measure_of_systemic_risk.pdf) | Full; figures from the [MIT version](https://web.mit.edu/finlunch/Fall10/PCASystemicRisk.pdf) | 1998-2010 |
| 23 | Kilic (2026), Federal Reserve FEDS 2025-061r1. [link](https://www.federalreserve.gov/econres/feds/files/2025061r1pap.pdf) | Full, introduction used | S&P 500 forecasts from 2006, plus 40 stocks |
| 24 | Tsuji (2016), Cogent Economics & Finance 4(1). [link](https://ideas.repec.org/a/taf/oaefxx/v4y2016i1p1220711.html) | Abstract page | Asymmetric GARCH dominates lagged VIX for downside risk |
| 25 | Kinlaw & Turkington (2014), J. Asset Management 14(6). [link](https://d-nb.info/1088844413/34) | Full | US equities 1975-2010 |
| 26 | Hwang & Valls Pereira (2006), European J. Finance 12. [link](https://econpapers.repec.org/RePEc:taf:eurjfi:v:12:y:2006:i:6-7:p:473-494) | Abstract page | At least 500 observations for GARCH(1,1) |
| 27 | Shu, Yu & Mulvey (2024). [link](https://arxiv.org/pdf/2402.05272) | Full | Table 4; the authors' own jump model does better than the HMM |
| 28 | Bulla et al. (2010), MPRA 21154. [link](https://mpra.ub.uni-muenchen.de/21154/1/MPRA_paper_21154.pdf) | Full | Table 5 |
| 29 | Smith & Wallis (2009), Oxford Bulletin 71(3). [link](https://econpapers.repec.org/RePEc:bla:obuest:v:71:y:2009:i:3:p:331-355) | Abstract page | Weight-estimation error explains the puzzle |
| 30 | Claeskens et al. (2016). [link](https://lirias.kuleuven.be/retrieve/373254) | Full, abstract used | No guarantee that "optimal" weights beat equal ones |
| 31 | Wang et al., 50-year review of forecast combinations. [link](https://arxiv.org/pdf/2205.04216) | Full, section 2.6 | Guidance on when to use simple averages |
| 32 | Patton (2011), J. Econometrics 160; 2007 draft. [link](https://ora.ox.ac.uk/objects/uuid:106d4ae1-12a4-4bc3-a2c6-7e22778fcd06/files/m67e5fdfa70caf400b47f48be10cd3375) | Full (draft) | MSE and QLIKE are robust to a noisy proxy |
| 33 | Diebold (2015), JBES 33(1). [link](https://ideas.repec.org/p/pen/papers/12-035.html) | Abstract page | Use and misuse of the test |
| 34 | Harvey, Leybourne & Whitehouse (2017), IJF 33(4). [link](https://econpapers.repec.org/RePEc:eee:intfor:v:33:y:2017:i:4:p:833-847) | Abstract page | Negative variance estimates in multi-step tests |
| 35 | Boudoukh, Richardson & Whitelaw (2008), RFS 21(4). [link](https://ideas.repec.org/p/nbr/nberwo/11841.html) | Abstract page | R² grows with horizon under no predictability |
| 36 | Politis & Romano (1994), JASA. [link](https://gnosis.library.ucy.ac.cy/handle/7/57533) | Search extract | Stationary bootstrap with random block lengths |
| 37 | Harvey, Liu & Zhu (2016), RFS 29(1). [link](https://econpapers.repec.org/RePEc:oup:rfinst:v:29:y:2016:i:1:p:5-68.) | Abstract page | t-statistic hurdle of 3.0 |
| 38 | Goyal, Welch & Zafirov (2024), RFS 37(11). [link](https://econpapers.repec.org/RePEc:oup:rfinst:v:37:y:2024:i:11:p:3490-3557.) | Abstract page | 29 newer predictors, data to 2021 |
| 39 | Botte & Bao, Two Sigma (2021). [link](https://www.twosigma.com/wp-content/uploads/2021/10/Machine-Learning-Approach-to-Regime-Modeling_.pdf) | Full | 17 factors, 1971-2020; descriptive, no trading test in the sections read |
| 40 | Ang & Bekaert (2002), RFS 15(4). [link](https://business.columbia.edu/sites/default/files-efs/imce-uploads/gbekaert/papers/international%20assel%20allocation.pdf) | Full | US, UK, Germany; cost of ignoring regimes 0.05-0.14 cents per dollar at one year in the base case |
| 41 | Ang & Bekaert (2004), FAJ 60(2); 2002 draft. [link](https://business.columbia.edu/sites/default/files-efs/imce-uploads/gbekaert/papers/inquire.pdf) | Full (draft) | Out-of-sample 1985-2000 |

Our own checks used the frozen `VIX.parquet` and `SPY.parquet`; the script is `scripts/B1_vix90.py`.
