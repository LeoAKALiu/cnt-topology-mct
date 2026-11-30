r"""Landmark-based core-facial-organ de-identification using OpenCV YuNet.

Preserves hard hats, hair/head silhouette, clothing, posture, and scene context
by masking strictly the 5-landmark core organ ellipse (eyes, nose tip, mouth corners)
clamped inside [x + 0.06w, x + 0.94w] x [y + 0.12h, y + 0.90h].

Usage:
  python -P D:\cnt-exp\scripts\site_dataset\deidentify_faces.py --selftest
  python -P D:\cnt-exp\scripts\site_dataset\deidentify_faces.py --export-open-viz
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import threading
import time
from dataclasses import dataclass

import cv2
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_SCRIPTS_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(_SCRIPTS_DIR)

DEFAULT_MODEL_PATH = os.path.join(_REPO_ROOT, 'data', 'models', 'face_detection_yunet_2023mar.onnx')
DATA_SITE_DIR = os.path.join(_REPO_ROOT, 'data', 'site_dataset_v1')
OPEN_DEID_DIR = os.path.join(_REPO_ROOT, 'data', 'site_dataset_v1_open_deid')

SITE_WINDOW_MAP = [
    ('suhexi_20231216', 'site-SH'),
    ('jinan_20231031', 'site-JN'),
    ('xian_20231218', 'site-XA'),
]


@dataclass(frozen=True)
class FaceOrganMask:
    x: float
    y: float
    w: float
    h: float
    cx: float
    cy: float
    rx: float
    ry: float
    score: float


def compute_organ_ellipse(det: np.ndarray, img_w: int, img_h: int) -> FaceOrganMask | None:
    """Compute core facial organ ellipse (eyes, nose, mouth) from a 15-col YuNet detection."""
    x, y, w, h = float(det[0]), float(det[1]), float(det[2]), float(det[3])
    score = float(det[14])
    if w < 4.0 or h < 4.0:
        return None

    x_lo = max(0.0, x + 0.06 * w)
    x_hi = min(float(img_w), x + 0.94 * w)
    y_lo = max(0.0, y + 0.12 * h)
    y_hi = min(float(img_h), y + 0.90 * h)
    if x_hi - x_lo < 2.0 or y_hi - y_lo < 2.0:
        return None

    pts = [(float(det[i]), float(det[i + 1])) for i in (4, 6, 8, 10, 12)]
    valid_pts = [
        (px, py)
        for px, py in pts
        if (x - 0.10 * w <= px <= x + 1.10 * w) and (y - 0.10 * h <= py <= y + 1.10 * h)
    ]

    if len(valid_pts) >= 2:
        xs = [p[0] for p in valid_pts]
        ys = [p[1] for p in valid_pts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        cx = 0.5 * (min_x + max_x)
        cy = 0.5 * (min_y + max_y)
        rx = max(0.5 * (max_x - min_x) + 0.16 * w, 0.22 * w)
        ry = max(0.5 * (max_y - min_y) + 0.14 * h, 0.22 * h)
    else:
        cx = x + 0.50 * w
        cy = y + 0.51 * h
        rx = 0.30 * w
        ry = 0.28 * h

    # Strictly clamp organ region inside [x+0.06w, x+0.94w] x [y+0.12h, y+0.90h]
    ex0 = max(x_lo, cx - rx)
    ex1 = min(x_hi, cx + rx)
    ey0 = max(y_lo, cy - ry)
    ey1 = min(y_hi, cy + ry)
    if ex1 - ex0 < 2.0 or ey1 - ey0 < 2.0:
        return None

    return FaceOrganMask(
        x=x,
        y=y,
        w=w,
        h=h,
        cx=0.5 * (ex0 + ex1),
        cy=0.5 * (ey0 + ey1),
        rx=0.5 * (ex1 - ex0),
        ry=0.5 * (ey1 - ey0),
        score=score,
    )


def _iou(a: np.ndarray, b: np.ndarray) -> float:
    ax0, ay0, aw, ah = float(a[0]), float(a[1]), float(a[2]), float(a[3])
    bx0, by0, bw, bh = float(b[0]), float(b[1]), float(b[2]), float(b[3])
    ax1, ay1 = ax0 + aw, ay0 + ah
    bx1, by1 = bx0 + bw, by0 + bh
    ix0, iy0 = max(ax0, bx0), max(ay0, by0)
    ix1, iy1 = min(ax1, bx1), min(ay1, by1)
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    union = max(1e-6, aw * ah + bw * bh - inter)
    return inter / union


class CoreFaceRedactor:
    """Thread-local YuNet detector applying feathered pixelation + Gaussian blur on core organs."""

    def __init__(
        self,
        model_path: str = DEFAULT_MODEL_PATH,
        score_threshold: float = 0.32,
        nms_threshold: float = 0.30,
        scales: tuple[float, ...] = (1.0, 2.5),
    ) -> None:
        if not os.path.exists(model_path):
            raise FileNotFoundError(f'YuNet model weights missing: {model_path}')
        self.model_path = model_path
        self.score_threshold = float(score_threshold)
        self.nms_threshold = float(nms_threshold)
        self.scales = tuple(float(s) for s in scales)
        self._detector = cv2.FaceDetectorYN.create(
            self.model_path,
            '',
            (320, 240),
            self.score_threshold,
            self.nms_threshold,
            500,
        )

    def detect_multiscale(self, bgr: np.ndarray) -> list[np.ndarray]:
        """Run YuNet across 1.0x and upscaled resolutions, merging via IoU / center-distance NMS."""
        h, w = bgr.shape[:2]
        if h < 12 or w < 12:
            return []

        raw_dets: list[np.ndarray] = []
        for sc in self.scales:
            if abs(sc - 1.0) < 1e-6:
                inp = bgr
                sw, sh = w, h
            else:
                sw = max(16, int(round(w * sc)))
                sh = max(16, int(round(h * sc)))
                inp = cv2.resize(bgr, (sw, sh), interpolation=cv2.INTER_CUBIC)
            self._detector.setInputSize((sw, sh))
            _, faces = self._detector.detect(inp)
            if faces is not None and len(faces) > 0:
                scaled = faces.astype(np.float32).copy()
                if abs(sc - 1.0) >= 1e-6:
                    scaled[:, :14] /= sc
                raw_dets.extend(scaled)

        if not raw_dets:
            return []

        raw_dets.sort(key=lambda d: float(d[14]), reverse=True)
        kept: list[np.ndarray] = []
        for d in raw_dets:
            cx_d = float(d[0] + 0.5 * d[2])
            cy_d = float(d[1] + 0.5 * d[3])
            w_d = float(d[2])
            dup = False
            for k in kept:
                if _iou(d, k) > 0.35:
                    dup = True
                    break
                cx_k = float(k[0] + 0.5 * k[2])
                cy_k = float(k[1] + 0.5 * k[3])
                if math.hypot(cx_d - cx_k, cy_d - cy_k) < 0.35 * min(w_d, float(k[2])):
                    dup = True
                    break
            if not dup:
                kept.append(d)
        return kept

    def redact_region(
        self,
        bgr: np.ndarray,
        *,
        tile_width: int | None = None,
    ) -> tuple[np.ndarray, int]:
        """Detect faces in bgr and redact only core facial-organ ellipses.

        When tile_width is given (e.g., 480 for ctx halves or 112 for seq cells),
        each ellipse is strictly confined within the tile containing its center.
        """
        h, w = bgr.shape[:2]
        dets = self.detect_multiscale(bgr)
        if not dets:
            return bgr.copy(), 0

        out = bgr.copy()
        n_masked = 0
        for d in dets:
            organ = compute_organ_ellipse(d, w, h)
            if organ is None:
                continue

            tx_lo, tx_hi = 0, w
            if tile_width is not None and tile_width > 0:
                t_idx = min(max(0, int(organ.cx // tile_width)), max(0, (w - 1) // tile_width))
                tx_lo = t_idx * tile_width
                tx_hi = min(w, (t_idx + 1) * tile_width)

            pad = 4
            rx_i = max(2, int(round(organ.rx)))
            ry_i = max(2, int(round(organ.ry)))
            cx_i = int(round(organ.cx))
            cy_i = int(round(organ.cy))

            bx0 = max(tx_lo, cx_i - rx_i - pad)
            bx1 = min(tx_hi, cx_i + rx_i + pad + 1)
            by0 = max(0, cy_i - ry_i - pad)
            by1 = min(h, cy_i + ry_i + pad + 1)
            if bx1 - bx0 < 3 or by1 - by0 < 3:
                continue

            roi = out[by0:by1, bx0:bx1]
            rh, rw = roi.shape[:2]

            # Strong pixelation + odd-kernel Gaussian blur inside ROI
            pix_step = max(3, int(round(min(organ.rx, organ.ry) * 0.45)))
            pw = max(1, rw // pix_step)
            ph = max(1, rh // pix_step)
            small = cv2.resize(roi, (pw, ph), interpolation=cv2.INTER_AREA)
            pix = cv2.resize(small, (rw, rh), interpolation=cv2.INTER_NEAREST)
            ksize = max(5, (int(round(min(rw, rh) * 0.45)) | 1))
            blurred = cv2.GaussianBlur(pix, (ksize, ksize), 0)

            mask = np.zeros((rh, rw), dtype=np.float32)
            lcx = cx_i - bx0
            lcy = cy_i - by0
            max_lx = min(rx_i, max(1, lcx), max(1, rw - 1 - lcx))
            max_ly = min(ry_i, max(1, lcy), max(1, rh - 1 - lcy))
            cv2.ellipse(mask, (lcx, lcy), (max_lx, max_ly), 0.0, 0.0, 360.0, 1.0, thickness=-1)
            fk = max(3, (int(round(min(max_lx, max_ly) * 0.4)) | 1))
            fk = min(fk, 9)
            mask = cv2.GaussianBlur(mask, (fk, fk), 0)[..., None]

            blended = (mask * blurred.astype(np.float32) + (1.0 - mask) * roi.astype(np.float32)).round()
            out[by0:by1, bx0:bx1] = np.clip(blended, 0, 255).astype(np.uint8)
            n_masked += 1

        return out, n_masked

    def redact_ctx_image(self, bgr: np.ndarray, *, crop_banner: bool = False) -> tuple[np.ndarray, int]:
        """Redact faces inside a 960x270 ctx image (excluding top 20 px text banner)."""
        h, w = bgr.shape[:2]
        banner_h = 20 if h > 20 else 0
        body = bgr[banner_h:, :]
        tile_w = w // 2 if w >= 800 else None
        red_body, n_masked = self.redact_region(body, tile_width=tile_w)
        if crop_banner:
            return red_body, n_masked
        out = bgr.copy()
        out[banner_h:, :] = red_body
        return out, n_masked

    def redact_seq_image(self, bgr: np.ndarray, *, cell_w: int = 112) -> tuple[np.ndarray, int]:
        """Redact faces across a horizontal 112x224 * k tracklet sprite."""
        return self.redact_region(bgr, tile_width=cell_w)


def _selftest() -> None:
    redactor = CoreFaceRedactor()
    # 1. Synthetic test for compute_organ_ellipse strict clamping & hard-hat protection
    det = np.array(
        [
            40.0, 30.0, 60.0, 80.0,  # x, y, w=60, h=80 -> y in [30..110], clamp y in [39.6..102.0]
            58.0, 56.0, 82.0, 56.0,  # right eye, left eye
            70.0, 70.0,              # nose tip
            60.0, 88.0, 80.0, 88.0,  # mouth corners
            0.95,
        ],
        dtype=np.float32,
    )
    organ = compute_organ_ellipse(det, img_w=200, img_h=200)
    assert organ is not None
    assert organ.cx - organ.rx >= 40.0 + 0.06 * 60.0 - 1e-5
    assert organ.cx + organ.rx <= 40.0 + 0.94 * 60.0 + 1e-5
    assert organ.cy - organ.ry >= 30.0 + 0.12 * 80.0 - 1e-5
    assert organ.cy + organ.ry <= 30.0 + 0.90 * 80.0 + 1e-5

    # 2. Blank noise test (0 faces -> lossless passthrough)
    rng = np.random.default_rng(0)
    blank = rng.integers(0, 255, size=(224, 336, 3), dtype=np.uint8)
    res, n = redactor.redact_seq_image(blank)
    assert n == 0 and np.array_equal(res, blank)
    print(f'deidentify_faces --selftest passed (organ={organ}, blank_masks={n})')


def export_open_dataset_viz(max_workers: int | None = None) -> dict:
    """De-identify all active 3-site viz/ctx and viz/seq images under site-SH/site-JN/site-XA."""
    t0 = time.time()
    workers = max_workers or min(8, max(2, (os.cpu_count() or 4)))
    tls = threading.local()

    def get_redactor() -> CoreFaceRedactor:
        if not hasattr(tls, 'redactor'):
            tls.redactor = CoreFaceRedactor()
        return tls.redactor

    tasks: list[tuple[str, str, str, str, str]] = []
    for wid, site_code in SITE_WINDOW_MAP:
        for kind in ('ctx', 'seq'):
            src_dir = os.path.join(DATA_SITE_DIR, wid, 'viz', kind)
            dst_dir = os.path.join(OPEN_DEID_DIR, site_code, 'viz', kind)
            os.makedirs(dst_dir, exist_ok=True)
            for fn in sorted(os.listdir(src_dir)):
                if not fn.lower().endswith('.jpg'):
                    continue
                new_fn = fn.replace(f'{wid}__', f'{site_code}__') if fn.startswith(f'{wid}__') else fn
                tasks.append((site_code, kind, os.path.join(src_dir, fn), os.path.join(dst_dir, new_fn), fn))

    def process_one(item: tuple[str, str, str, str, str]) -> tuple[str, str, int]:
        site_code, kind, src_p, dst_p, _ = item
        bgr = cv2.imread(src_p)
        if bgr is None:
            raise RuntimeError(f'Failed to read image: {src_p}')
        red = get_redactor()
        if kind == 'ctx':
            out_img, n_m = red.redact_ctx_image(bgr, crop_banner=False)
        else:
            out_img, n_m = red.redact_seq_image(bgr, cell_w=112)
        ok, buf = cv2.imencode('.jpg', out_img, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
        if not ok:
            raise RuntimeError(f'Failed to encode image: {dst_p}')
        with open(dst_p, 'wb') as f:
            f.write(buf.tobytes())
        return site_code, kind, n_m

    stats: dict[str, dict[str, dict[str, int]]] = {
        sc: {
            'ctx': {'images': 0, 'images_with_face': 0, 'masks_applied': 0},
            'seq': {'images': 0, 'images_with_face': 0, 'masks_applied': 0},
        }
        for _, sc in SITE_WINDOW_MAP
    }

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for site_code, kind, n_m in ex.map(process_one, tasks, chunksize=32):
            d = stats[site_code][kind]
            d['images'] += 1
            if n_m > 0:
                d['images_with_face'] += 1
                d['masks_applied'] += n_m

    elapsed = round(time.time() - t0, 2)
    summary = {
        'model': 'face_detection_yunet_2023mar.onnx',
        'score_threshold': 0.32,
        'nms_threshold': 0.30,
        'scales': [1.0, 2.5],
        'organ_clamp_relative_to_box': {'x': [0.06, 0.94], 'y': [0.12, 0.90]},
        'total_images': len(tasks),
        'elapsed_s': elapsed,
        'sites': stats,
    }
    os.makedirs(OPEN_DEID_DIR, exist_ok=True)
    audit_path = os.path.join(OPEN_DEID_DIR, 'deid_audit_summary.json')
    with open(audit_path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(summary, f, indent=2)
    print(f'Exported {len(tasks)} de-identified images to {OPEN_DEID_DIR} in {elapsed}s -> {audit_path}')
    print(json.dumps(stats, indent=2))
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description='Core-facial-organ YuNet de-identification tool')
    ap.add_argument('--selftest', action='store_true', help='Run unit self-test without touching dataset images')
    ap.add_argument('--export-open-viz', action='store_true', help='Batch de-identify site-SH/site-JN/site-XA viz images')
    ap.add_argument('--workers', type=int, default=None, help='Worker threads for batch export')
    args = ap.parse_args()

    if args.selftest:
        _selftest()
    if args.export_open_viz:
        export_open_dataset_viz(max_workers=args.workers)
    if not args.selftest and not args.export_open_viz:
        ap.print_help()


if __name__ == '__main__':
    main()
