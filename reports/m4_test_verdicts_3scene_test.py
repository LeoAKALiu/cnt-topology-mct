"""Synthetic three-scene test of reports/m4_test_verdicts_m4-v5.py: one hand-made case per rule (run from the repo root; writes only to a temp dir)."""
import importlib.util, os, tempfile

import pandas as pd

repo = os.getcwd()
spec = importlib.util.spec_from_file_location('v', os.path.join(repo, 'reports', 'm4_test_verdicts_m4-v5.py'))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
b = pd.read_csv(os.path.join(repo, 'reports', 'm4_test_block_bootstrap_m4-v5_s01.csv'))
b = b.rename(columns={'diff_s01': 'diff_s14'})
b.insert(b.columns.get_loc('diff_s14') + 1, 'diff_s17', b.diff_s14)
b.insert(b.columns.get_loc('diff_s17') + 1, 'diff_s19', b.diff_s14)
b['scenes_pos'], b['scenes_neg'] = b.scenes_pos * 3, b.scenes_neg * 3
# one hand-made case per rule on cams11 full pairs (30 s, fixed matching)
m = (b.block_s == 30) & (b.metric == 'idf1_fixed') & (b.camera_set == 'cams11')


def put(comp, lo, hi, pos, neg, reliable=True, basic=None):
    k = m & (b.comparison == comp)
    assert k.sum() == 1, comp
    b.loc[k, ['bca_lo', 'bca_hi', 'scenes_pos', 'scenes_neg', 'bca_reliable']] = [lo, hi, pos, neg, reliable]
    if basic:
        b.loc[k, ['basic_lo', 'basic_hi']] = basic


put('em_full-a01_full', -0.008, -0.001, 0, 3)                       # refuted although lo > -delta
put('em_full-cho_bonus_full', -0.008, 0.02, 2, 1)                   # holds
put('em_full-lin_all_bonus_full', -0.02, -0.012, 1, 2)              # undecided (below 0, scenes mixed)
put('em_full-lin_gt_bonus_full', 0.01, 0.03, 3, 0)                  # holds and higher
put('em_full-chow_bonus_full', 0.5, 0.6, 3, 0, False, (-0.03, 0.01))   # bca unreliable -> basic -> undecided
put('em_gatea_full-a01_full', -0.03, -0.01, 0, 3)                   # 1b lower
put('em_full-em_gatea_full', 0.01, 0.03, 2, 1)                      # 1c undistinguished (scenes mixed)
put('em_full-oracle_bonus_full', -0.03, 0.001, 0, 3)                # 3b undistinguished, borderline (hi near 0)
tmp = tempfile.mkdtemp()
os.makedirs(os.path.join(tmp, 'reports'))
b.to_csv(os.path.join(tmp, 'reports', 'm4_test_block_bootstrap_m4-v5.csv'), index=False)
fake = b[b.comparison.isin([k for k, _ in v.KNOWN])].assign(comparison=lambda d: d.comparison.map(dict(v.KNOWN)))
fake.to_csv(os.path.join(tmp, 'reports', 'm3_test_block_bootstrap_m3-oracle-v7.csv'), index=False)
v.ROOT = tmp
v.main('')
c = pd.read_csv(os.path.join(tmp, 'reports', 'm4_test_verdicts_m4-v5_cells.csv')).set_index(['camera_set', 'setting']).loc[('cams11', 'full')]
got = {k: c[k] for k in ['1a', '1a_robust', '1b', '1c', '2_cho', '2_lin_all', '2_lin_gt', '2_chow', '2', '2w', '2_higher_than', '3b']}
want = {'1a': 'refuted', '1a_robust': 'lower', '1b': 'lower', '1c': 'undistinguished', '2_cho': 'holds', '2_lin_all': 'undecided',
        '2_lin_gt': 'holds', '2_chow': 'undecided', '2': 'undecided', '2w': 'undecided', '2_higher_than': 'lin_gt', '3b': 'undistinguished'}
assert got == want, (got, want)
p = pd.read_csv(os.path.join(tmp, 'reports', 'm4_test_verdicts_m4-v5.csv')).set_index(['metric', 'camera_set', 'comparison'])
assert p.loc[('idf1_fixed', 'cams11', 'em_full-chow_bonus_full'), 'interval'].startswith('basic')
assert bool(p.loc[('idf1_fixed', 'cams11', 'em_full-oracle_bonus_full'), 'borderline'])
assert sorted(os.listdir(os.path.join(tmp, 'reports'))) == ['m3_test_block_bootstrap_m3-oracle-v7.csv', 'm4_test_block_bootstrap_m4-v5.csv',
                                                          'm4_test_verdicts_m4-v5.csv', 'm4_test_verdicts_m4-v5_cells.csv',
                                                          'm4_test_verdicts_m4-v5_sensitivity.csv']
print('three-scene synthetic test ok:', got)
