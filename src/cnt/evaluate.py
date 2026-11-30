"""Evaluator for cross-camera tracking + topology (PLAN_next_20261109 M2). Dataset-agnostic: camera set, frame step and
id space come from the caller (MTMMC, CoWs, ...). motmetrics / TrackEval are not installed, so ID measures are
implemented here and checked against hand-computed toy cases in selftest().

    python -P -m cnt.evaluate --selftest

Box tables: DataFrame cam, frame, id, x, y, w, h (one row per box).
1. id_measures: Ristani et al. 2016 IDF1/IDP/IDR. Global = all cameras concatenated ((cam, frame) is one time step, an
   identity is global across cameras); per_camera = the same inside each camera. A (gt id, pred id) pair scores one
   IDTP per time step where their boxes have IoU >= iou_thr (non-exclusive, as in Ristani); identities are matched
   one-to-one by maximum total IDTP (Hungarian). frame_step=23 keeps frames with frame % 23 == phase (1 FPS).
2. handoff_prf: unit = cross-camera tracklet pair. GT pairs = consecutive tracklets of one gid (ordered by start, end)
   on different cameras; predicted pairs = the same on the predicted ids. P = predicted pairs that are GT pairs.
3. topology: edge_prf, dt_wasserstein, heldout_nll, gating (denominator = unpruned_candidates, fixed by the evaluator).
"""
import sys

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.stats import wasserstein_distance

BOX = ['cam', 'frame', 'id', 'x', 'y', 'w', 'h']


def _prep(df, cams, frame_step, phase):
    d = df[BOX]
    if cams is not None:
        d = d[d.cam.isin(cams)]
    if frame_step > 1:
        d = d[d.frame % frame_step == phase]
    return d


def _idtp_counts(gt, pr, iou_thr):
    m = gt.merge(pr, on=['cam', 'frame'], suffixes=('_g', '_p'))
    ix = (np.minimum(m.x_g + m.w_g, m.x_p + m.w_p) - np.maximum(m.x_g, m.x_p)).clip(lower=0)
    iy = (np.minimum(m.y_g + m.h_g, m.y_p + m.h_p) - np.maximum(m.y_g, m.y_p)).clip(lower=0)
    inter = ix * iy
    iou = inter / (m.w_g * m.h_g + m.w_p * m.h_p - inter)
    return m[iou >= iou_thr].groupby(['id_g', 'id_p']).size()


def _idf1(gt, pr, iou_thr):
    n_g, n_p = len(gt), len(pr)
    c = _idtp_counts(gt, pr, iou_thr) if n_g and n_p else pd.Series(dtype=int)
    idtp = 0
    if len(c):
        gi, pi = {g: i for i, g in enumerate(c.index.get_level_values(0).unique())}, \
                 {p: i for i, p in enumerate(c.index.get_level_values(1).unique())}
        mat = np.zeros((len(gi), len(pi)))
        mat[[gi[g] for g, _ in c.index], [pi[p] for _, p in c.index]] = c.to_numpy()
        r, k = linear_sum_assignment(-mat)
        idtp = int(mat[r, k].sum())
    f = lambda a, b: a / b if b else 0.0  # noqa: E731
    return {'idf1': f(2 * idtp, n_g + n_p), 'idp': f(idtp, n_p), 'idr': f(idtp, n_g), 'idtp': idtp, 'n_gt': n_g, 'n_pred': n_p}


def id_measures(gt, pred, cams=None, frame_step=1, phase=0, iou_thr=0.5):
    g, p = _prep(gt, cams, frame_step, phase), _prep(pred, cams, frame_step, phase)
    out = {'global': _idf1(g, p, iou_thr), 'per_camera': {}}
    for cam in sorted(set(g.cam) | set(p.cam)):
        out['per_camera'][cam] = _idf1(g[g.cam == cam], p[p.cam == cam], iou_thr)
    pc = out['per_camera'].values()
    tp, ng, npr = sum(v['idtp'] for v in pc), sum(v['n_gt'] for v in pc), sum(v['n_pred'] for v in pc)
    out['per_camera_pooled'] = {'idf1': 2 * tp / (ng + npr) if ng + npr else 0.0, 'idtp': tp}
    return out


def _adjacent_pairs(tr, key, cams):
    t = tr if cams is None else tr[tr.cam.isin(cams)]
    t = t.sort_values([key, 'f_start', 'f_end', 'tracklet_id'], kind='stable')
    a, b = t.iloc[:-1], t.iloc[1:]
    ok = (a[key].to_numpy() == b[key].to_numpy()) & (a.cam.to_numpy() != b.cam.to_numpy())
    return pd.DataFrame({'a': a.tracklet_id.to_numpy()[ok], 'b': b.tracklet_id.to_numpy()[ok],
                         'overlap': b.f_start.to_numpy()[ok] <= a.f_end.to_numpy()[ok]})


def handoff_prf(tracklets, pred_ids, cams=None):
    """tracklets: tracklet_id, cam, gid, f_start, f_end; pred_ids: Series tracklet_id -> predicted global id."""
    t = tracklets.assign(pid=tracklets.tracklet_id.map(pred_ids))
    if t.pid.isna().any():
        raise ValueError(f'{int(t.pid.isna().sum())} tracklets without a predicted id')
    gtp, prp = _adjacent_pairs(t, 'gid', cams), _adjacent_pairs(t, 'pid', cams)
    gset, pset = set(zip(gtp.a, gtp.b)), set(zip(prp.a, prp.b))
    pid = t.set_index('tracklet_id').pid
    hit = np.array([pid[a] == pid[b] for a, b in zip(gtp.a, gtp.b)], dtype=bool)  # GT pair joined by the prediction
    tp_p = len(pset & gset)
    f = lambda a, b: a / b if b else 0.0  # noqa: E731
    p, r = f(tp_p, len(pset)), f(int(hit.sum()), len(gtp))
    ov = gtp.overlap.to_numpy()
    return {'precision': p, 'recall': r, 'f1': f(2 * p * r, p + r), 'n_gt_pairs': len(gtp), 'n_pred_pairs': len(pset),
            'n_gt_pairs_overlap': int(ov.sum()), 'recall_overlap': f(int(hit[ov].sum()), int(ov.sum())),
            'recall_nonoverlap': f(int(hit[~ov].sum()), int((~ov).sum()))}


# ---------------- topology ----------------
def edge_prf(pred_edges, ref_edges):
    pe, re_ = set(map(tuple, pred_edges)), set(map(tuple, ref_edges))
    tp = len(pe & re_)
    p, r = (tp / len(pe) if pe else 0.0), (tp / len(re_) if re_ else 0.0)
    return {'precision': p, 'recall': r, 'f1': 2 * p * r / (p + r) if p + r else 0.0, 'tp': tp,
            'n_pred': len(pe), 'n_ref': len(re_)}


def dt_wasserstein(pred_samples, ref_samples):
    """W1 distance (seconds) per edge present in both dicts edge -> list of dt."""
    return {e: float(wasserstein_distance(pred_samples[e], ref_samples[e]))
            for e in pred_samples if e in ref_samples and len(pred_samples[e]) and len(ref_samples[e])}


def heldout_nll(pdf, samples, floor=1e-12):
    """Mean -log pdf(dt) on held-out samples; pdf: vectorised callable. floor keeps zero density finite (reported)."""
    v = np.asarray(pdf(np.asarray(samples, dtype=float)), dtype=float)
    return {'nll': float(-np.log(np.maximum(v, floor)).mean()), 'n': len(v), 'n_floored': int((v < floor).sum())}


def unpruned_candidates(tracklets, cams=None):
    """All ordered cross-camera tracklet pairs (a, b) with a.f_start <= b.f_start (b may start while a is still visible,
    so overlap hand-offs are included); positive = GT adjacent pair. This is the fixed gating denominator.
    shortcut: O(n^2) per scene (~1.1 M pairs for 1.5 k tracklets); window it if scenes get much longer."""
    t = (tracklets if cams is None else tracklets[tracklets.cam.isin(cams)]).sort_values(['f_start', 'tracklet_id'])
    fs, cam, tid = t.f_start.to_numpy(), t.cam.to_numpy(), t.tracklet_id.to_numpy()
    i, j = np.triu_indices(len(t), k=1)
    keep = cam[i] != cam[j]
    c = pd.DataFrame({'a': tid[i[keep]], 'b': tid[j[keep]], 'gap': fs[j[keep]] - t.f_end.to_numpy()[i[keep]]})
    pos = set(zip(*_adjacent_pairs(t, 'gid', None)[['a', 'b']].to_numpy().T))
    c['positive'] = [(a, b) in pos for a, b in zip(c.a, c.b)]
    return c


def gating(candidates, kept):
    """candidates from unpruned_candidates; kept: bool array (gate passed). Retention over positives, reduction over all."""
    kept = np.asarray(kept, dtype=bool)
    pos = candidates.positive.to_numpy()
    return {'true_match_retention': float(kept[pos].mean()) if pos.any() else 0.0,
            'candidate_reduction': 1.0 - float(kept.mean()) if len(kept) else 0.0,
            'n_candidates': len(kept), 'n_positive': int(pos.sum()), 'n_kept': int(kept.sum())}


# ---------------- selftest ----------------
def _boxes(rows):
    return pd.DataFrame(rows, columns=BOX)


def selftest():
    # 2 cameras x 4 frames; person 1 in c1 frames 0-3, person 2 in c2 frames 0-3; separate boxes
    gt = _boxes([('c1', f, 1, 0, 0, 10, 10) for f in range(4)] + [('c2', f, 2, 0, 0, 10, 10) for f in range(4)]
                + [('c2', f, 1, 50, 0, 10, 10) for f in range(4)])
    perfect = id_measures(gt, gt)
    assert perfect['global']['idf1'] == 1.0 and all(v['idf1'] == 1.0 for v in perfect['per_camera'].values())
    # identity swapped across cameras: in c2 the predicted ids of persons 1 and 2 are exchanged
    sw = gt.copy()
    sw.loc[sw.cam == 'c2', 'id'] = sw.loc[sw.cam == 'c2', 'id'].map({1: 2, 2: 1})
    r = id_measures(gt, sw)
    assert all(v['idf1'] == 1.0 for v in r['per_camera'].values())
    # global: gt1 has 8 boxes, gt2 4; best match gt1<->p1 (4 in c1) , gt2<->p2? p2 covers gt1@c2 only -> gt2<->p1 impossible
    # counts: (g1,p1)=4 (c1), (g1,p2)=4 (c2), (g2,p1)=4 (c2) -> optimum g1-p2 + g2-p1 = 8 ; IDF1 = 16/24
    assert abs(r['global']['idf1'] - 16 / 24) < 1e-12 and r['global']['idtp'] == 8, r['global']
    # permutation invariance: renaming predicted ids changes nothing
    pm = sw.assign(id=sw.id.map({1: 77, 2: 5}))
    assert id_measures(gt, pm)['global'] == r['global']
    # empty prediction
    e = id_measures(gt, gt.iloc[:0])
    assert e['global']['idf1'] == 0.0 and e['global']['n_pred'] == 0
    # one-camera person only (gt2 only in c2) is handled; IoU threshold: shifted box with IoU 1/3 is not a match
    sh = gt.assign(x=gt.x + 5)
    assert id_measures(gt, sh)['global']['idtp'] == 0 and id_measures(gt, sh, iou_thr=0.3)['global']['idf1'] == 1.0
    # 1 FPS sampling keeps frame % step == phase
    assert id_measures(gt, gt, frame_step=2)['global']['n_gt'] == 6

    tr = pd.DataFrame({'tracklet_id': ['t1', 't2', 't3', 't4', 't5'], 'cam': ['c1', 'c2', 'c3', 'c1', 'c2'],
                       'gid': [1, 1, 1, 2, 2], 'f_start': [0, 10, 30, 0, 5], 'f_end': [8, 20, 40, 6, 9]})
    h = handoff_prf(tr, pd.Series({'t1': 1, 't2': 1, 't3': 1, 't4': 2, 't5': 2}))
    assert (h['precision'], h['recall'], h['n_gt_pairs'], h['n_gt_pairs_overlap']) == (1.0, 1.0, 3, 1), h  # t4 0-6 / t5 5-9 overlap
    h0 = handoff_prf(tr, pd.Series({t: i for i, t in enumerate(tr.tracklet_id)}))  # zero association
    assert h0['recall'] == 0.0 and h0['n_pred_pairs'] == 0 and h0['f1'] == 0.0
    hm = handoff_prf(tr, pd.Series({'t1': 1, 't2': 1, 't3': 9, 't4': 2, 't5': 1}))  # t5 wrongly joined to id 1
    # pred id 1 ordered by start: t1(0-8) c1, t5(5-9) c2, t2(10-20) c2 -> pairs (t1,t5) wrong, (t5,t2) same camera
    # GT pairs: (t1,t2) still share pred id 1 -> joined; (t2,t3), (t4,t5) not -> recall 1/3
    assert hm['n_pred_pairs'] == 1 and hm['precision'] == 0.0 and abs(hm['recall'] - 1 / 3) < 1e-12, hm
    # dropping c2 from the camera set makes t1->t3 adjacent
    assert handoff_prf(tr, pd.Series({t: 1 for t in tr.tracklet_id}), cams=['c1', 'c3'])['n_gt_pairs'] == 1

    assert edge_prf([('a', 'b'), ('b', 'c')], [('a', 'b'), ('c', 'a')])['f1'] == 0.5
    assert dt_wasserstein({'e': [1, 2]}, {'e': [2, 3], 'f': [1]}) == {'e': 1.0}
    n = heldout_nll(lambda x: np.where(x < 1, 1.0, 0.0), [0.5, 2.0])
    assert n['n_floored'] == 1 and abs(n['nll'] - (-np.log(1e-12) / 2)) < 1e-9
    c = unpruned_candidates(tr)
    assert len(c) == 8 and c.positive.sum() == 3, c  # 10 pairs minus same-camera (t1,t4), (t2,t5)
    g = gating(c, c.positive.to_numpy() | (c.gap > 0).to_numpy())
    assert g['true_match_retention'] == 1.0 and g['n_candidates'] == 8

    # tracklet ids from label_rows match build()
    from . import tracklets as T
    df = pd.DataFrame({'cam': ['c1'] * 3, 'gid': [1] * 3, 'frame': [0, 1, 40], 'x': [0.] * 3, 'y': [0.] * 3, 'w': [1.] * 3,
                       'h': [1.] * 3, 'vis_ratio': [1.] * 3, 'flag_black': [False] * 3})
    cfg = {'frame_w': 10, 'frame_h': 10, 'tracklet_gap': 23, 'border_margin_px': 0, 'velocity_frames': 5}
    assert T.label_rows(df, 's', 23)[0].tracklet_id.unique().tolist() == T.build(df, 's', cfg).tracklet_id.tolist()
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
