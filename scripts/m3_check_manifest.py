"""M3 acceptance check: every row of the A-group test tables comes from one finished, recorded run.

Usage: PYTHONPATH=src python -P scripts/m3_check_manifest.py | --selftest
For each reports/m3_test_m3-oracle-*.csv (scripts/m3_test_table.py) and each test scene, the two run records it reads
(runs/*_m3_oracle_topo_only_<scene>_<version>, runs/*_m2_bounds_<scene>_<gt>) must each have exactly one row in
manifests/run_manifest.csv with status finished and output_path = that run; sha256(config.yaml) = config_sha256;
the data manifest still hashes to data_manifest_sha256; code_version is a commit in this repository; the config's
version field equals the version in the run name; and the per-scene rows of the CSV equal a fresh rebuild from the
run records (no stale table). Prints one line per run and the dirty flag from notes; exits 1 on any failure.
"""
import glob, os, re, sys

import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_test_table import rows  # noqa: E402
from cnt import ROOT  # noqa: E402
from cnt.runlog import git, sha256_file  # noqa: E402


def check_run(d, man, version=None):
    """d: run directory name -> list of problems (empty = ok)."""
    m = man[man.run_id == d]
    if len(m) != 1:
        return [f'{len(m)} manifest rows']
    r, bad = m.iloc[0], []
    if r.status != 'finished':
        bad.append(f'status {r.status}')
    if os.path.normpath(r.output_path) != os.path.normpath(os.path.join('runs', d)):
        bad.append(f'output_path {r.output_path}')
    if sha256_file(os.path.join(ROOT, 'runs', d, 'config.yaml')) != r.config_sha256:
        bad.append('config sha256')
    dm = re.search(r'data_manifest=(\S+)', r.notes).group(1)
    if sha256_file(os.path.join(ROOT, dm)) != r.data_manifest_sha256:
        bad.append(f'{dm} changed')
    try:
        git('cat-file', '-e', f'{r.code_version}^{{commit}}')
    except Exception:  # noqa: BLE001
        bad.append(f'no commit {r.code_version}')
    if version is not None:
        v = yaml.safe_load(open(os.path.join(ROOT, 'runs', d, 'config.yaml'), encoding='utf-8')).get('version')
        if v != version:
            bad.append(f'config version {v}')
    return bad


def main():
    man = pd.read_csv(os.path.join(ROOT, 'manifests', 'run_manifest.csv'), dtype=str).fillna('')
    sp = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'splits.yaml'), encoding='utf-8'))
    gtv = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'gt_clean.yaml'), encoding='utf-8'))['version']
    scenes = [x.split('/')[1] for x in sp['scenes']['test']]
    fails, seen = 0, set()
    for f in sorted(glob.glob(os.path.join(ROOT, 'reports', 'm3_test_m3-oracle-*.csv'))):
        version = os.path.basename(f)[len('m3_test_'):-len('.csv')]
        t = pd.read_csv(f)
        t = t[t.scene != 'pooled'].reset_index(drop=True)
        fresh = rows(version)
        try:   # the CSV also has handoff_p / handoff_r, filled only on pooled rows
            pd.testing.assert_frame_equal(t[fresh.columns], fresh, check_dtype=False, rtol=1e-12)
            same = True
        except AssertionError:
            same = False
        print(f'{version}: {len(t)} rows, rebuild {"equal" if same else "DIFFERENT"}')
        fails += not same
        for s in scenes:
            for pat, v in [(f'*_m3_oracle_topo_only_{s}_{version}', version), (f'*_m2_bounds_{s}_{gtv}', None)]:
                (d,) = [os.path.basename(p) for p in glob.glob(os.path.join(ROOT, 'runs', pat))]
                if d in seen:
                    continue
                seen.add(d)
                bad = check_run(d, man, v)
                note = man.loc[man.run_id == d, 'notes'].str.startswith('dirty').any()
                print(f'  {d}: {"ok" if not bad else "FAIL " + "; ".join(bad)}{"  (dirty)" if note else ""}')
                fails += bool(bad)
    print(f'{len(seen)} runs checked, {fails} failures')
    return fails


def selftest():
    man = pd.DataFrame([{'run_id': 'x', 'status': 'failed'}, {'run_id': 'y', 'status': 'finished'},
                        {'run_id': 'y', 'status': 'finished'}])
    assert check_run('y', man) == ['2 manifest rows'] and check_run('z', man) == ['0 manifest rows']
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
    else:
        sys.exit(1 if main() else 0)
