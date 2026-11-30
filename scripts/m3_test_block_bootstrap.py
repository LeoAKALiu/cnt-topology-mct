"""Within-scene block bootstrap of the M3 test differences (m3-oracle-v5), paired across groups.

Usage: PYTHONPATH=src python -P scripts/m3_test_block_bootstrap.py [version=m3-oracle-v5 | --selftest]
(run_scene recomputes with configs/m3_oracle.yaml, whose version must match)
Predictions are recomputed with the frozen config through m3_oracle_topo_only.run_scene (deterministic) and checked
against the saved test run records (IDTP, n_gt, n_pred must match exactly). Each test scene's frames are cut into blocks
of BLOCK_S seconds; a replicate draws, independently per scene, as many blocks as the scene has, with replacement.
IDF1: per block, the (GT id, predicted id) IoU >= 0.5 match counts of cnt.evaluate are kept; a replicate sums them with the
block multiplicities and re-runs the one-to-one identity matching (Hungarian), so the matching is redone, not fixed.
Hand-off: predicted / GT adjacent pairs are assigned to the block of the second tracklet's start.
The same block draw is used for every group (paired differences). Pooled over scenes as in m3_test_table.py.
This measures sampling variation of time segments INSIDE these 3 scenes, not generalisation to other scenes.
Intervals (95%): percentile; basic (reverse percentile, 2*observed - percentiles); BCa (Efron 1987) with bias z0 from the
share of replicates below the observed difference and acceleration from a delete-one-block jackknife (all blocks of all
scenes, paired, matching redone). BCa is flagged unreliable when z0 is infinite (every replicate on one side) or its
quantile levels fall outside [0.005, 0.995] (fewer than 5 of the B replicates beyond them).
Studentized (bootstrap-t): t* = (theta* - observed) / se*, interval [observed - t*_97.5 se, observed - t*_2.5 se]; se and
every se* are stratified delete-one-block jackknife SEs (per scene, matching redone; inside a replicate one drawn copy is
deleted at a time). Replicates with se* = 0 cannot be studentized and are counted (n_t_dropped).
idf1_fixed (block-decomposable identity metric, 2026-11-11): the one-to-one identity matching is computed ONCE on the full
sequence (as cnt.evaluate does) and held fixed; IDTP is then a per-block sum of the matches that agree with it, so the
metric is linear in the block weights. On the original data it equals the official IDF1 exactly; its bootstrap measures
time-segment variation with the identity correspondence held fixed (matching variability excluded).
Writes reports/m3_test_block_bootstrap_<version>.csv.
"""
import contextlib, glob, io, json, os, sys

import numpy as np
import pandas as pd
import yaml
from scipy.optimize import linear_sum_assignment
from scipy.stats import norm

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_oracle_topo_only import FPS, run_scene  # noqa: E402
from m3_test_bootstrap import PAIRS  # noqa: E402
from m3_test_table import GROUPS  # noqa: E402
from cnt import ROOT, evaluate  # noqa: E402

BLOCK_S = [30, 60]   # 30 s primary, fixed before looking at results; 60 s as a sensitivity check
B, SEED = 1000, 0


def block_counts(gt, pred, cams, L):
    """-> (matches: DataFrame block, gi, pi, n; n_gt per block; n_pred per block); ids as integer codes."""
    g, p = evaluate._prep(gt, cams, 1, 0), evaluate._prep(pred, cams, 1, 0)
    m = g.merge(p, on=['cam', 'frame'], suffixes=('_g', '_p'))
    ix = (np.minimum(m.x_g + m.w_g, m.x_p + m.w_p) - np.maximum(m.x_g, m.x_p)).clip(lower=0)
    iy = (np.minimum(m.y_g + m.h_g, m.y_p + m.h_p) - np.maximum(m.y_g, m.y_p)).clip(lower=0)
    inter = ix * iy
    m = m[inter / (m.w_g * m.h_g + m.w_p * m.h_p - inter) >= 0.5]
    c = m.groupby([m.frame // L, 'id_g', 'id_p']).size().reset_index(name='n')
    c.columns = ['block', 'id_g', 'id_p', 'n']
    c['gi'], c['pi'] = pd.factorize(c.id_g)[0], pd.factorize(c.id_p)[0]
    nb = int(max(g.frame.max(), p.frame.max()) // L) + 1
    return c, np.bincount(g.frame // L, minlength=nb), np.bincount(p.frame // L, minlength=nb)


def fixed_blocks(c, nb):
    """Per-block IDTP under the identity matching of the full sequence (all block weights 1)."""
    mat = np.zeros((c.gi.max() + 1, c.pi.max() + 1))
    np.add.at(mat, (c.gi.to_numpy(), c.pi.to_numpy()), c.n.to_numpy())
    r, k = linear_sum_assignment(-mat)
    keep = np.zeros(mat.shape, dtype=bool)
    keep[r, k] = True
    hit = keep[c.gi.to_numpy(), c.pi.to_numpy()]
    return np.bincount(c.block.to_numpy()[hit], weights=c.n.to_numpy()[hit], minlength=nb)


def idtp(c, w):
    """c: block_counts matches; w: block multiplicities -> IDTP after re-matching."""
    v = c.n.to_numpy() * w[c.block.to_numpy()]
    mat = np.zeros((c.gi.max() + 1, c.pi.max() + 1))
    np.add.at(mat, (c.gi.to_numpy(), c.pi.to_numpy()), v)
    r, k = linear_sum_assignment(-mat)
    return mat[r, k].sum()


def intervals(theta, b, jack, alpha=0.05):
    """theta: observed; b: bootstrap replicates; jack: delete-one-block jackknife values -> percentile / basic / BCa."""
    lo, hi = np.percentile(b, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    out = {'p2.5': lo, 'p97.5': hi, 'basic_lo': 2 * theta - hi, 'basic_hi': 2 * theta - lo}
    tol = 1e-12
    prop = ((b < theta - tol).sum() + 0.5 * (np.abs(b - theta) <= tol).sum()) / len(b)
    z0 = norm.ppf(prop)
    d = jack.mean() - jack
    den = 6 * (d @ d) ** 1.5
    a = float((d ** 3).sum() / den) if den > 0 else 0.0
    if np.isfinite(z0):
        z = norm.ppf([alpha / 2, 1 - alpha / 2])
        q = norm.cdf(z0 + (z0 + z) / (1 - a * (z0 + z)))
        out.update(bca_lo=np.percentile(b, 100 * q[0]), bca_hi=np.percentile(b, 100 * q[1]), bca_q_lo=q[0], bca_q_hi=q[1],
                   bca_reliable=bool(q[0] >= 0.005 and q[1] <= 0.995))
    else:
        out.update(bca_lo=np.nan, bca_hi=np.nan, bca_q_lo=np.nan, bca_q_hi=np.nan, bca_reliable=False)
    return {**out, 'z0': z0, 'acc': a, 'share_below_obs': prop}


def jk_values(pooled, w, names):
    """Delete one drawn block copy at a time, per scene -> [(scene, multiplicity, {name: value})] (copies share a value)."""
    out = []
    for s in w:
        for j in np.flatnonzero(w[s]):
            w2 = {k: v.copy() for k, v in w.items()}
            w2[s][j] -= 1
            out.append((s, w[s][j], {g: pooled(g, w2) for g in names}))
    return out


def jk_se(vals, f):
    """vals from jk_values; f: {name: value} -> scalar. Stratified jackknife SE: sum over scenes of (n-1)/n * SS."""
    var = 0.0
    for s in {v[0] for v in vals}:
        m = np.array([v[1] for v in vals if v[0] == s])
        x = np.array([f(v[2]) for v in vals if v[0] == s])
        n = m.sum()
        var += (n - 1) / n * (m * (x - (m * x).sum() / n) ** 2).sum()
    return float(np.sqrt(var))


def studentized(theta, se, b, se_b, alpha=0.05):
    ok = se_b > 0
    if se == 0 and np.allclose(b, theta):
        return {'stud_lo': theta, 'stud_hi': theta, 'se_jack': 0.0, 'n_t_dropped': int((~ok).sum())}
    t = (b[ok] - theta) / se_b[ok]
    lo_t, hi_t = np.percentile(t, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {'stud_lo': theta - hi_t * se, 'stud_hi': theta - lo_t * se, 'se_jack': se, 'n_t_dropped': int((~ok).sum())}


def handoff_blocks(tr, pid, cams, L, nb):
    """-> per-block arrays (tp_p, hit, n_pred_pairs, n_gt_pairs), same definitions as evaluate.handoff_prf."""
    t = tr.assign(pid=tr.tracklet_id.map(pid))
    gtp, prp = evaluate._adjacent_pairs(t, 'gid', cams), evaluate._adjacent_pairs(t, 'pid', cams)
    fs, p = t.set_index('tracklet_id').f_start, t.set_index('tracklet_id').pid
    gset = set(zip(gtp.a, gtp.b))
    bp, bg = (fs[prp.b].to_numpy() // L), (fs[gtp.b].to_numpy() // L)
    tp = np.array([(a, b) in gset for a, b in zip(prp.a, prp.b)], dtype=float)
    hit = np.array([p[a] == p[b] for a, b in zip(gtp.a, gtp.b)], dtype=float)
    f = lambda idx, wts=None: np.bincount(idx.astype(int), weights=wts, minlength=nb)  # noqa: E731
    return np.stack([f(bp, tp), f(bg, hit), f(bp), f(bg)])


def main(VERSION='m3-oracle-v5', cells=None, pairs=PAIRS):
    """cells: {tag: config file under configs/} -> groups are named '<group>@<tag>' and pairs may compare across configs;
    default: configs/m3_oracle.yaml alone (its version must be VERSION). Output is named after VERSION."""
    y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731
    sp, gtc = y('splits.yaml'), y('gt_clean.yaml')
    cfgs = {'': y('m3_oracle.yaml')} if cells is None else {k: y(f) for k, f in cells.items()}
    assert cells is not None or cfgs['']['version'] == VERSION
    names = sorted({x for p in pairs for x in p})
    test = [s.split('/')[1] for s in sp['scenes']['test']]
    data = {}   # (L, scene, cs, name) -> (matches, n_gt per block, n_pred per block, hand-off per block)
    for s, (tag, cfg) in [(s, c) for s in test for c in cfgs.items()]:
        with contextlib.redirect_stdout(io.StringIO()):
            gt, tr, pids = run_scene(s, sp, gtc, cfg, {})
        (mp,) = glob.glob(os.path.join(ROOT, 'runs', f"*_m3_oracle_topo_only_{s}_{cfg['version']}", 'metrics.json'))
        saved = json.load(open(mp, encoding='utf-8'))
        for cs, cams in sp['camera_sets'].items():
            for grp, var in GROUPS:
                name = f'{grp}@{tag}' if tag else grp
                if name not in names:
                    continue
                pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id) if var is None else pids[cs][var]
                pred = gt.assign(id=gt.tracklet_id.map(pid))
                for L in BLOCK_S:
                    c, ng, npd = block_counts(gt, pred, cams, L * FPS)
                    h = handoff_blocks(tr, pid, cams, L * FPS, len(ng))
                    fx = fixed_blocks(c, len(ng))
                    data[(L, s, cs, name)] = (c, ng, npd, h, fx)
                    one = np.ones(len(ng))
                    if var is not None:   # reproduces the saved test run exactly
                        sg, sh = saved[cs][var]['global'], saved[cs][var]['handoff']
                        assert (idtp(c, one), ng.sum(), npd.sum()) == (sg['idtp'], sg['n_gt'], sg['n_pred']), (s, cs, var)
                        assert fx.sum() == sg['idtp'], (s, cs, var)
                        assert (h[0].sum(), h[2].sum(), h[3].sum()) == (round(sh['precision'] * sh['n_pred_pairs']),
                                                                         sh['n_pred_pairs'], sh['n_gt_pairs']), (s, cs, var)
            print(s, tag, cs, 'counts ok', flush=True)
    rng = np.random.default_rng(SEED)
    out = []
    for L in BLOCK_S:
        nbs = {s: len(data[(L, s, 'cams16', names[0])][1]) for s in test}   # same frames for every group
        draws = [{s: np.bincount(rng.integers(0, nbs[s], nbs[s]), minlength=nbs[s]).astype(float) for s in test}
                 for _ in range(B)]
        for cs in sp['camera_sets']:
            def pooled(grp, w):
                tp_, ng_, np_, h_, fx_ = 0.0, 0.0, 0.0, np.zeros(4), 0.0
                for s in test:
                    c, ng, npd, h, fx = data[(L, s, cs, grp)]
                    tp_ += idtp(c, w[s]); ng_ += ng @ w[s]; np_ += npd @ w[s]; h_ += h @ w[s]; fx_ += fx @ w[s]
                hp, hr = (h_[0] / h_[2] if h_[2] else 0.0), (h_[1] / h_[3] if h_[3] else 0.0)
                return 2 * tp_ / (ng_ + np_), (2 * hp * hr / (hp + hr) if hp + hr else 0.0), 2 * fx_ / (ng_ + np_)
            obs = {g: pooled(g, {s: np.ones(nbs[s]) for s in test}) for g in names}
            rep = [{g: pooled(g, w) for g in names} for w in draws]
            jw = []   # delete-one-block jackknife weights
            for s0 in test:
                for j in range(nbs[s0]):
                    w = {s: np.ones(nbs[s]) for s in test}
                    w[s0][j] = 0.0
                    jw.append(w)
            jk = [{g: pooled(g, w) for g in names} for w in jw]
            jk0 = jk_values(pooled, {s: np.ones(nbs[s]) for s in test}, names)
            jkb = [jk_values(pooled, w, names) for w in draws]   # nested jackknife: the slow part
            for g, ref in pairs:
                for k, name in enumerate(['idf1', 'handoff_f1', 'idf1_fixed']):
                    b = np.array([r[g][k] - r[ref][k] for r in rep])
                    th = obs[g][k] - obs[ref][k]
                    f = lambda v: v[g][k] - v[ref][k]  # noqa: E731
                    out.append({'block_s': L, 'camera_set': cs, 'comparison': f'{g}-{ref}', 'metric': name, 'observed': th,
                                **intervals(th, b, np.array([r[g][k] - r[ref][k] for r in jk])),
                                **studentized(th, jk_se(jk0, f), b, np.array([jk_se(v, f) for v in jkb])),
                                'share_gt0': float((b > 0).mean()), 'B': B, 'n_jackknife': len(jk)})
            print('block', L, cs, 'done', flush=True)
    res = pd.DataFrame(out)
    res.to_csv(os.path.join(ROOT, 'reports', f'm3_test_block_bootstrap_{VERSION}.csv'), index=False)
    for (L, m), r in res.groupby(['block_s', 'metric']):
        print('== block', L, 's |', m)
        print(r[['camera_set', 'comparison', 'observed', 'p2.5', 'p97.5', 'basic_lo', 'basic_hi', 'bca_lo', 'bca_hi',
                 'bca_reliable', 'stud_lo', 'stud_hi', 'se_jack', 'n_t_dropped']].round(4).to_string(index=False))


def selftest():
    # 2 GT people, 4 boxes each in one camera; prediction splits person 1 at frame 2 -> IDTP 6 of 8
    gt = pd.DataFrame({'cam': 'c01', 'frame': [0, 1, 2, 3] * 2, 'id': [1] * 4 + [2] * 4, 'x': [0] * 4 + [100] * 4,
                       'y': 0.0, 'w': 10.0, 'h': 10.0})
    pred = gt.assign(id=[1, 1, 3, 3, 2, 2, 2, 2])
    c, ng, npd = block_counts(gt, pred, None, 2)
    assert ng.tolist() == [4, 4] and idtp(c, np.ones(2)) == evaluate.id_measures(gt, pred)['global']['idtp'] == 6
    # drawing block 1 twice: person 1 is id 3 in both copies -> re-matching gives 8 of 8 (a fixed matching would give 4)
    assert idtp(c, np.array([0.0, 2.0])) == 8
    # fixed matching: person 1 is id 1 in 3 of 4 frames -> matched to id 1 for good; per block 4 (frames 0-1) + 3 (frames 2-3)
    pred2 = gt.assign(id=[1, 1, 1, 3, 2, 2, 2, 2])
    c2, _, _ = block_counts(gt, pred2, None, 2)
    fx = fixed_blocks(c2, 2)
    assert fx.tolist() == [4, 3] and fx.sum() == evaluate.id_measures(gt, pred2)['global']['idtp'] == 7
    tr = pd.DataFrame({'tracklet_id': ['a', 'b', 'c'], 'cam': ['c01', 'c02', 'c03'], 'gid': [1, 1, 1],
                       'f_start': [0, 5, 12], 'f_end': [4, 9, 15]})
    h = handoff_blocks(tr, pd.Series({'a': 'x', 'b': 'x', 'c': 'y'}), None, 10, 2)
    assert h.tolist() == [[1, 0], [1, 0], [1, 0], [1, 1]], h   # a->b found in block 0; b->c (block 1) missed
    rng = np.random.default_rng(1)
    b = rng.normal(0, 1, 200000)
    r = intervals(0.0, b, np.r_[-1.0, 1.0])   # no bias, symmetric jackknife -> all three about +-1.96
    assert abs(r['z0']) < 0.01 and r['acc'] == 0 and abs(r['bca_hi'] - 1.96) < 0.03 and abs(r['basic_lo'] + 1.96) < 0.03
    r = intervals(0.0, b - 1, np.r_[-1.0, 1.0])   # replicates shifted -1 (biased): basic and BC both recentre on 0 +- 1.96 + 1
    assert abs(r['z0'] - 1) < 0.01 and abs(r['basic_lo'] + 0.96) < 0.03 and abs(r['bca_lo'] + 0.96) < 0.03
    assert not r['bca_reliable']   # upper level Phi(3.96) is beyond 0.995
    assert not intervals(5.0, b, np.r_[-1.0, 1.0])['bca_reliable']   # every replicate below observed -> z0 infinite
    # stratified jackknife SE of a sum of per-scene means is exactly sqrt(sum_s var_s(blocks, ddof 1) / n_s)
    x = {'s1': np.array([1.0, 2.0, 4.0]), 's2': np.array([0.0, 3.0])}
    mean = lambda g, w: (sum(x[s] @ w[s] / w[s].sum() for s in x),)  # noqa: E731
    se = jk_se(jk_values(mean, {s: np.ones(len(v)) for s, v in x.items()}, ['m']), lambda v: v['m'][0])
    want = np.sqrt(sum(v.var(ddof=1) / len(v) for v in x.values()))
    assert abs(se - want) < 1e-12, (se, want)
    # a duplicated block copy counts twice: weights {s1: [2, 0, 1]} equals the explicit list [1, 1, 4]
    se2 = jk_se(jk_values(mean, {'s1': np.array([2.0, 0.0, 1.0]), 's2': np.ones(2)}, ['m']), lambda v: v['m'][0])
    x['s1'] = np.array([1.0, 1.0, 4.0])
    assert abs(se2 - jk_se(jk_values(mean, {s: np.ones(len(v)) for s, v in x.items()}, ['m']), lambda v: v['m'][0])) < 1e-12
    r = studentized(0.0, 1.0, rng.normal(0, 1, 100000), np.ones(100000))
    assert abs(r['stud_lo'] + 1.96) < 0.03 and abs(r['stud_hi'] - 1.96) < 0.03 and r['n_t_dropped'] == 0
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main(*sys.argv[1:2])
