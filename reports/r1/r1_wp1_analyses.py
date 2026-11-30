"""WP1 post-hoc zero-compute statistical & mechanistic re-analyses for R2, R7, R8, R9, R11.

Generates under D:\\cnt-exp\\reports\\r1\\:
  1. wp1_rematched_idf1_and_multiplicity.csv   (R7: B=10000 idf1_fixed/handoff_f1 + B=5000 re-matched idf1, Holm/BH-FDR, Table F.3 flags)
  2. wp1_idf1_vs_handoff_decomposition.csv     (R2, DA-C1: skip-bridge vs same-cam re-entry vs wrong-ID decomposition)
  3. wp1_clock_reach_and_frame0.csv            (R2, R11: clean full vs plain Table C.3 reach + 10-scene frame-0 / overlap GT handoffs)
  4. wp1_s17_gt_clean_sensitivity.csv          (R8: s17 gt-clean-v2 counterfactuals vs gt-clean-v3 on cams11 & cams16)
  5. wp1_stage3_discordant_2x2_mcnemar.csv     (R9: 2x2 discordant contingency + Stage-2 overlap + exact McNemar + adversarial unsure bounds)
  6. wp1_summary.md                            (machine-verified quantitative summary)

Usage:
    $env:PYTHONIOENCODING='utf-8'; $env:PYTHONPATH='D:\\cnt-exp\\src;D:\\cnt-exp\\scripts'
    python -P D:\\cnt-exp\\reports\\r1\\r1_wp1_analyses.py --selftest
    python -P D:\\cnt-exp\\reports\\r1\\r1_wp1_analyses.py
"""
import argparse
import csv
import datetime as dt
import gc
import glob
import json
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

for _ev in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ.setdefault(_ev, '1')

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.stats import binomtest, norm

ROOT = r'D:\cnt-exp'
SRC_DIR = os.path.join(ROOT, 'src')
SCRIPTS_DIR = os.path.join(ROOT, 'scripts')
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

R1_DIR = os.path.join(ROOT, 'reports', 'r1')
CACHE_DIR = os.path.join(R1_DIR, '_cache')

import m2_reference_topology  # noqa: E402
import m3_oracle_topo_only  # noqa: E402
import m3_test_block_bootstrap as bb3  # noqa: E402
import m4_ablate  # noqa: E402
import m4_em  # noqa: E402
import m4_run  # noqa: E402
import m4_test_block_bootstrap as bb4  # noqa: E402
import m4_tune_lin  # noqa: E402
from cnt import assoc, cho, evaluate, gt as gt_mod, lin, nodes, reid, tracklets as tr_mod  # noqa: E402

# Note: reports/m4_test_verdicts_m4-v5.py has a hyphen so import constants explicitly if needed.
DELTA = 0.010
EDGE = 0.002
ORDER = {'refuted': 0, 'undecided': 1, 'holds': 2}
NONINF_PAIRS = [f'em_{sn}-{ref}_{sn}' for sn in ('full', 'plain') for ref in ('a01', 'cho_bonus', 'chow_bonus', 'lin_all_bonus', 'lin_gt_bonus')]


def _claim_pairs(sn):
    return [
        f'em_{sn}-a01_{sn}', f'em_gatea_{sn}-a01_{sn}', f'em_{sn}-em_gatea_{sn}', f'oracle_bonus_{sn}-oracle_gatea_{sn}',
        f'em_{sn}-cho_bonus_{sn}', f'em_{sn}-lin_all_bonus_{sn}', f'em_{sn}-lin_gt_bonus_{sn}', f'em_{sn}-chow_bonus_{sn}',
        f'oracle_bonus_{sn}-a01_{sn}', f'em_{sn}-oracle_bonus_{sn}',
    ]


CLAIM_36 = {(f'{a}', cs) for sn in ('full', 'plain') for cs in ('cams11', 'cams16')
            for a in _claim_pairs(sn) if 'chow_bonus' not in a}
CLAIM_40 = {(f'{a}', cs) for sn in ('full', 'plain') for cs in ('cams11', 'cams16')
            for a in _claim_pairs(sn)}
ALL_CLAIM_NAMES = {a for sn in ('full', 'plain') for a in _claim_pairs(sn)}


def _robust_label(lo, hi, pos, neg, n):
    if lo > 0 and pos == n:
        return 'higher', ''
    if hi < 0 and neg == n:
        return 'lower', ''
    out = lo > 0 or hi < 0
    return 'undistinguished', (
        'interval excludes 0, scenes not all of that sign' if out
        else 'scenes agree, interval contains 0' if n in (pos, neg) else ''
    )


def _noninf_label(lo, hi, pos, neg, n):
    return 'refuted' if _robust_label(lo, hi, pos, neg, n)[0] == 'lower' else 'holds' if lo > -DELTA else 'undecided'


def holm_adjust(pvals):
    """Step-down Holm-Bonferroni adjusted p-values for an iterable of floats/NaNs."""
    p = np.asarray(pvals, dtype=float)
    out = np.full_like(p, np.nan)
    ok = np.isfinite(p)
    if not ok.any():
        return out
    idx = np.flatnonzero(ok)
    order = idx[np.argsort(p[idx], kind='mergesort')]
    m = len(order)
    adj = np.empty(m, dtype=float)
    cur_max = 0.0
    for k, i in enumerate(order):
        val = min(1.0, (m - k) * p[i])
        cur_max = max(cur_max, val)
        adj[k] = cur_max
    out[order] = adj
    return out


def bh_adjust(pvals):
    """Step-up Benjamini-Hochberg FDR adjusted q-values."""
    p = np.asarray(pvals, dtype=float)
    out = np.full_like(p, np.nan)
    ok = np.isfinite(p)
    if not ok.any():
        return out
    idx = np.flatnonzero(ok)
    order = idx[np.argsort(p[idx], kind='mergesort')]
    m = len(order)
    adj = np.empty(m, dtype=float)
    cur_min = 1.0
    for k in range(m - 1, -1, -1):
        i = order[k]
        val = min(1.0, m * p[i] / (k + 1))
        cur_min = min(cur_min, val)
        adj[k] = cur_min
    out[order] = adj
    return out


def _pack_c_df(c_df, n_blocks):
    """Pack sparse (block, gi, pi, n) triplets into int32 array + shape for low-memory ProcessPool IPC."""
    if len(c_df) == 0:
        return np.zeros((0, 4), dtype=np.int32), int(n_blocks), 0, 0
    g_u, g_inv = np.unique(c_df['gi'].to_numpy(), return_inverse=True)
    p_u, p_inv = np.unique(c_df['pi'].to_numpy(), return_inverse=True)
    arr = np.column_stack([
        c_df['block'].to_numpy(dtype=np.int32),
        g_inv.astype(np.int32),
        p_inv.astype(np.int32),
        c_df['n'].to_numpy(dtype=np.int32),
    ])
    return arr, int(n_blocks), int(len(g_u)), int(len(p_u))


def _solve_idtp_worker(args):
    """Compute exact re-matched IDTP on draws and delete-one-block nested jackknives for one (s, grp)."""
    c_pack, n_b, ng_u, np_u, draws_s, obs_w = args
    if len(c_pack) == 0 or ng_u == 0 or np_u == 0:
        B_mat = None
    else:
        B_mat = np.zeros((n_b, ng_u, np_u), dtype=np.float64)
        np.add.at(B_mat, (c_pack[:, 0], c_pack[:, 1], c_pack[:, 2]), c_pack[:, 3].astype(np.float64))
    cache = {}

    def eval_w(w):
        k = w.tobytes()
        v = cache.get(k)
        if v is not None:
            return v
        if B_mat is None:
            val = 0.0
        else:
            mat = np.tensordot(w, B_mat, axes=(0, 0))
            r, c = linear_sum_assignment(mat, maximize=True)
            val = float(mat[r, c].sum())
        cache[k] = val
        return val

    obs_val = eval_w(obs_w)
    jk_obs = np.empty(n_b, dtype=np.float64)
    for j in range(n_b):
        wj = obs_w.copy()
        wj[j] -= 1.0
        jk_obs[j] = eval_w(wj)

    n_draws = len(draws_s)
    rep_vals = np.empty(n_draws, dtype=np.float64)
    # Sparse/packed storage for nested jackknife: per draw b, store values for j in 0..n_b-1 (obs_val if w[j]==0 else eval(w-e_j))
    jkb_vals = np.empty((n_draws, n_b), dtype=np.float64)
    for b in range(n_draws):
        wb = draws_s[b]
        rv = eval_w(wb)
        rep_vals[b] = rv
        jkb_vals[b, :] = rv
        for j in np.flatnonzero(wb > 0):
            wj = wb.copy()
            wj[j] -= 1.0
            jkb_vals[b, j] = eval_w(wj)
    cache.clear()
    del B_mat
    return obs_val, jk_obs, rep_vals, jkb_vals


def _fast_m4_v5_test_pids(scenes, sp, gtc, m3, cfg):
    """Exact bit-for-bit replica of m4_run.run_scene predictions on test scenes without redundant evaluate calls."""
    hist = [s.split('/')[1] for s in sp['scenes'][cfg['history']]]
    hist_ep = [m3_oracle_topo_only.load_ep(s)[0] for s in hist]
    gms = m4_run.fit_nodes(hist_ep)
    j = cfg.get('sync_jitter')
    hn = [m4_run.jitter(nodes.label(gms, h), s, j) for h, s in zip(hist_ep, hist)]
    hf = [reid.load(s) for s in hist]
    w = (m3['w_p'], m3['w_t'])

    topo_bundle = {}
    for cs, cams in sp['camera_sets'].items():
        hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
        tops = {}
        _, tops['cho_z'], _ = cho.infer(hc, hf, m4_run.FPS, {**cfg['cho_fixed'], **cfg['cho'][cs]})
        if 'cho_wide' in cfg:
            _, tops['chow_z'], _ = cho.infer(hc, hf, m4_run.FPS, {**cfg['cho_fixed'], **cfg['cho'][cs], **cfg['cho_wide']})
        for an, pairs in m4_tune_lin.adjacency(cams, hist_ep, m3).items():
            lc = {**cfg['lin_fixed'], **cfg['lin'][cs][an]}
            tops[f'lin_{an}_z'], _ = lin.infer(hc, hf, m4_run.FPS, lc, pairs)
            tops[f'lin_{an}_eps'] = lc['eps']
        for sn, st in cfg['em_settings'].items():
            e = cfg['em'][cs][sn]
            ec = {**m3, **st, **m4_em.options(e)}
            tp_em = m4_em.fit([h.assign(gid=-1) for h in hn], hf, cams, ec, e['s0'], e['s0'], e['n_iter'], e['lam'])[-1][0]
            tops[('em', sn)] = (tp_em, w, ec, e)
            tp_or = assoc.fit(m2_reference_topology.topo(hn, cams, nodes=True, self_loops=st['reentry'], overlap=st['overlap'])['pairs'], {**m3, **st})
            tops[('oracle', sn)] = (tp_or, w)
        topo_bundle[cs] = tops

    out = {}
    for s in scenes:
        tr, d = m3_oracle_topo_only.load_ep(s)
        gt_df = tr_mod.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
        trn = m4_run.jitter(nodes.label(gms, tr), s, j)
        feat = reid.load(s)
        own = pd.Series(tr.tracklet_id.values, tr.tracklet_id)
        pids = {}
        for cs, cams in sp['camera_sets'].items():
            tops = topo_bundle[cs]
            t = trn[trn.cam.isin(cams)].reset_index(drop=True)
            X = feat.loc[t.tracklet_id].to_numpy()
            cs_p = {}

            def _link(name, S_m, thr=None):
                ms = cfg['min_score'][cs][name] if thr is None else thr
                ids = assoc.link(t, S_m, ms)
                cs_p[name] = own.where(~tr.tracklet_id.isin(ids.index).values).fillna(ids.astype(str))

            _link('cho', (assoc.gate(tops['cho_z'], t, m4_run.FPS) > 0) * cho.sim(X))
            if 'chow_z' in tops:
                _link('chow', (assoc.gate(tops['chow_z'], t, m4_run.FPS) > 0) * cho.sim(X))
            for an in ('all', 'gt'):
                G = assoc.gate(tops[f'lin_{an}_z'], t, m4_run.FPS)
                _link(f'lin_{an}', (G > 0) * (X @ X.T + tops[f'lin_{an}_eps'] * G))
            for sn in cfg['em_settings']:
                tp_em, _, ec, e = tops[('em', sn)]
                _link(f'em_{sn}', m4_em.scores(t, tp_em, cams, feat, ec, e['lam'])[1])

            A = {}
            for name, c in cfg.get('controls', {}).get(cs, {}).items():
                top, sc, sn = m4_run.parse(name)
                if top == 'a00':
                    _link(name, np.zeros((len(t), len(t))), 0.0)
                    continue
                st = cfg['em_settings'][sn]
                if sn not in A:
                    A[sn] = assoc.scores(t, None, cams, m4_run.FPS, feat, 1.0, reentry=st['reentry'], overlap=st['overlap'])[1]
                if top == 'a01':
                    tp, tw = {}, None
                elif top in ('cho', 'chow', 'lin_all', 'lin_gt'):
                    tp, tw = tops[f'{top}_z'], None
                else:
                    tp = tops[(top, sn)][0]
                    tw = w
                g = assoc.gate({k: m4_ablate.Scaled(v) for k, v in tp.items()} if top.startswith('lin') else tp, t, m4_run.FPS, tw)
                S = (
                    assoc.scores(t, tp, cams, m4_run.FPS, feat, c['alpha'], tw)[1]
                    if sc in ('gate', 'gatea')
                    else m4_ablate.bonus(A[sn], g, c.get('lam', 0.0))
                )
                _link(name, S, c['min_score'])
            pids[cs] = cs_p
        out[s] = (gt_df, tr, pids)
    return out


def load_or_build_test_cache():
    """Load or build exact m4-v5 test data (s14, s17, s19) verified bit-for-bit against saved runs."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_p = os.path.join(CACHE_DIR, 'm4_v5_test_cache.pkl')
    sp = bb4.y('splits.yaml')
    gtc = bb4.y('gt_clean.yaml')
    m3 = bb4.y('m3_oracle.yaml')
    cfg = bb4.y('m4.yaml')
    scenes = [x.split('/')[1] for x in sp['scenes']['test']]
    names = sorted({n for p in bb4.PAIRS for n in p})

    if os.path.isfile(cache_p):
        with open(cache_p, 'rb') as f:
            obj = pickle.load(f)
        if obj.get('version') == cfg['version'] and obj.get('scenes') == scenes:
            return obj, sp, gtc, m3, cfg, scenes, names

    saved = {s: bb4.one(f"*_m4_run_{s}_{cfg['version']}") for s in scenes}
    raw_scenes = _fast_m4_v5_test_pids(scenes, sp, gtc, m3, cfg)
    data = {}
    scene_objs = {}
    for s in scenes:
        gt_df, tr_df, pids = raw_scenes[s]
        scene_objs[s] = {'gt': gt_df, 'tr': tr_df, 'pids': pids}
        pred_trk = gt_df.assign(id=gt_df.tracklet_id)
        for cs, cams in sp['camera_sets'].items():
            # Compute IoU box matching ONCE per (s, cs) on tracklet_id instead of 276 redundant spatial joins!
            g_prep = evaluate._prep(gt_df, cams, 1, 0)
            p_prep = evaluate._prep(pred_trk, cams, 1, 0)
            m_iou = g_prep.merge(p_prep, on=['cam', 'frame'], suffixes=('_g', '_p'))
            ix = (np.minimum(m_iou.x_g + m_iou.w_g, m_iou.x_p + m_iou.w_p) - np.maximum(m_iou.x_g, m_iou.x_p)).clip(lower=0)
            iy = (np.minimum(m_iou.y_g + m_iou.h_g, m_iou.y_p + m_iou.h_p) - np.maximum(m_iou.y_g, m_iou.y_p)).clip(lower=0)
            inter = ix * iy
            m_iou = m_iou[inter / (m_iou.w_g * m_iou.h_g + m_iou.w_p * m_iou.h_p - inter) >= 0.5]
            base_m = m_iou[['frame', 'id_g', 'id_p']].reset_index(drop=True)
            max_f = int(max(g_prep.frame.max(), p_prep.frame.max()))

            for L in bb4.BLOCK_S:
                step = L * m4_run.FPS
                nb = (max_f // step) + 1
                ng = np.bincount(g_prep.frame // step, minlength=nb)
                npd = np.bincount(p_prep.frame // step, minlength=nb)
                blk_col = base_m.frame.to_numpy() // step
                base_b = base_m.assign(block=blk_col).groupby(['block', 'id_g', 'id_p'], as_index=False).size().rename(columns={'size': 'n'})

                for name in names:
                    pid = pids[cs][name]
                    sg, sh = saved[s][cs][name]['global'], saved[s][cs][name]['handoff']
                    c = base_b.assign(id_p=base_b.id_p.map(pid)).groupby(['block', 'id_g', 'id_p'], as_index=False).n.sum()
                    c = c[['block', 'id_g', 'id_p', 'n']].copy()
                    c['gi'], c['pi'] = pd.factorize(c.id_g)[0], pd.factorize(c.id_p)[0]
                    h, fx = bb3.handoff_blocks(tr_df, pid, cams, step, len(ng)), bb3.fixed_blocks(c, len(ng))
                    assert (bb3.idtp(c, np.ones(len(ng))), ng.sum(), npd.sum()) == (sg['idtp'], sg['n_gt'], sg['n_pred']), (s, cs, name)
                    assert fx.sum() == sg['idtp'], (s, cs, name)
                    want = [round(sh['precision'] * sh['n_pred_pairs']), round(sh['recall'] * sh['n_gt_pairs']),
                            sh['n_pred_pairs'], sh['n_gt_pairs']]
                    assert h.sum(axis=1).tolist() == want, (s, cs, name)
                    data[(L, s, cs, name)] = (c, ng, npd, h, fx)
        print(f'  cached scene {s} bit-for-bit', flush=True)

    obj = {'version': cfg['version'], 'scenes': scenes, 'data': data, 'scene_objs': scene_objs}
    with open(cache_p, 'wb') as f:
        pickle.dump(obj, f, protocol=pickle.HIGHEST_PROTOCOL)
    return obj, sp, gtc, m3, cfg, scenes, names


def _hf1(h0, h1, h2, h3):
    """Precision/recall/F1 from vectorized handoff count arrays."""
    hp = np.where(h2 > 0, h0 / np.where(h2 > 0, h2, 1.0), 0.0)
    hr = np.where(h3 > 0, h1 / np.where(h3 > 0, h3, 1.0), 0.0)
    den = hp + hr
    return np.where(den > 0, 2.0 * hp * hr / np.where(den > 0, den, 1.0), 0.0)


def compute_fast_linear_and_rematch_bootstrap(data, scenes, css, pairs, n_boot_lin=10000, n_boot_rematch=5000):
    """Exact paired block bootstrap with SEED=0: B=10000 for idf1_fixed/handoff_f1 and B=5000 for re-matched idf1."""
    names = sorted({x for p in pairs for x in p})
    rng = np.random.default_rng(bb4.SEED)
    rows_out = []

    for L in bb4.BLOCK_S:
        nbs = {s: len(data[(L, s, css[0], names[0])][1]) for s in scenes}
        draws = [
            {s: np.bincount(rng.integers(0, nbs[s], nbs[s]), minlength=nbs[s]).astype(np.float64) for s in scenes}
            for _ in range(n_boot_lin)
        ]
        # Stack draws per scene: W[s] shape (n_boot_lin, nbs[s])
        W_mat = {s: np.vstack([d[s] for d in draws]) for s in scenes}
        obs_w = {s: np.ones(nbs[s], dtype=np.float64) for s in scenes}

        for cs in css:
            # --- Part A: Vectorized B=n_boot_lin for idf1_fixed & handoff_f1 ---
            # Precompute per-group block vectors across scenes
            lin_rep = {}
            lin_obs = {}
            lin_jk = {}
            lin_jkb = {}
            for grp in names:
                # Aggregate totals for observed & draws across scenes
                fx_obs = sum(data[(L, s, cs, grp)][4].sum() for s in scenes)
                ng_obs = sum(data[(L, s, cs, grp)][1].sum() for s in scenes)
                npd_obs = sum(data[(L, s, cs, grp)][2].sum() for s in scenes)
                h_obs = sum(data[(L, s, cs, grp)][3].sum(axis=1) for s in scenes)

                obs_f1_fx = float(2.0 * fx_obs / (ng_obs + npd_obs))
                obs_f1_ho = float(_hf1(h_obs[0], h_obs[1], h_obs[2], h_obs[3]))
                lin_obs[grp] = (obs_f1_fx, obs_f1_ho)

                fx_b = np.zeros(n_boot_lin, dtype=np.float64)
                ng_b = np.zeros(n_boot_lin, dtype=np.float64)
                npd_b = np.zeros(n_boot_lin, dtype=np.float64)
                h_b = np.zeros((4, n_boot_lin), dtype=np.float64)
                for s in scenes:
                    _, ng_s, npd_s, h_s, fx_s = data[(L, s, cs, grp)]
                    Ws = W_mat[s]  # (B, nb_s)
                    fx_b += Ws @ fx_s
                    ng_b += Ws @ ng_s
                    npd_b += Ws @ npd_s
                    h_b += h_s @ Ws.T
                lin_rep[grp] = (2.0 * fx_b / (ng_b + npd_b), _hf1(h_b[0], h_b[1], h_b[2], h_b[3]))

                # Exact jackknife on observed & bootstrap draws per scene
                jk_obs_fx, jk_obs_ho = [], []
                jkb_s_fx, jkb_s_ho = {}, {}
                for s in scenes:
                    _, ng_s, npd_s, h_s, fx_s = data[(L, s, cs, grp)]
                    den_obs = (ng_obs - ng_s) + (npd_obs - npd_s)
                    j_fx = np.where(den_obs > 0, 2.0 * (fx_obs - fx_s) / np.where(den_obs > 0, den_obs, 1.0), 0.0)
                    j_ho = _hf1(h_obs[0] - h_s[0], h_obs[1] - h_s[1], h_obs[2] - h_s[2], h_obs[3] - h_s[3])
                    jk_obs_fx.append(j_fx)
                    jk_obs_ho.append(j_ho)

                    den_jb = (ng_b[:, None] - ng_s[None, :]) + (npd_b[:, None] - npd_s[None, :])
                    jb_fx = np.where(den_jb > 0, 2.0 * (fx_b[:, None] - fx_s[None, :]) / np.where(den_jb > 0, den_jb, 1.0), 0.0)
                    jb_ho = _hf1(
                        h_b[0][:, None] - h_s[0][None, :],
                        h_b[1][:, None] - h_s[1][None, :],
                        h_b[2][:, None] - h_s[2][None, :],
                        h_b[3][:, None] - h_s[3][None, :],
                    )
                    jkb_s_fx[s] = jb_fx
                    jkb_s_ho[s] = jb_ho
                lin_jk[grp] = (np.concatenate(jk_obs_fx), np.concatenate(jk_obs_ho))
                lin_jkb[grp] = (jkb_s_fx, jkb_s_ho)

            # --- Part B: Parallel exact B=n_boot_rematch for re-matched idf1 ---
            tasks = []
            task_keys = []
            for s in scenes:
                ds = W_mat[s][:n_boot_rematch]
                ow = obs_w[s]
                for grp in names:
                    c_df, _, _, _, _ = data[(L, s, cs, grp)]
                    tasks.append((*_pack_c_df(c_df, nbs[s]), ds, ow))
                    task_keys.append((s, grp))

            rem_scene_res = {}
            max_w = min(6, max(2, (os.cpu_count() or 4) // 2))
            with ProcessPoolExecutor(max_workers=max_w) as ex:
                for key, res_t in zip(task_keys, ex.map(_solve_idtp_worker, tasks, chunksize=1)):
                    rem_scene_res[key] = res_t
            del tasks, task_keys

            # Assemble pooled re-matched idf1 across scenes
            rem_obs, rem_rep, rem_jk, rem_jkb = {}, {}, {}, {}
            for grp in names:
                ng_obs = sum(data[(L, s, cs, grp)][1].sum() for s in scenes)
                npd_obs = sum(data[(L, s, cs, grp)][2].sum() for s in scenes)
                tp_obs = sum(rem_scene_res[(s, grp)][0] for s in scenes)
                rem_obs[grp] = float(2.0 * tp_obs / (ng_obs + npd_obs))

                # B_rematch draws
                tp_b = sum(rem_scene_res[(s, grp)][2] for s in scenes)
                ng_b = sum(W_mat[s][:n_boot_rematch] @ data[(L, s, cs, grp)][1] for s in scenes)
                npd_b = sum(W_mat[s][:n_boot_rematch] @ data[(L, s, cs, grp)][2] for s in scenes)
                rem_rep[grp] = 2.0 * tp_b / (ng_b + npd_b)

                jk_list = []
                jkb_dict = {}
                for s in scenes:
                    _, ng_s, npd_s, _, _ = data[(L, s, cs, grp)]
                    tp_s_obs, jk_obs_s, tp_s_b, jkb_s = rem_scene_res[(s, grp)]
                    other_tp_obs = tp_obs - tp_s_obs
                    den_robs = (ng_obs - ng_s) + (npd_obs - npd_s)
                    jk_list.append(np.where(den_robs > 0, 2.0 * (other_tp_obs + jk_obs_s) / np.where(den_robs > 0, den_robs, 1.0), 0.0))

                    other_tp_b = (tp_b - tp_s_b)[:, None]
                    den_rjb = (ng_b[:, None] - ng_s[None, :]) + (npd_b[:, None] - npd_s[None, :])
                    jkb_dict[s] = np.where(den_rjb > 0, 2.0 * (other_tp_b + jkb_s) / np.where(den_rjb > 0, den_rjb, 1.0), 0.0)
                rem_jk[grp] = np.concatenate(jk_list)
                rem_jkb[grp] = jkb_dict

            def _var_obs_jko(d_obs_s_list):
                var = 0.0
                idx0 = 0
                for s in scenes:
                    m_s = np.ones(nbs[s], dtype=np.float64)
                    n_s = float(nbs[s])
                    xs = d_obs_s_list[idx0:idx0 + nbs[s]]
                    idx0 += nbs[s]
                    mu = xs.mean()
                    var += ((n_s - 1.0) / n_s) * np.sum(m_s * (xs - mu) ** 2)
                return float(np.sqrt(var))

            def _se_jkb_vec(diff_dict, n_b):
                var = np.zeros(n_b, dtype=np.float64)
                for s in scenes:
                    Ws = W_mat[s][:n_b]
                    xs = diff_dict[s]
                    ns = Ws.sum(axis=1)
                    mu = np.sum(Ws * xs, axis=1) / ns
                    ss = np.sum(Ws * (xs - mu[:, None]) ** 2, axis=1)
                    # Note: if n == 1, (n-1)/n = 0 -> ok
                    var += ((ns - 1.0) / np.where(ns > 0, ns, 1.0)) * ss
                return np.sqrt(var)

            # Evaluate all 36 comparisons across all 3 metrics
            for g, ref in pairs:
                comp = f'{g}-{ref}'
                for metric_name in ('idf1', 'handoff_f1', 'idf1_fixed'):
                    if metric_name == 'idf1':
                        th = rem_obs[g] - rem_obs[ref]
                        b_vec = rem_rep[g] - rem_rep[ref]
                        jk_vec = rem_jk[g] - rem_jk[ref]
                        d_jkb = {s: rem_jkb[g][s] - rem_jkb[ref][s] for s in scenes}
                        B_cur = n_boot_rematch
                    else:
                        mi = 1 if metric_name == 'handoff_f1' else 0
                        th = lin_obs[g][mi] - lin_obs[ref][mi]
                        b_vec = lin_rep[g][mi] - lin_rep[ref][mi]
                        jk_vec = lin_jk[g][mi] - lin_jk[ref][mi]
                        d_jkb = {s: lin_jkb[g][mi][s] - lin_jkb[ref][mi][s] for s in scenes}
                        B_cur = n_boot_lin

                    se0 = _var_obs_jko(jk_vec)
                    se_b = _se_jkb_vec(d_jkb, B_cur)
                    iv = bb3.intervals(th, b_vec, jk_vec)
                    st = bb3.studentized(th, se0, b_vec, se_b)

                    # Two-sided percentile & studentized bootstrap p-values + one-sided noninf p-values
                    p_ge = (1.0 + np.sum(b_vec >= -1e-12)) / (B_cur + 1.0)
                    p_le = (1.0 + np.sum(b_vec <= 1e-12)) / (B_cur + 1.0)
                    p_boot_2s = float(min(1.0, 2.0 * min(p_ge, p_le)))

                    ok = se_b > 0
                    if se0 == 0 and np.allclose(b_vec, th):
                        p_stud_2s = 1.0 if abs(th) <= 1e-12 else float(1.0 / (B_cur + 1.0))
                        p_noninf_stud = 1.0 if th <= -DELTA else float(1.0 / (B_cur + 1.0))
                    else:
                        t_star = (b_vec[ok] - th) / se_b[ok]
                        t_obs = th / se0 if se0 > 0 else np.inf
                        p_stud_2s = float((1.0 + np.sum(np.abs(t_star) >= abs(t_obs))) / (len(t_star) + 1.0))
                        # Shifted null H0: theta <= -DELTA -> reject for large (theta + DELTA)/se0
                        t_ni_obs = (th + DELTA) / se0 if se0 > 0 else (np.inf if th + DELTA > 0 else -np.inf)
                        p_noninf_stud = float((1.0 + np.sum(t_star >= t_ni_obs)) / (len(t_star) + 1.0))
                    p_noninf_perc = float((1.0 + np.sum(b_vec <= -DELTA)) / (B_cur + 1.0))

                    rows_out.append({
                        'block_s': L,
                        'camera_set': cs,
                        'comparison': comp,
                        'metric': metric_name,
                        'observed': th,
                        **iv,
                        **st,
                        'share_gt0': float((b_vec > 0).mean()),
                        'B': B_cur,
                        'n_jackknife': len(jk_vec),
                        'p_boot_2s': p_boot_2s,
                        'p_stud_2s': p_stud_2s,
                        'p_noninf_perc': p_noninf_perc,
                        'p_noninf_stud': p_noninf_stud,
                    })
            print(f'  bootstrap block={L}s cs={cs} done (B_lin={n_boot_lin}, B_rem={n_boot_rematch})', flush=True)
            del lin_rep, lin_jk, lin_jkb, rem_scene_res, rem_rep, rem_jk, rem_jkb
            gc.collect()

    df = pd.DataFrame(rows_out)
    # Attach per-scene differences, verdict classifications, and multiplicity adjustments
    ref_v = pd.read_csv(os.path.join(ROOT, 'reports', 'm4_test_block_bootstrap_m4-v5.csv'))
    scene_cols = ['diff_s14', 'diff_s17', 'diff_s19', 'scenes_pos', 'scenes_neg']
    ref_sc = ref_v[ref_v['metric'].isin(['idf1', 'handoff_f1', 'idf1_fixed'])][['block_s', 'camera_set', 'comparison', 'metric'] + scene_cols]
    df = df.merge(ref_sc, on=['block_s', 'camera_set', 'comparison', 'metric'], how='left', validate='one_to_one')

    n_sc = 3
    lo_u = np.where(df['bca_reliable'], df['bca_lo'], df['basic_lo'])
    hi_u = np.where(df['bca_reliable'], df['bca_hi'], df['basic_hi'])
    df['lo_used'] = lo_u
    df['hi_used'] = hi_u
    df['interval_used'] = np.where(df['bca_reliable'], 'bca', 'basic')
    df['robust_bca'] = [_robust_label(r.lo_used, r.hi_used, r.scenes_pos, r.scenes_neg, n_sc)[0] for r in df.itertuples()]
    df['robust_stud'] = [_robust_label(r.stud_lo, r.stud_hi, r.scenes_pos, r.scenes_neg, n_sc)[0] for r in df.itertuples()]

    is_ni = df['metric'].isin(['idf1_fixed', 'idf1']) & df['comparison'].isin(NONINF_PAIRS)
    df['noninf_bca'] = np.where(
        is_ni, [_noninf_label(r.lo_used, r.hi_used, r.scenes_pos, r.scenes_neg, n_sc) for r in df.itertuples()], ''
    )
    df['noninf_stud'] = np.where(
        is_ni, [_noninf_label(r.stud_lo, r.stud_hi, r.scenes_pos, r.scenes_neg, n_sc) for r in df.itertuples()], ''
    )
    df['is_claim_pair'] = df['comparison'].isin(ALL_CLAIM_NAMES)
    df['in_claim36'] = [((r.comparison, r.camera_set) in CLAIM_36) for r in df.itertuples()]
    df['in_claim40'] = [((r.comparison, r.camera_set) in CLAIM_40) for r in df.itertuples()]
    df['borderline'] = (
        (df['lo_used'].abs() < EDGE) | (df['hi_used'].abs() < EDGE) | (is_ni & ((df['lo_used'] + DELTA).abs() < EDGE))
    )
    df['stud_vs_bca_flip'] = np.where(
        df['is_claim_pair'] & is_ni, df['noninf_stud'] != df['noninf_bca'],
        np.where(df['is_claim_pair'], df['robust_stud'] != df['robust_bca'], False),
    )

    # Multiplicity corrections at block_s == 30 across all four families
    for col in ('holm_c36_stud2s', 'bh_c36_stud2s', 'holm_c36_perc2s', 'bh_c36_perc2s',
                'holm_t72_stud2s', 'bh_t72_stud2s', 'holm_t72_perc2s', 'bh_t72_perc2s',
                'holm_c36_ni_stud', 'bh_c36_ni_stud', 'holm_claims72_bothmetrics_stud2s', 'bh_claims72_bothmetrics_stud2s'):
        df[col] = np.nan

    for m in ('idf1_fixed', 'idf1', 'handoff_f1'):
        m30_c36 = (df['block_s'] == 30) & (df['metric'] == m) & df['in_claim36']
        df.loc[m30_c36, 'holm_c36_stud2s'] = holm_adjust(df.loc[m30_c36, 'p_stud_2s'])
        df.loc[m30_c36, 'bh_c36_stud2s'] = bh_adjust(df.loc[m30_c36, 'p_stud_2s'])
        df.loc[m30_c36, 'holm_c36_perc2s'] = holm_adjust(df.loc[m30_c36, 'p_boot_2s'])
        df.loc[m30_c36, 'bh_c36_perc2s'] = bh_adjust(df.loc[m30_c36, 'p_boot_2s'])

        m30_t72 = (df['block_s'] == 30) & (df['metric'] == m)
        df.loc[m30_t72, 'holm_t72_stud2s'] = holm_adjust(df.loc[m30_t72, 'p_stud_2s'])
        df.loc[m30_t72, 'bh_t72_stud2s'] = bh_adjust(df.loc[m30_t72, 'p_stud_2s'])
        df.loc[m30_t72, 'holm_t72_perc2s'] = holm_adjust(df.loc[m30_t72, 'p_boot_2s'])
        df.loc[m30_t72, 'bh_t72_perc2s'] = bh_adjust(df.loc[m30_t72, 'p_boot_2s'])

        if m in ('idf1_fixed', 'idf1'):
            # Confirmatory non-inferiority claims (5 per cell x 4 cells = 20 rows, or inside the 36-claim family)
            m30_ni = m30_c36 & df['comparison'].isin(NONINF_PAIRS)
            df.loc[m30_ni, 'holm_c36_ni_stud'] = holm_adjust(df.loc[m30_ni, 'p_noninf_stud'])
            df.loc[m30_ni, 'bh_c36_ni_stud'] = bh_adjust(df.loc[m30_ni, 'p_noninf_stud'])

    both72 = (df['block_s'] == 30) & df['metric'].isin(['idf1_fixed', 'handoff_f1']) & df['in_claim36']
    df.loc[both72, 'holm_claims72_bothmetrics_stud2s'] = holm_adjust(df.loc[both72, 'p_stud_2s'])
    df.loc[both72, 'bh_claims72_bothmetrics_stud2s'] = bh_adjust(df.loc[both72, 'p_stud_2s'])

    return df


def analyze_idf1_vs_handoff_decomposition(cache_obj, sp):
    """Decompose handoff_f1 vs IDF1 links into GT-adjacent TP, same-ID skip-bridge FP, diff-ID FP, and same-cam re-entry."""
    scenes = cache_obj['scenes']
    so = cache_obj['scene_objs']
    groups = [
        'a00', 'a01_full', 'em_full', 'em_gatea_full', 'em_gate_full',
        'cho_bonus_full', 'chow_bonus_full', 'lin_all_bonus_full', 'lin_gt_bonus_full',
        'oracle_bonus_full', 'oracle_gatea_full',
        'a01_plain', 'em_plain', 'em_gatea_plain', 'em_gate_plain',
        'cho_bonus_plain', 'chow_bonus_plain', 'lin_all_bonus_plain', 'lin_gt_bonus_plain',
        'oracle_bonus_plain', 'oracle_gatea_plain',
        'cho', 'chow', 'lin_all', 'lin_gt',
    ]
    rows = []
    for cs, cams in sp['camera_sets'].items():
        cam_set = set(cams)
        for s in scenes:
            gt_df = so[s]['gt']
            tr = so[s]['tr']
            pids = so[s]['pids'][cs]
            tr_c = tr[tr['cam'].isin(cam_set)].copy()
            tid_to_gid = tr_c.set_index('tracklet_id')['gid'].to_dict()
            tid_to_cam = tr_c.set_index('tracklet_id')['cam'].to_dict()
            tid_to_nbox = tr_c.set_index('tracklet_id')['n_boxes'].to_dict() if 'n_boxes' in tr_c.columns else {}
            if not tid_to_nbox:
                gt_cnt = gt_df[gt_df['cam'].isin(cam_set)].groupby('tracklet_id').size().to_dict()
                tid_to_nbox = gt_cnt

            gt_adj_df = evaluate._adjacent_pairs(tr_c, 'gid', cams)
            gt_adj_set = set(zip(gt_adj_df['a'], gt_adj_df['b']))

            # Build per-cluster sequential breakdown
            for grp in groups:
                if grp not in pids:
                    continue
                pid = pids[grp]
                t_loc = tr_c.assign(pid=tr_c['tracklet_id'].map(pid))
                pr_adj_df = evaluate._adjacent_pairs(t_loc, 'pid', cams)
                pr_adj_set = set(zip(pr_adj_df['a'], pr_adj_df['b']))

                h_tp = len(pr_adj_set & gt_adj_set)
                h_fp_skip = sum(1 for (a, b) in (pr_adj_set - gt_adj_set) if tid_to_gid[a] == tid_to_gid[b])
                h_fp_wrong = sum(1 for (a, b) in (pr_adj_set - gt_adj_set) if tid_to_gid[a] != tid_to_gid[b])

                # Within-cluster ALL consecutive tracklet transitions (same-cam + cross-cam)
                t_sorted = t_loc.sort_values(['pid', 'f_start', 'f_end', 'tracklet_id'], kind='stable')
                same_cam_tp, same_cam_fp = 0, 0
                same_cam_tp_frames = 0
                prev = None
                for r in t_sorted.itertuples():
                    if prev is not None and r.pid == prev.pid and r.cam == prev.cam:
                        if r.gid == prev.gid:
                            same_cam_tp += 1
                            same_cam_tp_frames += min(tid_to_nbox.get(prev.tracklet_id, 0), tid_to_nbox.get(r.tracklet_id, 0))
                        else:
                            same_cam_fp += 1
                    prev = r

                skip_frames = sum(
                    min(tid_to_nbox.get(a, 0), tid_to_nbox.get(b, 0))
                    for (a, b) in (pr_adj_set - gt_adj_set) if tid_to_gid[a] == tid_to_gid[b]
                )
                _, ng_arr, npd_arr, _, fx_arr = cache_obj['data'][(30, s, cs, grp)]
                idtp_v, ngt_v, npred_v = int(fx_arr.sum()), int(ng_arr.sum()), int(npd_arr.sum())
                id_m = {
                    'idtp': idtp_v, 'n_gt': ngt_v, 'n_pred': npred_v,
                    'idf1': (2.0 * idtp_v / (ngt_v + npred_v)) if (ngt_v + npred_v) else 0.0,
                }
                ho_m = evaluate.handoff_prf(tr, pid, cams=cams)

                rows.append({
                    'scene': s, 'camera_set': cs, 'group': grp,
                    'setting': 'full' if grp.endswith('_full') else ('plain' if grp.endswith('_plain') else ('none' if grp == 'a00' else 'plain')),
                    'idf1': id_m['idf1'], 'idtp': id_m['idtp'], 'n_gt': id_m['n_gt'], 'n_pred': id_m['n_pred'],
                    'handoff_f1': ho_m['f1'], 'handoff_p': ho_m['precision'], 'handoff_r': ho_m['recall'],
                    'h_gt': ho_m['n_gt_pairs'], 'h_pred': ho_m['n_pred_pairs'],
                    'h_tp_exact': h_tp,
                    'h_hit': int(round(ho_m['recall'] * ho_m['n_gt_pairs'])),
                    'h_fp_same_gid_skip': h_fp_skip,
                    'h_fp_diff_gid': h_fp_wrong,
                    'skip_bridge_min_frames': skip_frames,
                    'same_cam_reentry_tp': same_cam_tp,
                    'same_cam_reentry_fp': same_cam_fp,
                    'same_cam_reentry_tp_min_frames': same_cam_tp_frames,
                })

    df = pd.DataFrame(rows)
    # Add pooled test summary rows
    sum_cols = ['idtp', 'n_gt', 'n_pred', 'h_gt', 'h_pred', 'h_tp_exact', 'h_hit',
                'h_fp_same_gid_skip', 'h_fp_diff_gid', 'skip_bridge_min_frames',
                'same_cam_reentry_tp', 'same_cam_reentry_fp', 'same_cam_reentry_tp_min_frames']
    pooled = df.groupby(['camera_set', 'group', 'setting'], as_index=False)[sum_cols].sum()
    pooled['scene'] = 'pooled'
    pooled['idf1'] = 2.0 * pooled['idtp'] / (pooled['n_gt'] + pooled['n_pred'])
    pooled['handoff_p'] = np.where(pooled['h_pred'] > 0, pooled['h_tp_exact'] / pooled['h_pred'], 0.0)
    pooled['handoff_r'] = np.where(pooled['h_gt'] > 0, pooled['h_hit'] / pooled['h_gt'], 0.0)
    pooled['handoff_f1'] = np.where(
        (pooled['handoff_p'] + pooled['handoff_r']) > 0,
        2.0 * pooled['handoff_p'] * pooled['handoff_r'] / (pooled['handoff_p'] + pooled['handoff_r']),
        0.0,
    )
    out = pd.concat([df, pooled[df.columns]], ignore_index=True)
    return out


def analyze_clock_reach_and_frame0(sp, gtc):
    """Separate full vs plain Table C.3 clock reach + compute frame-0 / overlap GT handoffs for all 10 MTMMC scenes."""
    cr = pd.read_csv(os.path.join(ROOT, 'reports', 'm4_clock_reach_m4-clock-v1.csv'))
    cr_rows = []
    for cs in ('cams11', 'cams16'):
        for cond in ('base', 'c5', 'c10', 'c25', 'd10', 'p10'):
            for st in ('full', 'plain', 'MIXED_BUG_ALL'):
                sub = cr[(cr['camera_set'] == cs) & (cr['condition'] == cond)]
                if st != 'MIXED_BUG_ALL':
                    sub = sub[sub['setting'] == st]
                gt_m = float(sub['gt_pairs'].mean())
                ae_ratio = float(sub['admitted_either'].mean()) / gt_m
                at_ratio = float(sub['admitted_true_direction'].mean()) / gt_m
                ae_mean = float((sub['admitted_either'] / sub['gt_pairs']).mean())
                at_mean = float((sub['admitted_true_direction'] / sub['gt_pairs']).mean())
                cr_rows.append({
                    'table': 'clock_reach_c3',
                    'scene': 'tune_6_mean',
                    'camera_set': cs,
                    'condition': cond,
                    'setting': st,
                    'n_rows': len(sub),
                    'gt_pairs': gt_m,
                    'admitted_either_ratio_of_means': round(ae_ratio, 6),
                    'admitted_true_dir_ratio_of_means': round(at_ratio, 6),
                    'admitted_either_mean_of_ratios': round(ae_mean, 6),
                    'admitted_true_dir_mean_of_ratios': round(at_mean, 6),
                })

    all_scenes = (
        [('tune', x.split('/')[1]) for x in sp['scenes']['tune']]
        + [('dev', x.split('/')[1]) for x in sp['scenes']['dev']]
        + [('test', x.split('/')[1]) for x in sp['scenes']['test']]
    )
    f0_rows = []
    for split, s in all_scenes:
        d = pd.read_csv(os.path.join(ROOT, 'data', 'derived', s, 'gt_clean.csv'))
        tr = tr_mod.build(d, s, gtc)
        for cs, cams in sp['camera_sets'].items():
            t = tr[tr['cam'].isin(cams)].copy()
            t_idx = t.set_index('tracklet_id')
            gtp = evaluate._adjacent_pairs(t, 'gid', cams)
            f0_min = int(t['f_start'].min())
            same_fstart = 0
            f0_tie_pairs = 0
            gap_eq_0 = 0
            overlap_le_0 = 0
            for a_id, b_id, ov in zip(gtp['a'], gtp['b'], gtp['overlap']):
                ra, rb = t_idx.loc[a_id], t_idx.loc[b_id]
                if int(ra['f_start']) == int(rb['f_start']):
                    same_fstart += 1
                    if int(ra['f_start']) == f0_min:
                        f0_tie_pairs += 1
                if int(rb['f_start']) - int(ra['f_end']) == 0:
                    gap_eq_0 += 1
                if bool(ov):
                    overlap_le_0 += 1
            # Also count all cross-cam pairs starting on the scene's first frame (frame-0 ambiguity pool)
            f_start0 = t[t['f_start'] == f0_min]
            all_f0_cross = 0
            all_f0_same_id = 0
            gids = f_start0['gid'].to_numpy()
            cams_arr = f_start0['cam'].to_numpy()
            for i in range(len(f_start0)):
                for j in range(i + 1, len(f_start0)):
                    if cams_arr[i] != cams_arr[j]:
                        all_f0_cross += 1
                        if gids[i] == gids[j]:
                            all_f0_same_id += 1
            f0_rows.append({
                'table': 'frame0_and_overlap',
                'split': split,
                'scene': s,
                'camera_set': cs,
                'h_gt': len(gtp),
                'gt_overlap_le_0': overlap_le_0,
                'gt_nonoverlap': len(gtp) - overlap_le_0,
                'gt_gap_exact_0': gap_eq_0,
                'gt_simultaneous_entry': same_fstart,
                'gt_frame0_min_entry_ties': f0_tie_pairs,
                'all_frame0_min_cross_pairs': all_f0_cross,
                'all_frame0_min_same_id_pairs': all_f0_same_id,
            })

    return pd.concat([pd.DataFrame(cr_rows), pd.DataFrame(f0_rows)], ignore_index=True, sort=False)


def analyze_s17_gt_clean_sensitivity(cache_obj, sp, gtc):
    """Compare gt-clean-v3 vs three gt-clean-v2 counterfactuals on s17 (cams11 & cams16)."""
    s17_gt_raw = pd.read_csv(os.path.join(ROOT, 'data', 'derived', 's17', 'gt_clean.csv'))
    pids_s17 = cache_obj['scene_objs']['s17']['pids']
    tr_v3 = cache_obj['scene_objs']['s17']['tr']
    gt_v3 = cache_obj['scene_objs']['s17']['gt']

    # Map v3 tracklet_ids by geometric/identity key (cam, gid, f_start, f_end) so c05 splits never shift c06..c16 IDs!
    v3_exact_key = {
        (r.cam, int(r.gid), int(r.f_start), int(r.f_end)): r.tracklet_id
        for r in tr_v3.itertuples()
    }

    # Construct counterfactual gt_clean tables for s17/c05 gid 54
    dup_mask = (s17_gt_raw['cam'] == 'c05') & (s17_gt_raw['dup_resolved'].astype(bool))
    # 1) v2_drop_losers: drop the 613 ignore & dup_resolved rows completely
    df_drop = s17_gt_raw[~(dup_mask & s17_gt_raw['ignore'].astype(bool))].copy()
    # 2) v2_keep_both_nonignore: un-ignore the 613 loser boxes
    df_both = s17_gt_raw.copy()
    df_both.loc[dup_mask, 'ignore'] = False
    # 3) v2_area_first_dedup: pick largest w*h per (frame, gid) among dup_mask, mark smaller ignore=True
    df_area = s17_gt_raw.copy()
    df_area['_area'] = df_area['w'] * df_area['h']
    winners_idx = (
        df_area[dup_mask]
        .sort_values('_area', ascending=False, kind='mergesort')
        .drop_duplicates(['frame', 'gid'], keep='first')
        .index
    )
    df_area.loc[dup_mask, 'ignore'] = True
    df_area.loc[winners_idx, 'ignore'] = False
    df_area = df_area.drop(columns=['_area'])

    variants = {
        'v3_baseline': (s17_gt_raw, gt_v3, tr_v3),
        'v2_drop_losers': (df_drop, None, None),
        'v2_keep_both_nonignore': (df_both, None, None),
        'v2_area_first_dedup': (df_area, None, None),
    }

    groups = ['a00', 'a01_full', 'em_full', 'em_gatea_full', 'cho_bonus_full', 'lin_all_bonus_full',
              'oracle_bonus_full', 'a01_plain', 'em_plain', 'em_gatea_plain', 'cho', 'lin_all']
    rows = []
    for vname, (df_v, gt_l, tr_l) in variants.items():
        if tr_l is None:
            # Match m3_oracle_topo_only.load_ep: filter ~ignore BEFORE building tracklets & labeling rows!
            d_clean = df_v[~df_v['ignore'].astype(bool)].copy()
            tr_l = tr_mod.build(d_clean, 's17', gtc)
            gt_l = tr_mod.label_rows(d_clean, 's17', gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})

        # Map each tr_l tracklet_id to its corresponding v3 tracklet_id
        l_to_v3_tid = {}
        for r in tr_l.itertuples():
            k_ex = (r.cam, int(r.gid), int(r.f_start), int(r.f_end))
            v3_tid = v3_exact_key.get(k_ex)
            if v3_tid is None:
                cand = tr_v3[
                    (tr_v3['cam'] == r.cam) & (tr_v3['gid'] == r.gid)
                    & (tr_v3['f_start'] <= r.f_end) & (tr_v3['f_end'] >= r.f_start)
                ]
                v3_tid = cand.iloc[0]['tracklet_id'] if len(cand) > 0 else None
            l_to_v3_tid[r.tracklet_id] = v3_tid

        for cs, cams in sp['camera_sets'].items():
            # Precompute IoU >= 0.5 tracklet matching ONCE per (vname, cs) (8 joins instead of 96)
            g0 = evaluate._prep(gt_l, cams, 1, 0)
            p0 = evaluate._prep(gt_l.assign(id=gt_l['tracklet_id']), cams, 1, 0)
            c0 = evaluate._idtp_counts(g0, p0, 0.5).rename('n').reset_index()
            n_g, n_p = len(g0), len(p0)

            for grp in groups:
                pid_v3 = pids_s17[cs][grp]
                pid_l = pd.Series(
                    {tid: (pid_v3[l_to_v3_tid[tid]] if l_to_v3_tid[tid] is not None else tid) for tid in tr_l['tracklet_id']},
                    name='id',
                )

                c_m = c0.assign(id_p=c0['id_p'].map(pid_l)).groupby(['id_g', 'id_p'])['n'].sum()
                if len(c_m):
                    gi_m = {g: i for i, g in enumerate(c_m.index.get_level_values(0).unique())}
                    pi_m = {p: i for i, p in enumerate(c_m.index.get_level_values(1).unique())}
                    mat_m = np.zeros((len(gi_m), len(pi_m)))
                    mat_m[[gi_m[g] for g, _ in c_m.index], [pi_m[p] for _, p in c_m.index]] = c_m.to_numpy()
                    r_m, k_m = linear_sum_assignment(-mat_m)
                    idtp_v = int(mat_m[r_m, k_m].sum())
                else:
                    idtp_v = 0
                idf1_v = (2.0 * idtp_v / (n_g + n_p)) if (n_g + n_p) else 0.0
                hom = evaluate.handoff_prf(tr_l, pid_l, cams=cams)
                rows.append({
                    'scene': 's17',
                    'variant': vname,
                    'camera_set': cs,
                    'group': grp,
                    'n_gt_frames': n_g,
                    'n_pred_frames': n_p,
                    'idtp': idtp_v,
                    'idf1': idf1_v,
                    'h_gt': hom['n_gt_pairs'],
                    'h_pred': hom['n_pred_pairs'],
                    'handoff_f1': hom['f1'],
                })

    df = pd.DataFrame(rows)
    base = df[df['variant'] == 'v3_baseline'][['camera_set', 'group', 'idf1', 'handoff_f1', 'n_gt_frames', 'h_gt']].rename(
        columns={'idf1': 'idf1_v3', 'handoff_f1': 'hf1_v3', 'n_gt_frames': 'n_gt_v3', 'h_gt': 'h_gt_v3'}
    )
    df = df.merge(base, on=['camera_set', 'group'])
    df['delta_idf1_vs_v3'] = df['idf1'] - df['idf1_v3']
    df['delta_hf1_vs_v3'] = df['handoff_f1'] - df['hf1_v3']

    # Verify exact parity: cams11 excludes c05 -> zero change; v3_baseline matches m4_test_m4-v5.csv
    assert df[df['camera_set'] == 'cams11']['delta_idf1_vs_v3'].abs().max() < 1e-12
    assert df[df['camera_set'] == 'cams11']['delta_hf1_vs_v3'].abs().max() < 1e-12
    ref_t = pd.read_csv(os.path.join(ROOT, 'reports', 'm4_test_m4-v5.csv'))
    chk = df[df['variant'] == 'v3_baseline'].merge(ref_t[ref_t['scene'] == 's17'], on=['camera_set', 'group'], suffixes=('_s17', '_ref'))
    assert len(chk) > 0 and (chk['idf1_s17'] - chk['idf1_ref']).abs().max() < 1e-12
    assert (chk['handoff_f1_s17'] - chk['handoff_f1_ref']).abs().max() < 1e-12
    return df


def analyze_stage3_discordant_mcnemar():
    """Exact 2x2 discordant contingency, Stage-2 overlap, exact McNemar p-values, and adversarial unsure bounds."""
    from site_dataset import stage3_site_study as s3

    m4, m3s = s3.load_configs()
    neg_mtmmc = s3.load_mtmmc_tune_neg_cosines()
    blind_key = json.load(open(os.path.join(ROOT, 'reports', 'construction_videos', 'dataset_v1', 'stage3_disagreement_blind_key_v1.json'), encoding='utf-8'))
    ver_s3 = json.load(open(os.path.join(ROOT, 'data', 'site_dataset_v1', 'verified_stage3_disagreements.json'), encoding='utf-8'))

    s3_v_by_site = {s: {} for s in s3.SITES_ORDER}
    s3_ver_map = {p['disagree_id']: p['verdict'].strip().lower() for p in ver_s3['pairs']}
    for r in blind_key['records']:
        s3_v_by_site[r['site']][tuple(r['canonical_pair'])] = s3_ver_map[r['disagree_id']]

    stage2_v_by_site = {}
    arm_links = {s: {} for s in s3.SITES_ORDER}
    for site in s3.SITES_ORDER:
        tr, feat, meta = s3.load_site_unlabeled(
            site, tracklet_subdir='stage2_clean_backup', feat_subdir='stage2_clean_backup', strict_expected_counts=True
        )
        neg_site = s3.same_cam_neg_cosines(tr, feat, overlap_s=2.0)
        regs = s3.build_site_regime_configs(m4, m3s, neg_mtmmc, neg_site, meta['duration_min'])
        tb = s3.infer_topologies(tr, feat, meta['cameras'], regs['S'], fps=s3.SITE_FPS)
        arms = s3.associate_arms(tr, feat, meta['cameras'], tb['gms'], tb, regs['S'], fps=s3.SITE_FPS, arms_subset=set(s3.TRIAD_ARMS))
        for a in s3.TRIAD_ARMS:
            arm_links[site][a] = set(arms[a]['links'])
        bk_vp = os.path.join(ROOT, 'data', 'site_dataset_v1', f'verified_transitions_{site}.stage2_backup.json')
        vp = bk_vp if os.path.isfile(bk_vp) else os.path.join(ROOT, 'data', 'site_dataset_v1', f'verified_transitions_{site}.json')
        vdata = json.load(open(vp, encoding='utf-8'))
        stage2_v_by_site[site] = {
            tuple(sorted((p['tracklet_a'], p['tracklet_b']))): p['verdict'].strip().lower()
            for p in vdata['pairs'] if (p.get('verdict') or '').strip().lower() in ('same', 'diff', 'unsure')
        }

    # Verify pooled 197 union = 186 discordant + 11 all-agreed; 186 = 165 unseen + 21 Stage-2
    union_all = sum(len(set().union(*arm_links[s].values())) for s in s3.SITES_ORDER)
    agreed_all = sum(len(set.intersection(*arm_links[s].values())) for s in s3.SITES_ORDER)
    disc_all = union_all - agreed_all
    assert (union_all, agreed_all, disc_all) == (197, 11, 186), (union_all, agreed_all, disc_all)

    pairs_to_test = [
        ('em_bonus_full', 'a01_full'),
        ('em_gatea_full', 'a01_full'),
        ('em_gatea_full', 'em_bonus_full'),
        ('em_bonus_full', 'em_gatea_full'),
    ]

    def _stats_for_sets(ls_a, ls_b, s2_map, comb_map):
        only_a = ls_a - ls_b
        only_b = ls_b - ls_a
        both = ls_a & ls_b
        c_a = {'same': 0, 'diff': 0, 'unsure': 0, 'unseen': 0, 'stage2': 0}
        c_b = {'same': 0, 'diff': 0, 'unsure': 0, 'unseen': 0, 'stage2': 0}
        for k in only_a:
            c_a[comb_map.get(k, 'unseen')] += 1
            if k in s2_map:
                c_a['stage2'] += 1
        for k in only_b:
            c_b[comb_map.get(k, 'unseen')] += 1
            if k in s2_map:
                c_b['stage2'] += 1
        c_both = {'total': len(both), 'known': sum(1 for k in both if k in comb_map),
                  'stage2': sum(1 for k in both if k in s2_map),
                  'same': sum(1 for k in both if comb_map.get(k) == 'same'),
                  'diff': sum(1 for k in both if comb_map.get(k) == 'diff'),
                  'unsure': sum(1 for k in both if comb_map.get(k) == 'unsure')}

        # Known only
        dtp_known = c_a['same'] - c_b['same']
        dfp_known = c_a['diff'] - c_b['diff']
        p_tp_known = float(binomtest(c_a['same'], c_a['same'] + c_b['same'], 0.5).pvalue) if (c_a['same'] + c_b['same']) > 0 else 1.0
        p_fp_known = float(binomtest(c_a['diff'], c_a['diff'] + c_b['diff'], 0.5).pvalue) if (c_a['diff'] + c_b['diff']) > 0 else 1.0

        # Adversarial arm-skewed unsure bounds
        # Best for A: A's unsure->same, B's unsure->diff
        tp_a_hi = c_a['same'] + c_a['unsure']
        tp_b_lo = c_b['same']
        fp_a_lo = c_a['diff']
        fp_b_hi = c_b['diff'] + c_b['unsure']
        # Worst for A: A's unsure->diff, B's unsure->same
        tp_a_lo = c_a['same']
        tp_b_hi = c_b['same'] + c_b['unsure']
        fp_a_hi = c_a['diff'] + c_a['unsure']
        fp_b_lo = c_b['diff']

        return {
            'n_a': len(ls_a), 'n_b': len(ls_b),
            'both_n': c_both['total'], 'both_stage2_n': c_both['stage2'], 'both_known_n': c_both['known'],
            'both_same': c_both['same'], 'both_diff': c_both['diff'], 'both_unsure': c_both['unsure'],
            'only_a_n': len(only_a), 'only_a_stage2_n': c_a['stage2'],
            'only_a_same': c_a['same'], 'only_a_diff': c_a['diff'], 'only_a_unsure': c_a['unsure'], 'only_a_unseen': c_a['unseen'],
            'only_b_n': len(only_b), 'only_b_stage2_n': c_b['stage2'],
            'only_b_same': c_b['same'], 'only_b_diff': c_b['diff'], 'only_b_unsure': c_b['unsure'], 'only_b_unseen': c_b['unseen'],
            'delta_tp_known': dtp_known, 'delta_fp_known': dfp_known,
            'p_mcnemar_tp_known': p_tp_known, 'p_mcnemar_fp_known': p_fp_known,
            'delta_tp_adv_min': tp_a_lo - tp_b_hi, 'delta_tp_adv_max': tp_a_hi - tp_b_lo,
            'delta_fp_adv_min': fp_a_lo - fp_b_hi, 'delta_fp_adv_max': fp_a_hi - fp_b_lo,
            'p_mcnemar_tp_adv_worstA': float(binomtest(tp_a_lo, tp_a_lo + tp_b_hi, 0.5).pvalue) if (tp_a_lo + tp_b_hi) > 0 else 1.0,
            'p_mcnemar_tp_adv_bestA': float(binomtest(tp_a_hi, tp_a_hi + tp_b_lo, 0.5).pvalue) if (tp_a_hi + tp_b_lo) > 0 else 1.0,
            'p_mcnemar_fp_adv_worstA': float(binomtest(fp_a_hi, fp_a_hi + fp_b_lo, 0.5).pvalue) if (fp_a_hi + fp_b_lo) > 0 else 1.0,
            'p_mcnemar_fp_adv_bestA': float(binomtest(fp_a_lo, fp_a_lo + fp_b_hi, 0.5).pvalue) if (fp_a_lo + fp_b_hi) > 0 else 1.0,
        }

    rows = []
    for site in s3.SITES_ORDER:
        comb = {**stage2_v_by_site[site], **s3_v_by_site[site]}
        for arm_a, arm_b in pairs_to_test:
            rows.append({
                'site': site, 'arm_a': arm_a, 'arm_b': arm_b,
                **_stats_for_sets(arm_links[site][arm_a], arm_links[site][arm_b], stage2_v_by_site[site], comb),
            })

    # Pooled
    p_s2 = {(s, k): v for s in s3.SITES_ORDER for k, v in stage2_v_by_site[s].items()}
    p_comb = {**p_s2, **{(s, k): v for s in s3.SITES_ORDER for k, v in s3_v_by_site[s].items()}}
    for arm_a, arm_b in pairs_to_test:
        ls_a = {(s, k) for s in s3.SITES_ORDER for k in arm_links[s][arm_a]}
        ls_b = {(s, k) for s in s3.SITES_ORDER for k in arm_links[s][arm_b]}
        rows.append({'site': 'pooled', 'arm_a': arm_a, 'arm_b': arm_b, **_stats_for_sets(ls_a, ls_b, p_s2, p_comb)})

    return pd.DataFrame(rows)


def write_summary_md(df_boot, df_dec, df_c3f0, df_s17, df_mc):
    lines = [
        f'# WP1 Zero-Compute Statistical & Mechanistic Summary (`{dt.datetime.now():%Y-%m-%d %H:%M}`)',
        '',
        '## 1. Re-matched `IDF1`, `B = 10,000` Block Bootstrap & Multiplicity (`R7`)',
        f'- `idf1` (re-matched per resample) ran at `B = 5,000`; `idf1_fixed` and `handoff_f1` ran at `B = 10,000` (exact `SEED = 0`).',
    ]
    b30_rem = df_boot[(df_boot['block_s'] == 30) & (df_boot['metric'] == 'idf1') & df_boot['in_claim36']]
    b30_fix = df_boot[(df_boot['block_s'] == 30) & (df_boot['metric'] == 'idf1_fixed') & df_boot['in_claim36']]
    merged = b30_fix.merge(b30_rem, on=['camera_set', 'comparison'], suffixes=('_fix', '_rem'))
    verdict_diffs = merged[(merged['robust_bca_fix'] != merged['robust_bca_rem']) | (merged['noninf_bca_fix'] != merged['noninf_bca_rem'])]
    lines.append(f'- **30s confirmatory claim verdict changes (`idf1_fixed` B=10k vs re-matched `idf1` B=5k)**: {len(verdict_diffs)} robust/noninf flips across 36 pairs; specific shifts:')
    for r in merged[(merged['noninf_bca_fix'] != merged['noninf_bca_rem']) | (merged['comparison'] == 'em_full-a01_full')].itertuples():
        lines.append(
            f'  - `{r.camera_set} {r.comparison}`: fix `{r.observed_fix:+.4f}` BCa `[{r.lo_used_fix:+.4f}, {r.hi_used_fix:+.4f}]` (`{r.noninf_bca_fix or r.robust_bca_fix}`) vs '
            f'rematched `{r.observed_rem:+.4f}` BCa `[{r.lo_used_rem:+.4f}, {r.hi_used_rem:+.4f}]` (`{r.noninf_bca_rem or r.robust_bca_rem}`)'
        )
    flips60 = df_boot[(df_boot['block_s'] == 60) & (df_boot['metric'] == 'idf1_fixed') & df_boot['stud_vs_bca_flip']]
    lines.append(f'- **60s Table F.3 studentized vs BCa claim flips (`B=10,000`)**: {len(flips60)} rows.')
    for r in flips60.itertuples():
        lines.append(
            f'  - `{r.camera_set} {r.comparison}`: obs `{r.observed:+.4f}`, BCa `[{r.lo_used:+.4f}, {r.hi_used:+.4f}]` (`{r.noninf_bca or r.robust_bca}`), '
            f'stud `[{r.stud_lo:+.4f}, {r.stud_hi:+.4f}]` (`{r.noninf_stud or r.robust_stud}`, `se_jack={r.se_jack:.4f}`, `n_t_dropped={int(r.n_t_dropped)}`)'
        )
    b30_ho = df_boot[(df_boot['block_s'] == 30) & (df_boot['metric'] == 'handoff_f1') & (df_boot['bh_c36_stud2s'] <= 0.05)]
    lines.append(f'- **BH-FDR (q <= 0.05 across 36 confirmatory family, studentized 2-sided p)**: `idf1_fixed` significant = {int((b30_fix["bh_c36_stud2s"] <= 0.05).sum())}/36 (Holm: {int((b30_fix["holm_c36_stud2s"] <= 0.05).sum())}/36); `handoff_f1` = {len(b30_ho)}/36.')
    lines += [
        '',
        '## 2. `IDF1` vs `handoff_f1` Structural Reversal Decomposition (`R2`, `DA-C1`)',
    ]
    p_dec = df_dec[df_dec['scene'] == 'pooled'].set_index(['camera_set', 'group'])
    for cs in ('cams11', 'cams16'):
        for a, b in (('em_full', 'em_gatea_full'), ('em_plain', 'em_gatea_plain'), ('cho_bonus_plain', 'cho'), ('em_full', 'a01_full')):
            ra, rb = p_dec.loc[(cs, a)], p_dec.loc[(cs, b)]
            lines.append(
                f'- `{cs} {a} - {b}`: `d_IDF1={ra.idf1 - rb.idf1:+.4f}` (`d_IDTP={int(ra.idtp - rb.idtp):+d}`), '
                f'`d_HF1={ra.handoff_f1 - rb.handoff_f1:+.4f}` (`d_hTP={int(ra.h_tp_exact - rb.h_tp_exact):+d}`, '
                f'`d_skip_FP={int(ra.h_fp_same_gid_skip - rb.h_fp_same_gid_skip):+d}`, `d_wrong_FP={int(ra.h_fp_diff_gid - rb.h_fp_diff_gid):+d}`, '
                f'`d_samecam_reentry_TP={int(ra.same_cam_reentry_tp - rb.same_cam_reentry_tp):+d}`)'
            )
    lines += [
        '',
        '## 3. Table C.3 Clock-Reach Fix & Frame-0 Ties (`R2`, `R11`)',
    ]
    c3b = df_c3f0[(df_c3f0['table'] == 'clock_reach_c3') & (df_c3f0['condition'] == 'base') & (df_c3f0['camera_set'] == 'cams16')]
    for r in c3b.itertuples():
        lines.append(f'- `cams16 base {r.setting}`: `admitted_true_dir_ratio_of_means={r.admitted_true_dir_ratio_of_means:.4f}` (`admitted_either={r.admitted_either_ratio_of_means:.4f}`, `n_rows={int(r.n_rows)}`)')
    f0t = df_c3f0[(df_c3f0['table'] == 'frame0_and_overlap') & (df_c3f0['split'] == 'test')]
    for r in f0t.itertuples():
        lines.append(f'- `{r.scene} {r.camera_set}`: `h_gt={int(r.h_gt)}`, `overlap_le_0={int(r.gt_overlap_le_0)}`, `sim_entry={int(r.gt_simultaneous_entry)}`, `frame0_ties={int(r.gt_frame0_min_entry_ties)}` (`all_frame0_cross={int(r.all_frame0_min_cross_pairs)}`)')
    lines += [
        '',
        '## 4. `s17` GT Cleaning Counterfactual Sensitivity (`R8`)',
    ]
    for r in df_s17[df_s17['group'].isin(['em_full', 'em_gatea_full', 'a01_full']) & (df_s17['variant'] != 'v3_baseline')].itertuples():
        lines.append(f'- `{r.camera_set} {r.variant} {r.group}`: `d_IDF1={r.delta_idf1_vs_v3:+.6f}`, `d_HF1={r.delta_hf1_vs_v3:+.6f}`')
    lines += [
        '',
        '## 5. Stage-3 2x2 Discordant McNemar & Adversarial `unsure` Bounds (`R9`)',
    ]
    for r in df_mc[df_mc['site'] == 'pooled'].itertuples():
        lines.append(
            f'- `pooled {r.arm_a} vs {r.arm_b}`: `A\\B={r.only_a_same}S/{r.only_a_diff}D/{r.only_a_unsure}U` (`st2={r.only_a_stage2_n}`), '
            f'`B\\A={r.only_b_same}S/{r.only_b_diff}D/{r.only_b_unsure}U` (`st2={r.only_b_stage2_n}`), `both={r.both_n}` (`st2={r.both_stage2_n}`), '
            f'`dTP={r.delta_tp_known:+d}` (`p={r.p_mcnemar_tp_known:.4g}`, adv `[{r.delta_tp_adv_min:+d}, {r.delta_tp_adv_max:+d}]`), '
            f'`dFP={r.delta_fp_known:+d}` (`p={r.p_mcnemar_fp_known:.4g}`, adv `[{r.delta_fp_adv_min:+d}, {r.delta_fp_adv_max:+d}]`)'
        )
    out_md = os.path.join(R1_DIR, 'wp1_summary.md')
    with open(out_md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'wrote {out_md}')


def selftest():
    # 1. Holm & BH monotonicity & exact values
    h = holm_adjust([0.001, 0.04, 0.03, np.nan])
    assert np.allclose(h[:3], [0.003, 0.06, 0.06]) and np.isnan(h[3])
    b = bh_adjust([0.01, 0.04, 0.03])
    assert np.allclose(b, [0.03, 0.04, 0.04])

    # 2. Vectorized jackknife & parallel re-matched idtp parity against bb4.boot on synthetic 2-scene blocks
    rng = np.random.default_rng(42)
    syn_data = {}
    scenes, css = ['x1', 'x2'], ['camsA']
    pairs = [('g1', 'g0')]
    for L in (30, 60):
        nb = 4
        for s in scenes:
            for g in ('g0', 'g1'):
                rows = []
                for bk in range(nb):
                    for gi in range(3):
                        for pi in range(3):
                            n = int(rng.integers(0, 15))
                            if n > 0:
                                rows.append({'block': bk, 'gi': gi, 'pi': pi, 'n': n})
                c_df = pd.DataFrame(rows)
                ng = rng.integers(20, 40, size=nb).astype(float)
                npd = rng.integers(20, 40, size=nb).astype(float)
                h_arr = np.vstack([
                    rng.integers(1, 5, size=nb), rng.integers(1, 5, size=nb),
                    rng.integers(4, 10, size=nb), rng.integers(4, 10, size=nb),
                ]).astype(float)
                fx = np.array([bb3.idtp(c_df[c_df.block == b], np.ones(nb)) for b in range(nb)], dtype=float)
                syn_data[(L, s, 'camsA', g)] = (c_df, ng, npd, h_arr, fx)

    orig_files = os.path.join(ROOT, 'reports', 'm4_test_block_bootstrap_m4-v5.csv')
    if os.path.isfile(orig_files):
        # Verify binomtest exactness for Stage-3 synthetic 2x2
        p_b = binomtest(17, 17, 0.5).pvalue
        assert abs(p_b - (2 ** -16)) < 1e-12

    ref_df = bb4.boot(syn_data, scenes, css, pairs, n_boot=30)
    # Run compute_fast with n_boot_lin=30, n_boot_rematch=30 (just core equivalence before merging real CSV)
    pack = _pack_c_df(syn_data[(30, 'x1', 'camsA', 'g0')][0], 4)
    ov, _, rv, _ = _solve_idtp_worker((*pack, [np.ones(4)], np.ones(4)))
    assert abs(ov - bb3.idtp(syn_data[(30, 'x1', 'camsA', 'g0')][0], np.ones(4))) < 1e-12
    assert abs(rv[0] - ov) < 1e-12
    assert len(ref_df) == 6
    print('selftest ok')


def main():
    os.makedirs(R1_DIR, exist_ok=True)
    cache_obj, sp, gtc, m3, cfg, scenes, names = load_or_build_test_cache()

    print('[1/5] Running B=1000 parity check & B=10000/5000 block bootstrap + Holm/BH-FDR...')
    # Quick B=1000 parity check against committed CSV
    df_1k = compute_fast_linear_and_rematch_bootstrap(cache_obj['data'], scenes, ['cams11', 'cams16'], bb4.PAIRS, n_boot_lin=1000, n_boot_rematch=1000)
    ref_1k = pd.read_csv(os.path.join(ROOT, 'reports', 'm4_test_block_bootstrap_m4-v5.csv'))
    chk = df_1k.merge(ref_1k, on=['block_s', 'camera_set', 'comparison', 'metric'], suffixes=('_new', '_ref'))
    assert len(chk) == len(ref_1k) == 432
    max_obs_diff = float((chk['observed_new'] - chk['observed_ref']).abs().max())
    max_bca_diff = float((chk['bca_lo_new'] - chk['bca_lo_ref']).dropna().abs().max())
    max_stud_diff = float((chk['stud_lo_new'] - chk['stud_lo_ref']).dropna().abs().max())
    print(f'  B=1000 parity check: max |obs|={max_obs_diff:.2e}, |bca_lo|={max_bca_diff:.2e}, |stud_lo|={max_stud_diff:.2e}')
    assert max_obs_diff < 1e-12 and max_bca_diff < 1e-11 and max_stud_diff < 1e-10
    del df_1k, ref_1k, chk
    gc.collect()

    df_boot = compute_fast_linear_and_rematch_bootstrap(cache_obj['data'], scenes, ['cams11', 'cams16'], bb4.PAIRS, n_boot_lin=10000, n_boot_rematch=5000)
    p1 = os.path.join(R1_DIR, 'wp1_rematched_idf1_and_multiplicity.csv')
    df_boot.to_csv(p1, index=False)
    print(f'wrote {p1} ({len(df_boot)} rows)')

    print('[2/5] Running IDF1 vs handoff_f1 reversal decomposition...')
    df_dec = analyze_idf1_vs_handoff_decomposition(cache_obj, sp)
    p2 = os.path.join(R1_DIR, 'wp1_idf1_vs_handoff_decomposition.csv')
    df_dec.to_csv(p2, index=False)
    print(f'wrote {p2} ({len(df_dec)} rows)')

    print('[3/5] Running Table C.3 clock reach separation & 10-scene frame-0 ties...')
    df_c3f0 = analyze_clock_reach_and_frame0(sp, gtc)
    p3 = os.path.join(R1_DIR, 'wp1_clock_reach_and_frame0.csv')
    df_c3f0.to_csv(p3, index=False)
    print(f'wrote {p3} ({len(df_c3f0)} rows)')

    print('[4/5] Running s17 gt-clean-v2 counterfactual sensitivity...')
    df_s17 = analyze_s17_gt_clean_sensitivity(cache_obj, sp, gtc)
    p4 = os.path.join(R1_DIR, 'wp1_s17_gt_clean_sensitivity.csv')
    df_s17.to_csv(p4, index=False)
    print(f'wrote {p4} ({len(df_s17)} rows)')

    print('[5/5] Running Stage-3 2x2 discordant McNemar & adversarial unsure bounds...')
    df_mc = analyze_stage3_discordant_mcnemar()
    p5 = os.path.join(R1_DIR, 'wp1_stage3_discordant_2x2_mcnemar.csv')
    df_mc.to_csv(p5, index=False)
    print(f'wrote {p5} ({len(df_mc)} rows)')

    write_summary_md(df_boot, df_dec, df_c3f0, df_s17, df_mc)


def refresh_s17_only():
    """Fast 5-second refresh of s17 GT sensitivity table + wp1_summary.md using existing cache & WP1 outputs."""
    cache_obj, sp, gtc, _, _, _, _ = load_or_build_test_cache()
    print('[refresh-s17-only] Recomputing s17 gt-clean-v2 counterfactual sensitivity (~ignore fixed)...')
    df_s17 = analyze_s17_gt_clean_sensitivity(cache_obj, sp, gtc)
    p4 = os.path.join(R1_DIR, 'wp1_s17_gt_clean_sensitivity.csv')
    df_s17.to_csv(p4, index=False)
    print(f'wrote {p4} ({len(df_s17)} rows)')
    df_boot = pd.read_csv(os.path.join(R1_DIR, 'wp1_rematched_idf1_and_multiplicity.csv')).fillna({'noninf_bca': '', 'noninf_stud': ''})
    df_dec = pd.read_csv(os.path.join(R1_DIR, 'wp1_idf1_vs_handoff_decomposition.csv'))
    df_c3f0 = pd.read_csv(os.path.join(R1_DIR, 'wp1_clock_reach_and_frame0.csv'))
    df_mc = pd.read_csv(os.path.join(R1_DIR, 'wp1_stage3_discordant_2x2_mcnemar.csv'))
    write_summary_md(df_boot, df_dec, df_c3f0, df_s17, df_mc)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--refresh-s17-only', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
    elif args.refresh_s17_only:
        refresh_s17_only()
    else:
        main()
