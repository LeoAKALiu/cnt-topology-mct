"""MTMMC Second-Review Delta Controls & Mechanistic Analyses (`m4-r1-nature-delta-v1`, Evidence Tier R).

Implements pre-run spec D:\\cnt-exp\\reports\\r1\\m4_r1_nature_delta_spec_20261129.md:
  Delta-1: Gate window-width (k) & edge-admission (min_trans, p_min) joint tuning (R1-M1, S4)
  Delta-2: Exact 2x2 Candidate-Set (C_all vs C_win) x Score-Form (sAdd vs sConv) ablation (R2-M3, S1)
  Delta-3: (w_p, w_t) sensitivity (R1-m6) + IDTP within/cross decomposition + out-of-window recall + worker-hour units (S1, R1-M2/M8, R2-M2, R3-M2/M7)
  Delta-4: 10-Scene nested Leave-One-Scene-Out CV (LOSO-10) + scene-cluster CI + sign/Wilcoxon tests (R1-M3, S6)

Usage:
    $env:PYTHONIOENCODING='utf-8'; $env:PYTHONPATH='D:\\cnt-exp\\src;D:\\cnt-exp\\scripts'
    python -P D:\\cnt-exp\\reports\\r1\\r1_nature_delta.py --selftest
    python -P D:\\cnt-exp\\reports\\r1\\r1_nature_delta.py
"""
import argparse
import datetime as dt
import gc
import hashlib
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

for _ev in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ.setdefault(_ev, '1')

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import binomtest, wilcoxon

ROOT = r'D:\cnt-exp'
SRC_DIR = os.path.join(ROOT, 'src')
SCRIPTS_DIR = os.path.join(ROOT, 'scripts')
R1_DIR = os.path.join(ROOT, 'reports', 'r1')
CACHE_DIR = os.path.join(R1_DIR, '_cache')
for p in (SRC_DIR, SCRIPTS_DIR, R1_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import m2_reference_topology  # noqa: E402
import m3_oracle_topo_only  # noqa: E402
import m3_test_block_bootstrap as bb3  # noqa: E402
import m4_ablate  # noqa: E402
import m4_em  # noqa: E402
import m4_run  # noqa: E402
import m4_test_block_bootstrap as bb4  # noqa: E402
import r1_mtmmc_controls as r1c  # noqa: E402
import r1_wp1_analyses as r1w  # noqa: E402
from cnt import assoc, evaluate, nodes, reid, tracklets  # noqa: E402

FPS = 23
TOL = 1e-12
GRID = list(m4_ablate.GRID)
GRID_BONUS = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
GRID_SCONV_ALL = [round(float(x), 2) for x in np.arange(0.35, 0.96, 0.05)]
LAM_5 = list(m4_ablate.LAM)
LAM_140 = list(r1c.LAM_140)
ALPHA_7 = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]
K_GRID = [1.5, 2.0, 2.5, 3.0, 4.0, 6.0]
ADM_GRID = [(2, 0.02), (3, 0.05), (5, 0.10)]
BMATCH_FULL_WINS = [(k, mt, pm) for k in (2.0, 3.0, 4.0) for (mt, pm) in ADM_GRID] + [(6.0, 2, 0.02)]
BMATCH_FULL_ALPHAS = [0.6, 0.8, 0.9, 0.95, 1.0]
BMATCH_PLAIN_WINS = [(1.5, 3, 0.05), (2.0, 3, 0.05), (2.5, 3, 0.05), (3.0, 3, 0.05), (4.0, 3, 0.05), (4.0, 2, 0.02), (6.0, 2, 0.02)]
BMATCH_PLAIN_ALPHAS = [0.8, 0.9]
INFIT_WINS = [(k, mt, pm) for k in (2.0, 3.0, 4.0) for (mt, pm) in ((2, 0.02), (3, 0.05))]
WP_WT_GRID = [(0.0, 1.0), (0.25, 0.75), (0.5, 0.5), (0.75, 0.25), (1.0, 0.0)]
ALL_10 = ['s01', 's10', 's11', 's13', 's14', 's16', 's17', 's18', 's19', 's20']
LOSO_WIN_KS = [2.0, 3.0, 4.0]


def _win_tag(k, mt, pm):
    return f'k{k:g}_m{mt}_p{pm:g}'


def _wp_tag(wp, wt):
    return f'wp{int(round(wp * 100))}'


def _r1m2_verdict(lo, hi, pos, neg, n):
    """Distinct R1-m2 verdict label separating scene inconsistency from CI spanning zero."""
    if lo > 0 and pos == n:
        return 'higher'
    if hi < 0 and neg == n:
        return 'lower'
    if lo > 0 or hi < 0:
        return 'interval excludes 0, scenes inconsistent'
    if pos == n or neg == n:
        return 'scenes agree, interval contains 0'
    return 'mixed scenes, interval contains 0'


def _prep_scene_cs_ctx(tr_df, gt_df, cams, t_labelled, feat):
    """Precompute fast exact IDF1 + handoff_prf structures once per (scene, camera_set)."""
    t = t_labelled[t_labelled['cam'].isin(cams)].reset_index(drop=True)
    X = feat.loc[t['tracklet_id']].to_numpy()
    cos_mat = X @ X.T

    g0 = evaluate._prep(gt_df, cams, 1, 0)
    p0 = evaluate._prep(gt_df.assign(id=gt_df['tracklet_id']), cams, 1, 0)
    m_iou = g0.merge(p0, on=['cam', 'frame'], suffixes=('_g', '_p'))
    ix = (np.minimum(m_iou.x_g + m_iou.w_g, m_iou.x_p + m_iou.w_p) - np.maximum(m_iou.x_g, m_iou.x_p)).clip(lower=0)
    iy = (np.minimum(m_iou.y_g + m_iou.h_g, m_iou.y_p + m_iou.h_p) - np.maximum(m_iou.y_g, m_iou.y_p)).clip(lower=0)
    inter = ix * iy
    m_iou = m_iou[inter / (m_iou.w_g * m_iou.h_g + m_iou.w_p * m_iou.h_p - inter) >= 0.5]
    c0 = m_iou.groupby(['id_g', 'id_p'], as_index=False).size().rename(columns={'size': 'n'})
    n_gt = len(g0)
    n_pred = len(p0)
    tid_to_loc = {tid: i for i, tid in enumerate(t['tracklet_id'].tolist())}
    if len(c0):
        _, c0_g = np.unique(c0['id_g'].to_numpy(), return_inverse=True)
        c0_p_loc = np.array([tid_to_loc[tid] for tid in c0['id_p'].tolist()], dtype=np.int64)
        c0_n = c0['n'].to_numpy(dtype=np.float64)
        n_gu = int(c0_g.max()) + 1
    else:
        c0_g = np.zeros(0, dtype=np.int64)
        c0_p_loc = np.zeros(0, dtype=np.int64)
        c0_n = np.zeros(0, dtype=np.float64)
        n_gu = 0

    # Precompute fast handoff structures on t (same tracklet subset as tr[tr.cam.isin(cams)])
    tr_sub = tr_df[tr_df['cam'].isin(cams)].copy()
    gtp = evaluate._adjacent_pairs(tr_sub, 'gid', None)
    gset = set(zip(gtp['a'].tolist(), gtp['b'].tolist()))
    gt_pairs_loc = np.array([(tid_to_loc[a], tid_to_loc[b]) for a, b in zip(gtp['a'], gtp['b'])], dtype=np.int64)
    gt_ov = gtp['overlap'].to_numpy(dtype=bool)

    t_tids = t['tracklet_id'].to_numpy()
    t_cams = t['cam'].to_numpy()
    t_fs = t['f_start'].to_numpy(dtype=np.int64)
    t_fe = t['f_end'].to_numpy(dtype=np.int64)
    # Deterministic tracklet_id string rank for stable tie-breaking matching evaluate._adjacent_pairs
    tid_str_ord = np.argsort(np.argsort(t_tids))
    # Pre-order tracklets by (f_start, f_end, tracklet_id) ONCE so grouping by pid only runs mergesort on pid!
    base_ord = np.lexsort((tid_str_ord, t_fe, t_fs))

    return {
        't': t,
        'cos_mat': cos_mat,
        'n_gt': n_gt,
        'n_pred': n_pred,
        'c0_g': c0_g,
        'c0_p_loc': c0_p_loc,
        'c0_n': c0_n,
        'n_gu': n_gu,
        't_tids': t_tids,
        't_cams': t_cams,
        'gtp': gtp,
        'gset': gset,
        'gt_pairs_loc': gt_pairs_loc,
        'gt_ov': gt_ov,
        'base_ord': base_ord,
    }


def _atomic_pickle_dump(obj, out_cp):
    tmp = f'{out_cp}.{os.getpid()}.tmp'
    with open(tmp, 'wb') as f:
        pickle.dump(obj, f, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, out_cp)


def _with_mem_retry(fn, *args, **kwargs):
    """Retry transient host-commit MemoryError spikes after freeing cyclic garbage."""
    for attempt in range(8):
        try:
            return fn(*args, **kwargs)
        except MemoryError:
            if attempt == 7:
                raise
            gc.collect()
            wait_s = min(25.0, 3.0 * (attempt + 1))
            print(f'  [mem-retry] transient host commit spike, retry {attempt + 1}/8 in {wait_s:.0f}s...', flush=True)
            time.sleep(wait_s)


def _link_bipartite_csgraph(n_t, u_e, v_e, w_e):
    """Exact bipartite-component Hungarian + union-find matching (identical to assoc.link)."""
    if len(w_e) == 0:
        return np.arange(n_t, dtype=np.int64)
    g = csr_matrix((np.ones(len(u_e), dtype=np.int8), (u_e, v_e + n_t)), shape=(2 * n_t, 2 * n_t))
    _, labels = connected_components(g, directed=False, return_labels=True)
    comp = labels[u_e]
    order = np.argsort(comp, kind='mergesort')
    u_s, v_s, w_s, c_s = u_e[order], v_e[order], w_e[order], comp[order]
    splits = np.flatnonzero(c_s[1:] != c_s[:-1]) + 1
    starts = np.concatenate(([0], splits))
    ends = np.concatenate((splits, [len(c_s)]))
    parent = list(range(n_t))

    def pfind(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in zip(starts.tolist(), ends.tolist()):
        if b - a == 1:
            parent[pfind(int(v_s[a]))] = pfind(int(u_s[a]))
            continue
        uc, ui = np.unique(u_s[a:b], return_inverse=True)
        vc, vi = np.unique(v_s[a:b], return_inverse=True)
        if len(uc) == 1:
            j = int(np.argmax(w_s[a:b]))
            parent[pfind(int(v_s[a + j]))] = pfind(int(uc[0]))
        elif len(vc) == 1:
            j = int(np.argmax(w_s[a:b]))
            parent[pfind(int(vc[0]))] = pfind(int(u_s[a + j]))
        else:
            sub = np.zeros((len(uc), len(vc)), dtype=np.float64)
            sub[ui, vi] = -w_s[a:b]
            rr, cc = linear_sum_assignment(sub)
            for ii, jj in zip(rr.tolist(), cc.tolist()):
                if sub[ii, jj] < 0:
                    parent[pfind(int(vc[jj]))] = pfind(int(uc[ii]))
    return np.array([pfind(i) for i in range(n_t)], dtype=np.int64)


def _link_submatrix(n_t, S, thr):
    """Exact single-buffer active row/col submatrix Hungarian matching (identical to assoc.link)."""
    r_nz = np.flatnonzero((S >= thr).any(axis=1) if thr > 0 else (S > 0).any(axis=1))
    if len(r_nz) == 0:
        return np.arange(n_t, dtype=np.int64)
    S_r = S[r_nz]
    c_nz = np.flatnonzero((S_r >= thr).any(axis=0) if thr > 0 else (S_r > 0).any(axis=0))
    sub = S_r[:, c_nz].copy()
    del S_r
    if thr > 0:
        sub[sub < thr] = 0.0
    else:
        sub[sub <= 0.0] = 0.0
    np.negative(sub, out=sub)
    rr, cc = linear_sum_assignment(sub)
    parent = list(range(n_t))

    def pfind(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for ii, jj in zip(rr.tolist(), cc.tolist()):
        if sub[ii, jj] < 0:
            parent[pfind(int(c_nz[jj]))] = pfind(int(r_nz[ii]))
    return np.array([pfind(i) for i in range(n_t)], dtype=np.int64)


def _metrics_from_pids(ctx, loc_to_pid):
    """Exact global IDF1 + evaluate.handoff_prf from loc_to_pid int64 array on pre-indexed ctx."""
    # Exact global Hungarian IDTP
    if len(ctx['c0_n']) > 0:
        mapped = loc_to_pid[ctx['c0_p_loc']]
        _, p_inv = np.unique(mapped, return_inverse=True)
        mat = np.zeros((ctx['n_gu'], int(p_inv.max()) + 1), dtype=np.float64)
        np.add.at(mat, (ctx['c0_g'], p_inv), ctx['c0_n'])
        r, k = linear_sum_assignment(mat, maximize=True)
        idtp = int(mat[r, k].sum())
    else:
        idtp = 0
    n2 = ctx['n_gt'] + ctx['n_pred']
    idf1 = (2.0 * idtp / n2) if n2 else 0.0

    # Exact handoff_prf: since pid_str = ids.astype(str), grouping all equal pids cleanly preserves per-cluster (f_start, f_end, tracklet_id) order!
    bo = ctx['base_ord']
    pids_bo = loc_to_pid[bo]
    sub_ord = np.argsort(pids_bo, kind='mergesort')
    idx_sorted = bo[sub_ord]
    p_s = loc_to_pid[idx_sorted]
    c_s = ctx['t_cams'][idx_sorted]
    ok = (p_s[:-1] == p_s[1:]) & (c_s[:-1] != c_s[1:])
    tids = ctx['t_tids']
    pset = set(zip(tids[idx_sorted[:-1][ok]].tolist(), tids[idx_sorted[1:][ok]].tolist()))

    tp_p = len(pset & ctx['gset'])
    n_pred_p = len(pset)
    n_gt_p = len(ctx['gt_pairs_loc'])
    if n_gt_p > 0:
        gt_pl = ctx['gt_pairs_loc']
        hit_cnt = int(np.sum(loc_to_pid[gt_pl[:, 0]] == loc_to_pid[gt_pl[:, 1]]))
    else:
        hit_cnt = 0
    p = (tp_p / n_pred_p) if n_pred_p else 0.0
    r = (hit_cnt / n_gt_p) if n_gt_p else 0.0
    hf1 = (2.0 * p * r / (p + r)) if (p + r) else 0.0
    return {
        'idf1': idf1, 'idtp': idtp, 'n_gt': ctx['n_gt'], 'n_pred': ctx['n_pred'],
        'handoff_p': p, 'handoff_r': r, 'handoff_f1': hf1,
        'h_tp': tp_p, 'h_hit': hit_cnt, 'h_pred': n_pred_p, 'h_gt': n_gt_p,
    }


def _fast_link_metrics(ctx, S, thr):
    """Exact replica of assoc.link + global IDF1 + evaluate.handoff_prf on pre-indexed ctx."""
    n_t = len(ctx['t'])
    mk = (S >= thr) if thr > 0 else (S > 0)
    n = int(np.count_nonzero(mk))
    if n == 0:
        del mk
        loc_to_pid = np.arange(n_t, dtype=np.int64)
    elif n <= 45000:
        ue, ve = np.nonzero(mk)
        del mk
        loc_to_pid = _link_bipartite_csgraph(n_t, ue, ve, S[ue, ve])
    else:
        del mk
        loc_to_pid = _link_submatrix(n_t, S, thr)
    return _metrics_from_pids(ctx, loc_to_pid)


def _eval_grid_fast_inner(ctx, S, thr_grid, meta):
    out = []
    n_t = len(ctx['t'])
    th_min = min(thr_grid)
    mask0 = (S >= th_min) if th_min > 0 else (S > 0)
    n0 = int(np.count_nonzero(mask0))
    if n0 <= 45000:
        u0, v0 = np.nonzero(mask0)
        w0 = S[u0, v0]
    else:
        u0 = v0 = w0 = None
    del mask0
    last = None
    for thr in thr_grid:
        if u0 is not None:
            m = (w0 >= thr) if thr > 0 else (w0 > 0)
            n = int(np.count_nonzero(m))
            if last is None or n != last[0]:
                pids = _link_bipartite_csgraph(n_t, u0[m], v0[m], w0[m])
                last = (n, _metrics_from_pids(ctx, pids))
        else:
            mk = (S >= thr) if thr > 0 else (S > 0)
            n = int(np.count_nonzero(mk))
            if last is None or n != last[0]:
                if n == 0:
                    del mk
                    pids = np.arange(n_t, dtype=np.int64)
                elif n <= 45000:
                    ue, ve = np.nonzero(mk)
                    del mk
                    pids = _link_bipartite_csgraph(n_t, ue, ve, S[ue, ve])
                else:
                    del mk
                    pids = _link_submatrix(n_t, S, thr)
                last = (n, _metrics_from_pids(ctx, pids))
            else:
                del mk
        out.append({**meta, 'min_score': float(thr), 'n_pairs': n, **last[1]})
    return out


def _eval_grid_fast(ctx, S, thr_grid, meta):
    return _with_mem_retry(_eval_grid_fast_inner, ctx, S, thr_grid, meta)


def _fit_win_topo(raw_pairs, k_val, mt_val, pm_val, signed_share, min_trans_signed=None):
    """Refit Edge dict from pre-extracted transition pairs with custom (k, min_trans, p_min)."""
    mts = int(mt_val if min_trans_signed is None else max(mt_val, min_trans_signed))
    cfg = {
        'k': float(k_val),
        'min_trans': int(mt_val),
        'p_min': float(pm_val),
        'signed_share': float(signed_share),
        'min_trans_signed': mts,
    }
    return assoc.fit(raw_pairs, cfg)


def _em_fit_with_shared_e0(hc, hf, cams, base_ec, s0, s_e, n_iter, lam_fit, e0_ids=None, win_grid=None):
    """Run iterative EM sharing E0 clustering; if win_grid given, returns {(k,mt,pm): tp} at final step."""
    r, o = base_ec.get('reentry', False), base_ec.get('overlap', False)
    o0 = o and base_ec.get('e0_overlap', True)
    if e0_ids is None:
        e0_ids = [assoc.associate(h, None, cams, FPS, feat=f, alpha=1.0, min_score=s0, reentry=r, overlap=o0) for h, f in zip(hc, hf)]
    if win_grid is None:
        win_grid = [(base_ec['k'], base_ec['min_trans'], base_ec['p_min'])]
    hp0 = [h.assign(gid=h.tracklet_id.map(i).to_numpy()) for h, i in zip(hc, e0_ids)]
    raw0 = m2_reference_topology.topo(hp0, cams, nodes=True, self_loops=r, overlap=o)['pairs']

    res = {}
    base_mts = base_ec.get('min_trans_signed', base_ec['min_trans'])
    base_ss = base_ec.get('signed_share', 0.0)
    for (kv, mt, pm) in win_grid:
        ec_w = {**base_ec, 'k': kv, 'min_trans': mt, 'p_min': pm, 'min_trans_signed': max(mt, base_mts), 'signed_share': base_ss}
        tp = assoc.fit(raw0, ec_w)
        ids = e0_ids
        for _ in range(n_iter):
            ids = [assoc.link(*m4_em.scores(h, tp, cams, f, ec_w, lam_fit), s_e) for h, f in zip(hc, hf)]
            hp_it = [h.assign(gid=h.tracklet_id.map(i).to_numpy()) for h, i in zip(hc, ids)]
            tp = assoc.fit(m2_reference_topology.topo(hp_it, cams, nodes=True, self_loops=r, overlap=o)['pairs'], ec_w)
        res[(kv, mt, pm)] = (tp, ids)
    return res


def _build_static_scene_worker(args):
    """Build and cache static IoU/handoff/cos structures once per scene s (shared across tune & LOSO-10)."""
    s, sp, gtc = args
    cp = os.path.join(CACHE_DIR, f'static_ctx_{s}_v1.pkl')
    if os.path.isfile(cp):
        return cp
    tr_s, d_s = m3_oracle_topo_only.load_ep(s)
    gt_s = tracklets.label_rows(d_s, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    feat_s = reid.load(s)
    cs_map = {}
    for cs, cams in sp['camera_sets'].items():
        cs_map[cs] = _prep_scene_cs_ctx(tr_s, gt_s, cams, tr_s, feat_s)
    _atomic_pickle_dump({'tr': tr_s, 'cs_map': cs_map}, cp)
    print(f'  static_ctx {s} cached', flush=True)
    return cp


def _load_ctx_with_nodes(s, cs, gms):
    """Load precomputed static ctx for (s, cs) in milliseconds and attach current fold's n_start/n_end."""
    st = pickle.load(open(os.path.join(CACHE_DIR, f'static_ctx_{s}_v1.pkl'), 'rb'))
    ctx = dict(st['cs_map'][cs])
    ctx['t'] = nodes.label(gms, ctx['t'])
    return ctx


def _delta123_tune_worker(args):
    """Evaluate all Delta-1, Delta-2, Delta-3 tune grids for one leave-one-out tune scene -> per-scene cache."""
    s, tune_scenes, sp, gtc, m3, cfg, sym_picks = args
    out_cp = os.path.join(CACHE_DIR, f'delta123_tune_{s}_v1.pkl')
    if os.path.isfile(out_cp):
        return out_cp
    hs = [h for h in tune_scenes if h != s]
    hist_ep = [m3_oracle_topo_only.load_ep(h)[0] for h in hs]
    gms = m4_run.fit_nodes(hist_ep)
    hn = [nodes.label(gms, h) for h in hist_ep]
    hn_unlab = [h.assign(gid=-1) for h in hn]
    hf = [reid.load(h) for h in hs]

    feat_s = reid.load(s)
    w_def = (m3['w_p'], m3['w_t'])

    rows = []
    part_cp = os.path.join(CACHE_DIR, f'delta123_tune_{s}_parts_v1.pkl')
    done_parts = pickle.load(open(part_cp, 'rb')) if os.path.isfile(part_cp) else {}
    for cs, cams in sp['camera_sets'].items():
        if all((cs, sn) in done_parts for sn in cfg['em_settings']):
            for sn in cfg['em_settings']:
                rows.extend(done_parts[(cs, sn)])
            continue
        ctx = _load_ctx_with_nodes(s, cs, gms)
        t = ctx['t']
        cos_mat = ctx['cos_mat']
        hc_lab = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
        hc_unlab = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn_unlab]

        for sn, st in cfg['em_settings'].items():
            if (cs, sn) in done_parts:
                rows.extend(done_parts[(cs, sn)])
                continue
            cs_sn_rows = []
            A = assoc.scores(t, None, cams, FPS, feat_s, 1.0, reentry=st['reentry'], overlap=st['overlap'])[1]
            # Frozen m4.yaml EM & Oracle topologies + raw transition pairs for window tuning
            e_fz = cfg['em'][cs][sn]
            ec_fz = {**m3, **st, **m4_em.options(e_fz)}
            tp_em_fz = _with_mem_retry(m4_em.fit, hc_unlab, hf, cams, ec_fz, e_fz['s0'], e_fz['s0'], e_fz['n_iter'], e_fz['lam'])[-1][0]
            pairs_or = m2_reference_topology.topo(hc_lab, cams, nodes=True, self_loops=st['reentry'], overlap=st['overlap'])['pairs']
            tp_or_fz = assoc.fit(pairs_or, {**m3, **st})

            # V_gate EM trajectory pairs (from sym_picks)
            sp_vg = sym_picks[(cs, sn, 'V_gate')]
            s_opts = {'e0_overlap': sp_vg['e0_overlap'], 'signed_share': sp_vg['signed_share'], 'min_trans_signed': sp_vg['min_trans_signed']} if sn == 'full' else {}
            ec_vg = {**m3, **st, **s_opts}
            lam_vg = 0.2 if sp_vg['lam'] is None or (isinstance(sp_vg['lam'], float) and np.isnan(sp_vg['lam'])) else float(sp_vg['lam'])
            _, ids_vg = _with_mem_retry(m4_em.fit, hc_unlab, hf, cams, ec_vg, sp_vg['s0'], sp_vg['s0'], sp_vg['n_iter'], lam_vg)[-1]
            hp_vg = [h.assign(gid=h.tracklet_id.map(i).to_numpy()) for h, i in zip(hc_unlab, ids_vg)]
            pairs_vg = m2_reference_topology.topo(hp_vg, cams, nodes=True, self_loops=st['reentry'], overlap=st['overlap'])['pairs']

            bmeta = {'scene': s, 'camera_set': cs, 'setting': sn}

            # --- DELTA-1: Gate Window Width & Admission Tuning ---
            ss_vg = ec_vg.get('signed_share', 0.0)
            mts_vg = ec_vg.get('min_trans_signed', 3)
            G_vg_cache = {}
            for kv in K_GRID:
                for mt, pm in ADM_GRID:
                    tp_w = _fit_win_topo(pairs_vg, kv, mt, pm, ss_vg, mts_vg)
                    G_vg_cache[(kv, mt, pm)] = assoc.gate(tp_w, t, FPS, w_def)

            # 1a) em_gatea_tunedwin (all 6x3x7x20 = 2520) & em_gatea_bmatch subset
            bm_wins = set(BMATCH_FULL_WINS if sn == 'full' else BMATCH_PLAIN_WINS)
            bm_alphas = set(BMATCH_FULL_ALPHAS if sn == 'full' else BMATCH_PLAIN_ALPHAS)
            vg_g_cache = {}
            for (kv, mt, pm), G_w in G_vg_cache.items():
                wtag = _win_tag(kv, mt, pm)
                in_bm_w = (kv, mt, pm) in bm_wins
                sig = hashlib.blake2b(G_w.tobytes(), digest_size=16).digest()
                hit = vg_g_cache.get(sig)
                if hit is not None and np.array_equal(G_w, hit[0]):
                    for r0 in hit[1]:
                        cs_sn_rows.append({
                            **r0, 'cfg_k': kv, 'cfg_mt': mt, 'cfg_pm': pm,
                            'cfg_tag': wtag, 'in_bmatch': bool(in_bm_w and r0['hp'] in bm_alphas),
                        })
                    continue
                cur_rows = []
                for alpha in ALPHA_7:
                    S = np.where(G_w > 0, np.maximum(alpha * cos_mat + (1.0 - alpha) * G_w, 1e-9), 0.0)
                    cur_rows.extend(_eval_grid_fast(ctx, S, GRID, {
                        **bmeta, 'delta': 'delta1', 'method': f'em_gatea_tunedwin_{sn}',
                        'cfg_k': kv, 'cfg_mt': mt, 'cfg_pm': pm, 'cfg_wp': w_def[0], 'cfg_wt': w_def[1],
                        'cfg_tag': wtag, 'hp': float(alpha), 'in_bmatch': bool(in_bm_w and alpha in bm_alphas),
                    }))
                    del S
                vg_g_cache[sig] = (G_w, cur_rows)
                cs_sn_rows.extend(cur_rows)

            # 1b) em_gatea_infitwin (k, mt, pm inside iterative EM fit on V_gate settings)
            infit_res = _with_mem_retry(_em_fit_with_shared_e0, hc_unlab, hf, cams, ec_vg, sp_vg['s0'], sp_vg['s0'], sp_vg['n_iter'], lam_vg, win_grid=INFIT_WINS)
            for (kv, mt, pm), (tp_if, _) in infit_res.items():
                wtag = _win_tag(kv, mt, pm)
                G_if = assoc.gate(tp_if, t, FPS, w_def)
                for alpha in ALPHA_7:
                    S = np.where(G_if > 0, np.maximum(alpha * cos_mat + (1.0 - alpha) * G_if, 1e-9), 0.0)
                    cs_sn_rows.extend(_eval_grid_fast(ctx, S, GRID, {
                        **bmeta, 'delta': 'delta1', 'method': f'em_gatea_infitwin_{sn}',
                        'cfg_k': kv, 'cfg_mt': mt, 'cfg_pm': pm, 'cfg_wp': w_def[0], 'cfg_wt': w_def[1],
                        'cfg_tag': wtag, 'hp': float(alpha), 'in_bmatch': False,
                    }))
                    del S
                del G_if

            # 1c) oracle_gatea_tunedwin & oracle_bonus_tunedwin (GRID_BONUS avoids dense <0.70 bottleneck)
            or_g_cache = {}
            for kv in K_GRID:
                for mt, pm in ADM_GRID:
                    wtag = _win_tag(kv, mt, pm)
                    tp_ow = _fit_win_topo(pairs_or, kv, mt, pm, 0.0, mt)
                    G_ow = assoc.gate(tp_ow, t, FPS, w_def)
                    sig = hashlib.blake2b(G_ow.tobytes(), digest_size=16).digest()
                    hit = or_g_cache.get(sig)
                    if hit is not None and np.array_equal(G_ow, hit[0]):
                        for r0 in hit[1]:
                            cs_sn_rows.append({**r0, 'cfg_k': kv, 'cfg_mt': mt, 'cfg_pm': pm, 'cfg_tag': wtag})
                        continue
                    cur_rows = []
                    for alpha in ALPHA_7:
                        S = np.where(G_ow > 0, np.maximum(alpha * cos_mat + (1.0 - alpha) * G_ow, 1e-9), 0.0)
                        cur_rows.extend(_eval_grid_fast(ctx, S, GRID, {
                            **bmeta, 'delta': 'delta1', 'method': f'oracle_gatea_tunedwin_{sn}',
                            'cfg_k': kv, 'cfg_mt': mt, 'cfg_pm': pm, 'cfg_wp': w_def[0], 'cfg_wt': w_def[1],
                            'cfg_tag': wtag, 'hp': float(alpha), 'in_bmatch': False,
                        }))
                        del S
                    for lam in LAM_5:
                        S = np.where(A > 0, A + lam * G_ow, 0.0)
                        cur_rows.extend(_eval_grid_fast(ctx, S, GRID_BONUS, {
                            **bmeta, 'delta': 'delta1', 'method': f'oracle_bonus_tunedwin_{sn}',
                            'cfg_k': kv, 'cfg_mt': mt, 'cfg_pm': pm, 'cfg_wp': w_def[0], 'cfg_wt': w_def[1],
                            'cfg_tag': wtag, 'hp': float(lam), 'in_bmatch': False,
                        }))
                        del S
                    or_g_cache[sig] = (G_ow, cur_rows)
                    cs_sn_rows.extend(cur_rows)

            # --- DELTA-2: Exact 2x2 Candidate-Set x Score-Form Ablation ---
            for tname, tp_fz in (('em', tp_em_fz), ('oracle', tp_or_fz)):
                G_fz = assoc.gate(tp_fz, t, FPS, w_def)
                for lam in LAM_5:
                    # C_all x sAdd
                    S = np.where(A > 0, A + lam * G_fz, 0.0)
                    cs_sn_rows.extend(_eval_grid_fast(ctx, S, GRID_BONUS, {
                        **bmeta, 'delta': 'delta2', 'method': f'{tname}_cAll_sAdd_{sn}',
                        'cfg_k': 2.0, 'cfg_mt': 3, 'cfg_pm': 0.05, 'cfg_wp': w_def[0], 'cfg_wt': w_def[1],
                        'cfg_tag': 'fz', 'hp': float(lam), 'in_bmatch': False,
                    }))
                    del S
                    # C_win x sAdd
                    S = np.where(G_fz > 0, np.maximum(cos_mat + lam * G_fz, 1e-9), 0.0)
                    cs_sn_rows.extend(_eval_grid_fast(ctx, S, GRID, {
                        **bmeta, 'delta': 'delta2', 'method': f'{tname}_cWin_sAdd_{sn}',
                        'cfg_k': 2.0, 'cfg_mt': 3, 'cfg_pm': 0.05, 'cfg_wp': w_def[0], 'cfg_wt': w_def[1],
                        'cfg_tag': 'fz', 'hp': float(lam), 'in_bmatch': False,
                    }))
                    del S
                for alpha in ALPHA_7:
                    # C_all x sConv
                    S = np.where(A > 0, np.maximum(alpha * A + (1.0 - alpha) * G_fz, 1e-9), 0.0)
                    cs_sn_rows.extend(_eval_grid_fast(ctx, S, GRID_SCONV_ALL, {
                        **bmeta, 'delta': 'delta2', 'method': f'{tname}_cAll_sConv_{sn}',
                        'cfg_k': 2.0, 'cfg_mt': 3, 'cfg_pm': 0.05, 'cfg_wp': w_def[0], 'cfg_wt': w_def[1],
                        'cfg_tag': 'fz', 'hp': float(alpha), 'in_bmatch': False,
                    }))
                    del S
                    # C_win x sConv (identical to standard gate)
                    S = np.where(G_fz > 0, np.maximum(alpha * cos_mat + (1.0 - alpha) * G_fz, 1e-9), 0.0)
                    cs_sn_rows.extend(_eval_grid_fast(ctx, S, GRID, {
                        **bmeta, 'delta': 'delta2', 'method': f'{tname}_cWin_sConv_{sn}',
                        'cfg_k': 2.0, 'cfg_mt': 3, 'cfg_pm': 0.05, 'cfg_wp': w_def[0], 'cfg_wt': w_def[1],
                        'cfg_tag': 'fz', 'hp': float(alpha), 'in_bmatch': False,
                    }))
                    del S
                del G_fz

            # --- DELTA-3: (w_p, w_t) Sensitivity ---
            for tname, tp_fz in (('em', tp_em_fz), ('oracle', tp_or_fz)):
                G_s = assoc.gate(tp_fz, t, FPS, None)  # pure normalized time score in [0, 1]
                has_e = G_s > 0
                p_mat = np.zeros_like(G_s)
                if has_e.any():
                    src_n = t['n_end'].to_numpy()
                    dst_n = t['n_start'].to_numpy()
                    for (na, nb), edge in tp_fz.items():
                        ia, ib = np.flatnonzero(src_n == na), np.flatnonzero(dst_n == nb)
                        if len(ia) and len(ib):
                            p_mat[np.ix_(ia, ib)] = edge.p
                for (wp, wt) in WP_WT_GRID:
                    G_wp = np.where(has_e, wp * p_mat + wt * G_s, 0.0)
                    wtag = _wp_tag(wp, wt)
                    for lam in LAM_5:
                        S = np.where(A > 0, A + lam * G_wp, 0.0)
                        cs_sn_rows.extend(_eval_grid_fast(ctx, S, GRID_BONUS, {
                            **bmeta, 'delta': 'delta3_wp', 'method': f'{tname}_bonus_{wtag}_{sn}',
                            'cfg_k': 2.0, 'cfg_mt': 3, 'cfg_pm': 0.05, 'cfg_wp': wp, 'cfg_wt': wt,
                            'cfg_tag': wtag, 'hp': float(lam), 'in_bmatch': False,
                        }))
                        del S
                    for alpha in ALPHA_7:
                        S = np.where(G_wp > 0, np.maximum(alpha * cos_mat + (1.0 - alpha) * G_wp, 1e-9), 0.0)
                        cs_sn_rows.extend(_eval_grid_fast(ctx, S, GRID, {
                            **bmeta, 'delta': 'delta3_wp', 'method': f'{tname}_gatea_{wtag}_{sn}',
                            'cfg_k': 2.0, 'cfg_mt': 3, 'cfg_pm': 0.05, 'cfg_wp': wp, 'cfg_wt': wt,
                            'cfg_tag': wtag, 'hp': float(alpha), 'in_bmatch': False,
                        }))
                        del S
                    del G_wp
                del G_s, has_e, p_mat

            done_parts[(cs, sn)] = cs_sn_rows
            _atomic_pickle_dump(done_parts, part_cp)
            print(f'    tune {s} {cs}/{sn} checkpointed ({len(cs_sn_rows)} rows)', flush=True)
            rows.extend(cs_sn_rows)
            del cs_sn_rows, vg_g_cache, or_g_cache, G_vg_cache, infit_res, A
            gc.collect()
        del ctx, cos_mat, t
        gc.collect()

    df_out = pd.DataFrame(rows)
    assert len(df_out) == 35368, f'unexpected row count {len(df_out)}'
    _atomic_pickle_dump(df_out, out_cp)
    if os.path.isfile(part_cp):
        os.remove(part_cp)
    print(f'  Delta-1/2/3 tune {s} done ({len(df_out)} grid rows -> {out_cp})', flush=True)
    del rows, df_out
    gc.collect()
    return out_cp


def _pick_delta_tune(df_tune_grid):
    """Select optimal hyperparameters on 6 tune scenes with deterministic tie-breaking."""
    picks = {}
    summ = []
    # Also derive em_gatea_bmatch from in_bmatch slice of em_gatea_tunedwin
    parts = [df_tune_grid]
    bm_df = df_tune_grid[df_tune_grid['in_bmatch']].copy()
    if len(bm_df):
        bm_df['method'] = bm_df['method'].str.replace('_tunedwin_', '_bmatch_', regex=False)
        parts.append(bm_df)
    df_all = pd.concat(parts, ignore_index=True)

    grp_cols = ['camera_set', 'setting', 'delta', 'method']
    cfg_cols = ['cfg_k', 'cfg_mt', 'cfg_pm', 'cfg_wp', 'cfg_wt', 'cfg_tag', 'hp', 'min_score']
    for (cs, sn, dtag, method), g in df_all.groupby(grp_cols):
        agg = g.groupby(cfg_cols, as_index=False).agg(
            idf1_mean=('idf1', 'mean'),
            hf1_mean=('handoff_f1', 'mean'),
        )
        agg['_neg_pm'] = -agg['cfg_pm']
        agg['_wp_dev'] = (agg['cfg_wp'] - 0.5).abs()
        mx = agg['idf1_mean'].max()
        cand = agg[agg['idf1_mean'] >= mx - TOL].sort_values(
            ['cfg_k', 'cfg_mt', '_neg_pm', '_wp_dev', 'cfg_wp', 'hp', 'min_score'], kind='mergesort'
        ).iloc[0]
        picks[(cs, method)] = {
            'camera_set': cs, 'setting': sn, 'delta': dtag, 'method': method,
            'cfg_k': float(cand['cfg_k']), 'cfg_mt': int(cand['cfg_mt']), 'cfg_pm': float(cand['cfg_pm']),
            'cfg_wp': float(cand['cfg_wp']), 'cfg_wt': float(cand['cfg_wt']),
            'cfg_tag': str(cand['cfg_tag']), 'hp': float(cand['hp']), 'min_score': float(cand['min_score']),
            'n_grid_cells': int(len(agg)),
            'tune_mean_idf1': float(cand['idf1_mean']),
            'tune_mean_handoff_f1': float(cand['hf1_mean']),
        }
        summ.append(picks[(cs, method)])
    return picks, pd.DataFrame(summ).sort_values(['delta', 'camera_set', 'setting', 'method']).reset_index(drop=True)


def _eval_delta123_on_eval_scenes(eval_scenes, tune_scenes, picks, sp, gtc, m3, cfg, sym_picks, cache_obj):
    """Single-pass evaluation of locked Delta-1/2/3 picks + frozen/sym refs on dev (s01) & test (s14, s17, s19)."""
    hist_ep = [m3_oracle_topo_only.load_ep(h)[0] for h in tune_scenes]
    gms = m4_run.fit_nodes(hist_ep)
    hn = [nodes.label(gms, h) for h in hist_ep]
    hn_unlab = [h.assign(gid=-1) for h in hn]
    hf = [reid.load(h) for h in tune_scenes]
    w_def = (m3['w_p'], m3['w_t'])

    # Pre-fit topologies needed on full 6-scene tune history
    hist_tops = {}
    for cs, cams in sp['camera_sets'].items():
        hc_lab = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
        hc_unlab = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn_unlab]
        pairs_or = {}
        pairs_vg = {}
        tp_em_fz = {}
        tp_or_fz = {}
        tp_vg_base = {}
        infit_map = {}
        for sn, st in cfg['em_settings'].items():
            e_fz = cfg['em'][cs][sn]
            ec_fz = {**m3, **st, **m4_em.options(e_fz)}
            tp_em_fz[sn] = m4_em.fit(hc_unlab, hf, cams, ec_fz, e_fz['s0'], e_fz['s0'], e_fz['n_iter'], e_fz['lam'])[-1][0]
            pairs_or[sn] = m2_reference_topology.topo(hc_lab, cams, nodes=True, self_loops=st['reentry'], overlap=st['overlap'])['pairs']
            tp_or_fz[sn] = assoc.fit(pairs_or[sn], {**m3, **st})

            sp_vg = sym_picks[(cs, sn, 'V_gate')]
            s_opts = {'e0_overlap': sp_vg['e0_overlap'], 'signed_share': sp_vg['signed_share'], 'min_trans_signed': sp_vg['min_trans_signed']} if sn == 'full' else {}
            ec_vg = {**m3, **st, **s_opts}
            lam_vg = 0.2 if sp_vg['lam'] is None or (isinstance(sp_vg['lam'], float) and np.isnan(sp_vg['lam'])) else float(sp_vg['lam'])
            tp_vg, ids_vg = m4_em.fit(hc_unlab, hf, cams, ec_vg, sp_vg['s0'], sp_vg['s0'], sp_vg['n_iter'], lam_vg)[-1]
            tp_vg_base[sn] = tp_vg
            hp_vg = [h.assign(gid=h.tracklet_id.map(i).to_numpy()) for h, i in zip(hc_unlab, ids_vg)]
            pairs_vg[sn] = m2_reference_topology.topo(hp_vg, cams, nodes=True, self_loops=st['reentry'], overlap=st['overlap'])['pairs']

            pk_if = picks[(cs, f'em_gatea_infitwin_{sn}')]
            w_if = (pk_if['cfg_k'], pk_if['cfg_mt'], pk_if['cfg_pm'])
            infit_map[sn] = _em_fit_with_shared_e0(hc_unlab, hf, cams, ec_vg, sp_vg['s0'], sp_vg['s0'], sp_vg['n_iter'], lam_vg, win_grid=[w_if])[w_if][0]

            sp_va = sym_picks[(cs, sn, 'V_add')]
            sa_opts = {'e0_overlap': sp_va['e0_overlap'], 'signed_share': sp_va['signed_share'], 'min_trans_signed': sp_va['min_trans_signed']} if sn == 'full' else {}
            ec_va = {**m3, **st, **sa_opts}
            lam_va = 0.2 if sp_va['lam'] is None or (isinstance(sp_va['lam'], float) and np.isnan(sp_va['lam'])) else float(sp_va['lam'])
            tp_vg_base[('V_add', sn)] = m4_em.fit(hc_unlab, hf, cams, ec_va, sp_va['s0'], sp_va['s0'], sp_va['n_iter'], lam_va)[-1][0]

        hist_tops[cs] = {
            'pairs_or': pairs_or, 'pairs_vg': pairs_vg, 'tp_em_fz': tp_em_fz,
            'tp_or_fz': tp_or_fz, 'tp_vg_base': tp_vg_base, 'infit_map': infit_map,
        }

    rows = []
    blocks_30 = {}
    eval_pids = {}
    eval_tops = {}
    for s in eval_scenes:
        tr, d = m3_oracle_topo_only.load_ep(s)
        gt_df = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
        feat = reid.load(s)
        trn = nodes.label(gms, tr)
        own = pd.Series(tr.tracklet_id.values, tr.tracklet_id)
        eval_pids[s] = {}
        eval_tops[s] = {}

        for cs, cams in sp['camera_sets'].items():
            ht = hist_tops[cs]
            t = trn[trn['cam'].isin(cams)].reset_index(drop=True)
            cos_mat = feat.loc[t['tracklet_id']].to_numpy() @ feat.loc[t['tracklet_id']].to_numpy().T
            A_cache = {sn: assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=st['reentry'], overlap=st['overlap'])[1]
                       for sn, st in cfg['em_settings'].items()}

            g0 = evaluate._prep(gt_df, cams, 1, 0)
            p0 = evaluate._prep(gt_df.assign(id=gt_df['tracklet_id']), cams, 1, 0)
            m_iou = g0.merge(p0, on=['cam', 'frame'], suffixes=('_g', '_p'))
            ix = (np.minimum(m_iou.x_g + m_iou.w_g, m_iou.x_p + m_iou.w_p) - np.maximum(m_iou.x_g, m_iou.x_p)).clip(lower=0)
            iy = (np.minimum(m_iou.y_g + m_iou.h_g, m_iou.y_p + m_iou.h_p) - np.maximum(m_iou.y_g, m_iou.y_p)).clip(lower=0)
            inter = ix * iy
            m_iou = m_iou[inter / (m_iou.w_g * m_iou.h_g + m_iou.w_p * m_iou.h_p - inter) >= 0.5]
            base_m = m_iou[['frame', 'id_g', 'id_p']].reset_index(drop=True)
            n_gt_cs, n_pred_cs = len(g0), len(p0)
            c0 = base_m.groupby(['id_g', 'id_p'], as_index=False).size().rename(columns={'size': 'n'})
            if s in ('s14', 's17', 's19'):
                step30 = 30 * FPS
                nb30 = int(max(g0.frame.max(), p0.frame.max()) // step30) + 1
                ng30 = np.bincount(g0.frame // step30, minlength=nb30)
                npd30 = np.bincount(p0.frame // step30, minlength=nb30)
                base_b30 = (
                    base_m.assign(block=base_m.frame.to_numpy() // step30)
                    .groupby(['block', 'id_g', 'id_p'], as_index=False).size().rename(columns={'size': 'n'})
                )

            eval_pids[s][cs] = {}
            eval_tops[s][cs] = {'gms': gms, 'em_fz': ht['tp_em_fz'], 'or_fz': ht['tp_or_fz'], 'vg_win': {}}

            def _record_arm(method, sn, delta_tag, S_m, hp, ms, cfg_tag='fz'):
                ids = assoc.link(t, S_m, ms)
                pid = own.where(~tr.tracklet_id.isin(ids.index).values).fillna(ids.astype(str))
                eval_pids[s][cs][method] = pid
                c_glob = c0.assign(id_p=c0['id_p'].map(pid)).groupby(['id_g', 'id_p'])['n'].sum()
                if len(c_glob):
                    gi_g = {g: i for i, g in enumerate(c_glob.index.get_level_values(0).unique())}
                    pi_g = {p: i for i, p in enumerate(c_glob.index.get_level_values(1).unique())}
                    mat_g = np.zeros((len(gi_g), len(pi_g)))
                    mat_g[[gi_g[g] for g, _ in c_glob.index], [pi_g[p] for _, p in c_glob.index]] = c_glob.to_numpy()
                    r_g, k_g = linear_sum_assignment(-mat_g)
                    idtp_v = int(mat_g[r_g, k_g].sum())
                else:
                    idtp_v = 0
                idf1_v = (2.0 * idtp_v / (n_gt_cs + n_pred_cs)) if (n_gt_cs + n_pred_cs) else 0.0
                hom = evaluate.handoff_prf(tr, pid, cams=cams)
                rows.append({
                    'scene': s, 'camera_set': cs, 'setting': sn, 'delta': delta_tag, 'method': method,
                    'cfg_tag': cfg_tag, 'picked_hp': hp, 'picked_min_score': ms,
                    'idtp': idtp_v, 'n_gt': n_gt_cs, 'n_pred': n_pred_cs, 'idf1': idf1_v,
                    'h_tp': int(round(hom['precision'] * hom['n_pred_pairs'])),
                    'h_hit': int(round(hom['recall'] * hom['n_gt_pairs'])),
                    'h_pred': hom['n_pred_pairs'], 'h_gt': hom['n_gt_pairs'],
                    'handoff_p': hom['precision'], 'handoff_r': hom['recall'], 'handoff_f1': hom['f1'],
                })
                if s in ('s14', 's17', 's19'):
                    c_blk = base_b30.assign(id_p=base_b30['id_p'].map(pid)).groupby(['block', 'id_g', 'id_p'], as_index=False)['n'].sum()
                    c_blk = c_blk[['block', 'id_g', 'id_p', 'n']].copy()
                    c_blk['gi'], c_blk['pi'] = pd.factorize(c_blk['id_g'])[0], pd.factorize(c_blk['id_p'])[0]
                    h_blk = bb3.handoff_blocks(tr, pid, cams, step30, nb30)
                    fx = bb3.fixed_blocks(c_blk, nb30)
                    assert int(fx.sum()) == idtp_v
                    blocks_30[(30, s, cs, method)] = (c_blk, ng30, npd30, h_blk, fx)

            c_m4 = cfg['controls'][cs]
            for sn in ('full', 'plain'):
                # Frozen m4-v5 & sym references
                _record_arm(f'a01_{sn}', sn, 'ref', A_cache[sn], 0.0, float(c_m4[f'a01_{sn}']['min_score']))
                e_fz = cfg['em'][cs][sn]
                G_em = assoc.gate(ht['tp_em_fz'][sn], t, FPS, w_def)
                _record_arm(f'em_{sn}', sn, 'ref', m4_ablate.bonus(A_cache[sn], G_em, e_fz['lam']), e_fz['lam'], float(cfg['min_score'][cs][f'em_{sn}']))
                a_eg = float(c_m4[f'em_gatea_{sn}']['alpha'])
                _record_arm(f'em_gatea_{sn}', sn, 'ref', np.where(G_em > 0, np.maximum(a_eg * cos_mat + (1.0 - a_eg) * G_em, 1e-9), 0.0), a_eg, float(c_m4[f'em_gatea_{sn}']['min_score']))

                G_or = assoc.gate(ht['tp_or_fz'][sn], t, FPS, w_def)
                l_ob = float(c_m4[f'oracle_bonus_{sn}']['lam'])
                _record_arm(f'oracle_bonus_{sn}', sn, 'ref', m4_ablate.bonus(A_cache[sn], G_or, l_ob), l_ob, float(c_m4[f'oracle_bonus_{sn}']['min_score']))
                a_og = float(c_m4[f'oracle_gatea_{sn}']['alpha'])
                _record_arm(f'oracle_gatea_{sn}', sn, 'ref', np.where(G_or > 0, np.maximum(a_og * cos_mat + (1.0 - a_og) * G_or, 1e-9), 0.0), a_og, float(c_m4[f'oracle_gatea_{sn}']['min_score']))

                sp_va = sym_picks[(cs, sn, 'V_add')]
                sp_vg = sym_picks[(cs, sn, 'V_gate')]
                G_va = assoc.gate(ht['tp_vg_base'][('V_add', sn)], t, FPS, w_def)
                G_vg = assoc.gate(ht['tp_vg_base'][sn], t, FPS, w_def)
                _record_arm(f'em_sym_add_{sn}', sn, 'sym_ref', m4_ablate.bonus(A_cache[sn], G_va, sp_va['lam_score']), sp_va['lam_score'], sp_va['min_score'])
                _record_arm(f'em_sym_gate_{sn}', sn, 'sym_ref', np.where(G_vg > 0, np.maximum(sp_vg['alpha'] * cos_mat + (1.0 - sp_vg['alpha']) * G_vg, 1e-9), 0.0), sp_vg['alpha'], sp_vg['min_score'])

                # Evaluate all picked Delta-1, Delta-2, Delta-3 arms
                ss_vg = sp_vg['signed_share'] if sn == 'full' else 0.0
                mts_vg = sp_vg['min_trans_signed'] if sn == 'full' else 3
                for (c2, m), pk in sorted(picks.items()):
                    if c2 != cs or pk['setting'] != sn:
                        continue
                    hp, ms = pk['hp'], pk['min_score']
                    if m in (f'em_gatea_bmatch_{sn}', f'em_gatea_tunedwin_{sn}'):
                        tp_w = _fit_win_topo(ht['pairs_vg'][sn], pk['cfg_k'], pk['cfg_mt'], pk['cfg_pm'], ss_vg, mts_vg)
                        eval_tops[s][cs]['vg_win'][m] = tp_w
                        G_w = assoc.gate(tp_w, t, FPS, w_def)
                        S = np.where(G_w > 0, np.maximum(hp * cos_mat + (1.0 - hp) * G_w, 1e-9), 0.0)
                    elif m == f'em_gatea_infitwin_{sn}':
                        tp_if = ht['infit_map'][sn]
                        eval_tops[s][cs]['vg_win'][m] = tp_if
                        G_if = assoc.gate(tp_if, t, FPS, w_def)
                        S = np.where(G_if > 0, np.maximum(hp * cos_mat + (1.0 - hp) * G_if, 1e-9), 0.0)
                    elif m == f'oracle_gatea_tunedwin_{sn}':
                        tp_ow = _fit_win_topo(ht['pairs_or'][sn], pk['cfg_k'], pk['cfg_mt'], pk['cfg_pm'], 0.0, pk['cfg_mt'])
                        eval_tops[s][cs]['vg_win'][m] = tp_ow
                        G_ow = assoc.gate(tp_ow, t, FPS, w_def)
                        S = np.where(G_ow > 0, np.maximum(hp * cos_mat + (1.0 - hp) * G_ow, 1e-9), 0.0)
                    elif m == f'oracle_bonus_tunedwin_{sn}':
                        tp_ow = _fit_win_topo(ht['pairs_or'][sn], pk['cfg_k'], pk['cfg_mt'], pk['cfg_pm'], 0.0, pk['cfg_mt'])
                        G_ow = assoc.gate(tp_ow, t, FPS, w_def)
                        S = np.where(A_cache[sn] > 0, A_cache[sn] + hp * G_ow, 0.0)
                    elif m.startswith('em_cAll_sAdd_') or m.startswith('oracle_cAll_sAdd_'):
                        G_f = G_em if m.startswith('em_') else G_or
                        S = np.where(A_cache[sn] > 0, A_cache[sn] + hp * G_f, 0.0)
                    elif m.startswith('em_cWin_sAdd_') or m.startswith('oracle_cWin_sAdd_'):
                        G_f = G_em if m.startswith('em_') else G_or
                        S = np.where(G_f > 0, np.maximum(cos_mat + hp * G_f, 1e-9), 0.0)
                    elif m.startswith('em_cAll_sConv_') or m.startswith('oracle_cAll_sConv_'):
                        G_f = G_em if m.startswith('em_') else G_or
                        S = np.where(A_cache[sn] > 0, np.maximum(hp * A_cache[sn] + (1.0 - hp) * G_f, 1e-9), 0.0)
                    elif m.startswith('em_cWin_sConv_') or m.startswith('oracle_cWin_sConv_'):
                        G_f = G_em if m.startswith('em_') else G_or
                        S = np.where(G_f > 0, np.maximum(hp * cos_mat + (1.0 - hp) * G_f, 1e-9), 0.0)
                    elif '_bonus_wp' in m or '_gatea_wp' in m:
                        tp_f = ht['tp_em_fz'][sn] if m.startswith('em_') else ht['tp_or_fz'][sn]
                        w_pt = (pk['cfg_wp'], pk['cfg_wt'])
                        G_wp = assoc.gate(tp_f, t, FPS, w_pt)
                        S = (
                            np.where(A_cache[sn] > 0, A_cache[sn] + hp * G_wp, 0.0)
                            if '_bonus_' in m
                            else np.where(G_wp > 0, np.maximum(hp * cos_mat + (1.0 - hp) * G_wp, 1e-9), 0.0)
                        )
                    else:
                        raise ValueError(m)
                    _record_arm(m, sn, pk['delta'], S, hp, ms, cfg_tag=pk['cfg_tag'])

    df_eval = pd.DataFrame(rows)
    # Parity verify frozen m4-v5 references against cache_obj
    for s in ('s14', 's17', 's19'):
        for cs in ('cams11', 'cams16'):
            for m_chk in ('a01_full', 'em_full', 'em_gatea_full', 'oracle_bonus_full', 'oracle_gatea_full',
                          'a01_plain', 'em_plain', 'em_gatea_plain', 'oracle_bonus_plain', 'oracle_gatea_plain'):
                assert eval_pids[s][cs][m_chk].equals(cache_obj['scene_objs'][s]['pids'][cs][m_chk]), (s, cs, m_chk)

    ref_t = pd.read_csv(os.path.join(ROOT, 'reports', 'm4_test_m4-v5.csv'))
    t_only = df_eval[df_eval['scene'].isin(['s14', 's17', 's19'])].copy()
    chk = t_only.merge(ref_t, left_on=['scene', 'camera_set', 'method'], right_on=['scene', 'camera_set', 'group'], suffixes=('_nd', '_ref'))
    assert len(chk) == 60
    assert (chk['idf1_nd'] - chk['idf1_ref']).abs().max() < 1e-12
    assert (chk['handoff_f1_nd'] - chk['handoff_f1_ref']).abs().max() < 1e-12
    print(f'  Delta-1/2/3 m4-v5 exact parity check passed across {len(chk)} test rows', flush=True)

    sum_cols = ['idtp', 'n_gt', 'n_pred', 'h_tp', 'h_hit', 'h_pred', 'h_gt']
    p_test = t_only.groupby(['camera_set', 'setting', 'delta', 'method', 'cfg_tag', 'picked_hp', 'picked_min_score'], as_index=False)[sum_cols].sum()
    p_test['scene'] = 'pooled_test'
    p_test['idf1'] = 2.0 * p_test['idtp'] / (p_test['n_gt'] + p_test['n_pred'])
    p_test['handoff_p'] = np.where(p_test['h_pred'] > 0, p_test['h_tp'] / np.where(p_test['h_pred'] > 0, p_test['h_pred'], 1.0), 0.0)
    p_test['handoff_r'] = np.where(p_test['h_gt'] > 0, p_test['h_hit'] / np.where(p_test['h_gt'] > 0, p_test['h_gt'], 1.0), 0.0)
    p_test['handoff_f1'] = np.where(
        (p_test['handoff_p'] + p_test['handoff_r']) > 0,
        2.0 * p_test['handoff_p'] * p_test['handoff_r'] / (p_test['handoff_p'] + p_test['handoff_r']),
        0.0,
    )
    df_all = pd.concat([df_eval, p_test[df_eval.columns]], ignore_index=True)
    return df_all, blocks_30, eval_pids, eval_tops


def run_delta2_and_delta13_bootstrap(blocks, test_scenes, n_boot=10000):
    """Run B=10,000 30s paired block bootstrap for Delta-1/2/3 contrasts plus 2x2 factorial main effects."""
    pairs_by_cs = {}
    for cs in ('cams11', 'cams16'):
        plist = []
        for sn in ('full', 'plain'):
            plist += [
                # Delta-1
                (f'em_{sn}', f'em_gatea_bmatch_{sn}'),
                (f'em_sym_add_{sn}', f'em_gatea_bmatch_{sn}'),
                (f'em_{sn}', f'em_gatea_tunedwin_{sn}'),
                (f'em_sym_add_{sn}', f'em_gatea_tunedwin_{sn}'),
                (f'em_{sn}', f'em_gatea_infitwin_{sn}'),
                (f'em_gatea_bmatch_{sn}', f'a01_{sn}'),
                (f'em_gatea_tunedwin_{sn}', f'a01_{sn}'),
                (f'em_gatea_infitwin_{sn}', f'a01_{sn}'),
                (f'em_gatea_tunedwin_{sn}', f'em_gatea_{sn}'),
                (f'oracle_bonus_{sn}', f'oracle_gatea_tunedwin_{sn}'),
                (f'oracle_bonus_tunedwin_{sn}', f'oracle_gatea_tunedwin_{sn}'),
                (f'oracle_gatea_tunedwin_{sn}', f'oracle_gatea_{sn}'),
                # Delta-2 2x2 pairwise
                (f'em_cAll_sAdd_{sn}', f'em_cAll_sConv_{sn}'),
                (f'em_cWin_sAdd_{sn}', f'em_cWin_sConv_{sn}'),
                (f'em_cAll_sAdd_{sn}', f'em_cWin_sAdd_{sn}'),
                (f'em_cAll_sConv_{sn}', f'em_cWin_sConv_{sn}'),
                (f'em_cAll_sAdd_{sn}', f'em_cWin_sConv_{sn}'),
                (f'oracle_cAll_sAdd_{sn}', f'oracle_cAll_sConv_{sn}'),
                (f'oracle_cWin_sAdd_{sn}', f'oracle_cWin_sConv_{sn}'),
                (f'oracle_cAll_sAdd_{sn}', f'oracle_cWin_sAdd_{sn}'),
                (f'oracle_cAll_sConv_{sn}', f'oracle_cWin_sConv_{sn}'),
                (f'oracle_cAll_sAdd_{sn}', f'oracle_cWin_sConv_{sn}'),
            ]
            # Delta-3 (w_p, w_t)
            for tname in ('em', 'oracle'):
                plist.append((f'{tname}_bonus_wp50_{sn}', f'{tname}_gatea_wp50_{sn}'))
                for (wp, wt) in WP_WT_GRID:
                    wtg = _wp_tag(wp, wt)
                    if wtg != 'wp50':
                        plist.append((f'{tname}_bonus_{wtg}_{sn}', f'{tname}_bonus_wp50_{sn}'))
                        plist.append((f'{tname}_gatea_{wtg}_{sn}', f'{tname}_gatea_wp50_{sn}'))
                    plist.append((f'{tname}_bonus_{wtg}_{sn}', f'{tname}_gatea_{wtg}_{sn}'))
        pairs_by_cs[cs] = plist

    df_b = r1c.run_30s_linear_bootstrap(blocks, test_scenes, pairs_by_cs, n_boot=n_boot)

    # Also compute exact B=10,000 2x2 factorial main effects:
    # ME_cand = 0.5*((cAll_sAdd - cWin_sAdd) + (cAll_sConv - cWin_sConv))
    # ME_form = 0.5*((cAll_sAdd - cAll_sConv) + (cWin_sAdd - cWin_sConv))
    rng = np.random.default_rng(bb4.SEED)
    first_m = pairs_by_cs['cams11'][0][0]
    nbs = {s: len(blocks[(30, s, 'cams11', first_m)][1]) for s in test_scenes}
    draws = [{s: np.bincount(rng.integers(0, nbs[s], nbs[s]), minlength=nbs[s]).astype(np.float64) for s in test_scenes} for _ in range(n_boot)]
    W_mat = {s: np.vstack([d[s] for d in draws]) for s in test_scenes}

    def _hf1(h0, h1, h2, h3):
        hp = np.where(h2 > 0, h0 / np.where(h2 > 0, h2, 1.0), 0.0)
        hr = np.where(h3 > 0, h1 / np.where(h3 > 0, h3, 1.0), 0.0)
        den = hp + hr
        return np.where(den > 0, 2.0 * hp * hr / np.where(den > 0, den, 1.0), 0.0)

    me_rows = []
    for cs in ('cams11', 'cams16'):
        for sn in ('full', 'plain'):
            for tname in ('em', 'oracle'):
                arms4 = [f'{tname}_cAll_sAdd_{sn}', f'{tname}_cAll_sConv_{sn}', f'{tname}_cWin_sAdd_{sn}', f'{tname}_cWin_sConv_{sn}']
                obs_m, rep_m, jk_m, jkb_m, sc_m = {}, {}, {}, {}, {}
                for grp in arms4:
                    fx_o = sum(blocks[(30, s, cs, grp)][4].sum() for s in test_scenes)
                    ng_o = sum(blocks[(30, s, cs, grp)][1].sum() for s in test_scenes)
                    np_o = sum(blocks[(30, s, cs, grp)][2].sum() for s in test_scenes)
                    h_o = sum(blocks[(30, s, cs, grp)][3].sum(axis=1) for s in test_scenes)
                    obs_m[grp] = (float(2.0 * fx_o / (ng_o + np_o)), float(_hf1(h_o[0], h_o[1], h_o[2], h_o[3])))
                    fx_b = np.zeros(n_boot); ng_b = np.zeros(n_boot); npd_b = np.zeros(n_boot); h_b = np.zeros((4, n_boot))
                    for s in test_scenes:
                        _, ng_s, npd_s, h_s, fx_s = blocks[(30, s, cs, grp)]
                        Ws = W_mat[s]
                        fx_b += Ws @ fx_s; ng_b += Ws @ ng_s; npd_b += Ws @ npd_s; h_b += h_s @ Ws.T
                    rep_m[grp] = (2.0 * fx_b / (ng_b + npd_b), _hf1(h_b[0], h_b[1], h_b[2], h_b[3]))
                    jk_fx, jk_ho = [], []; jkb_fx, jkb_ho = {}, {}
                    sc_m[grp] = {}
                    for s in test_scenes:
                        _, ng_s, npd_s, h_s, fx_s = blocks[(30, s, cs, grp)]
                        den_o = (ng_o - ng_s) + (np_o - npd_s)
                        jk_fx.append(2.0 * (fx_o - fx_s) / den_o)
                        jk_ho.append(_hf1(h_o[0] - h_s[0], h_o[1] - h_s[1], h_o[2] - h_s[2], h_o[3] - h_s[3]))
                        den_b = (ng_b[:, None] - ng_s[None, :]) + (npd_b[:, None] - npd_s[None, :])
                        jkb_fx[s] = 2.0 * (fx_b[:, None] - fx_s[None, :]) / den_b
                        jkb_ho[s] = _hf1(h_b[0][:, None] - h_s[0][None, :], h_b[1][:, None] - h_s[1][None, :],
                                         h_b[2][:, None] - h_s[2][None, :], h_b[3][:, None] - h_s[3][None, :])
                        hs_v = h_s.sum(axis=1)
                        sc_m[grp][s] = (float(2.0 * fx_s.sum() / (ng_s.sum() + npd_s.sum())), float(_hf1(hs_v[0], hs_v[1], hs_v[2], hs_v[3])))
                    jk_m[grp] = (np.concatenate(jk_fx), np.concatenate(jk_ho))
                    jkb_m[grp] = (jkb_fx, jkb_ho)

                aA, aC, wA, wC = arms4
                for me_name, fn in (
                    (f'{tname}_2x2_ME_cand_{sn}', lambda d: 0.5 * ((d[aA] - d[wA]) + (d[aC] - d[wC]))),
                    (f'{tname}_2x2_ME_form_{sn}', lambda d: 0.5 * ((d[aA] - d[aC]) + (d[wA] - d[wC]))),
                    (f'{tname}_2x2_inter_{sn}', lambda d: (d[aA] - d[wA]) - (d[aC] - d[wC])),
                ):
                    for mi, mname in enumerate(('idf1_fixed', 'handoff_f1')):
                        th = fn({g: obs_m[g][mi] for g in arms4})
                        b_vec = fn({g: rep_m[g][mi] for g in arms4})
                        jk_vec = fn({g: jk_m[g][mi] for g in arms4})
                        var0, idx0 = 0.0, 0
                        for s in test_scenes:
                            xs = jk_vec[idx0:idx0 + nbs[s]]; idx0 += nbs[s]
                            var0 += ((nbs[s] - 1.0) / nbs[s]) * np.sum((xs - xs.mean()) ** 2)
                        se0 = float(np.sqrt(var0))
                        varb = np.zeros(n_boot, dtype=np.float64)
                        for s in test_scenes:
                            Ws = W_mat[s]
                            xs = fn({g: jkb_m[g][mi][s] for g in arms4})
                            ns = Ws.sum(axis=1); mu = np.sum(Ws * xs, axis=1) / ns
                            varb += ((ns - 1.0) / np.where(ns > 0, ns, 1.0)) * np.sum(Ws * (xs - mu[:, None]) ** 2, axis=1)
                        iv = bb3.intervals(th, b_vec, jk_vec)
                        st = bb3.studentized(th, se0, b_vec, np.sqrt(varb))
                        sc_d = {}
                        pos = neg = 0
                        for s in test_scenes:
                            ds = fn({g: sc_m[g][s][mi] for g in arms4})
                            sc_d[f'diff_{s}'] = ds
                            if ds > 0:
                                pos += 1
                            elif ds < 0:
                                neg += 1
                        lo_u = iv['bca_lo'] if iv['bca_reliable'] else iv['basic_lo']
                        hi_u = iv['bca_hi'] if iv['bca_reliable'] else iv['basic_hi']
                        me_rows.append({
                            'block_s': 30, 'camera_set': cs, 'comparison': me_name, 'metric': mname, 'observed': th,
                            **iv, **st, 'lo_used': lo_u, 'hi_used': hi_u,
                            'scenes_pos': pos, 'scenes_neg': neg, **sc_d, 'share_gt0': float((b_vec > 0).mean()), 'B': n_boot,
                        })
    df_out = pd.concat([df_b, pd.DataFrame(me_rows)], ignore_index=True)
    df_out['verdict_r1m2'] = [
        _r1m2_verdict(r.lo_used, r.hi_used, int(r.scenes_pos), int(r.scenes_neg), 3)
        for r in df_out.itertuples()
    ]
    return df_out


def analyze_delta3_idtp_and_out_of_window(cache_obj, eval_pids, eval_tops, sp):
    """Decompose IDTP into within-cam re-entry vs cross-cam gains + out-of-window realized recall + worker-hour units."""
    m4_arms = [
        'a00', 'a01_full', 'em_full', 'em_gatea_full', 'em_gate_full',
        'cho_bonus_full', 'chow_bonus_full', 'lin_all_bonus_full', 'lin_gt_bonus_full',
        'oracle_bonus_full', 'oracle_gatea_full',
        'a01_plain', 'em_plain', 'em_gatea_plain', 'em_gate_plain',
        'cho', 'chow', 'lin_all', 'lin_gt',
        'cho_bonus_plain', 'chow_bonus_plain', 'lin_all_bonus_plain', 'lin_gt_bonus_plain',
        'oracle_bonus_plain', 'oracle_gatea_plain',
    ]
    new_gate_arms = [
        'em_sym_add_full', 'em_sym_gate_full', 'em_gatea_bmatch_full', 'em_gatea_tunedwin_full', 'em_gatea_infitwin_full',
        'oracle_bonus_tunedwin_full', 'oracle_gatea_tunedwin_full',
        'em_sym_add_plain', 'em_sym_gate_plain', 'em_gatea_bmatch_plain', 'em_gatea_tunedwin_plain', 'em_gatea_infitwin_plain',
        'oracle_bonus_tunedwin_plain', 'oracle_gatea_tunedwin_plain',
    ]
    rows = []
    for s in ('s14', 's17', 's19'):
        so = cache_obj['scene_objs'][s]
        gt_df, tr_df = so['gt'], so['tr']
        for cs, cams in sp['camera_sets'].items():
            # Precompute c0 once per (s, cs)
            g0 = evaluate._prep(gt_df, cams, 1, 0)
            p0 = evaluate._prep(gt_df.assign(id=gt_df['tracklet_id']), cams, 1, 0)
            c0 = evaluate._idtp_counts(g0, p0, 0.5).rename('n').reset_index()
            n_gt = len(g0)
            n_pred = len(p0)

            tr_c = tr_df[tr_df['cam'].isin(cams)].reset_index(drop=True)
            tid_to_cam = tr_c.set_index('tracklet_id')['cam'].to_dict()
            tid_to_gid = tr_c.set_index('tracklet_id')['gid'].to_dict()
            gms = eval_tops[s][cs]['gms']
            trn_c = nodes.label(gms, tr_c).set_index('tracklet_id')
            gtp = evaluate._adjacent_pairs(tr_c, 'gid', cams)
            gset = set(zip(gtp['a'].tolist(), gtp['b'].tolist()))

            # Preclassify every GT handoff under em_fz and oracle_fz (and dynamic vg_win when applicable)
            def _classify_gtp(tp_dict):
                strata = []
                for a_id, b_id in zip(gtp['a'], gtp['b']):
                    ra, rb = trn_c.loc[a_id], trn_c.loc[b_id]
                    edge_k = (str(ra['n_end']), str(rb['n_start']))
                    dt_s = (int(rb['f_start']) - int(ra['f_end'])) / float(FPS)
                    if int(rb['f_start']) <= int(ra['f_start']):
                        strata.append('missing_or_tie')
                    elif edge_k not in tp_dict:
                        strata.append('missing_or_tie')
                    elif float(tp_dict[edge_k].score([dt_s])[0]) > 0.0:
                        strata.append('in_window')
                    else:
                        strata.append('out_window_on_edge')
                return np.array(strata)

            strat_em = {sn: _classify_gtp(eval_tops[s][cs]['em_fz'][sn]) for sn in ('full', 'plain')}
            strat_or = {sn: _classify_gtp(eval_tops[s][cs]['or_fz'][sn]) for sn in ('full', 'plain')}

            def _idtp_for_series(id_map_series):
                c_g = c0.assign(id_p=c0['id_p'].map(id_map_series)).groupby(['id_g', 'id_p'])['n'].sum()
                if not len(c_g):
                    return 0
                gi = {g: i for i, g in enumerate(c_g.index.get_level_values(0).unique())}
                pi = {p: i for i, p in enumerate(c_g.index.get_level_values(1).unique())}
                mat = np.zeros((len(gi), len(pi)))
                mat[[gi[g] for g, _ in c_g.index], [pi[p] for _, p in c_g.index]] = c_g.to_numpy()
                r, c = linear_sum_assignment(-mat)
                return int(mat[r, c].sum())

            idtp_a00 = _idtp_for_series(so['pids'][cs]['a00'])

            for arm in m4_arms + new_gate_arms:
                pid = so['pids'][cs][arm] if arm in so['pids'][cs] else eval_pids[s][cs][arm]
                idtp_tot = _idtp_for_series(pid)
                # Suppress cross-camera joins while preserving within-camera clusters (direct self-reentry + cross-cam round-trips)
                pid_within = pd.Series(
                    {tid: f"{tid_to_cam[tid]}::{pid[tid]}" for tid in tr_c['tracklet_id']},
                    name='id',
                )
                idtp_within = _idtp_for_series(pid_within)
                if arm == 'a00':
                    assert idtp_within == idtp_a00, (s, cs, arm, idtp_within, idtp_a00)

                sn = 'none' if arm == 'a00' else ('plain' if (arm.endswith('_plain') or arm in ('cho', 'chow', 'lin_all', 'lin_gt')) else 'full')
                sn_ref = 'full' if sn == 'none' else sn
                # Reference topology defining in-window vs out-of-window
                if arm in eval_tops[s][cs]['vg_win']:
                    st_arr = _classify_gtp(eval_tops[s][cs]['vg_win'][arm])
                elif arm.startswith('oracle_'):
                    st_arr = strat_or[sn_ref]
                else:
                    st_arr = strat_em[sn_ref]

                pid_map = pid.to_dict()
                t_loc = tr_c.assign(pid=tr_c['tracklet_id'].map(pid_map))
                pr_adj = evaluate._adjacent_pairs(t_loc, 'pid', cams)
                pset = set(zip(pr_adj['a'].tolist(), pr_adj['b'].tolist()))
                h_tp_exact = len(pset & gset)
                h_fp_skip = sum(1 for a, b in (pset - gset) if tid_to_gid[a] == tid_to_gid[b])
                h_fp_wrong = sum(1 for a, b in (pset - gset) if tid_to_gid[a] != tid_to_gid[b])

                gt_exact_hit = np.array([(a, b) in pset for a, b in zip(gtp['a'], gtp['b'])], dtype=bool)
                gt_conn_hit = np.array([pid_map[a] == pid_map[b] for a, b in zip(gtp['a'], gtp['b'])], dtype=bool)

                m_in = st_arr == 'in_window'
                m_out = st_arr == 'out_window_on_edge'
                m_mis = st_arr == 'missing_or_tie'
                m_nonwin = m_out | m_mis

                rows.append({
                    'scene': s, 'camera_set': cs, 'setting': sn, 'arm': arm,
                    'n_gt': n_gt, 'n_pred': n_pred, 'idtp_total': idtp_tot,
                    'idtp_a00': idtp_a00, 'idtp_within_only': idtp_within,
                    'd_idtp_within': idtp_within - idtp_a00,
                    'd_idtp_cross': idtp_tot - idtp_within,
                    'd_idtp_net': idtp_tot - idtp_a00,
                    'idf1': 2.0 * idtp_tot / (n_gt + n_pred),
                    'idf1_cross_only': 2.0 * (idtp_a00 + (idtp_tot - idtp_within)) / (n_gt + n_pred),
                    'cross_headroom_frac': (idtp_tot - idtp_within) / max(1, n_gt - idtp_a00),
                    'h_gt': len(gtp), 'h_pred': len(pset), 'h_tp_exact': h_tp_exact,
                    'h_hit': int(gt_conn_hit.sum()), 'h_multihop_hit': int(gt_conn_hit.sum()) - h_tp_exact,
                    'h_fp_skip': h_fp_skip, 'h_fp_wrong': h_fp_wrong,
                    'n_in_win': int(m_in.sum()), 'tp_in_win_exact': int(gt_exact_hit[m_in].sum()), 'hit_in_win_conn': int(gt_conn_hit[m_in].sum()),
                    'n_out_edge': int(m_out.sum()), 'tp_out_edge_exact': int(gt_exact_hit[m_out].sum()), 'hit_out_edge_conn': int(gt_conn_hit[m_out].sum()),
                    'n_miss_tie': int(m_mis.sum()), 'tp_miss_exact': int(gt_exact_hit[m_mis].sum()), 'hit_miss_conn': int(gt_conn_hit[m_mis].sum()),
                    'n_nonwin': int(m_nonwin.sum()), 'tp_nonwin_exact': int(gt_exact_hit[m_nonwin].sum()), 'hit_nonwin_conn': int(gt_conn_hit[m_nonwin].sum()),
                })

    df = pd.DataFrame(rows)
    sum_cols = [c for c in df.columns if c not in ('scene', 'camera_set', 'setting', 'arm', 'idf1', 'idf1_cross_only', 'cross_headroom_frac')]
    pooled = df.groupby(['camera_set', 'setting', 'arm'], as_index=False)[sum_cols].sum()
    pooled['scene'] = 'pooled_test'
    pooled['idf1'] = 2.0 * pooled['idtp_total'] / (pooled['n_gt'] + pooled['n_pred'])
    pooled['idf1_cross_only'] = 2.0 * (pooled['idtp_a00'] + pooled['d_idtp_cross']) / (pooled['n_gt'] + pooled['n_pred'])
    pooled['cross_headroom_frac'] = pooled['d_idtp_cross'] / (pooled['n_gt'] - pooled['idtp_a00']).clip(lower=1)
    out = pd.concat([df, pooled[df.columns]], ignore_index=True)

    # Recall ratios + operational worker-hour rates (23 FPS)
    out['r_in_win_exact'] = np.where(out['n_in_win'] > 0, out['tp_in_win_exact'] / np.where(out['n_in_win'] > 0, out['n_in_win'], 1), 0.0)
    out['r_in_win_conn'] = np.where(out['n_in_win'] > 0, out['hit_in_win_conn'] / np.where(out['n_in_win'] > 0, out['n_in_win'], 1), 0.0)
    out['r_out_edge_exact'] = np.where(out['n_out_edge'] > 0, out['tp_out_edge_exact'] / np.where(out['n_out_edge'] > 0, out['n_out_edge'], 1), 0.0)
    out['r_out_edge_conn'] = np.where(out['n_out_edge'] > 0, out['hit_out_edge_conn'] / np.where(out['n_out_edge'] > 0, out['n_out_edge'], 1), 0.0)
    out['r_nonwin_exact'] = np.where(out['n_nonwin'] > 0, out['tp_nonwin_exact'] / np.where(out['n_nonwin'] > 0, out['n_nonwin'], 1), 0.0)
    out['r_nonwin_conn'] = np.where(out['n_nonwin'] > 0, out['hit_nonwin_conn'] / np.where(out['n_nonwin'] > 0, out['n_nonwin'], 1), 0.0)
    out['handoff_p'] = np.where(out['h_pred'] > 0, out['h_tp_exact'] / np.where(out['h_pred'] > 0, out['h_pred'], 1), 0.0)
    out['handoff_r'] = np.where(out['h_gt'] > 0, out['h_hit'] / np.where(out['h_gt'] > 0, out['h_gt'], 1), 0.0)
    out['handoff_f1'] = np.where((out['handoff_p'] + out['handoff_r']) > 0, 2.0 * out['handoff_p'] * out['handoff_r'] / (out['handoff_p'] + out['handoff_r']), 0.0)
    out['worker_hours'] = out['n_gt'] / (float(FPS) * 3600.0)
    out['d_idtp_cross_wmin_per_wh'] = (out['d_idtp_cross'] / (float(FPS) * 60.0)) / out['worker_hours']
    out['h_tp_exact_per_wh'] = out['h_tp_exact'] / out['worker_hours']
    out['h_hit_per_wh'] = out['h_hit'] / out['worker_hours']
    out['h_fp_wrong_per_wh'] = out['h_fp_wrong'] / out['worker_hours']
    return out


def _fit_loso_history_bundle(hist_scenes, sp, m3, cfg):
    """Fit compact topology bundle on any list of history scenes for LOSO-10."""
    hist_ep = [m3_oracle_topo_only.load_ep(h)[0] for h in hist_scenes]
    gms = m4_run.fit_nodes(hist_ep)
    hn = [nodes.label(gms, h) for h in hist_ep]
    hn_unlab = [h.assign(gid=-1) for h in hn]
    hf = [reid.load(h) for h in hist_scenes]
    out = {'gms': gms}
    for cs, cams in sp['camera_sets'].items():
        hc_lab = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
        hc_unlab = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn_unlab]
        cs_d = {}
        for sn, st in cfg['em_settings'].items():
            b140_opts = {'e0_overlap': True, 'signed_share': 0.0, 'min_trans_signed': 3} if sn == 'full' else {}
            b140_ec = {**m3, **st, **b140_opts}
            e0_ids = [assoc.associate(h, None, cams, FPS, feat=f, alpha=1.0, min_score=0.80, reentry=st['reentry'], overlap=st['overlap']) for h, f in zip(hc_unlab, hf)]
            cs_d[('em_b140', sn)] = _with_mem_retry(r1c._em_fit_shared_b140, hc_unlab, hf, cams, b140_ec, 0.80, LAM_140)
            tp_gdef = cs_d[('em_b140', sn)][0.2]
            # Also get raw pairs from lam=0.2 EM trajectory for k-window tuning (reusing e0_ids)
            _, ids1 = _with_mem_retry(
                _em_fit_with_shared_e0, hc_unlab, hf, cams, b140_ec, 0.80, 0.80, 1, 0.2, e0_ids=e0_ids
            )[(b140_ec['k'], b140_ec['min_trans'], b140_ec['p_min'])]
            hp1 = [h.assign(gid=h.tracklet_id.map(i).to_numpy()) for h, i in zip(hc_unlab, ids1)]
            raw1 = m2_reference_topology.topo(hp1, cams, nodes=True, self_loops=st['reentry'], overlap=st['overlap'])['pairs']
            cs_d[('em_win', sn)] = {kv: _fit_win_topo(raw1, kv, 3, 0.05, 0.0, 3) for kv in LOSO_WIN_KS}
            cs_d[('em_gate_def', sn)] = tp_gdef
            cs_d[('oracle', sn)] = assoc.fit(m2_reference_topology.topo(hc_lab, cams, nodes=True, self_loops=st['reentry'], overlap=st['overlap'])['pairs'], {**m3, **st})
        out[cs] = cs_d
    return out


def _eval_bundle_on_scenes(scenes, bundle, sp, gtc, m3, cfg, method_picks=None):
    """Evaluate LOSO-10 candidate grids (or picked single cells) on precomputed static_ctx scenes."""
    w_def = (m3['w_p'], m3['w_t'])
    rows = []
    for s in scenes:
        feat = _with_mem_retry(reid.load, s)
        for cs, cams in sp['camera_sets'].items():
            ctx = _with_mem_retry(_load_ctx_with_nodes, s, cs, bundle['gms'])
            cos_mat = ctx['cos_mat']
            t = ctx['t']
            cs_d = bundle[cs]
            for sn, st in cfg['em_settings'].items():
                def _one_sn():
                    sn_rows = []
                    A = assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=st['reentry'], overlap=st['overlap'])[1]
                    bm = {'scene': s, 'camera_set': cs, 'setting': sn}

                    def _run_m(mname, eval_iter):
                        for cfg_k, S_m, hp_v, thr_g in eval_iter:
                            sn_rows.extend(_eval_grid_fast_inner(ctx, S_m, thr_g, {**bm, 'method': mname, 'cfg_k': float(cfg_k), 'hp': float(hp_v)}))
                            del S_m

                    if method_picks is None:
                        _run_m(f'a01_{sn}', ((2.0, A, 0.0, GRID_BONUS),))
                        _run_m(f'em_b140_{sn}', ((2.0, np.where(A > 0, A + lam * assoc.gate(cs_d[('em_b140', sn)][lam], t, FPS, w_def), 0.0), lam, GRID_BONUS) for lam in LAM_140))
                        Gg = assoc.gate(cs_d[('em_gate_def', sn)], t, FPS, w_def)
                        _run_m(f'em_gatea_b140_{sn}', ((2.0, np.where(Gg > 0, np.maximum(alp * cos_mat + (1.0 - alp) * Gg, 1e-9), 0.0), alp, GRID) for alp in ALPHA_7))
                        del Gg
                        def _win_iter():
                            for kv in LOSO_WIN_KS:
                                Gw = assoc.gate(cs_d[('em_win', sn)][kv], t, FPS, w_def)
                                for alp in ALPHA_7:
                                    yield (kv, np.where(Gw > 0, np.maximum(alp * cos_mat + (1.0 - alp) * Gw, 1e-9), 0.0), alp, GRID)
                                del Gw
                        _run_m(f'em_gatea_win_{sn}', _win_iter())
                        Go = assoc.gate(cs_d[('oracle', sn)], t, FPS, w_def)
                        _run_m(f'oracle_bonus_{sn}', ((2.0, np.where(A > 0, A + lam * Go, 0.0), lam, GRID_BONUS) for lam in LAM_5))
                        _run_m(f'oracle_gatea_{sn}', ((2.0, np.where(Go > 0, np.maximum(alp * cos_mat + (1.0 - alp) * Go, 1e-9), 0.0), alp, GRID) for alp in ALPHA_7))
                        del Go
                    else:
                        for mname in (f'a01_{sn}', f'em_b140_{sn}', f'em_gatea_b140_{sn}', f'em_gatea_win_{sn}', f'oracle_bonus_{sn}', f'oracle_gatea_{sn}'):
                            pk = method_picks[(cs, mname)]
                            kv, hp_v, ms_v = pk['cfg_k'], pk['hp'], pk['min_score']
                            if mname.startswith('a01_'):
                                S_m = A
                            elif mname.startswith('em_b140_'):
                                tp = cs_d[('em_b140', sn)][min(LAM_140, key=lambda x: abs(x - hp_v))]
                                S_m = np.where(A > 0, A + hp_v * assoc.gate(tp, t, FPS, w_def), 0.0)
                            elif mname.startswith('em_gatea_b140_'):
                                G_m = assoc.gate(cs_d[('em_gate_def', sn)], t, FPS, w_def)
                                S_m = np.where(G_m > 0, np.maximum(hp_v * cos_mat + (1.0 - hp_v) * G_m, 1e-9), 0.0)
                            elif mname.startswith('em_gatea_win_'):
                                G_m = assoc.gate(cs_d[('em_win', sn)][kv], t, FPS, w_def)
                                S_m = np.where(G_m > 0, np.maximum(hp_v * cos_mat + (1.0 - hp_v) * G_m, 1e-9), 0.0)
                            elif mname.startswith('oracle_bonus_'):
                                G_m = assoc.gate(cs_d[('oracle', sn)], t, FPS, w_def)
                                S_m = np.where(A > 0, A + hp_v * G_m, 0.0)
                            elif mname.startswith('oracle_gatea_'):
                                G_m = assoc.gate(cs_d[('oracle', sn)], t, FPS, w_def)
                                S_m = np.where(G_m > 0, np.maximum(hp_v * cos_mat + (1.0 - hp_v) * G_m, 1e-9), 0.0)
                            sn_rows.extend(_eval_grid_fast_inner(ctx, S_m, [ms_v], {**bm, 'method': mname, 'cfg_k': float(kv), 'hp': float(hp_v)}))
                            del S_m
                    del A
                    return sn_rows

                rows.extend(_with_mem_retry(_one_sn))
            del ctx, cos_mat, t
            gc.collect()
    return rows


def _build_loso_h6_plan():
    """Map each unique 6-scene inner history tuple to the union of val_3 scenes needing it."""
    h6_vals = {}
    for s_eval in ALL_10:
        H_9 = [x for x in ALL_10 if x != s_eval]
        for k in range(3):
            val_3 = H_9[3 * k: 3 * k + 3]
            hist_6 = tuple(x for x in H_9 if x not in val_3)
            h6_vals.setdefault(hist_6, set()).update(val_3)
    return [(h6, tuple(s for s in ALL_10 if s in vals)) for h6, vals in h6_vals.items()]


def _loso_h6_worker(args):
    """Fit & evaluate one unique 6-scene LOSO inner history bundle -> per-h6 checkpoint."""
    hist_6, eval_val_scenes, sp, gtc, m3, cfg = args
    out_cp = os.path.join(CACHE_DIR, f"loso_h6_{'_'.join(hist_6)}_v1.pkl")
    if os.path.isfile(out_cp):
        return hist_6, out_cp
    b6 = _with_mem_retry(_fit_loso_history_bundle, list(hist_6), sp, m3, cfg)
    rows = _with_mem_retry(_eval_bundle_on_scenes, list(eval_val_scenes), b6, sp, gtc, m3, cfg, method_picks=None)
    _atomic_pickle_dump(pd.DataFrame(rows), out_cp)
    del b6, rows
    gc.collect()
    return hist_6, out_cp


def _loso_outer_fold_worker(args):
    s_eval, h6_cp_map, sp, gtc, m3, cfg = args
    out_cp = os.path.join(CACHE_DIR, f'loso10_{s_eval}_v1.pkl')
    if os.path.isfile(out_cp):
        return out_cp
    H_9 = [x for x in ALL_10 if x != s_eval]
    inner_parts = []
    for k in range(3):
        val_3 = H_9[3 * k: 3 * k + 3]
        hist_6 = tuple(x for x in H_9 if x not in val_3)
        df_h6 = pickle.load(open(h6_cp_map[hist_6], 'rb'))
        inner_parts.append(df_h6[df_h6['scene'].isin(val_3)])
    df_in = pd.concat(inner_parts, ignore_index=True)
    picks = {}
    for (cs, method), g in df_in.groupby(['camera_set', 'method']):
        agg = g.groupby(['cfg_k', 'hp', 'min_score'], as_index=False)['idf1'].mean()
        mx = agg['idf1'].max()
        cand = agg[agg['idf1'] >= mx - TOL].sort_values(['cfg_k', 'hp', 'min_score'], kind='mergesort').iloc[0]
        picks[(cs, method)] = {'cfg_k': float(cand['cfg_k']), 'hp': float(cand['hp']), 'min_score': float(cand['min_score']), 'inner_idf1': float(cand['idf1'])}

    b9 = _with_mem_retry(_fit_loso_history_bundle, H_9, sp, m3, cfg)
    out_rows = _with_mem_retry(_eval_bundle_on_scenes, [s_eval], b9, sp, gtc, m3, cfg, method_picks=picks)
    for r in out_rows:
        r['inner_idf1'] = picks[(r['camera_set'], r['method'])]['inner_idf1']
    _atomic_pickle_dump(out_rows, out_cp)
    print(f'  LOSO-10 fold {s_eval} done -> {out_cp}', flush=True)
    del df_in, inner_parts, b9, out_rows
    gc.collect()
    return out_cp


def summarize_loso10(df_sc):
    """Compute scene-cluster B=10,000 bootstrap CIs, exact sign test, and Wilcoxon p across N=10 scenes."""
    contrasts = []
    for sn in ('full', 'plain'):
        contrasts += [
            (f'em_b140_{sn}', f'a01_{sn}'),
            (f'em_gatea_b140_{sn}', f'a01_{sn}'),
            (f'em_gatea_win_{sn}', f'a01_{sn}'),
            (f'em_b140_{sn}', f'em_gatea_b140_{sn}'),
            (f'em_b140_{sn}', f'em_gatea_win_{sn}'),
            (f'em_gatea_win_{sn}', f'em_gatea_b140_{sn}'),
            (f'oracle_bonus_{sn}', f'oracle_gatea_{sn}'),
            (f'oracle_bonus_{sn}', f'a01_{sn}'),
            (f'em_b140_{sn}', f'oracle_bonus_{sn}'),
        ]

    rng = np.random.default_rng(bb4.SEED)
    n_sc = len(ALL_10)
    boot_w = np.array([np.bincount(rng.integers(0, n_sc, n_sc), minlength=n_sc) for _ in range(10000)], dtype=np.float64)

    out = []
    for cs in ('cams11', 'cams16'):
        piv = {}
        for m in sorted(df_sc['method'].unique()):
            sub = df_sc[(df_sc['camera_set'] == cs) & (df_sc['method'] == m)].set_index('scene').reindex(ALL_10)
            if sub['idf1'].isna().any():
                continue
            piv[m] = sub
        for a, b in contrasts:
            if a not in piv or b not in piv:
                continue
            da, db = piv[a], piv[b]
            for metric in ('idf1', 'handoff_f1'):
                if metric == 'idf1':
                    num_a = da['idtp'].to_numpy(dtype=np.float64)
                    den_a = (da['n_gt'] + da['n_pred']).to_numpy(dtype=np.float64)
                    num_b = db['idtp'].to_numpy(dtype=np.float64)
                    den_b = (db['n_gt'] + db['n_pred']).to_numpy(dtype=np.float64)
                    obs_pooled = float(2.0 * num_a.sum() / den_a.sum() - 2.0 * num_b.sum() / den_b.sum())
                    b_pooled = 2.0 * (boot_w @ num_a) / (boot_w @ den_a) - 2.0 * (boot_w @ num_b) / (boot_w @ den_b)
                    s_diffs = da['idf1'].to_numpy(dtype=np.float64) - db['idf1'].to_numpy(dtype=np.float64)
                else:
                    def _hv(d):
                        return np.column_stack([d['h_tp'].to_numpy(), d['h_hit'].to_numpy(), d['h_pred'].to_numpy(), d['h_gt'].to_numpy()]).astype(np.float64)
                    def _hf1_vec(m4):
                        hp = np.where(m4[:, 2] > 0, m4[:, 0] / np.where(m4[:, 2] > 0, m4[:, 2], 1.0), 0.0)
                        hr = np.where(m4[:, 3] > 0, m4[:, 1] / np.where(m4[:, 3] > 0, m4[:, 3], 1.0), 0.0)
                        return np.where((hp + hr) > 0, 2.0 * hp * hr / np.where((hp + hr) > 0, hp + hr, 1.0), 0.0)
                    ma, mb = _hv(da), _hv(db)
                    obs_pooled = float(_hf1_vec(ma.sum(axis=0)[None, :])[0] - _hf1_vec(mb.sum(axis=0)[None, :])[0])
                    b_pooled = _hf1_vec(boot_w @ ma) - _hf1_vec(boot_w @ mb)
                    s_diffs = da['handoff_f1'].to_numpy(dtype=np.float64) - db['handoff_f1'].to_numpy(dtype=np.float64)

                pos = int((s_diffs > 0).sum())
                neg = int((s_diffs < 0).sum())
                nz = int(pos + neg)
                p_sign = float(binomtest(pos, nz, 0.5).pvalue) if nz > 0 else 1.0
                p_wilc = float(wilcoxon(s_diffs).pvalue) if np.any(s_diffs != 0) else 1.0
                ci_lo, ci_hi = float(np.percentile(b_pooled, 2.5)), float(np.percentile(b_pooled, 97.5))
                mean_d = float(np.mean(s_diffs))
                b_mean = boot_w @ s_diffs / n_sc
                mean_lo, mean_hi = float(np.percentile(b_mean, 2.5)), float(np.percentile(b_mean, 97.5))
                out.append({
                    'camera_set': cs, 'comparison': f'{a}-{b}', 'metric': metric, 'n_scenes': n_sc,
                    'pooled_diff': obs_pooled, 'pooled_ci95_lo': ci_lo, 'pooled_ci95_hi': ci_hi,
                    'scene_mean_diff': mean_d, 'scene_sd': float(np.std(s_diffs, ddof=1)),
                    'scene_mean_ci95_lo': mean_lo, 'scene_mean_ci95_hi': mean_hi,
                    'scenes_pos': pos, 'scenes_neg': neg, 'p_sign_2sided': p_sign, 'p_wilcoxon': p_wilc,
                    'share_gt0': float((b_pooled > 0).mean()),
                })
    return pd.DataFrame(out)


def selftest():
    # 1. Verify exact bit-for-bit parity of fast score/handoff evaluator against assoc.scores + evaluate.id_measures + evaluate.handoff_prf
    rng = np.random.default_rng(7)
    rows, f_list, box_rows = [], [], []
    cams = ['c01', 'c02']
    for i in range(6):
        c = cams[i % 2]
        t0 = i * 40
        tid = f's00-{c}-{i:05d}'
        gid = (i // 2) + 1
        rows.append((tid, 's00', c, gid, t0, t0 + 25, 25, f'{c}#0', f'{c}#0'))
        for fr in range(t0, t0 + 25):
            box_rows.append((c, fr, gid, 10.0 * (gid + 1), 20.0, 30.0, 60.0, tid))
        v = rng.normal(size=8); v /= np.linalg.norm(v)
        f_list.append(v)
    tr_df = pd.DataFrame(rows, columns=['tracklet_id', 'scene', 'cam', 'gid', 'f_start', 'f_end', 'n', 'n_start', 'n_end'])
    gt_df = pd.DataFrame(box_rows, columns=['cam', 'frame', 'id', 'x', 'y', 'w', 'h', 'tracklet_id'])
    feat_df = pd.DataFrame(np.array(f_list), index=tr_df['tracklet_id'])
    pairs = [{'src': 'c01#0', 'dst': 'c02#0', 'n': 4, 'dt_s': [0.5, 0.7, 0.8, 0.6]}]
    tp_base = assoc.fit(pairs, {'k': 2.0, 'min_trans': 3, 'p_min': 0.05})
    _, S_ref = assoc.scores(tr_df, tp_base, cams, FPS, feat_df, 0.8, (0.5, 0.5))
    ctx = _prep_scene_cs_ctx(tr_df, gt_df, cams, tr_df, feat_df)
    G_w = assoc.gate(tp_base, ctx['t'], FPS, (0.5, 0.5))
    S_fast = np.where(G_w > 0, np.maximum(0.8 * ctx['cos_mat'] + (1.0 - 0.8) * G_w, 1e-9), 0.0)
    assert np.max(np.abs(S_ref - S_fast)) == 0.0

    ids = assoc.link(ctx['t'], S_fast, 0.5)
    own = pd.Series(tr_df.tracklet_id.values, tr_df.tracklet_id)
    pid = own.where(~tr_df.tracklet_id.isin(ids.index).values).fillna(ids.astype(str))
    m_fast = _fast_link_metrics(ctx, S_fast, 0.5)
    m_grid = _eval_grid_fast(ctx, S_fast, [0.0, 0.5, 0.9], {'m': 'selftest'})
    m_grid_05 = [x for x in m_grid if x['min_score'] == 0.5][0]
    m_sub = _link_submatrix(len(ctx['t']), S_fast, 0.5)
    u_sg, v_sg = np.nonzero(S_fast >= 0.5)
    m_bip = _link_bipartite_csgraph(len(ctx['t']), u_sg, v_sg, S_fast[u_sg, v_sg])
    assert np.array_equal(ids.to_numpy(dtype=np.int64), m_sub)
    assert np.array_equal(ids.to_numpy(dtype=np.int64), m_bip)
    m_ref = evaluate.id_measures(gt_df, gt_df.assign(id=gt_df.tracklet_id.map(pid)), cams=cams)['global']
    h_ref = evaluate.handoff_prf(tr_df, pid, cams=cams)
    assert abs(m_fast['idf1'] - m_ref['idf1']) < 1e-12 and m_fast['idtp'] == m_ref['idtp']
    assert abs(m_grid_05['idf1'] - m_ref['idf1']) < 1e-12 and m_grid_05['idtp'] == m_ref['idtp']
    assert abs(m_fast['handoff_f1'] - h_ref['f1']) < 1e-12 and abs(m_fast['handoff_p'] - h_ref['precision']) < 1e-12
    # Also test dense submatrix branch (>0 fallback path via low threshold on full cos_mat)
    m_dense_ref = assoc.link(ctx['t'], ctx['cos_mat'], 0.0).to_numpy(dtype=np.int64)
    m_dense_sub = _link_submatrix(len(ctx['t']), ctx['cos_mat'], 0.0)
    assert np.array_equal(m_dense_ref, m_dense_sub)

    # 2. Verify algebraic equivalence on common candidate set: alpha*s + (1-alpha)*g > th <=> s + ((1-alpha)/alpha)*g > th/alpha
    s_v, g_v, alpha, th = 0.72, 0.81, 0.8, 0.75
    lam_eq = (1.0 - alpha) / alpha
    assert (alpha * s_v + (1.0 - alpha) * g_v >= th) == (s_v + lam_eq * g_v >= th / alpha)

    # 3. Verify _r1m2_verdict labels
    assert _r1m2_verdict(-0.036, -0.010, 1, 2, 3) == 'interval excludes 0, scenes inconsistent'
    assert _r1m2_verdict(0.005, 0.030, 3, 0, 3) == 'higher'
    assert _r1m2_verdict(-0.005, 0.020, 3, 0, 3) == 'scenes agree, interval contains 0'

    # 4. Verify LOSO-10 hist_6 deduplication plan covers all 30 (s_eval, k) inner folds cleanly
    plan_h6 = _build_loso_h6_plan()
    assert 15 <= len(plan_h6) <= 21
    h6_map = dict(plan_h6)
    cov = 0
    for s_ev in ALL_10:
        H_9 = [x for x in ALL_10 if x != s_ev]
        for k in range(3):
            val_3 = H_9[3 * k: 3 * k + 3]
            h6 = tuple(x for x in H_9 if x not in val_3)
            assert len(h6) == 6 and set(val_3) <= set(h6_map[h6])
            cov += 1
    assert cov == 30
    print('selftest ok')


def write_summary_md(df_pick, df_eval, df_boot, df_wp, df_dec, df_loso_ci):
    lines = [
        f'# MTMMC Second-Review Delta Controls & Mechanistic Summary (`m4-r1-nature-delta-v1`, Evidence Tier `R`, `{dt.datetime.now():%Y-%m-%d %H:%M}`)',
        '',
        '## 1. Delta-1: Joint Gate Window-Width (`k`) & Edge-Admission Tuning (`R1-M1`, `S4`)',
    ]
    b_idf = df_boot[df_boot['metric'] == 'idf1_fixed']
    pick_idx = df_pick.set_index(['camera_set', 'method'])
    for cs in ('cams11', 'cams16'):
        for sn in ('full', 'plain'):
            for comp in (
                f'em_{sn}-em_gatea_bmatch_{sn}', f'em_sym_add_{sn}-em_gatea_bmatch_{sn}',
                f'em_{sn}-em_gatea_tunedwin_{sn}', f'em_sym_add_{sn}-em_gatea_tunedwin_{sn}',
                f'em_{sn}-em_gatea_infitwin_{sn}', f'oracle_bonus_{sn}-oracle_gatea_tunedwin_{sn}',
                f'oracle_bonus_tunedwin_{sn}-oracle_gatea_tunedwin_{sn}',
            ):
                r = b_idf[(b_idf['camera_set'] == cs) & (b_idf['comparison'] == comp)].iloc[0]
                gate_arm = comp.split('-', 1)[1]
                pk = pick_idx.loc[(cs, gate_arm)]
                lines.append(
                    f'- `{cs} {comp}` (gate pick `{pk.cfg_tag}`, α=`{pk.hp:g}`, ms=`{pk.min_score:g}`, n_cells=`{int(pk.n_grid_cells)}`): '
                    f'obs `{r.observed:+.4f}`, 30s CI `[{r.lo_used:+.4f}, {r.hi_used:+.4f}]` (`{r.scenes_pos}/3` pos, `{r.verdict_r1m2}`)'
                )

    lines += ['', '## 2. Delta-2: Exact 2x2 Candidate Set x Score Form Ablation (`R2-M3`, `S1`)']
    for cs in ('cams11', 'cams16'):
        for sn in ('full', 'plain'):
            for tname in ('em', 'oracle'):
                r_me_c = b_idf[(b_idf['camera_set'] == cs) & (b_idf['comparison'] == f'{tname}_2x2_ME_cand_{sn}')].iloc[0]
                r_me_f = b_idf[(b_idf['camera_set'] == cs) & (b_idf['comparison'] == f'{tname}_2x2_ME_form_{sn}')].iloc[0]
                r_all = b_idf[(b_idf['camera_set'] == cs) & (b_idf['comparison'] == f'{tname}_cAll_sAdd_{sn}-{tname}_cAll_sConv_{sn}')].iloc[0]
                r_win = b_idf[(b_idf['camera_set'] == cs) & (b_idf['comparison'] == f'{tname}_cWin_sAdd_{sn}-{tname}_cWin_sConv_{sn}')].iloc[0]
                lines.append(
                    f'- `{cs} {tname} {sn}`: ME_cand=`{r_me_c.observed:+.4f}` `[{r_me_c.lo_used:+.4f}, {r_me_c.hi_used:+.4f}]` | '
                    f'ME_form=`{r_me_f.observed:+.4f}` `[{r_me_f.lo_used:+.4f}, {r_me_f.hi_used:+.4f}]` | '
                    f'C_all(Add-Conv)=`{r_all.observed:+.4f}` | C_win(Add-Conv)=`{r_win.observed:+.4f}`'
                )

    lines += ['', '## 3. Delta-3a: `(w_p, w_t)` Sensitivity (`R1-m6`)']
    for cs in ('cams11', 'cams16'):
        for sn in ('full', 'plain'):
            for tname in ('em', 'oracle'):
                sub = df_wp[(df_wp['scene'] == 'pooled_test') & (df_wp['camera_set'] == cs) & (df_wp['setting'] == sn) & (df_wp['method'].str.startswith(f'{tname}_bonus_'))]
                vals = ', '.join(f'{r.cfg_tag}:{r.idf1:.4f}' for r in sub.sort_values('cfg_tag').itertuples())
                lines.append(f'- `{cs} {tname}_bonus_{sn}`: {vals}')

    lines += [
        '', '## 4. Delta-3b: Exact IDTP Within vs Cross-Cam + Out-of-Window Recall (`S1`, `R3-M7`)',
        '> Note: `pid_within = cam::pid` retains all within-camera cluster merges (direct self-reentry in `full` plus indirect 2-hop cross-camera round-trips `cam_A -> cam_B -> cam_A` in `plain`/`full`), while `d_idtp_cross = idtp_total - idtp_within_only` isolates purely cross-camera identity bridging.',
    ]
    p_dec = df_dec[df_dec['scene'] == 'pooled_test'].set_index(['camera_set', 'arm'])
    for cs in ('cams11', 'cams16'):
        for a, b in (('em_full', 'em_gatea_full'), ('em_plain', 'em_gatea_plain'), ('em_full', 'a01_full'), ('em_plain', 'a01_plain')):
            ra, rb = p_dec.loc[(cs, a)], p_dec.loc[(cs, b)]
            lines.append(
                f'- `{cs} {a} vs {b}`: `d_IDF1={ra.idf1 - rb.idf1:+.4f}`, `d_IDTP_tot={int(ra.idtp_total - rb.idtp_total):+d}` '
                f'(`d_within={int(ra.d_idtp_within - rb.d_idtp_within):+d}`, `d_cross={int(ra.d_idtp_cross - rb.d_idtp_cross):+d}`, '
                f'`{ra.d_idtp_cross_wmin_per_wh - rb.d_idtp_cross_wmin_per_wh:+.2f} w-min/wh`), '
                f'nonwin_GT=`{int(ra.n_nonwin)}` (`exact R`: `{ra.r_nonwin_exact:.3f}` vs `{rb.r_nonwin_exact:.3f}`, '
                f'`conn R`: `{ra.r_nonwin_conn:.3f}` vs `{rb.r_nonwin_conn:.3f}`)'
            )

    lines += ['', '## 5. Delta-4: 10-Scene Nested LOSO-10 Cross-Validation (`R1-M3`, `S6`)']
    for r in df_loso_ci[df_loso_ci['metric'] == 'idf1'].itertuples():
        lines.append(
            f'- `{r.camera_set} {r.comparison}`: pooled=`{r.pooled_diff:+.4f}` `[{r.pooled_ci95_lo:+.4f}, {r.pooled_ci95_hi:+.4f}]`, '
            f'mean=`{r.scene_mean_diff:+.4f}` (`{r.scenes_pos}/10` pos, sign `p={r.p_sign_2sided:.4g}`, Wilcoxon `p={r.p_wilcoxon:.4g}`)'
        )

    out_p = os.path.join(R1_DIR, 'r1_nature_delta_summary.md')
    with open(out_p, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'wrote {out_p}')


def main():
    os.makedirs(R1_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)
    sp = bb4.y('splits.yaml')
    gtc = bb4.y('gt_clean.yaml')
    m3 = bb4.y('m3_oracle.yaml')
    cfg = bb4.y('m4.yaml')
    test_scenes = [x.split('/')[1] for x in sp['scenes']['test']]
    tune_scenes = [x.split('/')[1] for x in sp['scenes']['tune']]
    dev_scenes = [x.split('/')[1] for x in sp['scenes']['dev']]
    sym_picks = r1c._extract_sym_picks(cfg)

    print('[0/4] Ensuring static IoU/handoff context caches for all 10 scenes (2 workers)...', flush=True)
    with ProcessPoolExecutor(max_workers=2, max_tasks_per_child=1) as ex:
        futs0 = [ex.submit(_build_static_scene_worker, (s, sp, gtc)) for s in ALL_10]
        for fut in as_completed(futs0):
            fut.result()
    gc.collect()

    # [1/4] Delta-1/2/3 Tune Sweep (with per-scene + combined cache, max_workers=2)
    tune_cp = os.path.join(CACHE_DIR, 'delta123_tune_grid_v2.pkl')
    if os.path.isfile(tune_cp):
        df_tune = pickle.load(open(tune_cp, 'rb'))
        print(f'[1/4] Loaded cached Delta-1/2/3 tune grid ({len(df_tune)} rows)', flush=True)
    else:
        print('[1/4] Sweeping Delta-1/2/3 across 6 tune scenes (2 workers, per-scene & (cs,sn) checkpoints)...', flush=True)
        wargs = [(s, tune_scenes, sp, gtc, m3, cfg, sym_picks) for s in tune_scenes]
        with ProcessPoolExecutor(max_workers=2, max_tasks_per_child=1) as ex:
            futs1 = [ex.submit(_delta123_tune_worker, a) for a in wargs]
            cp_paths = []
            for i, fut in enumerate(as_completed(futs1), 1):
                p = fut.result()
                cp_paths.append(p)
                print(f'  [1/4] {i}/{len(futs1)} tune scenes ready ({os.path.basename(p)})', flush=True)
        df_tune = pd.concat([pickle.load(open(p, 'rb')) for p in cp_paths], ignore_index=True)
        _atomic_pickle_dump(df_tune, tune_cp)
        gc.collect()

    picks, df_pick = _pick_delta_tune(df_tune)
    p_pick = os.path.join(R1_DIR, 'r1_delta1_window_tune_summary.csv')
    df_pick.to_csv(p_pick, index=False)
    print(f'wrote {p_pick} ({len(df_pick)} rows)', flush=True)
    del df_tune
    gc.collect()

    # [2/4] Lazy-load heavy m4_v5 test cache right before dev+test eval & bootstrap
    cache_obj = r1w.load_or_build_test_cache()[0]
    print('[2/4] Evaluating Delta-1/2/3 on dev (s01) & test (s14, s17, s19) + B=10,000 bootstrap...', flush=True)
    df_eval, blocks_30, eval_pids, eval_tops = _eval_delta123_on_eval_scenes(
        dev_scenes + test_scenes, tune_scenes, picks, sp, gtc, m3, cfg, sym_picks, cache_obj
    )
    p_ev = os.path.join(R1_DIR, 'r1_delta1_2_3_test_eval.csv')
    df_eval.to_csv(p_ev, index=False)
    print(f'wrote {p_ev} ({len(df_eval)} rows)', flush=True)

    df_wp = df_eval[df_eval['delta'] == 'delta3_wp'].copy()
    df_wp.to_csv(os.path.join(R1_DIR, 'r1_wp_wt_sensitivity.csv'), index=False)

    df_boot = run_delta2_and_delta13_bootstrap(blocks_30, test_scenes, n_boot=10000)
    p_bt = os.path.join(R1_DIR, 'r1_delta1_2_3_bootstrap.csv')
    df_boot.to_csv(p_bt, index=False)
    print(f'wrote {p_bt} ({len(df_boot)} rows)', flush=True)
    del blocks_30
    gc.collect()

    # [3/4] Delta-3b Exact IDTP within/cross decomposition + Out-of-Window Recall + Worker-Hour units
    print('[3/4] Running Delta-3b IDTP within/cross decomposition & out-of-window recall...', flush=True)
    df_dec = analyze_delta3_idtp_and_out_of_window(cache_obj, eval_pids, eval_tops, sp)
    p_dec = os.path.join(R1_DIR, 'r1_idtp_and_outofwindow_decomposition.csv')
    df_dec.to_csv(p_dec, index=False)
    print(f'wrote {p_dec} ({len(df_dec)} rows)', flush=True)
    del cache_obj, eval_pids, eval_tops
    gc.collect()

    # [4/4] Delta-4 10-Scene Nested LOSO-10 Cross-Validation
    loso_cp = os.path.join(CACHE_DIR, 'loso10_cache_v2.pkl')
    if os.path.isfile(loso_cp):
        df_loso_sc = pickle.load(open(loso_cp, 'rb'))
        print(f'[4/4] Loaded cached LOSO-10 results ({len(df_loso_sc)} rows)', flush=True)
    else:
        h6_plan = _build_loso_h6_plan()
        print(f'[4/4a] Computing {len(h6_plan)} unique 6-scene LOSO inner bundles (2 workers, checkpoints)...', flush=True)
        h6_args = [(h6, vals, sp, gtc, m3, cfg) for h6, vals in h6_plan]
        h6_cp_map = {}
        with ProcessPoolExecutor(max_workers=2, max_tasks_per_child=1) as ex:
            futs4a = [ex.submit(_loso_h6_worker, a) for a in h6_args]
            for i, fut in enumerate(as_completed(futs4a), 1):
                h6, p_h6 = fut.result()
                h6_cp_map[h6] = p_h6
                print(f'  [4/4a] {i}/{len(futs4a)} inner h6 bundles ready ({os.path.basename(p_h6)})', flush=True)
        gc.collect()

        print('[4/4b] Evaluating 10 outer LOSO-10 folds (2 workers, per-fold checkpoints)...', flush=True)
        largs = [(s_ev, h6_cp_map, sp, gtc, m3, cfg) for s_ev in ALL_10]
        with ProcessPoolExecutor(max_workers=2, max_tasks_per_child=1) as ex:
            futs4b = [ex.submit(_loso_outer_fold_worker, a) for a in largs]
            lpaths = []
            for i, fut in enumerate(as_completed(futs4b), 1):
                p = fut.result()
                lpaths.append(p)
                print(f'  [4/4b] {i}/{len(futs4b)} LOSO-10 folds ready ({os.path.basename(p)})', flush=True)
        df_loso_sc = pd.DataFrame([r for p in lpaths for r in pickle.load(open(p, 'rb'))])
        _atomic_pickle_dump(df_loso_sc, loso_cp)
        gc.collect()

    p_ls = os.path.join(R1_DIR, 'r1_loso10_scenes.csv')
    df_loso_sc.to_csv(p_ls, index=False)
    df_loso_ci = summarize_loso10(df_loso_sc)
    p_lci = os.path.join(R1_DIR, 'r1_loso10_summary_ci.csv')
    df_loso_ci.to_csv(p_lci, index=False)
    print(f'wrote {p_ls} ({len(df_loso_sc)} rows) & {p_lci} ({len(df_loso_ci)} rows)', flush=True)

    write_summary_md(df_pick, df_eval, df_boot, df_wp, df_dec, df_loso_ci)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
    else:
        main()
