"""C1 exploratory checks (added after the pre-specified tables were seen)."""
import warnings; warnings.filterwarnings('ignore')
from C1_lib import *
d = build(); d['nonvix'] = (d.realized_vol_percentile*.2+d.turbulence_percentile*.25+d.garch_vol_percentile*.15)/.6
E0, E1 = '2025-02-26', '2025-05-19'   # largest episode per the event rule
def pack(x, tag):
    print(f'\n### {tag} n={len(x)}')
    print('Spearman comp', [f(ci(x[['composite_score', f'V{h}']], spear)) for h in H]); print('Spearman VIX ', [f(ci(x[['vix', f'V{h}']], spear)) for h in H]); print('partial comp|VIX', [f(ci(x[['composite_score', f'V{h}', 'vix']], spear)) for h in H])
    for h in H:
        r = reg(.5*np.log(x[f'V{h}']), x[['lvix', 'composite_score']], h); b = boot_beta(.5*np.log(x[f'V{h}']), x[['lvix', 'composite_score']], 1); print(f'h={h} b_comp per .1 {10*r.params.iloc[2]:+.1f}% t={r.tvalues.iloc[2]:+.2f} MBB[{10*b[0]:+.1f},{10*b[1]:+.1f}]')
x = cut(d, '2025-26'); keep = x[(x.index < E0) | (x.index > E1)]
pack(keep, 'X1: 2025-26 without the Feb-May 2025 episode')
F = {(h, k): oos(d, c, h) for h in H for k, c in {'v': ['lvix'], 'vc': ['lvix', 'composite_score'], 'vr': ['lvix', 'ratio'], 'vrp': ['lvix', 'ratio', 'vix_percentile'], 'vrpn': ['lvix', 'ratio', 'vix_percentile', 'nonvix'], 'r': ['ratio'], 'rn': ['ratio', 'nonvix'], 'c': ['composite_score'], 'l': ['lab'], 'lr': ['lab_raw']}.items()}
def cmp(z, a, b, h):
    v = z[f'V{h}']; la, lb = qlike(v, F[h, a].reindex(z.index)), qlike(v, F[h, b].reindex(z.index)); m, t, p, n = dm(la, lb, h); return f'{100*m/lb.mean():+.1f}% t={t:+.2f} p={p:.2f}'
print('OOS QLIKE VIX+comp vs VIX without episode', [cmp(keep, 'vc', 'v', h) for h in H]); print('OOS QLIKE ratio alone vs VIX without episode', [cmp(keep, 'r', 'v', h) for h in H])
print('\n### X2: do the non-VIX 60% add to VIX level + VIX pct + VIX/VIX3M?')
for s in SAMP:
    z = cut(d, s); print(s, 'partial Spearman nonVIX | VIX, pct, ratio', [f(ci(z[['nonvix', f'V{h}', 'vix', 'vix_percentile', 'ratio']], spear)) for h in H]); print('   OOS QLIKE [VIX,ratio,pct]+nonVIX vs without', [cmp(z, 'vrpn', 'vrp', h) for h in H], '\n   ratio vs composite', [cmp(z, 'r', 'c', h) for h in H], '\n   ratio vs VIX', [cmp(z, 'r', 'v', h) for h in H])
print('\n### X3: cost of cutting the score into labels and of the persistence filter (OOS QLIKE vs score)')
for s in SAMP: z = cut(d, s); print(s, 'filtered label vs score', [cmp(z, 'l', 'c', h) for h in H], '| raw label vs score', [cmp(z, 'lr', 'c', h) for h in H])
print('\n### X4: size of the key test: real 2025-26 outcomes and VIX, composite taken from other 497-day windows 2008-2024')
c = d.composite_score.loc['2008-08-29':'2024-12-31'].values; T = len(x)
for h in (5, 21):
    a = reg(.5*np.log(x[f'V{h}']), x[['lvix', 'composite_score']], h).tvalues.iloc[2]
    ts = np.array([reg(.5*np.log(x[f'V{h}']), x[['lvix']].assign(p=c[k:k+T]), h).tvalues.iloc[2] for k in range(0, len(c)-T, 10)]); print(f'h={h}: actual t {a:+.2f}; placebo n={len(ts)} |t|>1.96 in {np.mean(abs(ts) > 1.96):.0%}, 95th pct |t| {np.quantile(abs(ts), .95):.2f}, share |t|>=actual {np.mean(abs(ts) >= abs(a)):.1%}')
print('\n### X5: lead-lag Spearman of signal at t with single-day variance at t+k')
ks = list(range(-30, 31)); LL = {}
for s in ('2025-26', '2009-24'):
    for n in ('composite_score', 'vix', 'ratio'): LL[s, n] = [pd.concat([d[n], d.v.shift(-k)], axis=1).loc[SAMP[s][0]:SAMP[s][1]].corr('spearman').iloc[0, 1] for k in ks]
LL = pd.DataFrame(LL, index=ks); LL.to_pickle(W+'leadlag.pkl'); print(LL.loc[[-21, -10, -5, -2, -1, 0, 1, 2, 5, 10, 21]].round(2).to_string())
print('\n### tail events, dates of large down days 2025-26 and label the evening before')
z = d[(d.r <= d.attrs['dn'])].loc['2025':]; print(pd.DataFrame({'r%': 100*z.r, 'label_prev': d.regime.shift().reindex(z.index), 'score_prev': d.composite_score.shift().reindex(z.index), 'vix_prev': d.vix.shift().reindex(z.index)}).round(2).to_string())
