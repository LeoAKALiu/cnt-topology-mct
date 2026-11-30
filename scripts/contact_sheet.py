"""One row per extracted scene, one thumbnail per camera (rgb frame given), for eyeballing environments.
Usage: python -P contact_sheet.py <MTMMC_root> <out.jpg> [frame=003681]
Output stays local (data/): the user agreement forbids redistributing dataset imagery.
"""
import os, sys
from PIL import Image, ImageDraw

root, out = sys.argv[1], sys.argv[2]
frame = (sys.argv[3] if len(sys.argv) > 3 else '003681') + '.jpg'
W, H, LAB = 160, 90, 60
rows = []
for split in ('train', 'val'):
    for s in sorted(os.listdir(os.path.join(root, split))):
        cam_root = os.path.join(root, split, s, s)
        if os.path.isdir(cam_root):
            rows.append((f'{split}/{s}', cam_root, sorted(c for c in os.listdir(cam_root) if c[0] == 'c' and c[1:].isdigit())))
ncol = max(len(c) for _, _, c in rows)
sheet = Image.new('RGB', (LAB + ncol * W, len(rows) * H), 'white')
d = ImageDraw.Draw(sheet)
for r, (name, cam_root, cams) in enumerate(rows):
    d.text((2, r * H + 40), name, fill='black')
    for c, cam in enumerate(cams):
        with Image.open(os.path.join(cam_root, cam, 'rgb', frame)) as im:
            im.draft('RGB', (W * 2, H * 2))  # JPEG DCT downscale, avoids full decode
            sheet.paste(im.convert('RGB').resize((W, H)), (LAB + c * W, r * H))
        d.text((LAB + c * W + 2, r * H + 2), cam, fill='yellow')
sheet.save(out, quality=85)
print(out, sheet.size, [r[0] for r in rows])
