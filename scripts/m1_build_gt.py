"""M1.3-M1.4: clean GT + build GT tracklets for MTMMC scenes; check against the step-0 statistics.

Usage: PYTHONPATH=src python -P scripts/m1_build_gt.py <split/scene> ...     (e.g. train/s01 val/s14)
       PYTHONPATH=src python -P scripts/m1_build_gt.py --selftest
Reads data/MTMMC/<split>/<scene>/<scene>/cXX/gt/gt.txt; black frames from the rgb listing (NAS dir if extracted,
else the local copy). Writes data/derived/<scene>/{gt_clean.csv,tracklets_gt.csv,gt_clean_counts.csv} and
reports/gt_clean_summary.csv (one row per scene x camera, rebuilt from all data/derived/*/gt_clean_counts.csv).
Tracklets exclude ignore_gids (gid 0). Check (on tracklets incl. ignored gids): gid count = inventory_scenes.gt_unique_ids;
transitions via camera_pairs.transitions = reports/camera_pair_<scene>_pairs.csv (when that file exists).
"""
import csv, glob, json, os, sys
from collections import defaultdict

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camera_pairs  # noqa: E402
from cnt import ROOT, gt, tracklets  # noqa: E402

NAS = r'<MTMMC_RAW_ROOT>'


def transitions_from(tr):
    ivs = defaultdict(list)
    for r in tr.itertuples():
        ivs[r.gid].append((r.f_start, r.f_end, r.cam))
    return camera_pairs.transitions(ivs)[0]


def run(split, scene, cfg):
    sd = os.path.join(ROOT, 'data', 'MTMMC', split, scene, scene)
    nas = os.path.join(NAS, split, scene, scene)
    df, counts = gt.clean_scene(sd, cfg, rgb_root=nas if os.path.isdir(nas) else None)
    tr = tracklets.build(df[~df.ignore], scene, cfg)
    tr_all = tracklets.build(df, scene, cfg)  # incl. ignored gids, only to compare with the step-0 statistics
    out = os.path.join(ROOT, 'data', 'derived', scene)
    os.makedirs(out, exist_ok=True)
    df.to_csv(os.path.join(out, 'gt_clean.csv'), index=False)
    tr.to_csv(os.path.join(out, 'tracklets_gt.csv'), index=False)
    pd.DataFrame([{'scene': scene, 'cam': c, **v} for c, v in counts.items()]).to_csv(
        os.path.join(out, 'gt_clean_counts.csv'), index=False)
    inv = {r['scene']: r for r in csv.DictReader(open(os.path.join(ROOT, 'manifests', 'inventory_scenes.csv'), encoding='utf-8'))}
    trans, trans_all = transitions_from(tr), transitions_from(tr_all)
    res = {'scene': scene, 'cameras': len(counts), 'gids': int(df[~df.ignore].gid.nunique()),
           'gids_incl_ignored': int(df.gid.nunique()), 'gids_inventory': int(inv[scene]['gt_unique_ids']),
           'tracklets': len(tr), 'tracklets_ignored_gids': len(tr_all) - len(tr),
           'gids_in_2plus_cams_incl_ignored': int((df.groupby('gid').cam.nunique() >= 2).sum()),
           'gids_2plus_inventory': int(inv[scene]['ids_in_2plus_cams']),
           'transitions': sum(map(len, trans.values())), 'transitions_incl_ignored': sum(map(len, trans_all.values())),
           **{k: sum(c[k] for c in counts.values()) for k in next(iter(counts.values())) if k != 'black_frames'}}
    pairs = os.path.join(ROOT, 'reports', f'camera_pair_{scene}_pairs.csv')
    if os.path.exists(pairs):
        ref = {(r['cam_a'], r['cam_b']): int(r['n_transitions_a_to_b']) for r in csv.DictReader(open(pairs, encoding='utf-8'))}
        diff = {f'{a}->{b}': (len(trans_all.get((a, b), [])), n) for (a, b), n in ref.items() if len(trans_all.get((a, b), [])) != n}
        res['transition_pairs_differing_from_step0'] = diff
    return res


def summary():
    rows = pd.concat([pd.read_csv(p) for p in sorted(glob.glob(os.path.join(ROOT, 'data', 'derived', '*', 'gt_clean_counts.csv')))])
    rows.to_csv(os.path.join(ROOT, 'reports', 'gt_clean_summary.csv'), index=False)


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        gt.selftest(); tracklets.selftest(); sys.exit()
    cfg = gt.load_cfg()
    for arg in sys.argv[1:]:
        print(json.dumps(run(*arg.split('/'), cfg)), flush=True)
    summary()
