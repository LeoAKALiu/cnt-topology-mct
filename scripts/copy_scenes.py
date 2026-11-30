"""Copy MTMMC scenes (rgb + gt + seqinfo.ini, no thermal) from the read-only NAS to D:\\cnt-exp\\data\\MTMMC.

Usage: python -P copy_scenes.py <split/scene> ...        e.g. val/s14 train/s10 val/s17
       python -P copy_scenes.py --gt-only <split/scene> ...   (dir scenes: only *.txt + seqinfo.ini)
       python -P copy_scenes.py --selftest
Extracted scenes: robocopy /MT:16 (thermal excluded), log manifests/copy_<scene>_robocopy.log (UTF-16).
Tar-only scenes: the tar is read sequentially from the NAS and only <scene>/cXX/{rgb,gt}/* and seqinfo.ini
are written locally (nothing is written or extracted on the NAS; no local tar copy is needed);
the tar's sha256 is computed on the fly -> manifests/<scene>_tar.sha256.
Then verify_copy.run (size check vs NAS listing or tar index, sha256 list, data_role_manifest source_sha256)
and frame counts vs inventory_cameras.csv. Stops before a scene if D: free space would fall below 150 GB.
"""
import csv, hashlib, os, shutil, subprocess, sys, tarfile, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_copy  # noqa: E402

NAS = r'<MTMMC_RAW_ROOT>'
ROOT = r'D:\cnt-exp'
LOCAL = os.path.join(ROOT, r'data\MTMMC')
MAN = os.path.join(ROOT, 'manifests')
MIN_FREE, EST_SCENE = 150e9, 12e9


def log(msg):
    line = f'{time.strftime("%Y-%m-%d %H:%M:%S")} {msg}'
    print(line, flush=True)
    with open(os.path.join(MAN, 'copy_progress.log'), 'a', encoding='utf-8') as fh:
        fh.write(line + '\n')


def free():
    return shutil.disk_usage(ROOT).free


class HashReader:
    def __init__(self, fh):
        self.fh, self.h = fh, hashlib.sha256()

    def read(self, n=-1):
        b = self.fh.read(n)
        self.h.update(b)
        return b


def keep(name, scene):
    parts = name.split('/')
    return (parts == [scene, 'seqinfo.ini'] or
            len(parts) == 4 and parts[0] == scene and parts[2] in ('rgb', 'gt'))


def extract_tar(tar_path, dst, scene):
    """Stream-extract the kept members into dst (= <local>/<scene>); returns ({rel: size}, tar sha256)."""
    index = {}
    with open(tar_path, 'rb') as raw:
        hr = HashReader(raw)
        with tarfile.open(fileobj=hr, mode='r|') as tf:
            for m in tf:
                if m.isfile() and keep(m.name, scene):
                    rel = m.name.split('/', 1)[1]
                    out = os.path.join(dst, rel)
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    with tf.extractfile(m) as src, open(out, 'wb') as fo:
                        shutil.copyfileobj(src, fo, 1 << 20)
                    index[rel] = m.size
        while hr.read(1 << 20):  # hash the tar padding after the last member too
            pass
    return index, hr.h.hexdigest()


def check_counts(dst, split, scene):
    inv = {r['cam']: int(r['n_rgb']) for r in csv.DictReader(open(os.path.join(MAN, 'inventory_cameras.csv'), encoding='utf-8'))
           if r['split'] == split and r['scene'] == scene}
    got = {c: len(os.listdir(os.path.join(dst, c, 'rgb'))) for c in inv}
    bad = {c: (got[c], inv[c]) for c in inv if got[c] != inv[c]}
    if bad:
        sys.exit(f'{scene}: rgb counts differ from inventory (got, inventory): {bad}')
    return sum(got.values())


def copy_scene(split, scene, gt_only=False):
    src_dir = os.path.join(NAS, split, scene, scene)
    dst = os.path.join(LOCAL, split, scene, scene)
    if not gt_only and free() - EST_SCENE < MIN_FREE:
        log(f'STOP before {scene}: free {free()/1e9:.1f} GB, would drop below 150 GB'); sys.exit(2)
    t0 = time.time()
    if os.path.isdir(src_dir):
        if gt_only:
            cmd = ['robocopy', src_dir, dst, '*.txt', 'seqinfo.ini', '/S', '/XD', 'thermal', 'rgb', '/NDL', '/NFL', '/NP', '/R:2', '/W:5']
        else:
            cmd = ['robocopy', src_dir, dst, '*.*', '/S', '/XD', 'thermal', '/NDL', '/NFL', '/NP', '/MT:16', '/R:2', '/W:5',
                   '/DCOPY:DA', '/COPY:DAT', f'/UNILOG:{os.path.join(MAN, f"copy_{scene}_robocopy.log")}']
        rc = subprocess.run(cmd, capture_output=True).returncode
        if rc >= 8:
            sys.exit(f'{scene}: robocopy failed rc={rc}')
        if gt_only:
            log(f'{scene} gt-only copied rc={rc} in {time.time()-t0:.0f}s'); return
        src = src_dir
    else:
        if gt_only:
            log(f'{scene} is tar-only, gt comes with the full extraction'); return
        src, tar_sha = extract_tar(os.path.join(NAS, split, scene + '.tar'), dst, scene)
        with open(os.path.join(MAN, f'{scene}_tar.sha256'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(f'{tar_sha}  {split}/{scene}.tar\n')
        log(f'{scene} tar sha256 {tar_sha}, {len(src)} members kept')
    n = check_counts(dst, split, scene)
    r = verify_copy.run(src, dst, scene, os.path.join(MAN, 'data_role_manifest.csv'),
                        os.path.join(MAN, f'{scene}_rgb_gt.sha256'))
    with open(os.path.join(MAN, f'verify_copy_{scene}.log'), 'w', encoding='utf-8') as fh:
        fh.write(repr(r) + '\n')
    log(f'{scene} done in {time.time()-t0:.0f}s: {r}, rgb {n}; D: free {free()/1e9:.1f} GB')


def selftest():
    tmp = tempfile.mkdtemp()
    try:
        src = os.path.join(tmp, 'src')
        files = {'s00/seqinfo.ini': b'i', 's00/c01/rgb/000000.jpg': b'ab', 's00/c01/gt/gt.txt': b'0,1\n',
                 's00/c01/thermal/000000.jpg': b'zz', 's00/c01/other.txt': b'o'}
        for rel, data in files.items():
            os.makedirs(os.path.dirname(os.path.join(src, rel)), exist_ok=True)
            open(os.path.join(src, rel), 'wb').write(data)
        tp = os.path.join(tmp, 's00.tar')
        with tarfile.open(tp, 'w') as tf:
            tf.add(os.path.join(src, 's00'), arcname='s00')
        idx, sha = extract_tar(tp, os.path.join(tmp, 'dst'), 's00')
        assert idx == {'seqinfo.ini': 1, 'c01/rgb/000000.jpg': 2, 'c01/gt/gt.txt': 4}, idx
        assert sha == hashlib.sha256(open(tp, 'rb').read()).hexdigest()
        assert verify_copy.listing(os.path.join(tmp, 'dst')) == idx
    finally:
        shutil.rmtree(tmp)
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--selftest']:
        selftest(); sys.exit()
    gt_only = '--gt-only' in a
    for s in [x for x in a if x != '--gt-only']:
        copy_scene(*s.split('/'), gt_only=gt_only)
