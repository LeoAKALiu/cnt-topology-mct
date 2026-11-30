"""M4 ours (scripts/m4_em.py): choose s0, lam, the number of EM iterations and min_score on the tune scenes only.

Usage: PYTHONPATH=src python -P scripts/m4_tune_em.py [--selftest]
Leave-one-tune-scene-out as scripts/m4_tune_lin.py: zones (cnt.nodes) and the pseudo-label topology are learned from the
other 5 tune scenes only (their gid is replaced by pseudo identities; no gid is read for learning). Association on the
held-out scene = Hungarian on the bonus score (cos on every A01 candidate pair + lam * Aff_st on the inferred edges),
pairs below min_score dropped. The oracle-procedure values (min_trans, p_min, k, KDE bandwidth, w_p, w_t) are those of
configs/m3_oracle.yaml (frozen m3-oracle-v7), not retuned.
Settings: full = re-entry + overlap hand-offs (as M3 v7); plain = both off (the setting of Cho and Lin). Picked separately.
Grid: s0 (E0 appearance threshold, also the E-step threshold) x lam x EM iterations 0-2 x min_score {0, 0.5, ..., 0.95}.
Pick per (camera set, setting): highest mean global IDF1 over the 6 tune scenes; ties -> fewer iterations, smaller lam,
larger s0, smaller min_score. Writes reports/m4_tune_em_grid.csv; one process per (scene, camera set).
--edge: the full grid picked lam 0.1 (bottom) everywhere, s0 0.75 (bottom) in plain and 2 iterations (top) once; each pick
is re-evaluated with one edge axis moved outward (lam 0.05, s0 0.7, one more iteration), the rest at the pick ->
reports/m4_tune_em_edge.csv; the pick is then taken over the full grid and these cells together (as m4_tune_lin --edge).
"""
import itertools, os, sys
from multiprocessing import Pool

import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_oracle_topo_only import load_ep  # noqa: E402
from m4_em import fit, scores  # noqa: E402
from m4_tune_lin import MIN_SCORE  # noqa: E402
from cnt import ROOT, assoc, evaluate, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run  # noqa: E402

S0 = [0.75, 0.8, 0.85]
LAM = [0.1, 0.2, 0.3]
N_ITER = 2
SETTINGS = {'full': {'reentry': True, 'overlap': True}, 'plain': {'reentry': False, 'overlap': False}}
KEYS = ['n_iter', 'lam', 's0', 'min_score']
EDGE_STEP = 0.05   # lam and s0 move one grid step (here 0.05) outward
y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731


def cells():
    return [(sn, s0, lam, N_ITER) for sn, s0, lam in itertools.product(SETTINGS, S0, LAM)]


def edge_cells(picks):
    """picks {(camera set, setting): pick} -> {camera set: [(setting, s0, lam, max iterations)]}: each pick with one
    edge axis moved outward (fit() returns every iteration up to the maximum, so the n_iter axis costs one cell)."""
    out = {}
    for (cs, sn), p in picks.items():
        s0, lam, n = p['s0'], p['lam'], int(p['n_iter'])
        c = out.setdefault(cs, [])
        c += [(sn, s0, round(lam - EDGE_STEP, 2), n)] if lam == min(LAM) else []
        c += [(sn, s0, round(lam + EDGE_STEP, 2), n)] if lam == max(LAM) else []
        c += [(sn, round(s0 - EDGE_STEP, 2), lam, n)] if s0 == min(S0) else []
        c += [(sn, round(s0 + EDGE_STEP, 2), lam, n)] if s0 == max(S0) else []
        c += [(sn, s0, lam, n + 1)] if n == N_ITER else []
    return out


def job(arg):
    s, cs, todo = arg
    sp, gtc, m3 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    tr, d = load_ep(s)
    gt = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hs = [h for h in tune if h != s]
    hist = [load_ep(h)[0] for h in hs]
    gms = nodes.fit(hist)
    hn = [nodes.label(gms, h).assign(gid=-1) for h in hist]   # GT identities are never read below
    hf, feat = [reid.load(h) for h in hs], reid.load(s)
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    rows = []
    for sn, s0, lam, n_max, *opt in todo:   # opt: [m4-v4 fix options] (scripts/m4_tune_fix.py)
        opts = opt[0] if opt else {}
        cfg = {**m3, **SETTINGS[sn], **opts}
        for it, (tp, _) in enumerate(fit(hn, hf, cams, cfg, s0, s0, n_max, lam)):
            tt, S = scores(t, tp, cams, feat, cfg, lam)
            for thr in MIN_SCORE:
                ids = assoc.link(tt, S, thr)
                pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
                pid = pid.fillna(ids.astype(str))
                m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']
                h = evaluate.handoff_prf(tr, pid, cams=cams)
                rows.append({'scene': s, 'camera_set': cs, 'setting': sn, **opts, 's0': s0, 'lam': lam, 'n_iter': it,
                             'n_edges': len(tp), 'n_self_edges': sum(a.split('#')[0] == b.split('#')[0] for a, b in tp),
                             'min_score': thr, 'idf1': m['idf1'], 'handoff_p': h['precision'], 'handoff_r': h['recall'],
                             'handoff_f1': h['f1']})
    print(s, cs, 'best IDF1', {k: round(max(r['idf1'] for r in rows if r['setting'] == k), 4)
                               for k in SETTINGS if any(r['setting'] == k for r in rows)}, flush=True)
    return rows


def pick(g):
    m = g.groupby(KEYS).idf1.mean().reset_index()
    m = m[m.idf1 >= m.idf1.max() - 1e-12].sort_values(KEYS, ascending=[True, True, False, True])
    return {k: float(m.iloc[0][k]) for k in KEYS}


def main(edge=False):
    sp, gtc, m3, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    conf = {'protocol': 'leave-one-tune-scene-out', 'tune': tune, 's0_grid': S0, 'lam_grid': LAM, 'n_iter_max': N_ITER,
            'settings': SETTINGS, 'min_score_grid': MIN_SCORE, 'splits': sp['version'], 'gt_clean': gtc['version'],
            'oracle_procedure': {k: m3[k] for k in ['version', 'min_trans', 'p_min', 'k', 'kde_bandwidth', 'w_p', 'w_t']},
            'm4_version': m4['version']}
    grid = os.path.join(ROOT, 'reports', 'm4_tune_em_grid.csv')
    todo = {cs: cells() for cs in sp['camera_sets']}
    if edge:
        g0 = pd.read_csv(grid)
        todo = edge_cells({k: pick(gg) for k, gg in g0.groupby(['camera_set', 'setting'])})
        conf.update({'edge_check': True, 'edge_step': EDGE_STEP, 'edge_cells': {k: [list(c) for c in v] for k, v in todo.items()}})
    with Run(f"m4_tune_em_{m4['version']}" + ('_edge' if edge else ''), conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-tune',
             stage='M4', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        with Pool(12) as pool:
            g = pd.DataFrame([r for rows in pool.map(job, [(s, cs, todo[cs]) for s in tune for cs in sp['camera_sets']])
                              for r in rows])
        g.to_csv(grid.replace('_grid', '_edge') if edge else grid, index=False)
        if edge:   # pick over the full grid and the edge cells together; iterations re-run below a new maximum are duplicates
            g = pd.concat([g0, g], ignore_index=True).drop_duplicates(
                ['scene', 'camera_set', 'setting', 's0', 'lam', 'n_iter', 'min_score'])
        for (cs, sn), gg in g.groupby(['camera_set', 'setting']):
            p = pick(gg)
            sel = gg[(gg[KEYS] == pd.Series(p)).all(1)]
            run.metrics[f'{cs}_{sn}'] = {**p, 'mean_idf1': sel.idf1.mean(), 'mean_handoff_f1': sel.handoff_f1.mean(),
                                         'mean_edges': sel.n_edges.mean(), 'mean_self_edges': sel.n_self_edges.mean()}
            print(cs, sn, run.metrics[f'{cs}_{sn}'])


def selftest():
    g = pd.DataFrame({'n_iter': [1, 0, 0, 0], 'lam': [0.1, 0.2, 0.1, 0.1], 's0': [0.8, 0.8, 0.8, 0.85],
                      'min_score': [0.5] * 4, 'idf1': [.6, .6, .6, .6]})
    assert pick(g) == {'n_iter': 0.0, 'lam': 0.1, 's0': 0.85, 'min_score': 0.5}
    e = edge_cells({('cams11', 'full'): {'n_iter': 2.0, 'lam': 0.1, 's0': 0.8}, ('cams11', 'plain'): {'n_iter': 0.0, 'lam': 0.3, 's0': 0.75}})
    assert e == {'cams11': [('full', 0.8, 0.05, 2), ('full', 0.8, 0.1, 3), ('plain', 0.75, 0.35, 0), ('plain', 0.7, 0.3, 0)]}, e
    assert len(cells()) == 18
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main(sys.argv[1:] == ['--edge'])
