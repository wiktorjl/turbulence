"""A1 simulations where the truth is known: rank forgetting, one-day Mahalanobis noise, 252-obs GJR-GARCH, detection delay.
Usage: python A1_sims.py <signal_canonical.parquet>"""
import sys, warnings, logging
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from arch import arch_model
from hmmlearn.hmm import GaussianHMM
warnings.filterwarnings('ignore'); logging.disable(logging.WARNING)
rank = lambda x, w=252: pd.Series(x).rolling(w).apply(lambda a: (a < a[-1]).mean(), raw=True).values
ewm = lambda x, hl: pd.Series(x).ewm(halflife=hl).mean().values

def garch_true(p, z):
    mu, om, al, ga, be, nu = p; T = len(z); s2 = np.empty(T); r = np.empty(T); s2[0] = om / (1 - al - ga / 2 - be)
    for t in range(T):
        if t: e = r[t - 1] - mu; s2[t] = om + (al + ga * (e < 0)) * e * e + be * s2[t - 1]
        r[t] = mu + np.sqrt(s2[t]) * z[t]
    return r, np.sqrt(s2)
def filt(p, r):
    mu, om, al, ga, be = p[:5]; s2 = np.var(r)
    for t in range(1, len(r)): e = r[t - 1] - mu; s2 = om + (al + ga * (e < 0)) * e * e + be * s2
    return np.sqrt(s2)
def garch_job(a):
    p, seeds = a; out = []
    for sd in seeds:
        g = np.random.default_rng(sd); nu = p[5]; z = g.standard_t(nu, 2000) * np.sqrt((nu - 2) / nu); r, s = garch_true(p, z)
        for N in (252, 1000):
            w = r[-N:]
            try:
                f = arch_model(w, p=1, o=1, q=1, dist='t').fit(disp='off', show_warning=False); q = f.params
                per = q['alpha[1]'] + q['gamma[1]'] / 2 + q['beta[1]']; sT = f.conditional_volatility[-1]
            except Exception: per = sT = np.nan; q = {'gamma[1]': np.nan, 'alpha[1]': np.nan, 'nu': np.nan, 'beta[1]': np.nan}
            lam = .94 ** np.arange(N - 1)[::-1]; ew = np.sqrt((lam * w[:-1]**2).sum() / lam.sum())
            out.append((N, per, q['alpha[1]'], q['gamma[1]'], q['beta[1]'], q['nu'], np.log(sT / s[-1]), np.log(ew / s[-1]), np.log(filt(p, w) / s[-1])))
    return out

def hmm_fit(x):
    m = GaussianHMM(2, covariance_type='diag', n_iter=100, random_state=0).fit(x[:, None]); o = np.argsort(m.means_[:, 0])
    return m.means_[o, 0], np.sqrt(np.array(m.covars_).reshape(2, -1)[:, 0])[o], m.transmat_[o][:, o]
def hmm_filter(x, par):
    mu, sd, A = par; p = np.array([.5, .5]); out = np.empty(len(x))
    for t, v in enumerate(x): p = (p @ A) * np.exp(-.5 * ((v - mu) / sd)**2) / sd; p /= p.sum(); out[t] = p[1]
    return out
def world(kind, seed, T=5000):
    g = np.random.default_rng(seed); st = np.zeros(T, int)
    if kind in ('switch', 'drift'):
        for t in range(1, T): st[t] = (g.random() < 1 / 250) if st[t - 1] == 0 else (g.random() > 1 / 40)
        h = np.zeros(T); 
        for t in range(1, T): h[t] = .95 * h[t - 1] + g.normal(0, .15 * np.sqrt(1 - .95**2))     # mild drift inside states, so the HMM is not exactly right
        if kind == 'drift':                                  # slow baseline drift: the case that favours ranking against the last year
            ph = .5 ** (1 / 500); b = np.zeros(T)
            for t in range(1, T): b[t] = ph * b[t - 1] + g.normal(0, .35 * np.sqrt(1 - ph**2))
            h = h + b
        s2 = np.exp(2 * (np.log(1 + st) + h))
    else:
        ph = .5 ** (1 / 30); h = np.zeros(T)
        for t in range(1, T): h[t] = ph * h[t - 1] + g.normal(0, .40 * np.sqrt(1 - ph**2))
        s2 = np.exp(2 * h); st = (h > np.quantile(h, .85)).astype(int)
    gk = s2 * g.gamma(3.7, 1 / 3.7, T)                       # GK daily variance: unbiased, efficiency 7.4 vs squared return
    kl = s2 * g.chisquare(5, T) / 5
    kl = kl / pd.Series(kl).rolling(252).mean().values      # Mahalanobis is relative to its own trailing covariance
    return st, gk, kl
def persist(flag, k):
    c = 0; run = 0; o = np.zeros(len(flag), int)
    for i, f in enumerate(flag):
        run = run + 1 if f != c else 0
        if run >= k: c = f; run = 0
        o[i] = c
    return o
def hyst(sc, up, dn):
    c = 0; o = np.zeros(len(sc), int)
    for i, v in enumerate(sc): c = 1 if v >= up else (0 if v < dn else c); o[i] = c
    return o
def scores(gk, kl):
    lg = np.log(gk); par = hmm_fit(lg[:1000]); llr = lambda x: -.5 * ((x - par[0][1]) / par[1][1])**2 - np.log(par[1][1]) + .5 * ((x - par[0][0]) / par[1][0])**2 + np.log(par[1][0])
    cu = np.zeros(len(lg)); L = llr(lg)
    for t in range(1, len(lg)): cu[t] = min(max(0, cu[t - 1] + L[t]), 60)      # capped so the alarm can also end
    r30 = rank(pd.Series(gk).rolling(30).mean().values); rg = rank(ewm(gk, 11)); rv = rank(ewm(gk, 5)); rk = rank(kl)
    comp = (.20 * r30 + .15 * rg + .25 * rv + .25 * rk) / .85
    pp = hmm_filter(lg, par); return {'rank252(GK30)': r30, 'composite analogue': comp, 'same, KL avg 10d': (.20 * r30 + .15 * rg + .25 * rv + .25 * rank(pd.Series(kl).rolling(10).mean().values)) / .85,
        'EWMA level (hl 5d)': np.log(ewm(gk, 5)), 'EWMA minus 252d mean log': np.log(ewm(gk, 5)) - pd.Series(lg).rolling(252).mean().values, 'EWMA minus 1000d mean log': np.log(ewm(gk, 5)) - pd.Series(lg).rolling(1000).mean().values, 'HMM filtered prob': np.log(pp / (1 - pp + 1e-300) + 1e-300), 'CUSUM (capped)': cu}
def det_job(a): kind, sd = a; st, gk, kl = world(kind, sd); s = scores(gk, kl); return kind, sd, st, s
def metrics(fl, st, lo):
    on = [t for t in range(lo + 1, len(st)) if st[t] == 1 and st[t - 1] == 0]; d = []; miss = 0
    for t in on:
        e = t
        while e < len(st) and st[e] == 1: e += 1
        if e - t < 10: continue                              # ignore episodes shorter than two weeks
        h = np.flatnonzero(fl[t:e]); d.append(h[0] if len(h) else np.nan); miss += len(h) == 0
    f, s = fl[lo:], st[lo:]; return d, miss, f[s == 1].mean(), f[s == 0].mean(), (np.diff(f) != 0).sum() / (len(f) / 252)

if __name__ == '__main__':
    D = pd.read_parquet(sys.argv[1]); lr = 100 * np.log(D.close / D.close.shift(1)).dropna(); ex = ProcessPoolExecutor(3)
    print('=== A permanent doubling of volatility: what the rank components say afterwards')
    s = np.array([0, 21, 63, 126, 189, 252]); th = (252 - s) / 252 + .5 * s / 252
    print('  days since step      ', s); print('  E[rank], theory      ', th.round(3)); g = np.random.default_rng(0); acc = []
    for _ in range(200): v = np.r_[np.ones(300), 2 * np.ones(400)]; x = v * np.exp(g.normal(0, .15, 700)); acc.append(rank(x)[300 + s])
    print('  E[rank], simulated   ', np.mean(acc, 0).round(3)); print('  0.85*rank (contango) ', (.85 * th).round(3), '-> below 0.75 after', int(np.ceil((1 - .75 / .85) * 504)), 'd; below 0.50 after', int(np.ceil((1 - .5 / .85) * 504)), 'd')
    print('=== B one-day Mahalanobis distance as a state detector (n=5 assets, AUC of turbulent vs calm day)')
    M = 200000; a0 = lambda k, nu: (g.chisquare(5, (M, k)) / 5 * (nu / g.chisquare(nu, (M, k)) * (nu - 2) / nu if nu else 1)).mean(1)
    from scipy.stats import rankdata
    auc = lambda c, t: (rankdata(np.r_[c, t])[len(c):].mean() - (len(t) + 1) / 2) / len(c)
    for nu in (0, 5):
        for v in (1.25, 1.5, 2.0): print(f"  tails={'normal' if not nu else 't5'} vol x{v}: " + ', '.join(f'{k}d mean AUC {auc(a0(k, nu), v**2 * a0(k, nu)):.2f}' for k in (1, 5, 10, 21)))
    print('  sd of a uniform rank .2887; x .25 weight = %.3f of score per day; day-to-day sd if iid %.3f' % (.25 * .2887, .25 * .2887 * 2**.5))
    print('=== C GJR-GARCH(1,1)-t on 252 observations')
    f = arch_model(lr, p=1, o=1, q=1, dist='t').fit(disp='off'); p = f.params.values; per = p[2] + p[3] / 2 + p[4]
    print('  full-sample SPY fit n=%d:' % len(lr), f.params.round(4).to_dict(), 'persistence %.4f half-life %.0fd' % (per, np.log(.5) / np.log(per)))
    p = p.copy();
    if per > .985: p[4] -= per - .985; print('  persistence capped at .985 for simulation')
    tp = p[2] + p[3] / 2 + p[4]; R = [x for o in ex.map(garch_job, [(p, range(i * 50, i * 50 + 50)) for i in range(12)]) for x in o]
    R = pd.DataFrame(R, columns=['N', 'persistence', 'alpha', 'gamma', 'beta', 'nu', 'err_garch', 'err_ewma', 'err_trueparam']); print(f'  true persistence {tp:.3f}, half-life {np.log(.5) / np.log(tp):.0f}d, gamma {p[3]:.3f}, beta {p[4]:.3f}; {len(R) // 2} paths')
    for N, q in R.groupby('N'):
        hl = np.log(.5) / np.log(q.persistence.clip(upper=.99999)); rm = lambda c: np.sqrt((q[c]**2).mean())
        print(f'  N={N}: persistence 5/50/95 {q.persistence.quantile([.05, .5, .95]).round(3).tolist()} half-life {hl.quantile([.05, .5, .95]).round(0).tolist()}d; gamma {q.gamma.quantile([.05, .5, .95]).round(3).tolist()}; share alpha<1e-4 {(q.alpha < 1e-4).mean():.2f}; share beta<.5 {(q.beta < .5).mean():.2f}; '
              f'RMSE log sigma_T: fitted {rm("err_garch"):.3f}, EWMA.94 {rm("err_ewma"):.3f}, true params {rm("err_trueparam"):.3f}; failures {q.err_garch.isna().sum()}')
    fs = (f.conditional_volatility / 100).reindex(D.index); q = np.log(D.garch_vol / fs).loc['2008-08-29':].dropna(); print('  canonical rolling fit vs full-sample fit: sd log ratio %.3f, share |diff|>25%% %.3f, corr of logs %.3f; max garch_vol %.4f/day on %s' % (q.std(), (q.abs() > .223).mean(), np.log(D.garch_vol).corr(np.log(fs)), D.garch_vol.max(), D.garch_vol.idxmax().date()))
    ew = np.sqrt(((lr / 100)**2).ewm(alpha=.06).mean()).shift(1).reindex(D.index); print('  spearman: GARCH pct vs EWMA(.94) pct %.3f' % D.garch_vol_percentile.corr(pd.Series(rank(ew.values), index=D.index), 'spearman'))
    print('=== D detection: thresholds set so every rule flags 10% of truly calm days (in-sample per path pool), 40 paths x 5000d'); lo = 1300
    J = list(ex.map(det_job, [(k, 1000 + i) for k in ('switch', 'smooth', 'drift') for i in range(40)]))
    for kind in ('switch', 'smooth', 'drift'):
        JJ = [j for j in J if j[0] == kind]; print(f"  world={kind}: turbulent share {np.mean([j[2][lo:].mean() for j in JJ]):.2f}")
        rows = []
        def ev(name, mk):
            res = [metrics(mk(j), j[2], lo) for j in JJ]; d = np.concatenate([r[0] for r in res]); return dict(rule=name, median_delay=np.nanmedian(np.where(np.isnan(d), 999, d)), missed=np.isnan(d).mean(), hit_days=np.mean([r[2] for r in res]), hit_se=np.std([r[2] for r in res]) / len(res)**.5, false_days=np.mean([r[3] for r in res]), switches_yr=np.mean([r[4] for r in res]), episodes=len(d))
        def calib(mkc, lo_, hi_):
            for _ in range(28):
                c = (lo_ + hi_) / 2; fa = ev('', mkc(c))['false_days']; lo_, hi_ = (c, hi_) if fa > .10 else (lo_, c)
            return (lo_ + hi_) / 2
        for k in JJ[0][3]:
            al = np.concatenate([j[3][k][lo:] for j in JJ]); rng = (np.nanmin(al), np.nanmax(al))
            for nm, fam in {'raw': lambda c: (lambda j: (j[3][k] >= c).astype(int)), '2-day filter': lambda c: (lambda j: persist((j[3][k] >= c).astype(int), 2)), '3-day filter': lambda c: (lambda j: persist((j[3][k] >= c).astype(int), 3)),
                            'hysteresis': lambda c: (lambda j: hyst(j[3][k], c, c - .5 * np.nanstd(al)))}.items():
                if k != 'composite analogue' and nm in ('2-day filter', '3-day filter', 'hysteresis') and not (k in ('HMM filtered prob', 'EWMA level (hl 5d)') and nm == 'hysteresis'): continue
                c = calib(fam, *rng); rows.append(ev(f'{k} / {nm}', fam(c)))
        print(pd.DataFrame(rows).round(3).to_string(index=False))
