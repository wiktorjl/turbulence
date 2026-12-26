"""C1 figures. Figure 1 parses the printed tables of C1_main.py (main_<sample>.txt); 3 reads leadlag.pkl from C1_explore.py."""
import re, warnings; warnings.filterwarnings('ignore')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from C1_lib import *
OUT = os.path.join(HERE, '..', 'figures', '')
INK, INK2, GRID = '#191919', '#666666', '#e4e4e4'; BLUE, ORANGE = '#257de0', '#f47230'
RAMP = dict(zip(LAB, ('#84b9f3', '#338ced', '#1b64be', '#0e3d7e')))
plt.rcParams.update({'font.size': 9, 'font.family': 'DejaVu Sans', 'text.color': INK, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2, 'axes.edgecolor': GRID, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .6, 'axes.axisbelow': True, 'figure.dpi': 150, 'savefig.bbox': 'tight', 'axes.titlelocation': 'left', 'axes.titlesize': 9.5})
d = build()
# 1 rank correlations
names = [('composite', 'Composite score'), ('VIX', 'VIX level'), ('VIX pct', 'VIX 1y percentile'), ('VIX/VIX3M', 'VIX/VIX3M ratio'), ('RV21 past', 'Past 21d volatility'), ('HAR fc', 'HAR forecast')]
fig, ax = plt.subplots(2, 4, figsize=(10, 5), sharex=True, sharey=True)
for i, s in enumerate(('2025-26', '2009-24')):
    tx = open(W+f'main_{s}.txt').read().split('== B.')[0]
    for r, (k, lab) in enumerate(names):
        ln = [l for l in tx.splitlines() if l.startswith(k.ljust(12)[:12])][0]; v = re.findall(r'([+-]\d\.\d+) \[([+-]\d\.\d+), ([+-]\d\.\d+)\]', ln)
        for j in range(4):
            e, lo, hi = map(float, v[j]); c = BLUE if r == 0 else '#8a8a8a'; ax[i, j].plot([lo, hi], [r, r], color=c, lw=2, solid_capstyle='round'); ax[i, j].plot(e, r, 'o', color=c, ms=7, mec='white', mew=1.2)
    for j, h in enumerate(H):
        a = ax[i, j]; a.set_title(f'{s}: next {h} day{"s" if h > 1 else ""}'); a.set_xlim(-.05, 1); a.grid(axis='y', visible=False); a.set_yticks(range(len(names)), [n[1] for n in names])
ax[0, 0].invert_yaxis(); fig.supxlabel('Spearman correlation with realized volatility after the signal date (95% block-bootstrap interval)', fontsize=9, color=INK2); fig.tight_layout(); fig.savefig(OUT+'C1_rank_correlation.png'); plt.close()
# 2 outcomes by label
fig, ax = plt.subplots(1, 3, figsize=(10, 3.6), sharey=True)
for a, s in zip(ax, ('2025', '2026', '2009-24')):
    x = cut(d, s); g = [100*np.sqrt(x[x.lab == i].V5.dropna()) for i in range(4)]
    b = a.boxplot(g, widths=.5, whis=(5, 95), showfliers=False, patch_artist=True, medianprops=dict(color='white', lw=2), whiskerprops=dict(color=INK2), capprops=dict(color=INK2), boxprops=dict(lw=0))
    for p, l in zip(b['boxes'], LAB): p.set_facecolor(RAMP[l])
    a.set_xticks(range(1, 5), [f'{l}\n{len(z)} days' for l, z in zip(LAB, g)]); a.set_title(s); a.grid(axis='x', visible=False)
ax[0].set_ylabel('Realized vol, next 5 days (annualised %)'); fig.tight_layout(); fig.savefig(OUT+'C1_outcomes_by_label.png'); plt.close()
# 3 lead-lag
L = pd.read_pickle(W+'leadlag.pkl'); fig, ax = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
for a, s in zip(ax, ('2025-26', '2009-24')):
    for c, n, col in (('composite_score', 'Composite', BLUE), ('vix', 'VIX level', ORANGE)):
        a.plot(L.index, L[s, c], color=col, lw=2, label=n)
    a.axvline(0, color=INK2, lw=.8); a.set_title(s); a.set_xlabel('Trading days from signal date (negative = past)'); a.set_ylim(0, .85); a.text(-1, .8, '\u2190 past', color=INK2, ha='right'); a.text(1, .8, 'future \u2192', color=INK2)
ax[0].set_ylabel('Spearman with that single day\'s variance'); ax[0].legend(frameon=False, loc='upper left'); fig.tight_layout(); fig.savefig(OUT+'C1_lead_lag.png'); plt.close()
# 4 timeline
x = cut(d, '2025-26'); ev = pd.read_pickle(W+'events_2025-26.pkl'); fig, ax = plt.subplots(2, 1, figsize=(10, 5.4), sharex=True)
ax[0].plot(x.index, 100*np.sqrt(x.P5), color=INK, lw=1.4); ax[0].set_ylabel('Trailing 5d vol (ann. %)')
for _, e in ev.iterrows():
    en = x.index[-1] if e.end == 'open' else pd.Timestamp(e.end)
    for a in ax: a.axvspan(pd.Timestamp(e.start), en, color='#efefef', zorder=0, lw=0)
    ax[0].plot(pd.Timestamp(e.peak), e.rv5, 'o', color=INK, ms=6, mec='white'); ax[0].annotate(f'{pd.Timestamp(e.peak):%d %b %Y}: {e.rv5:.0f}%', (pd.Timestamp(e.peak), e.rv5), xytext=(-6 if str(e.peak)[:7] in ('2026-04', '2026-11') else 6, 18 if str(e.peak)[:7] == '2026-04' else 4), textcoords='offset points', fontsize=8, color=INK2, ha='right' if str(e.peak)[:7] in ('2026-04', '2026-11') else 'left')
ax[0].set_title('Volatility episodes picked by rule (grey bands)')
for i, l in enumerate(LAB): z = x[x.lab == i]; ax[1].plot(z.index, z.composite_score, 'o', ms=3.6, color=RAMP[l], label=l)
for t in (.25, .5, .75): ax[1].axhline(t, color=INK2, lw=.7)
ax[1].set_ylim(0, 1); ax[1].set_ylabel('Composite score'); ax[1].set_title('Score, coloured by the published label'); ax[1].legend(frameon=False, ncol=4, loc='upper center', bbox_to_anchor=(.5, -.12), markerscale=1.8); fig.tight_layout(); fig.savefig(OUT+'C1_event_timeline.png'); plt.close()
