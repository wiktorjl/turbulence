import sys, tempfile, yfinance as yf
yf.set_tz_cache_location(tempfile.mkdtemp())
from turbulence.data_fetcher import DataFetcher
t = sys.argv[1]
n = DataFetcher().fetch_and_store(t, '2006-01-01', '2026-12-26')
from turbulence import storage
d = storage.load_prices(t)
print(f"{t:8s} rows={n:5d}", (d.date.min().date(), d.date.max().date(), int(d[['open','high','low','close']].isna().sum().sum())) if n else 'EMPTY')
