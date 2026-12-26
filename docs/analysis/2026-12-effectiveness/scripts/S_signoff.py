"""Skeptic, final sign-off: two late additions to the report that rested on R3 alone. Uses only S_recheck.py (my own code).

  1 size table USAGE.md:289-290 read literally (elevated 37.5%, extreme 75%) against constant size
  2 VIX minus realised volatility over the next 21 days (close to close), by label: mean, worst 5%, and mean of the worst 5%
Run: TURBULENCE_DATA_DIR=<R>/data python S_signoff.py
"""
from S_recheck import *

if __name__ == '__main__':
    d = frame(); P = ('2025-26', '2009-24')
    print('1 LITERAL READING, 37.5/75')
    for p in P:
        sl = slice(*S[p]); mk = (d.c / d.c.shift() - 1).loc[sl].values; n = len(mk); I = sboot(n, 20, 4000, 3)
        r, z = account(d, d.code.map({0: 1, 1: 1, 2: .375, 3: .75})); r, z = r.loc[sl].values, z.loc[sl].values; con = lambda j: mk[j] * z[j].mean(-1, keepdims=True); al = np.arange(n)
        for nm, f, k in (('return', lambda x: 25200 * x.mean(-1), '+.1f'), ('Sharpe', lambda x: x.mean(-1) / x.std(-1) * 252**.5, '+.2f'), ('volatility', lambda x: 100 * x.std(-1) * 252**.5, '+.1f')):
            print(f'  {p} {nm} gap {f(r) - f(con(al)):{k}} {ci(f(r[I]) - f(con(I)), k)}')
    print('2 VIX MINUS LATER VOLATILITY, points'); rv = 100 * (252 * (np.log(d.c / d.c.shift())**2).rolling(21).mean().shift(-21))**.5; d['gap'] = d.vix - rv
    for p in P:
        x = d.loc[slice(*S[p]), ['gap', 'code']].dropna(); g, c = x.gap.values, x.code.values; I = sboot(len(x), 42, 4000, 5)
        for k, nm in enumerate(('low', 'normal', 'elevated', 'extreme')):
            on = c == k; b = np.where(on[I], g[I], 0).sum(1) / np.maximum(on[I].sum(1), 1); b = b[on[I].sum(1) > 0]; q = np.quantile(g[on], .05)
            print(f'  {p} {nm:8s} n={on.sum():4d} mean {g[on].mean():+.1f} {ci(b, "+.1f")}  5th percentile {q:+.1f}  mean of worst 5% {g[on][g[on] <= q].mean():+.1f}  below zero {100 * (g[on] < 0).mean():.0f}%')
