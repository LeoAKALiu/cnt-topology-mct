"""M2.4: GT reference topology (scoring reference only; separate from the M3 oracle method).

Usage: PYTHONPATH=src python -P scripts/m2_reference_topology.py
       PYTHONPATH=src python -P scripts/m2_reference_topology.py --selftest
Reads data/derived/<scene>/tracklets_gt.csv. Transitions = camera_pairs.transitions on the GT tracklets (overlap
hand-offs excluded by that definition), recomputed inside each camera set. Edge = directed camera pair with
>= camera_pairs.MIN_TRANS transitions; every pair's count and dt samples (s) are stored anyway.
Writes data/derived/reference_topology_P-cross.json (pooled over the test scenes present) and
data/derived/reference_topology_P-same.json (per scene, eval half: tracklets ending after history_frames[1]).
"""
import json, os, sys
from collections import defaultdict

import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camera_pairs  # noqa: E402
from cnt import ROOT  # noqa: E402

FPS = 23


def topo(trs, cams, nodes=False, self_loops=False, overlap=False):
    """nodes=True (tracklets labelled by cnt.nodes): same transitions, keyed (exit node of the previous tracklet,
    entry node of the next) instead of (camera, camera). self_loops=True: same-camera re-entries become (c, c) /
    (node, node of the same camera) pairs (M3 v6). overlap=True: overlap hand-offs become transitions with gap <= 0 (M3 v7)."""
    pooled = defaultdict(list)
    for tr in trs:
        ivs = defaultdict(list)
        for r in tr.itertuples():
            ivs[r.gid].append((r.f_start, r.f_end, r.cam) + ((r.n_end, r.n_start) if nodes else ()))
        for k, v in camera_pairs.transitions(ivs, set(cams), keep=nodes, self_loops=self_loops, overlap=overlap)[0].items():
            if nodes:
                for g, p, c in v:
                    pooled[(p[3], c[4])].append(g)
            else:
                pooled[k] += v
    pairs = [{'src': a, 'dst': b, 'n': len(v), 'dt_s': [round(x / FPS, 4) for x in sorted(v)]}
             for (a, b), v in sorted(pooled.items())]
    return {'edges': [[p['src'], p['dst']] for p in pairs if p['n'] >= camera_pairs.MIN_TRANS], 'pairs': pairs,
            'n_transitions': sum(p['n'] for p in pairs)}


def load(scene):
    p = os.path.join(ROOT, 'data', 'derived', scene, 'tracklets_gt.csv')
    return pd.read_csv(p) if os.path.exists(p) else None


def main():
    sp = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'splits.yaml'), encoding='utf-8'))
    sets = sp['camera_sets']
    test = {s.split('/')[1]: load(s.split('/')[1]) for s in sp['scenes']['test']}
    present = {s: t for s, t in test.items() if t is not None}
    out = {'protocol': 'P-cross', 'splits_version': sp['version'], 'scenes': sorted(present),
           'missing_scenes': sorted(set(test) - set(present)),
           'camera_sets': {k: topo(present.values(), v) for k, v in sets.items()}}
    json.dump(out, open(os.path.join(ROOT, 'data', 'derived', 'reference_topology_P-cross.json'), 'w'), indent=0)
    cut = sp['protocols']['P-same']['history_frames'][1]
    same = {'protocol': 'P-same', 'splits_version': sp['version'], 'eval_rule': f'tracklets with f_end > {cut}', 'scenes': {}}
    for s in [x.split('/')[1] for v in sp['scenes'].values() for x in v]:
        t = load(s)
        if t is None:
            continue
        ev = t[t.f_end > cut]
        same['scenes'][s] = {'n_eval_tracklets': len(ev), 'n_crossing_cut': int((ev.f_start <= cut).sum()),
                             'camera_sets': {k: topo([ev], v) for k, v in sets.items()}}
    json.dump(same, open(os.path.join(ROOT, 'data', 'derived', 'reference_topology_P-same.json'), 'w'), indent=0)
    print({'P-cross': {k: (len(v['edges']), v['n_transitions']) for k, v in out['camera_sets'].items()},
           'scenes': out['scenes'], 'missing': out['missing_scenes'],
           'P-same': {s: {k: (len(v['edges']), v['n_transitions']) for k, v in d['camera_sets'].items()}
                      for s, d in same['scenes'].items()}})


def selftest():
    tr = pd.DataFrame({'gid': [1, 1, 1, 2, 2], 'cam': ['c01', 'c02', 'c03', 'c01', 'c02'],
                       'f_start': [0, 46, 100, 0, 69], 'f_end': [10, 60, 120, 23, 80]})
    t = topo([tr, tr], ['c01', 'c02', 'c03'])
    assert t['pairs'][0] == {'src': 'c01', 'dst': 'c02', 'n': 4, 'dt_s': [1.5652, 1.5652, 2.0, 2.0]}, t['pairs'][0]
    assert t['edges'] == [['c01', 'c02']] and t['n_transitions'] == 6
    assert topo([tr], ['c01', 'c03'])['pairs'] == [{'src': 'c01', 'dst': 'c03', 'n': 1, 'dt_s': [3.913]}]
    tn = tr.assign(n_end=['c01#1', 'c02#0', 'c03#0', 'c01#0', 'c02#0'], n_start=['c01#0', 'c02#1', 'c03#0', 'c01#0', 'c02#2'])
    assert [(p['src'], p['dst'], p['n']) for p in topo([tn], ['c01', 'c02', 'c03'], nodes=True)['pairs']] == [
        ('c01#0', 'c02#2', 1), ('c01#1', 'c02#1', 1), ('c02#0', 'c03#0', 1)]
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main()
