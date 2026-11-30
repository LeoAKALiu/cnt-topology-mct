"""Build manifests/data_role_manifest.csv (one row per camera) and an empty manifests/run_manifest.csv.
Usage: python -P make_manifests.py <MTMMC_root> <manifests_dir>
Only dataset/release/site_id/recording_group_id/camera_id/source_fps/media_path/annotation_path
are filled; the rest are left empty on purpose (decided in later steps).
Paths for tar-only scenes are written as <tar>::<member path>.
"""
import csv, os, sys

DATA_COLS = ('dataset,release,site_id,recording_group_id,camera_id,role,split_block_id,start_time_s,end_time_s,'
             'clock_reference,clock_offset_s,sync_error_s,source_fps,evaluation_fps,sampling_phase,frontend_condition,'
             'media_path,annotation_path,tracklet_id_set_path,identity_set_for_audit_path,real_person_overlap_status,'
             'source_sha256,exclusion_reason').split(',')
RUN_COLS = ('run_id,experiment_group,stage,status,code_root,code_version,entry_command,environment_ref,'
            'data_manifest_sha256,config_sha256,checkpoint_sha256,frontend_sha256,gt_version,evaluator_version,'
            'evaluation_fps,aggregation_rule,seed,topology_observation_cutoff,graph_version,output_path,timing_scope,'
            'started_at,finished_at,notes').split(',')
RELEASE = 'kaist_mtmdc-1.0'  # JSON info: description=kaist_mtmdc, version=1.0, year=2022

root, out = sys.argv[1], sys.argv[2]
scenes = {(r['split'], r['scene']): r for r in csv.DictReader(open(os.path.join(out, 'inventory_scenes.csv'), encoding='utf-8'))}
rows = []
for c in csv.DictReader(open(os.path.join(out, 'inventory_cameras.csv'), encoding='utf-8')):
    s = scenes[(c['split'], c['scene'])]
    assert s['seqinfo_location'] in ('factory', 'campus') and s['seqinfo_frameRate'], s
    if c['source'] == 'dir':
        base = os.path.join(root, c['split'], c['scene'], c['scene'], c['cam'])
        media, ann = os.path.join(base, 'rgb'), os.path.join(base, 'gt', 'gt.txt')
    else:
        prefix = os.path.dirname(s['scene_files'].split(';')[0])  # e.g. 's39' from 's39/seqinfo.ini'
        tar = os.path.join(root, c['split'], c['scene'] + '.tar')
        media, ann = f'{tar}::{prefix}/{c["cam"]}/rgb', f'{tar}::{prefix}/{c["cam"]}/gt/gt.txt'
    row = dict.fromkeys(DATA_COLS, '')
    row.update(dataset='MTMMC', release=RELEASE, site_id=f'MTMMC-{s["seqinfo_location"]}',
               recording_group_id=c['scene'], camera_id=c['cam'], source_fps=s['seqinfo_frameRate'],
               media_path=media, annotation_path=ann)
    rows.append(row)
assert len(rows) == 304 and len({(r['recording_group_id'], r['camera_id']) for r in rows}) == 304
with open(os.path.join(out, 'data_role_manifest.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=DATA_COLS); w.writeheader(); w.writerows(rows)
with open(os.path.join(out, 'run_manifest.csv'), 'w', newline='', encoding='utf-8') as fh:
    csv.writer(fh).writerow(RUN_COLS)
print(len(rows), 'rows;', sum(r['site_id'] == 'MTMMC-factory' for r in rows), 'factory cameras')
print(rows[0]['media_path']); print(rows[-1]['media_path'], rows[-1]['annotation_path'])
