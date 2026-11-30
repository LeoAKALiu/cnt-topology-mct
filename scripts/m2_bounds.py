"""M2 acceptance: evaluator bounds on GT tracklets of one scene (default s01).

Usage: PYTHONPATH=src python -P scripts/m2_bounds.py [scene]     (logged as runs/<date>_m2_bounds_<scene>)
  zero_association: every GT tracklet is its own identity (no cross-camera or re-entry merge) -> lower bound
  gt_identity:      every tracklet gets its GT gid -> must give 1.0
for camera sets cams16 / cams11 and sampling 23 FPS / 1 FPS (frame % 23 == 0).
"""
import glob, os, sys

import pandas as pd
import yaml

from cnt import ROOT, evaluate, tracklets
from cnt.runlog import Run


def main(scene='s01'):
    sp = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'splits.yaml'), encoding='utf-8'))
    gtc = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'gt_clean.yaml'), encoding='utf-8'))
    split = next(s.split('/')[0] for v in sp['scenes'].values() for s in v if s.endswith('/' + scene))
    cfg = {'scene': scene, 'splits': sp['version'], 'gt_clean': gtc['version'], 'iou_thr': 0.5,
           'frame_steps': [1, 23], 'camera_sets': sp['camera_sets']}
    with Run(f"m2_bounds_{scene}_{gtc['version']}", cfg, f'manifests/{scene}_rgb_gt.sha256', experiment_group='M2-bounds', stage='M2',
             gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23;1') as run:
        d = pd.read_csv(os.path.join(ROOT, 'data', 'derived', scene, 'gt_clean.csv'))
        d = d[~d.ignore]  # ignore_gids (gid 0) are not evaluation identities
        tr = pd.read_csv(os.path.join(ROOT, 'data', 'derived', scene, 'tracklets_gt.csv'))
        rows, _ = tracklets.label_rows(d, scene, gtc['tracklet_gap'])
        assert set(rows.tracklet_id) == set(tr.tracklet_id)
        gt = rows.rename(columns={'gid': 'id'})
        preds = {'zero_association': (gt.assign(id=gt.tracklet_id), pd.Series(tr.tracklet_id.values, tr.tracklet_id)),
                 'gt_identity': (gt, pd.Series(tr.gid.values, tr.tracklet_id))}
        for cs, cams in sp['camera_sets'].items():
            for name, (pb, pid) in preds.items():
                h = evaluate.handoff_prf(tr, pid, cams=cams)
                for step in cfg['frame_steps']:
                    m = evaluate.id_measures(gt, pb, cams=cams, frame_step=step)
                    key = f'{cs}/{name}/{23 // step}fps'
                    run.metrics[key] = {'global': m['global'], 'per_camera_pooled_idf1': m['per_camera_pooled']['idf1'],
                                        'handoff': h}
                    print(key, 'global IDF1 %.4f IDP %.4f IDR %.4f | per-camera pooled IDF1 %.4f | handoff F1 %.4f (GT pairs %d)'
                          % (m['global']['idf1'], m['global']['idp'], m['global']['idr'],
                             m['per_camera_pooled']['idf1'], h['f1'], h['n_gt_pairs']))


if __name__ == '__main__':
    main(*sys.argv[1:2])
