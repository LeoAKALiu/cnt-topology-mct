"""m4-pred-v1 grid (PLAN_next_20261116.md 3.2 item 4): the main-table rows on predicted tracklets (reports/m4_pred_frontend.py) and,
with the same code, on GT tracklets. Tune scenes (leave-one-tune-scene-out history) and the dev scene s01 (history = the six tune
scenes); post-test and exploratory; m4-v5 is not changed and no test scene is read. Spec: reports/m4_pred_spec_20261117.md.

    PYTHONPATH=src python -P reports/m4_pred.py                 -> reports/m4_pred_grid_m4-pred-v1.csv
    PYTHONPATH=src python -P reports/m4_pred.py --probe gt      s10 cams16, GT front: pass / fail against the existing rows, timings
    PYTHONPATH=src python -P reports/m4_pred.py --probe pred    s10 cams16, predicted front: tracklet counts and timings only
    PYTHONPATH=src python -P reports/m4_pred.py --selftest

Per (front, scene, camera set): zones, topologies and scores exactly as scripts/m4_ablate.py / scripts/m4_run.py, history of the
same front. Rows (column row; h = alpha or lam, 0 where the row has none; setting 'none' for a00 / ceil):
  a00, ceil                          no association / every tracklet takes its (mapped) GT identity      min_score -1
  a01                                appearance only
  em_gate, oracle_gate               alpha * cos + (1 - alpha) * Aff_st on the topology's edges, alpha in ALPHA
  em_bonus, oracle_bonus             cos + lam * Aff_st, lam in LAM (em_bonus = ours)
  cho|chow|lin_all|lin_gt_bonus      the same additive score on the competitor topology, at the frozen lam of configs/m4.yaml only
  cho, chow, lin_all, lin_gt         the competitor's own scoring (setting plain only)
min_score on GRID for every row. A finished job is kept as a part file and reused by a rerun of the same runner on the same
front-end files. After a failed run, rename its runs/<day>_m4_pred_<version> directory before the rerun (cnt.runlog never overwrites).
Predicted front: identities come from map.csv (tracklets without one get a unique negative id: no GT pair, no history
transition); the boxes flagged ign in box_map.csv are left out of the prediction (spec, scoring rule 2).
Kept under reports/ (src/, scripts/, configs/ as frozen at 4a3f458).
"""
import json, os, sys, time
from multiprocessing import Pool

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m4_pred_frontend as F  # noqa: E402
from m2_reference_topology import topo  # noqa: E402
from m3_oracle_topo_only import load_ep  # noqa: E402
from m4_ablate import GRID, LAM, Scaled, bonus  # noqa: E402
from m4_em import FPS, fit as em_fit, options, purity  # noqa: E402
from m4_run import fit_nodes  # noqa: E402
from m4_tune_em import y  # noqa: E402
from m4_tune_lin import adjacency  # noqa: E402
from cnt import ROOT, assoc, cho, evaluate, lin, nodes, reid  # noqa: E402
from cnt.runlog import Run, git, sha256_file  # noqa: E402

VERSION = F.VERSION
ALPHA = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]   # the alpha family of report 11.2
FRONTS = ['gt', 'pred']
OPP = ['cho', 'chow', 'lin_all', 'lin_gt']
PARTS = os.path.join(ROOT, 'runs', f'm4_pred_parts_{VERSION}')
OWN = ['reports/m4_pred.py', 'reports/m4_pred_frontend.py', 'reports/m4_pred_spec_20261117.md', 'reports/m4_pred_analysis.py',
       'reports/m4_completeness_analysis.py']   # the last one holds the reading rule and the nested picks the analysis imports
KEY = ['front', 'scene', 'camera_set', 'setting', 'row', 'h', 'min_score']
N_ROWS = 2 * (len(GRID) * (1 + 2 * (len(ALPHA) + len(LAM)) + len(OPP))) + len(OPP) * len(GRID) + 2


def gt_boxes(s):
    d = pd.read_csv(os.path.join(ROOT, 'data', 'derived', s, 'gt_clean.csv'))
    return d[~d.ignore].rename(columns={'gid': 'id'})[evaluate.BOX]


def load(front, s):
    """-> (tracklets with endpoints and gid, scored boxes with id = tracklet_id, features by tracklet_id, camera of every box left out as ignore)."""
    if front == 'gt':
        tr, d = load_ep(s)
        rows = F.tracklets.label_rows(d, s, y('gt_clean.yaml')['tracklet_gap'])[0]
        return tr, rows.assign(id=rows.tracklet_id)[evaluate.BOX], reid.load(s), rows.cam.iloc[:0]
    R = lambda f: pd.read_csv(os.path.join(F.out_dir(s), f))  # noqa: E731
    tr, mp, b, bm = R('tracklets.csv'), R('map.csv').set_index('tracklet_id'), R('boxes.csv'), R('box_map.csv')
    ids = open(os.path.join(ROOT, 'data', 'features', s, f'{reid.MODEL}_pred_{VERSION}_ids.txt')).read().split()
    assert ids == tr.tracklet_id.tolist() and set(mp.index) == set(ids) and set(b.tracklet_id) == set(ids)
    assert len(b) == len(bm) and (b[['cam', 'frame', 'tracklet_id']].to_numpy() == bm[['cam', 'frame', 'tracklet_id']].to_numpy()).all()
    g = mp.gt_gid.loc[tr.tracklet_id].to_numpy()
    tr = tr.assign(gid=np.where(g >= 0, g, -1 - np.arange(len(tr))))   # no identity: a unique negative id
    feat = pd.DataFrame(np.load(os.path.join(ROOT, 'data', 'features', s, f'{reid.MODEL}_pred_{VERSION}.npy')), index=ids)
    assert not np.isnan(feat.to_numpy()).any(), s   # the front end drops tracklets without a feature (cnt.cho would mishandle NaN)
    keep = ~bm.ign.to_numpy()
    return tr, b[keep].assign(id=b.tracklet_id[keep])[evaluate.BOX], feat, b.cam[~keep]


def frozen(m4, cs):
    """{(setting, row): (h, min_score)} of configs/m4.yaml for one camera set (row names of this file)."""
    c, ms, out = m4['controls'][cs], m4['min_score'][cs], {}
    for sn in m4['em_settings']:
        out[sn, 'a01'] = (0.0, c[f'a01_{sn}']['min_score'])
        out[sn, 'em_bonus'] = (m4['em'][cs][sn]['lam'], ms[f'em_{sn}'])
        for top in ['em', 'oracle']:
            out[sn, f'{top}_gatea'] = (c[f'{top}_gatea_{sn}']['alpha'], c[f'{top}_gatea_{sn}']['min_score'])
            out[sn, f'{top}_gate'] = (c[f'{top}_gate_{sn}']['alpha'], c[f'{top}_gate_{sn}']['min_score'])
        out[sn, 'oracle_bonus'] = (c[f'oracle_bonus_{sn}']['lam'], c[f'oracle_bonus_{sn}']['min_score'])
        for o in OPP:
            out[sn, f'{o}_bonus'] = (c[f'{o}_bonus_{sn}']['lam'], c[f'{o}_bonus_{sn}']['min_score'])
    for o in OPP:
        out['plain', o] = (0.0, ms[o])
    return out


def job(arg):
    front, s, cs, probe = arg
    part = os.path.join(PARTS, f'{front}_{s}_{cs}.csv')
    if not probe and os.path.exists(part):
        print(front, s, cs, 'part exists, reused', flush=True)
        return part
    sp, m3, m4 = y('splits.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    assert s in tune + ['s01'] and m4['version'] == 'm4-v5'
    hs = [h for h in tune if h != s]
    tr, pb, feat, ign = load(front, s)
    H = [load(front, h) for h in hs]
    hist, hf = [h[0] for h in H], [h[2] for h in H]
    gms = fit_nodes(hist)
    hn = [nodes.label(gms, h) for h in hist]
    hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    X = feat.loc[t.tracklet_id].to_numpy()
    fz, rows, w = frozen(m4, cs), [], (m3['w_p'], m3['w_t'])
    clock = {'fit': 0.0, 'link': 0.0, 'idf1': 0.0, 'handoff': 0.0, 'n_eval': 0, 'n_cached': 0}
    # global IDF1 exactly as evaluate.id_measures(...)['global'], box matches computed once (as reports/m4_completeness.py)
    g0, p0 = evaluate._prep(gt_boxes(s), cams, 1, 0), evaluate._prep(pb, cams, 1, 0)
    c0 = evaluate._idtp_counts(g0, p0, 0.5).rename('n').reset_index()
    own = pd.Series(tr.tracklet_id.values, tr.tracklet_id)
    # the evaluator's matching is not exclusive: a GT box matched by k predicted boxes can count k times once they share an id.
    # n_multi = sum of (k - 1) over the GT boxes; 2 * n_multi / (n_gt + n_pred) bounds what this adds to any row's IDF1
    n_multi = int((evaluate._idtp_counts(g0.assign(id=np.arange(len(g0))), p0.assign(id=0), 0.5) - 1).sum())
    base = {'front': front, 'scene': s, 'camera_set': cs, 'n_tracklets': len(t), 'n_gt': len(g0), 'n_pred': len(p0), 'n_ign': int(ign.isin(cams).sum()),
            'n_multi': n_multi}

    def idf1(pid):
        c = c0.assign(id_p=c0.id_p.map(pid)).groupby(['id_g', 'id_p']).n.sum()
        gi, pi = {g: i for i, g in enumerate(c.index.get_level_values(0).unique())}, \
                 {p: i for i, p in enumerate(c.index.get_level_values(1).unique())}
        mat = np.zeros((len(gi), len(pi)))
        mat[[gi[g] for g, _ in c.index], [pi[p] for _, p in c.index]] = c.to_numpy()
        r, k = linear_sum_assignment(-mat)
        return 2 * int(mat[r, k].sum()) / (len(g0) + len(p0))

    def measure(pid):
        t1 = time.time()
        v = idf1(pid)
        if clock['n_eval'] % 500 == 0:   # the fast path against the project's evaluator, every 500th evaluation
            ref = evaluate.id_measures(gt_boxes(s), pb.assign(id=pb.id.map(pid)), cams=cams)['global']
            assert v == ref['idf1'] and (ref['n_gt'], ref['n_pred']) == (len(g0), len(p0)), (v, ref)
        t2 = time.time()
        h = evaluate.handoff_prf(tr, pid, cams=cams)
        clock['idf1'] += t2 - t1; clock['handoff'] += time.time() - t2; clock['n_eval'] += 1
        # n_ids: distinct predicted ids among the camera set's tracklets (links made = n_tracklets - n_ids); n_pred_pairs: adjacent
        # cross-camera pairs in the predicted ids (links not among them are same-camera ones or chains through a third tracklet)
        return {'idf1': v, 'handoff_p': h['precision'], 'handoff_r': h['recall'], 'handoff_f1': h['f1'], 'n_gt_pairs': h['n_gt_pairs'],
                'n_pred_pairs': h['n_pred_pairs'], 'n_ids': int(pid[t.tracklet_id].nunique())}

    def ev(S, **key):
        last = None   # thresholds ascend: the same number of kept pairs -> the same matrix after thresholding -> the same result
        for thr in GRID:
            n = int((S >= thr).sum()) if thr > 0 else int((S > 0).sum())
            if last is None or n != last[0]:
                t0 = time.time()
                ids = assoc.link(t, S, thr)
                pid = own.where(~tr.tracklet_id.isin(ids.index).values).fillna(ids.astype(str))
                clock['link'] += time.time() - t0
                last = (n, {**measure(pid), 'n_pairs': n})
            else:
                clock['n_cached'] += 1
            rows.append({**base, **key, 'min_score': thr, **last[1]})

    for name, pid in [('a00', own), ('ceil', pd.Series(tr.gid.astype(str).values, tr.tracklet_id))]:
        rows.append({**base, 'setting': 'none', 'row': name, 'h': 0.0, 'min_score': -1.0, **measure(pid), 'n_pairs': 0})
    t0 = time.time()
    opp = {}   # competitor topologies: name -> (gate matrix for the own scoring, time score for the additive rows, own score, edges)
    for name, cc in [('cho', {}), ('chow', m4['cho_wide'])]:
        zones = cho.infer(hc, hf, FPS, {**m4['cho_fixed'], **m4['cho'][cs], **cc})[1]
        G = assoc.gate(zones, t, FPS)
        opp[name] = (G, (G > 0) * cho.sim(X), len(zones))
    for an, pairs in adjacency(cams, hist, m3).items():
        lc = {**m4['lin_fixed'], **m4['lin'][cs][an]}
        zones = lin.infer(hc, hf, FPS, lc, pairs)[0]
        G = assoc.gate(zones, t, FPS)
        opp[f'lin_{an}'] = (assoc.gate({k: Scaled(v) for k, v in zones.items()}, t, FPS), (G > 0) * (X @ X.T + lc['eps'] * G), len(zones))
    clock['fit'] += time.time() - t0
    for sn, st in m4['em_settings'].items():
        cfg, r, o = {**m3, **st}, st['reentry'], st['overlap']
        A = assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=r, overlap=o)[1]
        ev(A, setting=sn, row='a01', h=0.0, n_edges=0)
        t0, e = time.time(), m4['em'][cs][sn]
        tp_em, ids = em_fit([h.assign(gid=-1) for h in hn], hf, cams, {**cfg, **options(e)}, e['s0'], e['s0'], e['n_iter'], e['lam'])[-1]
        pur = [purity(i, h.set_index('tracklet_id').gid) for i, h in zip(ids, hn)]   # diagnostic, against the (mapped) GT identity
        extra = {'em_purity_p': float(np.mean([q['precision'] for q in pur])), 'em_purity_r': float(np.mean([q['recall'] for q in pur]))}
        tps = {'oracle': assoc.fit(topo(hn, cams, nodes=True, self_loops=r, overlap=o)['pairs'], cfg), 'em': tp_em}
        clock['fit'] += time.time() - t0
        for name, tp in tps.items():
            x = extra if name == 'em' else {}
            for a in ALPHA:
                tt, S = assoc.scores(t, tp, cams, FPS, feat, a, w)
                assert tt.tracklet_id.equals(t.tracklet_id)
                ev(S, setting=sn, row=f'{name}_gate', h=a, n_edges=len(tp), **x)
            G = assoc.gate(tp, t, FPS, w)
            for lam in LAM:
                ev(bonus(A, G, lam), setting=sn, row=f'{name}_bonus', h=lam, n_edges=len(tp), **x)
        for name, (g, S, n) in opp.items():
            ev(bonus(A, g, fz[sn, f'{name}_bonus'][0]), setting=sn, row=f'{name}_bonus', h=fz[sn, f'{name}_bonus'][0], n_edges=n)
            if sn == 'plain':
                ev(S, setting=sn, row=name, h=0.0, n_edges=n)
    if probe:
        return rows, {k: round(v, 1) for k, v in clock.items()}
    g = pd.DataFrame(rows)
    assert len(g) == N_ROWS and not g.duplicated(KEY).any(), len(g)
    g.to_csv(part + '.tmp', index=False)
    os.replace(part + '.tmp', part)
    print(front, s, cs, 'done', len(rows), {k: round(v) for k, v in clock.items()}, flush=True)
    return part


def old_rows():
    """the existing GT-front tune rows, keyed as this file's grid (scene, camera_set, setting, row, h, min_score)."""
    R = lambda f: pd.read_csv(os.path.join(ROOT, 'reports', f))  # noqa: E731
    a, c, w = R('m4_ablate_grid_m4-v4.csv'), R('m4_controls_grid_m4-v4.csv'), R('m4_controls_chow_grid_m4-v4.csv')
    core, comp = a.topology.isin(['em', 'oracle']), a.topology.isin(OPP)
    c = c[c.seed == -1]
    out = [a[core & (a.scoring == 'gate')].assign(row=lambda d: d.topology + '_gate', h=0.6),
           a[a.scoring == 'bonus'].assign(row=lambda d: d.topology + '_bonus', h=lambda d: d.lam),
           a[comp & (a.scoring == 'gate')].assign(row=lambda d: d.topology, h=0.0),
           c[c.topology.isin(['em', 'oracle']) & (c.scoring == 'gate')].assign(row=lambda d: d.topology + '_gate', h=lambda d: d.alpha),
           c[c.topology.isin(OPP) & (c.scoring == 'bonus')].assign(row=lambda d: d.topology + '_bonus', h=lambda d: d.lam),
           w[w.scoring == 'bonus'].assign(row='chow_bonus', h=lambda d: d.lam), w[w.scoring == 'raw'].assign(row='chow', h=0.0)]
    for sn, f in [('full', 'm3_tune_min_score_grid_m3-oracle-v7-draft.csv'), ('plain', 'm3_tune_min_score_grid.csv')]:
        out.append(R(f).query("variant == 'app_only'").assign(setting=sn, row='a01', h=0.0))
    return pd.concat(out)[['scene', 'camera_set', 'setting', 'row', 'h', 'min_score', 'idf1', 'handoff_f1']]


def same_as_old(g):
    """the GT-front tune rows of g against the existing rows -> (ok, rows compared, rows of g without a counterpart)."""
    k = ['scene', 'camera_set', 'setting', 'row', 'h', 'min_score']
    b = g[(g.front == 'gt') & (g.scene != 's01') & (g.setting != 'none')]
    r = lambda d: d.assign(h=d.h.round(4), min_score=d.min_score.round(4))  # noqa: E731
    m = r(b).merge(r(old_rows()), on=k, suffixes=('', '_old'))
    ok = len(m) and not m.duplicated(k).any() and (m.idf1 - m.idf1_old).abs().max() < 1e-12 and (m.handoff_f1 - m.handoff_f1_old).abs().max() < 1e-12
    return bool(ok), len(m), len(b) - len(m)


def probe(front):
    assert front == 'gt' or not git('status', '--porcelain', '--', *OWN), 'the predicted-front probe reads identities: commit first'
    t0 = time.time()
    rows, clock = job((front, 's10', 'cams16', True))
    g = pd.DataFrame(rows)
    if front == 'gt':
        ok, n, miss = same_as_old(g)
        print('probe gt s10 cams16 | rows equal the existing grids:', 'PASS' if ok else 'FAIL', n, 'compared,', miss, 'without a counterpart')
        assert ok and n >= N_ROWS - 2 - 3 * len(GRID)   # the low-lam competitor rows exist on 5 thresholds only
    print('probe', front, '| rows', len(g), '| tracklets', int(g.n_tracklets.iloc[0]), '| seconds', clock, '| wall', round(time.time() - t0))


def main():
    sp, gtc, m3, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    scenes = tune + ['s01']
    assert m4['version'] == 'm4-v5' and set(scenes) == set(F.SCENES) and not set(scenes) & {'s14', 's17', 's19'}
    st = git('status', '--porcelain', '--', *OWN)
    assert not st, 'commit the runner, the front end, the spec and the analysis script first:\n' + st
    assert not git('diff', '--stat', '4a3f458', '--', 'src', 'scripts', 'configs'), 'src / scripts / configs differ from the frozen commit'
    files = os.path.join(ROOT, 'reports', f'm4_pred_frontend_files_{VERSION}.csv')
    assert os.path.exists(files), 'run the front end to the end first (reports/m4_pred_frontend.py ... summary)'
    sha = sha256_file(os.path.abspath(__file__))
    os.makedirs(PARTS, exist_ok=True)
    tag = os.path.join(PARTS, 'runner.json')
    mark = {'runner_sha256': sha, 'frontend_sha256': sha256_file(os.path.abspath(F.__file__)), 'frontend_files_sha256': sha256_file(files)}
    if os.path.exists(tag):
        assert json.load(open(tag)) == mark, 'the parts were written by another version of this runner or of the front-end files'
    json.dump(mark, open(tag, 'w'))
    import torch, ultralytics
    procs = int(os.environ.get('CNT_PROCS', 4))
    conf = {'version': VERSION, 'post_test': True, 'protocol': 'leave-one-tune-scene-out; s01: history = the six tune scenes', 'tune': tune,
            'dev': ['s01'], 'fronts': FRONTS, 'alpha_grid': ALPHA, 'lam_grid': LAM, 'min_score_grid': GRID, 'processes': procs,
            **mark, 'detector': F.DET, 'tracker': vars(F.tracker_args()), 'ultralytics': ultralytics.__version__, 'torch': str(torch.__version__),
            'min_len': F.MIN_LEN, 'iou': F.IOU, 'purity': F.PURITY, 'parts': PARTS, 'splits': sp['version'], 'gt_clean': gtc['version'],
            'oracle_procedure': m3['version'], 'm4_version': m4['version']}
    with Run(f'm4_pred_{VERSION}', conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-posttest', stage='M4',
             gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        args = [(f, s, cs, False) for f in FRONTS for s in scenes for cs in sp['camera_sets']]
        with Pool(procs) as pool:   # a failed job does not stop the others; its part is missing
            res = [pool.apply_async(job, (a,)) for a in args]
            bad = []
            for a, r in zip(args, res):
                try:
                    r.get()
                except Exception as ex:   # noqa: BLE001
                    bad.append((*a[:3], repr(ex)[:300]))
        assert not bad, f'{len(bad)} job(s) failed, their parts are missing; rerun the same command: {bad}'
        g = pd.concat([pd.read_csv(os.path.join(PARTS, f'{a[0]}_{a[1]}_{a[2]}.csv')) for a in args], ignore_index=True)
        assert len(g) == len(args) * N_ROWS and not g.duplicated(KEY).any(), len(g)
        g.to_csv(os.path.join(ROOT, 'reports', f'm4_pred_grid_{VERSION}.csv'), index=False)
        run.metrics['rows'] = len(g)
        print('rows', len(g), g.groupby(['front', 'camera_set']).size().to_dict())


def selftest():
    m4 = y('m4.yaml')
    for cs in m4['controls']:
        fz = frozen(m4, cs)
        assert len(fz) == 2 * (2 + 4 + 1 + len(OPP)) + len(OPP)
        for (sn, row), (h, ms) in fz.items():   # every frozen value lies on this file's grid
            assert round(ms, 2) in GRID, (cs, sn, row, ms)
            assert h in (ALPHA if 'gate' in row else LAM) or row in OPP + ['a01'] or row[:-6] in OPP, (cs, sn, row, h)
    assert N_ROWS == 1242 and len(GRID) == 20
    o = old_rows()
    assert not o.duplicated(['scene', 'camera_set', 'setting', 'row', 'h', 'min_score']).any() and set(o.row) >= {'a01', 'em_gate', 'em_bonus', 'chow', 'lin_gt_bonus'}
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    selftest() if a == ['--selftest'] else probe(a[1]) if a[:1] == ['--probe'] else main()
