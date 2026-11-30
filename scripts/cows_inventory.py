"""M1b: read-only file listing of the CoWs folder (directory listing only, nothing opened or written there).

Usage: python -P cows_inventory.py <cows_root> <out_csv>      -> one row per file: rel_path, top, depth, ext, size
       python -P cows_inventory.py --selftest
"""
import csv, os, shutil, sys, tempfile


def walk(root):
    stack = ['']
    while stack:
        rel = stack.pop()
        for e in os.scandir(os.path.join(root, rel)):
            r = f'{rel}/{e.name}' if rel else e.name
            if e.is_dir():
                stack.append(r)
            else:
                yield {'rel_path': r, 'top': r.split('/')[0] if '/' in r else '', 'depth': r.count('/'),
                       'ext': os.path.splitext(e.name)[1].lower(), 'size': e.stat().st_size}


def run(root, out):
    rows = sorted(walk(root), key=lambda r: r['rel_path'])
    with open(out, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['rel_path', 'top', 'depth', 'ext', 'size']); w.writeheader(); w.writerows(rows)
    return len(rows), sum(r['size'] for r in rows)


def selftest():
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, 'r', '001', 'c01'))
        open(os.path.join(tmp, 'r', '001', 'c01', 'a.JPG'), 'wb').write(b'abc')
        open(os.path.join(tmp, 'r', 'x.txt'), 'wb').write(b'z')
        assert run(os.path.join(tmp, 'r'), os.path.join(tmp, 'o.csv')) == (2, 4)
        rows = list(csv.DictReader(open(os.path.join(tmp, 'o.csv'), encoding='utf-8')))
        assert rows[0] == {'rel_path': '001/c01/a.JPG', 'top': '001', 'depth': '2', 'ext': '.jpg', 'size': '3'}, rows
    finally:
        shutil.rmtree(tmp)
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest(); sys.exit()
    print(run(*sys.argv[1:3]))
