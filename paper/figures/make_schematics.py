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
    para(ax, 3, 33, 'Workers leave one camera view and reappear in another; cross-camera association must link their tracklets into one identity. Appearance alone is ambiguous across views. A camera-network topology (which zones connect, after what transit time) can be learned from unlabelled video, but how to use it is open.')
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
                                  'D not distinguishable; columns: camera set, protocol', 46), fontsize=5.0, va='top', color=GREY)
    para(ax, 146, 33, 'No usage gives the higher IDF1 in every cell. The additive prior is higher in three of four cells; the tuned gate is higher in one, on the oracle topology. Verdicts are stated per cell, for the GT tracklet front end, values tuned on labelled scenes of the same network, and one network.')
    for x in xs[1:]:
        ax.plot([x - 3, x - 3], [12, 92], color='#DDDDDD', lw=0.6)
    fig.savefig(os.path.join(HERE, 'fig_overview.pdf'), bbox_inches='tight', pad_inches=0.03)
    fig.savefig(os.path.join(HERE, 'fig_overview.png'), bbox_inches='tight', pad_inches=0.03)
    plt.close(fig)
    print('wrote fig_overview')
    return out


# ---------------------------------------------------------------- algorithm overview
def fig_algorithm():
    fig, ax = canvas(130)
    box_pairs = []

    def cbox(x, y, w, h, text='', fc='white', ec='#333333', lw=0.7, fs=5.8, weight='normal', ha='center', r=1.5):
        p = FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw)
        ax.add_patch(p)
        tx = x + w / 2 if ha == 'center' else x + 1.5
        t = ax.text(tx, y + h / 2, text, ha=ha, va='center', fontsize=fs, weight=weight, linespacing=1.28)
        box_pairs.append((p, t, text))
        return p, t

    # (a) Topology learning on the history
    head(ax, 2, 126, '(a) Topology learning on the history (six tune scenes; no identity label read for the learned topology)', pal.INK)
    cbox(2, 102, 30, 20, 'History tracklets\n(GT front end)\n+ OSNet-AIN\nfeatures', fc=pal.A01_BG, ec=pal.MUTED_INK, fs=5.7)
    cbox(37, 102, 33, 20, 'Entry / exit zones\nper camera: GMM\nof start/end pts,\nK by BIC (2–10)', ec=pal.MUTED_INK, fs=5.6)
    cbox(75, 102, 36, 20, 'E0: appearance-only\nassociation (Hungarian,\nthreshold $s_0$)\n→ pseudo IDs', ec=pal.MUTED_INK, fs=5.5)
    cbox(116, 102, 41, 20, 'M: zone transitions of\npseudo IDs → edges\n(≥ 3, share ≥ 0.05),\nwindow μ ± 2σ, KDE', ec=pal.MUTED_INK, fs=5.5)
    cbox(162, 102, 26, 20, 'Learned\ntopology\n(zone edges,\nwindows, $\\pi_{ab}$)', fc=pal.ADDITIVE_BG, ec=pal.ADDITIVE, fs=5.6)
    arrow(ax, 32, 112, 37, 112, col=pal.INK); arrow(ax, 70, 112, 75, 112, col=pal.INK); arrow(ax, 111, 112, 116, 112, col=pal.INK); arrow(ax, 157, 112, 162, 112, col=pal.INK)

    cbox(116, 84, 41, 13, 'E: re-associate with the\ntopology ($n_{\\mathrm{iter}}$ = 0–2, tuned)', fc='white', ec=pal.MUTED_INK, fs=5.5)
    arrow(ax, 148, 102, 148, 97, col=pal.INK); arrow(ax, 126, 97, 126, 102, col=pal.INK)
    cbox(2, 84, 109, 13, 'Other sources on the same history and zones: oracle = the M step on GT identities;\n'
         'Cho 2019 and Lin 2024 re-implemented (Lin gt with GT camera adjacency)', fc=pal.PANEL_BG, ec=pal.NEUTRAL, fs=5.6)

    # (b) Association on a scene (zero crossing between dark candidate edges and additive-blue topology edges)
    head(ax, 2, 79.5, '(b) Association on a scene', pal.INK)
    cbox(2, 42, 28, 23, 'Tracklets $a, b$\ncamera, start,\nend, zones;\n$s_{ab}$ = cosine', ec=pal.MUTED_INK, fs=5.7)
    cbox(35, 52, 35, 19, 'Candidate set $\\mathcal{C}$ (A01)\nplain: $c_a \\neq c_b$, $f^s_b > f^e_a$\nfull: + same-cam,\noverlap ($f^s_b > f^s_a$)', fc=pal.A01_BG, ec=pal.A01, fs=5.4)
    cbox(76, 56, 54, 15, 'Additive prior:\n$S = s_{ab} + \\lambda\\, g_{ab}$ on all $(a,b) \\in \\mathcal{C}$\n(no A01 candidate removed)', fc=pal.ADDITIVE_BG, ec=pal.ADDITIVE, fs=5.6)
    cbox(76, 35, 54, 16, 'Tuned window gate:\n$S = \\alpha\\, s_{ab} + (1-\\alpha)\\, \\pi_{ab}$ if $\\pi_{ab} > 0$\n(window pairs only, not $\\mathcal{C}$)', fc=pal.GATE_BG, ec=pal.GATE, fs=5.5)
    cbox(136, 42, 25, 22, 'Back end:\ndrop $S < \\theta$;\nHungarian\n(1-to-1);\nchain IDs', ec=pal.MUTED_INK, fs=5.6)
    cbox(165, 44, 21, 18, 'Global\nidentities\n→ IDF1,\nhand-off F1', fc=pal.A01_BG, ec=pal.MUTED_INK, fs=5.6)

    # Dark tracklet/candidate flow arrows
    arrow(ax, 30, 60, 35, 60, col=pal.INK)
    arrow(ax, 70, 62, 76, 62, col=pal.INK)
    arrow(ax, 30, 45, 76, 45, col=pal.INK)
    ax.text(53, 46.5, 'bypasses $\\mathcal{C}$', ha='center', va='bottom', fontsize=5.3, color=pal.MUTED_INK, style='italic')
    arrow(ax, 130, 62, 136, 56, col=pal.INK)
    arrow(ax, 130, 43, 136, 49, col=pal.INK)
    arrow(ax, 161, 53, 165, 53, col=pal.INK)

    # Topology routing
    ax.plot([175, 175], [102, 75], color=pal.ADDITIVE, lw=0.75)
    ax.plot([175, 103], [75, 75], color=pal.ADDITIVE, lw=0.75)
    arrow(ax, 103, 75, 103, 71, col=pal.ADDITIVE, lw=0.75)
    ax.text(140, 76.2, 'topology of the chosen source', ha='center', va='bottom', fontsize=5.5, color=pal.ADDITIVE)

    ax.plot([175, 188.5, 188.5, 103], [75, 75, 31, 31], color=pal.ADDITIVE, lw=0.75)
    arrow(ax, 103, 31, 103, 35, col=pal.ADDITIVE, lw=0.75)

    # (c) Schematic of one candidate pair set under the two usages
    head(ax, 2, 26.5, '(c) What happens to the candidates of one exit tracklet (schematic)', pal.INK)
    tt = np.linspace(0, 60, 300)
    kde = np.exp(-0.5 * ((tt - 24) / 5.5) ** 2) * 0.8 + np.exp(-0.5 * ((tt - 40) / 4) ** 2) * 0.3
    pts = [(4, 0.62), (12, 0.71), (19, 0.58), (23, 0.66), (27, 0.74), (36, 0.69), (48, 0.77), (55, 0.6)]
    lo, hi = 13, 46
    for x0, title, col, gate in [(8, 'additive prior', pal.ADDITIVE, False), (100, 'tuned window gate', pal.GATE, True)]:
        X = lambda t: x0 + t * 75 / 60  # noqa: E731
        ax.plot([x0, x0 + 75], [3, 3], color=pal.INK, lw=0.6)
        ax.fill_between([X(t) for t in tt], 3, 3 + 13 * kde, color=col, alpha=0.18, lw=0)
        ax.axvspan(X(lo), X(hi), ymin=3 / 130, ymax=17 / 130, color=col, alpha=0.06)
        for t, s in pts:
            inside = lo <= t <= hi
            yy = 3 + 16 * s
            if gate and not inside:
                ax.plot([X(t)], [yy], 'o', ms=2.6, mfc='white', mec=pal.NEUTRAL)
                ax.plot([X(t)], [yy], 'x', ms=5, color=pal.FALSE_DIFF, mew=1.0)
            else:
                ax.plot([X(t)], [yy], 'o', ms=2.6, color=pal.INK)
        ax.text(x0 + 76, 3, 'Δt', fontsize=5.6, va='center')
        ax.text(x0, 21.5, title + (': outside the window removed, inside rescored' if gate else
                                   ': every candidate kept, inside the window raised'), fontsize=5.8, color=col)

    # Programmatic geometry check: every text bbox must sit strictly inside its FancyBboxPatch
    fig.canvas.draw()
    ren = fig.canvas.get_renderer()
    for p, t, label in box_pairs:
        pb = p.get_window_extent(ren)
        tb = t.get_window_extent(ren)
        assert tb.x0 >= pb.x0 + 2.0 and tb.x1 <= pb.x1 - 2.0, (label, pb.bounds, tb.bounds)
        assert tb.y0 >= pb.y0 + 1.5 and tb.y1 <= pb.y1 - 1.5, (label, pb.bounds, tb.bounds)

    fig.savefig(os.path.join(HERE, 'fig_algorithm.pdf')); fig.savefig(os.path.join(HERE, 'fig_algorithm.png'))
    plt.close(fig)
    print(f'wrote fig_algorithm (verified {len(box_pairs)} box geometries)')


def main():
    out = fig_overview()
    fig_algorithm()
    want = {'1c': 'DHHH', '1o': 'LHHH', '1a': 'NUNN', '2': 'UUNN'}
    for col, codes in want.items():
        assert ''.join(out[(col, c)] for c in CELLS) == codes, (col, [out[(col, c)] for c in CELLS])
    print('overview verdict grid matches report 12.3:', want)


if __name__ == '__main__':
    main()
