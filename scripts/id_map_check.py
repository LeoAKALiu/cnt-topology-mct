"""Match JSON annotations to gt/gt.txt boxes for one scene; explain ID semantics and missing boxes.

Usage: python -P id_map_check.py <json> <videos_csv> <scene_dir> <split/scene> [--selftest]
The real frame number is taken from images[].file_name (train JSON frame_id is a re-indexed
counter, not the video frame). Box key = (cam, real_frame, x, y, w, h) rounded to 2 decimals.
Prints one JSON line:
  - per scene and per video: is gt id <-> instance_id one-to-one?
  - gt boxes missing from the JSON: in frames the JSON dropped vs frames it kept; size/border stats.
"""
import csv, json, os, re, statistics, sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -P drops the script dir
from json_stats import Stream

W, H = 1920, 1080


def bkey(b):
    return tuple(round(float(v), 2) for v in b)


def load_gt(scene_dir, cams):
    gt = {}
    for root, _, files in os.walk(scene_dir):
        m = re.search(r'(c\d+)[\\/]gt$', root)
        if m and m.group(1) in cams and 'gt.txt' in files:
            for line in open(os.path.join(root, 'gt.txt'), encoding='utf-8'):
                p = line.strip().split(',')
                if len(p) >= 6:
                    gt[(m.group(1), int(p[0]), *bkey(p[2:6]))] = int(p[1])
    return gt


def analyze(gt, anns, imgs):
    """gt: key->gt_id; anns: [(cam, image_id, bbox, inst)]; imgs: image_id->(cam, real_frame, frame_id)."""
    pairs, per_vid, unmatched_json, fid_ne_file = Counter(), defaultdict(Counter), 0, 0
    matched = set()
    for cam, iid, b, inst in anns:
        _, frame, fid = imgs[iid]
        fid_ne_file += fid != frame
        k = (cam, frame, *bkey(b))
        g = gt.get(k)
        if g is None:
            unmatched_json += 1; continue
        matched.add(k); pairs[(g, inst)] += 1; per_vid[cam][(g, inst)] += 1

    def one_to_one(c):
        g2i, i2g = defaultdict(set), defaultdict(set)
        for g, i in c:
            g2i[g].add(i); i2g[i].add(g)
        return all(len(v) == 1 for v in g2i.values()) and all(len(v) == 1 for v in i2g.values()), g2i, i2g

    ok, g2i, i2g = one_to_one(pairs)
    vid_ok = {cam: one_to_one(c)[0] for cam, c in per_vid.items()}
    kept_frames = defaultdict(set)
    for cam, frame, _ in imgs.values():
        kept_frames[cam].add(frame)
    miss = [k for k in gt if k not in matched]
    in_kept = [k for k in miss if k[1] in kept_frames[k[0]]]
    hs = [k[5] for k in in_kept]
    border = sum(k[2] <= 0 or k[3] <= 0 or k[2] + k[4] >= W or k[3] + k[5] >= H for k in in_kept)
    gt_frames = defaultdict(set)
    for k in gt:
        gt_frames[k[0]].add(k[1])
    return {
        'gt_boxes': len(gt), 'json_boxes': len(anns), 'json_boxes_not_in_gt': unmatched_json,
        'json_frame_id_ne_file_frame': fid_ne_file,
        'scene_one_to_one': ok, 'gt_ids': len(g2i), 'json_inst_ids': len(i2g),
        'gt_ids_with_>1_inst': sum(len(v) > 1 for v in g2i.values()),
        'inst_ids_with_>1_gt': sum(len(v) > 1 for v in i2g.values()),
        'videos_one_to_one': f'{sum(vid_ok.values())}/{len(vid_ok)}',
        'json_images': len(imgs), 'gt_frames_total': sum(len(v) for v in gt_frames.values()),
        'gt_frames_absent_from_json_images': sum(len(gt_frames[c] - kept_frames[c]) for c in gt_frames),
        'gt_boxes_missing': len(miss), 'missing_in_dropped_frames': len(miss) - len(in_kept),
        'missing_in_kept_frames': len(in_kept),
        'missing_in_kept_h_median': statistics.median(hs) if hs else None,
        'missing_in_kept_touching_border': border,
        'all_gt_h_median': statistics.median(k[5] for k in gt) if gt else None,
    }


def selftest():
    gt = {('c01', 5, 1.0, 1.0, 10.0, 20.0): 63, ('c01', 6, 1.0, 1.0, 10.0, 20.0): 63,
          ('c02', 5, 0.0, 9.0, 10.0, 20.0): 63, ('c02', 9, 3.0, 3.0, 4.0, 5.0): 18}
    imgs = {0: ('c01', 5, 0), 1: ('c01', 6, 1), 2: ('c02', 5, 0)}  # c02 frame 9 dropped
    anns = [('c01', 0, [1, 1, 10, 20], 0), ('c01', 1, [1, 1, 10, 20], 0), ('c02', 2, [0, 9, 10, 20], 4)]
    r = analyze(gt, anns, imgs)
    assert r['json_frame_id_ne_file_frame'] == 3 and r['json_boxes_not_in_gt'] == 0
    assert not r['scene_one_to_one'] and r['gt_ids_with_>1_inst'] == 1 and r['videos_one_to_one'] == '2/2'
    assert (r['gt_boxes_missing'], r['missing_in_dropped_frames'], r['missing_in_kept_frames']) == (1, 1, 0)
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest(); sys.exit()
    js_path, vid_csv, scene_dir, prefix = sys.argv[1:5]
    vids = {int(r['video_id']): r['name'].split('/')[-1]
            for r in csv.DictReader(open(vid_csv, encoding='utf-8')) if r['name'].startswith(prefix + '/')}
    gt = load_gt(scene_dir, set(vids.values()))
    anns, imgs = [], {}
    for k, val in Stream(js_path).top():
        if not hasattr(val, '__next__'):
            continue
        for a in val:
            if k == 'annotations' and a['video_id'] in vids:
                anns.append((vids[a['video_id']], a['image_id'], a['bbox'], a['instance_id']))
            elif k == 'images' and a['video_id'] in vids:
                frame = int(os.path.splitext(os.path.basename(a['file_name']))[0])
                imgs[a['id']] = (vids[a['video_id']], frame, a['frame_id'])
    print(json.dumps({'scene': prefix, **analyze(gt, anns, imgs)}, ensure_ascii=False))
