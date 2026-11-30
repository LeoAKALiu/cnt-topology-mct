"""Read-only inventory of the MTMMC tree on the NAS.

Usage: python -I inventory.py <MTMMC_root> <out_dir> [scene ...]
For each split/scene it uses the extracted folder if present, otherwise lists the .tar
headers (tarfile seeks past member data, so image bytes are not read). Per camera it counts
rgb/thermal jpgs by name only, parses gt/*.txt, and opens the first jpg of each modality with
PIL (header only, no pixel decode). Nothing is written under <MTMMC_root>.
"""
import csv, io, json, os, re, sys, tarfile, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image

PART = re.compile(r'(?:^|/)(s\d+)/(c\d+)/(rgb|thermal|gt)/([^/]+)$')


def parse_gt(text):
    frames, ids, ncols, n = set(), set(), set(), 0
    for line in text.splitlines():
        if not line.strip():
            continue
        f = line.split(',')
        ncols.add(len(f)); n += 1
        frames.add(int(f[0])); ids.add(int(f[1]))
    return {'lines': n, 'ncols': sorted(ncols), 'fmin': min(frames, default=None),
            'fmax': max(frames, default=None), 'nframes': len(frames), 'ids': ids}


def img_header(fp):
    with Image.open(fp) as im:  # lazy: reads the header only
        return f'{im.format}/{im.mode}/{im.size[0]}x{im.size[1]}'


def new_cam():
    return {'rgb': [], 'thermal': [], 'gt': {}, 'other': [], 'hdr': {}, 'size': {'rgb': [], 'thermal': []}}


def small_text(read, size):
    # scene-level files such as seqinfo.ini: keep content if small, else just the size
    return read().decode('utf-8', 'replace') if size < 65536 else f'<{size} bytes>'


def scan_dir(scene_dir):
    cams, extras = defaultdict(new_cam), {}
    for dirpath, dirnames, filenames in os.walk(scene_dir):
        rel = os.path.relpath(dirpath, scene_dir).replace('\\', '/')
        m = re.search(r'(c\d+)/(rgb|thermal|gt)$', rel)
        if not m:
            for fn in filenames:
                p = os.path.join(dirpath, fn)
                with open(p, 'rb') as fh:
                    extras[f'{rel}/{fn}'] = small_text(fh.read, os.path.getsize(p))
            continue
        cam, kind = cams[m.group(1)], m.group(2)
        for e in os.scandir(dirpath):  # sizes come from the listing itself on Windows
            if not e.is_file():
                continue
            fn = e.name
            if kind == 'gt':
                with open(e.path, encoding='utf-8') as fh:
                    cam['gt'][fn] = parse_gt(fh.read())
            elif fn.lower().endswith('.jpg'):
                cam[kind].append(fn); cam['size'][kind].append(e.stat().st_size)
            else:
                cam['other'].append(f'{kind}/{fn}')
        if kind != 'gt' and cam[kind]:
            cam['hdr'][kind] = img_header(os.path.join(dirpath, min(cam[kind])))
    return cams, extras


def scan_tar(tar_path):
    cams, extras = defaultdict(new_cam), {}
    with tarfile.open(tar_path, 'r:') as tf:
        for mem in tf:
            if not mem.isfile():
                continue
            m = PART.search(mem.name)
            if not m:
                extras[mem.name] = small_text(tf.extractfile(mem).read, mem.size)
                continue
            cam, kind, fn = cams[m.group(2)], m.group(3), m.group(4)
            if kind == 'gt':
                cam['gt'][fn] = parse_gt(tf.extractfile(mem).read().decode('utf-8'))
            elif fn.lower().endswith('.jpg'):
                cam[kind].append(fn); cam['size'][kind].append(mem.size)
                if kind not in cam['hdr']:  # first member seen; tar order is not sorted
                    cam['hdr'][kind] = img_header(io.BytesIO(tf.extractfile(mem).read()))
            else:
                cam['other'].append(f'{kind}/{fn}')
    return cams, extras


def summarize(split, scene, source, cams, extras=None):
    rows, id_cams = [], defaultdict(set)
    for cname in sorted(cams):
        c = cams[cname]
        rgb = {os.path.splitext(n)[0] for n in c['rgb']}
        th = {os.path.splitext(n)[0] for n in c['thermal']}
        nums = sorted(int(x) for x in rgb if x.isdigit())
        gt = c['gt'].get('gt.txt')
        if gt:
            for i in gt['ids']:
                id_cams[i].add(cname)
        ht, hv = c['gt'].get('gt_half-train.txt'), c['gt'].get('gt_half-val.txt')
        rows.append({
            'split': split, 'scene': scene, 'cam': cname, 'source': source,
            'n_rgb': len(rgb), 'n_thermal': len(th), 'rgb_names_eq_thermal': rgb == th,
            'rgb_first': nums[0] if nums else '', 'rgb_last': nums[-1] if nums else '',
            'rgb_contiguous': bool(nums) and nums[-1] - nums[0] + 1 == len(nums),
            'hdr_rgb': c['hdr'].get('rgb', ''), 'hdr_thermal': c['hdr'].get('thermal', ''),
            'rgb_min_bytes': min(c.get('size', {}).get('rgb') or [0]) or '',
            'thermal_min_bytes': min(c.get('size', {}).get('thermal') or [0]) or '',
            # shortcut: an all-black 1920x1080 jpg was 12443 B in s14/c05; size is only a proxy, decode to confirm
            'thermal_le13000B': sum(s <= 13000 for s in c.get('size', {}).get('thermal', [])),
            'rgb_le13000B': sum(s <= 13000 for s in c.get('size', {}).get('rgb', [])),
            'gt_files': ';'.join(sorted(c['gt'])),
            'gt_lines': gt['lines'] if gt else '', 'gt_cols': gt['ncols'] if gt else '',
            'gt_fmin': gt['fmin'] if gt else '', 'gt_fmax': gt['fmax'] if gt else '',
            'gt_nframes': gt['nframes'] if gt else '', 'gt_nids': len(gt['ids']) if gt else '',
            'half_train_frames': f"{ht['fmin']}-{ht['fmax']}" if ht else '',
            'half_val_frames': f"{hv['fmin']}-{hv['fmax']}" if hv else '',
            'other_files': len(c['other']),
        })
    scene_row = {
        'split': split, 'scene': scene, 'source': source, 'n_cams': len(rows),
        'cams_with_rgb_thermal_gt': sum(1 for r in rows if r['n_rgb'] and r['n_thermal'] and r['gt_lines'] != ''),
        'total_rgb': sum(r['n_rgb'] for r in rows), 'total_thermal': sum(r['n_thermal'] for r in rows),
        'gt_unique_ids': len(id_cams), 'ids_in_2plus_cams': sum(1 for v in id_cams.values() if len(v) >= 2),
        'max_cams_per_id': max((len(v) for v in id_cams.values()), default=0),
        'scene_files': ';'.join(sorted(extras or {})),
    }
    for name, text in (extras or {}).items():
        if name.endswith('seqinfo.ini'):
            for k, v in re.findall(r'^(\w+)=(.*?)\s*$', text, re.M):
                scene_row['seqinfo_' + k] = v
    return rows, scene_row


def jobs(root, only):
    for split in sorted(os.listdir(root)):
        sp = os.path.join(root, split)
        if not os.path.isdir(sp):
            continue
        names = os.listdir(sp)
        scenes = sorted({re.sub(r'\.tar$', '', n) for n in names if re.fullmatch(r's\d+(\.tar)?', n)})
        for s in scenes:
            if only and s not in only:
                continue
            if s in names and os.path.isdir(os.path.join(sp, s)):
                yield split, s, 'dir', os.path.join(sp, s)
            else:
                yield split, s, 'tar', os.path.join(sp, s + '.tar')


def run(job):
    split, scene, source, path = job
    t = time.time()
    cams, extras = scan_dir(path) if source == 'dir' else scan_tar(path)
    rows, srow = summarize(split, scene, source, cams, extras)
    srow['scan_seconds'] = round(time.time() - t)
    return rows, srow


def write_csv(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader(); w.writerows(rows)


def selftest():
    g = parse_gt('0000,063,1,2,3,4\n0001,018,1,2,3,4\n\n0001,063,1,2,3,4\n')
    assert (g['lines'], g['fmin'], g['fmax'], g['nframes'], g['ids'], g['ncols']) == (3, 0, 1, 2, {63, 18}, [6])
    rows, s = summarize('t', 's00', 'dir', {
        'c01': {'rgb': ['000000.jpg', '000001.jpg'], 'thermal': ['000000.jpg', '000001.jpg'],
                'gt': {'gt.txt': g}, 'other': [], 'hdr': {}},
        'c02': {'rgb': ['000000.jpg', '000002.jpg'], 'thermal': ['000000.jpg'],
                'gt': {'gt.txt': parse_gt('0,63,1,1,1,1\n0,5,1,1,1,1\n')}, 'other': [], 'hdr': {}}},
        {'s00/seqinfo.ini': '[Sequence]\r\nname=s00\r\nlocation=factory\r\n'})
    assert rows[0]['rgb_contiguous'] and not rows[1]['rgb_contiguous'] and not rows[1]['rgb_names_eq_thermal']
    assert (s['gt_unique_ids'], s['ids_in_2plus_cams'], s['max_cams_per_id']) == (3, 1, 2)
    assert s['seqinfo_location'] == 'factory' and s['seqinfo_name'] == 's00'
    c = new_cam(); c['rgb'] = ['000000.jpg', '000001.jpg']; c['size'] = {'rgb': [90000, 120000], 'thermal': [12443, 30000]}
    r = summarize('t', 's00', 'tar', {'c01': c})[0][0]
    assert (r['rgb_min_bytes'], r['thermal_min_bytes'], r['thermal_le13000B']) == (90000, 12443, 1)
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest(); sys.exit()
    root, out = sys.argv[1], sys.argv[2]
    todo = list(jobs(root, set(sys.argv[3:])))
    print(f'{len(todo)} scenes:', [(j[0], j[1], j[2]) for j in todo], flush=True)
    cam_rows, scene_rows = [], []
    with ThreadPoolExecutor(max_workers=4) as ex:  # I/O bound on the NAS
        futs = {ex.submit(run, j): j for j in todo}
        for f in as_completed(futs):
            j = futs[f]
            try:
                rows, srow = f.result()
            except Exception as e:  # keep other scenes' results
                rows, srow = [], {'split': j[0], 'scene': j[1], 'source': j[2], 'error': repr(e)}
            cam_rows += rows; scene_rows.append(srow)
            print(json.dumps(srow), flush=True)
    key = lambda r: (r['split'], r['scene'], r.get('cam', ''))
    write_csv(os.path.join(out, 'inventory_cameras.csv'), sorted(cam_rows, key=key))
    write_csv(os.path.join(out, 'inventory_scenes.csv'), sorted(scene_rows, key=key))
    print('done')
