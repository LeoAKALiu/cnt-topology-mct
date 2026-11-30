"""m4-predx-v1: the first two follow-ups of report section 16 (PLAN_next_20261116.md section 5 item 10 (b)); post-test, tune + dev
only, exploratory. Spec: reports/m4_predx_spec_20261117.md. Nothing of m4-v5 or m4-pred-v1 changes; no test scene is read.

    PYTHONPATH=src python -P reports/m4_predx.py              both phases
    PYTHONPATH=src python -P reports/m4_predx.py --probe      before the commit: GT front, s10 cams11, rule F only; assertions and timings
    PYTHONPATH=src python -P reports/m4_predx.py --selftest

Phase 1, the cross (mode 'cross'): the grid of reports/m4_pred.py, by its own job() (imported, not changed), with the history of the
GT front (zones and every topology fitted on the GT tracklets of the history scenes, as in the GT-front job) and the evaluated scene
on the predicted front. -> reports/m4_predx_grid_m4-predx-v1.csv
Phase 2, the decomposition, for the modes gt and pred (grid of m4-pred-v1) and cross (phase 1): every row of the spec at the values
the three value rules use (F frozen; R1 / R2 the pick of the fold that holds the scene out, s01 the pick over the six tune scenes;
picks by reports/m4_pred_analysis.py). Per point the links of the association are kept and IDF1 is recomputed with all links (must
equal the grid), with the same-camera links only, with the cross-camera links only and with every GT box counted at most once per
predicted id; the links are counted by mapped identity. -> reports/m4_predx_decomp_m4-predx-v1.csv, links in data/derived/predx_<v>/.
Kept under reports/ (src/, scripts/, configs/ as frozen at 4a3f458).
"""
import json, os, shutil, sys, time
from multiprocessing import Pool

import numpy as np
import pandas as pd
import scipy
from scipy.optimize import linear_sum_assignment
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m4_pred as P  # noqa: E402  (puts scripts/ on the path)
import m4_pred_analysis as A  # noqa: E402
from cnt import ROOT, assoc, cho, evaluate, lin, nodes  # noqa: E402
from cnt.runlog import Run, git, sha256_file  # noqa: E402

VERSION = 'm4-predx-v1'
MODES = ['gt', 'pred', 'cross']
PARTS = os.path.join(ROOT, 'runs', f'm4_predx_parts_{VERSION}')
LINKS = os.path.join(ROOT, 'data', 'derived', f'predx_{VERSION}')
R = lambda f: os.path.join(ROOT, 'reports', f)  # noqa: E731
OWN = P.OWN + ['reports/m4_predx.py', 'reports/m4_predx_spec_20261117.md', 'reports/m4_predx_analysis.py']
V1_OUT = [f'reports/m4_pred_{k}_{P.VERSION}.csv' for k in ('grid', 'rows', 'frontend_files')]   # the m4-pred-v1 outputs read here
METRICS = ['idf1', 'idf1_same', 'idf1_cross', 'idf1_dedup', 'n_ids', 'n_links', 'n_same', 'n_cross', 'same_ok', 'same_wrong',
           'same_unknown', 'cross_ok', 'cross_wrong', 'cross_unknown', 'n_detour', 'link_key']


def load(mode, s, evaluated):
    """the evaluated scene is on the predicted front in modes pred and cross; history scenes are on the GT front in modes gt and cross."""
    return P.load('pred' if mode == 'pred' or (mode == 'cross' and evaluated) else 'gt', s)


def write(df, path):
    df.to_csv(path + '.tmp', index=False)
    os.replace(path + '.tmp', path)


# ---------------------------------------------------------------------------------------------------------------- phase 1
def cross_job(arg):
    """one (scene, camera set) of the cross: m4_pred.job with its loader swapped (the evaluated scene is loaded first, by its name)."""
    s, cs = arg
    part = os.path.join(PARTS, f'cross_{s}_{cs}.csv')
    if os.path.exists(part):
        print('cross', s, cs, 'part exists, reused', flush=True)
        return part
    orig, t0 = P.load, time.time()
    P.load = lambda front, q: orig('pred' if q == s else 'gt', q)   # job() calls load(front, scene) and load(front, h) for the history
    try:
        rows, clock = P.job(('cross', s, cs, True))   # probe=True: rows returned, nothing written by m4_pred
    finally:
        P.load = orig
    g = pd.DataFrame(rows)
    assert len(g) == P.N_ROWS and not g.duplicated(P.KEY).any() and (g.front == 'cross').all(), len(g)
    write(g, part)
    print('cross', s, cs, 'done', len(g), clock, 'wall', round(time.time() - t0), flush=True)
    return part


# ---------------------------------------------------------------------------------------------------------------- phase 2
def setup(mode, s, cs):
    """zones, topologies and score ingredients of one (mode, scene, camera set), copied from m4_pred.job (the equality of every
    all-links IDF1 with the grid is asserted, so a difference in this copy stops the run)."""
    sp, m3, m4 = P.y('splits.yaml'), P.y('m3_oracle.yaml'), P.y('m4.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    assert s in tune + ['s01'] and m4['version'] == 'm4-v5'
    tr, pb, feat, ign = load(mode, s, True)
    H = [load(mode, h, False) for h in tune if h != s]
    hist, hf = [h[0] for h in H], [h[2] for h in H]
    gms = P.fit_nodes(hist)
    hn = [nodes.label(gms, h) for h in hist]
    hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    X = feat.loc[t.tracklet_id].to_numpy()
    w, opp, sets = (m3['w_p'], m3['w_t']), {}, {}
    for name, cc in [('cho', {}), ('chow', m4['cho_wide'])]:
        zones = cho.infer(hc, hf, P.FPS, {**m4['cho_fixed'], **m4['cho'][cs], **cc})[1]
        G = assoc.gate(zones, t, P.FPS)
        opp[name] = (G, (G > 0) * cho.sim(X))
    for an, pairs in P.adjacency(cams, hist, m3).items():
        lc = {**m4['lin_fixed'], **m4['lin'][cs][an]}
        zones = lin.infer(hc, hf, P.FPS, lc, pairs)[0]
        G = assoc.gate(zones, t, P.FPS)
        opp[f'lin_{an}'] = (assoc.gate({k: P.Scaled(v) for k, v in zones.items()}, t, P.FPS), (G > 0) * (X @ X.T + lc['eps'] * G))
    for sn, st in m4['em_settings'].items():
        cfg, r, o = {**m3, **st}, st['reentry'], st['overlap']
        A01 = assoc.scores(t, None, cams, P.FPS, feat, 1.0, reentry=r, overlap=o)[1]
        e = m4['em'][cs][sn]
        tp_em = P.em_fit([h.assign(gid=-1) for h in hn], hf, cams, {**cfg, **P.options(e)}, e['s0'], e['s0'], e['n_iter'], e['lam'])[-1][0]
        tps = {'oracle': assoc.fit(P.topo(hn, cams, nodes=True, self_loops=r, overlap=o)['pairs'], cfg), 'em': tp_em}
        sets[sn] = (A01, tps)
    g0, p0 = evaluate._prep(P.gt_boxes(s), cams, 1, 0), evaluate._prep(pb, cams, 1, 0)
    return {'t': t, 'tr': tr, 'feat': feat, 'cams': cams, 'w': w, 'opp': opp, 'sets': sets, 'g0': g0, 'p0': p0}


def score(c, sn, row, h):
    """the score matrix of one grid row at h (alpha / lam), as m4_pred.job builds it."""
    A01, tps = c['sets'][sn]
    if row == 'a01':
        return A01
    if row in ('em_gate', 'oracle_gate'):
        return assoc.scores(c['t'], tps[row[:-5]], c['cams'], P.FPS, c['feat'], h, c['w'])[1]
    if row in ('em_bonus', 'oracle_bonus'):
        return P.bonus(A01, assoc.gate(tps[row[:-6]], c['t'], P.FPS, c['w']), h)
    if row.endswith('_bonus'):
        return P.bonus(A01, c['opp'][row[:-6]][0], h)
    assert sn == 'plain' and row in P.OPP, row
    return c['opp'][row][1]


def links(S, thr):
    """the pairs assoc.link joins: Hungarian on S with the pairs below thr removed, the matched pairs with a positive score."""
    S = np.where(S >= thr, S, 0)
    r, k = linear_sum_assignment(-S)
    keep = S[r, k] > 0
    return r[keep], k[keep]


def ids(t, own, r, k):
    """predicted id of every tracklet from the links (connected components; tracklets outside the camera set keep their own id)."""
    n = len(t)
    lab = connected_components(coo_matrix((np.ones(len(r)), (r, k)), shape=(n, n)), directed=False)[1]
    pid = own.copy()
    pid[t.tracklet_id.to_numpy()] = [f'#{x}' for x in lab]
    return pid


class Scorer:
    """global IDF1 exactly as evaluate.id_measures(...)['global'] (box matches computed once), with and without counting a GT box more
    than once per predicted id."""

    def __init__(self, g0, p0):
        cb = evaluate._idtp_counts(g0.assign(id=np.arange(len(g0))), p0, 0.5).rename('n').reset_index()   # one row per (GT box, tracklet)
        self.box, self.tid, self.n = cb.id_g.to_numpy(), cb.id_p, cb.n.to_numpy()
        self.gid, self.den = g0.id.to_numpy()[self.box], len(g0) + len(p0)

    def __call__(self, pid, dedup=False):
        q = pd.DataFrame({'b': self.box, 'g': self.gid, 'p': self.tid.map(pid).to_numpy(), 'n': self.n})
        if dedup:
            q = q.drop_duplicates(['b', 'p']).assign(n=1)
        c = q.groupby(['g', 'p']).n.sum()
        gi, pi = pd.factorize(c.index.get_level_values(0))[0], pd.factorize(c.index.get_level_values(1))[0]
        mat = np.zeros((gi.max() + 1, pi.max() + 1))
        mat[gi, pi] = c.to_numpy()
        r, k = linear_sum_assignment(-mat)
        return 2 * int(mat[r, k].sum()) / self.den


def measure(c, sc, own, r, k):
    t, gv = c['t'], c['t'].gid.to_numpy()
    same = t.cam.to_numpy()[r] == t.cam.to_numpy()[k]
    pid, pc = ids(t, own, r, k), ids(t, own, r[~same], k[~same])
    unknown = (gv[r] < 0) | (gv[k] < 0)   # negative = no mapped identity (predicted front; unique per tracklet)
    ok = (gv[r] == gv[k]) & ~unknown
    sz = pd.DataFrame({'c': t.cam.to_numpy(), 'l': pc[t.tracklet_id].to_numpy()}).groupby(['l', 'c']).size()
    out = {'idf1': sc(pid), 'idf1_same': sc(ids(t, own, r[same], k[same])), 'idf1_cross': sc(pc),
           'n_detour': int((sz * (sz - 1) // 2).sum()),   # same-camera tracklet pairs joined only through another camera (cross links only)
           'idf1_dedup': sc(pid, True), 'n_ids': int(pid[t.tracklet_id].nunique()), 'n_links': len(r), 'n_same': int(same.sum()),
           'n_cross': int((~same).sum())}
    for name, m in [('same', same), ('cross', ~same)]:
        out.update({f'{name}_ok': int((m & ok).sum()), f'{name}_wrong': int((m & ~ok & ~unknown).sum()), f'{name}_unknown': int((m & unknown).sum())})
    return out


def decomp_job(arg):
    """all points of one (mode, scene, camera set): metrics, links kept; asserts IDF1 and n_ids against the grid at every point."""
    mode, s, cs, pts = arg
    part = os.path.join(PARTS, f'decomp_{mode}_{s}_{cs}.csv')
    if os.path.exists(part):
        old, kk = pd.read_csv(part), ['setting', 'label', 'rule', 'row']
        a, b = old[kk + ['h', 'min_score']].sort_values(kk).reset_index(drop=True), pts[kk + ['h', 'min_score']].sort_values(kk).reset_index(drop=True)
        assert len(a) == len(b) and (a[kk].astype(str).values == b[kk].astype(str).values).all() and \
            np.allclose(a[['h', 'min_score']], b[['h', 'min_score']], rtol=0, atol=1e-9), ('stale part', part)
        print('decomp', mode, s, cs, 'part exists, reused', flush=True)
        return part
    t0 = time.time()
    c = setup(mode, s, cs)
    t1 = time.time()
    sc, tr = Scorer(c['g0'], c['p0']), c['tr']
    own = pd.Series(tr.tracklet_id.astype(str).values, tr.tracklet_id)
    res, keep = {}, {'tracklet_id': c['t'].tracklet_id.to_numpy().astype(str), 'cam': c['t'].cam.to_numpy().astype(str), 'gid': c['t'].gid.to_numpy()}
    key = ['setting', 'row', 'h', 'min_score']
    for (sn, row, h), grp in pts.groupby(['setting', 'row', 'h'], sort=True):
        if sn == 'none':   # a00 / ceil: no links
            for ms in grp.min_score.unique():
                pid = own if row == 'a00' else pd.Series(tr.gid.astype(str).values, tr.tracklet_id)
                res[sn, row, h, ms] = {'idf1': sc(pid), 'idf1_dedup': sc(pid, True), 'n_ids': int(pid[c['t'].tracklet_id].nunique())}
            continue
        S = score(c, sn, row, h)
        for ms in sorted(grp.min_score.unique()):
            r, k = links(S, ms)
            n = len(res)
            res[sn, row, h, ms] = {**measure(c, sc, own, r, k), 'link_key': n}   # link_key: the point's arrays in the npz
            keep[f'{n}_rk'] = np.stack([r, k]).astype(np.int32)
            keep[f'{n}_key'] = np.array([sn, row, repr(float(h)), repr(float(ms))])
    out = pts.copy()
    for col in METRICS:
        out[col] = [res[tuple(x)].get(col, np.nan) for x in pts[key].itertuples(index=False)]
    bad = (out.idf1 - out.grid_idf1).abs().max()
    assert bad < 1e-12 and (out.n_ids == out.grid_n_ids).all(), ('decomposition differs from the grid', mode, s, cs, bad)
    assert (out.n_links.isna() | (out.n_links == out.grid_n_tracklets - out.grid_n_ids)).all()
    os.makedirs(LINKS, exist_ok=True)
    np.savez_compressed(os.path.join(LINKS, f'links_{mode}_{s}_{cs}.npz'), **keep)
    write(out, part)
    print('decomp', mode, s, cs, 'done', len(out), 'points', len(res), 'setup', round(t1 - t0), 'wall', round(time.time() - t0), flush=True)
    return part


def points(g, m4):
    """the decomposition points (spec): one line per (mode, scene, camera set, setting, label, rule) with its grid row, h, min_score and
    the grid's IDF1 / n_ids / n_tracklets there."""
    out = []
    for (mode, cs), gg in g.groupby(['front', 'camera_set']):
        x0 = gg.assign(h=gg.h.round(4), min_score=gg.min_score.round(4))
        for (sn, lab), fz in P.frozen(m4, cs).items():
            row = A.GRID_ROW.get(lab, lab)
            x = x0[(x0.setting == sn) & (x0.row == row)]
            t, th = A.table(x, 'idf1'), A.table(x, 'handoff_f1')
            for rule in ['F', 'R1', 'R2']:
                if rule == 'R2' and lab not in A.CORE:
                    continue
                *_, std, pk = A.values(t, th, fz, lab, rule)
                out += [{'mode': mode, 'scene': s, 'camera_set': cs, 'setting': sn, 'label': lab, 'rule': rule, 'row': row,
                         'h': pk.get(s, std)[0], 'min_score': pk.get(s, std)[1]} for s in A.ALL]
        out += [{'mode': mode, 'scene': s, 'camera_set': cs, 'setting': 'none', 'label': lab, 'rule': 'F', 'row': lab, 'h': 0.0, 'min_score': -1.0}
                for s in A.ALL for lab in ('a00', 'ceil')]
    p = pd.DataFrame(out)
    # back to the exact grid values (the picks are rounded to 4 decimals) and the grid's numbers at each point
    gx = g.assign(hr=g.h.round(4), mr=g.min_score.round(4)).rename(columns={'front': 'mode', 'idf1': 'grid_idf1', 'n_ids': 'grid_n_ids',
                                                                            'n_tracklets': 'grid_n_tracklets'})
    p = p.rename(columns={'h': 'hr', 'min_score': 'mr'}).merge(
        gx[['mode', 'scene', 'camera_set', 'setting', 'row', 'hr', 'mr', 'h', 'min_score', 'grid_idf1', 'grid_n_ids', 'grid_n_tracklets']],
        on=['mode', 'scene', 'camera_set', 'setting', 'row', 'hr', 'mr'], how='left', validate='many_to_one').drop(columns=['hr', 'mr'])
    assert p.h.notna().all() and not p.duplicated(['mode', 'scene', 'camera_set', 'setting', 'label', 'rule']).any()
    return p


# ---------------------------------------------------------------------------------------------------------------- driver
def guards():
    st = git('status', '--porcelain', '--', *OWN, *V1_OUT)
    assert not st, 'commit the spec, the runner and the analysis first; the m4-pred-v1 outputs must equal their commit:\n' + st
    assert not git('diff', '--stat', '4a3f458', '--', 'src', 'scripts', 'configs'), 'src / scripts / configs differ from the frozen commit'
    fl = pd.read_csv(R(f'm4_pred_frontend_files_{P.VERSION}.csv'))
    bad = [f for f, h in zip(fl.file, fl.sha256) if sha256_file(os.path.join(ROOT, f)) != h]
    assert not bad, f'front-end files changed since m4-pred-v1: {bad[:5]}'
    return len(fl)


def main():
    sp, gtc, m3, m4 = P.y('splits.yaml'), P.y('gt_clean.yaml'), P.y('m3_oracle.yaml'), P.y('m4.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    scenes, css = tune + ['s01'], list(sp['camera_sets'])
    assert m4['version'] == 'm4-v5' and not set(scenes) & {'s14', 's17', 's19'}
    n_files = guards()
    g1_path = R(f'm4_pred_grid_{P.VERSION}.csv')
    os.makedirs(PARTS, exist_ok=True)
    mark = {'runner_sha256': sha256_file(os.path.abspath(__file__)), 'm4_pred_sha256': sha256_file(os.path.abspath(P.__file__)),
            'pred_analysis_sha256': sha256_file(os.path.abspath(A.__file__)), 'completeness_sha256': sha256_file(R('m4_completeness_analysis.py')),
            'frontend_sha256': sha256_file(os.path.abspath(P.F.__file__)), 'pred_grid_sha256': sha256_file(g1_path),
            'pred_rows_sha256': sha256_file(R(f'm4_pred_rows_{P.VERSION}.csv')),
            'frontend_files_sha256': sha256_file(R(f'm4_pred_frontend_files_{P.VERSION}.csv'))}
    tag = os.path.join(PARTS, 'runner.json')
    if os.path.exists(tag):
        assert json.load(open(tag)) == mark, 'the parts were written by another version of these scripts or on other inputs'
    json.dump(mark, open(tag, 'w'))
    procs = int(os.environ.get('CNT_PROCS', 6))
    procs2 = min(procs, 4)   # phase 2 keeps both settings' matrices of a job in memory (about 2 GB per process at 4000 tracklets)
    import sklearn
    conf = {'version': VERSION, 'post_test': True, 'modes': MODES, 'tune': tune, 'dev': ['s01'], 'processes': procs, 'processes_phase2': procs2,
            'threads': {k: os.environ.get(k) for k in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS')},
            'packages': {'python': sys.version.split()[0], 'numpy': np.__version__, 'scipy': scipy.__version__, 'pandas': pd.__version__,
                         'sklearn': sklearn.__version__}, **mark,
            'frontend_files_checked': n_files, 'parts': PARTS, 'links': LINKS, 'splits': sp['version'], 'gt_clean': gtc['version'],
            'oracle_procedure': m3['version'], 'm4_version': m4['version'], 'pred_version': P.VERSION}
    with Run(f'm4_predx_{VERSION}', conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-posttest', stage='M4',
             gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        big = lambda a: (a[-1] != 'cams16', a[0] != 's01')  # noqa: E731  (long jobs first; s01 has six history scenes)
        args = sorted([(s, cs) for s in scenes for cs in css], key=big)
        with Pool(procs) as pool:
            res = [pool.apply_async(cross_job, (a,)) for a in args]
            bad = [a for a, r in zip(args, res) if not ok(r, a)]
        assert not bad, f'{len(bad)} cross job(s) failed (their parts are missing); rerun the same command: {bad}'
        gx = pd.concat([pd.read_csv(os.path.join(PARTS, f'cross_{s}_{cs}.csv')) for s, cs in args], ignore_index=True)
        assert len(gx) == len(args) * P.N_ROWS
        write(gx, R(f'm4_predx_grid_{VERSION}.csv'))
        g = pd.concat([pd.read_csv(g1_path), gx], ignore_index=True)
        pts = points(g, m4)
        args = sorted([(m, s, cs) for m in MODES for s in scenes for cs in css], key=lambda a: (a[0] == 'gt', a[2] != 'cams16', a[1] != 's01'))
        with Pool(procs2) as pool:
            res = [pool.apply_async(decomp_job, ((m, s, cs, pts[(pts['mode'] == m) & (pts.scene == s) & (pts.camera_set == cs)]),)) for m, s, cs in args]
            bad = [a[:3] for a, r in zip(args, res) if not ok(r, a[:3])]
        assert not bad, f'{len(bad)} decomposition job(s) failed (their parts are missing); rerun the same command: {bad}'
        d = pd.concat([pd.read_csv(os.path.join(PARTS, f'decomp_{m}_{s}_{cs}.csv')) for m, s, cs in args], ignore_index=True)
        assert len(d) == len(pts)
        write(d, R(f'm4_predx_decomp_{VERSION}.csv'))
        files = sorted(os.listdir(LINKS))
        write(pd.DataFrame({'file': [f'data/derived/predx_{VERSION}/{f}' for f in files],
                            'sha256': [sha256_file(os.path.join(LINKS, f)) for f in files]}), R(f'm4_predx_links_files_{VERSION}.csv'))
        run.metrics.update({'cross_rows': len(gx), 'decomp_rows': len(d), 'link_files': len(files)})
        print('cross rows', len(gx), '| decomposition rows', len(d), '| link files', len(files))


def ok(r, a):
    """a failed job does not stop the others; its part is missing and the run stops after the pool."""
    try:
        r.get()
        return True
    except Exception as ex:   # noqa: BLE001
        print('job failed:', a, repr(ex)[:500], flush=True)
        return False


def probe():
    """before the commit (spec): GT front, s10 cams11, the F points only; prints pass / fail and timings, no metric."""
    m4 = P.y('m4.yaml')
    g = pd.read_csv(R(f'm4_pred_grid_{P.VERSION}.csv'))
    g = g[(g.front == 'gt') & (g.camera_set == 'cams11')]
    pts = points(g, m4)
    pts = pts[(pts.scene == 's10') & (pts.rule == 'F')]
    global PARTS, LINKS
    PARTS = LINKS = os.path.join(os.environ.get('TEMP', '/tmp'), f'predx_probe_{os.getpid()}')
    os.makedirs(PARTS)
    t0 = time.time()
    try:   # the probe keeps no number (spec): its part and links go with the folder
        decomp_job(('gt', 's10', 'cams11', pts))
    finally:
        shutil.rmtree(PARTS, ignore_errors=True)
    print('probe gt s10 cams11 rule F: PASS (all-links IDF1 and n_ids equal the grid at', len(pts), 'points) | wall', round(time.time() - t0))


def selftest():
    rng = np.random.default_rng(0)
    t = pd.DataFrame({'tracklet_id': [f'x{i}' for i in range(30)], 'cam': rng.integers(0, 3, 30), 'gid': rng.integers(-3, 4, 30)})
    for _ in range(20):   # links() joins the tracklets exactly as assoc.link
        S = rng.random((30, 30)) * (rng.random((30, 30)) < 0.2)
        thr = float(rng.choice([0.0, 0.3, 0.6]))
        a = assoc.link(t, S, thr)
        b = ids(t, pd.Series(t.tracklet_id.values, t.tracklet_id), *links(S, thr))
        assert (pd.crosstab(a, b[t.tracklet_id].values) > 0).sum(axis=1).eq(1).all() and a.nunique() == b.nunique()
    # IDF1 with and without double counting on a toy: GT box 0 matched by two tracklets of one predicted id
    g0 = pd.DataFrame({'cam': ['c'] * 2, 'frame': [0, 1], 'id': [7, 7], 'x': [0.0, 0.0], 'y': [0.0, 0.0], 'w': [10.0, 10.0], 'h': [10.0, 10.0]})
    p0 = pd.DataFrame({'cam': ['c'] * 3, 'frame': [0, 0, 1], 'id': ['a', 'b', 'a'], 'x': [0.0, 1.0, 0.0], 'y': [0.0] * 3, 'w': [10.0] * 3, 'h': [10.0] * 3})
    sc = Scorer(g0[evaluate.BOX], p0[evaluate.BOX])
    one = pd.Series({'a': 'z', 'b': 'z'})
    assert sc(one) == 2 * 3 / 5 and sc(one, True) == 2 * 2 / 5 and sc(pd.Series({'a': 'a', 'b': 'b'})) == 2 * 2 / 5
    ref = evaluate.id_measures(g0, p0.assign(id=p0.id.map(one)))['global']['idf1']
    assert sc(one) == ref, (sc(one), ref)
    m4 = P.y('m4.yaml')
    for cs in m4['controls']:
        assert len(P.frozen(m4, cs)) == 26
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    selftest() if a == ['--selftest'] else probe() if a == ['--probe'] else main()
