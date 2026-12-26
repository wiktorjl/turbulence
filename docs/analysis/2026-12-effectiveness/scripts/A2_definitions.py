"""A2: swap one step at a time for its documented/original definition and measure how much the composite and labels move.
Needs the output of A2_garch_refit.py. Usage: python A2_definitions.py GARCH_REFIT.parquet"""
import os, sys, warnings, logging; warnings.filterwarnings('ignore'); logging.disable(logging.WARNING)
import numpy as np, pandas as pd
from sklearn.covariance import LedoitWolf
from turbulence import storage
from turbulence.cli_compute import _build_returns_matrix
from turbulence.composite import CompositeScorer, calculate_percentile_rank as prank, calculate_composite_score as comp, classify_regime_simple as cls, apply_persistence_filter as filt
from A2_persistence import documented
D = os.environ['TURBULENCE_DATA_DIR']; c = pd.read_parquet(f'{D}/signal_canonical.parquet'); g = pd.read_parquet(sys.argv[1])
K = ['vix_percentile','vix_term_structure','realized_vol_percentile','turbulence_percentile','garch_vol_percentile']
base = {k: c[k] for k in K}; v = c.composite_score.notna()
# --- attainable ranges and boundaries
print('component observed range and share of days at 0 / at max'); 
for k in K: x = c.loc[v, k]; print(f'  {k:26s} min {x.min():.4f} max {x.max():.4f} mean {x.mean():.3f}  at 0: {(x==0).mean():.1%}  at max: {(x==x.max()).mean():.1%}')
print(f"  highest possible percentile 251/252={251/252:.4f}; highest possible composite {0.85*251/252+0.15:.4f}; with term structure at 0: {0.85*251/252:.4f}; observed max {c.composite_score.max():.4f}")
s = c.composite_score[v]; print('  scores within 1e-9 of a threshold:', int(sum((np.abs(s-t) < 1e-9).sum() for t in (.25,.5,.75))), '| VIX ties with an earlier value in window: %.1f%% of days' % (100*c.vix.rolling(252).apply(lambda w: (w[:-1]==w[-1]).any(), raw=True)[v].mean()))
# --- turbulence variants
df = storage.load_all_prices(['SPY','TLT','GLD','UUP','HYG']); R = _build_returns_matrix(df, ['SPY','TLT','GLD','UUP','HYG']); X = R.values; n = X.shape[1]
rows = []
for i in range(252, len(X)):
    x = X[i]; w0, w1 = X[i-252:i], X[i-251:i+1]; f = lambda w, S: (x-w.mean(0)) @ np.linalg.solve(S, x-w.mean(0))/n
    lw0, lw1 = LedoitWolf().fit(w0), LedoitWolf().fit(w1)
    rows.append((f(w0, np.cov(w0.T)), f(w1, np.cov(w1.T)), f(w0, lw0.covariance_), f(w1, lw1.covariance_), lw1.shrinkage_, *(np.sqrt(np.diag(lw1.covariance_))/w1.std(0))))
T = pd.DataFrame(rows, index=R.index[252:], columns=['doc','samp_incl','lw_excl','lw_incl','shrink']+[f'sd_{t}' for t in R]).reindex(c.index)
print('\nturbulence: max |rebuilt - canonical| %.1e; mean d_t code %.2f, doc snippet %.2f; max code %.1f, doc snippet %.1f' % ((T.lw_incl-c.turbulence_index).abs().max(), T.lw_incl.mean(), T.doc.mean(), T.lw_incl.max(), T.doc.max()))
print('Ledoit-Wolf shrinkage: median %.3f, max %.3f; fitted/actual sd by asset (median): %s' % (T.shrink.median(), T.shrink.max(), {t: round(T[f'sd_{t}'].median(), 2) for t in R}))
q = lambda a, b: prank(T[a]).corr(prank(T[b]), method='spearman')
print('rank correlation of the 252d percentiles: today in vs out, sample cov %.4f; today in vs out, LW %.4f; LW vs sample cov %.4f' % (q('samp_incl','doc'), q('lw_incl','lw_excl'), q('lw_incl','samp_incl')))
# --- GARCH timing
nx = g.sigma_next.reindex(c.index); r = np.log(c.close).diff()
print('\nGARCH: corr of stored value with |return| same day %.3f, next day %.3f; one-step forecast: same day %.3f, next day %.3f' % (c.garch_vol.corr(r.abs()), c.garch_vol.corr(r.shift(-1).abs()), nx.corr(r.abs()), nx.corr(r.shift(-1).abs())))
for d in ('2020-02-24','2024-08-05','2025-04-04'):
    i = c.index.get_loc(d); print(f'  {d} return {r.iloc[i]:+.1%}: stored annualised vol that day {c.garch_vol.iloc[i]*252**.5:.1%}, forecast made at that close {nx.iloc[i]*252**.5:.1%}, stored next day {c.garch_vol.iloc[i+1]*252**.5:.1%}')
big = (r.abs() > .025) & v; d = (prank(nx)-c.garch_vol_percentile)[big]
print(f'  on {big.sum()} days with |return| > 2.5%: GARCH component is {d.mean():.2f} lower on average than with the forecast, i.e. {0.15*d.mean():.3f} of composite (max {0.15*d.max():.3f})')
# --- realized vol
gk = .5*np.log(c.high/c.low)**2-(2*np.log(2)-1)*np.log(c.close/c.open)**2; on = np.log(c.open/c.close.shift(1))**2
ref = np.sqrt(gk.rolling(30).mean()*252); print('\nGK: max |hand formula - canonical| %.1e; mean GK vol %.1f%%, GK+overnight %.1f%%, close-to-close %.1f%%; overnight share of variance %.0f%%' % ((ref-c.garman_klass_vol).abs().max(), 100*c.garman_klass_vol[v].mean(), 100*np.sqrt((gk+on).rolling(30).mean()*252)[v].mean(), 100*(r.rolling(30).std()*252**.5)[v].mean(), 100*on[v].sum()/(on+gk)[v].sum()))
# --- one change at a time
var = {'percentile as rank(pct=True) (TURBULENCE.md:29)': {k: (base[k] if k=='vix_term_structure' else {'vix_percentile':c.vix,'realized_vol_percentile':c.garman_klass_vol,'turbulence_percentile':c.turbulence_index,'garch_vol_percentile':c.garch_vol}[k].rolling(252).rank(pct=True)) for k in K},
 'term structure as 252d percentile (TURBULENCE.md:122)': base | {'vix_term_structure': prank(c.vix_term_structure_ratio)},
 'turbulence, sample cov, today excluded (TURBULENCE.md:94-100)': base | {'turbulence_percentile': prank(T.doc)},
 'turbulence, LW, today excluded': base | {'turbulence_percentile': prank(T.lw_excl)},
 'turbulence, sample cov, today included': base | {'turbulence_percentile': prank(T.samp_incl)},
 'GARCH one-step-ahead forecast (USAGE.md:157)': base | {'garch_vol_percentile': prank(nx)},
 'realized vol = GK + overnight gap': base | {'realized_vol_percentile': prank(np.sqrt((gk+on).rolling(30).mean()))}}
print('\nchange one step, keep the rest (code filter unless stated)'); print(f"{'variant':64s}{'days':>6s}{'mean|dScore|':>13s}{'raw class':>10s}{'label':>8s}")
b0 = pd.Series({k: 1 for k in K}); 
for nm, cc in var.items():
    sc = comp(cc); a, b = sc.notna() & v, None; raw = cls(sc.where(a)); b = filt(raw); br = cls(c.composite_score.where(a)); bf = filt(br); ok = a & b.notna() & bf.notna()
    print(f"{nm:64s}{ok.sum():6d}{(sc-c.composite_score)[ok].abs().mean():13.4f}{(raw!=br)[ok].mean():10.1%}{(b!=bf)[ok].mean():8.1%}")
raw = c.regime_raw.astype(object).where(v, None); a, b = filt(raw), documented(raw); ok = v & a.notna()
print(f"{'documented 3-day filter':64s}{ok.sum():6d}{0:13.4f}{0:10.1%}{(a!=b)[ok].mean():8.1%}")
