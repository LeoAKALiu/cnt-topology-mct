"""Visual check that a gt.txt id is the same person across cameras.
Usage: python -P gt_id_crops.py <scene_cam_root> <out.jpg> [n_ids=4] [n_cams=6]
  scene_cam_root = .../train/s01/s01 (contains cXX/gt/gt.txt and cXX/rgb)
Picks the ids seen in the most cameras; per (id, cam) crops the box at the median frame.
Output stays local (data/), not for redistribution.
"""
import os, sys
from collections import defaultdict
from PIL import Image, ImageDraw

root, out = sys.argv[1], sys.argv[2]
n_ids = int(sys.argv[3]) if len(sys.argv) > 3 else 4
n_cams = int(sys.argv[4]) if len(sys.argv) > 4 else 6
occ = defaultdict(lambda: defaultdict(list))  # id -> cam -> [(frame, box)]
for cam in sorted(c for c in os.listdir(root) if c.startswith('c')):
    p = os.path.join(root, cam, 'gt', 'gt.txt')
    for line in open(p, encoding='utf-8'):
        f = line.strip().split(',')
        if len(f) >= 6:
            occ[int(f[1])][cam].append((int(f[0]), *map(float, f[2:6])))
ids = sorted(occ, key=lambda i: -len(occ[i]))[:n_ids]
TH, TW = 200, 100
sheet = Image.new('RGB', (60 + n_cams * TW, n_ids * TH), 'white')
d = ImageDraw.Draw(sheet)
for r, i in enumerate(ids):
    d.text((2, r * TH + 90), f'id {i}', fill='black')
    for c, cam in enumerate(sorted(occ[i], key=lambda k: -len(occ[i][k]))[:n_cams]):
        inside = [b for b in occ[i][cam] if b[1] >= 0 and b[2] >= 0 and b[1] + b[3] <= 1920 and b[2] + b[4] <= 1080]
        boxes = sorted(inside or occ[i][cam], key=lambda b: -b[4] * b[3])  # largest fully in-frame box = clearest view
        fr, x, y, w, h = boxes[0]
        with Image.open(os.path.join(root, cam, 'rgb', f'{fr:06d}.jpg')) as im:
            crop = im.crop((int(x), int(y), int(x + w), int(y + h))).convert('RGB')
        crop.thumbnail((TW, TH))
        sheet.paste(crop, (60 + c * TW, r * TH))
        d.text((60 + c * TW + 2, r * TH + 2), f'{cam} f{fr}', fill='red')
sheet.save(out, quality=90)
print(out, 'ids', ids, {i: len(occ[i]) for i in ids})
