"""m4-linsens-v1 (plan 3.2 item 8): one-at-a-time sensitivity of the values Lin 2024 leaves open, tune + dev, GT tracklet front end,
post-test. Spec: reports/m4_linsens_spec_20261119.md.

    CNT_PROCS=3 PYTHONPATH=src python -P reports/m4_linsens.py > reports/m4_linsens_run_m4-linsens-v1.log 2> reports/m4_linsens_run_m4-linsens-v1.err
    PYTHONPATH=src python -P reports/m4_linsens.py --selftest
    PYTHONPATH=src python -P reports/m4_linsens.py --probe       s10 cams11: frozen rows vs m4-pred-v1, timing; writes nothing

Per (scene, camera set): history, zones, features and appearance scores exactly as reports/m4_pred.py job() on the GT front; then, for
every Lin variant (one open value changed, the rest frozen) and adjacency, only the Lin rows: Lin + additive (full, plain; frozen lam)
and Lin's own scoring (plain), on the min_score GRID. The 'frozen' variant must equal the m4-pred-v1 GT-front Lin rows (check 1).
Then F / R1 values and the contrasts against ours (em_bonus from reports/m4_pred_rows_m4-pred-v1.csv). Kept under reports/.
"""
import json, os, sys, time
from multiprocessing import Pool

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m4_pred as P  # noqa: E402
import m4_pred_analysis as A  # noqa: E402
from m4_completeness_analysis import SCENES, W  # noqa: E402
from cnt import ROOT, assoc, evaluate, lin, nodes  # noqa: E402
from cnt.runlog import Run, git, sha256_file  # noqa: E402

V = 'm4-linsens-v1'
PARTS = os.path.join(ROOT, 'runs', f'm4_linsens_parts_{V}')
OWN = ['reports/m4_linsens.py', 'reports/m4_linsens_spec_20261119.md', 'reports/m4_pred.py', 'reports/m4_completeness_analysis.py',
       'reports/m4_pred_analysis.py', 'reports/m4_pred_grid_m4-pred-v1.csv', 'reports/m4_pred_rows_m4-pred-v1.csv', 'reports/m4_pred_contrasts_m4-pred-v1.csv']
VALUES = {'dur_min_s': [0.0, 5.0, 10.0], 'disp_min': [0.0, 0.1, 0.2], 'pre_dist': [0.05, 0.1, 0.2, 0.3], 'kde_bw_s': [1.0, 5.0, 10.0, 20.0, 40.0],
          'var_unit_s': [1.0, 60.0], 'n_min': [2, 3, 5], 'rho': [0.0, 0.001, 0.023], 'eps': [0.5, -0.5]}
GRID, KEY = P.GRID, ['scene', 'camera_set', 'adjacency', 'param', 'value', 'setting', 'row', 'min_score']
P5 = ['dur_min_s', 'disp_min', 'pre_dist', 'kde_bw_s', 'var_unit_s']   # the axes of the original Lin tune grid (scripts/m4_tune_lin.py)


def read_part(path):
    """a part file back from csv: 'value' stays text and the frozen variant's empty value stays '' (not NaN)."""
    return pd.read_csv(path, dtype={'value': str}).fillna({'value': ''})


def check_tune_grid(grid):
    """check 1b: every variant whose whole config lies in the original Lin tune grid (n_min, rho, eps frozen) gives Lin's own-scoring rows
    equal to reports/m4_tune_lin_grid.csv / m4_tune_lin_edge.csv on the tune scenes and the shared thresholds."""
    m4 = P.y('m4.yaml')
    tg = pd.concat([pd.read_csv('reports/m4_tune_lin_grid.csv'), pd.read_csv('reports/m4_tune_lin_edge.csv')])
    tg = tg.assign(min_score=tg.min_score.round(4)).drop_duplicates(['scene', 'camera_set', 'adjacency', *P5, 'min_score'])
    own = grid[grid.row.isin(['lin_all', 'lin_gt']) & grid.param.isin(['frozen', *P5]) & grid.scene.isin(SCENES)]
    n, d = 0, 0.0
    for (cs, an, p, v), x in own.groupby(['camera_set', 'adjacency', 'param', 'value'], dropna=False):
        cfg = dict(m4['lin'][cs][an])
        if p != 'frozen':
            cfg[p] = float(v)
        y = tg[(tg.camera_set == cs) & (tg.adjacency == an) & tg.scene.isin(x.scene.unique())]
        for k in P5:
            y = y[np.isclose(y[k], cfg[k])]
        if not len(y):
            continue
        m = x.assign(min_score=x.min_score.round(4)).merge(y, on=['scene', 'min_score'], suffixes=('', '_t'))
        assert len(m) == len(y), (cs, an, p, v, len(m), len(y))
        d = max(d, float((m.idf1 - m.idf1_t).abs().max()), float((m.handoff_f1 - m.handoff_f1_t).abs().max()))
        n += len(m)
    assert n > 0 and d < 1e-12, (n, d)
    return n, d


def variants(lc):
    """frozen config -> [(param, value, config)]: 'frozen' first, then one value changed at a time (the frozen value not repeated)."""
    out = [('frozen', '', dict(lc))]
    for p, vals in VALUES.items():
        out += [(p, str(v), {**lc, p: v}) for v in vals if not np.isclose(v, lc[p])]
    return out


def job(arg):
    s, cs, probe = (*arg, False)[:3]
    part = os.path.join(PARTS, f'{s}_{cs}.csv')
    if not probe and os.path.exists(part):
        print(s, cs, 'part exists, reused', flush=True)
        return part
    sp, m3, m4 = P.y('splits.yaml'), P.y('m3_oracle.yaml'), P.y('m4.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    assert s in tune + ['s01'] and m4['version'] == 'm4-v5'
    hs = [h for h in tune if h != s]
    tr, pb, feat, ign = P.load('gt', s)
    H = [P.load('gt', h) for h in hs]
    hist, hf = [h[0] for h in H], [h[2] for h in H]
    gms = P.fit_nodes(hist)
    hn = [nodes.label(gms, h) for h in hist]
    hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    X = feat.loc[t.tracklet_id].to_numpy()
    fz, rows, t_start = P.frozen(m4, cs), [], time.time()
    g0, p0 = evaluate._prep(P.gt_boxes(s), cams, 1, 0), evaluate._prep(pb, cams, 1, 0)
    c0 = evaluate._idtp_counts(g0, p0, 0.5).rename('n').reset_index()
    own = pd.Series(tr.tracklet_id.values, tr.tracklet_id)
    n_eval = [0]

    def measure(pid):   # as reports/m4_pred.py job(): fast global IDF1, checked against the evaluator every 500th call
        c = c0.assign(id_p=c0.id_p.map(pid)).groupby(['id_g', 'id_p']).n.sum()
        gi, pi = {g: i for i, g in enumerate(c.index.get_level_values(0).unique())}, {p: i for i, p in enumerate(c.index.get_level_values(1).unique())}
        mat = np.zeros((len(gi), len(pi)))
        mat[[gi[g] for g, _ in c.index], [pi[p] for _, p in c.index]] = c.to_numpy()
        r, k = linear_sum_assignment(-mat)
        v = 2 * int(mat[r, k].sum()) / (len(g0) + len(p0))
        if n_eval[0] % 500 == 0:
            ref = evaluate.id_measures(P.gt_boxes(s), pb.assign(id=pb.id.map(pid)), cams=cams)['global']
            assert v == ref['idf1'], (v, ref)
        n_eval[0] += 1
        h = evaluate.handoff_prf(tr, pid, cams=cams)
        return {'idf1': v, 'handoff_f1': h['f1']}

    def ev(S, **key):
        last = None
        for thr in GRID:
            n = int((S >= thr).sum()) if thr > 0 else int((S > 0).sum())
            if last is None or n != last[0]:
                ids = assoc.link(t, S, thr)
                last = (n, {**measure(own.where(~tr.tracklet_id.isin(ids.index).values).fillna(ids.astype(str))), 'n_pairs': n})
            rows.append({'scene': s, 'camera_set': cs, **key, 'min_score': thr, **last[1]})

    A = {}
    for sn, st in m4['em_settings'].items():
        A[sn] = assoc.scores(t, None, cams, P.FPS, feat, 1.0, reentry=st['reentry'], overlap=st['overlap'])[1]
    for an, pairs in P.adjacency(cams, hist, m3).items():
        for p, v, lc in variants({**m4['lin_fixed'], **m4['lin'][cs][an]}):
            zones = lin.infer(hc, hf, P.FPS, lc, pairs)[0]
            G = assoc.gate(zones, t, P.FPS)
            g = assoc.gate({k: P.Scaled(z) for k, z in zones.items()}, t, P.FPS)
            k = {'adjacency': an, 'param': p, 'value': v, 'n_edges': len(zones)}
            for sn in m4['em_settings']:
                lam = fz[sn, f'lin_{an}_bonus'][0]
                ev(P.bonus(A[sn], g, lam), setting=sn, row=f'lin_{an}_bonus', h=lam, **k)
            ev((G > 0) * (X @ X.T + lc['eps'] * G), setting='plain', row=f'lin_{an}', h=0.0, **k)
    d = pd.DataFrame(rows)
    assert not d.duplicated(KEY).any()
    if probe:
        return d, round(time.time() - t_start)
    d.to_csv(part + '.tmp', index=False)
    os.replace(part + '.tmp', part)
    print(s, cs, 'done', len(d), 'rows, wall', round(time.time() - t_start), flush=True)
    return part


# ---------------------------------------------------------------- analysis (value rules and class rule of reports/m4_pred_analysis.py)
def analyse(grid):
    m4, out = P.y('m4.yaml'), []
    em = pd.read_csv('reports/m4_pred_rows_m4-pred-v1.csv').query("front == 'gt' and row == 'em_bonus'").set_index(['camera_set', 'setting', 'rule'])
    vals = {}
    for (cs, sn, row, an, p, v), g in grid.groupby(['camera_set', 'setting', 'row', 'adjacency', 'param', 'value'], sort=False, dropna=False):
        fz = P.frozen(m4, cs)
        f = fz[sn, row] if (sn, row) in fz else fz['plain', row]
        t, th = A.table(g, 'idf1'), A.table(g, 'handoff_f1')
        vals[cs, sn, row, an, p, v] = {r: A.values(t, th, f, row, r) for r in ('F', 'R1')}
    for (cs, sn, row, an, p, v), d in vals.items():
        base = vals[cs, sn, row, an, 'frozen', '']
        for rule in ('F', 'R1'):
            lv, l01, lh, lh01 = d[rule][:4]
            items = [('self', lv - base[rule][0], l01 - base[rule][1], lh - base[rule][2])]
            e = em.loc[(cs, sn, rule)]
            ev_, e01 = pd.Series({q: e[f'idf1_{q}'] for q in SCENES}), e['idf1_s01']
            kind = ('2_lin_' if row.endswith('_bonus') else 's_lin_') + an
            items.append((kind, ev_ - lv, e01 - l01, None))
            for c, ds, d01, dh in items:
                ds = ds[SCENES].astype(float)
                cls, below = A.read(ds)
                out.append({'camera_set': cs, 'setting': sn, 'row': row, 'adjacency': an, 'param': p, 'value': v, 'rule': rule, 'contrast': c,
                            'diff_tune': ds.mean(), 'wzl': W(ds), 'class': cls, 'below_margin': below, **{f'diff_{q}': ds[q] for q in SCENES},
                            'diff_s01': d01, 'lin_tune': lv[SCENES].mean(), 'lin_s01': l01,
                            'handoff_diff_tune': float(dh[SCENES].mean()) if dh is not None else np.nan})
    return pd.DataFrame(out)


def checks(grid, con):
    """checks 1-3 of the spec."""
    old = pd.read_csv('reports/m4_pred_grid_m4-pred-v1.csv')
    old = old[(old.front == 'gt') & old.row.str.startswith('lin')]
    fr = grid[grid.param == 'frozen']
    k = ['scene', 'camera_set', 'setting', 'row', 'min_score']
    m = fr.merge(old, on=k, suffixes=('', '_old'))
    assert len(m) == len(fr) == len(old), (len(m), len(fr), len(old))
    d = max(float((m[c] - m[c + '_old']).abs().max()) for c in ['idf1', 'handoff_f1', 'n_pairs', 'n_edges', 'h'])
    assert d < 1e-12, d
    e = grid[(grid.param == 'eps') & grid.row.str.endswith('_bonus')]
    e = e.merge(fr, on=['scene', 'camera_set', 'adjacency', 'setting', 'row', 'min_score'], suffixes=('', '_f'))
    assert len(e) and (e.idf1 == e.idf1_f).all() and (e.handoff_f1 == e.handoff_f1_f).all()
    pc = pd.read_csv('reports/m4_pred_contrasts_m4-pred-v1.csv')
    pc = pc[pc.front == 'gt'].set_index(['camera_set', 'setting', 'contrast', 'rule'])
    n = 0
    for _, r in con[(con.param == 'frozen') & (con.contrast != 'self')].iterrows():
        x = pc.loc[(r.camera_set, r.setting, r.contrast, r.rule)]
        assert all(abs(r[f'diff_{q}'] - x[f'diff_{q}']) < 1e-12 for q in SCENES + ['s01']), (r.camera_set, r.setting, r.contrast, r.rule)
        assert r['class'] == x['class'] and bool(r.below_margin) == bool(x.below_margin) and r.wzl == x.wzl
        n += 1
    return len(m), d, len(e), n


def selftest():
    lc = {'dur_min_s': 5.0, 'disp_min': 0.0, 'pre_dist': 0.2, 'kde_bw_s': 5.0, 'var_unit_s': 60.0, 'n_min': 3, 'rho': 0.001, 'eps': 0.5}
    vs = variants(lc)
    assert vs[0][0] == 'frozen' and len(vs) == 1 + sum(len(x) - 1 for x in VALUES.values())
    assert ('kde_bw_s', '5.0') not in [(p, v) for p, v, _ in vs] and ('rho', '0.023') in [(p, v) for p, v, _ in vs]
    assert all(sum(c[k] != lc[k] for k in lc) == 1 for p, _, c in vs[1:])
    # F and R1 through m4_pred_analysis on a toy table: two thresholds; every fold picks the better one on the other five scenes
    rows = pd.DataFrame([{'scene': s, 'h': 0.0, 'min_score': ms, 'idf1': (0.5 if ms == 0.5 else 0.4) + (0.2 if (s == 's10' and ms == 0.8) else 0),
                          'handoff_f1': 0.0} for s in SCENES + ['s01'] for ms in (0.5, 0.8)])
    t, th = A.table(rows, 'idf1'), A.table(rows, 'handoff_f1')
    F, R1 = A.values(t, th, (0.0, 0.8), 'lin_all', 'F'), A.values(t, th, (0.0, 0.8), 'lin_all', 'R1')
    assert abs(F[0]['s10'] - 0.6) < 1e-12 and abs(R1[0]['s10'] - 0.5) < 1e-12 and abs(R1[0]['s11'] - 0.5) < 1e-12 and abs(R1[1] - 0.5) < 1e-12
    # a part file through csv keeps the frozen variant's key ('frozen', '') and the numeric spellings
    import tempfile
    toy = pd.DataFrame({'param': ['frozen', 'n_min', 'rho'], 'value': ['', '2', '0.023'], 'x': [1, 2, 3]})
    with tempfile.TemporaryDirectory() as td:
        toy.to_csv(os.path.join(td, 'p.csv'), index=False)
        back = read_part(os.path.join(td, 'p.csv'))
    assert set(back.groupby(['param', 'value'], dropna=False).groups) == {('frozen', ''), ('n_min', '2'), ('rho', '0.023')}
    print('selftest ok')


def main():
    sp, gtc, m3, m4 = P.y('splits.yaml'), P.y('gt_clean.yaml'), P.y('m3_oracle.yaml'), P.y('m4.yaml')
    tune = [x.split('/')[1] for x in sp['scenes']['tune']]
    scenes = tune + ['s01']
    assert m4['version'] == 'm4-v5' and not set(scenes) & {'s14', 's17', 's19'} and tune == SCENES
    st = git('status', '--porcelain', '--', *OWN)
    assert not st, 'commit the spec and the runner first:\n' + st
    assert not git('diff', '--stat', '4a3f458', '--', 'src', 'scripts', 'configs'), 'src / scripts / configs differ from the frozen commit'
    selftest()
    os.makedirs(PARTS, exist_ok=True)
    tag, mark = os.path.join(PARTS, 'runner.json'), {'runner_sha256': sha256_file(os.path.abspath(__file__)), 'm4_pred_sha256': sha256_file(os.path.abspath(P.__file__))}
    if os.path.exists(tag):
        assert json.load(open(tag)) == mark, 'the parts were written by another version of this runner'
    json.dump(mark, open(tag, 'w'))
    procs = int(os.environ.get('CNT_PROCS', 3))
    conf = {'version': V, 'post_test': True, 'front': 'gt', 'tune': tune, 'dev': ['s01'], 'values': VALUES, 'min_score_grid': GRID,
            'processes': procs, **mark, 'parts': PARTS, 'splits': sp['version'], 'gt_clean': gtc['version'], 'oracle_procedure': m3['version'],
            'm4_version': m4['version']}
    with Run(f'm4_linsens_{V}', conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-posttest', stage='M4',
             gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        args = [(s, cs) for s in scenes for cs in sp['camera_sets']]
        with Pool(procs) as pool:
            res = [pool.apply_async(job, (a,)) for a in args]
            bad = []
            for a, r in zip(args, res):
                try:
                    r.get()
                except Exception as ex:   # noqa: BLE001
                    bad.append((*a, repr(ex)[:300]))
        assert not bad, f'{len(bad)} job(s) failed, their parts are missing; rename the run directory and rerun the same command: {bad}'
        grid = pd.concat([read_part(os.path.join(PARTS, f'{s}_{cs}.csv')) for s, cs in args], ignore_index=True)
        assert not grid.duplicated(KEY).any()
        con = analyse(grid)
        n1, d1, n2, n3 = checks(grid, con)
        print(f'check 1 passed: frozen Lin rows equal the m4-pred-v1 GT-front rows ({n1} rows, max diff {d1:.1e})')
        n1b, d1b = check_tune_grid(grid)
        print(f'check 1b passed: variants inside the original Lin tune grid equal its own-scoring rows ({n1b} items, max diff {d1b:.1e})')
        print(f'check 2 passed: eps variants leave the additive rows unchanged ({n2} rows)')
        print(f'check 3 passed: frozen contrasts equal m4_pred_contrasts (front gt) per scene, with class and note ({n3} items)')
        grid.to_csv(os.path.join(ROOT, 'reports', f'm4_linsens_grid_{V}.csv'), index=False, lineterminator='\n')
        con.to_csv(os.path.join(ROOT, 'reports', f'm4_linsens_contrasts_{V}.csv'), index=False, lineterminator='\n')
        run.metrics.update({'grid_rows': len(grid), 'contrast_rows': len(con)})
        print('rows', len(grid), 'contrasts', len(con))
        x = con[con.contrast.str.startswith('2_lin') & (con.param != 'eps')]   # eps does not enter the additive rows (check 2)
        for (cs, sn, an, rule), g in x.groupby(['camera_set', 'setting', 'adjacency', 'rule']):
            b = g[g.param == 'frozen'].iloc[0]
            ch = g[(g.param != 'frozen') & (g['class'] != b['class'])]
            print(f'{cs} {sn} 2_lin_{an} {rule}: frozen {b["class"]} ({b.diff_tune:+.4f}, {b.wzl}); same class in {len(g) - 1 - len(ch)} of {len(g) - 1} variants; '
                  'changed: ' + (', '.join(f'{r.param}={r.value} {r["class"]} ({r.diff_tune:+.4f})' for _, r in ch.iterrows()) or 'none'))


def probe():
    """s10 cams11: the frozen rows against m4-pred-v1 (pass / fail), row count and wall time; no variant value is printed, nothing written."""
    d, sec = job(('s10', 'cams11', True))
    old = pd.read_csv('reports/m4_pred_grid_m4-pred-v1.csv')
    old = old[(old.front == 'gt') & (old.scene == 's10') & (old.camera_set == 'cams11') & old.row.str.startswith('lin')]
    m = d[d.param == 'frozen'].merge(old, on=['scene', 'camera_set', 'setting', 'row', 'min_score'], suffixes=('', '_old'))
    ok = len(m) == len(old) and max(float((m[c] - m[c + '_old']).abs().max()) for c in ['idf1', 'handoff_f1', 'n_pairs', 'n_edges']) < 1e-12
    with __import__('tempfile').TemporaryDirectory() as td:   # the probe's rows through csv, as main() reads the parts
        d.to_csv(os.path.join(td, 'p.csv'), index=False)
        d = read_part(os.path.join(td, 'p.csv'))
    n1b, d1b = check_tune_grid(d)
    print('probe s10 cams11 | frozen rows equal m4-pred-v1:', 'PASS' if ok else 'FAIL', len(m), '| check 1b items', n1b, '| rows', len(d),
          '| variants', d.groupby('adjacency').value.size().to_dict(), '| wall s', sec)


if __name__ == '__main__':
    a = sys.argv[1:]
    selftest() if a == ['--selftest'] else probe() if a == ['--probe'] else main()
