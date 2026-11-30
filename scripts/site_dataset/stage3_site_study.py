r"""Stage-3 Site Study (`site-study-v1`): Unsupervised topology inference & association on 3 construction sites.

Usage:
  PYTHONPATH=src;scripts python -P scripts/site_dataset/stage3_site_study.py --selftest
  PYTHONPATH=src;scripts python -P scripts/site_dataset/stage3_site_study.py
  PYTHONPATH=src;scripts python -P scripts/site_dataset/stage3_site_study.py --ingest-disagreements <json_path>

Strict Guardrails:
  - Never opens MTMMC test scenes (s14/s17/s19); reads only tune scenes (s10..s20) of m4-pred-v1 after SHA-256 verification.
  - Never reads NAS (F:\...) or displays/reads worker crop/frame images (exists/size checks only).
  - Never modifies tracked files in src/, scripts/m*.py, or configs/.
  - Calibrates all parameters (Regime F and Regime S) BEFORE opening any empirical site graph or verified pair JSON.
  - Strictly blinds review_stage3_disagreements.html (zero method names, scores, or prediction memberships exposed).
"""
from collections import defaultdict
import csv
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd
import yaml
from sklearn.mixture import GaussianMixture

# Ensure cnt and scripts helpers are importable
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_SCRIPTS_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(_SCRIPTS_DIR)
_SRC_DIR = os.path.join(_REPO_ROOT, 'src')
for _p in (_SRC_DIR, _SCRIPTS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import camera_pairs  # noqa: E402
from cnt import assoc, cho, evaluate, lin, nodes  # noqa: E402
from site_dataset import (  # noqa: E402
    DATASET_V1_DIR,
    FEATURES_V1_DIR,
    FMT,
    REPO_ROOT,
    REPORTS_V1_DIR,
    WINDOWS,
)

SITE_FPS = 5.0
MTMMC_FPS = 23.0
MTMMC_TUNE = ('s10', 's11', 's13', 's16', 's18', 's20')
MTMMC_MODEL = 'osnet_ain_x1_0_msmt17'
SITES_ORDER = ('suhexi', 'jinan_ch', 'xian')
EXPECTED_CLEAN_COUNTS = {'suhexi': 505, 'jinan_ch': 2330, 'xian': 461}
SPEC_PATH = os.path.join(REPORTS_V1_DIR, 'site_study_spec_20261128.md')
MANIFEST_M4_PRED = os.path.join(REPO_ROOT, 'reports', 'm4_pred_frontend_files_m4-pred-v1.csv')
PRECHECK_CALIB_CSV = os.path.join(REPO_ROOT, 'reports', 'construction_videos', 'site_precheck_calib_site-precheck-v1.csv')
TRIAD_ARMS = ('a01_full', 'em_bonus_full', 'em_gatea_full')
RANDOM_SEED = 20261128


class ScaledKdeEdge:
    """Matches scripts/m4_ablate.Scaled: KdeEdge normalized by its peak density on history dt."""

    def __init__(self, e):
        self.e, self.p, self.signed = e, e.p, e.signed
        self.peak = max(float(e.density(e.dt).max()), 1e-12)

    def score(self, gap_s):
        return self.e.score(gap_s) / self.peak


def bonus_score(A, g, lam):
    """Matches scripts/m4_ablate.bonus."""
    return np.where(A > 0, A + lam * g, 0.0)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


# =====================================================================
# 1. FPS-parameterized exact ports of m2_reference_topology, m4_em, m4_tune_lin, m4_run
# =====================================================================
def topo_at_fps(trs, cams, fps, nodes=False, self_loops=False, overlap=False):
    """Exact port of scripts/m2_reference_topology.topo with explicit fps parameter."""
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
    pairs = [
        {'src': a, 'dst': b, 'n': len(v), 'dt_s': [round(x / fps, 4) for x in sorted(v)]}
        for (a, b), v in sorted(pooled.items())
    ]
    return {
        'edges': [[p['src'], p['dst']] for p in pairs if p['n'] >= camera_pairs.MIN_TRANS],
        'pairs': pairs,
        'n_transitions': sum(p['n'] for p in pairs),
    }


def _apply_gap_window(t, S, fps, max_gap_s=None, min_gap_s=None):
    if max_gap_s is None and min_gap_s is None:
        return S
    fs = t.f_start.to_numpy()
    fe = t.f_end.to_numpy()
    dt = (fs[None, :] - fe[:, None]) / float(fps)
    mask = np.ones_like(S, dtype=bool)
    if max_gap_s is not None:
        mask &= (dt <= float(max_gap_s))
    if min_gap_s is not None:
        mask &= (dt >= float(min_gap_s))
    return np.where(mask, S, 0.0)


def em_scores_at_fps(t, tp, cams, feat, cfg, fps, lam=None):
    """Exact port of scripts/m4_em.scores with explicit fps parameter."""
    if lam is None:
        return assoc.scores(t, tp, cams, fps, feat, cfg['alpha'], (cfg['w_p'], cfg['w_t']))
    t, A = assoc.scores(t, None, cams, fps, feat, 1.0, reentry=cfg.get('reentry', False), overlap=cfg.get('overlap', False))
    return t, np.where(A > 0, A + lam * assoc.scores(t, tp, cams, fps, None, None, (cfg['w_p'], cfg['w_t']))[1], 0.0)


def em_fit_at_fps(hists, feats, cams, cfg, s0, s_e, n_iter, fps, lam=None, e0_max_gap_s=None, e0_min_gap_s=None):
    """Exact port of scripts/m4_em.fit with explicit fps and optional E0 physical horizon."""
    r, o = cfg.get('reentry', False), cfg.get('overlap', False)
    hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hists]
    o0 = o and cfg.get('e0_overlap', True)
    ids = []
    for h, f in zip(hc, feats):
        t0, A0 = assoc.scores(h, None, cams, fps, feat=f, alpha=1.0, reentry=r, overlap=o0)
        A0 = _apply_gap_window(t0, A0, fps, max_gap_s=e0_max_gap_s, min_gap_s=e0_min_gap_s)
        ids.append(assoc.link(t0, A0, s0))
    out = []
    for it in range(n_iter + 1):
        hp = [h.assign(gid=h.tracklet_id.map(i).to_numpy()) for h, i in zip(hc, ids)]
        tp = assoc.fit(topo_at_fps(hp, cams, fps, nodes=True, self_loops=r, overlap=o)['pairs'], cfg)
        out.append((tp, ids))
        if it < n_iter:
            ids = [assoc.link(*em_scores_at_fps(h, tp, cams, f, cfg, fps, lam), s_e) for h, f in zip(hc, feats)]
    return out


def lin_infer_at_fps(hists, feats, fps, cfg, pairs, max_gap_s=None):
    """Port of cnt.lin.infer adding optional upper gap horizon (0 < dt <= max_gap_s) on prematch pairs."""
    if max_gap_s is None:
        return lin.infer(hists, feats, fps, cfg, pairs)
    m = lin.prematch(hists, feats, fps, cfg, pairs)
    m = m[(m.dt > 0.0) & (m.dt <= float(max_gap_s))]
    zones, links = {}, {}
    for (A, B), g in m.groupby(['A', 'B']):
        best = None
        for (za, zb), z in g.groupby(['za', 'zb']):
            pos = z.dt.to_numpy()[z.dt.to_numpy() > 0]
            if len(pos) < cfg['n_min']:
                continue
            s = (
                -cfg['alpha'] * z.dist.mean()
                + cfg['beta'] * len(z)
                - cfg['gamma'] * z.dt.var(ddof=0) / cfg['var_unit_s'] ** 2
            )
            if best is None or s > best[0]:
                best = (s, za, zb, len(z), pos)
        if best is not None:
            s, za, zb, n, pos = best
            zones[(za, zb)] = lin.KdeEdge(pos, cfg['kde_bw_s'], cfg['rho'])
            links[(A, B)] = {
                'zone_pair': f'{za}->{zb}',
                'score': float(s),
                'n_pair': int(n),
                'n_pos': len(pos),
                'dt_median': float(np.median(pos)),
            }
    return zones, links


def fit_nodes_capped(hist_ep, max_k_fn=None):
    """Fit entry/exit GMM per camera with optional K_max cap (K >= 2; cap <= 1 -> 1 node '<cam>#0')."""
    t = pd.concat(hist_ep, ignore_index=True)
    gms = {}
    for cam, g in t.groupby('cam'):
        X = np.vstack([g[['sx', 'sy']].to_numpy(), g[['ex', 'ey']].to_numpy()])
        if max_k_fn is None:
            k_cap = 10
        elif callable(max_k_fn):
            k_cap = int(max_k_fn(cam, len(X)))
        else:
            k_cap = int(max_k_fn.get(cam, 10))
        if k_cap <= 1 or len(X) <= 2:
            continue  # cnt.nodes.label assigns '<cam>#0'
        fits = [
            GaussianMixture(k, covariance_type='full', max_iter=100, tol=1e-3, random_state=0).fit(X)
            for k in range(2, min(10, k_cap) + 1)
            if k < len(X)
        ]
        if fits:
            gms[cam] = min(fits, key=lambda m: m.bic(X))
    return gms


def site_k_max(cam, n_endpoints):
    return min(4, max(1, int(n_endpoints) // 60))


# =====================================================================
# 2. Negative-control calibration (MTMMC tune m4-pred-v1 -> site tau_site)
# =====================================================================
def cho_s_to_cos(s):
    s_f = float(s)
    if s_f <= 0.0:
        return -1.0
    if s_f >= 1.0:
        return 1.0
    return float(1.0 - 0.5 * (-math.log(s_f)) ** 2)


def cos_to_cho_s(c):
    return float(math.exp(-math.sqrt(max(0.0, 2.0 - 2.0 * float(c)))))


def same_cam_neg_cosines(tr, feat_df, overlap_s=2.0):
    """Unlabeled same-camera temporally overlapping (>= overlap_s) tracklet pairs, matching site_precheck.py."""
    sims = []
    t0 = tr['t0'].to_numpy(dtype=float)
    t1 = tr['t1'].to_numpy(dtype=float)
    F = feat_df.loc[tr['tracklet_id']].to_numpy(dtype=np.float32)
    cam_arr = tr['cam'].to_numpy()
    for c in sorted(set(cam_arr)):
        ix = np.flatnonzero(cam_arr == c)
        if len(ix) < 2:
            continue
        ov = np.minimum.outer(t1[ix], t1[ix]) - np.maximum.outer(t0[ix], t0[ix])
        a, b = np.nonzero(np.triu(ov >= overlap_s, 1))
        if len(a):
            sims.append(np.einsum('ij,ij->i', F[ix[a]], F[ix[b]]))
    return np.concatenate(sims).astype(np.float64) if sims else np.array([], dtype=np.float64)


def load_mtmmc_tune_neg_cosines(manifest_path=MANIFEST_M4_PRED, precheck_csv=PRECHECK_CALIB_CSV):
    """Read ONLY MTMMC tune scenes (s10..s20) after SHA-256 check; verify exact match to site-precheck-v1."""
    man = pd.read_csv(manifest_path).set_index('file')['sha256'].to_dict()
    all_neg = []
    for s in MTMMC_TUNE:
        rel_tr = f'data/derived/{s}/pred_m4-pred-v1/tracklets.csv'
        rel_mp = f'data/derived/{s}/pred_m4-pred-v1/map.csv'
        rel_npy = f'data/features/{s}/{MTMMC_MODEL}_pred_m4-pred-v1.npy'
        rel_ids = f'data/features/{s}/{MTMMC_MODEL}_pred_m4-pred-v1_ids.txt'
        for rel in (rel_tr, rel_mp, rel_npy, rel_ids):
            assert rel in man, f'missing in manifest: {rel}'
            full = os.path.join(REPO_ROOT, rel.replace('/', os.sep))
            assert os.path.isfile(full), f'missing file: {full}'
            assert sha256_file(full) == man[rel], f'sha256 mismatch: {rel}'

        tr = pd.read_csv(os.path.join(REPO_ROOT, rel_tr.replace('/', os.sep)))
        F = np.load(os.path.join(REPO_ROOT, rel_npy.replace('/', os.sep)))
        ids = open(os.path.join(REPO_ROOT, rel_ids.replace('/', os.sep)), encoding='utf-8').read().split()
        assert ids == tr['tracklet_id'].tolist(), f'id mismatch in {s}'
        keep = np.isfinite(F[:, 0])
        tr = tr.loc[keep].reset_index(drop=True)
        F = F[keep]
        t_df = pd.DataFrame({
            'tracklet_id': tr['tracklet_id'],
            'cam': tr['cam'],
            't0': tr['f_start'] / MTMMC_FPS,
            't1': tr['f_end'] / MTMMC_FPS,
        })
        feat_df = pd.DataFrame(F, index=tr['tracklet_id'])
        all_neg.append(same_cam_neg_cosines(t_df, feat_df, overlap_s=2.0))

    neg = np.concatenate(all_neg)
    assert len(neg) == 155563, f'expected 155563 MTMMC tune neg pairs, got {len(neg)}'
    if os.path.isfile(precheck_csv):
        cal = pd.read_csv(precheck_csv)
        pooled = cal[cal['scene'] == 'pooled']
        for r in pooled.itertuples():
            share = float(np.mean(neg >= float(r.tau)))
            assert abs(share - float(r.neg_share)) < 1e-12, (r.tau, share, r.neg_share)
    return neg


def tau_site_from_neg(tau, neg_mtmmc, neg_site, lo=None, hi=0.95):
    """Quantile transfer clamped to [tau (or lo), 0.95]."""
    lo_b = float(tau if lo is None else lo)
    q = float(np.mean(neg_mtmmc >= float(tau)))
    if len(neg_site) == 0:
        return lo_b
    if q <= 0.0:
        raw = float(np.max(neg_site))
    elif q >= 1.0:
        raw = float(np.min(neg_site))
    else:
        raw = float(np.quantile(neg_site, 1.0 - q))
    return float(min(float(hi), max(lo_b, raw)))


# =====================================================================
# 3. Unlabeled site loader & configuration regimes
# =====================================================================
def _ensure_stage2_clean_backup(data_root=DATASET_V1_DIR, feat_root=FEATURES_V1_DIR, reports_dir=REPORTS_V1_DIR):
    """Snapshot untouched post-Stage-2 clean tracklets/features/verdicts before Stage-3 edits mutate working files."""
    roster_csv = os.path.join(reports_dir, 'roster_v2_confirmed.csv')
    if os.path.isfile(roster_csv):
        roster = [r for r in csv.DictReader(open(roster_csv, encoding='utf-8-sig')) if r['status'] == 'active']
        for r in roster:
            wid, cam = r['window_id'], r['camera']
            tdir = os.path.join(data_root, wid, 'tracklets')
            bk_tdir = os.path.join(tdir, 'stage2_clean_backup')
            for fn in (f'tracklets_{cam}.csv', f'seq_meta_{cam}.json', f'done_{cam}.json'):
                src, dst = os.path.join(tdir, fn), os.path.join(bk_tdir, fn)
                if os.path.isfile(src) and not os.path.isfile(dst):
                    os.makedirs(bk_tdir, exist_ok=True)
                    shutil.copy2(src, dst)
            fdir = os.path.join(feat_root, wid)
            bk_fdir = os.path.join(fdir, 'stage2_clean_backup')
            for fn in (f'osnet_ain_x1_0_msmt17_{cam}.npy', f'osnet_ain_x1_0_msmt17_{cam}_ids.txt'):
                src, dst = os.path.join(fdir, fn), os.path.join(bk_fdir, fn)
                if os.path.isfile(src) and not os.path.isfile(dst):
                    os.makedirs(bk_fdir, exist_ok=True)
                    shutil.copy2(src, dst)
    for site in SITES_ORDER:
        vp = os.path.join(data_root, f'verified_transitions_{site}.json')
        bk_vp = os.path.join(data_root, f'verified_transitions_{site}.stage2_backup.json')
        if os.path.isfile(vp) and not os.path.isfile(bk_vp):
            shutil.copy2(vp, bk_vp)


def load_site_unlabeled(
    site, data_root=DATASET_V1_DIR, feat_root=FEATURES_V1_DIR, reports_dir=REPORTS_V1_DIR,
    strict_expected_counts=True, tracklet_subdir='', feat_subdir='',
):
    """Load cleaned keep==True site tracklets and OSNet features strictly without reading labels/verdicts."""
    roster_csv = os.path.join(reports_dir, 'roster_v2_confirmed.csv')
    roster = [r for r in csv.DictReader(open(roster_csv, encoding='utf-8-sig')) if r['status'] == 'active' and r['site'] == site]
    w_info = [w for w in WINDOWS if w['site'] == site]
    assert len(w_info) == 1, f'expected 1 active window for {site}, got {len(w_info)}'
    win = w_info[0]
    wid = win['window_id']

    tr_parts, F_parts = [], []
    cam_labels = {}
    resolutions = {}
    for r in sorted(roster, key=lambda x: x['camera']):
        cam = r['camera']
        cam_labels[cam] = r['cam_label_cn']
        tdir_base = os.path.join(data_root, wid, 'tracklets')
        fdir_base = os.path.join(feat_root, wid)
        tdir = os.path.join(tdir_base, tracklet_subdir) if tracklet_subdir else tdir_base
        fdir = os.path.join(fdir_base, feat_subdir) if feat_subdir else fdir_base
        tr_p = os.path.join(tdir, f'tracklets_{cam}.csv')
        done_p = os.path.join(tdir, f'done_{cam}.json')
        if not os.path.isfile(done_p):
            done_p = os.path.join(tdir_base, f'done_{cam}.json')
        npy_p = os.path.join(fdir, f'osnet_ain_x1_0_msmt17_{cam}.npy')
        ids_p = os.path.join(fdir, f'osnet_ain_x1_0_msmt17_{cam}_ids.txt')

        done = json.load(open(done_p, encoding='utf-8'))
        img_w = float(done.get('img_w') or 1920)
        img_h = float(done.get('img_h') or 1080)
        resolutions[cam] = (int(img_w), int(img_h))

        tr_c = pd.read_csv(tr_p)
        F_c = np.load(npy_p)
        ids_c = open(ids_p, encoding='utf-8').read().split()
        ge5_ids = tr_c.loc[tr_c['n_boxes'] >= 5, 'tracklet_id'].tolist()
        assert F_c.shape == (len(ge5_ids), 512) and ids_c == ge5_ids, (wid, cam)
        f_map = {tid: F_c[i] for i, tid in enumerate(ids_c)}

        kept = tr_c[tr_c['keep'].astype(bool)].copy()
        if len(kept) == 0:
            continue
        F_k = np.stack([f_map[tid] for tid in kept['tracklet_id']]).astype(np.float32)
        ok = np.isfinite(F_k[:, 0])
        assert ok.all(), f'non-finite feature in kept tracklets of {wid}/{cam}'
        assert np.isfinite(F_k).all() and np.allclose(np.linalg.norm(F_k, axis=1), 1.0, atol=1e-4)

        kept['f_start'] = kept['g_start'].astype(int)
        kept['f_end'] = kept['g_end'].astype(int)
        kept['entry_xn'] = kept['entry_fx'].astype(float) / img_w
        kept['entry_yn'] = kept['entry_fy'].astype(float) / img_h
        kept['exit_xn'] = kept['exit_fx'].astype(float) / img_w
        kept['exit_yn'] = kept['exit_fy'].astype(float) / img_h
        kept['gid'] = -1
        # Sanity check grid correspondence
        assert np.allclose((kept['f_end'] - kept['f_start']) / SITE_FPS, kept['t1'] - kept['t0'], atol=0.05)

        tr_parts.append(kept.reset_index(drop=True))
        F_parts.append(F_k)

    tr_df = pd.concat(tr_parts, ignore_index=True)
    F_mat = np.vstack(F_parts).astype(np.float32)
    feat_df = pd.DataFrame(F_mat, index=tr_df['tracklet_id'])
    if strict_expected_counts and site in EXPECTED_CLEAN_COUNTS:
        assert len(tr_df) == EXPECTED_CLEAN_COUNTS[site], (site, len(tr_df))

    t_start_dt = dt.datetime.strptime(win['win_start'], FMT)
    t_end_dt = dt.datetime.strptime(win['win_end'], FMT)
    dur_min = (t_end_dt - t_start_dt).total_seconds() / 60.0
    meta = {
        'site': site,
        'window_id': wid,
        'cameras': sorted(r['camera'] for r in roster),
        'cam_labels': cam_labels,
        'resolutions': resolutions,
        'duration_min': round(dur_min, 4),
        'n_tracks': int(len(tr_df)),
    }
    return tr_df, feat_df, meta


def load_configs():
    with open(os.path.join(REPO_ROOT, 'configs', 'm4.yaml'), encoding='utf-8') as f:
        m4 = yaml.safe_load(f)
    with open(os.path.join(REPO_ROOT, 'configs', 'm3_oracle.yaml'), encoding='utf-8') as f:
        m3 = yaml.safe_load(f)
    return m4, m3


def build_site_regime_configs(m4, m3, neg_mtmmc, neg_site, dur_min):
    """Build Regime F (cams11), F16 (cams16), and S (unlabeled site-calibrated) dicts."""
    out = {}
    # Frozen factory regimes (cams11 primary, cams16 appendix)
    for rname, cs in (('F', 'cams11'), ('F16', 'cams16')):
        cho_cfg = {**m4['cho_fixed'], **m4['cho'][cs]}
        chow_cfg = {**cho_cfg, **m4['cho_wide']}
        lin_cfg = {**m4['lin_fixed'], **m4['lin'][cs]['all']}
        out[rname] = {
            'regime': rname,
            'camera_set_ref': cs,
            'k_max_fn': None,
            'cho': cho_cfg,
            'chow': chow_cfg,
            'lin_all': lin_cfg,
            'lin_max_gap_s': None,
            'em': {
                sn: {
                    **{k: m3[k] for k in ('min_trans', 'p_min', 'k', 'w_p', 'w_t', 'alpha')},
                    **m4['em_settings'][sn],
                    **m4['em'][cs][sn],
                    'e0_max_gap_s': None,
                    'e0_min_gap_s': None,
                }
                for sn in ('full', 'plain')
            },
            'min_score': dict(m4['min_score'][cs]),
            'controls': {
                k: dict(v)
                for k, v in m4['controls'][cs].items()
                if k != 'a00' and not k.startswith('oracle_') and not k.startswith('lin_gt_')
            },
        }

    # Regime S: Unlabeled Site-Scale Calibration starting from cams11 structure
    cs = 'cams11'
    n_min_dur = max(2, int(round(3.0 * float(dur_min) / 60.0)))
    n_min_signed = max(3, n_min_dur + 1)

    t_80 = tau_site_from_neg(0.80, neg_mtmmc, neg_site)
    t_75 = tau_site_from_neg(0.75, neg_mtmmc, neg_site)
    t_85 = tau_site_from_neg(0.85, neg_mtmmc, neg_site)
    d_full = t_85 - 0.85
    d_plain = t_80 - 0.80

    cho_theta_cos = cho_s_to_cos(m4['cho'][cs]['theta_sim'])
    cho_theta_cos_site = tau_site_from_neg(cho_theta_cos, neg_mtmmc, neg_site)
    cho_theta_site = cos_to_cho_s(cho_theta_cos_site)

    cho_ms_cos = cho_s_to_cos(m4['min_score'][cs]['cho'])
    cho_ms_site = cos_to_cho_s(tau_site_from_neg(cho_ms_cos, neg_mtmmc, neg_site))
    chow_ms_cos = cho_s_to_cos(m4['min_score'][cs]['chow'])
    chow_ms_site = cos_to_cho_s(tau_site_from_neg(chow_ms_cos, neg_mtmmc, neg_site))

    cho_s = {
        **m4['cho_fixed'],
        **m4['cho'][cs],
        'n_min': n_min_dur,
        'T_s': 180.0,
        'sigma_unit_s': 180.0,
        'theta_sim': round(cho_theta_site, 6),
    }
    chow_s = {**cho_s, **m4['cho_wide']}
    lin_s = {
        **m4['lin_fixed'],
        **m4['lin'][cs]['all'],
        'n_min': n_min_dur,
        'var_unit_s': 180.0,
        'pre_dist': round(1.0 - t_80, 6),
    }

    em_s = {
        'full': {
            'min_trans': n_min_dur,
            'p_min': m3['p_min'],
            'k': m3['k'],
            'w_p': m3['w_p'],
            'w_t': m3['w_t'],
            'alpha': m3['alpha'],
            **m4['em_settings']['full'],
            's0': round(t_80, 6),
            'lam': m4['em'][cs]['full']['lam'],
            'n_iter': m4['em'][cs]['full']['n_iter'],
            'e0_overlap': False,
            'signed_share': 0.25,
            'min_trans_signed': n_min_signed,
            'e0_max_gap_s': 180.0,
            'e0_min_gap_s': None,
        },
        'plain': {
            'min_trans': n_min_dur,
            'p_min': m3['p_min'],
            'k': m3['k'],
            'w_p': m3['w_p'],
            'w_t': m3['w_t'],
            'alpha': m3['alpha'],
            **m4['em_settings']['plain'],
            's0': round(t_75, 6),
            'lam': m4['em'][cs]['plain']['lam'],
            'n_iter': m4['em'][cs]['plain']['n_iter'],
            'e0_max_gap_s': 180.0,
            'e0_min_gap_s': None,
        },
    }

    min_score_s = {
        'cho': round(cho_ms_site, 6),
        'chow': round(chow_ms_site, 6),
        'lin_all': round(min(0.98, m4['min_score'][cs]['lin_all'] + d_plain), 6),
        'em_full': round(min(0.98, m4['min_score'][cs]['em_full'] + d_full), 6),
        'em_plain': round(min(0.98, m4['min_score'][cs]['em_plain'] + d_plain), 6),
    }

    ctrl_s = {}
    for name, c in m4['controls'][cs].items():
        if name == 'a00' or name.startswith('oracle_') or name.startswith('lin_gt_'):
            continue
        sn = name.rsplit('_', 1)[-1]
        d_shift = d_full if sn == 'full' else d_plain
        if name.startswith('a01_'):
            ctrl_s[name] = {'min_score': round(t_85 if sn == 'full' else t_80, 6)}
        elif '_gate_' in name or '_gatea_' in name:
            alp = float(c['alpha'])
            ctrl_s[name] = {
                'alpha': alp,
                'min_score': round(min(0.95, float(c['min_score']) + alp * d_shift), 6),
            }
        else:  # bonus controls
            ctrl_s[name] = {
                'lam': float(c['lam']),
                'min_score': round(min(0.98, float(c['min_score']) + d_shift), 6),
            }
    # Horizon-bounded A01 control logged in Regime S CSV
    ctrl_s['a01_win180_full'] = {'min_score': round(t_85, 6), 'max_gap_s': 180.0}

    neg_diag = {
        'n_neg_pairs': int(len(neg_site)),
        'neg_p98': round(float(np.quantile(neg_site, 0.98)), 6) if len(neg_site) else None,
        'neg_p99': round(float(np.quantile(neg_site, 0.99)), 6) if len(neg_site) else None,
        'neg_max': round(float(np.max(neg_site)), 6) if len(neg_site) else None,
        'tau_site_075': round(t_75, 6),
        'tau_site_080': round(t_80, 6),
        'tau_site_085': round(t_85, 6),
        'delta_full': round(d_full, 6),
        'delta_plain': round(d_plain, 6),
        'n_min_dur': n_min_dur,
        'min_trans_signed': n_min_signed,
    }

    out['S'] = {
        'regime': 'S',
        'camera_set_ref': cs,
        'k_max_fn': site_k_max,
        'cho': cho_s,
        'chow': chow_s,
        'lin_all': lin_s,
        'lin_max_gap_s': 180.0,
        'em': em_s,
        'min_score': min_score_s,
        'controls': ctrl_s,
        'calibration_diag': neg_diag,
    }
    return out


# =====================================================================
# 4. Run topology inference & association on a site / regime
# =====================================================================
def _kde_halfpeak_window(kde_edge, step_s=0.1):
    dt_arr = np.asarray(kde_edge.dt, dtype=float)
    hi_grid = max(float(dt_arr.max()) + 4.0 * kde_edge.bw, 1.0)
    g = np.arange(0.0, hi_grid + step_s, step_s)
    d = kde_edge.density(g)
    pk = float(d.max())
    m = (d >= 0.5 * pk) & (d >= kde_edge.rho)
    if not m.any():
        return float(dt_arr.min()), float(dt_arr.max())
    return float(g[m].min()), float(g[m].max())


def _collapse_cam_windows(method_name, zones, raw_links=None):
    """Collapse zone-level timing models into per-directed-camera-pair [lo, hi] windows."""
    by_dir = defaultdict(list)
    for (za, zb), edge in (zones or {}).items():
        ca, cb = za.split('#')[0], zb.split('#')[0]
        if ca == cb:
            continue
        if method_name.startswith('lin'):
            lo, hi = _kde_halfpeak_window(edge)
        else:
            lo, hi = float(edge.lo), float(edge.hi)
        by_dir[(ca, cb)].append((lo, hi))
    if raw_links and method_name in ('cho', 'chow'):
        for (ca, cb), st in raw_links.items():
            if ca != cb and (ca, cb) not in by_dir and 'lo' in st and 'hi' in st:
                by_dir[(ca, cb)].append((float(st['lo']), float(st['hi'])))
    out = {}
    for (ca, cb), wins in by_dir.items():
        lo = min(x[0] for x in wins)
        hi = max(x[1] for x in wins)
        out[(ca, cb)] = {
            'lo': round(float(lo), 3),
            'hi': round(float(hi), 3),
            'center': round(0.5 * float(lo + hi), 3),
        }
    return out


def infer_topologies(tr_train, feat_train, cams, reg_cfg, fps=SITE_FPS):
    """Fit zone GMMs and run Cho, Chow, Lin(all), EM(full), EM(plain) strictly without labels."""
    gms = fit_nodes_capped( [tr_train], max_k_fn=reg_cfg['k_max_fn'])
    hc = [nodes.label(gms, tr_train)]
    hf = [feat_train]
    k_per_cam = {c: (int(gms[c].n_components) if c in gms else 1) for c in cams}

    res = {'gms': gms, 'hc': hc[0], 'k_per_cam': k_per_cam, 'topos': {}}

    # Cho 1.0s
    c_links, c_zones, c_log = cho.infer(hc, hf, fps, reg_cfg['cho'])
    res['topos']['cho'] = {
        'dir_links': sorted({(a, b) for (a, b) in c_links if a != b}),
        'zones': c_zones,
        'raw_links': c_links,
        'n_zone_links': len(c_zones),
        'n_iter': len(c_log),
        'cam_windows': _collapse_cam_windows('cho', c_zones, c_links),
        'tw': None,
    }

    # Chow 3.0s
    cw_links, cw_zones, cw_log = cho.infer(hc, hf, fps, reg_cfg['chow'])
    res['topos']['chow'] = {
        'dir_links': sorted({(a, b) for (a, b) in cw_links if a != b}),
        'zones': cw_zones,
        'raw_links': cw_links,
        'n_zone_links': len(cw_zones),
        'n_iter': len(cw_log),
        'cam_windows': _collapse_cam_windows('chow', cw_zones, cw_links),
        'tw': None,
    }

    # Lin (all)
    all_pairs = [(a, b) for a in cams for b in cams if a != b]
    l_zones, l_links = lin_infer_at_fps(hc, hf, fps, reg_cfg['lin_all'], all_pairs, max_gap_s=reg_cfg['lin_max_gap_s'])
    res['topos']['lin_all'] = {
        'dir_links': sorted({(a, b) for (a, b) in l_links if a != b}),
        'zones': l_zones,
        'raw_links': l_links,
        'n_zone_links': len(l_zones),
        'n_iter': 1,
        'cam_windows': _collapse_cam_windows('lin_all', l_zones, None),
        'tw': None,
    }

    # EM (full, plain)
    for sn in ('full', 'plain'):
        ec = reg_cfg['em'][sn]
        tp, ids = em_fit_at_fps(
            hc, hf, cams, ec, ec['s0'], ec['s0'], ec['n_iter'], fps,
            lam=ec['lam'], e0_max_gap_s=ec.get('e0_max_gap_s'), e0_min_gap_s=ec.get('e0_min_gap_s'),
        )[-1]
        dir_cl = sorted({(a.split('#')[0], b.split('#')[0]) for a, b in tp if a.split('#')[0] != b.split('#')[0]})
        n_self = sum(1 for a, b in tp if a.split('#')[0] == b.split('#')[0])
        n_signed = sum(1 for e in tp.values() if e.signed)
        res['topos'][f'em_{sn}'] = {
            'dir_links': dir_cl,
            'zones': tp,
            'n_zone_links': len(tp),
            'n_self_edges': n_self,
            'n_signed_edges': n_signed,
            'n_iter': ec['n_iter'],
            'cam_windows': _collapse_cam_windows(f'em_{sn}', tp),
            'tw': (ec['w_p'], ec['w_t']),
        }
    return res


def extract_handoff_links_from_pid(tr_eval, pid_series, cams):
    """Return canonical unordered cross-camera adjacent pairs {frozenset_key: ordered_row}."""
    t_eval = tr_eval.assign(pid=tr_eval['tracklet_id'].map(pid_series))
    assert not t_eval['pid'].isna().any()
    adj = evaluate._adjacent_pairs(t_eval, 'pid', cams)
    out = {}
    for r in adj.itertuples():
        key = tuple(sorted((r.a, r.b)))
        out[key] = {'a': r.a, 'b': r.b, 'overlap': bool(r.overlap)}
    assert len(out) == len(adj), 'duplicate unordered pair in adjacent pairs'
    return out


def associate_arms(tr_eval, feat_eval, cams, gms, topos_bundle, reg_cfg, fps=SITE_FPS, arms_subset=None):
    """Run downstream association arms on tr_eval using learned gms & topos_bundle."""
    t = nodes.label(gms, tr_eval).reset_index(drop=True)
    X = feat_eval.loc[t['tracklet_id']].to_numpy()
    tops = topos_bundle['topos']

    A_cache = {}
    for sn in ('full', 'plain'):
        ec = reg_cfg['em'][sn]
        A_cache[sn] = assoc.scores(t, None, cams, fps, feat_eval, 1.0, reentry=ec['reentry'], overlap=ec['overlap'])[1]

    arms = {}
    # Competitor raw rows (always full set unless arms_subset restricts)
    todo_raw = ('cho', 'chow', 'lin_all') if arms_subset is None else [a for a in ('cho', 'chow', 'lin_all') if a in arms_subset]
    for rname in todo_raw:
        tp = tops[rname]['zones']
        G = assoc.gate(tp, t, fps)
        if rname in ('cho', 'chow'):
            S = (G > 0) * cho.sim(X)
        else:
            eps = reg_cfg['lin_all']['eps']
            S = (G > 0) * ((X @ X.T) + eps * G)
        thr = reg_cfg['min_score'][rname]
        ids = assoc.link(t, S, thr)
        pid = pd.Series(t['tracklet_id'].to_numpy(), index=t['tracklet_id']).where(~t['tracklet_id'].isin(ids.index).to_numpy()).fillna(ids.astype(str))
        arms[rname] = {
            'pid': pid,
            'links': extract_handoff_links_from_pid(t, pid, cams),
            'n_pred_clusters': int(pid.nunique()),
            'min_score': thr,
            'alpha_or_lam': '',
            'n_pairs_kept': int((S >= thr).sum()) if thr > 0 else int((S > 0).sum()),
        }

    # Controls + em_bonus_{full,plain} (note em_bonus_full == m4_run em_full)
    ctrl_specs = dict(reg_cfg['controls'])
    ctrl_specs['em_bonus_full'] = {'lam': reg_cfg['em']['full']['lam'], 'min_score': reg_cfg['min_score']['em_full']}
    ctrl_specs['em_bonus_plain'] = {'lam': reg_cfg['em']['plain']['lam'], 'min_score': reg_cfg['min_score']['em_plain']}

    for cname, c in ctrl_specs.items():
        if arms_subset is not None and cname not in arms_subset:
            continue
        if cname == 'a01_win180_full':
            sn = 'full'
            S = _apply_gap_window(t, A_cache[sn], fps, max_gap_s=c['max_gap_s'], min_gap_s=-15.0)
            thr = c['min_score']
            p_param = ''
        else:
            sn = cname.rsplit('_', 1)[-1]
            top_key = cname.rsplit('_', 2)[0] if not cname.startswith('a01_') else 'a01'
            if top_key == 'a01':
                S = A_cache[sn]
                p_param = ''
            elif top_key == 'em' and ('_gate_' in cname or '_gatea_' in cname):
                em_tp = tops[f'em_{sn}']
                _, S = assoc.scores(t, em_tp['zones'], cams, fps, feat_eval, float(c['alpha']), em_tp['tw'])
                p_param = float(c['alpha'])
            else:
                # bonus scoring
                if top_key == 'em':
                    tb = tops[f'em_{sn}']
                    g = assoc.gate(tb['zones'], t, fps, tb['tw'])
                elif top_key == 'lin_all':
                    tb = tops['lin_all']
                    g = assoc.gate({k: ScaledKdeEdge(v) for k, v in tb['zones'].items()}, t, fps)
                else:  # cho, chow
                    tb = tops[top_key]
                    g = assoc.gate(tb['zones'], t, fps)
                S = bonus_score(A_cache[sn], g, float(c['lam']))
                p_param = float(c['lam'])
            thr = float(c['min_score'])

        ids = assoc.link(t, S, thr)
        pid = pd.Series(t['tracklet_id'].to_numpy(), index=t['tracklet_id']).where(~t['tracklet_id'].isin(ids.index).to_numpy()).fillna(ids.astype(str))
        arms[cname] = {
            'pid': pid,
            'links': extract_handoff_links_from_pid(t, pid, cams),
            'n_pred_clusters': int(pid.nunique()),
            'min_score': thr,
            'alpha_or_lam': p_param,
            'n_pairs_kept': int((S >= thr).sum()) if thr > 0 else int((S > 0).sum()),
        }
    return arms


def run_cf2_triad(tr_df, feat_df, cams, reg_cfg, fps=SITE_FPS):
    """2-fold temporal cross-fit diagnostic for {a01_full, em_bonus_full, em_gatea_full}."""
    g_min, g_max = int(tr_df['g_start'].min()), int(tr_df['g_end'].max())
    f_mid = 0.5 * (g_min + g_max)
    h1 = tr_df[tr_df['f_end'] <= f_mid].reset_index(drop=True)
    h2 = tr_df[tr_df['f_end'] > f_mid].reset_index(drop=True)
    pooled_links = {arm: {} for arm in TRIAD_ARMS}
    for tr_fit, tr_ev in ((h1, h2), (h2, h1)):
        if len(tr_fit) == 0 or len(tr_ev) == 0:
            continue
        tb = infer_topologies(tr_fit, feat_df, cams, reg_cfg, fps=fps)
        arms = associate_arms(tr_ev, feat_df, cams, tb['gms'], tb, reg_cfg, fps=fps, arms_subset=set(TRIAD_ARMS))
        for arm in TRIAD_ARMS:
            pooled_links[arm].update(arms[arm]['links'])
    return pooled_links


# =====================================================================
# 5. Scoring against empirical reference graphs + Disagreement engine
# =====================================================================
def score_topology_vs_empirical(method_name, top_info, emp, cams):
    ref_undir = {tuple(sorted((e['cam_u'], e['cam_v']))) for e in emp['undirected_edges']}
    ref_rec2 = {tuple(sorted((e['cam_u'], e['cam_v']))) for e in emp['undirected_edges'] if int(e['n_same']) >= 2}
    ref_dir = {(e['src'], e['dst']) for e in emp['directed_edges']}

    pred_dir = {(a, b) for (a, b) in top_info['dir_links'] if a != b}
    pred_undir = {tuple(sorted((a, b))) for (a, b) in pred_dir}

    u_prf = evaluate.edge_prf(list(pred_undir), list(ref_undir))
    d_prf = evaluate.edge_prf(list(pred_dir), list(ref_dir))
    rec2_r = len(pred_undir & ref_rec2) / len(ref_rec2) if ref_rec2 else None

    all_pairs = {tuple(sorted((cams[i], cams[j]))) for i in range(len(cams)) for j in range(i + 1, len(cams))}
    null_pairs = all_pairs - ref_undir
    null_fp = len(pred_undir & null_pairs)
    specificity = (1.0 - null_fp / len(null_pairs)) if null_pairs else None

    # Transit-time alignment on shared directed edges
    wins = top_info.get('cam_windows') or {}
    emp_dir_map = {(e['src'], e['dst']): e for e in emp['directed_edges']}
    in_win, errs = [], []
    for edge_dir, w in wins.items():
        if edge_dir in emp_dir_map:
            med = float(emp_dir_map[edge_dir]['dt_median_s'])
            in_win.append(float(w['lo']) <= med <= float(w['hi']))
            errs.append(abs(float(w['center']) - med))

    return {
        'undir_tp': u_prf['tp'],
        'undir_fp': len(pred_undir - ref_undir),
        'undir_fn': len(ref_undir - pred_undir),
        'undir_pred': u_prf['n_pred'],
        'undir_ref': u_prf['n_ref'],
        'undir_p': round(u_prf['precision'], 4),
        'undir_r': round(u_prf['recall'], 4),
        'undir_f1': round(u_prf['f1'], 4),
        'rec2_recall': '' if rec2_r is None else round(rec2_r, 4),
        'rec2_hit': f'{len(pred_undir & ref_rec2)}/{len(ref_rec2)}' if ref_rec2 else '0/0',
        'dir_tp': d_prf['tp'],
        'dir_pred': d_prf['n_pred'],
        'dir_ref': d_prf['n_ref'],
        'dir_p': round(d_prf['precision'], 4),
        'dir_r': round(d_prf['recall'], 4),
        'dir_f1': round(d_prf['f1'], 4),
        'null_pairs': len(null_pairs),
        'null_fp': null_fp,
        'specificity': '' if specificity is None else round(specificity, 4),
        'n_zone_links': int(top_info['n_zone_links']),
        'n_self_edges': int(top_info.get('n_self_edges', 0)),
        'n_signed_edges': int(top_info.get('n_signed_edges', 0)),
        'shared_dir_win_n': len(in_win),
        'shared_dir_win_hit': round(float(np.mean(in_win)), 4) if in_win else '',
        'shared_dir_med_err_s': round(float(np.median(errs)), 3) if errs else '',
    }


def compute_pairwise_diff_metrics(link_sets, verdicts_map, weights_map=None, arms=TRIAD_ARMS):
    """Exact algebraic delta_TP and delta_FP on symmetric differences across ordered pairs (A, B)."""
    results = []
    weights_map = weights_map or {}
    for treatment in ('known_only', 'strict_unsure_as_diff', 'lenient_unsure_as_same'):
        for a in arms:
            for b in arms:
                if a == b:
                    continue
                pa = set(link_sets[a])
                pb = set(link_sets[b])
                only_a = pa - pb
                only_b = pb - pa
                sym_diff = only_a | only_b
                if not sym_diff:
                    results.append({
                        'treatment': treatment, 'arm_a': a, 'arm_b': b,
                        'n_only_a': 0, 'n_only_b': 0, 'n_sym_diff': 0, 'n_resolved': 0, 'n_unseen': 0,
                        'delta_tp_hat': 0.0, 'delta_fp_hat': 0.0, 'delta_tp_se': 0.0, 'delta_fp_se': 0.0,
                    })
                    continue

                dtp_terms, dfp_terms = [], []
                dtp_by_w, dfp_by_w = defaultdict(list), defaultdict(list)
                n_resolved, n_unseen = 0, 0
                for k in sym_diff:
                    sign = 1.0 if k in only_a else -1.0
                    v = verdicts_map.get(k, '')
                    w_info = weights_map.get(k, {'w': 1.0, 'n_pop': 1, 'n_samp': 1, 'stratum': 'direct'})
                    w = float(w_info['w'])
                    if v not in ('same', 'diff', 'unsure'):
                        n_unseen += 1
                        continue
                    n_resolved += 1
                    is_tp = (v == 'same') or (treatment == 'lenient_unsure_as_same' and v == 'unsure')
                    is_fp = (v == 'diff') or (treatment == 'strict_unsure_as_diff' and v == 'unsure')
                    ytp = sign * (1.0 if is_tp else 0.0)
                    yfp = sign * (1.0 if is_fp else 0.0)
                    dtp_terms.append(w * ytp)
                    dfp_terms.append(w * yfp)
                    st = w_info['stratum']
                    dtp_by_w[st].append((w, w_info['n_pop'], w_info['n_samp'], ytp))
                    dfp_by_w[st].append((w, w_info['n_pop'], w_info['n_samp'], yfp))

                def _se(by_st):
                    var = 0.0
                    for _, vals in by_st.items():
                        w0, N_h, n_h, _ = vals[0]
                        if n_h < N_h and n_h > 1:
                            ys = np.array([x[3] for x in vals], dtype=float)
                            s2 = float(np.var(ys, ddof=1))
                            var += (N_h ** 2) * (1.0 - n_h / N_h) * s2 / n_h
                    return math.sqrt(max(0.0, var))

                results.append({
                    'treatment': treatment,
                    'arm_a': a,
                    'arm_b': b,
                    'n_only_a': len(only_a),
                    'n_only_b': len(only_b),
                    'n_sym_diff': len(sym_diff),
                    'n_resolved': n_resolved,
                    'n_unseen': n_unseen,
                    'delta_tp_hat': round(float(sum(dtp_terms)), 4),
                    'delta_fp_hat': round(float(sum(dfp_terms)), 4),
                    'delta_tp_se': round(_se(dtp_by_w), 4),
                    'delta_fp_se': round(_se(dfp_by_w), 4),
                })
    return results


# =====================================================================
# 6. Blinded Disagreement Visual Matcher HTML Generator
# =====================================================================
BLIND_HTML_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>Stage-3 跨镜头分歧对盲审核对器 (Site-Study-v1)</title>
<style>
  :root { --bg:#0f141b; --card:#171e29; --line:#293548; --text:#e6edf5; --muted:#93a4b8;
          --green:#2ea043; --red:#da3633; --amber:#d29922; --blue:#388bfd; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif;
         background:var(--bg); color:var(--text); font-size:13px; }
  header { display:flex; align-items:center; justify-content:space-between; gap:12px; padding:10px 16px;
           background:#111722; border-bottom:1px solid var(--line); position:sticky; top:0; z-index:20; flex-wrap:wrap; }
  .title { font-size:15px; font-weight:700; }
  .stats { color:var(--muted); display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
  .badge { padding:2px 8px; border-radius:10px; background:#212b3a; color:var(--text); font-weight:600; font-size:12px; }
  .b-same { background:rgba(46,160,67,0.25); color:#7ee787; }
  .b-diff { background:rgba(218,54,51,0.22); color:#ffa198; }
  .b-unsure { background:rgba(210,153,34,0.22); color:#f2cc60; }
  .b-clean { background:rgba(56,139,253,0.22); color:#a5d6ff; }
  button, select, input { background:#212b3a; color:var(--text); border:1px solid #35455c; border-radius:6px;
                           padding:5px 10px; font-size:12px; cursor:pointer; }
  button:hover { border-color:var(--blue); }
  button.primary { background:#1f6feb; border-color:#388bfd; color:#fff; font-weight:600; }
  button.tab-btn { padding:6px 12px; font-weight:600; }
  button.tab-btn.active { background:#1f6feb; border-color:#58a6ff; color:#fff; }
  button.btn-same { background:#194b28; border-color:#2ea043; }
  button.btn-diff { background:#4b1b1d; border-color:#da3633; }
  button.btn-unsure { background:#4a3512; border-color:#d29922; }
  button.active-v { outline:2px solid #fff; font-weight:700; }
  .toolbar { display:flex; gap:8px; align-items:center; padding:8px 16px; background:var(--card);
             border-bottom:1px solid var(--line); flex-wrap:wrap; }
  .main { padding:14px 16px; max-width:1420px; margin:0 auto; }
  .panel { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px; }
  .pair-head { display:flex; justify-content:space-between; align-items:center; gap:10px; margin-bottom:10px; flex-wrap:wrap; }
  .gap-pill { font-size:14px; font-weight:700; padding:4px 12px; border-radius:14px; background:#1f2c3f; border:1px solid #3c5475; }
  .cards { display:grid; grid-template-columns:1fr 1fr; gap:12px; }
  @media (max-width: 900px) { .cards { grid-template-columns:1fr; } }
  .cam-card { background:#111722; border:1px solid var(--line); border-radius:8px; padding:10px; }
  .cam-card.card-dropped { border-color:var(--red); opacity:0.86; }
  .cam-title { font-size:14px; font-weight:700; margin-bottom:4px; }
  .cam-meta { color:var(--muted); margin-bottom:8px; font-size:12px; }
  .ctx-img { width:100%; height:auto; border-radius:6px; border:1px solid #303e52; cursor:zoom-in; display:block; background:#0b0e14; margin-top:8px; }
  .seq-box { border:1px solid #283447; background:#0d121a; border-radius:8px; padding:8px; }
  .seq-bar { display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:wrap; margin-bottom:6px; font-size:11px; }
  .seq-bar button { padding:2px 7px; font-size:11px; }
  .pill-warn { background:rgba(218,54,51,0.22); color:#ffa198; border:1px solid rgba(218,54,51,0.5); border-radius:6px; padding:2px 6px; font-weight:600; }
  .pill-ok { background:rgba(46,160,67,0.18); color:#7ee787; border:1px solid rgba(46,160,67,0.4); border-radius:6px; padding:2px 6px; }
  .pill-edit { background:rgba(56,139,253,0.22); color:#a5d6ff; border:1px solid rgba(56,139,253,0.45); border-radius:6px; padding:2px 6px; font-weight:600; }
  .seq-grid { display:grid; grid-template-columns:repeat(6, minmax(0, 1fr)); gap:6px; }
  .seq-grid.wide { grid-template-columns:repeat(auto-fill, minmax(100px, 1fr)); gap:8px; }
  .crop-card { background:#141b25; border:1px solid #2b394e; border-radius:6px; padding:3px; display:flex; flex-direction:column; gap:3px; position:relative; }
  .crop-card.is-outlier { border-color:#d29922; box-shadow:inset 0 0 0 1px rgba(210,153,34,0.4); }
  .crop-card.is-deleted { border-color:#da3633; opacity:0.42; }
  .crop-card.is-split { border-left:3px solid #58a6ff; }
  .crop-card.is-split-hint { border-left:2px dashed #d29922; }
  .crop-top { display:flex; justify-content:space-between; font-size:10px; color:var(--muted); padding:0 2px; }
  .crop-top .out-tag { color:#f2cc60; font-weight:700; }
  .seq-sprite { width:100%; aspect-ratio:1/2; background-repeat:no-repeat; border-radius:4px; position:relative; cursor:pointer; background-color:#22262e; }
  .del-badge { position:absolute; inset:0; background:rgba(160,24,24,0.55); display:flex; align-items:center; justify-content:center;
               color:#fff; font-weight:700; font-size:11px; border-radius:4px; text-shadow:0 1px 2px #000; }
  .split-tag { position:absolute; top:2px; left:2px; background:#1f6feb; color:#fff; font-size:9px; padding:1px 4px; border-radius:4px; font-weight:700; }
  .split-hint-tag { position:absolute; top:2px; left:2px; background:rgba(210,153,34,0.85); color:#111; font-size:9px; padding:1px 4px; border-radius:4px; font-weight:700; }
  .crop-acts { display:flex; gap:2px; justify-content:space-between; }
  .crop-acts button { flex:1; padding:1px 2px; font-size:10px; border-radius:4px; text-align:center; }
  .crop-acts button.act-on { background:#1f6feb; border-color:#58a6ff; color:#fff; font-weight:700; }
  .verdict-bar { display:flex; gap:10px; align-items:center; justify-content:center; margin-top:14px; flex-wrap:wrap; }
  .verdict-bar button { padding:9px 18px; font-size:14px; font-weight:700; }
  .aux-row { margin-top:10px; display:flex; gap:12px; align-items:center; justify-content:space-between; flex-wrap:wrap; color:var(--muted); }
  .lightbox { position:fixed; inset:0; background:rgba(0,0,0,0.88); display:none; align-items:center; justify-content:center; z-index:99; padding:20px; }
  .lightbox img, .lightbox canvas { max-width:95vw; max-height:92vh; border:2px solid #445; border-radius:8px; }
  .hidden { display:none !important; }
  .kbd { padding:1px 5px; border:1px solid #4a5a70; border-radius:4px; background:#0d1117; font-size:11px; color:#c9d6e4; }
</style>
</head>
<body>
<header>
  <div>
    <div class="title">Stage-3 跨镜头分歧对盲审与序列清洗器（仅目测判别是否同一工人）</div>
    <div style="font-size:11px;color:var(--muted);">
      盲审页: <span class="kbd">1</span> 同人 <span class="kbd">2</span> 不同 <span class="kbd">3</span> 不确定 <span class="kbd">←</span>/<span class="kbd">→</span> 翻页 |
      清洗页: <span class="kbd">1..9/0/-/=</span> 删/恢复帧 <span class="kbd">A</span> 一键删标红 <span class="kbd">X</span> 整条作废 <span class="kbd">Space</span> 下一条 |
      点击序列图直接剔除混入异人切片
    </div>
  </div>
  <div class="stats" id="top-stats"></div>
  <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
    <button class="primary" id="btn-export">导出验证结果 JSON</button>
    <button id="btn-import">导入 JSON</button>
    <input type="file" id="file-import" accept=".json" class="hidden">
    <button id="btn-reset">重置缓存</button>
  </div>
</header>

<div class="toolbar">
  <button class="tab-btn active" id="tab-pairs"></button>
  <button class="tab-btn" id="tab-seq"></button>
  <span style="border-left:1px solid var(--line);height:20px;margin:0 4px;"></span>
  <div id="bar-pairs" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
    <label>状态:
      <select id="flt-status">
        <option value="unreviewed" selected>仅待判 (Unreviewed)</option>
        <option value="all">全部分歧对</option>
        <option value="same">同一工人 (Same)</option>
        <option value="diff">不同工人 (Diff)</option>
        <option value="unsure">不确定 (Unsure)</option>
      </select>
    </label>
    <label>工地:
      <select id="flt-site"><option value="all">全部工地</option></select>
    </label>
    <label>相机对:
      <select id="flt-cp"><option value="all">全部相机对</option></select>
    </label>
  </div>
  <div id="bar-seq" class="hidden" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
    <label>清洗范围:
      <select id="seq-flt-scope"></select>
    </label>
    <label>工地:
      <select id="seq-flt-site"><option value="all">全部工地</option></select>
    </label>
    <label>机位:
      <select id="seq-flt-cam"><option value="all">全部机位</option></select>
    </label>
  </div>
  <label style="margin-left:auto;"><input type="checkbox" id="chk-hide-del"> 隐藏已剔除图片</label>
</div>

<div class="main" id="pane-pairs">
  <div class="panel">
    <div id="empty-state" class="hidden" style="text-align:center;padding:40px;color:var(--muted);"></div>
    <div id="pair-view">
      <div class="pair-head">
        <div id="pair-idx-info" style="font-weight:700;"></div>
        <div class="gap-pill" id="pair-gap-pill"></div>
      </div>
      <div class="cards">
        <div class="cam-card" id="card-a">
          <div class="cam-title" id="ca-title"></div>
          <div class="cam-meta" id="ca-meta"></div>
          <div id="ca-seq"></div>
          <img id="ca-ctx" class="ctx-img" alt="context A">
        </div>
        <div class="cam-card" id="card-b">
          <div class="cam-title" id="cb-title"></div>
          <div class="cam-meta" id="cb-meta"></div>
          <div id="cb-seq"></div>
          <img id="cb-ctx" class="ctx-img" alt="context B">
        </div>
      </div>
      <div class="verdict-bar">
        <button id="btn-prev">← 上一对</button>
        <button id="v-same" class="btn-same">1 · 同一工人 (Same)</button>
        <button id="v-diff" class="btn-diff">2 · 不同工人 (Diff)</button>
        <button id="v-unsure" class="btn-unsure">3 · 看不清/不确定</button>
        <button id="btn-next">下一对 →</button>
      </div>
      <div class="aux-row">
        <label style="flex:1;">备注 (可选): <input type="text" id="inp-note" style="width:82%;"></label>
      </div>
    </div>
  </div>
</div>

<div class="main hidden" id="pane-seq">
  <div class="panel">
    <div id="seq-empty" class="hidden" style="text-align:center;padding:40px;color:var(--muted);">
      当前筛选条件下无待清洗序列。可切换“清洗范围”查看全部涉及序列或已修改序列。
    </div>
    <div id="seq-view">
      <div class="pair-head">
        <div id="seq-idx-info" style="font-weight:700;"></div>
        <div id="seq-time-pill" class="gap-pill"></div>
      </div>
      <div id="seq-main-widget"></div>
      <div style="display:grid;grid-template-columns:1fr 360px;gap:14px;align-items:start;margin-top:12px;">
        <img id="seq-ctx-img" class="ctx-img" alt="sequence context" style="margin-top:0;">
        <div class="panel" style="background:#111722;padding:12px;">
          <div style="font-weight:700;margin-bottom:8px;">当前序列操作与备注</div>
          <div style="font-size:12px;color:var(--muted);margin-bottom:8px;" id="seq-detail-info"></div>
          <label style="display:block;margin-bottom:10px;color:var(--muted);">序列备注:
            <input type="text" id="seq-note" style="width:100%;margin-top:4px;" placeholder="例：后3张混入橙帽工人已删 / 在#5前切分串号">
          </label>
          <div style="display:flex;flex-direction:column;gap:8px;">
            <button id="seq-confirm-next" class="primary" style="padding:8px;">✓ 确认已干净 / 完成并下一条 [Space]</button>
            <div style="display:flex;gap:8px;">
              <button id="seq-prev" style="flex:1;">← 上一条</button>
              <button id="seq-next" style="flex:1;">下一条 →</button>
            </div>
            <button id="seq-drop-next" class="btn-diff" style="padding:7px;">🚫 整条非同一人/作废并下一条 [X]</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<div class="lightbox" id="lightbox">
  <img id="lb-img" alt="zoom" class="hidden">
  <canvas id="lb-cvs" class="hidden"></canvas>
</div>

<script id="blind-data" type="application/json">__BLIND_DATA_JSON__</script>
<script>
(() => {
  const RAW = JSON.parse(document.getElementById('blind-data').textContent);
  const KEY = 'stage3_disagreements_v1_' + (RAW.deck_hash || 'v1');
  let state = { verdicts: {}, notes: {}, trackletEdits: {}, spritesCleanedStamp: null };
  try {
    const saved = localStorage.getItem(KEY);
    if (saved) {
      const parsed = JSON.parse(saved);
      state = Object.assign(state, parsed);
      if (!state.verdicts || typeof state.verdicts !== 'object') state.verdicts = {};
      if (!state.notes || typeof state.notes !== 'object') state.notes = {};
      if (!state.trackletEdits || typeof state.trackletEdits !== 'object') state.trackletEdits = {};
    } else if (RAW.preloaded_verdicts || RAW.preloaded_notes) {
      state.verdicts = Object.assign({}, RAW.preloaded_verdicts || {});
      state.notes = Object.assign({}, RAW.preloaded_notes || {});
    }
    if (RAW.edits_applied_to_sprites && RAW.sprites_cleaned_stamp && state.spritesCleanedStamp !== RAW.sprites_cleaned_stamp) {
      state.trackletEdits = {};
      state.spritesCleanedStamp = RAW.sprites_cleaned_stamp;
      try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {}
    }
  } catch (e) {}
  const saveState = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} };

  const tracklets = RAW.tracklets || {};
  Object.entries(tracklets).forEach(([tid, obj]) => {
    obj._tid = tid;
    obj._site = tid.startsWith('suhexi') ? 'suhexi' : (tid.startsWith('jinan') ? 'jinan_ch' : 'xian');
  });
  const trackletList = Object.values(tracklets).sort((a, b) =>
    (a.impure === b.impure ? (a.t0 - b.t0) : (a.impure ? -1 : 1))
  );

  let activeTab = 'pairs';
  let curId = null;
  let curSeqTid = null;

  function normArr(arr, maxN) {
    return [...new Set((arr || []).map(Number).filter(i => Number.isInteger(i) && i >= 0 && i < maxN))].sort((a, b) => a - b);
  }
  function getEdit(tid) {
    const tr = tracklets[tid];
    const k = tr ? tr.k : 99;
    const raw = state.trackletEdits[tid] || {};
    return {
      deleted_crops: normArr(raw.deleted_crops, k),
      split_before: normArr(raw.split_before, k).filter(i => i >= 1),
      dropped: !!raw.dropped,
      reviewed_clean: !!raw.reviewed_clean,
      note: raw.note || '',
    };
  }
  function hasMeaningfulEdit(ed) {
    return ed.deleted_crops.length > 0 || ed.split_before.length > 0 || ed.dropped || ed.reviewed_clean || !!ed.note;
  }
  function updateEdit(tid, mutator) {
    const ed = getEdit(tid);
    mutator(ed);
    const tr = tracklets[tid];
    const k = tr ? tr.k : 99;
    ed.deleted_crops = normArr(ed.deleted_crops, k);
    ed.split_before = normArr(ed.split_before, k).filter(i => i >= 1);
    if (!hasMeaningfulEdit(ed)) delete state.trackletEdits[tid];
    else state.trackletEdits[tid] = ed;
    saveState();
    renderAll();
  }
  function effectiveSpan(tid, rawT0, rawT1) {
    const tr = tracklets[tid];
    const ed = getEdit(tid);
    if (!tr || ed.dropped) return { dropped: ed.dropped, t0: null, t1: null, edited: hasMeaningfulEdit(ed) };
    const delSet = new Set(ed.deleted_crops);
    const kept = [];
    for (let i = 0; i < tr.k; i++) if (!delSet.has(i)) kept.push(i);
    if (!kept.length) return { dropped: true, t0: null, t1: null, edited: true };
    if (!ed.deleted_crops.length && !ed.split_before.length) {
      return { dropped: false, t0: Number(rawT0), t1: Number(rawT1), edited: hasMeaningfulEdit(ed), kept };
    }
    let grp = kept;
    if (ed.split_before.length) {
      const cuts = [0, ...ed.split_before, tr.k];
      for (let m = 0; m < cuts.length - 1; m++) {
        const sub = kept.filter(i => i >= cuts[m] && i < cuts[m + 1]);
        if (sub.length) { grp = sub; break; }
      }
    }
    const g0 = tr.glo[grp[0]];
    const g1 = tr.ghi[grp[grp.length - 1]];
    return {
      dropped: false,
      t0: Number((g0 * 0.2).toFixed(2)),
      t1: Number((g1 * 0.2).toFixed(2)),
      edited: true,
      kept,
    };
  }
  function serializeTrackletEdits() {
    const out = {};
    Object.keys(state.trackletEdits).sort().forEach(tid => {
      const ed = getEdit(tid);
      if (!hasMeaningfulEdit(ed)) return;
      const tr = tracklets[tid];
      if (!tr) return;
      const delSet = new Set(ed.deleted_crops);
      const kept = [];
      for (let i = 0; i < tr.k; i++) if (!delSet.has(i)) kept.push(i);
      const sp = effectiveSpan(tid, tr.t0, tr.t1);
      const delRanges = [];
      ed.deleted_crops.forEach(i => {
        const lo = tr.glo[i], hi = tr.ghi[i];
        if (delRanges.length && delRanges[delRanges.length - 1][1] + 1 >= lo) {
          delRanges[delRanges.length - 1][1] = Math.max(delRanges[delRanges.length - 1][1], hi);
        } else {
          delRanges.push([lo, hi]);
        }
      });
      out[tid] = {
        window_id: tr.wid,
        cam: tr.cam,
        k: tr.k,
        deleted_crops: ed.deleted_crops,
        kept_crops: kept,
        kept_count: ed.dropped ? 0 : kept.length,
        split_before: ed.split_before,
        dropped: ed.dropped,
        reviewed_clean: ed.reviewed_clean,
        note: ed.note,
        deleted_grid_ranges: delRanges,
        cleaned_t0: sp.t0,
        cleaned_t1: sp.t1,
      };
    });
    return out;
  }

  const fltSite = document.getElementById('flt-site');
  const fltCp = document.getElementById('flt-cp');
  const fltStatus = document.getElementById('flt-status');
  [...new Set(RAW.pairs.map(p => p.site))].forEach(s => {
    const o = document.createElement('option');
    o.value = s;
    o.textContent = `${s} (${RAW.pairs.filter(p => p.site === s).length})`;
    fltSite.appendChild(o);
  });
  [...new Set(RAW.pairs.map(p => p.site + '::' + p.cam_u + '::' + p.cam_v))].sort().forEach(k => {
    const [s, u, v] = k.split('::');
    const o = document.createElement('option');
    o.value = k;
    o.textContent = `${s} | ${u} ↔ ${v}`;
    fltCp.appendChild(o);
  });

  const seqScopeEl = document.getElementById('seq-flt-scope');
  const seqSiteEl = document.getElementById('seq-flt-site');
  const seqCamEl = document.getElementById('seq-flt-cam');
  const nSuspAll = trackletList.filter(t => t.impure).length;
  [
    ['suspected_all', `疑似混入异人序列 (${nSuspAll})`],
    ['edited', '已修改/已确认清洗序列'],
    ['all', `全部涉及分歧序列 (${trackletList.length})`],
  ].forEach(([val, lab]) => {
    const o = document.createElement('option'); o.value = val; o.textContent = lab; seqScopeEl.appendChild(o);
  });
  seqScopeEl.value = nSuspAll > 0 ? 'suspected_all' : 'all';
  [...new Set(trackletList.map(t => t._site))].forEach(s => {
    const o = document.createElement('option'); o.value = s; o.textContent = `${s} (${trackletList.filter(t => t._site === s).length})`; seqSiteEl.appendChild(o);
  });
  [...new Set(trackletList.map(t => t.cam))].sort().forEach(c => {
    const o = document.createElement('option'); o.value = c; o.textContent = `${c} (${trackletList.filter(t => t.cam === c).length})`; seqCamEl.appendChild(o);
  });

  function filteredPairs() {
    const st = fltStatus.value;
    const si = fltSite.value;
    const cp = fltCp.value;
    return RAW.pairs.filter(p => {
      const v = state.verdicts[p.disagree_id] || '';
      if (st === 'unreviewed' && v !== '') return false;
      if (st === 'same' && v !== 'same') return false;
      if (st === 'diff' && v !== 'diff') return false;
      if (st === 'unsure' && v !== 'unsure') return false;
      if (si !== 'all' && p.site !== si) return false;
      if (cp !== 'all' && (p.site + '::' + p.cam_u + '::' + p.cam_v) !== cp) return false;
      return true;
    });
  }

  function filteredSeqs() {
    const sc = seqScopeEl.value;
    const si = seqSiteEl.value;
    const cam = seqCamEl.value;
    return trackletList.filter(t => {
      if (si !== 'all' && t._site !== si) return false;
      if (cam !== 'all' && t.cam !== cam) return false;
      const e = getEdit(t._tid);
      if (sc === 'suspected_all' && !t.impure) return false;
      if (sc === 'edited' && !hasMeaningfulEdit(e)) return false;
      return true;
    });
  }

  function renderStats() {
    const tot = RAW.pairs.length;
    let nS = 0, nD = 0, nU = 0;
    RAW.pairs.forEach(p => {
      const v = state.verdicts[p.disagree_id];
      if (v === 'same') nS++; else if (v === 'diff') nD++; else if (v === 'unsure') nU++;
    });
    const rem = tot - (nS + nD + nU);
    const editEntries = Object.keys(state.trackletEdits).map(tid => getEdit(tid));
    const nEdited = editEntries.filter(hasMeaningfulEdit).length;
    const nDelFrames = editEntries.reduce((s, r) => s + r.deleted_crops.length, 0);
    const nSplits = editEntries.reduce((s, r) => s + r.split_before.length, 0);
    const nDrops = editEntries.filter(r => r.dropped).length;

    document.getElementById('top-stats').innerHTML =
      `<span class="badge">总分歧对: ${tot} (待判 ${rem})</span>` +
      `<span class="badge b-same">同人: ${nS}</span>` +
      `<span class="badge b-diff">不同: ${nD}</span>` +
      `<span class="badge b-unsure">不确定: ${nU}</span>` +
      `<span class="badge b-clean">序列清洗: ${nEdited}条 (删${nDelFrames}帧 · 切${nSplits}处 · 废${nDrops}条)</span>`;

    document.getElementById('tab-pairs').textContent = `🔗 跨镜头分歧对盲审 (${tot} 对)`;
    document.getElementById('tab-seq').textContent = `🧹 涉及序列纯度清洗 (疑似异人 ${nSuspAll} / 共 ${trackletList.length} 条)`;
  }

  function zoomCrop(seqImgUrl, k, cropIdx) {
    const img = new Image();
    img.onload = () => {
      const lb = document.getElementById('lightbox');
      const lbImg = document.getElementById('lb-img');
      const cvs = document.getElementById('lb-cvs');
      const cellW = Math.round(img.naturalWidth / Math.max(1, k));
      const cellH = img.naturalHeight;
      cvs.width = cellW * 3;
      cvs.height = cellH * 3;
      const ctx = cvs.getContext('2d');
      ctx.imageSmoothingEnabled = true;
      ctx.drawImage(img, cropIdx * cellW, 0, cellW, cellH, 0, 0, cvs.width, cvs.height);
      lbImg.classList.add('hidden');
      cvs.classList.remove('hidden');
      lb.style.display = 'flex';
    };
    img.src = seqImgUrl;
  }

  function renderSeqWidget(el, tid, wide) {
    const tr = tracklets[tid];
    if (!tr) {
      el.innerHTML = '<div style="color:var(--muted);padding:12px;">暂无逐帧序列切片元数据</div>';
      return;
    }
    const ed = getEdit(tid);
    const k = tr.k;
    const delSet = new Set(ed.deleted_crops);
    const splitSet = new Set(ed.split_before);
    const cmArr = tr.cm || [];
    const outlierIdxs = [];
    for (let i = 0; i < k; i++) if ((cmArr[i] ?? 1.0) < 0.56) outlierIdxs.push(i);
    const hideDel = document.getElementById('chk-hide-del').checked;

    const statusPills = [];
    if (tr.impure) {
      let msg = `⚠ 疑似混入异人 (${outlierIdxs.length}张低一致性 · min cos=${Number(tr.min_m ?? 1).toFixed(2)})`;
      if ((tr.split_s ?? -1) >= 1) msg += ` · ✂疑似#${tr.split_s + 1}串号`;
      statusPills.push(`<span class="pill-warn">${msg}</span>`);
    } else {
      statusPills.push(`<span class="pill-ok">算法一致 min cos=${Number(tr.min_m ?? 1).toFixed(2)}</span>`);
    }
    if (ed.dropped) statusPills.push('<span class="pill-warn">🚫 已标记整条作废</span>');
    else {
      if (ed.deleted_crops.length) statusPills.push(`<span class="pill-edit">已剔除 ${ed.deleted_crops.length}/${k} 帧</span>`);
      if (ed.split_before.length) statusPills.push(`<span class="pill-edit">已设 ${ed.split_before.length} 处切分</span>`);
      if (ed.reviewed_clean && !ed.deleted_crops.length && !ed.split_before.length) statusPills.push('<span class="pill-ok">✓ 已复核干净</span>');
    }
    if (hideDel && ed.deleted_crops.length) statusPills.push(`<span style="color:var(--muted);">已隐藏 ${ed.deleted_crops.length} 帧</span>`);

    const btnAuto = outlierIdxs.length ? `<button data-act="auto-del" title="自动将标红异常图片加入剔除列表">⚡ 删标红异人(${outlierIdxs.length})</button>` : '';
    const btnRestore = hasMeaningfulEdit(ed) ? '<button data-act="restore" title="恢复该序列全部原始帧与切分">↺ 恢复</button>' : '';
    const btnDrop = `<button data-act="drop" class="${ed.dropped ? 'active-v btn-diff' : ''}" title="整条为非同一人重度混合/非工人，清洗时整条作废">🚫 整条作废</button>`;

    let gridHtml = '';
    for (let i = 0; i < k; i++) {
      const isDel = delSet.has(i);
      if (hideDel && isDel) continue;
      const cosVal = cmArr[i] ?? 1.0;
      const isOut = cosVal < 0.56;
      const isSplit = splitSet.has(i);
      const isSplitHint = !isSplit && tr.split_s === i;
      const bgPos = k > 1 ? ((i * 100) / (k - 1)).toFixed(4) : '0';
      const cls = ['crop-card', isOut ? 'is-outlier' : '', isDel ? 'is-deleted' : '', isSplit ? 'is-split' : (isSplitHint ? 'is-split-hint' : '')].filter(Boolean).join(' ');
      gridHtml += `
        <div class="${cls}" data-cidx="${i}">
          <div class="crop-top">
            <span>#${i + 1} +${Number(tr.dt[i]).toFixed(1)}s</span>
            ${isOut ? `<span class="out-tag" title="序列内一致性相似度">⚠${Number(cosVal).toFixed(2)}</span>` : `<span>${Number(cosVal).toFixed(2)}</span>`}
          </div>
          <div class="seq-sprite" data-act="toggle" data-cidx="${i}"
               style="background-image:url('${tr.seq_img}');background-size:${k * 100}% 100%;background-position:${bgPos}% 0%;"
               title="点击：标记/取消该张图片【不属于同一工人】（剔除对应帧区间）">
            ${isSplit ? '<span class="split-tag">✂ 切分</span>' : (isSplitHint ? '<span class="split-hint-tag">疑串号</span>' : '')}
            ${isDel ? '<div class="del-badge">✕ 已剔除</div>' : ''}
          </div>
          <div class="crop-acts">
            <button data-act="keep-pre" data-cidx="${i}" title="仅保留 #1..#${i + 1}，删除后面的图片">≤</button>
            <button data-act="keep-post" data-cidx="${i}" title="仅保留 #${i + 1}..末张，删除前面的图片">≥</button>
            ${i >= 1 ? `<button data-act="split" data-cidx="${i}" class="${isSplit ? 'act-on' : ''}" title="在 #${i + 1} 前切分：前后拆成两个独立工人轨迹">✂</button>` : ''}
            <button data-act="zoom" data-cidx="${i}" title="放大看单帧特写">🔍</button>
          </div>
        </div>`;
    }

    el.innerHTML = `
      <div class="seq-box">
        <div class="seq-bar">
          <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">${statusPills.join('')}</div>
          <div style="display:flex;gap:4px;align-items:center;flex-wrap:wrap;">${btnAuto}${btnRestore}${btnDrop}</div>
        </div>
        <div class="seq-grid ${wide ? 'wide' : ''}">${gridHtml}</div>
      </div>`;

    el.querySelectorAll('[data-act]').forEach(btn => {
      btn.addEventListener('click', ev => {
        ev.stopPropagation();
        const act = btn.dataset.act;
        const cidx = Number(btn.dataset.cidx);
        if (act === 'zoom') { zoomCrop(tr.seq_img, k, cidx); return; }
        if (act === 'auto-del') {
          updateEdit(tid, e => { e.deleted_crops = [...new Set([...e.deleted_crops, ...outlierIdxs])]; });
        } else if (act === 'restore') {
          updateEdit(tid, e => { e.deleted_crops = []; e.split_before = []; e.dropped = false; e.reviewed_clean = false; });
        } else if (act === 'drop') {
          updateEdit(tid, e => { e.dropped = !e.dropped; });
        } else if (act === 'toggle') {
          updateEdit(tid, e => {
            const p = e.deleted_crops.indexOf(cidx);
            if (p >= 0) e.deleted_crops.splice(p, 1); else e.deleted_crops.push(cidx);
          });
        } else if (act === 'keep-pre') {
          updateEdit(tid, e => {
            const d = []; for (let j = cidx + 1; j < k; j++) d.push(j);
            e.deleted_crops = d;
          });
        } else if (act === 'keep-post') {
          updateEdit(tid, e => {
            const d = []; for (let j = 0; j < cidx; j++) d.push(j);
            e.deleted_crops = d;
          });
        } else if (act === 'split') {
          updateEdit(tid, e => {
            const p = e.split_before.indexOf(cidx);
            if (p >= 0) e.split_before.splice(p, 1); else e.split_before.push(cidx);
          });
        }
      });
    });
  }

  function renderPairsTab() {
    const list = filteredPairs();
    const view = document.getElementById('pair-view');
    const empty = document.getElementById('empty-state');
    if (!list.length) {
      view.classList.add('hidden');
      empty.classList.remove('hidden');
      curId = null;
      const remGlobal = RAW.pairs.filter(p => !state.verdicts[p.disagree_id]).length;
      if (remGlobal > 0) {
        empty.innerHTML = `当前筛选条件下无剩余待判项（全局还有 <strong>${remGlobal}</strong> 对）。` +
          `<div style="margin-top:12px;"><button class="primary" id="btn-show-rem">显示全部剩余待判 (${remGlobal})</button></div>`;
        document.getElementById('btn-show-rem').onclick = () => {
          fltSite.value = 'all'; fltCp.value = 'all'; fltStatus.value = 'unreviewed'; curId = null; renderAll();
        };
      } else {
        empty.innerHTML = `🎉 全部 ${RAW.pairs.length} 对盲审分歧对已完成！请点击右上角“导出验证结果 JSON”。`;
      }
      return;
    }
    view.classList.remove('hidden');
    empty.classList.add('hidden');
    let idx = list.findIndex(p => p.disagree_id === curId);
    if (idx < 0) idx = 0;
    const p = list[idx];
    curId = p.disagree_id;

    document.getElementById('pair-idx-info').textContent = `[${idx + 1} / ${list.length}] · ${p.site} · ${p.disagree_id}`;
    const spA = effectiveSpan(p.tracklet_a, p.t0_a, p.t1_a);
    const spB = effectiveSpan(p.tracklet_b, p.t0_b, p.t1_b);
    let gTxt = '';
    if (spA.dropped || spB.dropped) {
      gTxt = '⚠ 某侧序列已整条作废';
    } else {
      const gapNow = Math.max(spA.t0, spB.t0) - Math.min(spA.t1, spB.t1);
      const tag = (spA.edited || spB.edited) ? ' [清洗后]' : '';
      gTxt = gapNow <= 0
        ? `时间重叠 ${Math.abs(gapNow).toFixed(1)}s${tag}`
        : (spA.t0 <= spB.t0
            ? `${p.cam_a} 离开后 +${gapNow.toFixed(1)}s → ${p.cam_b} 出现${tag}`
            : `${p.cam_b} 离开后 +${gapNow.toFixed(1)}s → ${p.cam_a} 出现${tag}`);
    }
    document.getElementById('pair-gap-pill').textContent = gTxt;

    document.getElementById('ca-title').textContent = `${p.cam_a} — ${p.label_a}`;
    document.getElementById('cb-title').textContent = `${p.cam_b} — ${p.label_b}`;
    document.getElementById('ca-meta').textContent = `${p.tracklet_a} · ${p.scr_a}`;
    document.getElementById('cb-meta').textContent = `${p.tracklet_b} · ${p.scr_b}`;
    document.getElementById('card-a').classList.toggle('card-dropped', spA.dropped);
    document.getElementById('card-b').classList.toggle('card-dropped', spB.dropped);

    renderSeqWidget(document.getElementById('ca-seq'), p.tracklet_a, false);
    renderSeqWidget(document.getElementById('cb-seq'), p.tracklet_b, false);
    document.getElementById('ca-ctx').src = tracklets[p.tracklet_a].ctx_img;
    document.getElementById('cb-ctx').src = tracklets[p.tracklet_b].ctx_img;

    const v = state.verdicts[p.disagree_id] || '';
    document.getElementById('v-same').classList.toggle('active-v', v === 'same');
    document.getElementById('v-diff').classList.toggle('active-v', v === 'diff');
    document.getElementById('v-unsure').classList.toggle('active-v', v === 'unsure');
    document.getElementById('inp-note').value = state.notes[p.disagree_id] || '';
  }

  function renderSeqTab() {
    const list = filteredSeqs();
    const view = document.getElementById('seq-view');
    const empty = document.getElementById('seq-empty');
    if (!list.length) {
      view.classList.add('hidden');
      empty.classList.remove('hidden');
      curSeqTid = null;
      return;
    }
    view.classList.remove('hidden');
    empty.classList.add('hidden');
    let idx = list.findIndex(t => t._tid === curSeqTid);
    if (idx < 0) idx = 0;
    const tr = list[idx];
    const tid = tr._tid;
    curSeqTid = tid;
    const ed = getEdit(tid);
    const sp = effectiveSpan(tid, tr.t0, tr.t1);

    document.getElementById('seq-idx-info').textContent = `[${idx + 1} / ${list.length}] · ${tr._site} · ${tid}`;
    document.getElementById('seq-time-pill').textContent = sp.dropped
      ? '🚫 已标记整条作废'
      : `${tr.scr0} → ${(tr.scr1 || '').slice(-12)} · ${tr.n_boxes}框 · ${tr.k}张切片 (当前区间 ${sp.t0}s–${sp.t1}s)`;
    document.getElementById('seq-detail-info').textContent =
      `工地: ${tr._site} | 相机: ${tr.cam} | 算法一致性: min_medoid=${tr.min_m}, min_half=${tr.min_h}`;
    document.getElementById('seq-note').value = ed.note || '';
    document.getElementById('seq-ctx-img').src = tr.ctx_img;
    renderSeqWidget(document.getElementById('seq-main-widget'), tid, true);
  }

  function renderAll() {
    renderStats();
    if (activeTab === 'pairs') renderPairsTab();
    else renderSeqTab();
  }

  function setTab(t) {
    activeTab = t;
    document.getElementById('tab-pairs').classList.toggle('active', t === 'pairs');
    document.getElementById('tab-seq').classList.toggle('active', t === 'seq');
    document.getElementById('bar-pairs').classList.toggle('hidden', t !== 'pairs');
    document.getElementById('bar-seq').classList.toggle('hidden', t !== 'seq');
    document.getElementById('pane-pairs').classList.toggle('hidden', t !== 'pairs');
    document.getElementById('pane-seq').classList.toggle('hidden', t !== 'seq');
    renderAll();
  }

  function setVerdict(val) {
    if (!curId) return;
    const before = filteredPairs();
    const curIdx = before.findIndex(p => p.disagree_id === curId);
    state.verdicts[curId] = val;
    saveState();
    const after = filteredPairs();
    if (after.length > 0) {
      if (fltStatus.value === 'unreviewed') {
        curId = after[Math.max(0, Math.min(curIdx, after.length - 1))].disagree_id;
      } else {
        curId = (before[curIdx + 1] || before[curIdx - 1] || after[0]).disagree_id;
      }
    } else {
      curId = null;
    }
    renderAll();
  }

  function stepNav(delta) {
    const list = filteredPairs();
    if (!list.length) return;
    const i = Math.max(0, Math.min(list.length - 1, list.findIndex(p => p.disagree_id === curId) + delta));
    curId = list[i].disagree_id;
    renderAll();
  }

  function stepSeqNav(delta, markClean) {
    const list = filteredSeqs();
    if (!list.length || !curSeqTid) return;
    const idx = list.findIndex(t => t._tid === curSeqTid);
    const nextT = list[Math.max(0, Math.min(list.length - 1, idx + delta))];
    if (markClean) {
      const tidNow = curSeqTid;
      if (nextT) curSeqTid = nextT._tid;
      updateEdit(tidNow, e => { e.reviewed_clean = true; });
    } else if (nextT) {
      curSeqTid = nextT._tid;
      renderAll();
    }
  }

  document.getElementById('tab-pairs').onclick = () => setTab('pairs');
  document.getElementById('tab-seq').onclick = () => setTab('seq');
  document.getElementById('v-same').onclick = () => setVerdict('same');
  document.getElementById('v-diff').onclick = () => setVerdict('diff');
  document.getElementById('v-unsure').onclick = () => setVerdict('unsure');
  document.getElementById('btn-prev').onclick = () => stepNav(-1);
  document.getElementById('btn-next').onclick = () => stepNav(1);
  fltStatus.onchange = () => { curId = null; renderAll(); };
  fltSite.onchange = () => { curId = null; renderAll(); };
  fltCp.onchange = () => { curId = null; renderAll(); };
  seqScopeEl.onchange = () => { curSeqTid = null; renderAll(); };
  seqSiteEl.onchange = () => { curSeqTid = null; renderAll(); };
  seqCamEl.onchange = () => { curSeqTid = null; renderAll(); };
  document.getElementById('chk-hide-del').onchange = renderAll;
  document.getElementById('inp-note').oninput = e => { if (curId) { state.notes[curId] = e.target.value; saveState(); } };

  document.getElementById('seq-confirm-next').onclick = () => stepSeqNav(1, true);
  document.getElementById('seq-prev').onclick = () => stepSeqNav(-1, false);
  document.getElementById('seq-next').onclick = () => stepSeqNav(1, false);
  document.getElementById('seq-drop-next').onclick = () => {
    if (!curSeqTid) return;
    const list = filteredSeqs();
    const idx = list.findIndex(t => t._tid === curSeqTid);
    const tidNow = curSeqTid;
    if (idx + 1 < list.length) curSeqTid = list[idx + 1]._tid;
    updateEdit(tidNow, e => { e.dropped = true; e.reviewed_clean = true; });
  };
  document.getElementById('seq-note').oninput = e => {
    if (curSeqTid) {
      const val = e.target.value;
      const raw = state.trackletEdits[curSeqTid] || getEdit(curSeqTid);
      raw.note = val;
      state.trackletEdits[curSeqTid] = raw;
      saveState();
    }
  };

  const lb = document.getElementById('lightbox');
  const lbImg = document.getElementById('lb-img');
  const lbCvs = document.getElementById('lb-cvs');
  ['ca-ctx', 'cb-ctx', 'seq-ctx-img'].forEach(id => {
    document.getElementById(id).onclick = e => {
      lbCvs.classList.add('hidden');
      lbImg.classList.remove('hidden');
      lbImg.src = e.target.src;
      lb.style.display = 'flex';
    };
  });
  lb.onclick = () => { lb.style.display = 'none'; };

  document.getElementById('btn-export').onclick = () => {
    const out = {
      schema: 'stage3_disagreements_v1',
      deck_hash: RAW.deck_hash,
      exported_at: new Date().toISOString(),
      tracklet_edits: serializeTrackletEdits(),
      pairs: RAW.pairs.map(p => {
        const spA = effectiveSpan(p.tracklet_a, p.t0_a, p.t1_a);
        const spB = effectiveSpan(p.tracklet_b, p.t0_b, p.t1_b);
        return {
          disagree_id: p.disagree_id,
          site: p.site,
          window_id: p.window_id,
          cam_a: p.cam_a,
          cam_b: p.cam_b,
          tracklet_a: p.tracklet_a,
          tracklet_b: p.tracklet_b,
          cleaned_t0_a: spA.t0,
          cleaned_t1_a: spA.t1,
          cleaned_t0_b: spB.t0,
          cleaned_t1_b: spB.t1,
          dropped_a: !!spA.dropped,
          dropped_b: !!spB.dropped,
          verdict: state.verdicts[p.disagree_id] || '',
          note: state.notes[p.disagree_id] || ''
        };
      })
    };
    const blob = new Blob([JSON.stringify(out, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'verified_stage3_disagreements.json';
    a.click();
  };

  document.getElementById('btn-import').onclick = () => document.getElementById('file-import').click();
  document.getElementById('file-import').onchange = e => {
    const f = e.target.files[0];
    if (!f) return;
    const r = new FileReader();
    r.onload = ev => {
      const imp = JSON.parse(ev.target.result);
      state.trackletEdits = imp.tracklet_edits || {};
      (imp.pairs || []).forEach(x => {
        if (x.verdict) state.verdicts[x.disagree_id] = x.verdict;
        if (x.note) state.notes[x.disagree_id] = x.note;
      });
      saveState();
      renderAll();
    };
    r.readAsText(f);
  };
  document.getElementById('btn-reset').onclick = () => {
    if (confirm('确认清空当前盲审与序列清洗缓存？')) {
      state = { verdicts: {}, notes: {}, trackletEdits: {}, spritesCleanedStamp: RAW.sprites_cleaned_stamp || null };
      saveState();
      renderAll();
    }
  };

  const seqKeys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '='];
  document.addEventListener('keydown', e => {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT') return;
    if (e.key === 'Escape') { lb.style.display = 'none'; return; }
    if (activeTab === 'pairs') {
      if (e.key === '1') setVerdict('same');
      else if (e.key === '2') setVerdict('diff');
      else if (e.key === '3') setVerdict('unsure');
      else if (e.key === 'ArrowLeft') stepNav(-1);
      else if (e.key === 'ArrowRight') stepNav(1);
    } else if (curSeqTid) {
      const kIdx = seqKeys.indexOf(e.key);
      const tr = tracklets[curSeqTid];
      if (kIdx >= 0 && tr && kIdx < tr.k) {
        updateEdit(curSeqTid, ed => {
          const p = ed.deleted_crops.indexOf(kIdx);
          if (p >= 0) ed.deleted_crops.splice(p, 1); else ed.deleted_crops.push(kIdx);
        });
      } else if ((e.key === 'a' || e.key === 'A') && tr) {
        const out = []; for (let i = 0; i < tr.k; i++) if (((tr.cm || [])[i] ?? 1.0) < 0.56) out.push(i);
        if (out.length) updateEdit(curSeqTid, ed => { ed.deleted_crops = [...new Set([...ed.deleted_crops, ...out])]; });
      } else if (e.key === 'x' || e.key === 'X') {
        document.getElementById('seq-drop-next').click();
      } else if (e.key === ' ' || e.key === 'Enter' || e.key === 'ArrowRight') {
        e.preventDefault();
        stepSeqNav(1, e.key !== 'ArrowRight');
      } else if (e.key === 'ArrowLeft') {
        stepSeqNav(-1, false);
      }
    }
  });

  renderAll();
})();
</script>
</body>
</html>
"""

FORBIDDEN_BLIND_STRINGS = (
    'em_bonus', 'em_gate', 'em_gatea', 'a01_full', 'a01_plain',
    'lin_all', 'cho_bonus', 'chow_bonus', 'regime',
)


def build_blinded_disagreement_html(pairs_payload, tracklets_meta, data_root=DATASET_V1_DIR, assert_images=True, extra_payload=None):
    """Build 100%-offline blinded disagreement verification HTML; asserts zero leaks and valid local sprites."""
    for tid_s, sm in tracklets_meta.items():
        if assert_images:
            for k in ('seq_img', 'ctx_img'):
                fp = os.path.join(data_root, sm[k])
                assert os.path.isfile(fp) and os.path.getsize(fp) > 0, f'missing image {fp}'
    deck_hash = hashlib.sha1(
        '\n'.join(f"{p['disagree_id']}|{p['tracklet_a']}|{p['tracklet_b']}" for p in pairs_payload).encode('utf-8')
    ).hexdigest()[:10]
    payload_obj = {
        'schema': 'stage3_disagreements_v1',
        'deck_hash': deck_hash,
        'generated_at': dt.datetime.now().strftime(FMT),
        'pairs': pairs_payload,
        'tracklets': tracklets_meta,
    }
    if extra_payload:
        payload_obj.update(extra_payload)
    data_json = json.dumps(payload_obj, ensure_ascii=False).replace('</', '<\\/')
    html = BLIND_HTML_TEMPLATE.replace('__BLIND_DATA_JSON__', data_json)
    assert 'http://' not in html and 'https://' not in html, 'external URL found in blinded HTML'
    lower = html.lower()
    for bad in FORBIDDEN_BLIND_STRINGS:
        assert bad not in lower, f'blinding leak detected: {bad}'
    return html, deck_hash


def build_blind_deck_payloads(shuffled_records, tr_lookup_all, seq_meta_all):
    """Build blind_pairs_payload and full-metadata tracklets_meta without changing disagree_id order/deck_hash."""
    blind_pairs_payload = []
    deck_tids = set()
    for rk in shuffled_records:
        did = rk['disagree_id']
        ta, tb = rk['tracklet_a'], rk['tracklet_b']
        deck_tids.add(ta)
        deck_tids.add(tb)
        ia, ib = tr_lookup_all[ta], tr_lookup_all[tb]
        blind_pairs_payload.append({
            'disagree_id': did,
            'site': rk['site'],
            'window_id': rk['window_id'],
            'cam_a': rk['cam_a'],
            'cam_b': rk['cam_b'],
            'cam_u': rk['cam_u'],
            'cam_v': rk['cam_v'],
            'label_a': ia['label'],
            'label_b': ib['label'],
            'tracklet_a': ta,
            'tracklet_b': tb,
            't0_a': float(ia['t0']),
            't1_a': float(ia['t1']),
            't0_b': float(ib['t0']),
            't1_b': float(ib['t1']),
            'scr_a': f"{ia['screen_start']} → {ia['screen_end'][-12:]}",
            'scr_b': f"{ib['screen_start']} → {ib['screen_end'][-12:]}",
            'dt_s': rk['dt_s'],
        })

    tracklets_meta = {}
    for tid_s in sorted(deck_tids):
        sm = seq_meta_all[tid_s]
        tracklets_meta[tid_s] = {
            'cam': sm['cam'],
            'wid': sm['window_id'],
            'n_boxes': int(sm['n_boxes']),
            'k': int(sm['k']),
            't0': float(sm['t0']),
            't1': float(sm['t1']),
            'scr0': sm['screen_start'],
            'scr1': sm['screen_end'],
            'seq_img': sm['seq_img'],
            'ctx_img': sm['ctx_img'],
            'dt': [round(float(x), 1) for x in sm['dts_s']],
            'g': [int(x) for x in sm['grid_idxs']],
            'glo': [int(x) for x in sm['g_los']],
            'ghi': [int(x) for x in sm['g_his']],
            'cm': [round(float(x), 2) for x in sm['cos_medoid']],
            'ca': [round(float(x), 2) for x in sm['adj_cos']],
            'min_m': round(float(sm['min_medoid_cos']), 3),
            'min_h': round(float(sm['min_half_cos']), 3),
            'split_s': int(sm['suspected_split_idx']),
            'impure': bool(sm['impure_suspect']),
        }
    return blind_pairs_payload, tracklets_meta


def rebuild_disagreement_html(data_root=DATASET_V1_DIR, feat_root=FEATURES_V1_DIR, reports_dir=REPORTS_V1_DIR):
    """Fast rebuild of review_stage3_disagreements.html preserving deck_hash and blind key verbatim."""
    blind_key = json.load(open(os.path.join(reports_dir, 'stage3_disagreement_blind_key_v1.json'), encoding='utf-8'))
    shuffled_records = blind_key['records']
    seq_meta_all = {}
    tr_lookup_all = {}
    for site in SITES_ORDER:
        tr_df, _, meta = load_site_unlabeled(site, data_root, feat_root, reports_dir, strict_expected_counts=False)
        wid = meta['window_id']
        for cam in meta['cameras']:
            sp = os.path.join(data_root, wid, 'tracklets', f'seq_meta_{cam}.json')
            if os.path.isfile(sp):
                seq_meta_all.update(json.load(open(sp, encoding='utf-8')))
        for r in tr_df.itertuples():
            tr_lookup_all[r.tracklet_id] = {
                'cam': r.cam, 't0': float(r.t0), 't1': float(r.t1),
                'screen_start': str(r.screen_start), 'screen_end': str(r.screen_end),
                'window_id': r.window_id, 'label': meta['cam_labels'].get(r.cam, r.cam),
            }
    blind_pairs_payload, tracklets_meta = build_blind_deck_payloads(shuffled_records, tr_lookup_all, seq_meta_all)
    extra_payload = None
    ver_s3_p = os.path.join(data_root, 'verified_stage3_disagreements.json')
    if os.path.isfile(ver_s3_p) and any(os.path.isfile(os.path.join(reports_dir, f'stage3_merged_edits_{s}.json')) for s in SITES_ORDER):
        ver_s3 = json.load(open(ver_s3_p, encoding='utf-8'))
        if ver_s3.get('deck_hash') == blind_key.get('deck_hash'):
            extra_payload = {
                'edits_applied_to_sprites': True,
                'sprites_cleaned_stamp': sha256_file(ver_s3_p)[:12],
                'preloaded_verdicts': {p['disagree_id']: p['verdict'] for p in (ver_s3.get('pairs') or []) if p.get('verdict')},
                'preloaded_notes': {p['disagree_id']: p['note'] for p in (ver_s3.get('pairs') or []) if p.get('note')},
            }
    blind_html, deck_hash = build_blinded_disagreement_html(
        blind_pairs_payload, tracklets_meta, data_root=data_root, extra_payload=extra_payload,
    )
    assert deck_hash == blind_key['deck_hash'], (deck_hash, blind_key['deck_hash'])
    html_path = os.path.join(data_root, 'review_stage3_disagreements.html')
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(blind_html)
    print(f'Rebuilt {html_path} ({len(blind_pairs_payload)} pairs, {len(tracklets_meta)} tracklets, deck_hash={deck_hash})', flush=True)
    return html_path, deck_hash


# =====================================================================
# 7. Main Orchestration + Disagreement Ingestion
# =====================================================================
def _extract_chain_records(tr_df, link_sets, verified_verdicts_by_site, max_chains=6):
    """Extract representative multi-camera identity chains per site for timeline figures (geometry + verdicts only)."""
    chains_out = {}
    t_map = tr_df.set_index('tracklet_id').to_dict('index')
    for site_arm in TRIAD_ARMS:
        lmap = link_sets[site_arm]
        # Build union-find over tracklets in this arm
        adj = defaultdict(list)
        for k, rec in lmap.items():
            adj[rec['a']].append((rec['b'], k))
            adj[rec['b']].append((rec['a'], k))
        seen = set()
        comps = []
        for tid in adj:
            if tid in seen:
                continue
            q, comp = [tid], []
            seen.add(tid)
            while q:
                u = q.pop()
                comp.append(u)
                for v, _ in adj[u]:
                    if v not in seen:
                        seen.add(v)
                        q.append(v)
            cams_in = {t_map[u]['cam'] for u in comp}
            if len(cams_in) >= 2:
                comp.sort(key=lambda u: (t_map[u]['t0'], t_map[u]['t1'], u))
                comps.append((len(cams_in), len(comp), comp))
        comps.sort(key=lambda x: (-x[0], -x[1], t_map[x[2][0]]['t0']))
        picked = []
        for _, _, comp in comps[:max_chains]:
            nodes_list = [
                {
                    'tracklet_id': u,
                    'cam': t_map[u]['cam'],
                    't0_s': float(t_map[u]['t0']),
                    't1_s': float(t_map[u]['t1']),
                }
                for u in comp
            ]
            edges_list = []
            for a_u, b_u in zip(comp[:-1], comp[1:]):
                k = tuple(sorted((a_u, b_u)))
                if k in lmap:
                    v = verified_verdicts_by_site.get(k, 'unseen')
                    edges_list.append({'a': a_u, 'b': b_u, 'dt_s': round(t_map[b_u]['t0'] - t_map[a_u]['t1'], 2), 'verdict': v})
            picked.append({'nodes': nodes_list, 'edges': edges_list})
        chains_out[site_arm] = picked
    return chains_out


def run_full_study(data_root=DATASET_V1_DIR, feat_root=FEATURES_V1_DIR, reports_dir=REPORTS_V1_DIR):
    assert os.path.isfile(SPEC_PATH), f'Missing pre-specified spec: {SPEC_PATH}'
    spec_sha256 = sha256_file(SPEC_PATH)
    print(f'[1/5] Pre-specified spec locked: sha256={spec_sha256}', flush=True)

    neg_mtmmc = load_mtmmc_tune_neg_cosines()
    print(f'[1/5] Verified m4-pred-v1 tune manifest & negative control (N={len(neg_mtmmc)})', flush=True)

    m4, m3 = load_configs()

    # Load all unlabeled site data and compute Regime F / F16 / S BEFORE opening any empirical files
    unlabeled = {}
    regimes_by_site = {}
    calib_summary = {'generated_at': dt.datetime.now().strftime(FMT), 'spec_sha256': spec_sha256, 'sites': {}}
    for site in SITES_ORDER:
        tr_df, feat_df, meta = load_site_unlabeled(site, data_root, feat_root, reports_dir)
        neg_site = same_cam_neg_cosines(tr_df, feat_df, overlap_s=2.0)
        regs = build_site_regime_configs(m4, m3, neg_mtmmc, neg_site, meta['duration_min'])
        unlabeled[site] = (tr_df, feat_df, meta)
        regimes_by_site[site] = regs
        calib_summary['sites'][site] = {
            'meta': meta,
            'calibration_diag': regs['S']['calibration_diag'],
            'regime_S_cho': regs['S']['cho'],
            'regime_S_lin_all': regs['S']['lin_all'],
            'regime_S_em': regs['S']['em'],
            'regime_S_min_score': regs['S']['min_score'],
            'regime_S_controls': regs['S']['controls'],
        }

    calib_json = os.path.join(reports_dir, 'stage3_calibrated_params_v1.json')
    os.makedirs(reports_dir, exist_ok=True)
    with open(calib_json, 'w', encoding='utf-8') as f:
        json.dump(calib_summary, f, ensure_ascii=False, indent=2)
    print(f'[2/5] Wrote unlabeled calibrated parameters before empirical reads: {calib_json}', flush=True)

    # Run unsupervised topology + association across all sites and regimes BEFORE reading GT
    predictions = {}  # (site, regime) -> {'topo': ..., 'arms': ...}
    cf2_predictions = {}  # site -> cf2 link_sets under Regime S
    for site in SITES_ORDER:
        tr_df, feat_df, meta = unlabeled[site]
        cams = meta['cameras']
        for reg_name in ('F', 'F16', 'S'):
            rcfg = regimes_by_site[site][reg_name]
            tb = infer_topologies(tr_df, feat_df, cams, rcfg, fps=SITE_FPS)
            arms = associate_arms(tr_df, feat_df, cams, tb['gms'], tb, rcfg, fps=SITE_FPS)
            predictions[(site, reg_name)] = {'topo': tb, 'arms': arms}
        cf2_predictions[site] = run_cf2_triad(tr_df, feat_df, cams, regimes_by_site[site]['S'], fps=SITE_FPS)
        print(f'[3/5] Completed unlabeled topology & association for {site}', flush=True)

    # ONLY NOW open empirical reference graphs and Stage-2 human verdicts
    emp_by_site = {}
    stage2_verdicts_by_site = {}
    for site in SITES_ORDER:
        emp_by_site[site] = json.load(open(os.path.join(reports_dir, f'camera_adjacency_empirical_{site}.json'), encoding='utf-8'))
        vp_path = os.path.join(data_root, f'verified_transitions_{site}.json')
        vdata = json.load(open(vp_path, encoding='utf-8'))
        vmap = {}
        for p in vdata.get('pairs') or []:
            v = (p.get('verdict') or '').strip().lower()
            if v in ('same', 'diff', 'unsure'):
                k = tuple(sorted((p['tracklet_a'], p['tracklet_b'])))
                if k in vmap:
                    assert vmap[k] == v, (site, k, vmap[k], v)
                vmap[k] = v
        stage2_verdicts_by_site[site] = vmap

    # Evaluate topologies & export CSV/JSON
    topo_rows = []
    edges_dump = {'generated_at': dt.datetime.now().strftime(FMT), 'spec_sha256': spec_sha256, 'sites': {}}
    assoc_rows = []
    chains_dump = {'generated_at': dt.datetime.now().strftime(FMT), 'sites': {}}

    for site in SITES_ORDER:
        tr_df, _, meta = unlabeled[site]
        cams = meta['cameras']
        emp = emp_by_site[site]
        edges_dump['sites'][site] = {
            'cameras': cams,
            'cam_labels': meta['cam_labels'],
            'empirical_undirected': emp['undirected_edges'],
            'empirical_directed': emp['directed_edges'],
            'regimes': {},
        }
        for reg_name in ('F', 'F16', 'S'):
            pred = predictions[(site, reg_name)]
            tb = pred['topo']
            tid_to_cam = dict(zip(tr_df['tracklet_id'], tr_df['cam']))
            ref_u = {tuple(sorted((e['cam_u'], e['cam_v']))) for e in emp['undirected_edges']}
            edges_dump['sites'][site]['regimes'][reg_name] = {'k_per_cam': tb['k_per_cam'], 'methods': {}}
            for mname, tinfo in tb['topos'].items():
                sc = score_topology_vs_empirical(mname, tinfo, emp, cams)
                topo_rows.append({'site': site, 'regime': reg_name, 'method': mname, **sc})
                edges_dump['sites'][site]['regimes'][reg_name]['methods'][mname] = {
                    'dir_links': [list(x) for x in tinfo['dir_links']],
                    'undir_links': [list(x) for x in sorted({tuple(sorted((a, b))) for a, b in tinfo['dir_links']})],
                    'cam_windows': {f'{a}->{b}': v for (a, b), v in tinfo['cam_windows'].items()},
                    'scores': sc,
                }
            for aname, ainfo in pred['arms'].items():
                pred_c_u = {
                    tuple(sorted((tid_to_cam[v['a']], tid_to_cam[v['b']])))
                    for v in ainfo['links'].values()
                }
                assoc_rows.append({
                    'site': site,
                    'regime': reg_name,
                    'protocol': 'W',
                    'arm': aname,
                    'min_score': ainfo['min_score'],
                    'alpha_or_lam': ainfo['alpha_or_lam'],
                    'n_pred_clusters': ainfo['n_pred_clusters'],
                    'n_pred_handoff_links': len(ainfo['links']),
                    'n_pairs_kept_score_ge_thr': ainfo['n_pairs_kept'],
                    'pred_cam_pairs_covered': len(pred_c_u),
                    'pred_cam_pairs_in_emp': len(pred_c_u & ref_u),
                })
        # Log CF2 sensitivity rows for Regime S triad
        for aname, lset in cf2_predictions[site].items():
            assoc_rows.append({
                'site': site,
                'regime': 'S',
                'protocol': 'CF2',
                'arm': aname,
                'min_score': regimes_by_site[site]['S']['controls'][aname]['min_score']
                if aname in regimes_by_site[site]['S']['controls']
                else regimes_by_site[site]['S']['min_score']['em_full'],
                'alpha_or_lam': regimes_by_site[site]['S']['controls'][aname].get('alpha', '')
                if aname in regimes_by_site[site]['S']['controls']
                else regimes_by_site[site]['S']['em']['full']['lam'],
                'n_pred_clusters': '',
                'n_pred_handoff_links': len(lset),
                'n_pairs_kept_score_ge_thr': '',
                'pred_cam_pairs_covered': '',
                'pred_cam_pairs_in_emp': '',
            })

        # Extract timeline chains under Regime S W triad
        s_link_sets = {arm: predictions[(site, 'S')]['arms'][arm]['links'] for arm in TRIAD_ARMS}
        chains_dump['sites'][site] = {
            'cameras': cams,
            'cam_labels': meta['cam_labels'],
            'duration_min': meta['duration_min'],
            'chains': _extract_chain_records(tr_df, s_link_sets, stage2_verdicts_by_site[site]),
        }

    with open(os.path.join(reports_dir, 'stage3_topology_prf_v1.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.DictWriter(f, list(topo_rows[0].keys()))
        wr.writeheader()
        wr.writerows(topo_rows)
    with open(os.path.join(reports_dir, 'stage3_topology_edges_v1.json'), 'w', encoding='utf-8') as f:
        json.dump(edges_dump, f, ensure_ascii=False, indent=2)
    with open(os.path.join(reports_dir, 'stage3_association_summary_v1.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.DictWriter(f, list(assoc_rows[0].keys()))
        wr.writeheader()
        wr.writerows(assoc_rows)
    with open(os.path.join(reports_dir, 'stage3_timeline_chains_v1.json'), 'w', encoding='utf-8') as f:
        json.dump(chains_dump, f, ensure_ascii=False, indent=2)

    # Extract Regime S (W) triad disagreement pairs across all 3 sites
    all_unseen_by_site = {}
    preverified_counts_by_site = {}
    weights_by_site = {}
    triad_links_by_site = {}
    seq_meta_all = {}
    tr_lookup_all = {}

    for site in SITES_ORDER:
        tr_df, feat_df, meta = unlabeled[site]
        wid = meta['window_id']
        for cam in meta['cameras']:
            sp = os.path.join(data_root, wid, 'tracklets', f'seq_meta_{cam}.json')
            if os.path.isfile(sp):
                seq_meta_all.update(json.load(open(sp, encoding='utf-8')))
        for r in tr_df.itertuples():
            tr_lookup_all[r.tracklet_id] = {
                'cam': r.cam, 't0': float(r.t0), 't1': float(r.t1),
                'screen_start': str(r.screen_start), 'screen_end': str(r.screen_end),
                'window_id': r.window_id, 'label': meta['cam_labels'].get(r.cam, r.cam),
            }

        link_sets = {arm: predictions[(site, 'S')]['arms'][arm]['links'] for arm in TRIAD_ARMS}
        triad_links_by_site[site] = link_sets
        all_keys = sorted(set().union(*(set(ls) for ls in link_sets.values())))
        disagree_keys = [k for k in all_keys if len({k in link_sets[a] for a in TRIAD_ARMS}) > 1]

        pre_map = stage2_verdicts_by_site[site]
        pre_keys = [k for k in disagree_keys if k in pre_map]
        unseen_keys = [k for k in disagree_keys if k not in pre_map]
        preverified_counts_by_site[site] = len(pre_keys)
        all_unseen_by_site[site] = unseen_keys

    # Sampling / census plan per spec section 4.3
    total_unseen = sum(len(v) for v in all_unseen_by_site.values())
    rng = np.random.default_rng(RANDOM_SEED)
    sampled_unseen_by_site = {}
    if total_unseen <= 200:
        for site in SITES_ORDER:
            uk = list(all_unseen_by_site[site])
            sampled_unseen_by_site[site] = uk
            weights_by_site[site] = {
                k: {'w': 1.0, 'n_pop': len(uk), 'n_samp': len(uk), 'stratum': f'{site}_census'}
                for k in uk
            }
    else:
        small_sites = [s for s in SITES_ORDER if len(all_unseen_by_site[s]) <= 60]
        large_sites = [s for s in SITES_ORDER if len(all_unseen_by_site[s]) > 60]
        used_budget = sum(len(all_unseen_by_site[s]) for s in small_sites)
        rem_budget = max(0, 200 - used_budget)
        tot_large = sum(len(all_unseen_by_site[s]) for s in large_sites)
        for s in small_sites:
            uk = list(all_unseen_by_site[s])
            sampled_unseen_by_site[s] = uk
            weights_by_site[s] = {
                k: {'w': 1.0, 'n_pop': len(uk), 'n_samp': len(uk), 'stratum': f'{s}_census'}
                for k in uk
            }
        # Proportional allocation across large sites so total == 200
        alloc = {}
        rem = rem_budget
        for i, s in enumerate(large_sites):
            N_s = len(all_unseen_by_site[s])
            n_s = rem if i == len(large_sites) - 1 else min(N_s, max(1, int(round(rem_budget * N_s / tot_large))))
            alloc[s] = n_s
            rem -= n_s
        for s in large_sites:
            uk = list(all_unseen_by_site[s])
            n_s = alloc[s]
            chosen_idx = sorted(rng.choice(len(uk), size=n_s, replace=False).tolist())
            chosen = [uk[idx] for idx in chosen_idx]
            sampled_unseen_by_site[s] = chosen
            w_val = float(len(uk)) / float(n_s)
            weights_by_site[s] = {
                k: {'w': w_val, 'n_pop': len(uk), 'n_samp': n_s, 'stratum': f'{s}_sample'}
                for k in chosen
            }

    # Include Stage-2 preverified pairs with weight 1.0 inside weights_by_site
    for site in SITES_ORDER:
        for k in stage2_verdicts_by_site[site]:
            if k not in weights_by_site[site]:
                weights_by_site[site][k] = {'w': 1.0, 'n_pop': 1, 'n_samp': 1, 'stratum': 'stage2_preverified'}

    # Build blinded HTML deck + blind key JSON
    blind_pairs_payload = []
    blind_key_records = []
    for site in SITES_ORDER:
        link_sets = triad_links_by_site[site]
        for k in sampled_unseen_by_site[site]:
            ta, tb = k
            ia, ib = tr_lookup_all[ta], tr_lookup_all[tb]
            if (ia['t0'], ia['t1'], ta) <= (ib['t0'], ib['t1'], tb):
                t_first, t_sec, i_first, i_sec = ta, tb, ia, ib
            else:
                t_first, t_sec, i_first, i_sec = tb, ta, ib, ia
            dt_s = round(i_sec['t0'] - i_first['t1'], 2)
            pred_arms = [a for a in TRIAD_ARMS if k in link_sets[a]]
            cu, cv = sorted((i_first['cam'], i_sec['cam']))
            rec_key = {
                'site': site,
                'window_id': i_first['window_id'],
                'canonical_pair': [ta, tb],
                'tracklet_a': t_first,
                'tracklet_b': t_sec,
                'cam_a': i_first['cam'],
                'cam_b': i_sec['cam'],
                'cam_u': cu,
                'cam_v': cv,
                'dt_s': dt_s,
                'predicted_by': pred_arms,
                'weight': weights_by_site[site][k]['w'],
                'stratum': weights_by_site[site][k]['stratum'],
            }
            blind_key_records.append(rec_key)

    # Shuffle blinded order across all pairs deterministically so card position reveals nothing
    order = rng.permutation(len(blind_key_records)).tolist()
    shuffled_records = []
    for idx, pos in enumerate(order, 1):
        rk = blind_key_records[pos]
        rk['disagree_id'] = f's3d_{idx:04d}'
        shuffled_records.append(rk)

    blind_pairs_payload, tracklets_meta = build_blind_deck_payloads(shuffled_records, tr_lookup_all, seq_meta_all)
    blind_html, deck_hash = build_blinded_disagreement_html(blind_pairs_payload, tracklets_meta, data_root=data_root)
    html_path = os.path.join(data_root, 'review_stage3_disagreements.html')
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(blind_html)

    blind_key_out = {
        'generated_at': dt.datetime.now().strftime(FMT),
        'spec_sha256': spec_sha256,
        'deck_hash': deck_hash,
        'arms': list(TRIAD_ARMS),
        'total_unseen': total_unseen,
        'sampled_total': len(shuffled_records),
        'per_site_counts': {
            s: {
                'n_preverified': preverified_counts_by_site[s],
                'n_unseen_pop': len(all_unseen_by_site[s]),
                'n_unseen_sampled': len(sampled_unseen_by_site[s]),
            }
            for s in SITES_ORDER
        },
        'records': shuffled_records,
    }
    with open(os.path.join(reports_dir, 'stage3_disagreement_blind_key_v1.json'), 'w', encoding='utf-8') as f:
        json.dump(blind_key_out, f, ensure_ascii=False, indent=2)

    # Summarize partial / current disagreement results using Stage-2 preverified pairs
    write_disagreement_summaries(
        predictions=predictions,
        stage2_verdicts_by_site=stage2_verdicts_by_site,
        blind_key=blind_key_out,
        extra_verdicts_by_site=None,
        reports_dir=reports_dir,
    )
    write_stage3_report(reports_dir=reports_dir, data_root=data_root)
    print(f'[4/5] Generated blinded matcher: {html_path} ({len(blind_pairs_payload)} unseen pairs; deck_hash={deck_hash})', flush=True)
    return spec_sha256, calib_summary, topo_rows, assoc_rows, blind_key_out


def write_disagreement_summaries(predictions, stage2_verdicts_by_site, blind_key, extra_verdicts_by_site=None, reports_dir=REPORTS_V1_DIR):
    """Compute per-site and pooled disagreement delta_TP / delta_FP and also record secondary Regime F / plain counts."""
    extra_verdicts_by_site = extra_verdicts_by_site or {}
    weights_lookup = {s: {} for s in SITES_ORDER}
    for s in SITES_ORDER:
        for k in stage2_verdicts_by_site[s]:
            weights_lookup[s][k] = {'w': 1.0, 'n_pop': 1, 'n_samp': 1, 'stratum': 'stage2_preverified'}
    stage3_verdict_counts = {
        s: {'same': 0, 'diff': 0, 'unsure': 0, 'unreviewed': 0, 'total': 0}
        for s in SITES_ORDER
    }
    for rk in blind_key.get('records') or []:
        s = rk['site']
        k = tuple(rk['canonical_pair'])
        weights_lookup[s][k] = {
            'w': float(rk['weight']),
            'n_pop': blind_key['per_site_counts'][s]['n_unseen_pop'],
            'n_samp': blind_key['per_site_counts'][s]['n_unseen_sampled'],
            'stratum': rk['stratum'],
        }
        v_ext = (extra_verdicts_by_site.get(s) or {}).get(k, '')
        stage3_verdict_counts[s]['total'] += 1
        if v_ext in ('same', 'diff', 'unsure'):
            stage3_verdict_counts[s][v_ext] += 1
        else:
            stage3_verdict_counts[s]['unreviewed'] += 1
    stage3_verdict_counts['total'] = {
        kk: sum(stage3_verdict_counts[s][kk] for s in SITES_ORDER)
        for kk in ('same', 'diff', 'unsure', 'unreviewed', 'total')
    }

    csv_rows = []
    summary = {
        'generated_at': dt.datetime.now().strftime(FMT),
        'deck_hash': blind_key['deck_hash'],
        'per_site_counts': blind_key['per_site_counts'],
        'stage3_verdict_counts': stage3_verdict_counts,
        'sites': {},
        'pooled': [],
        'secondary_regimes': [],
    }
    pooled_link_sets = {a: set() for a in TRIAD_ARMS}
    pooled_verdicts = {}
    pooled_weights = {}

    for site in SITES_ORDER:
        link_sets = {a: predictions[(site, 'S')]['arms'][a]['links'] for a in TRIAD_ARMS}
        vmap = dict(stage2_verdicts_by_site[site])
        for k, v in (extra_verdicts_by_site.get(site) or {}).items():
            vmap[k] = v
        rows = compute_pairwise_diff_metrics(link_sets, vmap, weights_lookup[site], arms=TRIAD_ARMS)
        for r in rows:
            csv_rows.append({'site': site, **r})
        summary['sites'][site] = rows

        # Namespaced keys for pooled summary across sites
        for a in TRIAD_ARMS:
            for k in link_sets[a]:
                pooled_link_sets[a].add((site, k))
        for k, v in vmap.items():
            pooled_verdicts[(site, k)] = v
        for k, winfo in weights_lookup[site].items():
            pooled_weights[(site, k)] = {**winfo, 'stratum': f'{site}::{winfo["stratum"]}'}

    pooled_rows = compute_pairwise_diff_metrics(pooled_link_sets, pooled_verdicts, pooled_weights, arms=TRIAD_ARMS)
    for r in pooled_rows:
        csv_rows.append({'site': 'pooled', **r})
    summary['pooled'] = pooled_rows

    # Also log raw symmetric-difference counts for plain triad & Regime F
    for reg_name in ('F', 'S'):
        for setting, arms in (('full', TRIAD_ARMS), ('plain', ('a01_plain', 'em_bonus_plain', 'em_gatea_plain'))):
            for site in SITES_ORDER:
                ls = {a: set(predictions[(site, reg_name)]['arms'][a]['links']) for a in arms}
                summary['secondary_regimes'].append({
                    'site': site, 'regime': reg_name, 'setting': setting,
                    'n_links': {a: len(ls[a]) for a in arms},
                    'n_sym_diff_bonus_vs_a01': len(ls[arms[1]] ^ ls[arms[0]]),
                    'n_sym_diff_bonus_vs_gatea': len(ls[arms[1]] ^ ls[arms[2]]),
                })

    with open(os.path.join(reports_dir, 'stage3_disagreements_summary_v1.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    with open(os.path.join(reports_dir, 'stage3_disagreements_summary_v1.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.DictWriter(f, list(csv_rows[0].keys()))
        wr.writeheader()
        wr.writerows(csv_rows)
    return summary


def write_stage3_report(reports_dir=REPORTS_V1_DIR, data_root=DATASET_V1_DIR):
    """Render consolidated Markdown report stage3_site_study_report_v1.md from Stage-3 JSON/CSV outputs."""
    calib = json.load(open(os.path.join(reports_dir, 'stage3_calibrated_params_v1.json'), encoding='utf-8'))
    prf_rows = list(csv.DictReader(open(os.path.join(reports_dir, 'stage3_topology_prf_v1.csv'), encoding='utf-8-sig')))
    assoc_rows = list(csv.DictReader(open(os.path.join(reports_dir, 'stage3_association_summary_v1.csv'), encoding='utf-8-sig')))
    dis = json.load(open(os.path.join(reports_dir, 'stage3_disagreements_summary_v1.json'), encoding='utf-8'))
    postclean_p = os.path.join(reports_dir, 'stage3_postclean_sensitivity_v1.json')
    postclean = json.load(open(postclean_p, encoding='utf-8')) if os.path.isfile(postclean_p) else None

    site_cn = {
        'suhexi': '招商site-SH (`suhexi`)',
        'jinan_ch': 'site-JN (`jinan_ch`)',
        'xian': '西安作业面负对照 (`xian`)',
    }
    prf_map = {(r['site'], r['regime'], r['method']): r for r in prf_rows}
    assoc_map = {(r['site'], r['regime'], r['protocol'], r['arm']): r for r in assoc_rows}
    s3_vc = dis.get('stage3_verdict_counts') or {}
    key_pairs = (('em_bonus_full', 'a01_full'), ('em_gatea_full', 'a01_full'), ('em_bonus_full', 'em_gatea_full'))

    lines = [
        '# Stage-3 实证工地基准测试报告（`site-study-v1`）',
        '',
        f'> **生成时间**：{dt.datetime.now().strftime(FMT)} · 事前规格 [`site_study_spec_20261128.md`](./site_study_spec_20261128.md) (`sha256={calib["spec_sha256"]}`)',
        '> **严格隔离声明**：全部方法与参数校准均零身份标签；MTMMC 仅读 `m4-pred-v1` 6 个 tune 场景同镜重叠负对（`N = 155,563`），未读 test 场景 `s14/s17/s19`；结果独立于 MTMMC 确证性判定之外。',
        '',
        '## 1. 无标签工地尺度校准摘要（`Regime F` 冻结室内参数 vs `Regime S` 工地校准）',
        '',
        '| 工地 | 机位数 | 清洗后轨迹 | 时长 (min) | 同镜重叠负对 (`p98 / p99`) | `tau_site(0.75 / 0.80 / 0.85)` | `Cho theta_sim` (`F→S`) | `Lin pre_dist` (`F→S`) | `n_min / min_trans_signed` (`F→S`) |',
        '|---|---:|---:|---:|---:|---|---:|---:|---|',
    ]
    for s in SITES_ORDER:
        so = calib['sites'][s]
        mt, dg = so['meta'], so['calibration_diag']
        lines.append(
            f"| {site_cn[s]} | {len(mt['cameras'])} | {mt['n_tracks']} | {mt['duration_min']:.2f} | "
            f"{dg['n_neg_pairs']} (`{dg['neg_p98']:.4f} / {dg['neg_p99']:.4f}`) | "
            f"`{dg['tau_site_075']:.4f} / {dg['tau_site_080']:.4f} / {dg['tau_site_085']:.4f}` | "
            f"0.4500 → **{so['regime_S_cho']['theta_sim']:.4f}** | "
            f"0.2000 → **{so['regime_S_lin_all']['pre_dist']:.4f}** | "
            f"`3 / 3` → **`{dg['n_min_dur']} / {dg['min_trans_signed']}`** |"
        )

    lines += [
        '',
        '## 2. 无监督相机网络拓扑推断结果',
        '',
        '| 工地 | 参数组 | 方法 | 无向边 `TP / FP / FN` | 无向 `P / R / F1` | 常走通道 (`n≥2`) 召回 | 有向 `P / R / F1` | 零转移对 `FP / 总数` (特异性) | Zone边 (自环) | 共有向边时间窗命中 / 中位误差 |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---|',
    ]
    for s in SITES_ORDER:
        for reg in ('F', 'F16', 'S'):
            for m in ('em_full', 'em_plain', 'cho', 'chow', 'lin_all'):
                r = prf_map[(s, reg, m)]
                win_str = '—' if not r['shared_dir_win_n'] or r['shared_dir_win_n'] == '0' else f"{float(r['shared_dir_win_hit']):.2f} ({r['shared_dir_win_n']}) / {float(r['shared_dir_med_err_s']):.1f}s"
                lines.append(
                    f"| {s} | `{reg}` | `{m}` | {r['undir_tp']}/{r['undir_fp']}/{r['undir_fn']} | "
                    f"{float(r['undir_p']):.3f}/{float(r['undir_r']):.3f}/**{float(r['undir_f1']):.3f}** | "
                    f"{r['rec2_hit']} ({r['rec2_recall'] or '—'}) | "
                    f"{float(r['dir_p']):.3f}/{float(r['dir_r']):.3f}/{float(r['dir_f1']):.3f} | "
                    f"**{r['null_fp']}/{r['null_pairs']}** ({float(r['specificity']):.4f}) | "
                    f"{r['n_zone_links']} ({r['n_self_edges']}) | {win_str} |"
                )

    lines += [
        '',
        '### 关键实证发现（基于已定稿实证边表与零标签统计）',
        '',
        '- **site-SH (`suhexi`, 8路地面连通网)**：直接沿用 MTMMC 冻结室内参数（`Regime F`, `T_s=24s`）时，`em_full` 与 `em_plain` 已实现 **100% 精度（`3/3`, `0/17` 零边假阳性）**，但 `24s` 窗口漏掉了更长的地面步行过渡（召回 `0.273`）。启用零标签工地校准 **`Regime S`**（`180s` 室外视野、`tau_site` 同误配率映射、`n_min=2`）后：`em_full` 维持 **`P = 1.000 (5/5, spec = 1.000)`** 且召回翻倍至 **`0.455`（`F1 = 0.625`，对 `n≥2` 常走通道召回 `5/8 = 0.625`，所有 7 条共有向边 100% 落入预测时间窗）**；`em_plain` 取得最高无向 F1 **`0.667` (`6/7`, `P=0.857, R=0.545`)**；`lin_all` 清除了 `Regime F` 下的 1 条假边并从 `F1=0.588` 提升至 **`0.625 (5/5, P=1.000)`**（中位窗误差由 `246.9s` 降至 `29.1s`）。`Cho (1s/3s)` 受无 1:1 约束的贪心近邻竞争影响，召回仅 `0.091–0.182`。',
        '- **济南 (`jinan_ch`, 10路大工地稀疏现场 · 60 min)**：未校准 `Regime F` 下高同质工装导致竞争者严重泛滥（`lin_all` `21/38` 零边假阳性、`P=0.160`；`cho/chow` `6–11/38` 假阳性、`P=0.143–0.214`；`em_plain` `12/38` 假阳性），而 `em_full` 仅产生 `2/38` 假边（`spec=0.947`）。需要指出：济南实证 7 条边中 **6/7 条仅观测到单名工人（`n_same = 1`）**，仅 `ch11 <-> ch16` 为高频通道（`n_same = 4`）。在 `Regime S`（`n_min = 3`）下，`em_plain` 准确检出唯一高频通道 `ch11 <-> ch16`（`n≥2 recall = 1.0 (1/1)`，窗中心误差仅 `23.7s`）；而 `em_full` 因 `reentry=True` 产生 **52/57 条同镜自环边** 稀释了 `p = n / out[src]` 分母并导致该通道被 `p_min=0.05` 或 E0 同镜截留抑制——与 MTMMC 发现的 `self-edge dilution` 失效机制完全吻合。',
        '- **西安 (`xian_20231218`, 7路孤立作业面负对照)**：21 组相机对中有 20 组实证确认零转移。`em_full` 在 `Regime F` 与 `Regime S` 下均保持 **`0/20` 假阳性（特异性 `1.000`）**；`Regime S` 将 `lin_all` 零边假阳性由 `3/20` 降至 **`1/20` (`spec=0.950`)**、`chow` 由 `4/20` 降至 **`2/20` (`spec=0.900`)**；`em_plain` 命中仅有的重叠边但付出 `4/20` 假阳性代价（`spec=0.800`）。',
        '',
        '## 3. 跨镜头关联（`W` vs `CF2`）与分歧对最小身份核验结果',
        '',
        '| 工地 | 模式 | `a01_full` 阈值 / 预测边 | `em_bonus_full` 阈值 / 预测边 | `em_gatea_full` 阈值 / 预测边 | Stage-2 先期命中 | 盲审分歧对 (100% 普查: `same / diff / unsure / 待审`) |',
        '|---|---|---|---|---|---:|---|',
    ]
    for s in SITES_ORDER:
        c = dis['per_site_counts'][s]
        vc = s3_vc.get(s) or {'same': 0, 'diff': 0, 'unsure': 0, 'unreviewed': c['n_unseen_pop'], 'total': c['n_unseen_pop']}
        a1 = assoc_map[(s, 'S', 'W', 'a01_full')]
        eb = assoc_map[(s, 'S', 'W', 'em_bonus_full')]
        eg = assoc_map[(s, 'S', 'W', 'em_gatea_full')]
        lines.append(
            f"| {s} | `S / W` | `{float(a1['min_score']):.4f}` / **{a1['n_pred_handoff_links']}** ({a1['pred_cam_pairs_covered']} 对相机) | "
            f"`{float(eb['min_score']):.4f}` / **{eb['n_pred_handoff_links']}** ({eb['pred_cam_pairs_covered']} 对) | "
            f"`{float(eg['min_score']):.4f}` / **{eg['n_pred_handoff_links']}** ({eg['pred_cam_pairs_covered']} 对) | "
            f"{c['n_preverified']} | **{c['n_unseen_pop']}** (`{vc['same']} / {vc['diff']} / {vc['unsure']} / {vc['unreviewed']}`) |"
        )
        c1 = assoc_map[(s, 'S', 'CF2', 'a01_full')]
        c2 = assoc_map[(s, 'S', 'CF2', 'em_bonus_full')]
        c3 = assoc_map[(s, 'S', 'CF2', 'em_gatea_full')]
        lines.append(
            f"| {s} | `S / CF2` | — / {c1['n_pred_handoff_links']} | — / {c2['n_pred_handoff_links']} | — / {c3['n_pred_handoff_links']} | — | — |"
        )

    tot_unseen = sum(dis['per_site_counts'][s]['n_unseen_pop'] for s in SITES_ORDER)
    tot_prev = sum(dis['per_site_counts'][s]['n_preverified'] for s in SITES_ORDER)
    any_unseen_left = any(r['n_unseen'] > 0 for r in dis['pooled'] if r['treatment'] == 'known_only')
    tot_vc = s3_vc.get('total') or {'same': 0, 'diff': 0, 'unsure': 0, 'unreviewed': tot_unseen, 'total': tot_unseen}

    lines += [
        '',
        f'- **人工盲审规模与完成度**：跨三工地三组核心方法（`a01_full`, `em_bonus_full`, `em_gatea_full`，`Regime S / W`）共产生未审分歧对 **{tot_unseen}** 对（`suhexi: {dis["per_site_counts"]["suhexi"]["n_unseen_pop"]}`、`jinan_ch: {dis["per_site_counts"]["jinan_ch"]["n_unseen_pop"]}`、`xian: {dis["per_site_counts"]["xian"]["n_unseen_pop"]}`），≤ 200 上限采用 **100% 全量普查**（另有 **{tot_prev}** 对已直接命中 Stage-2 人工确证结论；合计全部涉及并集分歧对已裁决 `100%`）。当前 Stage-3 盲审裁决总计：`same = {tot_vc["same"]}`、`diff = {tot_vc["diff"]}`、`unsure = {tot_vc["unsure"]}`、`unreviewed = {tot_vc["unreviewed"]}`。',
        f'- **盲审校对器**：[`review_stage3_disagreements.html`](file:///D:/cnt-exp/data/site_dataset_v1/review_stage3_disagreements.html)（`deck_hash={dis["deck_hash"]}`；方法名称、得分与排序已全量盲化打乱，零外网请求）。',
        '',
        f'### 3.1 预规格盲审两两分歧净差表（`{"仅基于 Stage-2 先期命中对的下界，待盲审完成后更新" if any_unseen_left else "全量普查定稿 · SE = 0"}`）',
        '',
        '#### 分工地两两净差（`known_only` 主口径）',
        '',
        '| 工地 | `arm_a - arm_b` | `|A\\B| / |B\\A|` (对称差总计) | 已裁决 / 待审 | `ΔTP` | `ΔFP` |',
        '|---|---|---:|---:|---:|---:|',
    ]
    for s in SITES_ORDER:
        rmap = {(r['treatment'], r['arm_a'], r['arm_b']): r for r in dis['sites'][s]}
        for pa, pb in key_pairs:
            r = rmap[('known_only', pa, pb)]
            lines.append(
                f"| {s} | `{pa} - {pb}` | {r['n_only_a']} / {r['n_only_b']} ({r['n_sym_diff']}) | "
                f"{r['n_resolved']} / **{r['n_unseen']}** | **{r['delta_tp_hat']:+.1f}** | **{r['delta_fp_hat']:+.1f}** |"
            )

    lines += [
        '',
        '#### 三工地合并及 `unsure` 处理口径敏感性（`pooled`）',
        '',
        '| `unsure` 处理口径 | `arm_a - arm_b` | `|A\\B| / |B\\A|` (对称差总计) | 已裁决 / 待审 | `ΔTP` | `ΔFP` |',
        '|---|---|---:|---:|---:|---:|',
    ]
    pmap = {(r['treatment'], r['arm_a'], r['arm_b']): r for r in dis['pooled']}
    for trt in ('known_only', 'strict_unsure_as_diff', 'lenient_unsure_as_same'):
        for pa, pb in key_pairs:
            r = pmap[(trt, pa, pb)]
            lines.append(
                f"| `{trt}` | `{pa} - {pb}` | {r['n_only_a']} / {r['n_only_b']} ({r['n_sym_diff']}) | "
                f"{r['n_resolved']} / **{r['n_unseen']}** | **{r['delta_tp_hat']:+.1f}** | **{r['delta_fp_hat']:+.1f}** |"
            )

    if not any_unseen_left:
        suh_map = {(r['treatment'], r['arm_a'], r['arm_b']): r for r in dis['sites']['suhexi']}
        jnc_map = {(r['treatment'], r['arm_a'], r['arm_b']): r for r in dis['sites']['jinan_ch']}
        xan_map = {(r['treatment'], r['arm_a'], r['arm_b']): r for r in dis['sites']['xian']}
        suh_ba = suh_map[('known_only', 'em_bonus_full', 'a01_full')]
        suh_ga = suh_map[('known_only', 'em_gatea_full', 'a01_full')]
        suh_bg = suh_map[('known_only', 'em_bonus_full', 'em_gatea_full')]
        jnc_ba = jnc_map[('known_only', 'em_bonus_full', 'a01_full')]
        jnc_ga = jnc_map[('known_only', 'em_gatea_full', 'a01_full')]
        jnc_bg = jnc_map[('known_only', 'em_bonus_full', 'em_gatea_full')]
        xan_ba = xan_map[('known_only', 'em_bonus_full', 'a01_full')]
        xan_ga = xan_map[('known_only', 'em_gatea_full', 'a01_full')]
        pool_ba = pmap[('known_only', 'em_bonus_full', 'a01_full')]
        pool_ga = pmap[('known_only', 'em_gatea_full', 'a01_full')]
        pool_bg_k = pmap[('known_only', 'em_bonus_full', 'em_gatea_full')]
        pool_bg_s = pmap[('strict_unsure_as_diff', 'em_bonus_full', 'em_gatea_full')]
        pool_bg_l = pmap[('lenient_unsure_as_same', 'em_bonus_full', 'em_gatea_full')]
        lines += [
            '',
            '### 盲审结论摘要（按工地与敏感性口径逐项报告）',
            '',
            f'- **site-SH (`suhexi`)**：相较纯外观基线 `a01_full`，加法先验 (`em_bonus_full`) 与硬门控 (`em_gatea_full`) 均多检出 **+{int(round(suh_ba["delta_tp_hat"]))} 条**真实跨镜头交接，但均伴随一定新增误配（加法先验 `ΔFP = {suh_ba["delta_fp_hat"]:+.0f}`，硬门控 `ΔFP = {suh_ga["delta_fp_hat"]:+.0f}`）；直接比较两者，**`em_bonus_full - em_gatea_full` 为 `ΔTP = {suh_bg["delta_tp_hat"]:+.0f}, ΔFP = {suh_bg["delta_fp_hat"]:+.0f}`**。',
            f'- **济南 (`jinan_ch`)**：受高频同质 PPE 与前述 `reentry` 自环稀释效应影响，`em_bonus_full` 与 `em_gatea_full` 相对 `a01_full` 分别净消除 **{abs(int(round(jnc_ba["delta_fp_hat"])))} 条** 与 **{abs(int(round(jnc_ga["delta_fp_hat"])))} 条** 跨相机误配（`ΔFP = {jnc_ba["delta_fp_hat"]:+.0f}` vs `{jnc_ga["delta_fp_hat"]:+.0f}`），同时两者均丢失了 **3 条**单次偶发交接（`ΔTP = {jnc_ba["delta_tp_hat"]:+.0f}`）；同一拓扑下 `em_bonus_full - em_gatea_full` 取得 `ΔTP = {jnc_bg["delta_tp_hat"]:+.0f}, ΔFP = {jnc_bg["delta_fp_hat"]:+.0f}`。',
            f'- **西安 (`xian`)**：`em_bonus_full` 与 `em_gatea_full` 均完全抑制了 `a01_full` 产生的唯一 1 条跨相机误配（`ΔTP = {xan_ba["delta_tp_hat"]:+.0f}, ΔFP = {xan_ba["delta_fp_hat"]:+.0f}`；硬门控同理 `ΔFP = {xan_ga["delta_fp_hat"]:+.0f}`）。',
            f'- **三工地合并（`pooled`）**：主口径 (`known_only`) 下，`em_bonus_full - a01_full` 为 **`ΔTP = {pool_ba["delta_tp_hat"]:+.0f}, ΔFP = {pool_ba["delta_fp_hat"]:+.0f}`**（同时提升真阳性并减少误配），而 `em_gatea_full - a01_full` 为 **`ΔTP = {pool_ga["delta_tp_hat"]:+.0f}, ΔFP = {pool_ga["delta_fp_hat"]:+.0f}`**；直接使用同一学出拓扑比较两种用法，`em_bonus_full - em_gatea_full` 在 `known_only` 下 **`ΔTP = {pool_bg_k["delta_tp_hat"]:+.0f}, ΔFP = {pool_bg_k["delta_fp_hat"]:+.0f}`**，在严格 `strict_unsure_as_diff` 下 **`ΔFP = {pool_bg_s["delta_fp_hat"]:+.0f}`**，在宽松 `lenient_unsure_as_same` 下为 **`ΔTP = {pool_bg_l["delta_tp_hat"]:+.0f}, ΔFP = {pool_bg_l["delta_fp_hat"]:+.0f}`**。',
        ]

    if postclean:
        pe_ed = postclean.get('edits_summary') or {}
        tot_ed_tr = sum(v.get('n_edited', 0) for v in pe_ed.values())
        tot_del_cr = sum(v.get('n_deleted_crops', 0) for v in pe_ed.values())
        lines += [
            '',
            '### 3.2 Stage-3 盲审期间同镜异人切片补洗稳健性核查（事后敏感性）',
            '',
            f'> **事后声明**：盲审过程中人工发现部分轨迹末尾混入其他工人切片，共对 **{tot_ed_tr}** 条轨迹执行了单帧/尾帧删除（累计删除 **{tot_del_cr}** 张采样切片，0 条切分、0 条整条作废；全部被编辑轨迹保留检测框 `>= 5`，有效轨迹总数维持 `505 / 2330 / 461` 不变），已通过 `raw_backup` 原始坐标合并脚本 [`apply_tracklet_edits.py`](file:///D:/cnt-exp/scripts/site_dataset/apply_tracklet_edits.py) 同步修正轨迹与 ReID 特征。本节在补洗后新特征上重跑 `Regime S`，**仅作事后稳健性对比，不替代 3.1 节事前冻结基线结论**。',
            '',
            '| 工地 | 补洗轨迹数 / 删帧数 | `Regime S` 拓扑对比 (`基线 → 补洗后` 无向 F1 · 零转移特异性) | `a01_full` / `em_bonus_full` / `em_gatea_full` 补洗后预测边 |',
            '|---|---:|---|---:|',
        ]
        for s in SITES_ORDER:
            ed_s = pe_ed.get(s) or {}
            t_post = postclean['sites'][s]['topology']
            a_post = postclean['sites'][s]['association_counts']
            base_em = prf_map[(s, 'S', 'em_full')]
            base_ep = prf_map[(s, 'S', 'em_plain')]
            post_em = t_post['em_full']
            post_ep = t_post['em_plain']
            lines.append(
                f"| {s} | {ed_s.get('n_edited', 0)} 条 / {ed_s.get('n_deleted_crops', 0)} 帧 | "
                f"`em_full`: F1 {float(base_em['undir_f1']):.3f}→**{post_em['undir_f1']:.3f}** (spec {float(base_em['specificity']):.3f}→**{post_em['specificity']:.3f}**); "
                f"`em_plain`: F1 {float(base_ep['undir_f1']):.3f}→**{post_ep['undir_f1']:.3f}** (spec {float(base_ep['specificity']):.3f}→**{post_ep['specificity']:.3f}**) | "
                f"{a_post['a01_full']['n_pred_handoff_links']} / {a_post['em_bonus_full']['n_pred_handoff_links']} / {a_post['em_gatea_full']['n_pred_handoff_links']} |"
            )

        pc_pool = {(r['arm_a'], r['arm_b']): r for r in postclean['pooled_known_only']}
        lines += [
            '',
            '| 补洗后 `pooled` 两两比较 (`known_only`) | `|A\\B| / |B\\A|` | 已核对 / 新产生未核对 (`n_unseen`) | `ΔTP` (已核对部分) | `ΔFP` (已核对部分) |',
            '|---|---:|---:|---:|---:|',
        ]
        for pa, pb in key_pairs:
            rp = pc_pool[(pa, pb)]
            lines.append(
                f"| `{pa} - {pb}` | {rp['n_only_a']} / {rp['n_only_b']} ({rp['n_sym_diff']}) | "
                f"{rp['n_resolved']} / {rp['n_unseen']} | **{rp['delta_tp_hat']:+.1f}** | **{rp['delta_fp_hat']:+.1f}** |"
            )

    lines += [
        '',
        '## 4. 生成图件与可复现工作流索引',
        '',
        '- **非图像论文插图**：[`fig_site_topology.pdf`](./fig_site_topology.pdf) / [`fig_site_topology.png`](./fig_site_topology.png)、[`fig_site_timelines.pdf`](./fig_site_timelines.pdf) / [`fig_site_timelines.png`](./fig_site_timelines.png)',
        '- **完整数据表**：[`stage3_calibrated_params_v1.json`](./stage3_calibrated_params_v1.json)、[`stage3_topology_prf_v1.csv`](./stage3_topology_prf_v1.csv)、[`stage3_topology_edges_v1.json`](./stage3_topology_edges_v1.json)、[`stage3_association_summary_v1.csv`](./stage3_association_summary_v1.csv)、[`stage3_disagreements_summary_v1.csv`](./stage3_disagreements_summary_v1.csv)、[`stage3_postclean_sensitivity_v1.json`](./stage3_postclean_sensitivity_v1.json)',
        f'- **盲审回灌状态**：{"待导入 `verified_stage3_disagreements.json`。" if any_unseen_left else "已完成全量 165 对盲审裁决与 29 条同镜切片补洗回灌，并更新全部摘要表与论文图件。"}可随时幂等重跑回灌命令：',
        '  ```powershell',
        '  $env:PYTHONPATH = \'D:\\cnt-exp\\src;D:\\cnt-exp\\scripts\'',
        '  python -P D:\\cnt-exp\\scripts\\site_dataset\\stage3_site_study.py --ingest-disagreements D:\\cnt-exp\\data\\site_dataset_v1\\verified_stage3_disagreements.json',
        '  ```',
    ]

    out_md = os.path.join(reports_dir, 'stage3_site_study_report_v1.md')
    with open(out_md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'wrote {out_md}', flush=True)
    return out_md


def merge_stage3_edits_to_raw_coords(stage2_edits, stage3_edits_for_site, raw_seq_meta, clean_seq_meta):
    """Map Stage-3 edits from displayed crop indices back to immutable raw_backup indices via grid_idxs."""
    merged = json.loads(json.dumps(stage2_edits or {}))
    for tid, ed3 in sorted((stage3_edits_for_site or {}).items()):
        if not isinstance(ed3, dict):
            continue
        ed2 = merged.get(tid) or {}
        has_act3 = bool(ed3.get('dropped') or ed3.get('kept_count') == 0 or ed3.get('deleted_crops') or ed3.get('split_before'))
        if not has_act3 and not ed3.get('reviewed_clean') and not ed3.get('note'):
            continue

        rm = raw_seq_meta.get(tid)
        cm = clean_seq_meta.get(tid) or rm
        if not rm or not cm:
            merged[tid] = dict(ed3)
            continue

        raw_grids = [int(g) for g in rm['grid_idxs']]
        clean_grids = [int(g) for g in cm['grid_idxs']]
        g_to_raw = {g: idx for idx, g in enumerate(raw_grids)}
        assert len(g_to_raw) == len(raw_grids), f'duplicate raw grid_idxs for {tid}'
        prior_deleted = {idx for idx, g in enumerate(raw_grids) if g not in set(clean_grids)}

        s3_del = {
            g_to_raw[clean_grids[int(c)]]
            for c in (ed3.get('deleted_crops') or [])
            if 0 <= int(c) < len(clean_grids) and clean_grids[int(c)] in g_to_raw
        }
        s3_spl = {
            g_to_raw[clean_grids[int(c)]]
            for c in (ed3.get('split_before') or [])
            if 0 <= int(c) < len(clean_grids) and clean_grids[int(c)] in g_to_raw
        }

        all_del = sorted(set(ed2.get('deleted_crops') or []) | prior_deleted | s3_del)
        all_spl = sorted((set(ed2.get('split_before') or []) | s3_spl) - {0})
        dropped = bool(ed2.get('dropped')) or bool(ed3.get('dropped')) or (ed3.get('kept_count') == 0) or (len(all_del) >= len(raw_grids))
        notes = [x for x in (ed2.get('note', ''), ed3.get('note', '')) if x]
        merged[tid] = {
            'window_id': rm.get('window_id', ed3.get('window_id', '')),
            'cam': rm.get('cam', ed3.get('cam', '')),
            'k': int(rm['k']),
            'deleted_crops': all_del,
            'kept_crops': [i for i in range(len(raw_grids)) if i not in set(all_del)],
            'kept_count': 0 if dropped else max(0, len(raw_grids) - len(all_del)),
            'split_before': all_spl,
            'dropped': dropped,
            'reviewed_clean': bool(ed2.get('reviewed_clean')) or bool(ed3.get('reviewed_clean')),
            'note': notes[0] if len(notes) == 1 else (notes[0] if len(notes) == 2 and notes[0] == notes[1] else '; '.join(notes)),
        }
    return merged


def parse_ingested_disagreements(json_path, blind_key):
    """Parse user-exported verified_stage3_disagreements.json -> ({site: {pair: verdict}}, edits_by_site, counts)."""
    imp = json.load(open(json_path, encoding='utf-8'))
    assert imp.get('deck_hash') == blind_key.get('deck_hash'), 'deck_hash mismatch between JSON and blind key'
    rec_by_id = {r['disagree_id']: r for r in blind_key['records']}

    t_edits = imp.get('tracklet_edits') or {}
    edits_by_site = {s: {} for s in SITES_ORDER}
    dropped_tids = set()
    for tid, ed in t_edits.items():
        site_guess = 'suhexi' if tid.startswith('suhexi') else ('jinan_ch' if tid.startswith('jinan') else 'xian')
        edits_by_site[site_guess][tid] = ed
        if ed.get('dropped') or ed.get('kept_count') == 0:
            dropped_tids.add(tid)

    extra_by_site = {s: {} for s in SITES_ORDER}
    counts = {'same': 0, 'diff': 0, 'unsure': 0, 'unreviewed': 0, 'dropped_pairs': 0}
    for p in imp.get('pairs') or []:
        did = p['disagree_id']
        rk = rec_by_id.get(did)
        assert rk is not None, f'unknown disagree_id {did}'
        v = (p.get('verdict') or '').strip().lower()
        is_drop = (p.get('tracklet_a') in dropped_tids or p.get('tracklet_b') in dropped_tids
                   or p.get('dropped_a') or p.get('dropped_b'))
        if not v and is_drop:
            v = 'diff'
            counts['dropped_pairs'] += 1
        if v in ('same', 'diff', 'unsure'):
            counts[v] += 1
            extra_by_site[rk['site']][tuple(rk['canonical_pair'])] = v
        else:
            counts['unreviewed'] += 1
    return extra_by_site, edits_by_site, counts


def run_postclean_sensitivity(extra_by_site, edits_by_site, stage2_verdicts_by_site, emp_by_site, m4, m3, neg_mtmmc, data_root=DATASET_V1_DIR, feat_root=FEATURES_V1_DIR, reports_dir=REPORTS_V1_DIR):
    """Re-run Regime S (W) topology & triad association on live post-Stage-3 cleaned tracklets as post-hoc robustness."""
    out = {
        'generated_at': dt.datetime.now().strftime(FMT),
        'note': 'Post-hoc robustness check on live post-Stage-3 cropped tracklets/features; does not replace pre-specified baseline.',
        'edits_summary': {},
        'sites': {},
        'pooled_known_only': [],
    }
    pooled_ls = {a: set() for a in TRIAD_ARMS}
    pooled_v = {}
    pooled_w = {}

    for site in SITES_ORDER:
        s_ed = edits_by_site.get(site) or {}
        out['edits_summary'][site] = {
            'n_edited': sum(1 for e in s_ed.values() if (e.get('deleted_crops') or []) or (e.get('split_before') or []) or e.get('dropped')),
            'n_deleted_crops': sum(len(e.get('deleted_crops') or []) for e in s_ed.values()),
            'n_splits': sum(len(e.get('split_before') or []) for e in s_ed.values()),
            'n_drops': sum(1 for e in s_ed.values() if e.get('dropped') or e.get('kept_count') == 0),
        }

        tr_df, feat_df, meta = load_site_unlabeled(site, data_root, feat_root, reports_dir, strict_expected_counts=False)
        neg_site = same_cam_neg_cosines(tr_df, feat_df, overlap_s=2.0)
        reg_s = build_site_regime_configs(m4, m3, neg_mtmmc, neg_site, meta['duration_min'])['S']
        tb = infer_topologies(tr_df, feat_df, meta['cameras'], reg_s, fps=SITE_FPS)
        arms = associate_arms(tr_df, feat_df, meta['cameras'], tb['gms'], tb, reg_s, fps=SITE_FPS, arms_subset=set(TRIAD_ARMS))

        topo_scores = {
            mname: score_topology_vs_empirical(mname, tb['topos'][mname], emp_by_site[site], meta['cameras'])
            for mname in ('em_full', 'em_plain', 'cho', 'chow', 'lin_all')
        }
        comb_v = dict(stage2_verdicts_by_site[site])
        comb_v.update(extra_by_site.get(site) or {})
        w_map = {k: {'w': 1.0, 'n_pop': 1, 'n_samp': 1, 'stratum': 'postclean'} for ls in arms.values() for k in ls['links']}
        diff_rows = compute_pairwise_diff_metrics(
            {a: arms[a]['links'] for a in TRIAD_ARMS}, comb_v, w_map, arms=TRIAD_ARMS,
        )
        out['sites'][site] = {
            'n_tracks_postclean': int(len(tr_df)),
            'topology': topo_scores,
            'association_counts': {
                a: {
                    'n_pred_clusters': int(arms[a]['n_pred_clusters']),
                    'n_pred_handoff_links': len(arms[a]['links']),
                    'min_score': arms[a]['min_score'],
                }
                for a in TRIAD_ARMS
            },
            'known_only_diff': [r for r in diff_rows if r['treatment'] == 'known_only'],
        }
        for a in TRIAD_ARMS:
            for k in arms[a]['links']:
                pooled_ls[a].add((site, k))
                pooled_w[(site, k)] = {'w': 1.0, 'n_pop': 1, 'n_samp': 1, 'stratum': f'{site}::postclean'}
        for k, v in comb_v.items():
            pooled_v[(site, k)] = v

    p_rows = compute_pairwise_diff_metrics(pooled_ls, pooled_v, pooled_w, arms=TRIAD_ARMS)
    out['pooled_known_only'] = [r for r in p_rows if r['treatment'] == 'known_only']
    out_p = os.path.join(reports_dir, 'stage3_postclean_sensitivity_v1.json')
    with open(out_p, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f'wrote {out_p}', flush=True)
    return out


def ingest_disagreements(json_path, apply_edits=True, data_root=DATASET_V1_DIR, reports_dir=REPORTS_V1_DIR):
    """Join completed verified_stage3_disagreements.json with blind key, score Delta_TP/FP, and idempotently apply edits."""
    _ensure_stage2_clean_backup(data_root, FEATURES_V1_DIR, reports_dir)
    blind_key = json.load(open(os.path.join(reports_dir, 'stage3_disagreement_blind_key_v1.json'), encoding='utf-8'))
    extra_by_site, edits_by_site, counts = parse_ingested_disagreements(json_path, blind_key)

    # Phase A: Reconstruct exact pre-edit Stage-2 baseline predictions & score Delta_TP/FP
    m4, m3 = load_configs()
    neg_mtmmc = load_mtmmc_tune_neg_cosines()
    predictions = {}
    stage2_verdicts_by_site = {}
    base_tr_by_site = {}
    emp_by_site = {}
    for site in SITES_ORDER:
        tr_df, feat_df, meta = load_site_unlabeled(
            site, data_root, FEATURES_V1_DIR, reports_dir,
            strict_expected_counts=True, tracklet_subdir='stage2_clean_backup', feat_subdir='stage2_clean_backup',
        )
        base_tr_by_site[site] = (tr_df, meta)
        neg_site = same_cam_neg_cosines(tr_df, feat_df, overlap_s=2.0)
        regs = build_site_regime_configs(m4, m3, neg_mtmmc, neg_site, meta['duration_min'])
        for rname in ('F', 'S'):
            tb = infer_topologies(tr_df, feat_df, meta['cameras'], regs[rname], fps=SITE_FPS)
            arms = associate_arms(tr_df, feat_df, meta['cameras'], tb['gms'], tb, regs[rname], fps=SITE_FPS)
            predictions[(site, rname)] = {'topo': tb, 'arms': arms}

        bk_vp = os.path.join(data_root, f'verified_transitions_{site}.stage2_backup.json')
        vp_read = bk_vp if os.path.isfile(bk_vp) else os.path.join(data_root, f'verified_transitions_{site}.json')
        vdata = json.load(open(vp_read, encoding='utf-8'))
        stage2_verdicts_by_site[site] = {
            tuple(sorted((p['tracklet_a'], p['tracklet_b']))): p['verdict'].strip().lower()
            for p in (vdata.get('pairs') or [])
            if (p.get('verdict') or '').strip().lower() in ('same', 'diff', 'unsure')
        }
        emp_by_site[site] = json.load(open(os.path.join(reports_dir, f'camera_adjacency_empirical_{site}.json'), encoding='utf-8'))

    summary = write_disagreement_summaries(
        predictions=predictions,
        stage2_verdicts_by_site=stage2_verdicts_by_site,
        blind_key=blind_key,
        extra_verdicts_by_site=extra_by_site,
        reports_dir=reports_dir,
    )

    # Update timeline chains with combined Stage-2 + Stage-3 human verdicts
    chains_dump = {'generated_at': dt.datetime.now().strftime(FMT), 'sites': {}}
    for site in SITES_ORDER:
        tr_df, meta = base_tr_by_site[site]
        comb_v = dict(stage2_verdicts_by_site[site])
        comb_v.update(extra_by_site.get(site) or {})
        s_link_sets = {arm: predictions[(site, 'S')]['arms'][arm]['links'] for arm in TRIAD_ARMS}
        chains_dump['sites'][site] = {
            'cameras': meta['cameras'],
            'cam_labels': meta['cam_labels'],
            'duration_min': meta['duration_min'],
            'chains': _extract_chain_records(tr_df, s_link_sets, comb_v),
        }
    with open(os.path.join(reports_dir, 'stage3_timeline_chains_v1.json'), 'w', encoding='utf-8') as f:
        json.dump(chains_dump, f, ensure_ascii=False, indent=2)

    # Phase B & C: Apply Stage-3 crop/split/drop sequence edits via immutable backups + post-clean sensitivity
    if apply_edits:
        from site_dataset import apply_tracklet_edits, summarize_empirical_benchmark
        roster_all = [r for r in csv.DictReader(open(os.path.join(reports_dir, 'roster_v2_confirmed.csv'), encoding='utf-8-sig'))
                      if r['status'] == 'active']
        for site in SITES_ORDER:
            s_ed = edits_by_site.get(site) or {}
            has_action = any(
                ed.get('dropped') or ed.get('kept_count') == 0 or (ed.get('deleted_crops') or []) or (ed.get('split_before') or [])
                for ed in s_ed.values()
            )
            if not has_action:
                continue
            raw_seq_meta, clean_seq_meta = {}, {}
            for r in roster_all:
                if r['site'] != site:
                    continue
                wid, cam = r['window_id'], r['camera']
                tdir = os.path.join(data_root, wid, 'tracklets')
                s2_cp = os.path.join(tdir, 'stage2_clean_backup', f'seq_meta_{cam}.json')
                cp = s2_cp if os.path.isfile(s2_cp) else os.path.join(tdir, f'seq_meta_{cam}.json')
                rp = os.path.join(tdir, 'raw_backup', f'seq_meta_{cam}.json')
                if os.path.isfile(cp):
                    clean_seq_meta.update(json.load(open(cp, encoding='utf-8')))
                if os.path.isfile(rp):
                    raw_seq_meta.update(json.load(open(rp, encoding='utf-8')))
                elif os.path.isfile(cp):
                    raw_seq_meta.update(json.load(open(cp, encoding='utf-8')))

            ver_p = os.path.join(data_root, f'verified_transitions_{site}.json')
            bak_p = os.path.join(data_root, f'verified_transitions_{site}.stage2_backup.json')
            vdata = json.load(open(bak_p if os.path.isfile(bak_p) else ver_p, encoding='utf-8'))

            merged_edits = merge_stage3_edits_to_raw_coords(vdata.get('tracklet_edits') or {}, s_ed, raw_seq_meta, clean_seq_meta)
            vdata['tracklet_edits'] = merged_edits
            merged_p = os.path.join(reports_dir, f'stage3_merged_edits_{site}.json')
            with open(merged_p, 'w', encoding='utf-8') as f:
                json.dump(vdata, f, ensure_ascii=False, indent=2)
            with open(ver_p, 'w', encoding='utf-8') as f:
                json.dump(vdata, f, ensure_ascii=False, indent=2)
            apply_tracklet_edits.main(merged_p, rebuild_matcher=False, data_root=data_root, feat_root=FEATURES_V1_DIR, reports_dir=reports_dir)

        res_emp = summarize_empirical_benchmark.summarize_benchmark(data_root=data_root, reports_dir=reports_dir)
        summarize_empirical_benchmark.write_summary(res_emp, reports_dir=reports_dir)
        rebuild_disagreement_html(data_root=data_root, feat_root=FEATURES_V1_DIR, reports_dir=reports_dir)
        run_postclean_sensitivity(
            extra_by_site, edits_by_site, stage2_verdicts_by_site, emp_by_site, m4, m3, neg_mtmmc,
            data_root=data_root, feat_root=FEATURES_V1_DIR, reports_dir=reports_dir,
        )

    # Phase D: Render consolidated Markdown report & figures
    write_stage3_report(reports_dir=reports_dir, data_root=data_root)
    from site_dataset import make_site_figures
    make_site_figures.make_topology_figure(reports_dir=reports_dir)
    make_site_figures.make_timelines_figure(reports_dir=reports_dir)

    print(f'Ingested Stage-3 disagreements ({counts}); updated summaries, report, and figures.', flush=True)
    return summary, counts


# =====================================================================
# 8. Self-tests (run BEFORE reading any site files)
# =====================================================================
def selftest():
    import m2_reference_topology
    import m4_em

    # 1. Bit-for-bit equality against m2_reference_topology.topo & m4_em.{fit, scores} at fps=23
    rng = np.random.default_rng(7)
    rows, f = [], []
    for i in range(25):
        t0 = 350 * i
        rows += [
            ('a%d' % i, 'c01', t0, t0 + 90, 'c01#1', 'c01#0', 100 + i),
            ('b%d' % i, 'c02', t0 + 182, t0 + 270, 'c02#1', 'c02#0', 100 + i),
        ]
        if i % 3 == 0:
            rows.append(('c%d' % i, 'c02', t0 + 60, t0 + 150, 'c02#2', 'c02#0', 100 + i))
        e = rng.normal(size=16); e /= np.linalg.norm(e)
        f.extend([e, e] + ([e] if i % 3 == 0 else []))
    h = pd.DataFrame(rows, columns=['tracklet_id', 'cam', 'f_start', 'f_end', 'n_start', 'n_end', 'gid'])
    feat = pd.DataFrame(np.array(f), index=h['tracklet_id'])
    cams = ['c01', 'c02']
    for cfg in (
        {'reentry': False, 'overlap': False, 'min_trans': 3, 'p_min': 0.05, 'k': 2, 'kde_bandwidth': 'silverman', 'w_p': 0.5, 'w_t': 0.5, 'alpha': 0.6},
        {'reentry': True, 'overlap': True, 'e0_overlap': False, 'signed_share': 0.25, 'min_trans': 3, 'min_trans_signed': 4, 'p_min': 0.05, 'k': 2, 'kde_bandwidth': 'silverman', 'w_p': 0.5, 'w_t': 0.5, 'alpha': 0.6},
    ):
        t_ref = m2_reference_topology.topo([h], cams, nodes=True, self_loops=cfg['reentry'], overlap=cfg['overlap'])
        t_got = topo_at_fps([h], cams, 23, nodes=True, self_loops=cfg['reentry'], overlap=cfg['overlap'])
        assert t_ref == t_got, ('topo parity failed', t_ref, t_got)

        out_ref = m4_em.fit([h.assign(gid=-1)], [feat], cams, cfg, 0.80, 0.80, 1, 0.2)
        out_got = em_fit_at_fps([h.assign(gid=-1)], [feat], cams, cfg, 0.80, 0.80, 1, 23, 0.2)
        assert len(out_ref) == len(out_got) == 2
        for (tp_r, ids_r), (tp_g, ids_g) in zip(out_ref, out_got):
            assert set(tp_r) == set(tp_g)
            for k in tp_r:
                assert np.allclose(tp_r[k].dt, tp_g[k].dt) and tp_r[k].signed == tp_g[k].signed
            assert ids_r[0].equals(ids_g[0])
            _, S_r = m4_em.scores(h, tp_r, cams, feat, cfg, 0.2)
            _, S_g = em_scores_at_fps(h, tp_g, cams, feat, cfg, 23, 0.2)
            assert np.allclose(S_r, S_g, atol=1e-12)

    # 2. Cho bijection & tau_site properties
    for s in (0.35, 0.45, 0.50, 0.70, 0.90):
        assert abs(cos_to_cho_s(cho_s_to_cos(s)) - s) < 1e-12
    assert cho_s_to_cos(0.45) < cho_s_to_cos(0.50)
    neg_m = np.linspace(0.50, 0.96, 1000)
    neg_s_hi = np.minimum(0.99, neg_m + 0.05)
    assert tau_site_from_neg(0.80, neg_m, neg_s_hi) >= 0.80
    assert tau_site_from_neg(0.80, neg_m, neg_m - 0.10) == 0.80  # clamp below prevents loosening
    assert tau_site_from_neg(0.92, neg_m, np.full(10, 0.99)) == 0.95  # clamp upper 0.95

    # 3. lin_infer_at_fps parity when max_gap_s is None and horizon filtering when set
    rows_l, f_l = [], []
    for i in range(10):
        t0 = 1000 * i
        rows_l += [
            ('la%d' % i, 'c01', t0, t0 + 30, 0.1, 0.9, 'c01#1', 'c01#0'),
            ('lb%d' % i, 'c02', t0 + 80, t0 + 120, 0.2, 0.8, 'c02#1', 'c02#0'),
        ]
        e = rng.normal(size=8); e /= np.linalg.norm(e)
        f_l += [e, e]
    # Add one huge-gap outlier (600s > 180s at 5 FPS -> 3000 frames)
    rows_l += [
        ('la_out', 'c01', 100, 130, 0.1, 0.9, 'c01#1', 'c01#0'),
        ('lb_out', 'c02', 3130, 3170, 0.2, 0.8, 'c02#1', 'c02#0'),
    ]
    e_out = rng.normal(size=8); e_out /= np.linalg.norm(e_out)
    f_l += [e_out, e_out]
    hl = pd.DataFrame(rows_l, columns=['tracklet_id', 'cam', 'f_start', 'f_end', 'entry_xn', 'exit_xn', 'n_start', 'n_end'])
    hl['entry_yn'] = hl['exit_yn'] = 0.5
    fl = pd.DataFrame(np.array(f_l), index=hl['tracklet_id'])
    lcfg = {'dur_min_s': 2.0, 'disp_min': 0.1, 'pre_dist': 0.2, 'alpha': 0.7, 'beta': 0.3, 'gamma': 0.1,
            'var_unit_s': 60.0, 'kde_bw_s': 5.0, 'rho': 0.001, 'n_min': 3}
    z1, l1 = lin.infer([hl], [fl], 5.0, lcfg, [('c01', 'c02')])
    z2, l2 = lin_infer_at_fps([hl], [fl], 5.0, lcfg, [('c01', 'c02')], max_gap_s=None)
    assert l1 == l2 and set(z1) == set(z2)
    z3, l3 = lin_infer_at_fps([hl], [fl], 5.0, lcfg, [('c01', 'c02')], max_gap_s=180.0)
    assert l3[('c01', 'c02')]['n_pair'] < l2[('c01', 'c02')]['n_pair']

    # 4. Exact algebraic identity on symmetric differences: TP(A)-TP(B) == TP(A\B)-TP(B\A)
    links_a = {('t1', 't2'): {}, ('t3', 't4'): {}, ('t5', 't6'): {}}
    links_b = {('t1', 't2'): {}, ('t7', 't8'): {}, ('t9', 't10'): {}}
    verdicts = {
        ('t1', 't2'): 'same', ('t3', 't4'): 'same', ('t5', 't6'): 'diff',
        ('t7', 't8'): 'diff', ('t9', 't10'): 'unsure',
    }
    diff_rows = compute_pairwise_diff_metrics(
        {'a01_full': links_a, 'em_bonus_full': links_b, 'em_gatea_full': {}},
        verdicts, arms=('a01_full', 'em_bonus_full'),
    )
    known_ab = next(r for r in diff_rows if r['treatment'] == 'known_only' and r['arm_a'] == 'a01_full' and r['arm_b'] == 'em_bonus_full')
    # A has TP={12,34}=2, FP={56}=1; B has TP={12}=1, FP={78}=1 -> A-B: dTP=+1, dFP=0
    assert known_ab['delta_tp_hat'] == 1.0 and known_ab['delta_fp_hat'] == 0.0, known_ab
    strict_ab = next(r for r in diff_rows if r['treatment'] == 'strict_unsure_as_diff' and r['arm_a'] == 'a01_full' and r['arm_b'] == 'em_bonus_full')
    # With t9-t10 counted as diff, B has FP=2 -> A-B dFP = 1 - 2 = -1
    assert strict_ab['delta_tp_hat'] == 1.0 and strict_ab['delta_fp_hat'] == -1.0, strict_ab

    # 5. Blinded HTML builder, sequence cleaning controls & raw-index disagreement merger check
    with tempfile.TemporaryDirectory() as td:
        html_s, dh = build_blinded_disagreement_html(
            [{
                'disagree_id': 's3d_0001', 'site': 'suhexi', 'window_id': 'suhexi_20231216',
                'cam_a': 'c1', 'cam_b': 'c2', 'cam_u': 'c1', 'cam_v': 'c2',
                'label_a': 'cam1', 'label_b': 'cam2',
                'tracklet_a': 't1', 'tracklet_b': 't2',
                't0_a': 10.0, 't1_a': 20.0, 't0_b': 25.0, 't1_b': 35.0,
                'scr_a': '16:07 -> 16:08', 'scr_b': '16:08 -> 16:09', 'dt_s': 12.5,
            }],
            {
                't1': {
                    'cam': 'c1', 'wid': 'suhexi_20231216', 'n_boxes': 10, 'k': 2,
                    't0': 10.0, 't1': 20.0, 'scr0': '16:07', 'scr1': '16:08',
                    'seq_img': 'w/viz/seq/t1.jpg', 'ctx_img': 'w/viz/ctx/t1.jpg',
                    'dt': [0.0, 2.0], 'g': [50, 60], 'glo': [50, 56], 'ghi': [55, 65],
                    'cm': [0.95, 0.42], 'ca': [0.42], 'min_m': 0.42, 'min_h': 0.42,
                    'split_s': 1, 'impure': True,
                },
                't2': {
                    'cam': 'c2', 'wid': 'suhexi_20231216', 'n_boxes': 12, 'k': 2,
                    't0': 25.0, 't1': 35.0, 'scr0': '16:08', 'scr1': '16:09',
                    'seq_img': 'w/viz/seq/t2.jpg', 'ctx_img': 'w/viz/ctx/t2.jpg',
                    'dt': [0.0, 2.0], 'g': [125, 135], 'glo': [125, 131], 'ghi': [130, 140],
                    'cm': [0.92, 0.92], 'ca': [0.92], 'min_m': 0.92, 'min_h': 0.92,
                    'split_s': -1, 'impure': False,
                },
            },
            data_root=td, assert_images=False,
        )
        assert len(dh) == 10 and 's3d_0001' in html_s and 'stage3_disagreements_v1_' in html_s
        for tok in ('serializeTrackletEdits', 'keep-pre', 'keep-post', 'auto-del', 'stepSeqNav'):
            assert tok in html_s, tok
        mock_bk = {
            'deck_hash': dh,
            'records': [
                {'disagree_id': 's3d_0001', 'site': 'suhexi', 'canonical_pair': ['suhexi__c1__t1', 'suhexi__c2__t2']},
                {'disagree_id': 's3d_0002', 'site': 'suhexi', 'canonical_pair': ['suhexi__c1__t3', 'suhexi__c2__t4']},
            ],
        }
        mock_exp = os.path.join(td, 'verified_stage3_disagreements.json')
        json.dump({
            'deck_hash': dh,
            'tracklet_edits': {'suhexi__c1__t3': {'deleted_crops': [], 'split_before': [], 'dropped': True}},
            'pairs': [
                {'disagree_id': 's3d_0001', 'tracklet_a': 'suhexi__c1__t1', 'tracklet_b': 'suhexi__c2__t2', 'verdict': 'same'},
                {'disagree_id': 's3d_0002', 'tracklet_a': 'suhexi__c1__t3', 'tracklet_b': 'suhexi__c2__t4', 'verdict': ''},
            ],
        }, open(mock_exp, 'w'))
        ex_map, ex_ed, ex_cnt = parse_ingested_disagreements(mock_exp, mock_bk)
        assert ex_cnt == {'same': 1, 'diff': 1, 'unsure': 0, 'unreviewed': 0, 'dropped_pairs': 1}, ex_cnt
        assert ex_map['suhexi'][('suhexi__c1__t1', 'suhexi__c2__t2')] == 'same'
        assert ex_map['suhexi'][('suhexi__c1__t3', 'suhexi__c2__t4')] == 'diff'

        # Verify merge_stage3_edits_to_raw_coords on both unedited (k=6) and Stage-2 pre-cropped tracklets
        raw_sm = {
            'suhexi__c1__tA': {'window_id': 'w1', 'cam': 'c1', 'k': 6, 'grid_idxs': [0, 2, 4, 7, 9, 11]},
            'suhexi__c2__tB': {'window_id': 'w1', 'cam': 'c2', 'k': 6, 'grid_idxs': [0, 2, 4, 7, 9, 11]},
        }
        clean_sm = {
            'suhexi__c1__tA': {'window_id': 'w1', 'cam': 'c1', 'k': 6, 'grid_idxs': [0, 2, 4, 7, 9, 11]},
            'suhexi__c2__tB': {'window_id': 'w1', 'cam': 'c2', 'k': 4, 'grid_idxs': [4, 7, 9, 11]},
        }
        s2_ed = {'suhexi__c2__tB': {'window_id': 'w1', 'cam': 'c2', 'k': 6, 'deleted_crops': [0, 1], 'split_before': [], 'note': 's2'}}
        s3_ed = {
            'suhexi__c1__tA': {'deleted_crops': [4, 5], 'split_before': [], 'dropped': False, 'note': 'tail'},
            'suhexi__c2__tB': {'deleted_crops': [2, 3], 'split_before': [1], 'dropped': False, 'note': 'tail2'},
        }
        m_ed = merge_stage3_edits_to_raw_coords(s2_ed, s3_ed, raw_sm, clean_sm)
        assert m_ed['suhexi__c1__tA']['deleted_crops'] == [4, 5] and m_ed['suhexi__c1__tA']['kept_count'] == 4
        assert m_ed['suhexi__c2__tB']['deleted_crops'] == [0, 1, 4, 5]
        assert m_ed['suhexi__c2__tB']['split_before'] == [3]
        assert m_ed['suhexi__c2__tB']['kept_count'] == 2
    # 6. fit_nodes_capped parity & site_k_max capping check
    import m4_run
    h_nd = pd.DataFrame({
        'cam': ['c01'] * 3 + ['c02'] * 5,
        'sx': [0., 1., 2., 10., 11., 50., 51., 52.],
        'sy': [0., 1., 2., 1., 2., 1., 2., 3.],
        'ex': [1., 2., 3., 50., 51., 10., 11., 12.],
        'ey': [0., 1., 2., 2., 3., 2., 3., 4.],
    })
    gm_full = fit_nodes_capped([h_nd], max_k_fn=None)
    gm_ref = m4_run.fit_nodes([h_nd])
    assert set(gm_full) == set(gm_ref)
    for c in gm_ref:
        assert gm_full[c].n_components == gm_ref[c].n_components
    gm_cap1 = fit_nodes_capped([h_nd], max_k_fn=lambda cam, n_ep: site_k_max(cam, n_ep))
    assert gm_cap1 == {} and site_k_max('c02', 120) == 2 and site_k_max('c02', 300) == 4

    # 7. _ensure_stage2_clean_backup & extra_payload seeding check
    with tempfile.TemporaryDirectory() as td2:
        dr2 = os.path.join(td2, 'data')
        fr2 = os.path.join(td2, 'feat')
        rr2 = os.path.join(td2, 'rep')
        os.makedirs(os.path.join(dr2, 'w0', 'tracklets'), exist_ok=True)
        os.makedirs(os.path.join(fr2, 'w0'), exist_ok=True)
        os.makedirs(rr2, exist_ok=True)
        open(os.path.join(rr2, 'roster_v2_confirmed.csv'), 'w', encoding='utf-8-sig').write(
            'window_id,site,camera,status,cam_label_cn\nw0,suhexi,c01,active,cam1\n'
        )
        open(os.path.join(dr2, 'w0', 'tracklets', 'tracklets_c01.csv'), 'w', encoding='utf-8').write('v1')
        open(os.path.join(dr2, 'w0', 'tracklets', 'seq_meta_c01.json'), 'w', encoding='utf-8').write('{"a":1}')
        open(os.path.join(dr2, 'w0', 'tracklets', 'done_c01.json'), 'w', encoding='utf-8').write('{}')
        open(os.path.join(fr2, 'w0', 'osnet_ain_x1_0_msmt17_c01.npy'), 'wb').write(b'123')
        open(os.path.join(fr2, 'w0', 'osnet_ain_x1_0_msmt17_c01_ids.txt'), 'w', encoding='utf-8').write('x\n')
        open(os.path.join(dr2, 'verified_transitions_suhexi.json'), 'w', encoding='utf-8').write('{"v":2}')
        _ensure_stage2_clean_backup(dr2, fr2, rr2)
        # Mutate live files and call _ensure_stage2_clean_backup again -> backup must NOT overwrite
        open(os.path.join(dr2, 'w0', 'tracklets', 'tracklets_c01.csv'), 'w', encoding='utf-8').write('v2')
        open(os.path.join(dr2, 'verified_transitions_suhexi.json'), 'w', encoding='utf-8').write('{"v":3}')
        _ensure_stage2_clean_backup(dr2, fr2, rr2)
        assert open(os.path.join(dr2, 'w0', 'tracklets', 'stage2_clean_backup', 'tracklets_c01.csv'), encoding='utf-8').read() == 'v1'
        assert open(os.path.join(dr2, 'verified_transitions_suhexi.stage2_backup.json'), encoding='utf-8').read() == '{"v":2}'
        h2, dh2 = build_blinded_disagreement_html(
            [{
                'disagree_id': 's3d_0001', 'site': 'suhexi', 'window_id': 'suhexi_20231216',
                'cam_a': 'c1', 'cam_b': 'c2', 'cam_u': 'c1', 'cam_v': 'c2',
                'label_a': 'A', 'label_b': 'B', 'tracklet_a': 't1', 'tracklet_b': 't2',
                't0_a': 10.0, 't1_a': 20.0, 't0_b': 25.0, 't1_b': 35.0,
                'scr_a': 'a', 'scr_b': 'b', 'dt_s': 5.0,
            }],
            {
                't1': {
                    'cam': 'c1', 'wid': 'w0', 'n_boxes': 10, 'k': 1, 't0': 10.0, 't1': 20.0,
                    'scr0': 's0', 'scr1': 's1', 'seq_img': 's.jpg', 'ctx_img': 'c.jpg',
                    'dt': [0.0], 'g': [1], 'glo': [1], 'ghi': [2], 'cm': [0.9], 'ca': [],
                    'min_m': 0.9, 'min_h': 0.9, 'split_s': -1, 'impure': False,
                },
            },
            data_root=dr2, assert_images=False,
            extra_payload={'edits_applied_to_sprites': True, 'sprites_cleaned_stamp': 'abc123', 'preloaded_verdicts': {'s3d_0001': 'same'}, 'preloaded_notes': {}},
        )
        assert dh2 and 'sprites_cleaned_stamp' in h2 and 'preloaded_verdicts' in h2

    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--selftest']:
        selftest()
    elif a == ['--render-report']:
        write_stage3_report()
    elif a == ['--rebuild-html']:
        rebuild_disagreement_html()
    elif len(a) >= 2 and a[0] == '--ingest-disagreements':
        ingest_disagreements(a[1])
    else:
        run_full_study()
