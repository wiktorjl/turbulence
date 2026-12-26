"""C1 exploratory: placebo-calibrated p-values for the key test at every horizon (same design as C1_explore X4)."""
import warnings; warnings.filterwarnings('ignore')
from C1_lib import *
d = build(); c = d.composite_score.loc['2008-08-29':'2024-12-31'].values; P = []
x = cut(d, '2025-26'); T = len(x)
for h in H:
    y = .5*np.log(x[f'V{h}']); a = reg(y, x[['lvix', 'composite_score']], h).tvalues.iloc[2]
    ts = np.array([reg(y, x[['lvix']].assign(p=c[k:k+T]), h).tvalues.iloc[2] for k in range(0, len(c)-T, 10)]); p = (1+(abs(ts) >= abs(a)).sum())/(1+len(ts)); P.append(p)
    print(f'h={h}: t {a:+.2f}; placebo n={len(ts)}, nominal-5% rejection {np.mean(abs(ts) > 1.96):.0%}, 95th pct |t| {np.quantile(abs(ts), .95):.2f}, calibrated p {p:.3f}')
print('Holm on calibrated p', holm(P).round(3))
