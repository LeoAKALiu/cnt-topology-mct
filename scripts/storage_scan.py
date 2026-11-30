"""Read-only size scan of the MTMMC tree (file sizes from directory listings only).
Usage: python -P storage_scan.py <MTMMC_root> <out_csv>
Per scene: tar size, and for extracted folders the bytes of rgb / thermal / gt / other.
Also prints top-level file sizes, NAS total, and free space on D:.
"""
import csv, os, re, shutil, sys
from concurrent.futures import ThreadPoolExecutor


def du(path):
    tot = {'rgb': 0, 'thermal': 0, 'gt': 0, 'other': 0, 'files': 0}
    stack = [path]
    while stack:
        for e in os.scandir(stack.pop()):
            if e.is_dir():
                stack.append(e.path)
            else:
                m = re.search(r'[\\/](rgb|thermal|gt)[\\/][^\\/]+$', e.path)
                tot[m.group(1) if m else 'other'] += e.stat().st_size
                tot['files'] += 1
    return tot


root, out = sys.argv[1], sys.argv[2]
rows, top = [], {}
for e in os.scandir(root):
    if e.is_file():
        top[e.name] = e.stat().st_size
jobs = []
for split in ('train', 'val'):
    sp = os.path.join(root, split)
    names = os.listdir(sp)
    for s in sorted({n[:-4] if n.endswith('.tar') else n for n in names if re.fullmatch(r's\d+(\.tar)?', n)}):
        tar = os.path.join(sp, s + '.tar')
        d = os.path.join(sp, s)
        jobs.append((split, s, os.path.getsize(tar) if os.path.exists(tar) else 0, d if os.path.isdir(d) else None))
with ThreadPoolExecutor(4) as ex:
    sizes = list(ex.map(lambda j: du(j[3]) if j[3] else None, jobs))
for (split, s, tar, d), sz in zip(jobs, sizes):
    rows.append({'split': split, 'scene': s, 'tar_bytes': tar, 'extracted': bool(d),
                 **({f'{k}_bytes' if k != 'files' else 'files': v for k, v in sz.items()} if sz else {})})
    print(rows[-1], flush=True)
with open(out, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
    w.writeheader(); w.writerows(rows)
ext = sum(sum(r.get(k, 0) for k in ('rgb_bytes', 'thermal_bytes', 'gt_bytes', 'other_bytes')) for r in rows)
tars = sum(r['tar_bytes'] for r in rows)
print('top-level files', top)
print(f'NAS MTMMC total = top {sum(top.values())} + tars {tars} + extracted {ext} = {sum(top.values()) + tars + ext} bytes')
u = shutil.disk_usage('D:\\')
print(f'D: total {u.total} used {u.used} free {u.free}')
