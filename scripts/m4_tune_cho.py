"""M4 Cho 2019 (cnt.cho): choose the values the paper leaves open, with min_score (R32), on the tune scenes only.

Usage: PYTHONPATH=src python -P scripts/m4_tune_cho.py [--selftest]
Leave-one-tune-scene-out as scripts/m3_tune_a05.py: for each tune scene, zones (cnt.nodes) and the Cho topology are
learned from the other 5 tune scenes only, never from the scene itself (no gid is read for learning). Association on
the held-out scene = Hungarian on gate * S (cnt.cho), pairs below min_score dropped.
Grid (reports/M4_parameter_register.csv): theta_sim (S scale; paper 0.7 for LOMO + random forest), T (paper 600, no
unit: 600 s, or 600 frames at an assumed 25 FPS = 24 s), sigma unit in Eq.6 (paper: none; 1 s = literal, 60 s), min_score.
Fixed: theta_conf 0.4, R 95 (paper); bin 1 s, n_min 3, max_iter 10 (ours).
Pick: highest mean global IDF1 over the 6 tune scenes; ties -> smaller min_score, then larger theta_sim, larger T,
larger sigma unit. Also records the camera links against the oracle camera edges of the same history (GT transitions,
overlap included, >= min_trans, p >= p_min; self-edges excluded).
Writes reports/m4_tune_cho_grid.csv; one process per (scene, camera set). The first grid (theta_sim from 0.5; run
20261112_m4_tune_cho_m4-v1-draft) picked its edge on cams11: reports/m4_tune_cho_grid_theta0.5.csv.
"""
import itertools, os, sys
from multiprocessing import Pool

import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2_reference_topology import topo  # noqa: E402
from m3_oracle_topo_only import load_ep  # noqa: E402
from m3_tune_min_score import GRID  # noqa: E402
from cnt import ROOT, assoc, cho, evaluate, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run  # noqa: E402

FPS = 23
THETA_SIM = [0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7]   # cos > 0.580 / 0.681 / 0.760 / 0.821 / 0.870 / 0.907 / 0.936; 0.7 leaves ~100 correspondences in 5 scenes
T_S = [24.0, 600.0]
SIGMA_UNIT_S = [1.0, 60.0]
y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731


def oracle_edges(hist_ep, cams, cfg):
    return sorted(e for e in assoc.fit(topo(hist_ep, cams, overlap=True)['pairs'], cfg) if e[0] != e[1])


def job(arg):
    s, cs = arg
    sp, gtc, m3, fixed = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')['cho_fixed']
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    tr, d = load_ep(s)
    gt = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hs = [h for h in tune if h != s]
    hist = [load_ep(h)[0] for h in hs]
    gms = nodes.fit(hist)
    hn = [nodes.label(gms, h) for h in hist]
    hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
    hf = [reid.load(h) for h in hs]
    ref = oracle_edges(hist, cams, m3)
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    Sapp = cho.sim(reid.load(s).loc[t.tracklet_id].to_numpy())
    rows = []
    for th, T, su in itertools.product(THETA_SIM, T_S, SIGMA_UNIT_S):
        cfg = {**fixed, 'theta_sim': th, 'T_s': T, 'sigma_unit_s': su}
        links, zones, log = cho.infer(hc, hf, FPS, cfg)
        e = evaluate.edge_prf(list(links), ref)
        S = (assoc.gate(zones, t, FPS) > 0) * Sapp
        for thr in GRID:
            ids = assoc.link(t, S, thr)
            pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
            pid = pid.fillna(ids.astype(str))
            m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']
            h = evaluate.handoff_prf(tr, pid, cams=cams)
            rows.append({'scene': s, 'camera_set': cs, 'theta_sim': th, 'T_s': T, 'sigma_unit_s': su,
                         'n_iter': len(log), 'n_cam_links': len(links), 'n_zone_links': len(zones),
                         'cam_link_p': e['precision'], 'cam_link_r': e['recall'], 'cam_link_f1': e['f1'],
                         'min_score': thr, 'idf1': m['idf1'], 'handoff_p': h['precision'], 'handoff_r': h['recall'],
                         'handoff_f1': h['f1']})
    print(s, cs, 'best IDF1 %.4f' % max(r['idf1'] for r in rows), flush=True)
    return rows


KEYS = ['theta_sim', 'T_s', 'sigma_unit_s', 'min_score']


def pick(g):
    m = g.groupby(KEYS).idf1.mean().reset_index()
    m = m[m.idf1 >= m.idf1.max() - 1e-12].sort_values(KEYS[::-1], ascending=[True, False, False, False])
    return {k: float(m.iloc[0][k]) for k in KEYS}


def main():
    sp, gtc, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m4.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    conf = {'protocol': 'leave-one-tune-scene-out', 'tune': tune, 'theta_sim_grid': THETA_SIM, 'T_s_grid': T_S,
            'sigma_unit_s_grid': SIGMA_UNIT_S, 'min_score_grid': GRID.tolist(), 'splits': sp['version'],
            'gt_clean': gtc['version'], **m4}
    with Run(f"m4_tune_cho_{m4['version']}_theta{min(THETA_SIM)}", conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-tune',
             stage='M4', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        with Pool(12) as pool:
            g = pd.DataFrame([r for rows in pool.map(job, [(s, cs) for s in tune for cs in sp['camera_sets']]) for r in rows])
        g.to_csv(os.path.join(ROOT, 'reports', 'm4_tune_cho_grid.csv'), index=False)
        for cs, gg in g.groupby('camera_set'):
            p = pick(gg)
            sel = gg[(gg[KEYS] == pd.Series(p)).all(1)]
            paper = gg[(gg.theta_sim == 0.7)].groupby(['T_s', 'sigma_unit_s', 'min_score']).idf1.mean()
            run.metrics[cs] = {**p, 'mean_idf1': sel.idf1.mean(), 'mean_handoff_f1': sel.handoff_f1.mean(),
                               'mean_cam_links': sel.n_cam_links.mean(), 'mean_zone_links': sel.n_zone_links.mean(),
                               'mean_cam_link_f1': sel.cam_link_f1.mean(), 'theta_sim_0.7_best_mean_idf1': paper.max(),
                               'theta_sim_0.7_best_at': [float(x) for x in paper.idxmax()]}
            print(cs, run.metrics[cs])


def selftest():
    g = pd.DataFrame({'theta_sim': [.6, .7, .7, .7], 'T_s': [600.0] * 4, 'sigma_unit_s': [60.0, 60.0, 1.0, 60.0],
                      'min_score': [0.0, 0.0, 0.0, 0.1], 'idf1': [.5, .6, .6, .6]})
    assert pick(g) == {'theta_sim': .7, 'T_s': 600.0, 'sigma_unit_s': 60.0, 'min_score': 0.0}
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main()
