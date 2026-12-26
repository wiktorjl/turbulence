"""A1 merge checks: independent re-derivation of the main A2 claims, and the filter/hysteresis comparison for the theory report.
Usage: TURBULENCE_DATA_DIR=... python A1_merge_checks.py verify|rules|sim|r2"""
import os, sys, warnings, logging
import numpy as np, pandas as pd
warnings.filterwarnings('ignore'); logging.disable(logging.WARNING)
from turbulence import storage
from turbulence.tier1 import calculate_tier1_indicators
from turbulence.tier2 import rolling_garch_volatility, fit_gaussian_hmm
from turbulence.tier3 import KritzmanLiTurbulence
from turbulence.composite import CompositeScorer, apply_persistence_filter
from turbulence.cli_compute import _build_returns_matrix
D = os.environ['TURBULENCE_DATA_DIR']; c = pd.read_parquet(f'{D}/signal_canonical.parquet')
O = {'low': 0, 'normal': 1, 'elevated': 2, 'extreme': 3}; T5 = ['SPY', 'TLT', 'GLD', 'UUP', 'HYG']; ALL = T5 + ['^VIX', '^VIX3M']
v = c[c.composite_score.notna()]; raw = v.regime_raw.map(O).values; n = len(v); YRS = n / 252
def three_in_a_row(a, k=3):
    """Documented rule without a counter: the label is the last class that has appeared k days running."""
    a = pd.Series(a); same = (a.rolling(k).max() == a.rolling(k).min()); out = a.where(same).ffill(); return out.fillna(a.iloc[0]).astype(int).values
def scores(df, garch=None, tail=None):
    s = df[df.ticker == 'SPY'].sort_values('date').reset_index(drop=True)
    for t, nm in (('^VIX', 'vix'), ('^VIX3M', 'vix3m')): s = s.merge(df[df.ticker == t][['date', 'close']].rename(columns={'close': nm}), on='date', how='left')
    s = calculate_tier1_indicators(s, vix_col='vix', vix3m_col='vix3m'); lr = np.log(s.close / s.close.shift(1))
    s['garch_vol'] = garch.reindex(pd.to_datetime(s.date)).values if garch is not None else rolling_garch_volatility(lr.iloc[-tail:], window=252, min_periods=252)
    k = KritzmanLiTurbulence(window=252).calculate(_build_returns_matrix(df, T5)); s = s.merge(k.rename('turbulence_index').rename_axis('date').reset_index(), on='date', how='left').set_index('date')
    r = CompositeScorer().calculate(s.vix, s.vix_term_structure_ratio, s.garman_klass_vol, s.turbulence_index, s.garch_vol); return r

def verify():
    print('=== V1 persistence filter'); lab = v.regime.map(O); ok = lab.notna().values; a, d = lab[ok].astype(int).values, three_in_a_row(raw)[ok]
    ch = lambda x: int((np.diff(x) != 0).sum()); print(f'  labels {ok.sum()}; shipped != documented on {(a != d).sum()} ({(a != d).mean():.1%}); changes shipped {ch(a)}, documented {ch(d)}, raw {ch(raw)}')
    alt = apply_persistence_filter(v.regime_raw, 4).map(O).values[ok]; print(f'  minimal fix (setting 4 = three days of any differing label): differs from shipped on {(alt != a).mean():.1%}, changes {ch(alt)}; from documented on {(alt != d).mean():.1%}')
    print('=== V2 look-ahead: corrupt every price after the cut (random x0.5-2) instead of deleting it; 8 random cuts, last 5 days before each')
    df = storage.load_all_prices(ALL); df['date'] = pd.to_datetime(df.date); g = np.random.default_rng(7); days = v.index[400:-30]; mx = 0; mis = 0; cnt = 0
    for cut in sorted(g.choice(len(days), 8, replace=False)):
        cut = days[cut]; x = df[df.date <= cut + pd.Timedelta(days=40)].copy(); f = x.date > cut; m = g.uniform(.5, 2, f.sum())
        for col in ('open', 'high', 'low', 'close'): x.loc[f, col] = x.loc[f, col] * m * g.uniform(.98, 1.02, f.sum())
        nf = x[(x.ticker == 'SPY') & f].shape[0]; r = scores(x, tail=nf + 5 + 251 + 252); w = r['composite_score'].loc[:cut].dropna().index[-5:]
        dd = (r['composite_score'][w] - c.composite_score[w]).abs().max(); bad = (r['regime_raw'][w] != c.regime_raw[w]).sum(); aft = (r['composite_score'].loc[cut:].iloc[1:] - c.composite_score).abs().max(); mx = max(mx, dd); mis += bad; cnt += len(w)
        print(f'  cut {cut.date()} days compared {len(w)} max|diff| {dd:.1e} label mismatches {bad}  (after the cut the corrupted score moves by up to {aft:.2f})')
    print(f'  total {cnt} days, max diff {mx:.1e}, mismatches {mis}')
    print('=== V3 one missing row (canonical GARCH values reused)'); spyd = set(df[df.ticker == 'SPY'].date)
    print('  gaps in the frozen data against SPY dates from each start:', {t: len({q for q in spyd if q >= df[df.ticker == t].date.min()} - set(df[df.ticker == t].date)) for t in ALL})
    for t in ('TLT', 'HYG', '^VIX', '^VIX3M'):
        for day in ('2012-05-10', '2023-03-15'):
            r = scores(df[~((df.ticker == t) & (df.date == day))], garch=c.garch_vol); s = r['composite_score'].reindex(v.index); lost = s.index[s.isna()]; ff = r['regime'].reindex(v.index)[lost]
            print(f'  {t:7s}{day}: scores lost {len(lost)} ({lost[0].date()} to {lost[-1].date()}); label frozen at {sorted(set(ff.dropna()))}; later scores changed {((s - c.composite_score.reindex(v.index)).abs() > 1e-12).sum()}')
    print('=== V4 HMM errors: 120 random 252-day windows (my sample), rolling_hmm_probabilities arguments (seed 42)')
    z = pd.DataFrame({'r': np.log(c.close).diff(), 'norm': (c.high - c.low) / c.close, 'usd': c.high - c.low}).dropna(); ends = np.sort(g.choice(np.arange(251, len(z)), 120, replace=False))
    for ns in (2, 3):
        for rg in ('norm', 'usd'):
            bad = 0; msg = {}
            for e in ends:
                w = z.iloc[e - 251:e + 1]
                try: fit_gaussian_hmm(w.r, w[rg], n_states=ns)
                except Exception as ex: bad += 1; k = f'{type(ex).__name__}: {str(ex)[:70]}'; msg[k] = msg.get(k, 0) + 1
            se = np.sqrt(bad / 120 * (1 - bad / 120) / 120); print(f"  {ns} states, range {'(H-L)/close' if rg == 'norm' else 'H-L in dollars'}: error in {bad}/120 = {bad / 120:.0%} (binomial s.e. {se:.0%}) {msg}")
    print('=== V5 attainable maximum with the term structure at 0'); z0 = v[v.vix_term_structure == 0]
    print(f'  largest rank = 251/252 = {251 / 252:.4f}; 0.85 x that = {.85 * 251 / 252:.5f}; plus 0.15 = {.85 * 251 / 252 + .15:.5f}; observed max when TS=0: {z0.composite_score.max():.4f} on {len(z0)} days; raw extreme on {(z0.composite_score >= .75).sum()} of them; mean rank needed {.75 / .85:.3f}')
    print('=== V6 term structure as a 252d percentile'); 
    from turbulence.composite import calculate_percentile_rank as pr, calculate_composite_score as cs, classify_regime_simple as cl
    K = ['vix_percentile', 'vix_term_structure', 'realized_vol_percentile', 'turbulence_percentile', 'garch_vol_percentile']; q = {k: c[k] for k in K}; q['vix_term_structure'] = pr(c.vix_term_structure_ratio); s2 = cs(q); s2 = s2[s2.notna()]
    l2 = apply_persistence_filter(cl(s2)); l1 = apply_persistence_filter(cl(c.composite_score.reindex(s2.index))); print(f'  labels changed {(l1 != l2).mean():.1%} (n={len(s2)}); extreme share {(l1 == "extreme").mean():.1%} -> {(l2 == "extreme").mean():.1%}')

def hyst(s, up, dn):
    """Enter level j at up[j-1], leave it below dn[j-1]."""
    st = int(np.searchsorted((.25, .5, .75), s[0], side='right')); out = []
    for x in s:
        while st < 3 and x >= up[st]: st += 1
        while st > 0 and x < dn[st - 1]: st -= 1
        out.append(st)
    return np.array(out)
def rules():
    S = v.composite_score.values; t = np.array([.25, .5, .75]); ship = v.regime.map(O); ship = ship.where(ship.notna(), v.regime_raw.map(O)).astype(int).values
    R = {'no filter': raw, 'shipped (2 days)': ship, 'documented (3 days)': three_in_a_row(raw), '4 days': three_in_a_row(raw, 4)}
    for w in (.05, .10, .15, .20, .25): R[f'hyst exit -{w:.2f}'] = hyst(S, t, t - w)
    for w in (.10, .20, .30): R[f'hyst +/-{w / 2:.2f}'] = hyst(S, t + w / 2, t - w / 2)
    R['docs: .75 in/.60 out + shipped'] = None
    e = hyst(S, t, np.array([.25, .50, .60])); R['docs: .75 in/.60 out + shipped'] = apply_persistence_filter(pd.Series(e)).astype(int).values
    pf = lambda z: apply_persistence_filter(pd.Series(z)).astype(int).values
    R['removed Feb 2026 + shipped'] = pf(hyst(S, t, np.array([.20, .45, .60])))      # git 1e7d744^, DEFAULT_HYSTERESIS
    for w in (.10, .20): R[f'hyst +/-{w / 2:.2f} + shipped'] = pf(hyst(S, t + w / 2, t - w / 2))
    for h in (2, 3): R[f'EMA half-life {h}d'] = np.searchsorted(t, pd.Series(S).ewm(halflife=h).mean().values, side='right')
    lr = np.log(c.close / c.close.shift(1)); on = np.log(c.open / c.close.shift(1))**2; gk = .5 * np.log(c.high / c.low)**2 - (2 * np.log(2) - 1) * np.log(c.close / c.open)**2; dv = on + gk
    F = {h: np.log(dv.rolling(h).mean().shift(-h)).reindex(v.index).values for h in (1, 5, 21)}; base = np.log(dv.rolling(252).mean()).reindex(v.index).values
    cen = pd.Series(S).rolling(11, center=True).mean().values; truth = np.where(np.isnan(cen), np.nan, np.searchsorted(t, np.nan_to_num(cen), side='right')); m = ~np.isnan(truth)
    # lasting onsets: raw score crosses .5 and the next 10-day mean stays above it, coming from a 10-day mean below it
    sr = pd.Series(S); up = np.flatnonzero((sr >= .5) & (sr.shift(1) < .5) & (sr.shift(1).rolling(10).mean() < .5) & (sr[::-1].rolling(10).mean()[::-1] >= .5)); dn = np.flatnonzero((sr < .5) & (sr.shift(1) >= .5) & (sr.shift(1).rolling(10).mean() >= .5) & (sr[::-1].rolling(10).mean()[::-1] < .5))
    dly = lambda a, st, hi: np.median([next((k for k in range(0, 40) if i + k < n and (a[i + k] >= 2) == hi), 40) for i in st])
    def r2(a, y, i):
        a, y = a[i], y[i]; k = ~np.isnan(y); a, y = a[k], y[k]; mu = y.mean(); return sum((a == j).sum() * (y[a == j].mean() - mu)**2 for j in range(4) if (a == j).any()) / ((y - mu)**2).sum()
    per = {'all': np.ones(n, bool), '2008-16': v.index < '2017', '2017-24': (v.index >= '2017') & (v.index < '2025'), '2025-26': v.index >= '2025'}
    print('=== R1 all rules on the actual score. No rule was fitted; every column describes 2008-2026 unless a period is named')
    print(f"  lasting crossings of 0.50: {len(up)} up, {len(dn)} down. wrong = differs from the class of an 11-day centred mean score (uses future days, evaluation only)")
    print(f"{'rule':32s}{'chg/yr':>7s}{'rev5':>6s}{'!=raw':>7s}{'wrong':>7s}{'elev+':>7s}{'up dly':>7s}{'dn dly':>7s} | R2 of log RV on labels h=1,5,21 | R2 h=5 relative to own year, by period")
    for k, a in R.items():
        ch = np.flatnonzero(np.diff(a)) + 1; rev = np.mean([ch[q + 1] - ch[q] <= 5 and a[ch[q + 1]] == a[ch[q] - 1] for q in range(len(ch) - 1)])
        print(f"{k:32s}{len(ch) / YRS:7.1f}{rev:6.2f}{(a != raw).mean():7.3f}{(a[m] != truth[m]).mean():7.3f}{(a >= 2).mean():7.3f}{dly(a, up, True):7.0f}{dly(a, dn, False):7.0f} | " + ' '.join(f'{r2(a, F[h], per["all"]):.3f}' for h in (1, 5, 21)) + ' | ' + ' '.join(f'{p}:{r2(a, F[5] - base, i):.3f}' for p, i in per.items()))
    rng = np.random.default_rng(3); L = 63; B = 1000; idx = [np.concatenate([np.arange(q, q + L) for q in rng.integers(0, n - L, n // L + 1)])[:n] for _ in range(B)]
    def pair(a, b, f): d = [f(R[a], i) - f(R[b], i) for i in idx]; return f(R[a], np.arange(n)) - f(R[b], np.arange(n)), np.percentile(d, [2.5, 97.5])
    print('=== R2 paired differences, 63-day block bootstrap, 1000 draws')
    prs = [('shipped (2 days)', 'documented (3 days)'), ('shipped (2 days)', 'hyst exit -0.15'), ('shipped (2 days)', 'hyst +/-0.05'), ('shipped (2 days)', 'hyst +/-0.10'), ('documented (3 days)', 'hyst +/-0.10'), ('documented (3 days)', 'hyst exit -0.20')]
    tr = np.where(m, truth, np.nan)
    for a, b in prs:
        o = [f'R2 h={h}: {x:+.3f} [{q[0]:+.3f},{q[1]:+.3f}]' for h in (1, 5, 21) for x, q in [pair(a, b, lambda z, i, h=h: r2(z, F[h], i))]]
        x, q = pair(a, b, lambda z, i: np.nanmean(np.where(np.isnan(tr[i]), np.nan, z[i] != tr[i]))); y, w = pair(a, b, lambda z, i: (np.diff(z[i]) != 0).sum() / YRS)
        print(f'  {a} minus {b}: ' + '; '.join(o) + f'; wrong {x:+.3f} [{q[0]:+.3f},{q[1]:+.3f}]')
    print('=== R3 days on which the shipped and documented labels disagree'); a, b = R['shipped (2 days)'], R['documented (3 days)']; dd = a != b; hi = dd & (a > b); lo = dd & (a < b)
    print(f'  {dd.sum()} days: shipped higher {hi.sum()}, lower {lo.sum()}; score mean on those: {S[hi].mean():.3f} / {S[lo].mean():.3f}')
    fw = pd.Series(raw).astype(float)[::-1].shift(1).rolling(5).mean()[::-1].values; k = dd & ~np.isnan(fw); da, db = np.abs(a - fw)[k], np.abs(b - fw)[k]; idk = np.flatnonzero(k)
    bs = [np.mean((np.abs(a - fw) - np.abs(b - fw))[i][k[i]]) for i in idx]; print(f'  distance to the mean raw class of the next 5 days: shipped {da.mean():.3f}, documented {db.mean():.3f}, difference CI {np.percentile(bs, [2.5, 97.5]).round(3)}; shipped closer on {(da < db).mean():.0%}, documented closer on {(da > db).mean():.0%}')
    rel = F[5] - base; tm = lambda f, i: np.nanmean(f[i]); adj = pd.DataFrame({'y': rel, 'a': a, 'b': b, 'hi': hi, 'lo': lo}).dropna()
    print('  next-5-day log vol relative to own year, mean: shipped higher %.3f, shipped lower %.3f, agree %.3f' % (rel[hi].mean(), np.nanmean(rel[lo]), np.nanmean(rel[~dd])))
    sq = lambda lab, i: np.nanmean((rel[i] - np.array([np.nanmean(rel[(a == j) & (b == j)]) for j in range(4)])[lab[i]])**2)
    ii = np.flatnonzero(dd); g0 = np.array([np.nanmean(rel[(a == j) & (b == j)]) for j in range(4)]); ea, eb = (rel - g0[a])**2, (rel - g0[b])**2; df_ = np.where(dd, ea - eb, np.nan)
    bs = [np.nanmean(df_[i]) for i in idx]; print(f'  squared error if each day is read at its label\'s average vol: shipped {np.nanmean(ea[dd]):.4f}, documented {np.nanmean(eb[dd]):.4f}, difference {np.nanmean(df_):+.4f} CI {np.percentile(bs, [2.5, 97.5]).round(4)}')
    print('=== R4 choose the width on 2008-2016 to match the shipped change rate there, then test 2017-2026 unseen'); A = v.index < '2017'; BB = ~A; cr = lambda z, i: (np.diff(z[i]) != 0).sum() / (i.sum() / 252); tgt = cr(a, A)
    for nm, fam in (('one-sided', lambda w: hyst(S, t, t - w)), ('symmetric', lambda w: hyst(S, t + w / 2, t - w / 2))):
        ws = np.arange(.02, .40, .01); w = ws[np.argmin([abs(cr(fam(q), A) - tgt) for q in ws])]; z = fam(w); q = m & BB
        fr = lambda x, i: r2(x, F[5] - base, i); ib = np.flatnonzero(BB); bl = [np.concatenate([ib[s_:s_ + L] for s_ in rng.integers(0, len(ib) - L, len(ib) // L + 1)])[:len(ib)] for _ in range(1000)]; cd = [fr(a, i) - fr(z, i) for i in bl]; we = [np.nanmean(np.where(np.isnan(tr[i]), np.nan, 1. * (a[i] != tr[i]) - (z[i] != tr[i]))) for i in bl]
        print(f'  {nm}: total width {w:.2f} (change rate 2008-16 {cr(z, A):.1f} vs shipped {tgt:.1f}). 2017-26: changes/yr {cr(z, BB):.1f} vs {cr(a, BB):.1f}; wrong {(z[q] != truth[q]).mean():.3f} vs {(a[q] != truth[q]).mean():.3f} (shipped minus hyst CI {np.percentile(we, [2.5, 97.5]).round(3)}); R2 h=5 {fr(z, BB):.3f} vs {fr(a, BB):.3f} (CI {np.percentile(cd, [2.5, 97.5]).round(3)})')
    e_ = lambda z, i: np.nanstd(np.log(z[i]) + y_[i])
    print('=== R5 risk spread of label sizing (1,1,.625,.5), sd of log(size x next-21d vol), and size turnover per year'); sz = np.array([1, 1, .625, .5]); y = y_ = F[21] / 2; k = ~np.isnan(y)
    for nm in ('no filter', 'shipped (2 days)', 'documented (3 days)', 'hyst +/-0.10'): z = sz[R[nm]]; print(f'  {nm:22s} {np.std(np.log(z[k]) + y[k]):.4f}  turnover {np.abs(np.diff(z)).sum() / YRS:.2f}x')
    for nm in ('documented (3 days)', 'hyst +/-0.10'): z0, z1 = sz[a], sz[R[nm]]; print(f'  shipped minus {nm}: {e_(z0, np.arange(n)) - e_(z1, np.arange(n)):+.4f} CI {np.percentile([e_(z0, i) - e_(z1, i) for i in idx], [2.5, 97.5]).round(4)}')

def sim():
    """Paired simulation on the composite analogue of A1_sims.py: 2-day, 3-day and deadband rules, each tuned to flag 10% of calm days."""
    from A1_sims import world, persist, hyst as hy, metrics, rank, ewm
    N, lo = 120, 1300; print(f'=== S1 {N} paths x 5000 days per world; differences are paired by path')
    for kind in ('switch', 'smooth', 'drift'):
        P = []
        for sd in range(N):
            st, gk, kl = world(kind, 5000 + sd); P.append((st, (.20 * rank(pd.Series(gk).rolling(30).mean().values) + .15 * rank(ewm(gk, 11)) + .25 * rank(ewm(gk, 5)) + .25 * rank(kl)) / .85))
        fam = {'2-day': lambda s, q: persist((s >= q).astype(int), 2), '3-day': lambda s, q: persist((s >= q).astype(int), 3), 'deadband .10 wide': lambda s, q: hy(s, q + .05, q - .05), 'deadband .20 wide': lambda s, q: hy(s, q + .10, q - .10)}; H = {}
        for nm, f in fam.items():
            a, b = .2, .98
            for _ in range(16):
                q = (a + b) / 2; fa = np.mean([f(s, q)[lo:][st[lo:] == 0].mean() for st, s in P]); a, b = (q, b) if fa > .10 else (a, q)
            r = [metrics(f(s, q), st, lo) for st, s in P]; dl = np.concatenate([x[0] for x in r]); H[nm] = np.array([x[2] for x in r]); w = np.array([x[4] for x in r]); H[nm + 'c'] = w
            print(f'  {kind:7s}{nm:20s} threshold {q:.3f} days caught {H[nm].mean():.3f}, median delay {np.median(np.where(np.isnan(dl), 999, dl)):.0f}d, missed {np.isnan(dl).mean():.3f}, changes/yr {w.mean():.1f}, calm days flagged {fa:.3f}')
        for x, y in (('2-day', '3-day'), ('2-day', 'deadband .10 wide'), ('2-day', 'deadband .20 wide'), ('3-day', 'deadband .20 wide')): d = H[x] - H[y]; print(f'     caught, {x} minus {y}: {d.mean():+.4f} +/- {1.96 * d.std() / N**.5:.4f}')

def r2():
    """In-sample R2 of VIX and the composite for next-21-day log realised vol: absolute target, and target relative to the trailing year."""
    lr = np.log(c.close / c.close.shift(1)); f = np.log(np.sqrt((lr**2).rolling(21).mean().shift(-21))); yr = np.log(np.sqrt((lr**2).rolling(252).mean())); lv = np.log(c.vix)
    q = pd.DataFrame({'abs': f, 'rel': f - yr, 'composite': c.composite_score, 'log VIX': lv, 'log VIX - 252d mean': lv - lv.rolling(252).mean(), 'log VIX - log trailing-year RV': lv - yr, 'garch': np.log(c.garch_vol)}).reindex(v.index).dropna(subset=['abs']); m = len(q); rng = np.random.default_rng(0); L = 63
    idx = [np.concatenate([np.arange(a, a + L) for a in rng.integers(0, m - L, m // L + 1)])[:m] for _ in range(1000)]
    print(f'=== Q1 IN-SAMPLE, n={m} overlapping days, {q.index[0].date()} to {q.index[-1].date()}; 63-day block bootstrap')
    for tg in ('abs', 'rel'):
        y = q[tg].values; g = lambda k, i: np.corrcoef(q[k].values[i], y[i])[0, 1]**2
        for k in ('composite', 'log VIX', 'log VIX - 252d mean', 'log VIX - log trailing-year RV'): print(f"  target {tg}: {k:32s} {g(k, slice(None)):.3f} CI {np.percentile([g(k, i) for i in idx], [2.5, 97.5]).round(2)}  minus composite CI {np.percentile([g(k, i) - g('composite', i) for i in idx], [2.5, 97.5]).round(3)}")
    X = lambda i, ks: np.c_[np.ones(len(i)), q[ks].values[i]]; R = lambda i, ks, y: 1 - ((y[i] - X(i, ks) @ np.linalg.lstsq(X(i, ks), y[i], rcond=None)[0])**2).sum() / ((y[i] - y[i].mean())**2).sum(); y = q['abs'].values; al = np.arange(m)
    print('  adding the composite to log VIX: %.3f -> %.3f, gain CI %s' % (R(al, ['log VIX'], y), R(al, ['log VIX', 'composite'], y), np.percentile([R(i, ['log VIX', 'composite'], y) - R(i, ['log VIX'], y) for i in idx], [2.5, 97.5]).round(3)))
    print('  sizing: sd of log(size x next-21d vol) by period; labels (1,1,.625,.5)'); lab = v.regime.map({'low': 1, 'normal': 1, 'elevated': .625, 'extreme': .5}).reindex(q.index).fillna(1)
    Z = {'constant': 0 * q['abs'], 'labels': np.log(lab), '1/VIX': -q['log VIX'], '1/GARCH vol': -q['garch']}
    for nm, w in (('2008-26', q.index > '2000'), ('before 2025', q.index < '2025'), ('2025-26', q.index >= '2025')):
        E = {k: (z + q['abs'])[w].values for k, z in Z.items()}; k_ = w.sum(); L_ = 63; ib = [np.concatenate([np.arange(a, a + L_) for a in rng.integers(0, k_ - L_, k_ // L_ + 1)])[:k_] for _ in range(1000)]
        print(f'   {nm:12s} n={k_}: ' + ', '.join(f'{k} {e.std():.3f}' for k, e in E.items()) + f"; labels minus 1/VIX {E['labels'].std() - E['1/VIX'].std():+.3f} CI {np.percentile([E['labels'][i].std() - E['1/VIX'][i].std() for i in ib], [2.5, 97.5]).round(3)}; labels minus constant {E['labels'].std() - E['constant'].std():+.3f} CI {np.percentile([E['labels'][i].std() - E['constant'][i].std() for i in ib], [2.5, 97.5]).round(3)}")
    for nm, w in (('before 2025', q.index < '2025'), ('2025-26', q.index >= '2025')): print(f'  {nm} (n={w.sum()}, fitted inside the period): log VIX {np.corrcoef(q["log VIX"][w], q["abs"][w])[0, 1]**2:.3f}, composite {np.corrcoef(q["composite"][w], q["abs"][w])[0, 1]**2:.3f}')
if __name__ == '__main__': {'verify': verify, 'rules': rules, 'sim': sim, 'r2': r2}[sys.argv[1]]()
