"""A05: choose tau_sim (R14, thesis 0.7 is for CLEAN), the max event gap (R13, not given) and min_score (R32) on the
tune scenes only, jointly.

Usage: PYTHONPATH=src python -P scripts/m3_tune_a05.py [--selftest]
Leave-one-tune-scene-out, as scripts/m3_tune_min_score.py: for each tune scene, nodes (cnt.nodes) and the inferred
topology (cnt.infer: match events of the other 5 tune scenes, > tau_freq events per node pair) never see the scene
itself; association = joint score as A04 (alpha, w_p/w_t). The (tau_sim, max_gap_s, min_score) with the highest mean
global IDF1 over the 6 tune scenes wins; ties -> smaller min_score, then larger tau_sim, then smaller gap.
Writes reports/m3_tune_a05_grid_<version>.csv (up to v5: m3_tune_a05_grid.csv). One process per (scene, camera set).
"""
import os, sys
from multiprocessing import Pool

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_oracle_topo_only import load_ep  # noqa: E402
from m3_tune_min_score import GRID  # noqa: E402
from cnt import ROOT, assoc, evaluate, infer, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run  # noqa: E402

FPS = 23
TAU_SIM = [0.7, 0.75, 0.8, 0.85, 0.9]
MAX_GAP_S = [15, 30, 60, 120, np.inf]   # GT gaps on tune: median 5.5 / 14.9 s, 99th pct 64 / 82 s (cams16 / cams11)
y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731


def job(arg):
    s, cs = arg
    sp, gtc, cfg = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    tr, d = load_ep(s)
    gt = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hs = [h for h in tune if h != s]
    hist = [load_ep(h)[0] for h in hs]
    gms = nodes.fit(hist)
    trn, feat = nodes.label(gms, tr), reid.load(s)
    cands = [infer.candidates(h[h.cam.isin(cams)].reset_index(drop=True), reid.load(n), FPS, min(TAU_SIM),
                              overlap=cfg.get('overlap', False), reentry=cfg.get('reentry', False))
             for h, n in zip([nodes.label(gms, h) for h in hist], hs)]
    rows = []
    for tau in TAU_SIM:
        for gap in MAX_GAP_S:
            tp = assoc.fit(infer.pairs(cands, tau, gap), {**cfg, 'min_trans': cfg['tau_freq'] + 1})
            t, S = assoc.scores(trn, tp, cams, FPS, feat=feat, alpha=cfg['alpha'], w=(cfg['w_p'], cfg['w_t']))
            for thr in GRID:
                ids = assoc.link(t, S, thr)
                pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
                pid = pid.fillna(ids.astype(str))
                m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']
                h = evaluate.handoff_prf(tr, pid, cams=cams)
                rows.append({'scene': s, 'camera_set': cs, 'tau_sim': tau, 'max_gap_s': gap, 'n_edges': len(tp),
                             'min_score': thr, 'idf1': m['idf1'], 'handoff_p': h['precision'], 'handoff_r': h['recall'],
                             'handoff_f1': h['f1']})
    print(s, cs, 'best IDF1 %.4f' % max(r['idf1'] for r in rows), flush=True)
    return rows


def pick(g):
    """g: grid rows of one camera set -> (tau_sim, max_gap_s, min_score) with max mean IDF1; ties as in the docstring."""
    m = g.groupby(['tau_sim', 'max_gap_s', 'min_score']).idf1.mean().reset_index()
    m = m[m.idf1 >= m.idf1.max() - 1e-12].sort_values(['min_score', 'tau_sim', 'max_gap_s'], ascending=[True, False, True])
    r = m.iloc[0]
    return float(r.tau_sim), float(r.max_gap_s), float(r.min_score)


def main():
    sp, gtc, cfg = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    conf = {'protocol': 'leave-one-tune-scene-out', 'tune': tune, 'tau_sim_grid': TAU_SIM,
            'max_gap_s_grid': [str(x) for x in MAX_GAP_S], 'min_score_grid': GRID.tolist(), 'splits': sp['version'],
            'gt_clean': gtc['version'], **cfg}
    with Run(f"m3_tune_a05_{cfg['version']}", conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M3-tune',
             stage='M3', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        with Pool(12) as pool:
            g = pd.DataFrame([r for rows in pool.map(job, [(s, cs) for s in tune for cs in sp['camera_sets']]) for r in rows])
        g.to_csv(os.path.join(ROOT, 'reports', f"m3_tune_a05_grid_{cfg['version']}.csv"), index=False)   # v5 and earlier: m3_tune_a05_grid.csv
        for cs, gg in g.groupby('camera_set'):
            tau, gap, thr = pick(gg)
            sel = gg[(gg.tau_sim == tau) & (gg.max_gap_s == gap) & (gg.min_score == thr)]
            paper = gg[(gg.tau_sim == 0.7) & np.isinf(gg.max_gap_s)].groupby('min_score').idf1.mean()
            run.metrics[cs] = {'tau_sim': tau, 'max_gap_s': gap, 'min_score': thr, 'mean_idf1': sel.idf1.mean(),
                               'mean_handoff_f1': sel.handoff_f1.mean(), 'mean_n_edges': sel.n_edges.mean(),
                               'thesis_setting_best_mean_idf1': paper.max(), 'thesis_setting_min_score': float(paper.idxmax())}
            print(cs, run.metrics[cs])


def selftest():
    g = pd.DataFrame({'scene': ['a', 'b'] * 4, 'tau_sim': [.8] * 4 + [.9] * 4, 'max_gap_s': [np.inf] * 8,
                      'min_score': [0, 0, .1, .1] * 2, 'idf1': [.5, .5, .6, .6, .6, .6, .6, .6]})
    assert pick(g) == (0.9, np.inf, 0.0)   # three-way tie at 0.6 -> smallest min_score, then larger tau_sim
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main()
