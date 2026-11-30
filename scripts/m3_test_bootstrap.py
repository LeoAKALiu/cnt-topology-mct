"""Scene-level bootstrap of the M3 test differences, exact: all n^n ordered resamples of the n test scenes (27 for 3).

Usage: PYTHONPATH=src python -P scripts/m3_test_bootstrap.py [version=m3-oracle-v5]
Input: per-scene counts in reports/m3_test_<version>.csv (scripts/m3_test_table.py); nothing is recomputed from data.
For each resample, pooled IDF1 = 2*sum(IDTP)/(sum(n_gt)+sum(n_pred)) and pooled hand-off F1 from summed counts, per group;
a comparison is the difference group - reference. Reported: observed pooled difference, per-scene differences, the
share of resamples with difference > 0, and the 2.5 / 97.5 percentiles of the 27 equally weighted resamples.
With 3 scenes the percentiles come from at most 10 distinct values and cannot be read as a 95% interval; the exact
one-sided sign test on 3 scenes cannot go below p = 1/8.
Writes reports/m3_test_bootstrap_<version>.csv.
"""
import itertools, os, sys

import numpy as np
import pandas as pd

from cnt import ROOT

PAIRS = [('A02', 'A00'), ('A01', 'A00'), ('A03', 'A01'), ('A04', 'A03'), ('A04', 'A01'), ('A05', 'A01'), ('A05', 'A03'),
         ('A06', 'A05'), ('A07', 'A05'), ('A07', 'A01')]
COUNTS = ['idtp', 'n_gt', 'n_pred', 'h_tp', 'h_hit', 'h_pred', 'h_gt']


def metrics(c):
    """c: summed counts (array over COUNTS) -> (IDF1, hand-off F1)."""
    idtp, ng, npred, ht, hh, hp, hg = c
    p, r = (ht / hp if hp else 0.0), (hh / hg if hg else 0.0)
    return 2 * idtp / (ng + npred), (2 * p * r / (p + r) if p + r else 0.0)


def boot(d, pairs=PAIRS):
    """d: per-scene rows of one camera set -> DataFrame, one row per (comparison, metric) of pairs (group, reference)."""
    scenes = sorted(d.scene.unique())
    C = {g: {s: r[COUNTS].to_numpy(float) for s, r in gg.set_index('scene').iterrows()} for g, gg in d.groupby('group')}
    samples = list(itertools.product(scenes, repeat=len(scenes)))
    out = []
    for g, ref in pairs:
        for k, name in enumerate(['idf1', 'handoff_f1']):
            diff = lambda ss: metrics(sum(C[g][s] for s in ss))[k] - metrics(sum(C[ref][s] for s in ss))[k]  # noqa: E731
            b = np.array([diff(ss) for ss in samples])
            out.append({'comparison': f'{g}-{ref}', 'metric': name, 'observed': diff(scenes),
                        **{f'diff_{s}': diff([s]) for s in scenes}, 'share_gt0': float((b > 0).mean()),
                        'p2.5': float(np.percentile(b, 2.5)), 'p97.5': float(np.percentile(b, 97.5)),
                        'n_resamples': len(b), 'n_distinct': len(np.unique(b.round(12)))})
    return pd.DataFrame(out)


def main(version='m3-oracle-v5'):
    t = pd.read_csv(os.path.join(ROOT, 'reports', f'm3_test_{version}.csv'))
    t = t[t.scene != 'pooled']
    res = pd.concat([boot(g).assign(camera_set=cs) for cs, g in t.groupby('camera_set')], ignore_index=True)
    res.to_csv(os.path.join(ROOT, 'reports', f'm3_test_bootstrap_{version}.csv'), index=False)
    cols = ['camera_set', 'comparison', 'observed'] + [c for c in res if c.startswith('diff_')] + ['share_gt0', 'p2.5', 'p97.5']
    for m, r in res.groupby('metric', sort=False):
        print('==', m)
        print(r[cols].round(4).to_string(index=False))


def selftest():
    # two scenes; A01 beats A00 in both -> every resample > 0; observed = pooled difference, not the mean
    rows = []
    for s, (a0, a1) in {'x': (10, 20), 'y': (30, 33)}.items():
        for g, idtp in [('A00', a0), ('A01', a1)]:
            rows.append({'scene': s, 'group': g, 'idtp': idtp, 'n_gt': 50, 'n_pred': 50, 'h_tp': 0, 'h_hit': 0, 'h_pred': 0, 'h_gt': 5})
    base = [r for r in rows if r['group'] == 'A00']
    for g in ['A02', 'A03', 'A04', 'A05', 'A06', 'A07']:
        rows += [dict(r, group=g) for r in base]
    b = boot(pd.DataFrame(rows)).set_index(['comparison', 'metric'])
    r = b.loc[('A01-A00', 'idf1')]
    assert r.n_resamples == 4 and r.share_gt0 == 1.0 and abs(r.observed - 2 * 13 / 200) < 1e-12, r
    assert abs(r.diff_x - 0.2) < 1e-12 and abs(r.diff_y - 0.06) < 1e-12
    assert b.loc[('A01-A00', 'handoff_f1')].observed == 0.0
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main(*sys.argv[1:2])
