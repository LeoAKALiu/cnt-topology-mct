r"""Step 2: Sequential per-frame PTS extraction, robust OSD segmentation/deduplication, and 5.0 FPS grid alignment.

Usage:
  PYTHONPATH=src python -P scripts/site_dataset/clock_and_grid.py --selftest
  PYTHONPATH=src python -P scripts/site_dataset/clock_and_grid.py [--workers 6] [--only window_id:cam] [--force]

NAS (F:\...) is strictly read-only. Never opens or displays video frames to external services or agent turns.
"""
import bisect
import concurrent.futures
import csv
import datetime as dt
import json
import math
import os
import re
import sys

import numpy as np

from site_dataset import (
    DATASET_V1_DIR,
    FMT,
    GRID_DT_S,
    GRID_TOL_S,
    REPORTS_V1_DIR,
    WINDOWS,
)

WIN_META = {w['window_id']: w for w in WINDOWS}

# Pre-compiled patterns for parse_hms_robust(text, valid_hours), ordered by specificity & digit-count geometry:
#   - RE_SEP_STRICT: two real separators (6 digits total, with or without trailing noise digits)
#   - RE_GLYPH_SEP: two separators where colons may be misread as glyphs [时1230日可Ilt] (e.g. '08：04126' has 5 digits after ':')
#   - RE_ONE_SEP_A/B: exactly one missing separator (exact 4 digits after/before separator, guarded by (?!\d))
#   - RE_HALF_GLYPH: first colon dropped and second kept or glyph-corrupted (e.g. '0805334', '0800：021')
RE_SEP_STRICT = re.compile(r'(\d{1,2})\s*[:：.\-—]+\s*(\d{2})\s*[:：.\-—]+\s*(\d{2})')
SEP_G = r'(?:\s*[:：.\-—时lIt]\s*|\s*[1230日可]\s*)'
RE_GLYPH_SEP = re.compile(rf'(\d{{2}}){SEP_G}(\d{{2}}){SEP_G}(\d{{2}})')
RE_ONE_SEP_A = re.compile(r'(\d{1,2})\s*[:：.\-—]+\s*(\d{2})(\d{2})(?!\d)')
RE_ONE_SEP_B = re.compile(r'(\d{2})(\d{2})\s*[:：.\-—]+\s*(\d{2})(?!\d)')
RE_HALF_GLYPH = re.compile(rf'(\d{{2}})(\d{{2}}){SEP_G}(\d{{2}})')
RE_BARE_6 = re.compile(r'(?<!\d)(\d{2})(\d{2})(\d{2})(?!\d)')

_WORKER_OCR = None

DIGIT_FLIP_DELTAS = {10, 20, 30, 40, 50, 60, 120, 180, 240, 300, 360, 420, 480, 540, 600, 1200, 1800, 3600}


def _init_worker():
    global _WORKER_OCR
    os.environ['OMP_NUM_THREADS'] = '1'
    os.environ['MKL_NUM_THREADS'] = '1'
    os.environ['OPENBLAS_NUM_THREADS'] = '1'
    import tempfile
    import yaml
    import cv2
    import rapidocr_onnxruntime
    from rapidocr_onnxruntime import RapidOCR

    cv2.setNumThreads(1)
    cfg_p = os.path.join(os.path.dirname(rapidocr_onnxruntime.__file__), 'config.yaml')
    cfg = yaml.safe_load(open(cfg_p, encoding='utf-8'))
    for sec in ('Global', 'Det', 'Cls', 'Rec'):
        if sec in cfg:
            cfg[sec]['intra_op_num_threads'] = 1
            cfg[sec]['inter_op_num_threads'] = 1
    fd, tmp_cfg = tempfile.mkstemp(suffix='.yaml')
    os.close(fd)
    try:
        with open(tmp_cfg, 'w', encoding='utf-8') as f:
            yaml.safe_dump(cfg, f)
        _WORKER_OCR = RapidOCR(config_path=tmp_cfg)
    finally:
        if os.path.isfile(tmp_cfg):
            os.remove(tmp_cfg)


def _valid_hms(h, m, s, valid_hours):
    return (0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60 and (valid_hours is None or h in valid_hours))


def _strip_date_prefix(text):
    """Strip leading YYYY年MM月DD日 / YYYY-MM-DD date header if present so MM/DD digits are never matched as HH:MM."""
    t = text or ''
    m = re.match(r'^.*?(?:20\d{2}\s*[年:：.\-日]?\s*\d{0,2}\s*[月:：.\-日]?\s*\d{0,2}\s*[日]?(?:\s*星期[^\d]*|\s*[|]\s*))', t)
    if m and len(t) - m.end() >= 5:
        return t[m.end():]
    m2 = re.match(r'^20\d{2}\s*[-/.:：年]\s*\d{1,2}\s*[-/.:：月]\s*\d{1,2}\s*日?\s*', t)
    if m2 and len(t) - m2.end() >= 5:
        return t[m2.end():]
    return t


def parse_hms_robust(text, valid_hours=None):
    """Parse OSD time of day -> second-of-day int [0, 86399] or None, tolerant to common RapidOCR glitches."""
    if not text:
        return None
    raw = text.strip()
    cand_texts = [_strip_date_prefix(raw)]
    if cand_texts[0] != raw:
        cand_texts.append(raw)

    for seg in cand_texts:
        # Take the LAST valid match in each tier so trailing weekday digits cannot shift earlier matches
        for pat in (RE_SEP_STRICT, RE_GLYPH_SEP, RE_ONE_SEP_A, RE_ONE_SEP_B, RE_HALF_GLYPH, RE_BARE_6):
            matches = list(pat.finditer(seg))
            for m in reversed(matches):
                h, mi, s = int(m.group(1)), int(m.group(2)), int(m.group(3))
                if _valid_hms(h, mi, s, valid_hours):
                    return h * 3600 + mi * 60 + s
        # Sliding fallback inside isolated digit/separator chunks (e.g. '2023年10月31日里期108:03:26' or '0080530' or '1080635')
        for chunk in re.split(r'[|\s]+', seg):
            # Look for pattern: optional stray digit before HH, then HH [sep?] MM [sep?] SS
            m_jam = re.search(r'\d?(\d{2})\s*[:：.\-—时]\s*(\d{2})\s*[:：.\-—]?\s*(\d{2})', chunk)
            if m_jam:
                h, mi, s = int(m_jam.group(1)), int(m_jam.group(2)), int(m_jam.group(3))
                if _valid_hms(h, mi, s, valid_hours):
                    return h * 3600 + mi * 60 + s
            digits_only = re.sub(r'\D', '', chunk)
            if len(digits_only) in (7, 8):
                # e.g. 1080635 -> strip leading stray digit -> 080635; 0080530 -> 080530; 08105136 -> skip seps
                for off in range(0, len(digits_only) - 5):
                    h, mi, s = int(digits_only[off:off + 2]), int(digits_only[off + 2:off + 4]), int(digits_only[off + 4:off + 6])
                    if _valid_hms(h, mi, s, valid_hours):
                        return h * 3600 + mi * 60 + s
    return None


def locate_time_box(ocr, im, valid_hours, band=0.13):
    """Locate (x0, y0, x1, y1) of the OSD clock line on top then bottom band using asymmetric right padding."""
    H, W = im.shape[:2]
    b = int(H * band)
    best = None
    best_score = -1
    for y_off, crop in ((0, im[:b]), (H - b, im[H - b:])):
        res, _ = ocr(crop)
        for box, text, score in res or []:
            sec = parse_hms_robust(text, valid_hours)
            has_sep = bool(re.search(r'[:：.\-—时]', text or ''))
            has_hms_digits = sec is not None
            if not (has_hms_digits and (has_sep or len(re.sub(r'\D', '', text or '')) >= 6)):
                continue
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            x0 = max(int(min(xs)) - 12, 0)
            y0 = max(int(min(ys)) + y_off - 4, 0)
            x1 = min(int(max(xs)) + 36, W)
            y1 = min(int(max(ys)) + y_off + 4, H)
            cand_score = (2 if has_sep else 1) * 1000 + int(min(xs))
            if cand_score > best_score:
                best_score = cand_score
                best = (x0, y0, x1, y1)
    return best


def read_crop_hms(ocr, crop, valid_hours):
    """Read HH:MM:SS from a cropped OSD box, retrying with contrast/inversion if raw read fails."""
    res, _ = ocr(crop, use_det=False, use_cls=False)
    txt = res[0][0] if res else ''
    sec = parse_hms_robust(txt, valid_hours)
    if sec is not None:
        return sec, txt
    if crop.size == 0:
        return None, txt
    # Contrast-enhanced / 2x bicubic retry for dim/bright-sky text (e.g. ch32)
    up = _resize_2x(crop)
    res2, _ = ocr(up, use_det=False, use_cls=False)
    txt2 = res2[0][0] if res2 else ''
    sec2 = parse_hms_robust(txt2, valid_hours)
    if sec2 is not None:
        return sec2, txt2
    return None, txt


def _resize_2x(img):
    import cv2
    h, w = img.shape[:2]
    if h == 0 or w == 0:
        return img
    if h < 90:
        return cv2.resize(img, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
    return img


def estimate_nominal_dt(pts_s, cv2_fps=25.0):
    """Estimate true inter-frame step (seconds) from median of well-behaved positive PTS diffs."""
    if len(pts_s) >= 2:
        diffs = np.diff(pts_s)
        good = diffs[(diffs > 0.015) & (diffs < 0.250)]
        if len(good) >= 5:
            return float(np.median(good))
    # Never trust bogus >= 45 fps on Hikvision PS streams
    if cv2_fps and 5.0 <= cv2_fps <= 35.0:
        return 1.0 / float(cv2_fps)
    return 0.040


def split_pts_runs(pts_s, max_forward_gap_s=1.0):
    """Split a frame sequence [0..N-1] into maximal continuous PTS runs [(start_idx, end_idx_excl)].

    Handles non-monotonic PTS resets and multi-second forward PTS jumps (e.g. ch14 frame-4 +34.4 s jump).
    """
    n = len(pts_s)
    if n == 0:
        return []
    runs = []
    s = 0
    for i in range(1, n):
        dp = pts_s[i] - pts_s[i - 1]
        if dp <= -0.02 or dp > max_forward_gap_s:
            runs.append((s, i))
            s = i
    runs.append((s, n))
    return runs


def segment_run_by_osd(pts_run, sample_idx, sample_secs, jump_thresh_s=2.5, steady_hint=False):
    """Within one continuous PTS run, filter single-frame/digit-flip OCR outliers and split into monotonic OSD segments.

    If `steady_hint=True` and a single mode explains >= 65% of clean reads, keep the whole run unified so minute-long
    single-digit OCR swaps (e.g. '23'->'20' = -180s or ':30'->':00' = -30s) never fragment steady MP4 clocks.
    """
    n = len(pts_run)
    if n == 0:
        return []
    valid = [(int(i), int(sec), float(sec) + 0.5 - float(pts_run[i]))
             for i, sec in zip(sample_idx, sample_secs) if sec is not None]

    # Step 1: suppress isolated 1-read OCR spikes whose neighbors agree within jump_thresh_s
    clean = []
    for k, item in enumerate(valid):
        idx, sec, off = item
        nb = [valid[j][2] for j in range(max(0, k - 3), min(len(valid), k + 4)) if j != k]
        if len(nb) >= 2:
            med_nb = float(np.median(nb))
            if k > 0 and k + 1 < len(valid):
                if abs(valid[k - 1][2] - valid[k + 1][2]) <= jump_thresh_s and abs(off - med_nb) > jump_thresh_s:
                    continue
            elif abs(off - med_nb) > jump_thresh_s * 1.5 and len(nb) >= 3:
                next3 = [valid[j][2] for j in range(max(0, k - 3), min(len(valid), k + 4)) if j != k][:3]
                if max(next3) - min(next3) <= jump_thresh_s and abs(off - np.median(next3)) > jump_thresh_s:
                    continue
        clean.append(item)

    if len(clean) < 3:
        return [{'f_start': 0, 'f_end': n - 1, 'inliers': [(float(pts_run[i]), sec) for i, sec, _ in clean],
                 'clock_source': 'pts_fallback'}]

    if steady_hint:
        offs = np.array([x[2] for x in clean], dtype=float)
        # Find dominant mode center via 2.0 s sliding bin around sorted values
        best_in = None
        for c_off in np.unique(np.round(offs, 0)):
            mask = np.abs(offs - c_off) <= jump_thresh_s
            if best_in is None or mask.sum() > best_in.sum():
                best_in = mask
        if best_in is not None and best_in.sum() >= max(3, int(0.65 * len(clean))):
            inliers = [(float(pts_run[clean[j][0]]), clean[j][1]) for j in np.flatnonzero(best_in)]
            return [{'f_start': 0, 'f_end': n - 1, 'inliers': inliers, 'clock_source': 'osd'}]

    # Step 2: detect sustained NVR block shifts (>= 5 of next 8 reads agree on shifted offset, or >= 3 near EOF)
    blocks = []
    cur_start_k = 0
    cur_offs = [clean[0][2]]
    k = 1
    while k < len(clean):
        med_cur = float(np.median(cur_offs[-25:]))
        off_k = clean[k][2]
        if abs(off_k - med_cur) > jump_thresh_s:
            rem = len(clean) - k
            win_len = min(8, rem)
            look = [clean[j][2] for j in range(k, k + win_len)]
            req = 5 if win_len >= 6 else max(3, win_len - 1)
            near_new = sum(1 for x in look if abs(x - off_k) <= jump_thresh_s and abs(x - med_cur) > jump_thresh_s)
            if near_new >= req:
                blocks.append([clean[cur_start_k:k], clean[k - 1][0], clean[k][0]])
                cur_start_k = k
                cur_offs = [off_k]
                k += 1
                continue
        cur_offs.append(off_k)
        k += 1
    blocks.append([clean[cur_start_k:], n - 1, n])

    segs = []
    prev_f = 0
    for items, f_end, next_start in blocks:
        inliers = [(float(pts_run[i]), sec) for i, sec, _ in items]
        med_off = float(np.median([x[2] for x in items])) if items else 0.0
        segs.append({
            'f_start': prev_f,
            'f_end': min(n - 1, f_end),
            'inliers': inliers,
            'med_off': med_off,
            'clock_source': 'osd' if len(inliers) >= 3 else 'pts_fallback',
        })
        prev_f = next_start

    # Step 3: absorb short OCR-burst islands (< 8s / < 12 reads) OR <= 62s exact 1-digit OCR flip ('23'->'20' etc.)
    # flanked on BOTH sides by matching offsets, and merge adjacent matching segments.
    changed = True
    while changed and len(segs) >= 2:
        changed = False
        i = 0
        while i < len(segs):
            if i + 2 < len(segs):
                left, mid, right = segs[i], segs[i + 1], segs[i + 2]
                mid_dur = float(pts_run[mid['f_end']] - pts_run[mid['f_start']]) if mid['f_end'] >= mid['f_start'] else 0.0
                if left['clock_source'] == 'osd' and right['clock_source'] == 'osd' and abs(left['med_off'] - right['med_off']) <= jump_thresh_s:
                    delta_mid = abs(mid['med_off'] - left['med_off'])
                    is_digit_flip = (
                        mid_dur <= 62.0
                        and abs(delta_mid - round(delta_mid)) <= 0.45
                        and int(round(delta_mid)) in DIGIT_FLIP_DELTAS
                    )
                    if mid['clock_source'] != 'osd' or len(mid['inliers']) < 12 or mid_dur < 8.0 or is_digit_flip:
                        comb_inliers = left['inliers'] + right['inliers']
                        comb_med = float(np.median([s + 0.5 - p for p, s in comb_inliers]))
                        segs[i:i + 3] = [{
                            'f_start': left['f_start'],
                            'f_end': right['f_end'],
                            'inliers': comb_inliers,
                            'med_off': comb_med,
                            'clock_source': 'osd',
                        }]
                        changed = True
                        continue
            if i + 1 < len(segs):
                a, b = segs[i], segs[i + 1]
                if a['clock_source'] == 'osd' and b['clock_source'] == 'osd' and abs(a['med_off'] - b['med_off']) <= jump_thresh_s:
                    comb_inliers = a['inliers'] + b['inliers']
                    comb_med = float(np.median([s + 0.5 - p for p, s in comb_inliers]))
                    segs[i:i + 2] = [{
                        'f_start': a['f_start'],
                        'f_end': b['f_end'],
                        'inliers': comb_inliers,
                        'med_off': comb_med,
                        'clock_source': 'osd',
                    }]
                    changed = True
                    continue
            i += 1
    for s in segs:
        s.pop('med_off', None)
    return segs


def fit_segment_screen_times(pts_seg, inliers, dt_nom):
    """Map pts_seg -> strictly increasing wall-clock second-of-day array using Chebyshev interval bounds.

    Each OSD read at `pts` pins true offset `off = screen - pts` to `[osd - pts, osd + 1.0 - pts)`.
    Over a local 60-read window (or global if short), `(q05(hi) + q95(lo)) / 2` recovers true offset to ~1 frame
    without requiring 25 Hz OCR.
    """
    if len(inliers) < 3:
        return None, None
    ipts = np.array([p for p, _ in inliers], dtype=float)
    isec = np.array([s for _, s in inliers], dtype=float)
    lo_all = isec - ipts
    hi_all = (isec + 1.0) - ipts

    # Global robust offset & linear slope check for slow drift
    med_mid = float(np.median(0.5 * (lo_all + hi_all)))
    keep = np.abs(0.5 * (lo_all + hi_all) - med_mid) <= 2.5
    if keep.sum() >= 3:
        ipts, isec, lo_all, hi_all = ipts[keep], isec[keep], lo_all[keep], hi_all[keep]

    m = len(ipts)
    if m <= 80 or (ipts[-1] - ipts[0]) <= 180.0:
        # Single tight interval over the segment
        lo_bnd = float(np.quantile(lo_all, 0.96))
        hi_bnd = float(np.quantile(hi_all, 0.04))
        off0 = 0.5 * (lo_bnd + hi_bnd) if hi_bnd >= lo_bnd - dt_nom else float(np.median(0.5 * (lo_all + hi_all)))
        # Clamp drift fit only if huge spread > 0.25 s across long segment
        span = float(ipts[-1] - ipts[0])
        if m >= 12 and span > 60.0 and (hi_bnd < lo_bnd - 0.15):
            return _piecewise_offset_times(pts_seg, ipts, lo_all, hi_all, dt_nom)
        return pts_seg + off0, round(off0, 3)
    return _piecewise_offset_times(pts_seg, ipts, lo_all, hi_all, dt_nom)


def _piecewise_offset_times(pts_seg, ipts, lo_all, hi_all, dt_nom):
    """Smooth local Chebyshev centers along long segments to track slow real-fps drift (~0.1-0.2%)."""
    knots_t, knots_o = [], []
    half_w = 45.0
    t_min, t_max = float(ipts[0]), float(ipts[-1])
    anchors = np.linspace(t_min, t_max, max(2, int(round((t_max - t_min) / 45.0)) + 1))
    for ta in anchors:
        mask = np.abs(ipts - ta) <= half_w
        if mask.sum() < 8:
            # Nearest 15 inliers
            idx = np.argsort(np.abs(ipts - ta))[:min(15, len(ipts))]
            lo_w, hi_w = lo_all[idx], hi_all[idx]
        else:
            lo_w, hi_w = lo_all[mask], hi_all[mask]
        lb = float(np.quantile(lo_w, 0.95))
        hb = float(np.quantile(hi_w, 0.05))
        ok = hb >= lb - 1.5 * dt_nom
        off = 0.5 * (lb + hb) if ok else float(np.median(0.5 * (lo_w + hi_w)))
        knots_t.append(float(ta))
        knots_o.append(off)
    offs = np.interp(pts_seg, knots_t, knots_o)
    scr = pts_seg + offs
    # Guarantee strict monotonicity across small local knot slopes
    np.maximum.accumulate(scr, out=scr)
    return scr, round(float(np.median(knots_o)), 3)


def assign_uniform_grid(segments, win_start_dt, win_end_dt, grid_dt=GRID_DT_S, tol_s=GRID_TOL_S):
    """Snap monotonic segments onto uniform [win_start, win_end) 5.0 FPS wall-clock grid, deduplicating NVR replays.

    segments: list of dicts with keys:
      seg_id, file_rel, frames_in_file (1D int array), screen_s (1D float second-of-day array relative to midnight),
      n_osd_reads, offset_med_s, clock_source.
    Returns (grid_rows, seg_summary_rows).
    """
    midnight = dt.datetime.combine(win_start_dt.date(), dt.time())
    w0_s = (win_start_dt - midnight).total_seconds()
    w1_s = (win_end_dt - midnight).total_seconds()
    n_grid = int(round((w1_s - w0_s) / grid_dt))
    t_grid = w0_s + np.arange(n_grid, dtype=float) * grid_dt

    assigned = [None] * n_grid
    has_osd = any(s['clock_source'] == 'osd' and len(s['screen_s']) >= 10 for s in segments)
    # Process OSD-grounded segments first; ignore tiny (<5s) fallback fragments if OSD segments exist
    ordered = sorted(
        (s for s in segments if s['clock_source'] == 'osd' or not has_osd or (s['screen_s'][-1] - s['screen_s'][0]) >= 5.0),
        key=lambda s: (0 if s['clock_source'] == 'osd' else 1, s['decode_order']),
    )
    seg_stats = {s['seg_id']: {'assigned': 0, 'replay_dropped': 0} for s in segments}

    for seg in ordered:
        scr = np.asarray(seg['screen_s'], dtype=float)
        fidx = np.asarray(seg['frames_in_file'], dtype=int)
        if len(scr) == 0:
            continue
        # Only inspect grid indices overlapped by [scr[0] - tol_s, scr[-1] + tol_s]
        g0 = max(0, int(math.floor((scr[0] - tol_s - w0_s) / grid_dt)))
        g1 = min(n_grid, int(math.ceil((scr[-1] + tol_s - w0_s) / grid_dt)) + 1)
        for g in range(g0, g1):
            tg = t_grid[g]
            pos = int(np.searchsorted(scr, tg))
            best_i = None
            best_err = tol_s + 1e-9
            for cand in (pos - 1, pos):
                if 0 <= cand < len(scr):
                    err = abs(float(scr[cand]) - float(tg))
                    if err <= tol_s and err < best_err:
                        best_err = err
                        best_i = cand
            if best_i is None:
                continue
            if assigned[g] is not None:
                seg_stats[seg['seg_id']]['replay_dropped'] += 1
                continue
            assigned[g] = {
                'grid_idx': g,
                'grid_time': (midnight + dt.timedelta(seconds=float(tg))).strftime(FMT + '.%f')[:-3],
                't_rel_s': round(float(tg - w0_s), 3),
                'status': 'ok',
                'file_rel': seg['file_rel'],
                'frame_in_file': int(fidx[best_i]),
                'seg_id': seg['seg_id'],
                'screen_s': round(float(scr[best_i]), 3),
                'screen_time': (midnight + dt.timedelta(seconds=float(scr[best_i]))).strftime(FMT + '.%f')[:-3],
                'grid_err_ms': round(best_err * 1000.0, 1),
                'clock_source': seg['clock_source'],
                'decoder': seg.get('decoder', 'cv2'),
            }
            seg_stats[seg['seg_id']]['assigned'] += 1

    grid_rows = []
    for g in range(n_grid):
        if assigned[g] is not None:
            grid_rows.append(assigned[g])
        else:
            tg = float(t_grid[g])
            grid_rows.append({
                'grid_idx': g,
                'grid_time': (midnight + dt.timedelta(seconds=tg)).strftime(FMT + '.%f')[:-3],
                't_rel_s': round(tg - w0_s, 3),
                'status': 'gap',
                'file_rel': '',
                'frame_in_file': '',
                'seg_id': '',
                'screen_s': '',
                'screen_time': '',
                'grid_err_ms': '',
                'clock_source': '',
                'decoder': '',
            })

    seg_summary = []
    for s in segments:
        st = seg_stats[s['seg_id']]
        scr = s['screen_s']
        seg_summary.append({
            'seg_id': s['seg_id'],
            'file_rel': s['file_rel'],
            'f_start': int(s['frames_in_file'][0]),
            'f_end': int(s['frames_in_file'][-1]),
            'n_frames': len(s['frames_in_file']),
            'dur_s': round(float(scr[-1] - scr[0]), 2) if len(scr) >= 2 else 0.0,
            'screen_start': (midnight + dt.timedelta(seconds=float(scr[0]))).strftime(FMT) if len(scr) else '',
            'screen_end': (midnight + dt.timedelta(seconds=float(scr[-1]))).strftime(FMT) if len(scr) else '',
            'n_osd_reads': s['n_osd_reads'],
            'offset_med_s': s['offset_med_s'],
            'grid_assigned': st['assigned'],
            'grid_replay_dropped': st['replay_dropped'],
            'clock_source': s['clock_source'],
            'decoder': s.get('decoder', 'cv2'),
        })
    return grid_rows, seg_summary


def _write_csv_atomic(path, fieldnames, rows):
    import time
    tmp = f'{path}.{os.getpid()}.tmp'
    with open(tmp, 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.DictWriter(f, fieldnames)
        wr.writeheader()
        wr.writerows(rows)
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except OSError:
            if attempt == 4:
                raise
            time.sleep(0.3 * (attempt + 1))


def process_camera_stream(task):
    """Worker entrypoint: decode files for one (window_id, camera), run OSD segmentation & 5 FPS grid alignment."""
    import cv2
    global _WORKER_OCR
    if _WORKER_OCR is None:
        _init_worker()
    ocr = _WORKER_OCR

    wid = task['window_id']
    site = task['site']
    cam = task['camera']
    steady_hint = bool(task.get('steady_hint', False))
    wmeta = WIN_META[wid]
    valid_hours = set(wmeta['valid_hours'])
    w0_dt = dt.datetime.strptime(wmeta['win_start'], FMT)
    w1_dt = dt.datetime.strptime(wmeta['win_end'], FMT)
    midnight = dt.datetime.combine(w0_dt.date(), dt.time())
    files = json.loads(task['files_json'])

    clock_dir = os.path.join(DATASET_V1_DIR, wid, 'clock')
    os.makedirs(clock_dir, exist_ok=True)
    grid_csv = os.path.join(clock_dir, f'grid_5fps_{cam}.csv')
    seg_csv = os.path.join(clock_dir, f'segments_{cam}.csv')

    segments = []
    seg_counter = 0
    cam_fallback_offsets = []
    n_decoded_total = 0
    n_osd_ok_total = 0

    for f_info in files:
        fp = f_info['full_path']
        frel = f_info['rel_path']
        parsed_start = dt.datetime.strptime(f_info['parsed_start'], FMT)
        pstart_sod = (parsed_start - midnight).total_seconds()
        cv2_fps = float(f_info['fps']) if f_info.get('fps') else 25.0

        cap = cv2.VideoCapture(fp)
        assert cap.isOpened(), f'failed to open {fp}'
        box = None
        last_locate_f = -10 ** 9
        consec_miss = 0
        safe_fps = cv2_fps if 5.0 <= cv2_fps <= 35.0 else 25.0
        target_dt = 3.13 if steady_hint else 0.97
        sample_step = max(1, int(round(safe_fps * target_dt)))
        if safe_fps >= 9.5 and math.gcd(sample_step, int(round(safe_fps))) == int(round(safe_fps)):
            sample_step = max(1, sample_step - 1)

        pts_list = []
        sample_rel_idx = []
        sample_secs = []
        i = -1
        next_sample = 0
        while cap.grab():
            i += 1
            pts_s = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
            pts_list.append(pts_s)
            need_locate = box is None or (consec_miss >= 6 and (i - last_locate_f) >= int(safe_fps * 5))
            if i == next_sample or (need_locate and (i - last_locate_f) >= int(safe_fps * 2)):
                ok, im = cap.retrieve()
                if ok and im is not None:
                    if need_locate and im[::8, ::8].std() > 12:
                        last_locate_f = i
                        nb = locate_time_box(ocr, im, valid_hours)
                        if nb is not None:
                            box = nb
                            consec_miss = 0
                    if box is not None and i >= next_sample:
                        sec, _ = read_crop_hms(ocr, im[box[1]:box[3], box[0]:box[2]], valid_hours)
                        sample_rel_idx.append(i)
                        sample_secs.append(sec)
                        if sec is not None:
                            n_osd_ok_total += 1
                            consec_miss = 0
                        else:
                            consec_miss += 1
                        while next_sample <= i:
                            next_sample += sample_step
                elif i >= next_sample:
                    while next_sample <= i:
                        next_sample += sample_step
        cap.release()

        # Check for ISO-MP4 early cv2.grab() termination at corrupted access units (e.g. K13341054 / J72304719 / K13341241)
        dec_kind = 'cv2'
        expected_dur = float(f_info['duration_s']) if f_info.get('duration_s') else 0.0
        pts_tmp = np.asarray(pts_list, dtype=float)
        dt_tmp = estimate_nominal_dt(pts_tmp, cv2_fps)
        covered_s = len(pts_list) * dt_tmp
        if f_info.get('container') == 'iso-mp4' and expected_dur >= 60.0 and covered_s < 0.85 * expected_dur and covered_s < expected_dur - 60.0:
            from site_dataset.ffmpeg_pipe import collect_ffmpeg_pts_and_samples
            print(f"[{wid} {cam}] {frel}: cv2 grab stopped early ({len(pts_list)} frames ~ {covered_s:.1f}s < {expected_dur:.1f}s), switching to ffmpeg pipe", flush=True)
            box = None
            last_locate_f = -10 ** 9
            consec_miss = 0
            sample_rel_idx = []
            sample_secs = []
            next_sample = 0

            def _should_sm(idx_f):
                need_loc = box is None or (consec_miss >= 6 and (idx_f - last_locate_f) >= int(safe_fps * 5))
                return idx_f == next_sample or (need_loc and (idx_f - last_locate_f) >= int(safe_fps * 2))

            def _on_sm(idx_f, im_f):
                nonlocal box, last_locate_f, consec_miss, next_sample, n_osd_ok_total
                need_loc = box is None or (consec_miss >= 6 and (idx_f - last_locate_f) >= int(safe_fps * 5))
                if need_loc and im_f[::8, ::8].std() > 12:
                    last_locate_f = idx_f
                    nb = locate_time_box(ocr, im_f, valid_hours)
                    if nb is not None:
                        box = nb
                        consec_miss = 0
                if box is not None and idx_f >= next_sample:
                    sec_f, _ = read_crop_hms(ocr, im_f[box[1]:box[3], box[0]:box[2]], valid_hours)
                    sample_rel_idx.append(idx_f)
                    sample_secs.append(sec_f)
                    if sec_f is not None:
                        n_osd_ok_total += 1
                        consec_miss = 0
                    else:
                        consec_miss += 1
                    while next_sample <= idx_f:
                        next_sample += sample_step
                elif idx_f >= next_sample and box is None:
                    while next_sample <= idx_f:
                        next_sample += sample_step

            pts_list, _ = collect_ffmpeg_pts_and_samples(fp, _should_sm, _on_sm)
            dec_kind = 'ffmpeg'

        n_decoded_total += len(pts_list)
        if not pts_list:
            continue

        pts_arr = np.asarray(pts_list, dtype=float)
        dt_nom = estimate_nominal_dt(pts_arr, cv2_fps)
        # Guard degenerate all-zero PTS containers
        if float(np.ptp(pts_arr)) <= 0.0:
            pts_arr = np.arange(len(pts_arr), dtype=float) * dt_nom

        runs = split_pts_runs(pts_arr, max_forward_gap_s=15.0 if steady_hint else 1.0)
        idx_arr = np.asarray(sample_rel_idx, dtype=int)
        sec_arr = np.asarray(sample_secs, dtype=object)

        for r0, r1 in runs:
            pts_run = pts_arr[r0:r1]
            in_run = (idx_arr >= r0) & (idx_arr < r1)
            s_idx = (idx_arr[in_run] - r0).tolist()
            s_sec = sec_arr[in_run].tolist()
            segs = segment_run_by_osd(pts_run, s_idx, s_sec, steady_hint=steady_hint)
            for seg in segs:
                fs, fe = seg['f_start'], seg['f_end']
                n_seg = fe - fs + 1
                if n_seg < 3:
                    continue
                pts_seg = pts_run[fs:fe + 1]
                scr_seg, off_med = fit_segment_screen_times(pts_seg, seg['inliers'], dt_nom)
                if scr_seg is not None:
                    cam_fallback_offsets.append(off_med)
                    csrc = 'osd'
                else:
                    # Fallback for tiny un-OCRd tail segments; anchor to whole-file PTS origin or prior OSD offset
                    fb_off = (
                        float(np.median(cam_fallback_offsets))
                        if (steady_hint and cam_fallback_offsets)
                        else (pstart_sod - float(pts_arr[0]))
                    )
                    scr_seg = pts_seg + fb_off
                    off_med = round(fb_off, 3)
                    csrc = 'pts_fallback'
                segments.append({
                    'seg_id': f'{cam}_s{seg_counter:03d}',
                    'decode_order': seg_counter,
                    'file_rel': frel,
                    'frames_in_file': np.arange(r0 + fs, r0 + fe + 1, dtype=int),
                    'screen_s': scr_seg,
                    'n_osd_reads': len(seg['inliers']),
                    'offset_med_s': off_med,
                    'clock_source': csrc,
                    'decoder': dec_kind,
                })
                seg_counter += 1

    grid_rows, seg_summary = assign_uniform_grid(segments, w0_dt, w1_dt)
    _write_csv_atomic(grid_csv, list(grid_rows[0].keys()), grid_rows)
    if seg_summary:
        _write_csv_atomic(seg_csv, list(seg_summary[0].keys()), seg_summary)

    ok_rows = [r for r in grid_rows if r['status'] == 'ok']
    n_grid = len(grid_rows)
    n_ok = len(ok_rows)
    n_osd_grid = sum(1 for r in ok_rows if r['clock_source'] == 'osd')
    n_replay = sum(s['grid_replay_dropped'] for s in seg_summary)
    errs = [float(r['grid_err_ms']) for r in ok_rows]
    offsets = sorted(s['offset_med_s'] for s in seg_summary if s['clock_source'] == 'osd')
    summary = {
        'window_id': wid,
        'site': site,
        'camera': cam,
        'cam_label_cn': task['cam_label_cn'],
        'n_files': len(files),
        'n_decoded_frames': n_decoded_total,
        'n_osd_valid_reads': n_osd_ok_total,
        'n_segments_total': len(seg_summary),
        'n_segments_osd': sum(1 for s in seg_summary if s['clock_source'] == 'osd'),
        'n_grid_slots': n_grid,
        'n_grid_ok': n_ok,
        'grid_coverage_pct': round(100.0 * n_ok / max(n_grid, 1), 2),
        'grid_osd_pct': round(100.0 * n_osd_grid / max(n_ok, 1), 2),
        'n_replay_slots_dedup': n_replay,
        'grid_err_med_ms': round(float(np.median(errs)), 1) if errs else '',
        'grid_err_max_ms': round(float(np.max(errs)), 1) if errs else '',
        'offset_min_s': offsets[0] if offsets else '',
        'offset_max_s': offsets[-1] if offsets else '',
        'grid_csv': grid_csv,
    }
    print(f"[{wid} {cam}] decoded={n_decoded_total} osd_reads={n_osd_ok_total} segs={summary['n_segments_osd']}/{summary['n_segments_total']} "
          f"grid={n_ok}/{n_grid} ({summary['grid_coverage_pct']}%, osd={summary['grid_osd_pct']}%) replay_dedup={n_replay}", flush=True)
    return summary


def main(max_workers=6, only=None, force=False):
    roster_csv = os.path.join(REPORTS_V1_DIR, 'roster_v2_confirmed.csv')
    cam_v1_csv = os.path.join(REPORTS_V1_DIR, 'cameras_manifest_v1.csv')
    verdicts = {}
    if os.path.isfile(cam_v1_csv):
        verdicts = {(c['window_id'], c['camera']): c.get('osd_verdict', '') for c in csv.DictReader(open(cam_v1_csv, encoding='utf-8-sig'))}
    rows = []
    for r in csv.DictReader(open(roster_csv, encoding='utf-8-sig')):
        if r['status'] != 'active':
            continue
        r2 = dict(r)
        r2['steady_hint'] = verdicts.get((r['window_id'], r['camera']), '') == 'steady'
        rows.append(r2)
    if only:
        targets = set()
        for item in only.split(','):
            w_sel, c_sel = item.strip().split(':', 1)
            targets.add((w_sel, c_sel))
        rows = [r for r in rows if (r['window_id'], r['camera']) in targets]
        assert rows, f'--only {only} matched 0 rows'

    # Run longest non-steady streams (jinan_ch) first so worker tail stalls are avoided
    rows.sort(key=lambda r: (0 if not r['steady_hint'] else 1, r['window_id'], r['camera']))

    pending = []
    cached = []
    for r in rows:
        grid_csv = os.path.join(DATASET_V1_DIR, r['window_id'], 'clock', f"grid_5fps_{r['camera']}.csv")
        seg_csv = os.path.join(DATASET_V1_DIR, r['window_id'], 'clock', f"segments_{r['camera']}.csv")
        if not force and os.path.isfile(grid_csv) and os.path.isfile(seg_csv):
            cached.append((r, grid_csv, seg_csv))
        else:
            pending.append(r)

    print(f'clock_and_grid: {len(rows)} active streams ({len(cached)} cached, {len(pending)} to decode with workers={max_workers})', flush=True)
    results = {}
    if pending:
        if max_workers <= 1 or len(pending) == 1:
            _init_worker()
            for r in pending:
                s = process_camera_stream(r)
                results[(s['window_id'], s['camera'])] = s
        else:
            with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers, initializer=_init_worker) as ex:
                for s in ex.map(process_camera_stream, pending):
                    results[(s['window_id'], s['camera'])] = s

    # Reconstruct summary uniformly across all active roster rows
    all_summaries = []
    for r in [x for x in csv.DictReader(open(roster_csv, encoding='utf-8-sig')) if x['status'] == 'active']:
        key = (r['window_id'], r['camera'])
        if key in results:
            all_summaries.append(results[key])
            continue
        grid_csv = os.path.join(DATASET_V1_DIR, r['window_id'], 'clock', f"grid_5fps_{r['camera']}.csv")
        seg_csv = os.path.join(DATASET_V1_DIR, r['window_id'], 'clock', f"segments_{r['camera']}.csv")
        if not os.path.isfile(grid_csv):
            continue
        grows = list(csv.DictReader(open(grid_csv, encoding='utf-8-sig')))
        srows = list(csv.DictReader(open(seg_csv, encoding='utf-8-sig'))) if os.path.isfile(seg_csv) else []
        ok_rows = [g for g in grows if g['status'] == 'ok']
        errs = [float(g['grid_err_ms']) for g in ok_rows if g['grid_err_ms'] != '']
        offs = sorted(float(s['offset_med_s']) for s in srows if s['clock_source'] == 'osd' and s['offset_med_s'] != '')
        all_summaries.append({
            'window_id': r['window_id'],
            'site': r['site'],
            'camera': r['camera'],
            'cam_label_cn': r['cam_label_cn'],
            'n_files': r['n_files'],
            'n_decoded_frames': sum(int(s['n_frames']) for s in srows),
            'n_osd_valid_reads': sum(int(s['n_osd_reads']) for s in srows),
            'n_segments_total': len(srows),
            'n_segments_osd': sum(1 for s in srows if s['clock_source'] == 'osd'),
            'n_grid_slots': len(grows),
            'n_grid_ok': len(ok_rows),
            'grid_coverage_pct': round(100.0 * len(ok_rows) / max(len(grows), 1), 2),
            'grid_osd_pct': round(100.0 * sum(1 for g in ok_rows if g['clock_source'] == 'osd') / max(len(ok_rows), 1), 2),
            'n_replay_slots_dedup': sum(int(s['grid_replay_dropped']) for s in srows),
            'grid_err_med_ms': round(float(np.median(errs)), 1) if errs else '',
            'grid_err_max_ms': round(float(np.max(errs)), 1) if errs else '',
            'offset_min_s': offs[0] if offs else '',
            'offset_max_s': offs[-1] if offs else '',
            'grid_csv': grid_csv,
        })

    if not only and all_summaries:
        out_sum = os.path.join(REPORTS_V1_DIR, 'clock_grid_summary_v2.csv')
        _write_csv_atomic(out_sum, list(all_summaries[0].keys()), all_summaries)
        print(f'wrote {out_sum} ({len(all_summaries)} rows)')


def selftest():
    # 1. Exhaustive real RapidOCR string cases across suhexi, xian, jinan_ch
    cases = [
        ('2023年12月16日 | 星期六16-08：28', {15, 16, 17}, 16 * 3600 + 8 * 60 + 28),
        ('2023年12月16日 | 星期六16-13-：28', {15, 16, 17}, 16 * 3600 + 13 * 60 + 28),
        ('2023年10月31日-星期 | 08-01:13', {7, 8, 9}, 8 * 3600 + 1 * 60 + 13),
        ('2023年10日1日星期 | 电07：5411', {7, 8, 9}, 7 * 3600 + 54 * 60 + 11),
        ('2023年10月31日-星期日 | 0756：12', {7, 8, 9}, 7 * 3600 + 56 * 60 + 12),
        ('2023年10月31日里期二08105136', {7, 8, 9}, 8 * 3600 + 5 * 60 + 36),
        ('2023年10月31日里其日08：04126', {7, 8, 9}, 8 * 3600 + 4 * 60 + 26),
        ('2023年10月31日星期二08日06：36', {7, 8, 9}, 8 * 3600 + 6 * 60 + 36),
        ('2023年10月31日-星期 | 08:05204', {7, 8, 9}, 8 * 3600 + 5 * 60 + 4),
        ('2023010 | 1星期08可0630 | 济高控股', {7, 8, 9}, 8 * 3600 + 6 * 60 + 30),
        ('2023年10月31日星期月08007：30 | 齐高控股', {7, 8, 9}, 8 * 3600 + 7 * 60 + 30),
        ('202326101431 | 0805334', {7, 8, 9}, 8 * 3600 + 5 * 60 + 34),
        ('20232106316 | 0800213', {7, 8, 9}, 8 * 3600 + 0 * 60 + 13),
        ('0080530', {7, 8, 9}, 8 * 3600 + 5 * 60 + 30),
        ('E08时02:0540', {7, 8, 9}, 8 * 3600 + 2 * 60 + 5),
        ('0800：021', {7, 8, 9}, 8 * 3600 + 0 * 60 + 2),
        ('2023年10月31日里期108:03：26', {7, 8, 9}, 8 * 3600 + 3 * 60 + 26),
        ('2023年10日-1日0星期08:02106', {7, 8, 9}, 8 * 3600 + 2 * 60 + 6),
        ('2023年12月16日日 | 16:0780', {15, 16, 17}, None),  # SS=80 rejected
        ('2023-10-31 星期二', {7, 8, 9}, None),               # date only rejected
    ]
    for txt, vh, want in cases:
        got = parse_hms_robust(txt, vh)
        assert got == want, f'parse_hms_robust({txt!r}) -> {got}, want {want}'

    # 2. PTS jump split (ch14-like jump +34s at frame 4)
    pts = np.r_[np.arange(4) * 0.04, 34.55 + np.arange(100) * 0.04]
    assert split_pts_runs(pts) == [(0, 4), (4, 104)], split_pts_runs(pts)

    # 3. NVR block jump segmentation + outlier immunity + 5 FPS grid dedup across heterogeneous FPS (10/16.6/25)
    for fps in (10.0, 12.0, 16.609, 25.0):
        dt_nom = 1.0 / fps
        pts_r = np.arange(0, 120.0, dt_nom)
        # First half: offset = +2.37s (t_scr = 28800..28860); second half jumps -30s (replay! 28830..28890)
        true_off = np.where(np.arange(len(pts_r)) < len(pts_r) // 2, 28802.37, 28772.37)
        true_scr = pts_r + true_off
        step = max(1, int(round(0.43 / dt_nom)))
        s_idx = list(range(0, len(pts_r), step))
        s_sec = [int(math.floor(true_scr[i])) for i in s_idx]
        # Inject both single-frame spike AND an interior 7-read fake digit-swap burst (+2100s) -> must stay 2 real segments!
        s_sec[5] += 30
        for bi in range(15, 22):
            s_sec[bi] += 2100
        segs = segment_run_by_osd(pts_r, s_idx, s_sec)
        assert len(segs) == 2, f'fps={fps} segs={len(segs)} (burst island should merge)'
        grid_segs = []
        for si, sg in enumerate(segs):
            ps = pts_r[sg['f_start']:sg['f_end'] + 1]
            sc, om = fit_segment_screen_times(ps, sg['inliers'], dt_nom)
            assert sc is not None
            max_err = float(np.max(np.abs(sc - true_scr[sg['f_start']:sg['f_end'] + 1])))
            assert max_err < 1.5 * dt_nom + 0.02, f'fps={fps} seg={si} max_err={max_err}'
            grid_segs.append({
                'seg_id': f's{si}', 'decode_order': si, 'file_rel': 'f.mp4',
                'frames_in_file': np.arange(sg['f_start'], sg['f_end'] + 1),
                'screen_s': sc, 'n_osd_reads': len(sg['inliers']),
                'offset_med_s': om, 'clock_source': 'osd',
            })
        midnight = dt.datetime(2023, 10, 31, 0, 0, 0)
        grows, ssum = assign_uniform_grid(
            grid_segs, midnight + dt.timedelta(seconds=28805), midnight + dt.timedelta(seconds=28885)
        )
        assert all(g['status'] == 'ok' for g in grows), f'fps={fps} missing grid slots'
        assert ssum[1]['grid_replay_dropped'] > 100, f'replay dedup failed on fps={fps}: {ssum}'

    # 4. 48-second single-digit OCR flip ('23'->'20' = -180s) stays unified on BOTH steady_hint and non-monotonic
    pts_st = np.arange(0, 240.0, 0.1)
    true_st = pts_st + 58019.75
    step_st = 31
    s_idx_st = list(range(0, len(pts_st), step_st))
    s_sec_st = [int(math.floor(true_st[i])) for i in s_idx_st]
    for bi in range(25, 41):  # ~50 seconds misread by -180s
        s_sec_st[bi] -= 180
    assert len(segment_run_by_osd(pts_st, s_idx_st, s_sec_st, steady_hint=True)) == 1
    assert len(segment_run_by_osd(pts_st, s_idx_st, s_sec_st, steady_hint=False)) == 1
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--selftest' in a:
        selftest()
    else:
        mw = int(a[a.index('--workers') + 1]) if '--workers' in a else 6
        only = a[a.index('--only') + 1] if '--only' in a else None
        main(max_workers=mw, only=only, force='--force' in a)
