"""m4-clock-v1 (plan 3.2 item 7): camera-clock perturbation beyond report 11.8, tune only, GT tracklet front end, post-test.
Spec: reports/m4_clock_spec_20261119.md.

    CNT_PROCS=4 PYTHONIOENCODING=utf-8 PYTHONPATH=src python -P reports/m4_clock.py > reports/m4_clock_run_m4-clock-v1.log 2> reports/m4_clock_run_m4-clock-v1.err
    PYTHONPATH=src python -P reports/m4_clock.py --selftest
    PYTHONPATH=src python -P reports/m4_clock.py --probe        s10, baseline against m4-pred-v1 F, and timing; writes nothing

Every job is scripts/m4_history.py job() (leave-one-tune-scene-out, k = 5, every value frozen in configs/m4.yaml) with the
config key sync_jitter of scripts/m4_run.py. Constant offsets use m4_run.jitter() unchanged; drift is added by a wrapper that
calls the original jitter() first and then shifts every endpoint by a per-camera linear drift (patched in the worker only).
"""
import os, sys, time
from multiprocessing import Pool

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m4_history as H  # noqa: E402
import m4_history_pairs as HP  # noqa: E402
import m4_run as R  # noqa: E402
from m4_completeness_analysis import SCENES, W  # noqa: E402
from cnt import ROOT  # noqa: E402
from cnt.runlog import Run, git, sha256_file  # noqa: E402

V = 'm4-clock-v1'
FPS = 23
N_PAT = 6
# condition -> (max constant offset s, max total drift over the scene s, first seed, persistent); seeds never shared between conditions.
# persistent: one offset per (seed, camera) for every scene (a camera whose clock is off by the same amount in every recording);
# otherwise redrawn per (seed, scene) as in report 11.8
COND = {'c5': (5, 0, 100, False), 'c10': (10, 0, 200, False), 'c25': (25, 0, 300, False), 'd10': (10, 10, 400, False), 'p10': (10, 0, 500, True)}
CAMS16 = [f'c{i:02d}' for i in range(1, 17)]
OWN = ['reports/m4_clock.py', 'reports/m4_clock_spec_20261119.md', 'reports/m4_completeness_analysis.py', 'reports/m4_pred_rows_m4-pred-v1.csv']
ORIG = R.jitter


def jitter_drift(t, scene, j):
    """m4_run.jitter() (constant offset per camera), then a per-camera linear drift: total drift d_c uniform in +-j['drift_frames']
    over the scene, shift(f) = round(d_c * f / L) with L = the scene's largest tracklet f_end + 1 (all cameras, original frame index);
    f_start and f_end each shifted at their own f. j['persist']: one offset per (seed, camera), the same in every scene, no drift."""
    if j and j.get('persist'):
        off = dict(zip(CAMS16, np.random.default_rng([j['seed']]).integers(-j['max_frames'], j['max_frames'] + 1, len(CAMS16))))
        o = t.cam.map(off).to_numpy()
        assert not np.isnan(o.astype(float)).any(), 'camera outside c01-c16'
        return t.assign(f_start=t.f_start + o, f_end=t.f_end + o)
    out = ORIG(t, scene, j)
    if not j or not j.get('drift_frames'):
        return out
    cams = sorted(t.cam.unique())
    d = np.random.default_rng([j['seed'], int(scene[1:]), 1]).integers(-j['drift_frames'], j['drift_frames'] + 1, len(cams))
    dc = t.cam.map(dict(zip(cams, d))).to_numpy().astype(float)
    L = float(t.f_end.max() + 1)   # drift on the original frame index (before the constant offset)
    return out.assign(f_start=out.f_start + np.round(dc * t.f_start.to_numpy() / L).astype(int),
                      f_end=out.f_end + np.round(dc * t.f_end.to_numpy() / L).astype(int))


def over(cond, seed):
    if cond == 'base':
        return None
    m, d, _, ps = COND[cond]
    return {'sync_jitter': {'max_frames': m * FPS, 'seed': seed, **({'drift_frames': d * FPS} if d else {}), **({'persist': True} if ps else {})}}


def job(arg):
    cond, seed, scene, hist = arg
    R.jitter = jitter_drift   # in this worker only; run_scene looks jitter up as a module global
    rows = H.job((scene, hist, 'm4.yaml', over(cond, seed)))
    return [{'condition': cond, 'seed': seed, **r} for r in rows]


def to_pred(row):
    """m4_run row name -> (setting, m4_pred row name)."""
    if row.endswith(('_full', '_plain')):
        base, sn = row.rsplit('_', 1)
        return sn, 'em_bonus' if base == 'em' else base
    return 'plain', row


def check_base(g):
    """baseline rows = reports/m4_pred_rows_m4-pred-v1.csv (front gt, rule F): IDF1 per scene; with all six scenes also the hand-off F1
    tune mean (the csv has no per-scene hand-off column). a00 not compared. NaN never passes (np.maximum carries it)."""
    p = pd.read_csv('reports/m4_pred_rows_m4-pred-v1.csv')
    p = p[(p.front == 'gt') & (p.rule == 'F')].set_index(['camera_set', 'setting', 'row'])
    n, d, dh = 0, 0.0, 0.0
    for r in g[g.row != 'a00'].itertuples():
        sn, row = to_pred(r.row)
        d = np.maximum(d, abs(r.idf1 - p.loc[(r.camera_set, sn, row), f'idf1_{r.eval_scene}']))
        n += 1
    if set(g.eval_scene) == set(SCENES):
        for (cs, row), x in g[g.row != 'a00'].groupby(['camera_set', 'row']):
            sn, pr = to_pred(row)
            dh = np.maximum(dh, abs(x.set_index('eval_scene').handoff_f1[SCENES].mean() - p.loc[(cs, sn, pr), 'handoff_f1_tune']))
    return n, float(d), float(dh)


def contrasts(g):
    """per (condition, seed): the paired differences of scripts/m4_history_pairs.PAIRS, per scene, class rule on the six tune scenes."""
    out = []
    for (cond, seed), x in g.groupby(['condition', 'seed']):
        w = x.pivot_table(index=['camera_set', 'eval_scene'], columns='row', values=['idf1', 'handoff_f1'])
        for a, b in HP.PAIRS:
            for cs in ('cams11', 'cams16'):
                d = (w['idf1'][a] - w['idf1'][b]).loc[cs][SCENES]
                dh = (w['handoff_f1'][a] - w['handoff_f1'][b]).loc[cs][SCENES]
                wz = W(d)
                p, _, l = map(int, wz.split('/'))
                cls = '大于' if d.mean() > 0 and l <= 1 else '小于' if d.mean() < 0 and p <= 1 else '分不出'
                out.append({'condition': cond, 'seed': seed, 'camera_set': cs, 'pair': f'{a} - {b}', 'diff_tune': d.mean(), 'wzl': wz, 'class': cls,
                            'below_margin': bool(abs(d.mean()) < 0.010), **{f'diff_{s}': d[s] for s in SCENES}, 'handoff_diff_tune': dh.mean()})
    return pd.DataFrame(out)


def reach_pairs(true, shifted, cams, full):
    """GT adjacent cross-camera pairs on the true times (cnt.evaluate._adjacent_pairs) -> (pairs, admitted by the A01 candidate rule on the
    shifted times in either direction, admitted in the true direction). Rule (cnt.assoc.scores): b.f_start > a.f_end; full also
    b.f_start > a.f_start for cross-camera pairs."""
    from cnt import evaluate
    gp = evaluate._adjacent_pairs(true, 'gid', cams)
    s = shifted.set_index('tracklet_id')
    fs_a, fe_a, fs_b, fe_b = (s.loc[gp[c], k].to_numpy() for c, k in (('a', 'f_start'), ('a', 'f_end'), ('b', 'f_start'), ('b', 'f_end')))
    fwd = (fs_b > fe_a) | (full & (fs_b > fs_a))
    bwd = (fs_a > fe_b) | (full & (fs_a > fs_b))
    return len(gp), int((fwd | bwd).sum()), int(fwd.sum())


def reach(todo):
    """diagnostic, no association: the share of the true hand-offs that the A01 candidate set (shared by every row) still admits."""
    from m3_oracle_topo_only import load_ep
    sp = H.y('splits.yaml')
    out = []
    for sc in SCENES:
        tr = load_ep(sc)[0]
        for cond, seed in todo:
            o = over(cond, seed)
            sh = jitter_drift(tr, sc, o['sync_jitter'] if o else None)
            for cs, cams in sp['camera_sets'].items():
                for sn, full in (('full', True), ('plain', False)):
                    n, both, fwd = reach_pairs(tr, sh, cams, full)
                    out.append({'condition': cond, 'seed': seed, 'eval_scene': sc, 'camera_set': cs, 'setting': sn, 'gt_pairs': n,
                                'admitted_either': both, 'admitted_true_direction': fwd})
    return pd.DataFrame(out)


def selftest():
    t = pd.DataFrame({'cam': ['c01', 'c01', 'c02'], 'f_start': [0, 500, 100], 'f_end': [100, 999, 300]})
    j = {'max_frames': 23, 'seed': 0}
    assert jitter_drift(t, 's10', j).equals(ORIG(t, 's10', j)) and jitter_drift(t, 's10', None) is t   # no drift: the original
    jd = jitter_drift(t, 's10', {**j, 'drift_frames': 230})
    base = ORIG(t, 's10', j)
    sh_s, sh_e = jd.f_start - base.f_start, jd.f_end - base.f_end
    assert sh_s.iloc[0] == 0 and (sh_e.abs() <= 230).all()   # no drift at frame 0, at most the total drift
    assert abs(sh_e.iloc[1]) >= abs(sh_s.iloc[1]) >= abs(sh_e.iloc[0])   # same camera: grows with the frame index
    assert over('base', 0) is None and over('d10', 400) == {'sync_jitter': {'max_frames': 230, 'seed': 400, 'drift_frames': 230}}
    seeds = [COND[c][2] + i for c in COND for i in range(N_PAT)]
    assert len(set(seeds)) == len(seeds) == 30
    jp = {'max_frames': 230, 'seed': 500, 'persist': True}   # persistent: the same offset per camera in two scenes
    tp = pd.DataFrame({'cam': ['c03', 'c07'], 'f_start': [10, 20], 'f_end': [30, 40]})
    a, b = jitter_drift(tp, 's10', jp), jitter_drift(tp, 's11', jp)
    assert a.equals(b) and not a.equals(tp) and (a.f_end - a.f_start).equals(tp.f_end - tp.f_start)
    assert over('p10', 500) == {'sync_jitter': {'max_frames': 230, 'seed': 500, 'persist': True}}
    tr = pd.DataFrame({'tracklet_id': ['x', 'y'], 'cam': ['c01', 'c02'], 'gid': [1, 1], 'f_start': [0, 50], 'f_end': [40, 90]})
    assert reach_pairs(tr, tr, ['c01', 'c02'], False) == (1, 1, 1)   # true pair, admitted in its own direction
    sh = tr.assign(f_start=[60, 50], f_end=[100, 90])   # now overlapping: plain admits neither direction, full admits b->a
    assert reach_pairs(tr, sh, ['c01', 'c02'], False) == (1, 0, 0) and reach_pairs(tr, sh, ['c01', 'c02'], True) == (1, 1, 0)
    assert to_pred('em_full') == ('full', 'em_bonus') and to_pred('cho') == ('plain', 'cho') and to_pred('lin_gt_bonus_plain') == ('plain', 'lin_gt_bonus')
    print('selftest ok')


def probe():
    """s10: the baseline job against m4-pred-v1 F and one drift job; prints pass / fail, row counts and wall times only."""
    t0 = time.time()
    b = pd.DataFrame(job(('base', 0, 's10', [s for s in SCENES if s != 's10'])))
    t1 = time.time()
    n, d, _ = check_base(b)
    dj = pd.DataFrame(job(('d10', 400, 's10', [s for s in SCENES if s != 's10'])))
    print(f'probe s10 | baseline equals m4-pred-v1 F: {"PASS" if d < 1e-12 else "FAIL"} ({n} rows, max diff {d:.1e}) | rows {len(b)} / {len(dj)} | '
          f'wall s {round(t1 - t0)} / {round(time.time() - t1)}')


def main():
    st = git('status', '--porcelain', '--', *OWN)
    assert not st, 'commit the spec and the runner first:\n' + st
    assert not git('diff', '--stat', '4a3f458', '--', 'src', 'scripts', 'configs'), 'src / scripts / configs differ from the frozen commit'
    m4 = H.y('m4.yaml')
    assert m4['version'] == 'm4-v5' and 'sync_jitter' not in m4
    selftest()
    todo = [('base', 0)] + [(c, COND[c][2] + i) for c in COND for i in range(N_PAT)]
    args = [(c, s, sc, [x for x in SCENES if x != sc]) for c, s in todo for sc in SCENES]
    procs = int(os.environ.get('CNT_PROCS', 4))
    out = os.path.join(ROOT, 'reports', f'm4_clock_rows_{V}.csv')
    conf = {'version': V, 'post_test': True, 'config': 'm4.yaml', 'conditions': {k: list(v) for k, v in COND.items()}, 'patterns_per_condition': N_PAT,
            'fps': FPS, 'jobs': len(args), 'processes': procs, 'runner_sha256': sha256_file(os.path.abspath(__file__)),
            'm4_run_sha256': sha256_file(os.path.abspath(R.__file__)), 'm4_history_sha256': sha256_file(os.path.abspath(H.__file__))}
    with Run(f'm4_clock_{V}', conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-posttest', stage='M4',
             gt_version=H.y('gt_clean.yaml')['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        done, t0 = [], time.time()
        with Pool(procs) as pool:
            for i, r in enumerate(pool.imap_unordered(job, args), 1):
                done += r
                if i % 6 == 0:
                    print(f'{i} / {len(args)} jobs, {round(time.time() - t0)} s', flush=True)
        g = pd.DataFrame(done).sort_values(['condition', 'seed', 'eval_scene', 'camera_set', 'row'])
        assert len(g) == len(args) * len(g[g.condition == 'base']) // 6 and not g.duplicated(['condition', 'seed', 'eval_scene', 'camera_set', 'row']).any()
        n, d, dh = check_base(g[g.condition == 'base'])
        assert n == 52 * 6 and d < 1e-12 and dh < 1e-12, (n, d, dh)
        print(f'check 1 passed: unperturbed rows equal m4-pred-v1 GT front, rule F: IDF1 per scene ({n} rows, max diff {d:.1e}), '
              f'hand-off F1 tune mean (max diff {dh:.1e})')
        rc = reach(todo)
        base_ok = rc[rc.condition == 'base']
        assert (base_ok.gt_pairs > 0).all()
        print(f'reach diagnostic: {len(rc)} rows (true hand-offs admitted by the shared A01 candidate set after the shift)')
        c = contrasts(g)
        b = c[c.condition == 'base'].set_index(['camera_set', 'pair'])
        c['same_class_as_base'] = [r['class'] == b.loc[(r.camera_set, r.pair), 'class'] for _, r in c.iterrows()]
        g.to_csv(out, index=False, lineterminator='\n')
        c.to_csv(os.path.join(ROOT, 'reports', f'm4_clock_contrasts_{V}.csv'), index=False, lineterminator='\n')
        rc.to_csv(os.path.join(ROOT, 'reports', f'm4_clock_reach_{V}.csv'), index=False, lineterminator='\n')
        run.metrics.update({'rows': len(g), 'contrasts': len(c)})
        print('rows', len(g), 'contrasts', len(c))
        x = c[c.condition != 'base']
        s = x.groupby(['camera_set', 'pair', 'condition']).agg(same=('same_class_as_base', 'sum'), n=('seed', 'size'), lo=('diff_tune', 'min'),
                                                              med=('diff_tune', 'median'), hi=('diff_tune', 'max')).reset_index()
        s = s.merge(b[['class', 'diff_tune']].rename(columns={'class': 'base_class', 'diff_tune': 'base'}).reset_index(), on=['camera_set', 'pair'])
        pd.set_option('display.width', 250, 'display.max_rows', 500)
        print(s.round(4).to_string(index=False))


if __name__ == '__main__':
    a = sys.argv[1:]
    selftest() if a == ['--selftest'] else probe() if a == ['--probe'] else main()
