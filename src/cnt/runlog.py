"""Run bookkeeping: runs/<YYYYMMDD>_<name>/{config.yaml,metrics.json,stdout.log} + one row in manifests/run_manifest.csv.

    with Run('a00_oracle', cfg, data_manifest='manifests/s01_rgb_gt.sha256', experiment_group='A', stage='M3') as r:
        ...; r.metrics['idf1'] = 0.71
code_version = git HEAD; a modified tracked file under src/ scripts/ configs/ marks the run 'dirty' in notes
(strict=True refuses to start instead). The row is appended once, when the run ends (status finished|failed).
"""
import csv, datetime, hashlib, io, json, os, subprocess, sys

import yaml

from . import ROOT

MANIFEST = os.path.join(ROOT, 'manifests', 'run_manifest.csv')
CODE_DIRS = ('src', 'scripts', 'configs')


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        while b := fh.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def git(*args, root=ROOT):
    return subprocess.run(['git', '-C', root, *args], capture_output=True, text=True, check=True).stdout.strip()


class _Tee(io.TextIOBase):
    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for st in self.streams:
            st.write(s)
        return len(s)

    def flush(self):
        for st in self.streams:
            st.flush()


class Run:
    def __init__(self, name, config, data_manifest, experiment_group='', stage='', strict=False,
                 root=ROOT, manifest=MANIFEST, **fields):
        self.root, self.manifest, self.metrics = root, manifest, {}
        commit = git('rev-parse', 'HEAD', root=root)
        dirty = git('status', '--porcelain', '--untracked-files=no', '--', *CODE_DIRS, root=root)
        if dirty and strict:
            raise RuntimeError(f'dirty working tree:\n{dirty}')
        day = datetime.date.today().strftime('%Y%m%d')
        self.dir = os.path.join(root, 'runs', f'{day}_{name}')
        os.makedirs(self.dir, exist_ok=False)  # never overwrite an earlier run
        cfg_text = yaml.safe_dump(config, sort_keys=True, allow_unicode=True)
        with open(os.path.join(self.dir, 'config.yaml'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(cfg_text)
        self.row = {'run_id': f'{day}_{name}', 'experiment_group': experiment_group, 'stage': stage,
                    'code_root': root, 'code_version': commit,
                    'entry_command': ' '.join([os.path.basename(sys.executable), *sys.argv]),
                    'environment_ref': 'manifests/env_20261109.txt',
                    'data_manifest_sha256': sha256_file(os.path.join(root, data_manifest)),
                    'config_sha256': hashlib.sha256(cfg_text.encode()).hexdigest(),
                    'output_path': os.path.relpath(self.dir, root),
                    'notes': ('dirty; ' if dirty else '') + f'data_manifest={data_manifest}', **fields}

    def __enter__(self):
        self.row['started_at'] = datetime.datetime.now().isoformat(timespec='seconds')
        self._log = open(os.path.join(self.dir, 'stdout.log'), 'w', encoding='utf-8')
        self._stdout, sys.stdout = sys.stdout, _Tee(sys.stdout, self._log)
        return self

    def __exit__(self, exc_type, exc, tb):
        sys.stdout = self._stdout
        self._log.close()
        self.row['status'] = 'failed' if exc_type else 'finished'
        self.row['finished_at'] = datetime.datetime.now().isoformat(timespec='seconds')
        with open(os.path.join(self.dir, 'metrics.json'), 'w', encoding='utf-8') as fh:
            json.dump(self.metrics, fh, indent=1, ensure_ascii=False)
        with open(self.manifest, encoding='utf-8', newline='') as fh:
            fields = next(csv.reader(fh))
        unknown = set(self.row) - set(fields)
        if unknown:
            raise KeyError(f'not in run_manifest schema: {unknown}')
        with open(self.manifest, 'a', encoding='utf-8', newline='') as fh:
            csv.DictWriter(fh, fieldnames=fields).writerow(self.row)
        return False


def selftest():
    import shutil, tempfile
    tmp = tempfile.mkdtemp()
    try:
        for d in ('src', 'manifests'):
            os.makedirs(os.path.join(tmp, d))
        open(os.path.join(tmp, 'src', 'a.py'), 'w').write('x = 1\n')
        open(os.path.join(tmp, 'manifests', 'data.csv'), 'w').write('a\n')
        man = os.path.join(tmp, 'manifests', 'run_manifest.csv')
        with open(MANIFEST, encoding='utf-8') as fh:  # same schema, header only
            hdr = fh.readline()
        open(man, 'w', encoding='utf-8', newline='').write(hdr)
        for cmd in (['init', '-q'], ['add', '.'], ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'i']):
            git(*cmd, root=tmp)
        with Run('dummy', {'a': 1}, 'manifests/data.csv', root=tmp, manifest=man, stage='M0') as r:
            print('hello'); r.metrics['x'] = 1.0
        rows = list(csv.DictReader(open(man, encoding='utf-8')))
        assert len(rows) == 1 and rows[0]['status'] == 'finished' and 'dirty' not in rows[0]['notes'], rows
        for k in ('code_version', 'data_manifest_sha256', 'config_sha256', 'started_at', 'finished_at'):
            assert rows[0][k], k
        assert open(os.path.join(r.dir, 'stdout.log'), encoding='utf-8').read() == 'hello\n'
        open(os.path.join(tmp, 'src', 'a.py'), 'w').write('x = 2\n')
        try:
            Run('dummy2', {}, 'manifests/data.csv', root=tmp, manifest=man, strict=True); raise AssertionError
        except RuntimeError:
            pass
        try:
            with Run('dummy3', {}, 'manifests/data.csv', root=tmp, manifest=man):
                raise ValueError('boom')
        except ValueError:
            pass
        rows = list(csv.DictReader(open(man, encoding='utf-8')))
        assert rows[1]['status'] == 'failed' and rows[1]['notes'].startswith('dirty'), rows[1]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
