"""Pipeline self-check of the m4-v5 run records (PREREG_m4_test.md section 8, "自检一"). Read-only.

    python reports/m4_test_selfcheck_m4-v5.py [scenes, default s14,s17,s19]      (dev rehearsal: s01)

Reads from runs/*_m4_run_<scene>_m4-v5/metrics.json ONLY the five rows whose test values are already known from M3
and compares them with the M3 records of the same scene; no other row is read or printed:
    a01_full, oracle_gate_full   = app_only, nodes of runs/*_m3_oracle_topo_only_<scene>_m3-oracle-v7 (M3 v7 A01, A04)
    a01_plain, oracle_gate_plain = app_only, nodes of runs/*_m3_oracle_topo_only_<scene>_m3-oracle-v5 (M3 v5 A01, A04)
    a00                          = A00 of reports/m3_test_m3-oracle-v7.csv: IDTP, n_gt, n_pred (the test scenes must
                                   have exactly one such row each; dev s01 has none: n_gt is compared with app_only's)
Equal (the four M3 rows) = the integers IDTP, n_gt, n_pred and the hand-off pair counts are identical, hand-off P / R
within 1e-12. Every record must hold the camera sets of the M3 v7 record (an empty or partial record of a failed run
is an error, not a pass).
Exit code 0 = all equal; 1 = a mismatch: stop, run nothing further, read no other row (PREREG section 5).
Kept under reports/ so that src/, scripts/, configs/ stay identical to the freeze commit 4a3f458.
"""
import glob, json, os, sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = {'a01_full': ('m3-oracle-v7', 'app_only'), 'oracle_gate_full': ('m3-oracle-v7', 'nodes'),
       'a01_plain': ('m3-oracle-v5', 'app_only'), 'oracle_gate_plain': ('m3-oracle-v5', 'nodes')}


def one(pattern):
    (p,) = glob.glob(os.path.join(ROOT, 'runs', pattern, 'metrics.json'))   # exactly one record
    return json.load(open(p, encoding='utf-8'))


def same(a, b):
    ints = [(a['global'][k], b['global'][k]) for k in ('idtp', 'n_gt', 'n_pred')] + \
           [(a['handoff'][k], b['handoff'][k]) for k in ('n_gt_pairs', 'n_pred_pairs')]
    flo = [(a['handoff'][k], b['handoff'][k]) for k in ('precision', 'recall')]
    return all(x == y for x, y in ints) and all(abs(x - y) < 1e-12 for x, y in flo)


def main(scenes):
    a00 = pd.read_csv(os.path.join(ROOT, 'reports', 'm3_test_m3-oracle-v7.csv')).query('group == "A00"')
    bad = 0
    for s in scenes:
        m4 = one(f'*_m4_run_{s}_m4-v5')
        m3 = {v: one(f'*_m3_oracle_topo_only_{s}_{v}') for v in {v for v, _ in REF.values()}}
        assert set(m4) == set(m3['m3-oracle-v7']) - {'n_nodes'}, (s, sorted(m4))   # every camera set is in the record
        for cs in sorted(m4):
            for row, (v, grp) in REF.items():
                ok = same(m4[cs][row], m3[v][cs][grp])
                bad += not ok
                print(s, cs, row, '=', v, grp, 'EQUAL' if ok else 'MISMATCH', '| IDTP', m4[cs][row]['global']['idtp'],
                      m3[v][cs][grp]['global']['idtp'])
            g, r = m4[cs]['a00']['global'], a00[(a00.scene == s) & (a00.camera_set == cs)]
            assert len(r) == 1 or (len(r) == 0 and s == 's01'), (s, cs, len(r))   # only the dev scene may lack the row
            if len(r):
                ok = (g['idtp'], g['n_gt'], g['n_pred']) == tuple(int(r.iloc[0][k]) for k in ('idtp', 'n_gt', 'n_pred'))
            else:   # dev scene: no A00 row in the M3 test table
                ok = g['n_gt'] == g['n_pred'] == m3['m3-oracle-v7'][cs]['app_only']['global']['n_gt']
            bad += not ok
            print(s, cs, 'a00', '= M3 v7 A00' if len(r) else '(dev: n_gt only)', 'EQUAL' if ok else 'MISMATCH', '| IDTP', g['idtp'],
                  int(r.iloc[0].idtp) if len(r) else '')
    print('SELF-CHECK', 'PASSED' if not bad else f'FAILED: {bad} mismatches -> stop (PREREG section 5)')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main((sys.argv[1:] or ['s14,s17,s19'])[0].split(',')))
