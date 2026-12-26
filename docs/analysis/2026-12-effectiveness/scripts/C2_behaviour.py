"""C2: stops, volatility premium, VIX>30 episodes, momentum vs mean reversion, label behaviour."""
import warnings; warnings.filterwarnings('ignore')
from C2_lib import *
from turbulence.composite import apply_persistence_filter
pd.set_option('display.width', 220); pd.set_option('display.max_columns', 30)
s = signal(); idx = s.index; reg = s.regime; ret = s.close.pct_change()
SAM = {'2025-26': (P0, P1), '2025': (P0, '2025-12-31'), '2026': ('2026-01-01', P1), '2009-24': (C0, C1_)}

def boot_group(x, g, stat=np.nanmean, block=20, B=4000, seed=3):
    """block-bootstrap CI of a statistic of x within each label g (days resampled jointly)"""
    x, g = np.asarray(x, float), np.asarray(g); rng = np.random.default_rng(seed); i = boot_idx(len(x), block, B, rng); out = {}
    for r in REG:
        m = np.where(g == r, x, np.nan)[i]
        with np.errstate(all='ignore'): out[r] = np.nanquantile(np.nanmean(m, 1), [.025, .975])
    return out

# ---------- stops ----------
def stops():
    print('=== STOPS (SPY daily bars) ===')
    pc = s.close.shift(1); tr = np.maximum(s.high, pc) - np.minimum(s.low, pc); atr = tr.rolling(14).mean()
    O, H, Lo, C, A = (z.values for z in (s.open, s.high, s.low, s.close, atr)); n = len(s)
    def trade(side, mult, hold):
        """enter at open t+1, stop mult*ATR(t) away, exit at close of day t+hold; returns pnl %, hit flag, pnl without stop"""
        P, X, F = (np.full(n, np.nan) for _ in range(3))
        for t in range(n - hold):
            if np.isnan(A[t]) or np.isnan(mult[t]): continue
            e = O[t + 1]; st = e - side * mult[t] * A[t]; p = None
            for d in range(t + 1, t + hold + 1):
                if d > t + 1 and side * (O[d] - st) <= 0: p = O[d]; break
                if (side == 1 and Lo[d] <= st) or (side == -1 and H[d] >= st): p = st; break
            X[t] = p is not None; P[t] = side * ((p if p is not None else C[t + hold]) / e - 1); F[t] = side * (C[t + hold] / e - 1)
        return P, X, F
    doc = reg.map(dict(zip(REG, (1., 1., 1.5, 2.)))).values.astype(float); one = np.where(np.isnan(doc), np.nan, 1.)
    print('ATR% of price by regime 2025-26:', (atr / s.close)[P0:P1].groupby(reg[P0:P1]).mean().round(4).to_dict())
    for k in ('2025-26', '2009-24'):
        a, b = SAM[k]; sel = (idx >= a) & (idx <= b); avg = np.nanmean(doc[sel])
        for hold in (1, 5):
            for side, sn in ((1, 'long'), (-1, 'short')):
                rows = []
                sch = {'documented': doc, 'fixed 1.0x': one, f'fixed avg': one * avg}
                res = {nm: trade(side, m, hold) for nm, m in sch.items()}
                for nm, (p, x, f) in res.items():
                    q = pd.DataFrame({'p': p, 'x': x, 'f': f, 'g': reg.values}, idx)[sel].dropna()
                    row = {'scheme': nm, 'mult': avg if nm == 'fixed avg' else np.nan, 'pnl_bp': q.p.mean() * 1e4, 'nostop_bp': q.f.mean() * 1e4, 'hit': q.x.mean(), 'loss_if_hit_bp': q.p[q.x == 1].mean() * 1e4,
                           'worst1%_bp': q.p[q.p <= q.p.quantile(.01)].mean() * 1e4, 'recovered|hit': (q.f[q.x == 1] > 0).mean()}
                    for r in REG: row['hit_' + r] = q.x[q.g == r].mean()
                    rows.append(row)
                print(f'\n{k} hold={hold} {sn} n={len(q)}'); print(pd.DataFrame(rows).set_index('scheme').round(3).to_string())
                for base in ('fixed 1.0x', 'fixed avg'):
                    d = pd.Series(res['documented'][0] - res[base][0], idx)[sel].dropna().values * 1e4; i = boot_idx(len(d), 20, 5000, np.random.default_rng(1)); l, h = ci(d[i].mean(1)); print(f'   documented minus {base}: {d.mean():+.2f} bp/trade [{l:+.2f},{h:+.2f}]')
                h1 = pd.Series(res['fixed 1.0x'][1], idx)[sel]; print('   fixed-1.0x hit rate by regime, 95% CI:', {r: tuple(np.round(v, 2)) for r, v in boot_group(h1, reg[sel]).items()})

# ---------- options-style ----------
def options():
    print('\n=== VIX minus next-21-day realised volatility (vol points) ===  (not an options backtest)')
    lr = np.log(s.close / s.close.shift(1)); rv = lr.rolling(21).std().shift(-21) * 252 ** .5 * 100; vrp = s.vix - rv
    for k in ('2025-26', '2009-24'):
        a, b = SAM[k]; v = vrp[a:b].dropna(); g = reg.reindex(v.index); c = boot_group(v, g, block=40)
        t = v.groupby(g).agg(n='size', mean='mean', median='median', p5=lambda x: x.quantile(.05), worst='min', share_pos=lambda x: (x > 0).mean()).reindex(REG)
        t['mean_lo'], t['mean_hi'] = [c[r][0] for r in REG], [c[r][1] for r in REG]; t['vix'] = s.vix.reindex(v.index).groupby(g).mean(); t['rv'] = rv.reindex(v.index).groupby(g).mean(); t['vrp/vix'] = t['mean'] / t.vix
        print(k, 'all: mean %.2f share_pos %.2f' % (v.mean(), (v > 0).mean())); print(t.round(2).to_string())
    print('\nVIX buckets, full history 2006-26 (docs define option regimes by VIX: USAGE.md:204-214)')
    v = vrp.dropna(); g = pd.cut(s.vix.reindex(v.index), [0, 15, 20, 25, 30, 200], right=False); print(v.groupby(g).agg(n='size', mean='mean', median='median', p5=lambda x: x.quantile(.05), worst='min', share_pos=lambda x: (x > 0).mean()).round(2).to_string())
    print('\n=== VIX > 30 episodes 2006-2026 ===')
    vx = px('VIX').close.dropna(); 
    def episodes(rearm, res, h=63):
        out = []; armed = True
        for t in range(1, len(vx)):
            if armed and vx.iloc[t] > 30: 
                fut = vx.iloc[t + 1:]; d = np.argmax(fut.values < res) + 1 if (fut < res).any() else None
                full = d is not None or len(fut) >= h; out.append((vx.index[t].date(), d, full)); armed = False
            if not armed and vx.iloc[t] < rearm: armed = True
        return pd.DataFrame(out, columns=['start', 'days', 'usable'])
    for rearm, lab in ((30, 'every fresh close above 30'), (25, 're-arm after close < 25'), (20, 're-arm after close < 20')):
        for res in (30, 25, 20):
            e = episodes(rearm, res); u = e[e.usable]; ok = (u.days <= 63).sum(); 
            from scipy.stats import beta
            lo, hi = beta.ppf(.025, ok, len(u) - ok + 1) if ok else 0, beta.ppf(.975, ok + 1, len(u) - ok) if ok < len(u) else 1
            print(f'{lab:28s} resolved = back below {res}: {ok}/{len(u)} = {ok/len(u):.0%} within 63 days (exact 95% CI {lo:.0%}-{hi:.0%}), median {u.days.median():.0f} d, slowest {u.days.max():.0f} d')
    e = episodes(20, 20); e['peak'] = [vx[str(d):].iloc[:(int(n) if n == n and n else 63)].max() for d, n in zip(e.start, e.days)]; print(e.to_string())
    m = vx[vx > 30]; d63 = np.array([(vx[t:].iloc[1:64] < 30).any() for t in m.index[:]]); print('every day with VIX>30:', len(m), 'share below 30 at some point in next 63d %.2f' % d63.mean())

# ---------- momentum ----------
def momentum():
    print('\n=== MOMENTUM vs MEAN REVERSION by regime at t ===')
    nxt = ret.shift(-1); r5 = s.close.pct_change(5); nx5 = s.close.shift(-5) / s.close - 1
    for k in ('2025-26', '2009-24'):
        a, b = SAM[k]; f = pd.DataFrame({'r': ret, 'n': nxt, 'g': reg, 'r5': r5, 'n5': nx5})[a:b].dropna(); rows = []; rng = np.random.default_rng(5); i = boot_idx(len(f), 20, 4000, rng)
        ga = f.g.values
        for grp in REG + ['calm (low+normal)', 'stressed (elev+ext)', 'all']:
            m = np.isin(ga, {'calm (low+normal)': REG[:2], 'stressed (elev+ext)': REG[2:], 'all': REG}.get(grp, [grp])); q = f[m]
            def ac(x, y, w): 
                sw = w.sum(-1); mx, my = (x * w).sum(-1) / sw, (y * w).sum(-1) / sw; return ((x * y * w).sum(-1) / sw - mx * my) / np.sqrt(((x**2 * w).sum(-1) / sw - mx**2) * ((y**2 * w).sum(-1) / sw - my**2))
            x, y, w = f.r.values, f.n.values, m.astype(float); mom = np.sign(x) * y
            with np.errstate(all='ignore'): ba = ac(x[i], y[i], w[i]); bm = (mom[i] * w[i]).sum(1) / w[i].sum(1) * 1e4
            m5 = np.sign(f.r5.values) * f.n5.values
            rows.append(dict(group=grp, n=int(m.sum()), ac1=ac(x, y, w), ac1_lo=np.nanquantile(ba, .025), ac1_hi=np.nanquantile(ba, .975), rank_ac=q.r.corr(q.n, method='spearman'), follow_bp=(mom * w).sum() / w.sum() * 1e4, follow_lo=np.nanquantile(bm, .025), follow_hi=np.nanquantile(bm, .975), same_sign=(np.sign(q.r) == np.sign(q.n)).mean(), follow5_bp=m5[m].mean() * 1e4))
            if grp.startswith('calm'): keep = ba
            if grp.startswith('stressed'): d = ba - keep; print(k, 'autocorr stressed minus calm: %.3f [%.3f, %.3f]' % (rows[-1]['ac1'] - rows[-2]['ac1'], *np.nanquantile(d, [.025, .975])))
        print(pd.DataFrame(rows).set_index('group').round(3).to_string())

# ---------- labels ----------
def spells(x):
    x = x.dropna(); k = (x != x.shift()).cumsum(); return x.groupby(k).agg(['first', 'size']).assign(start=[g.index[0] for _, g in x.groupby(k)])
def strict(raw, n=3):
    """what the docs describe: the SAME new label must hold n consecutive days"""
    out, cur, prop, c = [], None, None, 0
    for v in raw:
        if v is None or v != v: out.append(cur); prop, c = None, 0; continue
        if v == cur: prop, c = None, 0
        elif v == prop: c += 1
        else: prop, c = v, 1
        if cur is None: cur = v
        elif c >= n: cur, prop, c = v, None, 0
        out.append(cur)
    return pd.Series(out, raw.index)
def labels():
    print('\n=== LABELS ==='); toy = pd.Series(['normal'] * 4 + ['elevated'] * 6 + ['extreme'] + ['elevated'] * 3); print('toy raw     ', list(toy.str[:3])); print('toy filtered', list(apply_persistence_filter(toy, 3).str[:3]))
    toy2 = pd.Series(['normal'] * 4 + ['elevated', 'extreme'] + ['normal'] * 4); print('toy2 raw     ', list(toy2.str[:3])); print('toy2 filtered', list(apply_persistence_filter(toy2, 3).str[:3]))
    var = {'raw': s.regime_raw, 'filtered (code)': reg, 'strict 3-day (docs)': strict(s.regime_raw.where(s.composite_score.notna(), None))}
    for k, (a, b) in SAM.items():
        yrs = len(s[a:b]) / 252; rows = []
        for nm, x in var.items():
            z = spells(x[a:b]); f, sz = z['first'].values, z['size'].values
            wh = sum(1 for j in range(1, len(z) - 1) if sz[j] <= 5 and f[j - 1] == f[j + 1])
            hi = pd.Series(np.isin(x[a:b], REG[2:])); rows.append(dict(label=nm, trans_yr=(len(z) - 1) / yrs, med_spell=np.median(sz), mean_spell=sz.mean(), share_spells_le5=(sz <= 5).mean(), whipsaws=wh, whipsaw_share=wh / max(1, len(z) - 1), risk_onoff_switch_yr=(hi != hi.shift()).iloc[1:].sum() / yrs, **{r: (x[a:b] == r).mean() for r in REG}))
        print('\n', k); print(pd.DataFrame(rows).set_index('label').round(3).to_string())
        z = spells(reg[a:b]); print('   filtered spell length by regime (mean/median/max/count):', z.groupby('first')['size'].agg(['mean', 'median', 'max', 'count']).round(1).reindex(REG).to_dict('index'))
    d = (reg != s.regime_raw)[P0:P1].mean(); print('\nshare of 2025-26 days filtered != raw: %.3f' % d)
    # confirmation lag: how many consecutive raw days preceded each filtered change
    for nm in ('filtered (code)',):
        x = reg[C0:P1]; ch = x.index[(x != x.shift()) & x.shift().notna()]; lag = []
        for t in ch:
            j = idx.get_loc(t); c = 0
            while s.regime_raw.iloc[j - c] == reg.iloc[j]: c += 1
            lag.append(c)
        print('consecutive raw days in the new label when the filtered label changes, 2009-26:', pd.Series(lag).value_counts().sort_index().to_dict())
    for a, b, nm in ((P0, P1, '2025-26'), (C0, C1_, '2009-24')):
        q = ret[a:b].nsmallest(10); rows = []
        for t in q.index:
            j = idx.get_loc(t)
            def first(x):  # trading days after t until label is elevated/extreme (0 = on the day; negative = already on, days before)
                h = np.isin(x.values, REG[2:]); 
                if h[j - 1]: return 'already on'
                k_ = np.argmax(h[j:j + 60]) if h[j:j + 60].any() else None; return k_
            e = lambda x: LADDERS['mid'][REG.index(x)]
            rows.append(dict(date=t.date(), ret=round(ret[t] * 100, 2), score_before=round(s.composite_score.iloc[j - 1], 2), raw_before=s.regime_raw.iloc[j - 1], filt_before=reg.iloc[j - 1], raw_day=s.regime_raw.iloc[j], filt_day=reg.iloc[j], lag_raw=first(s.regime_raw), lag_filt=first(reg), lag_strict=first(var['strict 3-day (docs)']), expo_held=e(reg.iloc[j - 1])))
        t_ = pd.DataFrame(rows); print(f'\n10 largest SPY down days {nm}: mean exposure held into them {t_.expo_held.mean():.2f} vs sample mean {expo(reg)[a:b].mean():.2f}'); print(t_.to_string())
        u = ret[a:b].nlargest(10); eu = [LADDERS['mid'][REG.index(reg.iloc[idx.get_loc(t) - 1])] for t in u.index]; print('10 largest up days: mean exposure held %.2f; dates' % np.mean(eu), [(str(t.date()), round(v * 100, 2)) for t, v in u.items()])
    # what each label version earns: SPY next open, mid ladder
    L = legs(s[['open', 'high', 'low', 'close']]); 
    for k in ('2025-26', '2009-24'):
        a, b = SAM[k]
        for nm, x in var.items():
            w = expo(x); r, T = simulate(L, w, 1e-4); h = held(w)[a:b]; st = stats(r[a:b], T[a:b], h); m = h.mean() * ret[a:b].mean() * 252; print(f'{k} {nm:20s}', {q: round(v, 3) for q, v in st.items()}, 'timing vs matched constant %+.4f' % (st['ret'] - m))
    print('\nnext-day SPY return and vol by regime at close t (bp, ann vol %)'); 
    for k, (a, b) in SAM.items():
        n = ret.shift(-1)[a:b]; g = reg[a:b]; c = boot_group(n * 1e4, g); print(k, {r: (int((g == r).sum()), round(n[g == r].mean() * 1e4, 1), tuple(np.round(c[r], 0)), round(n[g == r].std() * 252 ** .5 * 100, 1)) for r in REG})

if __name__ == '__main__':
    import sys
    for f in sys.argv[1:] or ['stops', 'options', 'momentum', 'labels']: globals()[f]()
