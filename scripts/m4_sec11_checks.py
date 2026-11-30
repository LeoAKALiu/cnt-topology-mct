"""Read-only checks behind report sections 11.7-11.10 (reports/M4_progress_20261112.md); nothing is run or re-picked.

    PYTHONPATH=src python -P scripts/m4_sec11_checks.py > reports/m4_sec11_checks.log
    PYTHONPATH=src python -P scripts/m4_sec11_checks.py --selftest

A gap (11.7): swaps at the base row's own (lam, min_score) cell, per-scene E - O, false-bonus totals, self-edge counts.
B jitter (11.8): gate rows against bonus rows of the same topology, A01 per scene, first-frame start ties.
C Cho bin width (11.9): mean IDF1 per bin, camera links, the two system-level differences.
D Cho wide-bin rows (11.10): the 27-row leave-one-out run against the earlier rows and the chow tune grid; paired differences.
"""
import os, sys

import pandas as pd
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda n: pd.read_csv(os.path.join(ROOT, 'reports', n))  # noqa: E731
LOO = 'm4_history_loo_m4-v5-draft_%s.csv'


def best(d):
    """topology -> its rows at the (lam, min_score) with the best scene-mean IDF1, indexed by scene (as m4_gap.py)."""
    out = {}
    for tp, x in d.groupby('topology'):
        lam, thr = x.groupby(['lam', 'min_score']).idf1.mean().idxmax()
        out[tp] = x[(x.lam == lam) & (x.min_score == thr)].set_index('scene')
    return out


def fmt(d):
    return '%+.4f (%d/%d)' % (d.mean(), (d > 0).sum(), len(d))


def ties(t, cams):
    """cross-camera pairs of tracklets that both start at the scene's first frame -> (pairs, of which same identity)."""
    f = t[t.cam.isin(cams) & (t.f_start == t.f_start.min())]
    j = f.merge(f, how='cross')
    j = j[(j.tracklet_id_x < j.tracklet_id_y) & (j.cam_x != j.cam_y)]
    return len(j), int((j.gid_x == j.gid_y).sum())


def selftest():
    t = pd.DataFrame({'tracklet_id': list('abcd'), 'cam': ['c1', 'c2', 'c2', 'c3'], 'gid': [1, 1, 2, 3], 'f_start': [5, 5, 5, 9]})
    assert ties(t, ['c1', 'c2', 'c3']) == (2, 1) and ties(t, ['c2', 'c3']) == (0, 0)
    g = pd.DataFrame({'topology': ['E'] * 4, 'scene': ['s1', 's2'] * 2, 'lam': [.1, .1, .2, .2], 'min_score': .8, 'idf1': [.5, .5, .6, .7]})
    assert best(g)['E'].lam.tolist() == [.2, .2] and fmt(pd.Series([.1, -.1, .3])) == '+0.1000 (2/3)'
    print('selftest ok')


def main():
    pd.set_option('display.width', 250)
    print('== A1 gap swaps (m4-v4): own pick of each topology, then the swap at the cell of the base row')
    g = R('m4_gap_grid_m4-v4.csv')
    for cs, d in g.groupby('camera_set'):
        b = best(d)
        print(cs, 'picks', {tp: (x.lam.iloc[0], x.min_score.iloc[0]) for tp, x in b.items()})
        for tp in sorted(b):
            base = 'E' if tp.startswith('E') else 'O'
            if tp == base:
                continue
            lam, thr = b[base].lam.iloc[0], b[base].min_score.iloc[0]
            same = d[(d.topology == tp) & (d.lam == lam) & (d.min_score == thr)].set_index('scene')
            print(cs, tp, '| own pick: idf1', fmt(b[tp].idf1 - b[base].idf1), 'handoff', fmt(b[tp].handoff_f1 - b[base].handoff_f1),
                  '| base cell: idf1', fmt(same.idf1 - b[base].idf1), 'handoff', fmt(same.handoff_f1 - b[base].handoff_f1))
    print('== A2 E - O per scene (own picks), m4-v3 and m4-v4; forward swaps per scene (m4-v4, own picks)')
    for name in ['m4_gap_grid.csv', 'm4_gap_grid_m4-v4.csv']:
        for cs, d in R(name).groupby('camera_set'):
            b = best(d)
            print(name, cs, 'E - O', (b['E'].idf1 - b['O'].idf1).round(4).to_dict())
            if 'v4' in name:
                for tp in ['E+O_self', 'E+O_overlap', 'E+O_cross']:
                    print('   ', tp, (b[tp].idf1 - b['E'].idf1).round(4).to_dict())
    print('== A3 pair level: bonus recall, false bonus pairs per scene, mean Aff_st of the positives that get a bonus')
    for name in ['m4_gap_pairs.csv', 'm4_gap_pairs_m4-v4.csv']:
        p = R(name)
        p = p[p.topology.isin(['E', 'O'])].assign(false=p.bonus_false_per_pos * p.n_pos, hit=p.bonus_recall * p.n_pos, gsum=p.mean_g_pos * p.n_pos)
        s = p.groupby(['camera_set', 'topology', 'pair_type'], sort=False)[['n_pos', 'false', 'hit', 'gsum']].sum()
        o = pd.DataFrame({'recall': s.hit / s.n_pos, 'false_per_scene': s.false / p.scene.nunique(), 'g_given_bonus': s.gsum / s.hit})
        print(name)
        print(o.round(3).to_string())
        print((s.false / p.scene.nunique()).groupby(level=[0, 1]).sum().round(0).to_string())
    print('== A4 cams11 full: self edges per scene by e0_overlap x n_iter (signed_share 0, min_trans_signed 3; m4_tune_fix_grid.csv)')
    f = R('m4_tune_fix_grid.csv')
    f = f[(f.camera_set == 'cams11') & (f.setting == 'full') & (f.signed_share == 0) & (f.min_trans_signed == 3)]
    print(f.groupby(['e0_overlap', 'n_iter', 'lam']).n_self_edges.mean().unstack('lam').round(1).to_string())

    base = R('m4_history_tune_m4-v5-draft.csv').query('k == 5')
    key = ['camera_set', 'eval_scene']
    print('== B1 jitter: cells (of 8 = camera set x setting x topology) where the gate row loses more than the bonus row of its topology')
    rows = []
    for tag in ['jit12', 'jit23', 'jit23s1', 'jit46']:
        j = R(LOO % tag)
        for m in ['idf1', 'handoff_f1']:
            w = j.pivot_table(index=key, columns='row', values=m) - base.pivot_table(index=key, columns='row', values=m)
            ch = w.groupby('camera_set').mean()
            for gate in ['gate', 'gatea']:
                for tp in ['em', 'oracle']:
                    for sn in ['full', 'plain']:
                        bon = 'em_' + sn if tp == 'em' else f'oracle_bonus_{sn}'
                        for cs in ch.index:
                            rows.append({'run': tag, 'metric': m, 'gate': gate, 'cell': f'{cs} {sn} {tp}',
                                         'gate_change': ch.loc[cs, f'{tp}_{gate}_{sn}'], 'bonus_change': ch.loc[cs, bon]})
    b1 = pd.DataFrame(rows)
    b1['more'] = b1.gate_change < b1.bonus_change
    print(b1.groupby(['metric', 'gate', 'run']).more.sum().unstack('run').to_string())
    print(b1[(b1.run == 'jit46') & (b1.gate == 'gate')].round(4).to_string(index=False))
    print('== B2 A01 full per scene under jitter (IDF1); equal scenes between runs of seed 0')
    a = {t: R(LOO % t).query('row == "a01_full"').set_index(key).idf1 for t in ['jit12', 'jit23', 'jit46']}
    print(pd.DataFrame(a).round(5).to_string())
    for x, y in [('jit12', 'jit23'), ('jit23', 'jit46')]:
        print(x, y, 'equal scenes', (a[x] == a[y]).groupby('camera_set').sum().to_dict())
    print('== B3 tracklets that start at the first frame of the recording: cross-camera pairs (same identity), share of boxes')
    sp = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'splits.yaml'), encoding='utf-8'))
    for s in sorted(base.eval_scene.unique()):
        t = pd.read_csv(os.path.join(ROOT, 'data', 'derived', s, 'tracklets_gt.csv'))
        print(s, {cs: ties(t, cams) for cs, cams in sp['camera_sets'].items()},
              'box share %.2f' % (t[t.f_start == t.f_start.min()].n.sum() / t.n.sum()))

    print('== C Cho bin width: mean IDF1 of the Cho rows, camera links, and three differences (mean, scenes positive)')
    runs = {'0.5': R(LOO % 'chobin05'), '1.0': base, '2': R(LOO % 'chobin2'), '3': R(LOO % 'chobin3'), '5': R(LOO % 'chobin5')}
    out = {}
    for b, j in runs.items():
        w = j.pivot_table(index=key, columns='row', values='idf1')
        for r in ['cho', 'cho_bonus_full', 'cho_bonus_plain']:
            out[(r, b)] = w[r].groupby('camera_set').mean().map('{:.4f}'.format)
        for name, d in [('em_plain - cho', w.em_plain - w.cho), ('cho_bonus_plain - cho', w.cho_bonus_plain - w.cho),
                        ('cho_bonus_plain - a01_plain', w.cho_bonus_plain - w.a01_plain)]:
            out[(name, b)] = d.groupby('camera_set').apply(fmt)
        c = j[j.row == 'cho'].groupby('camera_set')
        out[('cho cam links', b)] = c.n_cam_links.mean().map('{:.1f}'.format)
        out[('cho cam-link precision', b)] = c.cam_link_p_vs_scene_reference.mean().map('{:.3f}'.format)
    print(pd.DataFrame(out).T.to_string())

    print('== D Cho wide-bin rows (11.10): leave-one-out run with the 27 rows of m4_v5_draft.yaml (tag chowcheck2; chowcheck ran out of memory)')
    c = R(LOO % 'chowcheck2')
    k3, num = key + ['row'], ['idf1', 'idtp', 'handoff_p', 'handoff_r', 'handoff_f1', 'n_cam_links', 'n_zone_links', 'edge_retention']
    j = base.merge(c, on=k3, suffixes=('_b', ''))
    print('D1 the 24 earlier rows: rows compared %d of %d, max abs difference over %s: %.1e'
          % (len(j), len(base), num, max((j[x] - j[x + '_b']).abs().max() for x in num)))
    cfg, g = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'm4_v5_draft.yaml'), encoding='utf-8')), R('m4_controls_chow_grid_m4-v4.csv')
    for cs in cfg['controls']:
        cells = {'chow': ('raw', 'plain', 0.0, cfg['min_score'][cs]['chow']),
                 **{f'chow_bonus_{sn}': ('bonus', sn, *[cfg['controls'][cs][f'chow_bonus_{sn}'][x] for x in ('lam', 'min_score')])
                    for sn in ('full', 'plain')}}
        for row, (sc, sn, lam, thr) in cells.items():
            a = g[(g.camera_set == cs) & (g.scoring == sc) & (g.setting == sn) & ((g.lam - lam).abs() < 1e-9)
                  & ((g.min_score - thr).abs() < 1e-9)].set_index('scene')
            b = c[(c.camera_set == cs) & (c.row == row)].set_index('eval_scene')
            d = max((a[x] - b[x]).abs().max() for x in ['idf1', 'handoff_p', 'handoff_r', 'handoff_f1'])
            print('D2', cs, row, 'lam %.2f min_score %.2f | scenes %d %d | max abs difference to the grid %.1e | edges equal %s | mean IDF1 %.4f'
                  % (lam, thr, len(a), len(b), d, bool((a.n_edges == b.n_zone_links.reindex(a.index)).all()), b.idf1.mean()))
    out = {}
    for m in ['idf1', 'handoff_f1']:
        w = c.pivot_table(index=key, columns='row', values=m)
        for a, b in [('em_full', 'chow_bonus_full'), ('em_full', 'cho_bonus_full'), ('em_plain', 'chow_bonus_plain'),
                     ('em_plain', 'cho_bonus_plain'), ('em_plain', 'chow'), ('em_plain', 'cho'), ('chow_bonus_plain', 'chow'),
                     ('cho_bonus_plain', 'cho'), ('chow_bonus_full', 'cho_bonus_full'), ('chow_bonus_plain', 'cho_bonus_plain'),
                     ('chow', 'cho'), ('chow_bonus_full', 'a01_full'), ('chow_bonus_plain', 'a01_plain')]:
            out[(m, f'{a} - {b}')] = (w[a] - w[b]).groupby('camera_set').apply(fmt)
    print('D3 paired differences at the config values (mean over the 6 tune scenes, scenes positive)')
    print(pd.DataFrame(out).T.to_string())


if __name__ == '__main__':
    selftest() if sys.argv[1:2] == ['--selftest'] else main()
