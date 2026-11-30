"""A07: choose min_score (R32) on the tune scenes for A05 + overlap merge nodes (cnt.infer overlap=True).

Usage: PYTHONPATH=src python -P scripts/m3_tune_a07.py
Leave-one-tune-scene-out as scripts/m3_tune_a05.py; tau_sim / max gap / tau_freq frozen from A05 (configs infer), no new
parameter. Picks the min_score with the highest mean global IDF1 (ties -> smaller, m3_tune_min_score.pick).
Writes reports/m3_tune_a07_grid_<version>.csv (up to v5: m3_tune_a07_grid.csv). One process per (scene, camera set).
"""
import os, sys
from multiprocessing import Pool

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_oracle_topo_only import load_ep  # noqa: E402
from m3_tune_a05 import FPS, y  # noqa: E402
from m3_tune_min_score import GRID, pick  # noqa: E402
from cnt import ROOT, assoc, evaluate, infer, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run  # noqa: E402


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
    tp = assoc.fit(infer.pairs([infer.candidates(h, reid.load(n), FPS, a5['tau_sim'], overlap=True, reentry=cfg.get('reentry', False)) for h, n in zip(hc, hs)],
                               a5['tau_sim'], a5['max_gap_s']), {**cfg, 'min_trans': cfg['tau_freq'] + 1})
    t, S = assoc.scores(trn, tp, cams, FPS, feat=feat, alpha=cfg['alpha'], w=(cfg['w_p'], cfg['w_t']))
    rows = []
    for thr in GRID:
        ids = assoc.link(t, S, thr)
        pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
        pid = pid.fillna(ids.astype(str))
        m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']
        h = evaluate.handoff_prf(tr, pid, cams=cams)
        rows.append({'scene': s, 'camera_set': cs, 'n_edges': len(tp), 'n_signed_edges': sum(e.signed for e in tp.values()),
                     'min_score': thr, 'idf1': m['idf1'], 'handoff_p': h['precision'], 'handoff_r': h['recall'],
                     'handoff_f1': h['f1']})
    print(s, cs, 'edges', len(tp), 'signed', rows[0]['n_signed_edges'], 'best IDF1 %.4f' % max(r['idf1'] for r in rows), flush=True)
    return rows


def main():
    sp, gtc, cfg = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    conf = {'protocol': 'leave-one-tune-scene-out', 'tune': tune, 'min_score_grid': GRID.tolist(), 'splits': sp['version'],
            'gt_clean': gtc['version'], **cfg}
    with Run(f"m3_tune_a07_{cfg['version']}", conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M3-tune',
             stage='M3', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        with Pool(12) as pool:
            g = pd.DataFrame([r for rows in pool.map(job, [(s, cs) for s in tune for cs in sp['camera_sets']]) for r in rows])
        g.to_csv(os.path.join(ROOT, 'reports', f"m3_tune_a07_grid_{cfg['version']}.csv"), index=False)   # v5 and earlier: m3_tune_a07_grid.csv
        for cs, gg in g.groupby('camera_set'):
            thr = pick(gg)
            sel = gg[gg.min_score == thr]
            run.metrics[cs] = {'min_score': thr, 'mean_idf1': sel.idf1.mean(), 'mean_handoff_f1': sel.handoff_f1.mean(),
                               'mean_n_edges': sel.n_edges.mean(), 'mean_n_signed_edges': sel.n_signed_edges.mean()}
            print(cs, run.metrics[cs])


if __name__ == '__main__':
    main()
