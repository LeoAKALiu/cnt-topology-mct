r"""Step 3: Checkpointed 5.0-FPS segment-aware YOLO11l+ByteTrack extraction, local OSNet-AIN ReID, and blind viz assets.

Usage:
  PYTHONPATH=src python -P scripts/site_dataset/extract_workers.py --selftest
  PYTHONPATH=src python -P scripts/site_dataset/extract_workers.py [--only window_id:cam] [--force] [--batch 32]

Privacy & Safety:
  - NAS (F:\...) is strictly read-only.
  - Local OSNet-AIN features stay strictly in D:\cnt-exp\data\features\site_dataset_v1\ (gitignored).
  - Visual strips and context thumbnails in data/ are generated blindly and never viewed by AI.
"""
import csv
import datetime as dt
import json
import math
import os
import queue
import shutil
import sys
import tempfile
import threading
from types import SimpleNamespace

import numpy as np
import pandas as pd
import yaml

from site_dataset import (
    DATASET_V1_DIR,
    FEATURES_V1_DIR,
    FMT,
    REPORTS_V1_DIR,
    YOLO_WEIGHTS,
)

GAP_SPLIT_SLOTS = 15       # > 3.0 s wall-clock gap at 5.0 FPS resets ByteTrack
MAX_CROP_CACHE = 16        # O(16) evenly-spaced crop cache per active tracklet
CHUNK_SIZE = 32            # frames per decoded batch chunk (matches GPU batch_size=32, bounds RAM <= 2.8 GB with 4 readers)
CTX_W, CTX_H = 480, 270
STRIP_CELL_W, STRIP_CELL_H = 112, 224
MIN_FREE_GB = 100.0


def load_bytetrack_cfg():
    import ultralytics
    cfg_path = os.path.join(os.path.dirname(ultralytics.__file__), 'cfg', 'trackers', 'bytetrack.yaml')
    with open(cfg_path, encoding='utf-8') as f:
        return SimpleNamespace(**yaml.safe_load(f))


def thin_evenly(items):
    """Keep MAX_CROP_CACHE items evenly spaced in grid_idx, always retaining first and last."""
    if len(items) <= MAX_CROP_CACHE:
        return items
    # Drop the interior item whose neighbors' grid_idx distance would increase least
    best_drop = 1
    best_span = 10 ** 9
    for k in range(1, len(items) - 1):
        span = items[k + 1][0] - items[k - 1][0]
        if span < best_span:
            best_span = span
            best_drop = k
    del items[best_drop]
    return items


def extract_padded_patch(im, x, y, w, h, pad_frac=0.15):
    """Extract 15%-padded BGR patch plus tight-box coords relative to that patch (bit-exact with cnt.reid.crop)."""
    H, W = im.shape[:2]
    px0 = max(0, int(math.floor(x - pad_frac * w)))
    py0 = max(0, int(math.floor(y - pad_frac * h)))
    px1 = min(W, int(math.ceil(x + w + pad_frac * w)))
    py1 = min(H, int(math.ceil(y + h + pad_frac * h)))
    if px1 - px0 < 2 or py1 - py0 < 2:
        return None
    patch = im[py0:py1, px0:px0 + (px1 - px0)].copy()
    return (patch, float(x - px0), float(y - py0), float(w), float(h))


def letterbox_cell(patch, cw=STRIP_CELL_W, ch=STRIP_CELL_H):
    import cv2
    ph, pw = patch.shape[:2]
    if ph == 0 or pw == 0:
        return np.full((ch, cw, 3), 34, dtype=np.uint8)
    scale = min(cw / pw, (ch - 18) / ph)
    nw = max(1, int(round(pw * scale)))
    nh = max(1, int(round(ph * scale)))
    resized = cv2.resize(patch, (nw, nh), interpolation=cv2.INTER_LINEAR)
    cell = np.full((ch, cw, 3), (46, 38, 34), dtype=np.uint8)  # dark BGR background
    ox = (cw - nw) // 2
    oy = 18 + (ch - 18 - nh) // 2
    cell[oy:oy + nh, ox:ox + nw] = resized
    return cell


def render_strip_and_ctx(tid_str, cam, meta, box_list, crops_list, entry_small, exit_small, img_w, img_h, strip_path, ctx_path):
    """Blindly render 4-crop close-up strip and entry/exit context image with foot trajectory."""
    import cv2
    # 1. Strip (4 evenly spaced padded crops from crops_list)
    if crops_list:
        sel_idx = np.unique(np.linspace(0, len(crops_list) - 1, min(4, len(crops_list))).round().astype(int))
        t_base = crops_list[0][0] * 0.2
        cells = []
        for idx in sel_idx:
            g_i, patch_info, _conf = crops_list[idx]
            cell = letterbox_cell(patch_info[0])
            dt_rel = g_i * 0.2 - t_base
            cv2.rectangle(cell, (0, 0), (STRIP_CELL_W, 17), (24, 20, 18), -1)
            cv2.putText(cell, f'+{dt_rel:.1f}s', (6, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (230, 230, 230), 1, cv2.LINE_AA)
            cells.append(cell)
        while len(cells) < 4:
            cells.append(np.full((STRIP_CELL_H, STRIP_CELL_W, 3), (46, 38, 34), dtype=np.uint8))
        strip = np.hstack(cells)
    else:
        strip = np.full((STRIP_CELL_H, STRIP_CELL_W * 4, 3), (46, 38, 34), dtype=np.uint8)
    cv2.imwrite(strip_path, strip, [cv2.IMWRITE_JPEG_QUALITY, 85])

    # 2. Entry / Exit Context (960x270)
    sx = CTX_W / max(img_w, 1)
    sy = CTX_H / max(img_h, 1)
    left = entry_small.copy() if entry_small is not None else np.zeros((CTX_H, CTX_W, 3), dtype=np.uint8)
    right = exit_small.copy() if exit_small is not None else np.zeros((CTX_H, CTX_W, 3), dtype=np.uint8)

    pts_scaled = np.array(
        [[int(round((bx + bw / 2.0) * sx)), int(round((by + bh) * sy))] for (_, bx, by, bw, bh, _) in box_list],
        dtype=np.int32,
    )
    if len(pts_scaled) >= 2:
        cv2.polylines(left, [pts_scaled], False, (0, 220, 255), 1, cv2.LINE_AA)
        cv2.polylines(right, [pts_scaled], False, (0, 220, 255), 1, cv2.LINE_AA)

    b0 = box_list[0]
    b1 = box_list[-1]
    cv2.rectangle(left, (int(b0[1] * sx), int(b0[2] * sy)),
                  (int((b0[1] + b0[3]) * sx), int((b0[2] + b0[4]) * sy)), (60, 240, 60), 2)
    cv2.rectangle(right, (int(b1[1] * sx), int(b1[2] * sy)),
                  (int((b1[1] + b1[3]) * sx), int((b1[2] + b1[4]) * sy)), (40, 140, 255), 2)

    cv2.rectangle(left, (0, 0), (CTX_W, 20), (20, 20, 20), -1)
    cv2.putText(left, f"{cam} IN  {meta['screen_start'][-8:]}", (6, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (140, 255, 140), 1, cv2.LINE_AA)
    cv2.rectangle(right, (0, 0), (CTX_W, 20), (20, 20, 20), -1)
    cv2.putText(right, f"{cam} OUT {meta['screen_end'][-8:]}", (6, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (120, 190, 255), 1, cv2.LINE_AA)

    ctx_img = np.hstack([left, right])
    cv2.imwrite(ctx_path, ctx_img, [cv2.IMWRITE_JPEG_QUALITY, 82])


def summarize_and_filter_tracklet(wid, site, cam, tid, seg_id, box_list, img_w, img_h):
    """Compute tracklet geometric + confidence stats and apply quality filters."""
    box_list.sort(key=lambda r: r[0])
    arr_g = np.array([b[0] for b in box_list], dtype=int)
    arr_x = np.array([b[1] for b in box_list], dtype=float)
    arr_y = np.array([b[2] for b in box_list], dtype=float)
    arr_w = np.array([b[3] for b in box_list], dtype=float)
    arr_h = np.array([b[4] for b in box_list], dtype=float)
    arr_c = np.array([b[5] for b in box_list], dtype=float)
    cx = arr_x + 0.5 * arr_w
    cy = arr_y + 0.5 * arr_h
    fx = arr_x + 0.5 * arr_w
    fy = arr_y + arr_h

    n_boxes = len(box_list)
    med_conf = float(np.median(arr_c))
    max_conf = float(np.max(arr_c))
    med_h = float(np.median(arr_h))
    disp_px = float(math.hypot(float(np.ptp(cx)), float(np.ptp(cy))))

    m_w, m_h = 0.03 * img_w, 0.03 * img_h
    tb_s = bool(arr_x[0] <= m_w or arr_y[0] <= m_h or arr_x[0] + arr_w[0] >= img_w - m_w or arr_y[0] + arr_h[0] >= img_h - m_h)
    tb_e = bool(arr_x[-1] <= m_w or arr_y[-1] <= m_h or arr_x[-1] + arr_w[-1] >= img_w - m_w or arr_y[-1] + arr_h[-1] >= img_h - m_h)

    static_suspect = bool(n_boxes >= 25 and disp_px < 0.20 * med_h and med_conf < 0.72)
    keep = bool(n_boxes >= 5 and med_conf >= 0.45 and max_conf >= 0.55 and med_h >= 36.0 and not static_suspect)

    return {
        'tracklet_id': f'{wid}__{cam}__t{tid:05d}',
        'window_id': wid,
        'site': site,
        'cam': cam,
        'tid': tid,
        'seg_id': seg_id,
        'g_start': int(arr_g[0]),
        'g_end': int(arr_g[-1]),
        't0': round(float(arr_g[0]) * 0.2, 3),
        't1': round(float(arr_g[-1]) * 0.2, 3),
        'n_boxes': n_boxes,
        'med_conf': round(med_conf, 3),
        'max_conf': round(max_conf, 3),
        'med_h': round(med_h, 1),
        'sx': round(float(cx[0]), 1),
        'sy': round(float(cy[0]), 1),
        'ex': round(float(cx[-1]), 1),
        'ey': round(float(cy[-1]), 1),
        'entry_fx': round(float(fx[0]), 1),
        'entry_fy': round(float(fy[0]), 1),
        'exit_fx': round(float(fx[-1]), 1),
        'exit_fy': round(float(fy[-1]), 1),
        'disp_px': round(disp_px, 1),
        'touch_border_start': tb_s,
        'touch_border_end': tb_e,
        'static_suspect': static_suspect,
        'keep': keep,
    }


def _reader_worker(job_queue, msg_queue):
    """Background CPU decode worker: sequentially decodes scheduled 5-FPS grid frames in CHUNK_SIZE chunks."""
    import cv2
    while True:
        task = job_queue.get()
        if task is None:
            job_queue.task_done()
            break
        cam_key = (task['window_id'], task['camera'])
        sem = threading.Semaphore(2)
        try:
            grid_rows = task['ok_rows']
            file_map = {f['rel_path']: f['full_path'] for f in json.loads(task['files_json'])}
            by_file = {}
            for r in grid_rows:
                by_file.setdefault(r['file_rel'], []).append(r)

            chunk_rows, chunk_imgs = [], []
            for frel, frows in by_file.items():
                fp = file_map[frel]
                frows_sorted = sorted(frows, key=lambda r: (int(r['frame_in_file']), int(r['grid_idx'])))
                max_f = int(frows_sorted[-1]['frame_in_file'])
                dec_kind = frows_sorted[0].get('decoder', 'cv2')
                if dec_kind == 'ffmpeg':
                    from site_dataset.ffmpeg_pipe import iter_ffmpeg_frames
                    wanted = {int(r['frame_in_file']) for r in frows_sorted}
                    ptr = 0
                    for f_idx, _pts, im in iter_ffmpeg_frames(fp, wanted_indices=wanted, stop_after=max_f):
                        if f_idx < int(frows_sorted[ptr]['frame_in_file']):
                            continue
                        if im is None:
                            while ptr < len(frows_sorted) and int(frows_sorted[ptr]['frame_in_file']) == f_idx:
                                ptr += 1
                            continue
                        while ptr < len(frows_sorted) and int(frows_sorted[ptr]['frame_in_file']) == f_idx:
                            chunk_rows.append(frows_sorted[ptr])
                            chunk_imgs.append(im)
                            ptr += 1
                            if len(chunk_rows) >= CHUNK_SIZE:
                                sem.acquire()
                                msg_queue.put((cam_key, 'chunk', chunk_rows, chunk_imgs, sem))
                                chunk_rows, chunk_imgs = [], []
                        if ptr >= len(frows_sorted):
                            break
                else:
                    cap = cv2.VideoCapture(fp)
                    assert cap.isOpened(), f'failed to open {fp}'
                    ptr = 0
                    f_idx = -1
                    while f_idx < max_f and cap.grab():
                        f_idx += 1
                        if f_idx < int(frows_sorted[ptr]['frame_in_file']):
                            continue
                        ok, im = cap.retrieve()
                        if not ok or im is None:
                            while ptr < len(frows_sorted) and int(frows_sorted[ptr]['frame_in_file']) == f_idx:
                                ptr += 1
                            continue
                        while ptr < len(frows_sorted) and int(frows_sorted[ptr]['frame_in_file']) == f_idx:
                            chunk_rows.append(frows_sorted[ptr])
                            chunk_imgs.append(im)
                            ptr += 1
                            if len(chunk_rows) >= CHUNK_SIZE:
                                sem.acquire()
                                msg_queue.put((cam_key, 'chunk', chunk_rows, chunk_imgs, sem))
                                chunk_rows, chunk_imgs = [], []
                        if ptr >= len(frows_sorted):
                            break
                    cap.release()
            if chunk_rows:
                sem.acquire()
                msg_queue.put((cam_key, 'chunk', chunk_rows, chunk_imgs, sem))
            msg_queue.put((cam_key, 'done', None, None, None))
        except Exception as exc:
            msg_queue.put((cam_key, 'error', str(exc), None, None))
        finally:
            job_queue.task_done()


class CameraState:
    def __init__(self, task, bt_cfg):
        self.wid = task['window_id']
        self.site = task['site']
        self.cam = task['camera']
        self.img_w = 0
        self.img_h = 0
        self.bt_cfg = bt_cfg
        self.tracker = None
        self.cur_seg_id = None
        self.prev_grid_idx = -10 ** 9
        self.epoch = 0
        self.next_tid = 1
        self.tid_map = {}
        self.all_boxes = []
        self.active_tracks = {}   # tid -> dict(seg_id, boxes, crops, entry_small, exit_small, scr_start, scr_end)
        self.final_rows = []
        self.reid_queue = []      # [(tid_str, tid, tight_inputs_8)]

    def step_frame(self, row, im, det_boxes_cpu, reid_net, dev, viz_dirs):
        import cv2
        from cnt import reid
        if self.img_w == 0:
            self.img_h, self.img_w = im.shape[:2]

        g_idx = int(row['grid_idx'])
        seg_id = row['seg_id']
        if self.tracker is None or seg_id != self.cur_seg_id or (g_idx - self.prev_grid_idx) > GAP_SPLIT_SLOTS:
            self._close_all_active(reid_net, dev, viz_dirs)
            from ultralytics.trackers.byte_tracker import BYTETracker
            self.tracker = BYTETracker(self.bt_cfg)
            self.cur_seg_id = seg_id
            self.epoch += 1
        self.prev_grid_idx = g_idx

        tracks = self.tracker.update(det_boxes_cpu, img=im)
        if tracks is None or len(tracks) == 0:
            self._flush_stale(g_idx, reid_net, dev, viz_dirs)
            return

        small_im = None
        scr_t = row['screen_time']
        t_rel = float(row['t_rel_s'])
        for tr_row in tracks:
            x1, y1, x2, y2, raw_id, score = float(tr_row[0]), float(tr_row[1]), float(tr_row[2]), float(tr_row[3]), int(tr_row[4]), float(tr_row[5])
            key = (self.epoch, raw_id)
            tid = self.tid_map.get(key)
            if tid is None:
                tid = self.next_tid
                self.next_tid += 1
                self.tid_map[key] = tid
            x = max(0.0, min(float(self.img_w), x1))
            y = max(0.0, min(float(self.img_h), y1))
            w = max(0.0, min(float(self.img_w) - x, x2 - x))
            h = max(0.0, min(float(self.img_h) - y, y2 - y))
            if w < 1.0 or h < 1.0:
                continue

            self.all_boxes.append((g_idx, t_rel, scr_t, seg_id, tid, round(x, 1), round(y, 1), round(w, 1), round(h, 1), round(score, 3)))
            acc = self.active_tracks.get(tid)
            if acc is None:
                if small_im is None:
                    small_im = cv2.resize(im, (CTX_W, CTX_H), interpolation=cv2.INTER_AREA)
                acc = {
                    'seg_id': seg_id,
                    'box_list': [],
                    'crops': [],
                    'entry_small': small_im,
                    'exit_small': small_im,
                    'screen_start': scr_t,
                    'screen_end': scr_t,
                    'last_g': g_idx,
                }
                self.active_tracks[tid] = acc
            acc['box_list'].append((g_idx, x, y, w, h, score))
            acc['screen_end'] = scr_t
            acc['last_g'] = g_idx
            if g_idx >= acc['box_list'][0][0]:
                if small_im is None:
                    small_im = cv2.resize(im, (CTX_W, CTX_H), interpolation=cv2.INTER_AREA)
                acc['exit_small'] = small_im
            patch_info = extract_padded_patch(im, x, y, w, h)
            if patch_info is not None:
                acc['crops'].append((g_idx, patch_info, score))
                if len(acc['crops']) > MAX_CROP_CACHE:
                    thin_evenly(acc['crops'])

        if (g_idx % 50) == 0:
            self._flush_stale(g_idx, reid_net, dev, viz_dirs)

    def _flush_stale(self, cur_g, reid_net, dev, viz_dirs):
        stale = [tid for tid, acc in self.active_tracks.items() if cur_g - acc['last_g'] > 40]
        if stale:
            self._finalize_tids(stale, reid_net, dev, viz_dirs)

    def _close_all_active(self, reid_net, dev, viz_dirs):
        if self.active_tracks:
            self._finalize_tids(list(self.active_tracks.keys()), reid_net, dev, viz_dirs)

    def _finalize_tids(self, tids, reid_net, dev, viz_dirs):
        from cnt import reid
        crop_inputs, owners = [], []
        kept_pending = []
        for tid in tids:
            acc = self.active_tracks.pop(tid)
            meta = summarize_and_filter_tracklet(self.wid, self.site, self.cam, tid, acc['seg_id'], acc['box_list'], self.img_w, self.img_h)
            meta['screen_start'] = acc['screen_start']
            meta['screen_end'] = acc['screen_end']
            self.final_rows.append(meta)
            if len(acc['box_list']) < 5:
                continue

            tid_str = meta['tracklet_id']
            # Up to 8 evenly-spaced tight crops for OSNet-AIN
            clist = acc['crops']
            if clist:
                idx8 = np.unique(np.linspace(0, len(clist) - 1, min(8, len(clist))).round().astype(int))
                for idx in idx8:
                    patch, rx, ry, rw, rh = clist[idx][1]
                    c_arr = reid.crop(patch, rx, ry, rw, rh)
                    if c_arr is not None:
                        crop_inputs.append(c_arr)
                        owners.append(tid_str)
            kept_pending.append((tid_str, meta))

            if meta['keep']:
                strip_p = os.path.join(viz_dirs[0], f'{tid_str}.jpg')
                ctx_p = os.path.join(viz_dirs[1], f'{tid_str}.jpg')
                render_strip_and_ctx(tid_str, self.cam, meta, acc['box_list'], clist, acc['entry_small'], acc['exit_small'],
                                     self.img_w, self.img_h, strip_p, ctx_p)
            # Clear internal large lists right away
            acc.clear()

        if crop_inputs and reid_net is not None:
            embs = reid.embed(reid_net, crop_inputs, dev, bs=128)
            by_owner = {}
            for row_i, t_id in enumerate(owners):
                by_owner.setdefault(t_id, []).append(embs[row_i])
            for t_id, _meta in kept_pending:
                vecs = by_owner.get(t_id)
                if vecs:
                    v = np.mean(np.stack(vecs, axis=0), axis=0)
                    v = (v / np.linalg.norm(v)).astype(np.float32)
                    self.reid_queue.append((t_id, v))
                else:
                    self.reid_queue.append((t_id, np.full(512, np.nan, dtype=np.float32)))
        elif kept_pending:
            for t_id, _meta in kept_pending:
                self.reid_queue.append((t_id, np.full(512, np.nan, dtype=np.float32)))

    def finish(self, reid_net, dev, viz_dirs):
        self._close_all_active(reid_net, dev, viz_dirs)

        tdir = os.path.join(DATASET_V1_DIR, self.wid, 'tracklets')
        fdir = os.path.join(FEATURES_V1_DIR, self.wid)
        os.makedirs(tdir, exist_ok=True)
        os.makedirs(fdir, exist_ok=True)

        # Sort boxes & tracklets cleanly in wall-clock chronological order (important if NVR segments were decoded out-of-order)
        self.all_boxes.sort(key=lambda r: (r[0], r[4]))
        boxes_csv = os.path.join(tdir, f'boxes_{self.cam}.csv')
        with open(boxes_csv, 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.writer(f)
            wr.writerow(['grid_idx', 't_rel_s', 'screen_time', 'seg_id', 'tid', 'x', 'y', 'w', 'h', 'conf'])
            wr.writerows(self.all_boxes)

        self.final_rows.sort(key=lambda r: (r['g_start'], r['tid']))
        tr_csv = os.path.join(tdir, f'tracklets_{self.cam}.csv')
        fields = ['tracklet_id', 'window_id', 'site', 'cam', 'tid', 'seg_id', 'g_start', 'g_end', 't0', 't1',
                  'screen_start', 'screen_end', 'n_boxes', 'med_conf', 'max_conf', 'med_h',
                  'sx', 'sy', 'ex', 'ey', 'entry_fx', 'entry_fy', 'exit_fx', 'exit_fy',
                  'disp_px', 'touch_border_start', 'touch_border_end', 'static_suspect', 'keep']
        with open(tr_csv, 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, fields)
            wr.writeheader()
            for r in self.final_rows:
                wr.writerow({k: r.get(k, '') for k in fields})

        # Sort ReID embeddings to match >=5-frame subset order in tracklets_<cam>.csv
        emb_map = dict(self.reid_queue)
        ge5_ids = [r['tracklet_id'] for r in self.final_rows if r['n_boxes'] >= 5]
        if ge5_ids:
            F = np.stack([emb_map.get(t, np.full(512, np.nan, dtype=np.float32)) for t in ge5_ids]).astype(np.float32)
        else:
            F = np.zeros((0, 512), dtype=np.float32)
        ok_f = np.isfinite(F[:, 0]) if len(F) else np.zeros(0, dtype=bool)
        if ok_f.any():
            assert np.isfinite(F[ok_f]).all()
            assert np.allclose(np.linalg.norm(F[ok_f], axis=1), 1.0, atol=1e-4)

        npy_p = os.path.join(fdir, f'osnet_ain_x1_0_msmt17_{self.cam}.npy')
        ids_p = os.path.join(fdir, f'osnet_ain_x1_0_msmt17_{self.cam}_ids.txt')
        np.save(npy_p, F)
        with open(ids_p, 'w', encoding='utf-8') as f:
            f.write('\n'.join(ge5_ids) + ('\n' if ge5_ids else ''))

        n_keep = sum(1 for r in self.final_rows if r['keep'])
        done_p = os.path.join(tdir, f'done_{self.cam}.json')
        summary = {
            'window_id': self.wid,
            'site': self.site,
            'camera': self.cam,
            'img_w': self.img_w,
            'img_h': self.img_h,
            'n_boxes': len(self.all_boxes),
            'n_tracks_total': len(self.final_rows),
            'n_tracks_ge5': len(ge5_ids),
            'n_tracks_keep': n_keep,
            'n_tracks_static_suspect': sum(1 for r in self.final_rows if r['static_suspect']),
            'n_reid_finite': int(ok_f.sum()),
            'finished_at': dt.datetime.now().strftime(FMT),
        }
        with open(done_p, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        print(f"[{self.wid} {self.cam}] boxes={len(self.all_boxes)} tracks={len(self.final_rows)} "
              f"keep={n_keep} reid={int(ok_f.sum())} free={shutil.disk_usage(DATASET_V1_DIR).free / (1024**3):.1f}GB", flush=True)
        return summary


def main(only=None, force=False, batch_size=32, num_readers=2):
    import torch
    from ultralytics import YOLO, settings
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
        done_p = os.path.join(DATASET_V1_DIR, wid, 'tracklets', f'done_{cam}.json')
        if not force and os.path.isfile(done_p):
            summaries[(wid, cam)] = json.load(open(done_p, encoding='utf-8'))
            continue
        grid_p = os.path.join(DATASET_V1_DIR, wid, 'clock', f'grid_5fps_{cam}.csv')
        assert os.path.isfile(grid_p), f'missing {grid_p}; run clock_and_grid.py first'
        ok_rows = [g for g in csv.DictReader(open(grid_p, encoding='utf-8-sig')) if g['status'] == 'ok']
        r_copy = dict(r)
        r_copy['ok_rows'] = ok_rows
        pending.append(r_copy)

    pending.sort(key=lambda r: (0 if r['site'] == 'jinan_ch' else 1, -len(r['ok_rows'])))
    print(f'extract_workers: {len(rows)} active streams ({len(summaries)} cached, {len(pending)} to extract)', flush=True)
    if pending:
        dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        yolo = YOLO(YOLO_WEIGHTS)
        reid_net = reid.build_model(device=dev)
        bt_cfg = load_bytetrack_cfg()

        job_q = queue.Queue()
        msg_q = queue.Queue(maxsize=num_readers * 3)
        states = {}
        viz_dirs = {}
        for t in pending:
            key = (t['window_id'], t['camera'])
            states[key] = CameraState(t, bt_cfg)
            s_dir = os.path.join(DATASET_V1_DIR, t['window_id'], 'viz', 'strips')
            c_dir = os.path.join(DATASET_V1_DIR, t['window_id'], 'viz', 'ctx')
            os.makedirs(s_dir, exist_ok=True)
            os.makedirs(c_dir, exist_ok=True)
            viz_dirs[key] = (s_dir, c_dir)
            job_q.put(t)
        for _ in range(num_readers):
            job_q.put(None)

        readers = [threading.Thread(target=_reader_worker, args=(job_q, msg_q), daemon=True) for _ in range(num_readers)]
        for th in readers:
            th.start()

        remaining = len(pending)
        while remaining > 0:
            cam_key, kind, payload_a, payload_b, sem = msg_q.get()
            if kind == 'error':
                raise RuntimeError(f'Reader error on {cam_key}: {payload_a}')
            st = states[cam_key]
            if kind == 'chunk':
                try:
                    c_rows, c_imgs = payload_a, payload_b
                    if dev == 'cuda':
                        res_list = yolo.predict(c_imgs, classes=[0], conf=0.1, imgsz=1280,
                                                batch=batch_size, half=True, device=0, verbose=False)
                    else:
                        res_list = yolo.predict(c_imgs, classes=[0], conf=0.1, imgsz=1280,
                                                batch=batch_size, device=dev, verbose=False)
                    for row, im, res in zip(c_rows, c_imgs, res_list):
                        boxes_cpu = res.boxes.cpu().numpy() if hasattr(res.boxes.cpu(), 'numpy') else res.boxes.cpu()
                        st.step_frame(row, im, boxes_cpu, reid_net, dev, viz_dirs[cam_key])
                finally:
                    sem.release()
            elif kind == 'done':
                summaries[cam_key] = st.finish(reid_net, dev, viz_dirs[cam_key])
                del states[cam_key]
                remaining -= 1
                free_gb = shutil.disk_usage(DATASET_V1_DIR).free / (1024 ** 3)
                assert free_gb >= MIN_FREE_GB, f'Disk free dropped below {MIN_FREE_GB} GB: {free_gb:.1f} GB'

        for th in readers:
            th.join()

    if not only:
        all_rows = [r for r in csv.DictReader(open(roster_csv, encoding='utf-8-sig')) if r['status'] == 'active']
        sum_rows = []
        for r in all_rows:
            k = (r['window_id'], r['camera'])
            if k in summaries:
                s = dict(summaries[k])
                s['cam_label_cn'] = r['cam_label_cn']
                sum_rows.append(s)
        if sum_rows:
            out_csv = os.path.join(REPORTS_V1_DIR, 'worker_tracklets_summary_v1.csv')
            with open(out_csv, 'w', newline='', encoding='utf-8-sig') as f:
                wr = csv.DictWriter(f, list(sum_rows[0].keys()))
                wr.writeheader()
                wr.writerows(sum_rows)
            print(f'wrote {out_csv} ({len(sum_rows)} rows)')


def selftest():
    import cv2
    from ultralytics.engine.results import Boxes
    from ultralytics.trackers.byte_tracker import BYTETracker
    from cnt import reid

    # 1. Verify thin_evenly keeps endpoints and caps at MAX_CROP_CACHE
    items = [(i * 2, None, 0.9) for i in range(40)]
    buf = []
    for it in items:
        buf.append(it)
        thin_evenly(buf)
    assert len(buf) == MAX_CROP_CACHE and buf[0][0] == 0 and buf[-1][0] == 78

    # 2. Verify extract_padded_patch matches cnt.reid.crop bit-for-bit on tight bbox
    rng = np.random.default_rng(7)
    im = rng.integers(0, 255, (720, 1280, 3), dtype=np.uint8)
    patch, rx, ry, rw, rh = extract_padded_patch(im, 100.4, 200.2, 60.5, 180.7)
    c1 = reid.crop(im, 100.4, 200.2, 60.5, 180.7)
    c2 = reid.crop(patch, rx, ry, rw, rh)
    assert np.array_equal(c1, c2), 'padded patch relative coords changed ReID crop pixels'

    # 3. Verify BYTETracker with synthetic moving box + gap reset + summarize_and_filter_tracklet + rendering
    bt_cfg = load_bytetrack_cfg()
    tr = BYTETracker(bt_cfg)
    raw_ids = []
    for k in range(8):
        # [x1, y1, x2, y2, conf, cls]
        xyxyc = np.array([[100 + k * 20, 150, 160 + k * 20, 350, 0.85, 0.0]], dtype=np.float32)
        b = Boxes(xyxyc, orig_shape=(720, 1280))
        res = tr.update(b.numpy(), img=im)
        if len(res):
            assert res.shape[1] == 8, res.shape
            raw_ids.append(int(res[0, 4]))
    assert len(raw_ids) >= 5 and len(set(raw_ids)) == 1, raw_ids

    meta = summarize_and_filter_tracklet(
        'w0', 'suhexi', 'c06', 1, 'seg0',
        [(k, 100 + k * 20, 150, 60, 200, 0.85) for k in range(8)], 1280, 720,
    )
    meta['screen_start'] = '2023-12-16 16:10:00.000'
    meta['screen_end'] = '2023-12-16 16:10:01.400'
    assert meta['keep'] is True and meta['static_suspect'] is False
    st_static = summarize_and_filter_tracklet(
        'w0', 'suhexi', 'c06', 2, 'seg0',
        [(k, 500, 300, 40, 90, 0.52) for k in range(30)], 1280, 720,
    )
    assert st_static['static_suspect'] is True and st_static['keep'] is False

    with tempfile.TemporaryDirectory() as td:
        sp = os.path.join(td, 's.jpg')
        cp = os.path.join(td, 'c.jpg')
        sm = cv2.resize(im, (CTX_W, CTX_H))
        boxes_t = [(k, 100 + k * 20, 150, 60, 200, 0.85) for k in range(8)]
        render_strip_and_ctx(meta['tracklet_id'], 'c06', meta, boxes_t, [(0, (patch, rx, ry, rw, rh), 0.85)], sm, sm, 1280, 720, sp, cp)
        assert os.path.isfile(sp) and os.path.getsize(sp) > 1000
        assert os.path.isfile(cp) and os.path.getsize(cp) > 1000
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--selftest' in a:
        selftest()
    else:
        only = a[a.index('--only') + 1] if '--only' in a else None
        bs = int(a[a.index('--batch') + 1]) if '--batch' in a else 32
        nr = int(a[a.index('--readers') + 1]) if '--readers' in a else 2
        main(only=only, force='--force' in a, batch_size=bs, num_readers=nr)
