"""Streaming stats for the MTMMC COCO-style JSONs without loading the whole file.

Usage: python -P json_stats.py <json_path> <out_prefix>
ijson is not installed, so this reads 16 MB chunks and decodes one array element at a time
with json.JSONDecoder.raw_decode (C scanner). Peak memory ~ one chunk + aggregates.
Also computes CRC32 of the raw bytes (to compare against the copy inside the zip).
Writes <out_prefix>_summary.json and <out_prefix>_videos.csv.
"""
import codecs, csv, json, re, sys, tempfile, os, zlib
from collections import Counter, defaultdict

WS = re.compile(r'\s*')
MAX_PENDING = 256 << 20  # a single element larger than this means the parse is broken


class Stream:
    def __init__(self, path, chunk=16 << 20):
        self.f, self.chunk = open(path, 'rb'), chunk
        self.dec = codecs.getincrementaldecoder('utf-8')()
        self.buf, self.pos, self.eof, self.crc, self.nbytes = '', 0, False, 0, 0
        self.raw = json.JSONDecoder().raw_decode

    def more(self):
        b = self.f.read(self.chunk)
        self.eof = not b
        if self.eof:
            self.f.close()
        self.crc = zlib.crc32(b, self.crc); self.nbytes += len(b)
        self.buf = self.buf[self.pos:] + self.dec.decode(b, final=self.eof); self.pos = 0
        if len(self.buf) > MAX_PENDING:
            raise ValueError('element larger than MAX_PENDING; not the expected layout')

    def peek(self):
        while True:
            self.pos = WS.match(self.buf, self.pos).end()
            if self.pos < len(self.buf) or self.eof:
                return self.buf[self.pos:self.pos + 1]
            self.more()

    def take(self, ch):
        got = self.peek()
        if got != ch:
            raise ValueError(f'expected {ch!r} got {self.buf[self.pos:self.pos + 80]!r}')
        self.pos += 1

    def value(self):
        self.peek()  # raw_decode does not skip leading whitespace
        while True:
            try:
                obj, end = self.raw(self.buf, self.pos)
                if end < len(self.buf) or self.eof:  # a number at the buffer edge may be cut
                    self.pos = end
                    return obj
            except json.JSONDecodeError:
                if self.eof:
                    raise
            self.more()

    def top(self):
        """Yield (key, value) for a top-level object; arrays come back as lazy iterators
        that must be exhausted before asking for the next key."""
        self.take('{')
        while self.peek() != '}':
            key = self.value(); self.take(':')
            if self.peek() == '[':
                self.take('[')
                yield key, self._items()
            else:
                yield key, self.value()
            if self.peek() == ',':
                self.take(',')
        self.take('}')
        while not self.eof:  # drain so the CRC covers the whole file
            self.more()

    def _items(self):
        first = True
        while self.peek() != ']':
            if not first:
                self.take(',')
            first = False
            yield self.value()
        self.take(']')


def stats(path, chunk=16 << 20):
    s = Stream(path, chunk)
    out = {'file': path, 'top_level': {}}
    per_vid = defaultdict(lambda: {'n_img': 0, 'img_fmin': None, 'img_fmax': None, 'img_first': '', 'img_last': '',
                                   'n_ann': 0, 'ann_fmin': None, 'ann_fmax': None, 'inst': set(), 'img_ids': set()})
    videos, cats = [], []

    def mm(d, k, v):
        d[k + 'min'] = v if d[k + 'min'] is None else min(d[k + 'min'], v)
        d[k + 'max'] = v if d[k + 'max'] is None else max(d[k + 'max'], v)

    for key, val in s.top():
        if not hasattr(val, '__next__'):
            out['top_level'][key] = {'type': type(val).__name__, 'value': val}
            continue
        n, keysets, samples, extra = 0, Counter(), [], Counter()
        for it in val:
            n += 1
            if len(samples) < 2:
                samples.append(it)
            if isinstance(it, dict):
                keysets[','.join(sorted(it))] += 1
            if key == 'annotations':
                v = per_vid[it.get('video_id')]
                v['n_ann'] += 1; mm(v, 'ann_f', it.get('frame_id', -1)); v['inst'].add(it.get('instance_id'))
                v['img_ids'].add(it.get('image_id'))
                extra['category_id=%s' % it.get('category_id')] += 1
                extra['iscrowd=%s' % it.get('iscrowd')] += 1
            elif key == 'images':
                v = per_vid[it.get('video_id')]
                v['n_img'] += 1; mm(v, 'img_f', it.get('frame_id', -1))
                fn = str(it.get('file_name', ''))
                v['img_first'] = v['img_first'] or fn; v['img_last'] = fn
                extra['has_thermal_in_name=%s' % ('thermal' in fn)] += 1
            elif key == 'videos':
                videos.append(it)
            elif key == 'categories':
                cats.append(it)
        out['top_level'][key] = {'type': 'list', 'count': n, 'keysets': dict(keysets),
                                 'samples': samples, 'tallies': dict(extra)}
    out['bytes'], out['crc32'] = s.nbytes, '0x%08x' % s.crc
    out['categories'] = cats

    rows = []
    vid_by_id = {v.get('id'): v for v in videos}
    for vid in sorted(set(vid_by_id) | set(per_vid), key=lambda x: (x is None, x)):
        v, p = vid_by_id.get(vid, {}), per_vid.get(vid)
        p = p or per_vid.default_factory()
        rows.append({'video_id': vid, 'name': v.get('name', ''), 'scenario_id': v.get('scenario_id', ''),
                     'camera_id': v.get('camera_id', ''), 'frame_range': v.get('frame_range', ''),
                     'width': v.get('width', ''), 'height': v.get('height', ''),
                     'n_images': p['n_img'], 'img_frame_min': p['img_fmin'], 'img_frame_max': p['img_fmax'],
                     'img_first': p['img_first'], 'img_last': p['img_last'],
                     'n_ann': p['n_ann'], 'ann_frame_min': p['ann_fmin'], 'ann_frame_max': p['ann_fmax'],
                     'n_annotated_images': len(p['img_ids']), 'n_instance_ids': len(p['inst']),
                     'inst_min': min(p['inst'], default=''), 'inst_max': max(p['inst'], default='')})
    # are instance_ids shared across cameras of the same scenario (i.e. global person IDs)?
    sc = defaultdict(lambda: defaultdict(set))
    for vid, p in per_vid.items():
        for i in p['inst']:
            sc[vid_by_id.get(vid, {}).get('scenario_id')][i].add(vid)
    out['instance_id_cross_video'] = {
        str(k): {'unique_ids': len(d), 'ids_in_2plus_videos': sum(len(x) >= 2 for x in d.values())}
        for k, d in sorted(sc.items(), key=lambda kv: str(kv[0]))}
    return out, rows


def selftest():
    doc = {'annotations': [{'video_id': 0, 'frame_id': f, 'instance_id': i, 'image_id': f, 'bbox': [1.5, 2, 3, 4],
                            'category_id': 1, 'iscrowd': 0} for f in range(3) for i in range(2)],
           'info': {'x': 1}, 'images': [{'id': f, 'video_id': 0, 'frame_id': f, 'file_name': f'a/{f}.jpg'} for f in range(3)],
           'empty': [], 'videos': [{'id': 0, 'name': 'train/s01/c01', 'scenario_id': 0, 'frame_range': 3}]}
    raw = json.dumps(doc, indent=3).encode()
    with tempfile.NamedTemporaryFile(delete=False, suffix='.json') as fh:
        fh.write(raw)
    try:
        for chunk in (1, 7, 1 << 20):  # tiny chunks force every element across buffer edges
            out, rows = stats(fh.name, chunk)
            assert out['top_level']['annotations']['count'] == 6 and out['top_level']['empty']['count'] == 0
            assert out['top_level']['info']['value'] == {'x': 1} and out['crc32'] == '0x%08x' % zlib.crc32(raw)
            assert rows[0]['n_images'] == 3 and rows[0]['n_instance_ids'] == 2 and rows[0]['name'] == 'train/s01/c01'
    finally:
        os.unlink(fh.name)
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest(); sys.exit()
    out, rows = stats(sys.argv[1])
    with open(sys.argv[2] + '_summary.json', 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False, default=str)
    with open(sys.argv[2] + '_videos.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(json.dumps({k: (v.get('count'), v.get('keysets')) for k, v in out['top_level'].items()}, default=str))
    print('bytes', out['bytes'], 'crc32', out['crc32'])
