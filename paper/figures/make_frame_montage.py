"""Frame montage for the AiC paper (dev scene s01, MTMMC): one worker's consecutive tracklets as image crops, with the
identity letter that A01, the additive prior and the tuned gate (both with the learned topology) give them. Post hoc illustration, frozen m4-v5 values (paper/figures/dump_dev_s01.py capture).

This script reads video frames and writes images of people. The author of this code never views its output; the
human author checks it, decides on blurring, and confirms that the MTMMC licence allows printing frames before the
figure goes into the manuscript. Outputs are gitignored (paper/figures/fig_frames*).

Selection rule (the same as fig_timelines): the worker with the most camera changes on s01 (cams16),
ties by smaller gid; its first N_CROPS tracklets in ORDER; for each tracklet the frame with the largest visible box
(ignore rows excluded). --blur-head blurs the upper fifth of every crop (crude, not a verified de-identification).

    python paper/figures/make_frame_montage.py [--blur-head]
"""
import os
import sys

import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import palette as pal  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
SCRIPTS_DIR = os.path.join(ROOT, 'scripts')
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from site_dataset.deidentify_faces import CoreFaceRedactor  # noqa: E402

D = os.path.join(ROOT, 'data', 'derived', 'paper_figs')
RGB = os.path.join(ROOT, 'data', 'MTMMC', 'train', 's01', 's01')
FPS, N_CROPS, H = 23, 8, 440
ORDER = ['f_start', 'f_end', 'tracklet_id']   # tracklet order of the hand-off evaluation, as in make_effect_figures.py
MM, FULL_W = 1 / 25.4, 190 / 25.4
WS, HS, LET_H = 0.06, 0.08, 4.5 * MM   # gridspec gaps, letter-row height
ROWS = [('A01', 'a01_full'), ('learned + additive', 'em_full'), ('learned + tuned gate', 'em_gatea_full')]


def main(blur=False):
    t = pd.read_csv(os.path.join(D, 's01_tracklets.csv'))
    t = t[t.gid.notna()]
    hand = t.sort_values(ORDER).groupby('gid').cam.apply(lambda c: int((c.to_numpy()[1:] != c.to_numpy()[:-1]).sum()))
    g = sorted(hand.index, key=lambda x: (-hand[x], x))[0]
    tg = t[t.gid == g].sort_values(ORDER).head(N_CROPS).reset_index(drop=True)
    boxes = pd.read_csv(os.path.join(D, 's01_gt_boxes.csv'), usecols=['cam', 'frame', 'x', 'y', 'w', 'h', 'ignore', 'tracklet_id'])
    boxes = boxes[boxes.tracklet_id.isin(tg.tracklet_id) & ~boxes.ignore.astype(bool)]
    redactor = CoreFaceRedactor() if blur else None
    n_face_masks = 0
    crops = []
    for x in tg.itertuples():
        b = boxes[boxes.tracklet_id == x.tracklet_id]
        r = b.loc[(b.w * b.h).idxmax()]
        img = cv2.imread(os.path.join(RGB, r.cam, 'rgb', f'{int(r.frame):06d}.jpg'))
        assert img is not None, (r.cam, r.frame)
        pad = 0.15
        x0, y0 = int(max(0, r.x - pad * r.w)), int(max(0, r.y - pad * r.h))
        x1, y1 = int(min(img.shape[1], r.x + (1 + pad) * r.w)), int(min(img.shape[0], r.y + (1 + pad) * r.h))
        c = img[y0:y1, x0:x1]
        if redactor is not None:
            c, nm = redactor.redact_region(c)
            n_face_masks += nm
        c = cv2.resize(c, (max(1, int(c.shape[1] * H / c.shape[0])), H),
                       interpolation=cv2.INTER_AREA if c.shape[0] > H else cv2.INTER_CUBIC)
        crops.append((cv2.cvtColor(c, cv2.COLOR_BGR2RGB), x, int(r.frame)))
    p = pd.read_csv(os.path.join(D, 's01_pids.csv'), dtype={'pid': str})
    p = p[p.camera_set == 'cams16']
    # column widths follow the crop aspects so every crop shows at one height; the figure height makes each cell fit
    # its crop exactly (GridSpec: cell = ratio * total / (n + gap * (n - 1)) * n / sum(ratios))
    asp = [im.shape[1] / im.shape[0] for im, _, _ in crops]
    n = len(crops)
    rows_h = [FULL_W * n / (n + WS * (n - 1)) / sum(asp)] + [LET_H] * len(ROWS)
    fig = plt.figure(figsize=(FULL_W, sum(rows_h) * (1 + HS * (len(rows_h) - 1) / len(rows_h))))
    gs = fig.add_gridspec(len(rows_h), n, width_ratios=asp, height_ratios=rows_h, wspace=WS, hspace=HS,
                          left=0, right=1, bottom=0, top=1)
    img_axes = []
    for j, (im, x, fr) in enumerate(crops):
        ax = fig.add_subplot(gs[0, j]); ax.imshow(im); ax.set_xticks([]); ax.set_yticks([])
        ax.set_title(f'{x.cam.upper()}  {fr / FPS:.0f} s', fontsize=6)
        img_axes.append(ax)
    for i, (lab, row) in enumerate(ROWS):
        pid = p[p.row == row].set_index('tracklet_id').pid
        letters = {}
        for j, (_, x, _) in enumerate(crops):
            q = pid[x.tracklet_id]
            letters.setdefault(q, chr(ord('A') + len(letters)))
            ax = fig.add_subplot(gs[1 + i, j]); ax.axis('off')
            badge_fc = pal.BADGE_COLORS[(ord(letters[q]) - ord('A')) % len(pal.BADGE_COLORS)]
            ax.text(0.5, 0.5, letters[q], ha='center', va='center', fontsize=7, weight='bold', color=pal.INK,
                    bbox={'boxstyle': 'round,pad=0.25', 'fc': badge_fc, 'alpha': 0.28, 'ec': badge_fc, 'lw': 0.5})
            if j == 0:
                ax.text(-0.15, 0.5, lab, ha='right', va='center', fontsize=6.5, transform=ax.transAxes)
    fig.canvas.draw()
    for ax in img_axes:   # each crop fills its cell: no slack, so all crops share one height
        assert np.allclose(ax.get_window_extent().bounds, ax.images[0].get_window_extent().bounds, atol=1.5), \
            (ax.get_window_extent().bounds, ax.images[0].get_window_extent().bounds)
    name ='fig_frames' + ('_blurhead' if blur else '')
    for ext in ('pdf', 'png'):
        fig.savefig(os.path.join(HERE, f'{name}.{ext}'), bbox_inches='tight', dpi=300)
    plt.close(fig)
    print(f'wrote {name} for worker {int(g)}: tracklets {list(tg.tracklet_id)} (face_masks={n_face_masks})')


if __name__ == '__main__':
    main(blur='--blur-head' in sys.argv[1:])
