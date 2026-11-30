"""Choose the minimum acceptance score (R32, not given in the thesis) on the tune scenes only.

Usage: PYTHONPATH=src python -P scripts/m3_tune_min_score.py
Leave-one-scene-out: for each tune scene, the oracle topology comes from the other 5 tune scenes (never the scene
itself, never dev/test). For each camera set and variant (A01 app_only, A02 topo_only, A03 joint, A04 nodes) the grid value with the highest
mean global IDF1 over the 6 tune scenes wins (ties -> smaller value). Writes reports/m3_tune_min_score_grid_<version>.csv (up to v5: m3_tune_min_score_grid.csv).
"""
import os, sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2_reference_topology import topo  # noqa: E402
from m3_oracle_topo_only import load_ep, variants  # noqa: E402
from cnt import ROOT, assoc, evaluate, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run  # noqa: E402

FPS = 23
GRID = np.round(np.arange(0, 1.0, 0.05), 2)


def pick(g):
    """g: grid rows of one (camera_set, variant) -> chosen min_score (max mean IDF1 over scenes, ties -> smaller)."""
    m = g.groupby('min_score').idf1.mean()
    return float(m.index[m.to_numpy() >= m.max() - 1e-12].min())


def main():
    y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731
    sp, gtc, cfg = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    w = (cfg['w_p'], cfg['w_t'])
    conf = {'protocol': 'leave-one-tune-scene-out', 'tune': tune, 'grid': GRID.tolist(), 'splits': sp['version'],
            'gt_clean': gtc['version'], **cfg}
    rows = []
    with Run(f"m3_tune_min_score_{cfg['version']}", conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M3-tune',
             stage='M3', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        eps = {s: load_ep(s) for s in tune}
        for s in tune:
            (tr, d), feat = eps[s], reid.load(s)
            gt = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
            hist = [eps[h][0] for h in tune if h != s]
            gms = nodes.fit(hist)
            hist_n, trn = [nodes.label(gms, h) for h in hist], nodes.label(gms, tr)
            for cs, cams in sp['camera_sets'].items():
                r = cfg.get('reentry', False)
                o = cfg.get('overlap', False)
                tp = assoc.fit(topo(hist, cams, self_loops=r, overlap=o)['pairs'], cfg)
                tpn = assoc.fit(topo(hist_n, cams, nodes=True, self_loops=r, overlap=o)['pairs'], cfg)
                for var, tv, top, kw in variants(tr, tp, trn, tpn, feat, cfg):
                    t, S = assoc.scores(tv, top, cams, FPS, w=w, **kw)
                    for thr in GRID:
                        ids = assoc.link(t, S, thr)
                        pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
                        pid = pid.fillna(ids.astype(str))
                        m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']
                        h = evaluate.handoff_prf(tr, pid, cams=cams)
                        rows.append({'scene': s, 'camera_set': cs, 'variant': var, 'min_score': thr, 'idf1': m['idf1'],
                                     'handoff_p': h['precision'], 'handoff_r': h['recall'], 'handoff_f1': h['f1']})
                    print(s, cs, var, 'best IDF1 %.4f' % max(r['idf1'] for r in rows[-len(GRID):]), flush=True)
        g = pd.DataFrame(rows)
        g.to_csv(os.path.join(ROOT, 'reports', f"m3_tune_min_score_grid_{cfg['version']}.csv"), index=False)   # v5 and earlier: m3_tune_min_score_grid.csv
        for (cs, var), gg in g.groupby(['camera_set', 'variant']):
            thr = pick(gg)
            mean = gg[gg.min_score == thr].mean(numeric_only=True)
            run.metrics[f'{cs}/{var}'] = {'min_score': thr, 'mean_idf1': mean.idf1, 'mean_handoff_f1': mean.handoff_f1,
                                         'mean_idf1_at_0': gg[gg.min_score == 0].idf1.mean()}
            print(cs, var, 'min_score', thr, '| mean IDF1 %.4f (at 0: %.4f) | mean handoff F1 %.3f' % (
                mean.idf1, run.metrics[f'{cs}/{var}']['mean_idf1_at_0'], mean.handoff_f1))


def selftest():
    g = pd.DataFrame({'scene': ['a', 'b'] * 3, 'min_score': [0, 0, .1, .1, .2, .2], 'idf1': [.5, .5, .6, .7, .7, .6]})
    assert pick(g) == 0.1   # 0.1 and 0.2 tie at mean 0.65 -> smaller
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main()
