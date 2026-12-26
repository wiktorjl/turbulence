"""Merge of C1 and C2: independent re-derivation of C2's headline and the checks behind 3_empirical_report.md.
Usage: C_merge_checks.py [section ...]   sections: rederive ladders influence why power joint claims filter (the default), then patch and close.
'close' needs a signal rebuilt from the prices that 'patch' writes, see README.md. Accounting here is share-based and shares no code with C2_lib."""
import sys, warnings; warnings.filterwarnings('ignore')
from C1_lib import *
S2, S09 = ('2025-01-01', '2026-12-24'), ('2009-01-01', '2024-12-31')
BASE = (1, 1, .625, .25)
EPI = [('2025-02-26', '2025-05-19'), ('2025-11-04', '2025-12-02'), ('2026-02-27', '2026-04-15'), ('2026-06-05', '2026-07-10'), ('2026-10-30', '2026-12-24')]
A9 = pd.Timestamp('2025-04-09')

def run(d, w, a, b, bp=1.0, mode='open'):
    """w[t] is decided at close t and traded at the next open (or next close). Holds shares and cash; returns daily net returns and held exposure."""
    x = d.loc[:b]; o, c, w = x.open.values, x.close.values, w.reindex(x.index).values; k0 = x.index.searchsorted(pd.Timestamp(a)); T = len(x)
    cash, sh, last = 1.0, 0.0, 1.0; r = np.empty(T-k0); tr = 0.
    # enter at the previous close with the exposure then in force, so day one earns its overnight move
    sh = w[k0-2]*last/c[k0-1]; cash = last-sh*c[k0-1]
    for t in range(k0, T):
        p = o[t] if mode == 'open' else c[t]
        if mode == 'open' or t >= k0:
            eq = cash+sh*p; tgt = w[t-1]*eq/p; fee = bp*1e-4*abs(tgt-sh)*p; tr += abs(tgt-sh)*p/eq; sh = tgt; cash = eq-sh*p-fee
        v = cash+sh*c[t]; r[t-k0] = v/last-1; last = v
    return pd.Series(r, x.index[k0:]), pd.Series(w[k0-1:T-1], x.index[k0:]), tr/(T-k0)*252

def st(r): r = np.asarray(r); return 252*r.mean(), np.sqrt(252)*r.std(ddof=1), np.sqrt(252)*r.mean()/r.std(ddof=1)
def stat_idx(T, B, rng, m=20):
    """stationary bootstrap (geometric blocks, mean m): a different scheme from C2's circular blocks"""
    i = np.empty((B, T), int); i[:, 0] = rng.integers(0, T, B); new = rng.random((B, T)) < 1/m; s = rng.integers(0, T, (B, T))
    for t in range(1, T): i[:, t] = np.where(new[:, t], s[:, t], (i[:, t-1]+1) % T)
    return i
def gap(r, m, e, B=4000, seed=11, block=20):
    """strategy minus constant exposure at the same average; constant re-matched in every draw. Returns point, CI, bootstrap se for return and Sharpe"""
    r, m, e = map(np.asarray, (r, m, e)); I = stat_idx(len(r), B, np.random.default_rng(seed), block)
    def f(r, m, e): c = m*e.mean(-1, keepdims=True); return 252*(r.mean(-1)-c.mean(-1)), np.sqrt(252)*(r.mean(-1)/r.std(-1, ddof=1)-c.mean(-1)/c.std(-1, ddof=1))
    p = f(r, m, e); q = f(r[I], m[I], e[I]); return [(100*p[0], *(100*np.percentile(q[0], [2.5, 97.5])), 100*q[0].std()), (p[1], *np.percentile(q[1], [2.5, 97.5]), q[1].std())]
def g_(z): return f'ret {z[0][0]:+5.1f} [{z[0][1]:+.1f}, {z[0][2]:+.1f}]  Sharpe {z[1][0]:+.2f} [{z[1][1]:+.2f}, {z[1][2]:+.2f}]'
def expo(d, lad): return d.regime.map(dict(zip(LAB, lad))).astype(float)
def one(d, lad, s, **k):
    r, e, tn = run(d, expo(d, lad), *s, **k); m = d.close.pct_change().reindex(r.index); return r, m, e, tn

def rederive(d):
    print('\n=== REDERIVE C2 headline (share accounting, stationary bootstrap)')
    for nm, s in (('2025-26', S2), ('2009-24', S09)):
        r, m, e, tn = one(d, BASE, s); c, _, _ = run(d, pd.Series(e.mean(), d.index), *s)
        print(nm, f'n={len(r)} exposure {e.mean():.3f} turnover {tn:.1f}x | strategy ret/vol/Sharpe', np.round(st(r), 4), '| constant', np.round(st(c), 4), '| buy-hold', np.round(st(m), 4)); print('   gap', g_(gap(r, m, e)))
    r, m, e, _ = one(d, BASE, S2); print('   hold the label, trade only when it changes (exploratory):'); 
    x = d.loc[:S2[1]]; w = expo(d, BASE); k0 = x.index.searchsorted(pd.Timestamp(S2[0])); cash = 1-w.iloc[k0-2]; sh = w.iloc[k0-2]/x.close.iloc[k0-1]; last = 1; out = []
    for t in range(k0, len(x)):
        p = x.open.iloc[t]; eq = cash+sh*p
        if w.iloc[t-1] != w.iloc[t-2]: q = w.iloc[t-1]*eq/p; cash = eq-q*p-1e-4*abs(q-sh)*p; sh = q
        v = cash+sh*x.close.iloc[t]; out.append(v/last-1); last = v
    print('   ', np.round(st(out), 4))
    for y, s_ in (('2025', ('2025-01-01', '2025-12-31')), ('2026', ('2026-01-01', '2026-12-24'))): r, m, e, _ = one(d, BASE, s_); print(f'   {y}: strategy Sharpe {st(r)[2]:.2f} constant {st(m)[2]:.2f}', g_(gap(r, m, e)))
    q = [gap(*one(d, BASE, s_)[:3]) for s_ in (('2025-01-01', '2025-12-31'), ('2026-01-01', '2026-12-24'))]
    for k, n in ((0, 'return'), (1, 'Sharpe')): df, se = q[1][k][0]-q[0][k][0], np.hypot(q[0][k][3], q[1][k][3]); print(f'   2026 minus 2025, {n} gap: {df:+.2f} [{df-1.96*se:+.2f}, {df+1.96*se:+.2f}] (years treated as independent)')
    for bp, md in ((1, 'close'), (5, 'open')): r, m, e, _ = one(d, BASE, S2, bp=bp, mode=md); print(f'   next {md}, {bp} bp:', g_(gap(r, m, e)))
    rf = .04/252; r, m, e, _ = one(d, BASE, S2); print('   assumed 4%% cash rate, Sharpe on excess returns: strategy %.2f constant %.2f' % (st(r-rf*e)[2], st((m-rf)*e.mean())[2]))
    r, m, e, _ = one(d, BASE, S2); k = st(r)[1]/st(m)[1]; print(f'   constant with the same volatility: exposure {k:.2f} ret {100*k*st(m)[0]:.1f}% -> gap at equal volatility {100*(st(r)[0]-k*st(m)[0]):+.1f} points')

LADD = [('Mildest: 75 / 50', (1, 1, .75, .5), 'README.md:27-28 mild end'), ('README trading section: 62.5 / 50', (1, 1, .625, .5), 'README.md:268'), ('C2 primary: 62.5 / 25', BASE, 'midpoints of USAGE.md:188-189'),
        ('Worked examples: 50 / 25', (1, 1, .5, .25), 'USAGE.md:490,517'), ('Stand aside in extreme: 62.5 / 0', (1, 1, .625, 0), 'USAGE.md:361, QUICKREF.md:29'), ('Strictest: 50 / 0', (1, 1, .5, 0), 'USAGE.md:188-189 strict end'),
        ('Risk cut and wider stop: 41.7 / 25', (1, 1, .625/1.5, .25), 'cut risk 37.5% and 50%, stop 1.5x and 2x'), ('Table read literally: 37.5 / 75', (1, 1, .375, .75), 'USAGE.md:289-290')]
def ladders(d):
    print('\n=== LADDERS (elevated / extreme; low and normal 100%)')
    for nm, s in (('2025-26', S2), ('2009-24', S09)):
        print(nm)
        for l, lad, src in LADD: r, m, e, tn = one(d, lad, s); print(f'  {l:38s} exp {100*e.mean():.0f}% ret {100*st(r)[0]:5.1f} Sh {st(r)[2]:.2f} vs const {100*e.mean()*st(m)[0]:5.1f} {st(m)[2]:.2f} | gap', g_(gap(r, m, e)), '|', src)
        for l, lad in (('only elevated cut to 62.5', (1, 1, .625, 1)), ('only extreme cut to 25', (1, 1, 1, .25))): r, m, e, _ = one(d, lad, s); print(f'  [{l}]', g_(gap(r, m, e)))
        # whole surface, zero-loop approximation: close-to-close return times exposure set the evening before
        x = d.loc[s[0]:s[1]]; m = x.close.pct_change().fillna(d.close.pct_change()).values; L = d.lab.shift(1).loc[s[0]:s[1]].values; R = []; 
        for E in np.arange(0, 1.01, .05):
            for X in np.arange(0, E+.001, .05):
                w = np.choose(L.astype(int), [1, 1, E, X]); 
                if E == 1 and X == 1: continue
                q = w*m; R.append((E, X, 252*(q.mean()-w.mean()*m.mean()), st(q)[2]-st(m)[2]))
        R = np.array(R); print(f'  all {len(R)} ladders with extreme <= elevated <= 100%: return gap negative in {np.mean(R[:, 2] < 0):.0%}, Sharpe gap negative in {np.mean(R[:, 3] < 0):.0%}; best Sharpe gap {R[:, 3].max():+.2f} at elevated {R[R[:, 3].argmax(), 0]:.2f} extreme {R[R[:, 3].argmax(), 1]:.2f}')

def fc_stats(x, F, lab=''):
    ql = []
    for h in (5, 21): a, b = (qlike(x[f'V{h}'], F[h, k].reindex(x.index)) for k in ('vc', 'v')); ql.append(100*(a.mean()/b.mean()-1))
    s = lambda c: spear(x[c].dropna().values[None])[0]
    print(f"  {lab:46s} n={len(x)} Spearman 5d {s(['composite_score', 'V5']):.2f} 21d {s(['composite_score', 'V21']):.2f} (VIX {s(['vix', 'V5']):.2f} {s(['vix', 'V21']):.2f}) | partial given VIX 5d {f(ci(x[['composite_score', 'V5', 'vix']], spear))} 21d {f(ci(x[['composite_score', 'V21', 'vix']], spear))} | QLIKE 5d {ql[0]:+.1f}% 21d {ql[1]:+.1f}%")
def influence(d):
    print('\n=== INFLUENCE: sizing (C2 primary ladder), days removed from both strategy and constant')
    r, m, e, _ = one(d, BASE, S2); con = (r-m*e.mean()); con = con-0; idx = r.index; print('largest daily contributions to the gap, points a year:', {str(k.date()): round(100*v*252/len(r), 2) for k, v in pd.concat([con.nsmallest(5), con.nlargest(5)]).items()})
    def drop(lbl, mask): z = gap(r[~mask], m[~mask], e[~mask]); print(f'  {lbl:46s} dropped {int(mask.sum()):3d}  ', g_(z)); return z
    drop('nothing', idx == '1900'); drop('2025-04-09', idx == A9); drop('2025-04-03 to 04-10 (6 days)', (idx >= '2025-04-03') & (idx <= '2025-04-10'))
    drop('worst day and best day for the strategy', idx.isin([con.idxmin(), con.idxmax()])); drop('five worst and five best', idx.isin(con.nsmallest(5).index.append(con.nlargest(5).index)))
    for a, b in EPI: drop(f'episode {a} to {b}', (idx >= a) & (idx <= b))
    drop('all five episodes', np.any([(idx >= a) & (idx <= b) for a, b in EPI], axis=0))
    jk = np.array([(lambda k: 252*100*(r[k].mean()-e[k].mean()*m[k].mean()))(idx != t) for t in idx]); jS = np.array([(lambda k: st(r[k])[2]-st(m[k])[2])(idx != t) for t in idx]); print(f'  leave one day out: return gap {jk.min():.1f} to {jk.max():.1f}, Sharpe gap {jS.min():+.2f} to {jS.max():+.2f}; days that move the return gap by over 1 point: {int((abs(jk-252*100*(r.mean()-e.mean()*m.mean())) > 1).sum())}')
    print('\n=== INFLUENCE: forecast'); F = {(h, k): oos(d, c, h) for h in (5, 21) for k, c in {'v': ['lvix'], 'vc': ['lvix', 'composite_score']}.items()}; x = cut(d, '2025-26'); fc_stats(x, F, 'nothing')
    d2 = d.copy(); d2.loc[A9, 'v'] = np.nan
    for h in (5, 21): d2[f'V{h}'] = d2.v.rolling(h, min_periods=h-1).mean().shift(-h).where(d[f'V{h}'].notna())
    fc_stats(cut(d2, '2025-26'), F, '2025-04-09 variance removed from every window')
    d3 = d.copy(); d3.loc['2025-04-03':'2025-04-10', 'v'] = np.nan
    for h in (5, 21): d3[f'V{h}'] = d3.v.rolling(h, min_periods=1).mean().shift(-h).where(d[f'V{h}'].notna())
    fc_stats(cut(d3, '2025-26'), F, '3 to 10 April 2025 variance removed likewise')
    p = d.index.get_loc(A9); fc_stats(x[(x.index < d.index[p-21]) | (x.index >= A9)], F, 'signals whose 21d window holds 2025-04-09')
    for a, b in EPI: fc_stats(x[(x.index < a) | (x.index > b)], F, f'episode {a} to {b}')
    fc_stats(x[~np.any([(x.index >= a) & (x.index <= b) for a, b in EPI], axis=0)], F, 'all five episodes')
    for h in (5, 21): l = (qlike(x[f'V{h}'], F[h, 'vc'].reindex(x.index))-qlike(x[f'V{h}'], F[h, 'v'].reindex(x.index))).dropna(); q = (l.index >= '2025-02-26') & (l.index <= '2025-05-19'); q2 = l.index.isin(d.index[p-h:p]); print(f'  QLIKE gain h={h}: share from spring 2025 signal dates {l[q].sum()/l.sum():.0%} ({q.mean():.0%} of days); share from signals whose window holds 2025-04-09 {l[q2].sum()/l.sum():.0%} ({q2.mean():.0%} of days); share from 2025 {l[:"2025"].sum()/l.sum():.0%}')

def why(d):
    print('\n=== WHY: return and variance by label (next-day close-to-close return, label at close t)')
    m1 = d.close.pct_change().shift(-1)
    for nm, s in (('2025-26', S2), ('2009-24', S09)):
        x = m1.loc[s[0]:s[1]].dropna(); L = d.lab.reindex(x.index); lam = x.mean()/x.var(); print(nm, f'market: mean {1e4*x.mean():.1f} bp, vol {100*np.sqrt(252)*x.std():.1f}%')
        B = stat_idx(len(x), 4000, np.random.default_rng(5)); xv, lv = x.values, L.values
        for i, n in enumerate(LAB):
            z = x[L == i]; bm = np.where(lv[B] == i, xv[B], np.nan); bm = 1e4*np.nanmean(bm, 1); print(f'  {n:9s} n={len(z):4d} mean {1e4*z.mean():+6.1f} bp [{np.nanpercentile(bm, 2.5):+.0f}, {np.nanpercentile(bm, 97.5):+.0f}] vol {100*np.sqrt(252)*z.std():5.1f}%  Sharpe {np.sqrt(252)*z.mean()/z.std():+.2f}  break-even mean {1e4*lam*z.var():5.1f} bp  P(bootstrap mean > break-even) {np.nanmean(bm > 1e4*lam*z.var()):.2f}')
        print('  rank corr of score with next-day |return| %.2f, with next-day return %+.2f' % (d.composite_score.reindex(x.index).corr(x.abs(), method='spearman'), d.composite_score.reindex(x.index).corr(x, method='spearman')))
    print('\n=== WHY: Sharpe gap = (same mean, lower vol) + (mean given up). Zero cost, traded next close-to-close so that oracles are comparable')
    rng = np.random.default_rng(9)
    for nm, s in (('2025-26', S2), ('2009-24', S09)):
        x = m1.loc[s[0]:s[1]].dropna(); lab = d.lab.reindex(x.index).values; n3, n2 = int((lab == 3).sum()), int((lab == 2).sum())
        def lad(sig): k = pd.Series(sig, x.index).rank(ascending=False, method='first').values; return np.where(k <= n3, .25, np.where(k <= n3+n2, .625, 1.))
        P = {'turbulence label': np.choose(lab.astype(int), BASE), 'VIX percentile, same days per size': lad(d.vix_percentile.reindex(x.index).values), 'perfect foresight of next-day variance': lad(d.v.shift(-1).reindex(x.index).values), 'perfect foresight of next-5-day vol': lad(d.V5.reindex(x.index).fillna(0).values), 'perfect foresight of next-21-day vol': lad(d.V21.reindex(x.index).fillna(d.V5.reindex(x.index)).fillna(0).values)}
        print(nm)
        for k, w in P.items():
            r = w*x.values; c = w.mean()*x.values; a, b = st(r), st(c); cov = 252*(r.mean()-c.mean()); print(f'  {k:40s} ret {100*a[0]:5.1f} vol {100*a[1]:4.1f} Sharpe {a[2]:.2f} vs {b[2]:.2f}: gap {a[2]-b[2]:+.2f} = volatility part {b[0]/a[1]-b[0]/b[1]:+.2f} + return part {cov/a[1]:+.2f} (return gap {100*cov:+.1f})')
    print('\n=== WHY: returns fall with volatility surprises, not with forecastable volatility (Spearman, next h days)')
    for h in (1, 5, 21):
        P = {n: .5*np.log(oos(d, c, h)) for n, c in {'score': ['composite_score'], 'VIX': ['lvix'], 'VIX+score': ['lvix', 'composite_score']}.items()}
        for nm in ('2025-26', '2009-24'):
            for n, q in P.items():
                x = cut(pd.DataFrame({'pred': q, 'sur': .5*np.log(d[f'V{h}'])-q, 'ret': d[f'R{h}']}), nm).dropna(); print(f"  h={h:2d} {nm} forecast from {n:9s}: return vs forecast {f(ci(x[['pred', 'ret']], spear, B=1000))}, return vs surprise {f(ci(x[['sur', 'ret']], spear, B=1000))}; share of log-vol variance forecast {1-x.sur.var()/(x.sur+x.pred).var():.0%}")
    print('\n=== WHY: what 497 days could show if the signal worked exactly as intended (vol by label real, expected return the same on every day)')
    x = m1.loc[S09[0]:S09[1]].dropna(); L = d.lab.reindex(x.index); w = np.choose(L.values.astype(int), BASE)
    for tag, mu in (('expected return equal every day (10% a year)', np.full(len(x), .10/252)), ('expected return proportional to variance', None)):
        res = x-x.groupby(L).transform('mean'); 
        if mu is None: v = x.groupby(L).transform('var'); mu = (.10/252)*(v/v.mean()).values
        y = res.values+mu; I = stat_idx(len(y), 4000, rng)[:, :497]; q, ww = y[I]*w[I], w[I]; c = y[I]*ww.mean(1, keepdims=True); g = np.sqrt(252)*(q.mean(1)/q.std(1, ddof=1)-c.mean(1)/c.std(1, ddof=1)); rg = 25200*(q.mean(1)-c.mean(1))
        full = np.sqrt(252)*((y*w).mean()/(y*w).std()-y.mean()/y.std()); z = 1.96; print(f'  {tag}: true Sharpe gap {full:+.2f}; in 497-day samples mean {g.mean():+.2f}, sd {g.std():.2f}, share as bad as -0.23 or worse {np.mean(g <= -.23):.0%}, power of a 5% two-sided test {norm.cdf(abs(full)/g.std()-z)+norm.cdf(-abs(full)/g.std()-z):.0%}; return gap sd {rg.std():.1f} points, share <= -5.2: {np.mean(rg <= -5.2):.0%}; years for 80% power {(2.8*g.std()/abs(full))**2*497/252 if abs(full) > .005 else np.inf:.0f}')

def power(d):
    print('\n=== POWER, 497 days: smallest effect found 80% of the time at 5% two-sided (2.8 standard errors)')
    x = cut(d, '2025-26'); c = d.composite_score.loc['2008-08-29':'2024-12-31'].values; T = len(x)
    for h in H:
        z = x[[f'V{h}', 'vix']]; nul = []; n0 = []
        for k in range(0, len(c)-T, 10): q = z.assign(p=c[k:k+T]).dropna(); nul.append(spear(q[['p', f'V{h}', 'vix']].values[None])[0]); n0.append(spear(q[['p', f'V{h}']].values[None])[0])
        l = {}
        for k, cc in {'v': ['lvix'], 'vc': ['lvix', 'composite_score']}.items(): l[k] = qlike(x[f'V{h}'], oos(d, cc, h).reindex(x.index)).dropna()
        m, t, p, _ = dm(l['vc'], l['v'], h); act = spear(x[['composite_score', f'V{h}', 'vix']].dropna().values[None])[0]
        print(f'  h={h:2d} raw rank correlation: null sd {np.std(n0):.2f} -> detectable {2.8*np.std(n0):.2f} | partial given VIX: null sd {np.std(nul):.2f} -> detectable {2.8*np.std(nul):.2f}, actual {act:+.2f}, placebo p {(1+np.sum(np.abs(nul) >= abs(act)))/(1+len(nul)):.3f} | QLIKE gain: se {abs(100*m/t/l["v"].mean()):.1f}% -> detectable {2.8*abs(100*m/t/l["v"].mean()):.0f}%, actual {100*m/l["v"].mean():+.1f}%')
    r, m, e, _ = one(d, BASE, S2); g = gap(r, m, e); print(f'  sizing: return gap se {g[0][3]:.1f} -> detectable {2.8*g[0][3]:.1f} points a year; Sharpe gap se {g[1][3]:.2f} -> detectable {2.8*g[1][3]:.2f}')
    z = x[['composite_score', 'dn1']].dropna().values; b = boot(z, auc); print(f'  large-down-day AUC: se {np.nanstd(b):.2f} -> detectable AUC about {.5+2.8*np.nanstd(b):.2f}')
    z = x[['composite_score', 'std1']].dropna().values; b = boot(z, auc); print(f'  beyond-VIX down-day AUC: se {np.nanstd(b):.2f} -> detectable AUC about {.5+2.8*np.nanstd(b):.2f}')

def joint(d):
    print('\n=== JOINT Holm correction over all 18 pre-specified tests, 2025-26')
    x = cut(d, '2025-26'); T = len(x); c = d.composite_score.loc['2008-08-29':'2024-12-31'].values; P, C = {}, {}
    for h in H:
        P[f'F1 rank corr {h}d'] = max(ci(x[['composite_score', f'V{h}']], spear)[4], 1/2001); P[f'F4 direction {h}d'] = ci(x[['composite_score', f'R{h}']], spear)[4]
        y = .5*np.log(x[f'V{h}']); a = reg(y, x[['lvix', 'composite_score']], h); P[f'F2 adds to VIX, in sample {h}d'] = a.pvalues.iloc[2]
        n = np.array([reg(y, x[['lvix']].assign(p=c[k:k+T]), h).tvalues.iloc[2] for k in range(0, len(c)-T, 10)]); C[f'F2 adds to VIX, in sample {h}d'] = (1+(abs(n) >= abs(a.tvalues.iloc[2])).sum())/(1+len(n))
        l = [qlike(x[f'V{h}'], oos(d, k, h).reindex(x.index)) for k in (['lvix', 'composite_score'], ['lvix'])]; P[f'F3 adds to VIX, out of sample {h}d'] = dm(*l, h)[2]
    r, m, e, _ = one(d, BASE, S2); r, m, e = map(np.asarray, (r, m, e)); I = stat_idx(len(r), 10000, np.random.default_rng(11)); co = m[I]*e[I].mean(1, keepdims=True); q = r[I]
    for k, v in (('C2 sizing, return', q.mean(1)-co.mean(1)), ('C2 sizing, Sharpe', q.mean(1)/q.std(1)-co.mean(1)/co.std(1))): P[k] = 2*min((v <= 0).mean(), (v >= 0).mean())
    a = pd.Series(P); b = a.copy(); b.update(pd.Series(C)); print(pd.DataFrame({'p as specified': a, 'joint Holm': holm(a.values), 'p, F2 placebo-calibrated': b, 'joint Holm, calibrated': holm(b.values)}).sort_index().round(4).to_string())

def claims(d):
    print('\n=== CLAIMS re-derived with separate code'); lc = np.log(d.close); r = lc.diff(); fut = pd.concat([r.shift(-k) for k in range(1, 22)], axis=1); prem = d.vix-100*np.sqrt(252)*fut.std(axis=1, ddof=1).where(fut.notna().all(axis=1))
    for s in ('2025-26', '2009-24'): x = cut(d.assign(prem=prem), s); print(s, 'VIX minus next-21d vol by label, mean / 5th pct:', {n: (round(x.prem[x.lab == i].mean(), 1), round(x.prem[x.lab == i].quantile(.05), 1)) for i, n in enumerate(LAB)})
    m = d.close.pct_change(); n1 = m.shift(-1)
    for s in ('2025-26', '2009-24'):
        x = cut(pd.DataFrame({'a': m, 'b': n1, 'l': d.lab}), s).dropna(); 
        for nm, q in (('low+normal', x[x.l < 2]), ('elevated+extreme', x[x.l >= 2])): print(s, nm, 'lag-1 autocorrelation %.3f, following yesterday %.1f bp a day' % (np.corrcoef(q.a, q.b)[0, 1], 1e4*(np.sign(q.a)*q.b).mean()))
    v = pd.read_parquet(D+'prices/VIX.parquet'); v = v.set_index(pd.to_datetime(v.date)).close.dropna(); 
    for re_, lvl in ((30, 30), (20, 30), (20, 25), (20, 20)):
        ok = tot = 0; k = 1
        while k < len(v):
            if v.iloc[k] > 30:
                w = v.iloc[k+1:k+64]; hit = bool((w < lvl).any())
                if hit or len(w) == 63: tot += 1; ok += hit
                k += 1
                while k < len(v) and not v.iloc[k] < re_: k += 1
            k += 1
        print(f'VIX>30, new episode after a close below {re_}: closed below {lvl} within 63 days in {ok}/{tot}')
    # stops: long, enter next open, 5-day hold
    pc = d.close.shift(); atr = (np.maximum(d.high, pc)-np.minimum(d.low, pc)).rolling(14).mean().values; O, Hh, L, C = (d[k].values for k in ('open', 'high', 'low', 'close')); doc = d.regime.map(dict(zip(LAB, (1, 1, 1.5, 2)))).astype(float).values
    def pnl(mult):
        q = np.full(len(d), np.nan)
        for t in range(30, len(d)-5):
            if np.isnan(mult[t]): continue
            e = O[t+1]; s_ = e-mult[t]*atr[t]; ex = C[t+5]
            for j in range(t+1, t+6):
                if L[j] <= s_: ex = min(s_, O[j]) if j > t+1 else s_; break
            q[t] = ex/e-1
        return pd.Series(1e4*q, d.index)
    for nm, s in (('2025-26', S2), ('2009-24', S09)):
        av = np.nanmean(pd.Series(doc, d.index).loc[s[0]:s[1]]); a, b, c = (pnl(z).loc[s[0]:s[1]].dropna() for z in (doc, np.where(np.isnan(doc), np.nan, av), np.where(np.isnan(doc), np.nan, 1.))); I = stat_idx(len(a), 4000, np.random.default_rng(2))
        for t_, q in (('same-average fixed multiple %.2fx' % av, a-b), ('fixed 1.0x', a-c)): bb = q.values[I].mean(1); print(f'{nm} stops, long 5 days: documented minus {t_}: {q.mean():+.1f} bp a trade [{np.percentile(bb, 2.5):+.1f}, {np.percentile(bb, 97.5):+.1f}]')

def filt(d):
    print('\n=== FILTER: one definition. A change = the published label differs from the previous day and both are real labels.')
    x = d.dropna(subset=['regime', 'regime_raw']); reg, raw = x.regime.values, x.regime_raw.values; ch = [t for t in range(1, len(x)) if reg[t] != reg[t-1]]; rows = []
    for t in ch:
        away = new = 0
        while raw[t-away] != reg[t-1]: away += 1
        while raw[t-new] == reg[t]: new += 1
        rows.append((x.index[t], away, new))
    q = pd.DataFrame(rows, columns=['date', 'days_away_from_old', 'days_in_new'])
    for a, b in ((str(x.index[0].date()), '2026-12-24'), S09, S2): z = q[(q.date >= a) & (q.date <= b)]; print(a, b, 'changes', len(z), 'raw days away from the old label', z.days_away_from_old.value_counts().to_dict(), 'raw days in the new label', z.days_in_new.value_counts().to_dict())

    def same3(raw):      # the documented rule: the same new label on three consecutive days
        out, cur, cand, n = [], raw[0], None, 0
        for v in raw:
            if v == cur: cand, n = None, 0
            elif v == cand: n += 1
            else: cand, n = v, 1
            if n == 3: cur, cand, n = v, None, 0
            out.append(cur)
        return out
    print('sizing at 62.5 / 25 under each label version (exploratory)')
    for nm, lab in (('published', reg), ('raw, no filter', raw), ('documented 3-day rule', same3(list(raw)))):
        z = d.copy(); z['regime'] = pd.Series(lab, x.index); 
        for t, s_ in (('2025-26', S2), ('2009-24', S09)): r, m, e, tn = one(z, BASE, s_); print(f'  {nm:22s} {t} Sharpe {st(r)[2]:.2f} turnover {tn:.0f}x', g_(gap(r, m, e)))
    m1 = d.close.pct_change().shift(-1).loc[S2[0]:S2[1]]; l = d.lab.reindex(m1.index); ins = np.any([(m1.index >= a) & (m1.index <= b) for a, b in EPI], axis=0)
    for t, k in (('inside', ins), ('outside', ~ins)): print(f'  {t} the five episodes: elevated or extreme on {int((k & (l >= 2)).sum())} days, mean next-day return {1e4*m1[k & (l >= 2)].mean():+.1f} bp, other days {1e4*m1[k & (l < 2)].mean():+.1f} bp')

def patch(d):
    """write a copy of the frozen prices with SPY's 2026-06-26 close moved by the S&P 500's return that day"""
    import shutil; o = os.path.join(W, 'patched', 'prices'); shutil.copytree(D+'prices', o, dirs_exist_ok=True); g = pd.read_parquet(o+'/GSPC.parquet'); s = pd.read_parquet(o+'/SPY.parquet')
    k = lambda x, t: x.index[pd.to_datetime(x.date) == t][0]; s.loc[k(s, '2026-06-26'), 'close'] = s.close[k(s, '2026-06-25')]*g.close[k(g, '2026-06-26')]/g.close[k(g, '2026-06-25')]; s.to_parquet(o+'/SPY.parquet'); print('patched prices in', o)

def close(d0):
    """Same tables on a signal rebuilt with SPY's 2026-06-26 close moved to the S&P 500-implied level. PATCH_DIR points to the rebuilt data."""
    global D; import C1_lib; p = os.environ['PATCH_DIR']; C1_lib.D = os.path.join(p, ''); d1 = build(); b = d1.composite_score.notna() & d0.composite_score.notna()
    print('\n=== CLOSE: SPY 2026-06-26', d0.close['2026-06-26'].round(2), '->', d1.close['2026-06-26'].round(2)); q = (d1.composite_score-d0.composite_score)[b]; print('days with a changed score', int((q.abs() > 1e-9).sum()), 'max change %.3f' % q.abs().max(), 'published labels changed', int(((d1.regime != d0.regime) & d0.regime.notna())[b].sum()), list(((d1.regime != d0.regime) & d0.regime.notna())[b].loc[lambda z: z].index.strftime('%Y-%m-%d')))
    for t, d in (('original', d0), ('patched', d1)):
        x = cut(d, '2025-26'); print(t, 'Spearman', [round(spear(x[['composite_score', f'V{h}']].dropna().values[None])[0], 3) for h in H], 'partial|VIX', [round(spear(x[['composite_score', f'V{h}', 'vix']].dropna().values[None])[0], 3) for h in H], 'QLIKE VIX+comp vs VIX %', [round(100*(lambda a, b: a.mean()/b.mean()-1)(*(qlike(x[f'V{h}'], oos(d, c, h).reindex(x.index)).dropna() for c in (['lvix', 'composite_score'], ['lvix']))), 1) for h in H])
        r, m, e, _ = one(d, BASE, S2); print('   sizing', g_(gap(r, m, e)), 'Sharpe', round(st(r)[2], 3), 'vs', round(st(m)[2], 3))
        y = x.loc['2026']; print('   2026: Spearman', [round(spear(y[['composite_score', f'V{h}']].dropna().values[None])[0], 3) for h in H])

if __name__ == '__main__':
    d = build(); names = sys.argv[1:] or ['rederive', 'ladders', 'influence', 'why', 'power', 'joint', 'claims', 'filter']
    for n in names: {'filter': filt}.get(n, globals().get(n))(d)
