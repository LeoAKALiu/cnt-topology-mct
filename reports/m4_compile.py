"""m4-compile-v1: two post-hoc compilations of the committed m4-v5 test outputs (report section 19; spec reports/m4_compile_spec_20261118.md).

    PYTHONPATH=src python -P reports/m4_compile.py > reports/m4_compile_m4-compile-v1.log 2> reports/m4_compile_m4-compile-v1.err
    python -P reports/m4_compile.py --selftest

Read-only: no method is run, no scene data is read, nothing is selected. A = history-curve job-level table (plan 3.1 item 3),
B = per-scene, leave-one-scene-out and count conversion of the main run (plan 3.1 item 4). Checks 0-5 of the spec stop the script.
"""
import io
import subprocess
import sys
from contextlib import redirect_stdout

import pandas as pd
import yaml

sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, 'scripts')
import m4_history_pairs as HP  # noqa: E402

V = 'm4-compile-v1'
TEST = ['s14', 's17', 's19']
MAIN, VERD, BOOT = 'reports/m4_test_m4-v5.csv', 'reports/m4_test_verdicts_m4-v5.csv', 'reports/m4_test_block_bootstrap_m4-v5.csv'
HIST, PLOG = 'reports/m4_history_test_m4-v5.csv', 'reports/m4_history_test_m4-v5_paired.log'
OWN = ['reports/m4_compile.py', 'reports/m4_compile_spec_20261118.md', 'scripts/m4_history_pairs.py', 'configs/splits.yaml']
EXTRA = [(a + sn, b + sn) for sn in ['full', 'plain'] for a, b in [
    ('em_gate_', 'a01_'), ('em_', 'em_gate_'), ('oracle_gatea_', 'a01_'), ('oracle_gate_', 'a01_'), ('oracle_bonus_', 'oracle_gate_')]]
PAIRS = HP.PAIRS + EXTRA
COUNTS = ['idtp', 'n_gt', 'n_pred', 'h_tp', 'h_pred', 'h_hit', 'h_gt']
TOL = 1e-12


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, check=False)


def guards():
    """check 0: inputs committed and unchanged, frozen code unchanged."""
    r = sh('git', 'status', '--porcelain', '--', MAIN, VERD, BOOT, HIST, PLOG, *OWN)
    assert r.returncode == 0 and r.stdout.strip() == '', r.stdout
    assert sh('git', 'diff', '--quiet', '4a3f458', '--', 'src', 'scripts', 'configs').returncode == 0
    return sh('git', 'rev-parse', 'HEAD').stdout.strip()


def sign(d):
    d = round(float(d), 12)
    return 1 if d > 0 else -1 if d < 0 else 0


def pzn(x):
    s = [sign(v) for v in x]
    return f'{s.count(1)}/{s.count(0)}/{s.count(-1)}'


# ---------------------------------------------------------------- A
def hist_table(h):
    out = []
    for metric in ['idf1', 'handoff_f1']:
        w = h.pivot_table(index=['camera_set', 'k', 'eval_scene', 'history'], columns='row', values=metric)
        for a, b in PAIRS:
            d = (w[a] - w[b]).rename('d').reset_index()
            for (cs, k), x in d.groupby(['camera_set', 'k']):
                sc = x.groupby('eval_scene')['d'].mean()
                lo, hi = x.loc[x.d.idxmin()], x.loc[x.d.idxmax()]   # ties: the first in (eval_scene, history) order; n_worst / n_best count them
                n_lo, n_hi = int(((x.d - x.d.min()).abs() < TOL).sum()), int(((x.d.max() - x.d).abs() < TOL).sum())
                out.append({'metric': metric, 'camera_set': cs, 'setting': a.rsplit('_', 1)[1], 'pair': f'{a} - {b}', 'a': a, 'b': b, 'k': k,
                            'mean': sc.mean(), 'scenes': pzn(sc), 'jobs': pzn(x.d), 'n_jobs': len(x), 'median_job': x.d.median(),
                            'worst_job': lo.d, 'worst_scene': lo.eval_scene, 'worst_history': lo.history, 'n_worst': n_lo,
                            'best_job': hi.d, 'best_scene': hi.eval_scene, 'best_history': hi.history, 'n_best': n_hi,
                            **{f'mean_{s}': sc.get(s) for s in TEST}})
    return pd.DataFrame(out)


def check1(h, a):
    """the paired log, reprinted by its own script from the committed csv, equals the committed log; our own means agree with pairs()."""
    buf = io.StringIO()
    with redirect_stdout(buf):
        g = pd.read_csv(HIST)
        for m in ['idf1', 'handoff_f1']:   # the same lines as the script's __main__ (scripts/m4_history_pairs.py:82-88)
            o = HP.pairs(g, m)
            print(f'== {m}: a - b by history length k; mean over scenes, scenes positive, jobs positive')
            t = o.assign(v=o['mean'].map('{:+.4f}'.format) + ' ' + o.scenes_pos + ' ' + o.jobs_pos)
            print(t.pivot(index=['camera_set', 'pair'], columns='k', values='v').to_string())
            print(f'== {m}: worst single (scene, subset) difference')
            print(o.pivot(index=['camera_set', 'pair'], columns='k', values='min_job').round(4).to_string())
    new = buf.getvalue().splitlines()
    old = open(PLOG, encoding='utf-8').read().splitlines()
    assert new == old[:len(new)] and old[len(new)].startswith('== topology'), 'paired log not reproduced'
    n = 0
    for m in ['idf1', 'handoff_f1']:
        o = HP.pairs(h, m).set_index(['camera_set', 'pair', 'k'])
        x = a[a.metric == m].set_index(['camera_set', 'pair', 'k'])
        for key, r in o.iterrows():
            y = x.loc[key]
            p, z, q = map(int, y.scenes.split('/'))
            jp = int(y.jobs.split('/')[0])
            assert abs(r['mean'] - y['mean']) < TOL and abs(r.min_job - y.worst_job) < TOL, key
            assert r.scenes_pos == f'{p}/{p + z + q}' and r.jobs_pos == f'{jp}/{y.n_jobs}', (key, r.scenes_pos, y.scenes, r.jobs_pos, y.jobs)
            n += 1
    assert n == 2 * len(HP.PAIRS) * 2 * 4, n
    return len(new), n


def check2(h, t):
    k6 = h[h.k == 6].set_index(['eval_scene', 'camera_set', 'row'])
    m = t[t.scene.isin(TEST)].rename(columns={'scene': 'eval_scene', 'group': 'row'}).set_index(['eval_scene', 'camera_set', 'row'])   # same level names, or join() matches only camera_set
    j = k6.join(m[['idf1', 'handoff_f1']], rsuffix='_main', how='inner')
    assert len(j) == len(k6) == 3 * 2 * 27, len(j)
    d = max((j.idf1 - j.idf1_main).abs().max(), (j.handoff_f1 - j.handoff_f1_main).abs().max())
    assert d < TOL, d
    return len(j), d


# ---------------------------------------------------------------- B
def scores(c):
    """IDF1 and hand-off F1 from summed counts (the definitions of section 12; check 3 compares them with the committed values)."""
    p = c.h_tp / c.h_pred if c.h_pred else 0.0
    r = c.h_hit / c.h_gt if c.h_gt else 0.0
    return {'idf1': 2 * c.idtp / (c.n_gt + c.n_pred), 'handoff_f1': 2 * p * r / (p + r) if p + r else 0.0}


def check3(t):
    ti = t.set_index(['scene', 'camera_set', 'group'])
    n, d = 0, 0.0
    for (cs, g), x in t[t.scene.isin(TEST)].groupby(['camera_set', 'group']):
        assert sorted(x.scene) == TEST
        s = x[COUNTS].sum()
        p = ti.loc[('pooled', cs, g)]
        assert all(int(p[c]) == int(s[c]) for c in COUNTS), (cs, g)
        for r in [*x.itertuples(), p]:
            sc = scores(r if not isinstance(r, tuple) else pd.Series(r._asdict()))
            d = max(d, abs(sc['idf1'] - r.idf1), abs(sc['handoff_f1'] - r.handoff_f1))
        n += 1
    assert d < TOL, d
    assert (t.n_gt == t.n_pred).all() and t[t.scene.isin(TEST)].groupby(['scene', 'camera_set'])[['n_gt', 'h_gt']].nunique().max().max() == 1
    return n, d


def scene_table(t, v):
    ti = t.set_index(['scene', 'camera_set', 'group'])
    out = []
    for metric, vm in [('idf1', 'idf1_fixed'), ('handoff_f1', 'handoff_f1')]:
        for r in v[v.metric == vm].itertuples():
            a, b = r.comparison.split('-')
            cnt = {(s, g): ti.loc[(s, r.camera_set, g)][COUNTS] for s in TEST for g in (a, b)}
            val = lambda ss, g: scores(sum(cnt[(s, g)] for s in ss))[metric]  # noqa: E731
            diff = lambda ss: val(ss, a) - val(ss, b)  # noqa: E731
            pooled = diff(TEST)
            loo = {f'loo_{s}': diff([q for q in TEST if q != s]) for s in TEST}
            tot = {c: sum(cnt[(s, a)][c] for s in TEST) - sum(cnt[(s, b)][c] for s in TEST) for c in COUNTS}
            out.append({'metric': metric, 'camera_set': r.camera_set, 'comparison': r.comparison, 'a': a, 'b': b,
                        **{f'diff_{s}': diff([s]) for s in TEST}, 'diff_pooled': pooled, 'scenes': pzn([diff([s]) for s in TEST]),
                        **loo, 'loo_same_sign': sum(sign(x) == sign(pooled) for x in loo.values()),
                        # IDF1: pooled = n_gt-weighted mean of the scene differences, so three same-sign scenes force 3/3 (no extra information)
                        'loo_implied_by_scene_signs': metric == 'idf1' and pzn([diff([s]) for s in TEST]) in ('3/0/0', '0/0/3'),
                        **({'d_idtp': tot['idtp'], 'n_gt': sum(cnt[(s, a)]['n_gt'] for s in TEST), 'd_person_cam_s': tot['idtp'] / 23} if metric == 'idf1' else
                           {'d_h_tp': tot['h_tp'], 'd_h_pred': tot['h_pred'], 'd_h_hit': tot['h_hit'], 'h_gt': sum(cnt[(s, a)]['h_gt'] for s in TEST)})})
    return pd.DataFrame(out)


def check4(s, boot):
    b = boot[boot.block_s == 30].set_index(['metric', 'camera_set', 'comparison'])
    n, d = 0, 0.0
    for r in s.itertuples():
        for m in (['idf1', 'idf1_fixed'] if r.metric == 'idf1' else ['handoff_f1']):
            x = b.loc[(m, r.camera_set, r.comparison)]
            d = max(d, abs(x.observed - r.diff_pooled), *(abs(x[f'diff_{q}'] - getattr(r, f'diff_{q}')) for q in TEST))
            n += 1
    assert d < TOL, d
    return n, d


def check5(s, fps):
    x = s[s.metric == 'idf1']
    d = (x.d_idtp - x.diff_pooled * x.n_gt).abs().max()
    assert d < 1e-6, d
    assert fps == 23
    return len(x), d


# ---------------------------------------------------------------- C
def fmt(v, d=4):
    x = round(float(v), d)
    return ('+' if x > 0 else '−' if x < 0 else '') + f'{abs(x):.{d}f}'


def worst(r):
    tie = f', 1 of {r.n_worst} tied' if r.n_worst > 1 else ''
    return f'worst {fmt(r.worst_job)} ({r.worst_scene} {r.worst_history}{tie})'


def items(a, s, fps):
    print('\n== C1: 1a (em - a01) per cell, GT tracklet front end: per-scene, pooled, leave-one-scene-out, net count differences')
    for cs in ['cams11', 'cams16']:
        for sn in ['full', 'plain']:
            for m in ['idf1', 'handoff_f1']:
                r = s[(s.metric == m) & (s.camera_set == cs) & (s.comparison == f'em_{sn}-a01_{sn}')].iloc[0]
                c = (f'net difference of correctly identified boxes (em total - a01 total) {int(r.d_idtp):+d}, n_gt {int(r.n_gt)}, '
                     f'= {r.d_person_cam_s:+.1f} person x camera x s' if m == 'idf1' else
                     f'net differences: d_h_tp {int(r.d_h_tp):+d}, d_h_pred {int(r.d_h_pred):+d}, d_h_hit {int(r.d_h_hit):+d}; h_gt {int(r.h_gt)}')
                same = '' if m == 'idf1' else f' (same sign as pooled {r.loo_same_sign}/3)'   # IDF1: implied by the scene signs (spec B)
                print(f'{cs} {sn} {m}: scenes ' + ' / '.join(fmt(getattr(r, f"diff_{q}")) for q in TEST) + f' ({r.scenes}); pooled {fmt(r.diff_pooled)}; '
                      'without s14 / s17 / s19 ' + ' / '.join(fmt(getattr(r, f"loo_{q}")) for q in TEST) + f'{same}; {c}')
    print('\n== C2: history curve, em - a01 and em_gatea - a01 per cell (mean over scenes; scenes p/z/n; jobs p/z/n; worst job; k = 6: mean of scene '
          'differences, not the pooled difference)')
    for m in ['handoff_f1', 'idf1']:
        for cs in ['cams11', 'cams16']:
            for sn in ['full', 'plain']:
                for p in [f'em_{sn} - a01_{sn}', f'em_gatea_{sn} - a01_{sn}']:
                    x = a[(a.metric == m) & (a.camera_set == cs) & (a.pair == p)].sort_values('k')
                    print(f'{m} {cs} {sn} {p}: ' + ' | '.join(f'k={r.k} {fmt(r["mean"])} sc {r.scenes} jobs {r.jobs} {worst(r)}' for _, r in x.iterrows()))
    print('\n== C2b: history curve, hand-off F1, em - em_gatea and oracle_bonus - oracle_gatea per cell (same columns)')
    for cs in ['cams11', 'cams16']:
        for sn in ['full', 'plain']:
            for p in [f'em_{sn} - em_gatea_{sn}', f'oracle_bonus_{sn} - oracle_gatea_{sn}']:
                x = a[(a.metric == 'handoff_f1') & (a.camera_set == cs) & (a.pair == p)].sort_values('k')
                assert len(x) == 4, (cs, p)
                print(f'handoff_f1 {cs} {sn} {p}: ' + ' | '.join(f'k={r.k} {fmt(r["mean"])} sc {r.scenes} jobs {r.jobs} {worst(r)}' for _, r in x.iterrows()))
    r = s[(s.metric == 'idf1') & (s.camera_set == 'cams16') & (s.comparison == 'em_full-a01_full')].iloc[0]
    print(f'\n== C3: cams16 full, 1a, GT tracklet front end, 3 test scenes: pooled IDF1 difference {fmt(r.diff_pooled)} = net difference of correctly '
          f'identified boxes (em total - a01 total) {int(r.d_idtp):+d} of n_gt {int(r.n_gt)} (at {fps} fps: {r.d_person_cam_s:+.1f} person x camera x s)')


def selftest():
    assert pzn([0.1, 0.0, -1e-13, -0.2]) == '1/2/1'
    c = pd.Series({'idtp': 50, 'n_gt': 100, 'n_pred': 100, 'h_tp': 3, 'h_pred': 4, 'h_hit': 2, 'h_gt': 8})
    sc = scores(c)
    assert abs(sc['idf1'] - 0.5) < TOL and abs(sc['handoff_f1'] - 2 * .75 * .25 / 1.0) < TOL, sc
    h = pd.DataFrame([('s14', 'x', 1, 'cams11', r, v, 0.0) for r, v in [('em_full', .6), ('a01_full', .5)]] +
                     [('s14', 'y', 1, 'cams11', r, v, 0.0) for r, v in [('em_full', .4), ('a01_full', .5)]],
                     columns=['eval_scene', 'history', 'k', 'camera_set', 'row', 'idf1', 'handoff_f1'])
    global PAIRS
    keep, PAIRS = PAIRS, [('em_full', 'a01_full')]
    a = hist_table(h).query('metric == "idf1"').iloc[0]
    PAIRS = keep
    assert abs(a['mean']) < TOL and a.jobs == '1/0/1' and a.worst_history == 'y' and abs(a.worst_job + .1) < TOL and a.n_worst == 1, a
    h2 = h.assign(idf1=[.4, .5, .4, .5])   # two tied worst jobs: the first in (eval_scene, history) order, counted
    PAIRS = [('em_full', 'a01_full')]
    a2 = hist_table(h2).query('metric == "idf1"').iloc[0]
    PAIRS = keep
    assert a2.n_worst == 2 and a2.worst_history == 'x' and a2.n_best == 2, a2
    print('selftest ok')


def main():
    head = guards()
    fps = yaml.safe_load(open('configs/splits.yaml', encoding='utf-8'))['source_fps']
    t, v, boot, h = pd.read_csv(MAIN), pd.read_csv(VERD), pd.read_csv(BOOT), pd.read_csv(HIST)
    assert set(t.scene) == set(TEST) | {'pooled'} and set(h.eval_scene) == set(TEST), 'only the committed test outputs'
    assert set(v.metric) == {'idf1_fixed', 'handoff_f1'} and set(v.camera_set) == {'cams16', 'cams11'} and v.comparison.nunique() == 36 \
        and (v.groupby(['metric', 'camera_set']).size() == 36).all()
    a = hist_table(h)
    assert len(a) == 2 * len(PAIRS) * 2 * 4, len(a)
    print(f'{V} | HEAD {head} | read-only compilation of committed m4-v5 test outputs (post hoc)')
    print('check 0 passed: inputs committed and unchanged; src / scripts / configs equal 4a3f458; scenes s14 s17 s19 only')
    nl, n1 = check1(h, a)
    print(f'check 1 passed: the paired log reprinted from the csv equals the committed log ({nl} lines); {n1} items of ours equal pairs()')
    n2, d2 = check2(h, t)
    print(f'check 2 passed: history k = 6 rows equal the main run per scene ({n2} rows, max diff {d2:.1e})')
    n3, d3 = check3(t)
    print(f'check 3 passed: pooled rows are the sums of the scene counts ({n3} rows); IDF1 and hand-off F1 from counts match (max diff {d3:.1e})')
    s = scene_table(t, v)
    n4, d4 = check4(s, boot)
    print(f'check 4 passed: per-scene and pooled differences equal the bootstrap table, block 30 ({n4} items, max diff {d4:.1e})')
    n5, d5 = check5(s, fps)
    print(f'check 5 passed: d_idtp = pooled IDF1 difference x n_gt ({n5} comparisons, max diff {d5:.1e}); n_gt = n_pred; '
          f'n_gt and h_gt equal across the rows of a scene (asserted in check 3); fps {fps}')
    assert len(s) == 2 * 72, len(s)
    print(f'rows: hist {len(a)}, scene {len(s)}')
    items(a, s, fps)
    a.to_csv(f'reports/m4_compile_hist_{V}.csv', index=False, lineterminator='\n')   # written last: a failure above leaves no csv
    s.to_csv(f'reports/m4_compile_scene_{V}.csv', index=False, lineterminator='\n')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main()
