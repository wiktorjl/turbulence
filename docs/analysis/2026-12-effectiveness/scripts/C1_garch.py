"""C1: proper h-step GJR-GARCH(1,1)-t variance forecasts made at close t (repo's garch_vol is sigma_t given t-1).
Usage: C1_garch.py WINDOW (252 and 1000 are both needed); writes garch<WINDOW>.parquet to the work directory. Same model as tier2.fit_gjr_garch, rolling window, analytic forecasts."""
import os, sys, warnings
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from arch import arch_model
from C1_lib import D, W
warnings.filterwarnings('ignore')
def one(a):
    x, w, idx = a; out = []
    for i in idx:
        try:
            r = arch_model(x[i-w+1:i+1], vol='GARCH', p=1, o=1, q=1, dist='t').fit(disp='off', show_warning=False)
            f = r.forecast(horizon=21, reindex=False).variance.values[-1]
            out.append([i, r.conditional_volatility[-1]] + [f[:h].mean() for h in (1, 5, 10, 21)])
        except Exception:
            out.append([i] + [np.nan]*5)
    return out
if __name__ == '__main__':
    w = int(sys.argv[1])
    d = pd.read_parquet(D+'signal_canonical.parquet'); r = 100*np.log(d.close/d.close.shift(1)); x = r.values
    idx = np.arange(max(w, 252), len(x))
    with ProcessPoolExecutor(3) as ex:
        res = [y for z in ex.map(one, [(x, w, c) for c in np.array_split(idx, 30)]) for y in z]
    o = pd.DataFrame(res, columns=['i', 'sig_t', 'g1', 'g5', 'g10', 'g21']); o.index = d.index[o.pop('i').astype(int)]
    o[['g1', 'g5', 'g10', 'g21']] *= 252/1e4          # annualised variance
    o['sig_t'] /= 100
    o.to_parquet(f'{W}garch{w}.parquet'); print(o.isna().sum().to_dict(), (o.sig_t/d.garch_vol).describe())
