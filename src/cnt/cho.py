"""M4 competitor L4a: Cho et al. 2019 (CVIU; arXiv 1710.00983) joint re-ID and camera-network topology inference, on our
front end (GT tracklets, cnt.reid OSNet features, cnt.nodes zones). Register: reports/M4_parameter_register.csv (C01-C16).

    python -P -m cnt.cho --selftest
sim(X)                 S = exp(-||f_a - f_b||_2) on the L2-normalised tracklet features (Eq.5; one feature per tracklet)
correspondences(...)   per exiting tracklet a and target camera B: the b in B with the highest S among those with
                       dt = b.start - a.end inside the window of (A, B) and b starting after a starts (Eq.4 argmax);
                       kept if S > theta_sim (Sec.III-A/B1). No one-to-one step (the paper states none).
fit_gauss(dt, bin_s)   histogram of dt (bin_s wide) normalised by the count (Sec.III-B1); single Gaussian fitted by least
                       squares to the bin masses; E = 1 - R^2 clipped to [0, 1] -> (mu, sigma, E)
conf = exp(-sigma / sigma_unit_s) * (1 - E)  (Eq.6; the paper gives no unit for sigma)
infer(hists, feats, fps, cfg)
    camera level, iterated (Algorithm 1): windows start at [-T, T] for every ordered camera pair; a pair with
    >= n_min correspondences and conf > theta_conf is a link (Eq.7); its next window is centred on mu with width
    (T_U - T_L) / (1 - E), T_L/T_U = the central R% of the fitted Gaussian (Eq.9-10). Per pair (ours, see infer):
    narrowing stops when no window bound moves by more than bin_s, after max_iter, or when the narrowed window loses
    the link, in which case the pair keeps its last linked state.
    zone level (Eq.8): the correspondences of each linked camera pair, split by (exit zone of a, entry zone of b);
    a zone pair with >= n_min of them and conf > theta_conf is a zone link with window [T_L, T_U] (Sec.III-D gating).
Window edges (WindowEdge) plug into cnt.assoc.gate: score 1 inside [T_L, T_U], 0 outside; association multiplies the
gate by S (the paper ranks by appearance inside the window; no time prior is combined).
"""
import sys

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from scipy.stats import norm


def sim(X):
    return np.exp(-np.sqrt(np.maximum(0.0, 2.0 - 2.0 * (X @ X.T))))


class WindowEdge:
    """Hard window [lo, hi] (s) for cnt.assoc.gate; p unused (no Aff_st weights in Cho)."""
    def __init__(self, lo, hi, p=1.0):
        self.lo, self.hi, self.p = float(lo), float(hi), p
        self.signed = self.lo <= 0

    def score(self, gap_s):
        g = np.asarray(gap_s, dtype=float)
        return ((g >= self.lo) & (g <= self.hi) & ((g > 0) | self.signed)).astype(float)


def correspondences(t, S, fps, theta_sim, win):
    """t: tracklets of one scene (cam, f_start, f_end, n_end, n_start) in the row order of S; win {(A, B): (lo, hi) s}."""
    cam, fs, fe = t.cam.to_numpy(), t.f_start.to_numpy(), t.f_end.to_numpy()
    out = []
    for (A, B), (lo, hi) in win.items():
        ia, ib = np.flatnonzero(cam == A), np.flatnonzero(cam == B)
        if not len(ia) or not len(ib):
            continue
        dt = (fs[ib][None, :] - fe[ia][:, None]) / fps
        ok = (dt >= lo) & (dt <= hi) & (fs[ib][None, :] > fs[ia][:, None])
        s = np.where(ok, S[np.ix_(ia, ib)], -1.0)
        j = s.argmax(1)
        best = s[np.arange(len(ia)), j]
        k = best > theta_sim
        out.append(pd.DataFrame({'A': A, 'B': B, 'za': t.n_end.to_numpy()[ia[k]], 'zb': t.n_start.to_numpy()[ib[j[k]]],
                                 'dt': dt[np.arange(len(ia)), j][k], 's': best[k]}))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=['A', 'B', 'za', 'zb', 'dt', 's'])


def fit_gauss(dt, bin_s):
    dt = np.asarray(dt, dtype=float)
    lo = np.floor(dt.min() / bin_s) * bin_s
    edges = lo + bin_s * np.arange(int(np.floor((dt.max() - lo) / bin_s)) + 2)
    y = np.histogram(dt, edges)[0] / len(dt)
    mass = lambda _, mu, sd: np.diff(norm.cdf(edges, mu, sd))  # noqa: E731
    p0 = (dt.mean(), max(dt.std(), bin_s / 2))
    try:
        (mu, sd), _ = curve_fit(mass, None, y, p0=p0, bounds=([-np.inf, 1e-3], [np.inf, np.inf]))
    except RuntimeError:   # no convergence: moment estimate (shortcut: rare; a better optimiser if it shows up often)
        mu, sd = p0
    res, tot = ((y - mass(None, mu, sd)) ** 2).sum(), ((y - y.mean()) ** 2).sum()
    r2 = 1 - res / tot if tot > 0 else float(res < 1e-12)
    return float(mu), float(sd), float(np.clip(1 - r2, 0, 1))


def link_stats(dt, cfg):
    """-> dict(n, mu, sigma, E, conf, lo, hi, link) for one camera / zone pair."""
    n = len(dt)
    if n < cfg['n_min']:
        return {'n': n, 'link': False}
    mu, sd, E = fit_gauss(dt, cfg['bin_s'])
    conf = np.exp(-sd / cfg['sigma_unit_s']) * (1 - E)
    z = norm.ppf(0.5 + cfg['R'] / 200)
    return {'n': n, 'mu': mu, 'sigma': sd, 'E': E, 'conf': float(conf), 'lo': mu - z * sd, 'hi': mu + z * sd,
            'link': bool(conf > cfg['theta_conf'])}


def infer(hists, feats, fps, cfg):
    """hists: node-labelled tracklets of the history scenes (already restricted to one camera set); feats: matching
    feature tables. -> (camera links {(A, B): stats}, zone edges {(za, zb): WindowEdge}, per-iteration log)."""
    Ss = [sim(f.loc[h.tracklet_id].to_numpy()) for h, f in zip(hists, feats)]
    cams = sorted(set().union(*[set(h.cam) for h in hists]))
    T = cfg['T_s']
    # a pair's correspondences depend only on its own window, so pairs iterate independently: an unlinked pair stays
    # at [-T, T] (fixed point); a linked pair narrows until its window moves <= bin_s, and keeps its last linked state
    # if narrowing loses the link (ours: the literal loop then cycles, link -> narrow -> lost -> [-T, T] -> link)
    active = {(a, b): (-T, T) for a in cams for b in cams if a != b}
    links, kept, log = {}, {}, []
    for it in range(cfg['max_iter']):
        if not active:
            break
        corr = pd.concat([correspondences(h, S, fps, cfg['theta_sim'], active) for h, S in zip(hists, Ss)], ignore_index=True)
        by = dict(list(corr.groupby(['A', 'B'])))
        nxt = {}
        for k, w0 in active.items():
            g = by.get(k, corr.iloc[:0])
            v = {**link_stats(g.dt.to_numpy(), cfg), 'window': w0, 'iter': it}
            if not v['link']:
                continue   # never linked, or narrowing lost the link: the previous linked state (if any) stays
            links[k], kept[k] = v, g
            w = (v['hi'] - v['lo']) / (1 - v['E']) if v['E'] < 1 else 2 * T
            w1 = (v['mu'] - w / 2, v['mu'] + w / 2)
            if max(abs(w1[0] - w0[0]), abs(w1[1] - w0[1])) > cfg['bin_s']:
                nxt[k] = w1
        log.append({'iter': it, 'n_active': len(active), 'n_corr': len(corr), 'n_links': len(links)})
        active = nxt
    corr = pd.concat(kept.values(), ignore_index=True) if kept else pd.DataFrame(columns=['A', 'B', 'za', 'zb', 'dt'])
    zones = {}
    for (za, zb), g in corr.groupby(['za', 'zb']):
        v = link_stats(g.dt.to_numpy(), cfg)
        if v['link']:
            zones[(za, zb)] = WindowEdge(v['lo'], v['hi'])
    return links, zones, log


def selftest():
    rng = np.random.default_rng(0)
    # identical tracklet features -> S = 1; orthogonal -> exp(-sqrt 2)
    X = np.array([[1.0, 0], [1, 0], [0, 1]])
    S = sim(X)
    assert abs(S[0, 1] - 1) < 1e-12 and abs(S[0, 2] - np.exp(-np.sqrt(2))) < 1e-12
    # Gaussian fit recovers mu/sigma; a two-cluster histogram fits worse (larger E)
    d1 = rng.normal(20, 3, 2000)
    mu, sd, E = fit_gauss(d1, 1.0)
    assert abs(mu - 20) < 0.3 and abs(sd - 3) < 0.3 and E < 0.1, (mu, sd, E)
    E2 = fit_gauss(np.r_[rng.normal(5, 1, 500), rng.normal(40, 1, 500)], 1.0)[2]
    assert E2 > 0.5, E2
    cfg = {'n_min': 3, 'bin_s': 1.0, 'sigma_unit_s': 60.0, 'R': 95, 'theta_conf': 0.4, 'theta_sim': 0.7, 'T_s': 600.0,
           'max_iter': 10}
    v = link_stats(d1, cfg)
    assert v['link'] and abs(v['conf'] - np.exp(-sd / 60) * (1 - E)) < 1e-12 and abs(v['hi'] - (mu + 1.959964 * sd)) < 1e-3
    assert not link_stats([1.0, 2.0], cfg)['link'] and not link_stats(d1, {**cfg, 'sigma_unit_s': 1.0})['link']
    # one scene: 40 people walk c01 (exit zone c01#0) -> c02 (entry c02#1) in 10 +- 1 s; distractors in c03
    rows, f = [], []
    for i in range(40):
        t0 = 100 * i
        g = 10 + rng.normal(0, 1)
        rows += [('a%d' % i, 'c01', t0, t0 + 50, 'c01#1', 'c01#0'), ('b%d' % i, 'c02', t0 + 50 + int(g * 10), t0 + 200, 'c02#1', 'c02#0'),
                 ('x%d' % i, 'c03', t0 + 60, t0 + 90, 'c03#0', 'c03#0')]
        e = rng.normal(size=8); e /= np.linalg.norm(e)
        o = rng.normal(size=8); o /= np.linalg.norm(o)
        f += [e, e, o]
    t = pd.DataFrame(rows, columns=['tracklet_id', 'cam', 'f_start', 'f_end', 'n_start', 'n_end'])
    feat = pd.DataFrame(np.array(f), index=t.tracklet_id)
    links, zones, log = infer([t], [feat], 10, cfg)
    assert set(links) == {('c01', 'c02')}, links
    assert set(zones) == {('c01#0', 'c02#1')} and 6 < zones[('c01#0', 'c02#1')].lo < 10 < zones[('c01#0', 'c02#1')].hi < 14
    assert log[-1]['n_links'] == 1 and len(log) >= 2 and log[1]['n_active'] == 1   # only the linked pair narrows on
    assert links[('c01', 'c02')]['window'] != (-600.0, 600.0)
    c = correspondences(t, sim(feat.loc[t.tracklet_id].to_numpy()), 10, 0.7, {('c01', 'c02'): (0.0, 5.0)})
    assert len(c) == 0   # every true match is ~10 s away; nothing else looks alike
    w = WindowEdge(-2, 3)
    assert w.signed and w.score([-3, -2, 0, 3, 3.5]).tolist() == [0, 1, 1, 1, 0]
    assert WindowEdge(1, 3).score([0, 2]).tolist() == [0, 1]
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
