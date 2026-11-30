"""Predicted tracklet front end for m4-pred-v1 (PLAN_next_20261116.md 3.2 item 4): detector + single-camera tracker instead of
GT tracklets, on the tune scenes and the dev scene only. Post-test, exploratory; m4-v5 is not changed and no test scene is read.
Spec: reports/m4_pred_spec_20261117.md (every value below is fixed there before any output is compared with GT).

    PYTHONPATH=src python -P reports/m4_pred_frontend.py detect <scene> [...]   GPU; label-free; one part file per camera
    PYTHONPATH=src python -P reports/m4_pred_frontend.py track  <scene> [...]   CPU; label-free
    PYTHONPATH=src python -P reports/m4_pred_frontend.py feat   <scene> [...]   GPU; label-free
    PYTHONPATH=src python -P reports/m4_pred_frontend.py map    <scene> [...]   reads GT: identity of each predicted box / tracklet
    PYTHONPATH=src python -P reports/m4_pred_frontend.py --selftest
Output per scene, data/derived/<scene>/pred_m4-pred-v1/ (data/ is not in git; sha256 of every file in the summary csv):
  det_<cam>.csv   frame, x1, y1, x2, y2, conf                 person detections, conf >= DET['conf']
  boxes.csv       cam, frame, gid (= track id), x, y, w, h, tracklet_id, flag_black      boxes of the kept tracklets, clipped
  tracklets.csv   the columns of data/derived/<scene>/tracklets_gt.csv + sx, sy, ex, ey (cnt.nodes.endpoints); gid = track id
  map.csv         tracklet_id, gt_gid (-1: none), purity, n, n_matched, n_ignore       (stage map)
  box_map.csv     cam, frame, tracklet_id, box_gid (-1: none), ign                      (stage map)
and data/features/<scene>/osnet_ain_x1_0_msmt17_pred_m4-pred-v1.npy + _ids.txt (as cnt.reid, one row per tracklets.csv row; a
tracklet without a usable crop is dropped from tracklets.csv and boxes.csv by the feat stage).
detect: Ultralytics YOLO11l, COCO weights (data/models/yolo11l.pt), class person, DET values.
track: Ultralytics BYTETracker with the package's own bytetrack.yaml, one tracker per camera over all frames in order; then
the tracklet rule of the GT front end (cnt.tracklets.build: a track is split where consecutive boxes are more than
tracklet_gap frames apart) and tracklets with fewer than MIN_LEN boxes are dropped with their boxes.
map: a predicted box takes the gid of the non-ignore GT box of its frame with the highest IoU if that IoU >= IOU, else -1;
ign = no such GT box, and IoU >= IOU with an ignore GT row (gid 0 or a duplicate kept as ignore). A tracklet takes the most
frequent gid of its boxes if that gid covers at least PURITY of all its boxes, else -1.
"""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import numpy as np
import pandas as pd
import yaml

from cnt import ROOT, gt as G, nodes, tracklets
from cnt.runlog import sha256_file

VERSION = 'm4-pred-v1'
WEIGHTS = os.path.join(ROOT, 'data', 'models', 'yolo11l.pt')
DET = {'imgsz': 1280, 'conf': 0.1, 'iou': 0.7, 'classes': [0], 'half': True, 'max_det': 300}   # conf = the tracker's low threshold
BATCH = 32
MIN_LEN = 23     # boxes; 1 s at 23 fps
IOU = 0.5        # = the evaluator's threshold (cnt.evaluate.id_measures)
PURITY = 0.5
SCENES = ['s01', 's10', 's11', 's13', 's16', 's18', 's20']   # dev + tune; never s14 / s17 / s19
BOX = ['cam', 'frame', 'gid', 'x', 'y', 'w', 'h']
y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731


def out_dir(scene):
    return os.path.join(ROOT, 'data', 'derived', scene, f'pred_{VERSION}')


def rgb_dir(scene):
    sp = y('splits.yaml')
    p = next(x for k in ('dev', 'tune') for x in sp['scenes'][k] if x.endswith('/' + scene))   # test scenes are not looked up
    return os.path.join(ROOT, 'data', 'MTMMC', p, scene)


def save(df, path):
    df.to_csv(path + '.tmp', index=False)
    os.replace(path + '.tmp', path)


def detect(scene):
    import cv2
    from ultralytics import YOLO
    model, out, pool = YOLO(WEIGHTS), out_dir(scene), ThreadPoolExecutor(8)
    assert model.names[0] == 'person'
    os.makedirs(out, exist_ok=True)
    for cam in G.cameras(rgb_dir(scene)):
        part = os.path.join(out, f'det_{cam}.csv')
        if os.path.exists(part):
            continue
        d = os.path.join(rgb_dir(scene), cam, 'rgb')
        names, rows, t0 = sorted(f for f in os.listdir(d) if f.endswith('.jpg')), [], time.time()
        for i in range(0, len(names), BATCH):
            imgs = list(pool.map(lambda f: cv2.imread(os.path.join(d, f)), names[i:i + BATCH]))
            assert all(im is not None for im in imgs), (scene, cam, i)
            for f, r in zip(names[i:i + BATCH], model.predict(imgs, verbose=False, **DET)):
                b = r.boxes
                rows += [(int(f[:-4]), *xy, c) for xy, c in zip(b.xyxy.cpu().numpy().round(2).tolist(), b.conf.cpu().numpy().round(4).tolist())]
        save(pd.DataFrame(rows, columns=['frame', 'x1', 'y1', 'x2', 'y2', 'conf']), part)
        print(scene, cam, 'frames', len(names), 'boxes', len(rows), 'seconds', round(time.time() - t0), flush=True)


def tracker_args():
    import ultralytics
    return SimpleNamespace(**yaml.safe_load(open(os.path.join(os.path.dirname(ultralytics.__file__), 'cfg', 'trackers', 'bytetrack.yaml'),
                                                 encoding='utf-8')))


def track_camera(det, n_frames, shape):
    """det: frame, x1, y1, x2, y2, conf -> rows (frame, track id, x1, y1, x2, y2) of the tracker's output boxes."""
    from ultralytics.engine.results import Boxes
    from ultralytics.trackers.byte_tracker import BYTETracker
    tr, rows, by = BYTETracker(tracker_args()), [], {f: g for f, g in det.groupby('frame')}
    empty = np.zeros((0, 6))
    for f in range(n_frames):
        g = by.get(f)
        d = empty if g is None else np.c_[g[['x1', 'y1', 'x2', 'y2', 'conf']].to_numpy(), np.zeros(len(g))]
        for t in tr.update(Boxes(d, shape)):   # x1, y1, x2, y2, track id, score, cls, idx
            rows.append((f, int(t[4]), *t[:4]))
    return pd.DataFrame(rows, columns=['frame', 'gid', 'x1', 'y1', 'x2', 'y2'])


def to_tracklets(tb, scene, gtc, black):
    """tb: cam, frame, gid, x1, y1, x2, y2 (tracker output) -> (boxes of the kept tracklets, tracklets with endpoints)."""
    W, H = gtc['frame_w'], gtc['frame_h']
    x1, y1, x2, y2 = tb.x1.clip(0, W), tb.y1.clip(0, H), tb.x2.clip(0, W), tb.y2.clip(0, H)
    b = tb.assign(x=x1, y=y1, w=x2 - x1, h=y2 - y1)[BOX]
    b = b[(b.w > 0) & (b.h > 0)].round(2)
    b = b.assign(vis_ratio=1.0, flag_black=[(c, f) in black for c, f in zip(b.cam, b.frame)])
    rows, _ = tracklets.label_rows(b, scene + 'p', gtc['tracklet_gap'])   # ids '<scene>p-<cam>-<n>': never a GT tracklet id
    keep = rows.groupby('tracklet_id').frame.transform('size') >= MIN_LEN
    rows = rows[keep].reset_index(drop=True)
    tr = tracklets.build(b, scene + 'p', gtc)
    tr = tr[tr.tracklet_id.isin(set(rows.tracklet_id))].assign(scene=scene).reset_index(drop=True)
    return rows, nodes.endpoints(tr, rows)


def track(scene):
    gtc, out = y('gt_clean.yaml'), out_dir(scene)
    ini = dict(l.strip().split('=') for l in open(os.path.join(rgb_dir(scene), 'seqinfo.ini')) if '=' in l)
    n, shape, tb, black = int(ini['seqLength']), (int(ini['imHeight']), int(ini['imWidth'])), [], set()
    assert shape == (gtc['frame_h'], gtc['frame_w'])
    for cam in G.cameras(rgb_dir(scene)):
        det = pd.read_csv(os.path.join(out, f'det_{cam}.csv'))
        assert det.frame.between(0, n - 1).all()
        tb.append(track_camera(det, n, shape).assign(cam=cam))
        black |= {(cam, f) for f in G.black_frames(os.path.join(rgb_dir(scene), cam, 'rgb'), gtc['black_frame_bytes'])}
    rows, tr = to_tracklets(pd.concat(tb, ignore_index=True), scene, gtc, black)
    save(rows[BOX + ['tracklet_id', 'flag_black']], os.path.join(out, 'boxes.csv'))
    save(tr, os.path.join(out, 'tracklets.csv'))
    print(scene, 'tracker boxes', sum(map(len, tb)), 'kept boxes', len(rows), 'tracklets', len(tr), flush=True)


def feat(scene, chunk=400):
    import cv2
    import torch
    from cnt import reid
    out = out_dir(scene)
    rows, tr = pd.read_csv(os.path.join(out, 'boxes.csv')), pd.read_csv(os.path.join(out, 'tracklets.csv'))
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    net, rgb, feats = reid.build_model(device=dev), rgb_dir(scene), {}
    read = lambda c, fr: cv2.imread(os.path.join(rgb, c, 'rgb', f'{fr:06d}.jpg'))  # noqa: E731
    ids = tr.tracklet_id.tolist()
    for i in range(0, len(ids), chunk):   # cnt.reid.tracklet_features holds every crop of its call in memory
        feats.update(reid.tracklet_features(rows[rows.tracklet_id.isin(set(ids[i:i + chunk]))], read, net, dev))
    F = np.stack([feats.get(t, np.full(512, np.nan, np.float32)) for t in ids]).astype(np.float32)
    bad = np.isnan(F[:, 0])
    if bad.any():   # no usable crop (spec, front end step 4): the tracklet and its boxes are dropped here, before any identity is read
        keep = set(np.array(ids)[~bad])
        save(rows[rows.tracklet_id.isin(keep)], os.path.join(out, 'boxes.csv'))
        save(tr[tr.tracklet_id.isin(keep)], os.path.join(out, 'tracklets.csv'))
        ids, F = [t for t in ids if t in keep], F[~bad]
    d = os.path.join(ROOT, 'data', 'features', scene)
    np.save(os.path.join(d, f'{reid.MODEL}_pred_{VERSION}.npy'), F)
    open(os.path.join(d, f'{reid.MODEL}_pred_{VERSION}_ids.txt'), 'w').write('\n'.join(ids) + '\n')
    print(scene, 'tracklets', len(ids), 'dropped without feature', int(bad.sum()), flush=True)


def best_iou(p, g):
    """p: predicted boxes (cam, frame, x, y, w, h); g: GT boxes with gid -> per row of p (gid of the GT box with the highest IoU, that IoU);
    (-1, 0) where the frame has no GT box."""
    m = p.reset_index(drop=True).reset_index().merge(g, on=['cam', 'frame'], suffixes=('', '_g'))
    ix = (np.minimum(m.x + m.w, m.x_g + m.w_g) - np.maximum(m.x, m.x_g)).clip(lower=0)
    iy = (np.minimum(m.y + m.h, m.y_g + m.h_g) - np.maximum(m.y, m.y_g)).clip(lower=0)
    m = m.assign(iou=ix * iy / (m.w * m.h + m.w_g * m.h_g - ix * iy))
    m = m.sort_values(['index', 'iou', 'gid_g'], ascending=[True, False, True], kind='stable').drop_duplicates('index').set_index('index')
    out = pd.DataFrame({'gid': -1, 'iou': 0.0}, index=range(len(p)))
    out.loc[m.index, 'gid'], out.loc[m.index, 'iou'] = m.gid_g.to_numpy(), m.iou.to_numpy()
    return out


def map_ids(rows, gt):
    """rows: predicted boxes with tracklet_id; gt: gt_clean rows (with ignore) -> (box map, tracklet map)."""
    cols = ['cam', 'frame', 'x', 'y', 'w', 'h', 'gid']
    real, ig = best_iou(rows, gt[~gt.ignore][cols]), best_iou(rows, gt[gt.ignore][cols])
    box_gid = np.where(real.iou >= IOU, real.gid, -1)
    bm = rows[['cam', 'frame', 'tracklet_id']].assign(box_gid=box_gid, ign=(box_gid < 0) & (ig.iou.to_numpy() >= IOU))
    n = bm.groupby('tracklet_id').size().rename('n')
    c = bm[bm.box_gid >= 0].groupby(['tracklet_id', 'box_gid']).size().rename('k').reset_index()
    c = c.sort_values(['tracklet_id', 'k', 'box_gid'], ascending=[True, False, True], kind='stable').drop_duplicates('tracklet_id').set_index('tracklet_id')
    tm = pd.DataFrame({'n': n}).join(c).fillna({'k': 0, 'box_gid': -1})
    tm = tm.assign(purity=tm.k / tm.n, n_matched=bm[bm.box_gid >= 0].groupby('tracklet_id').size().reindex(tm.index).fillna(0).astype(int),
                   n_ignore=bm.groupby('tracklet_id').ign.sum().reindex(tm.index).astype(int))
    tm['gt_gid'] = np.where(tm.purity >= PURITY, tm.box_gid, -1).astype(int)
    return bm, tm.reset_index()[['tracklet_id', 'gt_gid', 'purity', 'n', 'n_matched', 'n_ignore']]


def map_scene(scene):
    out = out_dir(scene)
    rows = pd.read_csv(os.path.join(out, 'boxes.csv'))
    bm, tm = map_ids(rows, pd.read_csv(os.path.join(ROOT, 'data', 'derived', scene, 'gt_clean.csv')))
    save(bm, os.path.join(out, 'box_map.csv'))
    save(tm, os.path.join(out, 'map.csv'))
    print(scene, 'tracklets', len(tm), 'with a GT identity', int((tm.gt_gid >= 0).sum()), 'boxes ignored', int(bm.ign.sum()), flush=True)


def summary():
    """sha256 of every front-end file -> reports/m4_pred_frontend_files_<VERSION>.csv (after all stages)."""
    from cnt import reid
    rows = []
    for s in SCENES:
        fs = [os.path.join(out_dir(s), f) for f in sorted(os.listdir(out_dir(s)))] + \
             [os.path.join(ROOT, 'data', 'features', s, f'{reid.MODEL}_pred_{VERSION}{e}') for e in ('.npy', '_ids.txt')]
        rows += [{'scene': s, 'file': os.path.relpath(f, ROOT).replace(os.sep, '/'), 'bytes': os.path.getsize(f), 'sha256': sha256_file(f)} for f in fs]
    rows.append({'scene': '', 'file': 'data/models/yolo11l.pt', 'bytes': os.path.getsize(WEIGHTS), 'sha256': sha256_file(WEIGHTS)})
    pd.DataFrame(rows).to_csv(os.path.join(ROOT, 'reports', f'm4_pred_frontend_files_{VERSION}.csv'), index=False)
    print('files', len(rows))


def selftest():
    gtc = {'frame_w': 100, 'frame_h': 100, 'tracklet_gap': 23, 'border_margin_px': 0, 'velocity_frames': 5}
    # one person walks right for 60 frames with a 30-frame hole (split into two tracklets), a 5-frame false track is dropped
    fr = list(range(0, 25)) + list(range(55, 90))
    tb = pd.DataFrame({'cam': 'c01', 'frame': fr + [3, 4, 5, 6, 7], 'gid': [1] * 60 + [2] * 5, 'x1': [f - 5.0 for f in fr] + [50.0] * 5, 'y1': 10.0,
                       'x2': [f + 5.0 for f in fr] + [60.0] * 5, 'y2': 40.0})
    rows, tr = to_tracklets(tb, 's00', gtc, {('c01', 0)})
    assert tr.n.tolist() == [25, 35] and tr.tracklet_id.str.startswith('s00p-c01-').all() and (tr.scene == 's00').all()
    assert len(rows) == 60 and rows.flag_black.sum() == 1 and rows.x.min() == 0 and abs(tr.sx[1] - 55) < 1e-9 and set(rows.gid) == {1}
    # identity mapping: the first tracklet sits on GT gid 7 for 20 of its 25 boxes -> gid 7; the second lies on an ignore row -> -1, ign
    g = pd.DataFrame([('c01', f, 7, max(f - 5.0, 0), 10.0, 10.0, 30.0, False) for f in range(5, 25)] +
                     [('c01', f, 0, f - 5.0, 10.0, 10.0, 30.0, True) for f in range(55, 90)] +
                     [('c01', f, 9, 80.0, 60.0, 10.0, 30.0, False) for f in range(0, 90)],
                     columns=['cam', 'frame', 'gid', 'x', 'y', 'w', 'h', 'ignore'])
    bm, tm = map_ids(rows, g)
    a, b = tm.set_index('tracklet_id').loc[tr.tracklet_id].itertuples()
    assert (a.gt_gid, a.n, a.n_matched, a.n_ignore) == (7, 25, 20, 0) and abs(a.purity - 0.8) < 1e-12
    assert (b.gt_gid, b.n_matched, b.n_ignore) == (-1, 0, 35) and bm.ign.sum() == 35 and (bm.box_gid == 7).sum() == 20
    # a tracklet split between two people below the purity threshold gets no identity
    g2 = pd.concat([g[g.gid == 7].head(12), g[g.gid == 7].tail(8).assign(gid=8)])
    assert map_ids(rows[rows.frame < 25], g2)[1].gt_gid.tolist() == [-1]
    # tracker: two people on parallel paths keep two ids over 40 frames
    det = pd.DataFrame([(f, 100.0 + 5 * f, y0, 140.0 + 5 * f, y0 + 120, 0.9) for f in range(40) for y0 in (100.0, 500.0)],
                       columns=['frame', 'x1', 'y1', 'x2', 'y2', 'conf'])
    out = track_camera(det, 40, (1080, 1920))
    assert out.gid.nunique() == 2 and len(out) >= 76 and out.groupby('gid').y1.std().max() < 5, out.groupby('gid').size()
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--selftest']:
        selftest()
    elif a == ['summary']:
        summary()
    else:
        assert a[0] in ('detect', 'track', 'feat', 'map') and set(a[1:]) <= set(SCENES) and a[1:], a
        for s in a[1:]:
            {'detect': detect, 'track': track, 'feat': feat, 'map': map_scene}[a[0]](s)
