"""Topology-completeness manipulation (PLAN_next_20261116.md 3.2 item 2): the oracle topology with edges deleted and / or
spurious edges added, scored as a hard gate and as an additive prior. Tune scenes only, leave-one-tune-scene-out, post-test
and exploratory; m4-v5 is not changed and no test / dev scene is read. Spec: reports/m4_completeness_spec_20261116.md
(committed with this file before the run).

    PYTHONPATH=src python -P reports/m4_completeness.py            -> reports/m4_completeness_grid_m4-comp-v1.csv
    PYTHONPATH=src python -P reports/m4_completeness.py --probe    s10 cams16, unmanipulated topology only: pass / fail against
                                                                   the existing oracle rows and timings (no metric shown or kept)
    PYTHONPATH=src python -P reports/m4_completeness.py --selftest

Per (held-out scene, camera set, setting): the oracle node-level topology of the other five scenes (as scripts/m4_ablate.py),
then the conditions of conditions(): base; del = a share p of the edges removed at random; add = q * |E| spurious cross-camera
edges (node pairs without a single history transition, each with the edge object of a random true cross-camera edge); both =
(0.4, 0.5); rare = the edges with the fewest history transitions removed first (ties in the random order of seed 0);
full only: del_self / del_signed / del_cross = every edge of one type removed. Within one seed the levels are nested
(prefixes of one random order). Every row carries the effective dose: gated pairs, gated GT hand-off pairs, edges by type. Per topology: gate alpha * cos + (1 - alpha) * Aff_st on its edges for ALPHA (cnt.assoc.scores, as
scripts/m4_controls.py) and the additive score cos + lam * Aff_st for LAM (scripts/m4_ablate.bonus), min_score on GRID.
A finished job is kept as a part file and reused by a rerun of the same runner. Kept under reports/ (src/, scripts/,
configs/ as frozen at 4a3f458).
"""
import json, os, sys, time
from multiprocessing import Pool

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
from m2_reference_topology import topo  # noqa: E402
from m3_oracle_topo_only import load_ep  # noqa: E402
from m4_ablate import GRID, LAM, bonus  # noqa: E402
from m4_em import FPS  # noqa: E402
from m4_tune_em import SETTINGS, y  # noqa: E402
from cnt import ROOT, assoc, evaluate, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run, git, sha256_file  # noqa: E402

VERSION = 'm4-comp-v1'
ALPHA = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]   # the alpha family of report 11.2
DELETE, ADD, BOTH, SEEDS = [0.2, 0.4, 0.6, 0.8], [0.25, 0.5, 1.0], (0.4, 0.5), list(range(5))
PARTS = os.path.join(ROOT, 'runs', f'm4_completeness_parts_{VERSION}')
OWN = ['reports/m4_completeness.py', 'reports/m4_completeness_spec_20261116.md', 'reports/m4_completeness_analysis.py']
KEY = ['scene', 'camera_set', 'setting', 'kind', 'p_del', 'q_add', 'seed', 'usage', 'h', 'min_score']
cam = lambda n: n.split('#')[0]  # noqa: E731


TYPES = ['self', 'signed', 'cross']


def etype(k, e):
    return 'self' if cam(k[0]) == cam(k[1]) else 'signed' if e.signed else 'cross'


def conditions(sn):
    """(kind, share of edges deleted, spurious edges per true edge, seed); seed -1 = no random draw of its own."""
    return [('base', 0.0, 0.0, -1)] + [('del', p, 0.0, s) for p in DELETE for s in SEEDS] + [('add', 0.0, q, s) for q in ADD for s in SEEDS] + \
           [('both', *BOTH, s) for s in SEEDS] + [('rare', p, 0.0, -1) for p in DELETE] + \
           ([(f'del_{t}', 1.0, 0.0, -1) for t in TYPES] if sn == 'full' else [])   # plain has cross edges only


def plan(tp, all_nodes, rng, seen=()):
    """one random order per seed, so that the levels of a seed are nested: edges to delete, spurious pairs, their donors."""
    keys = sorted(tp)
    cross = [k for k in keys if cam(k[0]) != cam(k[1])]
    cand = [(a, b) for a in all_nodes for b in all_nodes if cam(a) != cam(b) and (a, b) not in tp and (a, b) not in seen]
    n = round(max(ADD + [BOTH[1]]) * len(keys))
    assert len(cand) >= n and cross, (len(cand), n)
    return [keys[i] for i in rng.permutation(len(keys))], [cand[i] for i in rng.permutation(len(cand))[:n]], \
           [cross[i] for i in rng.integers(len(cross), size=n)]


def manipulate(tp, kind, p, q, pl):
    """-> (topology of one condition, deleted edges, added pairs); pl = plan() of the seed (seed 0's for rare; None for base)."""
    keys = sorted(tp)
    if kind.startswith('del_'):
        drop = {k for k in keys if etype(k, tp[k]) == kind[4:]}
    else:   # rare: fewest history transitions first, ties in the random order of the plan
        order = sorted(pl[0], key=lambda k: len(tp[k].dt)) if kind == 'rare' else pl[0] if pl else keys
        drop = set(order[:round(p * len(keys))])
    out = {k: e for k, e in tp.items() if k not in drop}
    add = pl[1][:round(q * len(keys))] if q else []
    for k, d in zip(add, pl[2] if add else []):
        out[k] = tp[d]   # a spurious edge: the edge object (time model, p, signed flag) of a true cross-camera edge
    return out, drop, set(add)


def n_rows():
    return sum(len(conditions(sn)) for sn in SETTINGS) * (len(ALPHA) + len(LAM)) * len(GRID)


def job(arg):
    s, cs, probe = arg
    part = os.path.join(PARTS, f'{s}_{cs}.csv')
    if not probe and os.path.exists(part):
        print(s, cs, 'part exists, reused', flush=True)
        return part
    sp, gtc, m3 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    assert s in tune
    tr, d = load_ep(s)
    gt = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hist = [load_ep(h)[0] for h in tune if h != s]
    gms = nodes.fit(hist)
    hn = [nodes.label(gms, h) for h in hist]   # the oracle topology reads the history identities (as m4_ablate)
    feat = reid.load(s)
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    rows, w = [], (m3['w_p'], m3['w_t'])
    gp = evaluate._adjacent_pairs(tr, 'gid', cams)   # GT hand-off pairs (a before b), for the share that passes each topology
    ix = pd.Series(np.arange(len(t)), t.tracklet_id)
    ga, gb, ends, starts = ix[gp.a].to_numpy(), ix[gp.b].to_numpy(), set(t.n_end), set(t.n_start)
    clock = {'score': 0.0, 'link': 0.0, 'idf1': 0.0, 'handoff': 0.0, 'n_eval': 0, 'n_cached': 0}
    # global IDF1 exactly as evaluate.id_measures(...)['global'], box matches computed once (as reports/m4_sym_select.py)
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

    def ev(S, **key):
        last = None   # thresholds ascend: the same number of kept pairs -> the same matrix after thresholding -> the same result
        for thr in GRID:
            n = int((S >= thr).sum()) if thr > 0 else int((S > 0).sum())
            if last is None or n != last[0]:
                t0 = time.time()
                ids = assoc.link(t, S, thr)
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

    for k, (sn, st) in enumerate(SETTINGS.items()):
        r, o = st['reentry'], st['overlap']
        A = assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=r, overlap=o)[1]
        pairs = topo(hn, cams, nodes=True, self_loops=r, overlap=o)['pairs']
        tp0 = assoc.fit(pairs, {**m3, **st})
        seen = {(x['src'], x['dst']) for x in pairs}   # node pairs with at least one history transition
        assert set(tp0) <= seen
        all_nodes = sorted(set(t.n_start) | set(t.n_end) | {x for e in tp0 for x in e})
        plans = {sd: plan(tp0, all_nodes, np.random.default_rng([sd, tune.index(s), list(sp['camera_sets']).index(cs), k]), seen) for sd in SEEDS}
        n_trans = sum(len(e.dt) for e in tp0.values())
        for kind, p, q, sd in ([('base', 0.0, 0.0, -1)] if probe else conditions(sn)):
            tp, drop, add = manipulate(tp0, kind, p, q, plans[0] if kind == 'rare' else plans.get(sd))
            t0 = time.time()
            G = assoc.gate(tp, t, FPS, w)
            key = {'setting': sn, 'kind': kind, 'p_del': p, 'q_add': q, 'seed': sd, 'n_edges0': len(tp0), 'n_edges': len(tp), 'n_del': len(drop),
                   'n_add': len(add), **{f'n_del_{ty}': sum(etype(e, tp0[e]) == ty for e in drop) for ty in TYPES},
                   'share_trans_del': sum(len(tp0[e].dt) for e in drop) / n_trans, 'n_add_live': sum(a in ends and b in starts for a, b in add),
                   'n_gated': int((G > 0).sum()), 'n_gt_gated': int((G[ga, gb] > 0).sum()), 'n_gt_pairs': len(gp),
                   'n_bonus': int(((A > 0) & (G > 0)).sum())}
            assert len(tp) == len(tp0) - len(drop) + len(add)
            mats = [('gate', a, assoc.scores(t, tp, cams, FPS, feat, a, w)) for a in ALPHA]   # as scripts/m4_controls.py
            clock['score'] += time.time() - t0
            for u, h, (tt, S) in mats:
                assert tt.tracklet_id.equals(t.tracklet_id)
                ev(S, usage=u, h=h, **key)
            for lam in LAM:
                ev(bonus(A, G, lam), usage='add', h=lam, **key)
    if probe:
        return rows, {k: round(v, 1) for k, v in clock.items()}
    g = pd.DataFrame(rows)
    assert len(g) == n_rows() and not g.duplicated(KEY).any(), len(g)
    g.to_csv(part + '.tmp', index=False)
    os.replace(part + '.tmp', part)
    print(s, cs, 'done', len(rows), {k: round(v) for k, v in clock.items()}, flush=True)
    return part


def old_oracle():
    """the existing oracle rows (m4_ablate: gate at alpha 0.6 and the additive rows; m4_controls: the other alphas)."""
    R = lambda f: pd.read_csv(os.path.join(ROOT, 'reports', f))  # noqa: E731
    a, c = R('m4_ablate_grid_m4-v4.csv'), R('m4_controls_grid_m4-v4.csv')
    a, c = a[a.topology == 'oracle'], c[(c.topology == 'oracle') & (c.scoring == 'gate')]
    return pd.concat([a[a.scoring == 'gate'].assign(usage='gate', h=0.6), a[a.scoring == 'bonus'].assign(usage='add', h=lambda d: d.lam),
                      c.assign(usage='gate', h=lambda d: d.alpha)])[['scene', 'camera_set', 'setting', 'usage', 'h', 'min_score', 'idf1', 'handoff_f1', 'n_edges']]


def same_as_old(g):
    """the base rows of g against the existing oracle rows -> (ok, rows compared)."""
    b = g[g.kind == 'base']
    m = b.merge(old_oracle(), on=['scene', 'camera_set', 'setting', 'usage', 'h', 'min_score'], suffixes=('', '_old'))
    ok = len(m) == len(b) and (m.n_edges == m.n_edges_old).all() and (m.idf1 - m.idf1_old).abs().max() < 1e-12 \
        and (m.handoff_f1 - m.handoff_f1_old).abs().max() < 1e-12
    return bool(ok), len(m)


def probe():
    t0 = time.time()
    rows, clock = job(('s10', 'cams16', True))
    ok, n = same_as_old(pd.DataFrame(rows))
    print('probe s10 cams16, unmanipulated oracle topology | rows equal m4_ablate / m4_controls:', 'PASS' if ok else 'FAIL', n,
          '| seconds', clock, '| wall', round(time.time() - t0))
    assert ok and n == 2 * (len(ALPHA) + len(LAM)) * len(GRID)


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
    procs = int(os.environ.get('CNT_PROCS', 4))
    conf = {'version': VERSION, 'post_test': True, 'protocol': 'leave-one-tune-scene-out', 'tune': tune, 'alpha_grid': ALPHA, 'lam_grid': LAM,
            'min_score_grid': GRID, 'delete': DELETE, 'add': ADD, 'both': list(BOTH), 'seeds': SEEDS, 'processes': procs,
            'runner_sha256': sha, 'parts': PARTS, 'splits': sp['version'], 'gt_clean': gtc['version'], 'oracle_procedure': m3['version'],
            'm4_version': m4['version']}
    with Run(f'm4_completeness_{VERSION}', conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-posttest', stage='M4',
             gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        args = [(s, cs, False) for s in tune for cs in sp['camera_sets']]
        with Pool(procs) as pool:   # a failed job does not stop the others; its part is missing
            res = [pool.apply_async(job, (a,)) for a in args]
            bad = []
            for a, r in zip(args, res):
                try:
                    r.get()
                except Exception as ex:   # noqa: BLE001
                    bad.append((a[0], a[1], repr(ex)[:300]))
        assert not bad, f'{len(bad)} job(s) failed, their parts are missing; rerun the same command: {bad}'
        g = pd.concat([pd.read_csv(os.path.join(PARTS, f'{a[0]}_{a[1]}.csv')) for a in args], ignore_index=True)
        assert len(g) == len(args) * n_rows() and not g.duplicated(KEY).any(), len(g)
        g.to_csv(os.path.join(ROOT, 'reports', f'm4_completeness_grid_{VERSION}.csv'), index=False)
        run.metrics['rows'] = len(g)
        print('rows', len(g), g.groupby(['camera_set', 'setting', 'kind']).size().to_dict())


def selftest():
    class E:   # stand-in for cnt.assoc.Edge: only dt is read here
        def __init__(self, n):
            self.dt = np.zeros(n)
    tp = {(f'c0{i}#0', f'c0{j}#0'): E(1 + i + j) for i in range(1, 5) for j in range(1, 5)}   # 16 edges, 4 of them self edges
    nodes_ = sorted({x for k in tp for x in k} | {'c05#0', 'c06#0', 'c07#0'})
    for e in tp.values():
        e.signed = False
    pl = plan(tp, nodes_, np.random.default_rng(0), seen={('c01#0', 'c05#0')})
    assert ('c01#0', 'c05#0') not in pl[1] and len(pl[1]) == 16
    sizes = []
    for p in [0.0] + DELETE:
        out, drop, add = manipulate(tp, 'del', p, 0.0, pl)
        sizes.append(set(out))
        assert len(drop) == round(p * 16) and not add and len(out) == 16 - len(drop)
    assert all(b <= a for a, b in zip(sizes, sizes[1:]))                      # deletion levels of a seed are nested
    prev = set()
    for q in ADD:
        out, drop, add = manipulate(tp, 'add', 0.0, q, pl)
        new = set(out) - set(tp)
        assert not drop and add == new and len(new) == round(q * 16) and prev <= new and all(cam(a) != cam(b) for a, b in new)
        prev = new
    out, drop, add = manipulate(tp, 'both', *BOTH, pl)
    assert (len(drop), len(add)) == (round(.4 * 16), round(.5 * 16)) and len(out) == 16 - len(drop) + len(add)
    out, drop, _ = manipulate(tp, 'rare', 0.2, 0.0, pl)
    assert len(drop) == 3 and max(len(tp[k].dt) for k in drop) <= min(len(e.dt) for e in out.values())   # rarest first
    assert manipulate(tp, 'base', 0.0, 0.0, None)[0] == tp
    out, drop, _ = manipulate(tp, 'del_self', 1.0, 0.0, None)
    assert len(drop) == 4 and all(cam(a) != cam(b) for a, b in out) and not manipulate(tp, 'del_signed', 1.0, 0.0, None)[1]
    c, cp = conditions('full'), conditions('plain')
    assert len(cp) == 1 + 5 * (len(DELETE) + len(ADD) + 1) + len(DELETE) == 45 and len(c) == 48 and len(set(c)) == 48 and n_rows() == 93 * 12 * 20
    assert len(GRID) == 20 and LAM == [0.05, 0.1, 0.2, 0.3, 0.5] and len(ALPHA) == 7
    print('selftest ok')


if __name__ == '__main__':
    selftest() if '--selftest' in sys.argv else probe() if '--probe' in sys.argv else main()
