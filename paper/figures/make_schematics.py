"""Schematic figures: research overview and algorithm overview (no data except the cell verdicts of the overview,
read from reports/m4_test_verdicts_m4-v5_cells.csv). Illustrative curves are drawn from formulas, not from data.

    python paper/figures/make_schematics.py
"""
import os
import sys
import textwrap

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle, Wedge  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import figcheck  # noqa: E402
import palette as pal  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
MM, FULL_W = 1 / 25.4, 190 / 25.4
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 6.3, 'pdf.fonttype': 42, 'savefig.dpi': 300,
                     'mathtext.fontset': 'dejavusans'})
BLUE, ORANGE, GREEN, VERM, SKY, PURPLE, GREY = (
    pal.ADDITIVE, pal.UNSURE_WARN, pal.TRUE_SAME, pal.GATE, pal.UNVERIFIED, pal.ORACLE, pal.MUTED_INK
)
CELLS = [('cams11', 'full'), ('cams11', 'plain'), ('cams16', 'full'), ('cams16', 'plain')]
CODE = {'holds': 'N', 'undecided': 'U', 'refuted': 'R', 'higher': 'H', 'lower': 'L', 'undistinguished': 'D'}
CCOL = {'N': pal.TRUE_BG, 'H': pal.TRUE_BG, 'U': pal.NEUTRAL_CELL, 'D': pal.NEUTRAL_CELL, 'L': pal.FALSE_BG, 'R': pal.FALSE_BG}


def canvas(h_mm):
    fig, ax = plt.subplots(figsize=(FULL_W, h_mm * MM))
    ax.set_position((0, 0, 1, 1)); ax.set_xlim(0, 190); ax.set_ylim(0, h_mm); ax.axis('off')
    return fig, ax


def box(ax, x, y, w, h, text='', fc='white', ec='#333333', lw=0.7, fs=6.3, weight='normal', ha='center', r=1.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw))
    if text:
        tx = x + w / 2 if ha == 'center' else x + 1.5
        ax.text(tx, y + h / 2, text, ha=ha, va='center', fontsize=fs, weight=weight, linespacing=1.3)


def arrow(ax, x0, y0, x1, y1, col='#333333', lw=0.8, style='-|>', rad=0.0):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=7, lw=lw, color=col,
                                 shrinkA=0, shrinkB=0, connectionstyle=f'arc3,rad={rad}'))


def para(ax, x, y, text, width=38):
    ax.text(x, y, textwrap.fill(text, width), fontsize=5.8, va='top', linespacing=1.35)


def head(ax, x, y, text, col):
    ax.text(x, y, text, fontsize=7.3, weight='bold', color=col, va='center')


# ---------------------------------------------------------------- research overview
def fig_overview():
    c = pd.read_csv(os.path.join(ROOT, 'reports', 'm4_test_verdicts_m4-v5_cells.csv')).set_index(['camera_set', 'setting'])
    fig, ax = canvas(100)
    xs = [2, 50, 98, 146]
    for x, t in zip(xs, ['1  Problem', '2  Question', '3  Approach', '4  Findings']):
        head(ax, x, 96, t, pal.INK)
    for x in xs[1:]:
        arrow(ax, x - 4.5, 96, x - 1.5, 96, col=pal.MUTED_INK, lw=1.1)
    # 1 problem: site plan with cameras, a worker path, blind gaps and an overlap
    ax.add_patch(Rectangle((3, 47), 42, 44, fc=pal.PANEL_BG, ec=pal.NEUTRAL_LIGHT, lw=0.6))
    cams = [((8, 86), -40, 'A'), ((40, 86), 220, 'B'), ((8, 52), 40, 'C'), ((40, 52), 140, 'D')]
    for (cx, cy), ang, lab in cams:
        ax.add_patch(Wedge((cx, cy), 15, ang - 28, ang + 28, fc=pal.UNVERIFIED, alpha=0.22, ec='none'))
        ax.add_patch(Polygon([[cx - 1.4, cy - 1.0], [cx + 1.4, cy - 1.0], [cx, cy + 1.4]], fc=pal.INK))
        ax.text(cx + (2.5 if cx < 20 else -2.5), cy + (2.5 if cy > 70 else -2.5), lab, fontsize=6, ha='center', va='center')
    path = np.array([[5, 70], [13, 79], [22, 80], [30, 75], [36, 66], [30, 58], [20, 57], [13, 62]])
    ax.plot(path[:, 0], path[:, 1], color=pal.GATE, lw=1.1, ls=(0, (3, 1.6)))
    ax.add_patch(Circle(tuple(path[0]), 1.2, fc=pal.GATE, ec='none'))
    ax.text(24, 71.5, 'blind gap:\ntransit time Δt', fontsize=5.6, ha='center', color=pal.INK)
    ax.text(24, 44, 'site / factory floor (schematic)', fontsize=5.4, ha='center', color=pal.MUTED_INK)
    para(ax, 3, 33, 'Workers leave one camera view and reappear in another; cross-camera association must link their tracklets into one identity. Appearance alone is ambiguous across views. A camera-network topology (which zones connect, after what transit time) can be learned without reading identity labels (its values here were tuned on labelled scenes of the same network); how to use it is open.')
    # 2 question: gate vs additive on a time axis
    tt = np.linspace(0, 60, 200)
    kde = np.exp(-0.5 * ((tt - 25) / 6) ** 2)
    for y0, lab, col, gate in [(74, 'Tuned window gate', pal.GATE, True), (48, 'Additive prior', pal.ADDITIVE, False)]:
        ax.text(50, y0 + 13.5, lab, fontsize=6.5, weight='bold', color=col)
        ax.plot([52, 92], [y0, y0], color=pal.INK, lw=0.6)
        ax.text(92, y0 - 2.5, 'Δt', fontsize=5.6, ha='right')
        ax.fill_between(52 + tt * 40 / 60, y0, y0 + 9 * kde, color=col, alpha=0.22, lw=0)
        ax.plot([52 + 13 * 40 / 60] * 2, [y0, y0 + 11], color=col, lw=0.6, ls='--')
        ax.plot([52 + 37 * 40 / 60] * 2, [y0, y0 + 11], color=col, lw=0.6, ls='--')
        for px, inside in [(56, False), (67, True), (72, True), (86, False)]:
            ax.plot([px], [y0 + 3], 'o', ms=2.6, color=pal.INK)
            if gate and not inside:
                ax.plot([px], [y0 + 3], 'x', ms=6, color=pal.FALSE_DIFF, mew=1.1)
        ax.text(72, y0 - 4.2, ('pair outside the window: removed\ninside: α·cos + (1−α)·π' if gate else
                               'every appearance candidate kept:\ncos + λ·g (g = 0 off the topology)'), fontsize=5.4,
                ha='center', va='top', color=pal.INK)
    para(ax, 50, 33, 'With the same topology, the same front end and values tuned on the same labelled scenes (tuning budgets differ), which usage gives the higher IDF1, and does the answer depend on the topology source, the camera set and the protocol?')
    # 3 approach: factor grid
    facs = [('usage', 'additive prior | tuned gate'), ('topology\nsource', 'learned | Cho |\nLin all | Lin gt |\noracle'),
            ('camera set', 'cams11 ⊂ cams16'), ('protocol', 'full | plain')]
    y = 88
    for k, (a, b) in enumerate(facs):
        hh = 11 if b.count('\n') > 1 else 6.5
        box(ax, 98, y - hh, 44, hh, '', fc=pal.PANEL_BG, ec=pal.NEUTRAL_LIGHT, lw=0.6)
        ax.text(100, y - hh / 2, a, fontsize=5.8, weight='bold', va='center')
        ax.text(141, y - hh / 2, b, fontsize=5.6, va='center', ha='right', linespacing=1.25)
        y -= hh + 1.5
    para(ax, 98, y - 1, 'MTMMC factory network, 16 cameras; GT tracklet front end; values tuned on six labelled tune scenes; verdict rules fixed before one frozen run on three test scenes.')
    para(ax, 98, 33, 'Pre-specified controlled comparison: the usages differ in candidate set and scoring rule (tuning budgets are unequal and disclosed); per-cell verdicts with a margin of 0.010 IDF1.')
    # 4 findings: verdict grid from the cells csv
    rows = [('additive − gate\n(learned topology)', '1c'), ('additive − gate\n(oracle topology)', '1o'),
            ('additive − A01', '1a'), ('learned − Cho, Lin', '2')]
    x0, w, hgt = 166, 5.5, 7
    for j, (cs, s) in enumerate(CELLS):
        ax.text(x0 + w * j + w / 2, 88.5, f'{cs[4:]}\n{s}', fontsize=5.2, ha='center', va='bottom', linespacing=1.1)
    out = {}
    for i, (lab, col) in enumerate(rows):
        yy = 88 - (i + 1) * (hgt + 1)
        ax.text(146, yy + hgt / 2, lab, fontsize=5.5, va='center', linespacing=1.2)
        for j, cell in enumerate(CELLS):
            code = CODE[c.loc[cell, col]]
            out[(col, cell)] = code
            ax.add_patch(Rectangle((x0 + w * j, yy), w, hgt, fc=CCOL[code], ec='white', lw=0.8))
            ax.text(x0 + w * j + w / 2, yy + hgt / 2, code, fontsize=6.2, ha='center', va='center', weight='bold')
    ax.text(146, 50, textwrap.fill('N not worse than (margin 0.010), U undetermined, H higher, L lower, '
                                  'D not distinguishable; columns: camera set, protocol', 44), fontsize=5.4, va='top', color=GREY)
    para(ax, 146, 33, 'No usage gives the higher IDF1 in every cell. The additive prior is higher in three of four cells; the tuned gate is higher in one, on the oracle topology. Verdicts are stated per cell, for the GT tracklet front end, values tuned on labelled scenes of the same network, and one network.')
    for x in xs[1:]:
        ax.plot([x - 3, x - 3], [12, 92], color='#DDDDDD', lw=0.6)
    n_chk = figcheck.assert_clean(fig, 'fig_overview')   # no two texts overlap; content within 190 mm
    fig.savefig(os.path.join(HERE, 'fig_overview.pdf'), bbox_inches='tight', pad_inches=0.03)
    fig.savefig(os.path.join(HERE, 'fig_overview.png'), bbox_inches='tight', pad_inches=0.03)
    plt.close(fig)
    print(f'wrote fig_overview (layout check: {n_chk} texts, no overlap)')
    return out


# ---------------------------------------------------------------- algorithm overview
def _seg_hits_rect(p, q, r):
    """True if segment pq meets the open rectangle r = (x0, y0, x1, y1) (Liang-Barsky clipping)."""
    x0, y0, x1, y1 = r
    if x1 <= x0 or y1 <= y0:
        return False
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if pp == 0:
            if qq <= 0:
                return False
            continue
        t = qq / pp
        if pp < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 >= t1:
            return False
    return True


def _grow(r, d):
    return (r[0] - d, r[1] - d, r[2] + d, r[3] + d)


def _rects_overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _check_layout(fig, ax, boxes, segs, frees, insets, box_pairs, w_mm, h_mm):
    """Geometry self-check of a schematic drawn in millimetre data units (raises AssertionError on any collision).

    boxes: name -> (x0, y0, x1, y1); segs: [(p, q, src, dst, label)] (every drawn connector leg, orthogonal);
    frees: free text/legend artists of the canvas axes; insets: inset axes drawn on the canvas.
    """
    fig.canvas.draw()
    ren = fig.canvas.get_renderer()
    inv = ax.transData.inverted()

    def mm(bbox):
        (a, b), (c, d) = inv.transform([[bbox.x0, bbox.y0], [bbox.x1, bbox.y1]])
        return (min(a, c), min(b, d), max(a, c), max(b, d))

    # 1 every box text sits strictly inside its rounded box (unchanged rule of the earlier figure)
    for p, t, label in box_pairs:
        pb, tb = p.get_window_extent(ren), t.get_window_extent(ren)
        assert tb.x0 >= pb.x0 + 2.0 and tb.x1 <= pb.x1 - 2.0, (label, pb.bounds, tb.bounds)
        assert tb.y0 >= pb.y0 + 1.5 and tb.y1 <= pb.y1 - 1.5, (label, pb.bounds, tb.bounds)
    # 2 boxes keep a gap of at least 1.5 mm
    names = list(boxes)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            assert not _rects_overlap(_grow(boxes[a], 0.75), _grow(boxes[b], 0.75)), ('boxes too close', a, b)
    # 3 connectors: inside the canvas with a 2 mm margin (no edge-hugging route), orthogonal, attached to the edges
    #   of their own boxes, at least 1 mm away from every other box, and no two legs cross
    for p, q, src, dst, label in segs:
        for x, y in (p, q):
            assert 2.0 <= x <= w_mm - 2.0 and 2.0 <= y <= h_mm - 2.0, ('connector near the canvas edge', label, p, q)
        assert p[0] == q[0] or p[1] == q[1], ('non-orthogonal connector', label, p, q)
        for name, r in boxes.items():
            own = name in (src, dst)
            assert not _seg_hits_rect(p, q, _grow(r, -0.3) if own else _grow(r, 1.0)), ('connector crosses box', label, name)
        for end, name in ((p, src), (q, dst)):
            if name:
                r = boxes[name]
                on_edge = (r[0] - 0.3 <= end[0] <= r[2] + 0.3 and r[1] - 0.3 <= end[1] <= r[3] + 0.3
                           and not (r[0] + 0.3 < end[0] < r[2] - 0.3 and r[1] + 0.3 < end[1] < r[3] - 0.3))
                assert on_edge, ('connector end not on its box edge', label, name, end)
    for i, (p1, q1, _, _, l1) in enumerate(segs):
        for p2, q2, _, _, l2 in segs[i + 1:]:
            h1, h2 = p1[1] == q1[1], p2[1] == q2[1]
            if h1 == h2:
                continue
            (hp, hq), (vp, vq) = ((p1, q1), (p2, q2)) if h1 else ((p2, q2), (p1, q1))
            crosses = (min(hp[0], hq[0]) < vp[0] < max(hp[0], hq[0])) and (min(vp[1], vq[1]) < hp[1] < max(vp[1], vq[1]))
            assert not crosses, ('connectors cross', l1, l2)
    # 4 free text, legends and inset axes (with their ticks and titles): inside the canvas, clear of every box and
    #   connector, and clear of each other
    items = [(f'text {a.get_text()[:30]!r}' if hasattr(a, 'get_text') else 'legend', mm(a.get_window_extent(ren))) for a in frees]
    items += [(f'inset {k}', mm(axi.get_tightbbox(ren))) for k, axi in enumerate(insets)]
    for label, r in items:
        assert 0.5 <= r[0] and r[2] <= w_mm - 0.5 and 0.5 <= r[1] and r[3] <= h_mm - 0.5, ('outside the canvas', label, r)
        for name, b in boxes.items():
            assert not _rects_overlap(r, _grow(b, 0.4)), ('text/inset overlaps box', label, name)
        for p, q, _, _, sl in segs:
            assert not _seg_hits_rect(p, q, _grow(r, 0.3)), ('text/inset overlaps connector', label, sl)
    for i, (l1, r1) in enumerate(items):
        for l2, r2 in items[i + 1:]:
            assert not _rects_overlap(r1, r2), ('text/inset overlap', l1, l2)
    return len(box_pairs), len(segs), len(items)


def fig_algorithm():
    W, H = 190, 112
    fig, ax = canvas(H)
    boxes, segs, frees, insets, box_pairs = {}, [], [], [], []

    def cbox(name, x, y, w, h, text, fc='white', ec=pal.MUTED_INK, lw=0.7, fs=6.0):
        p = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.5', fc=fc, ec=ec, lw=lw)
        ax.add_patch(p)
        t = ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, linespacing=1.28)
        boxes[name] = (x, y, x + w, y + h)
        box_pairs.append((p, t, text))

    def route(pts, col=pal.INK, lw=0.8, src=None, dst=None, label=''):
        """Orthogonal connector through pts; arrowhead on the last leg; every leg is registered for _check_layout."""
        legs = list(zip(pts[:-1], pts[1:]))
        for k, (p, q) in enumerate(legs):
            segs.append((p, q, src if k == 0 else None, dst if k == len(legs) - 1 else None, label))
        if len(pts) > 2:
            ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]], color=col, lw=lw, solid_joinstyle='miter')
        arrow(ax, *pts[-2], *pts[-1], col=col, lw=lw)

    def ftext(x, y, s, **kw):
        frees.append(ax.text(x, y, s, **kw))

    # (a) topology learning on the history: E/M loop on the top row, both topology sources merge into one entry below
    ftext(2, 108.5, '(a) Topology learning on the history (six tune scenes; no identity label read for the learned topology)',
          fontsize=7.3, weight='bold', color=pal.INK, va='center')
    ya, ha = 89, 15
    cbox('hist', 2, ya, 29, ha, 'History tracklets\n(GT front end)\n+ OSNet-AIN\nfeatures', fc=pal.A01_BG)
    cbox('zones', 36, ya, 32, ha, 'Entry / exit zones\nper camera: GMM\nof start/end points,\nK by BIC (2–10)')
    cbox('e0', 73, ya, 34, ha, 'E0: appearance-only\nassociation (Hungarian,\nthreshold $s_0$)\n→ pseudo IDs')
    cbox('m', 112, ya, 39, ha, 'M: zone transitions of\npseudo IDs → edges\n(≥ 3, share ≥ 0.05),\nwindow μ ± 2σ, KDE')
    cbox('e', 156, ya, 32, ha, 'E: re-associate\nwith the topology\n($n_{\\mathrm{iter}}$ = 0–2, tuned)')
    ym = ya + ha / 2
    for a, b, x0, x1 in [('hist', 'zones', 31, 36), ('zones', 'e0', 68, 73), ('e0', 'm', 107, 112)]:
        route([(x0, ym), (x1, ym)], src=a, dst=b, label=f'{a}->{b}')
    route([(151, ym + 2.5), (156, ym + 2.5)], src='m', dst='e', label='m->e')
    route([(156, ym - 2.5), (151, ym - 2.5)], src='e', dst='m', label='e->m')

    yb, hb = 70, 13
    yc = yb + hb / 2
    cbox('other', 2, yb, 66, hb, 'Other sources on the same history and\nzones: oracle = the M step on GT identities;\n'
         'Cho 2019 and Lin 2024 re-implemented\n(Lin gt with GT camera adjacency)', fc=pal.PANEL_BG, ec=pal.NEUTRAL, fs=5.8)
    cbox('topo', 73, yb, 34, hb, 'Topology of the\nchosen source\n(one per run)', ec=pal.ADDITIVE, lw=0.9)
    cbox('learned', 112, yb, 76, hb, 'Learned topology\n(zone edges, windows, $\\pi_{ab}$)', fc=pal.ADDITIVE_BG, ec=pal.ADDITIVE)
    route([(131.5, ya), (131.5, yb + hb)], src='m', dst='learned', label='m->learned')
    route([(68, yc), (73, yc)], col=pal.ADDITIVE, src='other', dst='topo', label='other->topo')
    route([(112, yc), (107, yc)], col=pal.ADDITIVE, src='learned', dst='topo', label='learned->topo')

    # (b) association on a scene: the two usages sit on either side of the shared tracklets, take the same topology
    #     from one bus and feed the same back end (left-right order as in (c))
    ftext(2, 65.5, '(b) Association on a scene', fontsize=7.3, weight='bold', color=pal.INK, va='center')
    yr, hr = 41, 16
    yrm = yr + hr / 2
    cbox('add', 2, yr, 50, hr, 'Additive prior:\n$S = s_{ab} + \\lambda\\, g_{ab}$ on all $(a,b) \\in \\mathcal{C}$\n'
         '(no A01 candidate removed)', fc=pal.ADDITIVE_BG, ec=pal.ADDITIVE)
    cbox('cand', 58, yr, 36, hr, 'Candidate set $\\mathcal{C}$ (A01)\nplain: $c_a \\neq c_b$, $f^s_b > f^e_a$\n'
         'full: + same-cam,\noverlap ($f^s_b > f^s_a$)', fc=pal.A01_BG, ec=pal.A01, fs=5.8)
    cbox('trk', 100, yr, 30, hr, 'Tracklets $a, b$:\ncamera, start,\nend, zones;\n$s_{ab}$ = cosine')
    cbox('gate', 136, yr, 52, hr, 'Tuned window gate:\n$S = \\alpha\\, s_{ab} + (1-\\alpha)\\, \\pi_{ab}$ if $\\pi_{ab} > 0$\n'
         '(window pairs only, not $\\mathcal{C}$)', fc=pal.GATE_BG, ec=pal.GATE)
    route([(100, yrm), (94, yrm)], src='trk', dst='cand', label='trk->cand')
    route([(58, yrm), (52, yrm)], src='cand', dst='add', label='cand->add')
    route([(130, yrm), (136, yrm)], src='trk', dst='gate', label='trk->gate')
    ybus, xa, xg, xt = 62, 27, 162, 90
    route([(xt, yb), (xt, ybus), (xa, ybus), (xa, yr + hr)], col=pal.ADDITIVE, lw=0.9, src='topo', dst='add', label='topo->add')
    route([(xt, ybus), (xg, ybus), (xg, yr + hr)], col=pal.ADDITIVE, lw=0.9, dst='gate', label='topo->gate')
    ax.add_patch(Circle((xt, ybus), 0.75, fc=pal.ADDITIVE, ec='none'))
    ftext(126, ybus + 0.7, 'same topology for both usages', ha='center', va='bottom', fontsize=5.6, color=pal.ADDITIVE, style='italic')
    ye, he = 29, 9
    cbox('back', 40, ye, 110, he, 'Back end (shared): drop $S < \\theta$; Hungarian (1-to-1); chain IDs\n'
         '→ global identities → IDF1, hand-off F1')
    route([(xa, yr), (xa, ye + he / 2), (40, ye + he / 2)], src='add', dst='back', label='add->back')
    route([(xg, yr), (xg, ye + he / 2), (150, ye + he / 2)], src='gate', dst='back', label='gate->back')

    # (c) one exit tracklet's candidates under the two usages, on two identical inset axes
    ftext(2, 24.5, '(c) What happens to the candidates of one exit tracklet (schematic)', fontsize=7.3, weight='bold',
          color=pal.INK, va='center')
    hnd = [plt.Line2D([], [], ls='none', marker='o', ms=2.8, mfc='white', mec=pal.INK, mew=0.6),
           plt.Line2D([], [], ls='none', marker='o', ms=2.8, color=pal.INK),
           plt.Line2D([], [], ls='none', marker='x', ms=4, color=pal.FALSE_DIFF, mew=1.0)]
    frees.append(ax.legend(hnd, ['appearance score $s_{ab}$', 'final score $S$', 'removed'], loc='center right',
                           bbox_to_anchor=(188, 24.5), bbox_transform=ax.transData, ncol=3, frameon=False, fontsize=5.8,
                           handletextpad=0.3, columnspacing=1.4, borderpad=0, borderaxespad=0))
    tt = np.linspace(0, 60, 300)
    dens = lambda t: np.exp(-0.5 * ((t - 24) / 5.5) ** 2) * 0.8 + np.exp(-0.5 * ((t - 40) / 4) ** 2) * 0.3  # noqa: E731
    peak = dens(tt).max()
    pts = [(4, 0.62), (12, 0.71), (19, 0.58), (23, 0.66), (27, 0.74), (36, 0.69), (48, 0.77), (55, 0.6)]
    lo, hi = 13, 46
    for x0, title, col, gate in [(12, 'additive prior: every candidate kept, inside the window raised', pal.ADDITIVE, False),
                                 (108, 'tuned window gate: outside the window removed, inside rescored', pal.GATE, True)]:
        axi = ax.inset_axes((x0, 6, 74, 13), transform=ax.transData)
        insets.append(axi)
        axi.set_xlim(0, 60); axi.set_ylim(0, 1.0)
        axi.axvspan(lo, hi, color=col, alpha=0.08, lw=0)
        axi.fill_between(tt, 0, 0.3 * dens(tt) / peak, color=col, alpha=0.22, lw=0)
        axi.text(24, 0.31, 'transit-time KDE', ha='center', va='bottom', fontsize=5.2, color=col)
        for t, s in pts:
            inside = lo <= t <= hi
            g = float(dens(t) / peak)
            if not inside and gate:
                axi.plot([t], [s], 'o', ms=2.8, mfc='white', mec=pal.NEUTRAL, mew=0.6)
                axi.plot([t], [s], 'x', ms=4, color=pal.FALSE_DIFF, mew=1.0)
            elif not inside:
                axi.plot([t], [s], 'o', ms=2.8, color=pal.INK)
            else:   # in-window pair: appearance score s -> final score S (additive: s + λg; gate: α s + (1 − α) π)
                S = s + 0.05 + 0.18 * g if not gate else 0.5 * s + 0.5 * (0.3 + 0.7 * g)
                axi.plot([t, t], [s, S], color=col, lw=0.7)
                axi.plot([t], [s], 'o', ms=2.8, mfc='white', mec=pal.INK, mew=0.6)
                axi.plot([t], [S], 'o', ms=2.8, color=pal.INK)
        axi.set_xticks([lo, hi]); axi.set_xticklabels(['μ − 2σ', 'μ + 2σ'], fontsize=5.6)
        axi.set_yticks([])
        axi.tick_params(axis='x', length=2, width=0.5, pad=1)
        for side in ('top', 'right'):
            axi.spines[side].set_visible(False)
        for side in ('left', 'bottom'):
            axi.spines[side].set_linewidth(0.6)
        axi.set_ylabel('score', fontsize=5.8, labelpad=1.5)
        axi.annotate('Δt', xy=(1, 0), xycoords='axes fraction', xytext=(2, 0), textcoords='offset points',
                     va='center', fontsize=5.8)
        axi.set_title(title, fontsize=6.0, color=col, loc='left', pad=2.5)

    n_box, n_seg, n_free = _check_layout(fig, ax, boxes, segs, frees, insets, box_pairs, W, H)
    fig.savefig(os.path.join(HERE, 'fig_algorithm.pdf')); fig.savefig(os.path.join(HERE, 'fig_algorithm.png'))
    plt.close(fig)
    print(f'wrote fig_algorithm ({W} x {H} mm; verified {n_box} box texts, {n_seg} connector legs, '
          f'{n_free} free labels/insets: no crossing, no box collision, no edge route)')


def main():
    out = fig_overview()
    fig_algorithm()
    want = {'1c': 'DHHH', '1o': 'LHHH', '1a': 'NUNN', '2': 'UUNN'}
    for col, codes in want.items():
        assert ''.join(out[(col, c)] for c in CELLS) == codes, (col, [out[(col, c)] for c in CELLS])
    print('overview verdict grid matches report 12.3:', want)


if __name__ == '__main__':
    main()
