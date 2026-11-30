"""Analysis of the symmetric-selection grid (read-only; spec reports/m4_sym_select_spec_20261116.md; committed before the run).

    python reports/m4_sym_select_analysis.py > reports/m4_sym_select_analysis_m4-sym-v1.log
    python reports/m4_sym_select_analysis.py --selftest

Order: check 1 (additive rows = the existing grids) and check 2 (gate rows on the frozen topology = m4_ablate / m4_controls)
read only those rows and stop before any selection if they fail; check 3 (standard values of report 11.2); then the 2 x 2
table, the differences (standard and nested leave-one-out), the reading rule, and the descriptive tables of the spec.
Writes reports/m4_sym_select_cells_m4-sym-v1.csv (per cell) and ..._folds_m4-sym-v1.csv (per held-out scene).
"""
import os, sys

import numpy as np
import pandas as pd
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: os.path.join(ROOT, 'reports', f)  # noqa: E731
VERSION, MARGIN, TOL = 'm4-sym-v1', 0.010, 1e-12
SCENES = ['s10', 's11', 's13', 's16', 's18', 's20']
OPTS = ['e0_overlap', 'signed_share', 'min_trans_signed']
# tie order = scripts/m4_tune_fix.pick (full) and scripts/m4_tune_em.pick (plain); then alpha, min_score ascending for the gate
ORDER = {'full': (OPTS + ['n_iter', 'lamk', 's0'], [False, True, True, True, True, False]),
         'plain': (['n_iter', 'lamk', 's0'], [True, True, False])}
KNOWN = {('cams11', 'full'): (0.6602, 0.0038), ('cams11', 'plain'): (0.5993, 0.0236),      # report 11.2: tuned gate on the frozen
         ('cams16', 'full'): (0.4901, 0.0594), ('cams16', 'plain'): (0.4417, 0.0274)}      # topology, additive - gate (standard)
pd.set_option('display.width', 250, 'display.max_columns', 60, 'display.max_rows', 500)


def best(g, cols, scenes, order, prefer=None):
    """the cell (values of cols) with the highest mean IDF1 over scenes; ties within TOL: prefer (a topo) first, then order."""
    m = g[g.scene.isin(scenes)].groupby(cols, dropna=False).idf1.mean().reset_index()
    m = m[m.idf1 >= m.idf1.max() - TOL]
    if prefer is not None and (m.topo == prefer).any():
        m = m[m.topo == prefer]
    keys, asc = order
    return m.sort_values(keys, ascending=asc).iloc[0][cols].to_dict()


def value(g, cell, scenes, col='idf1'):
    x = g[(g[list(cell)] == pd.Series(cell)).all(axis=1) & g.scene.isin(scenes)]
    assert len(x) == len(scenes), (cell, len(x))
    return x.set_index('scene')[col]


class Cell:
    """one (camera set, setting): additive rows A and gate rows G of the family, with the selections of the spec."""

    def __init__(self, A, G, sn, frozen_topo):
        k, a = ORDER[sn]
        self.A, self.G, self.sn, self.frozen = A, G, sn, frozen_topo
        meta = ['topo'] + k
        self.oa, self.og = (meta + ['lam', 'min_score'], (k + ['min_score'], a + [True])), \
                           (meta + ['alpha', 'min_score'], (k + ['alpha', 'min_score'], a + [True, True]))

    def pick(self, scenes, alpha=None):
        """the four cells of the 2 x 2 for a selection on `scenes` -> {name: (table, cell)}."""
        G = self.G if alpha is None else self.G[self.G.alpha == alpha]
        va = best(self.A, self.oa[0], scenes, self.oa[1])
        vg = best(G, self.og[0], scenes, self.og[1], prefer=va['topo'])
        on = lambda T, o, topo: best(T[T.topo == topo], o[0], scenes, o[1])  # noqa: E731
        return {'add_Vadd': (self.A, va), 'gate_Vadd': (G, on(G, self.og, va['topo'])), 'gate_Vgate': (G, vg),
                'add_Vgate': (self.A, on(self.A, self.oa, vg['topo'])), 'gate_frozen': (G, on(G, self.og, self.frozen))}

    def run(self, alpha=None):
        """standard and nested values per scene: {name: (standard Series, nested Series)}, the standard picks, the fold picks."""
        std = self.pick(SCENES, alpha)
        out = {n: [value(T, c, SCENES), pd.Series(index=SCENES, dtype=float)] for n, (T, c) in std.items()}
        folds = []
        for s in SCENES:
            p = self.pick([x for x in SCENES if x != s], alpha)
            for n, (T, c) in p.items():
                out[n][1][s] = value(T, c, [s])[s]
            folds.append({'scene': s, **{f'{n}:{k}': v for n, (_, c) in p.items() for k, v in c.items() if k in ('topo', 'lam', 'alpha', 'min_score')}})
        return out, {n: c for n, (_, c) in std.items()}, pd.DataFrame(folds)


def wzl(d):
    d = d.round(12)
    return int((d > 0).sum()), int((d == 0).sum()), int((d < 0).sum())


def read_delta(d):
    """reading rule for Delta_sym / Delta_orig on the six nested differences."""
    w, _, l = wzl(d)
    lab = '加性先验的 tune 均值大于门控' if d.mean() > 0 and l <= 1 else '门控的 tune 均值大于加性先验' if d.mean() < 0 and w <= 1 else '分不出'
    return lab + ('；差别小于 0.010' if abs(d.mean()) < MARGIN else '')


def read_diff(std_mean, nested, same_topo, on_edge):
    """reading rule for the difference gate(V_gate) - gate(V_add)."""
    w, _, _ = wzl(nested)
    if same_topo:
        return '门控在家族里选的也是加性选出的拓扑；标准选点下没有选参不对称'
    edge = '（在本家族内；门控选点在网格边界上）' if on_edge else ''
    if nested.mean() > MARGIN and w >= 5:
        return f'tune 上（事后），11.2 的比较因选参不对称偏向加性先验约 {nested.mean():.3f}{edge}'
    if nested.mean() <= 0 and std_mean > MARGIN:
        return '门控自选拓扑的增益没有迁移到留出场景'
    if abs(nested.mean()) <= MARGIN:
        return '选参不对称对 11.2 比较的影响不到 0.010' + edge
    return f'分不出（嵌套均值 {nested.mean():+.3f}，{w}/6 为正）'


def prepare(g):
    g = g.copy()
    g['lamk'] = np.where(g.n_iter > 0, g.lam, -1.0)   # the lam of an iteration-0 gate row has no meaning
    return g


def analyse(g, frozen, a01, known=None, alpha_fixed=None):
    """g: the grid; frozen: {(cs, sn): topo}; a01: rows scene, camera_set, setting, min_score, idf1. -> (cells, folds) tables."""
    g = prepare(g)
    cells, folds = [], []
    for (cs, sn), x in g.groupby(['camera_set', 'setting'], sort=True):
        A, G = x[x.usage == 'add'], x[x.usage == 'gate']
        c = Cell(A, G, sn, frozen[(cs, sn)])
        res, std, fd = c.run()
        assert std['add_Vadd']['topo'] == frozen[(cs, sn)], (cs, sn, std['add_Vadd'])   # the additive pick is the frozen recipe
        sha = x.groupby('topo').apply(lambda t: tuple(t.drop_duplicates('scene').sort_values('scene').topo_sha))
        same = sha[std['gate_Vgate']['topo']] == sha[std['add_Vadd']['topo']]
        vg = std['gate_Vgate']
        lev = {k: sorted(G[k].dropna().unique()) if k in G else [np.nan] for k in ['s0', 'lam', 'signed_share', 'min_trans_signed']}
        edges = [k for k, bad in [('s0', vg['s0'] in (lev['s0'][0], lev['s0'][-1]) and len(lev['s0']) > 1), ('n_iter', vg['n_iter'] == 2),
                                  ('lam', vg['n_iter'] > 0 and vg['lamk'] in (lev['lam'][0], lev['lam'][-1])),
                                  ('signed_share', sn == 'full' and vg.get('signed_share') == lev['signed_share'][-1]),
                                  ('min_trans_signed', sn == 'full' and vg.get('min_trans_signed') == lev['min_trans_signed'][-1])] if bad]
        d = {n: (res[a][0] - res[b][0], res[a][1] - res[b][1]) for n, a, b in
             [('d_orig', 'add_Vadd', 'gate_Vadd'), ('d_sym', 'add_Vadd', 'gate_Vgate'), ('diff', 'gate_Vgate', 'gate_Vadd'),
              ('d_on_Vgate', 'add_Vgate', 'gate_Vgate'), ('d_orig_frozen', 'add_Vadd', 'gate_frozen')]}
        if known is not None:   # check 3: the standard values of report 11.2
            kg, kd = known[(cs, sn)]
            assert round(res['gate_Vadd'][0].mean(), 4) == kg and round(d['d_orig'][0].mean(), 4) == kd, (cs, sn, res['gate_Vadd'][0].mean(), d['d_orig'][0].mean())
        b = a01[(a01.camera_set == cs) & (a01.setting == sn)]
        base = pd.Series({s: value(b, best(b.assign(topo='a01'), ['min_score'], [q for q in SCENES if q != s], (['min_score'], [True])), [s])[s] for s in SCENES})
        base_std = value(b, best(b.assign(topo='a01'), ['min_score'], SCENES, (['min_score'], [True])), SCENES)
        row = {'camera_set': cs, 'setting': sn, 'n_topologies': x.topo.nunique(), 'n_distinct_edge_sets': len(set(sha)),
               'Vgate_same_as_Vadd': bool(same), 'Vgate_edge_axes': ' '.join(edges)}
        for n in ['add_Vadd', 'gate_Vadd', 'gate_Vgate', 'add_Vgate']:
            T = A if n.startswith('add') else G
            row.update({f'{n}_std': res[n][0].mean(), f'{n}_nested': res[n][1].mean(), f'{n}_optimism': res[n][0].mean() - res[n][1].mean(),
                        f'{n}_handoff_std': value(T, std[n], SCENES, 'handoff_f1').mean(),
                        f'{n}_pick': ' | '.join(f'{k}={v}' for k, v in std[n].items() if k in ('topo', 'lam', 'alpha', 'min_score'))})
        for n, (s_, n_) in d.items():
            w, z, l = wzl(n_)
            row.update({f'{n}_std': s_.mean(), f'{n}_nested': n_.mean(), f'{n}_nested_wzl': f'{w}/{z}/{l}'})
        row.update({'read_d_sym': read_delta(d['d_sym'][1]), 'read_d_orig': read_delta(d['d_orig'][1]),
                    'read_diff': read_diff(d['diff'][0].mean(), d['diff'][1], same, bool(edges)),
                    'gate_Vgate_minus_a01_std': (res['gate_Vgate'][0] - base_std).mean(), 'gate_Vgate_minus_a01_nested': (res['gate_Vgate'][1] - base).mean(),
                    'gate_Vadd_minus_a01_std': (res['gate_Vadd'][0] - base_std).mean(), 'gate_Vadd_minus_a01_nested': (res['gate_Vadd'][1] - base).mean(),
                    'n_fold_topos_gate': fd['gate_Vgate:topo'].nunique(), 'n_fold_topos_add': fd['add_Vadd:topo'].nunique(),
                    'folds_gate_topo_eq_add_topo': int((fd['gate_Vgate:topo'] == fd['add_Vadd:topo']).sum()),
                    'folds_add_topo_frozen': int((fd['add_Vadd:topo'] == frozen[(cs, sn)]).sum())})
        if alpha_fixed:   # size bracket: the gate picks topology x threshold only, alpha fixed at the tuned value of report 11.2
            r2, s2, _ = c.run(alpha_fixed[sn])
            row.update({'gate_Vgate_alpha_fixed_std': r2['gate_Vgate'][0].mean(), 'gate_Vgate_alpha_fixed_nested': r2['gate_Vgate'][1].mean(),
                        'd_sym_alpha_fixed_nested': (res['add_Vadd'][1] - r2['gate_Vgate'][1]).mean()})
        cells.append(row)
        for n in res:
            fd[f'{n}:idf1_nested'] = fd.scene.map(res[n][1])
        folds.append(fd.assign(camera_set=cs, setting=sn))
    return pd.DataFrame(cells), pd.concat(folds, ignore_index=True)


def checks(g, cfg):
    """check 1 and check 2 of the spec; they read the additive rows and the frozen-topology gate rows only."""
    a = g[g.usage == 'add']
    fx, em = pd.read_csv(R('m4_tune_fix_grid.csv')), pd.read_csv(R('m4_tune_em_grid.csv'))
    on = ['scene', 'camera_set', 'setting', 's0', 'lam', 'n_iter', 'min_score']
    f0 = {cs: cfg['em'][cs]['full']['s0'] for cs in cfg['em']}
    is_fix = (a.setting == 'full') & a.s0.eq(a.camera_set.map(f0))
    m1 = a[is_fix].astype({'e0_overlap': bool, 'min_trans_signed': int}).merge(fx, on=on + OPTS, suffixes=('', '_old'))   # csv dtypes
    m2 = a[~is_fix].merge(em, on=on, suffixes=('', '_old'))
    assert len(m1) == is_fix.sum() == len(fx) and len(m2) == (~is_fix).sum(), (len(m1), is_fix.sum(), len(fx), len(m2), (~is_fix).sum())
    for m in (m1, m2):
        assert (m.n_edges == m.n_edges_old).all() and (m.idf1 - m.idf1_old).abs().max() < TOL, 'check 1 failed: additive rows differ from the existing grid'
    print(f'check 1 passed: {len(m1) + len(m2)} additive rows equal the existing grids (n_edges exact, IDF1 within {TOL})')
    frozen = {}
    for cs in cfg['em']:
        for sn, e in cfg['em'][cs].items():
            x = a[(a.camera_set == cs) & (a.setting == sn) & (a.s0 == e['s0']) & (a.n_iter == e['n_iter']) & ((a.lam == e['lam']) | (e['n_iter'] == 0))]
            if sn == 'full':
                x = x[(x[OPTS] == pd.Series({k: e[k] for k in OPTS})).all(axis=1)]
            assert x.topo.nunique() == 1, (cs, sn, x.topo.unique())
            frozen[(cs, sn)] = x.topo.iloc[0]
    old = pd.concat([pd.read_csv(R('m4_ablate_grid_m4-v4.csv')).query('topology == "em" and scoring == "gate"').assign(alpha=0.6),
                     pd.read_csv(R('m4_controls_grid_m4-v4.csv')).query('topology == "em" and scoring == "gate"')])
    fr = g[(g.usage == 'gate') & (g.topo == pd.Series(list(zip(g.camera_set, g.setting))).map(frozen).to_numpy())]
    m = fr.merge(old, on=['scene', 'camera_set', 'setting', 'alpha', 'min_score'], suffixes=('', '_old'))
    assert len(m) == len(fr) == 4 * 6 * fr.alpha.nunique() * fr.min_score.nunique(), (len(m), len(fr))
    assert (m.n_edges == m.n_edges_old).all() and (m.idf1 - m.idf1_old).abs().max() < TOL, 'check 2 failed: gate rows on the frozen topology differ'
    print(f'check 2 passed: {len(m)} gate rows on the frozen topologies equal m4_ablate / m4_controls')
    return frozen


def main():
    cfg = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'm4.yaml'), encoding='utf-8'))
    g = pd.read_csv(R(f'm4_sym_select_grid_{VERSION}.csv'))
    assert set(g.scene) == set(SCENES)
    frozen = checks(g, cfg)
    c = pd.read_csv(R('m4_controls_grid_m4-v4.csv'))
    a01 = c[c.topology == 'none'][['scene', 'camera_set', 'setting', 'min_score', 'idf1']]
    cells, folds = analyse(g, frozen, a01, KNOWN, {'full': 0.9, 'plain': 0.95})
    print('check 3 passed: standard gate(V_add) and Delta_orig equal report 11.2 to 4 decimals')
    cells.to_csv(R(f'm4_sym_select_cells_{VERSION}.csv'), index=False)
    folds.to_csv(R(f'm4_sym_select_folds_{VERSION}.csv'), index=False)
    ix = cells.set_index(['camera_set', 'setting'])
    for title, cols in [('2 x 2, mean IDF1 over the six tune scenes (standard / nested leave-one-out / optimism)',
                         [f'{n}_{k}' for n in ['add_Vadd', 'gate_Vadd', 'gate_Vgate', 'add_Vgate'] for k in ['std', 'nested', 'optimism']]),
                        ('differences (standard, nested, nested wins / zeros / losses)',
                         [f'{n}_{k}' for n in ['d_orig', 'd_sym', 'diff', 'd_on_Vgate', 'd_orig_frozen'] for k in ['std', 'nested', 'nested_wzl']]),
                        ('reading rule', ['read_d_orig', 'read_d_sym', 'read_diff', 'Vgate_same_as_Vadd', 'Vgate_edge_axes']),
                        ('picks (standard)', [f'{n}_pick' for n in ['add_Vadd', 'gate_Vadd', 'gate_Vgate', 'add_Vgate']]),
                        ('hand-off F1 at the standard picks (side by side, no reading)', [f'{n}_handoff_std' for n in ['add_Vadd', 'gate_Vadd', 'gate_Vgate', 'add_Vgate']]),
                        ('descriptive: gate against A01 (not bearing on verdict 1b), family sizes, fold picks, alpha-fixed bracket',
                         ['gate_Vgate_minus_a01_std', 'gate_Vgate_minus_a01_nested', 'gate_Vadd_minus_a01_std', 'gate_Vadd_minus_a01_nested', 'n_topologies',
                          'n_distinct_edge_sets', 'n_fold_topos_gate', 'n_fold_topos_add', 'folds_gate_topo_eq_add_topo', 'folds_add_topo_frozen',
                          'gate_Vgate_alpha_fixed_std', 'gate_Vgate_alpha_fixed_nested', 'd_sym_alpha_fixed_nested'])]:
        print('\n== ' + title)
        print(ix[cols].T.round(4).to_string())
    print('\n== per held-out scene: picks and nested values')
    print(folds.round(4).to_string(index=False))


def selftest():
    """synthetic grid: two topologies; the gate is better on topology B, the additive prior on A (the frozen one)."""
    rows = []
    for i, s in enumerate(SCENES):
        for topo, it, lam in [('A', 0, 0.1), ('B', 1, 0.1)]:
            for ms in [0.8, 0.9]:
                add = 0.60 + (0.05 if topo == 'A' else 0.0) + (0.01 if ms == 0.9 else 0) + 0.001 * i
                rows.append(dict(scene=s, camera_set='cams11', setting='plain', usage='add', alpha=np.nan, topo=topo, topo_sha=topo + s, s0=0.75, lam=lam,
                                 n_iter=it, min_score=ms, idf1=add, handoff_f1=0.3, n_edges=5))
                for al in [0.9, 1.0]:
                    gate = 0.55 + (0.04 if topo == 'B' else 0.0) + (0.01 if al == 0.9 else 0) + 0.001 * i
                    rows.append(dict(scene=s, camera_set='cams11', setting='plain', usage='gate', alpha=al, topo=topo, topo_sha=topo + s, s0=0.75, lam=lam,
                                     n_iter=it, min_score=ms, idf1=gate, handoff_f1=0.4, n_edges=5))
    g = pd.DataFrame(rows)
    a01 = pd.DataFrame([dict(scene=s, camera_set='cams11', setting='plain', min_score=0.8, idf1=0.58) for s in SCENES])
    c, f = analyse(g, {('cams11', 'plain'): 'A'}, a01)
    r = c.iloc[0]
    assert r.add_Vadd_pick.startswith('topo=A') and r.gate_Vgate_pick.startswith('topo=B') and 'alpha=0.9' in r.gate_Vgate_pick, r.gate_Vgate_pick
    assert abs(r.d_orig_std - 0.10) < 1e-9 and abs(r.d_sym_std - 0.06) < 1e-9 and abs(r.diff_std - 0.04) < 1e-9 and abs(r.diff_nested - 0.04) < 1e-9
    assert not r.Vgate_same_as_Vadd and r.read_d_sym == '加性先验的 tune 均值大于门控' and '偏向加性先验约 0.040' in r.read_diff, (r.read_d_sym, r.read_diff)
    assert r.n_fold_topos_gate == 1 and r.folds_add_topo_frozen == 6 and abs(r.gate_Vgate_minus_a01_std - 0.0225) < 1e-9
    assert read_delta(pd.Series([-.02, -.03, .001, -.02, -.01, -.02])) == '门控的 tune 均值大于加性先验'
    assert read_delta(pd.Series([.004, -.003, .002, -.001, .003, .001])) == '分不出；差别小于 0.010'
    assert read_diff(0.02, pd.Series([-.01, 0, .01, -.02, 0, 0]), False, False) == '门控自选拓扑的增益没有迁移到留出场景'
    assert read_diff(0.004, pd.Series([.004] * 6), False, True).endswith('门控选点在网格边界上）') and read_diff(0, pd.Series([0.0] * 6), True, False).startswith('门控在家族里选的也是')
    assert best(g[g.usage == 'gate'].assign(lamk=-1.0, idf1=0.5), ['topo', 'n_iter', 'lamk', 's0', 'alpha', 'min_score'], SCENES,
                (['n_iter', 'lamk', 's0', 'alpha', 'min_score'], [True, True, False, True, True]), prefer='B')['topo'] == 'B'   # full tie -> the additive pick
    print('selftest ok')


if __name__ == '__main__':
    selftest() if '--selftest' in sys.argv else main()
