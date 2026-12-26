"""C2: position sizing, benchmarks, bootstrap, circular shifts, pipeline checks."""
import sys, warnings; warnings.filterwarnings('ignore')
from C2_lib import *
pd.set_option('display.width', 220); pd.set_option('display.max_columns', 30)
s = signal(); idx = s.index
SPY, ESa, ESr = legs(s[['open', 'high', 'low', 'close']]), es_legs(idx), es_legs(idx, False)
ES930 = pd.DataFrame({'on': SPY.on, 'id': (1 + ESa.on) * (1 + ESa.id) / (1 + SPY.on) - 1})  # exploratory: 09:30 fill proxied by SPY's overnight move
tot = lambda L: (1 + L.on) * (1 + L.id) - 1
W = {k: expo(s.regime, k) for k in LADDERS}
SAM = {'2025-26': (P0, P1), '2025': (P0, '2025-12-31'), '2026': ('2026-01-01', P1), '2009-24': (C0, C1_)}

def benches(L, w, a, b, cost, mode):
    """matched on the sample a..b"""
    h = held(w, mode)[a:b]; m = h.mean(); out = {}
    ones = pd.Series(1.0, idx)
    rv = s.close.pct_change().rolling(20).std() * 252 ** .5
    out['Buy and hold'] = ones; out['Constant (matched)'] = ones * m
    for nm, x in [('Inverse vol (matched)', rv), ('k / VIX (matched)', s.vix)]:
        k = solve_k(lambda k: held((k / x).clip(upper=1), mode)[a:b].mean(), m); out[nm] = (k / x).clip(upper=1)
    lad = sorted(LADDERS['mid'][2:]); cnt = h.round(4).value_counts()
    for nm, x in [('VIX-level ladder (matched)', s.vix), ('VIX-percentile ladder (matched)', s.vix_percentile)]:
        hx = held(x, mode)[a:b]; rk = hx.rank(ascending=False, method='first'); nx, ne = cnt.get(.25, 0), cnt.get(.625, 0)
        v = pd.Series(1.0, hx.index); v[rk <= nx + ne] = .625; v[rk <= nx] = .25
        full = pd.Series(np.nan, idx); full[a:b] = v
        out[nm] = full.shift(-1).fillna(1.0) if mode != 'same_close' else full.fillna(1.0)
    return out

def table(L, a, b, cost, mode='next_open', ladders=('mid',), base=None):
    rows = {}; 
    for ld in ladders:
        r, T = simulate(L, W[ld], cost, mode); rows[f'Turbulence, {ld}'] = stats(r[a:b], T[a:b], held(W[ld], mode)[a:b])
    for nm, v in benches(L, W['mid'], a, b, cost, mode).items():
        r, T = simulate(L, v, cost, mode); rows[nm] = stats(r[a:b], T[a:b], held(v, mode)[a:b])
    return pd.DataFrame(rows).T

if __name__ == '__main__':
    print('=== CHECKS ===')
    r, T = simulate(SPY, pd.Series(1.0, idx), 0); bh = s.close.pct_change()
    print('1. always-100%, zero cost, max |diff| vs close-to-close:', float((r - bh).loc['2008-09':].abs().max()))
    r, T = simulate(ESr, pd.Series(1.0, idx), 0); print('   ES raw 2025-26 total', float((1 + r[P0:P1]).prod() - 1), 'direct', float(px('ES=F').close.reindex(idx)[P1:P1].iloc[0] / px('ES=F').close.reindex(idx)[:'2024-12-31'].iloc[-1] - 1))
    for a, b in [(P0, P1), (C0, C1_)]:
        o = {m: stats(simulate(SPY, W['mid'], 0, m)[0][a:b], w=held(W['mid'], m)[a:b]) for m in ['lookahead', 'same_close', 'next_open', 'next_close']}
        print(f'2. timing ladder {a}..{b} (mid, SPY, zero cost)\n', pd.DataFrame(o).T.round(4))
        # sharper alignment probe: exposure from the sign of day t's own return
        w = (bh > 0).astype(float); print('   sign(r_t) probe, mean ret:', {m: round(stats(simulate(SPY, w, 0, m)[0][a:b])['ret'], 3) for m in ['lookahead', 'same_close', 'next_open', 'next_close']})
    r, T = simulate(SPY, W['mid'], COST['SPY']); u = held(W['mid']); up = u.shift(1)
    rv = up * SPY.on + u * SPY.id * (1 + up * SPY.on) - COST['SPY'] * (u - up).abs()
    c = u[P0:P1].mean()
    print('3. headline by second method (vectorised leg sum, no equity loop): simulated', stats(r[P0:P1])['ret'], stats(r[P0:P1])['sharpe'], ' vectorised', stats(rv[P0:P1])['ret'], stats(rv[P0:P1])['sharpe'])
    x = (W['mid'].shift(1) * bh)[P0:P1]; q = bh[P0:P1]
    print('   third method, cov(w[t-1], r[t])*252, close-to-close approx (same_close timing):', float(np.cov(u[P0:P1], q, bias=True)[0, 1] * 252), 'vs sim', stats(simulate(SPY, W['mid'], 0, 'same_close')[0][P0:P1])['ret'] - c * q.mean() * 252)
    print('ES roll effect, buy and hold ann ret raw vs adj:', {k: (round(stats(tot(ESr)[a:b])['ret'], 4), round(stats(tot(ESa)[a:b])['ret'], 4), round(stats(tot(SPY)[a:b])['ret'], 4)) for k, (a, b) in SAM.items()})
    q = (np.log1p(tot(ESr)) - np.log1p(tot(ESa)))[P0:P1]; q = q[q.abs() > 1e-9]; print('   log return removed per roll, 2025-26 (bp):', (q.groupby(q.index.to_period('M')).sum() * 1e4).round(0).to_dict())
    print('corr ES adj/raw with SPY 2025-26:', tot(ESa)[P0:P1].corr(tot(SPY)[P0:P1]), tot(ESr)[P0:P1].corr(tot(SPY)[P0:P1]))
    print('\n=== TABLES ===')
    for k, (a, b) in SAM.items():
        for nm, L in [('SPY', SPY), ('ES', ESa)]:
            print(f'\n--- {nm} {k} next_open n={len(s[a:b])}'); print(table(L, a, b, COST[nm], ladders=('light', 'mid', 'heavy')).round(4).to_string())
    print('\n--- SPY 2025-26 next_close'); print(table(SPY, P0, P1, COST['SPY'], 'next_close', ('light', 'mid', 'heavy')).round(4).to_string())
    print('\n=== DIFFERENCE FROM MATCHED CONSTANT, block bootstrap ===')
    rows = []
    def add(tag, L, w, a, b, cost, mode='next_open', block=20):
        r, T = simulate(L, w, cost, mode); h = held(w, mode)[a:b]; one, _ = simulate(L, pd.Series(1.0, idx), 0, mode)
        pt, dr = boot_vs_const(r[a:b], one[a:b], h, block); 
        rows.append(dict(case=tag, expo=h.mean(), **{x: pt[x] for x in pt.index}, **{f'{x}_{e}': v for x in pt.index for e, v in zip(['lo', 'hi'], ci(dr[x]))}, p_pos=(dr.d_ret > 0).mean())); return pt, dr
    for k, (a, b) in SAM.items():
        for ld in (['mid', 'light', 'heavy'] if k in ('2025-26', '2009-24') else ['mid']): add(f'SPY {k} {ld} open', SPY, W[ld], a, b, 1e-4)
        add(f'ES {k} mid open', ESa, W['mid'], a, b, .5e-4)
    for bl in (5, 60): add(f'SPY 2025-26 mid open block{bl}', SPY, W['mid'], P0, P1, 1e-4, block=bl)
    add('SPY 2025-26 mid next_close', SPY, W['mid'], P0, P1, 1e-4, 'next_close'); add('ES 2025-26 mid next_close', ESa, W['mid'], P0, P1, .5e-4, 'next_close')
    add('SPY 2009-24 mid next_close', SPY, W['mid'], C0, C1_, 1e-4, 'next_close')
    add('SPY 2025-26 mid open 5bp', SPY, W['mid'], P0, P1, 5e-4); add('ES 2025-26 mid open 5bp', ESa, W['mid'], P0, P1, 5e-4)
    add('ES RAW (roll jumps in) 2025-26 mid open', ESr, W['mid'], P0, P1, .5e-4); add('ES 09:30 proxy 2025-26 mid [exploratory]', ES930, W['mid'], P0, P1, .5e-4)
    add('SPY 2025-26 raw label mid [exploratory]', SPY, expo(s.regime_raw), P0, P1, 1e-4)
    print(pd.DataFrame(rows).set_index('case').round(4).to_string())
    print('\n=== TURBULENCE (mid) MINUS OTHER MATCHED BENCHMARKS, SPY next open ===')
    for k in ('2025-26', '2009-24'):
        a, b = SAM[k]; r, _ = simulate(SPY, W['mid'], 1e-4)
        for nm, v in benches(SPY, W['mid'], a, b, 1e-4, 'next_open').items():
            if nm == 'Buy and hold': continue
            rb, _ = simulate(SPY, v, 1e-4); pt, d = boot_pair(r[a:b], rb[a:b])
            print(f'{k} vs {nm:32s} d_ret {pt[0]:+.4f} [{ci(d[:,0])[0]:+.4f},{ci(d[:,0])[1]:+.4f}]  d_sharpe {pt[1]:+.3f} [{ci(d[:,1])[0]:+.3f},{ci(d[:,1])[1]:+.3f}]')
    print('\n=== CIRCULAR SHIFTS (share of shifted paths the real path beats) ===')
    for nm, L, c in [('SPY', SPY, 1e-4), ('ES', ESa, .5e-4)]:
        for k, (a, b) in SAM.items():
            for ld in (['mid', 'light', 'heavy'] if nm == 'SPY' else ['mid']):
                z = shifts(L.on[a:b].values, L.id[a:b].values, held(W[ld])[a:b].values, c); q = z.iloc[1:]
                print(nm, k, ld, 'real', z.iloc[0].round(4).to_dict(), '| pct beaten: ret %.3f sharpe %.3f lower vol %.3f shallower mdd %.3f' % ((q.ret < z.ret[0]).mean(), (q.sharpe < z.sharpe[0]).mean(), (q.vol > z.vol[0]).mean(), (q.mdd < z.mdd[0]).mean()), '| shift 5-95%% sharpe %.2f..%.2f mdd %.3f..%.3f' % (*q.sharpe.quantile([.05, .95]), *q.mdd.quantile([.05, .95])))
    # cash yield sensitivity: difference vs matched constant is unchanged by construction; Sharpe of levels is not
    u = held(W['mid'])[P0:P1]; print('\n4%% cash (assumed): mean exposure %.3f -> +%.2f%%/yr to both the strategy and the matched constant' % (u.mean(), (1 - u.mean()) * 4))
