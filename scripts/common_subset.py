"""Rank overlap-free camera subsets jointly over several scenes of the same camera network.
Usage: python -P common_subset.py <out_csv> <scene_cam_root>:<tag> [...]
A subset qualifies only if it is overlap-free in every scene (overlap rule from camera_pairs.py);
ranked by the minimum, over scenes, of transition edges, then total transitions.
"""
import csv, os, sys
from itertools import combinations

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -P drops the script dir
import camera_pairs as cp

out, specs = sys.argv[1], [a.rsplit(':', 1) for a in sys.argv[2:]]
scenes = []
for root, tag in specs:
    pres, _, _ = cp.load(root)
    cams = sorted({c for b in pres.values() for c in b})
    cf, ci, _ = cp.covis(pres)
    ivs = {p: [(s, e, c) for c, fr in b.items() for s, e in cp.intervals(fr)] for p, b in pres.items()}
    ov = {k for k in combinations(cams, 2) if ci.get(k, 0) >= cp.OV_IDS and cf.get(k, 0) >= cp.OV_FRAMES}
    scenes.append((tag, cams, ov, ivs))
cams = scenes[0][1]
ov_any = set().union(*(s[2] for s in scenes))
idx = {c: i for i, c in enumerate(cams)}
ind = [m for m in range(1, 1 << len(cams)) if not any(m >> idx[a] & 1 and m >> idx[b] & 1 for a, b in ov_any)]
size = max(bin(m).count('1') for m in ind)
rows = []
for m in (m for m in ind if bin(m).count('1') == size):
    sub = [c for c in cams if m >> idx[c] & 1]
    r = {'size': size, 'cameras': ' '.join(sub)}
    for tag, _, _, ivs in scenes:
        tr, _ = cp.transitions(ivs, set(sub))
        te = [(a, b) for a, b in combinations(sub, 2) if len(tr.get((a, b), [])) + len(tr.get((b, a), [])) >= cp.MIN_TRANS]
        r.update({f'{tag}_transition_edges': len(te), f'{tag}_connected': cp.connected(set(sub), te),
                  f'{tag}_transitions': sum(len(v) for v in tr.values())})
    rows.append(r)
tags = [t for t, *_ in scenes]
rows.sort(key=lambda r: (all(r[f'{t}_connected'] for t in tags), min(r[f'{t}_transition_edges'] for t in tags),
                         sum(r[f'{t}_transitions'] for t in tags)), reverse=True)
for i, r in enumerate(rows, 1):
    r['rank'] = i
with open(out, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print('overlap pairs (union):', sorted(ov_any))
for r in rows[:4]:
    print(r)
