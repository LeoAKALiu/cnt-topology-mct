"""Check whether small thermal JPEGs are blank frames (size is only a proxy).
Usage: python -P thermal_blank_check.py <cam_dir> [...]
Per cam: count thermal files <=13000 B, decode up to 5 of them spread over time plus the 3
smallest files above 13000 B, print max pixel value and mean; list runs of small frames.
"""
import os, sys
from PIL import Image, ImageStat

for cam in sys.argv[1:]:
    d = os.path.join(cam, 'thermal')
    sizes = sorted((e.name, e.stat().st_size) for e in os.scandir(d) if e.name.endswith('.jpg'))
    small = [n for n, s in sizes if s <= 13000]
    runs, start, prev = [], None, None
    for n in small:  # contiguous frame runs, e.g. 3600-3700
        i = int(n[:-4])
        if prev is None or i != prev + 1:
            if start is not None: runs.append((start, prev))
            start = i
        prev = i
    if start is not None: runs.append((start, prev))
    above = sorted((s, n) for n, s in sizes if s > 13000)[:3]
    picks = [small[i * (len(small) - 1) // 4] for i in range(5)] if len(small) >= 5 else small
    print(f'{cam[-12:]} thermal={len(sizes)} le13000={len(small)} runs={runs[:8]}{"..." if len(runs) > 8 else ""}')
    for n in picks + [n for _, n in above]:
        with Image.open(os.path.join(d, n)) as im:
            g = im.convert('L')
            print(f'   {n} {os.path.getsize(os.path.join(d, n))}B max={g.getextrema()[1]} mean={ImageStat.Stat(g).mean[0]:.1f}')
