"""Verify a local scene copy against the NAS source and record checksums.

Usage: python -P verify_copy.py <src_scene_cam_root> <dst_scene_cam_root> <scene> <manifest_csv> <sha_out>
       python -P verify_copy.py --selftest
  e.g. src = <NAS>/train/s01/s01, dst = D:/cnt-exp/data/MTMMC/train/s01/s01, scene = s01
1. Compare relative paths + sizes of every file except thermal/ (source side: directory listing only).
2. sha256 every copied file -> <sha_out> (sha256sum format, '/' paths relative to dst).
3. Per camera, source_sha256 = sha256 of that camera's sorted checksum lines for rgb/*.jpg and gt/gt.txt;
   written into the <manifest_csv> rows whose recording_group_id == scene.
shortcut: hashes are computed on the copy, trusting equal size + robocopy success; re-hash the NAS side
if a byte-level guarantee against the source is ever needed.
"""
import csv, hashlib, os, re, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor


def listing(root):
    out, stack = {}, ['']
    while stack:
        rel = stack.pop()
        for e in os.scandir(os.path.join(root, rel)):
            r = f'{rel}/{e.name}' if rel else e.name
            if e.is_dir():
                if e.name != 'thermal':
                    stack.append(r)
            else:
                out[r] = e.stat().st_size  # cached from the listing on Windows
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        while b := fh.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def run(src, dst, scene, manifest, sha_out):
    s, d = (src if isinstance(src, dict) else listing(src)), listing(dst)  # dict = {rel: size} from a tar index
    missing, extra = sorted(set(s) - set(d)), sorted(set(d) - set(s))
    size_diff = sorted(r for r in set(s) & set(d) if s[r] != d[r])
    if missing or extra or size_diff:
        sys.exit(f'copy mismatch: missing {len(missing)} {missing[:5]}, extra {len(extra)} {extra[:5]}, '
                 f'size differs {len(size_diff)} {size_diff[:5]}')
    rels = sorted(d)
    with ThreadPoolExecutor(8) as ex:
        hashes = dict(zip(rels, ex.map(lambda r: sha256(os.path.join(dst, r)), rels)))
    lines = [f'{hashes[r]}  {r}\n' for r in rels]
    with open(sha_out, 'w', encoding='utf-8', newline='\n') as fh:
        fh.writelines(lines)
    per_cam = {}
    for r, line in zip(rels, lines):
        m = re.fullmatch(r'(c\d+)/(rgb/[^/]+\.jpg|gt/gt\.txt)', r)
        if m:
            per_cam.setdefault(m.group(1), []).append(line)
    cam_sha = {c: hashlib.sha256(''.join(v).encode()).hexdigest() for c, v in per_cam.items()}
    with open(manifest, encoding='utf-8', newline='') as fh:
        rd = csv.DictReader(fh)
        fields, rows = rd.fieldnames, list(rd)
    hit = 0
    for row in rows:
        if row['recording_group_id'] == scene and row['camera_id'] in cam_sha:
            row['source_sha256'] = cam_sha[row['camera_id']]; hit += 1
    if hit != len(cam_sha):
        sys.exit(f'manifest rows updated {hit} != cameras {len(cam_sha)}')
    with open(manifest, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)
    return {'files': len(rels), 'bytes': sum(d.values()), 'cameras': len(cam_sha), 'manifest_rows_updated': hit}


def selftest():
    tmp = tempfile.mkdtemp()
    try:
        src, dst = os.path.join(tmp, 'src'), os.path.join(tmp, 'dst')
        for root, files in ((src, {'seqinfo.ini': b'x', 'c01/rgb/000000.jpg': b'ab', 'c01/gt/gt.txt': b'0,1,1,1,1,1\n',
                                   'c01/thermal/000000.jpg': b'zz'}),
                            (dst, {'seqinfo.ini': b'x', 'c01/rgb/000000.jpg': b'ab', 'c01/gt/gt.txt': b'0,1,1,1,1,1\n'})):
            for rel, data in files.items():
                os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
                open(os.path.join(root, rel), 'wb').write(data)
        man = os.path.join(tmp, 'm.csv')
        open(man, 'w', encoding='utf-8').write('recording_group_id,camera_id,source_sha256\ns00,c01,\ns01,c01,\n')
        r = run(src, dst, 's00', man, os.path.join(tmp, 'sha.txt'))
        assert r == {'files': 3, 'bytes': 1 + 2 + 12, 'cameras': 1, 'manifest_rows_updated': 1}, r
        rows = list(csv.DictReader(open(man, encoding='utf-8')))
        expect = hashlib.sha256(''.join(sorted(f'{hashlib.sha256(b).hexdigest()}  {p}\n' for p, b in
                                               (('c01/gt/gt.txt', b'0,1,1,1,1,1\n'), ('c01/rgb/000000.jpg', b'ab')))).encode()).hexdigest()
        assert rows[0]['source_sha256'] == expect and rows[1]['source_sha256'] == '', rows
        open(os.path.join(dst, 'c01/rgb/000000.jpg'), 'wb').write(b'abc')  # size change must be caught
        try:
            run(src, dst, 's00', man, os.path.join(tmp, 'sha.txt')); raise AssertionError('mismatch not detected')
        except SystemExit as e:
            assert 'size differs 1' in str(e), e
    finally:
        shutil.rmtree(tmp)
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest(); sys.exit()
    print(run(*sys.argv[1:6]))
