"""Tracklet appearance features from an off-the-shelf ReID model (no training on MTMMC).

    PYTHONPATH=src python -P -m cnt.reid --selftest
    PYTHONPATH=src python -P -m cnt.reid <split/scene> [...]       e.g. train/s01 val/s14
Per GT tracklet (non-ignore, non-black rows of data/derived/<scene>/gt_clean.csv, ids as tracklets.label_rows):
sample N_SAMPLE frames evenly over its rows, crop the whole-body box (clipped to the image; no face handling),
resize to 256x128, embed, L2-normalise each, average, L2-normalise again.
Output: data/features/<scene>/<MODEL>.npy (float32, one row per tracklet in tracklets_gt.csv order; NaN row if no
usable crop) + <MODEL>_ids.txt (tracklet_id per row, checked on load).
"""
import importlib.util
import os
import sys

import cv2
import numpy as np
import pandas as pd
import torch
import yaml

from cnt import ROOT, tracklets

MODEL = 'osnet_ain_x1_0_msmt17'
WEIGHTS = os.path.join(ROOT, 'data', 'models', 'reid', MODEL + '.pth')
N_SAMPLE = 8
MEAN, STD = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)


def build_model(weights=WEIGHTS, device='cuda'):
    # shortcut: load torchreid's osnet_ain.py file directly; `import torchreid` pulls in tensorboard via its engine
    spec = importlib.util.find_spec('torchreid')
    path = os.path.join(spec.submodule_search_locations[0], 'reid', 'models', 'osnet_ain.py')
    m = importlib.util.spec_from_file_location('osnet_ain', path)
    mod = importlib.util.module_from_spec(m)
    m.loader.exec_module(mod)
    net = mod.osnet_ain_x1_0(num_classes=1, pretrained=False, loss='softmax')
    if weights:
        sd = torch.load(weights, map_location='cpu', weights_only=True)
        sd = {k.removeprefix('module.'): v for k, v in sd.get('state_dict', sd).items() if 'classifier' not in k}
        missing, unexpected = net.load_state_dict(sd, strict=False)
        assert not unexpected and all('classifier' in k for k in missing), (missing, unexpected)
    return net.eval().to(device)


def sample_rows(rows, n=N_SAMPLE):
    """rows of one tracklet sorted by frame -> n (or fewer) evenly spaced rows, black frames skipped."""
    r = rows[~rows.flag_black]
    return r.iloc[np.unique(np.linspace(0, len(r) - 1, n).round().astype(int))] if len(r) else r


def crop(img, x, y, w, h):
    H, W = img.shape[:2]
    x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(W, int(round(x + w))), min(H, int(round(y + h)))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return None
    c = cv2.resize(img[y0:y1, x0:x1], (128, 256), interpolation=cv2.INTER_LINEAR)[:, :, ::-1].astype(np.float32) / 255
    return ((c - MEAN) / STD).transpose(2, 0, 1)


@torch.no_grad()
def embed(net, crops, device, bs=128):
    out = [net(torch.from_numpy(np.stack(crops[i:i + bs])).to(device)).float().cpu().numpy() for i in range(0, len(crops), bs)]
    f = np.concatenate(out)
    return f / np.linalg.norm(f, axis=1, keepdims=True)


def tracklet_features(rows, read, net, device):
    """rows: gt rows with tracklet_id; read(cam, frame) -> BGR image. Returns {tracklet_id: feature}."""
    s = pd.concat([sample_rows(g) for _, g in rows.sort_values('frame', kind='stable').groupby('tracklet_id', sort=False)])
    crops, owner = [], []
    for (cam, fr), g in s.groupby(['cam', 'frame']):
        img = read(cam, fr)
        for r in g.itertuples():
            c = crop(img, r.x, r.y, r.w, r.h)
            if c is not None:
                crops.append(c); owner.append(r.tracklet_id)
    f = embed(net, crops, device) if crops else np.zeros((0, 512), np.float32)
    out = {}
    for tid, idx in pd.Series(range(len(owner))).groupby(np.array(owner)).groups.items():
        v = f[list(idx)].mean(0)
        out[tid] = v / np.linalg.norm(v)
    return out


def load(scene):
    d = os.path.join(ROOT, 'data', 'features', scene)
    f = np.load(os.path.join(d, MODEL + '.npy'))
    ids = open(os.path.join(d, MODEL + '_ids.txt')).read().split()
    return pd.DataFrame(f, index=ids)


def main(paths):
    gtc = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'gt_clean.yaml'), encoding='utf-8'))
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    net = build_model(device=device)
    for p in paths:
        scene = p.split('/')[1]
        der = os.path.join(ROOT, 'data', 'derived', scene)
        d = pd.read_csv(os.path.join(der, 'gt_clean.csv'))
        rows, _ = tracklets.label_rows(d[~d.ignore], scene, gtc['tracklet_gap'])
        tr = pd.read_csv(os.path.join(der, 'tracklets_gt.csv'))
        assert set(rows.tracklet_id) == set(tr.tracklet_id)
        rgb = os.path.join(ROOT, 'data', 'MTMMC', p, scene)
        feats = tracklet_features(rows, lambda c, fr: cv2.imread(os.path.join(rgb, c, 'rgb', f'{fr:06d}.jpg')), net, device)
        F = np.stack([feats.get(t, np.full(512, np.nan, np.float32)) for t in tr.tracklet_id]).astype(np.float32)
        out = os.path.join(ROOT, 'data', 'features', scene)
        os.makedirs(out, exist_ok=True)
        np.save(os.path.join(out, MODEL + '.npy'), F)
        open(os.path.join(out, MODEL + '_ids.txt'), 'w').write('\n'.join(tr.tracklet_id) + '\n')
        print(scene, 'tracklets', len(tr), 'without feature', int(np.isnan(F[:, 0]).sum()))


def selftest():
    rows = pd.DataFrame({'frame': range(20), 'flag_black': [False] * 18 + [True] * 2})
    assert sample_rows(rows).frame.tolist() == [0, 2, 5, 7, 10, 12, 15, 17]
    assert sample_rows(rows.head(3)).frame.tolist() == [0, 1, 2]
    img = np.full((100, 200, 3), 128, np.uint8)
    assert crop(img, -10, 90, 30, 40).shape == (3, 256, 128) and crop(img, 199, 10, 5, 5) is None
    net = build_model(weights=None, device='cpu')
    rng = np.random.default_rng(0)
    imgs = {('c01', 0): rng.integers(0, 255, (100, 200, 3), np.uint8), ('c02', 0): rng.integers(0, 255, (100, 200, 3), np.uint8)}
    r = pd.DataFrame({'tracklet_id': ['a', 'a', 'b', 'z'], 'cam': ['c01', 'c01', 'c02', 'c01'], 'frame': [0, 0, 0, 0],
                      'x': [10, 10, 10, 300], 'y': [10, 10, 10, 10], 'w': [40, 40, 40, 5], 'h': [80, 80, 80, 5],
                      'flag_black': [False] * 4})
    f = tracklet_features(r, lambda c, fr: imgs[(c, fr)], net, 'cpu')
    assert set(f) == {'a', 'b'} and abs(np.linalg.norm(f['a']) - 1) < 1e-5 and f['a'].shape == (512,)
    assert float(f['a'] @ f['b']) < 1 - 1e-4   # different crops -> different features
    if os.path.exists(WEIGHTS):
        build_model(device='cpu')   # real weights load with only the classifier missing
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
    else:
        main(sys.argv[1:])
