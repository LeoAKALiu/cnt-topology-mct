r"""Non-image Section 7 diagnostic figures for the 3 construction sites (`site-study-v1`).

Usage:
  PYTHONPATH=src;scripts python -P scripts/site_dataset/make_site_figures.py --selftest
  PYTHONPATH=src;scripts python -P scripts/site_dataset/make_site_figures.py

Strict Guardrails:
  - Reads ONLY numeric JSON/CSV summaries in reports/construction_videos/dataset_v1/.
  - NEVER reads, decodes, or embeds any worker video frames or crop images.
"""
import csv
import json
import os
import sys
import tempfile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
import numpy as np  # noqa: E402

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_SCRIPTS_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(_SCRIPTS_DIR)
for _p in (os.path.join(_REPO_ROOT, 'src'), _SCRIPTS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from site_dataset import REPORTS_V1_DIR  # noqa: E402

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
BLUE, ORANGE, GREEN, VERM, SKY, PURPLE, GREY = '#0072B2', '#E69F00', '#009E73', '#D55E00', '#56B4E9', '#CC79A7', '#777777'

SITE_DISPLAY = {
    'suhexi': 'site-SH (8 cams)',
    'jinan_ch': 'site-JN (10 cams)',
    'xian': 'site-XA (7 cams, ctrl)',
}
METHOD_DISPLAY = [
    ('em_full', 'EM (ours, full)'),
    ('em_plain', 'EM (ours, plain)'),
    ('cho', 'Cho 1.0 s'),
    ('chow', 'Cho 3.0 s'),
    ('lin_all', 'Lin all'),
]


def _save(fig, out_dir, name):
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for ext in ('pdf', 'png'):
        p = os.path.join(out_dir, f'{name}.{ext}')
        fig.savefig(p, bbox_inches='tight')
        paths.append(p)
    plt.close(fig)
    print('wrote', ', '.join(paths), flush=True)
    return paths


def make_topology_figure(reports_dir=REPORTS_V1_DIR, out_dir=None):
    out_dir = out_dir or reports_dir
    edges_data = json.load(open(os.path.join(reports_dir, 'stage3_topology_edges_v1.json'), encoding='utf-8'))
    prf_rows = list(csv.DictReader(open(os.path.join(reports_dir, 'stage3_topology_prf_v1.csv'), encoding='utf-8-sig')))
    prf_map = {(r['site'], r['regime'], r['method']): r for r in prf_rows}

    fig = plt.figure(figsize=(FULL_W, 148 * MM))
    gs = fig.add_gridspec(4, 6, height_ratios=[1, 1, 1, 1.05], width_ratios=[1, 1, 1, 1, 1, 1.35],
                          hspace=0.52, wspace=0.14)

    cmap = {(1, 1): BLUE, (1, 0): VERM, (0, 1): '#BBBBBB'}
    sites = ('suhexi', 'jinan_ch', 'xian')

    # Panels (a): 3 sites x 5 unsupervised methods undirected adjacency under Regime S
    for row_i, site in enumerate(sites):
        s_obj = edges_data['sites'][site]
        cams = s_obj['cameras']
        n_c = len(cams)
        ref_u = {tuple(sorted((e['cam_u'], e['cam_v']))) for e in s_obj['empirical_undirected']}
        s_reg = s_obj['regimes']['S']['methods']

        for col_j, (mkey, mlabel) in enumerate(METHOD_DISPLAY):
            ax = fig.add_subplot(gs[row_i, col_j])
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
                ax.set_ylabel(SITE_DISPLAY[site], fontsize=6.5, labelpad=3)

    # Panel (b) on right column: Regime F vs Regime S undirected F1 (rows 0-1) & Xi'an null FP (row 2)
    m_keys_b = ['em_full', 'cho', 'chow', 'lin_all']
    m_labs_b = ['EM full', 'Cho 1s', 'Cho 3s', 'Lin all']
    y_pos = np.arange(len(m_keys_b))
    for row_i, site in enumerate(sites):
        ax = fig.add_subplot(gs[row_i, 5])
        if site in ('suhexi', 'jinan_ch'):
            vals_f = [float(prf_map[(site, 'F', m)]['undir_f1']) for m in m_keys_b]
            vals_s = [float(prf_map[(site, 'S', m)]['undir_f1']) for m in m_keys_b]
            ax.barh(y_pos + 0.16, vals_f, height=0.30, color='#BBBBBB', label='Regime F (frozen)')
            ax.barh(y_pos - 0.16, vals_s, height=0.30, color=BLUE, label='Regime S (site-cal)')
            ax.set_xlim(0, 1.0)
            ax.set_xlabel('Undir. F1' if row_i == 1 else '')
            ax.set_title(f"{SITE_DISPLAY[site]}: F vs S F1" if row_i == 0 else "site-JN: F vs S F1", fontsize=6.4)
        else:
            vals_f = [int(prf_map[(site, 'F', m)]['null_fp']) for m in m_keys_b]
            vals_s = [int(prf_map[(site, 'S', m)]['null_fp']) for m in m_keys_b]
            ax.barh(y_pos + 0.16, vals_f, height=0.30, color='#BBBBBB', label='Regime F (frozen)')
            ax.barh(y_pos - 0.16, vals_s, height=0.30, color=VERM, label='Regime S (site-cal)')
            ax.set_xlim(0, 20.5)
            ax.set_xlabel('Null-pair FP (out of 20)')
            ax.set_title("site-XA false-edge check", fontsize=6.4)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(m_labs_b, fontsize=5.8)
        ax.invert_yaxis()
        ax.grid(axis='x', lw=0.3, color='#DDDDDD')
        if row_i == 0:
            ax.legend(loc='lower right', frameon=False, fontsize=5.5)

    # Panel (c): Bottom row - Transit-time alignment across shared directed corridors (Regime S)
    ax_c = fig.add_subplot(gs[3, 1:5])
    m_colors = {'em_full': BLUE, 'cho': SKY, 'lin_all': GREEN}
    m_names = {'em_full': 'EM (ours, full)', 'cho': 'Cho 1.0 s', 'lin_all': 'Lin all (0.5-peak)'}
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

    if all_pts:
        lo_l = min(all_pts) - 5.0
        hi_l = max(all_pts) + 10.0
    else:
        lo_l, hi_l = -10.0, 200.0
    ax_c.plot([lo_l, hi_l], [lo_l, hi_l], ls='--', lw=0.7, color='#333333')
    ax_c.set_xlim(lo_l, hi_l)
    ax_c.set_ylim(lo_l, hi_l)
    ax_c.set_xlabel('Empirical human-matched transit time median & [min, max] (s)')
    ax_c.set_ylabel('Learned transit window [lo, hi] (s)')
    ax_c.set_title('(c) Transit-time window alignment on shared directed empirical corridors (Regime S)', fontsize=7.0)
    ax_c.grid(lw=0.3, color='#DDDDDD')
    for mkey in ('em_full', 'cho', 'lin_all'):
        ax_c.plot([], [], 'o', color=m_colors[mkey], ms=3.5, label=m_names[mkey])
    ax_c.legend(loc='upper left', frameon=False, ncol=3)

    # Legend note for Panel (a)
    fig.text(
        0.10, 0.955,
        '(a) Undirected camera topology vs empirical worker transitions (Regime S; blue: true edge, vermilion: extra edge, grey: missed)',
        fontsize=7.1, weight='bold',
    )
    return _save(fig, out_dir, 'fig_site_topology')


def make_timelines_figure(reports_dir=REPORTS_V1_DIR, out_dir=None, n_chains=3):
    out_dir = out_dir or reports_dir
    data = json.load(open(os.path.join(reports_dir, 'stage3_timeline_chains_v1.json'), encoding='utf-8'))

    arms = [('a01_full', 'A01 (appearance only)'),
            ('em_bonus_full', 'EM + additive (ours)'),
            ('em_gatea_full', 'EM + tuned gate')]
    sites = ('suhexi', 'jinan_ch')
    v_styles = {
        'same': (GREEN, '-', 1.3),
        'diff': (VERM, '--', 1.2),
        'unsure': (ORANGE, ':', 1.1),
        'unseen': (BLUE, '-', 0.9),
    }

    fig, axes = plt.subplots(len(sites) * len(arms), n_chains, figsize=(FULL_W, 145 * MM), squeeze=False)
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
                    ax.add_patch(Rectangle((x0, yi - 0.28), w_m, 0.56, fc='#888888', ec='#333333', lw=0.4))
                n_ok = n_df = n_un = 0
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
                ax.set_title(f"{SITE_DISPLAY[site].split(' ')[0]} chain #{c_idx + 1}: "
                             f"{n_ok} same / {n_df} diff / {n_un} unver", fontsize=6.0, pad=2)
                if c_idx == 0:
                    ax.set_ylabel(arm_lab, fontsize=6.3)
                if r == len(sites) * len(arms) - 1:
                    ax.set_xlabel('Time in recording window (min)')

    for lab, (col, ls, lw) in [('Confirmed same worker', v_styles['same']),
                               ('Confirmed different worker', v_styles['diff']),
                               ('Unsure', v_styles['unsure']),
                               ('Unverified unanimous link', v_styles['unseen'])]:
        axes[-1, 0].plot([], [], color=col, ls=ls, lw=lw, label=lab)
    hs, labs = axes[-1, 0].get_legend_handles_labels()
    fig.legend(hs, labs, loc='lower center', ncol=4, frameon=False, fontsize=6.2)
    fig.tight_layout(h_pad=1.0, rect=(0, 0.04, 1, 0.98))
    fig.suptitle('Predicted multi-camera worker chains (Regime S, full): A01 vs EM + additive vs EM + tuned gate',
                 fontsize=7.5, weight='bold', y=0.995)
    return _save(fig, out_dir, 'fig_site_timelines')


def selftest():
    with tempfile.TemporaryDirectory() as td:
        # Build minimal synthetic inputs matching stage3 outputs
        edges_mock = {'sites': {}}
        prf_rows = []
        chains_mock = {'sites': {}}
        for site, n_c in (('suhexi', 4), ('jinan_ch', 4), ('xian', 4)):
            cams = [f'c{i}' for i in range(n_c)]
            emp_u = [{'cam_u': 'c0', 'cam_v': 'c1', 'n_same': 2}] if site != 'xian' else []
            emp_d = [{'src': 'c0', 'dst': 'c1', 'dt_median_s': 12.0, 'dt_min_s': 10.0, 'dt_max_s': 14.0}] if site != 'xian' else []
            regs = {}
            for rname in ('F', 'S'):
                ms = {}
                for mkey, _ in METHOD_DISPLAY:
                    ms[mkey] = {
                        'undir_links': [['c0', 'c1']] if site != 'xian' else [],
                        'cam_windows': {'c0->c1': {'lo': 8.0, 'hi': 16.0, 'center': 12.0}} if site != 'xian' else {},
                    }
                    prf_rows.append({
                        'site': site, 'regime': rname, 'method': mkey,
                        'undir_p': '1.0', 'undir_r': '1.0', 'undir_f1': '1.0' if site != 'xian' else '0.0',
                        'null_fp': '0',
                    })
                regs[rname] = {'methods': ms}
            edges_mock['sites'][site] = {
                'cameras': cams, 'empirical_undirected': emp_u, 'empirical_directed': emp_d, 'regimes': regs,
            }
            if site != 'xian':
                chains_mock['sites'][site] = {
                    'cameras': cams,
                    'chains': {
                        arm: [{
                            'nodes': [
                                {'tracklet_id': 't1', 'cam': 'c0', 't0_s': 60.0, 't1_s': 75.0},
                                {'tracklet_id': 't2', 'cam': 'c1', 't0_s': 87.0, 't1_s': 100.0},
                            ],
                            'edges': [{'a': 't1', 'b': 't2', 'dt_s': 12.0, 'verdict': 'same'}],
                        }]
                        for arm in ('a01_full', 'em_bonus_full', 'em_gatea_full')
                    },
                }

        json.dump(edges_mock, open(os.path.join(td, 'stage3_topology_edges_v1.json'), 'w'))
        with open(os.path.join(td, 'stage3_topology_prf_v1.csv'), 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, list(prf_rows[0].keys()))
            wr.writeheader()
            wr.writerows(prf_rows)
        json.dump(chains_mock, open(os.path.join(td, 'stage3_timeline_chains_v1.json'), 'w'))

        p1 = make_topology_figure(reports_dir=td, out_dir=td)
        p2 = make_timelines_figure(reports_dir=td, out_dir=td, n_chains=2)
        for p in p1 + p2:
            assert os.path.isfile(p) and os.path.getsize(p) > 0, p
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--selftest']:
        selftest()
    else:
        make_topology_figure()
        make_timelines_figure()
