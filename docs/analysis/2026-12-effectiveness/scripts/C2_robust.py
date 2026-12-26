"""C2: pre-specified robustness grid (1,260 cells) and exploratory single-day influence. Vectorised accounting (see check 3 in C2_position.py)."""
import itertools, warnings; warnings.filterwarnings('ignore')
from C2_lib import *
from turbulence.composite import DEFAULT_WEIGHTS, normalize_vix_term_structure
s = signal(); idx = s.index; L = legs(s[['open', 'high', 'low', 'close']]).fillna(0); on, idr = L.on.values, L.id.values; r = s.close.pct_change().fillna(0).values
def pct(x, w):
    v = x.values; out = np.full(len(v), np.nan); a = np.lib.stride_tricks.sliding_window_view(v, w); ok = ~np.isnan(a).any(1); out[w - 1:][ok] = (a[ok] < a[ok][:, -1:]).sum(1) / w; return out
def persist(c, n):
    """integer re-implementation of composite.apply_persistence_filter; -1 = missing"""
    o = c.copy(); cur, k = c[0], 1
    for i in range(1, len(c)):
        p = c[i]
        if p < 0: o[i] = cur; k = 0
        elif p == cur: k = 1
        else:
            k += 1
            if k >= n: cur, k = p, 1
            else: o[i] = cur
    return o
names = list(DEFAULT_WEIGHTS); raw = {'vix_percentile': s.vix, 'realized_vol_percentile': s.garman_klass_vol, 'turbulence_percentile': s.turbulence_index, 'garch_vol_percentile': s.garch_vol}
comp = {w: np.column_stack([pct(raw[n], w) if n in raw else normalize_vix_term_structure(s.vix_term_structure_ratio).values for n in names]) for w in (126, 252, 504)}
WT = {'default': np.array([DEFAULT_WEIGHTS[n] for n in names]), 'equal': np.full(5, .2)}
for j, n in enumerate(names): v = WT['default'].copy(); v[j] = 0; WT['drop ' + n] = v / v.sum()
def labels(wt, sh, w, p):
    c = comp[w] @ WT[wt]; k = np.where(np.isnan(c), -1, np.digitize(c, np.array([.25, .5, .75]) + sh)); return persist(k, p)
def perf(k, lad, m, cost=1e-4):
    e = np.where(k < 0, np.nan, np.array(LADDERS[lad], float)[k]); u = np.roll(e, 1); p = np.roll(e, 2); x = (p * on + u * idr * (1 + p * on) - cost * np.abs(u - p))[m]; b = r[m] * u[m].mean()
    sh = lambda z: z.mean() / z.std(ddof=1) * 252 ** .5
    return dict(expo=u[m].mean(), sharpe=sh(x), d_ret=(x.mean() - b.mean()) * 252, d_sharpe=sh(x) - sh(b), d_vol=(x.std(ddof=1) - b.std(ddof=1)) * 252 ** .5, d_mdd=mdd(x) - mdd(b))
mk = lambda a, b: np.asarray((idx >= a) & (idx <= b)); M = {'2025-26': mk(P0, P1), '2025': mk(P0, '2025-12-31'), '2026': mk('2026-01-01', P1), '2010-24': mk('2010-01-01', C1_)}
if __name__ == '__main__':
    k0 = labels('default', 0, 252, 3); v = s.composite_score.notna().values; print('grid base cell reproduces canonical labels:', (np.array(REG)[k0[v]] == s.regime.values[v]).mean())
    rows = []
    for wt, sh, w, p in itertools.product(WT, (-.1, -.05, 0, .05, .1), (126, 252, 504), (1, 3, 5, 10)):
        k = labels(wt, sh, w, p)
        for lad in LADDERS:
            for nm, m in M.items(): rows.append(dict(weights=wt, shift=sh, window=w, persist=p, ladder=lad, sample=nm, **perf(k, lad, m)))
    g = pd.DataFrame(rows); g.to_parquet(f'{WORK}/grid.parquet'); pd.set_option('display.width', 200)
    for nm in M:
        q = g[g['sample'] == nm]; print(f'\n{nm}: cells {len(q)}'); print(q[['expo', 'sharpe', 'd_ret', 'd_sharpe', 'd_vol', 'd_mdd']].quantile([0, .05, .25, .5, .75, .95, 1]).round(3).to_string()); print('  share of cells >0:', (q[['d_ret', 'd_sharpe', 'd_mdd']] > 0).mean().round(3).to_dict())
        b = q[(q.weights == 'default') & (q['shift'] == 0) & (q.window == 252) & (q.persist == 3)].set_index('ladder'); print('  documented cell percentile in grid (same ladder) d_sharpe:', {l: round((q[q.ladder == l].d_sharpe < b.d_sharpe[l]).mean(), 2) for l in LADDERS})
    for c in ('weights', 'shift', 'window', 'persist', 'ladder'): print('\nmedian by', c); print(g.pivot_table(index=c, columns='sample', values=['d_ret', 'd_sharpe'], aggfunc='median').round(3).to_string())
    a, b = [g[g['sample'] == x].set_index(['weights', 'shift', 'window', 'persist', 'ladder']).d_sharpe for x in ('2010-24', '2025-26')]; print('\nrank corr of cell d_sharpe, 2010-24 vs 2025-26: %.2f' % a.corr(b, method='spearman')); a, b = [g[g['sample'] == x].set_index(['weights', 'shift', 'window', 'persist', 'ladder']).d_sharpe for x in ('2025', '2026')]; print('rank corr 2025 vs 2026: %.2f' % a.corr(b, method='spearman'))
    print('\n=== single-day influence, mid ladder, 2025-26 (exploratory) ===')
    e = np.array(LADDERS['mid'])[k0]; u, p = np.roll(e, 1), np.roll(e, 2); m = M['2025-26']; d = pd.Series(p * on + u * idr * (1 + p * on) - 1e-4 * abs(u - p) - u[m].mean() * r, idx)[m]
    print('sum of daily differences %.4f, annualised %.4f' % (d.sum(), d.mean() * 252)); z = d.sort_values(); print('worst', z.head(6).round(4).to_dict()); print('best', z.tail(6).round(4).to_dict())
    print('annualised difference without 2025-04-09: %.4f; without the 5 worst: %.4f; without 5 worst and 5 best: %.4f' % tuple(d.drop(x).mean() * 252 for x in ([pd.Timestamp('2025-04-09')], z.index[:5], z.index[:5].append(z.index[-5:]))))
    m = m & (idx != '2025-04-09'); x = perf(k0, 'mid', m); print('dropping 2025-04-09:', {q: round(v, 4) for q, v in x.items()})
    pt, dr = boot_vs_const((p * on + u * idr * (1 + p * on) - 1e-4 * abs(u - p))[m], r[m], u[m]); print('  CI d_ret', ci(dr.d_ret).round(4), 'd_sharpe', ci(dr.d_sharpe).round(3))
    h = (dr := boot_vs_const((p * on + u * idr * (1 + p * on) - 1e-4 * abs(u - p))[M['2025-26']], r[M['2025-26']], u[M['2025-26']])[1]).std(); print('\nbootstrap standard errors 2025-26:', h.round(4).to_dict(), '-> 80%%-power detectable effect (2.8 se): d_ret %.3f, d_sharpe %.2f' % (2.8 * h.d_ret, 2.8 * h.d_sharpe))
