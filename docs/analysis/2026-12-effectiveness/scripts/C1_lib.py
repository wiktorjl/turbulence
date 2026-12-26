"""C1 shared pieces: targets (strictly after t), benchmarks, block bootstrap, HAC, expanding-window forecasts."""
import os
import numpy as np, pandas as pd
from scipy.stats import rankdata, norm, t as tdist
import statsmodels.api as sm
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(os.environ.get('TURBULENCE_DATA_DIR') or os.path.join(HERE, '..', 'data'), '')          # frozen inputs
W = os.path.join(os.environ.get('TURBULENCE_WORK_DIR') or os.path.join(HERE, '..', 'data', 'work'), '')  # intermediate files and logs
os.makedirs(W, exist_ok=True)
H = (1, 5, 10, 21)
COMP = ['vix_percentile', 'vix_term_structure', 'realized_vol_percentile', 'turbulence_percentile', 'garch_vol_percentile']
WT = dict(zip(COMP, (.25, .15, .20, .25, .15)))
LAB = ['low', 'normal', 'elevated', 'extreme']
SAMP = {'2025-26': ('2025-01-01', '2026-12-24'), '2025': ('2025-01-01', '2025-12-31'),
        '2026': ('2026-01-01', '2026-12-24'), '2009-24': ('2009-01-01', '2024-12-31')}

def fwd(s, h, how='mean'):
    """Aggregate s over t+1..t+h, indexed at t."""
    return getattr(s.rolling(h), how)().shift(-h)

def build():
    d = pd.read_parquet(D + 'signal_canonical.parquet')
    o, hi, lo, c = d.open, d.high, d.low, d.close
    on, co, hl = np.log(o/c.shift()), np.log(c/o), np.log(hi/lo)
    gk = .5*hl**2 - (2*np.log(2)-1)*co**2
    d['r'] = np.log(c/c.shift())
    d['v'] = 252*(on**2 + gk)                # primary daily variance, annualised
    d['v_cc'], d['v_gk'] = 252*d.r**2, 252*gk
    rs = np.log(hi/o)*np.log(hi/c) + np.log(lo/o)*np.log(lo/c)
    for h in H:
        d[f'V{h}'] = fwd(d.v, h); d[f'Vcc{h}'] = fwd(d.v_cc, h); d[f'Vgk{h}'] = fwd(d.v_gk, h)
        d[f'R{h}'] = fwd(d.r, h, 'sum')
        if h >= 5:
            k = .34/(1.34 + (h+1)/(h-1))
            yz = 252*(on.rolling(h).var() + k*co.rolling(h).var() + (1-k)*rs.rolling(h).mean())
            d[f'Vyz{h}'] = yz.shift(-h)
            cl = c.values; m = np.full(len(d), np.nan)
            for i in range(len(d)-h):
                p = cl[i:i+h+1]; m[i] = (p/np.maximum.accumulate(p)-1).min()
            d[f'MDD{h}'] = m
        d[f'P{h}'] = d.v.rolling(h).mean()   # past, t-h+1..t
    d['P252'] = d.v.rolling(252).mean()
    for h in H: d[f'Vrel{h}'] = d[f'V{h}']/d.P252
    d['range1'] = hl.shift(-1)
    base = d.loc['2009':'2024', 'r']
    d.attrs['dn'], d.attrs['ab'] = base.quantile(.05), base.abs().quantile(.90)
    r1 = d.r.shift(-1); ok = r1.notna()
    d['dn1'] = (r1 <= d.attrs['dn']).where(ok).astype(float)
    d['ab1'] = (r1.abs() >= d.attrs['ab']).where(ok).astype(float)
    d['std1'] = (r1/(d.vix/100/np.sqrt(252)) <= -1.5).where(ok).astype(float)
    for h in (5, 21): d[f'dn{h}'] = fwd((d.r <= d.attrs['dn']).astype(float), h, 'max')
    d['lvix'], d['ratio'] = np.log(d.vix/100), d.vix_term_structure_ratio
    d['lp1'], d['lp5'], d['lp21'], d['lp252'] = (.5*np.log(d[f'P{h}']) for h in (1, 5, 21, 252))
    d['lgarch_repo'] = np.log(d.garch_vol*np.sqrt(252))
    d['lab'] = d.regime.map({k: i for i, k in enumerate(LAB)}).astype(float)
    d['lab_raw'] = d.regime_raw.map({k: i for i, k in enumerate(LAB)}).astype(float)
    try:
        g = pd.read_parquet(W+'garch252.parquet'); g2 = pd.read_parquet(W+'garch1000.parquet')
        for h in H: d[f'lgjr{h}'] = .5*np.log(g[f'g{h}']); d[f'lgjrL{h}'] = .5*np.log(g2[f'g{h}'])
    except FileNotFoundError: print('no garch files yet')
    return d

def cut(d, s): return d.loc[SAMP[s][0]:SAMP[s][1]]

# ---------- block bootstrap ----------
def mbb_idx(T, block, B, rng):
    n = int(np.ceil(T/block)); st = rng.integers(0, T-block+1, (B, n))
    return (st[:, :, None] + np.arange(block)).reshape(B, -1)[:, :T]

def boot(X, fn, block=42, B=2000, seed=1):
    X = np.asarray(X, float); rng = np.random.default_rng(seed); out = []
    for k in range(0, B, 250): out.append(fn(X[mbb_idx(len(X), block, 250, rng)]))
    return np.concatenate(out)

def spear(Z):
    """Z (B,T,2+k): Spearman of col0,col1, partialling out the ranks of the remaining columns."""
    R = rankdata(Z, axis=1); R = R - R.mean(1, keepdims=True)
    if Z.shape[2] > 2:
        C = R[:, :, 2:]; Y = R[:, :, :2]
        G = np.linalg.pinv(np.einsum('bti,btj->bij', C, C)); R = Y - C @ (G @ np.einsum('bti,btj->bij', C, Y))
    a, b = R[..., 0], R[..., 1]
    return (a*b).sum(1)/np.sqrt((a*a).sum(1)*(b*b).sum(1))

def auc(Z):
    """col0 score, col1 binary event."""
    r = rankdata(Z[..., 0], axis=1); y = Z[..., 1]; n1 = y.sum(1); n0 = y.shape[1]-n1
    with np.errstate(all='ignore'): return ((r*y).sum(1) - n1*(n1+1)/2)/(n1*n0)

def ci(X, fn, block=42, B=2000):
    X = np.asarray(X, float); X = X[~np.isnan(X).any(1)]
    e = float(fn(X[None])[0]); b = boot(X, fn, block, B); b = b[~np.isnan(b)]
    lo, hi = np.percentile(b, [2.5, 97.5]); return e, lo, hi, len(X), 2*min((b <= 0).mean(), (b >= 0).mean())

def f(e): return f"{e[0]:+.2f} [{e[1]:+.2f}, {e[2]:+.2f}]"

def neff(x, y):
    m = ~(np.isnan(x) | np.isnan(y)); x, y = rankdata(x[m]), rankdata(y[m]); T = len(x); s = 0
    x, y = x-x.mean(), y-y.mean()
    for k in range(1, T//3):
        p = (x[k:]@x[:-k])/(x@x)*(y[k:]@y[:-k])/(y@y)
        if p <= 0: break
        s += p
    return T/(1+2*s)

def hac_lag(T, h): return int(max(2*h, round(1.3*np.sqrt(T))))

def reg(y, X, h):
    df = pd.concat([y.rename('y'), X], axis=1).dropna(); X = sm.add_constant(df.drop(columns='y'))
    return sm.OLS(df.y, X).fit(cov_type='HAC', cov_kwds={'maxlags': hac_lag(len(df), h), 'use_correction': True})

def boot_beta(y, X, j, block=42, B=2000):
    df = pd.concat([y.rename('y'), X], axis=1).dropna(); A = np.column_stack([np.ones(len(df)), df.drop(columns='y').values, df.y.values])
    def fn(Z):
        x, yy = Z[..., :-1], Z[..., -1:]
        return np.linalg.solve(np.einsum('bti,btj->bij', x, x)+1e-10*np.eye(x.shape[2]), np.einsum('bti,btj->bij', x, yy))[:, j+1, 0]
    b = boot(A, fn, block, B); return np.percentile(b, [2.5, 97.5])

# ---------- expanding-window forecasts of variance ----------
def oos(d, cols, h, tgt='V', start='2008-08-29', minn=504, roll=None):
    x = d.loc[start:]; y = np.log(x[f'{tgt}{h}'].replace(0, np.nan)).values
    X = np.column_stack([np.ones(len(x))]+[x[c].values for c in cols]); ok = ~(np.isnan(X).any(1) | np.isnan(y))
    X0, y0 = np.where(ok[:, None], X, 0), np.where(ok, y, 0)
    XX = np.cumsum(np.einsum('ti,tj->tij', X0, X0), 0); Xy = np.cumsum(X0*y0[:, None], 0); yy = np.cumsum(y0**2); n = np.cumsum(ok)
    out = np.full(len(x), np.nan)
    for t in range(h, len(x)):
        a, b_, c_, m = XX[t-h], Xy[t-h], yy[t-h], n[t-h]      # pairs s <= t-h: outcome complete by t
        if roll and t-h-roll >= 0: a, b_, c_, m = a-XX[t-h-roll], b_-Xy[t-h-roll], c_-yy[t-h-roll], m-n[t-h-roll]
        if m < minn or np.isnan(X[t]).any(): continue
        be = np.linalg.solve(a, b_); s2 = (c_-be@b_)/(m-len(be)); out[t] = np.exp(X[t]@be+.5*s2)
    return pd.Series(out, x.index)

def qlike(v, fc): return v/fc-np.log(v/fc)-1

def dm(l1, l2, h):
    """Mean loss difference l1-l2 (negative: first model better), HAC t with HLN correction, p."""
    x = (l1-l2).dropna().values; T = len(x); L = hac_lag(T, h); e = x-x.mean()
    s = e@e/T + 2*sum((1-k/(L+1))*(e[k:]@e[:-k])/T for k in range(1, L+1))
    t = x.mean()/np.sqrt(s/T)*np.sqrt((T+1-2*h+h*(h-1)/T)/T); return x.mean(), t, 2*tdist.sf(abs(t), T-1), T

def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); m = len(p); a = np.empty(m); c = 0
    for i, k in enumerate(o): c = max(c, (m-i)*p[k]); a[k] = min(1, c)
    return a
