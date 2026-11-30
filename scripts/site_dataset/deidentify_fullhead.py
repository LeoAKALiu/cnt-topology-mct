"""Precise Face-Only Ensemble Irreversible De-Identification & ReID Shift Audit (`precise_face_v3`).

Replaces full-head box over-blurring under D:\\cnt-exp\\data\\site_dataset_v1_open_deid\\ with tight,
feathered elliptical irreversible masking restricted strictly to visible faces (`0` pixels modified
on rear-facing backs of heads), while preserving hard hats, clothing, posture, and `5pt_yunet` backup:
  - Face ensemble on clean unblurred images: CUDA `face_yolov8m.pt` (WIDERFace) + multi-scale `YuNet`
    (`scales=(1.0, 2.0)`), merged via IoU/center NMS.
  - 3D orientation & spatial gating via CUDA `yolo11m-pose.pt` (COCO 17-kp) + `seq`/`ctx` geometry:
      * Back-of-head veto: when anterior facial keypoints `< 0.22` and ear/shoulder keypoints `>= 0.45`,
        reject low-confidence false alarms `< 0.65` in that head zone.
      * Side-profile assist: accept `face_yolov8m >= 0.20` when high-confidence pose anterior keypoints
        (`>= 0.55`) fall inside the candidate box.
      * Plausibility filters prevent chest/vest/shoe/background false positives in `seq` (112x224) and
        `ctx` (480x270), while preserving top/bottom calendar/banner OSD scrubbing on `ctx`.
  - Tight face ellipse `(fx+0.50*fw, fy+0.52*fh, 0.46*fw, 0.46*fh)`: irreversible pixelation
    (`step >= 3`) + Gaussian blur (`sigma >= 5.0`) + Blake2b `+-6` uint8 hash noise blended through a
    feathered elliptical alpha mask (`0` outside `[fx+0.04*fw, fx+0.96*fw] x [fy+0.06*fh, fy+0.98*fh]`).

Usage:
    $env:PYTHONIOENCODING='utf-8'; $env:PYTHONPATH='D:\\cnt-exp\\src;D:\\cnt-exp\\scripts'
    python -P D:\\cnt-exp\\scripts\\site_dataset\\deidentify_fullhead.py --selftest
    python -P D:\\cnt-exp\\scripts\\site_dataset\\deidentify_fullhead.py --export-open-viz --compute-reid-shift
"""
import argparse
import csv
import datetime as dt
import gc
import hashlib
import json
import math
import os
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import pandas as pd

ROOT = r'D:\cnt-exp'
SRC_DIR = os.path.join(ROOT, 'src')
SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R1_DIR = os.path.join(ROOT, 'reports', 'r1')
for p in (SRC_DIR, SCRIPTS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from cnt import reid  # noqa: E402
from site_dataset import DATASET_V1_DIR, FEATURES_V1_DIR, FMT, REPORTS_V1_DIR  # noqa: E402
from site_dataset.deidentify_faces import DEFAULT_MODEL_PATH, OPEN_DEID_DIR, SITE_WINDOW_MAP  # noqa: E402
from site_dataset.extract_seq_crops import CELL_H, CELL_W  # noqa: E402
from site_dataset.extract_workers import CTX_H, CTX_W  # noqa: E402

OPEN_DEID_5PT_BACKUP_DIR = os.path.join(ROOT, 'data', 'site_dataset_v1_open_deid_5pt_backup')
YOLO_FACE_PATH = os.path.join(ROOT, 'data', 'models', 'face_yolov8m.pt')
YOLO_POSE_PATH = os.path.join(ROOT, 'data', 'models', 'yolo11m-pose.pt')
CELL_BG_BGR = np.array([46, 38, 34], dtype=np.int16)


def ensure_5pt_backup():
    """Preserve original 5-landmark YuNet open_deid outputs in backup dir."""
    if not os.path.isdir(OPEN_DEID_DIR):
        return False
    if not os.path.isdir(OPEN_DEID_5PT_BACKUP_DIR):
        print(f'Backing up 5-landmark open_deid -> {OPEN_DEID_5PT_BACKUP_DIR}...', flush=True)
        shutil.copytree(OPEN_DEID_DIR, OPEN_DEID_5PT_BACKUP_DIR)
    return True


def _seeded_noise(seed_str, shape):
    h = int.from_bytes(hashlib.blake2b(seed_str.encode('utf-8'), digest_size=8).digest(), 'little')
    rng = np.random.default_rng(h)
    return rng.integers(-6, 7, size=shape, dtype=np.int16)


def apply_irreversible_mask(img_bgr, rects, seed_str='mask'):
    """Apply irreversible 6x6 mosaic + sigma=14 Gaussian blur + hash noise to union of pixel rects (used for OSD strips)."""
    out = img_bgr.copy()
    H, W = out.shape[:2]
    mask = np.zeros((H, W), dtype=bool)
    applied = []
    for (x0, y0, x1, y1) in rects:
        ix0 = max(0, int(math.floor(x0)))
        iy0 = max(0, int(math.floor(y0)))
        ix1 = min(W, int(math.ceil(x1)))
        iy1 = min(H, int(math.ceil(y1)))
        if ix1 - ix0 >= 2 and iy1 - iy0 >= 2:
            mask[iy0:iy1, ix0:ix1] = True
            applied.append((ix0, iy0, ix1, iy1))
    if not applied:
        return out, 0

    ux0 = max(0, min(r[0] for r in applied) - 8)
    uy0 = max(0, min(r[1] for r in applied) - 8)
    ux1 = min(W, max(r[2] for r in applied) + 8)
    uy1 = min(H, max(r[3] for r in applied) + 8)
    roi = out[uy0:uy1, ux0:ux1]
    rh, rw = roi.shape[:2]
    dw = max(1, rw // 6)
    dh = max(1, rh // 6)
    small = cv2.resize(roi, (dw, dh), interpolation=cv2.INTER_AREA)
    pix = cv2.resize(small, (rw, rh), interpolation=cv2.INTER_NEAREST)
    blurred = cv2.GaussianBlur(pix, (0, 0), sigmaX=14.0, sigmaY=14.0)
    noise = _seeded_noise(seed_str, blurred.shape)
    irrev = np.clip(blurred.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    sub_m = mask[uy0:uy1, ux0:ux1]
    roi_dst = out[uy0:uy1, ux0:ux1]
    roi_dst[sub_m] = irrev[sub_m]
    return out, len(applied)


def face_box_to_ellipse(fx, fy, fw, fh, img_w, img_h):
    """Map tight WIDERFace box (fx,fy,fw,fh) to tight face ellipse strictly inside [fx+0.04w,fx+0.96w]x[fy+0.06h,fy+0.98h]."""
    x_lo = max(0.0, fx + 0.04 * fw)
    x_hi = min(float(img_w), fx + 0.96 * fw)
    y_lo = max(0.0, fy + 0.06 * fh)
    y_hi = min(float(img_h), fy + 0.98 * fh)
    if x_hi - x_lo < 2.0 or y_hi - y_lo < 2.0:
        return None
    cx = fx + 0.50 * fw
    cy = fy + 0.52 * fh
    rx = 0.46 * fw
    ry = 0.46 * fh
    ex0 = max(x_lo, cx - rx)
    ex1 = min(x_hi, cx + rx)
    ey0 = max(y_lo, cy - ry)
    ey1 = min(y_hi, cy + ry)
    if ex1 - ex0 < 2.0 or ey1 - ey0 < 2.0:
        return None
    return (0.5 * (ex0 + ex1), 0.5 * (ey0 + ey1), 0.5 * (ex1 - ex0), 0.5 * (ey1 - ey0), x_lo, y_lo, x_hi, y_hi)


def apply_irreversible_ellipses(img_bgr, face_boxes, seed_str='face'):
    """Apply tight, feathered elliptical irreversible masking strictly on accepted face boxes [(fx,fy,fw,fh), ...]."""
    if not face_boxes:
        return img_bgr.copy(), 0
    out = img_bgr.copy()
    H, W = out.shape[:2]
    n_applied = 0

    for idx, fb in enumerate(face_boxes):
        fx, fy, fw, fh = float(fb[0]), float(fb[1]), float(fb[2]), float(fb[3])
        ell = face_box_to_ellipse(fx, fy, fw, fh, W, H)
        if ell is None:
            continue
        cx, cy, rx, ry, x_lo, y_lo, x_hi, y_hi = ell

        # Strict integer containment inside [x_lo, x_hi) x [y_lo, y_hi) so pixels outside face bounds remain 0-diff
        c_x0 = max(0, int(math.ceil(x_lo - 1e-6)))
        c_y0 = max(0, int(math.ceil(y_lo - 1e-6)))
        c_x1 = min(W, int(math.floor(x_hi + 1e-6)))
        c_y1 = min(H, int(math.floor(y_hi + 1e-6)))
        if c_x1 - c_x0 < 2 or c_y1 - c_y0 < 2:
            continue

        # Context ROI padded by 6px for seamless Gaussian convolution (alpha remains 0 outside [c_x0:c_x1, c_y0:c_y1])
        bx0 = max(0, c_x0 - 6)
        by0 = max(0, c_y0 - 6)
        bx1 = min(W, c_x1 + 6)
        by1 = min(H, c_y1 + 6)
        roi = out[by0:by1, bx0:bx1]
        rh, rw = roi.shape[:2]

        step = max(3, int(round(min(rx, ry) * 0.45)))
        pw = max(1, rw // step)
        ph = max(1, rh // step)
        small = cv2.resize(roi, (pw, ph), interpolation=cv2.INTER_AREA)
        pix = cv2.resize(small, (rw, rh), interpolation=cv2.INTER_NEAREST)
        sigma = max(5.0, 0.45 * min(rx, ry))
        blurred = cv2.GaussianBlur(pix, (0, 0), sigmaX=sigma, sigmaY=sigma)
        noise = _seeded_noise(f'{seed_str}_f{idx}', blurred.shape)
        irrev = np.clip(blurred.astype(np.int16) + noise, 0, 255).astype(np.float32)

        mask = np.zeros((rh, rw), dtype=np.float32)
        lcx = int(round(cx)) - bx0
        lcy = int(round(cy)) - by0
        ax_x = max(1, int(round(rx)) - 1) if rx >= 2.5 else max(1, int(round(rx)))
        ax_y = max(1, int(round(ry)) - 1) if ry >= 2.5 else max(1, int(round(ry)))
        cv2.ellipse(mask, (lcx, lcy), (ax_x, ax_y), 0.0, 0.0, 360.0, 1.0, thickness=-1)
        mask = cv2.GaussianBlur(mask, (3, 3), 0)

        # Enforce strict ellipse support inside clamped face rect (zero halo beyond tight face box)
        rel_x0, rel_y0 = c_x0 - bx0, c_y0 - by0
        rel_x1, rel_y1 = c_x1 - bx0, c_y1 - by0
        if rel_y0 > 0:
            mask[:rel_y0, :] = 0.0
        if rel_y1 < rh:
            mask[rel_y1:, :] = 0.0
        if rel_x0 > 0:
            mask[:, :rel_x0] = 0.0
        if rel_x1 < rw:
            mask[:, rel_x1:] = 0.0

        m3 = mask[..., None]
        blended = (m3 * irrev + (1.0 - m3) * roi.astype(np.float32)).round()
        out[by0:by1, bx0:bx1] = np.clip(blended, 0, 255).astype(np.uint8)
        n_applied += 1

    return out, n_applied


def box_to_cell_coords(bx, by, bw, bh, img_w, img_h, cw=CELL_W, ch=CELL_H, pad_frac=0.15):
    """Invert extract_padded_patch + letterbox_full_cell to map person bbox (bx,by,bw,bh) into 112x224 cell coords."""
    px0 = max(0, int(math.floor(bx - pad_frac * bw)))
    py0 = max(0, int(math.floor(by - pad_frac * bh)))
    px1 = min(int(img_w), int(math.ceil(bx + bw + pad_frac * bw)))
    py1 = min(int(img_h), int(math.ceil(by + bh + pad_frac * bh)))
    pw = max(2, px1 - px0)
    ph = max(2, py1 - py0)
    scale = min(cw / pw, ch / ph)
    nw = max(1, int(round(pw * scale)))
    nh = max(1, int(round(ph * scale)))
    ox = (cw - nw) // 2
    oy = (ch - nh) // 2
    return (
        ox + (bx - px0) * scale,
        oy + (by - py0) * scale,
        bw * scale,
        bh * scale,
    )


def _iou_xywh(a, b):
    ax0, ay0, aw, ah = a[0], a[1], a[2], a[3]
    bx0, by0, bw, bh = b[0], b[1], b[2], b[3]
    ix0, iy0 = max(ax0, bx0), max(ay0, by0)
    ix1, iy1 = min(ax0 + aw, bx0 + bw), min(ay0 + ah, by0 + bh)
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    return inter / max(1e-6, aw * ah + bw * bh - inter)


def parse_pose_records(pose_res):
    """Extract compact pose records with upper head zone, anterior/rear keypoint max confidences."""
    if pose_res is None or pose_res.boxes is None or len(pose_res.boxes) == 0 or pose_res.keypoints is None:
        return []
    bxs = pose_res.boxes.xyxy.cpu().numpy()
    bconfs = pose_res.boxes.conf.cpu().numpy()
    kps = pose_res.keypoints.data.cpu().numpy()  # (N, 17, 3) -> x, y, conf
    out = []
    for i in range(len(bxs)):
        if float(bconfs[i]) < 0.25:
            continue
        px0, py0, px1, py1 = map(float, bxs[i])
        pw, ph = max(4.0, px1 - px0), max(4.0, py1 - py0)
        kp = kps[i]
        ant_pts = [(float(kp[j, 0]), float(kp[j, 1]), float(kp[j, 2])) for j in (0, 1, 2)]
        ant_conf = max(p[2] for p in ant_pts)
        rear_conf = max(float(kp[j, 2]) for j in (3, 4, 5, 6))
        valid_h = [(float(kp[j, 0]), float(kp[j, 1])) for j in (0, 1, 2, 3, 4) if float(kp[j, 2]) >= 0.20]
        if valid_h:
            xs = [p[0] for p in valid_h]
            ys = [p[1] for p in valid_h]
            hx0 = min(xs) - 0.18 * pw
            hx1 = max(xs) + 0.18 * pw
            hy0 = min(ys) - 0.22 * pw
            hy1 = max(ys) + 0.18 * pw
            hax, hay = sum(xs) / len(xs), sum(ys) / len(ys)
        else:
            hx0, hx1 = px0 - 0.05 * pw, px1 + 0.05 * pw
            hy0, hy1 = py0 - 0.08 * ph, py0 + 0.34 * ph
            hax, hay = 0.5 * (px0 + px1), py0 + 0.12 * ph
        out.append({
            'px0': px0, 'py0': py0, 'px1': px1, 'py1': py1, 'pw': pw, 'ph': ph,
            'hx0': hx0, 'hx1': hx1, 'hy0': hy0, 'hy1': min(hy1, (min([float(kp[j, 1]) for j in (5, 6) if float(kp[j, 2]) >= 0.35]) + 0.04 * ph) + 0.04 * ph) if any(float(kp[j, 2]) >= 0.35 for j in (5, 6)) else hy1,
            'neck_floor_y': (min([float(kp[j, 1]) for j in (5, 6) if float(kp[j, 2]) >= 0.35]) + 0.04 * ph) if any(float(kp[j, 2]) >= 0.35 for j in (5, 6)) else (py0 + 0.28 * ph),
            'hax': hax, 'hay': hay,
            'ant_pts': ant_pts,
            'ant_conf': ant_conf,
            'rear_conf': rear_conf,
            'is_rear': bool(ant_conf < 0.22 and rear_conf >= 0.45),
        })
    return out


def filter_and_fuse_faces(
    yolo_dets,
    yunet_dets,
    pose_recs,
    mode,
    panel_w,
    panel_h,
    person_boxes=None,
    cell_person_box=None,
):
    """Fuse face_yolov8m + YuNet candidates with 3D pose orientation, torso veto, & geometry filters.

    Returns (accepted_boxes [(fx, fy, fw, fh), ...], diag_dict).
    """
    used_y = [False] * len(yunet_dets)
    fused = []
    for yd in yolo_dets:
        fx, fy, fw, fh, yconf = float(yd[0]), float(yd[1]), float(yd[2]), float(yd[3]), float(yd[4])
        fcx, fcy = fx + 0.5 * fw, fy + 0.5 * fh
        best_j = -1
        best_sc = -1.0
        for j, ud in enumerate(yunet_dets):
            if used_y[j]:
                continue
            ux, uy, uw, uh = float(ud[0]), float(ud[1]), float(ud[2]), float(ud[3])
            ucx, ucy = ux + 0.5 * uw, uy + 0.5 * uh
            iou_v = _iou_xywh((fx, fy, fw, fh), (ux, uy, uw, uh))
            dist = math.hypot(fcx - ucx, fcy - ucy)
            if iou_v >= 0.25 or dist < 0.50 * max(fw, uw, fh, uh):
                if float(ud[4]) > best_sc:
                    best_sc = float(ud[4])
                    best_j = j
        if best_j >= 0:
            used_y[best_j] = True
            ud = yunet_dets[best_j]
            uconf, u_up = float(ud[4]), bool(ud[5])
        else:
            uconf, u_up = 0.0, False
        fused.append((fx, fy, fw, fh, yconf, uconf, u_up))

    for j, ud in enumerate(yunet_dets):
        if used_y[j]:
            continue
        fused.append((float(ud[0]), float(ud[1]), float(ud[2]), float(ud[3]), 0.0, float(ud[4]), bool(ud[5])))

    diag = {'rear_vetoed': 0, 'torso_vetoed': 0, 'profile_rescued': 0}
    cands = []
    for (fx, fy, fw, fh, yconf, uconf, u_up) in fused:
        fcx, fcy = fx + 0.5 * fw, fy + 0.5 * fh
        eff_conf = max(yconf, uconf)

        # 3D pose association & anterior keypoint match (computed early for geometry & torso checks)
        matched_pose = None
        best_pd = 1e18
        has_ant_kp_in_box = False
        ex0, ey0, ex1, ey1 = fx - 0.20 * fw, fy - 0.20 * fh, fx + 1.20 * fw, fy + 1.20 * fh
        for pr in pose_recs:
            for (kx, ky, kc) in pr['ant_pts']:
                if kc >= 0.50 and ex0 <= kx <= ex1 and ey0 <= ky <= ey1:
                    has_ant_kp_in_box = True
            if pr['hx0'] <= fcx <= pr['hx1'] and pr['hy0'] <= fcy <= pr['hy1']:
                d = math.hypot(fcx - pr['hax'], fcy - pr['hay'])
                if d < best_pd:
                    best_pd = d
                    matched_pose = pr

        # Spatial plausibility by view type
        if mode == 'seq':
            if fcx < 0 or fcx > panel_w or fcy < 0 or fcy > 0.52 * panel_h:
                continue
            if fw < 4.0 or fh < 4.0 or fw > 0.52 * panel_w or fh > 0.26 * panel_h:
                continue
            if cell_person_box is not None and len(pose_recs) <= 1 and not has_ant_kp_in_box:
                tx, ty, tw, th = cell_person_box
                if fcy > ty + 0.28 * th or fh > 0.30 * max(th, 24.0):
                    diag['torso_vetoed'] += 1
                    continue
        else:
            if fcx < 0 or fcx > panel_w or fcy < 20.0 or fcy > panel_h:
                continue
            if fw < 4.0 or fh < 4.0 or fw > 160.0 or fh > 140.0:
                continue
            head_ok = False
            for (px, py, pw, ph) in (person_boxes or ()):
                zx0, zx1 = px - 0.15 * pw, px + 1.15 * pw
                zy0, zy1 = py - 0.12 * ph, py + 0.28 * ph
                if zx0 <= fcx <= zx1 and zy0 <= fcy <= zy1 and fh <= 0.30 * max(ph, 14.0):
                    head_ok = True
                    break
            if not head_ok and not has_ant_kp_in_box and yconf < 0.58:
                continue

        # Anatomical torso / below-shoulder veto (prevents vest/jacket hallucinations)
        in_any_head_zone = any(
            pr['hx0'] <= fcx <= pr['hx1'] and pr['hy0'] <= fcy <= pr['hy1'] and not pr['is_rear']
            for pr in pose_recs
        )
        in_torso_below_neck = any(
            (pr['px0'] - 0.05 * pr['pw']) <= fcx <= (pr['px1'] + 0.05 * pr['pw'])
            and pr['neck_floor_y'] < fcy <= pr['py1']
            for pr in pose_recs
        )
        if in_torso_below_neck and not in_any_head_zone and not has_ant_kp_in_box and yconf < 0.72:
            diag['torso_vetoed'] += 1
            continue

        is_rear = bool(matched_pose is not None and matched_pose['is_rear'] and not has_ant_kp_in_box)
        if is_rear:
            if eff_conf < 0.65:
                diag['rear_vetoed'] += 1
                continue
            cands.append((fx, fy, fw, fh, eff_conf))
            continue

        # Calibrated acceptance rules (never accept standalone YuNet without verified pose facial landmarks)
        accepted = False
        if yconf >= 0.35:
            accepted = True
        elif yconf >= 0.20 and has_ant_kp_in_box:
            accepted = True
            if yconf < 0.35:
                diag['profile_rescued'] += 1
        elif yconf >= 0.24 and uconf >= 0.30 and u_up:
            accepted = True
        elif uconf >= 0.50 and u_up and has_ant_kp_in_box and matched_pose is not None and not matched_pose['is_rear']:
            accepted = True

        if accepted:
            cands.append((fx, fy, fw, fh, eff_conf))

    # Final NMS across accepted tight face boxes
    cands.sort(key=lambda x: x[4], reverse=True)
    kept = []
    for c in cands:
        if any(_iou_xywh(c, k) > 0.35 for k in kept):
            continue
        kept.append(c)
    return [(k[0], k[1], k[2], k[3]) for k in kept], diag


def detect_yunet_multiscale(det_obj, bgr, scales=(1.0, 2.0)):
    """Run YuNet on bgr across scales -> list of (fx, fy, fw, fh, score, upright_flag)."""
    H, W = bgr.shape[:2]
    if H < 12 or W < 12:
        return []
    raw = []
    for sc in scales:
        if abs(sc - 1.0) < 1e-6:
            inp = bgr
            sw, sh = W, H
        else:
            sw = max(16, int(round(W * sc)))
            sh = max(16, int(round(H * sc)))
            inp = cv2.resize(bgr, (sw, sh), interpolation=cv2.INTER_CUBIC)
        det_obj.setInputSize((sw, sh))
        _, faces = det_obj.detect(inp)
        if faces is not None and len(faces) > 0:
            arr = faces.astype(np.float32).copy()
            if abs(sc - 1.0) >= 1e-6:
                arr[:, :14] /= sc
            raw.extend(arr)
    if not raw:
        return []
    raw.sort(key=lambda d: float(d[14]), reverse=True)
    kept = []
    for d in raw:
        fx, fy, fw, fh = float(d[0]), float(d[1]), float(d[2]), float(d[3])
        if fw < 3.0 or fh < 3.0:
            continue
        if any(_iou_xywh((fx, fy, fw, fh), k[:4]) > 0.35 for k in kept):
            continue
        mean_eye_y = 0.5 * (float(d[5]) + float(d[7]))
        mean_mouth_y = 0.5 * (float(d[11]) + float(d[13]))
        upright = bool(mean_eye_y <= mean_mouth_y)
        kept.append((fx, fy, fw, fh, float(d[14]), upright))
    return kept


class PreciseFaceEnsemble:
    """GPU batched face_yolov8m + yolo11m-pose + thread-local YuNet precise face redactor."""

    def __init__(self, device='cuda'):
        import torch
        from ultralytics import YOLO

        for mp in (DEFAULT_MODEL_PATH, YOLO_FACE_PATH, YOLO_POSE_PATH):
            assert os.path.isfile(mp), f'Missing model weight: {mp}'
        self.device = device if (device == 'cuda' and torch.cuda.is_available()) else 'cpu'
        self.half = self.device == 'cuda'
        self.face_yolo = YOLO(YOLO_FACE_PATH)
        self.pose_yolo = YOLO(YOLO_POSE_PATH)
        self._tls = threading.local()

    def _get_yunet(self):
        if not hasattr(self._tls, 'yn'):
            self._tls.yn = cv2.FaceDetectorYN.create(DEFAULT_MODEL_PATH, '', (320, 320), 0.26, 0.30, 500)
        return self._tls.yn

    def detect_yunet(self, bgr):
        return detect_yunet_multiscale(self._get_yunet(), bgr, scales=(1.0, 2.0))

    def predict_batch(self, imgs_bgr, *, imgsz):
        """Run batched CUDA inference for both face_yolov8m and yolo11m-pose on equal-shape BGR crops."""
        if not imgs_bgr:
            return [], []
        face_res = self.face_yolo.predict(
            imgs_bgr, imgsz=imgsz, conf=0.18, iou=0.45, batch=16 if imgsz <= 320 else 8,
            rect=True, device=self.device, half=self.half, verbose=False,
        )
        pose_res = self.pose_yolo.predict(
            imgs_bgr, imgsz=imgsz, conf=0.25, iou=0.45, batch=16 if imgsz <= 320 else 8,
            rect=True, device=self.device, half=self.half, verbose=False,
        )
        y_list = []
        for r in face_res:
            if r.boxes is None or len(r.boxes) == 0:
                y_list.append([])
            else:
                xyxy = r.boxes.xyxy.cpu().numpy()
                confs = r.boxes.conf.cpu().numpy()
                y_list.append([(float(b[0]), float(b[1]), float(b[2] - b[0]), float(b[3] - b[1]), float(c)) for b, c in zip(xyxy, confs)])
        p_list = [parse_pose_records(r) for r in pose_res]
        return y_list, p_list


def detect_yunet_on_rois(ens, bgr, yolo_dets, pose_recs):
    """Run YuNet only on padded ROIs where YuNet can influence gating (~50x faster than full-image CPU YuNet)."""
    H, W = bgr.shape[:2]
    raw_rects = []
    for yd in yolo_dets:
        yc = float(yd[4])
        if 0.24 <= yc < 0.35:
            raw_rects.append((float(yd[0]), float(yd[1]), float(yd[0]) + float(yd[2]), float(yd[1]) + float(yd[3])))

    strong_yolo = [yd for yd in yolo_dets if float(yd[4]) >= 0.35]
    for pr in pose_recs:
        if pr['is_rear'] or pr['ant_conf'] < 0.50:
            continue
        covered = any(
            float(yd[0]) <= pr['hax'] <= float(yd[0]) + float(yd[2])
            and float(yd[1]) <= pr['hay'] <= float(yd[1]) + float(yd[3])
            for yd in strong_yolo
        )
        if not covered:
            raw_rects.append((pr['hx0'], pr['hy0'], pr['hx1'], pr['hy1']))

    if not raw_rects:
        return []

    padded = []
    for (x0, y0, x1, y1) in raw_rects:
        rx0, ry0 = x0 - 16.0, y0 - 16.0
        rx1, ry1 = x1 + 16.0, y1 + 16.0
        if rx1 - rx0 < 32.0:
            pad_x = 0.5 * (32.0 - (rx1 - rx0))
            rx0 -= pad_x
            rx1 += pad_x
        if ry1 - ry0 < 32.0:
            pad_y = 0.5 * (32.0 - (ry1 - ry0))
            ry0 -= pad_y
            ry1 += pad_y
        ix0 = max(0, int(math.floor(rx0)))
        iy0 = max(0, int(math.floor(ry0)))
        ix1 = min(W, int(math.ceil(rx1)))
        iy1 = min(H, int(math.ceil(ry1)))
        if ix1 - ix0 >= 12 and iy1 - iy0 >= 12:
            padded.append([ix0, iy0, ix1, iy1])

    if not padded:
        return []

    # Merge overlapping padded ROIs
    merged = []
    for r in sorted(padded):
        placed = False
        for m in merged:
            if not (r[2] < m[0] or r[0] > m[2] or r[3] < m[1] or r[1] > m[3]):
                m[0] = min(m[0], r[0])
                m[1] = min(m[1], r[1])
                m[2] = max(m[2], r[2])
                m[3] = max(m[3], r[3])
                placed = True
                break
        if not placed:
            merged.append(r)

    dets = []
    for (rx0, ry0, rx1, ry1) in merged:
        roi = bgr[ry0:ry1, rx0:rx1]
        for (ux, uy, uw, uh, uc, uup) in ens.detect_yunet(roi):
            dets.append((ux + rx0, uy + ry0, uw, uh, uc, uup))

    if len(dets) <= 1:
        return dets
    dets.sort(key=lambda x: x[4], reverse=True)
    kept = []
    for d in dets:
        if any(_iou_xywh(d[:4], k[:4]) > 0.35 for k in kept):
            continue
        kept.append(d)
    return kept


def _load_window_cam_lookups():
    """Load per-(wid, cam) img_w/img_h, boxes by grid_idx, and tr endpoints."""
    meta_by_wc = {}
    tr_by_tid = {}
    boxes_by_frame = {}
    seq_by_tid = {}
    boxes_by_tid_grid = {}

    for wid, _ in SITE_WINDOW_MAP:
        tdir = os.path.join(DATASET_V1_DIR, wid, 'tracklets')
        for fn in os.listdir(tdir):
            if fn.startswith('done_') and fn.endswith('.json'):
                cam = fn[5:-5]
                d = json.load(open(os.path.join(tdir, fn), encoding='utf-8'))
                meta_by_wc[(wid, cam)] = (int(d['img_w']), int(d['img_h']))
            elif fn.startswith('seq_meta_') and fn.endswith('.json'):
                seq_by_tid.update(json.load(open(os.path.join(tdir, fn), encoding='utf-8')))
            elif fn.startswith('tracklets_') and fn.endswith('.csv'):
                cam = fn[10:-4]
                for r in csv.DictReader(open(os.path.join(tdir, fn), encoding='utf-8-sig')):
                    tr_by_tid[r['tracklet_id']] = (int(r['g_start']), int(r['g_end']), cam)
            elif fn.startswith('boxes_') and fn.endswith('.csv'):
                cam = fn[6:-4]
                f_map = {}
                tg_map = {}
                for r in csv.DictReader(open(os.path.join(tdir, fn), encoding='utf-8-sig')):
                    gi = int(r['grid_idx'])
                    tid = int(r['tid'])
                    box = (float(r['x']), float(r['y']), float(r['w']), float(r['h']))
                    f_map.setdefault(gi, []).append(box)
                    tg_map[(tid, gi)] = box
                boxes_by_frame[(wid, cam)] = f_map
                boxes_by_tid_grid[(wid, cam)] = tg_map
    return meta_by_wc, seq_by_tid, tr_by_tid, boxes_by_frame, boxes_by_tid_grid


def export_precise_face_open_viz(max_workers=None):
    """Upgrade D:\\cnt-exp\\data\\site_dataset_v1_open_deid with precise face-only irreversible masking."""
    ensure_5pt_backup()
    t0 = time.time()
    workers = max_workers or min(8, max(2, (os.cpu_count() or 4)))
    meta_by_wc, seq_by_tid, tr_by_tid, boxes_by_frame, boxes_by_tid_grid = _load_window_cam_lookups()
    ens = PreciseFaceEnsemble(device='cuda')

    seq_items = []
    ctx_items = []
    for wid, sc in SITE_WINDOW_MAP:
        for kind in ('seq', 'ctx'):
            src_dir = os.path.join(DATASET_V1_DIR, wid, 'viz', kind)
            dst_dir = os.path.join(OPEN_DEID_DIR, sc, 'viz', kind)
            os.makedirs(dst_dir, exist_ok=True)
            for fn in sorted(os.listdir(src_dir)):
                if not fn.lower().endswith('.jpg'):
                    continue
                tid_str = fn[:-4]
                new_fn = fn.replace(f'{wid}__', f'{sc}__') if fn.startswith(f'{wid}__') else fn
                item = (wid, sc, tid_str, os.path.join(src_dir, fn), os.path.join(dst_dir, new_fn))
                if kind == 'seq':
                    seq_items.append(item)
                else:
                    ctx_items.append(item)

    stats = {
        sc: {
            'ctx': {'images': 0, 'images_with_face_mask': 0, 'face_masks_applied': 0, 'rear_pose_vetoed': 0, 'torso_vetoed': 0, 'side_profile_pose_rescued': 0},
            'seq': {'images': 0, 'images_with_face_mask': 0, 'face_masks_applied': 0, 'rear_pose_vetoed': 0, 'torso_vetoed': 0, 'side_profile_pose_rescued': 0},
        }
        for _, sc in SITE_WINDOW_MAP
    }

    # --- Phase A: Batched GPU processing of seq sprites in chunks of 400 ---
    print(f'Processing {len(seq_items)} seq sprites via GPU face_yolov8m + yolo11m-pose + targeted ROI YuNet...', flush=True)
    for start in range(0, len(seq_items), 400):
        chunk = seq_items[start:start + 400]
        imgs = []
        cell_crops = []
        cell_meta = []  # (img_idx, c_idx, cell_person_box)
        for ii, (wid, sc, tid_str, src_p, _) in enumerate(chunk):
            bgr = cv2.imread(src_p)
            assert bgr is not None, src_p
            imgs.append(bgr)
            H, W = bgr.shape[:2]
            k = max(1, W // CELL_W)
            cam = tid_str.split('__')[1]
            tid_num = int(tid_str.split('__')[2].lstrip('t'))
            img_w, img_h = meta_by_wc.get((wid, cam), (1920, 1080))
            use_g = list((seq_by_tid.get(tid_str) or {}).get('grid_idxs') or [])
            tg_map = boxes_by_tid_grid.get((wid, cam), {})
            for c_idx in range(k):
                x0 = c_idx * CELL_W
                cell = bgr[:, x0:min(W, x0 + CELL_W)]
                if cell.shape[1] != CELL_W or cell.shape[0] != CELL_H:
                    pad_c = np.full((CELL_H, CELL_W, 3), CELL_BG_BGR.astype(np.uint8), dtype=np.uint8)
                    pad_c[:min(CELL_H, cell.shape[0]), :min(CELL_W, cell.shape[1])] = cell[:CELL_H, :CELL_W]
                    cell = pad_c
                cb = None
                if c_idx < len(use_g):
                    bx = tg_map.get((tid_num, int(use_g[c_idx])))
                    if bx is not None:
                        cb = box_to_cell_coords(bx[0], bx[1], bx[2], bx[3], img_w, img_h)
                cell_crops.append(cell)
                cell_meta.append((ii, c_idx, cb))

        y_dets, p_recs = ens.predict_batch(cell_crops, imgsz=320)
        with ThreadPoolExecutor(max_workers=workers) as ex:
            u_dets = list(ex.map(lambda j: detect_yunet_on_rois(ens, cell_crops[j], y_dets[j], p_recs[j]), range(len(cell_crops)), chunksize=64))

        per_img_cells = [[] for _ in range(len(chunk))]
        for idx_c, (ii, c_idx, cb) in enumerate(cell_meta):
            per_img_cells[ii].append((c_idx, cb, y_dets[idx_c], u_dets[idx_c], p_recs[idx_c]))

        for ii, (wid, sc, tid_str, _, dst_p) in enumerate(chunk):
            out = imgs[ii].copy()
            H, W = out.shape[:2]
            n_faces_img = 0
            for (c_idx, cb, yd, ud, pr) in per_img_cells[ii]:
                x_off = c_idx * CELL_W
                cw = min(CELL_W, W - x_off)
                if cw <= 0:
                    continue
                cell = out[:, x_off:x_off + cw]
                acc, diag = filter_and_fuse_faces(yd, ud, pr, 'seq', cw, H, cell_person_box=cb)
                stats[sc]['seq']['rear_pose_vetoed'] += diag['rear_vetoed']
                stats[sc]['seq']['torso_vetoed'] += diag['torso_vetoed']
                stats[sc]['seq']['side_profile_pose_rescued'] += diag['profile_rescued']
                if acc:
                    red_c, n_ap = apply_irreversible_ellipses(cell, acc, seed_str=f'{sc}_{tid_str}_seq_c{c_idx}')
                    out[:, x_off:x_off + cw] = red_c
                    n_faces_img += n_ap
            ok, buf = cv2.imencode('.jpg', out, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
            assert ok, dst_p
            with open(dst_p, 'wb') as f:
                f.write(buf.tobytes())
            d = stats[sc]['seq']
            d['images'] += 1
            if n_faces_img > 0:
                d['images_with_face_mask'] += 1
                d['face_masks_applied'] += n_faces_img
        if (start + len(chunk)) % 1200 == 0 or start + len(chunk) == len(seq_items):
            print(f'  seq {start + len(chunk)}/{len(seq_items)} done ({time.time() - t0:.1f}s)', flush=True)

    # --- Phase B: Batched GPU processing of ctx panels (480x270) in chunks of 300 ---
    print(f'Processing {len(ctx_items)} ctx images via GPU face_yolov8m + yolo11m-pose + targeted ROI YuNet + OSD scrub...', flush=True)
    for start in range(0, len(ctx_items), 300):
        chunk = ctx_items[start:start + 300]
        imgs = []
        panels = []
        panel_meta = []  # (img_idx, side_idx, panel_person_boxes)
        for ii, (wid, sc, tid_str, src_p, _) in enumerate(chunk):
            bgr = cv2.imread(src_p)
            assert bgr is not None, src_p
            imgs.append(bgr)
            H, W = bgr.shape[:2]
            half_w = W // 2
            cam = tid_str.split('__')[1]
            img_w, img_h = meta_by_wc.get((wid, cam), (1920, 1080))
            sx = half_w / max(float(img_w), 1.0)
            sy = H / max(float(img_h), 1.0)
            gs, ge, _ = tr_by_tid.get(tid_str, (-1, -1, cam))
            f_map = boxes_by_frame.get((wid, cam), {})
            for side_idx, gi in enumerate((gs, ge)):
                x_start = 0 if side_idx == 0 else half_w
                pw = half_w if side_idx == 0 else (W - half_w)
                panel = bgr[:, x_start:x_start + pw]
                pbxs = [(bx * sx, by * sy, bw * sx, bh * sy) for (bx, by, bw, bh) in f_map.get(gi, [])]
                panels.append(panel)
                panel_meta.append((ii, side_idx, pbxs))

        y_dets, p_recs = ens.predict_batch(panels, imgsz=512)
        with ThreadPoolExecutor(max_workers=workers) as ex:
            u_dets = list(ex.map(lambda j: detect_yunet_on_rois(ens, panels[j], y_dets[j], p_recs[j]), range(len(panels)), chunksize=32))

        per_img_panels = [[] for _ in range(len(chunk))]
        for idx_p, (ii, side_idx, pbxs) in enumerate(panel_meta):
            per_img_panels[ii].append((side_idx, pbxs, y_dets[idx_p], u_dets[idx_p], p_recs[idx_p]))

        for ii, (wid, sc, tid_str, _, dst_p) in enumerate(chunk):
            out = imgs[ii].copy()
            H, W = out.shape[:2]
            half_w = W // 2
            n_faces_img = 0
            for (side_idx, pbxs, yd, ud, pr) in per_img_panels[ii]:
                x_start = 0 if side_idx == 0 else half_w
                pw = half_w if side_idx == 0 else (W - half_w)
                panel = out[:, x_start:x_start + pw]
                acc, diag = filter_and_fuse_faces(yd, ud, pr, 'ctx', pw, H, person_boxes=pbxs)
                stats[sc]['ctx']['rear_pose_vetoed'] += diag['rear_vetoed']
                stats[sc]['ctx']['torso_vetoed'] += diag['torso_vetoed']
                stats[sc]['ctx']['side_profile_pose_rescued'] += diag['profile_rescued']
                if acc:
                    panel, n_ap = apply_irreversible_ellipses(panel, acc, seed_str=f'{sc}_{tid_str}_ctx_p{side_idx}_f')
                    n_faces_img += n_ap
                # Always preserve OSD calendar date & project-banner scrubbing strips
                osd_strips = [(0.0, 20.0, float(pw), round(0.115 * H)), (0.0, round(0.86 * H), float(pw), float(H))]
                panel, _ = apply_irreversible_mask(panel, osd_strips, seed_str=f'{sc}_{tid_str}_ctx_p{side_idx}_osd')
                out[:, x_start:x_start + pw] = panel
            ok, buf = cv2.imencode('.jpg', out, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
            assert ok, dst_p
            with open(dst_p, 'wb') as f:
                f.write(buf.tobytes())
            d = stats[sc]['ctx']
            d['images'] += 1
            if n_faces_img > 0:
                d['images_with_face_mask'] += 1
                d['face_masks_applied'] += n_faces_img
        if (start + len(chunk)) % 900 == 0 or start + len(chunk) == len(ctx_items):
            print(f'  ctx {start + len(chunk)}/{len(ctx_items)} done ({time.time() - t0:.1f}s)', flush=True)

    elapsed = round(time.time() - t0, 2)
    old_5pt_aud = {}
    old_5pt_p = os.path.join(OPEN_DEID_5PT_BACKUP_DIR, 'deid_audit_summary.json')
    if os.path.isfile(old_5pt_p):
        old_5pt_aud = json.load(open(old_5pt_p, encoding='utf-8'))

    audit = {
        'generated_at': dt.datetime.now().strftime(FMT),
        'upgrade': 'precise_face_ensemble_v4',
        'models': ['face_yolov8m.pt', 'yolo11m-pose.pt', 'face_detection_yunet_2023mar.onnx'],
        'thresholds': {
            'face_yolov8m_solo': 0.35,
            'ensemble_agree_upright': {'yolo_min': 0.24, 'yunet_min': 0.30},
            'yunet_pose_verified': {'yunet_min': 0.50, 'pose_ant_min': 0.50},
            'side_profile_pose_assist': {'yolo_min': 0.20, 'pose_anterior_min': 0.50},
            'rear_pose_veto': {'pose_anterior_lt': 0.22, 'pose_rear_ge': 0.45, 'override_face_conf': 0.65},
            'torso_veto': {'seq_max_rel_y': 0.28, 'ctx_max_rel_y': 0.28, 'yolo_override': 0.72},
        },
        'kernel': 'tight face ellipse (0.46w x 0.46h) + irreversible pixelation (step>=3) + GaussianBlur (sigma>=5.0) + Blake2b +-6 uint8 noise + feathered alpha',
        'ctx_osd_scrubbed_strips': {'top_y_px': '20..0.115*H', 'bottom_y_px': '0.86*H..H'},
        'access_tier': 'Zenodo Restricted Academic Access (non-commercial + non-re-identification covenant)',
        'total_images': len(seq_items) + len(ctx_items),
        'elapsed_s': elapsed,
        'sites': stats,
        'prior_5pt_summary': old_5pt_aud.get('sites'),
    }
    os.makedirs(R1_DIR, exist_ok=True)
    for out_p in (os.path.join(OPEN_DEID_DIR, 'deid_audit_summary.json'), os.path.join(R1_DIR, 'r1_deid_audit.json')):
        with open(out_p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(audit, f, ensure_ascii=False, indent=2)
    print(f'Exported {len(seq_items) + len(ctx_items)} precise-face redacted images in {elapsed}s -> {R1_DIR}\\r1_deid_audit.json', flush=True)
    del ens
    import torch
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    gc.collect()
    return audit


def _imread_retry(path, retries=4):
    """Read an image with GC + backoff retries against transient OpenCV/OS commit memory pressure."""
    for attempt in range(retries):
        try:
            return cv2.imread(path)
        except (cv2.error, MemoryError):
            if attempt == retries - 1:
                raise
            gc.collect()
            time.sleep(0.5 * (attempt + 1))


def compute_reid_shift(batch_size=64):
    """Run CUDA OSNet-AIN identically on raw vs 5pt vs precise_face_v3 crops + Regime S impact audit."""
    import torch
    from site_dataset import stage3_site_study as s3

    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    net = reid.build_model(device=dev)

    meta_by_wc = {}
    seq_by_tid_live = {}
    for wid, _ in SITE_WINDOW_MAP:
        tdir = os.path.join(DATASET_V1_DIR, wid, 'tracklets')
        for fn in os.listdir(tdir):
            if fn.startswith('done_') and fn.endswith('.json'):
                cam = fn[5:-5]
                with open(os.path.join(tdir, fn), encoding='utf-8') as f:
                    d = json.load(f)
                meta_by_wc[(wid, cam)] = (int(d['img_w']), int(d['img_h']))
            elif fn.startswith('seq_meta_') and fn.endswith('.json'):
                with open(os.path.join(tdir, fn), encoding='utf-8') as f:
                    seq_by_tid_live.update(json.load(f))

    wid_to_sc = dict(SITE_WINDOW_MAP)
    site_to_wid = {'suhexi': 'suhexi_20231216', 'jinan_ch': 'jinan_20231031', 'xian': 'xian_20231218'}

    emb_by_variant = {'raw': {}, '5pt': {}, 'precise_face_v3': {}}
    matched_tids = {s: [] for s in s3.SITES_ORDER}

    def _flush_chunk(crops_v, owners):
        if not owners:
            return 0
        n_c = len(owners)
        for vname in ('raw', '5pt', 'precise_face_v3'):
            vecs = reid.embed(net, crops_v[vname], dev, bs=batch_size) if crops_v[vname] else np.zeros((0, 512), dtype=np.float32)
            by_t = {}
            for o, v in zip(owners, vecs):
                by_t.setdefault(o, []).append(v)
            for t_id, lst in by_t.items():
                m = np.mean(np.stack(lst, axis=0), axis=0)
                n = float(np.linalg.norm(m))
                emb_by_variant[vname][t_id] = (m / n).astype(np.float32) if n > 1e-6 else m.astype(np.float32)
            crops_v[vname].clear()
        owners.clear()
        gc.collect()
        return n_c

    for site in s3.SITES_ORDER:
        wid = site_to_wid[site]
        sc = wid_to_sc[wid]
        tdir = os.path.join(DATASET_V1_DIR, wid, 'tracklets')
        s2_dir = os.path.join(tdir, 'stage2_clean_backup')
        crops_v = {'raw': [], '5pt': [], 'precise_face_v3': []}
        owners = []
        total_crops = 0
        chunk_tracks = 0

        for fn in sorted(os.listdir(s2_dir)):
            if not fn.startswith('seq_meta_') or not fn.endswith('.json'):
                continue
            cam = fn[9:-5]
            img_w, img_h = meta_by_wc.get((wid, cam), (1920, 1080))
            with open(os.path.join(s2_dir, fn), encoding='utf-8') as f:
                s2_meta = json.load(f)

            needed_grids = {}
            for tid_str in sorted(s2_meta):
                sm_live = seq_by_tid_live.get(tid_str)
                if sm_live is None:
                    continue
                tid_num = int(tid_str.split('__')[2].lstrip('t'))
                needed_grids[tid_num] = set(int(g) for g in (sm_live.get('grid_idxs') or []))

            tg_map = {}
            boxes_csv = os.path.join(tdir, f'boxes_{cam}.csv')
            if os.path.isfile(boxes_csv) and needed_grids:
                with open(boxes_csv, encoding='utf-8-sig') as bf:
                    for r in csv.DictReader(bf):
                        tid_num = int(r['tid'])
                        gset = needed_grids.get(tid_num)
                        if gset is None:
                            continue
                        gi = int(r['grid_idx'])
                        if gi in gset:
                            tg_map[(tid_num, gi)] = (float(r['x']), float(r['y']), float(r['w']), float(r['h']))

            for tid_str in sorted(s2_meta):
                sm_live = seq_by_tid_live.get(tid_str)
                if sm_live is None:
                    continue
                use_g = list(sm_live.get('grid_idxs') or [])

                raw_p = os.path.join(DATASET_V1_DIR, wid, 'viz', 'seq', f'{tid_str}.jpg')
                p5_p = os.path.join(OPEN_DEID_5PT_BACKUP_DIR, sc, 'viz', 'seq', f'{tid_str.replace(wid + "__", sc + "__")}.jpg')
                pf_p = os.path.join(OPEN_DEID_DIR, sc, 'viz', 'seq', f'{tid_str.replace(wid + "__", sc + "__")}.jpg')
                im_raw = _imread_retry(raw_p)
                im_5pt = _imread_retry(p5_p)
                im_pf = _imread_retry(pf_p)
                if im_raw is None or im_5pt is None or im_pf is None:
                    continue
                k = im_raw.shape[1] // CELL_W
                tid_num = int(tid_str.split('__')[2].lstrip('t'))
                any_cell = False
                for c_idx in range(min(k, len(use_g))):
                    x0 = c_idx * CELL_W
                    bx = tg_map.get((tid_num, int(use_g[c_idx])))
                    if bx is None:
                        continue
                    tx, ty, tw, th = box_to_cell_coords(bx[0], bx[1], bx[2], bx[3], img_w, img_h)
                    cr_r = reid.crop(im_raw[:, x0:x0 + CELL_W], tx, ty, tw, th)
                    cr_5 = reid.crop(im_5pt[:, x0:x0 + CELL_W], tx, ty, tw, th)
                    cr_f = reid.crop(im_pf[:, x0:x0 + CELL_W], tx, ty, tw, th)
                    if cr_r is not None and cr_5 is not None and cr_f is not None:
                        crops_v['raw'].append(cr_r)
                        crops_v['5pt'].append(cr_5)
                        crops_v['precise_face_v3'].append(cr_f)
                        owners.append(tid_str)
                        any_cell = True
                if any_cell:
                    matched_tids[site].append(tid_str)
                    chunk_tracks += 1
                if chunk_tracks >= 64:
                    total_crops += _flush_chunk(crops_v, owners)
                    chunk_tracks = 0

            del tg_map
            total_crops += _flush_chunk(crops_v, owners)
            chunk_tracks = 0
            gc.collect()

        total_crops += _flush_chunk(crops_v, owners)
        print(f'  [{site}] embedded {len(matched_tids[site])} tracklets ({total_crops} crops) across raw/5pt/precise_face_v3', flush=True)

    m4, m3s = s3.load_configs()
    neg_mtmmc = s3.load_mtmmc_tune_neg_cosines()
    emp_by_site = {
        s: json.load(open(os.path.join(REPORTS_V1_DIR, f'camera_adjacency_empirical_{s}.json'), encoding='utf-8'))
        for s in s3.SITES_ORDER
    }
    blind_key = json.load(open(os.path.join(REPORTS_V1_DIR, 'stage3_disagreement_blind_key_v1.json'), encoding='utf-8'))
    ver_s3 = json.load(open(os.path.join(ROOT, 'data', 'site_dataset_v1', 'verified_stage3_disagreements.json'), encoding='utf-8'))
    s3_map = {r['disagree_id']: (r['site'], tuple(r['canonical_pair'])) for r in blind_key['records']}
    s3_ver = {p['disagree_id']: p['verdict'].strip().lower() for p in ver_s3['pairs']}

    rows = []
    for site in s3.SITES_ORDER:
        tids_s = sorted(matched_tids[site])
        Er = np.vstack([emb_by_variant['raw'][t] for t in tids_s])
        E5 = np.vstack([emb_by_variant['5pt'][t] for t in tids_s])
        Ep = np.vstack([emb_by_variant['precise_face_v3'][t] for t in tids_s])
        c_r5 = np.sum(Er * E5, axis=1)
        c_rp = np.sum(Er * Ep, axis=1)

        tr_df, _, meta = s3.load_site_unlabeled(
            site, tracklet_subdir='stage2_clean_backup', feat_subdir='stage2_clean_backup', strict_expected_counts=True
        )
        bk_vp = os.path.join(DATASET_V1_DIR, f'verified_transitions_{site}.stage2_backup.json')
        vdata = json.load(open(bk_vp, encoding='utf-8'))
        vmap = {
            tuple(sorted((p['tracklet_a'], p['tracklet_b']))): p['verdict'].strip().lower()
            for p in vdata['pairs'] if (p.get('verdict') or '').strip().lower() in ('same', 'diff', 'unsure')
        }
        for did, (dsite, cpair) in s3_map.items():
            if dsite == site and s3_ver.get(did) in ('same', 'diff', 'unsure'):
                vmap[cpair] = s3_ver[did]

        arm_links_raw = None
        for vname, E_mat in (('raw_crop', Er), ('5pt_yunet', E5), ('precise_face_v3', Ep)):
            feat_df = pd.DataFrame(E_mat, index=tids_s)
            tr_sub = tr_df[tr_df['tracklet_id'].isin(set(tids_s))].reset_index(drop=True)
            neg_s = s3.same_cam_neg_cosines(tr_sub, feat_df, overlap_s=2.0)
            regs = s3.build_site_regime_configs(m4, m3s, neg_mtmmc, neg_s, meta['duration_min'])
            tb = s3.infer_topologies(tr_sub, feat_df, meta['cameras'], regs['S'], fps=s3.SITE_FPS)
            arms = s3.associate_arms(tr_sub, feat_df, meta['cameras'], tb['gms'], tb, regs['S'], fps=s3.SITE_FPS, arms_subset=set(s3.TRIAD_ARMS))
            topo_em = s3.score_topology_vs_empirical('em_full', tb['topos']['em_full'], emp_by_site[site], meta['cameras'])
            if vname == 'raw_crop':
                arm_links_raw = {a: set(arms[a]['links']) for a in s3.TRIAD_ARMS}
            for arm in s3.TRIAD_ARMS:
                links_cur = set(arms[arm]['links'])
                links_r = arm_links_raw[arm]
                jacc = len(links_cur & links_r) / max(1, len(links_cur | links_r)) if (links_cur or links_r) else 1.0
                same_k = sum(1 for k in links_cur if vmap.get(k) == 'same')
                diff_k = sum(1 for k in links_cur if vmap.get(k) == 'diff')
                rows.append({
                    'site': site, 'variant': vname, 'arm': arm,
                    'n_tracks': len(tids_s),
                    'self_cos_mean_vs_raw': 1.0 if vname == 'raw_crop' else float(np.mean(c_r5 if vname == '5pt_yunet' else c_rp)),
                    'self_cos_p05_vs_raw': 1.0 if vname == 'raw_crop' else float(np.quantile(c_r5 if vname == '5pt_yunet' else c_rp, 0.05)),
                    'self_cos_p50_vs_raw': 1.0 if vname == 'raw_crop' else float(np.median(c_r5 if vname == '5pt_yunet' else c_rp)),
                    'neg_p98': float(np.quantile(neg_s, 0.98)) if len(neg_s) else np.nan,
                    'neg_p99': float(np.quantile(neg_s, 0.99)) if len(neg_s) else np.nan,
                    'tau_site_085': regs['S']['calibration_diag']['tau_site_085'],
                    'em_full_topo_undir_f1': topo_em['undir_f1'],
                    'em_full_topo_spec': topo_em['specificity'],
                    'n_pred_handoff_links': len(links_cur),
                    'jaccard_vs_raw_crop': float(jacc),
                    'known_same_tp': same_k,
                    'known_diff_fp': diff_k,
                })

    df = pd.DataFrame(rows)
    os.makedirs(R1_DIR, exist_ok=True)
    out_csv = os.path.join(R1_DIR, 'r1_deid_reid_shift.csv')
    df.to_csv(out_csv, index=False)
    print(f'wrote {out_csv} ({len(df)} rows)', flush=True)
    return df


def selftest():
    # 1. Tight face-only ellipse containment & zero outer spillover
    rng = np.random.default_rng(7)
    im = rng.integers(0, 255, size=(CELL_H, CELL_W, 3), dtype=np.uint8)
    fb = (36.0, 28.0, 40.0, 40.0)  # clamp box: [37.6..74.4] x [30.4..67.2]
    out, n_m = apply_irreversible_ellipses(im, [fb], seed_str='test_face')
    assert n_m == 1 and out.shape == im.shape
    assert np.mean(np.abs(out[40:60, 46:66].astype(float) - im[40:60, 46:66].astype(float))) > 15.0
    # Strict zero leakage outside tight clamped face rect (including top helmet region y < 31 & corners!)
    assert np.array_equal(out[:31, :], im[:31, :])
    assert np.array_equal(out[68:, :], im[68:, :])
    assert np.array_equal(out[:, :37], im[:, :37])
    assert np.array_equal(out[:, 75:], im[:, 75:])
    # Corners of tight box remain unmasked due to elliptical boundary
    assert np.array_equal(out[31:33, 38:40], im[31:33, 38:40])

    # 2. Rear-view pose veto test: weak false alarms (< 0.65) suppressed when pose shows rear-facing person
    rear_pose = [{
        'px0': 24.0, 'py0': 20.0, 'px1': 88.0, 'py1': 210.0, 'pw': 64.0, 'ph': 190.0, 'neck_floor_y': 68.0,
        'hx0': 30.0, 'hx1': 82.0, 'hy0': 10.0, 'hy1': 72.0,
        'hax': 56.0, 'hay': 42.0,
        'ant_pts': [(50.0, 40.0, 0.05), (48.0, 36.0, 0.08), (58.0, 36.0, 0.10)],
        'ant_conf': 0.10, 'rear_conf': 0.85, 'is_rear': True,
    }]
    acc_r, diag_r = filter_and_fuse_faces(
        [(40.0, 24.0, 32.0, 32.0, 0.45)], [(40.0, 24.0, 32.0, 32.0, 0.50, True)],
        rear_pose, 'seq', CELL_W, CELL_H,
    )
    assert acc_r == [] and diag_r['rear_vetoed'] == 1

    # 3. Torso / vest YuNet hallucination veto test (oversized deid_0002 & compact vest deid_0042 geometry)
    torso_pose = [{
        'px0': 20.3, 'py0': 27.8, 'px1': 90.5, 'py1': 197.6, 'pw': 70.2, 'ph': 169.8, 'neck_floor_y': 60.0,
        'hx0': 42.9, 'hx1': 88.2, 'hy0': 24.8, 'hy1': 58.8,
        'hax': 64.7, 'hay': 42.3,
        'ant_pts': [(63.9, 45.4, 0.80), (67.8, 41.7, 0.78), (60.7, 41.6, 0.62)],
        'ant_conf': 0.80, 'rear_conf': 0.99, 'is_rear': False,
    }]
    acc_t0, _ = filter_and_fuse_faces(
        [], [(31.6, 73.5, 52.3, 66.0, 0.46, True)],
        torso_pose, 'seq', CELL_W, CELL_H, cell_person_box=(20.3, 27.8, 70.2, 169.8),
    )
    assert acc_t0 == []
    acc_t1, diag_t1 = filter_and_fuse_faces(
        [], [(37.6, 68.8, 24.5, 26.8, 0.66, True)],
        torso_pose, 'seq', CELL_W, CELL_H, cell_person_box=(20.3, 27.8, 70.2, 169.8),
    )
    assert acc_t1 == [] and diag_t1['torso_vetoed'] >= 1

    # 4. Side-profile assist test: yolo 0.25 + pose anterior kp >= 0.50 accepted
    front_pose = [{
        'px0': 24.0, 'py0': 20.0, 'px1': 88.0, 'py1': 210.0, 'pw': 64.0, 'ph': 190.0, 'neck_floor_y': 68.0,
        'hx0': 30.0, 'hx1': 82.0, 'hy0': 10.0, 'hy1': 72.0,
        'hax': 56.0, 'hay': 42.0,
        'ant_pts': [(52.0, 38.0, 0.72), (50.0, 34.0, 0.65), (56.0, 34.0, 0.12)],
        'ant_conf': 0.72, 'rear_conf': 0.70, 'is_rear': False,
    }]
    acc_p, diag_p = filter_and_fuse_faces([(40.0, 24.0, 26.0, 28.0, 0.25)], [], front_pose, 'seq', CELL_W, CELL_H)
    assert len(acc_p) == 1 and diag_p['profile_rescued'] == 1

    # 4. Real GPU/YuNet ensemble smoke test on blank frame (0 masks)
    ens = PreciseFaceEnsemble(device='cuda')
    blank = np.zeros((CELL_H, CELL_W, 3), dtype=np.uint8)
    assert ens.detect_yunet(blank) == []
    yl, pr = ens.predict_batch([blank], imgsz=320)
    acc0, _ = filter_and_fuse_faces(yl[0], [], pr[0], 'seq', CELL_W, CELL_H)
    assert acc0 == []
    print('selftest ok')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--export-open-viz', action='store_true')
    ap.add_argument('--compute-reid-shift', action='store_true')
    ap.add_argument('--workers', type=int, default=None)
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return
    if args.export_open_viz:
        export_precise_face_open_viz(max_workers=args.workers)
    if args.compute_reid_shift:
        compute_reid_shift()
    if not (args.export_open_viz or args.compute_reid_shift):
        ap.print_help()


if __name__ == '__main__':
    main()
