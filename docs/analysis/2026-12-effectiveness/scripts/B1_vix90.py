import os; DATA=os.path.join(os.getenv('TURBULENCE_DATA_DIR') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data'),'')
import pandas as pd, numpy as np
D=DATA
v=pd.read_parquet(D+'prices/VIX.parquet').set_index('date')['close'].dropna().sort_index()
print('VIX',v.index[0].date(),v.index[-1].date(),len(v),'days>30:',(v>30).sum())
def wilson(k,n,z=1.96):
    p=k/n; c=(p+z*z/2/n)/(1+z*z/n); h=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n); return round(c-h,2),round(c+h,2)
a=v.values; H=63
for quiet in (1,21,63):
    st=[i for i in range(1,len(a)) if a[i]>30 and a[i-1]<=30 and (a[max(0,i-quiet):i]<=30).all()]
    st=[i for i in st if i+H<len(a)]
    out={}
    def first(i,f):
        for j in range(i+1,len(a)):
            if f(j): return j-i
        return 10**6
    defs={'first close<30':lambda j:a[j]<30,
          '<30 and stays <30 for 21d':lambda j:j+21<=len(a) and (a[j:j+21]<30).all(),
          'first close<25':lambda j:a[j]<25,'first close<20':lambda j:a[j]<20}
    print(f'\nepisode = first close>30 after >= {quiet}d at or below 30; n={len(st)}')
    for k,f in defs.items():
        t=np.array([first(i,f) for i in st]); n=(t<=H).sum()
        print(f'  {k:28s} within 63d: {n}/{len(st)} = {n/len(st):.0%}  95%CI {wilson(n,len(st))}  median days {np.median(t):.0f} max {t.max()}')
    if quiet==21: print('  starts:',[str(v.index[i].date()) for i in st]); print('  max VIX in next 63d / start:',np.round([a[i:i+H+1].max()/a[i] for i in st],2))
# every day >30: is VIX below 30 at exactly +63d
idx=[i for i in range(len(a)-H) if a[i]>30]; print('\nall days>30:',len(idx),'VIX<30 at +63d:',f'{np.mean([a[i+H]<30 for i in idx]):.0%}')
s=pd.read_parquet(D+'prices/SPY.parquet').set_index('date').sort_index()
on=np.log(s.open/s.close.shift()); cc=np.log(s.close/s.close.shift()); hl=np.log(s.high/s.low); co=np.log(s.close/s.open)
gk=0.5*hl**2-(2*np.log(2)-1)*co**2
ok=cc.notna()
print('\nSPY',s.index[0].date(),s.index[-1].date(),'n',ok.sum())
print('ann vol close-close %.1f%%, GK as coded %.1f%%, GK+overnight %.1f%%'%tuple(100*np.sqrt(252*x) for x in ((cc[ok]**2).mean(),gk[ok].mean(),(gk[ok]+on[ok]**2).mean())))
print('overnight share of close-close variance %.0f%%'%(100*(on[ok]**2).mean()/(cc[ok]**2).mean()))
