"""M1b.6-7: copy CoWs 2 (178 MB of crops) to data/CoWs, verify, sha256, and (re)write its rows in data_role_manifest.csv.

Usage: python -P cows_register.py            (idempotent: existing dataset=CoWs rows are replaced)
       python -P cows_register.py --selftest
site_id = camera group linked by shared worker ids (G1..G3; real site names unknown, see reports/CoWs_inventory_*.md).
source_sha256 per camera = sha256 of the sorted checksum lines of that camera's crops (same rule as verify_copy.py).
"""
import csv, hashlib, os, re, subprocess, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_copy import listing, sha256  # noqa: E402

SRC = r'F:\NAS_STORAGE\论文与课题\论文备份\第2章重识别与跟踪数据\CoWs 2'
ROOT = r'D:\cnt-exp'
DST = os.path.join(ROOT, 'data', 'CoWs')
MAN = os.path.join(ROOT, 'manifests', 'data_role_manifest.csv')
NAME = re.compile(r'(\d+)/(c\d+)/\1_\2_(\d+)\.jpg')


def camera_groups(rels):
    """Union cameras that share a worker id -> {cam: 'G<k>'}, groups numbered by smallest camera id."""
    par = {}

    def find(x):
        par.setdefault(x, x)
        while par[x] != x:
            x = par[x]
        return x
    by_id = defaultdict(set)
    for r in rels:
        pid, cam, _ = NAME.fullmatch(r).groups()
        by_id[pid].add(cam)
    for cams in by_id.values():
        cs = sorted(cams)
        for c in cs:
            par[find(c)] = find(cs[0])
    comps = defaultdict(list)
    for c in par:
        comps[find(c)].append(c)
    return {c: f'G{k}' for k, cs in enumerate(sorted(map(sorted, comps.values())), 1) for c in cs}


def main():
    rc = subprocess.run(['robocopy', SRC, DST, '*.jpg', '/S', '/NDL', '/NFL', '/NP', '/MT:8', '/R:2', '/W:5',
                         f'/UNILOG:{os.path.join(ROOT, "manifests", "copy_CoWs_robocopy.log")}'], capture_output=True).returncode
    if rc >= 8:
        sys.exit(f'robocopy failed rc={rc}')
    s, d = listing(SRC), listing(DST)
    if s != d:
        sys.exit(f'copy mismatch: {len(set(s) ^ set(d))} paths differ, {sum(s.get(k) != v for k, v in d.items())} sizes')
    rels = sorted(d)
    bad = [r for r in rels if not NAME.fullmatch(r)]
    if bad:
        sys.exit(f'unexpected names: {bad[:5]}')
    lines = [f'{sha256(os.path.join(DST, r))}  {r}\n' for r in rels]
    with open(os.path.join(ROOT, 'manifests', 'CoWs_files.sha256'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.writelines(lines)
    per_cam = defaultdict(list)
    for r, line in zip(rels, lines):
        per_cam[r.split('/')[1]].append(line)
    group = camera_groups(rels)
    with open(MAN, encoding='utf-8', newline='') as fh:
        rd = csv.DictReader(fh)
        fields, rows = rd.fieldnames, [r for r in rd if r['dataset'] != 'CoWs']
    for cam in sorted(per_cam):
        rows.append({**{f: '' for f in fields}, 'dataset': 'CoWs', 'release': 'CoWs 2 (NAS backup, crops only)',
                     'site_id': f'CoWs-{group[cam]}', 'recording_group_id': f'CoWs-{group[cam]}', 'camera_id': cam,
                     'role': 'reid-only', 'clock_reference': 'unknown', 'source_fps': 'unknown',
                     'media_path': os.path.join(SRC, ''), 'annotation_path': 'filename WorkerID_CameraID_FrameNumber.jpg',
                     'source_sha256': hashlib.sha256(''.join(per_cam[cam]).encode()).hexdigest(),
                     'exclusion_reason': 'no boxes/frames/timestamps: not usable for MTMC or topology'})
    with open(MAN, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)
    print({'files': len(rels), 'bytes': sum(d.values()), 'cameras': len(per_cam), 'groups': dict(sorted(group.items()))})


def selftest():
    g = camera_groups(['001/c06/001_c06_1.jpg', '001/c09/001_c09_2.jpg', '002/c09/002_c09_3.jpg', '002/c07/002_c07_4.jpg',
                       '003/c18/003_c18_5.jpg', '003/c20/003_c20_6.jpg'])
    assert g == {'c06': 'G1', 'c07': 'G1', 'c09': 'G1', 'c18': 'G2', 'c20': 'G2'}, g
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main()
