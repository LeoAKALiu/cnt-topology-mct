"""Two zero-compute analyses on the existing tune leave-one-out grids (read-only; spec: reports/m4_usage_sensitivity_spec_20261116.md,
committed before this script). Post-test, tune-only, exploratory: no method is run, nothing is selected, no test or dev scene is read.

    python reports/m4_usage_sensitivity.py > reports/m4_usage_sensitivity_20261116.log
    python reports/m4_usage_sensitivity.py --selftest

1. Sensitivity of the two uses of a topology (additive prior: lam x min_score; gate: alpha x min_score) to mis-set hyper-parameters,
   as mean-over-scenes difference to A01 at its frozen threshold  -> reports/m4_usage_sensitivity_20261116.csv
2. Same-threshold comparison (each row at its frozen lam / alpha, the threshold set to a common value)
                                                                  -> reports/m4_same_threshold_20261116.csv
"""
import os, sys

import pandas as pd
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: os.path.join(ROOT, 'reports', f)  # noqa: E731
B = [0.75, 0.8, 0.85, 0.9, 0.95]   # GRID_BONUS of scripts/m4_controls.py
MARGIN = 0.010
SCENES = ['s10', 's11', 's13', 's16', 's18', 's20']
KEY = ['camera_set', 'setting', 'topology', 'usage', 'h', 'min_score']
pd.set_option('display.width', 260, 'display.max_columns', 60, 'display.max_rows', 500)


def load():
    """one long table: usage add (h = lam) / gate (h = alpha) / a01, per scene."""
    a = pd.read_csv(R('m4_ablate_grid_m4-v4.csv'))
    c = pd.read_csv(R('m4_controls_grid_m4-v4.csv'))
    w = pd.read_csv(R('m4_controls_chow_grid_m4-v4.csv'))
    parts = [a[a.scoring == 'bonus'].assign(usage='add', h=lambda d: d.lam),
             a[(a.scoring == 'gate') & a.topology.isin(['em', 'oracle'])].assign(usage='gate', h=0.6),   # the thesis value
             c[(c.scoring == 'gate') & c.topology.isin(['em', 'oracle'])].assign(usage='gate', h=lambda d: d.alpha),
             c[c.topology == 'none'].assign(usage='a01', h=0.0),
             c[(c.scoring == 'bonus') & c.topology.isin(['cho', 'lin_all', 'lin_gt'])].assign(usage='add', h=lambda d: d.lam),
             w[w.scoring == 'bonus'].assign(usage='add', h=lambda d: d.lam)]
    t = pd.concat([p[['scene', 'camera_set', 'setting', 'topology', 'usage', 'h', 'min_score', 'idf1', 'handoff_f1']] for p in parts])
    t[['h', 'min_score']] = t[['h', 'min_score']].round(4)
    assert set(t.scene) == set(SCENES) and not t.duplicated(KEY + ['scene']).any()
    n = t.groupby(KEY).scene.nunique()
    assert (n == 6).all(), n[n != 6]   # every grid point: exactly one row per tune scene
    return t.set_index(KEY + ['scene']).sort_index()


def picks(cfg):
    """frozen (h, min_score) of configs/m4.yaml per (camera set, setting, topology, usage); 'thesis' = the alpha 0.6 gate."""
    out = {}
    for cs in ['cams11', 'cams16']:
        k = cfg['controls'][cs]
        for sn in ['full', 'plain']:
            out[(cs, sn, 'em', 'add')] = (cfg['em'][cs][sn]['lam'], cfg['min_score'][cs][f'em_{sn}'])
            out[(cs, sn, 'none', 'a01')] = (0.0, k[f'a01_{sn}']['min_score'])
            for top in ['em', 'oracle']:
                out[(cs, sn, top, 'gate')] = (k[f'{top}_gatea_{sn}']['alpha'], k[f'{top}_gatea_{sn}']['min_score'])
                out[(cs, sn, top, 'thesis')] = (k[f'{top}_gate_{sn}']['alpha'], k[f'{top}_gate_{sn}']['min_score'])
            for top in ['oracle', 'cho', 'chow', 'lin_all', 'lin_gt']:
                out[(cs, sn, top, 'add')] = (k[f'{top}_bonus_{sn}']['lam'], k[f'{top}_bonus_{sn}']['min_score'])
    return out


def at(t, cs, sn, top, usage, h, m, col='idf1'):
    """per-scene values of one grid point (KeyError if the point is not in the files)."""
    return t.loc[(cs, sn, top, usage, round(h, 4), round(m, 4)), col]


def md(x):
    """mean over the six scenes and scenes with a positive difference."""
    assert len(x) == 6
    return float(x.mean()), int((x > 0).sum())


def check_known(t, P):
    """the loader reproduces the tune table of report 11.2 (cams11 full: A01, alpha 0.6 gate, tuned gate, bonus; ours' topology)."""
    cs, sn = 'cams11', 'full'
    got = [round(float(at(t, cs, sn, 'none', 'a01', *P[(cs, sn, 'none', 'a01')]).mean()), 4)] + \
          [round(float(at(t, cs, sn, 'em', 'gate' if u == 'thesis' else u, *P[(cs, sn, 'em', u)]).mean()), 4) for u in ['thesis', 'gate', 'add']]
    assert got == [0.6382, 0.6300, 0.6602, 0.6640], got
    return got


def sensitivity(t, P, col):
    rows = []
    for cs in ['cams11', 'cams16']:
        for sn in ['full', 'plain']:
            ref = at(t, cs, sn, 'none', 'a01', *P[(cs, sn, 'none', 'a01')], col=col)
            for top in ['em', 'oracle']:
                for u in ['add', 'gate']:
                    g = t.loc[(cs, sn, top, u), col].unstack('scene')          # index (h, min_score)
                    D = g.sub(ref, axis=1).mean(axis=1)
                    pos = (g.sub(ref, axis=1) > 0).sum(axis=1)
                    hs, ms = sorted(D.index.get_level_values(0).unique()), sorted(D.index.get_level_values(1).unique())
                    assert len(D) == len(hs) * len(ms) and len(ms) == 20 and len(hs) == (5 if u == 'add' else 7), (cs, sn, top, u, len(D))
                    h0, m0 = (round(v, 4) for v in P[(cs, sn, top, u)])
                    i, j = hs.index(h0), ms.index(m0)
                    n1 = [(hs[a], ms[b]) for a, b in [(i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)] if 0 <= a < len(hs) and 0 <= b < len(ms)]
                    worst = min(n1, key=lambda k: D[k])
                    Db = D[D.index.get_level_values(1).isin(B)]
                    Do = D[D.index.get_level_values(1).isin(ms[max(0, j - 2):j + 3])]   # not in the spec: window centred on the own pick
                    oc, osn = ('cams16' if cs == 'cams11' else 'cams11'), ('plain' if sn == 'full' else 'full')
                    T, S = tuple(round(v, 4) for v in P[(oc, sn, top, u)]), tuple(round(v, 4) for v in P[(cs, osn, top, u)])
                    row = {'metric': col, 'camera_set': cs, 'setting': sn, 'topology': top, 'usage': u, 'pick_h': h0, 'pick_ms': m0,
                           'D_pick': D[(h0, m0)], 'pos_pick': pos[(h0, m0)], 'D_max': D.max(), 'argmax': D.idxmax(),
                           'W_n': len(D), 'W_min': D.min(), 'W_share_gt0': (D > 0).mean(), 'W_share_gt_margin': (D > -MARGIN).mean(),
                           'B_n': len(Db), 'B_min': Db.min(), 'B_argmin': Db.idxmin(), 'B_share_gt0': (Db > 0).mean(),
                           'B_share_gt_margin': (Db > -MARGIN).mean(),
                           'O_n': len(Do), 'O_min': Do.min(), 'O_share_gt0': (Do > 0).mean(), 'O_share_gt_margin': (Do > -MARGIN).mean(),
                           'ms_down': D[(h0, ms[j - 1])], 'ms_down_pos': pos[(h0, ms[j - 1])],
                           'ms_up': D[(h0, ms[j + 1])], 'ms_up_pos': pos[(h0, ms[j + 1])],
                           'ms0': D[(h0, 0.0)], 'ms0_pos': pos[(h0, 0.0)], 'drop_ms0': D[(h0, m0)] - D[(h0, 0.0)],
                           'drop_N1': D[(h0, m0)] - D[worst],
                           'N1_n': len(n1), 'N1_min': D[worst], 'N1_argmin': worst, 'N1_pos': pos[worst],
                           'T_point': T, 'T': D[T], 'T_pos': pos[T], 'S_point': S, 'S': D[S], 'S_pos': pos[S]}
                    if u == 'gate':
                        th = tuple(round(v, 4) for v in P[(cs, sn, top, 'thesis')])
                        row.update(thesis_point=th, thesis=D[th], thesis_pos=pos[th])
                    rows.append(row)
    return pd.DataFrame(rows)


def reading(s, share='B_share_gt_margin'):
    """the pre-specified reading rule of analysis 1 (IDF1 only), one line per cell x topology."""
    out = []
    for (cs, sn, top), g in s[s.metric == 'idf1'].groupby(['camera_set', 'setting', 'topology'], sort=False):
        a, b = g[g.usage == 'add'].iloc[0], g[g.usage == 'gate'].iloc[0]
        c = [a.N1_min - b.N1_min, a[share] - b[share], a['T'] - b['T']]
        add = c[0] > MARGIN and c[1] > 0 and c[2] > MARGIN
        gate = c[0] < -MARGIN and c[1] < 0 and c[2] < -MARGIN
        out.append({'camera_set': cs, 'setting': sn, 'topology': top, 'N1_min add-gate': c[0], share + ' add-gate': c[1],
                    'T add-gate': c[2], 'reading': 'additive less sensitive' if add else 'gate less sensitive' if gate else 'no clear difference'})
    return pd.DataFrame(out)


def same_threshold(t, P):
    rows = []
    for cs in ['cams11', 'cams16']:
        for sn in ['full', 'plain']:
            pk = lambda top, u: P[(cs, sn, top, u)]  # noqa: E731
            pairs = [('ours-a01', ('em', 'add'), ('none', 'a01')), ('gate-a01', ('em', 'gate'), ('none', 'a01')), ('ours-gate', ('em', 'add'), ('em', 'gate'))] + \
                    [(f'ours-{o}_bonus', ('em', 'add'), (o, 'add')) for o in ['cho', 'chow', 'lin_all', 'lin_gt']]
            for name, x, y in pairs:
                for col in ['idf1', 'handoff_f1']:
                    for m in ['frozen'] + B:
                        mx, my = (pk(*x)[1], pk(*y)[1]) if m == 'frozen' else (m, m)
                        d = at(t, cs, sn, *x, pk(*x)[0], mx, col=col) - at(t, cs, sn, *y, pk(*y)[0], my, col=col)
                        mean, pos = md(d)
                        rows.append({'camera_set': cs, 'setting': sn, 'comparison': name, 'metric': col, 'threshold': m,
                                     'ms_a': mx, 'ms_b': my, 'diff': mean, 'scenes_pos': pos})
    return pd.DataFrame(rows)


def reading2(q):
    out = []
    for (cs, sn, name), g in q[q.metric == 'idf1'].groupby(['camera_set', 'setting', 'comparison'], sort=False):
        f = g[g.threshold == 'frozen'].iloc[0]
        c = g[g.threshold != 'frozen']
        flip = [float(m) for m, d in zip(c.threshold, c['diff']) if (d > 0) != (f['diff'] > 0)]
        out.append({'camera_set': cs, 'setting': sn, 'comparison': name, 'frozen ms': f'{f.ms_a} / {f.ms_b}', 'frozen diff': f['diff'],
                    'frozen pos': f.scenes_pos, 'at ms_b': float(c[c.threshold == f.ms_b]['diff'].iloc[0]) if f.ms_b in B else float('nan'),
                    'at ms_a': float(c[c.threshold == f.ms_a]['diff'].iloc[0]) if f.ms_a in B else float('nan'),
                    'reading': 'same sign at all five common thresholds' if not flip else 'sign differs at ' + ', '.join(map(str, flip))})
    return pd.DataFrame(out)


def main():
    cfg = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'm4.yaml'), encoding='utf-8'))
    assert cfg['version'] == 'm4-v5'
    t, P = load(), picks(cfg)
    print('loader check against report 11.2 (cams11 full: A01, alpha 0.6 gate, tuned gate, bonus):', check_known(t, P))
    if '--selftest' in sys.argv:
        assert md(pd.Series([1, -1, 0, 2, 3, 4.0])) == (1.5, 4)
        print('selftest ok')
        return
    s = pd.concat([sensitivity(t, P, 'idf1'), sensitivity(t, P, 'handoff_f1')])
    s.to_csv(R('m4_usage_sensitivity_20261116.csv'), index=False)
    for col in ['idf1', 'handoff_f1']:
        x = s[s.metric == col].drop(columns='metric').set_index(['camera_set', 'setting', 'topology', 'usage'])
        print(f'\n== analysis 1, {col}: D = mean over six tune scenes of (row - A01 at its frozen threshold)')
        print(x[['pick_h', 'pick_ms', 'D_pick', 'pos_pick', 'D_max', 'argmax']].round(4).to_string())
        print(x[['W_min', 'W_share_gt0', 'W_share_gt_margin', 'B_min', 'B_argmin', 'B_share_gt0', 'B_share_gt_margin']].round(4).to_string())
        print('-- addition outside the spec: region O = thresholds within two grid steps of the own frozen pick x all lam / alpha')
        print(x[['O_n', 'O_min', 'O_share_gt0', 'O_share_gt_margin']].round(4).to_string())
        print('-- outside the spec: threshold one step down / up at the frozen lam / alpha; threshold 0; drop from the pick')
        print(x[['D_pick', 'ms_down', 'ms_down_pos', 'ms_up', 'ms_up_pos', 'ms0', 'ms0_pos', 'drop_ms0', 'drop_N1']].round(4).to_string())
        print(x[['N1_n', 'N1_min', 'N1_argmin', 'N1_pos', 'T_point', 'T', 'T_pos', 'S_point', 'S', 'S_pos', 'thesis_point', 'thesis', 'thesis_pos']].round(4).to_string())
    print('\n== analysis 1, reading rule (IDF1; margin 0.010)')
    print(reading(s).round(4).to_string(index=False))
    print('\n-- outside the spec: the same rule with region O, and with region W, in place of region B')
    print(reading(s, 'O_share_gt_margin').round(4).to_string(index=False))
    print(reading(s, 'W_share_gt_margin').round(4).to_string(index=False))
    a01 = []   # outside the spec: A01's own threshold sensitivity (five thresholds in the grid)
    for cs in ['cams11', 'cams16']:
        for sn in ['full', 'plain']:
            m0 = P[(cs, sn, 'none', 'a01')][1]
            ref = at(t, cs, sn, 'none', 'a01', 0.0, m0)
            for m in B:
                mean, pos = md(at(t, cs, sn, 'none', 'a01', 0.0, m) - ref)
                a01.append({'camera_set': cs, 'setting': sn, 'frozen_ms': m0, 'ms': m, 'A01(ms) - A01(frozen)': mean, 'pos': pos})
    print('\n-- outside the spec: A01 at another threshold minus A01 at its frozen threshold (IDF1)')
    print(pd.DataFrame(a01).round(4).to_string(index=False))
    q = same_threshold(t, P)
    q.to_csv(R('m4_same_threshold_20261116.csv'), index=False)
    for col in ['idf1', 'handoff_f1']:
        x = q[q.metric == col].assign(v=lambda d: d['diff'].map('{:+.4f}'.format) + ' ' + d.scenes_pos.astype(str) + '/6')
        print(f'\n== analysis 2, {col}: mean difference and scenes positive; "frozen" = each row at its own frozen threshold')
        print(x.pivot(index=['camera_set', 'setting', 'comparison'], columns='threshold', values='v')[['frozen'] + B].to_string())
    print('\n== analysis 2, reading rule (IDF1)')
    print(reading2(q).round(4).to_string(index=False))


if __name__ == '__main__':
    main()
