"""M4 history-length curve: every row of scripts/m4_run.py against the number of history scenes it learns from.

Usage: PYTHONPATH=src python -P scripts/m4_history.py [mode=tune] [config=m4.yaml, path under configs/] | --selftest
       PYTHONPATH=src python -P scripts/m4_history.py loo <config> <tag> "<yaml overrides>"
  loo    sensitivity runs: leave-one-tune-scene-out only (k = 5), the config with one-level overrides, e.g.
         "cho_fixed: {bin_s: 0.5}" or "sync_jitter: {max_frames: 23, seed: 0}"; every other value stays frozen, nothing
         is re-picked. Run and output are named <version>_<tag>. Tune scenes only.
  tune   rehearsal: each tune scene is evaluated with every subset of size 1, 2, 4, 5 of the other 5 tune scenes as
         history (5 + 10 + 5 + 1 = 21 subsets per scene).
  test   each test scene with every subset of size 1, 2, 4, 6 of the 6 tune scenes (6 + 15 + 15 + 1 = 37 per scene).
         Refused unless the config is frozen (no draft) and has the section 'controls'; to be run once, after the
         pre-registration.
Zones and every topology (Cho, Lin, ours, oracle) are learned from the subset only (m4_run.run_scene); every value is
the config's frozen one, nothing is re-picked per history length. A topology that a short history cannot support is
empty: its gate rows link nothing, its bonus rows equal A01 at the row's own min_score.
Known confounds at the short-history end: the zone fit degenerates (cameras with a handful of history tracklets get
meaningless GMM nodes), and min_score stays at the full-history pick (em_full 0.9 against a01_full 0.85).
One Run record, 6 processes; reports/m4_history_<mode>_<version>.csv is rewritten after every finished job. Columns:
eval_scene, history (s10+s11), k, camera_set, row, global idf1 / idtp / n_gt / n_pred, hand-off P / R / F1 with the
numbers of predicted / GT pairs, and the row's topology: camera links, node edges, camera links vs the scene's own GT
reference edges (P / R / F1), true-match retention of the edges. Printed at the end: mean / min / max per
(camera set, row, k). tune: the k = 5 jobs are the leave-one-out protocol of the tune grids, so they are compared with
reports/m4_ablate_grid_m4-v4.csv, m4_tune_fix_grid.csv (em_full), m4_controls_chow_grid_m4-v4.csv (chow rows), the M3
min_score grids (a01) and, once it is
complete, m4_controls_grid_m4-v4.csv (gate alpha != m3 alpha, bonus lam below the m4_ablate grid) at the config's
values; the max abs difference must be 0 (compared as csv text read back, see loo_check; else LEAVE-ONE-OUT MISMATCH).
"""
import contextlib, io, itertools, os, sys
from multiprocessing import Pool

import numpy as np
import yaml
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m4_ablate import LAM, bonus, y  # noqa: E402
from m4_em import OPTS, fit as em_fit  # noqa: E402
from m4_run import A01, CHOW, CONTROLS, FPS, GRID, VAL, controls_grid, parse, run_scene  # noqa: E402
from cnt import ROOT, assoc, cho, lin  # noqa: E402
from cnt.runlog import Run, sha256_file  # noqa: E402

K = {'tune': (1, 2, 4, 5), 'test': (1, 2, 4, 6), 'loo': (5,)}
KEY = ['eval_scene', 'k', 'history', 'camera_set', 'row']


def jobs(mode, sp):
    """[(evaluated scene, history scenes)]; the history never holds the evaluated scene, and only tune scenes."""
    tune, ev = [[s.split('/')[1] for s in sp['scenes'][r]] for r in ('tune', 'test' if mode == 'test' else 'tune')]
    return [(s, h) for s in ev for k in K[mode] for h in itertools.combinations([x for x in tune if x != s], k)]


def rows(scene, hist, metrics):
    out = []
    for cs, m in metrics.items():
        for r, v in m.items():
            g, h, e = v['global'], v['handoff'], v['cam_links_vs_scene_reference']
            out.append({'eval_scene': scene, 'history': '+'.join(hist), 'k': len(hist), 'camera_set': cs, 'row': r,
                        'idf1': g['idf1'], 'idtp': g['idtp'], 'n_gt': g['n_gt'], 'n_pred': g['n_pred'],
                        'handoff_p': h['precision'], 'handoff_r': h['recall'], 'handoff_f1': h['f1'],
                        'h_pred': h['n_pred_pairs'], 'h_gt': h['n_gt_pairs'], 'n_cam_links': v['n_cam_links'],
                        'n_zone_links': v['n_zone_links'], 'cam_link_p_vs_scene_reference': e['precision'],
                        'cam_link_r_vs_scene_reference': e['recall'], 'cam_link_f1_vs_scene_reference': e['f1'],
                        'edge_retention': v['gating']['true_match_retention']})
    return out


def job(arg):
    scene, hist, cfg_name, over = arg
    metrics = {}
    with contextlib.redirect_stdout(None):   # run_scene prints one line per row
        run_scene(scene, y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), merged(y(cfg_name), over), metrics,
                  list(hist))
    print(scene, '+'.join(hist), 'done', flush=True)
    return rows(scene, hist, metrics)


def merged(cfg, over):
    """cfg with one-level overrides: a dict value updates the section, anything else replaces it."""
    return {**cfg, **{k: {**cfg.get(k, {}), **v} if isinstance(v, dict) else v for k, v in (over or {}).items()}}


def reference(cfg, m3):
    """leave-one-tune-scene-out grid values at the config's values -> scene, camera_set, row, source, VAL, n_edges.
    Rows without a grid are absent: a00; gate rows whose alpha is not m3 alpha and bonus rows whose lam is not on the
    m4_ablate grid while the controls grid is incomplete (m4_run.controls_grid) or does not hold them."""
    R = lambda f: pd.read_csv(os.path.join(ROOT, 'reports', f))  # noqa: E731
    ab, ct, fx, out = R(GRID).assign(alpha=m3['alpha']), controls_grid(), R('m4_tune_fix_grid.csv'), []

    def add(row, cs, g, src, **key):
        if g is None:   # controls grid absent or incomplete
            return
        for k, v in {'camera_set': cs, **key}.items():
            g = g[g[k] == v if isinstance(v, (str, bool)) else np.isclose(g[k], v)]
        out.append(g.assign(row=row, source=src))

    for cs, ms in cfg['min_score'].items():
        for name, thr in ms.items():
            if name == 'chow':   # Cho with cfg['cho_wide']: its own grid (m4_controls.py --cho-wide), None while incomplete
                add(name, cs, controls_grid(CHOW), CHOW, scoring='raw', min_score=thr)
                continue
            if not name.startswith('em_'):
                add(name, cs, ab, GRID, setting='plain', topology=name, scoring='gate', min_score=thr)
                continue
            sn, e = name[3:], cfg['em'][cs][name[3:]]
            add(name, cs, ab, GRID, setting=sn, topology='em', scoring='bonus', lam=e['lam'], min_score=thr)
            if sn == 'full':
                add(name, cs, fx, 'm4_tune_fix_grid.csv', **{k: e[k] for k in ['s0', 'lam', 'n_iter', *OPTS]}, min_score=thr)
        for name, c in cfg.get('controls', {}).get(cs, {}).items():
            top, sc, sn = parse(name)
            if top == 'a01':
                add(name, cs, R(A01[sn][1]), A01[sn][1], variant='app_only', min_score=c['min_score'])
            elif top == 'chow':
                add(name, cs, controls_grid(CHOW), CHOW, setting=sn, scoring='bonus', lam=c['lam'], min_score=c['min_score'])
            elif top != 'a00':   # value on the m4_ablate grid, else the controls grid
                k = {'lam': c['lam']} if sc == 'bonus' else {'alpha': c['alpha']}
                on_ab = c['lam'] in LAM if sc == 'bonus' else c['alpha'] == m3['alpha']
                add(name, cs, *((ab, GRID) if on_ab else (ct, CONTROLS)), setting=sn, topology=top,
                    scoring='bonus' if sc == 'bonus' else 'gate', min_score=c['min_score'], **k)
    return pd.concat(out, ignore_index=True)[['scene', 'camera_set', 'row', 'source', *VAL, 'n_edges']]


def loo_check(g, cfg, m3):
    """g: rows of leave-one-out jobs (history = the other 5 tune scenes) -> max abs difference to reference() per column,
    'equal' (all 0; never raises) and the (scene, camera set, row) of g that have no grid value.
    Both sides go through pandas' default csv float parser: it is not exact to the last bit, and the oracle / cho / lin
    rows of the m4-v4 grid went through it once (m4_ablate --em-only re-wrote the m4-v3 rows), so they differ from the
    doubles in memory by up to 1e-16; equal doubles still give equal text and a difference of exactly 0."""
    g = pd.read_csv(io.StringIO(g.to_csv(index=False)))
    ref = reference(cfg, m3).rename(columns={'scene': 'eval_scene'})
    j = g.merge(ref, on=['eval_scene', 'camera_set', 'row'], suffixes=('', '_ref'))
    d = j.assign(**{c: (j[c] - j[c + '_ref']).abs() for c in VAL}, n_edges=(j.n_zone_links - j.n_edges).abs())
    by = d.groupby('source')[VAL + ['n_edges']].max().assign(n=d.groupby('source').size())   # M3 grids: no edge count
    none = sorted(set(zip(g.eval_scene, g.camera_set, g.row)) - set(zip(j.eval_scene, j.camera_set, j.row)))
    equal = bool(by[VAL + ['n_edges']].max().max() == 0)
    print('leave-one-out rows vs the tune grids at the config values, max abs difference; no grid for %d of %d (scene, '
          'camera set, row), per row: %s' % (len(none), len(g), pd.Series([r for *_, r in none]).value_counts().to_dict()))
    print(by.to_string())
    if not equal:
        print('LEAVE-ONE-OUT MISMATCH')
    return {'max_abs_diff': {k: float(v) for k, v in by[VAL + ['n_edges']].max().items()}, 'equal': equal,
            'n_compared': len(j), 'n_rows': int(j.row.nunique()), 'rows_without_grid': none}


def main(mode='tune', cfg_name='m4.yaml', tag=None, over=None):
    sp, gtc, m3, cfg = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y(cfg_name)
    over = yaml.safe_load(over) if over else None
    assert mode in K and cfg['history'] == 'tune' and (mode == 'loo') == bool(tag and over), (mode, cfg['history'], tag, over)
    cfg = merged(cfg, over)
    if tag:
        cfg['version'] += '_' + tag
    if mode == 'test' and ('draft' in cfg['version'] or 'controls' not in cfg):   # before any data is read
        sys.exit('test mode: only the frozen config with controls (after the pre-registration)')
    todo = jobs(mode, sp)
    conf = {'mode': mode, 'k': list(K[mode]), 'jobs': ['%s <- %s' % (s, '+'.join(h)) for s, h in todo], 'splits': sp['version'],
            'gt_clean': gtc['version'], 'oracle_ref': {k: m3[k] for k in ['min_trans', 'p_min', 'k']}, **cfg}
    out = os.path.join(ROOT, 'reports', f"m4_history_{mode}_{cfg['version']}.csv")
    # data manifest: the history (tune) scenes; the evaluated scenes' manifests/<scene>_rgb_gt.sha256 go into the config
    conf['eval_manifests'] = {s: sha256_file(os.path.join(ROOT, 'manifests', f'{s}_rgb_gt.sha256'))
                              for s in sorted({s for s, _ in todo})}
    with Run(f"m4_history_{mode}_{cfg['version']}", conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-history',
             stage='M4', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        done = []
        with Pool(int(os.environ.get('CNT_PROCS', 6))) as pool:   # 12 ran out of memory in m4_ablate; CNT_PROCS: fewer when memory is short
            for r in pool.imap_unordered(job, [(s, h, cfg_name, over) for s, h in todo]):
                done += r
                pd.DataFrame(done).sort_values(KEY).to_csv(out, index=False)
        g = pd.read_csv(out)
        s = g.groupby(['camera_set', 'row', 'k'])[['idf1', 'handoff_f1']].agg(['mean', 'min', 'max'])
        print(s.round(4).to_string())
        run.metrics['summary'] = {'_'.join(map(str, k)): {c: v[c].to_dict() for c in ['idf1', 'handoff_f1']}
                                  for k, v in s.iterrows()}
        if mode == 'tune':
            run.metrics['leave_one_out_vs_grids'] = loo_check(pd.DataFrame(done).query('k == 5'), cfg, m3)


def selftest():
    sp = {'scenes': {'tune': ['train/s%d' % i for i in (10, 11, 13, 16, 18, 20)], 'test': ['val/s14', 'val/s17', 'val/s19']}}
    jt, js = jobs('tune', sp), jobs('test', sp)
    tune = tuple(s[6:] for s in sp['scenes']['tune'])
    assert len(jt) == 6 * 21 and len(js) == 3 * 37 and jt[0] == ('s10', ('s11',)) and js[-1] == ('s19', tune)
    assert all(s not in h and set(h) <= set(tune) for s, h in jt + js) and {s for s, _ in jt} == set(tune)
    assert sorted({len(h) for _, h in jt}) == [1, 2, 4, 5] and sorted({len(h) for _, h in js}) == [1, 2, 4, 6]
    m = {'cams11': {'cho': {'global': {'idf1': .5, 'idtp': 1, 'n_gt': 2, 'n_pred': 2}, 'n_cam_links': 3, 'n_zone_links': 4,
                            'handoff': {'precision': 1., 'recall': .5, 'f1': 2 / 3, 'n_pred_pairs': 1, 'n_gt_pairs': 2},
                            'cam_links_vs_scene_reference': {'precision': 0., 'recall': 0., 'f1': 0.},
                            'gating': {'true_match_retention': .25}}}}
    r, = rows('s10', ('s11', 's13'), m)
    assert (r['history'], r['k'], r['row'], r['idf1'], r['h_pred'], r['edge_retention']) == ('s11+s13', 2, 'cho', .5, 1, .25)
    # a history too short to learn from: every learner returns an empty topology (no crash), and bonus on it is A01
    m3, m4 = y('m3_oracle.yaml'), y('m4.yaml')
    h = pd.DataFrame({'tracklet_id': ['a', 'b'], 'cam': ['c01', 'c02'], 'f_start': [0, 215], 'f_end': [100, 300], 'gid': -1,
                      'n_start': ['c01#0', 'c02#0'], 'n_end': ['c01#0', 'c02#0'], 'entry_xn': .1, 'exit_xn': .9,
                      'entry_yn': .5, 'exit_yn': .5})
    f, cams = pd.DataFrame(np.eye(2)[[0, 0]], index=h.tracklet_id), ['c01', 'c02']
    tps = [cho.infer([h], [f], FPS, {**m4['cho_fixed'], **m4['cho']['cams11']})[1],
           lin.infer([h], [f], FPS, {**m4['lin_fixed'], **m4['lin']['cams11']['all']}, [('c01', 'c02')])[0],
           em_fit([h], [f], cams, {**m3, **m4['em_settings']['full']}, 0.8, 0.8, 1)[-1][0]]
    A = assoc.scores(h, None, cams, FPS, f, 1.0)[1]
    assert tps == [{}, {}, {}] and A[0, 1] == 1 and all((bonus(A, assoc.gate(tp, h, FPS), 0.2) == A).all() for tp in tps)
    # loo_check on the grids' own values (the method rows, config without 'controls'): equal; a
    # (scene, camera set, row) without a grid value is listed; a changed value is a mismatch
    m4 = {k: v for k, v in m4.items() if k != 'controls'}
    g = reference(m4, m3).drop_duplicates(['scene', 'camera_set', 'row']).drop(columns='source')
    g = g.rename(columns={'scene': 'eval_scene', 'n_edges': 'n_zone_links'})
    with contextlib.redirect_stdout(None):
        c = loo_check(pd.concat([g, g.iloc[:1].assign(row='a00')]), m4, m3)
        d = loo_check(g.assign(idf1=g.idf1 + 1e-9), m4, m3)
    assert c['equal'] and c['rows_without_grid'] == [(*g.iloc[0][['eval_scene', 'camera_set']], 'a00')] and not d['equal']
    full = y('m4.yaml')   # from m4-v5: the three chow rows resolve on their own grid, 6 tune scenes each
    if 'cho_wide' in full:
        r = reference(full, m3).query('source == @CHOW')
        assert set(r.row) == {'chow', 'chow_bonus_full', 'chow_bonus_plain'} and (r.groupby(['camera_set', 'row']).size() == 6).all()
    assert len(jobs('loo', sp)) == 6 and all(len(h) == 5 and s not in h for s, h in jobs('loo', sp))
    c = merged({'a': {'x': 1, 'y': 2}, 'b': 3}, {'a': {'x': 9}, 'c': {'z': 0}})
    assert c == {'a': {'x': 9, 'y': 2}, 'b': 3, 'c': {'z': 0}} and merged({'a': 1}, None) == {'a': 1}
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main(*sys.argv[1:5])
