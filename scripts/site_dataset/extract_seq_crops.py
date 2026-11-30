r"""Step 1 (Intra-Camera Sequence Cleaning): Extract per-crop horizontal strips, Voronoi spans, and OSNet purity scores.

Usage:
  PYTHONPATH=src;scripts python -P scripts/site_dataset/extract_seq_crops.py --selftest
  PYTHONPATH=src;scripts python -P scripts/site_dataset/extract_seq_crops.py [--only window_id:cam] [--force] [--readers 6] [--batch 256]

Outputs per active stream (wid, cam):
  - D:\cnt-exp\data\site_dataset_v1\<wid>\viz\seq\<tracklet_id>.jpg   (unobstructed 112x224 * k horizontal sprite)
  - D:\cnt-exp\data\site_dataset_v1\<wid>\tracklets\seq_meta_<cam>.json
  - D:\cnt-exp\data\site_dataset_v1\<wid>\tracklets\seq_done_<cam>.json
  - D:\cnt-exp\data\features\site_dataset_v1\<wid>\osnet_crops_<cam>.npz
And global summary:
  - D:\cnt-exp\reports\construction_videos\dataset_v1\seq_purity_summary_v1.csv

Privacy & Safety:
  - NAS (F:\...) is strictly read-only.
  - Local OSNet-AIN features stay strictly in D:\cnt-exp\data\features\site_dataset_v1\ (gitignored).
  - Visual strips in data/ are generated blindly and never opened or viewed by AI.
"""
import csv
import datetime as dt
import json
import os
import queue
import shutil
import sys
import tempfile
import threading

import numpy as np

from site_dataset import (
    DATASET_V1_DIR,
    FEATURES_V1_DIR,
    FMT,
    REPORTS_V1_DIR,
)
from site_dataset.extract_workers import extract_padded_patch

MAX_SEQ_CROPS = 12
CELL_W, CELL_H = 112, 224
MIN_FREE_GB = 100.0
OUTLIER_COS_THRESH = 0.56
SPLIT_COS_THRESH = 0.58


def letterbox_full_cell(patch, cw=CELL_W, ch=CELL_H):
    """Resize BGR patch cleanly into an unobstructed (ch, cw, 3) letterboxed cell (zero text overlay)."""
    import cv2
    ph, pw = patch.shape[:2]
    if ph <= 0 or pw <= 0:
        return np.full((ch, cw, 3), (46, 38, 34), dtype=np.uint8)
    scale = min(cw / pw, ch / ph)
    nw = max(1, int(round(pw * scale)))
    nh = max(1, int(round(ph * scale)))
    resized = cv2.resize(patch, (nw, nh), interpolation=cv2.INTER_LINEAR)
    cell = np.full((ch, cw, 3), (46, 38, 34), dtype=np.uint8)
    ox = (cw - nw) // 2
    oy = (ch - nh) // 2
    cell[oy:oy + nh, ox:ox + nw] = resized
    return cell


def build_voronoi_plan(b_rows, max_crops=MAX_SEQ_CROPS):
    """Given a tracklet's box dicts sorted/deduped by grid_idx, return sampled rows + disjoint Voronoi intervals.

    b_rows: list of dicts with at least grid_idx, t_rel_s, screen_time, x, y, w, h, conf.
    Returns list of dicts (one per sampled crop c in 0..k-1) with g_lo, g_hi, grid_idx, dt_s, etc.
    """
    by_g = {}
    for r in b_rows:
        g = int(r['grid_idx'])
        prev = by_g.get(g)
        if prev is None or float(r['conf']) > float(prev['conf']):
            by_g[g] = {
                'grid_idx': g,
                't_rel_s': float(r['t_rel_s']),
                'screen_time': str(r['screen_time']),
                'x': float(r['x']),
                'y': float(r['y']),
                'w': float(r['w']),
                'h': float(r['h']),
                'conf': float(r['conf']),
            }
    rows = [by_g[g] for g in sorted(by_g)]
    assert rows, 'tracklet has empty boxes'
    k = min(max_crops, len(rows))
    sel_idx = np.unique(np.linspace(0, len(rows) - 1, k).round().astype(int))
    k = len(sel_idx)
    g_first = rows[0]['grid_idx']
    g_last = rows[-1]['grid_idx']
    g_vals = [rows[int(i)]['grid_idx'] for i in sel_idx]
    t_first = rows[0]['t_rel_s']

    plan = []
    for c, idx in enumerate(sel_idx):
        r = rows[int(idx)]
        g_lo = g_first if c == 0 else ((g_vals[c - 1] + g_vals[c]) // 2) + 1
        g_hi = g_last if c == k - 1 else (g_vals[c] + g_vals[c + 1]) // 2
        plan.append({
            'crop_idx': c,
            'grid_idx': r['grid_idx'],
            'g_lo': int(g_lo),
            'g_hi': int(g_hi),
            't_rel_s': round(r['t_rel_s'], 3),
            'dt_s': round(r['t_rel_s'] - t_first, 2),
            'screen_time': r['screen_time'],
            'x': r['x'],
            'y': r['y'],
            'w': r['w'],
            'h': r['h'],
            'conf': round(r['conf'], 3),
        })
    return plan


def compute_seq_purity(E):
    """Compute intra-sequence dominant-medoid similarity, adjacent continuity, and ID-switch split hint.

    E: (k, D) float32 array of crop embeddings (rows L2-normalized, may contain non-finite rows on edge cases).
    """
    E = np.asarray(E, dtype=np.float32)
    k = len(E)
    if k == 0:
        return {
            'cos_medoid': [],
            'adj_cos': [],
            'min_medoid_cos': 1.0,
            'min_adj_cos': 1.0,
            'min_half_cos': 1.0,
            'suspected_split_idx': -1,
            'n_outlier_crops': 0,
            'impure_suspect': False,
        }

    norms = np.linalg.norm(E, axis=1)
    valid = np.isfinite(E).all(axis=1) & (norms > 1e-6)
    E_norm = np.zeros_like(E, dtype=np.float32)
    if valid.any():
        E_norm[valid] = E[valid] / norms[valid, None]

    valid_idx = np.flatnonzero(valid)
    if len(valid_idx) <= 1:
        cos_m = [1.0 if valid[i] else 0.0 for i in range(k)]
        adj = [round(float(E_norm[i] @ E_norm[i + 1]), 4) if (valid[i] and valid[i + 1]) else 0.0 for i in range(k - 1)]
        return {
            'cos_medoid': cos_m,
            'adj_cos': adj,
            'min_medoid_cos': min(cos_m),
            'min_adj_cos': min(adj) if adj else 1.0,
            'min_half_cos': 1.0,
            'suspected_split_idx': -1,
            'n_outlier_crops': int(sum(1 for c in cos_m if c < OUTLIER_COS_THRESH)),
            'impure_suspect': bool(any(c < OUTLIER_COS_THRESH for c in cos_m)),
        }

    M = E_norm @ E_norm.T
    scores = np.sum(np.maximum(0.0, M - 0.55), axis=1)
    m_star = int(valid_idx[int(np.argmax(scores[valid_idx]))])
    members = [int(j) for j in valid_idx if M[m_star, j] >= 0.62]
    if m_star not in members:
        members.append(m_star)
    proto = np.mean(E_norm[members], axis=0)
    p_norm = float(np.linalg.norm(proto))
    if p_norm > 1e-6:
        proto = proto / p_norm
    else:
        proto = E_norm[m_star]

    cos_medoid = [round(float(E_norm[i] @ proto), 4) if valid[i] else 0.0 for i in range(k)]
    adj_cos = [round(float(E_norm[i] @ E_norm[i + 1]), 4) if (valid[i] and valid[i + 1]) else 0.0 for i in range(k - 1)]

    best_s = -1
    min_half = 1.0
    for s in range(1, k):
        lv = valid[:s]
        rv = valid[s:]
        if not lv.any() or not rv.any():
            continue
        mu_l = np.mean(E_norm[:s][lv], axis=0)
        mu_r = np.mean(E_norm[s:][rv], axis=0)
        nl = float(np.linalg.norm(mu_l))
        nr = float(np.linalg.norm(mu_r))
        if nl <= 1e-6 or nr <= 1e-6:
            continue
        hc = float((mu_l / nl) @ (mu_r / nr))
        if hc < min_half:
            min_half = hc
            best_s = s

    suspected_split_idx = (
        int(best_s)
        if (k >= 4 and best_s >= 1 and min_half < SPLIT_COS_THRESH and adj_cos[best_s - 1] < SPLIT_COS_THRESH)
        else -1
    )
    n_outlier = int(sum(1 for c in cos_medoid if c < OUTLIER_COS_THRESH))
    impure_suspect = bool(n_outlier >= 1 or suspected_split_idx >= 1)

    return {
        'cos_medoid': cos_medoid,
        'adj_cos': adj_cos,
        'min_medoid_cos': round(float(min(cos_medoid)), 4),
        'min_adj_cos': round(float(min(adj_cos)), 4) if adj_cos else 1.0,
        'min_half_cos': round(float(min_half), 4),
        'suspected_split_idx': suspected_split_idx,
        'n_outlier_crops': n_outlier,
        'impure_suspect': impure_suspect,
    }


def build_camera_sampling_spec(wid, cam, data_root=DATASET_V1_DIR):
    """Read tracklets/boxes/grid for one camera and prepare kept-tracklet crop schedules."""
    tdir = os.path.join(data_root, wid, 'tracklets')
    grid_p = os.path.join(data_root, wid, 'clock', f'grid_5fps_{cam}.csv')
    tr_p = os.path.join(tdir, f'tracklets_{cam}.csv')
    bx_p = os.path.join(tdir, f'boxes_{cam}.csv')
    assert os.path.isfile(grid_p) and os.path.isfile(tr_p) and os.path.isfile(bx_p), (wid, cam)

    kept_rows = {}
    with open(tr_p, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if str(r['keep']).strip().lower() in ('true', '1'):
                kept_rows[int(r['tid'])] = r

    if not kept_rows:
        return {}, {}, {}

    boxes_by_tid = {tid: [] for tid in kept_rows}
    with open(bx_p, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            tid = int(r['tid'])
            if tid in boxes_by_tid:
                boxes_by_tid[tid].append(r)

    needed_grid = {}
    track_plans = {}
    for tid, tr_meta in sorted(kept_rows.items()):
        plan = build_voronoi_plan(boxes_by_tid[tid])
        tid_str = tr_meta['tracklet_id']
        track_plans[tid_str] = {
            'tracklet_id': tid_str,
            'window_id': wid,
            'cam': cam,
            'tid': tid,
            'n_boxes': int(tr_meta['n_boxes']),
            'k': len(plan),
            't0': round(float(tr_meta['t0']), 3),
            't1': round(float(tr_meta['t1']), 3),
            'screen_start': tr_meta['screen_start'],
            'screen_end': tr_meta['screen_end'],
            'plan': plan,
        }
        for item in plan:
            needed_grid[item['grid_idx']] = None

    with open(grid_p, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['status'] != 'ok':
                continue
            g = int(r['grid_idx'])
            if g in needed_grid:
                needed_grid[g] = {
                    'file_rel': r['file_rel'],
                    'frame_in_file': int(r['frame_in_file']),
                    'decoder': (r.get('decoder') or 'cv2').strip() or 'cv2',
                }

    # Group decode requests by (file_rel -> {frame_in_file: [(tid_str, crop_item), ...]})
    reqs_by_file = {}
    dec_by_file = {}
    for tid_str, tp in track_plans.items():
        for item in tp['plan']:
            ginfo = needed_grid[item['grid_idx']]
            assert ginfo is not None, f'grid_idx {item["grid_idx"]} missing from grid CSV for {wid}:{cam}'
            frel = ginfo['file_rel']
            fidx = ginfo['frame_in_file']
            dec_by_file[frel] = ginfo['decoder']
            reqs_by_file.setdefault(frel, {}).setdefault(fidx, []).append((tid_str, item))

    return track_plans, reqs_by_file, dec_by_file


def _mount_tag(task):
    """Identify underlying NAS drive/mount so concurrent readers never thrash the same mechanical disk."""
    files = json.loads(task['files_json'])
    if not files:
        return 'local'
    parts = os.path.normpath(files[0]['full_path']).split(os.sep)
    return '\\'.join(parts[:2]).lower() if len(parts) >= 2 else parts[0].lower()


def _extract_reader_worker(job_q, out_q, data_root):
    """CPU reader thread: sparsely decode wanted frames and prepare 112x224 strips + tiny ReID crops."""
    os.environ.setdefault('OPENCV_FFMPEG_READ_ATTEMPTS', '32768')
    os.environ.setdefault('OPENCV_FFMPEG_CAPTURE_OPTIONS', 'rw_timeout;120000000')
    import time
    import cv2
    from cnt import reid
    cv2.setNumThreads(1)

    while True:
        task = job_q.get()
        if task is None:
            job_q.task_done()
            break
        wid, cam = task['window_id'], task['camera']
        cam_key = (wid, cam)
        t_cam0 = time.time()
        try:
            track_plans, reqs_by_file, dec_by_file = build_camera_sampling_spec(wid, cam, data_root=data_root)
            seq_dir = os.path.join(data_root, wid, 'viz', 'seq')
            os.makedirs(seq_dir, exist_ok=True)

            if not track_plans:
                out_q.put(('cam_done', cam_key, track_plans, [], []))
                continue

            print(f'[{wid} {cam}] reading {len(track_plans)} kept tracks across {len(reqs_by_file)} file(s)...', flush=True)
            file_map = {f['rel_path']: f['full_path'] for f in json.loads(task['files_json'])}
            cells_by_tid = {tid_str: [None] * tp['k'] for tid_str, tp in track_plans.items()}
            rem_by_tid = {tid_str: tp['k'] for tid_str, tp in track_plans.items()}
            reid_owners = []
            reid_inputs = []

            stage_dir = os.path.join(data_root, '_tmp_stage')
            os.makedirs(stage_dir, exist_ok=True)

            for frel, frame_map in reqs_by_file.items():
                fp = os.path.normpath(file_map[frel])
                wanted = sorted(frame_map.keys())
                max_f = wanted[-1]
                dec_kind = dec_by_file.get(frel, 'cv2')
                tmp_fp = None
                if os.path.abspath(fp).lower().startswith('d:'):
                    local_fp = fp
                else:
                    tmp_fp = os.path.join(stage_dir, f'stage_{threading.get_ident()}_{os.path.basename(fp)}')
                    try:
                        with open(fp, 'rb') as fsrc, open(tmp_fp, 'wb') as fdst:
                            shutil.copyfileobj(fsrc, fdst, length=4 * 1024 * 1024)
                        local_fp = tmp_fp
                    except OSError as stage_err:
                        print(f'[{wid} {cam}] warn: local staging skipped for {fp} ({stage_err}), reading directly', flush=True)
                        if os.path.isfile(tmp_fp):
                            os.unlink(tmp_fp)
                        tmp_fp = None
                        local_fp = fp

                def _handle_frame(f_idx, im):
                    for tid_str, item in frame_map[f_idx]:
                        c_idx = item['crop_idx']
                        x, y, w, h = item['x'], item['y'], item['w'], item['h']
                        patch_info = extract_padded_patch(im, x, y, w, h, pad_frac=0.15)
                        if patch_info is not None:
                            cell = letterbox_full_cell(patch_info[0])
                            c_arr = reid.crop(patch_info[0], patch_info[1], patch_info[2], patch_info[3], patch_info[4])
                        else:
                            cell = letterbox_full_cell(np.zeros((2, 2, 3), dtype=np.uint8))
                            c_arr = None
                        cells_by_tid[tid_str][c_idx] = cell
                        if c_arr is not None:
                            reid_owners.append((tid_str, c_idx))
                            reid_inputs.append(c_arr)
                        rem_by_tid[tid_str] -= 1
                        if rem_by_tid[tid_str] == 0:
                            cells = cells_by_tid.pop(tid_str)
                            fixed = [c if c is not None else letterbox_full_cell(np.zeros((2, 2, 3), dtype=np.uint8)) for c in cells]
                            cv2.imwrite(os.path.join(seq_dir, f'{tid_str}.jpg'), np.hstack(fixed), [cv2.IMWRITE_JPEG_QUALITY, 86])

                try:
                    if dec_kind == 'ffmpeg':
                        from site_dataset.ffmpeg_pipe import iter_ffmpeg_frames
                        wanted_set = set(wanted)
                        for f_idx, _pts, im in iter_ffmpeg_frames(local_fp, wanted_indices=wanted_set, stop_after=max_f):
                            if im is not None and f_idx in frame_map:
                                _handle_frame(f_idx, im)
                    else:
                        cap = cv2.VideoCapture(local_fp)
                        assert cap.isOpened(), f'failed to open {local_fp}'
                        ptr = 0
                        f_idx = -1
                        n_w = len(wanted)
                        while ptr < n_w and f_idx < max_f and cap.grab():
                            f_idx += 1
                            if f_idx < wanted[ptr]:
                                continue
                            ok, im = cap.retrieve()
                            if ok and im is not None:
                                _handle_frame(f_idx, im)
                            ptr += 1
                        cap.release()
                        if ptr < n_w:
                            from site_dataset.ffmpeg_pipe import iter_ffmpeg_frames
                            rem_wanted = set(wanted[ptr:])
                            print(f'[{wid} {cam}] {frel}: cv2 stopped at frame {f_idx}/{max_f}, recovering {len(rem_wanted)} frames via ffmpeg', flush=True)
                            for f_idx2, _pts, im in iter_ffmpeg_frames(local_fp, wanted_indices=rem_wanted, stop_after=max_f):
                                if im is not None and f_idx2 in rem_wanted:
                                    _handle_frame(f_idx2, im)
                finally:
                    if tmp_fp and os.path.isfile(tmp_fp):
                        os.unlink(tmp_fp)

            # Flush any remaining incomplete tracklets (should be rare corrupt single frames only)
            for tid_str, cells in list(cells_by_tid.items()):
                n_miss = sum(1 for c in cells if c is None)
                if n_miss > 0:
                    print(f'[{wid} {cam}] warn: {tid_str} missing {n_miss}/{len(cells)} frames', flush=True)
                fixed = [c if c is not None else letterbox_full_cell(np.zeros((2, 2, 3), dtype=np.uint8)) for c in cells]
                cv2.imwrite(os.path.join(seq_dir, f'{tid_str}.jpg'), np.hstack(fixed), [cv2.IMWRITE_JPEG_QUALITY, 86])

            print(f'[{wid} {cam}] decoded {len(track_plans)} tracks ({len(reid_inputs)} crops) in {time.time() - t_cam0:.1f}s', flush=True)
            out_q.put(('cam_done', cam_key, track_plans, reid_owners, reid_inputs))
        except Exception as exc:
            out_q.put(('error', cam_key, str(exc), None, None))
        finally:
            job_q.task_done()


def finalize_camera_seq(wid, site, cam, track_plans, reid_owners, reid_inputs, reid_net, dev, batch_size=256,
                        data_root=DATASET_V1_DIR, feat_root=FEATURES_V1_DIR):
    """Embed cropped boxes on GPU, compute purity metrics, and save seq_meta + osnet_crops .npz."""
    from cnt import reid

    tdir = os.path.join(data_root, wid, 'tracklets')
    fdir = os.path.join(feat_root, wid)
    os.makedirs(tdir, exist_ok=True)
    os.makedirs(fdir, exist_ok=True)

    # Batch GPU ReID inference
    emb_by_key = {}
    if reid_inputs and reid_net is not None:
        embs = reid.embed(reid_net, reid_inputs, dev, bs=batch_size)
        for (tid_str, c_idx), vec in zip(reid_owners, embs):
            v = np.asarray(vec, dtype=np.float32)
            vn = float(np.linalg.norm(v))
            if np.isfinite(v).all() and vn > 1e-6:
                v = (v / vn).astype(np.float32)
            emb_by_key[(tid_str, c_idx)] = v

    meta_out = {}
    npz_embs = []
    npz_tids = []
    npz_cidx = []
    npz_gidx = []
    npz_glo = []
    npz_ghi = []

    n_impure = 0
    n_id_switch = 0
    n_outliers_tot = 0
    n_crops_tot = 0

    for tid_str in sorted(track_plans, key=lambda s: (track_plans[s]['t0'], track_plans[s]['tid'])):
        tp = track_plans[tid_str]
        plan = tp['plan']
        k = len(plan)
        n_crops_tot += k

        E_rows = []
        for item in plan:
            c_idx = item['crop_idx']
            vec = emb_by_key.get((tid_str, c_idx), np.full(512, np.nan, dtype=np.float32))
            E_rows.append(vec)
            npz_embs.append(vec)
            npz_tids.append(tid_str)
            npz_cidx.append(c_idx)
            npz_gidx.append(item['grid_idx'])
            npz_glo.append(item['g_lo'])
            npz_ghi.append(item['g_hi'])

        E_mat = np.stack(E_rows, axis=0).astype(np.float32)
        pur = compute_seq_purity(E_mat)
        if pur['impure_suspect']:
            n_impure += 1
        if pur['suspected_split_idx'] >= 1:
            n_id_switch += 1
        n_outliers_tot += pur['n_outlier_crops']

        meta_out[tid_str] = {
            'tracklet_id': tid_str,
            'window_id': wid,
            'cam': cam,
            'tid': tp['tid'],
            'n_boxes': tp['n_boxes'],
            'k': k,
            't0': tp['t0'],
            't1': tp['t1'],
            'screen_start': tp['screen_start'],
            'screen_end': tp['screen_end'],
            'seq_img': f'{wid}/viz/seq/{tid_str}.jpg',
            'ctx_img': f'{wid}/viz/ctx/{tid_str}.jpg',
            'g_los': [it['g_lo'] for it in plan],
            'g_his': [it['g_hi'] for it in plan],
            'grid_idxs': [it['grid_idx'] for it in plan],
            'dts_s': [it['dt_s'] for it in plan],
            'screen_times': [it['screen_time'] for it in plan],
            'confs': [it['conf'] for it in plan],
            **pur,
        }

    seq_meta_p = os.path.join(tdir, f'seq_meta_{cam}.json')
    with open(seq_meta_p, 'w', encoding='utf-8') as f:
        json.dump(meta_out, f, ensure_ascii=False, indent=2)

    if npz_embs:
        F_all = np.stack(npz_embs, axis=0).astype(np.float32)
    else:
        F_all = np.zeros((0, 512), dtype=np.float32)
    npz_p = os.path.join(fdir, f'osnet_crops_{cam}.npz')
    np.savez(
        npz_p,
        embeddings=F_all,
        tracklet_id=np.asarray(npz_tids, dtype=str),
        crop_idx=np.asarray(npz_cidx, dtype=np.int32),
        grid_idx=np.asarray(npz_gidx, dtype=np.int32),
        g_lo=np.asarray(npz_glo, dtype=np.int32),
        g_hi=np.asarray(npz_ghi, dtype=np.int32),
    )

    summary = {
        'window_id': wid,
        'site': site,
        'camera': cam,
        'n_keep_tracks': len(meta_out),
        'n_crops_total': n_crops_tot,
        'n_impure_suspect': n_impure,
        'n_id_switch_suspect': n_id_switch,
        'n_outlier_crops_total': n_outliers_tot,
        'finished_at': dt.datetime.now().strftime(FMT),
    }
    with open(os.path.join(tdir, f'seq_done_{cam}.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(
        f'[{wid} {cam}] keep={len(meta_out)} crops={n_crops_tot} impure={n_impure} '
        f'splits={n_id_switch} outlier_crops={n_outliers_tot}',
        flush=True,
    )
    return summary


def main(only=None, force=False, num_readers=6, batch_size=256):
    import torch
    from ultralytics import settings
    from cnt import reid

    settings.update({'sync': False})
    roster_csv = os.path.join(REPORTS_V1_DIR, 'roster_v2_confirmed.csv')
    rows = [r for r in csv.DictReader(open(roster_csv, encoding='utf-8-sig')) if r['status'] == 'active']
    if only:
        w_sel, c_sel = only.split(':', 1)
        rows = [r for r in rows if r['window_id'] == w_sel and r['camera'] == c_sel]
        assert rows, f'--only {only} matched 0 rows'

    pending, summaries = [], {}
    for r in rows:
        wid, cam = r['window_id'], r['camera']
        done_p = os.path.join(DATASET_V1_DIR, wid, 'tracklets', f'seq_done_{cam}.json')
        if not force and os.path.isfile(done_p):
            summaries[(wid, cam)] = json.load(open(done_p, encoding='utf-8'))
            continue
        # Prioritize ffmpeg streams first so they do not become tail stragglers
        grid_p = os.path.join(DATASET_V1_DIR, wid, 'clock', f'grid_5fps_{cam}.csv')
        has_ff = False
        if os.path.isfile(grid_p):
            with open(grid_p, encoding='utf-8-sig') as f:
                hdr = f.readline()
                if 'decoder' in hdr:
                    for line in f:
                        if line.rstrip().endswith(',ffmpeg'):
                            has_ff = True
                            break
        r_copy = dict(r)
        r_copy['_has_ff'] = has_ff
        pending.append(r_copy)

    pending.sort(key=lambda r: (0 if r['_has_ff'] else 1, 0 if r['site'] == 'suhexi' else 1, r['window_id'], r['camera']))
    print(f'extract_seq_crops: {len(rows)} active streams ({len(summaries)} cached, {len(pending)} to extract)', flush=True)

    if pending:
        dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        reid_net = reid.build_model(device=dev)

        # Group pending work by physical drive mount (e.g. F:\sata11 vs F:\NAS_STORAGE) with 1 sequential reader per mount
        # so multi-GB MP4 reads never thrash the same disk or trigger OpenCV 30s stream timeouts.
        mount_queues = {}
        meta_by_key = {}
        for t in pending:
            key = (t['window_id'], t['camera'])
            meta_by_key[key] = t
            mt = _mount_tag(t)
            if mt not in mount_queues:
                mount_queues[mt] = queue.Queue()
            mount_queues[mt].put(t)

        per_mount = max(1, int(num_readers)) if num_readers and only else 1
        out_q = queue.Queue(maxsize=max(2, len(mount_queues) * 2))
        readers = []
        for mt, jq in sorted(mount_queues.items()):
            print(f'  mount {mt}: {jq.qsize()} streams (workers={per_mount})', flush=True)
            for _ in range(per_mount):
                jq.put(None)
                th = threading.Thread(target=_extract_reader_worker, args=(jq, out_q, DATASET_V1_DIR), daemon=True)
                th.start()
                readers.append(th)

        for _ in range(len(pending)):
            kind, cam_key, a, b, c = out_q.get()
            if kind == 'error':
                raise RuntimeError(f'Reader error on {cam_key}: {a}')
            wid, cam = cam_key
            site = meta_by_key[cam_key]['site']
            summaries[cam_key] = finalize_camera_seq(
                wid, site, cam, a, b, c, reid_net, dev, batch_size=batch_size,
                data_root=DATASET_V1_DIR, feat_root=FEATURES_V1_DIR,
            )
            free_gb = shutil.disk_usage(DATASET_V1_DIR).free / (1024 ** 3)
            assert free_gb >= MIN_FREE_GB, f'Disk free dropped below {MIN_FREE_GB} GB: {free_gb:.1f} GB'

        for th in readers:
            th.join()

        shutil.rmtree(os.path.join(DATASET_V1_DIR, '_tmp_stage'), ignore_errors=True)

    if not only:
        all_rows = [r for r in csv.DictReader(open(roster_csv, encoding='utf-8-sig')) if r['status'] == 'active']
        sum_rows = []
        for r in all_rows:
            k = (r['window_id'], r['camera'])
            if k in summaries:
                s = dict(summaries[k])
                sum_rows.append({
                    'window_id': s['window_id'],
                    'site': s['site'],
                    'camera': s['camera'],
                    'cam_label_cn': r['cam_label_cn'],
                    'n_keep_tracks': s['n_keep_tracks'],
                    'n_crops_total': s['n_crops_total'],
                    'n_impure_suspect': s['n_impure_suspect'],
                    'n_id_switch_suspect': s['n_id_switch_suspect'],
                    'n_outlier_crops_total': s['n_outlier_crops_total'],
                })
        if sum_rows:
            out_csv = os.path.join(REPORTS_V1_DIR, 'seq_purity_summary_v1.csv')
            with open(out_csv, 'w', newline='', encoding='utf-8-sig') as f:
                wr = csv.DictWriter(f, list(sum_rows[0].keys()))
                wr.writeheader()
                wr.writerows(sum_rows)
            print(f'wrote {out_csv} ({len(sum_rows)} rows)', flush=True)


def selftest():
    import cv2
    from cnt import reid

    # 1. Exact Voronoi partitions including adjacent grid indices [10, 11]
    adj_boxes = [
        {'grid_idx': 10, 't_rel_s': 2.0, 'screen_time': '08:00:02.000', 'x': 10, 'y': 20, 'w': 50, 'h': 120, 'conf': 0.9},
        {'grid_idx': 11, 't_rel_s': 2.2, 'screen_time': '08:00:02.200', 'x': 12, 'y': 20, 'w': 50, 'h': 120, 'conf': 0.85},
    ]
    p_adj = build_voronoi_plan(adj_boxes, max_crops=12)
    assert [(x['g_lo'], x['g_hi']) for x in p_adj] == [(10, 10), (11, 11)], p_adj

    # Dense sequence -> MAX_SEQ_CROPS=12 covering whole range without overlap/gaps
    dense_boxes = [
        {'grid_idx': 100 + i, 't_rel_s': 20.0 + 0.2 * i, 'screen_time': '08:00:20.000',
         'x': 10 + i, 'y': 20, 'w': 50, 'h': 120, 'conf': 0.8 + (0.01 if i % 2 else 0.0)}
        for i in range(37)
    ]
    p_dense = build_voronoi_plan(dense_boxes, max_crops=12)
    assert len(p_dense) == 12
    assert p_dense[0]['g_lo'] == 100 and p_dense[-1]['g_hi'] == 136
    for i in range(len(p_dense) - 1):
        assert p_dense[i]['g_hi'] + 1 == p_dense[i + 1]['g_lo'], p_dense

    # 2. Purity & ID-switch split detection on synthetic [A]*5 + [B]*3
    va = np.zeros(512, np.float32); va[:64] = 1.0; va /= np.linalg.norm(va)
    vb = np.zeros(512, np.float32); vb[64:128] = 1.0; vb /= np.linalg.norm(vb)
    E_mix = np.stack([va] * 5 + [vb] * 3, axis=0)
    pur = compute_seq_purity(E_mix)
    assert pur['impure_suspect'] is True
    assert pur['suspected_split_idx'] == 5, pur
    assert pur['n_outlier_crops'] == 3
    assert all(c > 0.99 for c in pur['cos_medoid'][:5])
    assert all(c < 0.2 for c in pur['cos_medoid'][5:]), pur

    # Pure sequence -> no suspects
    E_pure = np.stack([va] * 6, axis=0)
    pur_ok = compute_seq_purity(E_pure)
    assert pur_ok['impure_suspect'] is False and pur_ok['suspected_split_idx'] == -1

    # 3. Horizontal sprite shape & reid.crop compatibility
    rng = np.random.default_rng(11)
    im = rng.integers(0, 255, (720, 1280, 3), dtype=np.uint8)
    patch, rx, ry, rw, rh = extract_padded_patch(im, 100.0, 200.0, 60.0, 180.0)
    assert reid.crop(patch, rx, ry, rw, rh) is not None
    with tempfile.TemporaryDirectory() as td:
        cells = [letterbox_full_cell(patch) for _ in range(5)]
        sprite = np.hstack(cells)
        sp = os.path.join(td, 't.jpg')
        cv2.imwrite(sp, sprite, [cv2.IMWRITE_JPEG_QUALITY, 86])
        chk = cv2.imread(sp)
        assert chk.shape == (CELL_H, 5 * CELL_W, 3), chk.shape
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--selftest' in a:
        selftest()
    else:
        only = a[a.index('--only') + 1] if '--only' in a else None
        nr = int(a[a.index('--readers') + 1]) if '--readers' in a else 1
        bs = int(a[a.index('--batch') + 1]) if '--batch' in a else 256
        main(only=only, force='--force' in a, num_readers=nr, batch_size=bs)
