"""MTMMC GT loading + cleaning (rules in configs/gt_clean.yaml).

    python -P -m cnt.gt --selftest
clean_scene(scene_dir, cfg) -> (DataFrame cam,frame,gid,x,y,w,h,vis_ratio,ignore,flag_lowvis,flag_black,dup_resolved, counts per camera)
x,y,w,h are the clipped box (pixels). gid = gt.txt column 2 (cross-camera identity; never JSON instance_id).
"""
import os, sys

import numpy as np
import pandas as pd
import yaml

from . import ROOT

COLS = ['frame', 'gid', 'x', 'y', 'w', 'h']


def load_cfg(path=os.path.join(ROOT, 'configs', 'gt_clean.yaml')):
    return yaml.safe_load(open(path, encoding='utf-8'))


def cameras(scene_dir):
    return sorted(c for c in os.listdir(scene_dir) if c[0] == 'c' and c[1:].isdigit())


def box_iou(a, b):
    """IoU of two (x, y, w, h) boxes."""
    iw = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    inter = iw * ih
    return inter / (a[2] * a[3] + b[2] * b[3] - inter) if inter > 0 else 0.0


def black_frames(rgb_dir, nbytes):
    """Frame numbers whose jpg has exactly nbytes (directory listing only; None if the rgb dir is absent)."""
    if not os.path.isdir(rgb_dir):
        return None
    return {int(e.name[:-4]) for e in os.scandir(rgb_dir) if e.name.endswith('.jpg') and e.stat().st_size == nbytes}


def clean_camera(raw, cfg, black):
    """raw: DataFrame with COLS (unclipped). Returns (clean df, counts dict)."""
    W, H = cfg['frame_w'], cfg['frame_h']
    n_raw = len(raw)
    d = raw.drop_duplicates()
    n_exact = n_raw - len(d)
    x1, y1 = d.x.clip(0, W), d.y.clip(0, H)
    x2, y2 = (d.x + d.w).clip(0, W), (d.y + d.h).clip(0, H)
    area = (x2 - x1) * (y2 - y1)
    vis = np.where(d.w * d.h > 0, area / (d.w * d.h), 0.0)
    d = d.assign(x=x1, y=y1, w=x2 - x1, h=y2 - y1, vis_ratio=vis.round(4), _area=area)
    n_vis0 = int((d.vis_ratio <= 0).sum())
    if cfg['drop_vis_zero']:
        d = d[d.vis_ratio > 0]
    # differing rows for one (frame, gid) (e.g. s17/c05 gid 54: a second person under the same id): keep the box that
    # continues the gid's track (max IoU with the last kept box; larger area if there is none), keep the rest as ignore rows
    d = d.sort_values('_area', ascending=False, kind='stable').reset_index(drop=True)
    ign = d.gid.isin(cfg.get('ignore_gids', []))  # ignored gids may have many boxes per frame
    conflict = d.duplicated(['frame', 'gid'], keep=False) & ~ign
    losers = []
    for _, g in d[~ign & d.gid.isin(d.gid[conflict])].groupby('gid'):
        last = None
        for _, fr in g.sort_values('frame', kind='stable').groupby('frame', sort=True):
            if len(fr) > 1 and last is not None:
                ious = [box_iou(last, r) for r in fr[['x', 'y', 'w', 'h']].to_numpy()]
                fr = fr.iloc[[int(np.argmax(ious))] + [i for i in range(len(fr)) if i != int(np.argmax(ious))]]
            losers += list(fr.index[1:])
            last = fr[['x', 'y', 'w', 'h']].to_numpy()[0]
    n_dup_diff = len(losers)
    resolved = set(map(tuple, d.loc[conflict, ['frame', 'gid']].to_numpy()))
    d['ignore'] = ign | d.index.isin(losers)
    d = d.sort_values(['gid', 'frame']).drop(columns='_area')
    d['flag_lowvis'] = d.vis_ratio < cfg['low_vis_threshold']
    d['flag_black'] = d.frame.isin(black) if black is not None else False
    d['dup_resolved'] = [(f, g) in resolved for f, g in zip(d.frame, d.gid)] if resolved else False
    counts = {'rows_raw': n_raw, 'exact_duplicate_rows_removed': n_exact, 'vis_zero_rows_dropped': n_vis0,
              'dup_frame_id_rows_ignored': n_dup_diff, 'rows_clean': len(d), 'ignore_rows': int(d.ignore.sum()), 'lowvis_rows': int(d.flag_lowvis.sum()),
              'black_frames': -1 if black is None else len(black), 'rows_on_black_frames': int(d.flag_black.sum())}
    return d, counts


def read_gt(path):
    return pd.read_csv(path, header=None, names=COLS, usecols=range(6),
                       dtype={'frame': np.int32, 'gid': np.int32, 'x': float, 'y': float, 'w': float, 'h': float})


def clean_scene(scene_dir, cfg, rgb_root=None):
    """rgb_root: where to list rgb/*.jpg sizes for black frames (default scene_dir; may be the read-only NAS copy)."""
    out, counts = [], {}
    for cam in cameras(scene_dir):
        black = black_frames(os.path.join(rgb_root or scene_dir, cam, 'rgb'), cfg['black_frame_bytes'])
        d, c = clean_camera(read_gt(os.path.join(scene_dir, cam, 'gt', 'gt.txt')), cfg, black)
        out.append(d.assign(cam=cam)); counts[cam] = c
    df = pd.concat(out, ignore_index=True)
    return df[['cam', 'frame', 'gid', 'x', 'y', 'w', 'h', 'vis_ratio', 'ignore', 'flag_lowvis', 'flag_black', 'dup_resolved']], counts


def selftest():
    cfg = load_cfg()
    raw = pd.DataFrame([
        (0, 1, 10, 10, 100, 200),     # normal
        (0, 1, 10, 10, 100, 200),     # exact duplicate -> removed
        (1, 1, 10, 10, 100, 200),
        (1, 1, 12, 12, 50, 50),       # differing duplicate, smaller -> removed
        (2, 1, -50, 900, 100, 400),   # partly outside: clipped to x 0..50, y 900..1080 -> vis = 50*180/40000
        (3, 2, 2000, 10, 50, 50),     # fully outside -> dropped
        (5, 2, 1900, 0, 40, 100),     # vis 0.5
        (5, 0, 0, 0, 10, 10),         # ignored gid 0: both boxes kept
        (5, 0, 500, 0, 20, 10),
        (10, 3, 100, 100, 50, 100),   # gid 3 track ...
        (11, 3, 102, 100, 50, 100),   # ... continues here
        (11, 3, 900, 500, 200, 300),  # larger box far away (a second person under gid 3) -> kept as ignore row
    ], columns=COLS)
    d, c = clean_camera(raw, cfg, black={5})
    assert c == {'rows_raw': 12, 'exact_duplicate_rows_removed': 1, 'vis_zero_rows_dropped': 1, 'dup_frame_id_rows_ignored': 2,
                 'rows_clean': 10, 'ignore_rows': 4, 'lowvis_rows': 1, 'black_frames': 1, 'rows_on_black_frames': 3}, c
    assert d[d.gid == 0].ignore.all() and d[d.gid != 0].ignore.sum() == 2
    r = d[~d.ignore].set_index(['frame', 'gid'])
    assert r.index.is_unique and r.loc[(11, 3)].x == 102 and r.loc[(11, 3)].dup_resolved
    assert d[(d.gid == 1) & (d.frame == 1) & d.ignore].w.tolist() == [50]
    assert r.loc[(1, 1)].w == 100 and r.loc[(1, 1)].dup_resolved and not r.loc[(0, 1)].dup_resolved
    assert (r.loc[(2, 1)][['x', 'y', 'w', 'h']].tolist() == [0, 900, 50, 180]) and abs(r.loc[(2, 1)].vis_ratio - 0.225) < 1e-9
    assert r.loc[(2, 1)].flag_lowvis and not r.loc[(5, 2)].flag_lowvis and r.loc[(5, 2)].flag_black
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
