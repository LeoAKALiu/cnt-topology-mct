"""Symmetric selection (PLAN_next_20261116.md 3.2 item 1): the gate scored on EVERY topology variant of the families the
frozen method was selected from, so that each use of the topology (additive prior, hard gate) can pick its own variant.
Tune scenes only, leave-one-tune-scene-out, post-test and exploratory; m4-v5 is not changed and no test / dev scene is read.
Spec: reports/m4_sym_select_spec_20261116.md (committed with this file before the run).

    PYTHONPATH=src python -P reports/m4_sym_select.py            -> reports/m4_sym_select_grid_m4-sym-v1.csv
    PYTHONPATH=src python -P reports/m4_sym_select.py --probe    the two frozen cams16 cells on s10: timings, and a pass / fail
                                                                 comparison with the existing grids (no metric is printed or kept)
    PYTHONPATH=src python -P reports/m4_sym_select.py --selftest

Variants: full = the cells of scripts/m4_tune_fix.py (e0_overlap x signed_share x min_trans_signed x lam x EM iterations 0-2
at the s0 of configs/m4.yaml) plus the full cells of scripts/m4_tune_em.py at the other s0 (default options; s0 of full was
picked there); plain = the plain cells of m4_tune_em (s0 x lam x iterations 0-2). lam is the E-step weight: the iteration-0
topology does not depend on it. Per variant: the additive score at the tied lam (reproduces m4_tune_fix_grid.csv /
m4_tune_em_grid.csv) and the gate alpha * cos + (1 - alpha) * Aff_st on the topology's edges (cnt.assoc.scores, as
scripts/m4_controls.py) for every alpha of ALPHA; min_score: 11 values (existing families) for the additive rows, the 20 of report 11.2 for the gate.
Column topo = the join key of a topology (lam left out at iteration 0; the lam column of an iteration-0 gate row is only the
first lam of its group); topo_sha = fingerprint of the edge set. A finished job is kept as a part file and reused by a rerun
of the same runner (sha256 in the parts directory). Kept under reports/ (src/, scripts/, configs/ as frozen at 4a3f458).
"""
import hashlib, json, os, sys, time
from multiprocessing import Pool

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
from m3_oracle_topo_only import load_ep  # noqa: E402
from m4_em import FPS, fit, scores  # noqa: E402
from m4_tune_em import MIN_SCORE, SETTINGS, y  # noqa: E402
from m4_tune_em import cells as em_cells  # noqa: E402
from m4_tune_fix import OPTS  # noqa: E402
from m4_tune_fix import cells as fix_cells  # noqa: E402
from cnt import ROOT, assoc, evaluate, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run, git, sha256_file  # noqa: E402

VERSION = 'm4-sym-v1'
ALPHA = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]   # the alpha family of report 11.2 (0.6 of m4_ablate + scripts/m4_controls.py)
GATE_SCORE = np.round(np.arange(0, 1.0, 0.05), 2).tolist()   # the gate's threshold grid of report 11.2 (scripts/m4_ablate.GRID)
PARTS = os.path.join(ROOT, 'runs', f'm4_sym_select_parts_{VERSION}')
OWN = ['reports/m4_sym_select.py', 'reports/m4_sym_select_spec_20261116.md', 'reports/m4_sym_select_analysis.py']
KEY = ['scene', 'camera_set', 'usage', 'alpha', 'topo', 'lam', 'min_score']


def todo(m4, cs):
    """full: the m4-v4 family (m4_tune_fix) + the m4-v3 cells at the other s0; plain: the m4_tune_em family."""
    s0 = m4['em'][cs]['full']['s0']
    return fix_cells(s0) + [c for c in em_cells() if c[0] == 'plain' or c[1] != s0]


def n_rows(cells):
    """rows of one job: additive 11 per (cell, iteration); gate len(ALPHA) * 20 per topology (iteration 0 once per group)."""
    groups = {(c[0], c[1], tuple(sorted(c[4].items())) if len(c) > 4 else ()) for c in cells}
    return len(MIN_SCORE) * 3 * len(cells) + len(GATE_SCORE) * len(ALPHA) * (2 * len(cells) + len(groups))


def job(arg):
    s, cs, cells, probe = arg
    part = os.path.join(PARTS, f'{s}_{cs}.csv')
    if not probe and os.path.exists(part):
        print(s, cs, 'part exists, reused', flush=True)
        return part
    sp, gtc, m3 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    assert s in tune
    tr, d = load_ep(s)
    gt = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hs = [h for h in tune if h != s]
    hist = [load_ep(h)[0] for h in hs]
    gms = nodes.fit(hist)
    hn = [nodes.label(gms, h).assign(gid=-1) for h in hist]   # GT identities are never read below
    hf, feat = [reid.load(h) for h in hs], reid.load(s)
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    rows, done0 = [], set()
    clock = {'fit': 0.0, 'score': 0.0, 'link': 0.0, 'idf1': 0.0, 'handoff': 0.0, 'n_eval': 0, 'n_cached': 0}
    # global IDF1 exactly as evaluate.id_measures(...)['global'] (the prediction is the GT boxes relabelled per tracklet, so the
    # box matches are computed once): counts[(gid, tracklet)] -> counts[(gid, predicted id)] -> the same assignment
    g0 = evaluate._prep(gt, cams, 1, 0)
    c0 = evaluate._idtp_counts(g0, evaluate._prep(gt.assign(id=gt.tracklet_id), cams, 1, 0), 0.5).rename('n').reset_index()

    def idf1(pid):
        c = c0.assign(id_p=c0.id_p.map(pid)).groupby(['id_g', 'id_p']).n.sum()
        gi, pi = {g: i for i, g in enumerate(c.index.get_level_values(0).unique())}, \
                 {p: i for i, p in enumerate(c.index.get_level_values(1).unique())}
        mat = np.zeros((len(gi), len(pi)))
        mat[[gi[g] for g, _ in c.index], [pi[p] for _, p in c.index]] = c.to_numpy()
        r, k = linear_sum_assignment(-mat)
        return 2 * int(mat[r, k].sum()) / (2 * len(g0))

    def ev(tt, S, grid, **key):
        assert tt.tracklet_id.equals(t.tracklet_id)
        last = None   # thresholds ascend: the same number of kept pairs -> the same matrix after thresholding -> the same result
        for thr in grid:
            n = int((S >= thr).sum()) if thr > 0 else int((S > 0).sum())
            if last is None or n != last[0]:
                t0 = time.time()
                ids = assoc.link(tt, S, thr)
                pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
                pid = pid.fillna(ids.astype(str))
                t1 = time.time()
                v = idf1(pid)
                if clock['n_eval'] % 500 == 0:   # the fast path against the project's evaluator, every 500th evaluation
                    ref = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']['idf1']
                    assert v == ref, (v, ref)
                t2 = time.time()
                h = evaluate.handoff_prf(tr, pid, cams=cams)
                last = (n, {'idf1': v, 'handoff_p': h['precision'], 'handoff_r': h['recall'], 'handoff_f1': h['f1'], 'n_pairs': n})
                clock['link'] += t1 - t0; clock['idf1'] += t2 - t1; clock['handoff'] += time.time() - t2; clock['n_eval'] += 1
            else:
                clock['n_cached'] += 1
            rows.append({'scene': s, 'camera_set': cs, **key, 'min_score': thr, **last[1]})

    for sn, s0, lam, n_max, *opt in cells:
        opts = opt[0] if opt else {}
        cfg = {**m3, **SETTINGS[sn], **opts}
        shown = {'e0_overlap': True, 'signed_share': 0.0, 'min_trans_signed': m3['min_trans'], **opts} if sn == 'full' else {k: np.nan for k in OPTS}
        t0 = time.time()
        fits = fit(hn, hf, cams, cfg, s0, s0, n_max, lam)
        clock['fit'] += time.time() - t0
        for it, (tp, _) in enumerate(fits):
            sha = hashlib.sha1(repr(sorted((k, e.signed, float(e.p), np.round(np.sort(e.dt), 9).tolist()) for k, e in tp.items())).encode())
            key = {'setting': sn, **shown, 's0': s0, 'lam': lam, 'n_iter': it,
                   'topo': repr((sn, s0, tuple(shown[k] for k in OPTS) if sn == 'full' else (), it, lam if it else None)),
                   'topo_sha': sha.hexdigest()[:12], 'n_edges': len(tp),
                   'n_self_edges': sum(a.split('#')[0] == b.split('#')[0] for a, b in tp)}
            t0 = time.time()
            tt, S = scores(t, tp, cams, feat, cfg, lam)
            clock['score'] += time.time() - t0
            ev(tt, S, MIN_SCORE, usage='add', alpha=np.nan, **key)
            v0 = (sn, s0, tuple(sorted(opts.items())))
            if it == 0 and v0 in done0:
                continue   # the iteration-0 topology does not depend on lam: the gate is scored on it once
            done0.add(v0)
            for a in ALPHA:
                t0 = time.time()
                tt, S = assoc.scores(t, tp, cams, FPS, feat, a, (m3['w_p'], m3['w_t']))   # as scripts/m4_controls.py
                clock['score'] += time.time() - t0
                ev(tt, S, GATE_SCORE, usage='gate', alpha=a, **key)
    assert len(rows) == n_rows(cells), (len(rows), n_rows(cells))
    if probe:
        return rows, {k: round(v, 1) for k, v in clock.items()}
    g = pd.DataFrame(rows)
    assert not g.duplicated(KEY).any()
    g.to_csv(part + '.tmp', index=False)
    os.replace(part + '.tmp', part)
    print(s, cs, 'done', len(rows), {k: round(v) for k, v in clock.items()}, flush=True)
    return part


def probe():
    """the two frozen cams16 recipes on s10: pass / fail against the existing grids, and timings; nothing else is shown or kept."""
    m4 = y('m4.yaml')
    e, R = m4['em']['cams16'], lambda f: pd.read_csv(os.path.join(ROOT, 'reports', f))  # noqa: E731
    cells = [('full', e['full']['s0'], e['full']['lam'], 2, {k: e['full'][k] for k in OPTS}), ('plain', e['plain']['s0'], e['plain']['lam'], 2)]
    t0 = time.time()
    rows, clock = job(('s10', 'cams16', cells, True))
    g = pd.DataFrame(rows)
    on = ['setting', 'n_iter', 'min_score']
    fx, em = R('m4_tune_fix_grid.csv'), R('m4_tune_em_grid.csv')
    old = pd.concat([fx[(fx[OPTS] == pd.Series({k: e['full'][k] for k in OPTS})).all(axis=1)], em[em.setting == 'plain']])
    old = old[(old.scene == 's10') & (old.camera_set == 'cams16') & old.s0.eq(old.setting.map({k: v['s0'] for k, v in e.items()}))
              & old.lam.eq(old.setting.map({k: v['lam'] for k, v in e.items()}))]
    a = g[g.usage == 'add'].merge(old, on=on, suffixes=('', '_old'))
    ok_add = len(a) == 66 and (a.n_edges == a.n_edges_old).all() and (a.idf1 - a.idf1_old).abs().max() < 1e-12 \
        and (a.handoff_f1 - a.handoff_f1_old).abs().max() < 1e-12
    gate = pd.concat([R('m4_ablate_grid_m4-v4.csv').query('topology == "em" and scoring == "gate"').assign(alpha=0.6),
                      R('m4_controls_grid_m4-v4.csv').query('topology == "em" and scoring == "gate"')])
    gate = gate[(gate.scene == 's10') & (gate.camera_set == 'cams16')]
    fr = g[(g.usage == 'gate') & g.n_iter.eq(g.setting.map({k: v['n_iter'] for k, v in e.items()}))]
    b = fr.merge(gate, on=['setting', 'alpha', 'min_score'], suffixes=('', '_old'))
    ok_gate = len(b) == len(fr) == 2 * len(ALPHA) * len(GATE_SCORE) and (b.n_edges == b.n_edges_old).all() \
        and (b.idf1 - b.idf1_old).abs().max() < 1e-12 and (b.handoff_f1 - b.handoff_f1_old).abs().max() < 1e-12
    print('probe s10 cams16, frozen recipes | additive rows equal the existing grids:', 'PASS' if ok_add else 'FAIL', len(a),
          '| gate rows on the frozen topologies equal m4_ablate / m4_controls:', 'PASS' if ok_gate else 'FAIL', len(b))
    print('rows', len(g), '| seconds', clock, '| wall', round(time.time() - t0), '| distinct topologies', g.topo_sha.nunique(), 'of', g.topo.nunique())
    assert ok_add and ok_gate


def main():
    sp, gtc, m3, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    assert m4['version'] == 'm4-v5' and not set(tune) & {'s14', 's17', 's19', 's01'}
    st = git('status', '--porcelain', '--', *OWN)
    assert not st, 'commit the runner, the spec and the analysis script first:\n' + st
    assert not git('diff', '--stat', '4a3f458', '--', 'src', 'scripts', 'configs'), 'src / scripts / configs differ from the frozen commit'
    sha = sha256_file(os.path.abspath(__file__))
    os.makedirs(PARTS, exist_ok=True)
    tag = os.path.join(PARTS, 'runner.json')
    if os.path.exists(tag):
        assert json.load(open(tag))['runner_sha256'] == sha, 'the parts were written by another version of this runner'
    json.dump({'runner_sha256': sha}, open(tag, 'w'))
    conf = {'version': VERSION, 'post_test': True, 'protocol': 'leave-one-tune-scene-out', 'tune': tune, 'alpha_grid': ALPHA,
            'min_score_grid': MIN_SCORE, 'min_score_grid_gate': GATE_SCORE, 'cells': {cs: [list(c) for c in todo(m4, cs)] for cs in sp['camera_sets']},
            'runner_sha256': sha, 'parts': PARTS, 'splits': sp['version'], 'gt_clean': gtc['version'],
            'oracle_procedure': m3['version'], 'm4_version': m4['version']}
    with Run(f'm4_sym_select_{VERSION}', conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-posttest', stage='M4',
             gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        args = [(s, cs, todo(m4, cs), False) for s in tune for cs in sp['camera_sets']]
        with Pool(int(os.environ.get('CNT_PROCS', 6))) as pool:   # a failed job does not stop the others; its part is missing
            res = [pool.apply_async(job, (a,)) for a in args]
            bad = []
            for a, r in zip(args, res):
                try:
                    r.get()
                except Exception as ex:   # noqa: BLE001
                    bad.append((a[0], a[1], repr(ex)[:300]))
        assert not bad, f'{len(bad)} job(s) failed, their parts are missing; rerun the same command: {bad}'
        g = pd.concat([pd.read_csv(os.path.join(PARTS, f'{a[0]}_{a[1]}.csv')) for a in args], ignore_index=True)
        assert len(g) == sum(n_rows(a[2]) for a in args) and not g.duplicated(KEY).any(), len(g)
        g.to_csv(os.path.join(ROOT, 'reports', f'm4_sym_select_grid_{VERSION}.csv'), index=False)
        run.metrics['rows'] = len(g)
        print('rows', len(g), g.groupby(['camera_set', 'setting', 'usage']).size().to_dict())


def selftest():
    m4 = y('m4.yaml')
    for cs in ['cams11', 'cams16']:
        c = todo(m4, cs)
        full, plain = [x for x in c if x[0] == 'full'], [x for x in c if x[0] == 'plain']
        s0 = m4['em'][cs]['full']['s0']
        assert len(full) == 32 + 6 and len(plain) == 9 and all(x[3] == 2 for x in c), (len(full), len(plain))
        assert sum(x[1] == s0 for x in full) * 3 * len(MIN_SCORE) == 1056 and len(plain) * 3 * len(MIN_SCORE) == 297   # PREREG section 7
        assert {x[1] for x in full} == {0.75, 0.8, 0.85} and all(len(x) == 5 for x in full if x[1] == s0) and all(len(x) == 4 for x in full if x[1] != s0)
        # full: 8 option groups at s0 + 2 other s0 = 10 groups, 38 cells -> 86 topologies; plain: 3 groups, 9 cells -> 21
        assert n_rows(full) == 11 * 3 * 38 + 20 * 7 * 86 and n_rows(plain) == 11 * 3 * 9 + 20 * 7 * 21
    assert len(MIN_SCORE) == 11 and MIN_SCORE == sorted(MIN_SCORE) and ALPHA == sorted(ALPHA) and len(ALPHA) == 7
    assert len(GATE_SCORE) == 20 and GATE_SCORE == sorted(GATE_SCORE) and set(MIN_SCORE) <= set(GATE_SCORE)
    print('selftest ok')


if __name__ == '__main__':
    selftest() if '--selftest' in sys.argv else probe() if '--probe' in sys.argv else main()
