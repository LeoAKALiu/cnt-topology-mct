r"""Step 2 (Intra-Camera Sequence Cleaning): Apply human crop deletions, ID-switch splits, and drops idempotently.

Usage:
  PYTHONPATH=src;scripts python -P scripts/site_dataset/apply_tracklet_edits.py --selftest
  PYTHONPATH=src;scripts python -P scripts/site_dataset/apply_tracklet_edits.py <verified_transitions_SITE.json> [--rebuild-matcher]

Guarantees:
  - Always preserves untouched raw backups under tracklets/raw_backup/, features/.../raw_backup/, and viz/raw_backup/.
  - Always starts from raw backups + osnet_crops_<cam>.npz so repeated runs with updated JSON never double-delete.
  - Recomputes boxes_<cam>.csv, tracklets_<cam>.csv, osnet_ain_x1_0_msmt17_<cam>.npy/_ids.txt (ge5 invariant),
    seq_meta_<cam>.json, and cropped viz/seq & viz/strips JPEGs without ever re-decoding NAS videos.
"""
import csv
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

import numpy as np

from site_dataset import (
    DATASET_V1_DIR,
    FEATURES_V1_DIR,
    FMT,
    REPORTS_V1_DIR,
)
from site_dataset.extract_seq_crops import CELL_H, CELL_W, compute_seq_purity
from site_dataset.extract_workers import STRIP_CELL_H, STRIP_CELL_W, summarize_and_filter_tracklet

TRACKLET_FIELDS = [
    'tracklet_id', 'window_id', 'site', 'cam', 'tid', 'seg_id', 'g_start', 'g_end', 't0', 't1',
    'screen_start', 'screen_end', 'n_boxes', 'med_conf', 'max_conf', 'med_h',
    'sx', 'sy', 'ex', 'ey', 'entry_fx', 'entry_fy', 'exit_fx', 'exit_fy',
    'disp_px', 'touch_border_start', 'touch_border_end', 'static_suspect', 'keep',
]


def _backup_if_missing(src_path, backup_path):
    if os.path.isfile(src_path) and not os.path.isfile(backup_path):
        os.makedirs(os.path.dirname(backup_path), exist_ok=True)
        shutil.copy2(src_path, backup_path)


def _rebuild_4cell_strip(cells, dts_s, out_path):
    """Render a 4-cell strip image matching extract_workers.render_strip_and_ctx layout without NAS decode."""
    import cv2
    if cells:
        sel = np.unique(np.linspace(0, len(cells) - 1, min(4, len(cells))).round().astype(int))
        t0 = dts_s[0] if dts_s else 0.0
        parts = []
        for idx in sel:
            c_img = cells[int(idx)].copy()
            if c_img.shape[:2] != (STRIP_CELL_H, STRIP_CELL_W):
                c_img = cv2.resize(c_img, (STRIP_CELL_W, STRIP_CELL_H), interpolation=cv2.INTER_LINEAR)
            dt_rel = (dts_s[int(idx)] - t0) if dts_s else 0.0
            cv2.rectangle(c_img, (0, 0), (STRIP_CELL_W, 17), (24, 20, 18), -1)
            cv2.putText(c_img, f'+{dt_rel:.1f}s', (6, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (230, 230, 230), 1, cv2.LINE_AA)
            parts.append(c_img)
        while len(parts) < 4:
            parts.append(np.full((STRIP_CELL_H, STRIP_CELL_W, 3), (46, 38, 34), dtype=np.uint8))
        strip = np.hstack(parts)
    else:
        strip = np.full((STRIP_CELL_H, STRIP_CELL_W * 4, 3), (46, 38, 34), dtype=np.uint8)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cv2.imwrite(out_path, strip, [cv2.IMWRITE_JPEG_QUALITY, 85])


def apply_camera_edits(wid, site, cam, edits_for_cam, data_root=DATASET_V1_DIR, feat_root=FEATURES_V1_DIR):
    """Idempotently apply tracklet edits for one (wid, cam) starting from preserved raw backups."""
    import cv2

    tdir = os.path.join(data_root, wid, 'tracklets')
    fdir = os.path.join(feat_root, wid)
    raw_tdir = os.path.join(tdir, 'raw_backup')
    raw_fdir = os.path.join(fdir, 'raw_backup')
    viz_seq_dir = os.path.join(data_root, wid, 'viz', 'seq')
    viz_strip_dir = os.path.join(data_root, wid, 'viz', 'strips')
    viz_ctx_dir = os.path.join(data_root, wid, 'viz', 'ctx')
    raw_seq_dir = os.path.join(data_root, wid, 'viz', 'raw_backup', 'seq')
    raw_strip_dir = os.path.join(data_root, wid, 'viz', 'raw_backup', 'strips')

    boxes_p = os.path.join(tdir, f'boxes_{cam}.csv')
    tr_p = os.path.join(tdir, f'tracklets_{cam}.csv')
    seq_meta_p = os.path.join(tdir, f'seq_meta_{cam}.json')
    done_p = os.path.join(tdir, f'done_{cam}.json')
    npy_p = os.path.join(fdir, f'osnet_ain_x1_0_msmt17_{cam}.npy')
    ids_p = os.path.join(fdir, f'osnet_ain_x1_0_msmt17_{cam}_ids.txt')
    npz_p = os.path.join(fdir, f'osnet_crops_{cam}.npz')

    boxes_raw_p = os.path.join(raw_tdir, f'boxes_{cam}.csv')
    tr_raw_p = os.path.join(raw_tdir, f'tracklets_{cam}.csv')
    seq_meta_raw_p = os.path.join(raw_tdir, f'seq_meta_{cam}.json')
    npy_raw_p = os.path.join(raw_fdir, f'osnet_ain_x1_0_msmt17_{cam}.npy')
    ids_raw_p = os.path.join(raw_fdir, f'osnet_ain_x1_0_msmt17_{cam}_ids.txt')

    # 1. Create immutable raw backups on first touch
    _backup_if_missing(boxes_p, boxes_raw_p)
    _backup_if_missing(tr_p, tr_raw_p)
    _backup_if_missing(seq_meta_p, seq_meta_raw_p)
    _backup_if_missing(npy_p, npy_raw_p)
    _backup_if_missing(ids_p, ids_raw_p)

    # Load from immutable raw baseline
    with open(boxes_raw_p, encoding='utf-8-sig') as f:
        raw_boxes = list(csv.DictReader(f))
    with open(tr_raw_p, encoding='utf-8-sig') as f:
        raw_tracks = list(csv.DictReader(f))
    seq_meta_raw = json.load(open(seq_meta_raw_p, encoding='utf-8')) if os.path.isfile(seq_meta_raw_p) else {}
    F_raw = np.load(npy_raw_p)
    ids_raw = open(ids_raw_p, encoding='utf-8').read().split()
    raw_emb_map = {tid_s: F_raw[i] for i, tid_s in enumerate(ids_raw)}

    img_w, img_h = 1920, 1080
    if os.path.isfile(done_p):
        dinfo = json.load(open(done_p, encoding='utf-8'))
        img_w = int(dinfo.get('img_w') or 1920)
        img_h = int(dinfo.get('img_h') or 1080)

    crop_emb_map = {}
    if os.path.isfile(npz_p):
        npz = np.load(npz_p)
        for vec, tid_s, c_i in zip(npz['embeddings'], npz['tracklet_id'], npz['crop_idx']):
            crop_emb_map[(str(tid_s), int(c_i))] = np.asarray(vec, dtype=np.float32)

    boxes_by_tid = {}
    for b in raw_boxes:
        boxes_by_tid.setdefault(int(b['tid']), []).append(b)

    max_tid = max([int(r['tid']) for r in raw_tracks] + [0])

    out_boxes = []
    out_tracks = []
    out_emb_map = dict(raw_emb_map)
    out_seq_meta = json.loads(json.dumps(seq_meta_raw))
    report_rows = []

    for tr in raw_tracks:
        orig_tid = int(tr['tid'])
        tid_str = tr['tracklet_id']
        orig_boxes = boxes_by_tid.get(orig_tid, [])
        ed = edits_for_cam.get(tid_str)

        has_action = bool(
            ed and (
                ed.get('dropped')
                or (ed.get('deleted_crops') or [])
                or (ed.get('split_before') or [])
            )
        )
        if not has_action or tid_str not in seq_meta_raw:
            out_boxes.extend(orig_boxes)
            out_tracks.append(tr)
            # Ensure clean viz sprite/strip are intact if user reverted an edit
            raw_sq = os.path.join(raw_seq_dir, f'{tid_str}.jpg')
            if os.path.isfile(raw_sq):
                shutil.copy2(raw_sq, os.path.join(viz_seq_dir, f'{tid_str}.jpg'))
            raw_st = os.path.join(raw_strip_dir, f'{tid_str}.jpg')
            if os.path.isfile(raw_st):
                shutil.copy2(raw_st, os.path.join(viz_strip_dir, f'{tid_str}.jpg'))
            continue

        smeta = seq_meta_raw[tid_str]
        k = int(smeta['k'])
        g_los = [int(x) for x in smeta['g_los']]
        g_his = [int(x) for x in smeta['g_his']]

        sq_p = os.path.join(viz_seq_dir, f'{tid_str}.jpg')
        st_p = os.path.join(viz_strip_dir, f'{tid_str}.jpg')
        _backup_if_missing(sq_p, os.path.join(raw_seq_dir, f'{tid_str}.jpg'))
        _backup_if_missing(st_p, os.path.join(raw_strip_dir, f'{tid_str}.jpg'))
        raw_sq_p = os.path.join(raw_seq_dir, f'{tid_str}.jpg')

        del_set = {int(c) for c in (ed.get('deleted_crops') or []) if 0 <= int(c) < k}
        kept_c = [c for c in range(k) if c not in del_set]

        if ed.get('dropped') or not kept_c:
            out_emb_map.pop(tid_str, None)
            out_seq_meta.pop(tid_str, None)
            report_rows.append({
                'window_id': wid, 'cam': cam, 'orig_tracklet_id': tid_str, 'new_tracklet_ids': '',
                'action': 'dropped', 'n_deleted_crops': len(del_set), 'n_splits': len(ed.get('split_before') or []),
                'raw_n_boxes': len(orig_boxes), 'clean_n_boxes': 0, 'note': ed.get('note', ''),
            })
            continue

        split_pts = sorted({int(s) for s in (ed.get('split_before') or []) if 1 <= int(s) < k})
        cuts = [0] + split_pts + [k]
        groups = []
        for a, b in zip(cuts[:-1], cuts[1:]):
            grp = [c for c in kept_c if a <= c < b]
            if grp:
                groups.append(grp)

        raw_sprite = cv2.imread(raw_sq_p) if os.path.isfile(raw_sq_p) else None
        raw_emb_vec = out_emb_map.pop(tid_str, None)
        out_seq_meta.pop(tid_str, None)

        new_ids = []
        tot_clean_boxes = 0
        for m, grp in enumerate(groups):
            if m == 0:
                new_tid = orig_tid
                new_tid_str = tid_str
            else:
                max_tid += 1
                new_tid = max_tid
                new_tid_str = f'{wid}__{cam}__t{new_tid:05d}'

            intervals = [(g_los[c], g_his[c]) for c in grp]
            g_boxes = []
            for bx in orig_boxes:
                g_i = int(bx['grid_idx'])
                if any(lo <= g_i <= hi for lo, hi in intervals):
                    nbx = dict(bx)
                    nbx['tid'] = new_tid
                    g_boxes.append(nbx)
            if not g_boxes:
                continue

            g_boxes.sort(key=lambda r: int(r['grid_idx']))
            tot_clean_boxes += len(g_boxes)
            out_boxes.extend(g_boxes)

            box_tuples = [
                (int(r['grid_idx']), float(r['x']), float(r['y']), float(r['w']), float(r['h']), float(r['conf']))
                for r in g_boxes
            ]
            meta = summarize_and_filter_tracklet(
                wid, site, cam, new_tid, g_boxes[0]['seg_id'], box_tuples, img_w, img_h,
            )
            meta['screen_start'] = g_boxes[0]['screen_time']
            meta['screen_end'] = g_boxes[-1]['screen_time']
            # Keep user-cleaned tracks with >=5 boxes active even if cropping reduced displacement slightly
            if len(g_boxes) >= 5 and float(meta['med_conf']) >= 0.45 and float(meta['med_h']) >= 36.0:
                meta['keep'] = True
            out_tracks.append(meta)
            new_ids.append(new_tid_str)

            # Recompute normalized 512-D embedding over remaining crops in this group
            grp_vecs = []
            for c in grp:
                v = crop_emb_map.get((tid_str, c))
                if v is not None and np.isfinite(v).all() and float(np.linalg.norm(v)) > 1e-6:
                    grp_vecs.append(v / np.linalg.norm(v))
            if meta['n_boxes'] >= 5:
                if grp_vecs:
                    v_mean = np.mean(np.stack(grp_vecs, axis=0), axis=0)
                    v_norm = float(np.linalg.norm(v_mean))
                    v_out = (v_mean / v_norm).astype(np.float32) if v_norm > 1e-6 else np.full(512, np.nan, dtype=np.float32)
                elif raw_emb_vec is not None:
                    v_out = raw_emb_vec.astype(np.float32)
                else:
                    v_out = np.full(512, np.nan, dtype=np.float32)
                out_emb_map[new_tid_str] = v_out

            # Slice sprite cells -> updated viz/seq & viz/strips (and copy ctx for newly created child IDs)
            if raw_sprite is not None and raw_sprite.shape[0] == CELL_H and raw_sprite.shape[1] >= k * CELL_W:
                cells = [raw_sprite[:, c * CELL_W:(c + 1) * CELL_W].copy() for c in grp]
                os.makedirs(viz_seq_dir, exist_ok=True)
                cv2.imwrite(os.path.join(viz_seq_dir, f'{new_tid_str}.jpg'), np.hstack(cells), [cv2.IMWRITE_JPEG_QUALITY, 86])
                grp_dts = [float(smeta['dts_s'][c]) for c in grp]
                _rebuild_4cell_strip(cells, grp_dts, os.path.join(viz_strip_dir, f'{new_tid_str}.jpg'))

            if m >= 1:
                src_ctx = os.path.join(viz_ctx_dir, f'{tid_str}.jpg')
                dst_ctx = os.path.join(viz_ctx_dir, f'{new_tid_str}.jpg')
                if os.path.isfile(src_ctx):
                    shutil.copy2(src_ctx, dst_ctx)

            if meta['keep']:
                E_sub = np.stack(
                    [crop_emb_map.get((tid_str, c), np.full(512, np.nan, dtype=np.float32)) for c in grp],
                    axis=0,
                ).astype(np.float32)
                pur = compute_seq_purity(E_sub)
                dt0 = float(smeta['dts_s'][grp[0]])
                out_seq_meta[new_tid_str] = {
                    'tracklet_id': new_tid_str,
                    'window_id': wid,
                    'cam': cam,
                    'tid': new_tid,
                    'n_boxes': int(meta['n_boxes']),
                    'k': len(grp),
                    't0': float(meta['t0']),
                    't1': float(meta['t1']),
                    'screen_start': meta['screen_start'],
                    'screen_end': meta['screen_end'],
                    'seq_img': f'{wid}/viz/seq/{new_tid_str}.jpg',
                    'ctx_img': f'{wid}/viz/ctx/{new_tid_str}.jpg',
                    'g_los': [int(smeta['g_los'][c]) for c in grp],
                    'g_his': [int(smeta['g_his'][c]) for c in grp],
                    'grid_idxs': [int(smeta['grid_idxs'][c]) for c in grp],
                    'dts_s': [round(float(smeta['dts_s'][c]) - dt0, 2) for c in grp],
                    'screen_times': [smeta['screen_times'][c] for c in grp],
                    'confs': [smeta['confs'][c] for c in grp],
                    **pur,
                }

        action = 'split' if len(new_ids) > 1 else ('cropped' if new_ids else 'dropped')
        report_rows.append({
            'window_id': wid,
            'cam': cam,
            'orig_tracklet_id': tid_str,
            'new_tracklet_ids': '|'.join(new_ids),
            'action': action,
            'n_deleted_crops': len(del_set),
            'n_splits': max(0, len(new_ids) - 1),
            'raw_n_boxes': len(orig_boxes),
            'clean_n_boxes': tot_clean_boxes,
            'note': ed.get('note', ''),
        })

    # Write cleaned boxes, tracklets, ReID matrix (aligned with n_boxes >= 5), seq_meta, done
    out_boxes.sort(key=lambda r: (int(r['grid_idx']), int(r['tid'])))
    with open(boxes_p, 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.DictWriter(f, ['grid_idx', 't_rel_s', 'screen_time', 'seg_id', 'tid', 'x', 'y', 'w', 'h', 'conf'])
        wr.writeheader()
        wr.writerows(out_boxes)

    out_tracks.sort(key=lambda r: (int(r['g_start']), int(r['tid'])))
    with open(tr_p, 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.DictWriter(f, TRACKLET_FIELDS)
        wr.writeheader()
        for r in out_tracks:
            wr.writerow({k: r.get(k, '') for k in TRACKLET_FIELDS})

    ge5_ids = [r['tracklet_id'] for r in out_tracks if int(r['n_boxes']) >= 5]
    if ge5_ids:
        F_new = np.stack([out_emb_map.get(t, np.full(512, np.nan, dtype=np.float32)) for t in ge5_ids], axis=0).astype(np.float32)
    else:
        F_new = np.zeros((0, 512), dtype=np.float32)
    ok_f = np.isfinite(F_new[:, 0]) if len(F_new) else np.zeros(0, dtype=bool)
    if ok_f.any():
        assert np.isfinite(F_new[ok_f]).all()
        assert np.allclose(np.linalg.norm(F_new[ok_f], axis=1), 1.0, atol=1e-4)

    np.save(npy_p, F_new)
    with open(ids_p, 'w', encoding='utf-8') as f:
        f.write('\n'.join(ge5_ids) + ('\n' if ge5_ids else ''))

    if os.path.isfile(seq_meta_p):
        with open(seq_meta_p, 'w', encoding='utf-8') as f:
            json.dump(out_seq_meta, f, ensure_ascii=False, indent=2)

    if os.path.isfile(done_p):
        dinfo = json.load(open(done_p, encoding='utf-8'))
        dinfo['n_boxes'] = len(out_boxes)
        dinfo['n_tracks_total'] = len(out_tracks)
        dinfo['n_tracks_ge5'] = len(ge5_ids)
        dinfo['n_tracks_keep'] = sum(1 for r in out_tracks if str(r['keep']).lower() in ('true', '1'))
        dinfo['n_reid_finite'] = int(ok_f.sum())
        dinfo['cleaned_at'] = dt.datetime.now().strftime(FMT)
        with open(done_p, 'w', encoding='utf-8') as f:
            json.dump(dinfo, f, ensure_ascii=False, indent=2)

    return report_rows


def main(json_path, rebuild_matcher=False, data_root=DATASET_V1_DIR, feat_root=FEATURES_V1_DIR, reports_dir=REPORTS_V1_DIR):
    data = json.load(open(json_path, encoding='utf-8'))
    site = data['site']
    edits = data.get('tracklet_edits') or {}

    roster_csv = os.path.join(reports_dir, 'roster_v2_confirmed.csv')
    site_cams = [
        r for r in csv.DictReader(open(roster_csv, encoding='utf-8-sig'))
        if r['status'] == 'active' and r['site'] == site
    ]

    by_cam = {}
    for tid_str, ed in edits.items():
        wid = ed.get('window_id')
        cam = ed.get('cam')
        if not wid or not cam:
            parts = tid_str.split('__')
            if len(parts) >= 2:
                wid, cam = parts[0], parts[1]
        if wid and cam:
            by_cam.setdefault((wid, cam), {})[tid_str] = ed

    all_report = []
    for r in site_cams:
        wid, cam = r['window_id'], r['camera']
        cam_edits = by_cam.get((wid, cam), {})
        raw_backup_exists = os.path.isfile(os.path.join(data_root, wid, 'tracklets', 'raw_backup', f'tracklets_{cam}.csv'))
        if cam_edits or raw_backup_exists:
            all_report.extend(apply_camera_edits(wid, site, cam, cam_edits, data_root=data_root, feat_root=feat_root))

    out_json = os.path.join(reports_dir, f'tracklet_cleaning_report_{site}.json')
    out_csv = os.path.join(reports_dir, f'tracklet_cleaning_report_{site}.csv')
    os.makedirs(reports_dir, exist_ok=True)
    summary = {
        'site': site,
        'applied_at': dt.datetime.now().strftime(FMT),
        'n_records': len(all_report),
        'n_cropped': sum(1 for r in all_report if r['action'] == 'cropped'),
        'n_split': sum(1 for r in all_report if r['action'] == 'split'),
        'n_dropped': sum(1 for r in all_report if r['action'] == 'dropped'),
        'records': all_report,
    }
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    if all_report:
        with open(out_csv, 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, list(all_report[0].keys()))
            wr.writeheader()
            wr.writerows(all_report)

    # Refresh worker_tracklets_summary_v1.csv if present
    active_all = [r for r in csv.DictReader(open(roster_csv, encoding='utf-8-sig')) if r['status'] == 'active']
    wt_rows = []
    for r in active_all:
        dp = os.path.join(data_root, r['window_id'], 'tracklets', f"done_{r['camera']}.json")
        if os.path.isfile(dp):
            s = json.load(open(dp, encoding='utf-8'))
            s['cam_label_cn'] = r['cam_label_cn']
            wt_rows.append(s)
    if wt_rows:
        out_wt = os.path.join(reports_dir, 'worker_tracklets_summary_v1.csv')
        fields_wt = list(wt_rows[0].keys())
        with open(out_wt, 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, fields_wt)
            wr.writeheader()
            for r in wt_rows:
                wr.writerow({k: r.get(k, '') for k in fields_wt})

    # Refresh seq_purity_summary_v1.csv across active_all from cleaned seq_meta_<cam>.json
    pur_rows = []
    for r in active_all:
        sp = os.path.join(data_root, r['window_id'], 'tracklets', f"seq_meta_{r['camera']}.json")
        if os.path.isfile(sp):
            sm = json.load(open(sp, encoding='utf-8'))
            pur_rows.append({
                'window_id': r['window_id'],
                'site': r['site'],
                'camera': r['camera'],
                'cam_label_cn': r['cam_label_cn'],
                'n_keep_tracks': len(sm),
                'n_crops_total': sum(int(v['k']) for v in sm.values()),
                'n_impure_suspect': sum(1 for v in sm.values() if v.get('impure_suspect')),
                'n_id_switch_suspect': sum(1 for v in sm.values() if int(v.get('suspected_split_idx', -1)) >= 1),
                'n_outlier_crops_total': sum(int(v.get('n_outlier_crops', 0)) for v in sm.values()),
            })
    if pur_rows:
        out_pur = os.path.join(reports_dir, 'seq_purity_summary_v1.csv')
        with open(out_pur, 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, list(pur_rows[0].keys()))
            wr.writeheader()
            wr.writerows(pur_rows)

    print(
        f'apply_tracklet_edits ({site}): records={len(all_report)} '
        f'(cropped={summary["n_cropped"]}, split={summary["n_split"]}, dropped={summary["n_dropped"]})',
        flush=True,
    )

    if rebuild_matcher:
        from site_dataset import build_visual_matcher
        build_visual_matcher.main(data_root=data_root, feat_root=feat_root, reports_dir=reports_dir)


def selftest():
    import cv2

    with tempfile.TemporaryDirectory() as td:
        droot = os.path.join(td, 'data')
        froot = os.path.join(td, 'feat')
        wid, site, cam = 'w0', 'mock_site', 'c01'
        tdir = os.path.join(droot, wid, 'tracklets')
        fdir = os.path.join(froot, wid)
        seq_dir = os.path.join(droot, wid, 'viz', 'seq')
        strip_dir = os.path.join(droot, wid, 'viz', 'strips')
        ctx_dir = os.path.join(droot, wid, 'viz', 'ctx')
        for p in (tdir, fdir, seq_dir, strip_dir, ctx_dir):
            os.makedirs(p, exist_ok=True)

        # Synthetic 2 tracklets:
        # t1 has 12 frames (grid 0..11) and 6 Voronoi crops; crops 0..3 = worker A, crops 4..5 = worker B
        # t2 has 8 frames (grid 20..27) and 4 crops -> dropped
        boxes = []
        for g in range(12):
            boxes.append({'grid_idx': g, 't_rel_s': round(g * 0.2, 1), 'screen_time': f'08:00:{g:02d}.000',
                          'seg_id': 's0', 'tid': 1, 'x': 100 + g * 12, 'y': 150, 'w': 60, 'h': 180, 'conf': 0.88})
        for g in range(20, 28):
            boxes.append({'grid_idx': g, 't_rel_s': round(g * 0.2, 1), 'screen_time': f'08:00:{g:02d}.000',
                          'seg_id': 's0', 'tid': 2, 'x': 300 + (g - 20) * 12, 'y': 150, 'w': 60, 'h': 180, 'conf': 0.85})

        with open(os.path.join(tdir, f'boxes_{cam}.csv'), 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, ['grid_idx', 't_rel_s', 'screen_time', 'seg_id', 'tid', 'x', 'y', 'w', 'h', 'conf'])
            wr.writeheader()
            wr.writerows(boxes)

        tr1 = summarize_and_filter_tracklet(wid, site, cam, 1, 's0', [(b['grid_idx'], b['x'], b['y'], b['w'], b['h'], b['conf']) for b in boxes[:12]], 1280, 720)
        tr1['screen_start'] = '08:00:00.000'; tr1['screen_end'] = '08:00:11.000'
        tr2 = summarize_and_filter_tracklet(wid, site, cam, 2, 's0', [(b['grid_idx'], b['x'], b['y'], b['w'], b['h'], b['conf']) for b in boxes[12:]], 1280, 720)
        tr2['screen_start'] = '08:00:20.000'; tr2['screen_end'] = '08:00:27.000'
        with open(os.path.join(tdir, f'tracklets_{cam}.csv'), 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, TRACKLET_FIELDS)
            wr.writeheader()
            wr.writerows([tr1, tr2])

        va = np.zeros(512, np.float32); va[:64] = 1.0; va /= np.linalg.norm(va)
        vb = np.zeros(512, np.float32); vb[64:128] = 1.0; vb /= np.linalg.norm(vb)
        v_mix = (4 * va + 2 * vb) / np.linalg.norm(4 * va + 2 * vb)
        np.save(os.path.join(fdir, f'osnet_ain_x1_0_msmt17_{cam}.npy'), np.stack([v_mix, vb]).astype(np.float32))
        open(os.path.join(fdir, f'osnet_ain_x1_0_msmt17_{cam}_ids.txt'), 'w', encoding='utf-8').write(f"{tr1['tracklet_id']}\n{tr2['tracklet_id']}\n")

        # 6 Voronoi crops over 0..11: grid [0,2,4,7,9,11] -> intervals [(0,1),(2,3),(4,5),(6,8),(9,10),(11,11)]
        seq_meta = {
            tr1['tracklet_id']: {
                'tracklet_id': tr1['tracklet_id'], 'window_id': wid, 'cam': cam, 'tid': 1, 'n_boxes': 12, 'k': 6,
                't0': 0.0, 't1': 2.2, 'screen_start': '08:00:00', 'screen_end': '08:00:11',
                'seq_img': f'{wid}/viz/seq/{tr1["tracklet_id"]}.jpg', 'ctx_img': f'{wid}/viz/ctx/{tr1["tracklet_id"]}.jpg',
                'g_los': [0, 2, 4, 6, 9, 11], 'g_his': [1, 3, 5, 8, 10, 11],
                'grid_idxs': [0, 2, 4, 7, 9, 11], 'dts_s': [0.0, 0.4, 0.8, 1.4, 1.8, 2.2],
                'screen_times': ['08:00:00'] * 6, 'confs': [0.88] * 6,
            },
            tr2['tracklet_id']: {
                'tracklet_id': tr2['tracklet_id'], 'window_id': wid, 'cam': cam, 'tid': 2, 'n_boxes': 8, 'k': 4,
                't0': 4.0, 't1': 5.4, 'screen_start': '08:00:20', 'screen_end': '08:00:27',
                'seq_img': f'{wid}/viz/seq/{tr2["tracklet_id"]}.jpg', 'ctx_img': f'{wid}/viz/ctx/{tr2["tracklet_id"]}.jpg',
                'g_los': [20, 22, 24, 26], 'g_his': [21, 23, 25, 27],
                'grid_idxs': [20, 22, 24, 26], 'dts_s': [0.0, 0.4, 0.8, 1.2],
                'screen_times': ['08:00:20'] * 4, 'confs': [0.85] * 4,
            },
        }
        json.dump(seq_meta, open(os.path.join(tdir, f'seq_meta_{cam}.json'), 'w', encoding='utf-8'))
        json.dump({'img_w': 1280, 'img_h': 720}, open(os.path.join(tdir, f'done_{cam}.json'), 'w', encoding='utf-8'))

        # Per-crop embeddings: first 3 crops = A, crop 3 deleted, crops 4..5 = B (split before 4 -> new tracklet of boxes 9..11!)
        # Wait: boxes 9,10,11 have only 3 boxes (<5) if split at 4; use split_before=[3] + deleted=[2] -> 4..11 has 6 boxes (6..11)!
        # Let crops 0,1 = A, crop 2 = outlier deleted, crops 3,4,5 = B (covering grids 6..11 -> 6 boxes >= 5!).
        c_tids = [tr1['tracklet_id']] * 6 + [tr2['tracklet_id']] * 4
        c_embs = np.stack([va, va, vb, vb, vb, vb] + [vb] * 4, axis=0).astype(np.float32)
        c_idx = np.array(list(range(6)) + list(range(4)), dtype=np.int32)
        np.savez(os.path.join(fdir, f'osnet_crops_{cam}.npz'), embeddings=c_embs, tracklet_id=np.array(c_tids, dtype=str), crop_idx=c_idx)

        # Dummy sprite & ctx images
        sp1 = np.full((CELL_H, 6 * CELL_W, 3), 128, dtype=np.uint8)
        sp1[:, :2 * CELL_W] = 40
        cv2.imwrite(os.path.join(seq_dir, f'{tr1["tracklet_id"]}.jpg'), sp1)
        cv2.imwrite(os.path.join(strip_dir, f'{tr1["tracklet_id"]}.jpg'), np.zeros((STRIP_CELL_H, 4 * STRIP_CELL_W, 3), dtype=np.uint8))
        cv2.imwrite(os.path.join(ctx_dir, f'{tr1["tracklet_id"]}.jpg'), np.zeros((270, 960, 3), dtype=np.uint8))
        cv2.imwrite(os.path.join(seq_dir, f'{tr2["tracklet_id"]}.jpg'), np.zeros((CELL_H, 4 * CELL_W, 3), dtype=np.uint8))
        cv2.imwrite(os.path.join(strip_dir, f'{tr2["tracklet_id"]}.jpg'), np.zeros((STRIP_CELL_H, 4 * STRIP_CELL_W, 3), dtype=np.uint8))
        cv2.imwrite(os.path.join(ctx_dir, f'{tr2["tracklet_id"]}.jpg'), np.zeros((270, 960, 3), dtype=np.uint8))

        edits = {
            tr1['tracklet_id']: {'deleted_crops': [2], 'split_before': [3], 'dropped': False, 'note': 'split+del'},
            tr2['tracklet_id']: {'deleted_crops': [], 'split_before': [], 'dropped': True, 'note': 'not worker'},
        }
        # Test idempotency across two runs!
        for _run in range(2):
            rep = apply_camera_edits(wid, site, cam, edits, data_root=droot, feat_root=froot)
            assert len(rep) == 2
            F_out = np.load(os.path.join(fdir, f'osnet_ain_x1_0_msmt17_{cam}.npy'))
            ids_out = open(os.path.join(fdir, f'osnet_ain_x1_0_msmt17_{cam}_ids.txt'), encoding='utf-8').read().split()
            tr_out = list(csv.DictReader(open(os.path.join(tdir, f'tracklets_{cam}.csv'), encoding='utf-8-sig')))
            bx_out = list(csv.DictReader(open(os.path.join(tdir, f'boxes_{cam}.csv'), encoding='utf-8-sig')))
            assert len(tr_out) == 2  # orig split part 0 (4 boxes: 0..3) + child part 1 (6 boxes: 6..11); t2 dropped
            assert len(bx_out) == 10  # 4 + 6 = 10 remaining boxes
            assert len(ids_out) == 1 and ids_out[0] == f'{wid}__{cam}__t00003'
            assert F_out.shape == (1, 512) and float(F_out[0] @ vb) > 0.999, F_out[0] @ vb
            child_sp = cv2.imread(os.path.join(seq_dir, f'{ids_out[0]}.jpg'))
            assert child_sp.shape == (CELL_H, 3 * CELL_W, 3), child_sp.shape
            assert os.path.isfile(os.path.join(ctx_dir, f'{ids_out[0]}.jpg'))
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--selftest']:
        selftest()
    else:
        main(a[0], rebuild_matcher='--rebuild-matcher' in a)
