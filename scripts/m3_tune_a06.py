"""A06: choose theta_rel (R21; thesis 0.4 was set for its own, unpublished f) and min_score (R32) on the tune scenes.

Usage: PYTHONPATH=src python -P scripts/m3_tune_a06.py [--selftest]
Leave-one-tune-scene-out as scripts/m3_tune_a05.py. A05 topology with its frozen tau_sim / max gap (configs infer), then
cnt.weak reliability on the 5 history scenes and removal of edges with f < theta_rel. The (theta_rel, min_score) with the
highest mean global IDF1 over the 6 tune scenes wins; ties -> smaller min_score, then smaller theta_rel (fewer removals).
Writes reports/m3_tune_a06_grid_<version>.csv (up to v5: m3_tune_a06_grid.csv). One process per (scene, camera set).
"""
import os, sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_oracle_topo_only import load_ep  # noqa: E402
from m3_tune_a05 import FPS, y  # noqa: E402
from m3_tune_min_score import GRID  # noqa: E402
from cnt import assoc, evaluate, infer, nodes, reid, tracklets, weak  # noqa: E402
from cnt import ROOT  # noqa: E402
from cnt.runlog import Run  # noqa: E402

THETA = np.round(np.arange(0.4, 0.76, 0.05), 2)


def job(arg):
    s, cs = arg
    sp, gtc, cfg = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml')
    tune, cams, a5 = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs], cfg['infer'][cs]
    tr, d = load_ep(s)
    gt = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hs = [h for h in tune if h != s]
    hist = [load_ep(h)[0] for h in hs]
    gms = nodes.fit(hist)
    trn, feat = nodes.label(gms, tr), reid.load(s)
    hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in (nodes.label(gms, h) for h in hist)]
    tpi = assoc.fit(infer.pairs([infer.candidates(h, reid.load(n), FPS, a5['tau_sim'], overlap=cfg.get('overlap', False), reentry=cfg.get('reentry', False)) for h, n in zip(hc, hs)],
                                a5['tau_sim'], a5['max_gap_s']), {**cfg, 'min_trans': cfg['tau_freq'] + 1})
    rel = weak.reliability(tpi, hc, FPS, cfg['tau_freq'], a5['max_gap_s'])
    rows = []
    for th in THETA:
        tp = weak.prune(tpi, rel, th)
        t, S = assoc.scores(trn, tp, cams, FPS, feat=feat, alpha=cfg['alpha'], w=(cfg['w_p'], cfg['w_t']))
        for thr in GRID:
            ids = assoc.link(t, S, thr)
            pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
            pid = pid.fillna(ids.astype(str))
            m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']
            h = evaluate.handoff_prf(tr, pid, cams=cams)
            rows.append({'scene': s, 'camera_set': cs, 'theta_rel': th, 'n_edges_a05': len(tpi), 'n_edges': len(tp),
                         'min_score': thr, 'idf1': m['idf1'], 'handoff_p': h['precision'], 'handoff_r': h['recall'],
                         'handoff_f1': h['f1']})
    print(s, cs, 'best IDF1 %.4f' % max(r['idf1'] for r in rows), flush=True)
    return rows


def pick(g):
    m = g.groupby(['theta_rel', 'min_score']).idf1.mean().reset_index()
    r = m[m.idf1 >= m.idf1.max() - 1e-12].sort_values(['min_score', 'theta_rel']).iloc[0]
    return float(r.theta_rel), float(r.min_score)


def main():
    sp, gtc, cfg = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    conf = {'protocol': 'leave-one-tune-scene-out', 'tune': tune, 'theta_rel_grid': THETA.tolist(),
            'min_score_grid': GRID.tolist(), 'weak_W_S': weak.W_S, 'splits': sp['version'], 'gt_clean': gtc['version'], **cfg}
    with Run(f"m3_tune_a06_{cfg['version']}", conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M3-tune',
             stage='M3', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        with Pool(12) as pool:
            g = pd.DataFrame([r for rows in pool.map(job, [(s, cs) for s in tune for cs in sp['camera_sets']]) for r in rows])
        g.to_csv(os.path.join(ROOT, 'reports', f"m3_tune_a06_grid_{cfg['version']}.csv"), index=False)   # v5 and earlier: m3_tune_a06_grid.csv
        for cs, gg in g.groupby('camera_set'):
            th, thr = pick(gg)
            sel = gg[(gg.theta_rel == th) & (gg.min_score == thr)]
            paper = gg[gg.theta_rel == 0.4].groupby('min_score').idf1.mean()
            run.metrics[cs] = {'theta_rel': th, 'min_score': thr, 'mean_idf1': sel.idf1.mean(),
                               'mean_handoff_f1': sel.handoff_f1.mean(), 'mean_n_edges': sel.n_edges.mean(),
                               'mean_n_edges_a05': sel.n_edges_a05.mean(), 'theta_0.4_best_mean_idf1': paper.max(),
                               'theta_0.4_min_score': float(paper.idxmax())}
            print(cs, run.metrics[cs])


def selftest():
    g = pd.DataFrame({'scene': ['a', 'b'] * 3, 'theta_rel': [.4, .4, .5, .5, .6, .6], 'min_score': [.1] * 6,
                      'idf1': [.5, .5, .6, .6, .6, .6]})
    assert pick(g) == (0.5, 0.1)   # 0.5 and 0.6 tie -> smaller theta_rel
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main()
