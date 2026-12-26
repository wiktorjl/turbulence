"""Skeptic, round 2: the numbers the changed verdict rests on. Uses only S_recheck.py (my own code) and the frozen data.

  1 score's rank correlation with later volatility, holding one or more measures fixed (regression on ranks, residuals correlated)
  2 forecast error change from adding the score to each baseline, with 1.96-standard-error brackets
  3 shifted copies of the score as a placebo for part 1
  4 falls and rises after flagged days, and a VIX cut-off flagging as many days
  5 volatility relative to the past year, including VIX divided by past-year volatility and the bare divisor
  6 1/VIX, 1/ATR and label sizing: return gap and spread of risk
Run: TURBULENCE_DATA_DIR=<R>/data python S_round2.py
"""
from S_recheck import *


def multi(y, x, Z):
    """rank correlation of y and x after removing the ranks of every column in Z; works on stacked draws"""
    R = ranks(y, x, *Z); R = [r - r.mean(-1, keepdims=True) for r in R]; Q = []
    for z in R[2:]:
        for q in Q: z = z - (z * q).sum(-1, keepdims=True) * q
        Q.append(z / np.sqrt((z * z).sum(-1, keepdims=True)))
    a, b = R[:2]
    for q in Q: a, b = a - (a * q).sum(-1, keepdims=True) * q, b - (b * q).sum(-1, keepdims=True) * q
    return corr(a, b)


HOLD = {'VIX': ['vix'], 'VIX, VIX/VIX3M': ['vix', 'ratio'], 'VIX, VIX rank': ['vix', 'vixrank'], 'VIX, rank, VIX/VIX3M': ['vix', 'vixrank', 'ratio'], 'VIX, past 21d vol': ['vix', 'p21']}


def partial(a):
    d, per, h = a; x = d.loc[slice(*S[per]), [f'f{h}', 'score', 'equal', 'nokl', 'vix', 'ratio', 'vixrank', 'p21']].dropna(); v = {c: x[c].values for c in x}; y = v[f'f{h}']
    J = np.array_split(sboot(len(x), 42, 2000, 100 + h), 50); o = []
    for k, Z in HOLD.items():
        f = lambda i, s='score', Z=Z: multi(y[i], v[s][i], [v[z][i] for z in Z]); o.append(f'{k}: {f(slice(None)):+.2f} {ci(np.concatenate([f(j) for j in J]))}')
    al = slice(None); r = lambda i: multi(y[i], v['vixrank'][i], [v['vix'][i]])
    o.append(f'[VIX rank given VIX {r(al):+.2f} {ci(np.concatenate([r(j) for j in J]))}; given VIX: equal weights {multi(y, v["equal"], [v["vix"]]):+.2f}, no turbulence {multi(y, v["nokl"], [v["vix"]]):+.2f}]')
    return f'  {per:8s} h={h:<2d} ' + ' | '.join(o)


BASES = {'VIX': ['lv'], 'recent vol+VIX': ['l1', 'l5', 'l21', 'lv'], 'VIX+ratio': ['lv', 'ratio'], 'VIX+rank': ['lv', 'vixrank'], 'VIX+rank+ratio': ['lv', 'vixrank', 'ratio']}


def error(a):
    d, h = a; x = d.loc['2008-08-29':].copy(); x['lv'] = np.log(x.vix); y = np.log(x[f'f{h}'].values)
    for k in (1, 5, 21): x[f'l{k}'] = np.log(x[f'p{k}'])
    def loss(cols):
        X = np.column_stack([np.ones(len(x)), x[cols].values]); ok = ~(np.isnan(X).any(1) | np.isnan(y)); Z = np.where(ok[:, None], X, 0); u = np.where(ok, y, 0)
        A, b, yy, n = np.cumsum(Z[:, :, None] * Z[:, None, :], 0), np.cumsum(Z * u[:, None], 0), np.cumsum(u**2), np.cumsum(ok); out = np.full(len(x), np.nan)
        for t in range(504 + h, len(x)):
            e = t - h; k = np.linalg.solve(A[e], b[e]); r = x[f'f{h}'].values[t] / np.exp(X[t] @ k + (yy[e] - k @ b[e]) / (n[e] - len(k)) / 2); out[t] = r - np.log(r) - 1
        return pd.Series(out, x.index)
    L = {k + s: loss(c + e) for k, c in BASES.items() for s, e in (('', []), ('+score', ['score']))}; L['score'] = loss(['score']); L = pd.DataFrame(L).dropna(); o = []
    for per in ('2025-26', '2009-24'):
        l = L.loc[slice(*S[per])]; t = []
        for new, old in [('score', 'VIX')] + [(k + '+score', k) for k in BASES] + [('VIX+rank', 'VIX')]:
            g = (l[new] - l[old]).values; m = l[old].mean() / 100; e = g - g.mean(); K = int(max(2 * h, 1.3 * len(g)**.5))
            se = np.sqrt((e @ e + 2 * sum((1 - j / (K + 1)) * (e[j:] @ e[:-j]) for j in range(1, K + 1))) / len(g)**2) / m; c = g.mean() / m
            t.append(f'{new} vs {old} {c:+.1f}% [{c - 1.96 * se:+.1f}, {c + 1.96 * se:+.1f}] det {2.8 * se:.0f}%')
        o.append(f'  {per} (from {l.index[0].date()}) h={h:<2d} ' + ' | '.join(t))
    return '\n'.join(o)


if __name__ == '__main__':
    d = frame(); q = pd.read_parquet(D / 'signal_canonical.parquet').reindex(d.index)
    P = q[['vix_percentile', 'vix_term_structure', 'realized_vol_percentile', 'turbulence_percentile', 'garch_vol_percentile']]; w = np.array([.25, .15, .2, .25, .15])
    assert np.nanmax(abs(P.values @ w - d.score)) < 1e-9
    d['equal'] = P.mean(axis=1, skipna=False); d['nokl'] = (d.score - .25 * P.turbulence_percentile) / .75
    tr = pd.concat([d.h - d.l, (d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs()], axis=1).max(axis=1); d['atr'] = tr.rolling(14).mean() / d.c
    with ProcessPoolExecutor(6) as ex:
        print('1 SCORE WITH OTHER MEASURES HELD FIXED'); print('\n'.join(ex.map(partial, [(d, p, h) for p in ('2025-26', '2009-24') for h in (1, 5, 10, 21)])))
        print('\n2 FORECAST ERROR'); print('\n'.join(ex.map(error, [(d, h) for h in (1, 5, 10, 21)])))
    print('  equal weights given VIX, 5 days, 2025 alone: %+.2f' % multi(*[d.loc['2025', c].values for c in ('f5', 'equal')], [d.loc['2025', 'vix'].values]))

    print('\n3 SHIFTED COPIES of the score, given VIX: share doing at least as well (absolute value)')
    for p in ('2025-26', '2009-24'):
        o = []
        for h in (1, 5, 10, 21):
            x = d.loc[slice(*S[p]), [f'f{h}', 'score', 'vix']].dropna(); y, s, v = x.T.values; n = len(x); k = np.arange(21, n - 21, max(1, n // 800)); real = multi(y, s, [v])
            sh = abs(np.array([multi(y, np.roll(s, j), [v]) for j in k])) >= real; far = (k >= 63) & (k <= n - 63); o.append(f'h={h}: shifts of 21+ days {100 * sh.mean():.1f}%, 63+ days {100 * sh[far].mean():.1f}%')
        print(f'  {p}: ' + '  '.join(o))

    print('\n4 LARGE MOVES'); lr = np.log(d.c / d.c.shift()); lo, hi = lr.loc['2009':'2024'].quantile([.05, .95]); nx = lr.shift(-1); print(f'  cut-offs {100 * lo:.2f}% and {100 * hi:.2f}% (log, 5th and 95th percentile 2009-24)')
    for p in ('2025-26', '2009-24'):
        x = d.loc[slice(*S[p])].copy(); x['n'] = nx; x = x.dropna(subset=['n', 'code']); on = (x.code >= 2).values; n = x.n.values; vt = np.sort(x.vix.values)[-on.sum()]; vo = x.vix.values >= vt; I = sboot(len(x), 20, 4000, 9)
        for nm, big in (('fall', n <= lo), ('rise', n >= hi)):
            df = lambda i: (big[i] & on[i]).sum(-1) / on[i].sum(-1) - (big[i] & ~on[i]).sum(-1) / (~on[i]).sum(-1)
            print(f'  {p} {nm}: flagged {100 * big[on].mean():.1f}%  other {100 * big[~on].mean():.1f}%  difference {100 * df(slice(None)):+.1f} {ci(100 * df(I), "+.1f")}  VIX >= {vt:.1f} ({vo.sum()} days): {100 * big[vo].mean():.1f}% against {100 * big[~vo].mean():.1f}%')

    print('\n5 VOLATILITY RELATIVE TO THE PAST YEAR, 5 days')
    for p in ('2025-26', '2009-24'):
        x = d.loc[slice(*S[p]), ['f5', 'yearvol', 'score', 'vix', 'vixrank']].dropna(); y = (x.f5 / x.yearvol).values
        print(f'  {p}: score {corr(*ranks(y, x.score.values)):.2f}  VIX rank {corr(*ranks(y, x.vixrank.values)):.2f}  VIX {corr(*ranks(y, x.vix.values)):.2f}  VIX / past-year vol {corr(*ranks(y, (x.vix / x.yearvol**.5).values)):.2f}  1 / past-year vol alone {corr(*ranks(y, -x.yearvol.values)):.2f}')

    print('\n6 SIZING, same average size as label 62.5/25')
    for p in ('2025-26', '2009-24'):
        sl = slice(*S[p]); mk = (d.c / d.c.shift() - 1).loc[sl].values; n = len(mk); I = sboot(n, 20, 4000, 3); W = {'label 62.5/25': d.code.map({0: 1, 1: 1, 2: .625, 3: .25}), 'label 62.5/50': d.code.map({0: 1, 1: 1, 2: .625, 3: .5})}
        avg = W['label 62.5/25'].shift(1).loc[sl].mean()
        for nm, x in (('1/VIX', d.vix), ('1/ATR(14)', d.atr)):
            a, b = 1e-4, 1e3
            for _ in range(80): m = (a * b)**.5; a, b = (m, b) if np.minimum(1, m / x.shift(1).loc[sl]).mean() < avg else (a, m)
            W[nm] = np.minimum(1, a / x)
        ann = lambda z: 25200 * z.mean(-1); sh = lambda z: z.mean(-1) / z.std(-1) * 252**.5
        fut = .5 * np.log((252 * np.log(d.c / d.c.shift())**2).rolling(21).mean().shift(-21)); E = pd.DataFrame({'constant': fut, **{k: fut + np.log(v) for k, v in W.items()}}).loc[sl].dropna(); A = E.values; B = np.stack([A[i].std(0) for i in sboot(len(A), 42 if n < 600 else 63, 2000, 4)]); s0 = A.std(0); col = list(E)
        for k, v in W.items():
            r, z = account(d, v); r, z = r.loc[sl].values, z.loc[sl].values; con = lambda j: mk[j] * z[j].mean(-1, keepdims=True); al = np.arange(n); j = col.index(k)
            print(f'  {p} {k:14s} return gap {ann(r) - ann(con(al)):+.1f} {ci(ann(r[I]) - ann(con(I)), "+.1f")}  Sharpe {sh(r) - sh(con(al)):+.2f} {ci(sh(r[I]) - sh(con(I)))}  spread of risk against constant {s0[j] - s0[0]:+.3f} {ci(B[:, j] - B[:, 0], "+.3f")}')
        j, k = col.index('1/VIX'), col.index('label 62.5/50'); print(f'  {p} spread, 1/VIX minus label 62.5/50: {s0[j] - s0[k]:+.3f} {ci(B[:, j] - B[:, k], "+.3f")}')
