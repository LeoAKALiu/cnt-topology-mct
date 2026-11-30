"""M1.6: write role / split_block_id / evaluation_fps / sampling_phase into data_role_manifest.csv from configs/splits.yaml.

Usage: python -P m1_fill_roles.py      (idempotent; only MTMMC rows of scenes listed in splits.yaml are touched)
"""
import csv, os

import yaml

ROOT = r'D:\cnt-exp'
MAN = os.path.join(ROOT, 'manifests', 'data_role_manifest.csv')

cfg = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'splits.yaml'), encoding='utf-8'))
role = {s.split('/')[1]: r for r, ss in cfg['scenes'].items() for s in ss}
with open(MAN, encoding='utf-8', newline='') as fh:
    rd = csv.DictReader(fh)
    fields, rows = rd.fieldnames, list(rd)
n = 0
for r in rows:
    if r['dataset'] == 'MTMMC' and r['recording_group_id'] in role:
        r.update(role=role[r['recording_group_id']], split_block_id=f"{cfg['version']}:{r['recording_group_id']}",
                 evaluation_fps=';'.join(map(str, cfg['evaluation_fps'])), sampling_phase='0')
        n += 1
assert n == 16 * len(role), n
with open(MAN, 'w', encoding='utf-8', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)
print({'rows_updated': n, 'scenes': role})
