"""M4 ours: unsupervised node-level topology by pseudo-label EM (hard EM / self-training) on the history scenes.

Usage: PYTHONPATH=src python -P scripts/m4_em.py --selftest | dev [scene=s01] (diagnostic, no run record)
The oracle topology of M3 A04 is assoc.fit(topo(history, nodes=True)) on GT identities. Here the identities are
pseudo-labels, and nothing else changes:
  E0  appearance-only association on each history scene (A01 scoring; Hungarian, pairs below s0 dropped)
  M   node-level topology from the pseudo identities with the oracle procedure (scripts/m2_reference_topology.topo,
      cnt.assoc.fit: min_trans, p_min, k-sigma windows, KDE time score)
  E   re-associate the history scenes with that topology (A04 scoring: alpha*cos + (1-alpha)*Aff_st; pairs below s_e)
  repeat M / E n_iter times. Re-entry (self-edges) and overlap hand-offs (signed edges) follow cfg reentry / overlap.
No GT identity is read for learning: the history tracklets' gid is replaced by the pseudo identity before topo().
"""
import os, sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2_reference_topology import topo  # noqa: E402
from cnt import ROOT, assoc  # noqa: E402

FPS = 23
OPTS = ('e0_overlap', 'signed_share', 'min_trans_signed')   # m4-v4 options (scripts/m4_tune_fix.py)


def options(e):
    """the m4-v4 fit options of a configs/m4.yaml em entry (absent -> m4-v3 behaviour)."""
    return {k: e[k] for k in OPTS if k in e}


def scores(t, tp, cams, feat, cfg, lam=None):
    """(tracklets in matrix order, S). lam None: A04 scoring, gated to the edges of tp. lam > 0 ("bonus"): every A01
    candidate pair (re-entry / overlap per cfg) keeps its appearance score cos, and pairs on an edge of tp add
    lam * Aff_st, so an inferred edge can only raise a score and a missing edge costs nothing."""
    if lam is None:
        return assoc.scores(t, tp, cams, FPS, feat, cfg['alpha'], (cfg['w_p'], cfg['w_t']))
    t, A = assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=cfg.get('reentry', False), overlap=cfg.get('overlap', False))
    return t, np.where(A > 0, A + lam * assoc.scores(t, tp, cams, FPS, None, None, (cfg['w_p'], cfg['w_t']))[1], 0.0)


def fit(hists, feats, cams, cfg, s0, s_e, n_iter, lam=None):
    """hists: node-labelled history tracklets (cam, f_start, f_end, n_start, n_end, tracklet_id); feats: matching feature
    tables. -> [(topology, pseudo ids per scene)] for iterations 0..n_iter (iteration 0 = topology of the E0 labels)."""
    r, o = cfg.get('reentry', False), cfg.get('overlap', False)
    hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hists]
    o0 = o and cfg.get('e0_overlap', True)   # m4-v4 option: E0 without overlap hand-offs (they come back in the E-steps)
    ids = [assoc.associate(h, None, cams, FPS, feat=f, alpha=1.0, min_score=s0, reentry=r, overlap=o0) for h, f in zip(hc, feats)]
    out = []
    for it in range(n_iter + 1):
        hp = [h.assign(gid=h.tracklet_id.map(i).to_numpy()) for h, i in zip(hc, ids)]
        tp = assoc.fit(topo(hp, cams, nodes=True, self_loops=r, overlap=o)['pairs'], cfg)
        out.append((tp, ids))
        if it < n_iter:
            ids = [assoc.link(*scores(h, tp, cams, f, cfg, lam), s_e) for h, f in zip(hc, feats)]
    return out


def purity(ids, gid):
    """pairwise precision / recall of pseudo identities (Series by tracklet_id) against GT gid (diagnostic only)."""
    d = pd.DataFrame({'p': ids, 'g': gid.reindex(ids.index).to_numpy()})
    pairs = lambda c: (c * (c - 1) // 2).sum()  # noqa: E731
    tp = pairs(d.groupby(['p', 'g']).size())
    return {'precision': tp / max(pairs(d.groupby('p').size()), 1), 'recall': tp / max(pairs(d.groupby('g').size()), 1)}


def dev(scene='s01'):
    from m3_oracle_topo_only import load_ep
    from cnt import evaluate, nodes, reid, tracklets
    y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731
    sp, gtc, cfg = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml')
    hist = [s.split('/')[1] for s in sp['scenes'][cfg['history']]]
    tr, d = load_ep(scene)
    gt = tracklets.label_rows(d, scene, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hist_ep = [load_ep(s)[0] for s in hist]
    gms = nodes.fit(hist_ep)
    hn, trn = [nodes.label(gms, h) for h in hist_ep], nodes.label(gms, tr)
    hf, feat = [reid.load(s) for s in hist], reid.load(scene)
    r, o = cfg['reentry'], cfg['overlap']
    grid = np.round(np.arange(0.4, 0.951, 0.05), 2)

    def best(t, S, cams):   # optimistic: best IDF1 over min_score on the scene itself (direction finding only)
        out = []
        for thr in grid:
            ids = assoc.link(t, S, thr)
            pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values).fillna(ids.astype(str))
            out.append((evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']['idf1'], thr))
        return max(out)
    for cs, cams in sp['camera_sets'].items():
        tpn = assoc.fit(topo(hn, cams, nodes=True, self_loops=r, overlap=o)['pairs'], cfg)
        t = trn[trn.cam.isin(cams)].reset_index(drop=True)
        cand = evaluate.unpruned_candidates(tr, cams)
        idx = pd.Series(np.arange(len(t)), t.tracklet_id)
        print(cs, 'A01 best IDF1 %.4f @ %.2f' % best(*assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=r, overlap=o), cams),
              '| A04 oracle gate %.4f @ %.2f' % best(*scores(t, tpn, cams, feat, cfg), cams), flush=True)
        lams = [0.1, 0.2, 0.3, 0.5]
        print(cs, 'A04 oracle bonus', ' '.join('lam %.1f %.4f @ %.2f' % (l, *best(*scores(t, tpn, cams, feat, cfg, l), cams)) for l in lams), flush=True)
        for s0 in [0.75, 0.8, 0.85]:
            tp, ids = fit(hn, hf, cams, cfg, s0, None, 0)[0]
            print(cs, 'EM it0 s0 %.2f bonus' % s0, ' '.join('lam %.1f %.4f @ %.2f' % (l, *best(*scores(t, tp, cams, feat, cfg, l), cams)) for l in lams), flush=True)

def selftest():
    # two cameras, 30 people walk c01 (exit c01#0) -> c02 (entry c02#1) 5 s later; identical features per person.
    # E0 links them by appearance; the M-step then finds the one node edge c01#0 -> c02#1 with dt ~ 5 s.
    rng = np.random.default_rng(0)
    rows, f = [], []
    for i in range(30):
        t0 = 400 * i
        rows += [('a%d' % i, 'c01', t0, t0 + 100, 'c01#1', 'c01#0', 900 + i), ('b%d' % i, 'c02', t0 + 215, t0 + 300, 'c02#1', 'c02#0', 900 + i)]
        e = rng.normal(size=16); e /= np.linalg.norm(e)
        f += [e, e]
    h = pd.DataFrame(rows, columns=['tracklet_id', 'cam', 'f_start', 'f_end', 'n_start', 'n_end', 'gid'])
    feat = pd.DataFrame(np.array(f), index=h.tracklet_id)
    cfg = {'reentry': False, 'overlap': False, 'min_trans': 3, 'p_min': 0.05, 'k': 2, 'kde_bandwidth': 'silverman',
           'w_p': 0.5, 'w_t': 0.5, 'alpha': 0.6}
    out = fit([h.assign(gid=-1)], [feat], ['c01', 'c02'], cfg, 0.9, 0.5, 1)
    assert len(out) == 2
    for tp, ids in out:
        assert set(tp) == {('c01#0', 'c02#1')}, set(tp)
        assert abs(np.mean(tp[('c01#0', 'c02#1')].dt) - 5.0) < 0.1
        assert purity(ids[0], h.set_index('tracklet_id').gid) == {'precision': 1.0, 'recall': 1.0}
    # bonus scoring: with no edge, a0 -> b0 keeps cos = 1; on the learned edge it gains lam * Aff_st; gating alone: 0
    S0, S1 = scores(h, {}, ['c01', 'c02'], feat, cfg, 0.3)[1], scores(h, out[0][0], ['c01', 'c02'], feat, cfg, 0.3)[1]
    assert abs(S0[0, 1] - 1) < 1e-9 and 1 < S1[0, 1] <= 1.3 + 1e-9 and S1[0, 3] == S0[0, 3]
    assert scores(h, {}, ['c01', 'c02'], feat, cfg)[1].max() == 0
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--selftest']:
        selftest()
    elif sys.argv[1:2] == ['dev']:
        dev(*sys.argv[2:3])
