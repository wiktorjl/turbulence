"""A2: what backtest.py validates. GMM/absorption replaced by a stub (they never reach the composite)."""
import os, inspect, re, warnings, logging; warnings.filterwarnings('ignore'); logging.disable(logging.WARNING)
import numpy as np, pandas as pd
import turbulence.backtest as bt
from turbulence.tier3 import KritzmanLiTurbulence
from turbulence import storage
D = os.environ['TURBULENCE_DATA_DIR']; c = pd.read_parquet(f'{D}/signal_canonical.parquet')
bt.calculate_tier3_indicators = lambda r, **kw: {'turbulence': KritzmanLiTurbulence(window=252).calculate(r)}
grab = {}
orig = bt._run_pipeline_on_window
def spy_on(p, r): out = orig(p, r); grab['p'], grab['r'], grab['out'] = p, r, out; return out
bt._run_pipeline_on_window = spy_on
price = c[['open','high','low','close','volume','vix','vix3m']]
rets = pd.DataFrame({t: pd.read_parquet(f'{D}/prices/{t}.parquet').assign(date=lambda x: pd.to_datetime(x.date)).set_index('date').close.pct_change() for t in ['SPY','TLT','GLD','UUP','HYG']}).dropna()
i = c.index.get_loc('2019-07-01'); T = 63
outs = {}
for tr in (756, 630):
    s, e = c.index[i-tr], c.index[i+T-1]; res = bt.run_walk_forward(price, rets, s, e, train_window=tr, test_window=T, step_size=T); outs[tr] = (res, grab['out'])
res = outs[756][0]; print('columns:', list(res.columns))
print('train', res.train_start[0], res.train_end[0], '| test', res.test_start[0], res.test_end[0])
td = c.index[i:i+T]; a, b = (outs[k][1]['composite_score'].reindex(td) for k in (756, 630))
print(f'test-period scores, train 756 vs 630 days: max diff {(a-b).abs().max():.1e}; vs plain `compute` series: max diff {(a-c.composite_score.reindex(td)).abs().max():.4f} (simple vs log returns in GARCH), labels differ {(outs[756][1]["regime"].reindex(td)!=c.regime.reindex(td)).sum()}')
src = inspect.getsource(bt); print('uses of forward/future returns, drawdown, sharpe, hit, corr, fit( in backtest.py:', re.findall(r'shift\(-|future|forward_ret|drawdown|sharpe|accuracy|\.corr\(|\.fit\(|pnl', src, re.I))
print('\npositional slicing: iloc on two frames whose rows are different dates (backtest.py:175-176)')
for st in ('2006-01-01', '2015-01-01'):
    p = price[price.index >= st]; r = rets[(rets.index >= st)]; r = r.iloc[1:] if st > '2008' else r
    print(f'  start {st}: prices window {p.index[0].date()}..{p.index[881].date()}, returns window {r.index[0].date()}..{r.index[881].date()}')
res = bt.run_walk_forward(price, rets, pd.Timestamp('2006-01-01'), pd.Timestamp('2012-12-31'), train_window=756, test_window=126, step_size=5000)
o = grab['out']; td = price.index[756:882]; x = o['composite_score'].reindex(td); y = c.composite_score.reindex(td)
print(f"  start 2006-01-01, first window run: prices to {grab['p'].index[-1].date()}, returns to {grab['r'].index[-1].date()}; {x.notna().sum()} of {len(td)} test days scored; max diff vs compute {(x-y).abs().max():.4f}; labels differ {(o['regime'].reindex(td)!=c.regime.reindex(td)).sum()}")
print('   max difference by component:', {k: round(float((o['components'][k].reindex(td)-c[k].reindex(td)).abs().max()), 4) for k in o['components']})
