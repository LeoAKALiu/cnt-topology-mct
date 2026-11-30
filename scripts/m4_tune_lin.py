"""M4 Lin 2024 (cnt.lin): choose the values the paper leaves open, with min_score (R32), on the tune scenes only.

Usage: PYTHONPATH=src python -P scripts/m4_tune_lin.py [--selftest]
Leave-one-tune-scene-out as scripts/m4_tune_cho.py: zones (cnt.nodes) and the CLM are learned from the other 5 tune
scenes only (no gid is read for learning). Association on the held-out scene = Hungarian on mask * (cos + eps * KDE),
pairs below min_score dropped (min_score = 1 - the paper's matching distance threshold).
Adjacency (the paper is given it; MTMMC has none): 'all' = every ordered camera pair of the set; 'gt' = the oracle camera
edges of the same history (GT transitions; scripts/m4_tune_cho.oracle_edges). Both are tuned and reported separately.
Grid (reports/M4_parameter_register.csv L-rows): high-confidence duration / displacement thresholds, pre-matching cosine
distance, KDE bandwidth (s), unit of Var(T_tran) in Eq.4; min_score in {0, 0.5, ..., 0.95} (cos + eps * KDE of a
same-person pair is ~0.8 on OSNet; the coarse range keeps the grid at 2 x 48 CLM fits per fold).
Pick per adjacency: highest mean global IDF1 over the 6 tune scenes; ties -> smaller min_score, then larger thresholds.
Writes reports/m4_tune_lin_grid.csv; one process per (scene, camera set).
--edge: the full grid picked its edge (KDE bandwidth 5 s everywhere, pre_dist 0.1 once); instead of a 4 h rerun, each
pick is re-evaluated with one edge axis moved outward (bandwidth 10 / 20 s, pre_dist 0.05), the rest at the pick ->
reports/m4_tune_lin_edge.csv; the pick is then taken over the full grid and these cells together.
"""
import itertools, os, sys
from multiprocessing import Pool

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_oracle_topo_only import load_ep  # noqa: E402
from m4_tune_cho import oracle_edges  # noqa: E402
from cnt import ROOT, assoc, evaluate, lin, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run  # noqa: E402

FPS = 23
DUR_MIN_S = [0.0, 5.0]
DISP_MIN = [0.0, 0.1]
PRE_DIST = [0.1, 0.2, 0.3]     # cos > 0.9 / 0.8 / 0.7
KDE_BW_S = [1.0, 5.0]
VAR_UNIT_S = [1.0, 60.0]
EDGE_KDE_BW_S = [10.0, 20.0]
EDGE_PRE_DIST = [0.05]
MIN_SCORE = [0.0] + np.round(np.arange(0.5, 0.951, 0.05), 2).tolist()
KEYS = ['dur_min_s', 'disp_min', 'pre_dist', 'kde_bw_s', 'var_unit_s', 'min_score']
y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731


def adjacency(cams, hist, m3):
    return {'all': [(a, b) for a in cams for b in cams if a != b], 'gt': oracle_edges(hist, cams, m3)}


def cells(adj):
    """the full grid: [(adjacency name, CLM values)]"""
    return [(an, dict(zip(KEYS[:-1], v))) for an in adj
            for v in itertools.product(DUR_MIN_S, DISP_MIN, PRE_DIST, KDE_BW_S, VAR_UNIT_S)]


def edge_cells(picks):
    """picks {(camera set, adjacency): pick}: per camera set, each pick with one edge axis moved outward."""
    out = {}
    for (cs, an), p in picks.items():
        q = {k: p[k] for k in KEYS[:-1]}
        out.setdefault(cs, []).extend([(an, {**q, 'kde_bw_s': b}) for b in EDGE_KDE_BW_S] +
                                      [(an, {**q, 'pre_dist': d}) for d in EDGE_PRE_DIST])
    return out


def job(arg):
    s, cs, todo = arg
    sp, gtc, m3, fixed = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')['lin_fixed']
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    tr, d = load_ep(s)
    gt = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hs = [h for h in tune if h != s]
    hist = [load_ep(h)[0] for h in hs]
    gms = nodes.fit(hist)
    hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in (nodes.label(gms, h) for h in hist)]
    hf = [reid.load(h) for h in hs]
    adj = adjacency(cams, hist, m3)
    ref = adj['gt']
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    X = reid.load(s).loc[t.tracklet_id].to_numpy()
    C = X @ X.T
    rows = []
    for an, v in (cells(adj) if todo is None else todo):
        cfg = {**fixed, **v}
        zones, links = lin.infer(hc, hf, FPS, cfg, adj[an])
        e = evaluate.edge_prf(list(links), ref)
        G = assoc.gate(zones, t, FPS)
        S = (G > 0) * (C + fixed['eps'] * G)
        for thr in MIN_SCORE:
            ids = assoc.link(t, S, thr)
            pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
            pid = pid.fillna(ids.astype(str))
            m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']
            h = evaluate.handoff_prf(tr, pid, cams=cams)
            rows.append({'scene': s, 'camera_set': cs, 'adjacency': an, **v, 'n_cam_links': len(links),
                         'n_zone_links': len(zones), 'cam_link_p': e['precision'], 'cam_link_r': e['recall'],
                         'cam_link_f1': e['f1'], 'min_score': thr, 'idf1': m['idf1'], 'handoff_p': h['precision'],
                         'handoff_r': h['recall'], 'handoff_f1': h['f1']})
    print(s, cs, 'best IDF1', {a: round(max(r['idf1'] for r in rows if r['adjacency'] == a), 4)
                               for a in adj if any(r['adjacency'] == a for r in rows)}, flush=True)
    return rows


def pick(g):
    m = g.groupby(KEYS).idf1.mean().reset_index()
    m = m[m.idf1 >= m.idf1.max() - 1e-12].sort_values(KEYS[::-1], ascending=[True] + [False] * (len(KEYS) - 1))
    return {k: float(m.iloc[0][k]) for k in KEYS}


def main(edge=False):
    sp, gtc, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m4.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    conf = {'protocol': 'leave-one-tune-scene-out', 'tune': tune, 'dur_min_s_grid': DUR_MIN_S, 'disp_min_grid': DISP_MIN,
            'pre_dist_grid': PRE_DIST, 'kde_bw_s_grid': KDE_BW_S, 'var_unit_s_grid': VAR_UNIT_S,
            'min_score_grid': MIN_SCORE, 'splits': sp['version'], 'gt_clean': gtc['version'], **m4}
    grid = os.path.join(ROOT, 'reports', 'm4_tune_lin_grid.csv')
    todo = {cs: None for cs in sp['camera_sets']}
    if edge:   # the full grid picked kde_bw 5 s (top) everywhere and pre_dist 0.1 (bottom) once; 4 h for a full rerun
        g0 = pd.read_csv(grid)
        todo = edge_cells({k: pick(gg) for k, gg in g0.groupby(['camera_set', 'adjacency'])})
        conf.update({'edge_check': True, 'edge_kde_bw_s': EDGE_KDE_BW_S, 'edge_pre_dist': EDGE_PRE_DIST})
    with Run(f"m4_tune_lin_{m4['version']}" + ('_edge' if edge else ''), conf, 'manifests/tune_rgb_gt.sha256',
             experiment_group='M4-tune', stage='M4', gt_version=gtc['version'], evaluator_version='cnt.evaluate',
             evaluation_fps='23') as run:
        with Pool(12) as pool:
            g = pd.DataFrame([r for rows in pool.map(job, [(s, cs, todo[cs]) for s in tune for cs in sp['camera_sets']])
                              for r in rows])
        g.to_csv(grid.replace('_grid', '_edge') if edge else grid, index=False)
        if edge:   # pick over the full grid and the edge cells together
            g = pd.concat([g0, g], ignore_index=True)
        for (cs, an), gg in g.groupby(['camera_set', 'adjacency']):
            p = pick(gg)
            sel = gg[(gg[KEYS] == pd.Series(p)).all(1)]
            run.metrics[f'{cs}_{an}'] = {**p, 'mean_idf1': sel.idf1.mean(), 'mean_handoff_f1': sel.handoff_f1.mean(),
                                         'mean_cam_links': sel.n_cam_links.mean(), 'mean_zone_links': sel.n_zone_links.mean(),
                                         'mean_cam_link_f1': sel.cam_link_f1.mean()}
            print(cs, an, run.metrics[f'{cs}_{an}'])


def selftest():
    g = pd.DataFrame({'dur_min_s': [0.0, 5.0, 5.0], 'disp_min': [0.1] * 3, 'pre_dist': [0.2] * 3, 'kde_bw_s': [1.0] * 3,
                      'var_unit_s': [60.0] * 3, 'min_score': [0.5, 0.5, 0.6], 'idf1': [.6, .6, .6]})
    assert pick(g) == {'dur_min_s': 5.0, 'disp_min': 0.1, 'pre_dist': 0.2, 'kde_bw_s': 1.0, 'var_unit_s': 60.0, 'min_score': 0.5}
    e = edge_cells({('cams11', 'gt'): pick(g)})['cams11']
    assert [c[1]['kde_bw_s'] for c in e] == [10.0, 20.0, 1.0] and e[2][1]['pre_dist'] == 0.05 and len(cells({'all': 0})) == 48
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main(sys.argv[1:] == ['--edge'])
