"""Effect figures from the dev s01 capture (paper/figures/dump_dev_s01.py -> data/derived/paper_figs/; post hoc, dev
scene, frozen m4-v5 values; illustration only, no verdicts). No video frames are read.

  fig_topology    learned / Cho / Lin all / Lin gt / oracle camera links against the history's GT camera links (cams16
                  full), and the learned vs oracle transit-time windows of the zone edges both share
  fig_candidates  share of GT hand-off pairs that remain candidates under each usage, and score distributions of
                  same- vs different-worker candidate pairs for A01, the additive prior and the tuned gate
  fig_timelines   cross-camera identity timelines of four GT workers under A01, additive and tuned gate

    python paper/figures/make_effect_figures.py
"""
import json
import os
import pickle
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import figcheck  # noqa: E402
import palette as pal  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
D = os.path.join(ROOT, 'data', 'derived', 'paper_figs')
MM, FULL_W, FPS = 1 / 25.4, 190 / 25.4, 23
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7, 'axes.titlesize': 7.5, 'axes.labelsize': 7,
                     'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5, 'legend.fontsize': 6.5, 'axes.linewidth': 0.6,
                     'pdf.fonttype': 42, 'savefig.dpi': 300})
ORDER = ['f_start', 'f_end', 'tracklet_id']   # tracklet order of the hand-off evaluation (src/cnt/evaluate.py _adjacent_pairs)
BLUE, ORANGE, GREEN, VERM, SKY, PURPLE, GREY = (
    pal.ADDITIVE, pal.UNSURE_WARN, pal.LIN, pal.GATE, pal.CHO, pal.ORACLE, pal.A01
)
CAMS = [f'c{i:02d}' for i in range(1, 17)]


def save(fig, name, inside=()):
    n = figcheck.assert_clean(fig, name, inside=inside)   # no overlapping text, no label or legend inside a foreign axes
    print(f'{name} layout check: {n} text artists, no overlap')
    for ext in ('pdf', 'png'):
        fig.savefig(os.path.join(HERE, f'{name}.{ext}'), bbox_inches='tight')
    plt.close(fig)
    print('wrote', name)


# ---------------------------------------------------------------- learned topology
def fig_topology():
    L = json.load(open(os.path.join(D, 's01_links.json'), encoding='utf-8'))['cams16']
    T = json.load(open(os.path.join(D, 's01_topologies.json'), encoding='utf-8'))
    rows = [('learned', 'em_full'), ('Cho 1.0 s', 'cho'), ('Lin all', 'lin_all'), ('Lin gt', 'lin_gt'), ('oracle', 'oracle_bonus_full')]
    ref = {tuple(x) for x in L['em_full']['ref_history_oracle']}
    assert all({tuple(x) for x in L[r]['ref_history_oracle']} == ref for _, r in rows)   # one reference per history
    W, H = 190, 60   # mm; axes are placed in millimetres so the five squares and the scatter share one top line
    fig = plt.figure(figsize=(W * MM, H * MM))
    at = lambda x, y, w, h: fig.add_axes((x / W, y / H, w / W, h / H))  # noqa: E731
    m, gap, x0, top = 24.0, 2.2, 6.5, 46.5
    out = {}
    cmap = {(1, 1): pal.TRUE_SAME, (1, 0): pal.FALSE_DIFF, (0, 1): pal.NEUTRAL_LIGHT}
    for k, (lab, r) in enumerate(rows):
        ax = at(x0 + k * (m + gap), top - m, m, m)
        pred = {tuple(x) for x in L[r]['links']} - {(c, c) for c in CAMS}
        tp, fp, fn = len(pred & ref), len(pred - ref), len(ref - pred)
        out[r] = (tp, fp, fn)
        for i, a in enumerate(CAMS):
            for j, b in enumerate(CAMS):
                st = (int((a, b) in pred), int((a, b) in ref))
                if st in cmap:
                    ax.add_patch(Rectangle((j, i), 1, 1, fc=cmap[st], ec='white', lw=0.3))
        ax.set_xlim(0, 16); ax.set_ylim(16, 0); ax.set_aspect('equal')
        ax.set_xticks([0.5, 7.5, 15.5]); ax.set_xticklabels(['1', '8', '16']); ax.set_yticks([0.5, 7.5, 15.5])
        ax.set_yticklabels(['1', '8', '16'] if k == 0 else [])
        ax.tick_params(length=0, labelsize=5.8)
        for s in ax.spines.values():
            s.set_linewidth(0.4)
        p, rc = tp / max(tp + fp, 1), tp / max(tp + fn, 1)
        ax.set_title(f'{lab}\nP {p:.2f}  R {rc:.2f}', fontsize=6.8, pad=3)
    fig.text(x0 / W, (top - m - 4.4) / H, '(a) camera numbers: exit camera (rows) → entry camera (columns);\n'
             'green: link also in the history GT, crimson: extra link, grey: missed link', fontsize=6, color=pal.INK,
             va='top', linespacing=1.35)
    # (b) windows of the cross-camera zone edges present in both learned and oracle topologies (cams16 full)
    em, orc = T['em']['cams16/full'], T['oracle']['cams16/full']
    cross = lambda k: k.split('->')[0].split('#')[0] != k.split('->')[1].split('#')[0]  # noqa: E731
    both = sorted(k for k in em if k in orc and cross(k))
    xs = x0 + 5 * m + 4 * gap + 15.5   # room for the scatter's y label and tick labels
    ax = at(xs, top - 34, 34, 34)
    for k in both:
        mo, ml = (orc[k]['lo'] + orc[k]['hi']) / 2, (em[k]['lo'] + em[k]['hi']) / 2
        col = ORANGE if orc[k]['lo'] < 0 else BLUE
        ax.plot([mo, mo], [em[k]['lo'], em[k]['hi']], color=col, lw=0.5, alpha=0.5)
        ax.plot([orc[k]['lo'], orc[k]['hi']], [ml, ml], color=col, lw=0.5, alpha=0.5)
        ax.plot([mo], [ml], 'o', color=col, ms=2.5)
    lim = [-360, 150]   # covers every window extent of the shared edges
    ax.plot(lim, lim, color='#333333', lw=0.6, ls='--'); ax.set_xlim(lim); ax.set_ylim(lim); ax.set_aspect('equal')
    ax.set_xlabel('oracle window (s)', labelpad=1.5); ax.set_ylabel('learned window (s)', labelpad=1)
    ax.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(200)); ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(100))
    ax.tick_params(labelsize=5.8, pad=1.5)
    ax.plot([], [], 'o', color=BLUE, ms=3, label='oracle window above 0')
    ax.plot([], [], 'o', color=ORANGE, ms=3, label='oracle window reaching\nbelow 0 (overlap)')
    hs, labs = ax.get_legend_handles_labels()   # key of (b) under the matrices, next to the key of (a)
    fig.legend(hs, labs, loc='upper right', bbox_to_anchor=((x0 + 5 * m + 4 * gap) / W, (top - m - 4.4) / H), frameon=False,
               fontsize=6, handletextpad=0.3, borderaxespad=0, labelspacing=0.35, title='(b) points: window centres,\nbars: extents',
               title_fontsize=6, alignment='left')
    ax.grid(lw=0.3, color='#DDDDDD')
    ax.set_axisbelow(True)
    fig.text(0.5 / W, (H - 2.2) / H, '(a) Camera links, cams16 full', fontsize=7.5, weight='bold', va='top')
    fig.text((xs - 14.5) / W, (H - 2.2) / H, f'(b) Windows of the {len(both)} shared\ncross-camera zone edges',
             fontsize=7.5, weight='bold', va='top', linespacing=1.2)
    save(fig, 'fig_topology')
    return out, len(both), len(em), len(orc)


# ---------------------------------------------------------------- candidates and scores
def fig_candidates():
    m = pickle.load(open(os.path.join(D, 's01_metrics.pkl'), 'rb'))
    fig = plt.figure(figsize=(FULL_W, 70 * MM))
    gs = fig.add_gridspec(1, 4, width_ratios=[1.35, 1, 1, 1], wspace=0.45)
    ax = fig.add_subplot(gs[0, 0])
    bars = [('A01 / any additive prior', 'a01_full', 'candidates', GREY), ('learned + window gate', 'em_gatea_full', 'candidates', VERM),
            ('oracle + window gate', 'oracle_gatea_full', 'candidates', PURPLE),
            ('Cho 1.0 s, native (plain)', 'cho', 'gating', SKY), ('Lin all, native (plain)', 'lin_all', 'gating', GREEN)]
    out = {}
    for cs, dy in (('cams16', 0.2), ('cams11', -0.2)):
        for i, (lab, r, key, col) in enumerate(bars):
            g = m[cs][r][key]
            out[(cs, r)] = (g['true_match_retention'], g['n_kept'], g['n_candidates'])
            y = len(bars) - 1 - i + dy
            ax.barh(y, g['true_match_retention'], height=0.36, color=col, alpha=1.0 if cs == 'cams16' else 0.45)
    # every additive row keeps A01's candidate set
    for cs in ('cams16', 'cams11'):
        for r in ('em_full', 'oracle_bonus_full', 'cho_bonus_full', 'lin_all_bonus_full'):
            assert m[cs][r]['candidates'] == m[cs]['a01_full']['candidates'], (cs, r)
    ax.set_yticks(range(len(bars))[::-1]); ax.set_yticklabels([b[0] for b in bars]); ax.tick_params(axis='y', length=0)
    ax.set_xlim(0, 1); ax.set_xlabel('share of GT hand-off pairs\nthat remain candidates')
    ax.set_title('(a) candidates kept (full protocol)', fontsize=7)
    ax.legend([Patch(color=GREY), Patch(color=GREY, alpha=0.45)], ['cams16', 'cams11'], loc='lower right', frameon=False,
              fontsize=6, handlelength=1.4, borderaxespad=0.4)
    ax.grid(axis='x', lw=0.3, color='#DDDDDD')
    # (b) score distributions, cams16 full
    bins = np.linspace(0, 1.25, 51)
    theta_labels = []
    for k, (lab, r, col) in enumerate([('A01', 'a01_full', GREY), ('learned + additive', 'em_full', BLUE),
                                       ('learned + window gate', 'em_gatea_full', VERM)]):
        z = np.load(os.path.join(D, f's01_scores_cams16_{r}.npz'))
        ax = fig.add_subplot(gs[0, k + 1])
        s, same, thr = z['s'], z['same'], float(z['thr'])
        out[('scores', r)] = (int(same.sum()), int((~same).sum()), thr)
        ax.hist(s[~same], bins=bins, color=pal.NEUTRAL_LIGHT, label='different workers')
        ax.hist(s[same], bins=bins, color=col, label='same worker')
        ax.axvline(thr, color=pal.INK, lw=0.8, ls='--')
        ax.set_yscale('log'); ax.set_xlabel('pair score S'); ax.set_title(f'({"bcd"[k]}) {lab}', fontsize=7)
        ax.set_xlim(-0.06, 1.42)   # room for the threshold label right of the dashed line
        theta_labels.append((ax.annotate(f'θ = {thr:g}', xy=(thr, 0.97), xycoords=ax.get_xaxis_transform(), xytext=(2, 0),
                                         textcoords='offset points', fontsize=5.8, va='top'), ax))
        if k == 0:
            ax.set_ylabel('scored pairs (log scale)', labelpad=1)
    ax.hist([], color=pal.NEUTRAL_LIGHT, label='pairs of different workers')
    ax.hist([], color=pal.INK, label='pairs of the same worker (panel colour)')
    hs, labs = ax.get_legend_handles_labels()
    fig.legend(hs[-2:], labs[-2:], loc='lower center', ncol=2, frameon=False, bbox_to_anchor=(0.62, -0.1))
    save(fig, 'fig_candidates', inside=theta_labels)
    return out


# ---------------------------------------------------------------- identity timelines
def fig_timelines(n_workers=4):
    t = pd.read_csv(os.path.join(D, 's01_tracklets.csv'))
    p = pd.read_csv(os.path.join(D, 's01_pids.csv'), dtype={'pid': str})
    p = p[p.camera_set == 'cams16']
    t = t[t.gid.notna()]
    gid_of = t.set_index('tracklet_id').gid
    # selection rule: the workers with the most camera changes, ties by smaller gid. Tracklets were ordered by f_start
    # only until 2026-11-26 (first figure: workers 29, 19, 27, 67); the order is now the evaluator's
    hand = t.sort_values(ORDER).groupby('gid').cam.apply(lambda c: int((c.to_numpy()[1:] != c.to_numpy()[:-1]).sum()))
    pick = sorted(hand.index, key=lambda g: (-hand[g], g))[:n_workers]
    rows = [('A01', 'a01_full'), ('learned + additive', 'em_full'), ('learned + window gate', 'em_gatea_full')]
    fig, axes = plt.subplots(len(rows), n_workers, figsize=(FULL_W, 118 * MM), sharex='col')
    out = {}
    for i, (lab, r) in enumerate(rows):
        pid = p[p.row == r].set_index('tracklet_id').pid
        tp = t.assign(pid=t.tracklet_id.map(pid)).sort_values(['pid'] + ORDER)
        nxt = dict(zip(tp.tracklet_id, tp.groupby('pid').tracklet_id.shift(-1)))   # predicted successor in each chain
        for j, g in enumerate(pick):
            ax = axes[i, j]
            tg = t[t.gid == g].sort_values(ORDER).reset_index(drop=True)
            cams = sorted(tg.cam.unique())
            for x in tg.itertuples():
                ax.add_patch(Rectangle((x.f_start / FPS, cams.index(x.cam) - 0.3), (x.f_end - x.f_start) / FPS, 0.6,
                                       fc=pal.NEUTRAL, ec='none'))
            ok = miss = 0
            for a, b in zip(tg.itertuples(), tg.iloc[1:].itertuples()):
                same = pid[a.tracklet_id] == pid[b.tracklet_id]
                ok, miss = ok + int(same), miss + int(not same)
                ax.plot([a.f_end / FPS, b.f_start / FPS], [cams.index(a.cam), cams.index(b.cam)],
                        color=pal.TRUE_SAME if same else pal.NEUTRAL_LIGHT, lw=1.2 if same else 0.7, ls='-' if same else ':')
            wrong = 0
            for x in tg.itertuples():
                s = nxt.get(x.tracklet_id)
                if isinstance(s, str) and gid_of.get(s) != g:
                    wrong += 1
                    ax.plot([x.f_end / FPS], [cams.index(x.cam)], 'x', color=pal.FALSE_DIFF, ms=4, mew=1.1)
            out[(r, g)] = (ok, miss, wrong, len(tg))
            ax.set_ylim(-0.7, len(cams) - 0.3); ax.set_yticks(range(len(cams)))
            ax.set_yticklabels([c.upper() for c in cams], fontsize=5.6)
            ax.set_xlim(tg.f_start.min() / FPS - 5, tg.f_end.max() / FPS + 5)
            ax.set_title(f'{ok} of {ok + miss} linked, {wrong} wrong', fontsize=6.3)
            ax.grid(axis='x', lw=0.3, color=pal.PANEL_BG)
            if j == 0:
                ax.set_ylabel(lab, fontsize=7)
            if i == len(rows) - 1:
                ax.set_xlabel('time (s)')
            if i == 0:
                ax.text(0.5, 1.3, f'worker {int(g)}: {len(tg)} tracklets', transform=ax.transAxes, ha='center',
                        fontsize=6.8, weight='bold')
    axes[-1, 0].plot([], [], color=pal.TRUE_SAME, lw=1.2, label='consecutive tracklets given the same identity')
    axes[-1, 0].plot([], [], color=pal.NEUTRAL_LIGHT, lw=0.7, ls=':', label='not linked')
    axes[-1, 0].plot([], [], 'x', color=pal.FALSE_DIFF, ms=4, mew=1.1, label='next tracklet of its predicted identity is another worker')
    hs, labs = axes[-1, 0].get_legend_handles_labels()
    fig.legend(hs, labs, loc='lower center', ncol=3, frameon=False)
    fig.tight_layout(h_pad=1.2, rect=(0, 0.05, 1, 1))
    save(fig, 'fig_timelines')
    return pick, out, int(hand.sum())


def main():
    top, n_both, n_em, n_or = fig_topology()
    cand = fig_candidates()
    pick, tl, n_changes = fig_timelines()
    # self-checks against the committed dev rehearsal printout (runs/20261115_m4_run_s01_m4-v5, metrics.json)
    m = json.load(open(os.path.join(ROOT, 'runs', '20261115_m4_run_s01_m4-v5', 'metrics.json'), encoding='utf-8'))
    for r, (tp, fp, fn) in top.items():
        q = m['cams16'][r]['cam_links_vs_history_oracle']
        assert (tp, tp + fp, tp + fn) == (q['tp'], q['n_pred'], q['n_ref']), (r, tp, fp, fn, q)
    for k, v in cand.items():
        if k[0] in ('cams16', 'cams11'):
            cs, r = k
            key = 'gating' if r in ('cho', 'lin_all') else 'candidates'
            assert v[0] == m[cs][r][key]['true_match_retention'] and v[1] == m[cs][r][key]['n_kept'], (k, v)
    assert n_changes == m['cams16']['a01_full']['handoff']['n_gt_pairs'], n_changes   # as many camera changes as the evaluator has GT hand-off pairs
    print('topology (tp, fp, fn):', top, '| shared cross-camera zone edges', n_both, 'of', n_em, 'learned /', n_or, 'oracle')
    print('candidates:', {k: (round(v[0], 4), v[1]) for k, v in cand.items() if k[0] != 'scores'})
    print('scores (same, different, threshold):', {k[1]: v for k, v in cand.items() if k[0] == 'scores'})
    print('timeline workers', pick, tl)


if __name__ == '__main__':
    main()
