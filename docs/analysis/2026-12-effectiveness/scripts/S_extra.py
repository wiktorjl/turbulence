"""Skeptic: deadband width sensitivity, results from the first commit (12 Feb 2026) on, and when the loss tests start.

Imports only S_recheck.py. Run: TURBULENCE_DATA_DIR=<R>/data python S_extra.py
"""
from S_recheck import *
d = frame(); s = d.score
# direct filters vs three-day, and time in market; literal table; deadband sizing and band width sensitivity
raw=pd.Series(np.digitize(s.dropna(),[.25,.5,.75]),s.dropna().index)
def band(w):
    b=None;o=[]
    for v in s.dropna():
        if b is None: b=int(np.digitize(v,[.25,.5,.75]))
        while b<3 and v>=[.25,.5,.75][b]+w: b+=1
        while b>0 and v<[.25,.5,.75][b-1]-w: b-=1
        o.append(b)
    return pd.Series(o,s.dropna().index)
sz={0:1,1:1,2:.625,3:.25}
base=account(d,d.code.map(sz))[0]
for per in ('2025-26','2009-24'):
    sl=slice(*S[per]); n=len(d.loc[sl]); I=sboot(n,20,4000,5); a=base.loc[sl].values
    for w in (.05,.075,.10,.125,.15):
        bb=band(w); r=account(d,bb.reindex(d.index).map(sz))[0].loc[sl].values; g=lambda j:25200*(a[j].mean(-1)-r[j].mean(-1))
        print(per,'band',w,'changes full',int((bb.diff().abs()>0).sum()),'shipped minus band %.1f %s'%(g(np.arange(n)),ci(g(I),'+.1f')))
# 2025-26: one day / episode, and unflagged ratio
lr=np.log(d.c/d.c.shift())
x=d.loc['2025':]
for lab,(a_,b_) in {'1 Jan 2025 to 11 Feb 2026':('2025-01-01','2026-02-11'),'from 12 Feb 2026':('2026-02-12','2026-12-24')}.items():
    for h in (1,5,10,21):
        z=d.loc[a_:b_,[f'f{h}','score','vix']].dropna(); print(lab,h,len(z),*(round(float(corr(*ranks(z[f'f{h}'].values,z[c].values))),2) for c in ('score','vix')), 'partial %.2f'%part(*z.values.T))
z = d.loc['2008-08-29':]; t = z.index[504 + 5]; m = z.loc[t:'2024-12-31']
print('first 5-day forecast after 504 completed pairs:', t.date(), '; years in the 2009-24 loss rows: %.1f' % (len(m) / 252))
