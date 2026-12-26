"""A2: storage/CLI behaviour, each in a throw-away data dir. (a) one missing price row, (b) `compute --start-date` rewriting
stored history, (c) dividend-adjustment seam in save_prices, (d) empty labels, (e) which tier-3 outputs the CLI needs."""
import os, sys, shutil, tempfile, warnings, logging; warnings.filterwarnings('ignore'); logging.disable(logging.WARNING)
import numpy as np, pandas as pd
from click.testing import CliRunner
import turbulence.tier3 as t3, turbulence.tier2 as t2
from turbulence.tier3 import KritzmanLiTurbulence
SRC = os.environ['TURBULENCE_DATA_DIR']; c = pd.read_parquet(f'{SRC}/signal_canonical.parquet')
TK = ['SPY','TLT','GLD','UUP','HYG','VIX','VIX3M']
def fresh(edit=None):
    d = tempfile.mkdtemp(dir=sys.argv[1]); os.makedirs(d+'/prices')
    for t in TK:
        p = pd.read_parquet(f'{SRC}/prices/{t}.parquet'); p['date'] = pd.to_datetime(p.date)
        if edit: p = edit(t, p)
        p.to_parquet(f'{d}/prices/{t}.parquet')
    os.environ['TURBULENCE_DATA_DIR'] = d; return d
calls = []
def only_kl(returns, **kw):   # stands in for calculate_tier3_indicators: no absorption ratio, no GMM
    calls.append(1); return {'turbulence': KritzmanLiTurbulence(window=252).calculate(returns)}
t3.calculate_tier3_indicators = only_kl
real_garch = t2.rolling_garch_volatility
from turbulence.cli import main
def cli(*a):
    r = CliRunner().invoke(main, list(a)); return r.output
def cached(ret, window, min_periods):   # canonical GARCH values: identical inputs give identical fits (A2_truncation), saves minutes
    d = pd.to_datetime(DATES['spy']); s = pd.Series(c.garch_vol.reindex(d).values, index=ret.index); s.iloc[:min_periods] = np.nan; return s
DATES = {}
def cfg(**kw): t2.rolling_garch_volatility = kw['g']
if __name__ == '__main__':
    spy = pd.to_datetime(pd.read_parquet(f'{SRC}/prices/SPY.parquet').date)
    cfg(g=cached); DATES['spy'] = spy
    print('(a) one price row removed, then `turbulence compute` + `status`')
    for t, day in ((None, None), ('TLT','2026-06-15'), ('VIX','2026-06-15'), ('VIX3M','2026-06-15'), ('VIX3M','2026-12-24'), ('VIX','2026-12-24')):
        fresh(lambda k, p: p[~((k == t) & (p.date == day))])
        o = cli('compute'); s = pd.read_parquet(os.environ['TURBULENCE_DATA_DIR']+'/composite_scores.parquet').set_index('date')
        st = cli('status'); asof = [l for l in st.splitlines() if l.startswith('As of')][0]; warn = 'stale' in st.lower() or 'warn' in (o+st).lower()
        w = spy[spy >= '2026-06-15']; miss = (~w.isin(s.index)).sum(); j = s.join(c[['regime']], how='inner'); 
        print(f"  {str(t):6s}{str(day):11s} scores stored since 2026-06-15: {len(w)-miss:3d}/{len(w)}  labels changed: {(j.regime_label.fillna('-')!=j.regime.fillna('-')).sum()}  status: {asof}  any warning: {warn}")
    print('  stand-in tier3 returned only the turbulence series and `compute` completed:', bool(calls))
    print("(a') how long does one gap last? rows without a composite after removing TLT 2023-03-15")
    fresh(lambda k, p: p[~((k == 'TLT') & (p.date == '2023-03-15'))]); cli('compute'); s = pd.read_parquet(os.environ['TURBULENCE_DATA_DIR']+'/composite_scores.parquet').set_index('date')
    m = spy[(spy >= '2023-03-15') & ~spy.isin(s.index)]; print(f'  {len(m)} trading days, {m.iloc[0].date()} to {m.iloc[-1].date()}')
    print('(b) stored history, then `compute --start-date 2024-01-02` (README.md:171 pattern); GARCH really refitted here')
    d = fresh(); full = c[c.composite_score.notna()].reset_index()[['date','composite_score','regime']].rename(columns={'regime':'regime_label'}); full.to_parquet(d+'/composite_scores.parquet')
    cfg(g=real_garch); o = cli('compute', '--start-date', '2024-01-02'); s = pd.read_parquet(d+'/composite_scores.parquet').set_index('date'); j = s.join(c[['composite_score','regime']].rename(columns={'composite_score':'c0'}), how='inner')
    ch = (j.composite_score-j.c0).abs() > 1e-9; lb = j.regime_label.fillna('-') != j.regime.fillna('-')
    print(f"  {o.splitlines()[-1]} | scores changed {ch.sum()} ({j.index[ch][0].date()} to {j.index[ch][-1].date()}), max {(j.composite_score-j.c0).abs().max():.3f}; labels changed {lb.sum()}: {[x.date().isoformat() for x in j.index[lb]]}")
    cfg(g=cached); DATES['spy'] = spy[spy >= '2026-01-02']; print('  `compute --start-date 2026-01-02` stores:', [l for l in cli('compute','--start-date','2026-01-02').splitlines() if 'Stored' in l][0].strip())
    print('  `--retrain` output differs from plain run only by:', set(cli('compute','--retrain','--start-date','2026-01-02').splitlines())-set(cli('compute','--start-date','2026-01-02').splitlines()))
    print('(d) labels stored for the first scored days:', [(x.date().isoformat(), str(l)) for x, l in j.regime_label.head(3).items()])
    DATES['spy'] = spy; fresh(); cli('compute'); print('    chart over them:', cli('chart','--start-date','2008-08-01','--end-date','2008-10-31','--output',sys.argv[1]+'/x.png').splitlines()[-1])
    print('(c) dividend seam: flat price 100, 0.5% dividend after the first fetch, second fetch covers only the last 3 days')
    from turbulence import storage
    os.environ['TURBULENCE_DATA_DIR'] = tempfile.mkdtemp(dir=sys.argv[1]); dts = pd.bdate_range('2026-01-05', periods=6)
    mk = lambda ix, px: pd.DataFrame(dict(ticker='X', date=ix, open=px, high=px, low=px, close=px, volume=1))
    storage.save_prices('X', mk(dts, 100.0)); storage.save_prices('X', mk(dts[3:], 99.5)); print('   ', storage.load_prices('X').close.pct_change().round(4).tolist())
