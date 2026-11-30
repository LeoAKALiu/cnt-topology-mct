"""Paired differences by history length k, from a history-curve CSV of m4_history.py (read-only; nothing is run).

    python -P scripts/m4_history_pairs.py reports/m4_history_tune_m4-v5-draft.csv > reports/m4_history_tune_m4-v5-draft_paired.log
    python -P scripts/m4_history_pairs.py --vs <unchanged.csv> <changed.csv> ... > reports/m4_sens_<name>.log
    python -P scripts/m4_history_pairs.py --selftest

Per (camera set, pair a - b, k): mean over evaluated scenes of the per-scene mean difference (mean over the history
subsets of that scene), scenes whose per-scene mean is positive, (scene, subset) jobs with a positive difference, and
the worst single job. Jobs of one evaluated scene share that scene (and, for k >= 2, history scenes), and the scenes are
each other's history: the scene count is a more conservative reading than the job count, not a count of independent samples.
--vs: sensitivity runs (m4_history.py loo) against the k = 5 rows of the unchanged run: per row, changed - unchanged
(mean over scenes, scenes up/down), then the paired differences of every run side by side (mean, scenes positive).
"""
import sys

import pandas as pd

PAIRS = [(a + sn, b + sn) for sn in ['full', 'plain'] for a, b in [
    ('em_', 'a01_'), ('em_', 'cho_bonus_'), ('em_', 'lin_all_bonus_'), ('em_', 'lin_gt_bonus_'), ('em_', 'oracle_bonus_'),
    ('em_', 'em_gatea_'), ('em_gatea_', 'a01_'), ('oracle_bonus_', 'a01_'), ('oracle_bonus_', 'oracle_gatea_'),
    ('cho_bonus_', 'a01_'), ('lin_all_bonus_', 'a01_'), ('lin_gt_bonus_', 'a01_'),
    ('em_', 'chow_bonus_'), ('chow_bonus_', 'a01_'), ('chow_bonus_', 'cho_bonus_')]]   # chow: runs that have the rows
TOPO = ['n_cam_links', 'n_zone_links', 'cam_link_p_vs_scene_reference', 'cam_link_r_vs_scene_reference',
        'cam_link_f1_vs_scene_reference', 'edge_retention']


def pairs(g, metric, todo=PAIRS):
    w = g.pivot_table(index=['camera_set', 'k', 'eval_scene', 'history'], columns='row', values=metric)
    out = []
    for a, b in todo:
        if 'chow' in a + b and not {a, b} <= set(w.columns):   # only the chow rows are optional
            continue
        d = (w[a] - w[b]).rename('d').reset_index()
        for (cs, k), x in d.groupby(['camera_set', 'k']):
            sc = x.groupby('eval_scene')['d'].mean()
            out.append({'camera_set': cs, 'pair': f'{a} - {b}', 'k': k, 'mean': sc.mean(), 'min_job': x.d.min(),
                        'scenes_pos': f'{(sc > 0).sum()}/{len(sc)}', 'jobs_pos': f'{(x.d > 0).sum()}/{len(x)}'})
    return pd.DataFrame(out)


def versus(base, runs, metric, todo=PAIRS):
    """{name: csv rows} against base: (row changes, paired differences side by side)."""
    key, ch, pr = ['camera_set', 'eval_scene', 'row'], {}, {'unchanged': base}
    for name, g in runs.items():
        j = base.merge(g, on=key, suffixes=('_b', ''), validate='one_to_one')
        assert len(j) == len(base) == len(g), (name, len(j), len(base), len(g))
        d = (j[metric] - j[metric + '_b']).groupby([j.camera_set, j.row])
        ch[name] = d.mean().map('{:+.4f}'.format) + ' ' + d.apply(lambda x: f'{(x > 0).sum()}/{(x < 0).sum()}')
        pr[name] = g
    pr = {n: pairs(g, metric, todo).set_index(['camera_set', 'pair']) for n, g in pr.items()}
    return pd.DataFrame(ch), pd.DataFrame({n: o['mean'].map('{:+.4f}'.format) + ' ' + o.scenes_pos.str[0] for n, o in pr.items()})


def selftest():
    rows = [('s1', 'h1', 1, 'a', .5), ('s1', 'h1', 1, 'b', .4), ('s1', 'h2', 1, 'a', .3), ('s1', 'h2', 1, 'b', .4),
            ('s2', 'h1', 1, 'a', .2), ('s2', 'h1', 1, 'b', .4)]
    g = pd.DataFrame(rows, columns=['eval_scene', 'history', 'k', 'row', 'idf1']).assign(camera_set='c')
    r = pairs(g, 'idf1', [('a', 'b')]).iloc[0]   # s1: mean(+.1, -.1) = 0, s2: -.2
    assert abs(r['mean'] + .1) < 1e-12 and r.scenes_pos == '0/2' and r.jobs_pos == '1/3' and abs(r.min_job + .2) < 1e-12, r
    g2 = g.assign(idf1=g.idf1 + [.1, 0, 0, 0, -.05, 0]).query('history != "h2"')   # row a: s1 up, s2 down
    ch, pr = versus(g.query('history != "h2"'), {'x': g2}, 'idf1', [('a', 'b')])
    assert ch.loc[('c', 'a'), 'x'] == '+0.0250 1/1' and ch.loc[('c', 'b'), 'x'] == '+0.0000 0/0', ch
    assert pr.loc[('c', 'a - b')].tolist() == ['-0.0500 1', '-0.0250 1'], pr
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1] == '--selftest':
        sys.exit(selftest())
    pd.set_option('display.width', 250)
    if sys.argv[1] == '--vs':
        base = pd.read_csv(sys.argv[2]).query('k == 5')
        runs = {p.split('_')[-1][:-4]: pd.read_csv(p) for p in sys.argv[3:]}
        for m in ['idf1', 'handoff_f1']:
            ch, pr = versus(base, runs, m)
            print(f'== {m}: row under the change - same row unchanged; mean over scenes, scenes up/down')
            print(ch.to_string())
            print(f'== {m}: a - b in each run; mean over scenes, scenes positive')
            print(pr.to_string())
        sys.exit()
    g = pd.read_csv(sys.argv[1])
    for m in ['idf1', 'handoff_f1']:
        o = pairs(g, m)
        print(f'== {m}: a - b by history length k; mean over scenes, scenes positive, jobs positive')
        t = o.assign(v=o['mean'].map('{:+.4f}'.format) + ' ' + o.scenes_pos + ' ' + o.jobs_pos)
        print(t.pivot(index=['camera_set', 'pair'], columns='k', values='v').to_string())
        print(f'== {m}: worst single (scene, subset) difference')
        print(o.pivot(index=['camera_set', 'pair'], columns='k', values='min_job').round(4).to_string())
    print('== topology by k (mean over jobs)')
    rows = ['em_full', 'em_plain', 'cho', 'chow', 'lin_all', 'lin_gt', 'oracle_bonus_full', 'oracle_bonus_plain']
    print(g[g.row.isin(rows)].groupby(['camera_set', 'row', 'k'])[TOPO].mean().round(3).to_string())
