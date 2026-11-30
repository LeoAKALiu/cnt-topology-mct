"""WP2b Site Dataset Extensions, Controls, Horizon/Tau-CI, & Consolidated Blinded HTML Deck (R1, R3, R4, R9, R10, R11).

Generates under D:\\cnt-exp\\reports\\r1\\:
  1. r1_site_raw_vs_cleaned_baseline.csv  (R3: raw unedited Stage-1 vs Stage-2 cleaned vs Post-Stage-3 pruned + cleaning hours)
  2. r1_site_self_iso_and_puregate.csv    (R4, R10, R11: em_full_iso, em_plain_in_full, em_puregate, a01_win180, em_bonus_matched_full)
  3. r1_site_horizon_and_tau_ci.csv       (R11: 60/120/180/240/300s horizon sweep + B=5000 tracklet-cluster tau CI + unaligned clock gaps)
  4. r1_id_free_heuristic.csv             (R4: ID-free observable selection heuristic evaluation across 3 sites)
  5. r1_supplement_blind_key.json         (Blinded key + HT weights + deck_hash for review_r1_supplement.html)
  6. wp2b_site_summary.md                 (Consolidated WP2b summary report)
And under D:\\cnt-exp\\data\\site_dataset_v1\\:
  - review_r1_supplement.html             (Single consolidated blinded deck: Tab 1 pairs + Tab 2 120-crop de-id audit)

Usage:
    $env:PYTHONIOENCODING='utf-8'; $env:PYTHONPATH='D:\\cnt-exp\\src;D:\\cnt-exp\\scripts'
    python -P D:\\cnt-exp\\scripts\\site_dataset\\r1_site_extensions.py --selftest
    python -P D:\\cnt-exp\\scripts\\site_dataset\\r1_site_extensions.py
    python -P D:\\cnt-exp\\scripts\\site_dataset\\r1_site_extensions.py --ingest-r1 <verified_r1_supplement.json>
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import re
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = r'D:\cnt-exp'
SRC_DIR = os.path.join(ROOT, 'src')
SCRIPTS_DIR = os.path.join(ROOT, 'scripts')
R1_DIR = os.path.join(ROOT, 'reports', 'r1')
for p in (SRC_DIR, SCRIPTS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from cnt import assoc, nodes  # noqa: E402
from site_dataset import DATASET_V1_DIR, FEATURES_V1_DIR, FMT, REPORTS_V1_DIR, WINDOWS  # noqa: E402
from site_dataset import stage3_site_study as s3  # noqa: E402
from site_dataset.deidentify_faces import OPEN_DEID_DIR, SITE_WINDOW_MAP  # noqa: E402
from site_dataset.deidentify_fullhead import OPEN_DEID_5PT_BACKUP_DIR  # noqa: E402

SEED = 20261128
WID_TO_SC = dict(SITE_WINDOW_MAP)


def assoc_fit_self_isolated(pairs, cfg):
    """M-step normalization isolating cross-camera edges from same-camera self-edge denominator."""
    out_self, out_cross = {}, {}
    for p in pairs:
        c_src = p['src'].split('#')[0]
        c_dst = p['dst'].split('#')[0]
        if c_src == c_dst:
            out_self[p['src']] = out_self.get(p['src'], 0) + p['n']
        else:
            out_cross[p['src']] = out_cross.get(p['src'], 0) + p['n']

    ss = cfg.get('signed_share', 0.0)
    ms = cfg.get('min_trans_signed', cfg['min_trans'])
    res = {}
    for p in pairs:
        c_src = p['src'].split('#')[0]
        c_dst = p['dst'].split('#')[0]
        denom = out_self.get(p['src'], 0) if c_src == c_dst else out_cross.get(p['src'], 0)
        if denom <= 0:
            continue
        p_e = p['n'] / denom
        is_sig = (np.asarray(p['dt_s'], dtype=float) <= 0).mean() > ss
        req_n = ms if is_sig else cfg['min_trans']
        if p['n'] >= req_n and p_e >= cfg['p_min']:
            res[(p['src'], p['dst'])] = assoc.Edge(p['dt_s'], cfg['k'], p_e, ss)
    return res


def em_fit_self_isolated(hists, feats, cams, cfg, s0, s_e, n_iter, fps, lam=None, e0_max_gap_s=None, e0_min_gap_s=None):
    """Exact port of em_fit_at_fps using assoc_fit_self_isolated in the M-step."""
    r, o = cfg.get('reentry', False), cfg.get('overlap', False)
    hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hists]
    o0 = o and cfg.get('e0_overlap', True)
    ids = []
    for h, f in zip(hc, feats):
        t0, A0 = assoc.scores(h, None, cams, fps, feat=f, alpha=1.0, reentry=r, overlap=o0)
        A0 = s3._apply_gap_window(t0, A0, fps, max_gap_s=e0_max_gap_s, min_gap_s=e0_min_gap_s)
        ids.append(assoc.link(t0, A0, s0))
    out = []
    for it in range(n_iter + 1):
        hp = [h.assign(gid=h.tracklet_id.map(i).to_numpy()) for h, i in zip(hc, ids)]
        tp = assoc_fit_self_isolated(s3.topo_at_fps(hp, cams, fps, nodes=True, self_loops=r, overlap=o)['pairs'], cfg)
        out.append((tp, ids))
        if it < n_iter:
            ids = [assoc.link(*s3.em_scores_at_fps(h, tp, cams, f, cfg, fps, lam), s_e) for h, f in zip(hc, feats)]
    return out


def load_site_raw_stage1(site, data_root=DATASET_V1_DIR, feat_root=FEATURES_V1_DIR, reports_dir=REPORTS_V1_DIR):
    """Load pre-Stage-2 raw tracklets/features (raw_backup where edited, fallback stage2_clean_backup)."""
    roster = [r for r in csv.DictReader(open(os.path.join(reports_dir, 'roster_v2_confirmed.csv'), encoding='utf-8-sig'))
              if r['status'] == 'active' and r['site'] == site]
    win = [w for w in WINDOWS if w['site'] == site][0]
    wid = win['window_id']

    tr_parts, F_parts = [], []
    cam_labels = {}
    for r in sorted(roster, key=lambda x: x['camera']):
        cam = r['camera']
        cam_labels[cam] = r['cam_label_cn']
        t_base = os.path.join(data_root, wid, 'tracklets')
        f_base = os.path.join(feat_root, wid)

        rb_tr = os.path.join(t_base, 'raw_backup', f'tracklets_{cam}.csv')
        s2_tr = os.path.join(t_base, 'stage2_clean_backup', f'tracklets_{cam}.csv')
        tr_p = rb_tr if os.path.isfile(rb_tr) else s2_tr

        rb_npy = os.path.join(f_base, 'raw_backup', f'osnet_ain_x1_0_msmt17_{cam}.npy')
        rb_ids = os.path.join(f_base, 'raw_backup', f'osnet_ain_x1_0_msmt17_{cam}_ids.txt')
        s2_npy = os.path.join(f_base, 'stage2_clean_backup', f'osnet_ain_x1_0_msmt17_{cam}.npy')
        s2_ids = os.path.join(f_base, 'stage2_clean_backup', f'osnet_ain_x1_0_msmt17_{cam}_ids.txt')
        npy_p, ids_p = (rb_npy, rb_ids) if os.path.isfile(rb_npy) else (s2_npy, s2_ids)

        done_p = os.path.join(t_base, f'done_{cam}.json')
        done = json.load(open(done_p, encoding='utf-8'))
        img_w, img_h = float(done.get('img_w') or 1920), float(done.get('img_h') or 1080)

        tr_c = pd.read_csv(tr_p)
        F_c = np.load(npy_p)
        ids_c = open(ids_p, encoding='utf-8').read().split()
        f_map = {tid: F_c[i] for i, tid in enumerate(ids_c)}

        kept = tr_c[tr_c['keep'].astype(bool)].copy()
        if len(kept) == 0:
            continue
        # Only tracklets with finite embedding
        valid_mask = [tid in f_map and np.isfinite(f_map[tid]).all() for tid in kept['tracklet_id']]
        kept = kept[valid_mask].copy()
        if len(kept) == 0:
            continue
        F_k = np.stack([f_map[tid] for tid in kept['tracklet_id']]).astype(np.float32)

        kept['f_start'] = kept['g_start'].astype(int)
        kept['f_end'] = kept['g_end'].astype(int)
        kept['entry_xn'] = kept['entry_fx'].astype(float) / img_w
        kept['entry_yn'] = kept['entry_fy'].astype(float) / img_h
        kept['exit_xn'] = kept['exit_fx'].astype(float) / img_w
        kept['exit_yn'] = kept['exit_fy'].astype(float) / img_h
        kept['gid'] = -1
        tr_parts.append(kept.reset_index(drop=True))
        F_parts.append(F_k)

    tr_df = pd.concat(tr_parts, ignore_index=True)
    feat_df = pd.DataFrame(np.vstack(F_parts).astype(np.float32), index=tr_df['tracklet_id'])
    dur_min = (dt.datetime.strptime(win['win_end'], FMT) - dt.datetime.strptime(win['win_start'], FMT)).total_seconds() / 60.0
    meta = {
        'site': site, 'window_id': wid, 'cameras': sorted(r['camera'] for r in roster),
        'cam_labels': cam_labels, 'duration_min': round(dur_min, 4), 'n_tracks': int(len(tr_df)),
    }
    return tr_df, feat_df, meta


def find_threshold_for_target_links(t_lbl, S_m, cams, target_k):
    """Find threshold thr minimizing (|len(links(thr)) - target_k|, len < target_k, -thr) over positive entries of S_m."""
    own = pd.Series(t_lbl['tracklet_id'].to_numpy(), index=t_lbl['tracklet_id'])

    def _eval_thr(thr_val):
        ids = assoc.link(t_lbl, S_m, float(thr_val))
        pid = own.where(~t_lbl['tracklet_id'].isin(ids.index).to_numpy()).fillna(ids.astype(str))
        links_s = set(s3.extract_handoff_links_from_pid(t_lbl, pid, cams))
        return links_s, pid

    if target_k <= 0:
        hi_v = float(np.max(S_m)) + 0.01 if np.any(S_m > 0) else 0.99
        hi_v = min(0.9999, max(0.5, hi_v))
        ls0, pid0 = _eval_thr(hi_v)
        return round(hi_v, 6), ls0, pid0

    pos_vals = np.unique(S_m[S_m > 0])
    if len(pos_vals) == 0:
        ls0, pid0 = _eval_thr(0.95)
        return 0.95, ls0, pid0
    hi_vals = pos_vals[pos_vals >= 0.40]
    cand_vals = hi_vals if len(hi_vals) >= 10 else pos_vals

    # Coarse binary search on increasing threshold (non-increasing link count)
    lo_i, hi_i = 0, len(cand_vals) - 1
    eval_cache = {}

    def _get(idx):
        if idx not in eval_cache:
            eval_cache[idx] = _eval_thr(cand_vals[idx])
        return eval_cache[idx]

    while hi_i - lo_i > 8:
        mid = (lo_i + hi_i) // 2
        n_mid = len(_get(mid)[0])
        if n_mid >= target_k:
            lo_i = mid
        else:
            hi_i = mid

    # Fine scan +-40 unique score values around bracket for global match quality
    scan_lo = max(0, lo_i - 40)
    scan_hi = min(len(cand_vals), hi_i + 41)
    best_obj = None
    best_res = None
    for idx in range(scan_lo, scan_hi):
        ls, pid = _get(idx)
        nl = len(ls)
        obj = (abs(nl - target_k), 1 if nl < target_k else 0, -float(cand_vals[idx]))
        if best_obj is None or obj < best_obj:
            best_obj = obj
            best_res = (round(float(cand_vals[idx]), 6), ls, pid)
    return best_res


def _load_combined_verdicts_by_site():
    """Load Stage-2 baseline verdicts + Stage-3 verified disagreement verdicts per site."""
    blind_key = json.load(open(os.path.join(REPORTS_V1_DIR, 'stage3_disagreement_blind_key_v1.json'), encoding='utf-8'))
    ver_s3 = json.load(open(os.path.join(DATASET_V1_DIR, 'verified_stage3_disagreements.json'), encoding='utf-8'))
    s3_vmap = {p['disagree_id']: p['verdict'].strip().lower() for p in ver_s3['pairs']}
    comb = {}
    for site in s3.SITES_ORDER:
        bk_vp = os.path.join(DATASET_V1_DIR, f'verified_transitions_{site}.stage2_backup.json')
        vdata = json.load(open(bk_vp, encoding='utf-8'))
        vm = {
            tuple(sorted((p['tracklet_a'], p['tracklet_b']))): p['verdict'].strip().lower()
            for p in vdata['pairs'] if (p.get('verdict') or '').strip().lower() in ('same', 'diff', 'unsure')
        }
        for r in blind_key['records']:
            if r['site'] == site and s3_vmap.get(r['disagree_id']) in ('same', 'diff', 'unsure'):
                vm[tuple(r['canonical_pair'])] = s3_vmap[r['disagree_id']]
        comb[site] = vm
    return comb


def run_raw_vs_cleaned_and_iso_extensions(m4, m3, neg_mtmmc, emp_by_site, v_by_site):
    """Compute:
      1) r1_site_raw_vs_cleaned_baseline.csv (raw Stage-1 vs Stage-2 clean vs Stage-3 post-clean)
      2) r1_site_self_iso_and_puregate.csv (em_full_iso, em_plain_in_full, em_puregate, em_bonus_matched_full, a01_win180_full)
      3) r1_id_free_heuristic.csv
    Also return arm links for blind deck construction.
    """
    raw_rows = []
    ext_rows = []
    heur_rows = []
    postclean_triad_links = {}
    new_arm_links_s2 = {}
    new_arm_links_pc = {}
    tr_pc_all = {}
    feat_pc_all = {}
    regs_pc_all = {}
    meta_pc_all = {}

    for site in s3.SITES_ORDER:
        tr_raw, feat_raw, meta_raw = load_site_raw_stage1(site)
        tr_s2, feat_s2, meta_s2 = s3.load_site_unlabeled(
            site, tracklet_subdir='stage2_clean_backup', feat_subdir='stage2_clean_backup', strict_expected_counts=True
        )
        tr_pc, feat_pc, meta_pc = s3.load_site_unlabeled(site, strict_expected_counts=False)
        tr_pc_all[site], feat_pc_all[site], meta_pc_all[site] = tr_pc, feat_pc, meta_pc

        # Edit counts Stage-2 & Stage-3
        bk_vp = os.path.join(DATASET_V1_DIR, f'verified_transitions_{site}.stage2_backup.json')
        s2_ed = json.load(open(bk_vp, encoding='utf-8')).get('tracklet_edits') or {}
        m_p = os.path.join(REPORTS_V1_DIR, f'stage3_merged_edits_{site}.json')
        m_ed = json.load(open(m_p, encoding='utf-8')).get('tracklet_edits') if os.path.isfile(m_p) else {}
        n_s2_edited = sum(1 for e in s2_ed.values() if e.get('dropped') or (e.get('deleted_crops') or []) or (e.get('split_before') or []))
        n_s2_dropped = sum(1 for e in s2_ed.values() if e.get('dropped') or e.get('kept_count') == 0)

        # 1) Raw vs Stage-2 clean vs Post-Stage-3 clean under Regime S
        for clean_stage, tr_x, feat_x, meta_x in (
            ('stage1_raw_unedited', tr_raw, feat_raw, meta_raw),
            ('stage2_cleaned', tr_s2, feat_s2, meta_s2),
            ('stage3_postclean', tr_pc, feat_pc, meta_pc),
        ):
            neg_x = s3.same_cam_neg_cosines(tr_x, feat_x, overlap_s=2.0)
            reg_s = s3.build_site_regime_configs(m4, m3, neg_mtmmc, neg_x, meta_x['duration_min'])['S']
            tb = s3.infer_topologies(tr_x, feat_x, meta_x['cameras'], reg_s, fps=s3.SITE_FPS)
            arms = s3.associate_arms(
                tr_x, feat_x, meta_x['cameras'], tb['gms'], tb, reg_s, fps=s3.SITE_FPS,
                arms_subset={'a01_full', 'em_bonus_full', 'em_gatea_full', 'a01_win180_full'},
            )
            if clean_stage == 'stage3_postclean':
                postclean_triad_links[site] = {a: set(arms[a]['links']) for a in s3.TRIAD_ARMS}
                regs_pc_all[site] = reg_s

            for mname in ('em_full', 'em_plain', 'cho', 'chow', 'lin_all'):
                sc_t = s3.score_topology_vs_empirical(mname, tb['topos'][mname], emp_by_site[site], meta_x['cameras'])
                raw_rows.append({
                    'site': site, 'clean_stage': clean_stage, 'n_tracks': len(tr_x),
                    'n_stage2_edited_tracks': n_s2_edited, 'n_stage2_dropped_tracks': n_s2_dropped,
                    'n_neg_pairs': reg_s['calibration_diag']['n_neg_pairs'],
                    'tau_085': reg_s['calibration_diag']['tau_site_085'],
                    'method': mname, 'undir_tp': sc_t['undir_tp'], 'undir_fp': sc_t['undir_fp'],
                    'undir_fn': sc_t['undir_fn'], 'undir_f1': sc_t['undir_f1'], 'specificity': sc_t['specificity'],
                    'n_self_edges': sc_t['n_self_edges'], 'n_zone_links': sc_t['n_zone_links'],
                    'a01_full_links': len(arms['a01_full']['links']),
                    'em_bonus_full_links': len(arms['em_bonus_full']['links']),
                    'em_gatea_full_links': len(arms['em_gatea_full']['links']),
                })

        # 2) Self-edge normalization isolation, plain-in-full, pure gate alpha=1.0, matched threshold on Stage-2 & Post-clean
        for base_stage, tr_x, feat_x, meta_x in (('stage2_cleaned', tr_s2, feat_s2, meta_s2), ('stage3_postclean', tr_pc, feat_pc, meta_pc)):
            neg_x = s3.same_cam_neg_cosines(tr_x, feat_x, overlap_s=2.0)
            reg_s = s3.build_site_regime_configs(m4, m3, neg_mtmmc, neg_x, meta_x['duration_min'])['S']
            tb = s3.infer_topologies(tr_x, feat_x, meta_x['cameras'], reg_s, fps=s3.SITE_FPS)
            ec_full = reg_s['em']['full']
            ec_plain = reg_s['em']['plain']
            hc = [nodes.label(tb['gms'], tr_x)]

            tp_iso, _ = em_fit_self_isolated(
                hc, [feat_x], meta_x['cameras'], ec_full, ec_full['s0'], ec_full['s0'], ec_full['n_iter'], s3.SITE_FPS,
                lam=ec_full['lam'], e0_max_gap_s=ec_full.get('e0_max_gap_s'), e0_min_gap_s=ec_full.get('e0_min_gap_s'),
            )[-1]
            dir_iso = sorted({(a.split('#')[0], b.split('#')[0]) for a, b in tp_iso if a.split('#')[0] != b.split('#')[0]})
            topo_iso_info = {
                'dir_links': dir_iso, 'zones': tp_iso, 'n_zone_links': len(tp_iso),
                'n_self_edges': sum(1 for a, b in tp_iso if a.split('#')[0] == b.split('#')[0]),
                'n_signed_edges': sum(1 for e in tp_iso.values() if e.signed),
                'cam_windows': s3._collapse_cam_windows('em_full_iso', tp_iso),
                'tw': (ec_full['w_p'], ec_full['w_t']),
            }
            sc_std = s3.score_topology_vs_empirical('em_full', tb['topos']['em_full'], emp_by_site[site], meta_x['cameras'])
            sc_iso = s3.score_topology_vs_empirical('em_full_iso', topo_iso_info, emp_by_site[site], meta_x['cameras'])
            sc_pln = s3.score_topology_vs_empirical('em_plain', tb['topos']['em_plain'], emp_by_site[site], meta_x['cameras'])

            t_lbl = nodes.label(tb['gms'], tr_x).reset_index(drop=True)
            A_full = assoc.scores(t_lbl, None, meta_x['cameras'], s3.SITE_FPS, feat_x, 1.0, reentry=True, overlap=True)[1]
            t85 = reg_s['calibration_diag']['tau_site_085']
            S_bonus_std = s3.bonus_score(A_full, assoc.gate(tb['topos']['em_full']['zones'], t_lbl, s3.SITE_FPS, (ec_full['w_p'], ec_full['w_t'])), ec_full['lam'])
            S_gatea_std = assoc.scores(t_lbl, tb['topos']['em_full']['zones'], meta_x['cameras'], s3.SITE_FPS, feat_x, float(reg_s['controls']['em_gatea_full']['alpha']), (ec_full['w_p'], ec_full['w_t']))[1]
            S_bonus_iso = s3.bonus_score(A_full, assoc.gate(tp_iso, t_lbl, s3.SITE_FPS, (ec_full['w_p'], ec_full['w_t'])), ec_full['lam'])
            S_gatea_iso = assoc.scores(t_lbl, tp_iso, meta_x['cameras'], s3.SITE_FPS, feat_x, float(reg_s['controls']['em_gatea_full']['alpha']), (ec_full['w_p'], ec_full['w_t']))[1]
            arm_defs = {
                'a01_full': (A_full, reg_s['controls']['a01_full']['min_score'], '', sc_std),
                'a01_win180_full': (s3._apply_gap_window(t_lbl, A_full, s3.SITE_FPS, max_gap_s=180.0, min_gap_s=-15.0),
                                    reg_s['controls']['a01_win180_full']['min_score'], '', sc_std),
                'em_bonus_full': (S_bonus_std, reg_s['min_score']['em_full'], ec_full['lam'], sc_std),
                'em_bonus_matched_full': (S_bonus_std, t85, ec_full['lam'], sc_std),
                'em_gatea_full': (S_gatea_std, float(reg_s['controls']['em_gatea_full']['min_score']), float(reg_s['controls']['em_gatea_full']['alpha']), sc_std),
                'em_puregate_full': (assoc.scores(t_lbl, tb['topos']['em_full']['zones'], meta_x['cameras'], s3.SITE_FPS, feat_x, 1.0, (ec_full['w_p'], ec_full['w_t']))[1],
                                     t85, 1.0, sc_std),
                'em_bonus_full_iso': (S_bonus_iso, reg_s['min_score']['em_full'], ec_full['lam'], sc_iso),
                'em_gatea_full_iso': (S_gatea_iso, float(reg_s['controls']['em_gatea_full']['min_score']), float(reg_s['controls']['em_gatea_full']['alpha']), sc_iso),
                'em_puregate_iso_full': (assoc.scores(t_lbl, tp_iso, meta_x['cameras'], s3.SITE_FPS, feat_x, 1.0, (ec_full['w_p'], ec_full['w_t']))[1],
                                         t85, 1.0, sc_iso),
                'em_bonus_plain_in_full': (s3.bonus_score(A_full, assoc.gate(tb['topos']['em_plain']['zones'], t_lbl, s3.SITE_FPS, (ec_plain['w_p'], ec_plain['w_t'])), ec_full['lam']),
                                           reg_s['min_score']['em_full'], ec_full['lam'], sc_pln),
                'em_gatea_plain_in_full': (assoc.scores(t_lbl, tb['topos']['em_plain']['zones'], meta_x['cameras'], s3.SITE_FPS, feat_x, float(reg_s['controls']['em_gatea_full']['alpha']), (ec_plain['w_p'], ec_plain['w_t']))[1],
                                           float(reg_s['controls']['em_gatea_full']['min_score']), float(reg_s['controls']['em_gatea_full']['alpha']), sc_pln),
            }

            arm_links_map = {}
            arm_rows_cache = {}
            for aname, (S_m, thr, hp, sc_top) in arm_defs.items():
                ids = assoc.link(t_lbl, S_m, thr)
                pid = pd.Series(t_lbl['tracklet_id'].to_numpy(), index=t_lbl['tracklet_id']).where(~t_lbl['tracklet_id'].isin(ids.index).to_numpy()).fillna(ids.astype(str))
                links_s = set(s3.extract_handoff_links_from_pid(t_lbl, pid, meta_x['cameras']))
                arm_links_map[aname] = links_s
                arm_rows_cache[aname] = (thr, hp, sc_top, pid, links_s)

            # Exact K-matched operating points (Delta-5: matching link counts between add and gate)
            k_defs = [
                ('em_bonus_k_gate_full', S_bonus_std, len(arm_links_map['em_gatea_full']), ec_full['lam'], sc_std),
                ('em_gatea_k_add_full', S_gatea_std, len(arm_links_map['em_bonus_full']), float(reg_s['controls']['em_gatea_full']['alpha']), sc_std),
                ('em_bonus_iso_k_gateiso_full', S_bonus_iso, len(arm_links_map['em_gatea_full_iso']), ec_full['lam'], sc_iso),
            ]
            for kaname, S_k, tgt_k, khp, ksc in k_defs:
                kthr, klinks, kpid = find_threshold_for_target_links(t_lbl, S_k, meta_x['cameras'], tgt_k)
                arm_links_map[kaname] = klinks
                arm_rows_cache[kaname] = (kthr, khp, ksc, kpid, klinks)

            for aname, (thr, hp, sc_top, pid, links_s) in arm_rows_cache.items():
                vm = v_by_site[site]
                k_same = sum(1 for k in links_s if vm.get(k) == 'same')
                k_diff = sum(1 for k in links_s if vm.get(k) == 'diff')
                k_unk = sum(1 for k in links_s if vm.get(k) not in ('same', 'diff'))
                ext_rows.append({
                    'site': site, 'stage': base_stage, 'arm': aname, 'hp_alpha_or_lam': hp, 'min_score': round(thr, 6),
                    'topo_undir_tp': sc_top['undir_tp'], 'topo_undir_fp': sc_top['undir_fp'],
                    'topo_undir_f1': sc_top['undir_f1'], 'topo_rec2_recall': sc_top['rec2_recall'],
                    'topo_spec': sc_top['specificity'], 'n_zone_links': sc_top['n_zone_links'],
                    'n_self_edges': sc_top['n_self_edges'], 'n_pred_clusters': int(pid.nunique()),
                    'n_pred_handoff_links': len(links_s), 'known_same_tp': k_same, 'known_diff_fp': k_diff, 'unseen_or_unsure': k_unk,
                })

            if base_stage == 'stage2_cleaned':
                new_arm_links_s2[site] = arm_links_map
                # ID-Free Observable Selection Heuristic (evaluated cleanly on Stage-2 baseline + combined verdicts)
                n_e = max(1, sc_std['n_zone_links'])
                self_share = sc_std['n_self_edges'] / n_e
                n_cross_std = len(tb['topos']['em_full']['dir_links'])
                n_cross_iso = len(dir_iso)
                # Rule: if self_edge_share >= 0.75 or n_cross_std < 2, avoid unisolated em_full -> pick em_bonus_full_iso (if n_cross_iso >= 1 else a01_full fallback)
                selected_add = 'em_bonus_full_iso' if (self_share >= 0.75 or n_cross_std < 2) and n_cross_iso >= 1 else ('a01_full' if (self_share >= 0.75 or n_cross_std < 2) else 'em_bonus_full')
                selected_gate = 'em_gatea_full_iso' if (self_share >= 0.75 or n_cross_std < 2) and n_cross_iso >= 1 else ('a01_full' if (self_share >= 0.75 or n_cross_std < 2) else 'em_gatea_full')
                heur_rows.append({
                    'site': site, 'n_edges_em_full': sc_std['n_zone_links'], 'n_self_edges_em_full': sc_std['n_self_edges'],
                    'self_edge_share': round(self_share, 4), 'n_cross_cam_links_std': n_cross_std,
                    'n_cross_cam_links_iso': n_cross_iso, 'triggered_self_dilution_guard': bool(self_share >= 0.75 or n_cross_std < 2),
                    'selected_add_arm': selected_add, 'selected_gate_arm': selected_gate,
                    'selected_add_links': len(arm_links_map[selected_add]),
                    'selected_add_known_tp': sum(1 for k in arm_links_map[selected_add] if v_by_site[site].get(k) == 'same'),
                    'selected_add_known_fp': sum(1 for k in arm_links_map[selected_add] if v_by_site[site].get(k) == 'diff'),
                    'std_add_known_tp': sum(1 for k in arm_links_map['em_bonus_full'] if v_by_site[site].get(k) == 'same'),
                    'std_add_known_fp': sum(1 for k in arm_links_map['em_bonus_full'] if v_by_site[site].get(k) == 'diff'),
                    'a01_known_tp': sum(1 for k in arm_links_map['a01_full'] if v_by_site[site].get(k) == 'same'),
                    'a01_known_fp': sum(1 for k in arm_links_map['a01_full'] if v_by_site[site].get(k) == 'diff'),
                })
            else:
                new_arm_links_pc[site] = arm_links_map

    return (
        pd.DataFrame(raw_rows), pd.DataFrame(ext_rows), pd.DataFrame(heur_rows),
        postclean_triad_links, new_arm_links_s2, new_arm_links_pc, tr_pc_all, feat_pc_all, regs_pc_all, meta_pc_all,
    )


def run_horizon_tau_ci_and_clock_gaps(m4, m3, neg_mtmmc, emp_by_site):
    """Run T_s in [60,120,180,240,300] horizon sweep, B=5000 tracklet-cluster tau CI, and clock gap stats."""
    rows = []
    rng = np.random.default_rng(SEED)

    for site in s3.SITES_ORDER:
        tr_df, feat_df, meta = s3.load_site_unlabeled(
            site, tracklet_subdir='stage2_clean_backup', feat_subdir='stage2_clean_backup', strict_expected_counts=True
        )
        neg_s = s3.same_cam_neg_cosines(tr_df, feat_df, overlap_s=2.0)

        # 1) Horizon sweep [60, 120, 180, 240, 300]
        base_reg_s = s3.build_site_regime_configs(m4, m3, neg_mtmmc, neg_s, meta['duration_min'])['S']
        for Ts in (60.0, 120.0, 180.0, 240.0, 300.0):
            reg = json.loads(json.dumps({k: v for k, v in base_reg_s.items() if k != 'k_max_fn'}))
            reg['k_max_fn'] = s3.site_k_max
            reg['cho']['T_s'] = Ts
            reg['cho']['sigma_unit_s'] = Ts
            reg['chow']['T_s'] = Ts
            reg['chow']['sigma_unit_s'] = Ts
            reg['lin_all']['var_unit_s'] = Ts
            reg['lin_max_gap_s'] = Ts
            reg['em']['full']['e0_max_gap_s'] = Ts
            reg['em']['plain']['e0_max_gap_s'] = Ts

            tb = s3.infer_topologies(tr_df, feat_df, meta['cameras'], reg, fps=s3.SITE_FPS)
            arms = s3.associate_arms(
                tr_df, feat_df, meta['cameras'], tb['gms'], tb, reg, fps=s3.SITE_FPS,
                arms_subset={'a01_full', 'em_bonus_full', 'em_gatea_full'},
            )
            sc_em = s3.score_topology_vs_empirical('em_full', tb['topos']['em_full'], emp_by_site[site], meta['cameras'])
            sc_ln = s3.score_topology_vs_empirical('lin_all', tb['topos']['lin_all'], emp_by_site[site], meta['cameras'])
            rows.append({
                'kind': 'horizon_sweep', 'site': site, 'T_s': Ts,
                'em_full_undir_f1': sc_em['undir_f1'], 'em_full_spec': sc_em['specificity'],
                'em_full_rec': sc_em['undir_r'], 'lin_all_undir_f1': sc_ln['undir_f1'], 'lin_all_spec': sc_ln['specificity'],
                'a01_full_links': len(arms['a01_full']['links']),
                'em_bonus_full_links': len(arms['em_bonus_full']['links']),
                'em_gatea_full_links': len(arms['em_gatea_full']['links']),
            })

        # 2) B = 5000 tracklet-cluster bootstrap on same-camera overlapping negatives (tau_site 95% CI)
        # Precompute overlapping camera-internal pair graph once on original index 0..N-1
        t = tr_df.reset_index(drop=True)
        X = feat_df.loc[t['tracklet_id']].to_numpy(dtype=np.float32)
        cam_arr = t['cam'].to_numpy()
        fs_arr = t['f_start'].to_numpy()
        fe_arr = t['f_end'].to_numpy()
        pair_i, pair_j, pair_cos = [], [], []
        ov_frames = int(round(2.0 * s3.SITE_FPS))
        for cam in meta['cameras']:
            idx = np.flatnonzero(cam_arr == cam)
            if len(idx) < 2:
                continue
            ov = (fs_arr[idx, None] <= fe_arr[idx][None, :] + ov_frames) & (fs_arr[idx][None, :] <= fe_arr[idx, None] + ov_frames)
            ii, jj = np.where(np.triu(ov, 1))
            if len(ii):
                gi, gj = idx[ii], idx[jj]
                pair_i.append(gi)
                pair_j.append(gj)
                pair_cos.append(np.sum(X[gi] * X[gj], axis=1))
        pi = np.concatenate(pair_i)
        pj = np.concatenate(pair_j)
        pc = np.concatenate(pair_cos)

        # Tracklet cluster bootstrap by sampling tracklets with replacement per site
        N_tr = len(t)
        q_mtmmc = [float(np.mean(neg_mtmmc <= tau)) for tau in (0.75, 0.80, 0.85)]
        b_p98, b_p99, b_t75, b_t80, b_t85, b_nneg = [], [], [], [], [], []
        for _ in range(5000):
            mult = np.bincount(rng.integers(0, N_tr, N_tr), minlength=N_tr)
            w_p = mult[pi] * mult[pj]
            nz = w_p > 0
            if not nz.any():
                continue
            # Expand multiplicities for exact weighted quantile
            vals = np.repeat(pc[nz], w_p[nz])
            b_nneg.append(len(vals))
            b_p98.append(float(np.quantile(vals, 0.98)))
            b_p99.append(float(np.quantile(vals, 0.99)))
            t75_b = max(0.75, min(0.95, float(np.quantile(vals, q_mtmmc[0]))))
            t80_b = max(0.80, min(0.95, float(np.quantile(vals, q_mtmmc[1]))))
            t85_b = max(0.85, min(0.95, float(np.quantile(vals, q_mtmmc[2]))))
            b_t75.append(t75_b); b_t80.append(t80_b); b_t85.append(t85_b)

        for metric_k, obs_v, b_arr in (
            ('n_neg_pairs', float(len(neg_s)), b_nneg),
            ('neg_p98', float(np.quantile(neg_s, 0.98)), b_p98),
            ('neg_p99', float(np.quantile(neg_s, 0.99)), b_p99),
            ('tau_075', base_reg_s['calibration_diag']['tau_site_075'], b_t75),
            ('tau_080', base_reg_s['calibration_diag']['tau_site_080'], b_t80),
            ('tau_085', base_reg_s['calibration_diag']['tau_site_085'], b_t85),
        ):
            lo, hi = float(np.percentile(b_arr, 2.5)), float(np.percentile(b_arr, 97.5))
            rows.append({
                'kind': 'tau_cluster_ci', 'site': site, 'metric': metric_k,
                'obs_val': round(obs_v, 6), 'ci95_lo': round(lo, 6), 'ci95_hi': round(hi, 6), 'B': len(b_arr),
            })

    # 3) Unaligned wall-clock frame slot (status != 'ok') gaps across all 25 active cameras
    roster_all = [r for r in csv.DictReader(open(os.path.join(REPORTS_V1_DIR, 'roster_v2_confirmed.csv'), encoding='utf-8-sig'))
                  if r['status'] == 'active']
    for r in roster_all:
        wid, site, cam = r['window_id'], r['site'], r['camera']
        gp = os.path.join(DATASET_V1_DIR, wid, 'clock', f'grid_5fps_{cam}.csv')
        gdf = pd.read_csv(gp)
        ok_arr = (gdf['status'] == 'ok').to_numpy()
        n_tot = len(ok_arr)
        n_ok = int(ok_arr.sum())
        n_bad = n_tot - n_ok
        # Max consecutive bad slots
        max_run, cur_run = 0, 0
        runs = []
        for flag in (~ok_arr):
            if flag:
                cur_run += 1
            else:
                if cur_run > 0:
                    runs.append(cur_run)
                    max_run = max(max_run, cur_run)
                    cur_run = 0
        if cur_run > 0:
            runs.append(cur_run)
            max_run = max(max_run, cur_run)
        rows.append({
            'kind': 'clock_slot_gaps', 'site': site, 'camera': cam,
            'n_slots_total': n_tot, 'n_slots_ok': n_ok, 'n_slots_unaligned': n_bad,
            'pct_ok': round(100.0 * n_ok / max(1, n_tot), 2),
            'n_gap_runs': len(runs), 'max_consec_unaligned_slots': max_run,
            'max_gap_s': round(max_run * 0.2, 2),
        })

    return pd.DataFrame(rows)


def run_site_kmatched_bootstrap_aud11_and_r3m9(m4, m3, neg_mtmmc, emp_by_site, v_by_site, s2_links_by_site):
    """Delta-5: 5-min block & camera-pair jackknife CIs on site contrasts (incl. K-matched), AUD-11 edge check, & R3-m9 gap share."""
    out_rows = []
    rng = np.random.default_rng(SEED)

    # Load stage2 tracklet lookup (start time, cam) per site
    tr_s2_all, feat_s2_all, reg_s_all = {}, {}, {}
    for site in s3.SITES_ORDER:
        tr_s2, feat_s2, meta_s2 = s3.load_site_unlabeled(
            site, tracklet_subdir='stage2_clean_backup', feat_subdir='stage2_clean_backup', strict_expected_counts=True
        )
        tr_s2_all[site] = tr_s2.set_index('tracklet_id')
        feat_s2_all[site] = feat_s2
        neg_x = s3.same_cam_neg_cosines(tr_s2, feat_s2, overlap_s=2.0)
        reg_s_all[site] = s3.build_site_regime_configs(m4, m3, neg_mtmmc, neg_x, meta_s2['duration_min'])

    contrasts = [
        ('em_bonus_full', 'em_gatea_full'),
        ('em_bonus_k_gate_full', 'em_gatea_full'),
        ('em_bonus_full', 'em_gatea_k_add_full'),
        ('em_bonus_matched_full', 'em_gatea_full'),
        ('em_bonus_full', 'a01_full'),
        ('em_gatea_full', 'a01_full'),
        ('em_bonus_full_iso', 'em_gatea_full_iso'),
        ('em_bonus_iso_k_gateiso_full', 'em_gatea_full_iso'),
    ]

    # Pre-index symmetric difference items per site with 5-min block & unordered camera pair cluster keys
    pair_info_by_site = {}
    blocks_by_site = {}
    for site in s3.SITES_ORDER:
        tidx = tr_s2_all[site]
        n_blks = max(1, int(math.ceil(float(tidx['t1'].max()) / 300.0)))
        blocks_by_site[site] = [(site, b) for b in range(n_blks)]
        vm = v_by_site[site]
        umap = {}
        all_k = set()
        for a, b in contrasts:
            all_k |= (s2_links_by_site[site][a] ^ s2_links_by_site[site][b])
        for ta, tb in all_k:
            ra, rb = tidx.loc[ta], tidx.loc[tb]
            blk = (site, int(max(0.0, min(float(ra['t0']), float(rb['t0']))) // 300.0))
            cp = tuple(sorted((str(ra['cam']), str(rb['cam']))))
            umap[(ta, tb)] = (blk, cp, vm.get((ta, tb), 'unseen'))
        pair_info_by_site[site] = umap

    B_BLK = 5000
    for site_scope in list(s3.SITES_ORDER) + ['pooled']:
        sites_here = [site_scope] if site_scope != 'pooled' else list(s3.SITES_ORDER)
        all_blks = [b for s in sites_here for b in blocks_by_site[s]]
        blk_to_i = {b: i for i, b in enumerate(all_blks)}
        # Stratified resampling of 5-min blocks within each site
        site_blk_indices = {s: [blk_to_i[b] for b in blocks_by_site[s]] for s in sites_here}
        W_blk = np.zeros((B_BLK, len(all_blks)), dtype=np.float64)
        for bi in range(B_BLK):
            for s in sites_here:
                idxs = site_blk_indices[s]
                picked = rng.choice(idxs, size=len(idxs), replace=True)
                for p in picked:
                    W_blk[bi, p] += 1.0

        for arm_a, arm_b in contrasts:
            # Build vector over blocks once for known_only, lenient_unsure_as_same, strict_unsure_as_diff
            sym_entries = []
            for s in sites_here:
                pa, pb = s2_links_by_site[s][arm_a], s2_links_by_site[s][arm_b]
                pmap = pair_info_by_site[s]
                for k in (pa - pb):
                    sym_entries.append((s, k, +1.0, *pmap[k]))
                for k in (pb - pa):
                    sym_entries.append((s, k, -1.0, *pmap[k]))

            campairs = sorted({e[4] for e in sym_entries})
            for treat in ('known_only', 'lenient_unsure_as_same', 'strict_unsure_as_diff'):
                tp_blk = np.zeros(len(all_blks), dtype=np.float64)
                fp_blk = np.zeros(len(all_blks), dtype=np.float64)
                n_unseen = 0
                n_unsure = 0
                for s, k, sgn, blk, _, vd in sym_entries:
                    if vd == 'unseen':
                        n_unseen += 1
                        continue
                    if vd == 'unsure':
                        n_unsure += 1
                    bi_idx = blk_to_i[blk]
                    if vd == 'same' or (treat == 'lenient_unsure_as_same' and vd == 'unsure'):
                        tp_blk[bi_idx] += sgn
                    if vd == 'diff' or (treat == 'strict_unsure_as_diff' and vd == 'unsure'):
                        fp_blk[bi_idx] += sgn
                obs_tp = float(tp_blk.sum())
                obs_fp = float(fp_blk.sum())
                b_tp = W_blk @ tp_blk
                b_fp = W_blk @ fp_blk
                # Camera-pair leave-one-out jackknife range
                if len(campairs) >= 2:
                    jk_tp = []
                    jk_fp = []
                    for cp in campairs:
                        dtp_c = sum(sgn for (_, _, sgn, _, c2, vd) in sym_entries if c2 == cp and (vd == 'same' or (treat == 'lenient_unsure_as_same' and vd == 'unsure')))
                        dfp_c = sum(sgn for (_, _, sgn, _, c2, vd) in sym_entries if c2 == cp and (vd == 'diff' or (treat == 'strict_unsure_as_diff' and vd == 'unsure')))
                        jk_tp.append(obs_tp - dtp_c)
                        jk_fp.append(obs_fp - dfp_c)
                    n_cp = float(len(campairs))
                    se_cp_tp = float(np.sqrt(((n_cp - 1.0) / n_cp) * np.sum((np.array(jk_tp) - np.mean(jk_tp)) ** 2)))
                    se_cp_fp = float(np.sqrt(((n_cp - 1.0) / n_cp) * np.sum((np.array(jk_fp) - np.mean(jk_fp)) ** 2)))
                else:
                    se_cp_tp, se_cp_fp = 0.0, 0.0
                out_rows.append({
                    'kind': 'kmatched_contrast_ci', 'site': site_scope, 'arm_a': arm_a, 'arm_b': arm_b,
                    'treatment': treat, 'n_only_a': sum(len(s2_links_by_site[s][arm_a] - s2_links_by_site[s][arm_b]) for s in sites_here),
                    'n_only_b': sum(len(s2_links_by_site[s][arm_b] - s2_links_by_site[s][arm_a]) for s in sites_here),
                    'n_unseen': n_unseen, 'n_unsure': n_unsure,
                    'delta_tp': obs_tp, 'tp_5m_ci95_lo': round(float(np.percentile(b_tp, 2.5)), 4), 'tp_5m_ci95_hi': round(float(np.percentile(b_tp, 97.5)), 4),
                    'tp_campair_jack_se': round(se_cp_tp, 4),
                    'delta_fp': obs_fp, 'fp_5m_ci95_lo': round(float(np.percentile(b_fp, 2.5)), 4), 'fp_5m_ci95_hi': round(float(np.percentile(b_fp, 97.5)), 4),
                    'fp_campair_jack_se': round(se_cp_fp, 4),
                })

    # AUD-11 Verification: exact Regime F vs Regime S recovered/false undirected edges for jinan_ch em_plain
    tr_jn, feat_jn, meta_jn = s3.load_site_unlabeled('jinan_ch', tracklet_subdir='stage2_clean_backup', feat_subdir='stage2_clean_backup', strict_expected_counts=True)
    emp_jn_rec2 = {tuple(sorted((e['cam_u'], e['cam_v']))) for e in emp_by_site['jinan_ch']['undirected_edges'] if int(e['n_same']) >= 2}
    emp_jn_all = {tuple(sorted((e['cam_u'], e['cam_v']))) for e in emp_by_site['jinan_ch']['undirected_edges']}
    for rkey in ('F', 'S'):
        tb_jn = s3.infer_topologies(tr_jn, feat_jn, meta_jn['cameras'], reg_s_all['jinan_ch'][rkey], fps=s3.SITE_FPS)
        u_pred = sorted({tuple(sorted((a, b))) for (a, b) in tb_jn['topos']['em_plain']['dir_links'] if a != b})
        tp_edges = [e for e in u_pred if e in emp_jn_all]
        fp_edges = [e for e in u_pred if e not in emp_jn_all]
        rec2_edges = [e for e in u_pred if e in emp_jn_rec2]
        out_rows.append({
            'kind': 'aud11_check', 'site': 'jinan_ch', 'arm_a': f'em_plain_{rkey}', 'arm_b': 'empirical',
            'treatment': 'stage2_cleaned', 'delta_tp': len(tp_edges), 'delta_fp': len(fp_edges),
            'notes': f'tp={tp_edges}; rec2={rec2_edges}; fp={fp_edges}',
        })

    # R3-m9 Verification: fraction of tracklets and candidate pairs intersecting unaligned clock slots (status != 'ok')
    roster_all = [r for r in csv.DictReader(open(os.path.join(REPORTS_V1_DIR, 'roster_v2_confirmed.csv'), encoding='utf-8-sig')) if r['status'] == 'active']
    wid_by_site = {'suhexi': 'suhexi_20231216', 'jinan_ch': 'jinan_20231031', 'xian': 'xian_20231218'}
    for site in s3.SITES_ORDER:
        wid = wid_by_site[site]
        tr_df, feat_df, _ = s3.load_site_unlabeled(site, tracklet_subdir='stage2_clean_backup', feat_subdir='stage2_clean_backup', strict_expected_counts=True)
        bad_by_cam = {}
        for r in roster_all:
            if r['site'] != site:
                continue
            gdf = pd.read_csv(os.path.join(DATASET_V1_DIR, wid, 'clock', f'grid_5fps_{r["camera"]}.csv'))
            ok = (gdf['status'] == 'ok').to_numpy(dtype=bool)
            # Track exact prefix sum of non-ok slots for O(1) interval query
            bad = (~ok).astype(np.int32)
            bad_by_cam[r['camera']] = np.r_[0, np.cumsum(bad)]

        def _has_bad(cam, i0, i1):
            ps = bad_by_cam.get(cam)
            if ps is None:
                return False
            n = len(ps) - 1
            a = max(0, min(n, int(i0)))
            b = max(0, min(n, int(i1) + 1))
            return (ps[b] - ps[a]) > 0 if b > a else False

        n_tr_ep_near5s = 0
        n_tr_ep_1s = 0
        for row in tr_df.itertuples():
            gs, ge, cam = int(row.g_start), int(row.g_end), row.cam
            if _has_bad(cam, gs - 25, gs + 25) or _has_bad(cam, ge - 25, ge + 25):
                n_tr_ep_near5s += 1
            if _has_bad(cam, gs - 5, gs + 5) or _has_bad(cam, ge - 5, ge + 5):
                n_tr_ep_1s += 1

        # Cross-camera candidate pairs (0 <= gap <= 180s, cos >= tau_075) touching unaligned transit slots
        t75 = reg_s_all[site]['S']['calibration_diag']['tau_site_075']
        X = feat_df.loc[tr_df['tracklet_id']].to_numpy(dtype=np.float32)
        S_cos = X @ X.T
        cams_a = tr_df['cam'].to_numpy()
        gs_a = tr_df['g_start'].to_numpy(dtype=np.int64)
        ge_a = tr_df['g_end'].to_numpy(dtype=np.int64)
        t0_a = tr_df['t0'].to_numpy(dtype=np.float64)
        t1_a = tr_df['t1'].to_numpy(dtype=np.float64)
        n_cand = 0
        n_cand_bad = 0
        for i in range(len(tr_df)):
            for j in range(i + 1, len(tr_df)):
                if cams_a[i] == cams_a[j] or float(S_cos[i, j]) < t75:
                    continue
                if t0_a[i] <= t0_a[j]:
                    a_i, b_j = i, j
                else:
                    a_i, b_j = j, i
                gap_s = float(t0_a[b_j] - t1_a[a_i])
                if 0.0 <= gap_s <= 180.0:
                    n_cand += 1
                    g_e_a = int(ge_a[a_i])
                    g_s_b = int(gs_a[b_j])
                    if _has_bad(cams_a[a_i], g_e_a, g_s_b) or _has_bad(cams_a[b_j], g_e_a, g_s_b):
                        n_cand_bad += 1

        out_rows.append({
            'kind': 'r3m9_uncovered_clock_impact', 'site': site, 'arm_a': 'stage2_cleaned', 'arm_b': 'cos>=tau_075_gap<=180s',
            'n_only_a': len(tr_df), 'n_only_b': n_cand,
            'delta_tp': round(n_tr_ep_near5s / max(1, len(tr_df)), 4),
            'delta_fp': round(n_cand_bad / max(1, n_cand), 4),
            'notes': f'tr_ep_1s={n_tr_ep_1s}/{len(tr_df)} ({n_tr_ep_1s/max(1,len(tr_df)):.4f}); tr_ep_5s={n_tr_ep_near5s}/{len(tr_df)}; cand_cross_bad={n_cand_bad}/{n_cand}',
        })

    return pd.DataFrame(out_rows)


def _scrub_tid(tid_str):
    for wid, sc in SITE_WINDOW_MAP:
        if tid_str.startswith(f'{wid}__'):
            return tid_str.replace(f'{wid}__', f'{sc}__', 1)
    return tid_str


def _allocate_stratum_counts(pop_sizes, budget):
    """Allocate integer sample sizes summing to min(budget, sum(pop_sizes)) with >= 1 per stratum when budget permits."""
    nonempty = {k: int(v) for k, v in pop_sizes.items() if int(v) > 0}
    if budget <= 0 or not nonempty:
        return {}
    tot = sum(nonempty.values())
    if tot <= budget:
        return dict(nonempty)
    keys = list(nonempty.keys())
    if budget <= len(keys):
        chosen = sorted(keys, key=lambda k: (nonempty[k], keys.index(k)))[:budget]
        return {k: 1 for k in chosen}
    alloc = {k: 1 for k in keys}
    rem = int(budget) - len(keys)
    cap = {k: nonempty[k] - 1 for k in keys}
    cap_tot = sum(cap.values())
    fracs = []
    for k in keys:
        q = (rem * cap[k] / cap_tot) if cap_tot > 0 else 0.0
        add = min(cap[k], int(math.floor(q)))
        alloc[k] += add
        fracs.append((q - math.floor(q), -keys.index(k), k))
    leftover = int(budget) - sum(alloc.values())
    for _, _, k in sorted(fracs, reverse=True):
        if leftover <= 0:
            break
        if alloc[k] < nonempty[k]:
            alloc[k] += 1
            leftover -= 1
    assert sum(alloc.values()) == budget and all(1 <= alloc[k] <= nonempty[k] for k in alloc)
    return alloc


def build_blinded_r1_html_and_key(
    postclean_triad_links, new_arm_links_s2, new_arm_links_pc, tr_pc_all, feat_pc_all, regs_pc_all, meta_pc_all, v_by_site
):
    """Build consolidated strictly blinded D:\\cnt-exp\\data\\site_dataset_v1\\review_r1_supplement.html (Tab 1 pairs + Tab 2 120-crop de-id)."""
    rng = np.random.default_rng(SEED)
    tr_lookup_pc = {}
    seq_meta_live = {}
    wid_by_site = {'suhexi': 'suhexi_20231216', 'jinan_ch': 'jinan_20231031', 'xian': 'xian_20231218'}

    for site, wid in wid_by_site.items():
        for r in tr_pc_all[site].to_dict('records'):
            tr_lookup_pc[r['tracklet_id']] = r
        tdir = os.path.join(DATASET_V1_DIR, wid, 'tracklets')
        for fn in os.listdir(tdir):
            if fn.startswith('seq_meta_') and fn.endswith('.json'):
                seq_meta_live.update(json.load(open(os.path.join(tdir, fn), encoding='utf-8')))

    # Build Tab 1 candidate pools per site (excluding already verified pairs in Stage-2 + Stage-3)
    pool_records = []
    for site in s3.SITES_ORDER:
        known = set(v_by_site[site].keys())
        pc_triad = postclean_triad_links[site]  # a01_full, em_bonus_full, em_gatea_full
        triad_u = set().union(*pc_triad.values())
        triad_all3 = set.intersection(*pc_triad.values())
        pc_unseen_disc = (triad_u - triad_all3) - known
        agreed_unseen = triad_all3 - known

        # New arm unseen pairs vs triad (Stage-2 & Post-clean)
        new_arms_union = set()
        for src_map in (new_arm_links_s2[site], new_arm_links_pc[site]):
            for aname in ('em_bonus_full_iso', 'em_gatea_full_iso', 'em_puregate_full', 'em_puregate_iso_full', 'em_bonus_matched_full'):
                new_arms_union |= set(src_map.get(aname, set()))
        new_arms_unseen = (new_arms_union - triad_u) - known

        # Unlinked cross-cam high-cosine candidates: cos in [tau_075, tau_085), |dt| <= 180s, not linked by any arm
        tr_s = tr_pc_all[site]
        feat_s = feat_pc_all[site]
        diag = regs_pc_all[site]['calibration_diag']
        t75, t85 = diag['tau_site_075'], diag['tau_site_085']
        all_linked = triad_u | new_arms_union
        X = feat_s.loc[tr_s['tracklet_id']].to_numpy(dtype=np.float32)
        cams_arr = tr_s['cam'].to_numpy()
        t0_arr, t1_arr = tr_s['t0'].to_numpy(), tr_s['t1'].to_numpy()
        tids_arr = tr_s['tracklet_id'].to_numpy()
        unlinked_cand = []
        S_cos = X @ X.T
        n_t = len(tr_s)
        for i in range(n_t):
            for j in range(i + 1, n_t):
                if cams_arr[i] == cams_arr[j]:
                    continue
                if t75 <= float(S_cos[i, j]) < t85:
                    dt_s = max(0.0, t0_arr[j] - t1_arr[i]) if t0_arr[i] <= t0_arr[j] else max(0.0, t0_arr[i] - t1_arr[j])
                    if dt_s <= 180.0:
                        k_pair = tuple(sorted((tids_arr[i], tids_arr[j])))
                        if k_pair not in all_linked and k_pair not in known:
                            unlinked_cand.append(k_pair)

        for k_pair in sorted(pc_unseen_disc):
            pool_records.append((site, k_pair, 'postclean_triad_disc'))
        for k_pair in sorted(agreed_unseen):
            pool_records.append((site, k_pair, 'agreed_triad'))
        for k_pair in sorted(new_arms_unseen):
            pool_records.append((site, k_pair, 'new_arm_disc'))
        # Record full population of unlinked candidates for HT weighting
        for k_pair in sorted(set(unlinked_cand)):
            pool_records.append((site, k_pair, 'unlinked_high_cos'))

    # Stratify to <= 200 Tab 1 pairs cleanly with exact HT weights
    by_stratum = {}
    for site, k_pair, ptype in pool_records:
        by_stratum.setdefault((site, ptype), []).append((site, k_pair, ptype))

    sampled_tab1 = []
    # Always census agreed_triad & postclean_triad_disc & xian; cap unlinked_high_cos at 30 across sites; Hamilton-allocate new_arm_disc
    unl_by_s = {s: by_stratum.get((s, 'unlinked_high_cos'), []) for s in s3.SITES_ORDER}
    unl_alloc = _allocate_stratum_counts({s: len(v) for s, v in unl_by_s.items()}, 30)
    for s in s3.SITES_ORDER:
        n_s = unl_alloc.get(s, 0)
        if n_s <= 0:
            continue
        pop_s = unl_by_s[s]
        chosen_idx = sorted(rng.choice(len(pop_s), size=n_s, replace=False).tolist())
        w_val = float(len(pop_s)) / float(n_s)
        for ci in chosen_idx:
            sampled_tab1.append((*pop_s[ci], w_val, len(pop_s), n_s))

    # Census agreed_triad & postclean_triad_disc
    fixed_census = [(s, k, pt, 1.0, len(lst), len(lst)) for (s, pt), lst in sorted(by_stratum.items())
                    if pt in ('agreed_triad', 'postclean_triad_disc') for (s, k, pt) in lst]
    sampled_tab1.extend(fixed_census)

    # New_arm_disc: fill remaining budget up to 200 cleanly via Hamilton allocation
    rem_budget = max(0, 200 - len(sampled_tab1))
    new_arm_by_s = {s: by_stratum.get((s, 'new_arm_disc'), []) for s in s3.SITES_ORDER}
    na_alloc = _allocate_stratum_counts({s: len(v) for s, v in new_arm_by_s.items()}, rem_budget)
    for s in s3.SITES_ORDER:
        n_s = na_alloc.get(s, 0)
        if n_s <= 0:
            continue
        pop_s = new_arm_by_s[s]
        if n_s == len(pop_s):
            for s2, k, pt in pop_s:
                sampled_tab1.append((s2, k, pt, 1.0, len(pop_s), len(pop_s)))
        else:
            chosen_idx = sorted(rng.choice(len(pop_s), size=n_s, replace=False).tolist())
            w_val = float(len(pop_s)) / float(n_s)
            for ci in chosen_idx:
                sampled_tab1.append((*pop_s[ci], w_val, len(pop_s), n_s))

    # Deduplicate canonical pair if same pair fell in multiple pools (priority: postclean_triad > new_arm > agreed > unlinked)
    seen_sk = {}
    for item in sampled_tab1:
        s, k, pt, wv, npop, nsamp = item
        if (s, k) not in seen_sk:
            seen_sk[(s, k)] = item
    sampled_tab1 = list(seen_sk.values())
    assert len(sampled_tab1) <= 200, len(sampled_tab1)

    order = rng.permutation(len(sampled_tab1)).tolist()
    blind_pairs_html = []
    blind_key_pairs = []
    seen_pairs_orig = {(item[0], item[1]) for item in sampled_tab1}
    arm_check_pool = {
        s: {**postclean_triad_links[s], **new_arm_links_s2[s], **new_arm_links_pc[s]}
        for s in s3.SITES_ORDER
    }
    for i_ord, pos in enumerate(order, 1):
        site, k_pair, pt, w_val, npop, nsamp = sampled_tab1[pos]
        ta, tb = k_pair
        ia = tr_lookup_pc.get(ta)
        ib = tr_lookup_pc.get(tb)
        if ia is None or ib is None:
            continue
        if (ia['t0'], ia['t1'], ta) > (ib['t0'], ib['t1'], tb):
            ta, tb, ia, ib = tb, ta, ib, ia
        pid_str = f'r1p_{i_ord:04d}'
        sc = WID_TO_SC[ia['window_id']]
        pred_arms = [a for a, ls in sorted(arm_check_pool[site].items()) if k_pair in ls]
        blind_key_pairs.append({
            'pair_id': pid_str, 'site': site, 'site_code': sc, 'canonical_pair': list(k_pair),
            'pool': pt, 'predicted_by': pred_arms, 'weight': round(float(w_val), 6),
            'n_pop': int(npop), 'n_samp': int(nsamp),
        })
        sa_id = _scrub_tid(ta)
        sb_id = _scrub_tid(tb)
        blind_pairs_html.append({
            'pair_id': pid_str,
            'site_code': sc,
            'cam_a': ia['cam'],
            'cam_b': ib['cam'],
            'label_a': meta_pc_all[site]['cam_labels'].get(ia['cam'], ia['cam']),
            'label_b': meta_pc_all[site]['cam_labels'].get(ib['cam'], ib['cam']),
            'dt_s': round(float(ib['t0'] - ia['t1']), 2),
            'scr_a': f"{str(ia['screen_start'])[-8:]} -> {str(ia['screen_end'])[-8:]}",
            'scr_b': f"{str(ib['screen_start'])[-8:]} -> {str(ib['screen_end'])[-8:]}",
            'seq_a': f'../site_dataset_v1_open_deid/{sc}/viz/seq/{sa_id}.jpg',
            'ctx_a': f'../site_dataset_v1_open_deid/{sc}/viz/ctx/{sa_id}.jpg',
            'seq_b': f'../site_dataset_v1_open_deid/{sc}/viz/seq/{sb_id}.jpg',
            'ctx_b': f'../site_dataset_v1_open_deid/{sc}/viz/ctx/{sb_id}.jpg',
        })

    # Delta-6 append block (dedicated rng_delta preserves r1p_0001..r1p_0200 and deid_0001..deid_0120 invariants!):
    # (a) Any unseen discordant pairs from K-matched arms (weight=1.0)
    # (b) 30 blinded intra-rater test-retest pairs (15 same + 15 diff from v_by_site, weight=0.0)
    rng_delta = np.random.default_rng(20261129)
    delta_items = []
    for site in s3.SITES_ORDER:
        known = set(v_by_site[site].keys())
        km_u = set()
        for src_map in (new_arm_links_s2[site], new_arm_links_pc[site]):
            for aname in ('em_bonus_k_gate_full', 'em_gatea_k_add_full', 'em_bonus_iso_k_gateiso_full'):
                km_u |= set(src_map.get(aname, set()))
        km_unseen = sorted(k_pair for k_pair in (km_u - known) if (site, k_pair) not in seen_pairs_orig)
        for k_pair in km_unseen:
            delta_items.append((site, k_pair, 'kmatched_disc', 1.0, 1, 1, None))

    # Sample 15 same + 15 diff verified pairs whose de-id images exist cleanly in OPEN_DEID_DIR
    elig_same = {s: [] for s in s3.SITES_ORDER}
    elig_diff = {s: [] for s in s3.SITES_ORDER}
    for site in s3.SITES_ORDER:
        sc = WID_TO_SC[wid_by_site[site]]
        for k_pair, vd in sorted(v_by_site[site].items()):
            if vd not in ('same', 'diff') or (site, k_pair) in seen_pairs_orig:
                continue
            ta, tb = k_pair
            if ta not in tr_lookup_pc or tb not in tr_lookup_pc:
                continue
            sa_id, sb_id = _scrub_tid(ta), _scrub_tid(tb)
            ok_imgs = all(
                os.path.isfile(os.path.join(OPEN_DEID_DIR, sc, 'viz', sub, f'{sid}.jpg'))
                for sid in (sa_id, sb_id) for sub in ('seq', 'ctx')
            )
            if ok_imgs:
                (elig_same if vd == 'same' else elig_diff)[site].append(k_pair)

    def _strat_pick_15(pool_by_s, label_v):
        picked = []
        alloc = _allocate_stratum_counts({s: len(pool_by_s[s]) for s in s3.SITES_ORDER}, 15)
        for s in s3.SITES_ORDER:
            n_pick = alloc.get(s, 0)
            if n_pick <= 0:
                continue
            cands = pool_by_s[s]
            ixs = sorted(rng_delta.choice(len(cands), size=n_pick, replace=False).tolist())
            for ii in ixs:
                picked.append((s, cands[ii], 'intra_rater_retest', 0.0, 0, 0, label_v))
        return picked

    retest_picked = _strat_pick_15(elig_same, 'same') + _strat_pick_15(elig_diff, 'diff')
    assert len(retest_picked) == 30, len(retest_picked)
    delta_items.extend(retest_picked)

    d_ord = rng_delta.permutation(len(delta_items)).tolist()
    next_idx = len(blind_pairs_html) + 1
    for pos in d_ord:
        site, k_pair, pt, w_val, npop, nsamp, prior_v = delta_items[pos]
        ta, tb = k_pair
        ia = tr_lookup_pc.get(ta)
        ib = tr_lookup_pc.get(tb)
        if ia is None or ib is None:
            continue
        if (ia['t0'], ia['t1'], ta) > (ib['t0'], ib['t1'], tb):
            ta, tb, ia, ib = tb, ta, ib, ia
        pid_str = f'r1p_{next_idx:04d}'
        next_idx += 1
        sc = WID_TO_SC[ia['window_id']]
        pred_arms = [a for a, ls in sorted(arm_check_pool[site].items()) if k_pair in ls]
        rec = {
            'pair_id': pid_str, 'site': site, 'site_code': sc, 'canonical_pair': list(k_pair),
            'pool': pt, 'predicted_by': pred_arms, 'weight': round(float(w_val), 6),
            'n_pop': int(npop), 'n_samp': int(nsamp),
        }
        if prior_v is not None:
            rec['prior_verdict'] = prior_v  # stored ONLY in blinded key JSON, never HTML
        blind_key_pairs.append(rec)
        sa_id, sb_id = _scrub_tid(ta), _scrub_tid(tb)
        blind_pairs_html.append({
            'pair_id': pid_str,
            'site_code': sc,
            'cam_a': ia['cam'],
            'cam_b': ib['cam'],
            'label_a': meta_pc_all[site]['cam_labels'].get(ia['cam'], ia['cam']),
            'label_b': meta_pc_all[site]['cam_labels'].get(ib['cam'], ib['cam']),
            'dt_s': round(float(ib['t0'] - ia['t1']), 2),
            'scr_a': f"{str(ia['screen_start'])[-8:]} -> {str(ia['screen_end'])[-8:]}",
            'scr_b': f"{str(ib['screen_start'])[-8:]} -> {str(ib['screen_end'])[-8:]}",
            'seq_a': f'../site_dataset_v1_open_deid/{sc}/viz/seq/{sa_id}.jpg',
            'ctx_a': f'../site_dataset_v1_open_deid/{sc}/viz/ctx/{sa_id}.jpg',
            'seq_b': f'../site_dataset_v1_open_deid/{sc}/viz/seq/{sb_id}.jpg',
            'ctx_b': f'../site_dataset_v1_open_deid/{sc}/viz/ctx/{sb_id}.jpg',
        })

    # Tab 2: 120 stratified crops (40 per site across site-SH, site-JN, site-XA)
    tab2_html = []
    tab2_key = []
    for site in s3.SITES_ORDER:
        wid = wid_by_site[site]
        sc = WID_TO_SC[wid]
        cands = []
        for tid_str in sorted(tr_pc_all[site]['tracklet_id']):
            sm = seq_meta_live.get(tid_str)
            if not sm or int(sm.get('k') or 0) <= 0:
                continue
            k = int(sm['k'])
            st_tid = _scrub_tid(tid_str)
            p_5 = os.path.join(OPEN_DEID_5PT_BACKUP_DIR, sc, 'viz', 'seq', f'{st_tid}.jpg')
            p_fh = os.path.join(OPEN_DEID_DIR, sc, 'viz', 'seq', f'{st_tid}.jpg')
            if os.path.isfile(p_5) and os.path.isfile(p_fh):
                cands.append((tid_str, st_tid, sm['cam'], k))
        # Sample 40 distinct (tid, cell_idx) stratified evenly across tracklets
        chosen_t = sorted(rng.choice(len(cands), size=min(40, len(cands)), replace=False).tolist())
        for idx_c in chosen_t:
            tid_str, st_tid, cam, k = cands[idx_c]
            c_idx = int(rng.integers(0, k))
            tab2_key.append({'site': site, 'site_code': sc, 'tid': tid_str, 'cam': cam, 'cell_idx': c_idx, 'k': k})
            tab2_html.append({
                'crop_uid': '', 'site_code': sc, 'cam': cam,
                'label': meta_pc_all[site]['cam_labels'].get(cam, cam),
                'cell_idx': c_idx, 'k': k,
                'seq_5pt': f'../site_dataset_v1_open_deid_5pt_backup/{sc}/viz/seq/{st_tid}.jpg',
                'seq_full': f'../site_dataset_v1_open_deid/{sc}/viz/seq/{st_tid}.jpg',
                'ctx_full': f'../site_dataset_v1_open_deid/{sc}/viz/ctx/{st_tid}.jpg',
            })
    # Shuffle Tab 2 across sites deterministically
    ord2 = rng.permutation(len(tab2_html)).tolist()
    tab2_shuf_html, tab2_shuf_key = [], []
    for idx_k, pos in enumerate(ord2, 1):
        cuid = f'deid_{idx_k:04d}'
        it_h = dict(tab2_html[pos]); it_h['crop_uid'] = cuid
        it_k = dict(tab2_key[pos]); it_k['crop_uid'] = cuid
        tab2_shuf_html.append(it_h)
        tab2_shuf_key.append(it_k)

    payload_obj = {'pairs': blind_pairs_html, 'deid_crops': tab2_shuf_html}
    payload_str = json.dumps(payload_obj, ensure_ascii=False)
    deck_hash = hashlib.sha256(payload_str.encode('utf-8')).hexdigest()[:12]

    # Render strictly blinded single HTML file (zero method/pool/stratum/prior strings)
    html_text = render_r1_supplement_html(payload_str, deck_hash)
    leak_pat = re.compile(
        r'em_bonus|em_gate|a01_full|puregate|lin_all|em_iso|em_full_iso|unlinked_cand|agreed_triad|kmatched|k_gate|k_add|intra_rater|retest|prior_verdict',
        re.I,
    )
    assert not leak_pat.search(html_text), 'Blinded HTML failed leakage check!'

    html_p = os.path.join(DATASET_V1_DIR, 'review_r1_supplement.html')
    with open(html_p, 'w', encoding='utf-8') as f:
        f.write(html_text)

    blind_key_out = {
        'generated_at': dt.datetime.now().strftime(FMT),
        'deck_hash': deck_hash,
        'n_pairs': len(blind_key_pairs),
        'n_deid_crops': len(tab2_shuf_key),
        'pair_records': blind_key_pairs,
        'deid_records': tab2_shuf_key,
    }
    bk_p = os.path.join(R1_DIR, 'r1_supplement_blind_key.json')
    with open(bk_p, 'w', encoding='utf-8') as f:
        json.dump(blind_key_out, f, ensure_ascii=False, indent=2)

    print(f'wrote {html_p} (Tab1={len(blind_pairs_html)} pairs, Tab2={len(tab2_shuf_html)} crops, deck_hash={deck_hash})')
    print(f'wrote {bk_p}')
    return blind_key_out, html_p


def render_r1_supplement_html(payload_json_str, deck_hash):
    """Build clean self-contained dark HTML review deck with Tab 1 (pairs) + Tab 2 (120 de-id crops)."""
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>R1 Blinded Supplement & De-ID Audit ({deck_hash})</title>
<style>
  :root {{ --bg:#0f141b; --card:#171e28; --bd:#2a3444; --tx:#e6edf3; --mut:#8b949e; --acc:#58a6ff; --ok:#2ea043; --bad:#f85149; --wrn:#d29922; }}
  * {{ box-sizing:border-box; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }}
  body {{ margin:0; background:var(--bg); color:var(--tx); }}
  header {{ display:flex; align-items:center; justify-content:space-between; padding:12px 20px; background:#121821; border-bottom:1px solid var(--bd); position:sticky; top:0; z-index:20; flex-wrap:wrap; gap:10px; }}
  .tabs {{ display:flex; gap:8px; }}
  .tab {{ padding:8px 14px; border-radius:6px; border:1px solid var(--bd); background:var(--card); color:var(--tx); cursor:pointer; font-weight:600; }}
  .tab.active {{ background:var(--acc); color:#0b1117; border-color:var(--acc); }}
  .btn {{ padding:7px 12px; border-radius:6px; border:1px solid var(--bd); background:var(--card); color:var(--tx); cursor:pointer; font-size:13px; }}
  .btn.pri {{ background:#238636; border-color:#2ea043; color:#fff; font-weight:600; }}
  .btn.same {{ background:#1b4721; border-color:var(--ok); }}
  .btn.diff {{ background:#5c1d1b; border-color:var(--bad); }}
  .btn.unsure {{ background:#4a3712; border-color:var(--wrn); }}
  .btn.chosen {{ outline:2px solid #fff; box-shadow:0 0 0 2px var(--acc); }}
  .main {{ max-width:1320px; margin:16px auto; padding:0 16px; }}
  .bar {{ display:flex; gap:12px; align-items:center; margin-bottom:14px; flex-wrap:wrap; background:var(--card); padding:10px 14px; border-radius:8px; border:1px solid var(--bd); }}
  .grid2 {{ display:grid; grid-template-columns:1fr 1fr; gap:14px; }}
  .panel {{ background:var(--card); border:1px solid var(--bd); border-radius:8px; padding:12px; }}
  .imgbox {{ overflow-x:auto; background:#0b0f14; border-radius:6px; padding:6px; border:1px solid #222a35; margin:6px 0; text-align:center; }}
  .imgbox img {{ max-height:224px; border-radius:4px; }}
  .ctx {{ width:100%; max-width:960px; height:auto; }}
  .pill {{ display:inline-block; padding:3px 9px; border-radius:99px; background:#212936; font-size:12px; color:#9ecbff; }}
  .hidden {{ display:none !important; }}
  canvas.crop {{ border:2px solid var(--bd); border-radius:6px; background:#0b0f14; width:168px; height:336px; image-rendering:auto; }}
  input[type=text], select {{ background:#0d1117; color:var(--tx); border:1px solid var(--bd); padding:6px 10px; border-radius:6px; }}
</style>
</head>
<body>
<header>
  <div class="tabs">
    <button id="t1-btn" class="tab active">Tab 1 · 盲审配对核验 (<span id="s-pairs">0/0</span>)</button>
    <button id="t2-btn" class="tab">Tab 2 · 脱敏漏检审计 (<span id="s-crops">0/120</span>)</button>
  </div>
  <div style="display:flex;gap:8px;align-items:center;">
    <span class="pill" id="hash-pill">deck: {deck_hash}</span>
    <button class="btn" id="btn-imp">导入 JSON</button>
    <input type="file" id="inp-imp" accept=".json" class="hidden" />
    <button class="btn pri" id="btn-exp">导出 verified_r1_supplement.json</button>
  </div>
</header>

<div class="main">
  <div id="pane-t1">
    <div class="bar">
      <select id="f1-status"><option value="unreviewed">仅待审</option><option value="all">全部配对</option><option value="reviewed">已核验</option></select>
      <select id="f1-site"><option value="all">全部工地</option><option value="site-SH">site-SH</option><option value="site-JN">site-JN</option><option value="site-XA">site-XA</option></select>
      <span class="pill" id="p1-idx">0 / 0</span>
      <span class="pill" id="p1-dt">Δt</span>
      <div style="margin-left:auto;display:flex;gap:8px;">
        <button class="btn" id="p1-undo" title="撤销最近一次标注 (Z / Backspace)">↶ 撤销 [Z]</button>
        <button class="btn" id="p1-prev">← 上一条</button>
        <button class="btn same" id="v-same">[1] 同一人 (same)</button>
        <button class="btn diff" id="v-diff">[2] 不同人 (diff)</button>
        <button class="btn unsure" id="v-unsure">[3] 难判 (unsure)</button>
        <button class="btn" id="p1-next">下一条 →</button>
      </div>
    </div>
    <div style="margin-bottom:10px;"><input type="text" id="p1-note" placeholder="备注 (可选)" style="width:100%;" /></div>
    <div class="grid2" id="p1-cards">
      <div class="panel">
        <div id="pa-meta" style="font-weight:600;margin-bottom:6px;">A</div>
        <div class="imgbox"><img id="pa-seq" src="" alt="seqA" /></div>
        <div class="imgbox"><img id="pa-ctx" class="ctx" src="" alt="ctxA" /></div>
      </div>
      <div class="panel">
        <div id="pb-meta" style="font-weight:600;margin-bottom:6px;">B</div>
        <div class="imgbox"><img id="pb-seq" src="" alt="seqB" /></div>
        <div class="imgbox"><img id="pb-ctx" class="ctx" src="" alt="ctxB" /></div>
      </div>
    </div>
  </div>

  <div id="pane-t2" class="hidden">
    <div class="bar">
      <select id="f2-status"><option value="unreviewed">仅待审</option><option value="all">全部切片</option><option value="reviewed">已审计</option></select>
      <select id="f2-site"><option value="all">全部工地</option><option value="site-SH">site-SH</option><option value="site-JN">site-JN</option><option value="site-XA">site-XA</option></select>
      <span class="pill" id="p2-idx">0 / 0</span>
      <span class="pill" id="p2-meta">-</span>
      <div style="margin-left:auto;display:flex;gap:8px;flex-wrap:wrap;">
        <button class="btn" id="p2-undo" title="撤销最近一次审计 (Z / Backspace)">↶ 撤销 [Z]</button>
        <button class="btn" id="p2-prev">←</button>
        <button class="btn same" id="d-1">[1] 完全遮蔽</button>
        <button class="btn unsure" id="d-2">[2] 边缘微露不可识</button>
        <button class="btn diff" id="d-3">[3] 漏检可识别</button>
        <button class="btn" id="d-4">[4] 背面/无可见人脸</button>
        <button class="btn unsure" id="d-5" title="无可见人脸却误打在躯干/安全帽/背景上">[5] 误打非人脸/偏移</button>
        <button class="btn" id="p2-next">→</button>
      </div>
    </div>
    <div style="margin-bottom:10px;"><input type="text" id="p2-note" placeholder="漏检备注 (可选)" style="width:100%;" /></div>
    <div class="grid2">
      <div class="panel" style="text-align:center;">
        <div style="font-weight:600;margin-bottom:8px;">原 5 点法局部遮蔽（对照参考）</div>
        <canvas id="c-5pt" class="crop" width="112" height="224"></canvas>
      </div>
      <div class="panel" style="text-align:center;">
        <div style="font-weight:600;margin-bottom:8px;">升级后多模型精确人脸不可逆模糊（仅遮蔽可见人脸，背面不打码）</div>
        <canvas id="c-full" class="crop" width="112" height="224"></canvas>
      </div>
    </div>
    <div class="panel" style="margin-top:12px;">
      <div style="font-weight:600;margin-bottom:6px;">对应脱敏上下文全景 (`ctx` OSD 已抹除)</div>
      <div class="imgbox"><img id="d-ctx" class="ctx" src="" alt="ctx" /></div>
    </div>
  </div>
</div>

<script>
const RAW = {payload_json_str};
const DECK_HASH = "{deck_hash}";
const LS_KEY = "r1_supp_" + DECK_HASH;
const PREV_KEYS = ["r1_supp_f236c0236756"];
let state = JSON.parse(localStorage.getItem(LS_KEY) || "null");
if (!state) {{
  state = {{ pairs: {{}}, pnotes: {{}}, deid: {{}}, dnotes: {{}} }};
  for (const pk of PREV_KEYS) {{
    const old = JSON.parse(localStorage.getItem(pk) || "null");
    if (old) {{
      Object.assign(state.pairs, old.pairs || {{}});
      Object.assign(state.pnotes, old.pnotes || {{}});
      Object.assign(state.deid, old.deid || {{}});
      Object.assign(state.dnotes, old.dnotes || {{}});
      localStorage.setItem(LS_KEY, JSON.stringify(state));
    }}
  }}
}}
if (!Array.isArray(state.hist1)) state.hist1 = Object.keys(state.pairs || {{}}).filter(k => !!state.pairs[k]);
if (!Array.isArray(state.hist2)) state.hist2 = Object.keys(state.deid || {{}}).filter(k => !!state.deid[k]);
let curTab = 1, curPId = null, curCId = null;

function save() {{ localStorage.setItem(LS_KEY, JSON.stringify(state)); }}
function filtPairs() {{
  const st = document.getElementById("f1-status").value, si = document.getElementById("f1-site").value;
  return RAW.pairs.filter(p => (si === "all" || p.site_code === si) && (st === "all" || (st === "reviewed" ? !!state.pairs[p.pair_id] : !state.pairs[p.pair_id])));
}}
function filtCrops() {{
  const st = document.getElementById("f2-status").value, si = document.getElementById("f2-site").value;
  return RAW.deid_crops.filter(c => (si === "all" || c.site_code === si) && (st === "all" || (st === "reviewed" ? !!state.deid[c.crop_uid] : !state.deid[c.crop_uid])));
}}
function render() {{
  document.getElementById("s-pairs").textContent = Object.values(state.pairs).filter(Boolean).length + "/" + RAW.pairs.length;
  document.getElementById("s-crops").textContent = Object.values(state.deid).filter(Boolean).length + "/" + RAW.deid_crops.length;
  if (curTab === 1) {{
    const lst = filtPairs();
    if (!lst.length) {{
      document.getElementById("p1-idx").textContent = "0 / 0";
      document.getElementById("p1-cards").classList.add("hidden");
      ["v-same", "v-diff", "v-unsure"].forEach(bid => document.getElementById(bid).classList.remove("chosen"));
      return;
    }}
    document.getElementById("p1-cards").classList.remove("hidden");
    let idx = lst.findIndex(x => x.pair_id === curPId);
    if (idx < 0) {{ idx = 0; curPId = lst[0].pair_id; }}
    const p = lst[idx], v = state.pairs[p.pair_id] || "待审";
    [["v-same", "same"], ["v-diff", "diff"], ["v-unsure", "unsure"]].forEach(([bid, val]) => document.getElementById(bid).classList.toggle("chosen", state.pairs[p.pair_id] === val));
    document.getElementById("p1-idx").textContent = `[${{idx+1}}/${{lst.length}}] · ${{p.site_code}} · ${{p.pair_id}} · ${{v}}`;
    document.getElementById("p1-dt").textContent = `Δt = ${{p.dt_s}}s`;
    document.getElementById("p1-note").value = state.pnotes[p.pair_id] || "";
    const tidA = (p.seq_a.match(/__(t[0-9]+)[.]jpg$/) || ["", ""])[1];
    const tidB = (p.seq_b.match(/__(t[0-9]+)[.]jpg$/) || ["", ""])[1];
    document.getElementById("pa-meta").textContent = `A · ${{p.label_a}} (${{p.cam_a}}${{tidA ? " #" + tidA : ""}}) · ${{p.scr_a}}`;
    document.getElementById("pb-meta").textContent = `B · ${{p.label_b}} (${{p.cam_b}}${{tidB ? " #" + tidB : ""}}) · ${{p.scr_b}}`;
    document.getElementById("pa-seq").src = p.seq_a; document.getElementById("pa-ctx").src = p.ctx_a;
    document.getElementById("pb-seq").src = p.seq_b; document.getElementById("pb-ctx").src = p.ctx_b;
  }} else {{
    const lst = filtCrops();
    if (!lst.length) {{
      document.getElementById("p2-idx").textContent = "0 / 0";
      ["d-1", "d-2", "d-3", "d-4"].forEach(bid => document.getElementById(bid).classList.remove("chosen"));
      return;
    }}
    let idx = lst.findIndex(x => x.crop_uid === curCId);
    if (idx < 0) {{ idx = 0; curCId = lst[0].crop_uid; }}
    const c = lst[idx], v = state.deid[c.crop_uid] || "待审";
    [["d-1", "pass_masked"], ["d-2", "minor_edge_nonidentifiable"], ["d-3", "miss_identifiable"], ["d-4", "no_visible_head"], ["d-5", "misplaced_nonface"]].forEach(([bid, val]) => document.getElementById(bid).classList.toggle("chosen", state.deid[c.crop_uid] === val));
    document.getElementById("p2-idx").textContent = `[${{idx+1}}/${{lst.length}}] · ${{c.site_code}} · ${{c.crop_uid}} · ${{v}}`;
    document.getElementById("p2-meta").textContent = `${{c.label}} (${{c.cam}}) · cell ${{c.cell_idx+1}}/${{c.k}}`;
    document.getElementById("p2-note").value = state.dnotes[c.crop_uid] || "";
    document.getElementById("d-ctx").src = c.ctx_full;
    drawSlice("c-5pt", c.seq_5pt, c.cell_idx);
    drawSlice("c-full", c.seq_full, c.cell_idx);
  }}
}}
function drawSlice(cid, url, cIdx) {{
  const cvs = document.getElementById(cid), ctx = cvs.getContext("2d");
  ctx.clearRect(0, 0, 112, 224);
  const im = new Image();
  im.onload = () => ctx.drawImage(im, cIdx * 112, 0, 112, 224, 0, 0, 112, 224);
  im.src = url;
}}
function setPairVerdict(v) {{
  const before = filtPairs(), i = before.findIndex(x => x.pair_id === curPId);
  if (i < 0) return;
  state.hist1 = (state.hist1 || []).filter(x => x !== curPId);
  state.hist1.push(curPId);
  state.pairs[curPId] = v; save();
  const after = filtPairs();
  if (after.length) curPId = (document.getElementById("f1-status").value === "unreviewed" ? after[Math.min(i, after.length-1)] : (before[i+1] || after[0])).pair_id;
  render();
}}
function setCropVerdict(v) {{
  const before = filtCrops(), i = before.findIndex(x => x.crop_uid === curCId);
  if (i < 0) return;
  state.hist2 = (state.hist2 || []).filter(x => x !== curCId);
  state.hist2.push(curCId);
  state.deid[curCId] = v; save();
  const after = filtCrops();
  if (after.length) curCId = (document.getElementById("f2-status").value === "unreviewed" ? after[Math.min(i, after.length-1)] : (before[i+1] || after[0])).crop_uid;
  render();
}}
function undoPair() {{
  let lastId = null;
  while ((state.hist1 || []).length) {{
    const cand = state.hist1.pop();
    if (state.pairs[cand]) {{ lastId = cand; break; }}
  }}
  if (!lastId) {{
    const ks = Object.keys(state.pairs || {{}}).filter(k => !!state.pairs[k]);
    if (ks.length) lastId = ks[ks.length - 1];
  }}
  if (!lastId) return;
  delete state.pairs[lastId];
  const stEl = document.getElementById("f1-status"), siEl = document.getElementById("f1-site");
  if (stEl.value === "reviewed") stEl.value = "unreviewed";
  const item = RAW.pairs.find(x => x.pair_id === lastId);
  if (item && siEl.value !== "all" && siEl.value !== item.site_code) siEl.value = "all";
  curPId = lastId;
  save(); render();
}}
function undoCrop() {{
  let lastId = null;
  while ((state.hist2 || []).length) {{
    const cand = state.hist2.pop();
    if (state.deid[cand]) {{ lastId = cand; break; }}
  }}
  if (!lastId) {{
    const ks = Object.keys(state.deid || {{}}).filter(k => !!state.deid[k]);
    if (ks.length) lastId = ks[ks.length - 1];
  }}
  if (!lastId) return;
  delete state.deid[lastId];
  const stEl = document.getElementById("f2-status"), siEl = document.getElementById("f2-site");
  if (stEl.value === "reviewed") stEl.value = "unreviewed";
  const item = RAW.deid_crops.find(x => x.crop_uid === lastId);
  if (item && siEl.value !== "all" && siEl.value !== item.site_code) siEl.value = "all";
  curCId = lastId;
  save(); render();
}}
function step(d) {{
  if (curTab === 1) {{ const l = filtPairs(); if (!l.length) return; curPId = l[Math.max(0, Math.min(l.length-1, l.findIndex(x => x.pair_id === curPId) + d))].pair_id; }}
  else {{ const l = filtCrops(); if (!l.length) return; curCId = l[Math.max(0, Math.min(l.length-1, l.findIndex(x => x.crop_uid === curCId) + d))].crop_uid; }}
  render();
}}
document.getElementById("t1-btn").onclick = () => {{ curTab = 1; document.getElementById("t1-btn").classList.add("active"); document.getElementById("t2-btn").classList.remove("active"); document.getElementById("pane-t1").classList.remove("hidden"); document.getElementById("pane-t2").classList.add("hidden"); render(); }};
document.getElementById("t2-btn").onclick = () => {{ curTab = 2; document.getElementById("t2-btn").classList.add("active"); document.getElementById("t1-btn").classList.remove("active"); document.getElementById("pane-t2").classList.remove("hidden"); document.getElementById("pane-t1").classList.add("hidden"); render(); }};
document.getElementById("v-same").onclick = () => setPairVerdict("same");
document.getElementById("v-diff").onclick = () => setPairVerdict("diff");
document.getElementById("v-unsure").onclick = () => setPairVerdict("unsure");
document.getElementById("d-1").onclick = () => setCropVerdict("pass_masked");
document.getElementById("d-2").onclick = () => setCropVerdict("minor_edge_nonidentifiable");
document.getElementById("d-3").onclick = () => setCropVerdict("miss_identifiable");
document.getElementById("d-4").onclick = () => setCropVerdict("no_visible_head");
document.getElementById("d-5").onclick = () => setCropVerdict("misplaced_nonface");
document.getElementById("p1-undo").onclick = () => undoPair();
document.getElementById("p2-undo").onclick = () => undoCrop();
document.getElementById("p1-prev").onclick = () => step(-1); document.getElementById("p1-next").onclick = () => step(1);
document.getElementById("p2-prev").onclick = () => step(-1); document.getElementById("p2-next").onclick = () => step(1);
document.getElementById("f1-status").onchange = () => {{
  const st = document.getElementById("f1-status").value, l = filtPairs();
  if (st === "reviewed") {{
    const lastH = (state.hist1 || []).slice().reverse().find(id => l.some(x => x.pair_id === id));
    curPId = lastH || (l[l.length - 1] || {{}}).pair_id || null;
  }} else if (curPId && !l.some(x => x.pair_id === curPId)) {{
    const pos = RAW.pairs.findIndex(x => x.pair_id === curPId);
    const nxt = l.find(x => RAW.pairs.findIndex(y => y.pair_id === x.pair_id) >= pos);
    curPId = (nxt || l[0] || {{}}).pair_id || null;
  }}
  render();
}};
document.getElementById("f1-site").onchange = () => {{ curPId = null; render(); }};
document.getElementById("f2-status").onchange = () => {{
  const st = document.getElementById("f2-status").value, l = filtCrops();
  if (st === "reviewed") {{
    const lastH = (state.hist2 || []).slice().reverse().find(id => l.some(x => x.crop_uid === id));
    curCId = lastH || (l[l.length - 1] || {{}}).crop_uid || null;
  }} else if (curCId && !l.some(x => x.crop_uid === curCId)) {{
    const pos = RAW.deid_crops.findIndex(x => x.crop_uid === curCId);
    const nxt = l.find(x => RAW.deid_crops.findIndex(y => y.crop_uid === x.crop_uid) >= pos);
    curCId = (nxt || l[0] || {{}}).crop_uid || null;
  }}
  render();
}};
document.getElementById("f2-site").onchange = () => {{ curCId = null; render(); }};
document.getElementById("p1-note").oninput = e => {{ if (curPId) {{ state.pnotes[curPId] = e.target.value; save(); }} }};
document.getElementById("p2-note").oninput = e => {{ if (curCId) {{ state.dnotes[curCId] = e.target.value; save(); }} }};
document.getElementById("btn-exp").onclick = () => {{
  const out = {{
    schema: "r1_supplement_v1", deck_hash: DECK_HASH, exported_at: new Date().toISOString(),
    pairs: RAW.pairs.map(p => ({{ pair_id: p.pair_id, site_code: p.site_code, verdict: state.pairs[p.pair_id] || "", note: state.pnotes[p.pair_id] || "" }})),
    deid_audit: RAW.deid_crops.map(c => ({{ crop_uid: c.crop_uid, site_code: c.site_code, verdict: state.deid[c.crop_uid] || "", note: state.dnotes[c.crop_uid] || "" }}))
  }};
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 2)], {{ type: "application/json" }}));
  a.download = "verified_r1_supplement.json"; a.click();
}};
document.getElementById("btn-imp").onclick = () => document.getElementById("inp-imp").click();
document.getElementById("inp-imp").onchange = e => {{
  const f = e.target.files[0]; if (!f) return;
  const r = new FileReader();
  r.onload = ev => {{
    const j = JSON.parse(ev.target.result);
    (j.pairs || []).forEach(x => {{ if (x.verdict) state.pairs[x.pair_id] = x.verdict; if (x.note) state.pnotes[x.pair_id] = x.note; }});
    (j.deid_audit || []).forEach(x => {{ if (x.verdict) state.deid[x.crop_uid] = x.verdict; if (x.note) state.dnotes[x.crop_uid] = x.note; }});
    save(); render();
  }};
  r.readAsText(f);
}};
document.addEventListener("keydown", e => {{
  if (["INPUT","TEXTAREA","SELECT"].includes(e.target.tagName)) return;
  if (e.key === "z" || e.key === "Z" || e.key === "Backspace") {{
    e.preventDefault();
    if (curTab === 1) undoPair(); else undoCrop();
  }}
  else if (e.key === "ArrowLeft") step(-1);
  else if (e.key === "ArrowRight") step(1);
  else if (curTab === 1) {{
    if (e.key === "1") setPairVerdict("same"); else if (e.key === "2") setPairVerdict("diff"); else if (e.key === "3") setPairVerdict("unsure");
  }} else {{
    if (e.key === "1") setCropVerdict("pass_masked"); else if (e.key === "2") setCropVerdict("minor_edge_nonidentifiable");
    else if (e.key === "3") setCropVerdict("miss_identifiable"); else if (e.key === "4") setCropVerdict("no_visible_head"); else if (e.key === "5") setCropVerdict("misplaced_nonface");
  }}
}});
document.getElementById("f1-status").value = "unreviewed";
document.getElementById("f2-status").value = "unreviewed";
render();
</script>
</body>
</html>"""


def _cohen_kappa(y_true, y_pred, labels):
    """Compute observed agreement and Cohen's kappa over specified label list."""
    n = len(y_true)
    if n == 0:
        return None, None
    po = sum(1 for a, b in zip(y_true, y_pred) if a == b) / float(n)
    pe = 0.0
    for lb in labels:
        pa = sum(1 for a in y_true if a == lb) / float(n)
        pb = sum(1 for b in y_pred if b == lb) / float(n)
        pe += pa * pb
    kappa = (1.0 if abs(po - 1.0) < 1e-12 else 0.0) if pe >= 1.0 - 1e-12 else (po - pe) / (1.0 - pe)
    return round(po, 4), round(kappa, 4)


def ingest_r1_supplement(json_path, blind_key_path=None):
    """Ingest author's verified_r1_supplement.json, compute HT pair counts, de-id miss rates, & intra-rater kappa."""
    if blind_key_path is None:
        blind_key_path = os.path.join(R1_DIR, 'r1_supplement_blind_key.json')
    bk = json.load(open(blind_key_path, encoding='utf-8'))
    imp = json.load(open(json_path, encoding='utf-8'))
    assert imp.get('deck_hash') == bk.get('deck_hash'), 'deck_hash mismatch'

    p_map = {r['pair_id']: r for r in bk['pair_records']}
    c_map = {r['crop_uid']: r for r in bk['deid_records']}
    pair_res = []
    for x in (imp.get('pairs') or []):
        rk = p_map.get(x['pair_id'])
        if rk:
            pair_res.append({**rk, 'verdict': (x.get('verdict') or '').strip().lower()})
    deid_res = []
    for x in (imp.get('deid_audit') or []):
        ck = c_map.get(x['crop_uid'])
        if ck:
            deid_res.append({**ck, 'verdict': (x.get('verdict') or '').strip().lower()})

    deid_counts = {}
    for s in s3.SITES_ORDER:
        sub = [d for d in deid_res if d['site'] == s]
        deid_counts[s] = {
            'total': len(sub),
            'pass_masked': sum(1 for d in sub if d['verdict'] == 'pass_masked'),
            'minor_edge_nonidentifiable': sum(1 for d in sub if d['verdict'] == 'minor_edge_nonidentifiable'),
            'miss_identifiable': sum(1 for d in sub if d['verdict'] == 'miss_identifiable'),
            'no_visible_head': sum(1 for d in sub if d['verdict'] == 'no_visible_head'),
            'misplaced_nonface': sum(1 for d in sub if d['verdict'] == 'misplaced_nonface'),
        }

    # Intra-rater reliability on blinded test-retest slice (Option 2B)
    rt_rows = [r for r in pair_res if r.get('pool') == 'intra_rater_retest' and r.get('prior_verdict') in ('same', 'diff', 'unsure') and r.get('verdict') in ('same', 'diff', 'unsure')]
    po3, kap3 = _cohen_kappa([r['prior_verdict'] for r in rt_rows], [r['verdict'] for r in rt_rows], ('same', 'diff', 'unsure'))
    rt_bin = [r for r in rt_rows if r['prior_verdict'] in ('same', 'diff') and r['verdict'] in ('same', 'diff')]
    pob, kapb = _cohen_kappa([r['prior_verdict'] for r in rt_bin], [r['verdict'] for r in rt_bin], ('same', 'diff'))
    intra_rater = {
        'n_retest_total': len(rt_rows),
        'agreement_3way': po3,
        'cohen_kappa_3way': kap3,
        'n_retest_binary': len(rt_bin),
        'agreement_binary': pob,
        'cohen_kappa_binary': kapb,
    }
    return {'pair_records': pair_res, 'deid_counts': deid_counts, 'intra_rater_reliability': intra_rater}


def selftest():
    # 1. Test assoc_fit_self_isolated eliminates self-edge denominator dilution!
    pairs_mixed = [
        {'src': 'c01#0', 'dst': 'c01#0', 'n': 95, 'dt_s': [5.0] * 95},  # 95% self transitions!
        {'src': 'c01#0', 'dst': 'c02#0', 'n': 5, 'dt_s': [10.0] * 5},   # 5 cross transitions -> standard p=0.05 (at boundary), 100 vs 5 -> 5/100=0.05!
    ]
    cfg = {'min_trans': 3, 'min_trans_signed': 3, 'p_min': 0.05, 'k': 2, 'signed_share': 0.25}
    tp_std = assoc.fit([{'src': 'c01#0', 'dst': 'c01#0', 'n': 96, 'dt_s': [5.0] * 96},
                        {'src': 'c01#0', 'dst': 'c02#0', 'n': 4, 'dt_s': [10.0] * 4}], cfg)
    tp_iso = assoc_fit_self_isolated([{'src': 'c01#0', 'dst': 'c01#0', 'n': 96, 'dt_s': [5.0] * 96},
                                      {'src': 'c01#0', 'dst': 'c02#0', 'n': 4, 'dt_s': [10.0] * 4}], cfg)
    assert ('c01#0', 'c02#0') not in tp_std and ('c01#0', 'c02#0') in tp_iso
    assert abs(tp_iso[('c01#0', 'c02#0')].p - 1.0) < 1e-12

    # 2. Test Hamilton stratum allocator edge cases (including xian=1 under rem=112)
    assert _allocate_stratum_counts({'suhexi': 77, 'jinan_ch': 92, 'xian': 1}, 112) == {'suhexi': 51, 'jinan_ch': 60, 'xian': 1}
    assert _allocate_stratum_counts({'suhexi': 10, 'jinan_ch': 20, 'xian': 1}, 2) == {'xian': 1, 'suhexi': 1}
    assert _allocate_stratum_counts({'suhexi': 5}, 10) == {'suhexi': 5}

    # 3. Test find_threshold_for_target_links
    t_syn = pd.DataFrame({
        'tracklet_id': ['a1', 'b1', 'a2', 'b2', 'a3', 'b3'],
        'cam': ['c1', 'c2', 'c1', 'c2', 'c1', 'c2'],
        'f_start': [0, 20, 100, 120, 200, 220],
        'f_end': [10, 30, 110, 130, 210, 230],
    })
    S_syn = np.zeros((6, 6), dtype=float)
    S_syn[0, 1] = 0.95
    S_syn[2, 3] = 0.85
    S_syn[4, 5] = 0.70
    kthr, kls, _ = find_threshold_for_target_links(t_syn, S_syn, ['c1', 'c2'], 2)
    assert len(kls) == 2 and 0.70 < kthr <= 0.85, (kthr, kls)

    # 4. Test render_r1_supplement_html + zero leakage + PREV_KEYS migration + synthetic --ingest-r1 w/ kappa
    with tempfile.TemporaryDirectory() as td:
        p_str = json.dumps({
            'pairs': [{'pair_id': 'r1p_0001', 'site_code': 'site-SH', 'cam_a': 'c1', 'cam_b': 'c2', 'label_a': 'A', 'label_b': 'B',
                       'dt_s': 5.0, 'scr_a': '1', 'scr_b': '2', 'seq_a': 'a.jpg', 'ctx_a': 'ac.jpg', 'seq_b': 'b.jpg', 'ctx_b': 'bc.jpg'}],
            'deid_crops': [{'crop_uid': 'deid_0001', 'site_code': 'site-SH', 'cam': 'c1', 'label': 'A', 'cell_idx': 0, 'k': 1,
                            'seq_5pt': '5.jpg', 'seq_full': 'f.jpg', 'ctx_full': 'c.jpg'}],
        })
        h = render_r1_supplement_html(p_str, 'deadbeef1234')
        leak_pat = re.compile(
            r'em_bonus|em_gate|a01_full|puregate|lin_all|em_iso|em_full_iso|unlinked_cand|agreed_triad|kmatched|k_gate|k_add|intra_rater|retest|prior_verdict',
            re.I,
        )
        assert not leak_pat.search(h) and 'verified_r1_supplement.json' in h and 'r1_supp_f236c0236756' in h and 'd-5' in h and 'misplaced_nonface' in h
        bk_p = os.path.join(td, 'bk.json')
        imp_p = os.path.join(td, 'imp.json')
        json.dump({
            'deck_hash': 'deadbeef1234',
            'pair_records': [
                {'pair_id': 'r1p_0001', 'site': 'suhexi', 'pool': 'new_arm_disc', 'weight': 1.0},
                {'pair_id': 'r1p_0201', 'site': 'suhexi', 'pool': 'intra_rater_retest', 'weight': 0.0, 'prior_verdict': 'same'},
                {'pair_id': 'r1p_0202', 'site': 'jinan_ch', 'pool': 'intra_rater_retest', 'weight': 0.0, 'prior_verdict': 'diff'},
            ],
            'deid_records': [
                {'crop_uid': 'deid_0001', 'site': 'suhexi', 'tid': 't1', 'cell_idx': 0},
                {'crop_uid': 'deid_0002', 'site': 'jinan_ch', 'tid': 't2', 'cell_idx': 0},
            ],
        }, open(bk_p, 'w'))
        json.dump({
            'deck_hash': 'deadbeef1234',
            'pairs': [
                {'pair_id': 'r1p_0001', 'verdict': 'same', 'note': 'ok'},
                {'pair_id': 'r1p_0201', 'verdict': 'same', 'note': ''},
                {'pair_id': 'r1p_0202', 'verdict': 'diff', 'note': ''},
            ],
            'deid_audit': [
                {'crop_uid': 'deid_0001', 'verdict': 'pass_masked', 'note': ''},
                {'crop_uid': 'deid_0002', 'verdict': 'misplaced_nonface', 'note': ''},
            ],
        }, open(imp_p, 'w'))
        res = ingest_r1_supplement(imp_p, blind_key_path=bk_p)
        assert res['pair_records'][0]['verdict'] == 'same' and res['deid_counts']['suhexi']['pass_masked'] == 1
        assert res['deid_counts']['jinan_ch']['misplaced_nonface'] == 1
        assert res['intra_rater_reliability']['cohen_kappa_binary'] == 1.0 and res['intra_rater_reliability']['n_retest_total'] == 2
    print('selftest ok')


def main():
    os.makedirs(R1_DIR, exist_ok=True)
    m4, m3 = s3.load_configs()
    neg_mtmmc = s3.load_mtmmc_tune_neg_cosines()
    emp_by_site = {
        s: json.load(open(os.path.join(REPORTS_V1_DIR, f'camera_adjacency_empirical_{s}.json'), encoding='utf-8'))
        for s in s3.SITES_ORDER
    }
    v_by_site = _load_combined_verdicts_by_site()

    print('[1/5] Running raw Stage-1 vs cleaned baseline + em_full_iso + puregate + K-matched + heuristic...', flush=True)
    df_raw, df_ext, df_heur, pc_triad, new_s2, new_pc, tr_pc, feat_pc, regs_pc, meta_pc = run_raw_vs_cleaned_and_iso_extensions(
        m4, m3, neg_mtmmc, emp_by_site, v_by_site
    )
    df_raw.to_csv(os.path.join(R1_DIR, 'r1_site_raw_vs_cleaned_baseline.csv'), index=False)
    df_ext.to_csv(os.path.join(R1_DIR, 'r1_site_self_iso_and_puregate.csv'), index=False)
    df_heur.to_csv(os.path.join(R1_DIR, 'r1_id_free_heuristic.csv'), index=False)

    print('[2/5] Running 60/120/180/240/300s horizon sweep + B=5000 tracklet-cluster tau CI + clock gap stats...', flush=True)
    df_hz = run_horizon_tau_ci_and_clock_gaps(m4, m3, neg_mtmmc, emp_by_site)
    df_hz.to_csv(os.path.join(R1_DIR, 'r1_site_horizon_and_tau_ci.csv'), index=False)

    print('[3/5] Running Delta-5 site K-matched 5-min block & cam-pair CI + AUD-11 + R3-m9 checks...', flush=True)
    df_kci = run_site_kmatched_bootstrap_aud11_and_r3m9(m4, m3, neg_mtmmc, emp_by_site, v_by_site, new_s2)
    df_kci.to_csv(os.path.join(R1_DIR, 'r1_site_kmatched_and_ci.csv'), index=False)

    print('[4/5] Generating consolidated blinded review_r1_supplement.html (+ K-matched & 30 retest)...', flush=True)
    bk_out, html_p = build_blinded_r1_html_and_key(pc_triad, new_s2, new_pc, tr_pc, feat_pc, regs_pc, meta_pc, v_by_site)

    print('[5/5] Writing wp2b_site_summary.md...', flush=True)
    lines = [
        f'# WP2b + Delta-5/6 Site Dataset De-ID, K-Matched & Extended Summary (`{dt.datetime.now():%Y-%m-%d %H:%M}`)',
        '',
        '## 1. Raw vs Cleaned Baseline (`r1_site_raw_vs_cleaned_baseline.csv`)',
    ]
    for r in df_raw[df_raw['method'] == 'em_full'].itertuples():
        lines.append(f'- `{r.site} {r.clean_stage}`: `n_tracks={r.n_tracks}`, `em_full_F1={r.undir_f1:.3f}`, `spec={r.specificity:.3f}`, `a01/add/gate={r.a01_full_links}/{r.em_bonus_full_links}/{r.em_gatea_full_links}`')
    lines += ['', '## 2. Self-Edge Isolation, Pure Gate, Matched Threshold & K-Matched (`stage2_cleaned`)']
    for r in df_ext[(df_ext['stage'] == 'stage2_cleaned') & (df_ext['arm'].isin([
        'a01_full', 'a01_win180_full', 'em_bonus_full', 'em_bonus_k_gate_full', 'em_bonus_matched_full',
        'em_gatea_full', 'em_gatea_k_add_full', 'em_puregate_full', 'em_bonus_full_iso', 'em_bonus_iso_k_gateiso_full', 'em_gatea_full_iso',
    ]))].itertuples():
        lines.append(f'- `{r.site} {r.arm}` (`ms={r.min_score}`): `topo_F1={r.topo_undir_f1:.3f}` (`spec={r.topo_spec:.3f}`), `links={r.n_pred_handoff_links}`, `known_TP={r.known_same_tp}`, `known_FP={r.known_diff_fp}`')
    lines += ['', '## 3. Pooled 5-min Block Bootstrap CI & K-Matched Contrasts (`r1_site_kmatched_and_ci.csv`)']
    for r in df_kci[(df_kci['kind'] == 'kmatched_contrast_ci') & (df_kci['site'] == 'pooled') & (df_kci['treatment'].isin(['known_only', 'lenient_unsure_as_same']))].itertuples():
        lines.append(
            f'- `pooled {r.treatment} {r.arm_a} vs {r.arm_b}` (`unseen={int(r.n_unseen)}`): '
            f'`dTP={r.delta_tp:+.0f}` (`5m CI [{r.tp_5m_ci95_lo:+.1f}, {r.tp_5m_ci95_hi:+.1f}]`, `cam_se={r.tp_campair_jack_se:.2f}`), '
            f'`dFP={r.delta_fp:+.0f}` (`5m CI [{r.fp_5m_ci95_lo:+.1f}, {r.fp_5m_ci95_hi:+.1f}]`, `cam_se={r.fp_campair_jack_se:.2f}`)'
        )
    lines += ['', '## 4. AUD-11 & R3-m9 Diagnostics']
    for r in df_kci[df_kci['kind'].isin(['aud11_check', 'r3m9_uncovered_clock_impact'])].itertuples():
        lines.append(f'- `{r.kind} {r.site} {r.arm_a}`: `val1={r.delta_tp}`, `val2={r.delta_fp}`, `{r.notes}`')
    lines += ['', '## 5. ID-Free Observable Selection Heuristic (`r1_id_free_heuristic.csv`)']
    for r in df_heur.itertuples():
        lines.append(f'- `{r.site}`: `self_share={r.self_edge_share:.3f}`, `n_cross_std={r.n_cross_cam_links_std}`, `n_cross_iso={r.n_cross_cam_links_iso}` -> `{r.selected_add_arm}` (`TP={r.selected_add_known_tp}, FP={r.selected_add_known_fp}` vs std `TP={r.std_add_known_tp}, FP={r.std_add_known_fp}`)')
    n_km = sum(1 for r in bk_out['pair_records'] if r['pool'] == 'kmatched_disc')
    n_rt = sum(1 for r in bk_out['pair_records'] if r['pool'] == 'intra_rater_retest')
    lines += ['', f'## 6. Consolidated Blinded Audit Deck Ready', f'- HTML: `{html_p}` (`Tab 1 = {bk_out["n_pairs"]} pairs` [orig<=200 + kmatched={n_km} + retest={n_rt}], `Tab 2 = {bk_out["n_deid_crops"]} crops`, `deck_hash = {bk_out["deck_hash"]}`)']
    out_md = os.path.join(R1_DIR, 'wp2b_site_summary.md')
    with open(out_md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'wrote {out_md}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--ingest-r1', type=str, default=None)
    args = ap.parse_args()
    if args.selftest:
        selftest()
    elif args.ingest_r1:
        res = ingest_r1_supplement(args.ingest_r1)
        print(json.dumps({'deid_counts': res['deid_counts'], 'intra_rater_reliability': res['intra_rater_reliability']}, indent=2))
    else:
        main()
