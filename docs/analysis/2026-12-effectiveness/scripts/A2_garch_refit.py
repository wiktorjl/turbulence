"""A2: refit the repo's GJR-GARCH on every rolling window and keep what rolling_garch_volatility throws away:
sigma_t (what the code stores), sigma_{t+1|t} (the actual next-day forecast), parameters, convergence flag.
Usage: python A2_garch_refit.py OUT.parquet   (about 2 min with 3 processes)"""
import sys, os, warnings; warnings.filterwarnings('ignore')
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from turbulence.tier2 import fit_gjr_garch
D = os.environ['TURBULENCE_DATA_DIR']
def one(w):
    res, cv = fit_gjr_garch(w)
    p = res.params; s = res.conditional_volatility.iloc[-1]; e = w.iloc[-1]*100 - p['mu']
    nxt = p['omega'] + (p['alpha[1]'] + p['gamma[1]']*(e < 0))*e*e + p['beta[1]']*s*s
    return dict(sigma_t=cv.iloc[-1], sigma_next=np.sqrt(nxt)/100, flag=res.convergence_flag, **p.to_dict())
def chunk(a):
    r, lo, hi = a
    return pd.DataFrame([one(r.iloc[max(0, i-251):i+1]) for i in range(lo, hi)], index=r.index[lo:hi])
if __name__ == '__main__':
    c = pd.read_parquet(f'{D}/signal_canonical.parquet')
    r = np.log(c.close/c.close.shift(1)).dropna()
    edges = np.linspace(99, len(r), 25).astype(int)
    with ProcessPoolExecutor(3) as ex:
        g = pd.concat(ex.map(chunk, [(r, a, b) for a, b in zip(edges[:-1], edges[1:])]))
    g.to_parquet(sys.argv[1])
    print('rows', len(g), 'max |sigma_t - canonical garch_vol|', (g.sigma_t - c.garch_vol).abs().max())
    print('non-zero convergence flags', int((g.flag != 0).sum()))
    # check the hand-written recursion against arch's own forecast()
    for i in (500, 2500, 5000):
        w = r.iloc[i-251:i+1]; res, _ = fit_gjr_garch(w)
        f = float(np.sqrt(res.forecast(horizon=1, reindex=False).variance.iloc[-1, 0])/100)
        print(r.index[i].date(), 'arch forecast', round(f, 8), 'recursion', round(g.sigma_next.loc[r.index[i]], 8), 'stored', round(g.sigma_t.loc[r.index[i]], 8))
