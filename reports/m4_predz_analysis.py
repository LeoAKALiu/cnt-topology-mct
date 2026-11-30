"""Analysis of m4-predz-v1 (read-only; spec reports/m4_predz_spec_20261118.md; committed before the run).

    PYTHONPATH=src python -P reports/m4_predz_analysis.py > reports/m4_predz_analysis_m4-predz-v1.log

Checks first (any failure stops the script before anything is written): the spec, the scripts and the inputs equal their commit; the
corner cells re-run through the patch path equal the existing grids; the new cells' a00 / ceil / a01 rows equal the predicted-front
rows; the diagnostics' edge counts and EM purities equal the four grids, plain has no self edge; the history effect of section 17
recomputed from the corner cells equals reports/m4_predx_history_m4-predx-v1.csv and the corner picks equal the existing picks. Then,
per (camera set, setting, row, value rule), the 2 x 2 of the cross (zones Z x topology data D, the evaluated tracklets always predicted):
the four simple effects, the interaction, the two main effects and the total (= section 17's history effect); the expectation of the
spec; the contrasts inside the two new cells (tables only); the fit-only diagnostics.
Writes reports/m4_predz_{rows,effects,contrasts,expect,diag_tables}_m4-predz-v1.csv.
"""
import os, sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m4_pred_analysis as A  # noqa: E402
from m4_completeness_analysis import SCENES, TOL, W  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: os.path.join(ROOT, 'reports', f)  # noqa: E731
VERSION = 'm4-predz-v1'
ALL = SCENES + ['s01']
# grid front name of each cell (zone front, data front); the evaluated tracklets are predicted in all four
CELL = {('pred', 'pred'): 'pred', ('gt', 'gt'): 'cross', ('gt', 'pred'): 'zg_dp', ('pred', 'gt'): 'zp_dg'}
EFFECTS = {'Z|D=p': ('zg_dp', 'pred'), 'Z|D=g': ('cross', 'zp_dg'), 'D|Z=p': ('zp_dg', 'pred'), 'D|Z=g': ('cross', 'zg_dp'),
           'total': ('cross', 'pred')}
TOPO_ROWS = ['em_bonus', 'em_gatea', 'em_gate', 'oracle_bonus', 'oracle_gatea', 'oracle_gate', 'cho_bonus', 'chow_bonus', 'lin_all_bonus',
             'lin_gt_bonus', 'cho', 'chow', 'lin_all', 'lin_gt']
pd.set_option('display.width', 250, 'display.max_columns', 60, 'display.max_rows', 3000)


def committed():
    from cnt.runlog import git
    from m4_predz import OWN, INPUTS
    st = git('status', '--porcelain', '--', *OWN, *INPUTS)
    assert not st, 'the spec / scripts / inputs differ from their commit:\n' + st


def read(d):
    c, small = A.read(d)
    return {'diff_tune': d.mean(), 'wzl': W(d), 'class': c, 'below_margin': small, **{f'diff_{s}': d[s] for s in SCENES}}


def checks(g1, gx, gz, rep, zc, diag):
    from m4_pred import N_ROWS
    from m4_predz import CORNER, compare
    want = {(c, s, cs) for c in CORNER for s, cs in (('s10', 'cams11'), ('s16', 'cams16'))}
    assert set(map(tuple, rep[['cell', 'scene', 'camera_set']].values)) == want and (rep.rows == N_ROWS).all() and (rep.max_abs_diff < TOL).all(), rep
    assert set(map(tuple, zc[['cell', 'scene', 'camera_set']].drop_duplicates().values)) == want and len(zc) == 4 * N_ROWS
    ref = {'zg_dg': gx[gx.front == 'cross'], 'zp_dp': g1[g1.front == 'pred']}
    dmax = 0.0
    for (c, s, cs), z in zc.groupby(['cell', 'scene', 'camera_set']):   # recomputed from the corner rows, not read from the runner's record
        r = ref[c]
        n, d = compare(z.drop(columns='cell'), r[(r.scene == s) & (r.camera_set == cs)])
        assert n == N_ROWS and d < TOL, ('check 1 failed: corner reproduction', c, s, cs, d)
        dmax = max(dmax, d)
    print(f'check 1 passed: the four corner jobs through the patch path equal the existing grids ({len(zc)} rows recompared, max diff {dmax:.1e})')
    assert set(gz.front) == {'zg_dp', 'zp_dg'} and len(gz) == 2 * 7 * 2 * N_ROWS and set(gz.scene) == set(ALL)
    k = ['scene', 'camera_set', 'setting', 'row', 'h', 'min_score']
    cols = ['idf1', 'handoff_p', 'handoff_r', 'handoff_f1', 'n_tracklets', 'n_gt', 'n_pred', 'n_ign', 'n_multi', 'n_gt_pairs', 'n_pred_pairs', 'n_ids', 'n_pairs']
    p = g1[(g1.front == 'pred') & g1.row.isin(['a00', 'ceil', 'a01'])].set_index(k)[cols].sort_index()
    n = 0
    for cell in ('zg_dp', 'zp_dg'):
        z = gz[(gz.front == cell) & gz.row.isin(['a00', 'ceil', 'a01'])].set_index(k)[cols].sort_index()
        assert z.index.equals(p.index) and z.notna().all().all() and (z - p).abs().max().max() < TOL, ('check 2 failed', cell)
        n += len(z)
    print(f'check 2 passed: the new cells\' a00 / ceil / a01 rows equal the predicted-front rows in every column ({n} rows)')
    g = pd.concat([g1[g1.front == 'pred'], gx, gz], ignore_index=True)
    e = g[g.row.isin(['em_bonus', 'oracle_bonus'])].groupby(['front', 'scene', 'camera_set', 'setting', 'row'])
    assert (e.n_edges.nunique() == 1).all(), 'check 3 failed: edge counts vary over thresholds'
    ge = e.n_edges.first()
    gp = g[g.row == 'em_bonus'].groupby(['front', 'scene', 'camera_set', 'setting'])[['em_purity_p', 'em_purity_r']].first()
    for r in diag.itertuples():
        front = CELL[r.zone, r.data]
        assert ge[front, r.scene, r.camera_set, r.setting, f'{r.topology}_bonus'] == r.n_edges, ('check 3 failed: edges', r)
        if r.topology == 'em':
            assert np.allclose(gp.loc[(front, r.scene, r.camera_set, r.setting)].to_numpy(float), [r.em_purity_p, r.em_purity_r], rtol=0, atol=TOL), ('check 3 failed: purity', r)
    assert len(diag) == 2 * 2 * 7 * 2 * 2 * 2 and not diag.duplicated(['zone', 'data', 'scene', 'camera_set', 'setting', 'topology']).any(), len(diag)
    assert (diag[diag.setting == 'plain'].n_self == 0).all(), 'check 3 failed: plain has self edges'
    print(f'check 3 passed: {len(diag)} diagnostic fits have the edge counts (and EM purities) of the four grids; plain has no self edge')


def effects(rows):
    r = rows.set_index(['front', 'camera_set', 'setting', 'row', 'rule'])
    out = []
    for (cs, sn, row, rule) in r.loc['zg_dp'].index:
        if row not in TOPO_ROWS + ['a01']:
            continue
        v = {f: pd.Series({s: r.loc[(f, cs, sn, row, rule), f'idf1_{s}'] for s in SCENES}) for f in CELL.values()}
        v01 = {f: r.loc[(f, cs, sn, row, rule), 'idf1_s01'] for f in CELL.values()}
        base = {'camera_set': cs, 'setting': sn, 'row': row, 'rule': rule, **{f'idf1_{f}': v[f].mean() for f in v},
                **{f'pick_{f}': f"{r.loc[(f, cs, sn, row, rule), 'h']:g}/{r.loc[(f, cs, sn, row, rule), 'min_score']:g}" for f in v}}
        for name, (a, b) in EFFECTS.items():
            out.append({**base, 'effect': name, **read(v[a] - v[b]), 'diff_s01': v01[a] - v01[b]})
        inter = (v['cross'] - v['zp_dg']) - (v['zg_dp'] - v['pred'])
        out.append({**base, 'effect': 'interaction', **read(inter), 'diff_s01': (v01['cross'] - v01['zp_dg']) - (v01['zg_dp'] - v01['pred'])})
        for name, (x, y) in {'Z main': ('Z|D=p', 'Z|D=g'), 'D main': ('D|Z=p', 'D|Z=g')}.items():
            m = ((v[EFFECTS[x][0]] - v[EFFECTS[x][1]]) + (v[EFFECTS[y][0]] - v[EFFECTS[y][1]])) / 2
            out.append({**base, 'effect': name, **read(m), 'diff_s01': np.nan})
    e = pd.DataFrame(out)
    # bookkeeping (an identity, not evidence): both paths add up to the total
    q = e.set_index(['camera_set', 'setting', 'row', 'rule', 'effect'])[[f'diff_{s}' for s in SCENES]]
    for path in (('Z|D=p', 'D|Z=g'), ('Z|D=g', 'D|Z=p')):
        assert ((q.xs(path[0], level='effect') + q.xs(path[1], level='effect') - q.xs('total', level='effect')).abs() < TOL).all().all(), path
    assert (e[e.row == 'a01'].diff_tune.abs() < TOL).all(), 'a01 has no topology: every effect must be 0'
    return e


def factor_line(e, cs, sn, row, factor, rules):
    """per rule: the factor's class if both simple effects agree, else '类别不同' (spec 判读; the interaction itself is table only)."""
    q = e.set_index(['camera_set', 'setting', 'row', 'rule', 'effect'])
    parts = []
    for rule in rules:
        a, b = q.loc[(cs, sn, row, rule, f'{factor}|D=p' if factor == 'Z' else f'{factor}|Z=p')], \
            q.loc[(cs, sn, row, rule, f'{factor}|D=g' if factor == 'Z' else f'{factor}|Z=g')]
        star = lambda x: '*' if x.below_margin and x['class'] != '分不出' else ''  # noqa: E731  (the note goes on each simple effect)
        parts.append(f"{rule} {a['class'] if a['class'] == b['class'] else '类别不同'} ({a.diff_tune:+.4f}{star(a)} {a.wzl}; {b.diff_tune:+.4f}{star(b)} {b.wzl})")
    return ' | '.join(parts)


def expect(e):
    out = []
    q = e.set_index(['camera_set', 'setting', 'row', 'rule', 'effect'])
    cells = [('cams11', 'full'), ('cams16', 'full'), ('cams11', 'plain'), ('cams16', 'plain')]
    for row in ('em_bonus', 'oracle_bonus'):
        for rule in ('F', 'R1', 'R2'):
            z = [q.loc[(cs, sn, row, rule, 'Z|D=p'), 'class'] for cs, sn in cells]
            d = [q.loc[(cs, sn, row, rule, 'D|Z=p'), 'class'] for cs, sn in cells]
            out.append({'row': row, 'rule': rule, 'z_less': z.count('小于'), 'z_greater': z.count('大于'), 'z_classes': ' / '.join(z),
                        'd_less': d.count('小于'), 'd_greater': d.count('大于'), 'd_classes': ' / '.join(d),
                        'contrary_part': (z.count('小于') <= 2) or ('小于' in d[2:])})
    x = pd.DataFrame(out)
    f = x[x.rule == 'F']
    verdict = 'CONTRARY TO EXPECTATION' if f.contrary_part.any() else 'not contrary to expectation'
    return x, verdict


def diag_tables(diag, edges):
    t = diag[diag.scene.isin(SCENES)]
    num = ['n_edges', 'n_self', 'n_self_same_node', 'self_transition_share', 'cand_same', 'cand_cross', 'a01_same', 'a01_cross', 'k_total',
           'n_adj_gt', 'n_adj_pred', 'n_adj_both']
    m = t.groupby(['zone', 'data', 'camera_set', 'setting', 'topology'])[num].mean().reset_index()
    ed = edges[edges.scene.isin(SCENES)]
    ov = []
    for (z, s, cs, sn, tp), q in ed.groupby(['zone', 'scene', 'camera_set', 'setting', 'topology']):
        sets = {d: set(zip(x.src, x.dst)) for d, x in q.groupby('data')}
        g_, p_ = sets.get('gt', set()), sets.get('pred', set())
        for kind, sel in (('self', lambda e: e[0].split('#')[0] == e[1].split('#')[0]), ('cross', lambda e: e[0].split('#')[0] != e[1].split('#')[0])):
            ov.append({'zone': z, 'scene': s, 'camera_set': cs, 'setting': sn, 'topology': tp, 'kind': kind,
                       'both': sum(map(sel, g_ & p_)), 'only_gt': sum(map(sel, g_ - p_)), 'only_pred': sum(map(sel, p_ - g_))})
    ov = pd.DataFrame(ov)
    ovm = ov.groupby(['zone', 'camera_set', 'setting', 'topology', 'kind'])[['both', 'only_gt', 'only_pred']].mean().reset_index()
    ovm['wzl_only_gt_minus_only_pred'] = [W(q.set_index('scene').only_gt - q.set_index('scene').only_pred)
                                          for _, q in ov.groupby(['zone', 'camera_set', 'setting', 'topology', 'kind'])]
    # D = g minus D = p at a fixed zone source, per scene: tune mean, positive / zero / negative scenes, s01 (counts: no class)
    key = ['zone', 'camera_set', 'setting', 'topology']
    p = diag.pivot(index=key + ['scene'], columns='data', values=num)
    dd = []
    for k, q in (p.xs('gt', axis=1, level=1) - p.xs('pred', axis=1, level=1)).groupby(level=key):
        q = q.droplevel(key)
        for c in num:
            if c in ('k_total', 'n_adj_gt', 'n_adj_pred', 'n_adj_both'):
                continue   # equal for both data sources by construction (one zone fit per job) or not per data source
            d = q[c].loc[SCENES]
            dd.append({**dict(zip(key, k)), 'count': c, 'diff_tune': d.mean(), 'wzl': W(d), 'diff_s01': q[c].get('s01', np.nan)})
    a = diag.drop_duplicates(['zone', 'scene', 'camera_set']).assign(d=lambda x: x.n_adj_gt - x.n_adj_pred).set_index('scene')
    for (z, cs), q in a.groupby(['zone', 'camera_set']):
        dd.append({'zone': z, 'camera_set': cs, 'setting': '', 'topology': 'lin_gt adjacency', 'count': 'n_adj_gt - n_adj_pred',
                   'diff_tune': q.d.loc[SCENES].mean(), 'wzl': W(q.d.loc[SCENES]), 'diff_s01': q.d.get('s01', np.nan)})
    return m, ovm, pd.DataFrame(dd)


def main():
    from m4_pred import N_ROWS  # noqa: F401
    sys.stdout.reconfigure(encoding='utf-8')
    committed()
    m4 = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'm4.yaml'), encoding='utf-8'))
    g1 = pd.read_csv(R(f'm4_pred_grid_{A.VERSION}.csv'))
    gx = pd.read_csv(R('m4_predx_grid_m4-predx-v1.csv'))
    gz = pd.read_csv(R(f'm4_predz_grid_{VERSION}.csv'))
    rep, zc, diag, edges = (pd.read_csv(R(f'm4_predz_{k}_{VERSION}.csv')) for k in ('repro', 'corners', 'diag', 'edges'))
    checks(g1, gx, gz, rep, zc, diag)
    rows, cons = A.analyse(pd.concat([g1, gx, gz], ignore_index=True), m4)
    kk = ['front', 'camera_set', 'setting', 'row', 'rule']
    old = pd.concat([pd.read_csv(R(f'm4_pred_rows_{A.VERSION}.csv')), pd.read_csv(R('m4_predx_rows_m4-predx-v1.csv')).query("front == 'cross'")]).set_index(kk)
    new = rows[rows.front.isin(['gt', 'pred', 'cross'])].set_index(kk)
    cols = ['idf1_tune'] + [f'idf1_{s}' for s in ALL] + ['h', 'min_score']
    assert new.index.sort_values().equals(old.index.sort_values()) and (new[cols] - old.loc[new.index, cols]).abs().max().max() < TOL \
        and (new.fold_picks == old.fold_picks.loc[new.index]).all(), 'check 4 failed: the corner rows / picks differ from m4-pred-v1 / m4-predx-v1'
    e = effects(rows)
    hx = pd.read_csv(R('m4_predx_history_m4-predx-v1.csv')).set_index(['camera_set', 'setting', 'row', 'rule'])
    tot = e[e.effect == 'total'].set_index(['camera_set', 'setting', 'row', 'rule'])
    tot = tot.loc[tot.index.intersection(hx.index)]
    dc = [f'diff_{s}' for s in ALL]
    assert len(tot) == len(hx) and (tot[dc] - hx.loc[tot.index, dc]).abs().max().max() < TOL and (tot['class'] == hx['class'].loc[tot.index]).all() \
        and (tot.pick_cross == hx.pick_cross.loc[tot.index]).all() and (tot.pick_pred == hx.pick_pred.loc[tot.index]).all(), 'check 4 failed: section 17'
    print(f'check 4 passed: the corner rows and picks equal reports/m4_pred_rows_m4-pred-v1.csv and reports/m4_predx_rows_m4-predx-v1.csv ({len(new)}); '
          f'the history effect of section 17 is reproduced per scene ({len(tot)} items)')
    print('check 5 (bookkeeping): both paths of simple effects add up to the total, a01 effects are 0')
    x, verdict = expect(e)
    dm, ov, dd = diag_tables(diag, edges)
    rows.to_csv(R(f'm4_predz_rows_{VERSION}.csv'), index=False)
    e.to_csv(R(f'm4_predz_effects_{VERSION}.csv'), index=False)
    cons[cons.front.isin(['zg_dp', 'zp_dg', 'pred', 'cross'])].to_csv(R(f'm4_predz_contrasts_{VERSION}.csv'), index=False)
    x.to_csv(R(f'm4_predz_expect_{VERSION}.csv'), index=False)
    pd.concat([dm.assign(table='means'), ov.assign(table='edge_overlap'), dd.assign(table='diff_gt_minus_pred')], ignore_index=True).to_csv(R(f'm4_predz_diag_tables_{VERSION}.csv'), index=False)

    print('\n== rows: mean tune IDF1 per cell (pred = ZP-DP, zp_dg = ZP-DG, zg_dp = ZG-DP, cross = ZG-DG)')
    print(rows[rows.front.isin(CELL.values())].pivot(index=['camera_set', 'setting', 'row'], columns=['rule', 'front'], values='idf1_tune').round(4).to_string())
    for rule in ('F', 'R1', 'R2'):
        print(f'\n== effects, rule {rule} (tune mean, positive / zero / negative scenes, class; * = below 0.010)')
        q = e[e.rule == rule].assign(v=lambda d: d.diff_tune.round(4).astype(str) + ' ' + d['class'] + np.where(d.below_margin & (d['class'] != '分不出'), '*', '') + ' (' + d.wzl + ')')
        print(q.pivot(index=['camera_set', 'setting', 'row'], columns='effect', values='v')[list(EFFECTS) + ['interaction', 'Z main', 'D main']].to_string())
    print('\n== the sentences of the spec, per factor and rule: class when both simple effects agree, else 类别不同 (simple effects in brackets, * = below 0.010)')
    for row, cells in [('em_bonus', None), ('oracle_bonus', None), ('cho', 'plain'), ('chow', 'plain'), ('lin_all', 'plain'), ('lin_gt', 'plain')]:
        for cs in ('cams11', 'cams16'):
            for sn in ('full', 'plain'):
                if cells and sn != cells:
                    continue
                rules = ['F', 'R1', 'R2'] if row in A.CORE else ['F', 'R1']
                for fac in ('Z', 'D'):
                    print(f'{row:13s} {cs} {sn:5s} {fac}: {factor_line(e, cs, sn, row, fac, rules)}')
    print('\n== expectation of the spec (rule F decides):', verdict)
    print(x.to_string(index=False))
    print('\n== contrasts inside the new cells, rule F (tables only)')
    print(cons[cons.front.isin(['zg_dp', 'zp_dg']) & cons.primary & (cons.rule == 'F')].pivot(
        index=['camera_set', 'setting', 'contrast'], columns='front', values='diff_tune').round(4).to_string())
    print('\n== diagnostics: tune means per zone source, data source, cell, topology')
    print(dm.round(3).to_string(index=False))
    print('\n== diagnostics: edge sets of the two data sources at a fixed zone source (tune means)')
    print(ov.round(1).to_string(index=False))
    print('\n== diagnostics: data source GT minus predicted at a fixed zone source (tune mean, positive / zero / negative scenes, s01; no class)')
    print(dd.round(3).to_string(index=False))


if __name__ == '__main__':
    main()
