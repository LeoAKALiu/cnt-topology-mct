"""WP2a MTMMC Peer-Review Post-Hoc Controls (m4-r1-controls-v1, Evidence Tier R).

Implements pre-run spec D:\\cnt-exp\\reports\\r1\\m4_r1_controls_spec_20261128.md:
  1. Pure hard gate alpha = 1.0 (em_puregate_{full,plain}, oracle_puregate_{full,plain}) [R10]
  2. Symmetric topology selection V_gate vs V_add on held-out test [R6]
  3. Equal-budget 140-cell controls (ours_b140, cho_b140_bonus, chow_b140_bonus, lin_all_b140_bonus, lin_gt_b140_bonus) [R6]
  4. Harmonized g_ab prior encoding (ours_kde_only with w_p=0,w_t=1; ours_bin_only binary indicator) [R6]
  5. Multi-zone-pair Lin inference (lin_{all,gt}_multi native & bonus) [R6]
Plus exact 30s paired block bootstrap (B=10,000, SEED=0) for idf1_fixed & handoff_f1 on test (s14, s17, s19).

Usage:
    $env:PYTHONIOENCODING='utf-8'; $env:PYTHONPATH='D:\\cnt-exp\\src;D:\\cnt-exp\\scripts'
    python -P D:\\cnt-exp\\reports\\r1\\r1_mtmmc_controls.py --selftest
    python -P D:\\cnt-exp\\reports\\r1\\r1_mtmmc_controls.py
"""
import argparse
import ast
import datetime as dt
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

for _ev in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ.setdefault(_ev, '1')

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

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
import m4_tune_lin  # noqa: E402
from cnt import assoc, cho, evaluate, lin, nodes, reid, tracklets  # noqa: E402

FPS = 23
GRID = list(m4_ablate.GRID)  # 20 values: 0.00 .. 0.95 step 0.05
LAM_5 = list(m4_ablate.LAM)  # [0.05, 0.1, 0.2, 0.3, 0.5]
LAM_140 = [0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5]  # 7 * 20 = 140 cells
TOL = 1e-12


def lin_infer_multi(hists, feats, fps, cfg, pairs):
    """Multi-zone-pair variant of cnt.lin.infer: keeps ALL (za, zb) zone pairs with >= n_min positive-dt pairs."""
    m = lin.prematch(hists, feats, fps, cfg, pairs)
    zones, links = {}, {}
    if len(m) == 0:
        return zones, links
    for (A, B), g in m.groupby(['A', 'B']):
        best_s = None
        zp_count = 0
        n_tot = 0
        pos_all = []
        for (za, zb), z in g.groupby(['za', 'zb']):
            dt_arr = z.dt.to_numpy()
            pos = dt_arr[dt_arr > 0]
            if len(pos) < cfg['n_min']:
                continue
            s = (-cfg['alpha'] * z.dist.mean() + cfg['beta'] * len(z)
                 - cfg['gamma'] * z.dt.var(ddof=0) / cfg['var_unit_s'] ** 2)
            zones[(za, zb)] = lin.KdeEdge(pos, cfg['kde_bw_s'], cfg['rho'])
            zp_count += 1
            n_tot += len(z)
            pos_all.append(pos)
            if best_s is None or s > best_s[0]:
                best_s = (float(s), f'{za}->{zb}')
        if zp_count > 0:
            merged_pos = np.concatenate(pos_all)
            links[(A, B)] = {
                'zone_pair': best_s[1],
                'n_zone_pairs': int(zp_count),
                'score': best_s[0],
                'n_pair': int(n_tot),
                'n_pos': int(len(merged_pos)),
                'dt_median': float(np.median(merged_pos)),
            }
    return zones, links


def _eval_scene_grid(gt_df, tr_df, cams, t, S, grid, c0_pack, n_gt2, row_name, hp_list, h_col, extra_cols):
    """Evaluate a threshold grid using pre-indexed c0 fast exact IDF1 + plateau cache."""
    own = pd.Series(tr_df.tracklet_id.values, tr_df.tracklet_id)
    c0_pid_s, c0_g, n_c0, n_g_u = c0_pack
    out = []
    last = None
    for thr in grid:
        n = int((S >= thr).sum()) if thr > 0 else int((S > 0).sum())
        if last is None or n != last[0]:
            ids = assoc.link(t, S, thr)
            pid = own.where(~tr_df.tracklet_id.isin(ids.index).values).fillna(ids.astype(str))
            if len(n_c0) > 0:
                _, p_inv = np.unique(c0_pid_s.map(pid).to_numpy(), return_inverse=True)
                mat = np.zeros((n_g_u, int(p_inv.max()) + 1), dtype=np.float64)
                np.add.at(mat, (c0_g, p_inv), n_c0)
                r, k = linear_sum_assignment(mat, maximize=True)
                idtp = int(mat[r, k].sum())
            else:
                idtp = 0
            idf1_v = (2.0 * idtp / n_gt2) if n_gt2 else 0.0
            h = evaluate.handoff_prf(tr_df, pid, cams=cams)
            last = (n, {
                'idf1': idf1_v, 'idtp': idtp, 'n_gt': n_gt2 // 2, 'n_pred': n_gt2 // 2,
                'handoff_p': h['precision'], 'handoff_r': h['recall'], 'handoff_f1': h['f1'],
                'h_tp': int(round(h['precision'] * h['n_pred_pairs'])),
                'h_hit': int(round(h['recall'] * h['n_gt_pairs'])),
                'h_pred': h['n_pred_pairs'], 'h_gt': h['n_gt_pairs'],
                'n_pairs': n,
            })
        out.append({'method': row_name, h_col: hp_list, 'min_score': float(thr), **extra_cols, **last[1]})
    return out


def _em_fit_shared_b140(hc, hf, cams, b140_ec, s0=0.80, lams=LAM_140):
    """Exact bit-for-bit shared E0+M0 for 1-iteration m4_em.fit across multiple lams."""
    r, o = b140_ec.get('reentry', False), b140_ec.get('overlap', False)
    o0 = o and b140_ec.get('e0_overlap', True)
    ids0 = [assoc.associate(h, None, cams, FPS, feat=f, alpha=1.0, min_score=s0, reentry=r, overlap=o0) for h, f in zip(hc, hf)]
    hp0 = [h.assign(gid=h.tracklet_id.map(i).to_numpy()) for h, i in zip(hc, ids0)]
    tp0 = assoc.fit(m2_reference_topology.topo(hp0, cams, nodes=True, self_loops=r, overlap=o)['pairs'], b140_ec)
    res = {}
    for lam in lams:
        ids1 = [assoc.link(*m4_em.scores(h, tp0, cams, f, b140_ec, lam), s0) for h, f in zip(hc, hf)]
        hp1 = [h.assign(gid=h.tracklet_id.map(i).to_numpy()) for h, i in zip(hc, ids1)]
        res[lam] = assoc.fit(m2_reference_topology.topo(hp1, cams, nodes=True, self_loops=r, overlap=o)['pairs'], b140_ec)
    return res


def _fit_all_topologies_for_history(hist_scenes, sp, gtc, m3, cfg, sym_picks):
    """Fit gms and every topology variant once for a given list of history scenes."""
    hist_ep = [m3_oracle_topo_only.load_ep(s)[0] for s in hist_scenes]
    gms = m4_run.fit_nodes(hist_ep)
    hn = [nodes.label(gms, h) for h in hist_ep]
    hn_unlab = [h.assign(gid=-1) for h in hn]
    hf = [reid.load(s) for s in hist_scenes]

    out = {'gms': gms, 'hist_ep': hist_ep, 'hn': hn}
    w = (m3['w_p'], m3['w_t'])

    for cs, cams in sp['camera_sets'].items():
        hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn_unlab]
        hc_lab = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
        adj_map = m4_tune_lin.adjacency(cams, hist_ep, m3)

        tops = {}
        # 1) Frozen m4.yaml EM & Oracle topologies
        for sn, st in cfg['em_settings'].items():
            e = cfg['em'][cs][sn]
            ec = {**m3, **st, **m4_em.options(e)}
            tp_em = m4_em.fit(hc, hf, cams, ec, e['s0'], e['s0'], e['n_iter'], e['lam'])[-1][0]
            tops[('em', sn)] = tp_em
            tp_or = assoc.fit(m2_reference_topology.topo(hc_lab, cams, nodes=True, self_loops=st['reentry'], overlap=st['overlap'])['pairs'], {**m3, **st})
            tops[('oracle', sn)] = tp_or

            # 2) B140 structural default EM topology (s0=0.80, n_iter=1, e0_overlap=True, signed_share=0.0, min_trans_signed=3)
            b140_opts = {'e0_overlap': True, 'signed_share': 0.0, 'min_trans_signed': 3} if sn == 'full' else {}
            b140_ec = {**m3, **st, **b140_opts}
            for lam, tp_b in _em_fit_shared_b140(hc, hf, cams, b140_ec, 0.80, LAM_140).items():
                tops[('ours_b140', sn, lam)] = tp_b

            # 3) Sym-select V_add & V_gate topologies (fitted from scratch on hist_scenes using sym_picks specs)
            for tag_key in ('V_add', 'V_gate'):
                spick = sym_picks[(cs, sn, tag_key)]
                s_opts = {'e0_overlap': spick['e0_overlap'], 'signed_share': spick['signed_share'], 'min_trans_signed': spick['min_trans_signed']} if sn == 'full' else {}
                s_ec = {**m3, **st, **s_opts}
                lam_fit = 0.2 if spick['lam'] is None or (isinstance(spick['lam'], float) and np.isnan(spick['lam'])) else float(spick['lam'])
                tops[(f'sym_{tag_key}', sn)] = m4_em.fit(hc, hf, cams, s_ec, spick['s0'], spick['s0'], spick['n_iter'], lam_fit)[-1][0]

        # 4) Frozen & B140 Cho / Chow
        _, zones_cho, _ = cho.infer(hc, hf, FPS, {**cfg['cho_fixed'], **cfg['cho'][cs]})
        tops[('cho_fz', 'none')] = zones_cho
        _, zones_chow, _ = cho.infer(hc, hf, FPS, {**cfg['cho_fixed'], **cfg['cho'][cs], **cfg['cho_wide']})
        tops[('chow_fz', 'none')] = zones_chow

        cho_def = {**cfg['cho_fixed'], 'theta_sim': 0.45, 'T_s': 24.0, 'sigma_unit_s': 60.0}
        _, zones_cho_d, _ = cho.infer(hc, hf, FPS, cho_def)
        tops[('cho_b140', 'none')] = zones_cho_d
        _, zones_chow_d, _ = cho.infer(hc, hf, FPS, {**cho_def, **cfg['cho_wide']})
        tops[('chow_b140', 'none')] = zones_chow_d

        # 5) Frozen, Multi-zone-pair, and B140 Lin
        lin_def = {**cfg['lin_fixed'], 'dur_min_s': 2.0, 'disp_min': 0.1, 'pre_dist': 0.2, 'kde_bw_s': 5.0, 'var_unit_s': 60.0}
        for an in ('all', 'gt'):
            pairs = adj_map[an]
            lc_fz = {**cfg['lin_fixed'], **cfg['lin'][cs][an]}
            z_fz, _ = lin.infer(hc, hf, FPS, lc_fz, pairs)
            z_multi_fz, _ = lin_infer_multi(hc, hf, FPS, lc_fz, pairs)
            z_def, _ = lin.infer(hc, hf, FPS, lin_def, pairs)
            tops[(f'lin_{an}_fz', 'none')] = z_fz
            tops[(f'lin_{an}_multi', 'none')] = z_multi_fz
            tops[(f'lin_{an}_b140', 'none')] = z_def

        out[cs] = tops
    return out


def _eval_scene_all_grids(eval_scene, hist_scenes, topo_bundle, sp, gtc, m3, cfg, sym_picks):
    """Evaluate all baseline + R1 control score grids on one scene."""
    tr, d = m3_oracle_topo_only.load_ep(eval_scene)
    gt_df = tracklets.label_rows(d, eval_scene, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    feat = reid.load(eval_scene)
    trn = nodes.label(topo_bundle['gms'], tr)
    w = (m3['w_p'], m3['w_t'])
    rows = []

    for cs, cams in sp['camera_sets'].items():
        tops = topo_bundle[cs]
        t = trn[trn['cam'].isin(cams)].reset_index(drop=True)
        g0 = evaluate._prep(gt_df, cams, 1, 0)
        p0 = evaluate._prep(gt_df.assign(id=gt_df.tracklet_id), cams, 1, 0)
        c0 = evaluate._idtp_counts(g0, p0, 0.5).rename('n').reset_index()
        n_gt2 = 2 * len(g0)
        if len(c0):
            c0_gu, c0_g = np.unique(c0['id_g'].to_numpy(), return_inverse=True)
            c0_pack = (c0['id_p'], c0_g, c0['n'].to_numpy(dtype=np.float64), len(c0_gu))
        else:
            c0_pack = (c0['id_p'], np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.float64), 0)

        A_cache = {}
        for sn, st in cfg['em_settings'].items():
            A_cache[sn] = assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=st['reentry'], overlap=st['overlap'])[1]

        def run_grid(method, tp, mode, h_vals, extra_sc=None, use_scaled=False, gate_w=w, thr_grid=GRID):
            tp_eff = {k: m4_ablate.Scaled(v) for k, v in tp.items()} if use_scaled else tp
            sn = extra_sc['setting']
            if mode == 'a01':
                rows.extend(_eval_scene_grid(gt_df, tr, cams, t, A_cache[sn], thr_grid, c0_pack, n_gt2, method, 0.0, 'hp', extra_sc))
                return
            if mode == 'gate':
                for alpha in h_vals:
                    S = assoc.scores(t, tp_eff, cams, FPS, feat, alpha, gate_w)[1]
                    rows.extend(_eval_scene_grid(gt_df, tr, cams, t, S, thr_grid, c0_pack, n_gt2, method, float(alpha), 'hp', extra_sc))
                return
            if mode == 'bonus':
                g_mat = assoc.gate(tp_eff, t, FPS, gate_w)
                for lam in h_vals:
                    S = m4_ablate.bonus(A_cache[sn], g_mat, lam)
                    rows.extend(_eval_scene_grid(gt_df, tr, cams, t, S, thr_grid, c0_pack, n_gt2, method, float(lam), 'hp', extra_sc))
                return
            if mode == 'bonus_bin':
                g_mat = (assoc.gate(tp_eff, t, FPS, gate_w) > 0).astype(np.float64)
                for lam in h_vals:
                    S = m4_ablate.bonus(A_cache[sn], g_mat, lam)
                    rows.extend(_eval_scene_grid(gt_df, tr, cams, t, S, thr_grid, c0_pack, n_gt2, method, float(lam), 'hp', extra_sc))
                return
            if mode == 'lin_native':
                X = feat.loc[t.tracklet_id].to_numpy()
                G = assoc.gate(tp_eff, t, FPS)
                S = (G > 0) * (X @ X.T + float(extra_sc['eps']) * G)
                rows.extend(_eval_scene_grid(gt_df, tr, cams, t, S, thr_grid, c0_pack, n_gt2, method, 0.0, 'hp', extra_sc))
                return
            raise ValueError(mode)

        for sn in ('full', 'plain'):
            meta_sc = {'scene': eval_scene, 'camera_set': cs, 'setting': sn}
            # Baseline frozen references (evaluate at their exact locked min_score)
            c_m4 = cfg['controls'][cs]
            run_grid(f'a01_{sn}', {}, 'a01', [0.0], {**meta_sc, 'family': 'ref'}, thr_grid=[float(c_m4[f'a01_{sn}']['min_score'])])
            e_fz = cfg['em'][cs][sn]
            run_grid(f'em_{sn}', tops[('em', sn)], 'bonus', [e_fz['lam']], {**meta_sc, 'family': 'ref'}, thr_grid=[float(cfg['min_score'][cs][f'em_{sn}'])])
            run_grid(f'em_gatea_{sn}', tops[('em', sn)], 'gate', [c_m4[f'em_gatea_{sn}']['alpha']], {**meta_sc, 'family': 'ref'}, thr_grid=[float(c_m4[f'em_gatea_{sn}']['min_score'])])
            run_grid(f'oracle_bonus_{sn}', tops[('oracle', sn)], 'bonus', [c_m4[f'oracle_bonus_{sn}']['lam']], {**meta_sc, 'family': 'ref'}, thr_grid=[float(c_m4[f'oracle_bonus_{sn}']['min_score'])])
            run_grid(f'oracle_gatea_{sn}', tops[('oracle', sn)], 'gate', [c_m4[f'oracle_gatea_{sn}']['alpha']], {**meta_sc, 'family': 'ref'}, thr_grid=[float(c_m4[f'oracle_gatea_{sn}']['min_score'])])

            # 1) Pure hard gate alpha = 1.0 (R10)
            run_grid(f'em_puregate_{sn}', tops[('em', sn)], 'gate', [1.0], {**meta_sc, 'family': 'puregate'})
            run_grid(f'oracle_puregate_{sn}', tops[('oracle', sn)], 'gate', [1.0], {**meta_sc, 'family': 'puregate'})

            # 2) Symmetric topology selection V_gate vs V_add (R6; already locked on sym_select grid)
            p_gv = sym_picks[(cs, sn, 'V_gate')]
            p_av = sym_picks[(cs, sn, 'V_add')]
            run_grid(f'em_sym_gate_{sn}', tops[('sym_V_gate', sn)], 'gate', [p_gv['alpha']], {**meta_sc, 'family': 'sym_select'}, thr_grid=[float(p_gv['min_score'])])
            run_grid(f'em_sym_add_{sn}', tops[('sym_V_add', sn)], 'bonus', [p_av['lam_score']], {**meta_sc, 'family': 'sym_select'}, thr_grid=[float(p_av['min_score'])])
            p_ga = sym_picks[(cs, sn, 'gate_on_Vadd')]
            p_ag = sym_picks[(cs, sn, 'add_on_Vgate')]
            run_grid(f'em_sym_gate_on_Vadd_{sn}', tops[('sym_V_add', sn)], 'gate', [p_ga['alpha']], {**meta_sc, 'family': 'sym_select'}, thr_grid=[float(p_ga['min_score'])])
            run_grid(f'em_sym_add_on_Vgate_{sn}', tops[('sym_V_gate', sn)], 'bonus', [p_ag['lam_score']], {**meta_sc, 'family': 'sym_select'}, thr_grid=[float(p_ag['min_score'])])

            # 3) Equal-budget 140-cell controls (R6)
            for lam in LAM_140:
                run_grid(f'ours_b140_{sn}', tops[('ours_b140', sn, lam)], 'bonus', [lam], {**meta_sc, 'family': 'b140'})
            run_grid(f'cho_b140_bonus_{sn}', tops[('cho_b140', 'none')], 'bonus', LAM_140, {**meta_sc, 'family': 'b140'}, use_scaled=False, gate_w=None)
            run_grid(f'chow_b140_bonus_{sn}', tops[('chow_b140', 'none')], 'bonus', LAM_140, {**meta_sc, 'family': 'b140'}, use_scaled=False, gate_w=None)
            run_grid(f'lin_all_b140_bonus_{sn}', tops[('lin_all_b140', 'none')], 'bonus', LAM_140, {**meta_sc, 'family': 'b140'}, use_scaled=True, gate_w=None)
            run_grid(f'lin_gt_b140_bonus_{sn}', tops[('lin_gt_b140', 'none')], 'bonus', LAM_140, {**meta_sc, 'family': 'b140'}, use_scaled=True, gate_w=None)

            # 4) Harmonized g_ab prior encoding (R6)
            run_grid(f'ours_kde_only_{sn}', tops[('em', sn)], 'bonus', LAM_5, {**meta_sc, 'family': 'harmonized'}, gate_w=(0.0, 1.0))
            run_grid(f'ours_bin_only_{sn}', tops[('em', sn)], 'bonus_bin', LAM_5, {**meta_sc, 'family': 'harmonized'})

            # 5) Multi-zone-pair Lin (R6)
            for an in ('all', 'gt'):
                run_grid(f'lin_{an}_multi_bonus_{sn}', tops[(f'lin_{an}_multi', 'none')], 'bonus', LAM_5, {**meta_sc, 'family': 'lin_multi'}, use_scaled=True, gate_w=None)
                if sn == 'plain':
                    run_grid(f'lin_{an}_multi', tops[(f'lin_{an}_multi', 'none')], 'lin_native', [0.0],
                             {**meta_sc, 'family': 'lin_multi', 'eps': cfg['lin_fixed']['eps']}, use_scaled=False)

    return pd.DataFrame(rows)


def _extract_sym_picks(cfg):
    """Read winning V_add, V_gate, gate_on_Vadd, add_on_Vgate hyperparameters per (cs, sn) from m4_sym_select_cells_m4-sym-v1.csv."""
    sym_c = pd.read_csv(os.path.join(ROOT, 'reports', 'm4_sym_select_cells_m4-sym-v1.csv'))
    picks = {}

    def _parse_pick(txt):
        parts = [x.strip() for x in str(txt).split('|')]
        tp = ast.literal_eval(parts[0].split('=', 1)[1])
        # tp = (sn, s0, opts_tuple, n_iter, lam_fit)
        sn_t, s0, opts_t, n_it, lam_f = tp
        hp_k, hp_v = parts[1].split('=')
        ms_v = float(parts[2].split('=')[1])
        return {
            's0': float(s0),
            'e0_overlap': bool(opts_t[0]) if opts_t else True,
            'signed_share': float(opts_t[1]) if opts_t else 0.0,
            'min_trans_signed': int(opts_t[2]) if opts_t else 3,
            'n_iter': int(n_it),
            'lam': None if lam_f is None else float(lam_f),
            'alpha': float(hp_v) if hp_k.strip() == 'alpha' else np.nan,
            'lam_score': float(hp_v) if hp_k.strip() == 'lam' else np.nan,
            'min_score': ms_v,
        }

    for r in sym_c.itertuples():
        picks[(r.camera_set, r.setting, 'V_add')] = _parse_pick(r.add_Vadd_pick)
        picks[(r.camera_set, r.setting, 'V_gate')] = _parse_pick(r.gate_Vgate_pick)
        picks[(r.camera_set, r.setting, 'gate_on_Vadd')] = _parse_pick(r.gate_Vadd_pick)
        picks[(r.camera_set, r.setting, 'add_on_Vgate')] = _parse_pick(r.add_Vgate_pick)
    return picks


def _pick_on_tune(df_tune, cfg, sym_picks=None):
    """Select best (hp, min_score) on 6 tune scenes with deterministic tie-break (smaller hp, then smaller min_score)."""
    picks = {}
    if sym_picks is None:
        sym_picks = _extract_sym_picks(cfg)
    ref_frozen = {}
    for cs in ('cams11', 'cams16'):
        c_m4 = cfg['controls'][cs]
        for sn in ('full', 'plain'):
            ref_frozen[(cs, f'a01_{sn}')] = (0.0, float(c_m4[f'a01_{sn}']['min_score']))
            ref_frozen[(cs, f'em_{sn}')] = (float(cfg['em'][cs][sn]['lam']), float(cfg['min_score'][cs][f'em_{sn}']))
            ref_frozen[(cs, f'em_gatea_{sn}')] = (float(c_m4[f'em_gatea_{sn}']['alpha']), float(c_m4[f'em_gatea_{sn}']['min_score']))
            ref_frozen[(cs, f'oracle_bonus_{sn}')] = (float(c_m4[f'oracle_bonus_{sn}']['lam']), float(c_m4[f'oracle_bonus_{sn}']['min_score']))
            ref_frozen[(cs, f'oracle_gatea_{sn}')] = (float(c_m4[f'oracle_gatea_{sn}']['alpha']), float(c_m4[f'oracle_gatea_{sn}']['min_score']))

    tune_summary = []
    for (cs, method), g in df_tune.groupby(['camera_set', 'method']):
        agg = g.groupby(['hp', 'min_score'], as_index=False).agg(
            idf1_mean=('idf1', 'mean'),
            hf1_mean=('handoff_f1', 'mean'),
            setting=('setting', 'first'),
            family=('family', 'first'),
        )
        if (cs, method) in ref_frozen:
            sel_hp, sel_ms = ref_frozen[(cs, method)]
            sel_row = agg[(np.isclose(agg['hp'], sel_hp)) & (np.isclose(agg['min_score'], sel_ms))].iloc[0]
            mode_pick = 'frozen_m4_v5'
        elif method.startswith('em_sym_'):
            # Pure out-of-sample hyperparameter & min_score already locked inside sym_picks
            sn_s = g['setting'].iloc[0]
            tmap = {'em_sym_gate': 'V_gate', 'em_sym_add': 'V_add', 'em_sym_gate_on_Vadd': 'gate_on_Vadd', 'em_sym_add_on_Vgate': 'add_on_Vgate'}
            base_m = method.rsplit('_', 1)[0]
            sp_item = sym_picks[(cs, sn_s, tmap[base_m])]
            sel_hp = float(sp_item['lam_score'] if base_m.startswith('em_sym_add') else sp_item['alpha'])
            assert not np.isnan(sel_hp), (cs, method, sp_item)
            sel_ms = float(sp_item['min_score'])
            sel_row = agg[(np.isclose(agg['hp'], sel_hp)) & (np.isclose(agg['min_score'], sel_ms))].iloc[0]
            mode_pick = 'sym_select_tune_winner'
        else:
            mx = agg['idf1_mean'].max()
            cands = agg[agg['idf1_mean'] >= mx - TOL].sort_values(['hp', 'min_score'])
            sel_row = cands.iloc[0]
            sel_hp, sel_ms = float(sel_row['hp']), float(sel_row['min_score'])
            mode_pick = 'tune_mean_idf1_max'

        picks[(cs, method)] = (sel_hp, sel_ms, mode_pick)
        tune_summary.append({
            'camera_set': cs, 'setting': sel_row['setting'], 'family': sel_row['family'], 'method': method,
            'pick_mode': mode_pick, 'n_grid_cells': len(agg), 'picked_hp': sel_hp, 'picked_min_score': sel_ms,
            'tune_mean_idf1': float(sel_row['idf1_mean']), 'tune_mean_handoff_f1': float(sel_row['hf1_mean']),
        })
    return picks, pd.DataFrame(tune_summary)


def _eval_pids_on_scene_list(eval_scenes, topo_bundle, picks, sp, gtc, m3, cfg, sym_picks, method_filter=None):
    """Run picked hyperparameters cleanly via assoc.link to obtain pids & metrics per scene and exact 30s bootstrap blocks."""
    blocks = {}
    rows = []
    for s in eval_scenes:
        tr, d = m3_oracle_topo_only.load_ep(s)
        gt_df = tracklets.label_rows(d, s, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
        feat = reid.load(s)
        trn = nodes.label(topo_bundle['gms'], tr)
        w = (m3['w_p'], m3['w_t'])
        own = pd.Series(tr.tracklet_id.values, tr.tracklet_id)

        for cs, cams in sp['camera_sets'].items():
            tops = topo_bundle[cs]
            t = trn[trn['cam'].isin(cams)].reset_index(drop=True)
            A_cache = {sn: assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=st['reentry'], overlap=st['overlap'])[1]
                       for sn, st in cfg['em_settings'].items()}

            # Compute IoU >= 0.5 tracklet matching ONCE per (s, cs) instead of repeating spatial joins per method
            g0 = evaluate._prep(gt_df, cams, 1, 0)
            p0 = evaluate._prep(gt_df.assign(id=gt_df.tracklet_id), cams, 1, 0)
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
                    .groupby(['block', 'id_g', 'id_p'], as_index=False)
                    .size()
                    .rename(columns={'size': 'n'})
                )

            methods_here = sorted(m for (c2, m) in picks if c2 == cs and (method_filter is None or m in method_filter))
            for method in methods_here:
                hp, ms, pick_mode = picks[(cs, method)]
                sn = 'plain' if (method.endswith('_plain') or method in ('lin_all_multi', 'lin_gt_multi')) else 'full'
                if method.startswith('a01_'):
                    S = A_cache[sn]
                elif method in (f'em_{sn}', f'ours_kde_only_{sn}', f'ours_bin_only_{sn}'):
                    g_w = (0.0, 1.0) if 'kde_only' in method else w
                    g_mat = assoc.gate(tops[('em', sn)], t, FPS, g_w)
                    if 'bin_only' in method:
                        g_mat = (g_mat > 0).astype(np.float64)
                    S = m4_ablate.bonus(A_cache[sn], g_mat, hp)
                elif method in (f'em_gatea_{sn}', f'em_puregate_{sn}'):
                    S = assoc.scores(t, tops[('em', sn)], cams, FPS, feat, hp, w)[1]
                elif method == f'oracle_bonus_{sn}':
                    S = m4_ablate.bonus(A_cache[sn], assoc.gate(tops[('oracle', sn)], t, FPS, w), hp)
                elif method in (f'oracle_gatea_{sn}', f'oracle_puregate_{sn}'):
                    S = assoc.scores(t, tops[('oracle', sn)], cams, FPS, feat, hp, w)[1]
                elif method == f'em_sym_gate_{sn}':
                    S = assoc.scores(t, tops[('sym_V_gate', sn)], cams, FPS, feat, hp, w)[1]
                elif method == f'em_sym_add_{sn}':
                    S = m4_ablate.bonus(A_cache[sn], assoc.gate(tops[('sym_V_add', sn)], t, FPS, w), hp)
                elif method == f'em_sym_gate_on_Vadd_{sn}':
                    S = assoc.scores(t, tops[('sym_V_add', sn)], cams, FPS, feat, hp, w)[1]
                elif method == f'em_sym_add_on_Vgate_{sn}':
                    S = m4_ablate.bonus(A_cache[sn], assoc.gate(tops[('sym_V_gate', sn)], t, FPS, w), hp)
                elif method == f'ours_b140_{sn}':
                    hp_key = min(LAM_140, key=lambda x: abs(x - hp))
                    tp = tops[('ours_b140', sn, hp_key)]
                    S = m4_ablate.bonus(A_cache[sn], assoc.gate(tp, t, FPS, w), hp)
                elif method.startswith('cho_b140_bonus_') or method.startswith('chow_b140_bonus_'):
                    tkey = 'chow_b140' if method.startswith('chow_') else 'cho_b140'
                    tp = tops[(tkey, 'none')]
                    S = m4_ablate.bonus(A_cache[sn], assoc.gate(tp, t, FPS), hp)
                elif method.startswith('lin_all_b140_bonus_') or method.startswith('lin_gt_b140_bonus_'):
                    tkey = 'lin_gt_b140' if method.startswith('lin_gt_') else 'lin_all_b140'
                    tp = {k: m4_ablate.Scaled(v) for k, v in tops[(tkey, 'none')].items()}
                    S = m4_ablate.bonus(A_cache[sn], assoc.gate(tp, t, FPS), hp)
                elif method in ('lin_all_multi_bonus_full', 'lin_all_multi_bonus_plain', 'lin_gt_multi_bonus_full', 'lin_gt_multi_bonus_plain'):
                    an = 'gt' if method.startswith('lin_gt_') else 'all'
                    tp = {k: m4_ablate.Scaled(v) for k, v in tops[(f'lin_{an}_multi', 'none')].items()}
                    S = m4_ablate.bonus(A_cache[sn], assoc.gate(tp, t, FPS), hp)
                elif method in ('lin_all_multi', 'lin_gt_multi'):
                    an = 'gt' if method.startswith('lin_gt_') else 'all'
                    X = feat.loc[t.tracklet_id].to_numpy()
                    G = assoc.gate(tops[(f'lin_{an}_multi', 'none')], t, FPS)
                    S = (G > 0) * (X @ X.T + cfg['lin_fixed']['eps'] * G)
                else:
                    raise ValueError(method)

                ids = assoc.link(t, S, ms)
                pid = own.where(~tr.tracklet_id.isin(ids.index).values).fillna(ids.astype(str))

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
                    'scene': s, 'camera_set': cs, 'setting': sn, 'method': method,
                    'picked_hp': hp, 'picked_min_score': ms, 'pick_mode': pick_mode,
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
                    assert int(fx.sum()) == idtp_v, (s, cs, method, int(fx.sum()), idtp_v)
                    blocks[(30, s, cs, method)] = (c_blk, ng30, npd30, h_blk, fx)
    return pd.DataFrame(rows), blocks


def run_30s_linear_bootstrap(blocks, test_scenes, pairs_by_cs, n_boot=10000):
    """Exact 30s paired block bootstrap (SEED=0, B=10000) on idf1_fixed & handoff_f1 for R1 control pairs."""
    rng = np.random.default_rng(bb4.SEED)
    # Use a single camera set sample count per scene for draws
    first_cs = next(iter(pairs_by_cs))
    first_m = pairs_by_cs[first_cs][0][0]
    nbs = {s: len(blocks[(30, s, first_cs, first_m)][1]) for s in test_scenes}
    draws = [{s: np.bincount(rng.integers(0, nbs[s], nbs[s]), minlength=nbs[s]).astype(np.float64) for s in test_scenes}
             for _ in range(n_boot)]
    W_mat = {s: np.vstack([d[s] for d in draws]) for s in test_scenes}

    def _hf1(h0, h1, h2, h3):
        hp = np.where(h2 > 0, h0 / np.where(h2 > 0, h2, 1.0), 0.0)
        hr = np.where(h3 > 0, h1 / np.where(h3 > 0, h3, 1.0), 0.0)
        den = hp + hr
        return np.where(den > 0, 2.0 * hp * hr / np.where(den > 0, den, 1.0), 0.0)

    out = []
    for cs, pair_list in pairs_by_cs.items():
        names = sorted({x for p in pair_list for x in p})
        obs_d, rep_d, jk_d, jkb_d = {}, {}, {}, {}
        for grp in names:
            fx_obs = sum(blocks[(30, s, cs, grp)][4].sum() for s in test_scenes)
            ng_obs = sum(blocks[(30, s, cs, grp)][1].sum() for s in test_scenes)
            npd_obs = sum(blocks[(30, s, cs, grp)][2].sum() for s in test_scenes)
            h_obs = sum(blocks[(30, s, cs, grp)][3].sum(axis=1) for s in test_scenes)
            obs_d[grp] = (float(2.0 * fx_obs / (ng_obs + npd_obs)), float(_hf1(h_obs[0], h_obs[1], h_obs[2], h_obs[3])))

            fx_b = np.zeros(n_boot, dtype=np.float64)
            ng_b = np.zeros(n_boot, dtype=np.float64)
            npd_b = np.zeros(n_boot, dtype=np.float64)
            h_b = np.zeros((4, n_boot), dtype=np.float64)
            for s in test_scenes:
                _, ng_s, npd_s, h_s, fx_s = blocks[(30, s, cs, grp)]
                Ws = W_mat[s]
                fx_b += Ws @ fx_s
                ng_b += Ws @ ng_s
                npd_b += Ws @ npd_s
                h_b += h_s @ Ws.T
            rep_d[grp] = (2.0 * fx_b / (ng_b + npd_b), _hf1(h_b[0], h_b[1], h_b[2], h_b[3]))

            jk_fx, jk_ho = [], []
            jkb_fx, jkb_ho = {}, {}
            for s in test_scenes:
                _, ng_s, npd_s, h_s, fx_s = blocks[(30, s, cs, grp)]
                den_o = (ng_obs - ng_s) + (npd_obs - npd_s)
                jk_fx.append(np.where(den_o > 0, 2.0 * (fx_obs - fx_s) / np.where(den_o > 0, den_o, 1.0), 0.0))
                jk_ho.append(_hf1(h_obs[0] - h_s[0], h_obs[1] - h_s[1], h_obs[2] - h_s[2], h_obs[3] - h_s[3]))
                den_b = (ng_b[:, None] - ng_s[None, :]) + (npd_b[:, None] - npd_s[None, :])
                jkb_fx[s] = np.where(den_b > 0, 2.0 * (fx_b[:, None] - fx_s[None, :]) / np.where(den_b > 0, den_b, 1.0), 0.0)
                jkb_ho[s] = _hf1(
                    h_b[0][:, None] - h_s[0][None, :], h_b[1][:, None] - h_s[1][None, :],
                    h_b[2][:, None] - h_s[2][None, :], h_b[3][:, None] - h_s[3][None, :],
                )
            jk_d[grp] = (np.concatenate(jk_fx), np.concatenate(jk_ho))
            jkb_d[grp] = (jkb_fx, jkb_ho)

        for g, ref in pair_list:
            for mi, mname in enumerate(('idf1_fixed', 'handoff_f1')):
                th = obs_d[g][mi] - obs_d[ref][mi]
                b_vec = rep_d[g][mi] - rep_d[ref][mi]
                jk_vec = jk_d[g][mi] - jk_d[ref][mi]
                # Observed jackknife SE
                var0, idx0 = 0.0, 0
                for s in test_scenes:
                    xs = jk_vec[idx0:idx0 + nbs[s]]
                    idx0 += nbs[s]
                    var0 += ((nbs[s] - 1.0) / nbs[s]) * np.sum((xs - xs.mean()) ** 2)
                se0 = float(np.sqrt(var0))
                varb = np.zeros(n_boot, dtype=np.float64)
                for s in test_scenes:
                    Ws = W_mat[s]
                    xs = jkb_d[g][mi][s] - jkb_d[ref][mi][s]
                    ns = Ws.sum(axis=1)
                    mu = np.sum(Ws * xs, axis=1) / ns
                    varb += ((ns - 1.0) / np.where(ns > 0, ns, 1.0)) * np.sum(Ws * (xs - mu[:, None]) ** 2, axis=1)
                se_b = np.sqrt(varb)
                iv = bb3.intervals(th, b_vec, jk_vec)
                st = bb3.studentized(th, se0, b_vec, se_b)
                # Per-scene point diffs
                sc_diffs = {}
                scenes_pos, scenes_neg = 0, 0
                for s in test_scenes:
                    if mi == 0:
                        dg = 2.0 * blocks[(30, s, cs, g)][4].sum() / (blocks[(30, s, cs, g)][1].sum() + blocks[(30, s, cs, g)][2].sum())
                        dr = 2.0 * blocks[(30, s, cs, ref)][4].sum() / (blocks[(30, s, cs, ref)][1].sum() + blocks[(30, s, cs, ref)][2].sum())
                    else:
                        hg = blocks[(30, s, cs, g)][3].sum(axis=1)
                        hr = blocks[(30, s, cs, ref)][3].sum(axis=1)
                        dg = float(_hf1(hg[0], hg[1], hg[2], hg[3]))
                        dr = float(_hf1(hr[0], hr[1], hr[2], hr[3]))
                    d_s = dg - dr
                    sc_diffs[f'diff_{s}'] = d_s
                    if d_s > 0:
                        scenes_pos += 1
                    elif d_s < 0:
                        scenes_neg += 1
                lo_u = iv['bca_lo'] if iv['bca_reliable'] else iv['basic_lo']
                hi_u = iv['bca_hi'] if iv['bca_reliable'] else iv['basic_hi']
                out.append({
                    'block_s': 30, 'camera_set': cs, 'comparison': f'{g}-{ref}', 'metric': mname, 'observed': th,
                    **iv, **st, 'lo_used': lo_u, 'hi_used': hi_u,
                    'scenes_pos': scenes_pos, 'scenes_neg': scenes_neg, **sc_diffs,
                    'share_gt0': float((b_vec > 0).mean()), 'B': n_boot,
                })
    return pd.DataFrame(out)


def selftest():
    # Test lin_infer_multi retains multiple qualifying zone pairs per camera pair vs single argmax in cnt.lin.infer
    rng = np.random.default_rng(11)
    rows, f = [], []
    # Two distinct spatial zones (top y=0.1, bottom y=0.9) on c01 -> c02, both >= n_min=3
    for z_idx, (yn, dt_f) in enumerate([(0.1, 46), (0.9, 92)]):
        for k in range(3 if z_idx == 0 else 5):
            t0 = 1000 * (z_idx * 10 + k)
            zn = f'c01#{z_idx}'
            zn2 = f'c02#{z_idx}'
            rows += [
                (f'a{z_idx}_{k}', 'c01', t0, t0 + 30, 0.2, 0.8, zn, zn, 0.5, yn, 0.5, yn, k + z_idx * 10),
                (f'b{z_idx}_{k}', 'c02', t0 + 30 + dt_f, t0 + 60 + dt_f, 0.2, 0.8, zn2, zn2, 0.5, yn, 0.5, yn, k + z_idx * 10),
            ]
            e = rng.normal(size=8); e /= np.linalg.norm(e)
            f += [e, e]
    tr = pd.DataFrame(rows, columns=['tracklet_id', 'cam', 'f_start', 'f_end', 'entry_xn', 'exit_xn',
                                     'n_start', 'n_end', 'entry_yn', 'exit_yn', 'sx', 'sy', 'gid'])
    feat = pd.DataFrame(np.array(f), index=tr['tracklet_id'])
    lcfg = {'dur_min_s': 0.5, 'disp_min': 0.1, 'pre_dist': 0.2, 'alpha': 0.7, 'beta': 0.3, 'gamma': 0.1,
            'var_unit_s': 60.0, 'kde_bw_s': 5.0, 'rho': 0.001, 'n_min': 3}
    z_single, _ = lin.infer([tr], [feat], 23.0, lcfg, [('c01', 'c02')])
    z_multi, links_m = lin_infer_multi([tr], [feat], 23.0, lcfg, [('c01', 'c02')])
    assert len(z_single) == 1 and len(z_multi) == 2 and links_m[('c01', 'c02')]['n_zone_pairs'] == 2

    # Check holm/bootstrap vector shapes on trivial 2-scene synthetic blocks
    b_syn = {
        (30, 's1', 'cams11', 'a'): (None, np.array([10., 10.]), np.array([10., 10.]), np.array([[2., 2.], [2., 2.], [3., 3.], [3., 3.]]), np.array([6., 8.])),
        (30, 's1', 'cams11', 'b'): (None, np.array([10., 10.]), np.array([10., 10.]), np.array([[1., 2.], [1., 2.], [3., 3.], [3., 3.]]), np.array([5., 7.])),
        (30, 's2', 'cams11', 'a'): (None, np.array([10., 10.]), np.array([10., 10.]), np.array([[2., 2.], [2., 2.], [3., 3.], [3., 3.]]), np.array([6., 8.])),
        (30, 's2', 'cams11', 'b'): (None, np.array([10., 10.]), np.array([10., 10.]), np.array([[1., 2.], [1., 2.], [3., 3.], [3., 3.]]), np.array([5., 7.])),
    }
    res_b = run_30s_linear_bootstrap(b_syn, ['s1', 's2'], {'cams11': [('a', 'b')]}, n_boot=40)
    assert len(res_b) == 2 and abs(res_b[res_b['metric'] == 'idf1_fixed']['observed'].iloc[0] - 0.10) < 1e-12
    # Check _em_fit_shared_b140 exact parity against m4_em.fit
    ec_test = {'reentry': True, 'overlap': True, 'e0_overlap': True, 'min_trans': 2, 'p_min': 0.05, 'k': 2,
               'kde_bandwidth': 'silverman', 'w_p': 0.5, 'w_t': 0.5, 'signed_share': 0.0, 'min_trans_signed': 2}
    tp_sh = _em_fit_shared_b140([tr], [feat], ['c01', 'c02'], ec_test, s0=0.80, lams=[0.1, 0.3])
    for lam_t in (0.1, 0.3):
        tp_ref = m4_em.fit([tr], [feat], ['c01', 'c02'], ec_test, 0.80, 0.80, 1, lam_t)[-1][0]
        assert set(tp_sh[lam_t]) == set(tp_ref)
        for ek in tp_ref:
            assert np.allclose(tp_sh[lam_t][ek].dt, tp_ref[ek].dt) and abs(tp_sh[lam_t][ek].p - tp_ref[ek].p) < 1e-12

    # Check _pick_on_tune across all 4 em_sym_* variants including em_sym_gate_on_Vadd (must use alpha, never Vadd substring)
    cfg_t = bb4.y('m4.yaml')
    sym_t = _extract_sym_picks(cfg_t)
    syn_pick_rows = []
    for cs_t in ('cams11', 'cams16'):
        for sn_t in ('full', 'plain'):
            for m_k, tk in (('em_sym_gate', 'V_gate'), ('em_sym_add', 'V_add'),
                            ('em_sym_gate_on_Vadd', 'gate_on_Vadd'), ('em_sym_add_on_Vgate', 'add_on_Vgate')):
                sp_it = sym_t[(cs_t, sn_t, tk)]
                hp_v = float(sp_it['lam_score'] if m_k.startswith('em_sym_add') else sp_it['alpha'])
                syn_pick_rows.append({
                    'scene': 's10', 'camera_set': cs_t, 'setting': sn_t, 'family': 'sym_select',
                    'method': f'{m_k}_{sn_t}', 'hp': hp_v, 'min_score': float(sp_it['min_score']),
                    'idf1': 0.60, 'handoff_f1': 0.50,
                })
            syn_pick_rows.append({
                'scene': 's10', 'camera_set': cs_t, 'setting': sn_t, 'family': 'ref',
                'method': f'a01_{sn_t}', 'hp': 0.0, 'min_score': float(cfg_t['controls'][cs_t][f'a01_{sn_t}']['min_score']),
                'idf1': 0.55, 'handoff_f1': 0.40,
            })
            syn_pick_rows.append({
                'scene': 's10', 'camera_set': cs_t, 'setting': sn_t, 'family': 'b140',
                'method': f'ours_b140_{sn_t}', 'hp': 0.1, 'min_score': 0.85, 'idf1': 0.61, 'handoff_f1': 0.51,
            })
    picks_t, summ_t = _pick_on_tune(pd.DataFrame(syn_pick_rows), cfg_t, sym_t)
    assert len(summ_t) == 24 and not summ_t['picked_hp'].isna().any()
    print('selftest ok')


def _tune_scene_worker(args):
    s, tune_scenes, sp, gtc, m3, cfg, sym_picks = args
    hs = [h for h in tune_scenes if h != s]
    tb = _fit_all_topologies_for_history(hs, sp, gtc, m3, cfg, sym_picks)
    df_s = _eval_scene_all_grids(s, hs, tb, sp, gtc, m3, cfg, sym_picks)
    print(f'  tune {s} done ({len(df_s)} grid rows)', flush=True)
    return df_s


def main():
    os.makedirs(R1_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)
    sp = bb4.y('splits.yaml')
    gtc = bb4.y('gt_clean.yaml')
    m3 = bb4.y('m3_oracle.yaml')
    cfg = bb4.y('m4.yaml')
    tune_scenes = [x.split('/')[1] for x in sp['scenes']['tune']]
    dev_scenes = [x.split('/')[1] for x in sp['scenes']['dev']]
    test_scenes = [x.split('/')[1] for x in sp['scenes']['test']]
    sym_picks = _extract_sym_picks(cfg)

    tune_cache_p = os.path.join(CACHE_DIR, 'mtmmc_r1_tune_grid_v2.pkl')
    if os.path.isfile(tune_cache_p):
        with open(tune_cache_p, 'rb') as f:
            df_tune_grid = pickle.load(f)
        print(f'[1/4] Loaded cached tune grid ({len(df_tune_grid)} rows) from {tune_cache_p}', flush=True)
    else:
        print('[1/4] Sweeping 6 tune scenes in parallel (leave-one-out history)...', flush=True)
        worker_args = [(s, tune_scenes, sp, gtc, m3, cfg, sym_picks) for s in tune_scenes]
        with ProcessPoolExecutor(max_workers=min(6, len(tune_scenes))) as ex:
            tune_rows = list(ex.map(_tune_scene_worker, worker_args))
        df_tune_grid = pd.concat(tune_rows, ignore_index=True)
        with open(tune_cache_p, 'wb') as f:
            pickle.dump(df_tune_grid, f, protocol=pickle.HIGHEST_PROTOCOL)
        print(f'  cached tune grid -> {tune_cache_p}', flush=True)
    picks, df_tune_summary = _pick_on_tune(df_tune_grid, cfg, sym_picks)
    p_tune = os.path.join(R1_DIR, 'mtmmc_r1_controls_tune.csv')
    df_tune_summary.to_csv(p_tune, index=False)
    print(f'wrote {p_tune} ({len(df_tune_summary)} rows)', flush=True)

    print('[2/4] Fitting 6-scene tune history once & evaluating dev (s01) + test (s14, s17, s19)...', flush=True)
    tb_full = _fit_all_topologies_for_history(tune_scenes, sp, gtc, m3, cfg, sym_picks)
    df_eval, blocks_test = _eval_pids_on_scene_list(dev_scenes + test_scenes, tb_full, picks, sp, gtc, m3, cfg, sym_picks)

    # Verify exact reproduction of frozen m4-v5 test table rows
    ref_t = pd.read_csv(os.path.join(ROOT, 'reports', 'm4_test_m4-v5.csv'))
    chk = df_eval[df_eval['scene'].isin(test_scenes)].merge(
        ref_t, left_on=['scene', 'camera_set', 'method'], right_on=['scene', 'camera_set', 'group'], suffixes=('_r1', '_ref')
    )
    max_id_d = float((chk['idf1_r1'] - chk['idf1_ref']).abs().max())
    max_hf_d = float((chk['handoff_f1_r1'] - chk['handoff_f1_ref']).abs().max())
    print(f'  m4-v5 reference parity across {len(chk)} test rows: max |d_idf1|={max_id_d:.2e}, max |d_hf1|={max_hf_d:.2e}')
    assert max_id_d < 1e-12 and max_hf_d < 1e-12

    # Compute pooled test rows
    t_only = df_eval[df_eval['scene'].isin(test_scenes)].copy()
    sum_cols = ['idtp', 'n_gt', 'n_pred', 'h_tp', 'h_hit', 'h_pred', 'h_gt']
    p_test = t_only.groupby(['camera_set', 'setting', 'method', 'picked_hp', 'picked_min_score', 'pick_mode'], as_index=False)[sum_cols].sum()
    p_test['scene'] = 'pooled_test'
    p_test['idf1'] = 2.0 * p_test['idtp'] / (p_test['n_gt'] + p_test['n_pred'])
    p_test['handoff_p'] = np.where(p_test['h_pred'] > 0, p_test['h_tp'] / np.where(p_test['h_pred'] > 0, p_test['h_pred'], 1.0), 0.0)
    p_test['handoff_r'] = np.where(p_test['h_gt'] > 0, p_test['h_hit'] / np.where(p_test['h_gt'] > 0, p_test['h_gt'], 1.0), 0.0)
    p_test['handoff_f1'] = np.where(
        (p_test['handoff_p'] + p_test['handoff_r']) > 0,
        2.0 * p_test['handoff_p'] * p_test['handoff_r'] / (p_test['handoff_p'] + p_test['handoff_r']),
        0.0,
    )
    df_test_out = pd.concat([df_eval, p_test[df_eval.columns]], ignore_index=True)
    p_test_csv = os.path.join(R1_DIR, 'mtmmc_r1_controls_test.csv')
    df_test_out.to_csv(p_test_csv, index=False)
    print(f'wrote {p_test_csv} ({len(df_test_out)} rows)', flush=True)

    print('[3/4] Running B=10,000 30s paired block bootstrap on test controls...', flush=True)
    pairs_by_cs = {}
    for cs in ('cams11', 'cams16'):
        plist = []
        for sn in ('full', 'plain'):
            # Pure hard gate
            plist += [(f'em_puregate_{sn}', f'a01_{sn}'), (f'em_{sn}', f'em_puregate_{sn}'),
                      (f'oracle_puregate_{sn}', f'a01_{sn}'), (f'oracle_bonus_{sn}', f'oracle_puregate_{sn}')]
            # Sym select on held-out test
            plist += [(f'em_sym_add_{sn}', f'em_sym_gate_{sn}'), (f'em_sym_gate_{sn}', f'a01_{sn}'),
                      (f'em_sym_add_{sn}', f'a01_{sn}'), (f'em_sym_add_on_Vgate_{sn}', f'em_sym_gate_{sn}'),
                      (f'em_sym_add_{sn}', f'em_sym_gate_on_Vadd_{sn}')]
            # Equal-budget 140
            plist += [(f'ours_b140_{sn}', f'a01_{sn}'),
                      (f'ours_b140_{sn}', f'cho_b140_bonus_{sn}'), (f'ours_b140_{sn}', f'chow_b140_bonus_{sn}'),
                      (f'ours_b140_{sn}', f'lin_all_b140_bonus_{sn}'), (f'ours_b140_{sn}', f'lin_gt_b140_bonus_{sn}')]
            # Harmonized g_ab
            plist += [(f'ours_kde_only_{sn}', f'a01_{sn}'), (f'ours_bin_only_{sn}', f'a01_{sn}'),
                      (f'em_{sn}', f'ours_kde_only_{sn}'), (f'em_{sn}', f'ours_bin_only_{sn}')]
            # Lin multi
            plist += [(f'em_{sn}', f'lin_all_multi_bonus_{sn}'), (f'em_{sn}', f'lin_gt_multi_bonus_{sn}')]
            if sn == 'plain':
                plist += [(f'em_{sn}', 'lin_all_multi'), (f'em_{sn}', 'lin_gt_multi'),
                          ('lin_all_multi', 'a01_plain'), ('lin_gt_multi', 'a01_plain')]
        pairs_by_cs[cs] = plist
    df_boot = run_30s_linear_bootstrap(blocks_test, test_scenes, pairs_by_cs, n_boot=10000)
    p_boot_csv = os.path.join(R1_DIR, 'mtmmc_r1_controls_bootstrap.csv')
    df_boot.to_csv(p_boot_csv, index=False)
    print(f'wrote {p_boot_csv} ({len(df_boot)} rows)', flush=True)

    print('[4/4] Writing mtmmc_r1_controls_summary.md...', flush=True)
    pt_idx = df_test_out[df_test_out['scene'] == 'pooled_test'].set_index(['camera_set', 'method'])
    b_idf = df_boot[df_boot['metric'] == 'idf1_fixed']
    lines = [
        f'# MTMMC Peer-Review Post-Hoc Controls (`m4-r1-controls-v1`, Evidence Tier `R`, `{dt.datetime.now():%Y-%m-%d %H:%M}`)',
        '',
        '> Hyperparameters selected strictly on the 6 `tune` scenes (`m4_r1_controls_spec_20261128.md`), evaluated single-pass on `dev` (`s01`) and `test` (`s14, s17, s19`) with `B = 10,000` (`SEED = 0`) 30s paired block bootstrap.',
        '',
        '## 1. Pure Hard Gate (`alpha = 1.0`, `R10`)',
    ]
    for r in b_idf[b_idf['comparison'].str.contains('puregate')].itertuples():
        lines.append(f'- `{r.camera_set} {r.comparison}`: obs `{r.observed:+.4f}`, 30s CI `[{r.lo_used:+.4f}, {r.hi_used:+.4f}]` (`{r.scenes_pos}/3` pos)')
    lines += ['', '## 2. Held-Out Test Symmetric Selection `V_gate` vs `V_add` (`R6`)']
    for r in b_idf[b_idf['comparison'].str.contains('sym_')].itertuples():
        lines.append(f'- `{r.camera_set} {r.comparison}`: obs `{r.observed:+.4f}`, 30s CI `[{r.lo_used:+.4f}, {r.hi_used:+.4f}]` (`{r.scenes_pos}/3` pos)')
    lines += ['', '## 3. Equal-Budget `140`-Cell Comparison (`R6`)']
    for r in b_idf[b_idf['comparison'].str.contains('b140')].itertuples():
        lines.append(f'- `{r.camera_set} {r.comparison}`: obs `{r.observed:+.4f}`, 30s CI `[{r.lo_used:+.4f}, {r.hi_used:+.4f}]` (`{r.scenes_pos}/3` pos)')
    lines += ['', '## 4. Harmonized `g_ab` (`ours_kde_only`, `ours_bin_only`) & Multi-Zone `Lin` (`R6`)']
    for r in b_idf[b_idf['comparison'].str.contains('kde_only|bin_only|multi')].itertuples():
        lines.append(f'- `{r.camera_set} {r.comparison}`: obs `{r.observed:+.4f}`, 30s CI `[{r.lo_used:+.4f}, {r.hi_used:+.4f}]` (`{r.scenes_pos}/3` pos)')
    out_md = os.path.join(R1_DIR, 'mtmmc_r1_controls_summary.md')
    with open(out_md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'wrote {out_md}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
    else:
        main()
