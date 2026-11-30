"""Step 1: Freeze confirmed 3-site camera/window roster, record Suhexi tower audit, and generate blind tower sheet.

Usage:
  PYTHONPATH=src python -P scripts/site_dataset/roster_v2.py --selftest
  PYTHONPATH=src python -P scripts/site_dataset/roster_v2.py
"""
import csv
import datetime as dt
import json
import os
import sys

import numpy as np

from site_dataset import (
    FMT,
    JINAN_EXCLUDED_INDOOR,
    JINAN_LABELS_CN,
    REPORTS_V1_DIR,
    SHEETS_DIR,
    SUHEXI_EXCLUDED_WALL,
    SUHEXI_TOWER_AUDIT,
    WINDOWS,
    XIAN_EXCLUDED_WINDOWS,
    XIAN_LABELS_CN,
)

# Also import read_settled only inside generate_tower_sheet so selftest works cleanly
INV_SCRIPTS_DIR = r'D:\cnt-exp\scripts\video_inventory'
FONT = r'C:\Windows\Fonts\msyh.ttc'


def cam_label_for(site, cam, window_id, cam_meta_row):
    if site == 'suhexi':
        parts = [cam_meta_row.get('alias_cXX', ''), cam_meta_row.get('cam_name_meta', ''), cam_meta_row.get('zone_meta', '')]
        txt = ' | '.join(p for p in parts if p)
        return txt or cam
    if site == 'xian':
        if cam == 'AD3361863':
            return '北侧道路(1080p)' if window_id == 'xian_20231217' else '西侧道路(720p)'
        return XIAN_LABELS_CN.get(cam, cam)
    if site == 'jinan_ch':
        return JINAN_LABELS_CN.get(cam, cam)
    return cam


def build_roster(files_rows, cam_rows):
    """Build deterministic active (25) + excluded (22) roster rows from v1 manifests."""
    cam_meta = {(r['window_id'], r['camera']): r for r in cam_rows}
    by_site_cam = {}
    for r in files_rows:
        by_site_cam.setdefault((r['site'], r['camera']), []).append(r)

    roster = []
    active_files = set()
    for w in WINDOWS:
        wid, site, date_s = w['window_id'], w['site'], w['date']
        for cam in w['cameras']:
            cfiles = sorted(by_site_cam.get((site, cam), []), key=lambda x: x['parsed_start'])
            if site == 'xian':
                cfiles = [f for f in cfiles if f['parsed_start'].startswith(date_s)]
            elif site == 'suhexi':
                cfiles = [f for f in cfiles if f['layer'] == 'ground_selected' and f['parsed_start'].startswith(date_s)]
            elif site == 'jinan_ch':
                cfiles = [f for f in cfiles if f['layer'] == 'ground_selected']
            assert cfiles, f'no files matched for {wid} {cam}'
            for f in cfiles:
                assert not f['full_path'].lower().endswith('.tmp')
                active_files.add((site, cam, f['rel_path']))
            cm = cam_meta.get((wid, cam), {})
            label_cn = cam_label_for(site, cam, wid, cm)
            note = ''
            if site == 'xian' and cam == 'AD3361863':
                note = 'check_view_consistency_1217_north_1080p_vs_1224_west_720p'
            elif site == 'suhexi' and cam in ('L32858679', 'L32858681'):
                note = 'west_wall_0det_in_v1_scan_retained_for_full_5fps_scan'
            roster.append({
                'window_id': wid,
                'site': site,
                'camera': cam,
                'status': 'active',
                'win_start': w['win_start'],
                'win_end': w['win_end'],
                'cam_label_cn': label_cn,
                'alias_cXX': cm.get('alias_cXX', ''),
                'resolution': f"{cfiles[0]['width']}x{cfiles[0]['height']}",
                'n_files': len(cfiles),
                'files_json': json.dumps([
                    {'rel_path': f['rel_path'], 'full_path': f['full_path'],
                     'parsed_start': f['parsed_start'], 'duration_s': f['duration_s'],
                     'container': f['container'], 'codec': f['codec'], 'fps': f['fps']}
                    for f in cfiles
                ], ensure_ascii=False),
                'selection_reason': 'user_confirmed_v2',
                'notes': note,
            })

    # Explicit exclusions for provenance transparency
    for cam in sorted(SUHEXI_EXCLUDED_WALL):
        cm = cam_meta.get(('suhexi_20231216', cam), {})
        cfiles = by_site_cam.get(('suhexi', cam), [])
        roster.append({
            'window_id': 'suhexi_20231216',
            'site': 'suhexi',
            'camera': cam,
            'status': 'excluded',
            'win_start': '2023-12-16 16:07:10',
            'win_end': '2023-12-16 16:37:00',
            'cam_label_cn': cam_label_for('suhexi', cam, 'suhexi_20231216', cm),
            'alias_cXX': cm.get('alias_cXX', ''),
            'resolution': f"{cfiles[0]['width']}x{cfiles[0]['height']}" if cfiles else '',
            'n_files': len(cfiles),
            'files_json': json.dumps([{'rel_path': f['rel_path'], 'full_path': f['full_path']} for f in cfiles], ensure_ascii=False),
            'selection_reason': 'excluded_wall_view',
            'notes': 'User confirmed camera tilted onto wall with zero workers',
        })

    seen_tower = set()
    for row in SUHEXI_TOWER_AUDIT:
        cam = row['camera']
        if cam in seen_tower:
            continue
        seen_tower.add(cam)
        tfiles = [r for r in SUHEXI_TOWER_AUDIT if r['camera'] == cam]
        roster.append({
            'window_id': 'suhexi_tower_audit',
            'site': 'suhexi',
            'camera': cam,
            'status': 'excluded',
            'win_start': '2023-12-16 16:07:10',
            'win_end': '2023-12-16 16:37:00',
            'cam_label_cn': row['cam_name'],
            'alias_cXX': row['alias_cXX'],
            'resolution': '',
            'n_files': len(tfiles),
            'files_json': json.dumps([{'rel_path': x['rel_path'], 'date': x['date']} for x in tfiles], ensure_ascii=False),
            'selection_reason': row['disposition'],
            'notes': row['notes'],
        })

    for cam in sorted(JINAN_EXCLUDED_INDOOR):
        cm = cam_meta.get(('jinan_20231031', cam), {})
        cfiles = [f for f in by_site_cam.get(('jinan_ch', cam), []) if f['layer'] == 'ground_selected']
        roster.append({
            'window_id': 'jinan_20231031',
            'site': 'jinan_ch',
            'camera': cam,
            'status': 'excluded',
            'win_start': '2023-10-31 08:00:00',
            'win_end': '2023-10-31 09:00:00',
            'cam_label_cn': cam_label_for('jinan_ch', cam, 'jinan_20231031', cm),
            'alias_cXX': cm.get('alias_cXX', ''),
            'resolution': f"{cfiles[0]['width']}x{cfiles[0]['height']}" if cfiles else '',
            'n_files': len(cfiles),
            'files_json': json.dumps([{'rel_path': f['rel_path'], 'full_path': f['full_path']} for f in cfiles], ensure_ascii=False),
            'selection_reason': 'excluded_indoor_non_worker_no_ppe',
            'notes': 'User confirmed indoor project office view capturing non-PPE staff/visitors outside worker research scope',
        })

    for xw in XIAN_EXCLUDED_WINDOWS:
        wid, date_s = xw['window_id'], xw['date']
        for cam in xw['cameras']:
            cm = cam_meta.get((wid, cam), {})
            cfiles = [f for f in by_site_cam.get(('xian', cam), []) if f['parsed_start'].startswith(date_s)]
            roster.append({
                'window_id': wid,
                'site': 'xian',
                'camera': cam,
                'status': 'excluded',
                'win_start': xw['win_start'],
                'win_end': xw['win_end'],
                'cam_label_cn': cam_label_for('xian', cam, wid, cm),
                'alias_cXX': cm.get('alias_cXX', ''),
                'resolution': f"{cfiles[0]['width']}x{cfiles[0]['height']}" if cfiles else '',
                'n_files': len(cfiles),
                'files_json': json.dumps([{'rel_path': f['rel_path'], 'full_path': f['full_path']} for f in cfiles], ensure_ascii=False),
                'selection_reason': 'excluded_plan_b_single_window_control',
                'notes': 'Plan B retains xian_20231218 (7 steady cameras) as isolated high-workface specificity control',
            })
    return roster, len(active_files)


def generate_suhexi_tower_sheet(files_rows, out_path):
    """Blindly render 7-tile contact sheet for Suhexi's 7 intact tower/hook cameras at 2023-12-16 16:22:30."""
    import cv2
    from PIL import Image, ImageDraw, ImageFont
    if INV_SCRIPTS_DIR not in sys.path:
        sys.path.insert(0, INV_SCRIPTS_DIR)
    from inventory import read_settled

    target = dt.datetime(2023, 12, 16, 16, 22, 30)
    tower_1216 = [r for r in files_rows if r['site'] == 'suhexi' and r['layer'] == 'tower_excluded' and r['parsed_start'].startswith('2023-12-16')]
    tower_1216.sort(key=lambda r: r['camera'])
    audit_by_cam = {x['camera']: x for x in SUHEXI_TOWER_AUDIT if x['date'] == '2023-12-16'}
    W, H, L = 480, 270, 56
    ncol = 4
    nrow = -(-len(tower_1216) // ncol)
    sheet = Image.new('RGB', (ncol * W, nrow * (H + L) + 46), 'white')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(FONT, 16) if os.path.exists(FONT) else ImageFont.load_default()
    draw.text((8, 10), f'suhexi (7 intact tower/hook cams, EXCLUDED low workers) | t={target:%Y-%m-%d %H:%M:%S}', fill='black', font=font)
    for idx, r in enumerate(tower_1216):
        cam = r['camera']
        s = dt.datetime.strptime(r['parsed_start'], FMT)
        off_s = max(5.0, (target - s).total_seconds())
        cap = cv2.VideoCapture(r['full_path'])
        cap.set(cv2.CAP_PROP_POS_MSEC, off_s * 1000.0)
        im = read_settled(cap)
        cap.release()
        x, y = (idx % ncol) * W, 46 + (idx // ncol) * (H + L)
        if im is not None:
            sheet.paste(Image.fromarray(im[:, :, ::-1]).resize((W - 4, H)), (x + 2, y))
        else:
            draw.text((x + 12, y + 120), 'decode failed', fill='red', font=font)
        au = audit_by_cam.get(cam, {})
        alias = f"({r['alias_cXX']}) " if r.get('alias_cXX') else ''
        draw.text((x + 4, y + H + 2), f"{cam} {alias}{r['cam_name_meta']}", fill='black', font=font)
        draw.text((x + 4, y + H + 24), f"30-min scan: p0.3 mean={au.get('mean_p03', 0):.2f} nz={au.get('nz_p03', 0)}/30", fill='#a00000', font=font)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sheet.save(out_path, quality=88)
    assert os.path.isfile(out_path) and os.path.getsize(out_path) > 10000


def main(skip_sheet=False):
    files_csv = os.path.join(REPORTS_V1_DIR, 'files_manifest_v1.csv')
    cams_csv = os.path.join(REPORTS_V1_DIR, 'cameras_manifest_v1.csv')
    files_rows = list(csv.DictReader(open(files_csv, encoding='utf-8-sig')))
    cam_rows = list(csv.DictReader(open(cams_csv, encoding='utf-8-sig')))

    tower_csv = os.path.join(REPORTS_V1_DIR, 'suhexi_tower_audit_v1.csv')
    with open(tower_csv, 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.DictWriter(f, list(SUHEXI_TOWER_AUDIT[0].keys()))
        wr.writeheader()
        wr.writerows(SUHEXI_TOWER_AUDIT)

    roster, n_active_files = build_roster(files_rows, cam_rows)
    n_active = sum(1 for r in roster if r['status'] == 'active')
    n_excluded = sum(1 for r in roster if r['status'] == 'excluded')
    assert n_active == 25, f'expected 25 active streams, got {n_active}'
    assert n_active_files == 46, f'expected 46 active files, got {n_active_files}'

    roster_csv = os.path.join(REPORTS_V1_DIR, 'roster_v2_confirmed.csv')
    with open(roster_csv, 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.DictWriter(f, list(roster[0].keys()))
        wr.writeheader()
        wr.writerows(roster)

    sheet_path = os.path.join(SHEETS_DIR, 'v1_suhexi_tower7_2023-12-16.jpg')
    if not skip_sheet:
        generate_suhexi_tower_sheet(files_rows, sheet_path)

    meta = {
        'version': 'site_dataset_v1_roster_v3',
        'generated_at': dt.datetime.now().strftime(FMT),
        'n_sites': 3,
        'n_windows': len(WINDOWS),
        'n_active_camera_window_streams': n_active,
        'n_active_video_files': n_active_files,
        'n_excluded_camera_records': n_excluded,
        'suhexi_tower_disposition': 'all_7_excluded_after_30min_scan_max_0.10_person_per_min',
        'suhexi_wall_excluded': sorted(SUHEXI_EXCLUDED_WALL),
        'xian_windows_integrated': ['xian_20231218'],
        'xian_disposition': 'plan_b_single_window_high_workface_specificity_control',
        'jinan_ch_cameras_retained': 10,
        'jinan_ch_indoor_excluded': sorted(JINAN_EXCLUDED_INDOOR),
        'adjacency_method': 'human_visual_worker_matching_induced_empirical_transition_graph',
        'ethics_consent_status': 'confirmed_by_author_20261127',
        'tower_contact_sheet': sheet_path,
    }
    meta_path = os.path.join(REPORTS_V1_DIR, 'dataset_v2_meta.json')
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f'roster_v2 ok: {n_active} active streams across {n_active_files} files, {n_excluded} excluded')
    print(f'wrote {roster_csv}, {tower_csv}, {meta_path}')


def selftest():
    assert len(SUHEXI_TOWER_AUDIT) == 10
    assert sum(len(w['cameras']) for w in WINDOWS) == 25
    files_csv = os.path.join(REPORTS_V1_DIR, 'files_manifest_v1.csv')
    cams_csv = os.path.join(REPORTS_V1_DIR, 'cameras_manifest_v1.csv')
    if os.path.isfile(files_csv) and os.path.isfile(cams_csv):
        roster, nf = build_roster(
            list(csv.DictReader(open(files_csv, encoding='utf-8-sig'))),
            list(csv.DictReader(open(cams_csv, encoding='utf-8-sig'))),
        )
        assert sum(1 for r in roster if r['status'] == 'active') == 25
        assert nf == 46
        assert sum(1 for r in roster if r['status'] == 'excluded') == 22
        for r in roster:
            if r['status'] == 'active':
                for jf in json.loads(r['files_json']):
                    assert not jf['full_path'].startswith(('F:\\tmp', 'F:/tmp'))
    assert cam_label_for('xian', 'AD3361863', 'xian_20231217', {}).startswith('北侧道路')
    assert cam_label_for('xian', 'AD3361863', 'xian_20231224', {}).startswith('西侧道路')
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--selftest' in a:
        selftest()
    else:
        main(skip_sheet='--skip-sheet' in a)
