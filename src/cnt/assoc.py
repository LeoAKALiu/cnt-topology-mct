"""M3 skeleton: camera-level topology model + topology-only cross-camera association (no appearance yet).

    python -P -m cnt.assoc --selftest
fit(pairs, cfg)            pairs = [{'src','dst','n','dt_s'}] (e.g. m2_reference_topology.topo(...)['pairs']) -> {(src,dst): Edge}
gate(topo, t, fps, w)      -> score matrix S (exit tracklet i -> entry tracklet j), 0 = gated out
associate(tr, topo, cams)  -> Series tracklet_id -> predicted global id (Hungarian on S, chains via union-find)
Rules (cfg keys; meaning checked against the thesis, reports/T04_parameter_register_rebuilt.csv):
  min_trans  edge needs >= this many history transitions
  p_min      edge kept if p = n(src->dst) / n(src->any) >= p_min                  (R26/P31 tau_p = 0.05; thesis: node level)
  k          time window = mean +- k * std of the edge's dt, clipped at 0          (R27/P32 k = 2)
             (not clipped for a signed edge, i.e. one whose history dt includes overlaps: A07 merge nodes, cnt.infer)
  time score = Gaussian KDE (Silverman bandwidth, R16) of dt, divided by its peak over the history samples
               (R29: thesis says the likelihood is normalised but not how; peak division is our choice)
  w = (w_p, w_t): Aff_st = w_p * p + w_t * time score on gated pairs              (R30, Eq.5.31: 0.5 / 0.5)
Limits: only b.f_start > a.f_end pairs, except on signed edges (A07; v7 oracle edges with overlap transitions;
b.f_start > a.f_start); same-camera re-entries only with reentry (v6) / self-edges.
"""
import sys

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.stats import gaussian_kde


class Edge:
    def __init__(self, dt, k, p=1.0, signed_share=0.0):
        self.dt, self.p = np.asarray(dt, dtype=float), p
        mu, sd = self.dt.mean(), self.dt.std()
        # signed edge (A07 merge node): history saw b start before a ended -> window not clipped at 0, overlap allowed;
        # signed_share > 0 (M4 ours, m4-v4) needs more than that share of dt <= 0 (default 0: any one sample, as M3)
        self.signed = bool((self.dt <= 0).mean() > signed_share)
        self.lo, self.hi = (mu - k * sd if self.signed else max(0.0, mu - k * sd)), mu + k * sd
        # all samples identical -> no density to fit; score 1 inside the (degenerate) window
        self.kde = gaussian_kde(self.dt, bw_method='silverman') if np.ptp(self.dt) > 0 else None
        self.peak = float(self.kde(self.dt).max()) if self.kde else 1.0

    def score(self, gap_s):
        g = np.asarray(gap_s, dtype=float)
        ok = ((g > 0) | self.signed) & (g >= self.lo) & (g <= self.hi)
        s = np.zeros(g.shape)
        if ok.any():
            s[ok] = np.maximum(self.kde(g[ok]) / self.peak, 1e-9) if self.kde else 1.0
        return s


def fit(pairs, cfg):
    """optional cfg (M4 ours, m4-v4): signed_share (see Edge), min_trans_signed = min_trans for edges that come out
    signed (default min_trans). Defaults reproduce M3."""
    out = {}
    for p in pairs:
        out[p['src']] = out.get(p['src'], 0) + p['n']
    ss, ms = cfg.get('signed_share', 0.0), cfg.get('min_trans_signed', cfg['min_trans'])
    signed = lambda p: (np.asarray(p['dt_s'], dtype=float) <= 0).mean() > ss  # noqa: E731
    return {(p['src'], p['dst']): Edge(p['dt_s'], cfg['k'], p['n'] / out[p['src']], ss) for p in pairs
            if p['n'] >= (ms if signed(p) else cfg['min_trans']) and p['n'] / out[p['src']] >= cfg['p_min']}


def gate(topo, t, fps, w=None):
    """t: tracklets (cam, f_start, f_end), any order. S[i, j] = time score of i -> j under topo (w = (w_p, w_t):
    w_p * p + w_t * time score), 0 if gated out. Node-level topology (A04, cnt.nodes): t carries n_end / n_start and
    edges are (exit node of i, entry node of j)."""
    fs, fe = t.f_start.to_numpy(), t.f_end.to_numpy()
    src, dst = (t.n_end, t.n_start) if 'n_end' in t else (t.cam, t.cam)
    src, dst = src.to_numpy(), dst.to_numpy()
    S = np.zeros((len(t), len(t)))
    for (a, b), e in topo.items():
        ia, ib = np.flatnonzero(src == a), np.flatnonzero(dst == b)
        if len(ia) and len(ib):
            s = e.score((fs[ib][None, :] - fe[ia][:, None]) / fps) * (fs[ib][None, :] > fs[ia][:, None])   # b starts after a
            S[np.ix_(ia, ib)] = s if w is None else np.where(s > 0, w[0] * e.p + w[1] * s, 0)
    return S


def scores(tr, topo, cams=None, fps=23, feat=None, alpha=None, w=None, reentry=False, overlap=False):
    """w: (w_p, w_t) -> Aff_st (gate); feat: L2-normalised features indexed by tracklet_id -> joint score
    alpha*cos + (1-alpha)*Aff_st on the pairs the topology keeps (R31/P33, Eq.5.32); None -> Aff_st alone.
    topo None + feat + alpha 1 -> appearance only (A01); reentry=True (v6) also admits same-camera pairs there (with a
    topology, re-entry comes from its self-edges); overlap=True (v7) also admits cross-camera pairs with b starting while
    a is still visible (b.f_start > a.f_start; with a topology, overlap comes from its signed edges).
    Returns (tracklets in matrix order, S)."""
    t = (tr if cams is None else tr[tr.cam.isin(cams)]).reset_index(drop=True)
    if topo is None:   # A01: no topology, every cross-camera pair with b starting after a ends (R13, no gap bound)
        cam, fs, fe = t.cam.to_numpy(), t.f_start.to_numpy(), t.f_end.to_numpy()
        cross = cam[:, None] != cam[None, :]
        S = (((cross | reentry) & (fs[None, :] > fe[:, None])) | (overlap & cross & (fs[None, :] > fs[:, None]))).astype(float)
    else:
        S = gate(topo, t, fps, w)
    if feat is not None:
        X = feat.loc[t.tracklet_id].to_numpy()
        S = np.where(S > 0, np.maximum(alpha * (X @ X.T) + (1 - alpha) * S, 1e-9), 0)
    return t, S


def associate(tr, topo, cams=None, fps=23, feat=None, alpha=None, w=None, min_score=0.0, reentry=False, overlap=False):
    return link(*scores(tr, topo, cams, fps, feat, alpha, w, reentry, overlap), min_score)


def link(t, S, min_score=0.0):
    """Hungarian on S with pairs below min_score removed first (R32: acceptance threshold, not given in the thesis)."""
    S = np.where(S >= min_score, S, 0)
    r, c = linear_sum_assignment(-S)
    parent = list(range(len(t)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for i, j in zip(r, c):
        if S[i, j] > 0:
            parent[find(j)] = find(i)
    return pd.Series([find(i) for i in range(len(t))], index=t.tracklet_id.to_numpy())


def selftest():
    cfg = {'min_trans': 3, 'p_min': 0.05, 'k': 2}
    pairs = [{'src': 'c01', 'dst': 'c02', 'n': 4, 'dt_s': [2.0, 2.5, 3.0, 2.5]},
             {'src': 'c01', 'dst': 'c03', 'n': 2, 'dt_s': [1.0, 1.0]},          # < min_trans
             {'src': 'c02', 'dst': 'c01', 'n': 4, 'dt_s': [5.0] * 4},           # identical samples -> no KDE
             {'src': 'c02', 'dst': 'c03', 'n': 60, 'dt_s': [4.0] * 30 + [6.0] * 30},
             {'src': 'c02', 'dst': 'c04', 'n': 3, 'dt_s': [1.0, 2.0, 3.0]}]     # 3/67 < p_min
    topo = fit(pairs, cfg)
    assert set(topo) == {('c01', 'c02'), ('c02', 'c01'), ('c02', 'c03')}, set(topo)
    e = topo[('c01', 'c02')]
    assert abs(e.lo - (2.5 - 2 * e.dt.std())) < 1e-9 and e.score([2.5])[0] > e.score([3.2])[0] > 0
    assert e.score([-1.0, 0.0, 10.0]).tolist() == [0, 0, 0]
    assert topo[('c02', 'c01')].score([5.0, 5.1]).tolist() == [1.0, 0.0]
    assert abs(topo[('c02', 'c03')].p - 60 / 67) < 1e-12 and topo[('c01', 'c02')].p == 4 / 6   # pruned edges stay in the denominator
    t3 = pd.DataFrame({'cam': ['c02', 'c01', 'c01'], 'f_start': [0, 115, 500], 'f_end': [0, 200, 600]})
    S, Sw = gate(topo, t3, 23), gate(topo, t3, 23, (0.5, 0.5))
    assert S[0, 1] == 1.0 and Sw[0, 1] == 0.5 * 4 / 67 + 0.5 and S[0, 2] == Sw[0, 2] == 0   # c02->c01 dt = 5 s; 500 frames gated out
    # two people leave c01 at frames 100 and 130 and enter c02 2.5 s (57.5 frames) later; a third c02 track is too late
    tr = pd.DataFrame({'tracklet_id': ['a1', 'a2', 'b1', 'b2', 'b3', 'x'], 'cam': ['c01', 'c01', 'c02', 'c02', 'c02', 'c03'],
                       'f_start': [0, 30, 158, 187, 900, 110], 'f_end': [100, 130, 300, 320, 950, 200]})
    ids = associate(tr, topo, fps=23)
    assert ids['a1'] == ids['b1'] and ids['a2'] == ids['b2'] and ids['a1'] != ids['a2'], ids.to_dict()
    assert ids.nunique() == 4 and ids['b3'] not in (ids['a1'], ids['a2']) and ids['x'] not in (ids['a1'], ids['a2'])
    assert associate(tr, topo, cams=['c01', 'c03']).nunique() == 3   # no c01->c03 edge: nothing linked
    # appearance swaps the pairing that time alone would choose: a1 looks like b2, a2 like b1
    tr2 = tr.assign(f_end=[100, 110, 300, 320, 950, 200], f_start=[0, 30, 158, 165, 900, 110])
    assert associate(tr2, topo, fps=23)['a1'] == associate(tr2, topo, fps=23)['b1']
    f = pd.DataFrame(np.eye(6)[[0, 1, 1, 0, 2, 3]], index=tr.tracklet_id)
    ids = associate(tr2, topo, fps=23, feat=f, alpha=0.6)
    assert ids['a1'] == ids['b2'] and ids['a2'] == ids['b1'] and ids['a1'] != ids['a2'], ids.to_dict()
    # b1 looks like nobody: a2->b1 scores 0.4*time < 0.5 and is dropped by min_score; a1->b2 (0.6 + ...) is kept
    f2 = pd.DataFrame(np.eye(6)[[0, 1, 2, 0, 3, 4]], index=tr.tracklet_id)
    assert associate(tr2, topo, fps=23, feat=f2, alpha=0.6).nunique() == 4
    ids = associate(tr2, topo, fps=23, feat=f2, alpha=0.6, min_score=0.5)
    assert ids['a1'] == ids['b2'] and ids.nunique() == 5, ids.to_dict()
    # A01: no topology -> x (c03) may now link too; a1 -> b2 by appearance, b3 starts after everyone
    t, S = scores(tr2, None, feat=f, alpha=1.0)
    assert S[0, 3] == 1.0 and S[0, 1] == 0 and S[3, 0] == 0 and S[0, 5] == 1e-9 and S[1, 5] == 0   # same cam / reversed / cos 0 / x starts too early
    ids = link(t, S, 0.5)
    assert ids['a1'] == ids['b2'] and ids['a2'] == ids['b1'] and ids.nunique() == 4, ids.to_dict()
    # node level: c01 has exit nodes c01#0 / c01#1; only c01#0 -> c02#0 is an edge, so a2 (leaves by c01#1) stays alone
    tn = tr.assign(n_end=['c01#0', 'c01#1', 'c02#0', 'c02#0', 'c02#0', 'c03#0'], n_start=['c01#0'] * 2 + ['c02#0'] * 3 + ['c03#0'])
    ids = associate(tn, {('c01#0', 'c02#0'): topo[('c01', 'c02')]}, fps=23)
    assert ids['a1'] == ids['b1'] and ids.nunique() == 5, ids.to_dict()
    # re-entry: A01 links a1 -> a2 (same camera, a2 starts after a1 ends) only with reentry=True
    tr4 = pd.DataFrame({'tracklet_id': ['a1', 'a2'], 'cam': ['c01', 'c01'], 'f_start': [0, 200], 'f_end': [100, 300]})
    f4 = pd.DataFrame(np.eye(2)[[0, 0]], index=tr4.tracklet_id)
    assert associate(tr4, None, feat=f4, alpha=1.0).nunique() == 2 and associate(tr4, None, feat=f4, alpha=1.0, reentry=True).nunique() == 1
    assert associate(tr4, {('c01', 'c01'): Edge([4.0, 4.5, 4.2], 2)}, fps=23).nunique() == 1   # a self-edge links it too
    # signed edge: history saw b enter 2 s before a left; overlapping pair linked, b starting before a never
    es = Edge([-2.0, -2.5, -1.5, -2.0], 2)
    assert es.signed and es.lo < -2.5 and es.score([-2.0])[0] == 1.0 and not topo[('c01', 'c02')].signed
    # m4-v4 options: one negative sample in 4 signs the edge by default, not with signed_share 0.25; signed edges can
    # need more transitions than unsigned ones
    pf = [{'src': 'a', 'dst': 'b', 'n': 4, 'dt_s': [-1.0, 2.0, 3.0, 2.5]}, {'src': 'a', 'dst': 'c', 'n': 4, 'dt_s': [-1.0] * 4}]
    assert fit(pf, cfg)[('a', 'b')].signed and not fit(pf, {**cfg, 'signed_share': 0.25})[('a', 'b')].signed
    assert set(fit(pf, {**cfg, 'min_trans_signed': 5})) == set() and set(fit(pf, {**cfg, 'signed_share': 0.25, 'min_trans_signed': 5})) == {('a', 'b')}
    to = pd.DataFrame({'tracklet_id': ['p', 'q', 'r'], 'cam': ['c01', 'c02', 'c02'], 'f_start': [0, 54, -100], 'f_end': [100, 300, 54]})
    So = gate({('c01', 'c02'): es}, to, 23)
    assert So[0, 1] > 0 and So[0, 2] == 0, So   # q enters 46 frames (2 s) before p ends; r starts before p
    # overlap (v7): A01 links p -> q (q starts while p is visible) only with overlap=True; never r (starts before p)
    fo = pd.DataFrame(np.eye(3)[[0, 0, 0]], index=to.tracklet_id)
    _, Sa = scores(to, None, feat=fo, alpha=1.0, overlap=True)
    assert scores(to, None, feat=fo, alpha=1.0)[1][0, 1] == 0 and Sa[0, 1] == 1 and Sa[0, 2] == 0 and Sa[1, 2] == 0, Sa
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
