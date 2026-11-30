"""Join the folder/tar inventory with the JSON per-video stats.
Usage: python -P crosscheck.py <manifests_dir>
Reads inventory_cameras.csv, inventory_scenes.csv, json_{train,val}_videos.csv.
Writes camera_crosscheck.csv, scene_summary.csv and prints both as markdown.
"""
import csv, os, sys
from collections import defaultdict

m = sys.argv[1]
rd = lambda f: list(csv.DictReader(open(os.path.join(m, f), encoding='utf-8')))
inv = {(r['split'], r['scene'], r['cam']): r for r in rd('inventory_cameras.csv')}
scenes = {(r['split'], r['scene']): r for r in rd('inventory_scenes.csv')}
js = {}
for split in ('train', 'val'):
    for r in rd(f'json_{split}_videos.csv'):
        sp, sc, cam = r['name'].split('/')
        js[(sp, sc, cam)] = r

num = lambda x: int(x) if str(x).strip().lstrip('-').isdigit() else None
cams = []
for k in sorted(set(inv) | set(js)):
    i, j = inv.get(k, {}), js.get(k, {})
    n_rgb, n_th, fr = num(i.get('n_rgb')), num(i.get('n_thermal')), num(j.get('frame_range'))
    cams.append({
        'split': k[0], 'scene': k[1], 'cam': k[2], 'in_fs': bool(i), 'in_json': bool(j),
        'n_rgb': n_rgb, 'n_thermal': n_th, 'json_frame_range': fr, 'json_n_images': num(j.get('n_images')),
        'rgb_eq_thermal': n_rgb == n_th and i.get('rgb_names_eq_thermal') == 'True',
        'rgb_eq_json': n_rgb == fr == num(j.get('n_images')),
        'rgb_contiguous': i.get('rgb_contiguous'),
        'gt_lines': num(i.get('gt_lines')), 'json_n_ann': num(j.get('n_ann')),
        'gt_eq_json_ann': num(i.get('gt_lines')) == num(j.get('n_ann')),
        'gt_nids': num(i.get('gt_nids')), 'json_n_inst': num(j.get('n_instance_ids')),
        'gt_frames': f"{i.get('gt_fmin')}-{i.get('gt_fmax')}", 'json_ann_frames': f"{j.get('ann_frame_min')}-{j.get('ann_frame_max')}",
        'half_train': i.get('half_train_frames'), 'half_val': i.get('half_val_frames'),
        'thermal_le13000B': num(i.get('thermal_le13000B')), 'rgb_le13000B': num(i.get('rgb_le13000B')),
        'hdr_rgb': i.get('hdr_rgb'), 'hdr_thermal': i.get('hdr_thermal'),
    })

by_scene = defaultdict(list)
for c in cams:
    by_scene[(c['split'], c['scene'])].append(c)
summary = []
for k, cs in sorted(by_scene.items()):
    s, j0 = scenes.get(k, {}), next((js[(c['split'], c['scene'], c['cam'])] for c in cs if c['in_json']), {})
    rgb = [c['n_rgb'] for c in cs if c['n_rgb'] is not None]
    summary.append({
        'split': k[0], 'scene': k[1], 'source': s.get('source', 'MISSING'), 'json_scenario_id': j0.get('scenario_id', ''),
        'location': s.get('seqinfo_location', ''), 'fps': s.get('seqinfo_frameRate', ''), 'seqLength': s.get('seqinfo_seqLength', ''),
        'n_cams_fs': sum(c['in_fs'] for c in cs), 'n_cams_json': sum(c['in_json'] for c in cs),
        'cams_rgb_thermal_gt': s.get('cams_with_rgb_thermal_gt', ''),
        'frames_per_cam': f'{min(rgb)}-{max(rgb)}' if rgb else '', 'total_rgb': sum(rgb),
        'all_rgb_eq_thermal': all(c['rgb_eq_thermal'] for c in cs), 'all_rgb_eq_json': all(c['rgb_eq_json'] for c in cs),
        'all_gt_eq_json_ann': all(c['gt_eq_json_ann'] for c in cs),
        'gt_boxes': sum(c['gt_lines'] or 0 for c in cs), 'gt_ids': s.get('gt_unique_ids', ''),
        'ids_2plus_cams': s.get('ids_in_2plus_cams', ''), 'max_cams_per_id': s.get('max_cams_per_id', ''),
        'thermal_le13000B': sum(c['thermal_le13000B'] or 0 for c in cs), 'error': s.get('error', ''),
    })


def dump(name, rows):
    with open(os.path.join(m, name), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def md(rows, cols):
    print('| ' + ' | '.join(cols) + ' |\n|' + '---|' * len(cols))
    for r in rows:
        print('| ' + ' | '.join(str(r[c]) for c in cols) + ' |')


dump('camera_crosscheck.csv', cams)
dump('scene_summary.csv', summary)
md(summary, list(summary[0]))
bad = [c for c in cams if not (c['in_fs'] and c['in_json'] and c['rgb_eq_thermal'] and c['rgb_eq_json'] and c['gt_eq_json_ann']
                               and c['rgb_contiguous'] == 'True')]
print(f'\n{len(cams)} cameras, {len(bad)} with any mismatch:')
if bad:
    md(bad, ['split', 'scene', 'cam', 'n_rgb', 'n_thermal', 'json_frame_range', 'rgb_contiguous', 'gt_lines', 'json_n_ann'])
fr = sorted({(c['split'], c['scene'], c['n_rgb']) for c in cams})
print('\nframes per camera by scene:', {f'{a}/{b}': sorted({c['n_rgb'] for c in by_scene[(a, b)]}) for a, b, _ in fr})
