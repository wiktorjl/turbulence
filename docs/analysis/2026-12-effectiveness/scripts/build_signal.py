"""Canonical composite signal, using the repo's own functions with the same arguments as `turbulence compute`.
GARCH and Mahalanobis rolling windows are chunked across processes; each chunk is given its full
252-row look-back so values are identical to a sequential run. GMM clustering is skipped: its output
is discarded by the CLI and never enters the composite."""
import sys, warnings, logging, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
warnings.filterwarnings('ignore'); logging.disable(logging.INFO)
from turbulence import storage
from turbulence.tier1 import calculate_tier1_indicators
from turbulence.tier2 import rolling_garch_volatility
from turbulence.tier3 import KritzmanLiTurbulence
from turbulence.composite import CompositeScorer
from turbulence.cli_compute import _build_returns_matrix
W = 252
def garch_chunk(a):
    s, off = a
    return rolling_garch_volatility(s, window=W, min_periods=100).iloc[off:]
def kl_chunk(a):
    r, off = a
    return KritzmanLiTurbulence(window=W).calculate(r).iloc[off:]
def chunks(x, k):
    out = []
    for idx in np.array_split(np.arange(len(x)), k):
        lo = max(0, idx[0] - (W - 1)); out.append((x.iloc[lo:idx[-1] + 1], idx[0] - lo))
    return out
if __name__ == '__main__':
    t0 = time.time(); out = sys.argv[1]
    df = storage.load_all_prices(['SPY','TLT','GLD','UUP','HYG','^VIX','^VIX3M'])
    spy = df[df.ticker=='SPY'].sort_values('date').reset_index(drop=True)
    for tk, nm in [('^VIX','vix'),('^VIX3M','vix3m')]:
        spy = spy.merge(df[df.ticker==tk][['date','close']].rename(columns={'close':nm}), on='date', how='left')
    spy = calculate_tier1_indicators(spy, vix_col='vix', vix3m_col='vix3m')
    lr = np.log(spy.close/spy.close.shift(1)).dropna()
    rets = _build_returns_matrix(df, ['SPY','TLT','GLD','UUP','HYG'])
    # NB first chunk keeps min_periods warm-up; later chunks have a full window at every kept row
    with ProcessPoolExecutor(4) as ex:
        g = pd.concat(ex.map(garch_chunk, chunks(lr, 16)))
        k = pd.concat(ex.map(kl_chunk, chunks(rets, 8)))
    assert g.index.is_unique and len(g)==len(lr) and len(k)==len(rets)
    spy['garch_vol'] = g
    spy = spy.merge(k.rename('turbulence_index').rename_axis('date').reset_index(), on='date', how='left').set_index('date')
    r = CompositeScorer().calculate(spy.vix, spy.vix_term_structure_ratio, spy.garman_klass_vol, spy.turbulence_index, spy.garch_vol)
    spy['composite_score']=r['composite_score']; spy['regime']=r['regime']; spy['regime_raw']=r['regime_raw']
    spy = spy.join(r['components']); spy.to_parquet(out)
    v = spy[spy.composite_score.notna()]
    print(f"{time.time()-t0:.0f}s rows={len(spy)} valid={len(v)} {v.index[0].date()}..{v.index[-1].date()}")
    print(v.loc['2025':].groupby([v.loc['2025':].index.year,'regime']).size().unstack())
    print('missing 2025+:', int(spy.loc['2025':].composite_score.isna().sum()), 'of', len(spy.loc['2025':]))
