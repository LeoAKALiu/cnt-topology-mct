"""m4-predz-v1: the zones x topology-data 2 x 2 of the cross on the predicted front (report 17.6 item 9); post-test, tune + dev only,
exploratory. Spec: reports/m4_predz_spec_20261118.md. Nothing of m4-v5, m4-pred-v1 or m4-predx-v1 changes; no test scene is read.

    PYTHONPATH=src python -P reports/m4_predz.py              all phases
    PYTHONPATH=src python -P reports/m4_predz.py --probe      before the commit: (i) GT front through the patch path, (ii) the mixed
                                                              zone fit and labelling only; pass / fail and timings, no metric

Cells (the evaluated scene is always on the predicted front): Z = front whose history endpoints the zones are fitted on, D = front of
the history tracklets the topologies (and features, identities, the Lin(gt) adjacency) come from. ZP-DP = m4-pred-v1 'pred' and
ZG-DG = m4-predx-v1 'cross' exist; this script runs ZG-DP and ZP-DG with reports/m4_pred.py job() (imported, not changed): its module
globals load and fit_nodes are patched inside the worker and restored afterwards.
Phase 0: the corner cells through the patch path on s10 cams11 (gate); phase 1: s16 cams16 corners, then the two new cells
-> reports/m4_predz_grid_m4-predz-v1.csv, reports/m4_predz_repro_m4-predz-v1.csv; phase 2: fit-only diagnostics per zone source
-> reports/m4_predz_diag_m4-predz-v1.csv, reports/m4_predz_edges_m4-predz-v1.csv.
The four corner jobs' rows -> reports/m4_predz_corners_m4-predz-v1.csv (the analysis compares them again). A finished job is kept as a
part file and reused by a rerun of the same runner on the same inputs; after a failed job rename runs/<day>_m4_predz_m4-predz-v1
(cnt.runlog never overwrites a run directory) and rerun the same command.
"""
import hashlib, json, os, shutil, sys, time
from multiprocessing import Pool

import numpy as np
import pandas as pd
import scipy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m4_pred as P  # noqa: E402  (puts scripts/ on the path)
import m4_pred_analysis as A  # noqa: E402
from cnt import ROOT, assoc, nodes  # noqa: E402
from cnt.runlog import Run, git, sha256_file  # noqa: E402

VERSION = 'm4-predz-v1'
PARTS = os.path.join(ROOT, 'runs', f'm4_predz_parts_{VERSION}')
R = lambda f: os.path.join(ROOT, 'reports', f)  # noqa: E731
OWN = P.OWN + ['reports/m4_predz.py', 'reports/m4_predz_spec_20261118.md', 'reports/m4_predz_analysis.py', 'reports/m4_completeness_analysis.py']
INPUTS = [f'reports/m4_pred_{k}_{P.VERSION}.csv' for k in ('grid', 'rows', 'frontend_files')] + \
         ['reports/m4_predx_grid_m4-predx-v1.csv', 'reports/m4_predx_rows_m4-predx-v1.csv', 'reports/m4_predx_history_m4-predx-v1.csv']
# cell -> (zone front, data front); the corners re-run through the patch path must equal the existing grids
CELLS = {'zg_dp': ('gt', 'pred'), 'zp_dg': ('pred', 'gt'), 'zg_dg': ('gt', 'gt'), 'zp_dp': ('pred', 'pred')}
CORNER = {'zg_dg': ('m4_predx_grid_m4-predx-v1.csv', 'cross'), 'zp_dp': (f'm4_pred_grid_{P.VERSION}.csv', 'pred')}
TOL = 1e-12


def write(df, path):
    df.to_csv(path + '.tmp', index=False)
    os.replace(path + '.tmp', path)


def patched(s, zf, df, ev='pred'):
    """context for job(): the evaluated scene s on front ev, history tracklets on df, zones fitted on the zf history (same scenes,
    same order as job). Returns the restore function."""
    ol, of = P.load, P.fit_nodes
    tune = [x.split('/')[1] for x in P.y('splits.yaml')['scenes']['tune']]
    hs = [h for h in tune if h != s]

    def fit_nodes(hist):
        assert len(hist) == len(hs)   # job passes its history in the order of hs (m4_pred.py:105-109)
        z = [ol(zf, h)[0] for h in hs]   # always reloaded by Z, so the Z = D corners run the branch the new cells use
        assert zf != df or all(a.equals(b) for a, b in zip(z, hist)), "the reloaded zone history differs from the job's history"
        return of(z)
    P.load = lambda front, q: ol(ev if q == s else df, q)
    P.fit_nodes = fit_nodes

    def restore():
        P.load, P.fit_nodes = ol, of
    return restore


# ---------------------------------------------------------------------------------------------------------------- phases 0 and 1
def cell_job(arg):
    """one (cell, scene, camera set) through m4_pred.job with the patched loader and zone fit."""
    cell, s, cs = arg
    zf, df = CELLS[cell]
    part = os.path.join(PARTS, f'{cell}_{s}_{cs}.csv')
    if os.path.exists(part):
        print(cell, s, cs, 'part exists, reused', flush=True)
        return part
    t0, restore = time.time(), patched(s, zf, df)
    try:
        rows, clock = P.job((cell, s, cs, True))   # probe=True: rows returned, nothing written by m4_pred
    finally:
        restore()
    g = pd.DataFrame(rows)
    assert len(g) == P.N_ROWS and not g.duplicated(P.KEY).any() and (g.front == cell).all(), len(g)
    write(g, part)
    print(cell, s, cs, 'done', len(g), clock, 'wall', round(time.time() - t0), flush=True)
    return part


def compare(g, ref):
    """every column but front of the rows of g equal ref (same scene, camera set, setting, row, h, min_score); -> (rows, max diff)."""
    k = [c for c in P.KEY if c != 'front']
    a = g.drop(columns='front').sort_values(k).reset_index(drop=True)
    b = ref.drop(columns='front').sort_values(k).reset_index(drop=True)[a.columns]
    assert len(a) == len(b) and (a[k].astype(str).values == b[k].astype(str).values).all(), 'corner rows do not line up'
    num = [c for c in a.columns if c not in k and pd.api.types.is_numeric_dtype(a[c])]
    oth = [c for c in a.columns if c not in k and c not in num]
    assert all(a[c].fillna('').astype(str).equals(b[c].fillna('').astype(str)) for c in oth), oth
    na = a[num].isna().values == b[num].isna().values
    assert na.all(), 'missing values differ'
    d = float(np.nanmax(np.abs(a[num].to_numpy(float) - b[num].to_numpy(float))))
    return len(a), d


def corner_check(cells_scenes):
    out = []
    for cell, s, cs in cells_scenes:
        f, front = CORNER[cell]
        ref = pd.read_csv(R(f))
        ref = ref[(ref.front == front) & (ref.scene == s) & (ref.camera_set == cs)]
        n, d = compare(pd.read_csv(os.path.join(PARTS, f'{cell}_{s}_{cs}.csv')), ref)
        assert d < TOL, ('corner reproduction failed', cell, s, cs, d)
        out.append({'cell': cell, 'scene': s, 'camera_set': cs, 'reference': f, 'rows': n, 'max_abs_diff': d})
        print('corner', cell, s, cs, 'equals', f, n, 'rows, max diff', d, flush=True)
    return out


# ---------------------------------------------------------------------------------------------------------------- phase 2
def is_self(e):
    return e[0].split('#')[0] == e[1].split('#')[0]


def diag_job(arg):
    """fit-only diagnostics for one zone source, scene and camera set: both data sources, both settings, EM and oracle topologies
    (the fit part of m4_pred.job, the same imported functions; no association, no IDF1)."""
    zf, s, cs = arg
    part = os.path.join(PARTS, f'diag_{zf}_{s}_{cs}.json')
    if os.path.exists(part):
        print('diag', zf, s, cs, 'part exists, reused', flush=True)
        return part
    t0 = time.time()
    sp, m3, m4 = P.y('splits.yaml'), P.y('m3_oracle.yaml'), P.y('m4.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    assert s in tune + ['s01'] and m4['version'] == 'm4-v5'
    hs = [h for h in tune if h != s]
    tr, pb, feat, ign = P.load('pred', s)
    gms = P.fit_nodes([P.load(zf, h)[0] for h in hs])
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    lab = hashlib.sha256(t[['tracklet_id', 'n_start', 'n_end']].to_csv(index=False).encode()).hexdigest()
    cam = t.cam.to_numpy()
    same = cam[:, None] == cam[None, :]
    w, rows, edges, adj = (m3['w_p'], m3['w_t']), [], [], {}
    for df in ('gt', 'pred'):
        H = [P.load(df, h) for h in hs]
        hist, hf = [h[0] for h in H], [h[2] for h in H]
        hn = [nodes.label(gms, h) for h in hist]
        adj[df] = sorted(map(tuple, P.adjacency(cams, hist, m3)['gt']))
        for sn, st in m4['em_settings'].items():
            cfg, r, o = {**m3, **st}, st['reentry'], st['overlap']
            e = m4['em'][cs][sn]
            tp_em, ids = P.em_fit([h.assign(gid=-1) for h in hn], hf, cams, {**cfg, **P.options(e)}, e['s0'], e['s0'], e['n_iter'], e['lam'])[-1]
            pur = [P.purity(i, h.set_index('tracklet_id').gid) for i, h in zip(ids, hn)]
            tps = {'em': tp_em, 'oracle': assoc.fit(P.topo(hn, cams, nodes=True, self_loops=r, overlap=o)['pairs'], cfg)}
            A01 = assoc.scores(t, None, cams, P.FPS, feat, 1.0, reentry=r, overlap=o)[1] > 0
            for name, tp in tps.items():
                G = assoc.gate(tp, t, P.FPS, w) > 0
                n_tr = sum(len(v.dt) for v in tp.values())
                rows.append({'zone': zf, 'data': df, 'scene': s, 'camera_set': cs, 'setting': sn, 'topology': name, 'n_edges': len(tp),
                             'n_self': sum(map(is_self, tp)), 'n_self_same_node': sum(a == b for a, b in tp),
                             'self_transition_share': sum(len(v.dt) for k, v in tp.items() if is_self(k)) / n_tr if n_tr else 0.0,
                             'cand_same': int((A01 & G & same).sum()), 'cand_cross': int((A01 & G & ~same).sum()),
                             'a01_same': int((A01 & same).sum()), 'a01_cross': int((A01 & ~same).sum()),
                             'em_purity_p': float(np.mean([q['precision'] for q in pur])) if name == 'em' else np.nan,
                             'em_purity_r': float(np.mean([q['recall'] for q in pur])) if name == 'em' else np.nan})
                edges += [{'zone': zf, 'data': df, 'scene': s, 'camera_set': cs, 'setting': sn, 'topology': name, 'src': a, 'dst': b,
                           'n': len(v.dt), 'p': v.p, 'self': is_self((a, b))} for (a, b), v in tp.items()]
    out = {'zone': zf, 'scene': s, 'camera_set': cs, 'label_sha256': lab, 'k': {c: int(g.n_components) for c, g in sorted(gms.items())},
           'adj_gt': [list(x) for x in adj['gt']], 'adj_pred': [list(x) for x in adj['pred']], 'rows': rows, 'edges': edges}
    json.dump(out, open(part + '.tmp', 'w'))
    os.replace(part + '.tmp', part)
    print('diag', zf, s, cs, 'done', len(rows), 'rows', len(edges), 'edges, wall', round(time.time() - t0), flush=True)
    return part


# ---------------------------------------------------------------------------------------------------------------- driver
def guards():
    st = git('status', '--porcelain', '--', *OWN, *INPUTS)
    assert not st, 'commit the spec, the runner and the analysis first; the inputs must equal their commit:\n' + st
    assert not git('diff', '--stat', '4a3f458', '--', 'src', 'scripts', 'configs'), 'src / scripts / configs differ from the frozen commit'
    fl = pd.read_csv(R(f'm4_pred_frontend_files_{P.VERSION}.csv'))
    bad = [f for f, h in zip(fl.file, fl.sha256) if sha256_file(os.path.join(ROOT, f)) != h]
    assert not bad, f'front-end files changed since m4-pred-v1: {bad[:5]}'
    return len(fl)


def ok(r, a):
    """a failed job does not stop the others; its part is missing and the run stops after the pool."""
    try:
        r.get()
        return True
    except Exception as ex:   # noqa: BLE001
        print('job failed:', a, repr(ex)[:500], flush=True)
        return False


def pool_run(fn, args, procs):
    with Pool(procs) as pool:
        res = [pool.apply_async(fn, (a,)) for a in args]
        bad = [a for a, r in zip(args, res) if not ok(r, a)]
    assert not bad, (f'{len(bad)} job(s) failed (their parts are missing); rename runs/<day>_m4_predz_{VERSION} (cnt.runlog never '
                     f'overwrites) and rerun the same command, finished parts are reused: {bad}')


def main():
    sp, gtc, m3, m4 = P.y('splits.yaml'), P.y('gt_clean.yaml'), P.y('m3_oracle.yaml'), P.y('m4.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    scenes, css = tune + ['s01'], list(sp['camera_sets'])
    assert m4['version'] == 'm4-v5' and not set(scenes) & {'s14', 's17', 's19'}
    n_files = guards()
    os.makedirs(PARTS, exist_ok=True)
    mark = {'runner_sha256': sha256_file(os.path.abspath(__file__)), 'm4_pred_sha256': sha256_file(os.path.abspath(P.__file__)),
            'pred_analysis_sha256': sha256_file(os.path.abspath(A.__file__)), 'frontend_sha256': sha256_file(os.path.abspath(P.F.__file__)),
            **{f'input_{os.path.basename(f)}': sha256_file(os.path.join(ROOT, f)) for f in INPUTS}}
    tag = os.path.join(PARTS, 'runner.json')
    if os.path.exists(tag):
        assert json.load(open(tag)) == mark, 'the parts were written by another version of these scripts or on other inputs'
    json.dump(mark, open(tag, 'w'))
    procs = int(os.environ.get('CNT_PROCS', 6))
    procs2 = min(procs, 4)
    import sklearn
    conf = {'version': VERSION, 'post_test': True, 'cells': {k: list(v) for k, v in CELLS.items()}, 'tune': tune, 'dev': ['s01'],
            'processes': procs, 'processes_phase2': procs2,
            'threads': {k: os.environ.get(k) for k in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS')},
            'packages': {'python': sys.version.split()[0], 'numpy': np.__version__, 'scipy': scipy.__version__, 'pandas': pd.__version__,
                         'sklearn': sklearn.__version__}, **mark,
            'frontend_files_checked': n_files, 'parts': PARTS, 'splits': sp['version'], 'gt_clean': gtc['version'],
            'oracle_procedure': m3['version'], 'm4_version': m4['version'], 'pred_version': P.VERSION}
    with Run(f'm4_predz_{VERSION}', conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-posttest', stage='M4',
             gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        gate = [('zg_dg', 's10', 'cams11'), ('zp_dp', 's10', 'cams11')]
        pool_run(cell_job, gate, 2)                      # phase 0: the gate
        rep = corner_check(gate)
        big = lambda a: (a[2] != 'cams16', a[1] != 's01')  # noqa: E731  (long jobs first; s01 has six history scenes)
        corners = [('zg_dg', 's16', 'cams16'), ('zp_dp', 's16', 'cams16')]
        new = [a for c in ('zg_dp', 'zp_dg') for a in sorted([(c, s, cs) for s in scenes for cs in css], key=big)]
        pool_run(cell_job, corners + new, procs)       # phase 1
        rep += corner_check(corners)
        write(pd.DataFrame(rep), R(f'm4_predz_repro_{VERSION}.csv'))
        zc = pd.concat([pd.read_csv(os.path.join(PARTS, f'{c}_{s}_{cs}.csv')).assign(cell=c) for c, s, cs in gate + corners], ignore_index=True)
        assert len(zc) == 4 * P.N_ROWS
        write(zc, R(f'm4_predz_corners_{VERSION}.csv'))
        gz = pd.concat([pd.read_csv(os.path.join(PARTS, f'{c}_{s}_{cs}.csv')) for c, s, cs in new], ignore_index=True)
        assert len(gz) == len(new) * P.N_ROWS
        write(gz, R(f'm4_predz_grid_{VERSION}.csv'))
        dargs = sorted([(z, s, cs) for z in ('gt', 'pred') for s in scenes for cs in css], key=lambda a: (a[2] != 'cams16', a[1] != 's01'))
        pool_run(diag_job, dargs, procs2)               # phase 2
        dj = [json.load(open(os.path.join(PARTS, f'diag_{z}_{s}_{cs}.json'))) for z, s, cs in dargs]
        diag = pd.DataFrame([{**r, 'label_sha256': d['label_sha256'], 'k_total': sum(d['k'].values()), 'k': json.dumps(d['k']),
                              'n_adj_gt': len(d['adj_gt']), 'n_adj_pred': len(d['adj_pred']),
                              'n_adj_both': len(set(map(tuple, d['adj_gt'])) & set(map(tuple, d['adj_pred'])))} for d in dj for r in d['rows']])
        write(diag, R(f'm4_predz_diag_{VERSION}.csv'))
        write(pd.DataFrame([e for d in dj for e in d['edges']]), R(f'm4_predz_edges_{VERSION}.csv'))
        run.metrics.update({'grid_rows': len(gz), 'corner_checks': len(rep), 'diag_rows': len(diag)})
        print('grid rows', len(gz), '| corner checks', len(rep), '| diagnostic rows', len(diag))


def probe():
    """before the commit (spec): (i) GT front through the patch path, s10 cams11, against the m4-pred-v1 GT rows; (ii) the mixed zone
    fit and labelling only (no association, no identity, no component count printed). Pass / fail and timings; nothing kept."""
    t0 = time.time()
    restore = patched('s10', 'gt', 'gt', ev='gt')
    try:
        rows, clock = P.job(('gt', 's10', 'cams11', True))
    finally:
        restore()
    ref = pd.read_csv(R(f'm4_pred_grid_{P.VERSION}.csv'))
    n, d = compare(pd.DataFrame(rows), ref[(ref.front == 'gt') & (ref.scene == 's10') & (ref.camera_set == 'cams11')])
    assert d < TOL, d
    print('probe (i) passed:', n, 'rows equal the GT-front grid; wall', round(time.time() - t0), clock, flush=True)
    t0 = time.time()
    tune = [x.split('/')[1] for x in P.y('splits.yaml')['scenes']['tune']]
    hs = [h for h in tune if h != 's10']
    # endpoints only: the predicted tracklets are read from tracklets.csv, not through P.load (which joins the identity map)
    ep = lambda front, q: P.load_ep(q)[0] if front == 'gt' else pd.read_csv(os.path.join(P.F.out_dir(q), 'tracklets.csv'))  # noqa: E731
    for zf, df in (('gt', 'pred'), ('pred', 'gt')):
        gms = P.fit_nodes([ep(zf, h) for h in hs])
        hn = [nodes.label(gms, ep(df, h)) for h in hs]
        t = nodes.label(gms, ep('pred', 's10'))
        assert all({'n_start', 'n_end'} <= set(x.columns) and x.n_start.notna().all() and x.n_end.notna().all() for x in hn + [t])
    print('probe (ii) passed: mixed zone fit and labelling run; wall', round(time.time() - t0), flush=True)


def selftest():
    assert is_self(('c01#0', 'c01#2')) and is_self(('c01#1', 'c01#1')) and not is_self(('c01#0', 'c10#0'))
    g = pd.DataFrame({'front': ['a', 'a'], 'scene': ['s', 's'], 'camera_set': ['c', 'c'], 'setting': ['x', 'x'], 'row': ['r', 'r'],
                      'h': [0.0, 0.0], 'min_score': [0.1, 0.2], 'idf1': [0.5, np.nan], 'tag': ['u', 'v']})
    assert compare(g, g.assign(front='b').iloc[::-1]) == (2, 0.0)
    try:
        compare(g, g.assign(idf1=[0.5, 0.1]))
        raise AssertionError('compare missed a NaN mismatch')
    except AssertionError as ex:
        assert 'missing values differ' in str(ex), ex
    ol, of = P.load, P.fit_nodes
    restore = patched('s10', 'gt', 'pred')
    assert P.load is not ol and P.fit_nodes is not of
    restore()
    assert P.load is ol and P.fit_nodes is of
    print('selftest ok')


if __name__ == '__main__':
    {'--probe': probe, '--selftest': selftest}.get(sys.argv[1] if len(sys.argv) > 1 else '', main)()
