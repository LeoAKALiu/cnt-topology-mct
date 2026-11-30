"""Decode a handful of frames to check format (not a full pass).
Usage: python -P sample_images.py <cam_dir> [<cam_dir> ...]   (cam_dir contains rgb/ and thermal/)
For each cam: frames 0, middle, last of rgb and thermal -> format, mode, size, bytes,
per-channel mean, and whether the 3 channels are identical (grayscale stored as RGB).
"""
import os, sys
from PIL import Image, ImageStat

for cam in sys.argv[1:]:
    names = sorted(os.listdir(os.path.join(cam, 'rgb')))
    for fn in (names[0], names[len(names) // 2], names[-1]):
        for mod in ('rgb', 'thermal'):
            p = os.path.join(cam, mod, fn)
            if not os.path.exists(p):
                print(cam, mod, fn, 'MISSING'); continue
            with Image.open(p) as im:
                im.load()
                bands = im.split()
                same = len(bands) == 3 and bands[0].tobytes() == bands[1].tobytes() == bands[2].tobytes()
                print(cam[-12:], mod, fn, im.format, im.mode, im.size, os.path.getsize(p), 'B',
                      'mean', [round(m, 1) for m in ImageStat.Stat(im).mean], 'channels_identical', same)
