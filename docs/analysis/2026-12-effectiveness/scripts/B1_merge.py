import os; DATA=os.path.join(os.getenv('TURBULENCE_DATA_DIR') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data'),'')
import pandas as pd, numpy as np
s=pd.read_parquet(DATA+'signal_canonical.parquet')
v=s[s.composite_score.notna()].copy(); r=np.log(s.close/s.close.shift())
c=['vix_percentile','vix_term_structure','realized_vol_percentile','garch_vol_percentile','turbulence_percentile']
print(v[c].corr('spearman').round(2).to_string())
print('term component zero share',round((v.vix_term_structure==0).mean(),3))
# realised after vs implied, late Nov 2026
for d in ('2026-11-27','2026-11-30'):
    i=s.index.get_loc(d); f=r.iloc[i+1:]; print(d,'VIX',round(s.vix.iloc[i],2),'trailing21',round((r.iloc[i-20:i+1]**2).mean()**.5*252**.5*100,1),'subsequent',round((f**2).mean()**.5*252**.5*100,1),'n',len(f))
# drawdowns 2026
a=s.close; print('Nov: Oct30->Nov20',round(a['2026-11-20']/a['2026-10-30']-1,4),'peak->Nov20',a['2026-09-01':'2026-11-20'].idxmax().date(),round(a['2026-11-20']/a['2026-09-01':'2026-11-20'].max()-1,4),'Nov20->Nov30',round(a['2026-11-30']/a['2026-11-20']-1,4))
# turnover comparison: labels vs continuous, each with/without 10% buffer, same lag; matched average size
yrs=len(v)/252
def buf(x,b):
    o=[];p=np.nan
    for z in x:
        if np.isnan(p) or abs(z-p)>b*p: p=z
        o.append(p)
    return pd.Series(o,x.index)
vol=(r**2).ewm(halflife=20).mean().pow(.5)*252**.5
t=(0.15/vol).clip(upper=1.5).shift(1).reindex(v.index).bfill()
L=v.regime.map(dict(low=1,normal=1,elevated=.625,extreme=.5)).astype(float).shift(1).bfill()
for n,x in dict(label=L,label_buf=buf(L,.1),ewma=t,ewma_buf=buf(t,.1)).items():
    d=x.diff().abs(); print(n,'avg',round(x.mean(),2),'turn/yr',round(d.sum()/yrs,1),'per avg size',round(d.sum()/yrs/x.mean(),1),'changes/yr',round((d>1e-12).sum()/yrs,1))
