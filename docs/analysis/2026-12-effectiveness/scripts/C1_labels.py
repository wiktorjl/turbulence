"""C1 tables 2: outcomes by label, hit/false-alarm, components and leave-one-out, yearly correlations, events. C1_labels.py"""
import warnings; warnings.filterwarnings('ignore')
from C1_lib import *
d = build(); v = d.loc['2009':'2024']
cutE, cutX = v.vix.quantile(1-(v.lab >= 2).mean()), v.vix.quantile(1-(v.lab == 3).mean()); print(f'VIX cutoffs matched on 2009-24 frequency: elevated+ {cutE:.1f} ({(v.lab>=2).mean():.1%}), extreme {cutX:.1f} ({(v.lab==3).mean():.1%})')
def runs(b): b = b.astype(int); return int(((b == 1) & (b.shift(fill_value=0) == 0)).sum())
def table(x, col, names):
    rows = []
    for i, n in enumerate(names):
        z = x[x[col] == i]
        if not len(z): continue
        rows.append([n, len(z), runs(x[col] == i)] + [100*np.sqrt(z[c].mean()) for c in ('P21', 'V1', 'V5', 'V21')] + [100*np.sqrt(z.V21.median()), 100*z.range1.mean(), 100*z.dn1.mean(), 100*z.ab1.mean(), 100*z.std1.mean(), 100*z.dn5.mean(), 100*z.MDD21.mean(), 100*z.R1.mean(), 100*z.R21.mean()])
    return pd.DataFrame(rows, columns=['label', 'days', 'episodes', 'past21', 'RV1', 'RV5', 'RV21', 'medRV21', 'range1%', 'P(dn1)%', 'P(ab1)%', 'P(std1)%', 'P(dn in 5)%', 'MDD21%', 'R1%', 'R21%']).round(2)
d['vb'] = np.digitize(d.vix, [15, 20, 25]).astype(float)
for s in SAMP:
    x = cut(d, s); print(f'\n##### {s}'); print(table(x, 'lab', LAB).to_string(index=False)); print('VIX buckets <15, 15-20, 20-25, >25'); print(table(x, 'vb', ['<15', '15-20', '20-25', '>25'])[['label', 'days', 'episodes', 'RV5', 'RV21', 'P(ab1)%', 'P(dn1)%', 'MDD21%']].to_string(index=False))
    for h in (1, 5, 21):
        out = []
        for a, b in ((0, 1), (1, 2), (2, 3)):
            z = x[['lab', f'V{h}']].dropna().assign(l=lambda q: .5*np.log(q[f'V{h}']))[['lab', 'l']].values
            fn = lambda Z: np.array([np.nanmean(np.where(q[:, 0] == b, q[:, 1], np.nan))-np.nanmean(np.where(q[:, 0] == a, q[:, 1], np.nan)) for q in Z])
            c = ci(z, fn); out.append(f'{LAB[b]}/{LAB[a]} x{np.exp(c[0]):.2f} [{np.exp(c[1]):.2f}, {np.exp(c[2]):.2f}]')
        print(f'neighbour vol ratio h={h}:', ' | '.join(out))
    print('hit = P(flag|event), FA = P(flag|no event), prec = P(event|flag)')
    x = x.assign(hv5=(x.V5 > d.V5.shift(5).rolling(252).quantile(.75).reindex(x.index)).where(x.V5.notna()).astype(float))
    for t in ('dn1', 'ab1', 'dn5', 'hv5'):
        r = []
        for n, fl in (('label>=elev', x.lab >= 2), (f'VIX>={cutE:.1f}', x.vix >= cutE), ('VIXpct>=.69', x.vix_percentile >= .69), ('label=extr', x.lab == 3), (f'VIX>={cutX:.1f}', x.vix >= cutX)):
            y = x[t]; m = y.notna(); r.append(f'{n}: flag {fl[m].mean():.0%} hit {fl[m][y[m]==1].mean():.0%} FA {fl[m][y[m]==0].mean():.0%} prec {y[m][fl[m]].mean():.0%}')
        print(t, f'base {x[t].mean():.1%} n={int(x[t].sum())}', ' | '.join(r))
print('\n##### components and leave-one-out')
for c in COMP: d[f'x_{c}'] = sum(d[k]*WT[k] for k in COMP if k != c)/(1-WT[c])
allc = ['composite_score'] + COMP + [f'x_{c}' for c in COMP]
F = {h: {c: oos(d, ['lvix', c], h) for c in allc} | {'vix': oos(d, ['lvix'], h)} for h in (5, 21)}
for s in ('2025-26', '2009-24'):
    x = cut(d, s); print(s, ' columns: Spearman V1,V5,V21; partial|VIX V5,V21; OOS QLIKE change vs VIX alone h=5,21 (%)')
    for c in allc:
        pc = [f(ci(x[[c, f'V{h}', 'vix']], spear)) if c != 'vix' else '' for h in (5, 21)]; ql = []
        for h in (5, 21):
            a, b = (qlike(x[f'V{h}'], F[h][k].reindex(x.index)) for k in (c, 'vix')); m = a.notna() & b.notna(); ql.append(f'{100*(a[m].mean()/b[m].mean()-1):+.1f}')
        print(f'{c:28s}', [f(ci(x[[c, f'V{h}']], spear)) for h in (1, 5, 21)], pc, ql)
    print(x[COMP+['composite_score', 'vix']].corr('spearman').round(2).to_string())
print('\n##### by calendar year: Spearman with V5, V21; partial|VIX; composite and VIX')
Y = pd.DataFrame({y: {'comp5': g[['composite_score', 'V5']].corr('spearman').iloc[0, 1], 'vix5': g[['vix', 'V5']].corr('spearman').iloc[0, 1], 'part5': spear(g[['composite_score', 'V5', 'vix']].dropna().values[None])[0],
    'comp21': g[['composite_score', 'V21']].corr('spearman').iloc[0, 1], 'vix21': g[['vix', 'V21']].corr('spearman').iloc[0, 1], 'part21': spear(g[['composite_score', 'V21', 'vix']].dropna().values[None])[0], 'RV': 100*np.sqrt(g.v.mean()), 'meanVIX': g.vix.mean(), '%elev+': 100*(g.lab >= 2).mean()} for y, g in d.loc['2009':].groupby(d.loc['2009':].index.year)}).T
print(Y.round(2).to_string()); print('mean 2009-24', Y.loc[:2024].mean().round(2).to_dict())
print('\n##### events'); d['rv5'] = 100*np.sqrt(d.P5); d['med'] = d.rv5.rolling(252).median(); idx = d.index
def events(s, n):
    x = cut(d, s).rv5.sort_values(ascending=False); pk = []
    for t in x.index:
        i = idx.get_loc(t)
        if all(abs(i-j) >= 42 for j in pk): pk.append(i)
        if len(pk) == n: break
    rows = []
    for i in sorted(pk):
        a = i
        while d.rv5.iloc[a] > d.med.iloc[a]: a -= 1
        lvl = d.med.iloc[a]; st = a+1; e = i
        while e < len(d)-1 and d.rv5.iloc[e] > lvl: e += 1
        row = {'peak': idx[i].date(), 'rv5': round(d.rv5.iloc[i], 1), 'start': idx[st].date(), 'end': idx[e].date() if d.rv5.iloc[e] <= lvl else 'open', 'len': e-st+1, 'start->peak': i-st, 'lab@start-1': d.regime.iloc[a]}
        var = d.v.iloc[st:e+1]; seg = d.close.iloc[max(st-5, 0):e+1]; hi_i = seg.values[:np.argmin(seg.values)+1].argmax(); hi_, lo_ = seg.iloc[hi_i], seg.min(); row['fall%'] = round(100*(lo_/hi_-1), 1)
        for n_, ser in (('elev', d.lab >= 2), ('extr', d.lab == 3), ('VIXc', d.vix >= cutE)):
            hit = [k for k in range(st-1, e+1) if ser.iloc[k]]
            if not hit: row[n_+'_d'] = None; continue
            k = hit[0]; row[n_+'_d'] = 'already' if k == st-1 else k-st; row[n_+'_vs_pk'] = k-i; row[n_+'_var%'] = round(100*d.v.iloc[st:k+1].sum()/var.sum()) if k >= st else 0
            row[n_+'_fall%'] = round(100*(hi_-d.close.iloc[k])/(hi_-lo_)) if idx[k] >= seg.index[hi_i] else 0
        z = [k for k in range(i, len(d)) if d.lab.iloc[k] < 2]; row['off_vs_end'] = (z[0]-e) if z else None; rows.append(row)
    return pd.DataFrame(rows)
for s, n in (('2025-26', 5), ('2009-24', 15)):
    E_ = events(s, n); print(s); print(E_.to_string(index=False)); E_.to_pickle(W+f'events_{s}.pkl')
chg = (d.lab != d.lab.shift()) & d.lab.notna() & d.lab.shift().notna(); up = chg & (d.lab >= 2) & (d.lab.shift() < 2)
for s in SAMP: x = cut(d, s); u = up.reindex(x.index); print(s, 'label changes', int(chg.reindex(x.index).sum()), 'entries to elevated+', int(u.sum()), 'median past-5 vol / fwd-5 / fwd-21 at entry', (100*np.sqrt(x[u][['P5', 'V5', 'V21']])).median().round(1).to_dict(), 'share of entries with fwd21>past21', round((x[u].V21 > x[u].P21).mean(), 2))
