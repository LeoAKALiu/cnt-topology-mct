r"""Deterministic ffmpeg rawvideo + showinfo PTS streaming fallback for MP4s where cv2.grab() stops at bad packets."""
import json
import os
import re
import subprocess
import threading

import numpy as np

FFMPEG_EXE = r'C:\Users\leobo\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe'
FFPROBE_EXE = r'C:\Users\leobo\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffprobe.exe'
_RE_SHOWINFO = re.compile(r'\[Parsed_showinfo_[^\]]+\]\s+n:\s*(\d+)\s+.*?pts_time:([0-9.eE+\-]+)')


def resolve_bin(preferred, fallback):
    return preferred if os.path.isfile(preferred) else fallback


def probe_wh(fp):
    p = subprocess.run(
        [
            resolve_bin(FFPROBE_EXE, 'ffprobe'),
            '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=width,height', '-of', 'json', fp,
        ],
        capture_output=True, text=True, timeout=30,
    )
    assert p.returncode == 0, p.stderr
    st = json.loads(p.stdout)['streams'][0]
    return int(st['width']), int(st['height'])


def iter_ffmpeg_frames(fp, wanted_indices=None, stop_after=None):
    """Yield `(frame_idx, pts_s_or_none, bgr_img_or_none)` sequentially using ffmpeg -fps_mode passthrough.

    If `wanted_indices` (set/iterable of ints) is given, `bgr_img` is decoded to ndarray ONLY for `frame_idx in wanted_indices`.
    Returns `(generator_yields)` and guarantees identical `frame_idx` numbering across calls on the same file.
    """
    w, h = probe_wh(fp)
    fbytes = w * h * 3
    wanted = set(wanted_indices) if wanted_indices is not None else None
    cmd = [
        resolve_bin(FFMPEG_EXE, 'ffmpeg'),
        '-hide_banner', '-nostats', '-loglevel', 'info',
        '-err_detect', 'ignore_err',
        '-i', fp,
        '-fps_mode', 'passthrough',
        '-vf', 'showinfo',
        '-f', 'rawvideo', '-pix_fmt', 'bgr24', 'pipe:1',
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=fbytes * 4)
    pts_by_n = {}

    def _read_stderr():
        for raw_line in proc.stderr:
            line = raw_line.decode('utf-8', 'replace')
            m = _RE_SHOWINFO.search(line)
            if m:
                pts_by_n[int(m.group(1))] = float(m.group(2))

    th = threading.Thread(target=_read_stderr, daemon=True)
    th.start()
    idx = 0
    try:
        while True:
            buf = proc.stdout.read(fbytes)
            if len(buf) < fbytes:
                break
            if wanted is None or idx in wanted:
                im = np.frombuffer(buf, dtype=np.uint8).reshape((h, w, 3)).copy()
            else:
                im = None
            yield idx, pts_by_n.get(idx), im
            idx += 1
            if stop_after is not None and idx > stop_after:
                proc.terminate()
                break
    finally:
        try:
            proc.stdout.close()
        except Exception:
            pass
        proc.wait()
        th.join(timeout=5)
        try:
            proc.stderr.close()
        except Exception:
            pass


def collect_ffmpeg_pts_and_samples(fp, should_sample_fn, on_sample_fn):
    """Stream whole file via ffmpeg; materialize ndarray ONLY when `should_sample_fn(idx)` is True."""
    w, h = probe_wh(fp)
    fbytes = w * h * 3
    cmd = [
        resolve_bin(FFMPEG_EXE, 'ffmpeg'),
        '-hide_banner', '-nostats', '-loglevel', 'info',
        '-err_detect', 'ignore_err',
        '-i', fp,
        '-fps_mode', 'passthrough',
        '-vf', 'showinfo',
        '-f', 'rawvideo', '-pix_fmt', 'bgr24', 'pipe:1',
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=fbytes * 4)
    pts_by_n = {}

    def _read_stderr():
        for raw_line in proc.stderr:
            line = raw_line.decode('utf-8', 'replace')
            m = _RE_SHOWINFO.search(line)
            if m:
                pts_by_n[int(m.group(1))] = float(m.group(2))

    th = threading.Thread(target=_read_stderr, daemon=True)
    th.start()
    idx = 0
    try:
        while True:
            buf = proc.stdout.read(fbytes)
            if len(buf) < fbytes:
                break
            if should_sample_fn(idx):
                im = np.frombuffer(buf, dtype=np.uint8).reshape((h, w, 3)).copy()
                on_sample_fn(idx, im)
            idx += 1
    finally:
        proc.stdout.close()
        proc.wait()
        th.join(timeout=10)
        proc.stderr.close()

    pts_list = [0.0] * idx
    last_p = 0.0
    for k in range(idx):
        if k in pts_by_n:
            last_p = pts_by_n[k]
        pts_list[k] = last_p
    return pts_list, idx
