"""M4 ablation (diagnostic, tune only): does ours gain from the pseudo-label topology or from the bonus scoring?

Usage: PYTHONPATH=src python -P scripts/m4_ablate.py [--selftest]
Leave-one-tune-scene-out as scripts/m4_tune_em.py. Every topology is learned from the other 5 tune scenes with the
frozen configs/m4.yaml values (nothing here is written back to it):
  oracle   GT identities of the history, M3 A04 procedure (reference; reads GT)
  em       ours: pseudo identities (frozen s0, n_iter, E-step lam per camera set and setting)
  cho, lin_all, lin_gt   frozen Cho / Lin values
Scoring, the only thing that changes per topology:
  gate   each method's own: oracle / em = A04 (alpha*cos + (1-alpha)*Aff_st on edges only); cho = window * exp(-d);
         lin = KDE mask * (cos + eps*KDE). Cho / Lin gating has no re-entry or overlap hand-offs -> setting plain only.
  bonus  cos on every A01 candidate pair of the setting (full = re-entry + overlap, plain = neither) + lam * g on the
         topology's edges, g = the method's own time score in [0, 1]: Aff_st (oracle, em), window indicator (cho),
         KDE density / its peak over the edge's own samples (lin).
Grid: lam {0.05, 0.1, 0.2, 0.3, 0.5} (bonus) x min_score {0, 0.05, ..., 0.95}. Pick per (camera set, setting, topology,
scoring): highest mean global IDF1 over the 6 tune scenes; ties -> smaller lam, smaller min_score.
Writes reports/m4_ablate_grid_<version>.csv (m4-v3: reports/m4_ablate_grid.csv); one process per (scene, camera set).
--em-only: only the em rows are recomputed (6 processes); the oracle / cho / lin rows are taken from the m4-v3 grid
(reports/m4_ablate_grid.csv), valid while their config sections and the oracle procedure equal m4-v3's (checked below).
Used for m4-v4, which changes only the em entries (the full 12-process rerun ran out of memory).
"""
import os, sys
from multiprocessing import Pool

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2_reference_topology import topo  # noqa: E402
from m3_oracle_topo_only import load_ep  # noqa: E402
from m4_em import fit as em_fit, options, scores as em_scores  # noqa: E402
from m4_tune_lin import adjacency  # noqa: E402
from cnt import ROOT, assoc, cho, evaluate, lin, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run  # noqa: E402

FPS = 23
LAM = [0.05, 0.1, 0.2, 0.3, 0.5]
GRID = np.round(np.arange(0, 1.0, 0.05), 2).tolist()
KEYS = ['lam', 'min_score']
y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731


class Scaled:
    """an edge whose time score is divided by its peak over the edge's own samples (lin.KdeEdge density -> [0, 1])."""
    def __init__(self, e):
        self.e, self.p, self.signed = e, e.p, e.signed
        self.peak = float(e.density(e.dt).max())

    def score(self, gap_s):
        return self.e.score(gap_s) / self.peak


def bonus(A, g, lam):
    """A: A01 scores (cos on candidate pairs, 0 elsewhere); g: time score in [0, 1] on the topology's edges."""
    return np.where(A > 0, A + lam * g, 0.0)


def job(arg):
    s, cs, em_only = arg
    sp, gtc, m3, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    tr, d = load_ep(s)
    gt = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hs = [h for h in tune if h != s]
    hist = [load_ep(h)[0] for h in hs]
    gms = nodes.fit(hist)
    hn = [nodes.label(gms, h) for h in hist]
    hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
    hf, feat = [reid.load(h) for h in hs], reid.load(s)
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    X = feat.loc[t.tracklet_id].to_numpy()
    rows = []

    def ev(S, **key):
        for thr in GRID:
            ids = assoc.link(t, S, thr)
            pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
            pid = pid.fillna(ids.astype(str))
            m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']
            h = evaluate.handoff_prf(tr, pid, cams=cams)
            rows.append({'scene': s, 'camera_set': cs, **key, 'min_score': thr, 'idf1': m['idf1'],
                         'handoff_p': h['precision'], 'handoff_r': h['recall'], 'handoff_f1': h['f1']})

    def bonus_all(name, g, sn, A, n_edges):
        for lam in LAM:
            ev(bonus(A, g, lam), setting=sn, topology=name, scoring='bonus', lam=lam, n_edges=n_edges)

    A = {}
    for sn, st in m4['em_settings'].items():
        cfg = {**m3, **st}
        r, o, w = st['reentry'], st['overlap'], (m3['w_p'], m3['w_t'])
        A[sn] = assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=r, overlap=o)[1]
        e = m4['em'][cs][sn]
        tps = {} if em_only else {'oracle': assoc.fit(topo(hn, cams, nodes=True, self_loops=r, overlap=o)['pairs'], cfg)}
        tps['em'] = em_fit([h.assign(gid=-1) for h in hn], hf, cams, {**cfg, **options(e)}, e['s0'], e['s0'], e['n_iter'],
                           e['lam'])[-1][0]
        for name, tp in tps.items():
            ev(em_scores(t, tp, cams, feat, cfg)[1], setting=sn, topology=name, scoring='gate', lam=0.0, n_edges=len(tp))
            bonus_all(name, assoc.gate(tp, t, FPS, w), sn, A[sn], len(tp))
    if em_only:
        print(s, cs, 'done', len(rows), flush=True)
        return rows
    _, zones, _ = cho.infer(hc, hf, FPS, {**m4['cho_fixed'], **m4['cho'][cs]})
    G = assoc.gate(zones, t, FPS)
    ev((G > 0) * cho.sim(X), setting='plain', topology='cho', scoring='gate', lam=0.0, n_edges=len(zones))
    for sn in A:
        bonus_all('cho', G, sn, A[sn], len(zones))
    for an, pairs in adjacency(cams, hist, m3).items():
        lc = {**m4['lin_fixed'], **m4['lin'][cs][an]}
        zones, _ = lin.infer(hc, hf, FPS, lc, pairs)
        G = assoc.gate(zones, t, FPS)
        ev((G > 0) * (X @ X.T + lc['eps'] * G), setting='plain', topology=f'lin_{an}', scoring='gate', lam=0.0,
           n_edges=len(zones))
        g = assoc.gate({k: Scaled(v) for k, v in zones.items()}, t, FPS)
        for sn in A:
            bonus_all(f'lin_{an}', g, sn, A[sn], len(zones))
    print(s, cs, 'done', len(rows), flush=True)
    return rows


def pick(g):
    m = g.groupby(KEYS).idf1.mean().reset_index()
    m = m[m.idf1 >= m.idf1.max() - 1e-12].sort_values(KEYS)
    return {k: float(m.iloc[0][k]) for k in KEYS}


V3_GRID = os.path.join(ROOT, 'reports', 'm4_ablate_grid.csv')
SHARED = ['history', 'cho_fixed', 'cho', 'lin_fixed', 'lin', 'em_settings']   # sections the reused rows depend on


def main(em_only=False):
    sp, gtc, m3, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    conf = {'protocol': 'leave-one-tune-scene-out', 'tune': tune, 'lam_grid': LAM, 'min_score_grid': GRID,
            'splits': sp['version'], 'gt_clean': gtc['version'], 'oracle_procedure': m3['version'], **m4}
    if em_only:
        v3 = yaml.safe_load(open(os.path.join(ROOT, 'runs', '20261113_m4_ablate_m4-v3', 'config.yaml'), encoding='utf-8'))
        v3 = v3.get('config', v3)
        assert all(v3[k] == m4[k] for k in SHARED) and v3['oracle_procedure'] == m3['version'], 'reused rows are stale'
        assert all(v3['min_score'][cs][k] == v for cs in m4['min_score'] for k, v in m4['min_score'][cs].items()
                   if not k.startswith('em_')), 'reused rows are stale'
        conf.update({'em_only': True, 'reused_rows': 'reports/m4_ablate_grid.csv (run 20261113_m4_ablate_m4-v3), topology != em'})
    with Run(f"m4_ablate_{m4['version']}" + ('_em' if em_only else ''), conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-ablation',
             stage='M4', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        with Pool(6 if em_only else 12) as pool:
            g = pd.DataFrame([r for rows in pool.map(job, [(s, cs, em_only) for s in tune for cs in sp['camera_sets']])
                              for r in rows])
        if em_only:
            g = pd.concat([pd.read_csv(V3_GRID).query("topology != 'em'"), g], ignore_index=True)
        g.to_csv(os.path.join(ROOT, 'reports', f"m4_ablate_grid_{m4['version']}.csv"), index=False)
        for k, gg in g.groupby(['camera_set', 'setting', 'topology', 'scoring']):
            p = pick(gg)
            sel = gg[(gg[KEYS] == pd.Series(p)).all(1)]
            run.metrics['_'.join(k)] = {**p, 'mean_idf1': sel.idf1.mean(), 'mean_handoff_f1': sel.handoff_f1.mean(),
                                        'mean_edges': sel.n_edges.mean()}
            print(*k, '| lam %.2f min_score %.2f | IDF1 %.4f handoff F1 %.3f' % (p['lam'], p['min_score'], sel.idf1.mean(),
                                                                                sel.handoff_f1.mean()))
        for cs in sp['camera_sets']:   # reproduction check: em + bonus at the frozen lam / min_score = m4-v3 tune values
            for sn, e in m4['em'][cs].items():
                sel = g[(g.camera_set == cs) & (g.setting == sn) & (g.topology == 'em') & (g.scoring == 'bonus') &
                        (g.lam == e['lam']) & (g.min_score == m4['min_score'][cs][f'em_{sn}'])]
                print(cs, sn, 'em frozen (%s) IDF1 %.4f over %d scenes' % (m4['version'], sel.idf1.mean(), len(sel)))


def selftest():
    # Scaled: KDE density / peak -> 1 at the (single) sample, 0 below rho or at gap <= 0
    e = Scaled(lin.KdeEdge([5.0], 1.0, 1e-3))
    assert abs(e.score(np.array([5.0]))[0] - 1) < 1e-12 and e.score(np.array([-5.0]))[0] == 0
    # generic bonus with g = Aff_st reproduces m4_em.scores (ours) on a toy pair a -> b 5 s later on edge c01#0 -> c02#1
    t = pd.DataFrame({'tracklet_id': ['a', 'b', 'c'], 'cam': ['c01', 'c02', 'c02'], 'f_start': [0, 215, 330],
                      'f_end': [100, 300, 400], 'n_start': ['c01#1', 'c02#1', 'c02#1'], 'n_end': ['c01#0', 'c02#0', 'c02#0']})
    feat = pd.DataFrame(np.eye(3)[[0, 0, 1]], index=t.tracklet_id)
    tp = {('c01#0', 'c02#1'): assoc.Edge([4.0, 5.0, 6.0], 2)}
    cfg = {'w_p': 0.5, 'w_t': 0.5, 'reentry': False, 'overlap': False}
    A = assoc.scores(t, None, ['c01', 'c02'], FPS, feat, 1.0)[1]
    ref = em_scores(t, tp, ['c01', 'c02'], feat, cfg, 0.2)[1]
    assert np.allclose(bonus(A, assoc.gate(tp, t, FPS, (0.5, 0.5)), 0.2), ref) and ref[0, 1] > 1
    g = pd.DataFrame({'lam': [0.1, 0.05, 0.05], 'min_score': [0.5, 0.6, 0.55], 'idf1': [.6, .6, .5]})
    assert pick(g) == {'lam': 0.05, 'min_score': 0.6}
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main(sys.argv[1:] == ['--em-only'])
