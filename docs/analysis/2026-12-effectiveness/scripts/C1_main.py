"""C1 tables 1: association, encompassing, out-of-sample loss, direction, placebos. Run per sample: C1_main.py SAMPLE"""
import sys, warnings; warnings.filterwarnings('ignore')
from C1_lib import *
s = sys.argv[1]; d = build(); x = cut(d, s); print(f'##### {s}  T={len(x)}  thresholds dn={d.attrs["dn"]:.4f} ab={d.attrs["ab"]:.4f}')
lv = {h: .5*np.log(x[f'V{h}']) for h in H}
print('\n== A. Spearman with forward RV_h (95% MBB CI)')
sig = {'composite': 'composite_score', 'label(0-3)': 'lab', 'VIX': 'vix', 'VIX pct': 'vix_percentile', 'VIX/VIX3M': 'ratio', 'RV21 past': 'P21', 'garch repo': 'garch_vol'}
for n, c in sig.items(): print(f'{n:12s}', ' | '.join(f(ci(x[[c, f'V{h}']], spear)) for h in H))
print(f"{'GJR h-step':12s}", ' | '.join(f(ci(x[[f'lgjr{h}', f'V{h}']], spear)) for h in H))
fc = {h: oos(d, ['lp1', 'lp5', 'lp21'], h) for h in H}
for h in H: d[f'har{h}'] = fc[h]
x = cut(d, s)
print(f"{'HAR fc':12s}", ' | '.join(f(ci(x[[f'har{h}', f'V{h}']], spear)) for h in H))
p = [ci(x[['composite_score', f'V{h}']], spear)[4] for h in H]; print('F1 boot p', np.round(p, 4), 'Holm', holm(p).round(4))
print('N_eff', [round(neff(x.composite_score.values, x[f'V{h}'].values)) for h in H], 'AC1/21 comp', round(x.composite_score.autocorr(1), 2), round(x.composite_score.autocorr(21), 2))
print('block sens h=21', {b: f(ci(x[['composite_score', 'V21']], spear, b)) for b in (21, 63)})
print('estimators comp:', {k: [round(x[['composite_score', f'{k}{h}']].corr('spearman').iloc[0, 1], 2) for h in H if f'{k}{h}' in x] for k in ('V', 'Vcc', 'Vyz', 'Vgk', 'Vrel')})
print('estimators VIX :', {k: [round(x[['vix', f'{k}{h}']].corr('spearman').iloc[0, 1], 2) for h in H if f'{k}{h}' in x] for k in ('V', 'Vcc', 'Vyz', 'Vgk', 'Vrel')})
print('next-day range: comp', f(ci(x[['composite_score', 'range1']], spear)), 'VIX', f(ci(x[['vix', 'range1']], spear)), 'comp|VIX', f(ci(x[['composite_score', 'range1', 'vix']], spear)))
print('\n== B. describing vs predicting')
print('comp vs past RV_h', [f(ci(x[['composite_score', f'P{h}']], spear)) for h in H]); print('VIX  vs past RV_h', [f(ci(x[['vix', f'P{h}']], spear)) for h in H])
print('comp vs fwd RV_h | past RV21', [f(ci(x[['composite_score', f'V{h}', 'P21']], spear)) for h in H])
print('VIX  vs fwd RV_h | past RV21', [f(ci(x[['vix', f'V{h}', 'P21']], spear)) for h in H])
print('\n== C. does it add to VIX')
q = []
for h in H:
    r = reg(lv[h], x[['lvix']], h); r2 = reg(lv[h], x[['lvix', 'composite_score']], h); r3 = reg(lv[h], x[['lvix', 'composite_score', 'lp1', 'lp5', 'lp21']], h); r0 = reg(lv[h], x[['composite_score']], h)
    b = boot_beta(lv[h], x[['lvix', 'composite_score']], 1); b3 = boot_beta(lv[h], x[['lvix', 'composite_score', 'lp1', 'lp5', 'lp21']], 1); q.append(r2.pvalues.iloc[2])
    print(f'h={h:2d} R2 comp {r0.rsquared:.3f} VIX {r.rsquared:.3f} VIX+comp {r2.rsquared:.3f} | b_comp per +0.1 {10*r2.params.iloc[2]:+.1f}% t={r2.tvalues.iloc[2]:+.2f} p={r2.pvalues.iloc[2]:.3f} MBB[{10*b[0]:+.1f},{10*b[1]:+.1f}] b_vix {r2.params.iloc[1]:+.2f} t={r2.tvalues.iloc[1]:+.2f} | +HAR: comp {10*r3.params.iloc[2]:+.1f}% t={r3.tvalues.iloc[2]:+.2f} MBB[{10*b3[0]:+.1f},{10*b3[1]:+.1f}]')
print('F2 HAC p', np.round(q, 4), 'Holm', holm(q).round(4))
for nm, c in [('VIX', ['vix']), ('VIX,RV21', ['vix', 'P21']), ('VIX,ratio', ['vix', 'ratio']), ('HARfc', None)]: print(f'partial Spearman comp | {nm:9s}', [f(ci(x[['composite_score', f'V{h}'] + (c or [f'har{h}'])], spear)) for h in H])
print('partial Spearman VIX | comp     ', [f(ci(x[['vix', f'V{h}', 'composite_score']], spear)) for h in H])
print('partial Spearman comp vs Vrel | VIX', [f(ci(x[['composite_score', f'Vrel{h}', 'vix']], spear)) for h in H], ' plain comp-Vrel', [f(ci(x[['composite_score', f'Vrel{h}']], spear)) for h in H])
print('\n== D. out-of-sample (expanding map). QLIKE mean; ratio to VIX')
M = {'mean only': [], 'VIX': ['lvix'], 'VIX pct': ['vix_percentile'], 'VIX/VIX3M': ['ratio'], 'RV21': ['lp21'], 'HAR': ['lp1', 'lp5', 'lp21'], 'GARCH repo': ['lgarch_repo'], 'GJR h-step': ['lgjr#'], 'GJR 1000d': ['lgjrL#'],
     'composite': ['composite_score'], 'comp+1y vol': ['composite_score', 'lp252'], 'label': ['l1', 'l2', 'l3'], 'VIX+ratio': ['lvix', 'ratio'], 'VIX+comp': ['lvix', 'composite_score'], 'VIX+ratio+comp': ['lvix', 'ratio', 'composite_score'],
     'HAR+VIX': ['lp1', 'lp5', 'lp21', 'lvix'], 'HAR+VIX+comp': ['lp1', 'lp5', 'lp21', 'lvix', 'composite_score']}
for i in (1, 2, 3): d[f'l{i}'] = (d.lab == i).astype(float).where(d.lab.notna())
Q, S2 = {}, {}
for roll in (None, 1000):
    L = {}; 
    for h in H:
        F = {k: oos(d, [c.replace('#', str(h)) for c in v], h, roll=roll) for k, v in M.items()}; F['GJR unmapped'] = np.exp(2*d[f'lgjr{h}'])
        F = pd.DataFrame(F).loc[SAMP[s][0]:SAMP[s][1]].dropna(); v = d[f'V{h}'].reindex(F.index); ok = v.notna(); F, v = F[ok], v[ok]
        L[h] = F.apply(lambda z: qlike(v, z)); Q[h, roll] = L[h]; S2[h, roll] = F.apply(lambda z: (v-z)**2)
    T_ = pd.DataFrame({h: L[h].mean() for h in H}); print('window', roll or 'expanding', 'N', [len(L[h]) for h in H]); print(pd.concat([T_.round(4), (T_/T_.loc['VIX']).round(3).add_prefix('rel')], axis=1).to_string())
T_ = pd.DataFrame({h: S2[h, None].mean() for h in H}); print('MSE(variance) relative to VIX'); print((T_/T_.loc['VIX']).round(3).to_string())
mean = lambda Z: Z[..., 0].mean(1)
for lossn, LL in (('QLIKE', Q), ('MSE', S2)):
    print(f'DM {lossn}: first minus second, negative = first better')
    for a, b in [('VIX+comp', 'VIX'), ('composite', 'VIX'), ('label', 'VIX'), ('comp+1y vol', 'VIX'), ('composite', 'VIX pct'), ('composite', 'HAR'), ('composite', 'GJR h-step'), ('VIX+ratio+comp', 'VIX+ratio'), ('HAR+VIX+comp', 'HAR+VIX'), ('HAR+VIX', 'VIX'), ('composite', 'mean only'), ('VIX', 'mean only')]:
        row = []; ps = []
        for h in H:
            l = LL[h, None]; m, t, p, n = dm(l[a], l[b], h); ps.append(p); c = ci((l[a]-l[b]).to_frame().values, mean); k = l[b].mean(); row.append(f'{100*m/k:+.1f}% t={t:+.2f} p={p:.3f} CI[{100*c[1]/k:+.1f},{100*c[2]/k:+.1f}]')
        print(f'{a} vs {b}:'.ljust(30), ' | '.join(row), ('Holm '+str(holm(ps).round(3)) if a == 'VIX+comp' else ''))
    if lossn == 'QLIKE': print('rolling-1000 VIX+comp vs VIX', [tuple(np.round(dm(Q[h, 1000]['VIX+comp'], Q[h, 1000]['VIX'], h)[:3], 4)) for h in H])
pd.to_pickle({'Q': Q}, W+f'loss_{s}.pkl')
print('\n== E. direction')
for n, c in [('composite', 'composite_score'), ('VIX', 'vix')]: print(n, [f(ci(x[[c, f'R{h}']], spear)) for h in H])
p = [ci(x[['composite_score', f'R{h}']], spear)[4] for h in H]; print('F4 boot p', np.round(p, 4), 'Holm', holm(p).round(4))
print('\n== F. tails: AUC (0.5 = none)')
for t in ('dn1', 'ab1', 'std1', 'dn5', 'dn21'):
    print(t, 'events', int(x[t].sum()), 'base', round(x[t].mean(), 3), {n: '%.2f [%.2f, %.2f]' % ci(x[[c, t]], auc)[:3] for n, c in [('comp', 'composite_score'), ('label', 'lab'), ('VIX', 'vix'), ('VIXpct', 'vix_percentile'), ('ratio', 'ratio'), ('RV21', 'P21'), ('turb', 'turbulence_percentile')]})
for h in (5, 10, 21): print(f'MDD{h}: Spearman(depth) comp', f(ci(x.assign(m=-x[f'MDD{h}'])[['composite_score', 'm']], spear)), 'VIX', f(ci(x.assign(m=-x[f'MDD{h}'])[['vix', 'm']], spear)), 'comp|VIX', f(ci(x.assign(m=-x[f'MDD{h}'])[['composite_score', 'm', 'vix']], spear)))
print('\n== G. placebos, h=21 and h=5 rank corr')
rng = np.random.default_rng(3); z = x[['composite_score', 'V5', 'V21']].dropna(); cs = z.composite_score.values
for t in ('V5', 'V21'):
    y = z[t].values; e = spear(np.stack([cs, y], 1)[None])[0]; sh = np.array([spear(np.stack([rng.permutation(cs), y], 1)[None])[0] for _ in range(500)])
    K = np.arange(63, len(cs)-63); cc = np.array([spear(np.stack([np.roll(cs, k), y], 1)[None])[0] for k in K]); print(t, f'actual {e:+.2f} shuffled mean {sh.mean():+.3f} sd {sh.std():.3f} | circular-shift null mean {cc.mean():+.2f} sd {cc.std():.2f} p(>=actual) {(cc >= e).mean():.3f}')
d['clag'] = d.composite_score.shift(252); x = cut(d, s); print('composite lagged 252d', [f(ci(x[['clag', f'V{h}']], spear)) for h in H])
