"""C2 shared code: data loading, ES roll handling, exposure ladders, accounting, bootstrap.
Timeline: signal w[t] is known at the close of day t.
  next_open : traded at open t+1.  next_close: traded at close t+1.
  same_close: traded at close t (idealised).  lookahead: w[t] earns day t's own return (cheating, for checks only)."""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get('TURBULENCE_DATA_DIR') or os.path.join(HERE, '..', 'data')                      # frozen inputs
WORK = os.environ.get('TURBULENCE_WORK_DIR') or os.path.join(HERE, '..', 'data', 'work')      # intermediate files and logs
os.makedirs(WORK, exist_ok=True)
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
P0, P1, C0, C1_ = '2025-01-01', '2026-12-24', '2009-01-01', '2024-12-31'
LADDERS = {'light': (1, 1, .75, .5), 'mid': (1, 1, .625, .25), 'heavy': (1, 1, .5, 0)}
REG = ['low', 'normal', 'elevated', 'extreme']
COST = {'SPY': 1e-4, 'ES': .5e-4}

def px(t):
    x = pd.read_parquet(f'{D}/prices/{t}.parquet'); x['date'] = pd.to_datetime(x['date'])
    return x.set_index('date')[['open', 'high', 'low', 'close']]

def signal():
    return pd.read_parquet(f'{D}/signal_canonical.parquet')

def legs(p):
    """overnight and intraday simple returns; (1+on)(1+id) = close-to-close"""
    return pd.DataFrame({'on': p.open / p.close.shift(1) - 1, 'id': p.close / p.open - 1})

def roll_days(idx):
    """last trading day <= third Friday of Mar/Jun/Sep/Dec, and the trading day after it"""
    out = []
    for y in range(idx[0].year, idx[-1].year + 1):
        for m in (3, 6, 9, 12):
            f = pd.date_range(f'{y}-{m}-15', f'{y}-{m}-21', freq='W-FRI')[0]
            k = idx.searchsorted(f, side='right') - 1
            if 0 < k < len(idx) - 1 and idx[k] >= f - pd.Timedelta(days=4): out.append((idx[k], idx[k + 1]))
    return out

def es_legs(idx, adjust=True):
    """ES=F legs on SPY dates. yfinance keeps the expiring contract to its last morning, then jumps to the next one.
    On expiry day and the day after, the day's total return is replaced by the S&P 500 price return less average carry."""
    es, gs = px('ES=F').reindex(idx), px('GSPC').reindex(idx)
    L = legs(es); tot = (1 + L.on) * (1 + L.id) - 1; g = gs.close.pct_change()
    basis = np.log(es.close / gs.close)
    miss = es.close.isna() | es.close.shift(1).isna()
    L.loc[miss, 'on'] = 0.; L.loc[miss, 'id'] = g[miss]
    L = L.fillna(0.)  # first row only
    if adjust:
        for a, b in roll_days(idx):
            i = idx.get_loc(a)
            if i < 65: continue
            carry = -(basis.iloc[i - 8:i - 2].median() - basis.iloc[i - 58:i - 52].median()) / 50  # per day, from the expiring contract
            carry = np.clip(carry, -5e-4, 5e-4)
            L.loc[a, 'id'] = (1 + g[a] - carry) / (1 + L.on[a]) - 1      # expiry day: keep the overnight leg
            L.loc[b, 'on'] = (1 + g[b] - carry) / (1 + L.id[b]) - 1      # next day: keep the intraday leg (new contract)
    return L

def expo(reg, ladder='mid'):
    m = dict(zip(REG, LADDERS[ladder] if isinstance(ladder, str) else ladder)); return reg.map(m).astype(float)

def simulate(L, w, cost, mode='next_open'):
    """Dollar accounting, rebalanced to target each day. Returns daily net return, traded notional/equity."""
    on, idr, w = L.on.values, L.id.values, w.reindex(L.index).values
    n = len(on); E, N = 1.0, 0.0; R = np.full(n, np.nan); T = np.zeros(n)
    for t in range(n):
        if np.isnan(on[t]): continue
        E0 = E
        if mode == 'lookahead':
            N = np.nan_to_num(w[t]) * E; E += N * ((1 + on[t]) * (1 + idr[t]) - 1); R[t] = E / E0 - 1; continue
        E += N * on[t]; N *= 1 + on[t]
        def trade(tgt):
            nonlocal E, N
            tr = abs(tgt * E - N); E -= cost * tr; N = tgt * E; T[t] = tr / E
        if mode == 'next_open' and t >= 1 and w[t - 1] == w[t - 1]: trade(w[t - 1])
        E += N * idr[t]; N *= 1 + idr[t]
        if mode == 'next_close' and t >= 1 and w[t - 1] == w[t - 1]: trade(w[t - 1])
        if mode == 'same_close' and w[t] == w[t]: trade(w[t])
        R[t] = E / E0 - 1
    return pd.Series(R, L.index), pd.Series(T, L.index)

def held(w, mode='next_open'):
    """exposure after the day's trade, used for average exposure"""
    return w.shift({'next_open': 1, 'next_close': 1, 'same_close': 0, 'lookahead': 0}[mode])

def mdd(r, axis=0):
    c = np.cumsum(np.log1p(r), axis=axis); c = np.concatenate([np.zeros_like(np.take(c, [0], axis)), c], axis)
    return np.expm1((c - np.maximum.accumulate(c, axis)).min(axis))

def stats(r, T=None, w=None):
    r = np.asarray(r); q = np.quantile(r, .05)
    d = dict(ret=r.mean() * 252, cagr=np.prod(1 + r) ** (252 / len(r)) - 1, vol=r.std(ddof=1) * 252 ** .5,
             sharpe=r.mean() / r.std(ddof=1) * 252 ** .5, mdd=mdd(r), es5=r[r <= q].mean())
    if T is not None: d['turn'] = np.asarray(T).mean() * 252
    if w is not None: d['expo'] = np.asarray(w).mean()
    return d

def solve_k(f, target, lo=1e-6, hi=1e3):
    for _ in range(200):
        m = (lo * hi) ** .5
        if f(m) < target: lo = m
        else: hi = m
    return m

def boot_idx(n, block, B, rng):
    k = int(np.ceil(n / block)); st = rng.integers(0, n, (B, k))
    return ((st[:, :, None] + np.arange(block)) % n).reshape(B, -1)[:, :n]

def boot_vs_const(rs, ra, w, block=20, B=10000, seed=7, chunk=500):
    """strategy minus constant exposure, the constant re-matched to mean(w) inside each draw. Point estimate + draws."""
    rs, ra, w = map(np.asarray, (rs, ra, w)); rng = np.random.default_rng(seed)
    def f(a, b, e):
        c = b * e.mean(1, keepdims=True); sa, sc = a.std(1, ddof=1), c.std(1, ddof=1)
        return np.column_stack([(a.mean(1) - c.mean(1)) * 252, a.mean(1) / sa * 252 ** .5 - c.mean(1) / sc * 252 ** .5,
                                (sa - sc) * 252 ** .5, mdd(a, 1) - mdd(c, 1)])
    pt = f(rs[None], ra[None], w[None])[0]; out = []
    for _ in range(0, B, chunk):
        i = boot_idx(len(rs), block, chunk, rng); out.append(f(rs[i], ra[i], w[i]))
    return pd.Series(pt, ['d_ret', 'd_sharpe', 'd_vol', 'd_mdd']), pd.DataFrame(np.vstack(out), columns=['d_ret', 'd_sharpe', 'd_vol', 'd_mdd'])

def boot_pair(ra, rb, block=20, B=10000, seed=7):
    """strategy a minus strategy b on paired days: annualised mean and Sharpe differences"""
    ra, rb = np.asarray(ra), np.asarray(rb); rng = np.random.default_rng(seed); out = []
    f = lambda a, b: np.column_stack([(a - b).mean(1) * 252, (a.mean(1) / a.std(1, ddof=1) - b.mean(1) / b.std(1, ddof=1)) * 252 ** .5])
    for _ in range(0, B, 500): i = boot_idx(len(ra), block, 500, rng); out.append(f(ra[i], rb[i]))
    return f(ra[None], rb[None])[0], np.vstack(out)

def ci(x): return np.quantile(x, [.025, .975])

def shifts(on, idr, u, cost):
    """all circular shifts of the held-exposure path u (intraday exposure on each day). Row 0 = unshifted."""
    n = len(u); rows = []
    for k in range(n):
        v = np.roll(u, k); p = np.roll(v, 1); r = p * on + v * idr * (1 + p * on) - cost * np.abs(v - p)
        rows.append((r.mean() * 252, r.mean() / r.std(ddof=1) * 252 ** .5, r.std(ddof=1) * 252 ** .5, mdd(r)))
    return pd.DataFrame(rows, columns=['ret', 'sharpe', 'vol', 'mdd'])
