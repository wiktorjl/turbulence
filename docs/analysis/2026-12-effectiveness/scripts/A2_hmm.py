"""A2: is fit_gaussian_hmm 'filtered'? does the state sort work? what do hmmlearn's default priors do to unscaled returns?"""
import os, warnings, logging; warnings.filterwarnings('ignore'); logging.getLogger('hmmlearn').setLevel(logging.CRITICAL)
import numpy as np, pandas as pd, hmmlearn
from hmmlearn import hmm
from scipy.special import logsumexp
from scipy.stats import multivariate_normal as mvn
from turbulence.tier2 import fit_gaussian_hmm, fit_hamilton_regime_switching
D = os.environ['TURBULENCE_DATA_DIR']; c = pd.read_parquet(f'{D}/signal_canonical.parquet')
r = np.log(c.close).diff(); g = (c.high-c.low)/c.close; z = pd.concat([r.rename('r'), g.rename('g')], axis=1).dropna()
print('hmmlearn', hmmlearn.__version__)
def forward(m, X):
    b = np.column_stack([mvn(m.means_[k], m.covars_[k]).logpdf(X) for k in range(m.n_components)])
    a = np.log(m.startprob_+1e-300)+b[0]; out = [a-logsumexp(a)]
    lt = np.log(m.transmat_+1e-300)
    for t in range(1, len(X)):
        a = logsumexp(out[-1][:, None]+lt, axis=0)+b[t]; out.append(a-logsumexp(a))
    return np.exp(np.array(out))
print('\n1. fit_gaussian_hmm output vs a forward-only recursion with the same fitted parameters')
for lab, w in (('2018-2021', z.loc['2018':'2021']), ('last 1000 days', z.iloc[-1000:]), ('all', z)):
    m, p = fit_gaussian_hmm(w.r, w.g); f = forward(m, w.values); d = np.abs(p.values[:, 1]-f[:, 1])
    k = len(w)//2; cut = m.score_samples(w.values[:k])[1][-1, 1]
    print(f'  {lab:15s} n={len(w)} mean|diff|={d.mean():.3f} max|diff|={d.max():.3f} most-likely state differs on {np.mean((p.values[:,1]>.5)!=(f[:,1]>.5)):.1%} of days; '
          f'last row diff={d[-1]:.1e}; row {k}: returned {p.values[k-1,1]:.3f}, data cut there {cut:.3f}, forward {f[k-1,1]:.3f}')
print('\n2. state sort: same posteriors, permuted, as the unsorted model?')
w = z.iloc[-1000:]
for s in range(6):
    u = hmm.GaussianHMM(2, covariance_type='full', n_iter=100, random_state=s).fit(w.values); up = u.score_samples(w.values)[1]
    m, p = fit_gaussian_hmm(w.r, w.g, random_state=s); o = np.argsort([np.linalg.det(x) for x in u.covars_])
    print(f'  seed {s}: order {o.tolist()} max|diff| {np.abs(up[:, o]-p.values).max():.1e}  loglik diff {abs(u.score(w.values)-m.score(w.values)):.1e}')
print('\n3. does "largest covariance determinant" mean "highest return volatility"? rolling 252-day fits, every 20 days; and raw vs percent units')
rows = []; err = ''
for i in range(700, len(z), 20):
    w = z.iloc[i-251:i+1]
    for n in (2, 3):
        try: m, p = fit_gaussian_hmm(w.r, w.g, n_states=n)
        except ValueError as e: rows.append(dict(n=n, failed=True)); err = str(e); continue
        sd = np.sqrt(m.covars_[:, 0, 0]); q = p.values
        rec = dict(n=n, failed=False, ordered_sd=bool((np.diff(sd) > 0).all()), ordered_range=bool((np.diff(m.means_[:, 1]) > 0).all()), conv=m.monitor_.converged)
        if n == 2:
            emp = [np.sqrt(np.average((w.r-np.average(w.r, weights=q[:, k]))**2, weights=q[:, k])) for k in (0, 1)]
            rec |= dict(infl_low=sd[0]/emp[0], infl_high=sd[1]/emp[1])
            try: _, p2 = fit_gaussian_hmm(w.r*100, w.g*100); rec |= dict(last_raw=q[-1, 1], last_pct=p2.values[-1, 1])
            except ValueError: pass
        rows.append(rec)
R = pd.DataFrame(rows)
for n in (2, 3):
    x = R[R.n == n]; bad = x.failed.mean(); k = len(x); x = x[~x.failed].astype({'ordered_sd': bool, 'ordered_range': bool, 'conv': bool})
    print(f'  {n} states, {k} windows: raised ValueError {bad:.0%}; of the rest: return sd in sorted order {x.ordered_sd.mean():.0%}; mean range in sorted order {x.ordered_range.mean():.0%}; converged {x.conv.mean():.0%}')
x = R[(R.n == 2) & ~R.failed].dropna(subset=['last_pct']); print('  error text:', err)
print(f'  fitted/actual return sd inside each state, median: low-vol {x.infl_low.median():.2f}, high-vol {x.infl_high.median():.2f}')
print(f'  today\'s high-vol state differs between decimal and percent units in {((x.last_raw>.5)!=(x.last_pct>.5)).mean():.0%} of fits (mean |prob diff| {(x.last_raw-x.last_pct).abs().mean():.2f})')
print('   cause: hmmlearn covars_prior=1e-2 is added to every cell of a sum of squared daily returns (252 x 1e-4 = 0.025); same windows, every 60 days, 3 states')
for cp in (1e-2, 1e-8):
    bad, ratio, rho = 0, [], []
    for i in range(700, len(z), 60):
        w = z.iloc[i-251:i+1].values; h = hmm.GaussianHMM(3, covariance_type='full', n_iter=100, random_state=42, covars_prior=cp)
        try: h.fit(w); h.covars_ = h.covars_; q = h.score_samples(w)[1]
        except ValueError: bad += 1; continue
        sd = np.sqrt(h.covars_[:, 0, 0]); ratio += [sd[k]/np.sqrt(np.average((w[:,0]-np.average(w[:,0], weights=q[:,k]))**2, weights=q[:,k])) for k in range(3)]
        rho += [h.covars_[k, 0, 1]/np.sqrt(h.covars_[k, 0, 0]*h.covars_[k, 1, 1]) for k in range(3)]
    print(f'   covars_prior={cp:g}: ValueError in {bad} of {len(range(700, len(z), 60))}; median fitted/actual sd {np.median(ratio):.2f}; median fitted return-range correlation {np.median(rho):.2f}')
print('\n4. Hamilton: regimes are not sorted. Share of rolling fits where regime_0 is the lower-variance one')
low0 = []
for i in range(700, len(z), 100):
    res, _ = fit_hamilton_regime_switching(z.r.iloc[i-251:i+1]); s = [res.params[f'sigma2[{k}]'] for k in (0, 1)]; low0.append(s[0] < s[1])
print(f'  {np.mean(low0):.0%} of {len(low0)} fits')
