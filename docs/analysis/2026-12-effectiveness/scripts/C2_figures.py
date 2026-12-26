"""C2 figures. Run after C2_robust.py (needs grid.parquet)."""
import warnings; warnings.filterwarnings('ignore')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as mdt
from C2_position import *
B, O, A = '#257de0', '#f47230', '#00b894'; INK, MUT, GRID, GR = '#191919', '#666666', '#e6e6e6', '#b8b8b8'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.edgecolor': GRID, 'axes.labelcolor': MUT, 'xtick.color': MUT, 'ytick.color': MUT, 'text.color': INK, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .8, 'axes.axisbelow': True, 'axes.titlesize': 11, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'figure.dpi': 150})
pc = lambda x, _=None: f'{x:.0%}'
def save(f, n): f.savefig(f'{OUT}/figures/{n}', bbox_inches='tight', facecolor='white'); plt.close(f)
# 1 equity + exposure
a, b = P0, P1; r, _ = simulate(SPY, W['mid'], 1e-4); h = held(W['mid'])[a:b]; c, _ = simulate(SPY, pd.Series(h.mean(), idx), 1e-4); m = tot(SPY)
f, ax = plt.subplots(2, 1, figsize=(9.5, 6), sharex=True, gridspec_kw={'height_ratios': [3, 1], 'hspace': .18})
for x, col, n in ((m, GR, 'Buy and hold'), (c, O, f'Constant {h.mean():.0%} (matched)'), (r, B, 'Turbulence sizing')):
    y = (1 + x[a:b]).cumprod() * 100; ax[0].plot(y.index, y, color=col, lw=2, label=n); ax[0].annotate(f'{y.iloc[-1]:.0f}', (y.index[-1], y.iloc[-1]), xytext=(6, 0), textcoords='offset points', va='center')
ax[0].axvline(pd.Timestamp('2025-04-09'), color=MUT, lw=1, ls=(0, (3, 3))); ax[0].annotate('9 Apr 2025: SPY +10.5%,\nposition was 25%', (pd.Timestamp('2025-04-09'), 122), xytext=(8, 0), textcoords='offset points', color=MUT, fontsize=9, va='center')
ax[0].legend(frameon=False, loc='lower right'); ax[0].set_ylabel('Start = 100'); ax[0].set_title('Documented sizing smoothed the ride but earned less than holding the same average exposure')
ax[1].step(h.index, h, where='mid', color=B, lw=1.5); ax[1].axhline(h.mean(), color=O, lw=1.5); ax[1].set_ylim(0, 1.08); ax[1].yaxis.set_major_formatter(pc); ax[1].set_ylabel('Exposure'); ax[1].xaxis.set_major_formatter(mdt.DateFormatter('%b %Y'))
f.text(.125, .02, 'SPY, mid ladder (100/100/62.5/25%), signal at close, trade next open, 1 bp per side. 497 days.', fontsize=8.5, color=MUT); save(f, 'C2_equity_exposure.png')
# 2 forest
rows = []
for tag, L, ld, k, cst, mode in (('SPY, mid, next open (primary)', SPY, 'mid', '2025-26', 1e-4, 'next_open'), ('SPY, mid, next close', SPY, 'mid', '2025-26', 1e-4, 'next_close'), ('SPY, light', SPY, 'light', '2025-26', 1e-4, 'next_open'), ('SPY, heavy', SPY, 'heavy', '2025-26', 1e-4, 'next_open'), ('ES, mid', ESa, 'mid', '2025-26', .5e-4, 'next_open'),
                              ('SPY, mid, 2025 only', SPY, 'mid', '2025', 1e-4, 'next_open'), ('SPY, mid, 2026 only', SPY, 'mid', '2026', 1e-4, 'next_open'), ('SPY, mid, 2009-24', SPY, 'mid', '2009-24', 1e-4, 'next_open'), ('ES, mid, 2009-24', ESa, 'mid', '2009-24', .5e-4, 'next_open')):
    a, b = SAM[k]; q, _ = simulate(L, W[ld], cst, mode); one, _ = simulate(L, pd.Series(1., idx), 0, mode); pt, dr = boot_vs_const(q[a:b], one[a:b], held(W[ld], mode)[a:b]); rows.append((tag, k, pt.d_ret, *ci(dr.d_ret), pt.d_sharpe, *ci(dr.d_sharpe)))
f, ax = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True, gridspec_kw={'wspace': .08})
for i, z in enumerate(rows):
    col = GR if '2009' in z[1] else B
    for x, j in ((ax[0], 2), (ax[1], 5)): x.plot([z[j + 1], z[j + 2]], [i, i], color=col, lw=2.5, solid_capstyle='round'); x.plot(z[j], i, 'o', ms=8, color=col, mec='white', mew=1.5)
ax[0].set_yticks(range(len(rows)), [z[0] for z in rows]); ax[0].invert_yaxis(); ax[0].tick_params(axis='y', colors=INK, length=0)
for x, t in zip(ax, ('Annualised return difference', 'Sharpe difference')): x.axvline(0, color=INK, lw=1); x.set_title(t); x.grid(axis='y', visible=False)
ax[0].xaxis.set_major_formatter(pc); f.text(.125, -.02, 'Strategy minus constant exposure with the same average. 95% block-bootstrap intervals (20-day blocks). Blue: 2025-26. Grey: 2009-24 context.', fontsize=8.5, color=MUT); save(f, 'C2_vs_matched_constant.png')
# 3 circular shifts
f, ax = plt.subplots(2, 2, figsize=(10, 5.6), gridspec_kw={'hspace': .5, 'wspace': .12})
for i, k in enumerate(('2025-26', '2009-24')):
    a, b = SAM[k]; z = shifts(SPY.on[a:b].values, SPY.id[a:b].values, held(W['mid'])[a:b].values, 1e-4); q = z.iloc[1:]
    for j, (c_, t) in enumerate((('ret', 'annualised return'), ('vol', 'volatility'))):
        x = ax[i, j]; x.hist(q[c_], bins=40, color=GR, rwidth=.92); x.set_ylim(0, x.get_ylim()[1] * 1.32); x.axvline(z[c_][0], color=B, lw=2.5); s_ = (q[c_] < z[c_][0]).mean() if c_ == 'ret' else (q[c_] > z[c_][0]).mean()
        x.set_title(f'{k}: {t}'); x.xaxis.set_major_formatter(lambda v, _: f'{v:.1%}'); x.set_yticks([]); x.grid(axis='y', visible=False)
        x.annotate(f'actual: {"higher" if c_ == "ret" else "lower"} than {s_ * 100:.1f}%\nof shifted paths', (z[c_][0], x.get_ylim()[1] * .98), xytext=(6 if z[c_][0] < q[c_].median() else -6, 0), textcoords='offset points', ha='left' if z[c_][0] < q[c_].median() else 'right', va='top', fontsize=9, bbox=dict(fc='white', ec='none', alpha=.85, pad=1))
f.text(.125, .02, 'Grey: every circular shift of the strategy\'s own exposure path (same average, same turnover, no timing). Blue line: the actual path. SPY, mid ladder.', fontsize=8.5, color=MUT); save(f, 'C2_circular_shifts.png')
# 4 grid
g = pd.read_parquet(f'{WORK}/grid.parquet'); f, ax = plt.subplots(1, 2, figsize=(10, 3.6), sharex=True, gridspec_kw={'wspace': .1})
for x, k in zip(ax, ('2025-26', '2010-24')):
    q = g[g['sample'] == k]; b_ = q[(q.weights == 'default') & (q['shift'] == 0) & (q.window == 252) & (q.persist == 3) & (q.ladder == 'mid')].d_sharpe.iloc[0]
    x.hist(q.d_sharpe, bins=np.arange(-.7, .5, .04), color=GR, rwidth=.92); x.axvline(0, color=INK, lw=1); x.axvline(b_, color=B, lw=2.5); x.set_title(f'{k}: {(q.d_sharpe > 0).mean():.0%} of cells above zero'); x.set_yticks([]); x.grid(axis='y', visible=False); x.set_xlabel('Sharpe minus matched constant')
    x.annotate('documented\nsettings', (b_, x.get_ylim()[1] * .97), xytext=(-6 if b_ < 0 else 6, 0), textcoords='offset points', ha='right' if b_ < 0 else 'left', va='top', fontsize=9)
f.text(.125, -.08, '1,260 combinations of weights, thresholds, percentile window, persistence and ladder. SPY, next open, 1 bp.', fontsize=8.5, color=MUT); save(f, 'C2_robustness_grid.png')
