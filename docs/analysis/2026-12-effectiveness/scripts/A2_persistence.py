"""A2: what apply_persistence_filter really requires, by hand-built sequences and on the canonical signal."""
import os
import numpy as np, pandas as pd
from turbulence.composite import apply_persistence_filter
D = os.environ['TURBULENCE_DATA_DIR']
def documented(s, n=3):
    """README.md:30 / CLAUDE.md: a new regime counts only after n consecutive days in that same regime. NaN breaks a run."""
    out, cur, cand, run = [], (s.iloc[0] if pd.notna(s.iloc[0]) else None), None, 0
    for i, x in enumerate(s):
        if i == 0: out.append(cur); continue
        if pd.isna(x): cand, run = None, 0
        elif x == cur: cand, run = None, 0
        else:
            run = run + 1 if x == cand else 1; cand = x
            if run >= n: cur, cand, run = x, None, 0
        out.append(cur)
    return pd.Series(out, index=s.index, dtype=object)
def equivalent(s, n=3):
    """Hypothesis: code == 'after n-1 days in a row that differ from the current label (any labels), take the last one'."""
    out, cur, away = [], (s.iloc[0] if pd.notna(s.iloc[0]) else None), 0
    need_extra = 0  # a NaN sets the counter to 0 instead of 1, so one more day is needed
    for i, x in enumerate(s):
        if i == 0: out.append(cur); continue
        if pd.isna(x): away, need_extra = 0, 1
        elif x == cur: away, need_extra = 0, 0
        else:
            away += 1
            if away >= n - 1 + need_extra: cur, away, need_extra = x, 0, 0
        out.append(cur)
    return pd.Series(out, index=s.index, dtype=object)
if __name__ == '__main__':
    L, N, E, X, _ = 'low', 'normal', 'elevated', 'extreme', np.nan
    ab = {L:'L', N:'N', E:'E', X:'X'}
    show = lambda s: ' '.join(ab.get(v, '.') for v in s)
    cases = [('new regime holds', [N,N,E,E,E,E]), ('two-day blip', [N,N,E,E,N,N]), ('proposals differ', [N,N,E,X,N,N]),
             ('opposite sides', [N,N,E,L,N,N]), ('NaN before run', [N,N,_,E,E,E]), ('NaN inside run', [N,N,E,_,E,E]),
             ('NaN at start', [_,_,E,E,E,E]), ('first valid value', [X,L,L,L,L,L])]
    print('L low  N normal  E elevated  X extreme  . none'); print(f"{'case':20s}{'raw':14s}{'code':14s}documented")
    for nm, s in cases:
        s = pd.Series(s, dtype=object); print(f"{nm:20s}{show(s):14s}{show(apply_persistence_filter(s)):14s}{show(documented(s))}")
    print('\nmin_consecutive_days -> consecutive days actually needed')
    for n in (1,2,3,4,5):
        f = apply_persistence_filter(pd.Series([N]*3+[E]*8, dtype=object), n); print('  ', n, '->', int((f.iloc[3:]==N).sum())+1)
    c = pd.read_parquet(f'{D}/signal_canonical.parquet'); v = c.composite_score.notna()
    raw = c.regime_raw.astype(object).where(v, None); code = apply_persistence_filter(raw); doc = documented(raw)
    assert (code[v].fillna('-') == c.regime.astype(object)[v].fillna('-')).all(), 'canonical regime reproduced'
    assert (code.fillna('-') == equivalent(raw).fillna('-')).all(); print('\nequivalent rule reproduces the code on every canonical day')
    k = v & code.notna(); raw, code, doc = raw[k], code[k], doc[k]; n = len(code)
    ch = lambda s: int((s != s.shift()).sum() - 1)
    print(f'days {n}: code label != documented label on {(code!=doc).sum()} ({(code!=doc).mean():.1%}); code label != raw class on {(code!=raw).sum()} ({(code!=raw).mean():.1%}); documented != raw {(doc!=raw).mean():.1%}')
    print(f'transitions: raw {ch(raw)}, code {ch(code)}, documented {ch(doc)}')
    sw = np.flatnonzero((code != code.shift()).values)[1:]
    one = [i for i in sw if raw.iloc[i-1] != raw.iloc[i]]; three = [i for i in sw if (raw.iloc[max(0,i-2):i+1] == raw.iloc[i]).all()]
    side = [i for i in one if (list(ab).index(raw.iloc[i-1])-list(ab).index(code.iloc[i-1]))*(list(ab).index(raw.iloc[i])-list(ab).index(code.iloc[i-1])) < 0]
    print(f'code switches {len(sw)}: new label seen only 1 day {len(one)} ({len(one)/len(sw):.0%}), of which previous day pointed the other way {len(side)}; seen for 3+ days (documented rule met) {len(three)}')
    gone = [i for i in sw if i+1 < n and raw.iloc[i+1] != raw.iloc[i]]
    print(f'raw class already different the day after the switch: {len(gone)} of {len(sw)}')
    for nm, s in (('raw', raw), ('code', code), ('documented', doc)):
        r = (s != s.shift()).cumsum(); ln = s.groupby(r).size()
        print(f'  {nm:11s} median episode {ln.median():.0f}d, episodes of 1-2 days {(ln<=2).mean():.0%}; share of days ' + ' '.join(f'{x}={(s==x).mean():.1%}' for x in ab))
    hi = {E, X}; a = code.isin(hi); b = doc.isin(hi)
    print(f'elevated-or-extreme flag differs on {(a!=b).sum()} days ({(a!=b).mean():.1%}); extreme flag differs on {((code==X)!=(doc==X)).sum()}')
    print(pd.crosstab(code.rename('code'), doc.rename('documented')))
    y = pd.DataFrame(dict(score=c.composite_score.round(3), raw=raw, code=code, documented=doc)); print(y.loc['2026-12-08':].to_string())
    z = (code != doc).groupby(code.index.year).mean(); print('label difference by year:', ' '.join(f'{k}:{x:.0%}' for k, x in z.items()))
