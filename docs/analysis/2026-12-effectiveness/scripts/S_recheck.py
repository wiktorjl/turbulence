"""Skeptic's recheck of 4_final_report.md. Written from the documents; imports nothing from the teams' scripts or src/.

  1 score rebuilt from prices for 2025-26, GARCH refitted here (not taken as stored)
  2 rank correlation, score minus VIX, and rank correlation given VIX, 2025-26 and 2009-24 (stationary bootstrap)
  3 forecast loss (QLIKE) for several baselines, with standard error and smallest detectable gain
  4 sizing by share accounting; several readings of the documented sizes; 1/VIX
  5 counts: down days, episodes, 2009, high-VIX days, filter rules
  6 correlation given VIX year by year
Run: TURBULENCE_DATA_DIR=<R>/data python S_recheck.py
"""
import os, warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import rankdata, norm
warnings.filterwarnings('ignore')
D = Path(os.environ['TURBULENCE_DATA_DIR'])
S = {'2025-26': ('2025-01-01', '2026-12-24'), '2025': ('2025-01-01', '2025-12-31'), '2026': ('2026-01-01', '2026-12-24'),
     'from 24 Feb 2026': ('2026-02-24', '2026-12-24'), '2009-24': ('2009-01-01', '2024-12-31')}


def px(t):
    x = pd.read_parquet(D / 'prices' / f'{t}.parquet'); x['date'] = pd.to_datetime(x['date']); return x.set_index('date').sort_index()


def garch_last(r):
    from arch import arch_model
    return arch_model(r * 100, vol='GARCH', p=1, o=1, q=1, dist='t').fit(disp='off', show_warning=False).conditional_volatility[-1] / 100


def frame():
    s = px('SPY'); d = pd.DataFrame({'o': s.open, 'h': s.high, 'l': s.low, 'c': s.close})
    d['vix'] = px('VIX').close.reindex(d.index); d['v3'] = px('VIX3M').close.reindex(d.index)
    sess = 0.5 * np.log(d.h / d.l)**2 - (2 * np.log(2) - 1) * np.log(d.c / d.o)**2
    d['sess'], d['rv'] = sess, sess + np.log(d.o / d.c.shift())**2
    q = pd.read_parquet(D / 'signal_canonical.parquet'); q.index = pd.to_datetime(q.index if 'date' not in q else q.date)
    d['score'], d['label'] = q.composite_score.reindex(d.index), q.regime.reindex(d.index)
    d['code'] = d.label.map({'low': 0, 'normal': 1, 'elevated': 2, 'extreme': 3})
    d['ratio'] = d.vix / d.v3
    d['vixrank'] = d.vix.rolling(252).apply(lambda w: (w < w[-1]).mean(), raw=True)
    for h in (1, 5, 10, 21):
        d[f'f{h}'] = sum(d.rv.shift(-k) for k in range(1, h + 1)) / h
    for h in (1, 5, 21): d[f'p{h}'] = d.rv.rolling(h).mean()
    d['yearvol'] = d.rv.rolling(252).mean()
    return d


def rebuild(d, ex):
    """2025-26 score from prices only. GARCH: 252 log returns ending on the day, last fitted volatility."""
    from sklearn.covariance import LedoitWolf
    lr = np.log(d.c / d.c.shift()).dropna(); i1 = lr.index.searchsorted(pd.Timestamp('2025-01-01')); days = range(i1 - 251, len(lr))
    g = pd.Series(list(ex.map(garch_last, [lr.values[i - 251:i + 1] for i in days], chunksize=20)), lr.index[list(days)])
    R = pd.concat({t: px(t).close.pct_change() for t in ('SPY', 'TLT', 'GLD', 'UUP', 'HYG')}, axis=1).dropna(); k = {}
    for i in range(R.index.searchsorted(g.index[0]), len(R)):
        w = R.values[i - 251:i + 1]; z = w[-1] - w.mean(0); k[R.index[i]] = z @ np.linalg.inv(LedoitWolf().fit(w).covariance_) @ z / 5
    rk = lambda x: x.rolling(252).apply(lambda w: (w < w[-1]).mean(), raw=True)
    k = pd.Series(k).reindex(g.index)
    return (.25 * d.vixrank + .15 * ((d.ratio - .9) / .2).clip(0, 1) + .2 * rk(np.sqrt(252 * d.sess.rolling(30).mean())) + .25 * rk(k) + .15 * rk(g)).loc['2025':]


def sboot(n, mean_block, draws, seed):
    """stationary bootstrap (random block lengths)"""
    g = np.random.default_rng(seed); out = np.empty((draws, n), int); cur = g.integers(0, n, draws)
    for t in range(n):
        out[:, t] = cur; new = g.random(draws) < 1 / mean_block; cur = np.where(new, g.integers(0, n, draws), (cur + 1) % n)
    return out


def corr(a, b):
    a = a - a.mean(-1, keepdims=True); b = b - b.mean(-1, keepdims=True); return (a * b).sum(-1) / np.sqrt((a**2).sum(-1) * (b**2).sum(-1))


def ranks(*x): return [rankdata(v, axis=-1) for v in x]


def part(y, x, z):
    y, x, z = ranks(y, x, z); a, b, c = corr(y, x), corr(y, z), corr(x, z); return (a - b * c) / np.sqrt((1 - b**2) * (1 - c**2))


def ci(v, f='+.2f'): lo, hi = np.percentile(v, [2.5, 97.5]); return f'[{lo:{f}}, {hi:{f}}]'


def ranktest(a):
    d, per, h = a; x = d.loc[slice(*S[per]), [f'f{h}', 'score', 'vix', 'vixrank', 'ratio', 'yearvol']].dropna(); y, s, v, vr, ra, yv = x.T.values
    I = sboot(len(x), 42, 2000, 7 + h); f = lambda i, t: corr(*ranks(y[i], t[i])); J = np.array_split(I, 40); B = lambda fn: np.concatenate([fn(j) for j in J])
    bs, bv, br = (B(lambda j: f(j, t)) for t in (s, v, vr)); al = slice(None); q = lambda t: f(al, t); rel = y / yv
    bp = B(lambda j: part(y[j], s[j], v[j]))
    return (f'  {per:17s} h={h:<2d} n={len(x):<4d} score {q(s):.2f} {ci(bs)}  VIX {q(v):.2f} {ci(bv)}  VIX rank {q(vr):.2f}  score-VIX {q(s) - q(v):+.2f} {ci(bs - bv)}'
            f'  score-VIX rank {q(s) - q(vr):+.2f} {ci(bs - br)}\n{"":26s}score given VIX {part(y, s, v):+.2f} {ci(bp)}'
            f' | vol relative to past year: score {corr(*ranks(rel, s)):.2f} VIX {corr(*ranks(rel, v)):.2f} VIX rank {corr(*ranks(rel, vr)):.2f}')


BASE = {'VIX': ['lv'], 'HAR+VIX': ['l1', 'l5', 'l21', 'lv'], 'VIX+ratio': ['lv', 'ratio']}


def losstest(a):
    d, h = a; x = d.loc['2008-08-29':].copy(); x['lv'] = np.log(x.vix)
    for k in (1, 5, 21): x[f'l{k}'] = np.log(x[f'p{k}'])
    y = np.log(x[f'f{h}'].values); L = {}
    def loss(cols):
        X = np.column_stack([np.ones(len(x)), x[cols].values]); ok = ~(np.isnan(X).any(1) | np.isnan(y)); Z = np.where(ok[:, None], X, 0); u = np.where(ok, y, 0)
        A = np.cumsum(Z[:, :, None] * Z[:, None, :], 0); b = np.cumsum(Z * u[:, None], 0); yy, n = np.cumsum(u**2), np.cumsum(ok); out = np.full(len(x), np.nan)
        for t in range(504 + h, len(x)):
            e = t - h                                                            # last pair whose outcome is complete at t
            k = np.linalg.solve(A[e], b[e]); s2 = (yy[e] - k @ b[e]) / (n[e] - len(k)); f = np.exp(X[t] @ k + s2 / 2); r = x[f'f{h}'].values[t] / f; out[t] = r - np.log(r) - 1
        return pd.Series(out, x.index)
    L['score'] = loss(['score'])
    for k, c in BASE.items(): L[k], L[k + '+score'] = loss(c), loss(c + ['score'])
    L = pd.DataFrame(L).dropna(); out = []
    for per in ('2025-26', '2009-24'):
        l = L.loc[slice(*S[per])]; t = []
        for new, old in [('score', 'VIX')] + [(k + '+score', k) for k in BASE]:
            g = (l[new] - l[old]).values; m = l[old].mean(); e = g - g.mean(); K = int(max(2 * h, 1.3 * len(g)**.5))
            se = np.sqrt((e @ e + 2 * sum((1 - j / (K + 1)) * (e[j:] @ e[:-j]) for j in range(1, K + 1))) / len(g)**2)
            t.append(f'{new} vs {old} {100 * g.mean() / m:+.1f}% (p {2 * norm.sf(abs(g.mean() / se)):.3f}, se {100 * se / m:.1f}, detectable {280 * se / m:.0f}%)')
        out.append(f'  {per} h={h:<2d} ' + ' | '.join(t))
    return '\n'.join(out)


def account(d, w):
    """hold shares and cash; at each open trade to the weight known at the previous close, 1 bp of traded value"""
    o, c, w = d.o.values, d.c.values, w.shift(1).values; r = np.full(len(d), np.nan); wt = r.copy(); sh = cash = None; last = None
    for i in range(1, len(d)):
        if np.isnan(w[i]): continue
        if sh is None: sh, cash, last = w[i] / c[i - 1], 1 - w[i], 1.0
        eq = sh * o[i] + cash; tgt = w[i] * eq / o[i]; fee = 1e-4 * abs(tgt - sh) * o[i]; cash -= (tgt - sh) * o[i] + fee; sh = tgt
        e = sh * c[i] + cash; r[i] = e / last - 1; last = e; wt[i] = w[i]
    return pd.Series(r, d.index), pd.Series(wt, d.index)


def sizing(a):
    d, per = a; out = []; sl = slice(*S[per]); mk = (d.c / d.c.shift() - 1).loc[sl].values; n = len(mk); I = sboot(n, 20, 4000, 3)
    sh = lambda z: z.mean(-1) / z.std(-1, ddof=1) * 252**.5; ann = lambda z: 25200 * z.mean(-1)
    L = {'62.5/25 (report headline)': (.625, .25), '62.5/50 README:268': (.625, .5), '75/50 README:27-28 mild': (.75, .5), '50/25 worked examples': (.5, .25),
         '62.5/0 stand aside': (.625, 0), '50/0 strictest': (.5, 0)}
    R = {k: account(d, d.code.map({0: 1, 1: 1, 2: e, 3: x})) for k, (e, x) in L.items()}
    avg = R['62.5/25 (report headline)'][1].loc[sl].mean(); lo, hi = 1., 100.
    for _ in range(60): m = (lo + hi) / 2; lo, hi = (m, hi) if np.minimum(1, m / d.vix.shift(1).loc[sl]).mean() < avg else (lo, m)
    R['1/VIX same average'] = account(d, np.minimum(1, lo / d.vix)); P = {}
    for k, (r, w) in R.items():
        r, w = r.loc[sl].values, w.loc[sl].values; con = lambda j: mk[j] * w[j].mean(-1, keepdims=True); al = np.arange(n); P[k] = r; c0 = con(al)
        out.append(f'  {per:8s} {k:26s} size {w.mean():.0%} ret {ann(r):.1f} vol {1587.45 * r.std(ddof=1):.1f} | gap {ann(r) - ann(c0):+.1f} {ci(ann(r[I]) - ann(con(I)), "+.1f")}'
                   f'  Sharpe {sh(r) - sh(c0):+.2f} {ci(sh(r[I]) - sh(con(I)))}  vol {1587.45 * (r.std() - c0.std()):+.1f} {ci(1587.45 * (r[I].std(-1) - con(I).std(-1)), "+.1f")}')
    a_, b_ = P['62.5/25 (report headline)'], P['1/VIX same average']
    out.append(f'  {per:8s} label 62.5/25 minus 1/VIX: {ann(a_) - ann(b_):+.1f} {ci(ann(a_[I]) - ann(b_[I]), "+.1f")}  Sharpe {sh(a_) - sh(b_):+.2f} {ci(sh(a_[I]) - sh(b_[I]))}')
    return '\n'.join(out)


if __name__ == '__main__':
    d = frame()
    with ProcessPoolExecutor(6) as ex:
        e = (rebuild(d, ex) - d.score.loc['2025':]).abs(); print(f'1 REBUILD 2025-26, own GARCH fits: {e.notna().sum()} days, largest difference {e.max():.1e}\n')
        print('2 RANK CORRELATION'); print('\n'.join(ex.map(ranktest, [(d, p, h) for p in ('2025-26', 'from 24 Feb 2026', '2009-24') for h in (1, 5, 10, 21)])))
        print('\n3 FORECAST LOSS (negative = the score helps)'); print('\n'.join(ex.map(losstest, [(d, h) for h in (1, 5, 10, 21)])))
        print('\n4 SIZING'); print('\n'.join(ex.map(sizing, [(d, p) for p in ('2025-26', '2009-24')])))
    print('\n5 COUNTS'); lr = np.log(d.c / d.c.shift()); cut = lr.loc['2009':'2024'].quantile(.05); nx = lr.shift(-1)
    for p in ('2025-26', '2009-24'):
        x = d.loc[slice(*S[p])]; n_ = nx.loc[x.index].dropna(); on = x.code.loc[n_.index] >= 2; big = n_ <= cut
        print(f'  {p}: large down day after {100 * big[on].mean():.1f}% of flagged days ({big[on].sum()}/{on.sum()}), {100 * big[~on].mean():.1f}% of others ({big[~on].sum()}/{(~on).sum()}), {100 * big.mean():.1f}% of all')
    x = d.loc['2025':]; ext = x.index[x.code == 3]; runs = (x.code == 3).astype(int).diff().eq(1); print('  extreme days', len(ext), 'runs starting', [str(t.date()) for t in x.index[runs]])
    print('  next-day SPY after extreme, bp', round(1e4 * (d.c.shift(-1) / d.c - 1).loc[ext].mean(), 1))
    y9 = d.loc['2009']; print('  2009 mean VIX', round(y9.vix.mean(), 1), y9.label.value_counts().to_dict())
    for p in (('2008', '2026'), ('2025', '2026')):
        z = d.loc[p[0]:p[1]].dropna(subset=['code']); hi = z[z.vix >= 25]; print('  ', p, 'VIX>=25', len(hi), 'low/normal', int((hi.code < 2).sum()))
    s = d.score.dropna(); raw = np.digitize(s, [.25, .5, .75]); lab = d.code.loc[s.index]
    def rule(k, same):
        cur, run, out, prev = None, 0, [], None
        for v in raw[2:]:
            if cur is None: cur = v
            elif v == cur: run = 0
            else:
                run = run + 1 if (run and (not same or v == prev)) else 1
                if run == k: cur, run = v, 0
            prev = v; out.append(cur)
        return np.array(out)
    b, band = None, []
    for v in s.values[2:]:
        if b is None: b = int(np.digitize(v, [.25, .5, .75]))
        while b < 3 and v >= [.25, .5, .75][b] + .1: b += 1
        while b > 0 and v < [.25, .5, .75][b - 1] - .1: b -= 1
        band.append(b)
    ch = lambda z: int((np.diff(z) != 0).sum()); two, three = rule(2, False), rule(3, True); lb = lab.values[2:]
    print(f'  filter: stored changes {ch(lb)}; two-day rule matches {np.mean(two == lb):.4f}; documented rule changes {ch(three)}, differs on {(three != lb).sum()}; +/-0.10 band changes {ch(np.array(band))}')
    print('\n6 SCORE GIVEN VIX BY YEAR, 5 days'); t = {}
    for y in range(2009, 2027):
        z = d.loc[str(y), ['f5', 'score', 'vix']].dropna(); t[y] = part(z.f5.values, z.score.values, z.vix.values)
    print('  ' + '  '.join(f'{k} {v:+.2f}' for k, v in t.items()))
