"""Cross-camera relations from gt.txt only (global person id per scene).

Usage: python -P camera_pairs.py <scene_cam_root> <tag> <out_dir> [--subset c01,c03,...] | --selftest
  --subset: cameras for the *_subset_pairs.csv output (default: best overlap-free subset of this scene)
  scene_cam_root = .../train/s01/s01 (contains cXX/gt/gt.txt); tag e.g. s01
Assumes frame index k is the same instant in all 16 cameras (equal lengths; sync not verified).

Definitions
- presence: a gt box whose area intersects the 1920x1080 frame (fully off-frame boxes dropped);
  duplicate (frame, id) rows in one camera count once (their number is reported).
- co-visible: same id present in cameras A and B in the same frame -> overlap evidence.
  co_visible_frames = distinct frames; co_visible_id_frames = (id, frame) pairs.
- interval: frames of one id in one camera, merged when consecutive frame numbers differ by
  <= GAP (=23, i.e. at most 22 missing frames).
- transition A->B: an interval in B starts at s, and s-1 lies in no interval of another camera
  (so gaps <= 22 frames inside an interval still count as visible); the id's most recently ended
  interval (end < s) is in camera A != B; time = (s - end) / fps. Ties on end frame -> the source
  with the later start is used (count reported as tied_source). Two cameras starting on the same
  frame each get a transition (count reported as simultaneous_entry).
  (start while s-1 is inside another camera's interval = overlap hand-off, not a transition)
Relation per unordered pair: overlap if co-visible ids >= OV_IDS and distinct co-visible frames
>= OV_FRAMES (2 s), else transition if transitions (both directions) >= MIN_TRANS, else none.
Writes <out_dir>/camera_pair_<tag>_{pairs,matrix,cameras,subsets,subset_pairs}.csv
"""
import csv, os, sys
from collections import Counter, defaultdict
from itertools import combinations

FPS, GAP, W, H = 23, 23, 1920, 1080
# shortcut: fixed thresholds picked after looking at s01/s14 distributions; re-tune per site if reused
OV_IDS, OV_FRAMES, MIN_TRANS = 3, 46, 3


def load(scene_root):
    pres, dropped, dups = defaultdict(lambda: defaultdict(set)), 0, Counter()
    for cam in sorted(c for c in os.listdir(scene_root) if c[0] == 'c' and c[1:].isdigit()):
        for line in open(os.path.join(scene_root, cam, 'gt', 'gt.txt'), encoding='utf-8'):
            p = line.strip().split(',')
            if len(p) < 6:
                continue
            f, i, (x, y, w, h) = int(p[0]), int(p[1]), map(float, p[2:6])
            if min(x + w, W) <= max(x, 0) or min(y + h, H) <= max(y, 0):
                dropped += 1; continue
            if f in pres[i][cam]:
                dups[cam] += 1
            pres[i][cam].add(f)
    return pres, dropped, dups


def intervals(frames):
    fs = sorted(frames); out, s, prev = [], fs[0], fs[0]
    for f in fs[1:]:
        if f - prev > GAP:
            out.append((s, prev)); s = f
        prev = f
    return out + [(s, prev)]


def covis(pres):
    """-> (distinct co-visible frames, co-visible ids, (id, frame) pairs) per unordered pair."""
    frames, ids, idf = defaultdict(set), defaultdict(set), Counter()
    for pid, bycam in pres.items():
        at = defaultdict(list)
        for c, fr in bycam.items():
            for f in fr:
                at[f].append(c)
        for f, cs in at.items():
            for a, b in combinations(sorted(cs), 2):
                frames[(a, b)].add(f); ids[(a, b)].add(pid); idf[(a, b)] += 1
    return {k: len(v) for k, v in frames.items()}, {k: len(v) for k, v in ids.items()}, idf


def transitions(ivs_by_id, cams=None, keep=False, self_loops=False, overlap=False):
    """ivs_by_id: pid -> [(start, end, cam, *extra)]. Returns ((a,b)->[gap frames]), per-camera counters.
    keep=True: (a,b)->[(gap, previous interval, current interval)] (extra fields carry e.g. node labels).
    self_loops=True: a same-camera re-entry is also recorded as a (c, c) transition (M3 v6; the thesis excludes them).
    overlap=True: an entry made while another camera still sees the person is recorded as a transition from that camera
    (the overlapping interval that started last), gap = start - its end <= 0 (M3 v7; the thesis leaves them out)."""
    trans, per_cam = defaultdict(list), defaultdict(Counter)
    for pid, ivs in ivs_by_id.items():
        ivs = sorted(t for t in ivs if cams is None or t[2] in cams)
        if not ivs:
            continue
        per_cam[max(ivs, key=lambda t: (t[1], t[0]))[2]]['scene_exits'] += 1
        for iv in ivs:
            s, e, c = iv[:3]
            per_cam[c]['intervals'] += 1
            ov = [t for t in ivs if t[2] != c and t[0] <= s - 1 <= t[1]]
            if ov:
                per_cam[c]['entries_overlap_handoff'] += 1
                if overlap:
                    p = max(ov, key=lambda t: (t[0], t[1]))
                    trans[(p[2], c)].append((s - p[1], p, iv) if keep else s - p[1])
                continue
            prev = [t for t in ivs if t[1] < s]
            if not prev:
                per_cam[c]['scene_entries'] += 1; continue
            p = max(prev, key=lambda t: (t[1], t[0]))
            pe, pc = p[1], p[2]
            if pc == c:
                per_cam[c]['self_reentries'] += 1
                if self_loops:
                    trans[(c, c)].append((s - pe, p, iv) if keep else s - pe)
            else:
                trans[(pc, c)].append((s - pe, p, iv) if keep else s - pe)
                per_cam[c]['tied_source'] += len({t[2] for t in prev if t[1] == pe}) > 1
                per_cam[c]['simultaneous_entry'] += any(t[0] == s and t[2] != c for t in ivs)
    return trans, per_cam


def pct(xs, q):
    xs = sorted(xs); k = (len(xs) - 1) * q; i = int(k)
    return xs[i] + (xs[min(i + 1, len(xs) - 1)] - xs[i]) * (k - i)


def relation(a, b, cf, ci, trans):
    k = tuple(sorted((a, b)))
    if ci.get(k, 0) >= OV_IDS and cf.get(k, 0) >= OV_FRAMES:
        return 'overlap'
    return 'transition' if len(trans.get((a, b), [])) + len(trans.get((b, a), [])) >= MIN_TRANS else 'none'


def pair_rows(cams, cf, ci, idf, trans):
    rows = []
    for a in cams:
        for b in cams:
            if a == b:
                continue
            k, g = tuple(sorted((a, b))), [x / FPS for x in trans.get((a, b), [])]
            rows.append({'cam_a': a, 'cam_b': b, 'co_visible_frames': cf.get(k, 0), 'co_visible_ids': ci.get(k, 0),
                         'co_visible_id_frames': idf.get(k, 0),
                         'n_transitions_a_to_b': len(g),
                         **{f'gap_s_{n}': round(pct(g, q), 2) if g else '' for n, q in
                            (('min', 0), ('p10', .1), ('p25', .25), ('median', .5), ('p75', .75), ('p90', .9), ('max', 1))},
                         'relation': relation(a, b, cf, ci, trans)})
    return rows


def connected(nodes, edges):
    if not nodes:
        return False
    seen, todo = set(), [next(iter(nodes))]
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.add(n); todo += [b for a, b in edges if a == n] + [a for a, b in edges if b == n]
    return seen == set(nodes)


def subsets(cams, overlap_edges, ivs_by_id, top=5):
    """Best overlap-free camera subsets per size (sizes max..max-2), ranked by transition edges."""
    idx = {c: i for i, c in enumerate(cams)}
    bad = [(1 << idx[a]) | (1 << idx[b]) for a, b in overlap_edges]
    ind = [m for m in range(1, 1 << len(cams)) if all(m & e != e for e in bad)]
    best = max(bin(m).count('1') for m in ind)
    out = []
    for size in range(best, max(best - 3, 1), -1):
        cand = [m for m in ind if bin(m).count('1') == size]
        scored = []
        for m in cand[:5000]:  # shortcut: cap per size; fine for 16 cameras with a dense overlap graph
            sub = [c for c in cams if m >> idx[c] & 1]
            tr, _ = transitions(ivs_by_id, set(sub))
            te = [(a, b) for a, b in combinations(sub, 2) if len(tr.get((a, b), [])) + len(tr.get((b, a), [])) >= MIN_TRANS]
            scored.append((connected(set(sub), te), len(te), sum(len(v) for v in tr.values()), sub))
        scored.sort(key=lambda t: (t[0], t[1], t[2]), reverse=True)
        for rank, (conn, ne, nt, sub) in enumerate(scored[:top], 1):
            out.append({'size': size, 'rank': rank, 'n_independent_sets_of_size': len(cand), 'cameras': ' '.join(sub),
                        'transition_edges': ne, 'transition_graph_connected': conn, 'n_transitions': nt})
    return out


def write(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def run(scene_root, tag, out_dir, subset=None):
    pres, dropped, dups = load(scene_root)
    cams = sorted({c for b in pres.values() for c in b})
    if subset and not set(subset) <= set(cams):
        sys.exit(f'--subset has unknown cameras: {sorted(set(subset) - set(cams))}')
    cf, ci, idf = covis(pres)
    ivs_by_id = {pid: [(s, e, c) for c, fr in b.items() for s, e in intervals(fr)] for pid, b in pres.items()}
    trans, per_cam = transitions(ivs_by_id)
    pairs = pair_rows(cams, cf, ci, idf, trans)
    write(os.path.join(out_dir, f'camera_pair_{tag}_pairs.csv'), pairs)
    rel = {(r['cam_a'], r['cam_b']): r['relation'] for r in pairs}
    sym = {'overlap': 'O', 'transition': 'T', 'none': '-'}
    write(os.path.join(out_dir, f'camera_pair_{tag}_matrix.csv'),
          [{'cam': a, **{b: 'self' if a == b else sym[rel[(a, b)]] for b in cams}} for a in cams])
    write(os.path.join(out_dir, f'camera_pair_{tag}_cameras.csv'),
          [{'cam': c, 'ids': sum(c in b for b in pres.values()), 'person_frames': sum(len(b[c]) for b in pres.values() if c in b),
            'dup_frame_id_rows': dups[c],
            **{k: per_cam[c][k] for k in ('intervals', 'scene_entries', 'scene_exits', 'entries_overlap_handoff',
                                          'self_reentries', 'tied_source', 'simultaneous_entry')},
            'n_overlap_partners': sum(rel[(c, b)] == 'overlap' for b in cams if b != c),
            'n_transition_partners': sum(rel[(c, b)] == 'transition' for b in cams if b != c)} for c in cams])
    ov = [(a, b) for a, b in combinations(cams, 2) if rel[(a, b)] == 'overlap']
    subs = subsets(cams, ov, ivs_by_id)
    write(os.path.join(out_dir, f'camera_pair_{tag}_subsets.csv'), subs)
    top = subset or subs[0]['cameras'].split()
    tr_sub, _ = transitions(ivs_by_id, set(top))
    write(os.path.join(out_dir, f'camera_pair_{tag}_subset_pairs.csv'), pair_rows(top, cf, ci, idf, tr_sub))
    n_un = len(cams) * (len(cams) - 1) // 2
    return {'tag': tag, 'ids': len(pres), 'boxes_dropped_off_frame': dropped,
            'dup_frame_id_rows': {c: n for c, n in sorted(dups.items())},
            'tied_source': sum(p['tied_source'] for p in per_cam.values()),
            'simultaneous_entry': sum(p['simultaneous_entry'] for p in per_cam.values()),
            'cams': len(cams), 'pairs': n_un,
            'overlap_pairs': len(ov), 'transition_pairs': sum(rel[(a, b)] == 'transition' for a, b in combinations(cams, 2)),
            'none_pairs': sum(rel[(a, b)] == 'none' for a, b in combinations(cams, 2)),
            'total_transitions': sum(len(v) for v in trans.values()), 'best_subset': subs[0],
            'subset_pairs_written_for': ' '.join(top)}


def selftest():
    global GAP, MIN_TRANS, OV_IDS, OV_FRAMES
    GAP, MIN_TRANS, OV_IDS, OV_FRAMES = 2, 1, 1, 1
    pres = {1: {'c01': set(range(0, 10)), 'c02': set(range(5, 15)), 'c03': set(range(40, 50))},
            2: {'c03': set(range(0, 5)), 'c01': set(range(100, 105)) | set(range(108, 110))},
            3: {'c03': {0, 1, 20, 21}}}
    pres[4] = {'c01': set(range(5, 10)), 'c02': set(range(5, 10))}  # 2nd id in the same co-visible frames
    cf, ci, idf = covis(pres)
    assert cf == {('c01', 'c02'): 5} and ci == {('c01', 'c02'): 2} and idf == {('c01', 'c02'): 10}
    del pres[4]
    ivs = {p: [(s, e, c) for c, fr in b.items() for s, e in intervals(fr)] for p, b in pres.items()}
    assert sorted(ivs[2]) == [(0, 4, 'c03'), (100, 104, 'c01'), (108, 109, 'c01')]
    tr, pc = transitions(ivs)
    assert dict(tr) == {('c02', 'c03'): [26], ('c03', 'c01'): [96]}, dict(tr)
    # tie on end frame -> later-start source; same-frame entry into two cameras -> two transitions
    t2, p2 = transitions({9: [(0, 100, 'c01'), (50, 100, 'c05'), (150, 160, 'c08'), (150, 155, 'c03')]})
    assert dict(t2) == {('c05', 'c08'): [50], ('c05', 'c03'): [50]}, dict(t2)
    assert p2['c08']['tied_source'] == 1 and p2['c08']['simultaneous_entry'] == 1
    assert pc['c02']['entries_overlap_handoff'] == 1 and pc['c03']['self_reentries'] == 1 and pc['c01']['self_reentries'] == 1
    assert pc['c01']['scene_entries'] == 1 and pc['c03']['scene_entries'] == 2
    s = subsets(['c01', 'c02', 'c03'], [('c01', 'c02')], ivs)
    assert s[0]['size'] == 2 and s[0]['cameras'] in ('c01 c03', 'c02 c03'), s[0]
    tr13, _ = transitions(ivs, {'c01', 'c03'})  # dropping c02 turns c01 -> c03 into a transition
    assert tr13[('c01', 'c03')] == [31] and tr13[('c03', 'c01')] == [96]
    assert pct([1, 2, 3, 4], .5) == 2.5
    k13, _ = transitions({k: [(*t, i) for i, t in enumerate(v)] for k, v in ivs.items()}, {'c01', 'c03'}, keep=True)
    assert {k: [g for g, *_ in v] for k, v in k13.items()} == dict(tr13) and all(len(p) == len(c) == 4 for v in k13.values() for _, p, c in v)
    t3, p3 = transitions(ivs, self_loops=True)   # c03 0-4 -> c01 100-104 -> c01 108-109: one c01 re-entry, gap 4
    assert t3[('c01', 'c01')] == [4] and {k: v for k, v in t3.items() if k[0] != k[1]} == dict(tr) and ('c01', 'c01') not in tr
    t4, _ = transitions(ivs, overlap=True)   # id 1: c02 (5-14) starts while c01 (0-9) is visible -> c01 -> c02, gap 5 - 9
    assert dict(t4) == {**dict(tr), ('c01', 'c02'): [-4]}, dict(t4)
    print('selftest ok')


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        selftest(); sys.exit()
    import json
    sub = sys.argv[sys.argv.index('--subset') + 1].split(',') if '--subset' in sys.argv else None
    print(json.dumps(run(*sys.argv[1:4], subset=sub), ensure_ascii=False))
