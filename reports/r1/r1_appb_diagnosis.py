"""WP2a Appendix B Predicted-Tracklet Failure Diagnosis & Zero-Label Regime Bridge (R3).

Strictly confined to tune (s10, s11, s13, s16, s18, s20) and dev (s01). NEVER reads test scenes s14, s17, s19.
Generates under D:\\cnt-exp\\reports\\r1\\:
  1. appb_error_channels.csv    (3-channel failure decomposition: mixing/cosine drift, mid-cam fragmentation/delta-t, short clutter)
  2. appb_regimes_bridge.csv    (F_frozen, Regime_S_transfer, Filter_len46, Regime_S_plus_Filter46 across 4 cells)
  3. appb_diagnosis_summary.md  (quantitative summary for Sec. 7.1, 8.4 & Appendix A/B)

Usage:
    $env:PYTHONIOENCODING='utf-8'; $env:PYTHONPATH='D:\\cnt-exp\\src;D:\\cnt-exp\\scripts'
    python -P D:\\cnt-exp\\reports\\r1\\r1_appb_diagnosis.py --selftest
    python -P D:\\cnt-exp\\reports\\r1\\r1_appb_diagnosis.py
"""
import argparse
import datetime as dt
import os
import sys

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

ROOT = r'D:\cnt-exp'
SRC_DIR = os.path.join(ROOT, 'src')
SCRIPTS_DIR = os.path.join(ROOT, 'scripts')
REPORTS_DIR = os.path.join(ROOT, 'reports')
R1_DIR = os.path.join(REPORTS_DIR, 'r1')
for p in (SRC_DIR, SCRIPTS_DIR, REPORTS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import m2_reference_topology  # noqa: E402
import m4_ablate  # noqa: E402
import m4_em  # noqa: E402
import m4_pred as P  # noqa: E402
import m4_pred_frontend as F  # noqa: E402
from cnt import assoc, evaluate, nodes, reid  # noqa: E402

FPS = P.FPS
W_FRAME, H_FRAME = 1920.0, 1080.0
ALLOWED_SCENES = ('s10', 's11', 's13', 's16', 's18', 's20', 's01')


def quantile_transfer(tau_ref, ref_neg, tgt_neg, lo_floor=None, hi_cap=0.95):
    """Map scalar threshold tau_ref via empirical quantile parity from ref_neg to tgt_neg (label-free)."""
    ref = np.sort(np.asarray(ref_neg, dtype=np.float64))
    tgt = np.sort(np.asarray(tgt_neg, dtype=np.float64))
    if len(ref) == 0 or len(tgt) == 0:
        return float(tau_ref)
    q = float(np.mean(ref <= float(tau_ref)))
    val = float(np.quantile(tgt, np.clip(q, 0.0, 1.0)))
    if lo_floor is not None:
        val = max(val, float(lo_floor))
    if hi_cap is not None:
        val = min(val, float(hi_cap))
    return val


def same_cam_neg_cosines(tr, feat, cams, overlap_frames=0):
    """Unlabeled same-camera overlapping pair cosines (no identity labels used)."""
    t = tr[tr['cam'].isin(cams)].reset_index(drop=True)
    if len(t) < 2:
        return np.zeros(0, dtype=np.float64)
    X = feat.loc[t['tracklet_id']].to_numpy(dtype=np.float64)
    cam = t['cam'].to_numpy()
    fs = t['f_start'].to_numpy()
    fe = t['f_end'].to_numpy()
    vals = []
    for c in cams:
        idx = np.flatnonzero(cam == c)
        if len(idx) < 2:
            continue
        f0, f1 = fs[idx], fe[idx]
        ov = (f0[:, None] <= f1[None, :] + overlap_frames) & (f0[None, :] <= f1[:, None] + overlap_frames)
        ii, jj = np.where(np.triu(ov, 1))
        if len(ii) > 0:
            cos = np.sum(X[idx[ii]] * X[idx[jj]], axis=1)
            vals.append(cos)
    return np.concatenate(vals) if vals else np.zeros(0, dtype=np.float64)


def border_min_dist(df_tr, boxes_df):
    """Compute per-tracklet entry and exit minimum pixel distance to 1920x1080 image boundary."""
    b_first = boxes_df.sort_values('frame', kind='mergesort').drop_duplicates('tracklet_id', keep='first').set_index('tracklet_id')
    b_last = boxes_df.sort_values('frame', kind='mergesort').drop_duplicates('tracklet_id', keep='last').set_index('tracklet_id')

    def _d(row_df):
        d_l = row_df['x']
        d_t = row_df['y']
        d_r = W_FRAME - (row_df['x'] + row_df['w'])
        d_b = H_FRAME - (row_df['y'] + row_df['h'])
        return np.minimum(np.minimum(d_l, d_t), np.minimum(d_r, d_b))

    s_d = _d(b_first).reindex(df_tr['tracklet_id']).to_numpy(dtype=float)
    e_d = _d(b_last).reindex(df_tr['tracklet_id']).to_numpy(dtype=float)
    return s_d, e_d


def diagnose_channels(sp, m4):
    """Quantify 3 failure channels across tune + dev s01 predicted front end vs GT front end."""
    tune = [x.split('/')[1] for x in sp['scenes']['tune']]
    all_sc = tune + ['s01']
    assert set(all_sc) == set(ALLOWED_SCENES)
    rows = []

    for s in all_sc:
        tr_p, pb_p, feat_p, _ = P.load('pred', s)
        tr_g, pb_g, feat_g, _ = P.load('gt', s)
        mp = pd.read_csv(os.path.join(F.out_dir(s), 'map.csv')).set_index('tracklet_id')
        bx_p = pd.read_csv(os.path.join(F.out_dir(s), 'boxes.csv'))
        gt_cl = pd.read_csv(os.path.join(ROOT, 'data', 'derived', s, 'gt_clean.csv'))
        bx_g = P.F.tracklets.label_rows(gt_cl, s, P.y('gt_clean.yaml')['tracklet_gap'])[0]

        s_dp, e_dp = border_min_dist(tr_p, bx_p)
        s_dg, e_dg = border_min_dist(tr_g, bx_g)
        tr_p = tr_p.copy()
        tr_p['purity'] = mp.loc[tr_p['tracklet_id'], 'purity'].to_numpy()
        tr_p['n_boxes_tr'] = mp.loc[tr_p['tracklet_id'], 'n'].to_numpy()
        tr_p['entry_edge_px'] = s_dp
        tr_p['exit_edge_px'] = e_dp

        tr_g = tr_g.copy()
        tr_g['n_boxes_tr'] = bx_g.groupby('tracklet_id').size().reindex(tr_g['tracklet_id']).to_numpy()
        tr_g['entry_edge_px'] = s_dg
        tr_g['exit_edge_px'] = e_dg

        for cs, cams in sp['camera_sets'].items():
            tp = tr_p[tr_p['cam'].isin(cams)].reset_index(drop=True)
            tg = tr_g[tr_g['cam'].isin(cams)].reset_index(drop=True)

            # Channel 1: purity & ReID cosine shift
            Xp = feat_p.loc[tp['tracklet_id']].to_numpy()
            Xg = feat_g.loc[tg['tracklet_id']].to_numpy()
            neg_p = same_cam_neg_cosines(tp, feat_p, cams, overlap_frames=0)
            neg_g = same_cam_neg_cosines(tg, feat_g, cams, overlap_frames=0)

            # Cross-camera same-ID pairs partitioned by pred purity == 1.0 vs < 1.0
            def _pos_cos_by_purity(df_t, X_mat, pur_mask_fn):
                adj = evaluate._adjacent_pairs(df_t[df_t['gid'] >= 0], 'gid', cams)
                idx_m = pd.Series(np.arange(len(df_t)), df_t['tracklet_id'])
                dt_vals, cos_vals = [], []
                for a_id, b_id in zip(adj['a'], adj['b']):
                    ia, ib = int(idx_m[a_id]), int(idx_m[b_id])
                    if pur_mask_fn(df_t.iloc[ia], df_t.iloc[ib]):
                        cos_vals.append(float(X_mat[ia] @ X_mat[ib]))
                        dt_vals.append(float(df_t.iloc[ib]['f_start'] - df_t.iloc[ia]['f_end']) / FPS)
                return np.asarray(cos_vals, dtype=float), np.asarray(dt_vals, dtype=float)

            c_gt_pos, dt_gt_pos = _pos_cos_by_purity(tg, Xg, lambda r1, r2: True)
            c_pr_pure, dt_pr_pure = _pos_cos_by_purity(tp, Xp, lambda r1, r2: r1['purity'] >= 0.9999 and r2['purity'] >= 0.9999)
            c_pr_mix, dt_pr_mix = _pos_cos_by_purity(tp, Xp, lambda r1, r2: min(r1['purity'], r2['purity']) < 0.9999)

            # Channel 2: border distance (mid-camera break indicator: both endpoints > 30px from border)
            mid_p = float(np.mean((tp['entry_edge_px'] > 30.0) & (tp['exit_edge_px'] > 30.0)))
            mid_g = float(np.mean((tg['entry_edge_px'] > 30.0) & (tg['exit_edge_px'] > 30.0)))
            edge_exit_med_p = float(np.median(tp['exit_edge_px']))
            edge_exit_med_g = float(np.median(tg['exit_edge_px']))

            # Channel 3: short fragments vs length >= 46 (2s) & unmapped clutter
            len_lt46 = tp['n_boxes_tr'] < 46
            len_mid = (tp['n_boxes_tr'] >= 46) & (tp['n_boxes_tr'] <= 115)
            len_long = tp['n_boxes_tr'] > 115

            rows.append({
                'split': 'dev' if s == 's01' else 'tune',
                'scene': s, 'camera_set': cs,
                'n_gt_tr': len(tg), 'n_pred_tr': len(tp),
                'pred_frac_pure_100': float(np.mean(tp['purity'] >= 0.9999)),
                'pred_frac_mixed_maj': float(np.mean((tp['gid'] >= 0) & (tp['purity'] < 0.9999))),
                'pred_frac_unmapped': float(np.mean(tp['gid'] < 0)),
                'gt_neg_p98': float(np.quantile(neg_g, 0.98)) if len(neg_g) else np.nan,
                'pred_neg_p98': float(np.quantile(neg_p, 0.98)) if len(neg_p) else np.nan,
                'gt_pos_cos_mean': float(np.mean(c_gt_pos)) if len(c_gt_pos) else np.nan,
                'pred_pure_pos_cos_mean': float(np.mean(c_pr_pure)) if len(c_pr_pure) else np.nan,
                'pred_mixed_pos_cos_mean': float(np.mean(c_pr_mix)) if len(c_pr_mix) else np.nan,
                'pred_mixed_pos_n': len(c_pr_mix),
                'gt_adj_neg_dt_share': float(np.mean(dt_gt_pos <= 0)) if len(dt_gt_pos) else np.nan,
                'pred_pure_adj_neg_dt_share': float(np.mean(dt_pr_pure <= 0)) if len(dt_pr_pure) else np.nan,
                'pred_mixed_adj_neg_dt_share': float(np.mean(dt_pr_mix <= 0)) if len(dt_pr_mix) else np.nan,
                'gt_midframe_both_gt30px_share': mid_g,
                'pred_midframe_both_gt30px_share': mid_p,
                'gt_exit_border_med_px': edge_exit_med_g,
                'pred_exit_border_med_px': edge_exit_med_p,
                'pred_short_lt46_share': float(np.mean(len_lt46)),
                'pred_short_lt46_unmapped_rate': float(np.mean(tp.loc[len_lt46, 'gid'] < 0)) if len_lt46.any() else np.nan,
                'pred_ge46_unmapped_rate': float(np.mean(tp.loc[~len_lt46, 'gid'] < 0)) if (~len_lt46).any() else np.nan,
                'pred_mid_46_115_share': float(np.mean(len_mid)),
                'pred_long_gt115_share': float(np.mean(len_long)),
            })

    df = pd.DataFrame(rows)
    return df


def run_regimes_bridge(sp, m3, m4):
    """Evaluate 4 zero-label regimes on predicted front end across tune (LOO) + dev s01 without changing scored pb boxes."""
    tune = [x.split('/')[1] for x in sp['scenes']['tune']]
    eval_list = [('tune', s, [h for h in tune if h != s]) for s in tune] + [('dev', 's01', tune)]

    # Preload GT and pred front-end objects once per scene
    pred_cache = {s: P.load('pred', s) for s in tune + ['s01']}
    gt_cache = {s: P.load('gt', s) for s in tune + ['s01']}
    gt_boxes_cache = {s: P.gt_boxes(s) for s in tune + ['s01']}
    w = (m3['w_p'], m3['w_t'])

    # Map n_boxes per tracklet in pred_cache
    for s in tune + ['s01']:
        tr, pb, feat, ign = pred_cache[s]
        mp = pd.read_csv(os.path.join(F.out_dir(s), 'map.csv')).set_index('tracklet_id')
        tr = tr.copy()
        tr['n_boxes'] = mp.loc[tr['tracklet_id'], 'n'].to_numpy()
        pred_cache[s] = (tr, pb, feat, ign)

    regimes = ['F_frozen', 'Regime_S_transfer', 'Filter_len46', 'Regime_S_plus_Filter46']
    rows = []

    for split, ev_sc, hist_sc in eval_list:
        tr_e, pb_e, feat_e, _ = pred_cache[ev_sc]
        gt_b_e = gt_boxes_cache[ev_sc]
        own = pd.Series(tr_e['tracklet_id'].values, tr_e['tracklet_id'])

        for cs, cams in sp['camera_sets'].items():
            # Box matches c0 computed ONCE on identical scored pb_e so n_gt, n_pred never change!
            g0 = evaluate._prep(gt_b_e, cams, 1, 0)
            p0 = evaluate._prep(pb_e, cams, 1, 0)
            c0 = evaluate._idtp_counts(g0, p0, 0.5).rename('n').reset_index()
            n_g, n_p = len(g0), len(p0)

            def _score_pid(pid):
                c = c0.assign(id_p=c0.id_p.map(pid)).groupby(['id_g', 'id_p']).n.sum()
                gi = {g: i for i, g in enumerate(c.index.get_level_values(0).unique())}
                pi = {p: i for i, p in enumerate(c.index.get_level_values(1).unique())}
                mat = np.zeros((len(gi), len(pi)))
                mat[[gi[g] for g, _ in c.index], [pi[p] for _, p in c.index]] = c.to_numpy()
                r, k = linear_sum_assignment(-mat)
                idtp = int(mat[r, k].sum())
                ho = evaluate.handoff_prf(tr_e, pid, cams=cams)
                return 2.0 * idtp / (n_g + n_p), ho['f1']

            # Also record a00 once per (ev_sc, cs)
            idf_a00, hf_a00 = _score_pid(own)

            # Collect GT negative overlap pool from hist_sc for quantile transfer
            gt_neg_pool = np.concatenate([same_cam_neg_cosines(gt_cache[h][0], gt_cache[h][2], cams, 0) for h in hist_sc])

            for reg in regimes:
                use_filter = 'Filter_len46' in reg
                use_reg_s = 'Regime_S' in reg
                min_len_keep = 46 if use_filter else 0

                hist_raw = []
                hf_raw = []
                for h in hist_sc:
                    tr_h, _, feat_h, _ = pred_cache[h]
                    tr_sub = tr_h[tr_h['n_boxes'] >= min_len_keep].reset_index(drop=True)
                    hist_raw.append(tr_sub)
                    hf_raw.append(feat_h)

                gms = P.fit_nodes(hist_raw)
                hn = [nodes.label(gms, h) for h in hist_raw]
                hc = [h[h['cam'].isin(cams)].reset_index(drop=True) for h in hn]
                tr_e_sub = tr_e[tr_e['n_boxes'] >= min_len_keep].reset_index(drop=True)
                t = nodes.label(gms, tr_e_sub)
                t = t[t['cam'].isin(cams)].reset_index(drop=True)

                if use_reg_s:
                    pred_neg_pool = np.concatenate([same_cam_neg_cosines(h_df, f_df, cams, 0) for h_df, f_df in zip(hist_raw, hf_raw)])
                else:
                    pred_neg_pool = gt_neg_pool

                fz = P.frozen(m4, cs)

                for sn, st in m4['em_settings'].items():
                    r_flag, o_flag = st['reentry'], st['overlap']
                    A = assoc.scores(t, None, cams, FPS, feat_e, 1.0, reentry=r_flag, overlap=o_flag)[1]
                    e_m4 = m4['em'][cs][sn]
                    ms_a01_fz = fz[(sn, 'a01')][1]
                    ms_em_fz = fz[(sn, 'em_bonus')][1]
                    ms_ga_fz = fz[(sn, 'em_gatea')][1]
                    ms_ob_fz = fz[(sn, 'oracle_bonus')][1]

                    if use_reg_s:
                        s0_eff = quantile_transfer(e_m4['s0'], gt_neg_pool, pred_neg_pool, lo_floor=e_m4['s0'], hi_cap=0.95)
                        ms_a01 = quantile_transfer(ms_a01_fz, gt_neg_pool, pred_neg_pool, lo_floor=ms_a01_fz, hi_cap=0.95)
                        ms_em = min(0.99, ms_a01 + (ms_em_fz - ms_a01_fz))
                        ms_ga = quantile_transfer(ms_ga_fz, gt_neg_pool, pred_neg_pool, lo_floor=ms_ga_fz, hi_cap=0.95)
                        ms_ob = min(0.99, ms_a01 + (ms_ob_fz - ms_a01_fz))
                    else:
                        s0_eff, ms_a01, ms_em, ms_ga, ms_ob = e_m4['s0'], ms_a01_fz, ms_em_fz, ms_ga_fz, ms_ob_fz

                    ec = {**m3, **st, **m4_em.options(e_m4)}
                    tp_em = m4_em.fit([h.assign(gid=-1) for h in hc], hf_raw, cams, ec, s0_eff, s0_eff, e_m4['n_iter'], e_m4['lam'])[-1][0]
                    tp_or = assoc.fit(m2_reference_topology.topo(hc, cams, nodes=True, self_loops=r_flag, overlap=o_flag)['pairs'], {**m3, **st})

                    arm_scores = {
                        'a01': (A, ms_a01, 0),
                        'em_bonus': (m4_ablate.bonus(A, assoc.gate(tp_em, t, FPS, w), e_m4['lam']), ms_em, len(tp_em)),
                        'em_gatea': (assoc.scores(t, tp_em, cams, FPS, feat_e, fz[(sn, 'em_gatea')][0], w)[1], ms_ga, len(tp_em)),
                        'oracle_bonus': (m4_ablate.bonus(A, assoc.gate(tp_or, t, FPS, w), fz[(sn, 'oracle_bonus')][0]), ms_ob, len(tp_or)),
                    }
                    rows.append({
                        'split': split, 'scene': ev_sc, 'camera_set': cs, 'setting': sn, 'regime': reg,
                        'row': 'a00', 'thresh_used': -1.0, 's0_eff': s0_eff, 'n_edges': 0,
                        'n_tr_eval': len(t), 'idf1': idf_a00, 'handoff_f1': hf_a00,
                    })
                    for rname, (S_mat, thr_u, ned) in arm_scores.items():
                        ids = assoc.link(t, S_mat, thr_u)
                        # Filtered short tracklets retain their own unique singleton tracklet_id via own.where(...)!
                        pid = own.where(~tr_e['tracklet_id'].isin(ids.index).values).fillna(ids.astype(str))
                        idf_v, hf_v = _score_pid(pid)
                        rows.append({
                            'split': split, 'scene': ev_sc, 'camera_set': cs, 'setting': sn, 'regime': reg,
                            'row': rname, 'thresh_used': round(thr_u, 4), 's0_eff': round(s0_eff, 4),
                            'n_edges': ned, 'n_tr_eval': len(t), 'idf1': idf_v, 'handoff_f1': hf_v,
                        })
        print(f'  bridge {split} {ev_sc} done', flush=True)

    df = pd.DataFrame(rows)
    # Parity check against reports/m4_pred_rows_m4-pred-v1.csv on F_frozen
    ref_pr = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_pred_rows_m4-pred-v1.csv'))
    ref_f = ref_pr[(ref_pr['front'] == 'pred') & (ref_pr['rule'] == 'F') & (ref_pr['row'].isin(['a01', 'em_bonus', 'em_gatea', 'oracle_bonus']))]
    our_f = df[df['regime'] == 'F_frozen']
    p_our = our_f[our_f['split'] == 'tune'].groupby(['camera_set', 'setting', 'row'], as_index=False)['idf1'].mean()
    m = p_our.merge(ref_f[['camera_set', 'setting', 'row', 'idf1_tune']], on=['camera_set', 'setting', 'row'])
    max_d = float((m['idf1'] - m['idf1_tune']).abs().max())
    print(f'  F_frozen parity vs m4_pred_rows_m4-pred-v1.csv ({len(m)}/16 cells): max |d_idf1_tune|={max_d:.2e}')
    assert len(m) == 16 and max_d < 1e-9
    return df


def selftest():
    # 1. Quantile transfer clamping & monotonicity
    ref = np.linspace(0.5, 0.9, 101)
    tgt = np.linspace(0.6, 0.96, 101)
    t_out = quantile_transfer(0.80, ref, tgt, lo_floor=0.80, hi_cap=0.95)
    assert 0.80 <= t_out <= 0.95 and abs(t_out - 0.87) < 0.01

    # 2. Synthetic border distance check
    bx = pd.DataFrame({'tracklet_id': ['t1', 't1', 't2', 't2'], 'frame': [1, 5, 1, 5],
                       'x': [2., 500., 10., 1890.], 'y': [100., 500., 100., 100.], 'w': [50., 50., 20., 25.], 'h': [100., 100., 80., 80.]})
    tr_s = pd.DataFrame({'tracklet_id': ['t1', 't2']})
    sd, ed = border_min_dist(tr_s, bx)
    assert np.allclose(sd, [2., 10.]) and np.allclose(ed, [480., 5.])
    print('selftest ok')


def main():
    os.makedirs(R1_DIR, exist_ok=True)
    sp = P.y('splits.yaml')
    m3 = P.y('m3_oracle.yaml')
    m4 = P.y('m4.yaml')

    print('[1/3] Running 3-channel predicted-front failure diagnosis (tune + s01)...', flush=True)
    df_ch = diagnose_channels(sp, m4)
    p_ch = os.path.join(R1_DIR, 'appb_error_channels.csv')
    df_ch.to_csv(p_ch, index=False)
    print(f'wrote {p_ch} ({len(df_ch)} rows)', flush=True)

    print('[2/3] Running 4 zero-label regimes on predicted front (tune + s01)...', flush=True)
    df_br = run_regimes_bridge(sp, m3, m4)
    p_br = os.path.join(R1_DIR, 'appb_regimes_bridge.csv')
    df_br.to_csv(p_br, index=False)
    print(f'wrote {p_br} ({len(df_br)} rows)', flush=True)

    print('[3/3] Writing appb_diagnosis_summary.md...', flush=True)
    pz = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_predz_effects_m4-predz-v1.csv'))
    lines = [
        f'# Appendix B Predicted Tracklet (`YOLO11l + ByteTrack`) Diagnosis & Zero-Label Bridge (`{dt.datetime.now():%Y-%m-%d %H:%M}`)',
        '',
        '> Scope: Strictly `tune` (`s10, s11, s13, s16, s18, s20`) + `dev` (`s01`); zero `test` scenes (`s14/s17/s19`) read.',
        '',
        '## 1. Three-Channel Failure Mechanisms (`tune` 6-scene means)',
    ]
    t_ch = df_ch[df_ch['split'] == 'tune'].groupby('camera_set').mean(numeric_only=True)
    for cs, r in t_ch.iterrows():
        lines.append(
            f'- `{cs}`: pure_1.0={r.pred_frac_pure_100:.3f}, mixed=[0.5,1)={r.pred_frac_mixed_maj:.3f}, unmapped={r.pred_frac_unmapped:.3f} | '
            f'pos_cos GT={r.gt_pos_cos_mean:.4f} vs pred_pure={r.pred_pure_pos_cos_mean:.4f} vs pred_mixed={r.pred_mixed_pos_cos_mean:.4f} | '
            f'midframe_breaks_gt30px GT={r.gt_midframe_both_gt30px_share:.3f} vs pred={r.pred_midframe_both_gt30px_share:.3f} | '
            f'short_lt46_share={r.pred_short_lt46_share:.3f} (unmapped={r.pred_short_lt46_unmapped_rate:.3f} vs ge46={r.pred_ge46_unmapped_rate:.3f})'
        )
    lines += ['', '## 2. Why `oracle` `D=pred` Hurts (`m4_predz_effects_m4-predz-v1.csv`, rule `F`)']
    for _, r in pz[(pz['rule'] == 'F') & (pz['row'].isin(['em_bonus', 'oracle_bonus'])) & (pz['effect'].isin(['Z|D=p', 'D|Z=p', 'total']))].iterrows():
        lines.append(f"- `{r['camera_set']} {r['setting']} {r['row']} {r['effect']}`: `diff_tune={r['diff_tune']:+.4f}` (`{r['class']}`)")
    lines += ['', '## 3. Automated Zero-Label Regime Bridge (`tune` means, identical scored box denominators)']
    piv = df_br[df_br['split'] == 'tune'].pivot_table(index=['camera_set', 'setting', 'regime'], columns='row', values='idf1')
    for (cs, sn, reg), r in piv.iterrows():
        lines.append(
            f'- `{cs} {sn} {reg}`: `a00={r.a00:.4f}`, `a01={r.a01:.4f}`, `em={r.em_bonus:.4f}`, `gatea={r.em_gatea:.4f}`, `oracle={r.oracle_bonus:.4f}` | '
            f'`em-a01={r.em_bonus - r.a01:+.4f}`, `em-gatea={r.em_bonus - r.em_gatea:+.4f}`, `em-a00={r.em_bonus - r.a00:+.4f}`'
        )
    out_md = os.path.join(R1_DIR, 'appb_diagnosis_summary.md')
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
