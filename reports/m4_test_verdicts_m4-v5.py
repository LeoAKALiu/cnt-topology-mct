"""Verdicts of PREREG_m4_test.md section 3 from the block-bootstrap table, mechanically. Read-only.

    python reports/m4_test_verdicts_m4-v5.py --selftest
    python reports/m4_test_verdicts_m4-v5.py [tag]      tag '' = test (reports/m4_test_block_bootstrap_m4-v5.csv),
                                                        tag s01 = the dev rehearsal (..._m4-v5_s01.csv)

Rows used: block_s = 30. IDF1: metric idf1_fixed (fixed matching); hand-off F1: metric handoff_f1.
Interval = bca_lo, bca_hi; when bca_reliable is False: basic_lo, basic_hi (column 'interval' says which).
With no tag (test) it first runs self-check 2: the observed differences oracle_gate_full - a01_full and a01_full - a00
must equal A04 - A01 and A01 - A00 of reports/m3_test_block_bootstrap_m3-oracle-v7.csv within 1e-9, else it stops.
Pooled difference = observed; scene differences = the diff_<scene> columns; scenes agree = scenes_pos or scenes_neg equals
the number of scenes.
  robust      'higher' = interval above 0 and every scene positive; 'lower' = interval below 0 and every scene negative;
              else 'undistinguished' (note: 'interval excludes 0, scenes mixed' / 'scenes agree, interval contains 0').
  non-inferiority (delta = 0.010 IDF1), in this order: robust lower -> 'refuted'; else lower bound > -delta -> 'holds';
              else 'undecided'.
  borderline  an interval end within 0.002 of the threshold it is compared with: 0 for every row; -delta for the lower
              bound of the pairs judged by non-inferiority (1a and ours - opponent + bonus).
  The column noninf is filled only for those pairs (metric idf1_fixed).
Claims per cell (camera set x setting):
  1a ours + bonus - A01: non-inferiority.   1b ours' topology + tuned gate - A01: robust ('lower' = the gate is below the
  appearance baseline).   1c ours + bonus - ours' topology + tuned gate: robust.   1o the same on the oracle topology (reference).
  2  ours - Cho / Lin all / Lin gt (+ bonus): non-inferiority each; cell = the worst of the three (refuted < undecided < holds).
     2w: the same with Cho replaced by the less favourable of Cho (1.0 s bin) and Cho wide bin (3 s).
  3a oracle + bonus - A01: robust.   3b ours - oracle + bonus: robust ('higher' = the oracle is not an upper bound).
Every other pair of the table gets its robust label (secondary, system level, pipeline check, sensitivity).
Writes reports/m4_test_verdicts_m4-v5[_tag].csv (every pair), ..._cells.csv (the claims per cell, the confirmatory result)
and ..._sensitivity.csv: for the pairs behind 1a, 1b, 1c, 1o, 2, 2w, 3a, 3b, the same label (non-inferiority or robust,
as the claim uses) under each interval type (bca, basic, percentile, studentized; no fallback) and block length (30, 60 s).
Kept under reports/ (src/, scripts/, configs/ frozen at 4a3f458).
"""
import os, sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DELTA, EDGE = 0.010, 0.002
ORDER = {'refuted': 0, 'undecided': 1, 'holds': 2}


def robust(lo, hi, pos, neg, n):
    if lo > 0 and pos == n:
        return 'higher', ''
    if hi < 0 and neg == n:
        return 'lower', ''
    out = lo > 0 or hi < 0
    return 'undistinguished', ('interval excludes 0, scenes not all of that sign' if out else
                               'scenes agree, interval contains 0' if n in (pos, neg) else '')


def noninf(lo, hi, pos, neg, n):
    return 'refuted' if robust(lo, hi, pos, neg, n)[0] == 'lower' else 'holds' if lo > -DELTA else 'undecided'


assert robust(.01, .03, 3, 0, 3) == ('higher', '') and robust(-.03, -.01, 0, 3, 3) == ('lower', '')
assert robust(.01, .03, 2, 1, 3)[1].startswith('interval excludes') and robust(.01, .03, 0, 3, 3)[0] == 'undistinguished' and robust(-.01, .03, 3, 0, 3)[1].startswith('scenes agree')
assert noninf(-.008, -.001, 0, 3, 3) == 'refuted' and noninf(-.008, .02, 2, 1, 3) == 'holds'   # refuted has priority
assert noninf(-.02, -.012, 1, 2, 3) == 'undecided' and noninf(-.02, .01, 3, 0, 3) == 'undecided'

KNOWN = [('oracle_gate_full-a01_full', 'A04-A01'), ('a01_full-a00', 'A01-A00')]
NONINF = [f'em_{sn}-{ref}_{sn}' for sn in ('full', 'plain') for ref in ('a01', 'cho_bonus', 'chow_bonus', 'lin_all_bonus', 'lin_gt_bonus')]


def CLAIM_PAIRS(sn):
    """the pairs behind the claims of one setting: 1a, 1b, 1c, 1o, 2 (three opponents), 2w (chow), 3a, 3b."""
    return [f'em_{sn}-a01_{sn}', f'em_gatea_{sn}-a01_{sn}', f'em_{sn}-em_gatea_{sn}', f'oracle_bonus_{sn}-oracle_gatea_{sn}',
            f'em_{sn}-cho_bonus_{sn}', f'em_{sn}-lin_all_bonus_{sn}', f'em_{sn}-lin_gt_bonus_{sn}', f'em_{sn}-chow_bonus_{sn}',
            f'oracle_bonus_{sn}-a01_{sn}', f'em_{sn}-oracle_bonus_{sn}']


def selfcheck2(b, m3):
    """-> number of (camera set, pair) whose observed fixed-matching IDF1 difference differs from M3 v7 by more than 1e-9."""
    m3 = m3[(m3.block_s == 30) & (m3.metric == 'idf1_fixed')].set_index(['camera_set', 'comparison'])
    x, bad = b[(b.block_s == 30) & (b.metric == 'idf1_fixed')].set_index(['camera_set', 'comparison']), 0
    for cs in sorted(b.camera_set.unique()):
        for new, old in KNOWN:
            u, v = x.loc[(cs, new)], m3.loc[(cs, old)]
            bad += int(not abs(u.observed - v.observed) <= 1e-9)   # NaN counts as a mismatch
            print('self-check 2', cs, new, 'observed %+.6f (M3 v7 %s %+.6f)' % (u.observed, old, v.observed),
                  '| BCa [%+.4f, %+.4f] (M3 v7 [%+.4f, %+.4f])' % (u.bca_lo, u.bca_hi, v.bca_lo, v.bca_hi))
    return bad


def selftest():
    """self-check 2 on the dev rehearsal table against a copy of itself under the M3 names: equal passes, a shift fails."""
    b = pd.read_csv(os.path.join(ROOT, 'reports', 'm4_test_block_bootstrap_m4-v5_s01.csv'))
    fake = b[b.comparison.isin([k for k, _ in KNOWN])].assign(comparison=lambda d: d.comparison.map(dict(KNOWN)))
    assert selfcheck2(b, fake) == 0 and selfcheck2(b, fake.assign(observed=fake.observed + 1e-6)) == 2 * b.camera_set.nunique()
    print('selftest ok')


def main(tag=''):
    b = pd.read_csv(os.path.join(ROOT, 'reports', 'm4_test_block_bootstrap_m4-v5%s.csv' % ('_' + tag if tag else '')))
    n = sum(c.startswith('diff_') for c in b.columns)
    full = b
    b = b[(b.block_s == 30) & b.metric.isin(['idf1_fixed', 'handoff_f1'])].copy()
    if not tag:   # self-check 2 (PREREG section 8): the two differences already known from M3 v7 on the test scenes
        if selfcheck2(b, pd.read_csv(os.path.join(ROOT, 'reports', 'm3_test_block_bootstrap_m3-oracle-v7.csv'))):
            sys.exit('SELF-CHECK 2 FAILED: observed differences differ from M3 v7 -> stop (PREREG section 5)')
        print('SELF-CHECK 2 PASSED')
    rel = b.bca_reliable.astype(str).str.lower().eq('true')
    b['lo'], b['hi'] = b.bca_lo.where(rel, b.basic_lo), b.bca_hi.where(rel, b.basic_hi)
    b['interval'] = rel.map({True: 'bca', False: 'basic (bca unreliable)'})
    rb = [robust(r.lo, r.hi, r.scenes_pos, r.scenes_neg, n) for r in b.itertuples()]
    b['robust'], b['note'] = [x[0] for x in rb], [x[1] for x in rb]
    ni = (b.metric == 'idf1_fixed') & b.comparison.isin(NONINF)   # the pairs judged by non-inferiority
    b['noninf'] = [noninf(r.lo, r.hi, r.scenes_pos, r.scenes_neg, n) for r in b.itertuples()]
    b['noninf'] = b.noninf.where(ni, '')
    b['borderline'] = (b.lo.abs() < EDGE) | (b.hi.abs() < EDGE) | (ni & ((b.lo + DELTA).abs() < EDGE))
    g = b.set_index(['metric', 'camera_set', 'comparison'])
    out = []
    for cs in sorted(b.camera_set.unique()):
        for sn in ['full', 'plain']:
            r = lambda a, ref, m='idf1_fixed': g.loc[(m, cs, f'{a}-{ref}')]  # noqa: E731
            cell = {'camera_set': cs, 'setting': sn}
            cell['1a'] = r(f'em_{sn}', f'a01_{sn}').noninf
            cell['1a_robust'] = r(f'em_{sn}', f'a01_{sn}').robust
            cell['1b'] = r(f'em_gatea_{sn}', f'a01_{sn}').robust
            cell['1c'] = r(f'em_{sn}', f'em_gatea_{sn}').robust
            cell['1o'] = r(f'oracle_bonus_{sn}', f'oracle_gatea_{sn}').robust
            opp = {o: r(f'em_{sn}', f'{o}_bonus_{sn}').noninf for o in ['cho', 'chow', 'lin_all', 'lin_gt']}
            worst = lambda ks: min((opp[k] for k in ks), key=ORDER.get)  # noqa: E731
            cell.update({f'2_{o}': v for o, v in opp.items()})
            cell['2'], cell['2w'] = worst(['cho', 'lin_all', 'lin_gt']), worst(['cho', 'chow', 'lin_all', 'lin_gt'])
            cell['2_higher_than'] = ' '.join(o for o in opp if r(f'em_{sn}', f'{o}_bonus_{sn}').robust == 'higher')
            cell['3a'] = r(f'oracle_bonus_{sn}', f'a01_{sn}').robust
            cell['3b'] = r(f'em_{sn}', f'oracle_bonus_{sn}').robust
            for lab in ['higher', 'lower']:
                cell[f'handoff_{lab}_than'] = ' '.join(o for o in opp if r(f'em_{sn}', f'{o}_bonus_{sn}', 'handoff_f1').robust == lab)
            cell['borderline'] = ' '.join(c for c in CLAIM_PAIRS(sn) if g.loc[('idf1_fixed', cs, c)].borderline)
            out.append(cell)
    cells = pd.DataFrame(out)
    pd.set_option('display.width', 250)
    pd.set_option('display.max_columns', 40)
    print('scenes: %d | delta %.3f | claims per cell (PREREG section 3)' % (n, DELTA))
    print(cells.to_string(index=False))
    for c in ['1a', '1b', '1c', '2', '2w', '3a', '3b']:
        print(c, cells[c].value_counts().to_dict(), '| full cells:', dict(zip(cells[cells.setting == 'full'].camera_set, cells[cells.setting == 'full'][c])))
    cols = ['metric', 'camera_set', 'comparison', 'observed', 'lo', 'hi', 'interval', 'scenes_pos', 'scenes_neg', 'robust', 'noninf', 'borderline', 'note']
    path = os.path.join(ROOT, 'reports', 'm4_test_verdicts_m4-v5%s.csv' % ('_' + tag if tag else ''))
    b[cols].to_csv(path, index=False)
    cells.to_csv(path.replace('.csv', '_cells.csv'), index=False)
    sens = []   # the claim pairs under every interval type and block length (IDF1, fixed matching; no bca fallback here)
    f = full[full.metric == 'idf1_fixed']
    assert list(f.columns[5:7]) == ['p2.5', 'p97.5'], list(f.columns[:8])
    for x in f[f.comparison.isin([c for sn in ('full', 'plain') for c in CLAIM_PAIRS(sn)])].itertuples():
        row = {'block_s': x.block_s, 'camera_set': x.camera_set, 'comparison': x.comparison,
               'rule': 'noninf' if x.comparison in NONINF else 'robust'}
        for name, lo, hi in [('bca', x.bca_lo, x.bca_hi), ('basic', x.basic_lo, x.basic_hi), ('percentile', x[6], x[7]),   # columns p2.5, p97.5
                             ('studentized', x.stud_lo, x.stud_hi)]:
            row[name] = (noninf if x.comparison in NONINF else lambda *a: robust(*a)[0])(lo, hi, x.scenes_pos, x.scenes_neg, n)
        sens.append(row)
    sens = pd.DataFrame(sens)
    sens['all_equal'] = sens[['bca', 'basic', 'percentile', 'studentized']].nunique(axis=1) == 1
    sens.to_csv(path.replace('.csv', '_sensitivity.csv'), index=False)
    print('every pair:', path, '| borderline rows:', int(b.borderline.sum()), 'of', len(b),
          '| sensitivity rows whose label differs between interval types:', int((~sens.all_equal).sum()), 'of', len(sens))


if __name__ == '__main__':
    selftest() if sys.argv[1:2] == ['--selftest'] else main(*sys.argv[1:2])
