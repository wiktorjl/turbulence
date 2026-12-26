"""A1 design checks on the frozen canonical signal (descriptive, not a backtest).
Usage: TURBULENCE_DATA_DIR=... python A1_signal_checks.py <signal_canonical.parquet>"""
import os, sys
import numpy as np, pandas as pd
from scipy import stats
D = pd.read_parquet(sys.argv[1]); P = os.path.join(os.environ['TURBULENCE_DATA_DIR'], 'prices')
px = lambda t: pd.read_parquet(f'{P}/{t}.parquet').assign(date=lambda x: pd.to_datetime(x['date'])).set_index('date') \
    if 'date' in pd.read_parquet(f'{P}/{t}.parquet').columns else pd.read_parquet(f'{P}/{t}.parquet')
C = ['vix_percentile', 'vix_term_structure', 'realized_vol_percentile', 'turbulence_percentile', 'garch_vol_percentile']
W = pd.Series([.25, .15, .20, .25, .15], C)
V = D[D.composite_score.notna()].copy(); X = V[C]; S = V.composite_score; n = len(V)
def head(s): print(f'\n=== {s}')
def rankpct(s, w=252): return s.rolling(w).apply(lambda a: (a < a[-1]).mean(), raw=True)
def boot(f, idx_n, B=500, L=63, seed=0):
    r = np.random.default_rng(seed); k = idx_n // L + 1; out = []
    for _ in range(B):
        i = np.concatenate([np.arange(s, s + L) for s in r.integers(0, idx_n - L, k)])[:idx_n]; out.append(f(i))
    return np.percentile(out, [2.5, 97.5], axis=0)

head(f'1 redundancy and effective weights, n={n}')
Cov = X.cov(); vS = W @ Cov @ W
eff = W * (Cov @ W) / vS
al = lambda c: X[c].corr(S)
tab = pd.DataFrame({'nominal': W, 'sd': X.std(), 'var_contrib': eff, 'corr_with_score': [al(c) for c in C],
    'ac1': [X[c].autocorr(1) for c in C], 'ac5': [X[c].autocorr(5) for c in C], 'ac21': [X[c].autocorr(21) for c in C]})
dX = X.diff(); dS = S.diff(); tab['daily_change_var_contrib'] = W * dX.cov().dot(W) / dS.var()
print(tab.round(3).to_string()); print('check sums', eff.sum().round(3), tab.daily_change_var_contrib.sum().round(3))
ci = boot(lambda i: (W.values * (np.cov(X.values[i].T) @ W.values)) / (W.values @ np.cov(X.values[i].T) @ W.values), n)
print('var_contrib 95% block-boot CI:', dict(zip(C, map(tuple, ci.T.round(3)))))
def neff(R): e = np.linalg.eigvalsh(R); e = e[e > 0]; p = e / e.sum(); return 1 / (p**2).sum(), np.exp(-(p*np.log(p)).sum()), e[::-1] / e.sum()
R = X.corr().values; a, b, e = neff(R); print(f'effective N: participation={a:.2f} entropy={b:.2f}; eigen-shares={e.round(3)}')
print('  95% CI participation', boot(lambda i: neff(np.corrcoef(X.values[i].T))[0], n).round(2))
vol4 = [c for c in C if c != 'turbulence_percentile']; a, b, e = neff(X[vol4].corr().values); print(f'  4 vol components alone: participation={a:.2f}, PC1 share={e[0]:.2f}')
rk = X[C[0]]
print('corr(score, VIX pct alone)=%.3f ; corr(score, mean of 3 vol pcts)=%.3f; equal-weight corr=%.4f' % (S.corr(rk), S.corr(X[[C[0], C[2], C[4]]].mean(axis=1)), S.corr(X.mean(axis=1))))
r = np.random.default_rng(1); dw = r.dirichlet(np.ones(5), 5000); ss = X.values @ dw.T
cc = np.array([np.corrcoef(ss[:, j], S)[0, 1] for j in range(5000)]); print('random Dirichlet(1) weights: corr with actual score, 5/50/95 pct', np.percentile(cc, [5, 50, 95]).round(3))

head('2 distribution against the cut-offs')
occ = lambda s: np.array([(s < .25).mean(), ((s >= .25) & (s < .5)).mean(), ((s >= .5) & (s < .75)).mean(), (s >= .75).mean()]).round(3)
print('actual raw occupancy low/normal/elev/ext', occ(S), 'share>=0.5', round((S >= .5).mean(), 3), 'filtered>=.5', V.regime.isin(['elevated', 'extreme']).mean().round(3))
G = X.rank().apply(lambda c: stats.norm.ppf((c - .5) / n)); Rg = G.corr().values
ts_sorted = np.sort(X[C[1]].values); m = 400000
def sim(Rm):
    z = r.multivariate_normal(np.zeros(5), Rm, m); u = stats.norm.cdf(z); q = u.copy(); q[:, 1] = ts_sorted[(u[:, 1] * n).astype(int).clip(0, n - 1)]; return q @ W.values
print('uniform ranks, independent    ', occ(sim(np.eye(5)))); print('uniform ranks, empirical copula', occ(sim(Rg))); print('uniform ranks, comonotone      ', occ(sim(np.full((5, 5), .999999) + np.eye(5) * 1e-6)))
print('term-structure: share==0 %.3f, share==1 %.3f, share ratio>=1 %.3f, median ratio %.3f, pct rank of 1.0 = %.3f' % ((X[C[1]] == 0).mean(), (X[C[1]] == 1).mean(), (V.vix_term_structure_ratio >= 1).mean(), V.vix_term_structure_ratio.median(), (V.vix_term_structure_ratio < 1).mean()))
print('mean contribution of term structure to score %.3f of %.3f' % ((X[C[1]] * .15).mean(), S.mean()))
print('extreme days that need TS>0:', ((S >= .75) & (S - .15 * X[C[1]] < .75)).sum(), 'of', (S >= .75).sum())
print('U-shape: share of days in bottom/top decile of own 252d window (uniform = .10/.10)')
for c in [C[0], C[2], C[4], C[3]]: print(f'   {c:26s} bottom {(X[c] < .1).mean():.3f} top {(X[c] >= .9).mean():.3f}  middle(.4-.6) {((X[c] >= .4) & (X[c] < .6)).mean():.3f}')

head('3 loss of level / comparability')
lab = V.regime; print(V.groupby('regime').vix.describe(percentiles=[.05, .5, .95]).round(1).to_string())
print('extreme & VIX<20: %.3f of extreme days; low & VIX>=25: %.3f of low days' % ((V.vix[lab == 'extreme'] < 20).mean(), (V.vix[lab == 'low'] >= 25).mean()))
hi = V[V.vix >= 30]; print(f'VIX>=30 days n={len(hi)}, labels:', hi.regime.value_counts(normalize=True).round(3).to_dict())
y = pd.DataFrame({'mean_vix': V.vix.groupby(V.index.year).mean(), 'mean_gk': V.garman_klass_vol.groupby(V.index.year).mean(), 'mean_score': S.groupby(V.index.year).mean(),
   'low': (lab == 'low').groupby(V.index.year).mean(), 'ext': (lab == 'extreme').groupby(V.index.year).mean()}); print(y.round(3).to_string()); yy = y.drop(2008)
print('yearly corr(mean VIX, mean score) = %.2f, spearman %.2f, n=%d' % (yy.mean_vix.corr(yy.mean_score), yy.mean_vix.corr(yy.mean_score, 'spearman'), len(yy)))
lv = np.log(V.vix); lg = np.log(V.garman_klass_vol)
r2 = lambda y, *x: 1 - np.linalg.lstsq(np.c_[np.ones(len(y)), np.column_stack(x)], y, rcond=None)[1][0] / ((y - y.mean())**2).sum()
print('R2 log VIX on score %.3f ; on regime dummies %.3f ; log GK on score %.3f' % (r2(lv, S), r2(lv, *[(lab == k).astype(float) for k in ['normal', 'elevated', 'extreme']]), r2(lg, S)))
ma = np.log(D.vix).rolling(252).mean().reindex(V.index); print('R2 of score on (logVIX - 252d mean) %.3f, on logVIX %.3f' % (r2(S, lv - ma), r2(S, lv)))
print('2009H1:', V.loc['2009-01':'2009-06', ['vix', 'garman_klass_vol', 'composite_score']].mean().round(3).to_dict(), V.loc['2009-01':'2009-06'].regime.value_counts(normalize=True).round(2).to_dict())
for yr, q in [(2017, .5)]:
    z = V.loc[str(yr)]; print(f'{yr}: max score {z.composite_score.max():.3f} at VIX', z.vix[z.composite_score.idxmax()], 'on', z.composite_score.idxmax().date())
ex = V[(lab == 'extreme')]; print('lowest-VIX extreme days:', ex.vix.nsmallest(5).round(1).to_dict())
print('highest-VIX low days:', V[lab == 'low'].vix.nlargest(5).round(1).to_dict())

head('4 rank vs level: R2 for next-21d log realised vol (information lost by the transform; HAC-free, block bootstrap)')
lr = np.log(D.close / D.close.shift(1)); fut = np.log(np.sqrt((lr**2).rolling(21).mean().shift(-21) * 252)); 
Q = V.assign(f=fut).dropna(subset=['f', 'garch_vol']); fy = Q.f.values
cols = {'VIX level (log)': np.log(Q.vix), 'VIX pct': Q[C[0]], 'GK level (log)': np.log(Q.garman_klass_vol), 'GK pct': Q[C[2]], 'GARCH level (log)': np.log(Q.garch_vol), 'GARCH pct': Q[C[4]],
        'KL index (log)': np.log(Q.turbulence_index), 'KL pct': Q[C[3]], 'composite': Q.composite_score}
c2 = lambda x, i: np.corrcoef(x[i], fy[i])[0, 1]**2
for k, x in cols.items(): x = x.values; print(f'   {k:20s} R2={c2(x, slice(None)):.3f}  95% CI {boot(lambda i: c2(x, i), len(Q)).round(2)}')
x1, x2 = np.log(Q.vix).values, Q.composite_score.values; print('   VIX + composite R2=%.3f' % r2(fy, x1, x2))
diff = boot(lambda i: c2(x1, i) - c2(x2, i), len(Q)); print('   R2(log VIX) - R2(composite): %.3f CI %s' % (c2(x1, slice(None)) - c2(x2, slice(None)), diff.round(3)))
g = Q.groupby('regime').f; print('within-label spread of next-21d vol (annualised %), 10/50/90 pct'); print((np.exp(g.quantile([.1, .5, .9]).unstack()) * 100).round(1).to_string())

head('5 coincident vs leading: which RV window does the score match best?')
rv = lambda a, b: np.log((lr**2).rolling(b - a + 1).mean().shift(-b))   # mean of r^2 from t+a .. t+b
dmean = lambda s: s - s.rolling(252).mean()   # score is relative to own year, so remove the trailing-year level
for w in (10, 21):
    out = {c: V[[]].assign(s=S, r=rv(c - w // 2, c + w - w // 2 - 1) - np.log((lr**2).rolling(252).mean())).dropna().corr().iloc[0, 1] for c in range(-40, 41, 5)}
    print(f'  corr(score_t, log RV{w} centred at t+k rel. to trailing-year RV):', {k: round(v, 2) for k, v in out.items()})
r5 = np.log(D.close.shift(-0) / D.close.shift(5)); print('corr(d5 score, same 5d return) %.2f ; corr(d5 score, next 5d d-logVIX) %.2f' % (S.diff(5).corr(r5), S.diff(5).corr(np.log(D.vix).shift(-5) - np.log(D.vix))))
print('corr(d1 score, same day SPY return) %.2f' % S.diff().corr(lr))

head('6 Garman-Klass and overnight gaps')
on = np.log(D.open / D.close.shift(1)); oc = np.log(D.close / D.open); gkv = .5 * np.log(D.high / D.low)**2 - (2 * np.log(2) - 1) * oc**2
A = pd.DataFrame({'on2': on**2, 'oc2': oc**2, 'gk': gkv, 'cc2': lr**2}).loc[V.index[0]:]; m_ = A.mean()
print('SPY variance: overnight share on2/(on2+oc2)=%.3f ; GK var / close-close var=%.3f ; (GK+overnight)/cc=%.3f' % (m_.on2 / (m_.on2 + m_.oc2), m_.gk / m_.cc2, (m_.gk + m_.on2) / m_.cc2))
ya = A.groupby(A.index.year).mean(); print('GK vol / close-close vol by year:', np.sqrt(ya.gk / ya.cc2).round(2).to_dict())
gap = rankpct(np.sqrt((gkv + on**2).rolling(30).mean())).reindex(V.index); j = X[C[2]]; ok = gap.notna()
print('pct rank GK vs pct rank GK+overnight: corr %.3f, mean abs diff %.3f, share |diff|>.2 %.3f, max %.2f' % (j[ok].corr(gap[ok]), (j - gap).abs().mean(), ((j - gap).abs() > .2).mean(), (j - gap).abs().max()))
es = px('ES=F'); es.columns = [c.lower() for c in es.columns]; eg = .5 * np.log(es.high / es.low)**2 - (2 * np.log(2) - 1) * np.log(es.close / es.open)**2
el = np.log(es.close / es.close.shift(1)).reindex(V.index)**2; eg = eg.reindex(D.index); print('ES=F GK var / close-close var = %.3f' % (eg.reindex(V.index).mean() / el.mean()))

head('7 KL turbulence: magnitude or correlation surprise?')
from turbulence.cli_compute import _build_returns_matrix
from turbulence import storage
from sklearn.covariance import LedoitWolf
T = ['SPY', 'TLT', 'GLD', 'UUP', 'HYG']; ret = _build_returns_matrix(storage.load_all_prices(T), T); ret.index = pd.to_datetime(ret.index)
A_ = ret.values; full, diag, shr = [], [], []
for t in range(251, len(A_)):
    w = A_[t - 251:t + 1]; d = A_[t] - w.mean(0); lw = LedoitWolf().fit(w); full.append(d @ np.linalg.inv(lw.covariance_) @ d / 5); diag.append((d**2 / np.diag(lw.covariance_)).mean()); shr.append(lw.shrinkage_)
K = pd.DataFrame({'full': full, 'mag': diag, 'shr': shr}, index=ret.index[251:]); K['corr_surprise'] = K.full / K.mag
kk = K.reindex(V.index).dropna(); a5 = ret.abs().rolling(1).mean()
print(f'n={len(kk)} max|full-canonical|={(kk.full - V.turbulence_index.reindex(kk.index)).abs().max():.2e}; LW shrinkage mean {kk.shr.mean():.4f} max {kk.shr.max():.4f}')
print('spearman(full KL, magnitude-only) %.3f ; R2 log-log %.3f' % (kk.full.corr(kk.mag, 'spearman'), np.corrcoef(np.log(kk.full), np.log(kk.mag))[0, 1]**2))
print('spearman(KL, |SPY ret|) %.3f' % kk.full.corr(lr.abs().reindex(kk.index), 'spearman'))
print('spearman(correlation surprise, VIX pct) %.3f, with KL index %.3f' % (kk.corr_surprise.corr(X[C[0]].reindex(kk.index), 'spearman'), kk.corr_surprise.corr(kk.full, 'spearman')))
sg = np.log(kk.full); print('log KL index autocorr lags 1,5,21:', [round(sg.autocorr(l), 2) for l in (1, 5, 21)])
print('corr(TLT,SPY) rolling: score does not contain it. corr(score, trailing 63d mean pairwise |corr|)=%.2f' % S.corr(ret.rolling(63).corr().groupby(level=0).apply(lambda m: m.abs().values[np.triu_indices(5, 1)].mean()).reindex(S.index)))

head('8 persistence filter and alternatives on the actual score')
o = {'low': 0, 'normal': 1, 'elevated': 2, 'extreme': 3}; raw = V.regime_raw.map(o).values; fil = lab.map(o); fil = fil.where(fil.notna(), V.regime_raw.map(o)).astype(int).values; yrs = n / 252   # first 2 filtered labels are None (warm-up)
def hyst(s, up=(.25, .5, .75), gap=.0):
    st = int(np.searchsorted(up, s[0], side='right')); out = [st]
    for x in s[1:]:
        while st < 3 and x >= up[st]: st += 1
        while st > 0 and x < up[st - 1] - gap: st -= 1
        out.append(st)
    return np.array(out)
def st(a, name):
    ch = np.flatnonzero(np.diff(a)) + 1; dw = np.diff(np.r_[0, ch, len(a)]); rev = sum(1 for q in range(len(ch) - 1) if ch[q + 1] - ch[q] <= 5 and a[ch[q + 1]] == a[ch[q] - 1])
    print(f'  {name:32s} switches/yr {len(ch) / yrs:5.1f}  median dwell {np.median(dw):4.0f}d  reversed<=5d {rev / max(1, len(ch)):.2f}  share of days != raw label {(a != raw).mean():.3f}')
ema = lambda h: S.ewm(halflife=h).mean().values
from turbulence.composite import apply_persistence_filter, classify_regime_simple
def true3(a, k):
    c = a[0]; run = 0; cand = None; out = [c]
    for x in a[1:]:
        if x == c: run = 0; cand = None
        elif x == cand: run += 1
        else: cand = x; run = 1
        if run >= k: c = x; run = 0; cand = None
        out.append(c)
    return np.array(out)
st(raw, 'raw'); st(fil, 'shipped filter (min=3)'); st(true3(raw, 2), 'strict same-label k=2'); st(true3(raw, 3), 'strict same-label k=3')
print('  identical to shipped: strict k=2 %.4f, strict k=3 %.4f' % ((true3(raw, 2) == fil).mean(), (true3(raw, 3) == fil).mean()))
for gp in (.05, .10, .15): st(hyst(S.values, gap=gp), f'hysteresis exit -{gp:.2f}, no filter')
for h in (1, 2, 3): e_ = ema(h); st(np.searchsorted([.25, .5, .75], e_, side='right'), f'EMA halflife {h}d, no filter')
X5 = X.copy(); kl5 = np.log(D.turbulence_index).rolling(10).mean(); X5[C[3]] = rankpct(kl5).reindex(V.index); s5 = (X5 @ W).dropna()
print('  KL smoothed 10d before ranking: sd of daily score change %.4f vs %.4f shipped' % (s5.diff().std(), dS.std())); a5 = np.searchsorted([.25, .5, .75], s5, side='right'); print('     raw switches/yr %.1f vs %.1f shipped raw' % ((np.diff(a5) != 0).sum() / (len(s5) / 252), (np.diff(raw) != 0).sum() / yrs))

head('9 docs actions: sizing and stops judged only on risk, not on returns')
sz = {'constant': pd.Series(1., Q.index), 'label (1, 1, .625, .5)': Q.regime.map({'low': 1, 'normal': 1, 'elevated': .625, 'extreme': .5}), 'continuous 1-score/2': 1 - Q.composite_score / 2,
      '1/VIX': 1 / Q.vix, '1/GARCH vol': 1 / Q.garch_vol, '1/trailing 21d vol': 1 / np.sqrt((lr**2).rolling(21).mean()).reindex(Q.index)}
ok = ~pd.concat(sz, axis=1).isna().any(axis=1); base = None
for k, z in sz.items():
    e_ = (np.log(z) + Q.f)[ok].values; print(f'   {k:24s} sd of log(size x next-21d vol) {e_.std():.3f}  CI {boot(lambda i: e_[i].std(), len(e_)).round(3)}  p95/p5 of realised risk {np.exp(np.subtract(*np.percentile(e_, [95, 5]))):.1f}x')
E_ = pd.DataFrame({k: np.log(z) + Q.f for k, z in sz.items()})[ok]
for k in ('constant', '1/VIX'): u_, v_ = E_['label (1, 1, .625, .5)'].values, E_[k].values; print(f'   paired sd difference, label minus {k}: {u_.std() - v_.std():.3f} CI {boot(lambda i: u_[i].std() - v_[i].std(), len(u_)).round(3)}')
tr = pd.concat([D.high - D.low, (D.high - D.close.shift()).abs(), (D.low - D.close.shift()).abs()], axis=1).max(axis=1) / D.close.shift()
atr = tr.rolling(14).mean(); nx = pd.concat([tr.rolling(h).mean().shift(-h).rename(h) for h in (1, 5, 21)], axis=1); rt = nx.div(atr, axis=0).reindex(V.index).assign(g=lab, s=S).dropna()
print('   mean next-h true range / current ATR14 by label (1.0 = ATR already adequate):'); print(rt.groupby('g')[[1, 5, 21]].mean().round(2).to_string())
for h in (1, 5, 21): a_, b_ = rt.s.values, np.log(rt[h].values.clip(1e-4)); print(f'   h={h}: corr(score, log next range/ATR) {np.corrcoef(a_, b_)[0, 1]:.2f} CI {boot(lambda i: np.corrcoef(a_[i], b_[i])[0, 1], len(a_)).round(2)}')

head('10 ranking window: longer memory on a common sample')
vf = pd.concat({'252': rankpct(D.vix), '504': rankpct(D.vix, 504), '1260': rankpct(D.vix, 1260), 'expanding': D.vix.expanding(252).apply(lambda a: (a < a[-1]).mean(), raw=True), 'log-252d mean': np.log(D.vix) - np.log(D.vix).rolling(252).mean(), 'log level': np.log(D.vix), 'fut': fut}, axis=1).dropna()
print(f'   n={len(vf)} from {vf.index[0].date()}'); q_ = vf.values
for j, k in enumerate(vf.columns[:-1]): print(f'   VIX {k:10s} R2 with next-21d log RV {vf[k].corr(vf.fut)**2:.3f} CI {boot(lambda i: np.corrcoef(q_[i, j], q_[i, -1])[0, 1]**2, len(vf)).round(2)}')
kk_ = pd.DataFrame({'one-day KL pct': X[C[3]], '10d-mean KL pct': X5[C[3]], '10d-mean log KL': kl5.reindex(V.index), 'f': fut.reindex(V.index)}).dropna(); print('   KL vs next-21d log RV, R2:', (kk_.corr()['f']**2).round(3).to_dict(), 'n', len(kk_))
g_ = lambda a, b: boot(lambda i: np.corrcoef(q_[i, a], q_[i, -1])[0, 1]**2 - np.corrcoef(q_[i, b], q_[i, -1])[0, 1]**2, len(vf)).round(3)
print('   paired R2 difference CI: log-252d mean minus rank252', g_(4, 0), '; log level minus log-252d mean', g_(5, 4))
head('11 score and label stability by threshold')
near = lambda e: min(abs(S - .25).le(e).mean(), 1) + abs(S - .5).le(e).mean() + abs(S - .75).le(e).mean()
print('   sd of daily score change %.3f; share of days within +-.05 of a cut-off %.3f; score needed from ranks for extreme when TS=0: mean rank >= %.3f' % (dS.std(), near(.05), .75 / .85))
print('   lagged correlation of daily score changes (lag 1): %.2f ; KL part %.2f' % (dS.autocorr(1), dX[C[3]].autocorr(1)))
