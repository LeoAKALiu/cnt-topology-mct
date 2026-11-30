"""Re-run the frozen m4-v5 pipeline on dev scene s01 and keep what the effect figures need (illustration only, post hoc).

Nothing new is computed: scripts/m4_run.run_scene is called unchanged with configs/m4.yaml (m4-v5) on s01, the same call
the committed dev rehearsal made (runs/20261115_m4_run_s01_m4-v5/metrics.json). A few module attributes of m4_run are
wrapped to record intermediate objects (scores, topologies, link sets) that run_scene computes but does not return.
Before anything is written, every row's global IDF1, hand-off F1 and camera-link counts must equal the committed metrics.
Never run on a test scene (refused below). Outputs go to data/derived/paper_figs/ (gitignored: derived from MTMMC GT).

    PYTHONPATH=src python -P paper/figures/dump_dev_s01.py
"""
import json
import os
import pickle
import sys
import types

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import m4_run  # noqa: E402
from cnt import assoc as _assoc, evaluate as _ev  # noqa: E402

SCENE = 's01'
OUT = os.path.join(ROOT, 'data', 'derived', 'paper_figs')
REF = os.path.join(ROOT, 'runs', '20261115_m4_run_s01_m4-v5', 'metrics.json')
KEEP_S = ['a01_full', 'a01_plain', 'em_full', 'em_plain', 'em_gatea_full', 'em_gatea_plain',
          'oracle_bonus_full', 'oracle_bonus_plain', 'oracle_gatea_full', 'oracle_gatea_plain']
CAP = {'link': [], 'edge_prf': [], 'em_tp': [], 'oracle_tp': []}


def proxy(mod, **wrapped):
    """a copy of module mod's namespace with some functions replaced; only m4_run sees it."""
    p = types.ModuleType(mod.__name__ + '_capture')
    p.__dict__.update(mod.__dict__)
    p.__dict__.update(wrapped)
    return p


def link(t, S, min_score=0.0):
    CAP['link'].append((t[['tracklet_id', 'cam', 'f_start', 'f_end', 'n_start', 'n_end']].copy(), S, min_score))
    return _assoc.link(t, S, min_score)


def fit(pairs, cfg):   # only the oracle branch of run_scene calls assoc.fit through m4_run's namespace
    tp = _assoc.fit(pairs, cfg)
    CAP['oracle_tp'].append(tp)
    return tp


def edge_prf(pred, ref):
    CAP['edge_prf'].append((sorted(pred), sorted(ref)))
    return _ev.edge_prf(pred, ref)


_em_scores = m4_run.em_scores


def em_scores(t, tp, *a, **k):
    CAP['em_tp'].append(tp)
    return _em_scores(t, tp, *a, **k)


def edges_json(tp):
    return {f'{a}->{b}': {'dt': [float(x) for x in getattr(e, 'dt', [])], 'p': float(getattr(e, 'p', np.nan)),
                          'lo': float(getattr(e, 'lo', np.nan)), 'hi': float(getattr(e, 'hi', np.nan)),
                          'type': type(e).__name__} for (a, b), e in tp.items()}


def main():
    y = m4_run.y
    sp, gtc, m3, cfg = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y('m4.yaml')
    assert cfg['version'] == 'm4-v5', cfg['version']
    role = next(k for k, v in sp['scenes'].items() if any(s.endswith('/' + SCENE) for s in v))
    assert role == 'dev', role   # never a test scene
    m4_run.assoc = proxy(_assoc, link=link, fit=fit)
    m4_run.evaluate = proxy(_ev, edge_prf=edge_prf)
    m4_run.em_scores = em_scores
    metrics = {}
    gt, tr, pids = m4_run.run_scene(SCENE, sp, gtc, m3, cfg, metrics)
    # ---- reproduction check against the committed dev rehearsal
    ref = json.load(open(REF, encoding='utf-8'))
    order = [(cs, n) for cs in metrics for n in metrics[cs]]
    assert set(order) == {(cs, n) for cs in ref for n in ref[cs]}, 'row sets differ'
    for cs, n in order:
        a, b = metrics[cs][n], ref[cs][n]
        assert a['global']['idf1'] == b['global']['idf1'] and a['handoff']['f1'] == b['handoff']['f1'], (cs, n)
        assert a['n_cam_links'] == b['n_cam_links'] and a['n_zone_links'] == b['n_zone_links'], (cs, n)
    assert len(CAP['link']) == len(order) and len(CAP['edge_prf']) == 2 * len(order), (len(CAP['link']), len(order))
    print(f'reproduced {len(order)} rows of {REF} exactly (IDF1, hand-off F1, link counts)')
    # ---- write
    os.makedirs(OUT, exist_ok=True)
    tid_gid = gt.groupby('tracklet_id').id.agg(lambda s: s.mode().iloc[0])
    trk = tr[['tracklet_id', 'cam', 'f_start', 'f_end']].assign(gid=lambda d: d.tracklet_id.map(tid_gid))
    trk.to_csv(os.path.join(OUT, f'{SCENE}_tracklets.csv'), index=False)
    gt.to_csv(os.path.join(OUT, f'{SCENE}_gt_boxes.csv'), index=False)
    rows = [{'camera_set': cs, 'row': n, 'tracklet_id': k, 'pid': v} for cs in pids for n in pids[cs] for k, v in pids[cs][n].items()]
    pd.DataFrame(rows).to_csv(os.path.join(OUT, f'{SCENE}_pids.csv'), index=False)
    links = {}
    for i, (cs, n) in enumerate(order):
        (pred, ref_h), (_, ref_s) = CAP['edge_prf'][2 * i], CAP['edge_prf'][2 * i + 1]
        links.setdefault(cs, {})[n] = {'links': pred, 'ref_history_oracle': ref_h, 'ref_scene': ref_s}
        t, S, thr = CAP['link'][i]
        if n in KEEP_S:
            ii, jj = np.nonzero(S)
            g = t.tracklet_id.map(tid_gid).to_numpy()
            np.savez_compressed(os.path.join(OUT, f'{SCENE}_scores_{cs}_{n}.npz'), i=ii, j=jj, s=S[ii, jj], thr=thr,
                                tracklet_id=t.tracklet_id.to_numpy().astype(str), same=(g[ii] == g[jj]),
                                cam=t.cam.to_numpy().astype(str))
    json.dump(links, open(os.path.join(OUT, f'{SCENE}_links.json'), 'w', encoding='utf-8'))
    # em topologies: one per (camera set, setting) in run_scene order; oracle: one per (camera set, setting) first use
    em_keys = [(cs, sn) for cs in sp['camera_sets'] for sn in cfg['em_settings']]
    assert len(CAP['em_tp']) == len(em_keys), len(CAP['em_tp'])
    ora_keys = [(cs, n.rsplit('_', 1)[1]) for cs, n in order if n.startswith('oracle_')]
    ora_keys = list(dict.fromkeys(ora_keys))
    assert len(CAP['oracle_tp']) == len(ora_keys), (len(CAP['oracle_tp']), ora_keys)
    json.dump({'em': {f'{cs}/{sn}': edges_json(tp) for (cs, sn), tp in zip(em_keys, CAP['em_tp'])},
               'oracle': {f'{cs}/{sn}': edges_json(tp) for (cs, sn), tp in zip(ora_keys, CAP['oracle_tp'])}},
              open(os.path.join(OUT, f'{SCENE}_topologies.json'), 'w', encoding='utf-8'))
    pickle.dump(metrics, open(os.path.join(OUT, f'{SCENE}_metrics.pkl'), 'wb'))
    print('wrote', OUT)


if __name__ == '__main__':
    main()
