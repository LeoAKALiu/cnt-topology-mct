"""M4 controls for the gate-vs-bonus comparison (diagnostic, tune only; PLAN_next_20261115.md stage 1 items 2-4).

Usage: PYTHONPATH=src python -P scripts/m4_controls.py [--selftest | --check | --summary | --cho-wide <config>]
Leave-one-tune-scene-out with the frozen configs/m4.yaml values, as scripts/m4_ablate.py (nothing is written back).
Rows added to the m4_ablate grid:
  gate, alpha   oracle / em topology with the A04 gate scoring alpha*cos + (1-alpha)*Aff_st for alpha in ALPHA.
                m4_ablate only has the thesis value 0.6 (never tuned) while the bonus weight lam was tuned. On the gated
                pairs this score is proportional to cos + lam*Aff_st with lam = (1-alpha)/alpha (0.95 <-> 0.053), so a
                tuned gate differs from bonus only in dropping the pairs off the topology; alpha 1 = gate only, score cos.
  none          A01 (cos on the candidate set of the setting, lam 0): the reference the bonus rows fall back to.
  em_shuffled   placebo, setting full: the em topology with its destination nodes permuted among the edges (same edge
                objects, i.e. same number of edges, time models, p, signs, and the same out- / in-degree per node; node
                pairs random). It also moves most self (re-entry) edges onto cross-camera pairs.
  em_shuffled_cross   placebo, both settings: self edges stay, only the cross-camera edges get permuted destinations
                and must stay cross-camera -> isolates the content of the cross-camera node pairs.
                Both: bonus scoring, lam in LAM_EM (the grid ours was picked from) for SEEDS, and SEEDS_POINT more
                permutations at ours' frozen lam / min_score only. n_same = shuffled edges that hit a real em node pair,
                n_bonus = candidate pairs that get a bonus (n_bonus_em: with the real em topology).
  cho / lin_*   bonus scoring at lam below the m4_ablate grid (LAM_LOW): several of their picks sat on its lower edge 0.05.
min_score grid: the full m4_ablate grid for the gate rows (their score scale changes with alpha); GRID_BONUS for the
bonus rows (every m4_ablate bonus pick is in 0.8-0.9). A threshold that removes no more pairs than the previous one
gives the same assignment, so its result is copied instead of recomputed.
Writes reports/m4_controls_grid_<version>.csv after every finished job; --summary re-prints the summary from it.
--cho-wide <config under configs/>: only Cho with that config's cho_wide values (report 11.9: bin_s 3 s; every other
Cho value as frozen), topology 'chow': its raw row (plain protocol, G * S as the cho row, min_score on GRID) and its
bonus rows (lam in LAM_LOW + m4_ablate's LAM, min_score on GRID_BONUS = the grid the cho bonus rows were picked from).
Writes reports/m4_controls_chow_grid_<version>.csv.
--check: s10 / cams11 only, alpha 0.6 only -> the oracle / em gate rows must equal reports/m4_ablate_grid_<version>.csv
(2026-11-15: IDF1 and edge counts identical, hand-off P / R / F1 within 1.2e-16).
"""
import os, sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2_reference_topology import topo  # noqa: E402
from m3_oracle_topo_only import load_ep  # noqa: E402
from m4_ablate import FPS, GRID, LAM, Scaled, bonus, y  # noqa: E402
from m4_em import fit as em_fit, options  # noqa: E402
from m4_tune_lin import adjacency  # noqa: E402
from cnt import ROOT, assoc, cho, evaluate, lin, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run, git  # noqa: E402

ALPHA = [0.5, 0.7, 0.8, 0.9, 0.95, 1.0]
LAM_EM = [0.05, 0.1, 0.2, 0.3]
LAM_LOW = [0.01, 0.02]
SEEDS = [0, 1, 2]
SEEDS_POINT = list(range(3, 20))
GRID_BONUS = [0.75, 0.8, 0.85, 0.9, 0.95]
COLS = ['camera_set', 'setting', 'topology', 'scoring', 'alpha', 'lam', 'seed']
cam = lambda n: n.split('#')[0]  # noqa: E731


def shuffled(tp, rng, cross_only=False):
    """the edges of tp on random node pairs: destination nodes permuted among the edges, then conflicts (a repeated
    pair) repaired by random swaps, so the number of edges and every node's out- / in-degree are kept.
    cross_only: self edges (same camera) stay as they are; the others are permuted among themselves and stay cross-camera."""
    src, dst0 = [a for a, _ in tp], [b for _, b in tp]
    idx = [i for i in range(len(src)) if not (cross_only and cam(src[i]) == cam(dst0[i]))]
    dst = list(dst0)
    for i, j in zip(idx, rng.permutation(idx).tolist()):
        dst[i] = dst0[j]
    fixed = {(src[i], dst[i]) for i in set(range(len(src))) - set(idx)}
    for _ in range(100000):
        seen, bad = set(fixed), []
        for i in idx:
            k = (src[i], dst[i])
            if k in seen or (cross_only and cam(k[0]) == cam(k[1])):
                bad.append(i)
            seen.add(k)
        if not bad:
            break
        i, j = bad[0], idx[int(rng.integers(len(idx)))]
        dst[i], dst[j] = dst[j], dst[i]
    out = dict(zip(zip(src, dst), tp.values()))
    assert not bad and len(out) == len(tp), 'shuffle did not converge'
    return out


def job(arg):
    s, cs, alphas, placebo, *wide = arg   # wide: [cho_wide values] -> only the chow rows
    sp, gtc, m3, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    tr, d = load_ep(s)
    gt = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hs = [h for h in tune if h != s]
    hist = [load_ep(h)[0] for h in hs]
    gms = nodes.fit(hist)
    hn = [nodes.label(gms, h) for h in hist]
    hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
    hf, feat = [reid.load(h) for h in hs], reid.load(s)
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    rows = []

    def ev(S, grid, **key):
        last = None   # (pairs kept, result): thresholds are ascending, same count -> same score matrix -> same result
        for thr in grid:
            n = int((S >= thr).sum()) if thr > 0 else int((S > 0).sum())
            if last is None or n != last[0]:
                ids = assoc.link(t, S, thr)
                pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
                pid = pid.fillna(ids.astype(str))
                m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']
                h = evaluate.handoff_prf(tr, pid, cams=cams)
                last = (n, {'idf1': m['idf1'], 'handoff_p': h['precision'], 'handoff_r': h['recall'], 'handoff_f1': h['f1'],
                            'h_pred': h['n_pred_pairs'], 'h_gt': h['n_gt_pairs'], 'recall_overlap': h['recall_overlap'],
                            'recall_nonoverlap': h['recall_nonoverlap']})
            rows.append({'scene': s, 'camera_set': cs, 'alpha': np.nan, 'lam': 0.0, 'seed': -1, **key, 'min_score': thr, **last[1]})

    def ev_bonus(A, g, lams, grid, **key):
        for lam in lams:
            ev(bonus(A, g, lam), grid, scoring='bonus', lam=lam, n_bonus=int(((A > 0) & (g > 0)).sum()), **key)

    if wide:
        _, zones, _ = cho.infer(hc, hf, FPS, {**m4['cho_fixed'], **m4['cho'][cs], **wide[0]})
        g = assoc.gate(zones, t, FPS)
        ev((g > 0) * cho.sim(feat.loc[t.tracklet_id].to_numpy()), GRID, setting='plain', topology='chow', scoring='raw',
           n_edges=len(zones))
        for sn, st in m4['em_settings'].items():
            A = assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=st['reentry'], overlap=st['overlap'])[1]
            ev_bonus(A, g, LAM_LOW + LAM, GRID_BONUS, setting=sn, topology='chow', n_edges=len(zones))
        print(s, cs, 'done', len(rows), flush=True)
        return rows
    A = {}
    for k, (sn, st) in enumerate(m4['em_settings'].items()):
        cfg = {**m3, **st}
        r, o, w = st['reentry'], st['overlap'], (m3['w_p'], m3['w_t'])
        A[sn] = assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=r, overlap=o)[1]
        e = m4['em'][cs][sn]
        tps = {'oracle': assoc.fit(topo(hn, cams, nodes=True, self_loops=r, overlap=o)['pairs'], cfg),
               'em': em_fit([h.assign(gid=-1) for h in hn], hf, cams, {**cfg, **options(e)}, e['s0'], e['s0'], e['n_iter'],
                            e['lam'])[-1][0]}
        for name, tp in tps.items():
            for a in alphas:
                ev(assoc.scores(t, tp, cams, FPS, feat, a, w)[1], GRID, setting=sn, topology=name, scoring='gate',
                   alpha=a, n_edges=len(tp))
        if not placebo:
            continue
        ev(A[sn], GRID_BONUS, setting=sn, topology='none', scoring='bonus', n_edges=0)
        tp = tps['em']
        n_em = int(((A[sn] > 0) & (assoc.gate(tp, t, FPS, w) > 0)).sum())
        for name, co in [('em_shuffled_cross', True)] + ([('em_shuffled', False)] if r else []):   # plain has no self edges
            for seed in SEEDS + SEEDS_POINT:
                ts = shuffled(tp, np.random.default_rng([seed, tune.index(s), list(sp['camera_sets']).index(cs), k, co]), co)
                at = seed in SEEDS_POINT   # extra permutations: ours' frozen lam / min_score only
                ev_bonus(A[sn], assoc.gate(ts, t, FPS, w), [e['lam']] if at else LAM_EM,
                         [m4['min_score'][cs][f'em_{sn}']] if at else GRID_BONUS, setting=sn, topology=name, seed=seed,
                         n_edges=len(ts), n_same=len(set(ts) & set(tp)), n_bonus_em=n_em,
                         n_self=sum(cam(a) == cam(b) for a, b in ts))
    if placebo:   # opponents' bonus rows below the m4_ablate lam grid
        _, zones, _ = cho.infer(hc, hf, FPS, {**m4['cho_fixed'], **m4['cho'][cs]})
        gs = {'cho': (assoc.gate(zones, t, FPS), len(zones))}
        for an, pairs in adjacency(cams, hist, m3).items():
            zones, _ = lin.infer(hc, hf, FPS, {**m4['lin_fixed'], **m4['lin'][cs][an]}, pairs)
            gs[f'lin_{an}'] = (assoc.gate({k: Scaled(v) for k, v in zones.items()}, t, FPS), len(zones))
        for name, (g, n) in gs.items():
            for sn in A:
                ev_bonus(A[sn], g, LAM_LOW, GRID_BONUS, setting=sn, topology=name, n_edges=n)
    print(s, cs, 'done', len(rows), flush=True)
    return rows


def best(g, keys):
    """pick over keys + min_score by mean IDF1 across scenes (ties -> smaller values) -> (pick, mean idf1, mean handoff F1)."""
    m = g.groupby(keys + ['min_score'], dropna=False)[['idf1', 'handoff_f1']].mean().reset_index()
    m = m[m.idf1 >= m.idf1.max() - 1e-12].sort_values(keys + ['min_score']).iloc[0]
    return {k: float(m[k]) for k in keys + ['min_score']}, float(m.idf1), float(m.handoff_f1)


def summarise(metrics):
    m3, m4 = y('m3_oracle.yaml'), y('m4.yaml')
    g = pd.read_csv(os.path.join(ROOT, 'reports', f"m4_controls_grid_{m4['version']}.csv"))
    ab = pd.read_csv(os.path.join(ROOT, 'reports', f"m4_ablate_grid_{m4['version']}.csv")).assign(seed=-1)
    ab['alpha'] = np.where(ab.scoring.eq('gate') & ab.topology.isin(['oracle', 'em']), m3['alpha'], np.nan)
    for (cs, sn), gg in g.groupby(['camera_set', 'setting']):
        a = ab[(ab.camera_set == cs) & (ab.setting == sn)]
        a01 = best(gg[gg.topology == 'none'], ['lam'])
        metrics[f'{cs}_{sn}_a01'] = a01
        print(cs, sn, 'A01 | min_score %.2f IDF1 %.4f handoff F1 %.3f' % (a01[0]['min_score'], *a01[1:]))
        for name in ['oracle', 'em']:   # gate: thesis alpha vs the tuned alpha vs the bonus pick of m4_ablate
            q = lambda d, sc: d[(d.topology == name) & (d.scoring == sc)]  # noqa: E731
            fixed, tuned = best(q(a, 'gate'), ['alpha']), best(pd.concat([q(a, 'gate'), q(gg, 'gate')]), ['alpha'])
            bon = best(q(a, 'bonus'), ['lam'])
            metrics[f'{cs}_{sn}_{name}_gate'] = {'alpha_0.6': fixed, 'alpha_tuned': tuned, 'bonus': bon}
            print(cs, sn, name, '| gate alpha 0.6: IDF1 %.4f handoff F1 %.3f | gate alpha %.2f: %.4f %.3f | bonus: %.4f %.3f'
                  % (*fixed[1:], tuned[0]['alpha'], *tuned[1:], *bon[1:]))
        e, ms = m4['em'][cs][sn], m4['min_score'][cs][f'em_{sn}']
        real = a[(a.topology == 'em') & (a.scoring == 'bonus') & (a.lam == e['lam']) & (a.min_score == ms)]
        for name, pl in gg[gg.topology.str.startswith('em_shuffled')].groupby('topology'):
            at = pl[(pl.lam == e['lam']) & (pl.min_score == ms)].groupby('seed')[['idf1', 'handoff_f1']].mean()
            own = {int(sd): best(x, ['lam']) for sd, x in pl[pl.seed.isin(SEEDS)].groupby('seed')}
            cov = pl[['n_edges', 'n_same', 'n_self', 'n_bonus', 'n_bonus_em']].mean().round(1).to_dict()
            metrics[f'{cs}_{sn}_{name}'] = {'em_frozen': [real.idf1.mean(), real.handoff_f1.mean()], 'coverage': cov,
                                            'shuffled_at_em_pick': at.to_dict('index'), 'shuffled_own_pick': own}
            print(cs, sn, name, '| em at its pick: IDF1 %.4f handoff F1 %.3f | shuffled at the same lam / min_score, %d seeds: '
                  'IDF1 mean %.4f min %.4f max %.4f, handoff F1 mean %.3f | own pick (seeds %s): %s | %s'
                  % (real.idf1.mean(), real.handoff_f1.mean(), len(at), at.idf1.mean(), at.idf1.min(), at.idf1.max(),
                     at.handoff_f1.mean(), SEEDS, [round(v[1], 4) for v in own.values()], cov))
        for name in ['cho', 'lin_all', 'lin_gt']:   # opponents + bonus with the lam grid extended downward
            q0 = a[(a.topology == name) & (a.scoring == 'bonus')]
            p0, p1 = best(q0, ['lam']), best(pd.concat([q0[q0.min_score.isin(GRID_BONUS)], gg[gg.topology == name]]), ['lam'])
            metrics[f'{cs}_{sn}_{name}_bonus'] = {'m4_ablate_grid': p0, 'with_low_lam': p1}
            print(cs, sn, name, '+ bonus | m4_ablate pick lam %.2f: IDF1 %.4f handoff F1 %.3f | with lam %s: lam %.2f IDF1 %.4f handoff F1 %.3f'
                  % (p0[0]['lam'], *p0[1:], LAM_LOW, p1[0]['lam'], *p1[1:]))


def check():
    m4 = y('m4.yaml')
    g = pd.DataFrame(job(('s10', 'cams11', [0.6], False)))
    ref = pd.read_csv(os.path.join(ROOT, 'reports', f"m4_ablate_grid_{m4['version']}.csv"))
    k = ['scene', 'camera_set', 'setting', 'topology', 'scoring', 'min_score']
    j = g.merge(ref[ref.topology.isin(['oracle', 'em'])], on=k, suffixes=('', '_ref'))
    assert len(j) == len(g) == 80, (len(j), len(g))
    diff = {c: float((j[c] - j[c + '_ref']).abs().max()) for c in ['idf1', 'handoff_p', 'handoff_r', 'handoff_f1', 'n_edges']}
    print('max abs difference to the m4_ablate grid:', diff)
    assert max(diff.values()) < 1e-12, diff   # read_csv's default float parser can be 1 ulp off
    print('check ok')


def main():
    sp, gtc, m3, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    conf = {'protocol': 'leave-one-tune-scene-out', 'tune': tune, 'alpha_grid': ALPHA, 'lam_grid_placebo': LAM_EM,
            'lam_grid_low': LAM_LOW, 'seeds': SEEDS, 'seeds_point': SEEDS_POINT, 'min_score_grid_gate': GRID,
            'min_score_grid_bonus': GRID_BONUS, 'splits': sp['version'], 'gt_clean': gtc['version'],
            'oracle_procedure': m3['version'],   # modified tracked files at the start, if any (the run is then marked dirty)
            'modified_files': git('status', '--porcelain', '--untracked-files=no', '--', 'src', 'scripts', 'configs'), **m4}
    out = os.path.join(ROOT, 'reports', f"m4_controls_grid_{m4['version']}.csv")
    with Run(f"m4_controls_{m4['version']}", conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-ablation',
             stage='M4', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        rows = []
        with Pool(6) as pool:   # 12 processes ran out of memory in m4_ablate
            for r in pool.imap_unordered(job, [(s, cs, ALPHA, True) for s in tune for cs in sp['camera_sets']]):
                rows += r
                pd.DataFrame(rows).sort_values(['scene'] + COLS + ['min_score']).to_csv(out, index=False)
        summarise(run.metrics)


def cho_wide(cfg_name=None):
    if cfg_name is None:
        sys.exit('usage: m4_controls.py --cho-wide <config, path under configs/>')
    sp, gtc, m4, wide = y('splits.yaml'), y('gt_clean.yaml'), y('m4.yaml'), y(cfg_name)['cho_wide']
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    conf = {**m4, 'protocol': 'leave-one-tune-scene-out', 'tune': tune, 'cho_wide': wide, 'cho_wide_config': cfg_name,
            'lam_grid': LAM_LOW + LAM, 'min_score_grid_raw': GRID, 'min_score_grid_bonus': GRID_BONUS,
            'splits': sp['version'], 'gt_clean': gtc['version']}
    out = os.path.join(ROOT, 'reports', f"m4_controls_chow_grid_{m4['version']}.csv")
    with Run(f"m4_controls_chow_{m4['version']}", conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-ablation',
             stage='M4', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        rows = []
        with Pool(6) as pool:
            for r in pool.imap_unordered(job, [(s, cs, [], False, wide) for s in tune for cs in sp['camera_sets']]):
                rows += r
                pd.DataFrame(rows).sort_values(['scene'] + COLS + ['min_score']).to_csv(out, index=False)
        for (cs, sn, sc), x in pd.read_csv(out).groupby(['camera_set', 'setting', 'scoring']):
            p = run.metrics[f'{cs}_{sn}_{sc}'] = best(x, ['lam'])
            print(cs, sn, 'chow', sc, '| pick lam %.2f min_score %.2f | IDF1 %.4f handoff F1 %.3f'
                  % (p[0]['lam'], p[0]['min_score'], *p[1:]))


def selftest():
    tp = {('a#0', 'b#1'): 1, ('a#0', 'c#0'): 2, ('b#0', 'a#1'): 3, ('c#1', 'c#0'): 4}
    ts = shuffled(tp, np.random.default_rng(0))
    assert len(ts) == 4 and sorted(ts.values()) == [1, 2, 3, 4] and [a for a, _ in ts] == [a for a, _ in tp]
    assert sorted(b for _, b in ts) == sorted(b for _, b in tp)
    assert list(shuffled(tp, np.random.default_rng(0))) == list(ts)
    # a hub (out-degree 6 onto 3 destination nodes of camera h, 4 of them shared) + 30 more edges: repeated pairs are
    # certain after a plain permutation; the repair keeps all edges and both degree sequences. cross_only keeps self edges.
    hub = {**{('h#0', f'{c}#{i}'): 0 for c in 'xyz' for i in range(2)}, **{(f'{c}#{i}', f'h#{i % 3}'): 0 for c in 'pqrstuvwxy' for i in range(3)},
           ('h#1', 'h#2'): 9, ('x#0', 'x#1'): 9}
    for seed in range(20):
        for co in (False, True):
            ts = shuffled(hub, np.random.default_rng(seed), co)
            assert len(ts) == len(hub) and sorted(a for a, _ in ts) == sorted(a for a, _ in hub)
            assert sorted(b for _, b in ts) == sorted(b for _, b in hub)
            if co:
                assert ts[('h#1', 'h#2')] == ts[('x#0', 'x#1')] == 9 and sum(cam(a) == cam(b) for a, b in ts) == 2
    assert len({tuple(shuffled(hub, np.random.default_rng(s))) for s in range(5)}) > 1
    g = pd.DataFrame({'scene': ['s', 'u'] * 3, 'alpha': [0.6, 0.6, 0.8, 0.8, 0.8, 0.8], 'min_score': [0.5, 0.5, 0.5, 0.5, 0.6, 0.6],
                      'idf1': [.5, .5, .6, .6, .6, .6], 'handoff_f1': [.1] * 6})
    assert best(g, ['alpha']) == ({'alpha': 0.8, 'min_score': 0.5}, 0.6, 0.1)
    assert set(GRID_BONUS) <= set(GRID) and sorted(set(LAM_LOW + LAM)) == LAM_LOW + LAM
    print('selftest ok')


if __name__ == '__main__':
    {'--selftest': selftest, '--check': check, '--summary': lambda: summarise({}),
     '--cho-wide': lambda: cho_wide(*sys.argv[2:3])}.get((sys.argv[1:] + [''])[0], main)()
