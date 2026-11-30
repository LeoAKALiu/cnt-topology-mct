"""Analysis of the topology-completeness grid (read-only; spec reports/m4_completeness_spec_20261116.md; committed before the run).

    python reports/m4_completeness_analysis.py > reports/m4_completeness_analysis_m4-comp-v1.log
    python reports/m4_completeness_analysis.py --selftest

Order: the grid is complete; check 1 (the unmanipulated rows = the existing oracle rows) and check 2 (their standard picks
reach the mean IDF1 of the frozen oracle picks of configs/m4.yaml) stop the script before anything else is computed.
Then, per (camera set, setting, condition): each usage with its hyper-parameters re-picked for that condition (standard and
nested leave-one-out, seeds pooled) and, side by side, with the picks of the unmanipulated topology kept ("fixed"); the
difference additive - gate, both against A01, the shift of the difference against the unmanipulated topology, hand-off F1
at the IDF1 picks, the spread over the seeds, the effective dose, and the reading rules of the spec.
Writes reports/m4_completeness_cells_m4-comp-v1.csv and ..._scenes_m4-comp-v1.csv (per held-out scene: values and picks).
"""
import os, sys

import pandas as pd
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: os.path.join(ROOT, 'reports', f)  # noqa: E731
VERSION, MARGIN, TOL = 'm4-comp-v1', 0.010, 1e-12
SCENES = ['s10', 's11', 's13', 's16', 's18', 's20']
COND = ['kind', 'p_del', 'q_add']
BASE = ('base', 0.0, 0.0)
PRIMARY = [('del', 0.2, 0.0), ('del', 0.6, 0.0), ('add', 0.0, 1.0)]   # the contrasts with a reading rule (spec)
EDGE = {'add': (0.05, 0.5), 'gate': (0.5, 1.0)}                        # ends of the lam / alpha grids; thresholds 0 and 0.95
DOSE = ['n_edges', 'n_del', 'n_add', 'n_add_live', 'share_trans_del', 'n_del_self', 'n_del_signed', 'n_del_cross', 'n_gated', 'n_bonus']
pd.set_option('display.width', 250, 'display.max_columns', 60, 'display.max_rows', 500)


def table(x, col='idf1'):
    """rows (h, min_score) ascending, columns scenes: the mean over the seeds of the condition."""
    t = x.groupby(['h', 'min_score', 'scene'])[col].mean().unstack('scene')[SCENES].sort_index()
    assert t.notna().all().all()
    return t


def pick(t, scenes):
    """highest mean over scenes; ties -> smaller h (alpha / lam), then smaller min_score (first row of the sorted table)."""
    m = t[scenes].mean(axis=1)
    return m[m >= m.max() - TOL].index[0]


def folds(t):
    """the pick of every leave-one-out fold: {held-out scene: (h, min_score) picked on the other five}."""
    return {s: pick(t, [q for q in SCENES if q != s]) for s in SCENES}


def at(t, picks):
    """the value on each held-out scene at that fold's pick."""
    return pd.Series({s: t.loc[picks[s], s] for s in SCENES})


def wzl(d):
    d = d.round(12)
    return int((d > 0).sum()), int((d == 0).sum()), int((d < 0).sum())


W = lambda d: '/'.join(map(str, wzl(d)))  # noqa: E731


def read_delta(d):
    w, _, l = wzl(d)
    lab = '加性先验的 tune 均值大于门控' if d.mean() > 0 and l <= 1 else '门控的 tune 均值大于加性先验' if d.mean() < 0 and w <= 1 else '分不出'
    return lab + ('；差别小于 0.010' if abs(d.mean()) < MARGIN else '')


def read_did(d):
    """shift of (additive - gate) against the unmanipulated topology, six nested differences."""
    w, _, l = wzl(d)
    if d.mean() > MARGIN and w >= 5:
        return f'比较向加性先验一侧移动约 {d.mean():.3f}'
    if d.mean() < -MARGIN and l >= 5:
        return f'比较向门控一侧移动约 {-d.mean():.3f}'
    if abs(d.mean()) <= MARGIN:
        return f'均值移动不到 0.010（各折 {d.min():+.3f} 至 {d.max():+.3f}）'
    return f'分不出（均值 {d.mean():+.3f}，{w}/6 为正）'


def on_edge(u, picks):
    return any(h in EDGE[u] or ms in (0.0, 0.95) for h, ms in picks)


def analyse(g, a01):
    """g: the grid; a01: rows scene, camera_set, setting, min_score, idf1 -> (cells, per-scene table)."""
    cells, scenes = [], []
    for (cs, sn), x in g.groupby(['camera_set', 'setting'], sort=True):
        ta = table(a01[(a01.camera_set == cs) & (a01.setting == sn)].assign(h=0.0))
        a0 = at(ta, folds(ta))
        T = {(c, u): xu for c, xc in x.groupby(COND, sort=True) for u, xu in xc.groupby('usage')}
        conds = sorted({c for c, _ in T})
        assert BASE in conds
        base = {u: table(T[(BASE, u)]) for u in ['add', 'gate']}
        kb = {u: folds(base[u]) for u in base}                       # the picks of the unmanipulated topology, per fold
        d0 = at(base['add'], kb['add']) - at(base['gate'], kb['gate'])
        hb = {u: at(table(T[(BASE, u)], 'handoff_f1'), kb[u]) for u in base}
        for c in conds:
            v, row = {}, {'camera_set': cs, 'setting': sn, **dict(zip(COND, c))}
            for u in ['add', 'gate']:
                t, th = table(T[(c, u)]), table(T[(c, u)], 'handoff_f1')
                kn, ks = folds(t), pick(t, SCENES)
                v[u] = {'std': t.loc[ks], 'nested': at(t, kn), 'fixed': at(t, kb[u]), 'hand': at(th, kn), 'hand_fixed': at(th, kb[u]), 'kn': kn,
                        'seeds': {sd: at(table(xs), kn) for sd, xs in T[(c, u)].groupby('seed')}}
                row.update({f'{u}_std': v[u]['std'].mean(), f'{u}_nested': v[u]['nested'].mean(), f'{u}_fixed': v[u]['fixed'].mean(),
                            f'{u}_pick': f'{ks[0]:g}/{ks[1]:g}', f'{u}_pick_edge': on_edge(u, list(kn.values()) + [ks]),
                            f'{u}_drop_nested': (v[u]['nested'] - at(base[u], kb[u])).mean(), f'{u}_drop_wzl': W(v[u]['nested'] - at(base[u], kb[u])),
                            f'{u}_minus_a01_nested': (v[u]['nested'] - a0).mean(), f'{u}_minus_a01_wzl': W(v[u]['nested'] - a0),
                            f'{u}_reselect_gain': (v[u]['nested'] - v[u]['fixed']).mean(), f'{u}_reselect_gain_wzl': W(v[u]['nested'] - v[u]['fixed']),
                            f'{u}_handoff_nested': v[u]['hand'].mean()})
            d, df = v['add']['nested'] - v['gate']['nested'], v['add']['fixed'] - v['gate']['fixed']
            did, didf = d - d0, df - d0
            dh, dhf = v['add']['hand'] - v['gate']['hand'], v['add']['hand_fixed'] - v['gate']['hand_fixed']
            sd_did = pd.Series({sd: (v['add']['seeds'][sd] - v['gate']['seeds'][sd] - d0).mean() for sd in v['add']['seeds']})
            edge = '；选点在网格边界上' if row['add_pick_edge'] or row['gate_pick_edge'] else ''
            mixed = '；种子间符号不一致' if len(sd_did) > 1 and (sd_did > 0).any() and (sd_did < 0).any() else ''
            dose = x[(x[COND] == pd.Series(dict(zip(COND, c)))).all(axis=1)].drop_duplicates(['scene', 'seed'])
            row.update({'delta_std': (v['add']['std'] - v['gate']['std']).mean(), 'delta_nested': d.mean(), 'delta_wzl': W(d), 'read_delta': read_delta(d),
                        'delta_fixed': df.mean(), 'delta_fixed_wzl': W(df), 'read_delta_fixed': read_delta(df),
                        'did_nested': did.mean(), 'did_wzl': W(did), 'did_min': did.min(), 'did_max': did.max(),
                        'read_did': read_did(did) + edge + mixed if c in PRIMARY else '',
                        'did_fixed': didf.mean(), 'did_fixed_wzl': W(didf), 'read_did_fixed': read_did(didf) if c in PRIMARY else '',
                        'did_seed_min': sd_did.min(), 'did_seed_max': sd_did.max(), 'n_seeds': len(sd_did),
                        'handoff_delta_nested': dh.mean(), 'handoff_delta_wzl': W(dh), 'handoff_did_nested': (dh - (hb['add'] - hb['gate'])).mean(),
                        'handoff_delta_fixed': dhf.mean(), 'gt_retention': (dose.n_gt_gated / dose.n_gt_pairs).mean(), **dose[DOSE].mean().to_dict()})
            cells.append(row)
            scenes.append(pd.DataFrame({'camera_set': cs, 'setting': sn, **dict(zip(COND, c)), 'scene': SCENES, 'a01_nested': a0.values,
                                        **{f'{u}_{k}': v[u][k].values for u in v for k in ['nested', 'fixed', 'hand']},
                                        **{f'{u}_pick': [f'{v[u]["kn"][s][0]:g}/{v[u]["kn"][s][1]:g}' for s in SCENES] for u in v}}))
    return pd.DataFrame(cells), pd.concat(scenes, ignore_index=True)


def checks(g, cfg):
    a, c = pd.read_csv(R('m4_ablate_grid_m4-v4.csv')), pd.read_csv(R('m4_controls_grid_m4-v4.csv'))
    a, c = a[a.topology == 'oracle'], c[(c.topology == 'oracle') & (c.scoring == 'gate')]
    old = pd.concat([a[a.scoring == 'gate'].assign(usage='gate', h=0.6), a[a.scoring == 'bonus'].assign(usage='add', h=lambda d: d.lam),
                     c.assign(usage='gate', h=lambda d: d.alpha)])
    b = g[g.kind == 'base']
    m = b.merge(old, on=['scene', 'camera_set', 'setting', 'usage', 'h', 'min_score'], suffixes=('', '_old'))
    assert len(m) == len(b) == 6 * 2 * 2 * 12 * 20, (len(m), len(b))
    assert (m.n_edges == m.n_edges_old).all() and (m.idf1 - m.idf1_old).abs().max() < TOL and (m.handoff_f1 - m.handoff_f1_old).abs().max() < TOL, \
        'check 1 failed: base rows differ from the existing oracle rows'
    print(f'check 1 passed: {len(m)} rows of the unmanipulated topology equal m4_ablate / m4_controls (n_edges exact, IDF1 and hand-off F1 within {TOL})')
    for (cs, sn), x in b.groupby(['camera_set', 'setting']):
        k = cfg['controls'][cs]
        for u, e, hk in [('gate', k[f'oracle_gatea_{sn}'], 'alpha'), ('add', k[f'oracle_bonus_{sn}'], 'lam')]:
            t = table(x[x.usage == u])
            assert abs(t.loc[pick(t, SCENES)].mean() - t.loc[(e[hk], e['min_score'])].mean()) < TOL, ('check 2 failed', cs, sn, u)
    print('check 2 passed: the standard picks on the unmanipulated topology reach the mean IDF1 of the frozen oracle picks of configs/m4.yaml')


def main():
    cfg = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'm4.yaml'), encoding='utf-8'))
    g = pd.read_csv(R(f'm4_completeness_grid_{VERSION}.csv'))
    key = ['scene', 'camera_set', 'setting', 'kind', 'p_del', 'q_add', 'seed', 'usage', 'h', 'min_score']
    assert set(g.scene) == set(SCENES) and len(g) == 12 * 93 * 12 * 20 and not g.duplicated(key).any(), len(g)
    assert (g.n_edges == g.n_edges0 - g.n_del + g.n_add).all() and (g.groupby(COND).seed.nunique().loc[[c for c in PRIMARY]] == 5).all()
    checks(g, cfg)
    c = pd.read_csv(R('m4_controls_grid_m4-v4.csv'))
    cells, scenes = analyse(g, c[c.topology == 'none'][['scene', 'camera_set', 'setting', 'min_score', 'idf1']])
    assert all(((cells[COND] == pd.Series(dict(zip(COND, p)))).all(axis=1)).sum() == 4 for p in PRIMARY)
    cells.to_csv(R(f'm4_completeness_cells_{VERSION}.csv'), index=False)
    scenes.to_csv(R(f'm4_completeness_scenes_{VERSION}.csv'), index=False)
    show = ['gt_retention', 'n_edges', 'add_nested', 'gate_nested', 'delta_nested', 'delta_wzl', 'did_nested', 'did_wzl', 'delta_fixed', 'did_fixed',
            'did_seed_min', 'did_seed_max', 'add_minus_a01_nested', 'gate_minus_a01_nested', 'add_drop_nested', 'gate_drop_nested',
            'handoff_delta_nested', 'handoff_did_nested', 'add_pick', 'gate_pick']
    for (cs, sn), x in cells.groupby(['camera_set', 'setting']):
        print(f'\n== {cs} {sn}')
        print(x.set_index(COND)[show].round(4).to_string())
    for col, title in [('read_delta', 'additive - gate at every condition, values re-picked'), ('read_delta_fixed', 'the same with the picks of the unmanipulated topology')]:
        print(f'\n== reading rule: {title}')
        print(cells.pivot(index=COND, columns=['camera_set', 'setting'], values=col).to_string())
    print('\n== reading rule: the primary contrasts against the unmanipulated topology (re-picked; fixed picks)')
    print(cells[cells.read_did != ''].set_index(['camera_set', 'setting'] + COND)[['did_nested', 'did_wzl', 'read_did', 'did_fixed', 'did_fixed_wzl', 'read_did_fixed']].round(4).to_string())
    print('\n== category of additive - gate that differs from the unmanipulated topology (re-picked)')
    cat = lambda s: s.split('；')[0]  # noqa: E731
    b = cells[cells.kind == 'base'].set_index(['camera_set', 'setting']).read_delta.map(cat)
    ch = cells[cells.apply(lambda r: cat(r.read_delta) != b[(r.camera_set, r.setting)], axis=1)]
    print(ch.assign(base=ch.apply(lambda r: b[(r.camera_set, r.setting)], axis=1))[['camera_set', 'setting'] + COND + ['base', 'read_delta', 'delta_nested', 'delta_wzl']].round(4).to_string(index=False)
          if len(ch) else 'none')


def selftest():
    """synthetic grid: deleting edges costs the gate 0.05 and the additive prior 0.01; spurious edges cost both the same."""
    rows = []
    for i, s in enumerate(SCENES):
        for kind, p, q, seeds in [('base', 0.0, 0.0, [-1]), ('del', 0.6, 0.0, [0, 1]), ('add', 0.0, 1.0, [0, 1])]:
            for sd in seeds:
                for u, hs, v0 in [('add', [0.1, 0.2], 0.60), ('gate', [0.9, 1.0], 0.62)]:
                    for h in hs:
                        for ms in [0.7, 0.8]:
                            v = v0 + 0.001 * i + (0.01 if (h, ms) in [(0.2, 0.8), (0.9, 0.7)] else 0) - (0.02 if kind == 'add' else 0) \
                                - ((0.05 if u == 'gate' else 0.01) if kind == 'del' else 0) + 0.0001 * sd
                            rows.append(dict(scene=s, camera_set='cams11', setting='full', kind=kind, p_del=p, q_add=q, seed=sd, usage=u, h=h, min_score=ms,
                                             idf1=v, handoff_f1=0.4 if u == 'gate' else 0.3, n_gt_gated=8 - 4 * (kind == 'del'), n_gt_pairs=10,
                                             **{k: 0 for k in DOSE}))
    a01 = pd.DataFrame([dict(scene=s, camera_set='cams11', setting='full', min_score=m, idf1=0.58 + (0.01 if m == 0.85 else 0)) for s in SCENES for m in [0.8, 0.85]])
    c, sc = analyse(pd.DataFrame(rows), a01)
    c = c.set_index(COND)
    b, d, a = c.loc[BASE], c.loc[('del', 0.6, 0.0)], c.loc[('add', 0.0, 1.0)]
    assert b.add_pick == '0.2/0.8' and b.gate_pick == '0.9/0.7' and abs(b.delta_nested + 0.02) < 1e-9 and not b.add_pick_edge and not b.gate_pick_edge
    assert b.read_delta == '门控的 tune 均值大于加性先验' and abs(d.delta_nested - 0.02) < 1e-9 and d.read_delta == '加性先验的 tune 均值大于门控'
    assert abs(d.did_nested - 0.04) < 1e-9 and d.read_did == '比较向加性先验一侧移动约 0.040' and a.read_did.startswith('均值移动不到 0.010（各折') and b.read_did == ''
    assert abs(d.did_fixed - d.did_nested) < 1e-9 and abs(d.add_reselect_gain) < 1e-12 and d.n_seeds == 2 and abs(d.did_seed_max - d.did_seed_min) < 1e-9
    assert abs(d.gate_drop_nested + 0.05) < 5e-4 and abs(d.add_drop_nested + 0.01) < 5e-4 and abs(b.add_minus_a01_nested - 0.0224) < 1e-9   # seed offsets 1e-4
    assert abs(d.gt_retention - 0.4) < 1e-12 and abs(b.gt_retention - 0.8) < 1e-12 and abs(b.handoff_delta_nested + 0.1) < 1e-12 and abs(d.handoff_did_nested) < 1e-12
    assert read_did(pd.Series([-.03, -.02, -.04, -.02, -.03, .001])) == '比较向门控一侧移动约 0.023' and read_did(pd.Series([.05, .04, -.03, -.02, .03, .01])).startswith('分不出')
    # the nested path: the pick of a fold never sees the held-out scene; ties go to the smaller h, then the smaller threshold
    ix = pd.MultiIndex.from_tuples([(0.1, 0.7), (0.2, 0.7)], names=['h', 'min_score'])
    t = pd.DataFrame({'s10': [0.9, 0.1], **{s: [0.5, 0.52] for s in SCENES[1:]}}, index=ix)[SCENES]
    assert pick(t, SCENES) == (0.1, 0.7) and folds(t)['s10'] == (0.2, 0.7) and at(t, folds(t))['s10'] == 0.1 and (at(t, folds(t)).drop('s10') == 0.5).all()
    assert pick(pd.DataFrame(0.5, index=pd.MultiIndex.from_tuples([(0.1, 0.8), (0.1, 0.9), (0.2, 0.7)]), columns=SCENES), SCENES) == (0.1, 0.8)
    assert on_edge('add', [(0.1, 0.8), (0.5, 0.8)]) and on_edge('gate', [(0.9, 0.95)]) and not on_edge('gate', [(0.9, 0.7)])
    assert len(sc) == 18 and wzl(pd.Series([1e-14, -1e-14, 0.1])) == (1, 2, 0)
    print('selftest ok')


if __name__ == '__main__':
    selftest() if '--selftest' in sys.argv else main()
