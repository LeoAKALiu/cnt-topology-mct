"""M4 ours, m4-v4 candidate: fixes for the spurious / flipped signed edges found by scripts/m4_gap.py (report section 9).

Usage: PYTHONPATH=src python -P scripts/m4_tune_fix.py [--selftest]
Options (all in the M-step / E0 of scripts/m4_em.py; defaults = m4-v3):
  e0_overlap        False: E0 appearance association without overlap hand-offs (they come back in the E-steps)
  signed_share      an edge is signed only if more than this share of its dt is <= 0 (cnt.assoc.Edge; m4-v3: any one)
  min_trans_signed  signed edges need this many pseudo transitions (m4-v3: min_trans = 3, as unsigned)
Setting full only (plain has no signed edges and no overlap in E0, so the options change nothing there). s0 is kept at
the m4-v3 pick per camera set; lam (E-step and final, as m4_tune_em), EM iterations 0-2 and min_score are re-picked
with the options, leave-one-tune-scene-out (scripts/m4_tune_em.job). Pick: highest mean global IDF1; ties -> the
m4-v3 option values first, then fewer iterations, smaller lam, smaller min_score. Writes reports/m4_tune_fix_grid.csv.
--edge: each pick re-evaluated with one axis moved outward where it sits on a grid edge (signed_share 0.5,
min_trans_signed 20, one more iteration, lam +-0.05 within (0, 1)) and s0 +-0.05 (s0 was not re-picked with the options)
-> reports/m4_tune_fix_edge.csv; the pick is then taken over the grid and these cells together.
"""
import itertools, os, sys
from multiprocessing import Pool

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m4_tune_em import MIN_SCORE, N_ITER, job, y  # noqa: E402
from cnt import ROOT  # noqa: E402
from cnt.runlog import Run  # noqa: E402

E0_OVERLAP = [True, False]
SIGNED_SHARE = [0.0, 0.25]
MIN_TRANS_SIGNED = [3, 10]
LAM = [0.05, 0.1, 0.2, 0.3]
OPTS = ['e0_overlap', 'signed_share', 'min_trans_signed']
KEYS = OPTS + ['n_iter', 'lam', 'min_score', 's0']
ASC = [False, True, True, True, True, True, False]   # m4-v3 options (True, 0, 3) first on ties; s0 as m4_tune_em
STEP = 0.05


def cells(s0):
    return [('full', s0, lam, N_ITER, dict(zip(OPTS, v)))
            for v in itertools.product(E0_OVERLAP, SIGNED_SHARE, MIN_TRANS_SIGNED) for lam in LAM]


def edge_cells(p):
    """pick -> [(setting, s0, lam, max iterations, options)] with one axis moved outward (s0 both ways)."""
    o = {k: p[k] for k in OPTS}
    s0, lam, n = p['s0'], p['lam'], int(p['n_iter'])
    c = [('full', round(s0 + d, 2), lam, n, o) for d in (-STEP, STEP)]
    c += [('full', s0, lam, n, {**o, 'signed_share': 0.5})] if o['signed_share'] == max(SIGNED_SHARE) else []
    c += [('full', s0, lam, n, {**o, 'min_trans_signed': 20})] if o['min_trans_signed'] == max(MIN_TRANS_SIGNED) else []
    c += [('full', s0, lam, n + 1, o)] if n == N_ITER else []
    c += [('full', s0, round(lam + d, 2), n, o) for d, e in ((-STEP, min(LAM)), (STEP, max(LAM))) if lam == e and lam + d > 0]
    return c


def pick(g):
    m = g.groupby(KEYS).idf1.mean().reset_index()
    m = m[m.idf1 >= m.idf1.max() - 1e-12].sort_values(KEYS, ascending=ASC)
    return {k: m.iloc[0][k].item() for k in KEYS}


def main(edge=False):
    sp, gtc, m3, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    todo = {cs: cells(m4['em'][cs]['full']['s0']) for cs in sp['camera_sets']}
    conf = {'protocol': 'leave-one-tune-scene-out', 'setting': 'full', 'tune': tune, 'e0_overlap_grid': E0_OVERLAP,
            'signed_share_grid': SIGNED_SHARE, 'min_trans_signed_grid': MIN_TRANS_SIGNED, 'lam_grid': LAM,
            'n_iter_max': N_ITER, 'min_score_grid': MIN_SCORE, 's0': {cs: c[0][1] for cs, c in todo.items()},
            'splits': sp['version'], 'gt_clean': gtc['version'], 'oracle_procedure': m3['version'], 'm4_version': m4['version']}
    grid = os.path.join(ROOT, 'reports', 'm4_tune_fix_grid.csv')
    if edge:
        g0 = pd.read_csv(grid)
        todo = {cs: edge_cells(pick(gg)) for cs, gg in g0.groupby('camera_set')}
        conf.update({'edge_check': True, 'edge_step': STEP, 'edge_cells': {k: [list(c) for c in v] for k, v in todo.items()}})
    with Run(f"m4_tune_fix_{m4['version']}" + ('_edge' if edge else ''), conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-tune',
             stage='M4', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        with Pool(12) as pool:
            g = pd.DataFrame([r for rows in pool.map(job, [(s, cs, todo[cs]) for s in tune for cs in sp['camera_sets']])
                              for r in rows])
        g.to_csv(grid.replace('_grid', '_edge') if edge else grid, index=False)
        if edge:   # iterations re-run below a new maximum are duplicates
            g = pd.concat([g0, g], ignore_index=True).drop_duplicates(['scene', 'camera_set', 's0', 'lam', 'n_iter', 'min_score'] + OPTS)
        for cs, gg in g.groupby('camera_set'):
            p = pick(gg)
            sel = gg[(gg[KEYS] == pd.Series(p)).all(1)]
            base = gg[(gg.e0_overlap) & (gg.signed_share == 0) & (gg.min_trans_signed == 3) & (gg.s0 == m4['em'][cs]['full']['s0'])]
            run.metrics[cs] = {**p, 'mean_idf1': sel.idf1.mean(), 'mean_handoff_f1': sel.handoff_f1.mean(),
                               'mean_edges': sel.n_edges.mean(), 'mean_self_edges': sel.n_self_edges.mean(),
                               'best_without_options': base.groupby(['n_iter', 'lam', 'min_score', 's0']).idf1.mean().max()}
            print(cs, run.metrics[cs])
            print(gg.groupby(OPTS).apply(lambda x: x.groupby(['n_iter', 'lam', 'min_score', 's0']).idf1.mean().max()).round(4).to_string())


def selftest():
    c = cells(0.8)
    assert len(c) == 32 and c[0] == ('full', 0.8, 0.05, N_ITER, {'e0_overlap': True, 'signed_share': 0.0, 'min_trans_signed': 3})
    g = pd.DataFrame({'e0_overlap': [False, True, True], 'signed_share': [0.0, 0.25, 0.0], 'min_trans_signed': [3, 3, 10],
                      'n_iter': [0] * 3, 'lam': [0.1] * 3, 'min_score': [0.85] * 3, 's0': [0.8] * 3, 'idf1': [.6] * 3})
    assert pick(g)['e0_overlap'] is True and pick(g)['signed_share'] == 0.0 and pick(g)['min_trans_signed'] == 10
    e = edge_cells({'e0_overlap': True, 'signed_share': 0.25, 'min_trans_signed': 3, 'n_iter': 2, 'lam': 0.05, 's0': 0.8})
    o = {'e0_overlap': True, 'signed_share': 0.25, 'min_trans_signed': 3}
    assert e == [('full', 0.75, 0.05, 2, o), ('full', 0.85, 0.05, 2, o), ('full', 0.8, 0.05, 2, {**o, 'signed_share': 0.5}),
                 ('full', 0.8, 0.05, 3, o)], e
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main(sys.argv[1:] == ['--edge'])
