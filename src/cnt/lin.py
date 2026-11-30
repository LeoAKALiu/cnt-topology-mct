"""M4 competitor L4b: Lin, Lockyer & Zhang 2024 (arXiv 2405.11345 v3) self-supervised camera link model (CLM), on our
front end (GT tracklets, cnt.reid OSNet features, cnt.nodes zones). Register: reports/M4_parameter_register.csv (L01-).

    python -P -m cnt.lin --selftest
high_conf(t, fps, cfg)   high-confidence tracklets: duration >= dur_min_s and entry->exit displacement (normalised image
                         coordinates) >= disp_min (Sec.3.4.2: "exceeding pre-defined thresholds for distance and
                         duration"; values not given)
greedy(D, thr)           greedy 1:1 matching on cosine distance, smallest first, distance < thr (Sec.3.5)
infer(hists, feats, fps, cfg, pairs)
    for each adjacent ordered camera pair (A, B) in pairs (the paper is given the adjacency) and each candidate zone pair
    (exit zone of a in A, entry zone of b in B): pre-match the high-confidence tracklets of that zone pair without
    spatio-temporal constraints, per history scene (Sec.3.4.2); score = -alpha * mean cosine distance + beta * N_pair
    - gamma * Var(T_tran) (Eq.4; Var in var_unit_s^2, the paper gives no unit); the highest-scoring zone pair is
    the pair's link (one per direction). T_tran = entry of b - exit of a, negatives dropped, Gaussian KDE (bandwidth
    kde_bw_s) -> KdeEdge (Sec.3.4.3). A zone pair needs >= n_min positive T_tran to be scored (ours).
KdeEdge.score(gap)       KDE density (1/s) where it is >= rho and gap > 0, else 0 = the Table 2 conflict mask and the
                         KDE term of Eq.7 in one; association uses cos + eps * density on the unmasked pairs (Eq.7 with
                         cost = 1 - score; the paper prints eps = -0.5, which would penalise likely times: sign taken
                         as the text describes, "a higher KDE score indicates a more likely transition").
"""
import sys

import numpy as np
import pandas as pd


class KdeEdge:
    def __init__(self, dt, bw, rho, p=1.0):
        self.dt, self.bw, self.rho, self.p = np.asarray(dt, dtype=float), float(bw), float(rho), p
        self.signed = False

    def density(self, gap_s):
        g = np.asarray(gap_s, dtype=float)
        z = (g[..., None] - self.dt) / self.bw
        return np.exp(-0.5 * z * z).sum(-1) / (len(self.dt) * self.bw * np.sqrt(2 * np.pi))

    def score(self, gap_s):
        g = np.asarray(gap_s, dtype=float)
        d = self.density(g)
        return np.where((d >= self.rho) & (g > 0), d, 0.0)


def high_conf(t, fps, cfg):
    disp = np.hypot(t.exit_xn - t.entry_xn, t.exit_yn - t.entry_yn)
    return ((t.f_end - t.f_start) / fps >= cfg['dur_min_s']).to_numpy() & (disp >= cfg['disp_min']).to_numpy()


def greedy(D, thr):
    i, j = np.unravel_index(np.argsort(D, axis=None, kind='stable'), D.shape)
    ok = D[i, j] < thr
    ur, uc, out = set(), set(), []
    for a, b in zip(i[ok], j[ok]):
        if a not in ur and b not in uc:
            ur.add(a); uc.add(b); out.append((a, b))
    return out


def prematch(hists, feats, fps, cfg, pairs):
    """-> DataFrame A, B, za, zb, dist, dt: the pre-matched high-confidence tracklet pairs of every candidate zone pair."""
    rows = []
    for h, f in zip(hists, feats):
        h = h[high_conf(h, fps, cfg)]
        X = f.loc[h.tracklet_id].to_numpy()
        D = 1 - X @ X.T
        cam, ze, zs = h.cam.to_numpy(), h.n_end.to_numpy(), h.n_start.to_numpy()
        fs, fe = h.f_start.to_numpy(), h.f_end.to_numpy()
        for A, B in pairs:
            ia, ib = np.flatnonzero(cam == A), np.flatnonzero(cam == B)
            for za in np.unique(ze[ia]):
                a = ia[ze[ia] == za]
                for zb in np.unique(zs[ib]):
                    b = ib[zs[ib] == zb]
                    for i, j in greedy(D[np.ix_(a, b)], cfg['pre_dist']):
                        rows.append((A, B, za, zb, D[a[i], b[j]], (fs[b[j]] - fe[a[i]]) / fps))
    return pd.DataFrame(rows, columns=['A', 'B', 'za', 'zb', 'dist', 'dt'])


def infer(hists, feats, fps, cfg, pairs):
    """-> (zone edges {(za, zb): KdeEdge}, per camera pair stats {(A, B): dict})."""
    m = prematch(hists, feats, fps, cfg, pairs)
    zones, links = {}, {}
    for (A, B), g in m.groupby(['A', 'B']):
        best = None
        for (za, zb), z in g.groupby(['za', 'zb']):
            pos = z.dt.to_numpy()[z.dt.to_numpy() > 0]
            if len(pos) < cfg['n_min']:
                continue
            s = (-cfg['alpha'] * z.dist.mean() + cfg['beta'] * len(z)
                 - cfg['gamma'] * z.dt.var(ddof=0) / cfg['var_unit_s'] ** 2)
            if best is None or s > best[0]:
                best = (s, za, zb, len(z), pos)
        if best is not None:
            s, za, zb, n, pos = best
            zones[(za, zb)] = KdeEdge(pos, cfg['kde_bw_s'], cfg['rho'])
            links[(A, B)] = {'zone_pair': f'{za}->{zb}', 'score': float(s), 'n_pair': int(n), 'n_pos': len(pos),
                             'dt_median': float(np.median(pos))}
    return zones, links


def selftest():
    rng = np.random.default_rng(0)
    assert greedy(np.array([[0.1, 0.2], [0.05, 0.9]]), 0.5) == [(1, 0), (0, 1)]
    assert greedy(np.array([[0.6]]), 0.5) == []
    e = KdeEdge([10.0, 10.0, 12.0], 1.0, 1e-3)
    d = e.density([10.0, 50.0])
    assert abs(d[0] - (2 / np.sqrt(2 * np.pi) + np.exp(-2) / np.sqrt(2 * np.pi)) / 3) < 1e-12 and d[1] < 1e-100
    assert e.score([10.0, 50.0, -0.5]).tolist() == [d[0], 0.0, 0.0]
    # 40 people c01 (exit c01#0) -> c02 (entry c02#1) after 10 +- 1 s; c01 also has a second exit c01#2 whose tracklets
    # look like nobody in c02 except by chance; short tracklets x are not high-confidence
    rows, f = [], []
    for i in range(40):
        t0 = 300 * i
        g = 10 + rng.normal(0, 1)
        rows += [('a%d' % i, 'c01', t0, t0 + 60, 0.1, 0.9, 'c01#1', 'c01#0'),
                 ('b%d' % i, 'c02', t0 + 60 + int(g * 10), t0 + 200, 0.2, 0.8, 'c02#1', 'c02#0'),
                 ('o%d' % i, 'c01', t0 + 100, t0 + 160, 0.1, 0.9, 'c01#1', 'c01#2'),
                 ('x%d' % i, 'c02', t0 + 5, t0 + 15, 0.5, 0.5, 'c02#1', 'c02#0')]
        e1 = rng.normal(size=8); e1 /= np.linalg.norm(e1)
        f += [e1, e1 + rng.normal(0, 0.05, 8)] + [rng.normal(size=8) for _ in range(2)]
    t = pd.DataFrame(rows, columns=['tracklet_id', 'cam', 'f_start', 'f_end', 'entry_xn', 'exit_xn', 'n_start', 'n_end'])
    t['entry_yn'] = t['exit_yn'] = 0.5
    F = np.array(f); F /= np.linalg.norm(F, axis=1, keepdims=True)
    feat = pd.DataFrame(F, index=t.tracklet_id)
    cfg = {'dur_min_s': 2.0, 'disp_min': 0.1, 'pre_dist': 0.3, 'alpha': 0.7, 'beta': 0.3, 'gamma': 0.1,
           'var_unit_s': 1.0, 'kde_bw_s': 1.0, 'rho': 1e-3, 'n_min': 3}
    assert not high_conf(t, 10, cfg)[3] and high_conf(t, 10, cfg)[:3].all()
    zones, links = infer([t], [feat], 10, cfg, [('c01', 'c02'), ('c02', 'c01')])
    assert set(zones) == {('c01#0', 'c02#1')} and set(links) == {('c01', 'c02')}, links
    assert links[('c01', 'c02')]['n_pair'] == 40 and 9 < links[('c01', 'c02')]['dt_median'] < 11
    z = zones[('c01#0', 'c02#1')]
    assert z.score([10.0])[0] > 0.1 and z.score([60.0])[0] == 0
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
