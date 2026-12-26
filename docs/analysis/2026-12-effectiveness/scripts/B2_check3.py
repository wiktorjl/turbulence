import os; DATA=os.path.join(os.getenv('TURBULENCE_DATA_DIR') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data'),'')
import pandas as pd,numpy as np
s=pd.read_parquet(DATA+'signal_canonical.parquet')
r=np.log(s.close/s.close.shift()); on=np.log(s.open/s.close.shift()); intr=np.log(s.close/s.open)
gkd=.5*np.log(s.high/s.low)**2-(2*np.log(2)-1)*np.log(s.close/s.open)**2
cc=(r**2).rolling(30).mean()**.5*252**.5*100; gk=s.garman_klass_vol*100
gkon=((gkd+on**2).rolling(30).mean()*252)**.5*100
print(pd.DataFrame({'cc30':cc,'gk30':gk,'gk+overnight':gkon,'rv_pct':s.realized_vol_percentile}).loc[['2018-02-28','2020-03-31','2024-08-30','2025-04-30','2026-03-31','2026-11-04','2026-11-06','2026-11-20','2026-12-01','2026-12-24']].round(1).to_string())
rat=(gk/cc).dropna().loc['2008-08-29':]; print('GK/cc median %.2f, 1%%ile %.2f, min %.2f on %s; by yr'%(rat.median(),rat.quantile(.01),rat.min(),rat.idxmin().date()), rat.groupby(rat.index.year).median().round(2).to_dict())
for d in ['2025-04-03','2025-04-04','2025-04-09','2026-11-05','2026-11-20','2026-11-23']: print(d,'gap %.2f%% intraday %.2f%% total %.2f%%'%(on[d]*100,intr[d]*100,r[d]*100), 'range %.2f%%'%(np.log(s.high[d]/s.low[d])*100))
# data sanity vs index
g=pd.read_parquet(DATA+'prices/GSPC.parquet').set_index('date'); g.index=pd.to_datetime(g.index); rg=np.log(g.close/g.close.shift()); print('GSPC same days', (rg.loc[['2026-11-05','2026-11-20','2026-11-23']]*100).round(2).tolist(),'GSPC 21d rv 2026-11-30 %.1f'%(rg.loc[:'2026-11-30'].tail(21).std()*252**.5*100))
