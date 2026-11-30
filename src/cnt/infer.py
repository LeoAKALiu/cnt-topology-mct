"""A05: unsupervised edge inference from appearance match events (thesis §5.2.2(2)-(3); T04 R13-R15).

    python -P -m cnt.infer --selftest
Reads only cameras, frame spans, entry/exit nodes (cnt.nodes) and appearance features: never gid.
candidates(t, feat, fps, tau_min) -> every cross-camera pair (a, b) with b starting after a ends (R13) and cosine > tau_min:
                                     src = exit node of a, dst = entry node of b, gap_s, cos
pairs(cands, tau_sim, max_gap_s)  -> match events (cos > tau_sim, R14; gap <= max_gap_s, R13 bound is our choice) pooled
                                     per node pair as [{'src','dst','n','dt_s'}], the input of cnt.assoc.fit. Every pair
                                     above the threshold counts (the thesis states no one-to-one step).
tau_freq (R15): an edge needs MORE than tau_freq events ("超过") -> assoc.fit with min_trans = tau_freq + 1.
reentry=True (v6): same-camera pairs (b starts after a ends) count as events too; the thesis excludes intra-camera
transitions from the topology.
overlap=True (A07, §5.4.1 Eq.5.33): b may also start while a is still visible (b.f_start > a.f_start; gap <= 0). Such
events are pooled with the others under the same rules; a node pair that gathers them becomes a signed edge
(cnt.assoc.Edge, dt may be negative), our reading of the thesis' merge node shared by the two cameras.
"""
import sys

import numpy as np
import pandas as pd


def candidates(t, feat, fps, tau_min, overlap=False, reentry=False):
    cam, fs, fe = t.cam.to_numpy(), t.f_start.to_numpy(), t.f_end.to_numpy()
    X = feat.loc[t.tracklet_id].to_numpy()
    C = X @ X.T
    cross = cam[:, None] != cam[None, :]
    gap_ok = fs[None, :] > fe[:, None]
    after = (gap_ok | (cross & (fs[None, :] > fs[:, None]))) if overlap else gap_ok   # same camera never overlaps
    i, j = np.nonzero((cross | reentry) & after & (C > tau_min))
    return pd.DataFrame({'src': t.n_end.to_numpy()[i], 'dst': t.n_start.to_numpy()[j],
                         'gap_s': (fs[j] - fe[i]) / fps, 'cos': C[i, j]})


def pairs(cands, tau_sim, max_gap_s=np.inf):
    c = pd.concat(cands)
    c = c[(c.cos > tau_sim) & (c.gap_s <= max_gap_s)]
    return [{'src': a, 'dst': b, 'n': len(g), 'dt_s': g.gap_s.tolist()} for (a, b), g in c.groupby(['src', 'dst'])]


def selftest():
    t = pd.DataFrame({'tracklet_id': ['a', 'b', 'c', 'd'], 'cam': ['c01', 'c02', 'c02', 'c01'],
                      'f_start': [0, 50, 100, 300], 'f_end': [40, 90, 200, 400],
                      'n_end': ['c01#0', 'c02#1', 'c02#1', 'c01#0'], 'n_start': ['c01#1', 'c02#0', 'c02#0', 'c01#1']})
    f = pd.DataFrame([[1, 0], [1, 0], [0.6, 0.8], [1, 0]], index=t.tracklet_id)
    c = candidates(t, f, 10, 0.5)
    # a->b (cos 1, 1 s), a->c (0.6, 6 s), b->d (1, 21 s), c->d (0.6, 10 s); b->c same camera, d starts last
    assert sorted(zip(c.src, c.dst, c.gap_s.round(1))) == [('c01#0', 'c02#0', 1.0), ('c01#0', 'c02#0', 6.0),
                                                           ('c02#1', 'c01#1', 10.0), ('c02#1', 'c01#1', 21.0)], c
    p = pairs([c, c], 0.9)
    assert p == [{'src': 'c01#0', 'dst': 'c02#0', 'n': 2, 'dt_s': [1.0, 1.0]},
                 {'src': 'c02#1', 'dst': 'c01#1', 'n': 2, 'dt_s': [21.0, 21.0]}], p
    assert [x['n'] for x in pairs([c], 0.5, 15)] == [2, 1]
    # overlap: b now starts at frame 30 while a (0-40) is still visible -> only overlap=True records a -> b, gap -1 s
    t3 = t.assign(f_start=[0, 30, 100, 300])
    co, cn = candidates(t3, f, 10, 0.5, overlap=True), candidates(t3, f, 10, 0.5)
    assert ('c01#0', 'c02#0', -1.0) in set(zip(co.src, co.dst, co.gap_s.round(1))), co
    assert len(co) == len(cn) + 1 and (cn.gap_s > 0).all()
    cr = candidates(t, f, 10, 0.5, reentry=True)   # + a->d (c01, cos 1, 26 s) and b->c (c02 50-90 then 100-200, cos 0.6, 1 s)
    assert len(cr) == len(c) + 2 and {('c01#0', 'c01#1'), ('c02#1', 'c02#0')} <= set(zip(cr.src, cr.dst))
    assert len(candidates(t3, f, 10, 0.5, overlap=True, reentry=True)) == len(co) + 2
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
