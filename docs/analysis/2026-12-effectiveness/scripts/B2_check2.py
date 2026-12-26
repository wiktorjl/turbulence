import os; DATA=os.path.join(os.getenv('TURBULENCE_DATA_DIR') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data'),'')
import pandas as pd, numpy as np
from turbulence.composite import apply_persistence_filter, classify_regime_simple, calculate_percentile_rank
print('persist test (min 3):', apply_persistence_filter(pd.Series(list('nnneeeen'))).tolist())
print('mixed test:', apply_persistence_filter(pd.Series(['n','n','e','x','x'])).tolist())
s=pd.read_parquet(DATA+'signal_canonical.parquet'); v=s[s.composite_score.notna()].copy(); yrs=len(v)/252
W={'vix_percentile':.25,'vix_term_structure':.15,'realized_vol_percentile':.2,'turbulence_percentile':.25,'garch_vol_percentile':.15}
d=v[list(W)].diff().dropna(); contrib=d*pd.Series(W); tot=contrib.sum(axis=1)
print('cov shares',(contrib.apply(lambda c:c.cov(tot))/tot.var()).round(3).to_dict()); print('sd of daily contribution',contrib.std().round(3).to_dict(),'sd total',round(tot.std(),3))
print('share of LEVEL variance', {c:round((v[c]*w).cov(v.composite_score)/v.composite_score.var(),2) for c,w in W.items()})
def sw(x): return round((x!=x.shift()).iloc[1:].sum()/yrs,1)
# smooth the turbulence index (EWMA hl 5/10) before ranking, all else identical
for h in [3,5,10,21]:
    p=calculate_percentile_rank(s.turbulence_index.ewm(halflife=h).mean().where(s.turbulence_index.notna())).reindex(v.index)
    sc=v.composite_score+.25*(p-v.turbulence_percentile); raw=classify_regime_simple(sc.dropna()); f=apply_persistence_filter(raw)
    print('turb EWMA hl',h,'autocorr',round(p.autocorr(1),2),'raw switches/yr',sw(raw),'filtered',sw(f))
print('base raw',sw(v.regime_raw),'filtered',sw(v.regime))
# short spells
g=(v.regime!=v.regime.shift()).cumsum(); L=v.groupby(g).size(); print('label spells',len(L),'median length',L.median(),'share <=5 sessions',round((L<=5).mean(),2))
c=s.close; r=np.log(c/c.shift())
g_=pd.read_parquet(DATA+'prices/GSPC.parquet'); print(g_.columns.tolist()[:8])
for y in ['2024','2025','2026']:
    print(y,'SPY rvol %.1f'%(r.loc[y].std()*252**.5*100),'VIX avg %.1f max close %.1f (%s) min %.1f'%(s.vix.loc[y].mean(),s.vix.loc[y].max(),s.vix.loc[y].idxmax().date(),s.vix.loc[y].min()),'days ratio>=1',int((s.vix.loc[y]/s.vix3m.loc[y]>=1).sum()),'VIX>=30',int((s.vix.loc[y]>=30).sum()),'share',v.regime.loc[y].value_counts(normalize=True).round(2).to_dict(),'sw',int((v.regime.loc[y]!=v.regime.loc[y].shift()).sum()-1))
j=s.vix.pct_change().loc['2025':]; x=pd.DataFrame({'chg':j,'vix':s.vix.loc['2025':],'ratio':(s.vix/s.vix3m).loc['2025':],'spy':r.loc['2025':]*100,'raw':v.regime_raw,'label':v.regime,'score':v.composite_score}).loc[j[j>.20].index]; print(x.round(2).to_string())
print(v.loc['2025-10-08':'2025-12-01',['close','vix','composite_score','regime_raw','regime']].round(2).to_string())
print('ln half-lives .94 .97', np.log(.5)/np.log([.94,.97]), '35d span EWMA half-life', np.log(.5)/np.log(1-2/36), '30d box = EWMA hl with same mean age', np.log(.5)/np.log(14.5/15.5))
