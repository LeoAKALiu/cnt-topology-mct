"""Within-scene block bootstrap of the M4 test differences, paired across rows; scene-level differences and signs.

Usage: PYTHONPATH=src python -P scripts/m4_test_block_bootstrap.py [version=that of configs/m4.yaml] [scenes=the test scenes]
       PYTHONPATH=src python -P scripts/m4_test_block_bootstrap.py --selftest
scenes: comma separated override, e.g. s01 (dev); the outputs are then named after the scenes. run_scene recomputes with
configs/m4.yaml, whose version must be <version>; test scenes need the frozen config with controls.
Statistics: those of scripts/m3_test_block_bootstrap.py (its docstring), whose functions are imported unchanged: blocks of
BLOCK_S seconds, drawn per scene with replacement, the same draw for every row; idf1 (matching redone), idf1_fixed
(matching of the full sequence held fixed), handoff_f1 (pairs in the block of the second tracklet's start); pooled
over scenes from summed counts; percentile, basic, BCa and studentized intervals; B = 1000, SEED = 0. Only the
orchestration of its main is repeated here (boot: same draws, same order of operations), because that main is tied to
m3_oracle_topo_only.run_scene, the A-groups, the M3 run records and the test split.
Predictions: scripts/m4_run.run_scene (deterministic), checked against the saved m4_run records of the same version
(IDTP, n_gt, n_pred and the hand-off counts must match exactly; the records are loaded before anything is computed).
Comparisons: PAIRS (row - reference; row names of scripts/m4_run.py).
Scene level, as scripts/m3_test_bootstrap.py (its boot is imported; input = the counts of the saved records): per-scene
differences, all n^n scene resamples -> reports/m4_test_bootstrap_<version>.csv. The per-scene differences and the number
of scenes with a positive / negative difference are also appended to the block table (idf1_fixed: those of idf1, the
two are equal on the original data).
Writes reports/m4_test_block_bootstrap_<version>.csv: the columns of reports/m3_test_block_bootstrap_<version>.csv, then
diff_<scene>, scenes_pos, scenes_neg. With a scenes override both files end in _<scenes joined by +>.csv.
"""
import contextlib, io, os, sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_test_block_bootstrap import (B, BLOCK_S, SEED, block_counts, fixed_blocks, handoff_blocks, idtp, intervals,  # noqa: E402
                                     jk_se, jk_values, studentized)
from m3_test_bootstrap import boot as scene_boot  # noqa: E402
from m3_test_table import one  # noqa: E402
from m4_run import FPS, parse, run_scene  # noqa: E402
from m4_test_table import scene_list, scene_rows, y  # noqa: E402
from cnt import ROOT  # noqa: E402

# (row, reference). Per hand-off setting (full / plain):
#   ours (em = pseudo-label topology + bonus) vs appearance only, vs the oracle topology + bonus, vs each competitor
#   topology + bonus (same scoring); oracle + bonus vs appearance only;
#   bonus vs gate on the same topology (oracle, ours): gate with the thesis alpha (*_gate_*) and with the tuned alpha
#   (*_gatea_*), so that the bonus is not only compared with an untuned gate.
#   the tuned gate vs appearance only (ours, oracle): does gating on a learned topology fall below the appearance baseline.
# Plain only: ours vs the competitors as published (their own scoring); bonus vs gate on the competitor topologies
#   (their gate = the published rows cho, lin_all, lin_gt).
# Pipeline check, no new result: the two differences already unblinded in M3 (A01 - A00, A04 - A01 of m3-oracle-v7).
PAIRS = [(g + sn, ref + sn) for sn in ['full', 'plain'] for g, ref in [
    ('em_', 'a01_'), ('em_', 'oracle_bonus_'), ('em_', 'cho_bonus_'), ('em_', 'lin_all_bonus_'), ('em_', 'lin_gt_bonus_'),
    ('oracle_bonus_', 'oracle_gate_'), ('em_', 'em_gate_'), ('oracle_bonus_', 'a01_'),
    ('oracle_bonus_', 'oracle_gatea_'), ('em_', 'em_gatea_'), ('em_gatea_', 'a01_'), ('oracle_gatea_', 'a01_')]
] + [('em_plain', 'cho'), ('em_plain', 'lin_all'), ('em_plain', 'lin_gt'),
     ('cho_bonus_plain', 'cho'), ('lin_all_bonus_plain', 'lin_all'), ('lin_gt_bonus_plain', 'lin_gt'),
     ('a01_full', 'a00'), ('oracle_gate_full', 'a01_full'),
     # sensitivity, report 11.9: Cho with the wider histogram bin (config cho_wide, mandatory from m4-v5), the pairs
     # that hold a Cho row; reported next to the cho pairs, not part of the confirmatory list (PREREG_m4_test.md)
     ('em_full', 'chow_bonus_full'), ('em_plain', 'chow_bonus_plain'), ('em_plain', 'chow'), ('chow_bonus_plain', 'chow')]


def scene_data(s, sp, gtc, m3, cfg, names, saved):
    """One scene -> {(L, s, camera set, row): (matches, n_gt, n_pred, hand-off counts, fixed-matching IDTP) per block}.
    saved: metrics of the scene's m4_run record; the recomputed predictions must reproduce its counts exactly."""
    with contextlib.redirect_stdout(io.StringIO()):
        gt, tr, pids = run_scene(s, sp, gtc, m3, cfg, {})
    out = {}
    for cs, cams in sp['camera_sets'].items():
        for name in names:
            pid = pids[cs][name]
            pred = gt.assign(id=gt.tracklet_id.map(pid))
            sg, sh = saved[cs][name]['global'], saved[cs][name]['handoff']
            for L in BLOCK_S:
                c, ng, npd = block_counts(gt, pred, cams, L * FPS)
                h, fx = handoff_blocks(tr, pid, cams, L * FPS, len(ng)), fixed_blocks(c, len(ng))
                out[(L, s, cs, name)] = (c, ng, npd, h, fx)
                assert (idtp(c, np.ones(len(ng))), ng.sum(), npd.sum()) == (sg['idtp'], sg['n_gt'], sg['n_pred']), (s, cs, name)
                assert fx.sum() == sg['idtp'], (s, cs, name)
                want = [round(sh['precision'] * sh['n_pred_pairs']), round(sh['recall'] * sh['n_gt_pairs']), sh['n_pred_pairs'],
                        sh['n_gt_pairs']]
                assert h.sum(axis=1).tolist() == want, (s, cs, name)
    return out


def boot(data, scenes, css, pairs, n_boot=B):
    """m3_test_block_bootstrap.main from its 'rng = ...' line on, for any scenes / camera sets / rows -> DataFrame."""
    names = sorted({x for p in pairs for x in p})
    rng = np.random.default_rng(SEED)
    out = []
    for L in BLOCK_S:
        nbs = {s: len(data[(L, s, css[0], names[0])][1]) for s in scenes}   # same frames for every row
        draws = [{s: np.bincount(rng.integers(0, nbs[s], nbs[s]), minlength=nbs[s]).astype(float) for s in scenes}
                 for _ in range(n_boot)]
        for cs in css:
            def pooled(grp, w):
                tp_, ng_, np_, h_, fx_ = 0.0, 0.0, 0.0, np.zeros(4), 0.0
                for s in scenes:
                    c, ng, npd, h, fx = data[(L, s, cs, grp)]
                    tp_ += idtp(c, w[s]); ng_ += ng @ w[s]; np_ += npd @ w[s]; h_ += h @ w[s]; fx_ += fx @ w[s]
                hp, hr = (h_[0] / h_[2] if h_[2] else 0.0), (h_[1] / h_[3] if h_[3] else 0.0)
                return 2 * tp_ / (ng_ + np_), (2 * hp * hr / (hp + hr) if hp + hr else 0.0), 2 * fx_ / (ng_ + np_)
            obs = {g: pooled(g, {s: np.ones(nbs[s]) for s in scenes}) for g in names}
            rep = [{g: pooled(g, w) for g in names} for w in draws]
            jw = []   # delete-one-block jackknife weights
            for s0 in scenes:
                for j in range(nbs[s0]):
                    w = {s: np.ones(nbs[s]) for s in scenes}
                    w[s0][j] = 0.0
                    jw.append(w)
            jk = [{g: pooled(g, w) for g in names} for w in jw]
            jk0 = jk_values(pooled, {s: np.ones(nbs[s]) for s in scenes}, names)
            jkb = [jk_values(pooled, w, names) for w in draws]   # nested jackknife: the slow part
            for g, ref in pairs:
                for k, name in enumerate(['idf1', 'handoff_f1', 'idf1_fixed']):
                    b = np.array([r[g][k] - r[ref][k] for r in rep])
                    th = obs[g][k] - obs[ref][k]
                    f = lambda v: v[g][k] - v[ref][k]  # noqa: E731
                    out.append({'block_s': L, 'camera_set': cs, 'comparison': f'{g}-{ref}', 'metric': name, 'observed': th,
                                **intervals(th, b, np.array([r[g][k] - r[ref][k] for r in jk])),
                                **studentized(th, jk_se(jk0, f), b, np.array([jk_se(v, f) for v in jkb])),
                                'share_gt0': float((b > 0).mean()), 'B': n_boot, 'n_jackknife': len(jk)})
            print('block', L, cs, 'done', flush=True)
    return pd.DataFrame(out)


def scene_level(saved, css, pairs):
    """saved: {scene: metrics of its m4_run record} -> table of m3_test_bootstrap.boot per camera set."""
    t = pd.DataFrame([r for s, m in saved.items() for r in scene_rows(s, m, css)])
    return pd.concat([scene_boot(t[t.camera_set == cs], pairs).assign(camera_set=cs) for cs in css], ignore_index=True)


def scene_cols(res, sc):
    """Appends the per-scene differences of the scene-level table sc and their signs to the block table res."""
    dc = [c for c in sc if c.startswith('diff_')]
    sc = pd.concat([sc, sc[sc.metric == 'idf1'].assign(metric='idf1_fixed')])[['camera_set', 'comparison', 'metric'] + dc]
    res = res.merge(sc, on=['camera_set', 'comparison', 'metric'], how='left', validate='m:1')
    return res.assign(scenes_pos=(res[dc] > 0).sum(axis=1), scenes_neg=(res[dc] < 0).sum(axis=1))


def run(scenes, sp, gtc, m3, cfg, saved, pairs=PAIRS, n_boot=B):
    """saved: {scene: metrics of its m4_run record} -> (block table with the scene columns, scene-level table)."""
    css, names = list(sp['camera_sets']), sorted({x for p in pairs for x in p})
    missing = sorted({n for s in scenes for cs in css for n in names if n not in saved[s][cs]})
    assert not missing, f'rows not in the run records: {missing}'
    sc = scene_level({s: saved[s] for s in scenes}, css, pairs)
    data = {}
    for s in scenes:
        data.update(scene_data(s, sp, gtc, m3, cfg, names, saved[s]))
        assert len({(k[0], len(v[1])) for k, v in data.items() if k[1] == s}) == len(BLOCK_S), \
            f'{s}: block counts differ between rows / camera sets'   # boot would fail on it only after the first camera set
        print(s, 'counts ok', flush=True)
    return scene_cols(boot(data, scenes, css, pairs, n_boot), sc), sc


def main(version=None, scenes=None):
    sp, gtc, m3, cfg = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    assert version in (None, cfg['version']), (version, cfg['version'])
    scenes, tag = scene_list(scenes, sp)
    if ('draft' in cfg['version'] or 'controls' not in cfg) and set(scenes) & set(scene_list(None, sp)[0]):
        sys.exit('test scenes: only the frozen config with controls (after the pre-registration)')
    saved = {s: one(f"*_m4_run_{s}_{cfg['version']}") for s in scenes}   # all records must exist before any computation
    res, sc = run(scenes, sp, gtc, m3, cfg, saved)
    sc.to_csv(os.path.join(ROOT, 'reports', f"m4_test_bootstrap_{cfg['version']}{tag}.csv"), index=False)
    res.to_csv(os.path.join(ROOT, 'reports', f"m4_test_block_bootstrap_{cfg['version']}{tag}.csv"), index=False)
    dc = [c for c in res if c.startswith('diff_')]
    for (L, m), r in res.groupby(['block_s', 'metric']):
        print('== block', L, 's |', m)
        print(r[['camera_set', 'comparison', 'observed', *dc, 'p2.5', 'p97.5', 'basic_lo', 'basic_hi', 'bca_lo', 'bca_hi',
                 'bca_reliable', 'stud_lo', 'stud_hi', 'se_jack', 'n_t_dropped']].round(4).to_string(index=False))


def selftest():
    names = sorted({x for p in PAIRS for x in p})
    assert len(PAIRS) == len(set(PAIRS)) == 36 and len(names) == 27
    # control row names against the naming rules of m4_run (no config needed; parse asserts the scoring)
    for n in set(names) - {'cho', 'chow', 'lin_all', 'lin_gt', 'em_full', 'em_plain'}:
        top, _, sn = parse(n)
        assert top in ('a00', 'a01', 'oracle', 'em', 'cho', 'chow', 'lin_all', 'lin_gt') and (sn in ('full', 'plain') or n == 'a00'), n
    cfg = y('m4.yaml')   # the control rows exist from m4-v5 on
    for cs, rows in cfg.get('controls', {}).items():
        assert set(names) <= set(cfg['min_score'][cs]) | set(rows), cs
    # two scenes, one camera, 2 people x 8 frames, blocks of 2 frames; row q splits person 1 at frame 6 in scene x only
    gt = pd.DataFrame({'cam': 'c01', 'frame': list(range(8)) * 2, 'id': [1] * 8 + [2] * 8, 'x': [0] * 8 + [100] * 8,
                       'y': 0.0, 'w': 10.0, 'h': 10.0})
    hp = np.zeros((4, 4))
    hp[:, 0] = 1   # row p: one predicted pair = the one GT pair, in block 0; row q predicts none
    data, saved = {}, {}
    for s, split in [('x', [1] * 6 + [3] * 2), ('y', [1] * 8)]:
        for name, ids, h in [('p', [1] * 8, hp), ('q', split, np.zeros((4, 4)))]:
            c, ng, npd = block_counts(gt, gt.assign(id=ids + [2] * 8), None, 2)
            for L in BLOCK_S:
                data[(L, s, 'c', name)] = (c, ng, npd, h, fixed_blocks(c, 4))
            saved.setdefault(s, {'c': {}})['c'][name] = {
                'global': {'idtp': int(idtp(c, np.ones(4))), 'n_gt': 16, 'n_pred': 16, 'idf1': idtp(c, np.ones(4)) / 16},
                'handoff': {'precision': h[0, 0], 'recall': h[1, 0], 'f1': h[0, 0], 'n_pred_pairs': int(h[2, 0]),
                            'n_gt_pairs': 1}}
    with contextlib.redirect_stdout(io.StringIO()):
        res = boot(data, ['x', 'y'], ['c'], [('p', 'q')], 20)
        again = boot(data, ['x', 'y'], ['c'], [('p', 'q')], 20)
    pd.testing.assert_frame_equal(res, again)   # seeded
    r = res.set_index(['block_s', 'metric'])
    assert len(res) == 2 * 3 and (res.B == 20).all() and (res.n_jackknife == 8).all()
    assert r.loc[(30, 'idf1'), 'observed'] == r.loc[(30, 'idf1_fixed'), 'observed'] == 2 / 32
    assert r.loc[(30, 'handoff_f1'), 'observed'] == 1
    # idf1_fixed is linear in the block weights: its replicates recomputed from the draw protocol (per L: B draws, per draw
    # one draw per scene in order) give the same percentiles
    rng, fx = np.random.default_rng(SEED), {(s, n): data[(30, s, 'c', n)][4] for s in 'xy' for n in 'pq'}
    for L in BLOCK_S:
        b = []
        for _ in range(20):
            w = {s: np.bincount(rng.integers(0, 4, 4), minlength=4) for s in 'xy'}
            b.append(sum((fx[s, 'p'] - fx[s, 'q']) @ w[s] for s in 'xy') / sum(4 * w[s].sum() for s in 'xy'))
        assert np.allclose(np.percentile(b, [2.5, 97.5]), r.loc[(L, 'idf1_fixed'), ['p2.5', 'p97.5']].to_numpy(float), atol=1e-15)
    sc = scene_level(saved, ['c'], [('p', 'q')])
    out = scene_cols(res, sc)
    assert list(out.columns[:len(res.columns)]) == list(res.columns) and len(out) == len(res)   # appended only
    out = out.set_index(['block_s', 'metric'])
    for m in ['idf1', 'idf1_fixed']:
        assert out.loc[(60, m), ['diff_x', 'diff_y', 'scenes_pos', 'scenes_neg']].tolist() == [0.125, 0.0, 1, 0]
    assert out.loc[(30, 'handoff_f1'), ['diff_x', 'diff_y', 'scenes_pos', 'scenes_neg']].tolist() == [1.0, 1.0, 2, 0]
    assert sc.set_index('metric').loc['idf1', 'observed'] == r.loc[(30, 'idf1'), 'observed']   # block and scene level agree
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main(*sys.argv[1:3])
