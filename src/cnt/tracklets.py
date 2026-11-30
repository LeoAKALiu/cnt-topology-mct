"""GT tracklets: one per (cam, gid) run whose consecutive frames differ by <= tracklet_gap (camera_pairs.py intervals).

    python -P -m cnt.tracklets --selftest
build(gt_clean_df, scene, cfg) -> DataFrame, one row per tracklet:
  tracklet_id, scene, cam, gid, f_start, f_end, n, entry_x/y, exit_x/y (foot point = bottom-centre of the clipped box, px),
  entry_xn/yn, exit_xn/yn (/W, /H), entry_vx/vy, exit_vx/vy (px/frame over the first/last velocity_frames boxes),
  touch_border_start/end, mean_vis, n_black.
"""
import sys

import numpy as np
import pandas as pd

FIELDS = ['tracklet_id', 'scene', 'cam', 'gid', 'f_start', 'f_end', 'n', 'entry_x', 'entry_y', 'exit_x', 'exit_y',
          'entry_xn', 'entry_yn', 'exit_xn', 'exit_yn', 'entry_vx', 'entry_vy', 'exit_vx', 'exit_vy',
          'touch_border_start', 'touch_border_end', 'mean_vis', 'n_black']


def label_rows(df, scene, gap):
    """df sorted by cam, gid, frame with a tracklet_id column (same ids as build())."""
    d = df.sort_values(['cam', 'gid', 'frame'], kind='stable').reset_index(drop=True)
    f = d.frame.to_numpy()
    new = np.r_[True, (d.cam.to_numpy()[1:] != d.cam.to_numpy()[:-1]) | (d.gid.to_numpy()[1:] != d.gid.to_numpy()[:-1])
                | (np.diff(f) > gap)]
    idx = np.cumsum(new) - 1
    return d.assign(tracklet_id=[f'{scene}-{c}-{i:05d}' for c, i in zip(d.cam, idx)]), new


def build(df, scene, cfg):
    W, H, gap, m, k = cfg['frame_w'], cfg['frame_h'], cfg['tracklet_gap'], cfg['border_margin_px'], cfg['velocity_frames']
    d, new = label_rows(df, scene, gap)
    fx = (d.x + d.w / 2).to_numpy()
    fy = (d.y + d.h).to_numpy()
    border = ((d.x <= m) | (d.y <= m) | (d.x + d.w >= W - m) | (d.y + d.h >= H - m)).to_numpy()
    f = d.frame.to_numpy()
    starts = np.flatnonzero(new)
    ends = np.r_[starts[1:], len(d)] - 1
    vis, black = d.vis_ratio.to_numpy(), d.flag_black.to_numpy()
    rows = []
    for i, (s, e) in enumerate(zip(starts, ends)):
        a, b = min(s + k - 1, e), max(e - k + 1, s)  # velocity windows (shorter tracklets use what they have)
        dfa, dfb = max(f[a] - f[s], 1), max(f[e] - f[b], 1)
        rows.append((f'{scene}-{d.cam[s]}-{i:05d}', scene, d.cam[s], int(d.gid[s]), int(f[s]), int(f[e]), int(e - s + 1),
                     fx[s], fy[s], fx[e], fy[e], fx[s] / W, fy[s] / H, fx[e] / W, fy[e] / H,
                     (fx[a] - fx[s]) / dfa, (fy[a] - fy[s]) / dfa, (fx[e] - fx[b]) / dfb, (fy[e] - fy[b]) / dfb,
                     bool(border[s]), bool(border[e]), float(vis[s:e + 1].mean()), int(black[s:e + 1].sum())))
    return pd.DataFrame(rows, columns=FIELDS).round(4)


def selftest():
    cfg = {'frame_w': 100, 'frame_h': 100, 'tracklet_gap': 2, 'border_margin_px': 1, 'velocity_frames': 2}
    df = pd.DataFrame({'cam': ['c01'] * 5 + ['c02'] * 2, 'gid': [1, 1, 1, 1, 1, 1, 1],
                       'frame': [0, 1, 3, 9, 10, 0, 4], 'x': [0, 2, 6, 50, 50, 10, 10], 'y': [10] * 7,
                       'w': [10] * 7, 'h': [20] * 7, 'vis_ratio': [1.0] * 7, 'flag_black': [False] * 6 + [True]})
    t = build(df, 's00', cfg)
    assert t[['cam', 'f_start', 'f_end', 'n']].values.tolist() == [['c01', 0, 3, 3], ['c01', 9, 10, 2],
                                                                     ['c02', 0, 0, 1], ['c02', 4, 4, 1]], t
    r = t.iloc[0]
    assert (r.entry_x, r.entry_y, r.exit_x) == (5, 30, 11) and r.entry_vx == 2 and r.exit_vx == 2 and r.touch_border_start
    assert not r.touch_border_end and t.n_black.tolist() == [0, 0, 0, 1] and t.tracklet_id.is_unique
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
