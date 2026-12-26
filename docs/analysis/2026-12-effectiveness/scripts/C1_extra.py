"""C1 exploratory: paired differences in rank correlation, direction check, false alarms outside episodes, data cross-check."""
import warnings; warnings.filterwarnings('ignore')
from scipy.stats import spearmanr
from C1_lib import *
d = build()
diff = lambda Z: spear(Z[..., [0, 2]]) - spear(Z[..., [1, 2]])
for s in ('2025-26', '2025', '2026', '2009-24'):
    x = cut(d, s)
    for b in ('vix', 'vix_percentile', 'ratio'): print(s, 'Spearman(comp)-Spearman(%s) with V_h:' % b, [f(ci(x[['composite_score', b, f'V{h}']], diff, B=1000 if s == '2009-24' else 2000)) for h in H])
print('\ndirection: rho, naive p, circular-shift two-sided p')
for s in ('2025-26', '2009-24'):
    x = cut(d, s)
    for n in ('composite_score', 'vix'):
        out = []
        for h in H:
            z = x[[n, f'R{h}']].dropna().values; r, p = spearmanr(z[:, 0], z[:, 1]); K = np.linspace(63, len(z)-63, 372).astype(int); a, b = rankdata(z[:, 0]), rankdata(z[:, 1]); nul = np.array([np.corrcoef(np.roll(a, k), b)[0, 1] for k in K]); out.append(f'h{h} {r:+.3f} naive {p:.3f} shift {np.mean(abs(nul) >= abs(r)):.3f}')
        print(s, n, out)
print('\nentries to elevated+ and whether inside one of the 5 episodes')
ev = pd.read_pickle(W+'events_2025-26.pkl'); x = cut(d, '2025-26'); on = d.lab >= 2; en = x.index[(on & ~on.shift(fill_value=False)).reindex(x.index)]
ins = lambda t: any(pd.Timestamp(a) <= t <= pd.Timestamp(b) for a, b in zip(ev.start, ev.end))
rows = []
for t in en:
    i = d.index.get_loc(t); j = i
    while j < len(d) and on.iloc[j]: j += 1
    rows.append([t.date(), j-i, ins(t), round(100*np.sqrt(d.P21.loc[t]), 1), round(100*np.sqrt(d.V21.loc[t]), 1) if pd.notna(d.V21.loc[t]) else None, int((d.r.iloc[i+1:j+1] <= d.attrs['dn']).sum())])
print(pd.DataFrame(rows, columns=['entry', 'days on', 'inside episode', 'past21 vol', 'next21 vol', 'large down days while on']).to_string(index=False))
inside = pd.Series([ins(t) for t in x.index], x.index); fl = x.lab >= 2; print('elevated+ days', int(fl.sum()), 'inside episodes', int((fl & inside).sum()), '; episode days', int(inside.sum()), 'covered', round((fl & inside).sum()/inside.sum(), 2)); vf = x.vix >= 20.7; print('VIX>=20.7 days', int(vf.sum()), 'inside', int((vf & inside).sum()), 'covered', round((vf & inside).sum()/inside.sum(), 2))
i = d.index.get_loc(pd.Timestamp('2025-02-26')); j = i-1
while on.iloc[j]: j -= 1
print('elevated+ run before 2025-02-26 began', d.index[j+1].date())
g = pd.read_parquet(D+'prices/GSPC.parquet').set_index('date'); e = pd.read_parquet(D+'prices/ES=F.parquet').set_index('date'); q = pd.DataFrame({'SPY': d.r, 'GSPC': np.log(g.close/g.close.shift()), 'ES': np.log(e.close/e.close.shift())}).loc['2026-06-23':'2026-07-01']; print((100*q).round(2).to_string())
print('\nrelative-volatility target (next RV / trailing 252d RV), Spearman')
for s in ('2025-26', '2009-24'):
    x = cut(d, s)
    for n in ('composite_score', 'vix_percentile', 'ratio', 'vix'): print(s, n, [f(ci(x[[n, f'Vrel{h}']], spear, B=1000)) for h in (5, 21)])
    print(s, 'comp - VIX pct', [f(ci(x[['composite_score', 'vix_percentile', f'Vrel{h}']], diff, B=1000)) for h in (5, 21)], 'comp - ratio', [f(ci(x[['composite_score', 'ratio', f'Vrel{h}']], diff, B=1000)) for h in (5, 21)])
