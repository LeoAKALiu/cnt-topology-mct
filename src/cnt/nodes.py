"""A04: entry/exit nodes per camera (thesis §5.2.2(1); reports/T04_parameter_register_rebuilt.csv R01-R06).

    python -P -m cnt.nodes --selftest
endpoints(tr, gt)  -> tr + sx, sy, ex, ey: box centre of the first / last frame (R01: the thesis uses the box centre;
                      tracklets_gt.csv entry_/exit_ columns are foot points)
fit(trs)           -> {cam: GaussianMixture}: one GMM per camera over start AND end points pooled (R01), full covariance,
                      EM max_iter 100, tol 1e-3 (R02, R03; sklearn's tol is on the lower-bound change), K = argmin BIC
                      over 2..10 (R04), random_state 0 (R05, our choice)
label(gms, tr)     -> tr + n_start, n_end = '<cam>#<component>' (R06: most probable component, our choice)
"""
import sys

import numpy as np
import pandas as pd
from sklearn.mixture import GaussianMixture

K_RANGE = range(2, 11)


def endpoints(tr, gt):
    """gt: gt_clean rows (ignore rows already dropped) with cam, frame, gid, x, y, w, h."""
    c = gt.assign(cx=gt.x + gt.w / 2, cy=gt.y + gt.h / 2).set_index(['cam', 'frame', 'gid'])[['cx', 'cy']]
    assert c.index.is_unique
    s = c.reindex(pd.MultiIndex.from_arrays([tr.cam, tr.f_start, tr.gid])).to_numpy()
    e = c.reindex(pd.MultiIndex.from_arrays([tr.cam, tr.f_end, tr.gid])).to_numpy()
    assert not np.isnan(s).any() and not np.isnan(e).any()
    return tr.assign(sx=s[:, 0], sy=s[:, 1], ex=e[:, 0], ey=e[:, 1])


def fit(trs):
    t = pd.concat(trs)
    gms = {}
    for cam, g in t.groupby('cam'):
        X = np.vstack([g[['sx', 'sy']].to_numpy(), g[['ex', 'ey']].to_numpy()])
        fits = [GaussianMixture(k, covariance_type='full', max_iter=100, tol=1e-3, random_state=0).fit(X)
                for k in K_RANGE if k < len(X)]
        gms[cam] = min(fits, key=lambda m: m.bic(X))
    return gms


def label(gms, tr):
    ns, ne = np.empty(len(tr), dtype=object), np.empty(len(tr), dtype=object)
    for cam in tr.cam.unique():
        m = (tr.cam == cam).to_numpy()
        if cam not in gms:   # camera unseen in the history: one node
            ns[m] = ne[m] = cam + '#0'
            continue
        g = tr[m]
        ns[m] = [f'{cam}#{k}' for k in gms[cam].predict(g[['sx', 'sy']].to_numpy())]
        ne[m] = [f'{cam}#{k}' for k in gms[cam].predict(g[['ex', 'ey']].to_numpy())]
    return tr.assign(n_start=ns, n_end=ne)


def selftest():
    rng = np.random.default_rng(0)
    # c01: people enter at the left door (100, 500) and leave at the right door (1800, 500) -> 2 nodes
    n = 60
    tr = pd.DataFrame({'cam': 'c01', 'gid': np.arange(n), 'f_start': 0, 'f_end': 10})
    gt = pd.concat([pd.DataFrame({'cam': 'c01', 'frame': f, 'gid': np.arange(n), 'x': cx - 10 + rng.normal(0, 15, n),
                                  'y': 500 - 40 + rng.normal(0, 15, n), 'w': 20.0, 'h': 80.0})
                    for f, cx in [(0, 100), (10, 1800)]])
    t = endpoints(tr, gt)
    assert abs(t.sx.mean() - 100) < 10 and abs(t.ey.mean() - 500) < 10   # centre, not foot (foot y = 540)
    gms = fit([t])
    assert gms['c01'].n_components == 2, gms['c01'].n_components
    lt = label(gms, t)
    assert lt.n_start.nunique() == lt.n_end.nunique() == 1 and lt.n_start[0] != lt.n_end[0]
    assert label(gms, t.assign(cam='c09')).n_start.eq('c09#0').all()
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
