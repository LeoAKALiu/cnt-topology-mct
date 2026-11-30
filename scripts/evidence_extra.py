"""Write the remaining audit evidence to one log (one JSON object per line). Read-only on the NAS.
Usage: python -P evidence_extra.py <MTMMC_root> <out_log>
 1. zip members (size, CRC32), root docx/PDF size+CRC32, PDF page count (count of /Type /Page objects)
 2. per extracted scene, from gt/gt.txt: boxes outside 1920x1080, <50% inside, coordinate extremes,
    duplicate (frame,id) rows and exact duplicate lines
 3. per extracted scene, from directory listings: jpgs <=13000 B and ==12443 B (rgb, thermal)
 4. decode up to 3 small rgb files in train/s16 c11 and c16 (max pixel, mean)
"""
import json, os, re, sys, zipfile, zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageStat

W, H, BLANK = 1920, 1080, 12443
root, out = sys.argv[1], sys.argv[2]
log = open(out, 'w', encoding='utf-8')
emit = lambda d: (log.write(json.dumps(d, ensure_ascii=False) + '\n'), log.flush(), print(json.dumps(d, ensure_ascii=False)[:300]))


def crc(path):
    c = 0
    with open(path, 'rb') as fh:
        while b := fh.read(1 << 20):
            c = zlib.crc32(b, c)
    return '0x%08x' % c


# 1. package files
z = zipfile.ZipFile(os.path.join(root, 'MTMMC-20241222T085527Z-002.zip'))
emit({'check': 'zip_members', 'members': [{'name': i.filename, 'size': i.file_size, 'crc32': '0x%08x' % i.CRC} for i in z.infolist()]})
for fn in ('MTMMC User Agreement.docx', '20241217_TongjiUniversity_LiuBo.pdf'):
    p = os.path.join(root, fn)
    d = {'check': 'root_file', 'name': fn, 'size': os.path.getsize(p), 'crc32': crc(p)}
    if fn.endswith('.pdf'):
        d['pdf_page_objects'] = len(re.findall(rb'/Type\s*/Page(?![s\w])', open(p, 'rb').read()))
    emit(d)

scenes = [(sp, s, os.path.join(root, sp, s, s)) for sp in ('train', 'val') for s in sorted(os.listdir(os.path.join(root, sp)))
          if os.path.isdir(os.path.join(root, sp, s, s))]


# 2. gt geometry + duplicates
def gt_stats(job):
    sp, s, d = job
    n = out_ = half = dup = exact = 0
    ext = [1e9, -1e9, 1e9, -1e9]
    dup_by_cam = Counter()
    for cam in sorted(c for c in os.listdir(d) if re.fullmatch(r'c\d+', c)):
        seen, lines = set(), set()
        for line in open(os.path.join(d, cam, 'gt', 'gt.txt'), encoding='utf-8'):
            p = line.strip().split(',')
            if len(p) < 6:
                continue
            f, i, (x, y, w, h) = int(p[0]), int(p[1]), map(float, p[2:6])
            n += 1
            vis = max(0, min(x + w, W) - max(x, 0)) * max(0, min(y + h, H) - max(y, 0)) / (w * h) if w * h > 0 else 0
            out_ += x < 0 or y < 0 or x + w > W or y + h > H
            half += vis < 0.5
            ext = [min(ext[0], x), max(ext[1], x + w), min(ext[2], y), max(ext[3], y + h)]
            if (f, i) in seen:
                dup += 1; dup_by_cam[cam] += 1
            seen.add((f, i))
            exact += line.strip() in lines
            lines.add(line.strip())
    return {'check': 'gt_geometry_dups', 'scene': f'{sp}/{s}', 'boxes': n, 'outside_frame': out_,
            'outside_pct': round(100 * out_ / n, 2), 'lt_half_inside': half, 'lt_half_pct': round(100 * half / n, 2),
            'min_x': round(ext[0], 1), 'max_x_plus_w': round(ext[1], 1), 'min_y': round(ext[2], 1), 'max_y_plus_h': round(ext[3], 1),
            'dup_frame_id_rows': dup, 'dup_by_cam': dict(dup_by_cam), 'exact_duplicate_lines': exact}


# 3. small files
def small_files(job):
    sp, s, d = job
    r = {'check': 'small_jpgs', 'scene': f'{sp}/{s}'}
    for mod in ('rgb', 'thermal'):
        le = eq = 0
        sizes_le = Counter()
        for cam in sorted(c for c in os.listdir(d) if re.fullmatch(r'c\d+', c)):
            for e in os.scandir(os.path.join(d, cam, mod)):
                sz = e.stat().st_size
                if sz <= 13000:
                    le += 1; eq += sz == BLANK; sizes_le[sz] += 1
        r.update({f'{mod}_le13000': le, f'{mod}_eq12443': eq, f'{mod}_other_small_sizes': dict(sizes_le.most_common(5)) if le != eq else {}})
    return r


with ThreadPoolExecutor(4) as ex:
    for res in ex.map(gt_stats, scenes):
        emit(res)
    for res in ex.map(small_files, scenes):
        emit(res)

# 4. decode s16 small rgb
for cam in ('c11', 'c16'):
    d = os.path.join(root, 'train', 's16', 's16', cam, 'rgb')
    small = sorted(e.name for e in os.scandir(d) if e.stat().st_size <= 13000)
    for fn in (small[0], small[len(small) // 2], small[-1]) if small else ():
        with Image.open(os.path.join(d, fn)) as im:
            g = im.convert('L')
            emit({'check': 'decode_small_rgb', 'file': f'train/s16/{cam}/rgb/{fn}', 'bytes': os.path.getsize(os.path.join(d, fn)),
                  'max_pixel': g.getextrema()[1], 'mean': round(ImageStat.Stat(g).mean[0], 2)})
print('done')
