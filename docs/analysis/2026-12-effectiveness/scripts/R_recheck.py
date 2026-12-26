"""R recheck: the reviewer's own recomputation of the numbers behind 4_final_report.md.

Shares no code with the A, B, C scripts or with src/turbulence. Reads only the frozen price files and, from
signal_canonical.parquet, the garch_vol column (refitting GARCH is slow and A2 already reproduced it) plus the
stored score and labels, which are used as the thing to be checked.

  1 rebuild   score and labels from prices, compared with the stored ones
  2 filter    label changes, and what each change rested on
  3 forecast  rank correlation with later SPY volatility, paired differences, loss from adding the score to VIX
  4 sizing    label sizing against a constant position of the same average size, and against simple rules;
              spread of risk = standard deviation of log(size x volatility over the next 21 days), lower is steadier
  5 filters   two-day, three-day and deadband rules in the same sizing test (exploratory)
  6 turbulence input dropped or averaged (exploratory)
  7 counts    label against VIX level; large down days
Added in round 2, after the skeptic's review:
  8 added     what the score adds to seven baselines: rank correlation holding the baseline fixed, with a placebo test;
              the same for the VIX-only rivals; by year, with equal weights as a check on tuning
  9 relative  volatility relative to the past year as the target
 10 tails     large falls and rises after flagged and unflagged days, against a VIX cut-off that flags as many days
 11 gaps      days without a score after one missing price row (this script's rebuild, not the package)

"since rules" = 2026-02-24 on: the first session after the current label rule was committed (1e7d744, 2026-02-23).
"all" starts a week after the first label so that every size is defined.
Run:  TURBULENCE_DATA_DIR=<R>/data python R_recheck.py > <R>/data/work/R_recheck.txt     (about a minute, 6 processes)
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm, rankdata
from sklearn.covariance import ledoit_wolf

DATA = Path(os.environ.get('TURBULENCE_DATA_DIR') or Path(__file__).resolve().parent.parent / 'data')
NAMES = np.array(['low', 'normal', 'elevated', 'extreme'])
PERIODS = {'2025-26': ('2025-01-01', '2026-12-24'), '2025': ('2025-01-01', '2025-12-31'),
           '2026': ('2026-01-01', '2026-12-24'), 'since rules': ('2026-02-24', '2026-12-24'),
           '2009-24': ('2009-01-01', '2024-12-31'), 'all': ('2008-09-08', '2026-12-24')}
WEIGHTS = dict(vix=.25, term=.15, gk=.20, kl=.25, garch=.15)
DRAWS = 4000


def price(name):
    p = pd.read_parquet(DATA / 'prices' / f'{name}.parquet')
    return p.assign(date=pd.to_datetime(p.date)).set_index('date').sort_index()


def pct_rank(x, n=252):
    """share of the last n values, today included, strictly below today's"""
    v = x.to_numpy(float); out = np.full(len(v), np.nan)
    w = np.lib.stride_tricks.sliding_window_view(v, n)
    out[n - 1:] = np.where(np.isnan(w).any(1), np.nan, (w < w[:, -1:]).mean(1))
    return pd.Series(out, x.index)


def turbulence(ret, n=252, warm=100):
    a = ret.to_numpy(); out = np.full(len(a), np.nan)
    for i in range(warm - 1, len(a)):
        w = a[max(0, i - n + 1):i + 1]; gap = a[i] - w.mean(0)
        out[i] = gap @ np.linalg.solve(ledoit_wolf(w)[0], gap) / a.shape[1]
    return pd.Series(out, ret.index)


def k_day_rule(raw, k, same=False):
    """switch on the k-th consecutive day away from the current label; same=True needs k days of one new label"""
    out, cur, run, last = [], np.nan, 0, None
    for x in raw:
        if np.isnan(cur):
            cur = x
        elif x == cur:
            run = 0
        else:
            run = run + 1 if (not same or x == last) else 1
            if run >= k: cur, run = x, 0
        last = x; out.append(cur)
    return np.array(out)


def deadband(score, half):
    """move up only above cut + half, down only below cut - half"""
    cuts = np.array([.25, .5, .75]); cur, out = None, []
    for s in score:
        if cur is None: cur = int((s >= cuts).sum())
        cur = min(max(cur, int((s >= cuts + half).sum())), int((s >= cuts - half).sum())); out.append(cur)
    return np.array(out, float)


def load(drop=None):
    """drop = (ticker, date) removes one price row first"""
    get = lambda t: price(t).drop(index=pd.Timestamp(drop[1])) if drop and drop[0] == t else price(t)
    spy, vix, v3m = price('SPY'), get('VIX').close, get('VIX3M').close
    d = spy[['open', 'high', 'low', 'close']].copy()
    d['vix'], d['ratio'] = vix.reindex(d.index), (vix / v3m).reindex(d.index)
    hl, oc = np.log(d.high / d.low), np.log(d.close / d.open)
    gk = .5 * hl**2 - (2 * np.log(2) - 1) * oc**2
    d['var'] = 252 * (np.log(d.open / d.close.shift())**2 + gk)             # daily variance, overnight included
    d['var_cc'] = 252 * np.log(d.close / d.close.shift())**2                # second estimator, close to close
    d['night'], d['day'] = d.open / d.close.shift() - 1, d.close / d.open - 1
    stored = pd.read_parquet(DATA / 'signal_canonical.parquet').reindex(d.index)
    ret = pd.concat({t: get(t).close.pct_change() for t in ('SPY', 'TLT', 'GLD', 'UUP', 'HYG')}, axis=1).dropna()
    kl = turbulence(ret).reindex(d.index)
    d['p_vix'], d['p_gk'] = pct_rank(d.vix), pct_rank(gk.rolling(30).mean())
    d['p_kl'], d['p_kl10'] = pct_rank(kl), pct_rank(kl.rolling(10).mean())
    d['p_garch'], d['term'] = pct_rank(stored.garch_vol), ((d.ratio - .9) / .2).clip(0, 1)
    parts = dict(vix=d.p_vix, term=d.term, gk=d.p_gk, kl=d.p_kl, garch=d.p_garch)
    d['score'] = sum(WEIGHTS[k] * parts[k] for k in WEIGHTS)
    d['score_no_kl'] = sum(WEIGHTS[k] * parts[k] for k in WEIGHTS if k != 'kl') / .75
    d['score_kl10'] = d.score + .25 * (d.p_kl10 - d.p_kl)
    d['s_score'], d['s_label'], d['s_raw'] = (stored[c] for c in ('composite_score', 'regime', 'regime_raw'))
    for h in (1, 5, 10, 21):
        d[f'v{h}'] = d['var'].rolling(h).mean().shift(-h); d[f'c{h}'] = d.var_cc.rolling(h).mean().shift(-h)
    for h in (1, 5, 21, 252): d[f'past{h}'] = d['var'].rolling(h).mean()
    d['score_eq'] = sum(parts.values()) / 5
    return d


def draws(n, block, seed, b=DRAWS):
    r = np.random.default_rng(seed); s = r.integers(0, n, (b, -(-n // block)))
    return ((s[..., None] + np.arange(block)) % n).reshape(b, -1)[:, :n]


def rho(y, x, z=None):
    """Spearman along the last axis; with z, the part of x and y not explained by z (ranks)"""
    r = [rankdata(a, axis=-1) for a in ((y, x) if z is None else (y, x, z))]
    r = [a - a.mean(-1, keepdims=True) for a in r]
    c = lambda a, b: (a * b).sum(-1) / np.sqrt((a * a).sum(-1) * (b * b).sum(-1))
    if z is None: return c(*r)
    xy, yz, xz = c(r[0], r[1]), c(r[0], r[2]), c(r[1], r[2])
    return (xy - yz * xz) / np.sqrt((1 - yz**2) * (1 - xz**2))


def span(x, q=(2.5, 97.5)): return '[{:+.2f}, {:+.2f}]'.format(*np.percentile(x, q))


def forecast_block(args):
    d, per, h = args; a, b = PERIODS[per]
    cols = ['s_score', 'vix', 'p_vix', 'ratio', 'past5', 'past21', 'score_no_kl', 'score_kl10']
    x = d.loc[a:b, [f'v{h}', f'c{h}'] + cols].dropna(); y = x[f'v{h}'].to_numpy(); n = len(x)
    X = {c: x[c].to_numpy() for c in cols}; idx = draws(n, 42, h); B = lambda f: np.concatenate([f(i) for i in np.array_split(idx, 40)])
    base = {c: B(lambda i: rho(y[i], X[c][i])) for c in cols}; pt = {c: rho(y, X[c]) for c in cols}
    s = f'  {per:12s} h={h:<2d} n={n:<5d} ' + '  '.join(f'{k} {pt[c]:.2f} {span(base[c])}' for k, c in (('score', 's_score'), ('VIX', 'vix')))
    s += f"  | VIX 1y pct {pt['p_vix']:.2f}  VIX/VIX3M {pt['ratio']:.2f}  past 5d vol {pt['past5']:.2f}  past 21d vol {pt['past21']:.2f}"
    s += '\n' + ' ' * 26 + 'score minus: ' + '  '.join(f'{k} {pt["s_score"] - pt[c]:+.2f} {span(base["s_score"] - base[c])}' for k, c in
         (('VIX', 'vix'), ('VIX 1y pct', 'p_vix'), ('past 5d vol', 'past5')))
    s += f"\n{' ' * 26}given VIX: {rho(y, X['s_score'], X['vix']):+.2f} {span(B(lambda i: rho(y[i], X['s_score'][i], X['vix'][i])))}"
    s += f"  given VIX 1y pct: {rho(y, X['s_score'], X['p_vix']):+.2f}   close-to-close vol: score {rho(x[f'c{h}'].to_numpy(), X['s_score']):.2f} VIX {rho(x[f'c{h}'].to_numpy(), X['vix']):.2f}"
    s += '\n' + ' ' * 26 + 'minus full score: ' + '  '.join(f'{k} {pt[c] - pt["s_score"]:+.3f} {span(base[c] - base["s_score"])}' for k, c in
         (('turbulence dropped', 'score_no_kl'), ('turbulence 10d average', 'score_kl10')))
    return s


MODELS = {'VIX': ['lv'], 'score': ['s_score'], 'VIX pct': ['p_vix'], 'recent vol+VIX': ['l1', 'l5', 'l21', 'lv'], 'VIX+VIX pct': ['lv', 'p_vix'],
          'VIX+ratio': ['lv', 'ratio'], 'VIX+VIX pct+ratio': ['lv', 'p_vix', 'ratio']}
PAIRS = [('score', 'VIX'), ('VIX pct', 'VIX'), ('score', 'VIX pct'), ('VIX+VIX pct', 'VIX'), ('VIX+ratio', 'VIX'), ('VIX+score', 'VIX+ratio')]
ADD = ['VIX', 'recent vol+VIX', 'VIX+VIX pct', 'VIX+ratio', 'VIX+VIX pct+ratio']


def loss_block(args):
    """expanding daily refit of log variance; loss v/f - log(v/f) - 1; first forecast after 504 completed pairs"""
    d, h = args; x = d.loc['2008-08-29':].copy(); y = np.log(x[f'v{h}'].to_numpy()); out = {}; x['lv'] = np.log(x.vix)
    for k in (1, 5, 21): x[f'l{k}'] = np.log(x[f'past{k}'])
    for name, cols in {**MODELS, **{k + '+score': MODELS[k] + ['s_score'] for k in ADD}}.items():
        X = np.column_stack([np.ones(len(x)), x[cols].to_numpy()]); ok = ~(np.isnan(X).any(1) | np.isnan(y)); f = np.full(len(x), np.nan)
        Z, u = X * ok[:, None], np.where(ok, y, 0); Z[~ok] = 0
        A, b, yy, m = np.cumsum(Z[:, :, None] * Z[:, None, :], 0), np.cumsum(Z * u[:, None], 0), np.cumsum(u * u), np.cumsum(ok)
        for t in range(504 + h, len(x)):
            j = t - h; k = np.linalg.solve(A[j], b[j]); f[t] = np.exp(X[t] @ k + .5 * (yy[j] - k @ b[j]) / (m[j] - len(k)))
        r = x[f'v{h}'].to_numpy() / f; out[name] = pd.Series(r - np.log(r) - 1, x.index)
    L = pd.DataFrame(out).dropna(); s = f'  first forecast {L.index[0].date()}\n'
    for per in ('2025-26', '2025', '2026', 'since rules', '2009-24'):
        l = L.loc[slice(*PERIODS[per])]
        for title, pairs in (('adding the score to', [(k + '+score', k) for k in ADD]), ('other', PAIRS)):
            s += f'  h={h:<2d} {per:12s} {title}:'
            for new, old in pairs:
                g = (l[new] - l[old]).to_numpy(); n = len(g); lag = int(max(2 * h, 1.3 * n**.5)); e = g - g.mean(); m = l[old].mean()
                se = np.sqrt((e @ e + 2 * sum((1 - k / (lag + 1)) * (e[k:] @ e[:-k]) for k in range(1, lag + 1))) / n / n); G, q = 100 * g.mean() / m, 100 * se / m
                s += f' | {old if title[0] == "a" else new + " vs " + old} {G:+.1f}% [{G - 1.96 * q:+.1f}, {G + 1.96 * q:+.1f}] p {2 * norm.sf(abs(G / q)):.3f}' + (f' detectable {2.8 * q:.0f}%' if title[0] == 'a' else '')
            s += '\n'
    return s.rstrip()


HOLD = {'VIX': ['vix'], 'VIX+past 21d vol': ['vix', 'past21'], 'recent vol+VIX': ['past1', 'past5', 'past21', 'vix'], 'VIX pct': ['p_vix'], 'VIX+VIX pct': ['vix', 'p_vix'],
        'VIX+ratio': ['vix', 'ratio'], 'VIX+VIX pct+ratio': ['vix', 'p_vix', 'ratio']}


def held(y, x, Z):
    """rank correlation of y and x after a linear fit of both on the ranks of the columns Z; last axis is time"""
    r = np.stack([rankdata(a, axis=-1) for a in [y, x] + Z], -1); r -= r.mean(-2, keepdims=True); C, Y = r[..., 2:], r[..., :2]; Ct = np.swapaxes(C, -1, -2)
    e = Y - C @ np.linalg.solve(Ct @ C, Ct @ Y); return (e[..., 0] * e[..., 1]).sum(-1) / np.sqrt((e[..., 0]**2).sum(-1) * (e[..., 1]**2).sum(-1))


def added_block(args):
    d, per, h = args; x = d.loc[slice(*PERIODS[per]), [f'v{h}', 's_score', 'score_no_kl', 'vix', 'p_vix', 'ratio', 'past1', 'past5', 'past21']].dropna(); y = x[f'v{h}'].to_numpy()
    n = len(x); X = {c: x[c].to_numpy() for c in x}; idx = np.array_split(draws(n, 42, 100 + h, 2000), 50); out = [f'  {per:8s} h={h:<2d} n={n}']
    one = lambda c, Z: (held(y, X[c], [X[k] for k in Z]), np.concatenate([held(y[i], X[c][i], [X[k][i] for k in Z]) for i in idx]))
    off = np.unique(np.linspace(63, n - 63, min(600, n - 126)).astype(int)); t = []
    for nm, Z in HOLD.items():
        p, b = one('s_score', Z); null = np.array([held(y, np.roll(X['s_score'], k), [X[c] for c in Z]) for k in off])
        t.append(f'{nm} {p:+.2f} {span(b)} placebo p {(1 + (abs(null) >= abs(p)).sum()) / (1 + len(null)):.3f}')
    out.append('     score, holding fixed: ' + ' | '.join(t)); t = []
    for c, Z, nm in (('p_vix', ['vix'], 'VIX pct given VIX'), ('ratio', ['vix'], 'VIX/VIX3M given VIX'), ('score_no_kl', ['vix'], 'score without turbulence given VIX'),
                     ('p_vix', ['vix', 's_score'], 'VIX pct given VIX+score'), ('ratio', ['vix', 's_score'], 'VIX/VIX3M given VIX+score')):
        p, b = one(c, Z); t.append(f'{nm} {p:+.2f} {span(b)}')
    return '\n'.join(out + ['     rivals: ' + ' | '.join(t)])


def relative_block(args):
    d, per, h = args; x = d.loc[slice(*PERIODS[per]), [f'v{h}', 's_score', 'vix', 'p_vix', 'past252']].dropna(); y = (x[f'v{h}'] / x.past252).to_numpy()
    X = {'score': x.s_score.to_numpy(), 'VIX': x.vix.to_numpy(), 'VIX pct': x.p_vix.to_numpy(), 'VIX/past-year vol': (x.vix / x.past252**.5).to_numpy()}
    idx = np.array_split(draws(len(x), 42, 200 + h, 2000), 50); b = {k: np.concatenate([rho(y[i], v[i]) for i in idx]) for k, v in X.items()}; p = {k: rho(y, v) for k, v in X.items()}
    return f'  {per:8s} h={h:<2d} ' + '  '.join(f'{k} {p[k]:.2f} {span(b[k])}' for k in X) + ' | score minus: ' + '  '.join(f'{k} {p["score"] - p[k]:+.2f} {span(b["score"] - b[k])}' for k in list(X)[1:])


def gap_block(args):
    base, t = args; m = load((t, '2024-06-14')).score; lost = base.notna() & m.isna(); return f'{t} {lost.sum()}'


def run(d, w, cost=1e-4):
    """weight w known at close t is traded at the next open. Net daily return and the weight held after the trade."""
    now, was = w.shift(1), w.shift(2)
    r = was * d.night + now * d.day * (1 + was * d.night) - cost * (now - was * (1 + d.night) / (1 + was * d.night)).abs()
    return r, now


SIZE = {'62.5/25': (1, 1, .625, .25), '62.5/50': (1, 1, .625, .5), '75/50': (1, 1, .75, .5), '50/25': (1, 1, .5, .25), '62.5/0': (1, 1, .625, 0), '50/0': (1, 1, .5, 0)}


def gap(d, w, per, block=20, seed=11, ref=None):
    """annual return and Sharpe minus (a) buy and hold scaled to the same average weight, or (b) another rule ref"""
    a, b = PERIODS[per]; r, held = run(d, w); hold = (1 + d.night) * (1 + d.day) - 1
    r, held, hold = (x.loc[a:b].to_numpy() for x in (r, held, hold)); i = draws(len(r), block, seed)
    q = None if ref is None else run(d, ref)[0].loc[a:b].to_numpy()
    f = lambda j: (r[j], hold[j] * held[j].mean(-1, keepdims=True) if q is None else q[j])
    sh = lambda z: z.mean(-1) / z.std(-1, ddof=1) * 252**.5
    m = lambda p: (252 * 100 * (p[0].mean(-1) - p[1].mean(-1)), sh(p[0]) - sh(p[1]), 252**.5 * 100 * (p[0].std(-1, ddof=1) - p[1].std(-1, ddof=1)))
    p0 = f(np.arange(len(r))); g0, gb = m(p0), m(f(i))
    return (f'gap {g0[0]:+5.1f} {span(gb[0])}  Sharpe {g0[1]:+.2f} {span(gb[1])}  vol {g0[2]:+.1f} {span(gb[2])}',
            f'return {252 * 100 * r.mean():5.1f} vol {252**.5 * 100 * r.std(ddof=1):4.1f} Sharpe {sh(r):.2f} avg size {held.mean():.0%} '
            f'(other side {252 * 100 * p0[1].mean():.1f} / {252**.5 * 100 * p0[1].std(ddof=1):.1f} / {sh(p0[1]):.2f})'
            + ('' if q is not None else f'  Sharpe gap over 4% cash {sh(r - held * .04 / 252) - sh((hold - .04 / 252) * held.mean()):+.2f}'))


def capped(d, x, per, avg):
    """min(1, k/x) with k set after the fact so that the average weight equals avg"""
    s = x.shift(1).loc[slice(*PERIODS[per])]; lo, hi = 1e-6, 1e3
    for _ in range(100):
        k = (lo * hi)**.5; lo, hi = (k, hi) if np.minimum(1, k / s).mean() < avg else (lo, k)
    return np.minimum(1, k / x)


def sizing_block(args):
    d, per = args; lab = d.code; size = lambda c, z='62.5/25': c.map(dict(enumerate(SIZE[z])))
    out = [f'-- {per}: size by label at the close, traded at the next open, 1 bp a side; low and normal 100%']
    for z in SIZE:
        g, lv = gap(d, size(lab, z), per); out.append(f'  {z:22s} {g} | {lv}')
    base = size(lab); avg = base.shift(1).loc[slice(*PERIODS[per])].mean()
    inv = {'1/VIX': capped(d, d.vix, per, avg), '1/past 21d vol': capped(d, d.past21**.5, per, avg)}
    for k, w in inv.items():
        g, lv = gap(d, w, per); out.append(f'  {k:22s} {g} | {lv}'); out.append(f'    label minus {k}: {gap(d, base, per, ref=w)[0]}')
    out.append('  label rules, 62.5/25 (exploratory)')
    alt = {c: size(d[c]) for c in ('raw', 'three', 'band10')}
    for c, w in alt.items():
        out.append(f'  {c:22s} {gap(d, w, per)[0]}'); out.append(f'    shipped minus {c}: {gap(d, base, per, ref=w)[0]}')
    # steadiness of risk: spread of log(size x volatility over the next 21 days)
    a, b = PERIODS[per]
    t = {'constant': 0 * d.vix, 'label 62.5/50': np.log(size(lab, '62.5/50')), 'label 62.5/25': np.log(base), '1/VIX uncapped': -np.log(d.vix), '1/VIX capped': np.log(inv['1/VIX'])}
    for nm, v in (('close-to-close vol', .5 * np.log(d.c21)), ('overnight + range vol', .5 * np.log(d.v21))):
        E = pd.DataFrame({k: v + w for k, w in t.items()}).loc[a:b].dropna(); A = E.to_numpy(); sd = A.std(0)
        bs = np.stack([A[i].std(0) for i in draws(len(A), 63 if len(A) > 600 else 42, 5, 2000)]); col = list(E)
        out.append(f'  spread of risk, {nm}: ' + '  '.join(f'{k} {s:.3f}' for k, s in zip(col, sd)) + ' | minus constant: '
                   + '  '.join(f'{k} {sd[j] - sd[0]:+.3f} [{np.percentile(bs[:, j] - bs[:, 0], 2.5):+.3f}, {np.percentile(bs[:, j] - bs[:, 0], 97.5):+.3f}]' for j, k in enumerate(col) if j)
                   + ' | 1/VIX capped minus label: ' + '  '.join(f'{k} {sd[4] - sd[j]:+.3f} [{np.percentile(bs[:, 4] - bs[:, j], 2.5):+.3f}, {np.percentile(bs[:, 4] - bs[:, j], 97.5):+.3f}]' for j, k in ((1, '62.5/50'), (2, '62.5/25'))))
    return '\n'.join(out)


if __name__ == '__main__':
    d = load(); ok = d.s_score.notna()
    print('1 REBUILD (prices to score; only garch_vol is taken as stored)')
    e = (d.score - d.s_score)[ok].abs(); print(f'  scored days {ok.sum()}  largest score difference {e.max():.2e}  days off by more than 1e-9: {(e > 1e-9).sum()}')
    code = d.s_label.map({n: i for i, n in enumerate(NAMES)}); s = d.s_score[ok]
    raw = pd.Series(np.searchsorted([.25, .5, .75], s, side='right').astype(float), s.index)
    d['code'], d['raw'] = code, raw; lab = code.dropna(); rr = raw.loc[lab.index]
    two = pd.Series(k_day_rule(rr, 2), lab.index); three = pd.Series(k_day_rule(rr, 3, same=True), lab.index)
    d['three'], d['band10'] = three, pd.Series(deadband(s, .10), s.index)
    print(f'  labelled days {len(lab)}  "second day away from the old label" rule reproduces {100 * (two == lab).mean():.2f}% of stored labels'
          f'; documented rule differs on {(three != lab).sum()} days ({100 * (three != lab).mean():.1f}%)')

    print('\n2 FILTER')
    for a, b in ((None, None), ('2009', '2024'), ('2025', '2026')):
        z = lab.loc[a:b]; pos = [i for i in range(1, len(lab)) if lab.iloc[i] != lab.iloc[i - 1] and z.index[0] <= lab.index[i] <= z.index[-1]]
        away = {}; same = {}
        for i in pos:
            j = 0
            while i - j >= 0 and rr.iloc[i - j] != lab.iloc[i - 1]: j += 1
            k = 0
            while i - k >= 0 and rr.iloc[i - k] == lab.iloc[i]: k += 1
            away[j] = away.get(j, 0) + 1; same[k] = same.get(k, 0) + 1
        ch = lambda q: int((q.diff().loc[z.index].fillna(0) != 0).sum()); yrs = len(z) / 252
        print(f'  {z.index[0].date()}..{z.index[-1].date()}  label changes {len(pos)}  days away from old label {away}  days in new label {same}'
              f'  | raw {ch(raw.loc[lab.index])}  documented three-day {ch(three)}  +/-0.10 deadband {ch(d.band10.loc[lab.index])}  (years {yrs:.1f})')

    fc = [(d, p, h) for p in ('2025-26', '2025', '2026', 'since rules', '2009-24') for h in (1, 5, 10, 21)]
    with ProcessPoolExecutor(6) as ex:
        F, L, S = ex.map(forecast_block, fc), ex.map(loss_block, [(d, h) for h in (1, 5, 10, 21)]), ex.map(sizing_block, [(d, p) for p in PERIODS])
        print('\n3 FORECAST: rank correlation with SPY volatility over the next h days (95% block bootstrap, 42-day blocks)'); print('\n'.join(F))
        print('\n  loss from adding the score, forecasts refitted daily on past data (negative = score helps)'); print('\n'.join(L))
        print('\n4-5 SIZING: annual return in points, Sharpe with no cash yield, volatility in points (20-day blocks)'); print('\n'.join(S))

        jobs = [(d, p, h) for p in ('2025-26', '2009-24') for h in (1, 5, 10, 21)]; A, V = ex.map(added_block, jobs), ex.map(relative_block, jobs)
        M = ex.map(gap_block, [(d.score, t) for t in ('TLT', 'GLD', 'UUP', 'HYG', 'VIX', 'VIX3M')])
        print('\n8 ADDED: what the score knows about later volatility beyond each baseline (rank correlation holding it fixed; placebo = score shifted in time)'); print('\n'.join(A))
        yr = {}
        for y in range(2009, 2027):
            z = d.loc[str(y), ['v5', 's_score', 'score_eq', 'vix']].dropna().to_numpy().T; yr[y] = held(z[0], z[1], [z[3]]), held(z[0], z[2], [z[3]])
        print('  given VIX, 5 days, by year, stored weights / equal weights: ' + '  '.join(f'{y} {a:+.2f}/{b:+.2f}' for y, (a, b) in yr.items()))
        print('\n9 RELATIVE: rank correlation with later volatility divided by the past year\'s'); print('\n'.join(V))
        print('\n11 GAPS: days without a score after losing the 2024-06-14 row of: ' + '  '.join(M))

    print('\n7 COUNTS')
    for a, b in (('2008', '2026'), ('2025', '2026')):
        x = d.loc[a:b].dropna(subset=['code']); hi = x[x.vix >= 25]; ex_ = x[x.code == 3]
        print(f'  {a}-{b}: VIX >= 25 on {len(hi)} days, label low or normal on {(hi.code < 2).sum()}; extreme on {len(ex_)} days, VIX < 20 on {(ex_.vix < 20).sum()}; '
              f'mean score {x.s_score.mean():.2f}, mean VIX {x.vix.mean():.1f}; VIX/VIX3M input at 0 on {100 * (x.term == 0).mean():.0f}% of days')
    x = d.dropna(subset=['s_score']); dv = x.s_score.diff().var()
    print(f"  share of daily score-change variance from the turbulence input: {100 * (.25 * x.p_kl.diff()).cov(x.s_score.diff()) / dv:.0f}%"
          f"; day-to-day autocorrelation of the input {x.p_kl.autocorr():.2f}, of the VIX input {x.p_vix.autocorr():.2f}")
    lr = np.log(d.close / d.close.shift()); cut = lr.loc['2009':'2024'].quantile(.05); x = d.loc['2025':].dropna(subset=['code']); nx = lr.shift(-1).loc[x.index]; big = nx <= cut
    print(f'  2025-26 next-day log return <= {100 * cut:.2f}%: {big.sum()} days, label elevated or extreme before {(big & (x.code >= 2)).sum()}; label on for {100 * (x.code >= 2)[~big].mean():.0f}% of other days')
    pc = d.close.pct_change().shift(-1).loc[x.index] * 1e4
    print('  2025-26 next-day return by label, bp: ' + '  '.join(f'{NAMES[int(c)]} {g.mean():+.0f} (n={g.count()}, vol next 5d {100 * np.sqrt(x.v5[g.index].mean()):.1f}%)' for c, g in pc.groupby(x.code)))
    print('\n10 TAILS: next-day log return at or below the same cut; VIX cut-off set after the fact to flag as many days')
    for per in ('2025-26', '2009-24'):
        x = d.loc[slice(*PERIODS[per])].dropna(subset=['code']); r = lr.shift(-1).loc[x.index].dropna(); x = x.loc[r.index]; hit = (r <= cut).to_numpy(float); on = (x.code >= 2).to_numpy(float)
        von = (x.vix.rank(method='first', ascending=False) <= on.sum()).to_numpy(float); rate = lambda h, f: 100 * (h * f).sum(-1) / f.sum(-1); i = draws(len(x), 20, 9)
        q = lambda h, f: rate(h, f) - rate(h, 1 - f)
        print(f'  {per}: label on {rate(hit, on):.1f}% ({(hit * on).sum():.0f}/{on.sum():.0f})  off {rate(hit, 1 - on):.1f}%  all {100 * hit.mean():.1f}%  difference {q(hit, on):+.1f} {span(q(hit[i], on[i]))}'
              f' | VIX cut-off on {rate(hit, von):.1f}%  off {rate(hit, 1 - von):.1f}% | label minus VIX, rate when on {rate(hit, on) - rate(hit, von):+.1f} {span(rate(hit[i], on[i]) - rate(hit[i], von[i]))}')
        up_cut = lr.loc['2009':'2024'].quantile(.95); up = (r >= up_cut).to_numpy(float); med = lambda c: 1e4 * np.expm1(r[x.code >= 2] if c else r[x.code < 2]).mean()
        print(f'     rises of {100 * up_cut:.2f}% or more: label on {rate(up, on):.1f}% ({(up * on).sum():.0f})  off {rate(up, 1 - on):.1f}%  difference {q(up, on):+.1f} {span(q(up[i], on[i]))}; mean next-day return, bp: on {med(1):+.0f}  off {med(0):+.0f}')
    sys.exit(0)
