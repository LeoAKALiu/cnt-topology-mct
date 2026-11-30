"""De-identified visual result figure for Section 7 (`site-study-v1`):
shows real construction-site camera scenes and cross-camera worker links
using pre-redacted `precise_face_ensemble_v4` ensemble elliptical irreversible masks
and scrubbed calendar/project OSD overlays from `data/site_dataset_v1_open_deid/`.

Outputs (gitignored locally until author visual verification):
  paper/figures/fig_site_workers_blurhead.pdf
  paper/figures/fig_site_workers_blurhead.png

Strict privacy/safety guardrail:
  - Reads ONLY pre-redacted `precise_face_ensemble_v4` images from `data/site_dataset_v1_open_deid/`.
  - AI agents never open or view the generated images/PDFs; human author checks visually,
    while this script verifies mathematically that zero text/axes bounding boxes overlap.
"""
import json
import os
import sys

import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import palette as pal  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OPEN_DEID_DIR = os.path.join(ROOT, 'data', 'site_dataset_v1_open_deid')

FIG_W_MM = 190.0
MM = 1.0 / 25.4
CELL_W, CELL_H = 112, 224
LETTERBOX_BGR = np.array([46, 38, 34])   # padding colour of extract_seq_crops.letterbox_full_cell
GUTTER_PX = 8
X0, X1 = 2.0, 188.0     # text-width margins (mm)
STRIP_GAP, ARROW_GAP = 5.0, 7.0

GREEN = pal.TRUE_SAME
VERM = pal.FALSE_DIFF
BLUE = pal.UNVERIFIED
GREY = pal.MUTED_INK

plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 7.0,
    'axes.titlesize': 6.6,
    'axes.labelsize': 6.4,
    'pdf.fonttype': 42,
    'savefig.dpi': 300,
})


def load_open_deid_ctx(site_code: str, fname: str) -> np.ndarray:
    """Load pre-redacted viz/ctx image (270x960) and trim top 20 px title banner -> 250x960 RGB."""
    ctx_path = os.path.join(OPEN_DEID_DIR, site_code, 'viz', 'ctx', fname)
    bgr = cv2.imread(ctx_path)
    assert bgr is not None and bgr.shape == (270, 960, 3), (ctx_path, None if bgr is None else bgr.shape)
    return cv2.cvtColor(bgr[20:, :, :], cv2.COLOR_BGR2RGB)


def load_open_deid_seq_strip(site_code: str, fname: str, max_cells: int = 5) -> np.ndarray:
    """Load pre-redacted viz/seq strip, sample up to max_cells evenly spaced cells, cut each cell's letterbox
    padding and scale the crop to CELL_H, joined by white gutters (every crop shown at one height)."""
    seq_path = os.path.join(OPEN_DEID_DIR, site_code, 'viz', 'seq', fname)
    bgr = cv2.imread(seq_path)
    assert bgr is not None and bgr.shape[0] == CELL_H and bgr.shape[1] >= CELL_W, (seq_path, None if bgr is None else bgr.shape)
    k = bgr.shape[1] // CELL_W
    sel = np.unique(np.linspace(0, k - 1, min(max_cells, k)).round().astype(int))
    out = []
    for idx in sel:
        c = bgr[:, idx * CELL_W:(idx + 1) * CELL_W]
        fg = np.abs(c.astype(int) - LETTERBOX_BGR).max(axis=2) > 12
        rows, cols = np.flatnonzero(fg.mean(axis=1) > 0.05), np.flatnonzero(fg.mean(axis=0) > 0.05)
        assert len(rows) and len(cols), (seq_path, idx)
        t, b, l, r = rows[0], CELL_H - 1 - rows[-1], cols[0], CELL_W - 1 - cols[-1]
        # letterbox_full_cell centres the crop and fills one side, so padding is symmetric (up to a few px of JPEG
        # ringing) and zero on one axis; anything else means dark crop content was taken for padding
        assert abs(t - b) <= 4 and abs(l - r) <= 4 and min(t, b, l, r) <= 1, (seq_path, idx, t, b, l, r)
        c = c[t:CELL_H - b, l:CELL_W - r]
        if out:
            out.append(np.full((CELL_H, GUTTER_PX, 3), 255, dtype=np.uint8))
        out.append(cv2.resize(c, (round(c.shape[1] * CELL_H / c.shape[0]), CELL_H), interpolation=cv2.INTER_CUBIC))
    return cv2.cvtColor(np.hstack(out), cv2.COLOR_BGR2RGB)


def add_mm_axes(fig: plt.Figure, x_mm: float, top_mm: float, w_mm: float, h_mm: float, edge: str) -> plt.Axes:
    """Axes whose top edge sits top_mm below the figure top, framed in the edge colour."""
    fig_h = fig.get_figheight() / MM
    ax = fig.add_axes([x_mm / FIG_W_MM, 1.0 - (top_mm + h_mm) / fig_h, w_mm / FIG_W_MM, h_mm / fig_h])
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor(edge)
        sp.set_linewidth(1.2)
    return ax


def _bbox_overlaps(a, b, tol_px: float = 0.5) -> bool:
    return (
        min(a.x1, b.x1) - max(a.x0, b.x0) > tol_px
        and min(a.y1, b.y1) - max(a.y0, b.y0) > tol_px
    )


def verify_no_overlaps(fig: plt.Figure, text_artists: list, axes_list: list[plt.Axes]) -> None:
    fig.canvas.draw()
    ren = fig.canvas.get_renderer()
    t_bbs = [(t.get_text(), t.get_window_extent(ren)) for t in text_artists if t.get_text().strip()]
    ax_bbs = [ax.get_window_extent(ren) for ax in axes_list]

    for i in range(len(t_bbs)):
        txt_i, b_i = t_bbs[i]
        assert b_i.x0 >= 0.0 and b_i.x1 <= fig.bbox.x1 + 1.0, (txt_i, b_i.bounds, fig.bbox.bounds)
        assert b_i.y0 >= 0.0 and b_i.y1 <= fig.bbox.y1 + 1.0, (txt_i, b_i.bounds, fig.bbox.bounds)
        for j in range(i + 1, len(t_bbs)):
            txt_j, b_j = t_bbs[j]
            assert not _bbox_overlaps(b_i, b_j), f'Text overlap: {txt_i!r} ({b_i.bounds}) vs {txt_j!r} ({b_j.bounds})'
        for k, ax_b in enumerate(ax_bbs):
            assert not _bbox_overlaps(b_i, ax_b), f'Text/axes overlap: {txt_i!r} ({b_i.bounds}) vs ax[{k}] ({ax_b.bounds})'


def main():
    audit_path = os.path.join(OPEN_DEID_DIR, 'deid_audit_summary.json')
    audit = json.load(open(audit_path, encoding='utf-8'))
    assert audit.get('upgrade') in ('precise_face_ensemble_v3', 'precise_face_ensemble_v4'), audit.get('upgrade')

    # Panel (a): 3 site IN/OUT camera views (960x250 each)
    ctx_specs = [
        ('site-SH (Gate road, L32858653)', 'site-SH', 'site-SH__L32858653__t00330.jpg'),
        ('site-JN (Outdoor yard, ch11)', 'site-JN', 'site-JN__ch11__t00016.jpg'),
        ('site-XA (Workface ctrl, AF5939247)', 'site-XA', 'site-XA__AF5939247__t00139.jpg'),
    ]
    ctx_imgs = [(title, load_open_deid_ctx(sc, fn)) for title, sc, fn in ctx_specs]

    # Panel (b): site-SH query vs TP and same-PPE distractor (5 cells each)
    img_q = load_open_deid_seq_strip('site-SH', 'site-SH__L32858653__t00330.jpg', max_cells=5)
    img_tp = load_open_deid_seq_strip('site-SH', 'site-SH__L32859255__t00117.jpg', max_cells=5)
    img_fp = load_open_deid_seq_strip('site-SH', 'site-SH__L32859255__t00113.jpg', max_cells=5)

    # Panel (c): site-JN corridor SAME (Stage 2 & Learned-plain topology TP; missed by full topology) vs DIFF distractor
    img_jn_tp_a = load_open_deid_seq_strip('site-JN', 'site-JN__ch11__t00016.jpg', max_cells=4)
    img_jn_tp_b = load_open_deid_seq_strip('site-JN', 'site-JN__ch16__t00028.jpg', max_cells=4)
    img_jn_fp_a = load_open_deid_seq_strip('site-JN', 'site-JN__ch14__t00387.jpg', max_cells=4)
    img_jn_fp_b = load_open_deid_seq_strip('site-JN', 'site-JN__ch12__t00055.jpg', max_cells=4)

    def asp(im):
        return im.shape[1] / im.shape[0]

    rows_b = [  # (label, strip, colour); same words as before, line breaks only
        ('Query exit: L32858653\n(t00330, 18.6 s)', img_q, BLUE),
        ('Cand. t00117 (+5.2 s) — SAME\nLearned+add: TP | Gate & A01: Missed', img_tp, GREEN),
        ('Distr. t00113 (+4.0 s) — DIFF\nLearned+add & A01: Rej. | Gate: FP', img_fp, VERM),
    ]
    rows_c = [  # (label, exit-camera strip, entry-camera strip, colour)
        ('ch11 -> ch16 (+42.8 s) — SAME (Stage 2; plain topology only)', img_jn_tp_a, img_jn_tp_b, GREEN),
        ('ch14 -> ch12 (+57.6 s) — DIFF (Learned+add rej.; Gate FP)', img_jn_fp_a, img_jn_fp_b, VERM),
    ]
    # one crop height (sh, mm) for every strip: the three (b) strips side by side fill the text width
    sh = (X1 - X0 - 2 * STRIP_GAP) / sum(asp(im) for _, im, _ in rows_b)
    for _, im_a, im_b, _ in rows_c:
        assert X0 + (asp(im_a) + asp(im_b)) * sh + ARROW_GAP <= X1, ('(c) row wider than the text width', sh)
    a_w = (X1 - X0 - 2 * 3.5) / 3
    a_h = a_w / asp(ctx_imgs[0][1])

    # vertical stack in mm from the figure top; a text's y is its bottom edge
    y_a_head = 5.0
    y_a_title = y_a_head + 4.0
    y_a_img = y_a_title + 0.6
    y_b_head = y_a_img + a_h + 6.0
    y_b_lab = y_b_head + 6.4
    y_b_img = y_b_lab + 0.8
    y_c_head = y_b_img + sh + 6.0
    y_c_lab = [y_c_head + 3.6, y_c_head + 3.6 + 0.8 + sh + 3.8]
    y_note = y_c_lab[1] + 0.8 + sh + 3.6
    fig_h = y_note + 1.5

    fig = plt.figure(figsize=(FIG_W_MM * MM, fig_h * MM))
    all_texts = []
    all_axes = []

    def ftext(x_mm: float, top_mm: float, s: str, **kw):
        t = fig.text(x_mm / FIG_W_MM, 1.0 - top_mm / fig_h, s, **{'va': 'bottom', **kw})
        all_texts.append(t)
        return t

    def strip(x_mm: float, top_mm: float, im: np.ndarray, edge: str) -> float:
        ax = add_mm_axes(fig, x_mm, top_mm, asp(im) * sh, sh, edge)
        ax.imshow(im)
        all_axes.append(ax)
        return x_mm + asp(im) * sh

    head = dict(fontsize=7.3, fontweight='bold', color='#222222', ha='left')
    lab = dict(fontsize=5.9, fontweight='bold', ha='left')

    # ---------------- (a) entry / exit camera views
    ftext(X0, y_a_head,
          '(a) De-identified entry / exit camera views across site-SH, site-JN, and site-XA (left: IN, right: OUT)', **head)
    for i, (title, im) in enumerate(ctx_imgs):
        x = X0 + i * (a_w + 3.5)
        all_axes.append(add_mm_axes(fig, x, y_a_img, a_w, a_h, GREY))
        all_axes[-1].imshow(im)
        ftext(x + a_w / 2.0, y_a_title, title, fontsize=6.4, color='#222222', ha='center')

    # ---------------- (b) query, recovered candidate and distractor side by side
    ftext(X0, y_b_head,
          '(b) site-SH blinded-census hand-off (L32858653 -> L32859255): recovered link vs. same-PPE distractor', **head)
    x = X0
    for label, im, col in rows_b:
        ftext(x, y_b_lab, label, color=col, **lab)
        x = strip(x, y_b_img, im, col) + STRIP_GAP

    # ---------------- (c) one row per camera pair: exit-camera strip -> entry-camera strip
    ftext(X0, y_c_head, '(c) site-JN sparse-yard examples: empirical corridor (Stage 2) vs. rejected false hand-off', **head)
    for (label, im_a, im_b, col), y in zip(rows_c, y_c_lab):
        ftext(X0, y, label, color=col, **lab)
        x = strip(X0, y + 0.8, im_a, col)
        ftext(x + ARROW_GAP / 2.0, y + 0.8 + sh / 2.0, '→', fontsize=9, color=col, ha='center', va='center')
        strip(x + ARROW_GAP, y + 0.8, im_b, col)

    ftext(X0, y_note, 'Each strip: evenly sampled face-redacted crops of one tracklet (5 in b, 4 per camera in c), '
          'letterbox padding trimmed, every crop scaled to the same height.', fontsize=6.0, color='#333333', ha='left')

    verify_no_overlaps(fig, all_texts, all_axes)

    for ext in ('pdf', 'png'):
        out_p = os.path.join(HERE, f'fig_site_workers_blurhead.{ext}')
        fig.savefig(out_p, bbox_inches='tight', pad_inches=0.04, dpi=300)
        assert os.path.exists(out_p) and os.path.getsize(out_p) > 50_000, (out_p, os.path.getsize(out_p))
        print(f'wrote {out_p} ({os.path.getsize(out_p)} bytes, {audit.get("upgrade")})')
    plt.close(fig)


if __name__ == '__main__':
    main()
