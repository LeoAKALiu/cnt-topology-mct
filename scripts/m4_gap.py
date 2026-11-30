"""M4 diagnostic: where does the gap between the oracle and the pseudo-label (EM) topology come from, under bonus scoring?

Usage: PYTHONPATH=src python -P scripts/m4_gap.py [--selftest]
Leave-one-tune-scene-out as scripts/m4_ablate.py, setting full (re-entry + overlap), frozen configs/m4.yaml EM values.
Node edges are split into classes by their own topology: self (same camera, re-entry), overlap (cross-camera, signed:
the history saw b start before a ended), cross (cross-camera, unsigned). Topologies: O (oracle, GT history identities),
E (ours), and per class c the swaps E+O_c (E with class c taken from O) and O+E_c (O with class c taken from E).
Each is scored with bonus (cos on the A01 candidate set + lam * Aff_st on its edges); lam x min_score picked per topology
on the tune mean (diagnostic only; nothing is frozen).
Pair-level, independent of lam: on the A01 candidate pairs, split by pair type (same camera / cross overlap / cross),
positive = consecutive tracklets of one GT identity (any cameras); bonus recall = share of positives that get a bonus,
bonus false = negatives that get a bonus per positive.
Writes reports/m4_gap_grid[_<version>].csv and reports/m4_gap_pairs[_<version>].csv (no suffix: the m4-v3 run).
"""
import os, sys
from multiprocessing import Pool

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2_reference_topology import topo  # noqa: E402
from m3_oracle_topo_only import load_ep  # noqa: E402
from m4_ablate import bonus  # noqa: E402
from m4_em import fit as em_fit, options  # noqa: E402
from cnt import ROOT, assoc, evaluate, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run  # noqa: E402

FPS = 23
LAM = [0.05, 0.1, 0.2, 0.3]
GRID = [0.75, 0.8, 0.85, 0.9, 0.95]
CLASSES = ['self', 'overlap', 'cross']
y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731


def edge_class(k, e):
    return 'self' if k[0].split('#')[0] == k[1].split('#')[0] else 'overlap' if e.signed else 'cross'


def swap(base, donor, c):
    """base with its class-c edges replaced by donor's class-c edges."""
    return {**{k: e for k, e in base.items() if edge_class(k, e) != c},
            **{k: e for k, e in donor.items() if edge_class(k, e) == c}}


def pair_types(t):
    cam, fs, fe = t.cam.to_numpy(), t.f_start.to_numpy(), t.f_end.to_numpy()
    same = cam[:, None] == cam[None, :]
    ovl = ~same & (fs[None, :] <= fe[:, None])
    return {'self': same, 'overlap': ovl, 'cross': ~same & ~ovl}


def positives(t):
    """P[i, j]: j is the next tracklet (by f_start) of i's GT identity, any camera."""
    P = np.zeros((len(t), len(t)), dtype=bool)
    o = t.reset_index(drop=True).sort_values(['gid', 'f_start', 'f_end', 'tracklet_id'], kind='stable')
    i, g = o.index.to_numpy(), o.gid.to_numpy()
    ok = g[:-1] == g[1:]
    P[i[:-1][ok], i[1:][ok]] = True
    return P


def job(arg):
    s, cs = arg
    sp, gtc, m3, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    st, e = m4['em_settings']['full'], m4['em'][cs]['full']
    cfg, w = {**m3, **st}, (m3['w_p'], m3['w_t'])
    tr, d = load_ep(s)
    gt = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hs = [h for h in tune if h != s]
    hist = [load_ep(h)[0] for h in hs]
    gms = nodes.fit(hist)
    hn = [nodes.label(gms, h) for h in hist]
    hf, feat = [reid.load(h) for h in hs], reid.load(s)
    t = nodes.label(gms, tr)
    t = t[t.cam.isin(cams)].reset_index(drop=True)
    A = assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=True, overlap=True)[1]
    O = assoc.fit(topo(hn, cams, nodes=True, self_loops=True, overlap=True)['pairs'], cfg)
    E = em_fit([h.assign(gid=-1) for h in hn], hf, cams, {**cfg, **options(e)}, e['s0'], e['s0'], e['n_iter'], e['lam'])[-1][0]
    tps = {'O': O, 'E': E, **{f'E+O_{c}': swap(E, O, c) for c in CLASSES}, **{f'O+E_{c}': swap(O, E, c) for c in CLASSES}}
    P, C, types = positives(t), A > 0, pair_types(t)
    rows, prs = [], []
    for name, tp in tps.items():
        g = assoc.gate(tp, t, FPS, w)
        n = {c: sum(edge_class(k, v) == c for k, v in tp.items()) for c in CLASSES}
        for pt, M in types.items():
            pos, neg = C & M & P, C & M & ~P
            prs.append({'scene': s, 'camera_set': cs, 'topology': name, 'pair_type': pt, 'n_pos': int(pos.sum()),
                        'n_neg': int(neg.sum()), 'bonus_recall': float((g[pos] > 0).mean()) if pos.any() else np.nan,
                        'bonus_false_per_pos': float((g[neg] > 0).sum() / max(pos.sum(), 1)),
                        'mean_g_pos': float(g[pos].mean()) if pos.any() else np.nan})
        for lam in LAM:
            S = bonus(A, g, lam)
            for thr in GRID:
                ids = assoc.link(t, S, thr)
                pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
                pid = pid.fillna(ids.astype(str))
                m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']
                h = evaluate.handoff_prf(tr, pid, cams=cams)
                rows.append({'scene': s, 'camera_set': cs, 'topology': name, **{f'n_{c}': n[c] for c in CLASSES},
                             'lam': lam, 'min_score': thr, 'idf1': m['idf1'], 'handoff_f1': h['f1'],
                             'handoff_recall_overlap': h['recall_overlap'], 'handoff_recall_nonoverlap': h['recall_nonoverlap']})
    print(s, cs, 'done', flush=True)
    return rows, prs


def main():
    sp, gtc, m3, m4 = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune = [s.split('/')[1] for s in sp['scenes']['tune']]
    conf = {'protocol': 'leave-one-tune-scene-out', 'setting': 'full', 'tune': tune, 'lam_grid': LAM,
            'min_score_grid': GRID, 'classes': CLASSES, 'splits': sp['version'], 'gt_clean': gtc['version'],
            'oracle_procedure': m3['version'], **m4}
    with Run(f"m4_gap_{m4['version']}", conf, 'manifests/tune_rgb_gt.sha256', experiment_group='M4-diagnostic',
             stage='M4', gt_version=gtc['version'], evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        with Pool(6) as pool:   # 12 processes ran out of memory in m4_ablate
            out = pool.map(job, [(s, cs) for s in tune for cs in sp['camera_sets']])
        g = pd.DataFrame([r for rows, _ in out for r in rows])
        p = pd.DataFrame([r for _, prs in out for r in prs])
        tag = '' if m4['version'] == 'm4-v3' else '_' + m4['version']   # the m4-v3 outputs keep their names
        g.to_csv(os.path.join(ROOT, 'reports', f'm4_gap_grid{tag}.csv'), index=False)
        p.to_csv(os.path.join(ROOT, 'reports', f'm4_gap_pairs{tag}.csv'), index=False)
        for (cs, name), gg in g.groupby(['camera_set', 'topology'], sort=False):
            m = gg.groupby(['lam', 'min_score']).idf1.mean()
            lam, thr = m.idxmax()
            sel = gg[(gg.lam == lam) & (gg.min_score == thr)]
            run.metrics[f'{cs}_{name}'] = {'lam': lam, 'min_score': thr, 'mean_idf1': sel.idf1.mean(),
                                           **{f'mean_n_{c}': sel[f'n_{c}'].mean() for c in CLASSES}}
            print(cs, name, '| edges self %.1f overlap %.1f cross %.1f | lam %.2f min_score %.2f | IDF1 %.4f handoff F1 %.3f'
                  % (*(sel[f'n_{c}'].mean() for c in CLASSES), lam, thr, sel.idf1.mean(), sel.handoff_f1.mean()))
        print(p.groupby(['camera_set', 'topology', 'pair_type'], sort=False)[
            ['n_pos', 'n_neg', 'bonus_recall', 'bonus_false_per_pos', 'mean_g_pos']].mean().round(3).to_string())


def selftest():
    class Ed:
        def __init__(self, signed): self.signed = signed
    O = {('c1#0', 'c1#1'): Ed(False), ('c1#0', 'c2#0'): Ed(True), ('c1#1', 'c2#1'): Ed(False)}
    E = {('c1#0', 'c1#2'): Ed(False), ('c1#1', 'c2#1'): Ed(False)}
    assert [edge_class(k, v) for k, v in O.items()] == ['self', 'overlap', 'cross']
    assert set(swap(E, O, 'self')) == {('c1#0', 'c1#1'), ('c1#1', 'c2#1')}
    assert set(swap(O, E, 'overlap')) == {('c1#0', 'c1#1'), ('c1#1', 'c2#1')}
    t = pd.DataFrame({'tracklet_id': list('abcd'), 'cam': ['c1', 'c1', 'c2', 'c2'], 'gid': [1, 1, 1, 2],
                      'f_start': [0, 50, 40, 10], 'f_end': [30, 60, 45, 20]})
    P = positives(t)   # gid 1 by f_start: a (0) -> c (40) -> b (50)
    assert P.sum() == 2 and P[0, 2] and P[2, 1]
    ty = pair_types(t)
    assert ty['self'][0, 1] and ty['cross'][2, 1] and ty['overlap'][0, 3] and ty['cross'][0, 2]
    print('selftest ok')


def signed_check(s='s10', cs='cams11'):
    """Usage: m4_gap.py signed [scene] [camera set]. One held-out tune scene: for the signed (overlap) edges of E, the share
    of their history dt samples <= 0, split by whether O has the same edge unsigned (flipped) or not at all / signed."""
    sp, m3, m4 = y('splits.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    tune, cams = [x.split('/')[1] for x in sp['scenes']['tune']], sp['camera_sets'][cs]
    st, e = m4['em_settings']['full'], m4['em'][cs]['full']
    cfg = {**m3, **st}
    hs = [h for h in tune if h != s]
    hist = [load_ep(h)[0] for h in hs]
    gms = nodes.fit(hist)
    hn = [nodes.label(gms, h) for h in hist]
    O = assoc.fit(topo(hn, cams, nodes=True, self_loops=True, overlap=True)['pairs'], cfg)
    E = em_fit([h.assign(gid=-1) for h in hn], [reid.load(h) for h in hs], cams, {**cfg, **options(e)}, e['s0'], e['s0'], e['n_iter'], e['lam'])[-1][0]
    for name, tp in [('O', O), ('E', E)]:
        r = []
        for k, v in tp.items():
            if edge_class(k, v) == 'overlap':
                grp = 'O signed' if name == 'O' else ('flipped (O unsigned)' if k in O and not O[k].signed else
                                                      'O signed too' if k in O else 'not in O')
                r.append({'group': grp, 'n': len(v.dt), 'neg_share': float((v.dt <= 0).mean()), 'n_neg': int((v.dt <= 0).sum())})
        if not r:   # m4-v4 on cams11: ours has no signed edge left
            print(s, cs, name, 'no signed edges', flush=True)
            continue
        print(s, cs, name, pd.DataFrame(r).groupby('group').agg(edges=('n', 'size'), median_n=('n', 'median'),
              median_neg_share=('neg_share', 'median'), median_n_neg=('n_neg', 'median'),
              single_neg=('n_neg', lambda x: int((x == 1).sum()))).round(3).to_string(), sep='\n', flush=True)


if __name__ == '__main__':
    if sys.argv[1:2] == ['signed']:
        signed_check(*sys.argv[2:4])
    else:
        selftest() if sys.argv[1:] == ['--selftest'] else main()
