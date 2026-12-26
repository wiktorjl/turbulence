"""A2: truncation test. Delete every row after a cut date, rerun the repo's own functions on what is left, and compare
with the full-sample canonical values. 3 cuts recompute everything from 2006; 9 more recompute the GARCH windows needed
for the last 10 days before the cut (each GARCH value depends on 252 returns only)."""
import os, warnings, logging; warnings.filterwarnings('ignore'); logging.disable(logging.INFO)
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from turbulence import storage
from turbulence.tier1 import calculate_tier1_indicators
from turbulence.tier2 import rolling_garch_volatility
from turbulence.tier3 import KritzmanLiTurbulence
from turbulence.composite import CompositeScorer
from turbulence.cli_compute import _build_returns_matrix
D = os.environ['TURBULENCE_DATA_DIR']
def run(a):
    cut, full = a
    df = storage.load_all_prices(['SPY','TLT','GLD','UUP','HYG','^VIX','^VIX3M'], end_date=cut)
    spy = df[df.ticker=='SPY'].sort_values('date').reset_index(drop=True)
    for tk, nm in [('^VIX','vix'),('^VIX3M','vix3m')]:
        spy = spy.merge(df[df.ticker==tk][['date','close']].rename(columns={'close':nm}), on='date', how='left')
    spy = calculate_tier1_indicators(spy, vix_col='vix', vix3m_col='vix3m')
    lr = np.log(spy.close/spy.close.shift(1))
    if not full: lr = lr.iloc[-(252+251+9):]
    spy['garch_vol'] = rolling_garch_volatility(lr, window=252, min_periods=100 if full else 252)
    k = KritzmanLiTurbulence(window=252).calculate(_build_returns_matrix(df, ['SPY','TLT','GLD','UUP','HYG']))
    spy = spy.merge(k.rename('turbulence_index').rename_axis('date').reset_index(), on='date', how='left').set_index('date')
    r = CompositeScorer().calculate(spy.vix, spy.vix_term_structure_ratio, spy.garman_klass_vol, spy.turbulence_index, spy.garch_vol)
    out = spy[['garch_vol','turbulence_index','garman_klass_vol']].join(r['components']).assign(
        composite_score=r['composite_score'], regime=r['regime'], regime_raw=r['regime_raw'])
    return cut, full, out[out.composite_score.notna()]
if __name__ == '__main__':
    c = pd.read_parquet(f'{D}/signal_canonical.parquet')
    fulls = ['2011-08-08','2014-10-15','2020-03-16']
    parts = ['2009-03-09','2010-05-06','2015-08-24','2018-02-05','2018-12-24','2022-06-13','2023-03-13','2025-04-04','2026-12-15']
    with ProcessPoolExecutor(3) as ex: res = list(ex.map(run, [(d, True) for d in fulls]+[(d, False) for d in parts]))
    for cut, full, o in sorted(res, key=lambda x: x[0]):
        ref = c.loc[o.index]
        num = [x for x in o.columns if x not in ('regime','regime_raw')]
        d = (o[num]-ref[num]).abs().max()
        lab = f"label mismatches {(o.regime.fillna('-')!=ref.regime.fillna('-')).sum()}" if full else f"raw-label mismatches {(o.regime_raw!=ref.regime_raw).sum()}"
        print(f"{cut} {'full history' if full else 'last days   '} rows={len(o):5d} max|diff| composite={d.composite_score:.1e} garch_vol={d.garch_vol:.1e} turb={d.turbulence_index:.1e}  {lab}")
