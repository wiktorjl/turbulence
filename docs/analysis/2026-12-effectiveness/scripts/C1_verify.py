"""C1 second method: independent re-derivation of two headline numbers. Uses no C1_lib code; prices from the raw SPY/ES files, plain loops, statsmodels OLS."""
import os
import numpy as np, pandas as pd, statsmodels.api as sm
D = os.path.join(os.environ.get('TURBULENCE_DATA_DIR') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data'), '')
sig = pd.read_parquet(D+'signal_canonical.parquet')[['composite_score', 'vix']]
def px(t):
    p = pd.read_parquet(f'{D}prices/{t}.parquet'); p['date'] = pd.to_datetime(p['date']); return p.drop_duplicates('date').set_index('date').sort_index()
spy, es = px('SPY'), px('ES=F'); days = list(spy.index); pos = {t: i for i, t in enumerate(days)}
O, Hh, Ll, C = (spy[c].tolist() for c in ('open', 'high', 'low', 'close'))
def dayvar(i): return np.log(O[i]/C[i-1])**2 + .5*np.log(Hh[i]/Ll[i])**2 - (2*np.log(2)-1)*np.log(C[i]/O[i])**2
dv = [np.nan]+[dayvar(i) for i in range(1, len(days))]
def rv(i, h): return 252*sum(dv[i+1:i+h+1])/h if i+h < len(days) else np.nan
def sp(a, b):      # Spearman from the average-rank definition
    a, b = pd.Series(a).rank().values, pd.Series(b).rank().values; return np.corrcoef(a, b)[0, 1]
T = [t for t in sig.loc['2025-01-01':'2026-12-24'].index]
for h in (1, 5, 10, 21):
    y = np.array([rv(pos[t], h) for t in T]); m = ~np.isnan(y); print(f'h={h} SPY raw-loop Spearman comp {sp(sig.composite_score[T].values[m], y[m]):+.4f}  VIX {sp(sig.vix[T].values[m], y[m]):+.4f} n={m.sum()}')
pk = (np.log(es.high/es.low)**2/(4*np.log(2))).dropna(); ei = pk.index    # ES 23h-bar Parkinson variance: different instrument and estimator
for h in (1, 5, 10, 21):
    y = np.array([pk[ei > t].iloc[:h].mean() if (ei > t).sum() >= h else np.nan for t in T]); m = ~np.isnan(y); print(f'h={h} ES Parkinson Spearman comp {sp(sig.composite_score[T].values[m], y[m]):+.4f}  VIX {sp(sig.vix[T].values[m], y[m]):+.4f} n={m.sum()}')
A = sig.loc['2008-08-29':]; h = 5; idx = [pos[t] for t in A.index]; y = np.array([rv(i, h) for i in idx]); lx, cs = np.log(A.vix.values/100), A.composite_score.values
res = []
for k, t in enumerate(A.index):
    if t < pd.Timestamp('2025-01-01') or np.isnan(y[k]): continue
    tr = slice(0, k-h+1); q = []
    for X in (np.column_stack([lx]), np.column_stack([lx, cs])):
        f = sm.OLS(np.log(y[tr]), sm.add_constant(X[tr])).fit(); fc = np.exp(f.params @ np.r_[1, X[k]] + f.mse_resid/2); q.append(y[k]/fc-np.log(y[k]/fc)-1)
    res.append(q)
res = np.array(res); print('h=5 QLIKE VIX, VIX+comp (statsmodels daily refit):', res.mean(0).round(5), 'change %.2f%%' % (100*(res[:, 1].mean()/res[:, 0].mean()-1)), 'n', len(res))
