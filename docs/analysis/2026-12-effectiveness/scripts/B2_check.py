import os; DATA=os.path.join(os.getenv('TURBULENCE_DATA_DIR') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data'),'')
import pandas as pd, numpy as np
s=pd.read_parquet(DATA+'signal_canonical.parquet')
v=s[s.composite_score.notna()].copy(); v['ratio']=v.vix/v.vix3m; yrs=len(v)/252
print('n',len(v),v.index[0].date(),v.index[-1].date())
print('VIX by label\n',v.groupby('regime').vix.describe(percentiles=[.05,.5,.95]).round(1))
print('label share\n',v.regime.value_counts(normalize=True).round(3).to_dict())
for c in ['regime_raw','regime']:
    print(c,'switches/yr',round((v[c]!=v[c].shift()).iloc[1:].sum()/yrs,1))
print('extreme with VIX<20:',((v.regime=='extreme')&(v.vix<20)).sum(),'of',(v.regime=='extreme').sum())
print('VIX>=25 labelled normal/low:',((v.vix>=25)&v.regime.isin(['low','normal'])).sum(),'of',(v.vix>=25).sum())
x=v[(v.vix>=25)&v.regime.isin(['low','normal'])]; print(x.groupby(x.index.year).size().to_dict())
print('ratio>=1 share',round((v.ratio>=1).mean(),3),'term comp==0 share',round((v.vix_term_structure==0).mean(),3))
comp=['vix_percentile','vix_term_structure','realized_vol_percentile','turbulence_percentile','garch_vol_percentile']
print('lag1 autocorr',{c:round(v[c].autocorr(1),2) for c in comp+['composite_score']})
print('corr spearman\n',v[comp].corr('spearman').round(2))
W=dict(zip(comp,[.25,.15,.2,.25,.15])); d=v[comp].diff(); tot=v.composite_score.diff().var()
print('share of daily score variance by component',{c:round(W[c]*d[c].cov(v.composite_score.diff())/tot,2) for c in comp})
# hysteresis alternative on the same score: enter 0.75/exit 0.60 etc. deadband .05/.10 each side
def hyst(sc,band):
    th=[.25,.5,.75]; cur=int(np.digitize(sc.iloc[0],th)); out=[]
    for z in sc:
        while cur<3 and z>=th[cur]+band: cur+=1
        while cur>0 and z<th[cur-1]-band: cur-=1
        out.append(cur)
    return pd.Series(out,sc.index)
for b in [0,.05,.10]: h=hyst(v.composite_score,b); print('deadband',b,'switches/yr',round((h!=h.shift()).iloc[1:].sum()/yrs,1))
# continuous vol target turnover vs label-based size; EWMA hl 20, target 15%, cap 1.5, 10% buffer, lag 1
r=np.log(s.close/s.close.shift()); 
vol=(r**2).ewm(halflife=20).mean().pow(.5)*252**.5
tgt=(0.15/vol).clip(upper=1.5).shift(1).reindex(v.index)
def buf(t,b):
    p=t.iloc[0]; o=[]
    for z in t:
        if abs(z-p)>b*max(p,1e-9): p=z
        o.append(p)
    return pd.Series(o,t.index)
lab=v.regime.map({'low':1,'normal':1,'elevated':.625,'extreme':.5}).shift(1).bfill()
for n,p in {'ewma20 no buffer':tgt,'ewma20 10% buffer':buf(tgt,.10),'label doc sizes (1,1,.625,.5)':lab}.items():
    print(n,'avg size',round(p.mean(),2),'turnover x/yr',round(p.diff().abs().sum()/yrs,1),'as multiple of avg size',round(p.diff().abs().sum()/yrs/p.mean(),1),'changes/yr',round((p.diff().abs()>1e-9).sum()/yrs,1))
# episodes: days from SPY trough until label leaves extreme; VIX<20 recross
print('episode: peak VIX date, trough close date, first non-extreme label after trough, SPY rebound by then')
for n,a,b in [('Feb18','2018-02-01','2018-04-30'),('Mar20','2020-02-20','2020-08-31'),('Aug24','2024-08-01','2024-09-30'),('Apr25','2025-04-01','2025-06-30'),('Mar26','2026-03-02','2026-05-15'),('Nov26','2026-11-04','2026-12-24')]:
    w=v.loc[a:b]; pk=w.vix.idxmax(); t=w.close.idxmin(); 
    fe=w.index[w.regime=='extreme'][0] if (w.regime=='extreme').any() else None
    pre=v.loc[:fe].close.iloc[-90:].max(); 
    aft=w.loc[t:]; ex=aft.index[aft.regime!='extreme']; e=ex[0] if len(ex) else None
    print(n,'VIXpk',pk.date(),w.vix.max(),'trough',t.date(),'first extreme',fe.date(),'SPY dd from 90d high at that label %.1f%%'%((v.close[fe]/pre-1)*100),'full dd %.1f%%'%((w.close.min()/pre-1)*100),'exit',None if e is None else e.date(), None if e is None else 'rebound off low %.1f%%, %d sessions'%((v.close[e]/v.close[t]-1)*100,len(v.loc[t:e])-1))
