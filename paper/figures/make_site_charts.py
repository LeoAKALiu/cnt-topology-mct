r"""Non-image Section 7 diagnostic figures (`fig_site_topology`, `fig_site_timelines`)
generated directly into `paper/figures/` with jargon-free publication labels.

Strict Guardrails:
  - Reads ONLY numeric JSON/CSV summaries in reports/construction_videos/dataset_v1/.
  - NEVER reads, decodes, or embeds any worker video frames or crop images.
"""
import csv
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import figcheck  # noqa: E402
import palette as pal  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
REPORTS_V1_DIR = os.path.join(ROOT, 'reports', 'construction_videos', 'dataset_v1')

MM, FULL_W = 1 / 25.4, 190 / 25.4
plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 7,
    'axes.titlesize': 7.5,
    'axes.labelsize': 7,
    'xtick.labelsize': 6.2,
    'ytick.labelsize': 6.2,
    'legend.fontsize': 6.3,
    'axes.linewidth': 0.6,
    'pdf.fonttype': 42,
    'savefig.dpi': 300,
})
BLUE, ORANGE, GREEN, VERM, SKY, PURPLE, GREY = (
    pal.ADDITIVE, pal.UNSURE_WARN, pal.LIN, pal.GATE, pal.CHO, pal.ORACLE, pal.A01
)

SITE_DISPLAY = {
    'suhexi': 'site-SH (8 cams)',
    'jinan_ch': 'site-JN (10 cams)',
    'xian': 'site-XA (7 cams, ctrl)',
}
METHOD_DISPLAY = [
    ('em_full', 'Learned (full)'),
    ('em_plain', 'Learned (plain)'),
    ('cho', 'Cho 1.0 s'),
    ('chow', 'Cho 3.0 s'),
    ('lin_all', 'Lin all-pairs'),
]


def _save(fig, name):
    paths = []
    for ext in ('pdf', 'png'):
        p = os.path.join(HERE, f'{name}.{ext}')
        fig.savefig(p, bbox_inches='tight')
        assert os.path.exists(p) and os.path.getsize(p) > 5_000, (p, os.path.getsize(p))
        paths.append(p)
    plt.close(fig)
    print('wrote', ', '.join(paths), flush=True)
    return paths


def make_topology_figure():
    edges_data = json.load(open(os.path.join(REPORTS_V1_DIR, 'stage3_topology_edges_v1.json'), encoding='utf-8'))
    prf_rows = list(csv.DictReader(open(os.path.join(REPORTS_V1_DIR, 'stage3_topology_prf_v1.csv'), encoding='utf-8-sig')))
    prf_map = {(r['site'], r['regime'], r['method']): r for r in prf_rows}

    fig = plt.figure(figsize=(FULL_W, 160 * MM))
    # matrices (a) and bars (b) get separate grids so the bar labels never reach into the last matrix column
    outer = fig.add_gridspec(2, 1, height_ratios=[3.0, 1.25], hspace=0.30, left=0.085, right=0.985, top=0.925, bottom=0.075)
    top = outer[0].subgridspec(1, 2, width_ratios=[5.0, 1.5], wspace=0.30)
    mat_gs = top[0].subgridspec(3, 5, hspace=0.42, wspace=0.10)
    bar_gs = top[1].subgridspec(3, 1, hspace=0.75)

    cmap = {(1, 1): pal.TRUE_SAME, (1, 0): pal.FALSE_DIFF, (0, 1): pal.NEUTRAL_LIGHT}
    sites = ('suhexi', 'jinan_ch', 'xian')
    row_axes = []   # first matrix of each site row (bars are aligned to it)
    row_label = {'suhexi': 'site-SH\n(8 cams)', 'jinan_ch': 'site-JN\n(10 cams)', 'xian': 'site-XA\n(7 cams, control)'}

    for row_i, site in enumerate(sites):
        s_obj = edges_data['sites'][site]
        cams = s_obj['cameras']
        n_c = len(cams)
        ref_u = {tuple(sorted((e['cam_u'], e['cam_v']))) for e in s_obj['empirical_undirected']}
        s_reg = s_obj['regimes']['S']['methods']

        for col_j, (mkey, mlabel) in enumerate(METHOD_DISPLAY):
            ax = fig.add_subplot(mat_gs[row_i, col_j])
            pred_u = {tuple(sorted(x)) for x in s_reg[mkey]['undir_links']}
            for i in range(n_c):
                for j in range(n_c):
                    if i == j:
                        ax.add_patch(Rectangle((j, i), 1, 1, fc='#EEEEEE', ec='white', lw=0.25))
                        continue
                    pair = tuple(sorted((cams[i], cams[j])))
                    st = (int(pair in pred_u), int(pair in ref_u))
                    if st in cmap:
                        ax.add_patch(Rectangle((j, i), 1, 1, fc=cmap[st], ec='white', lw=0.25))
            ax.set_xlim(0, n_c)
            ax.set_ylim(n_c, 0)
            ax.set_aspect('equal')
            ticks = [0.5, (n_c // 2) + 0.5, n_c - 0.5] if n_c >= 5 else [0.5, n_c - 0.5]
            tlabels = ['1', str((n_c // 2) + 1), str(n_c)] if n_c >= 5 else ['1', str(n_c)]
            ax.set_xticks(ticks)
            ax.set_xticklabels(tlabels if row_i == len(sites) - 1 else [], fontsize=5.6)
            ax.set_yticks(ticks)
            ax.set_yticklabels(tlabels if col_j == 0 else [], fontsize=5.6)
            ax.tick_params(length=0)
            for sp in ax.spines.values():
                sp.set_linewidth(0.45)

            sc = prf_map.get((site, 'S', mkey), {})
            if site == 'xian':
                title_sub = f"null FP {sc.get('null_fp', 0)}/20"
            else:
                title_sub = f"P {float(sc.get('undir_p', 0)):.2f}  R {float(sc.get('undir_r', 0)):.2f}"
            if row_i == 0:
                ax.set_title(f'{mlabel}\n{title_sub}', fontsize=6.4)
            else:
                ax.set_title(title_sub, fontsize=6.1, pad=2)
            if col_j == 0:
                ax.set_ylabel(row_label[site], fontsize=6.5, labelpad=3)
            if col_j == 0:
                row_axes.append(ax)

    for ax in fig.axes:
        ax.apply_aspect()   # square matrices: settle their final boxes before aligning bars and headings
    ax_a0, ax_a2 = row_axes[0], row_axes[-1]
    m_keys_b = ['em_full', 'cho', 'chow', 'lin_all']
    m_labs_b = ['Learned full', 'Cho 1.0 s', 'Cho 3.0 s', 'Lin all']
    y_pos = np.arange(len(m_keys_b))
    bar_axes = []
    for row_i, site in enumerate(sites):
        ax = fig.add_subplot(bar_gs[row_i, 0])
        bar_axes.append(ax)
        pb, pm = ax.get_position(), row_axes[row_i].get_position()
        ax.set_position((pb.x0, pm.y1 - 0.78 * pm.height, pb.width, 0.78 * pm.height))   # top-aligned with the site's matrices
        if site in ('suhexi', 'jinan_ch'):
            vals_f = [float(prf_map[(site, 'F', m)]['undir_f1']) for m in m_keys_b]
            vals_s = [float(prf_map[(site, 'S', m)]['undir_f1']) for m in m_keys_b]
            ax.barh(y_pos - 0.16, vals_f, height=0.30, color=pal.NEUTRAL_LIGHT)
            ax.barh(y_pos + 0.16, vals_s, height=0.30, color=pal.ADDITIVE)
            ax.set_xlim(0, 1.0)
            ax.set_xticks([0, 0.5, 1.0])
            ax.set_xlabel('undirected F1', labelpad=1.5)
            ax.set_title(SITE_DISPLAY[site].split(' ')[0], fontsize=6.4, pad=2)
        else:
            vals_f = [int(prf_map[(site, 'F', m)]['null_fp']) for m in m_keys_b]
            vals_s = [int(prf_map[(site, 'S', m)]['null_fp']) for m in m_keys_b]
            ax.barh(y_pos - 0.16, vals_f, height=0.30, color=pal.NEUTRAL_LIGHT)
            ax.barh(y_pos + 0.16, vals_s, height=0.30, color=pal.FALSE_DIFF)
            ax.set_xlim(0, 20.5)
            ax.set_xticks([0, 10, 20])
            ax.set_xlabel('false edges among the 20\nzero-transition pairs', labelpad=1.5)
            ax.set_title('site-XA (control)', fontsize=6.4, pad=2)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(m_labs_b, fontsize=5.8)
        ax.tick_params(axis='y', length=0)
        ax.invert_yaxis()
        ax.grid(axis='x', lw=0.3, color='#DDDDDD')
        ax.set_axisbelow(True)

    c_gs = outer[1].subgridspec(1, 2, width_ratios=[2.15, 1], wspace=0.08)
    ax_c, ax_key = fig.add_subplot(c_gs[0, 0]), fig.add_subplot(c_gs[0, 1])
    ax_key.axis('off')
    m_colors = {'em_full': BLUE, 'cho': SKY, 'lin_all': GREEN}
    m_names = {'em_full': 'Learned (full)', 'cho': 'Cho 1.0 s', 'lin_all': 'Lin all-pairs (0.5-peak)'}
    all_pts = []
    for site in ('suhexi', 'jinan_ch', 'xian'):
        s_obj = edges_data['sites'][site]
        emp_dir = {(e['src'], e['dst']): e for e in s_obj['empirical_directed']}
        for mkey in ('em_full', 'cho', 'lin_all'):
            wins = s_obj['regimes']['S']['methods'][mkey]['cam_windows']
            for edge_str, w in wins.items():
                src, dst = edge_str.split('->')
                if (src, dst) in emp_dir:
                    emp_e = emp_dir[(src, dst)]
                    x_med = float(emp_e['dt_median_s'])
                    x_lo, x_hi = float(emp_e['dt_min_s']), float(emp_e['dt_max_s'])
                    y_lo, y_hi = float(w['lo']), float(w['hi'])
                    y_mid = float(w['center'])
                    col = m_colors[mkey]
                    ax_c.plot([x_lo, x_hi], [y_mid, y_mid], color=col, lw=0.8, alpha=0.55)
                    ax_c.plot([x_med, x_med], [y_lo, y_hi], color=col, lw=0.9, alpha=0.55)
                    ax_c.plot([x_med], [y_mid], 'o', color=col, ms=3.0)
                    all_pts.extend([x_med, x_lo, x_hi, y_mid, y_lo, y_hi])

    lo_l, hi_l = (min(all_pts) - 5.0, max(all_pts) + 10.0) if all_pts else (-10.0, 200.0)
    ax_c.plot([lo_l, hi_l], [lo_l, hi_l], ls='--', lw=0.7, color='#333333')
    ax_c.set_xlim(lo_l, hi_l)
    ax_c.set_ylim(lo_l, hi_l)
    ax_c.set_xlabel('empirical human-matched transit time: median, [min, max] (s)')
    ax_c.set_ylabel('fitted transit window\ncentre, [lo, hi] (s)')
    ax_c.grid(lw=0.3, color='#DDDDDD')
    ax_c.set_axisbelow(True)

    # keys: (b) regimes and (c) topologies, beside panel (c) instead of on top of the data
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    leg_b = ax_key.legend([Patch(color=pal.NEUTRAL_LIGHT), Patch(color=pal.ADDITIVE), Patch(color=pal.FALSE_DIFF)],
                          ['frozen regime', 'site-calibrated regime (F1)', 'site-calibrated regime (false edges)'],
                          title='(b) regime', title_fontsize=6.4, loc='upper left', bbox_to_anchor=(0.02, 1.0), frameon=False,
                          fontsize=6.0, handlelength=1.4, alignment='left')
    ax_key.add_artist(leg_b)
    ax_key.legend([Line2D([], [], ls='none', marker='o', ms=3.5, color=m_colors[k]) for k in ('em_full', 'cho', 'lin_all')],
                  [m_names[k] for k in ('em_full', 'cho', 'lin_all')], title='(c) topology', title_fontsize=6.4,
                  loc='lower left', bbox_to_anchor=(0.02, 0.0), frameon=False, fontsize=6.0, handlelength=1.4, alignment='left')

    # panel headings above the panels' own titles; the matrix colour key under the matrices
    y_head = ax_a0.get_position().y1 + 0.052
    fig.text(0.005, y_head, '(a) Undirected camera links vs empirical worker transitions (site-calibrated)',
             fontsize=7.2, weight='bold', va='bottom')
    fig.text(bar_axes[0].get_position().x0 - 0.075, y_head, '(b) Frozen vs site-calibrated',
             fontsize=7.2, weight='bold', va='bottom')
    fig.text(ax_a2.get_position().x0, ax_a2.get_position().y0 - 0.032,
             'green: link also in the empirical reference, crimson: extra link, grey: missed link, pale diagonal: same camera',
             fontsize=6.0, color=pal.INK, va='top')
    fig.text(0.005, ax_c.get_position().y1 + 0.014,
             '(c) Transit-time windows on shared directed empirical corridors (site-calibrated)',
             fontsize=7.2, weight='bold', va='bottom')
    n_chk = figcheck.assert_clean(fig, 'fig_site_topology')
    print(f'fig_site_topology layout check: {n_chk} text artists, no overlap', flush=True)
    return _save(fig, 'fig_site_topology')


def make_timelines_figure(n_chains=3):
    data = json.load(open(os.path.join(REPORTS_V1_DIR, 'stage3_timeline_chains_v1.json'), encoding='utf-8'))

    # row names as in the Fig. 16 caption; two lines so a label never exceeds its row height
    arms = [('a01_full', 'Appearance\nonly (A01)'),
            ('em_bonus_full', 'Learned +\nadditive'),
            ('em_gatea_full', 'Learned +\ntuned gate')]
    sites = ('suhexi', 'jinan_ch')
    v_styles = {
        'same': (pal.TRUE_SAME, '-', 1.3),
        'diff': (pal.FALSE_DIFF, '--', 1.2),
        'unsure': (pal.UNSURE_WARN, ':', 1.1),
        'unseen': (pal.UNVERIFIED, '-', 0.9),
    }

    fig = plt.figure(figsize=(FULL_W, 142 * MM))
    # one spacer row separates the two site blocks
    gs = fig.add_gridspec(len(sites) * len(arms) + 1, n_chains, height_ratios=[1, 1, 1, 0.16, 1, 1, 1],
                          hspace=0.75, wspace=0.17, left=0.125, right=0.99, top=0.93, bottom=0.10)
    axes = np.array([[fig.add_subplot(gs[r + (r >= len(arms)), c]) for c in range(n_chains)]
                     for r in range(len(sites) * len(arms))])
    for s_idx, site in enumerate(sites):
        s_obj = data['sites'][site]
        cams = s_obj['cameras']
        chains_map = s_obj['chains']
        for a_idx, (arm_k, arm_lab) in enumerate(arms):
            r = s_idx * len(arms) + a_idx
            c_list = chains_map.get(arm_k, [])
            for c_idx in range(n_chains):
                ax = axes[r, c_idx]
                if c_idx >= len(c_list):
                    ax.axis('off')
                    continue
                ch = c_list[c_idx]
                nodes_l = ch['nodes']
                t_map = {n['tracklet_id']: n for n in nodes_l}
                used_cams = sorted({n['cam'] for n in nodes_l})
                for n in nodes_l:
                    yi = used_cams.index(n['cam'])
                    x0 = n['t0_s'] / 60.0
                    w_m = max(0.06, (n['t1_s'] - n['t0_s']) / 60.0)
                    ax.add_patch(Rectangle((x0, yi - 0.28), w_m, 0.56, fc=pal.NEUTRAL, ec=pal.INK, lw=0.4))
                n_ok = n_df = n_us = n_un = 0
                for e in ch['edges']:
                    na, nb = t_map[e['a']], t_map[e['b']]
                    col, ls, lw = v_styles.get(e['verdict'], (BLUE, '-', 0.9))
                    ax.plot([na['t1_s'] / 60.0, nb['t0_s'] / 60.0],
                            [used_cams.index(na['cam']), used_cams.index(nb['cam'])],
                            color=col, ls=ls, lw=lw)
                    if e['verdict'] == 'same':
                        n_ok += 1
                    elif e['verdict'] == 'diff':
                        n_df += 1
                    elif e['verdict'] == 'unsure':
                        n_us += 1
                    else:
                        n_un += 1
                ax.set_ylim(-0.6, len(used_cams) - 0.4)
                ax.set_yticks(range(len(used_cams)))
                ax.set_yticklabels([f'C{cams.index(c) + 1}' for c in used_cams], fontsize=5.5)
                t0_min = min(n['t0_s'] for n in nodes_l) / 60.0
                t1_min = max(n['t1_s'] for n in nodes_l) / 60.0
                pad = max(0.25, 0.08 * (t1_min - t0_min))
                ax.set_xlim(t0_min - pad, t1_min + pad)
                ax.grid(axis='x', lw=0.3, color='#EEEEEE')
                counts = [f'{n_ok} same', f'{n_df} different'] + ([f'{n_us} unsure'] if n_us else []) \
                    + ([f'{n_un} unverified'] if n_un else [])
                ax.set_title(f"chain #{c_idx + 1}: " + ', '.join(counts), fontsize=6.0, pad=2)
                ax.tick_params(axis='x', labelsize=5.8, pad=1.5)
                if c_idx == 0:
                    ax.set_ylabel(arm_lab, fontsize=6.2, labelpad=2)
                if a_idx == len(arms) - 1:
                    ax.set_xlabel('time in recording window (min)', fontsize=6.3, labelpad=1.5)

    # site blocks: a rotated group label with a bracket line at the far left, and the block heading
    for s_idx, site in enumerate(sites):
        top_ax, bot_ax = axes[s_idx * len(arms), 0], axes[s_idx * len(arms) + len(arms) - 1, 0]
        y0, y1 = bot_ax.get_position().y0, top_ax.get_position().y1
        fig.add_artist(plt.Line2D([0.024, 0.024], [y0, y1], transform=fig.transFigure, color=pal.MUTED_INK, lw=0.8))
        fig.text(0.012, (y0 + y1) / 2, SITE_DISPLAY[site], rotation=90, ha='center', va='center',
                 fontsize=6.8, weight='bold', color=pal.INK)
    fig.text(0.005, 0.992, 'Top-3 predicted multi-camera worker chains per site (site-calibrated, full protocol)',
             fontsize=7.2, weight='bold', va='top')

    for lab, (col, ls, lw) in [('Confirmed same worker', v_styles['same']),
                               ('Confirmed different worker', v_styles['diff']),
                               ('Unsure', v_styles['unsure']),
                               ('Unverified unanimous link', v_styles['unseen'])]:
        axes[-1, 0].plot([], [], color=col, ls=ls, lw=lw, label=lab)
    hs, labs = axes[-1, 0].get_legend_handles_labels()
    fig.legend(hs, labs, loc='lower center', bbox_to_anchor=(0.56, 0.0), ncol=4, frameon=False, fontsize=6.2)
    n_chk = figcheck.assert_clean(fig, 'fig_site_timelines')
    print(f'fig_site_timelines layout check: {n_chk} text artists, no overlap', flush=True)
    return _save(fig, 'fig_site_timelines')


def main():
    make_topology_figure()
    make_timelines_figure()


if __name__ == '__main__':
    main()
