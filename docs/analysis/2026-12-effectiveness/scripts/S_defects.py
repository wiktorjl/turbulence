"""Skeptic's reproduction of the defects ranked highest in 4_final_report.md, run on the repository's own functions.

  A one missing row per ticker: how many days the score goes blank (GARCH taken as stored; TLT, GLD, UUP, HYG, VIX, VIX3M)
  B what `turbulence status` prints when the score is stale (temporary data folder, nothing in the repo or data is changed)
  C HMM helpers: is the last row of the "smoothed" output equal to a forward-only filter? do earlier rows differ?
Run: TURBULENCE_DATA_DIR=<R>/data python S_defects.py
"""
import os, shutil, tempfile, warnings, logging
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings('ignore'); logging.disable(logging.CRITICAL)
D = Path(os.environ['TURBULENCE_DATA_DIR'])
from turbulence import storage
from turbulence.cli_compute import _build_returns_matrix, _build_composite_df, _build_regime_df
from turbulence.tier1 import calculate_tier1_indicators
from turbulence.tier3 import KritzmanLiTurbulence
from turbulence.composite import CompositeScorer
from turbulence.tier2 import fit_gaussian_hmm

sig = pd.read_parquet(D / 'signal_canonical.parquet'); sig.index = pd.to_datetime(sig.index if 'date' not in sig else sig.date)
T = ['SPY', 'TLT', 'GLD', 'UUP', 'HYG', '^VIX', '^VIX3M']
full = storage.load_all_prices(T, start_date='2022-01-01')


def pipeline(df):
    """the body of `compute` without GARCH refits and the discarded clustering step"""
    spy = df[df.ticker == 'SPY'].sort_values('date').reset_index(drop=True)
    for t, n in (('^VIX', 'vix'), ('^VIX3M', 'vix3m')):
        spy = spy.merge(df[df.ticker == t][['date', 'close']].rename(columns={'close': n}), on='date', how='left')
    spy = calculate_tier1_indicators(spy, vix_col='vix', vix3m_col='vix3m'); spy['garch_vol'] = sig.garch_vol.reindex(spy.date).values
    k = KritzmanLiTurbulence(window=252).calculate(_build_returns_matrix(df, ['SPY', 'TLT', 'GLD', 'UUP', 'HYG']))
    spy = spy.merge(pd.DataFrame({'date': k.index, 'turbulence_index': k.values}), on='date', how='left').set_index('date')
    r = CompositeScorer().calculate(spy.vix, spy.vix_term_structure_ratio, spy.garman_klass_vol, spy.turbulence_index, spy.garch_vol)
    spy['composite_score'], spy['regime'] = r['composite_score'], r['regime']
    for c in r['components']: spy[c] = r['components'][c]
    return spy.reset_index()


print('A ONE MISSING ROW, 2024-06-14'); names = sorted(full.ticker.unique()); print('  tickers in files:', names)
full['ticker'] = full.ticker.replace({'VIX': '^VIX', 'VIX3M': '^VIX3M'})
base = pipeline(full).set_index('date').composite_score; day = pd.Timestamp('2024-06-14')
for t in T[1:]:
    s = pipeline(full[~((full.ticker == t) & (full.date == day))]).set_index('date').composite_score
    lost = base.notna() & s.reindex(base.index).isna(); print(f'  {t:7s} score blank on {lost.sum()} days' + (f', {lost[lost].index[0].date()} to {lost[lost].index[-1].date()}' if lost.any() else ''))

print('\nB STATUS WITH A STALE SCORE: GLD row for 2026-09-15 missing')
tmp = Path(tempfile.mkdtemp()); os.environ['TURBULENCE_DATA_DIR'] = str(tmp)
z = pipeline(full[~((full.ticker == 'GLD') & (full.date == pd.Timestamp('2026-09-15')))])
storage.save_composite_scores(_build_composite_df(z)); storage.save_regime_classifications(_build_regime_df(z))
from click.testing import CliRunner
from turbulence.cli_analysis import status
print('   ' + CliRunner().invoke(status, ['--detailed']).output.replace('\n', '\n   ')); shutil.rmtree(tmp); os.environ['TURBULENCE_DATA_DIR'] = str(D)

print('C HMM')
p = full[full.ticker == 'SPY'].set_index('date').sort_index(); r = np.log(p.close / p.close.shift()).dropna(); rg = ((p.high - p.low) / p.close).reindex(r.index)
def dens(X, mu, C):
    e = X - mu; return np.exp(-.5 * (e @ np.linalg.inv(C) * e).sum(1)) / np.sqrt(np.linalg.det(C))


gl, ge = [], []
for end in range(400, len(r), 60):
    a, b = r.iloc[end - 252:end], rg.iloc[end - 252:end]
    try: m, pr = fit_gaussian_hmm(a, b, n_states=2)
    except Exception: continue
    X = np.column_stack([a, b]); B = np.column_stack([dens(X, m.means_[k], m.covars_[k]) for k in range(2)]); f = np.zeros_like(B); f[0] = m.startprob_ * B[0]; f[0] /= f[0].sum()
    for t in range(1, len(X)): f[t] = (f[t - 1] @ m.transmat_) * B[t]; f[t] /= f[t].sum()
    gap = np.abs(f - pr.values).max(1); gl.append(gap[-1]); ge.append(gap[:-1].max())
print(f'  {len(gl)} windows of 252 days. Helper against a forward-only filter with the same parameters: last row differs by at most {max(gl):.1e}; earlier rows by up to {max(ge):.2f}')
print('  rolling_hmm_probabilities keeps only the last row (tier2.py:263)')
