"""Figures 1-5 of the AiC manuscript (paper/outline.md, "Figures and tables").

Reads only committed outputs (no test-scene rerun, no video frames):
  Fig. 1  method diagram (no data)
  Fig. 2  configs/splits.yaml camera sets + reports/camera_pair_s01_pairs.csv (GT of dev scene s01)
  Fig. 3  reports/m4_test_verdicts_m4-v5.csv + _cells.csv (report 12.3 / 12.4; pre-specified test)
  Fig. 4  reports/m4_history_test_m4-v5_summary.csv (report 12.6; descriptive)
  Fig. 5  reports/m4_completeness_cells_m4-comp-v1.csv (report 15; post hoc, tune only)
Writes paper/figures/fig{1..5}.pdf and .png. Run from the repo root: python paper/figures/make_figures.py
"""
import math
import os
import sys

import matplotlib
import matplotlib.ticker
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'paper', 'figures')
if OUT not in sys.path:
    sys.path.insert(0, OUT)
import figcheck  # noqa: E402
import palette as pal  # noqa: E402

R = lambda *p: os.path.join(ROOT, *p)  # noqa: E731
MM = 1 / 25.4
FULL_W = 190 * MM   # elsarticle double-column width
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7, 'axes.titlesize': 7.5, 'axes.labelsize': 7,
                     'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5, 'legend.fontsize': 6.5, 'axes.linewidth': 0.6,
                     'pdf.fonttype': 42, 'savefig.dpi': 300})
# Unified restrained palette mapped by role (methods vs outcomes)
BLUE, ORANGE, GREEN, VERM, SKY, PURPLE, GREY = (
    pal.ADDITIVE, pal.UNSURE_WARN, pal.LIN, pal.GATE, pal.CHO, pal.ORACLE, pal.A01
)
CELLS = [('cams11', 'full'), ('cams11', 'plain'), ('cams16', 'full'), ('cams16', 'plain')]   # report 12.3 order
DELTA = 0.010


def save(fig, name):
    n = figcheck.assert_clean(fig, name)   # no overlapping text, no label or legend inside a foreign axes
    print(f'{name} layout check: {n} text artists, no overlap')
    for ext in ('pdf', 'png'):
        fig.savefig(os.path.join(OUT, f'{name}.{ext}'), bbox_inches='tight')
    plt.close(fig)
    print('wrote', name)


# ---------------------------------------------------------------- Fig. 1
def fig1():
    # data units are millimetres of the printed figure (190 x 66 mm); notation as in Section 3
    fig, ax = plt.subplots(figsize=(FULL_W, 66 * MM))
    ax.set_position((0, 0, 1, 1)); ax.set_xlim(0, 190); ax.set_ylim(0, 66); ax.axis('off')

    def box(x, y, w, h, text, fc='#FFFFFF', ec='#333333'):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.5', fc=fc, ec=ec, lw=0.7))
        ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=6, linespacing=1.3)

    def arrow(x0, y0, x1, y1):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle='-|>', mutation_scale=7, lw=0.7, color='#333333',
                                     shrinkA=0, shrinkB=0))

    box(2, 28, 32, 15, 'Front end\nGT tracklets per camera\n(same in all rows)')
    box(44, 44, 40, 15, 'Appearance\n$s_{ab}$ = cosine of OSNet-AIN\nfeatures (A01: $s_{ab}$ on $\\mathcal{C}$)')
    box(44, 8, 40, 19, 'Topology source $\\to A_{ab}$ or $g_{ab}$\nlearned (pseudo-labels, EM)\n'
        'Cho 2019; Lin 2024 (all, gt)\noracle (GT ids of the history)', fc='#F2F2F2')
    box(98, 43, 58, 17, 'Additive prior (every topology source)\n$S = s_{ab} + \\lambda\\, g_{ab}$ on all pairs in $\\mathcal{C}$\n'
        'no A01 candidate is removed', fc='#DCEBF7', ec=BLUE)
    box(98, 7, 58, 19, 'Tuned gate (learned and oracle only)\nonly pairs inside a topology window\n'
        '($A_{ab} > 0$) are kept, scored\n$S = \\alpha\\, s_{ab} + (1-\\alpha)\\, A_{ab}$', fc='#FBE3D1', ec=VERM)
    box(164, 26, 24, 19, 'Back end\nthreshold $\\theta$,\nHungarian,\nchaining\n→ IDF1, hand-off F1')
    arrow(34, 39, 44, 51); arrow(34, 32, 44, 18)
    arrow(84, 53, 98, 53); arrow(84, 48, 98, 22)
    arrow(84, 23, 98, 47); arrow(84, 14, 98, 14)
    arrow(156, 51, 164, 40); arrow(156, 16, 164, 31)
    ax.text(38, 19, 'history:\n6 tune scenes', ha='right', va='center', fontsize=6, style='italic', color='#333333')
    ax.text(127, 34.5, 'tuned on the labelled tune scenes:\n$(\\lambda, \\theta)$ or $(\\alpha, \\theta)$', ha='center', va='center',
            fontsize=6, style='italic', color='#333333')
    ax.text(2, 2, 'Factors: usage × topology source × camera set (cams11 ⊂ cams16) × protocol (full / plain). '
            'Cho and Lin also have their native scoring (plain only) and no tuned-gate rows.', fontsize=6, color='#333333')
    fig.savefig(os.path.join(OUT, 'fig1.pdf')); fig.savefig(os.path.join(OUT, 'fig1.png'))
    plt.close(fig)
    print('wrote fig1')


# ---------------------------------------------------------------- Fig. 2
def fig2():
    sp = yaml.safe_load(open(R('configs', 'splits.yaml'), encoding='utf-8'))
    c16, c11 = sp['camera_sets']['cams16'], set(sp['camera_sets']['cams11'])
    ov = {frozenset(p) for p in sp['overlap_pairs']}
    assert len(c16) == 16 and len(c11) == 11 and c11 < set(c16) and len(ov) == 6
    pr = pd.read_csv(R('reports', 'camera_pair_s01_pairs.csv'))
    tr = {}
    for x in pr.itertuples():
        if x.n_transitions_a_to_b > 0:
            k = frozenset((x.cam_a, x.cam_b)); tr[k] = tr.get(k, 0) + int(x.n_transitions_a_to_b)
    # every removed camera belongs to an overlap pair (configs/splits.yaml comment)
    assert all(any(c in p for p in ov) for c in set(c16) - c11)
    ring = ['c01', 'c05', 'c11', 'c10', 'c15', 'c14', 'c16', 'c09', 'c12', 'c13', 'c06', 'c07', 'c08', 'c03', 'c04', 'c02']
    assert sorted(ring) == sorted(c16)   # layout only: overlap partners sit next to each other on the ring
    pos = {c: (math.cos(math.pi / 2 - 2 * math.pi * i / 16), math.sin(math.pi / 2 - 2 * math.pi * i / 16)) for i, c in enumerate(ring)}
    fig, ax = plt.subplots(figsize=(90 * MM, 90 * MM))
    mx = max(tr.values())
    for k, n in sorted(tr.items(), key=lambda t: t[1]):
        a, b = sorted(k)
        if k in ov:
            continue
        d = abs(ring.index(a) - ring.index(b)); d = min(d, 16 - d)
        kk = 0.6 if d == 2 else 1.0   # bend 2-step chords inward: a straight one would pass under the node between its ends
        (x0, y0), (x1, y1) = pos[a], pos[b]
        cx, cy = kk * (x0 + x1) / 2, kk * (y0 + y1) / 2
        ts = [i / 40 for i in range(41)]
        ax.plot([(1 - t) ** 2 * x0 + 2 * t * (1 - t) * cx + t ** 2 * x1 for t in ts],
                [(1 - t) ** 2 * y0 + 2 * t * (1 - t) * cy + t ** 2 * y1 for t in ts],
                color=pal.NEUTRAL, lw=0.4 + 2.0 * n / mx, alpha=0.70, zorder=1, solid_capstyle='round')
    for k in ov:
        a, b = sorted(k)
        ax.plot(*zip(pos[a], pos[b]), color=pal.FALSE_DIFF, lw=1.6, ls=(0, (3, 1.5)), zorder=2)
    for c in c16:
        x, y = pos[c]
        ax.scatter([x], [y], s=150, zorder=3, fc=pal.ADDITIVE if c in c11 else 'white', ec=pal.ADDITIVE, lw=1.0)
        ax.text(x * 1.17, y * 1.17, c.upper(), ha='center', va='center', fontsize=6.5, color=pal.INK)
    ax.plot([], [], color=pal.FALSE_DIFF, lw=1.6, ls=(0, (3, 1.5)), label='main overlapping-view pair (6; cams11 drops one camera of each)')
    ax.plot([], [], color=pal.NEUTRAL, lw=1.4, label='GT transitions on dev scene s01 (width increases with count)')
    ax.scatter([], [], s=50, fc=pal.ADDITIVE, ec=pal.ADDITIVE, label='in cams11 and cams16')
    ax.scatter([], [], s=50, fc='white', ec=pal.ADDITIVE, label='cams16 only')
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.02), ncol=1, frameon=False)
    ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.3, 1.3)
    save(fig, 'fig_cameras')
    return len([k for k in tr if k not in ov]), sorted(set(c16) - c11)


# ---------------------------------------------------------------- Fig. 3
ROWS = [  # (label, comparison template, verdict column in cells csv, non-inferiority?)
    ('1a  learned + additive − A01', 'em_{s}-a01_{s}', '1a', True),
    ('1b  tuned window gate − A01', 'em_gatea_{s}-a01_{s}', '1b', False),
    ('1c  additive − tuned window gate', 'em_{s}-em_gatea_{s}', '1c', False),
    ('ref  additive − tuned gate (oracle)', 'oracle_bonus_{s}-oracle_gatea_{s}', '1o', False),
    ('2   learned − Cho 1.0 s', 'em_{s}-cho_bonus_{s}', '2_cho', True),
    ('2w  learned − Cho 3 s', 'em_{s}-chow_bonus_{s}', '2_chow', True),
    ('2   learned − Lin all', 'em_{s}-lin_all_bonus_{s}', '2_lin_all', True),
    ('2   learned − Lin gt (GT adjacency)', 'em_{s}-lin_gt_bonus_{s}', '2_lin_gt', True),
    ('3a  oracle + additive − A01', 'oracle_bonus_{s}-a01_{s}', '3a', False),
    ('3b  learned − oracle (additive)', 'em_{s}-oracle_bonus_{s}', '3b', False),
]
CODE = {'holds': 'N', 'undecided': 'U', 'refuted': 'R', 'higher': 'H', 'lower': 'L', 'undistinguished': 'D'}


def fig3():
    v = pd.read_csv(R('reports', 'm4_test_verdicts_m4-v5.csv')).set_index(['metric', 'camera_set', 'comparison'])
    cells = pd.read_csv(R('reports', 'm4_test_verdicts_m4-v5_cells.csv')).set_index(['camera_set', 'setting'])
    fig, axes = plt.subplots(2, 4, figsize=(FULL_W, 150 * MM), sharey=True)
    ys = list(range(len(ROWS)))[::-1]
    for j, (cs, s) in enumerate(CELLS):
        for i, (metric, title) in enumerate([('idf1_fixed', 'IDF1'), ('handoff_f1', 'hand-off F1')]):
            ax = axes[i, j]
            ax.axvline(0, color=pal.INK, lw=0.6)
            if metric == 'idf1_fixed':
                ax.axvline(-DELTA, color=pal.TRUE_SAME, lw=0.75, ls='--')
            for y, (lab, tpl, col, ni) in zip(ys, ROWS):
                x = v.loc[(metric, cs, tpl.format(s=s))]
                if metric == 'idf1_fixed':
                    verdict = cells.loc[(cs, s), col]
                    # non-inferiority rows: the robust verdict is co-reported (1a) / derived the same way
                    rob = x.robust
                    assert (col != '1a') or cells.loc[(cs, s), '1a_robust'] == rob
                    color = pal.ADDITIVE if ni else pal.GATE
                    nb = ni and abs(x.lo + DELTA) < 0.002          # end near the margin: flags the non-inferiority verdict
                    zb = abs(x.lo) < 0.002 or abs(x.hi) < 0.002    # end near 0: flags the robust verdict (EDGE in the verdict script)
                    assert bool(x.borderline) == (nb or zb)
                    tag = CODE[verdict] + ('*' if nb else '') + ('/' + CODE[rob] if ni else '') + ('*' if zb else '')
                else:
                    color, tag = pal.A01, CODE[x.robust]
                ax.errorbar(x.observed, y, xerr=[[x.observed - x.lo], [x.hi - x.observed]], fmt='o', ms=3, color=color,
                            ecolor=color, elinewidth=0.9, capsize=1.5)
                ax.text(1.02, y, tag, transform=ax.get_yaxis_transform(), va='center', fontsize=6, color=color)
            ax.set_title(f'{cs} {s}')
            ax.tick_params(axis='y', length=0)
            ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(3))
            ax.grid(axis='x', lw=0.3, color=pal.GRID)
            ax.set_xlabel('difference')
    for i in range(2):
        axes[i, 0].set_yticks(ys)
        axes[i, 0].set_yticklabels([r[0] for r in ROWS])
    fig.tight_layout(rect=(0, 0.055, 0.97, 0.965), w_pad=2.4, h_pad=4.2)
    for i, head in enumerate(['(a) IDF1', '(b) Hand-off F1 (pre-specified, co-reported; does not decide any claim)']):
        bb = axes[i, 0].get_position()
        fig.text(0.005, bb.y1 + 0.036, head, fontsize=7.5, weight='bold', va='bottom')   # above the cell titles
    fig.text(0.005, 0.004, 'Points: pooled difference over the three test scenes; bars: BCa 95% interval (30 s blocks). Codes at right: '
             'in (a), non-inferiority rows (slate-blue) show verdict / robust verdict, other rows (terracotta) the robust verdict; in (b), every '
             'row (grey) shows the robust verdict. Rows 2 and 2w are per '
             'opponent; claim 2 (2w) in a cell is the worst of its three (four) opponent rows. N not worse than (margin 0.010, dashed '
             'line), U undetermined, H higher, L lower, D not distinguishable; * the verdict before it is borderline (an interval end '
             'within 0.002 of its threshold).', fontsize=6, wrap=True)
    save(fig, 'fig_forest')
    return v, cells


# ---------------------------------------------------------------- Fig. 4
def fig4():
    sm = pd.read_csv(R('reports', 'm4_history_test_m4-v5_summary.csv')).set_index(['camera_set', 'row', 'k'])
    h = sm['mean']
    ks = [1, 2, 4, 6]
    fig, axes = plt.subplots(2, 4, figsize=(FULL_W, 105 * MM), sharex=True)
    out = {}
    for j, (cs, s) in enumerate(CELLS):
        ax = axes[0, j]
        g = [h[(cs, f'em_gatea_{s}', k)] - h[(cs, f'a01_{s}', k)] for k in ks]
        e = [h[(cs, f'em_{s}', k)] - h[(cs, f'a01_{s}', k)] for k in ks]
        d = [h[(cs, f'em_{s}', k)] - h[(cs, f'em_gatea_{s}', k)] for k in ks]
        ax.axhline(0, color=pal.INK, lw=0.6)
        ax.plot(ks, e, '-o', ms=3, color=pal.ADDITIVE, lw=1.1, label='learned + additive − A01')
        ax.plot(ks, g, '-s', ms=3, color=pal.GATE, lw=1.1, label='tuned window gate − A01')
        ax.plot(ks, d, '--^', ms=3, color=pal.CONTRAST, lw=1.1, label='additive − tuned window gate')
        ax.set_title(f'{cs} {s}'); ax.grid(lw=0.3, color=pal.GRID)
        ax.set_ylim(-0.1, 0.11)
        ax = axes[1, j]
        lk = {m: [sm.loc[(cs, f'em_{s}', k), f'cam_link_{m}_vs_scene_reference'] for k in ks] for m in ('p', 'r', 'f1')}
        ax.plot(ks, lk['p'], '-o', ms=3, color=pal.UNVERIFIED, lw=1.1, label='precision')
        ax.plot(ks, lk['r'], '-s', ms=3, color=pal.UNSURE_WARN, lw=1.1, label='recall')
        ax.plot(ks, lk['f1'], '-^', ms=3, color=pal.INK, lw=1.1, label='F1')
        ax.set_ylim(0.35, 1.0); ax.grid(lw=0.3, color=pal.GRID)
        ax.set_xticks(ks); ax.set_xlabel('history length k (tune scenes)')
        if j:
            axes[0, j].tick_params(labelleft=False); ax.tick_params(labelleft=False)
        out[(cs, s)] = (g, e, d, lk)
    axes[0, 0].set_ylabel('IDF1 difference\n(mean over test jobs)')
    axes[1, 0].set_ylabel('camera links of the learned\ntopology vs scene reference')
    fig.tight_layout(rect=(0, 0, 1, 0.95), h_pad=4.6)
    for i, (head, dy) in enumerate([('(a) IDF1 differences', 0.062),
                                    ('(b) Camera-link precision, recall and F1 of the learned topology', 0.034)]):
        y = axes[i, 0].get_position().y1 + dy   # (a) sits above the cell titles, (b) in the gap between the rows
        fig.text(0.005, y, head, fontsize=7.5, weight='bold', va='center')
        hs, labs = axes[i, 0].get_legend_handles_labels()
        fig.legend(hs, labs, loc='center right', bbox_to_anchor=(0.995, y), ncol=3, frameon=False, handlelength=2.2,
                   columnspacing=1.4, borderaxespad=0)
    save(fig, 'fig_history')
    return out


# ---------------------------------------------------------------- Fig. 5
def fig5():
    c = pd.read_csv(R('reports', 'm4_completeness_cells_m4-comp-v1.csv'))
    order = [('cams11', 'full'), ('cams16', 'full'), ('cams11', 'plain'), ('cams16', 'plain')]   # report 15 order
    fig, axes = plt.subplots(1, 4, figsize=(FULL_W, 62 * MM), sharey=True)
    out = {}
    for ax, (cs, s) in zip(axes, order):
        g = c[(c.camera_set == cs) & (c.setting == s)]
        base = g[g.kind == 'base'].iloc[0]
        assert abs(base.did_nested) < 1e-12
        ax.axhline(0, color='#333333', lw=0.6)
        for kind, col, mk, lab, dx in [('del', BLUE, 'o', 'uniform random deletion (5 seeds; bars: fold range)', -0.008),
                                       ('rare', ORANGE, 's', 'rare edges first (one topology per fold)', 0.008)]:
            q = g[g.kind == kind].sort_values('p_del')
            p = [0.0] + list(q.p_del); y = [0.0] + list(q.did_nested)
            lo = [0.0] + list(q.did_nested - q.did_min); hi = [0.0] + list(q.did_max - q.did_nested)
            ax.errorbar([x + dx for x in p], y, yerr=[lo, hi], fmt='-' + mk, ms=3, color=col, lw=1, elinewidth=0.6, capsize=1.2, label=lab)
            out[(cs, s, kind)] = dict(zip(q.p_del.round(1), q.did_nested))
        ax.set_title(f'{cs} {s}' + chr(10) + f'Δ at 0: {base.delta_nested:+.3f}'.replace('-', '−'))
        ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8]); ax.set_xlabel('share of oracle edges deleted')
        ax.grid(lw=0.3, color='#DDDDDD')
    axes[0].set_ylabel('shift of Δ (IDF1)')
    hs, labs = axes[0].get_legend_handles_labels()
    fig.legend(hs, labs, loc='lower center', ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    save(fig, 'fig_completeness')
    return out


# ---------------------------------------------------------------- main table as a dot plot (report 12.2)
MAIN_ROWS = [('A01 (appearance only)', 'a01_{s}', GREY, 'D'), ('learned + additive', 'em_{s}', BLUE, 'o'),
             ('learned + tuned window gate', 'em_gatea_{s}', VERM, 's'), ('learned + gate α = 0.6', 'em_gate_{s}', VERM, 'x'),
             ('Cho 1.0 s + additive', 'cho_bonus_{s}', SKY, 'o'), ('Cho 3 s + additive', 'chow_bonus_{s}', SKY, '^'),
             ('Lin all + additive', 'lin_all_bonus_{s}', GREEN, 'o'), ('Lin gt + additive', 'lin_gt_bonus_{s}', GREEN, '^'),
             ('oracle + additive', 'oracle_bonus_{s}', PURPLE, 'o'), ('oracle + tuned window gate', 'oracle_gatea_{s}', PURPLE, 's'),
             ('oracle + gate α = 0.6', 'oracle_gate_{s}', PURPLE, 'x')]
NATIVE = [('Cho 1.0 s, native', 'cho', SKY, 'P'), ('Cho 3 s, native', 'chow', SKY, 'X'),
          ('Lin all, native', 'lin_all', GREEN, 'P'), ('Lin gt, native', 'lin_gt', GREEN, 'X')]


def fig_maintable():
    m = pd.read_csv(R('reports', 'm4_test_m4-v5.csv'))
    m = m[m.scene == 'pooled'].set_index(['camera_set', 'group'])
    fig, axes = plt.subplots(1, 4, figsize=(FULL_W, 78 * MM), sharey=True)
    labs = [r[0] for r in MAIN_ROWS] + [r[0] for r in NATIVE]
    ys = list(range(len(labs)))[::-1]
    out = {}
    for ax, (cs, s) in zip(axes, CELLS):
        rows = MAIN_ROWS + (NATIVE if s == 'plain' else [])
        a01 = m.loc[(cs, f'a01_{s}'), 'idf1']
        ax.axvline(a01, color=GREY, lw=0.6, ls='--')
        for y, (lab, g, col, mk) in zip(ys, rows):
            v = m.loc[(cs, g.format(s=s)), 'idf1']
            out[(cs, s, g.format(s=s))] = v
            ax.plot([v], [y], marker=mk, color=col, ms=4, ls='none', mfc=col if mk not in 'x' else None)
        ax.set_title(f'{cs} {s}'); ax.grid(axis='x', lw=0.3, color='#DDDDDD')
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4)); ax.set_xlabel('IDF1')
        if s == 'full':
            ax.text(0.98, ys[len(MAIN_ROWS) + 1], 'native scoring:\nplain only', transform=ax.get_yaxis_transform(),
                    ha='right', va='center', fontsize=6, color=GREY)
    axes[0].set_yticks(ys); axes[0].set_yticklabels(labs); axes[0].tick_params(axis='y', length=0)
    fig.tight_layout()
    save(fig, 'fig_maintable')
    return out


# ---------------------------------------------------------------- clock perturbation (report 21; post hoc, tune only)
CLOCK = ['base', 'c5', 'c10', 'c25', 'd10', 'p10']
CLOCK_LAB = {'base': 'none', 'c5': '±5 s', 'c10': '±10 s', 'c25': '±25 s', 'd10': '±10 s + drift', 'p10': '±10 s persistent'}


def fig_clock():
    d = pd.read_csv(R('reports', 'm4_clock_contrasts_m4-clock-v1.csv'))
    order = [('cams11', 'full'), ('cams16', 'full'), ('cams11', 'plain'), ('cams16', 'plain')]   # report 15 / 21 order
    fig, axes = plt.subplots(1, 4, figsize=(FULL_W, 54 * MM), sharey=True)
    out = {}
    for ax, (cs, s) in zip(axes, order):
        ax.axhline(0, color='#333333', lw=0.6)
        for pair, col, mk, lab, dx in [(f'em_{s} - em_gatea_{s}', pal.CONTRAST, '^', 'additive − tuned window gate', -0.12),
                                       (f'em_{s} - a01_{s}', pal.ADDITIVE, 'o', 'learned + additive − A01', 0.12)]:
            q = d[(d.camera_set == cs) & (d.pair == pair)]
            for i, c in enumerate(CLOCK):
                v = q[q.condition == c].diff_tune.to_numpy()
                assert len(v) == (1 if c == 'base' else 6), (cs, pair, c, len(v))
                ax.plot([i + dx] * len(v), v, mk, color=col, ms=2.8, alpha=0.85, label=lab if i == 0 else None)
                out[(cs, s, pair, c)] = v
        ax.set_xticks(range(len(CLOCK))); ax.set_xticklabels([CLOCK_LAB[c] for c in CLOCK], fontsize=5.8, rotation=35, ha='right',
                                                             rotation_mode='anchor')   # 35 deg: half the height of 60 deg
        ax.set_title(f'{cs} {s}'); ax.grid(axis='y', lw=0.3, color='#DDDDDD')
    axes[0].set_ylabel('IDF1 difference\n(tune mean, frozen values)')
    hs, labs = axes[0].get_legend_handles_labels()
    fig.legend(hs, labs, loc='lower center', ncol=2, frameon=False, borderaxespad=0.2)
    fig.tight_layout(rect=(0, 0.075, 1, 1))
    save(fig, 'fig_clock')
    return out


# ---------------------------------------------------------------- predicted front end (report 16; post hoc, tune only)
PRED_ROWS = [('A01', 'a01', GREY, 'D'), ('learned + additive', 'em_bonus', BLUE, 'o'),
             ('learned + tuned window gate', 'em_gatea', VERM, 's'), ('Cho 1.0 s + additive', 'cho_bonus', SKY, 'o'),
             ('Lin all + additive', 'lin_all_bonus', GREEN, 'o'), ('oracle + additive', 'oracle_bonus', PURPLE, 'o'),
             ('oracle + tuned window gate', 'oracle_gatea', PURPLE, 's')]


def fig_predfront():
    d = pd.read_csv(R('reports', 'm4_pred_rows_m4-pred-v1.csv'))
    d = d[d.rule == 'F'].set_index(['front', 'camera_set', 'setting', 'row'])['idf1_tune']
    fig, axes = plt.subplots(1, 4, figsize=(FULL_W, 58 * MM), sharey=True)
    ys = list(range(len(PRED_ROWS)))[::-1]
    out = {}
    for ax, (cs, s) in zip(axes, CELLS):
        for y, (lab, r, col, mk) in zip(ys, PRED_ROWS):
            g, p = d[('gt', cs, s, r)], d[('pred', cs, s, r)]
            out[(cs, s, r)] = (g, p)
            ax.plot([p, g], [y, y], color='#CCCCCC', lw=0.8, zorder=1)
            ax.plot([g], [y], marker=mk, color=col, ms=4, ls='none', zorder=2)
            ax.plot([p], [y], marker=mk, color=col, mfc='white', ms=4, ls='none', zorder=2)
        ax.set_title(f'{cs} {s}'); ax.grid(axis='x', lw=0.3, color='#DDDDDD'); ax.set_xlim(0.1, 0.8)
        ax.set_xlabel('IDF1')
    axes[0].set_yticks(ys); axes[0].set_yticklabels([r[0] for r in PRED_ROWS]); axes[0].tick_params(axis='y', length=0)
    axes[0].plot([], [], 'o', color=pal.INK, ms=4, label='GT tracklet front end')
    axes[0].plot([], [], 'o', color=pal.INK, mfc='white', ms=4, label='predicted (YOLO11l + ByteTrack, untuned)')
    hs, labs = axes[0].get_legend_handles_labels()
    fig.legend(hs, labs, loc='lower center', ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    save(fig, 'fig_predfront')
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    # fig1() (pipeline) is superseded by make_schematics.fig_algorithm
    n_tr, removed = fig2()
    v, cells = fig3()
    h = fig4()
    comp = fig5()
    mt = fig_maintable()
    ck = fig_clock()
    pf = fig_predfront()
    r4 = lambda a, b: round(a, 4) == b  # noqa: E731
    # report 12.2 (pooled IDF1)
    assert r4(mt[('cams16', 'full', 'em_full')], 0.5445) and r4(mt[('cams16', 'full', 'a01_full')], 0.5173)
    assert r4(mt[('cams11', 'full', 'oracle_gatea_full')], 0.7904) and r4(mt[('cams16', 'plain', 'lin_gt')], 0.3932)
    assert r4(mt[('cams11', 'plain', 'em_gatea_plain')], 0.6276) and r4(mt[('cams16', 'full', 'chow_bonus_full')], 0.5373)
    # report 21 (ours − tuned gate): base and per-condition ranges
    cv = ck[('cams11', 'full', 'em_full - em_gatea_full', 'base')]
    assert r4(cv[0], 0.0038), cv
    cv = ck[('cams11', 'full', 'em_full - em_gatea_full', 'c25')]
    assert r4(cv.min(), 0.0107) and r4(cv.max(), 0.0161), cv
    cv = ck[('cams16', 'plain', 'em_plain - em_gatea_plain', 'p10')]
    assert r4(cv.min(), 0.0260) and r4(cv.max(), 0.0331), cv
    # report 16 / pred rows csv (rule F, tune mean)
    assert r4(pf[('cams16', 'full', 'em_bonus')][1], 0.2907) and r4(pf[('cams11', 'full', 'a01')][0], 0.6382)
    # ---- self-checks against numbers written in the report (rounded as printed there)
    r3 = lambda a, b: round(a, 3) == b  # noqa: E731
    x = v.loc[('idf1_fixed', 'cams11', 'em_full-em_gatea_full')]
    assert r3(x.observed, -0.005) and r3(x.lo, -0.020) and r3(x.hi, 0.010), x            # 12.3, 1c cams11 full
    x = v.loc[('idf1_fixed', 'cams11', 'oracle_bonus_full-oracle_gatea_full')]
    assert r3(x.observed, -0.031) and r3(x.lo, -0.049) and r3(x.hi, -0.013), x           # 12.3, oracle reference
    assert r3(v.loc[('idf1_fixed', 'cams16', 'em_full-a01_full')].observed, 0.027)        # 12.3, 1a cams16 full
    assert [CODE[cells.loc[c, '1b']] for c in CELLS] == list('HLDD')                       # abstract: 1b H/L/D/D
    assert [CODE[cells.loc[c, '1c']] for c in CELLS] == list('DHHH')
    assert [CODE[cells.loc[c, '1o']] for c in CELLS] == list('LHHH')
    assert [CODE[cells.loc[c, '1a']] for c in CELLS] == list('NUNN')
    assert [CODE[cells.loc[c, '3b']] for c in CELLS] == list('LLLD')
    g, e, d, lk = h[('cams16', 'full')]
    assert [round(lk['f1'][0], 3), round(lk['f1'][3], 3), round(lk['p'][0], 3), round(lk['p'][3], 3), round(lk['r'][0], 3), round(lk['r'][3], 3)] == [0.559, 0.788, 0.852, 0.736, 0.421, 0.849]  # 12.6
    assert r3(g[0], -0.087) and r3(g[3], -0.020) and r3(e[0], 0.011) and r3(e[3], 0.028) and r3(d[0], 0.099) and r3(d[3], 0.048)  # 12.6
    assert [round(x, 3) for x in h[('cams11', 'full')][3]['f1']] == [0.587, 0.658, 0.708, 0.682]  # 12.6 (0.587 -> 0.682, 0.708 at k = 4)
    g, e, d, lk = h[('cams11', 'plain')]
    assert r3(e[0], -0.008) and r3(e[3], -0.003) and r3(g[0], -0.049) and r3(g[3], -0.028)  # 12.6
    assert r3(comp[('cams11', 'full', 'del')][0.6], 0.050) and r3(comp[('cams16', 'full', 'del')][0.6], 0.073)   # 15.3
    assert r3(comp[('cams11', 'full', 'del')][0.2], 0.014) and r3(comp[('cams16', 'plain', 'del')][0.2], 0.009)   # 15.3
    assert removed == ['c02', 'c05', 'c08', 'c12', 'c16'] and n_tr == 33, (removed, n_tr)
    print(f'self-checks passed; Fig. 2 draws {n_tr} grey transition pairs on s01 (caption: 33); cams16 only: {removed}')


if __name__ == '__main__':
    main()
