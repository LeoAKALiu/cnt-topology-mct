"""Switch ablations on test: split a version step into its switch and the re-chosen thresholds (2x2, diagnostic only).

Usage: PYTHONPATH=src python -P scripts/m3_test_ablation.py [overlap | reentry] [table | block] | --selftest
overlap = v6 -> v7 (switch ov), reentry = v5 -> v6 (switch re). Cells (configs/ablation/, nothing chosen on test), with
old/new = the two frozen versions: old; old thresholds + switch on; new thresholds + switch off; new.
Groups: overlap A01-A06 (A00 depends on neither factor; A07 already uses overlap in every cell); reentry A01-A07.
Effects per group (overlap names; reentry: re, v5, v6):
  ov|v6thr = v6ov - v6, ov|v7thr = v7 - v7no (switch at fixed thresholds); thr|off = v7no - v6, thr|on = v7 - v6ov
  (thresholds at fixed switch); total = v7 - v6 = ov|v6thr + thr|on = thr|off + ov|v7thr; interaction = ov|v7thr - ov|v6thr.
  Shapley shares: ov = (ov|v6thr + ov|v7thr) / 2, thr = (thr|off + thr|on) / 2, summing to total.
table: pooled IDF1 / hand-off F1 from reports/m3_test_<version>.csv (scripts/m3_test_table.py) + the exact scene-level
bootstrap of each effect (scripts/m3_test_bootstrap.boot) -> reports/m3_test_<factor>_ablation.csv,
reports/m3_test_bootstrap_m3-<factor>-ablation.csv.
block: within-scene block bootstrap of each effect (scripts/m3_test_block_bootstrap.main, paired across cells; also
checks that every cell reproduces its saved test run) -> reports/m3_test_block_bootstrap_m3-<factor>-ablation.csv.
"""
import os, sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_test_bootstrap import boot  # noqa: E402
from m3_test_table import pooled  # noqa: E402
from cnt import ROOT  # noqa: E402

ABLATIONS = {   # factor -> (switch tag, old, new, cells {tag: (version, config under configs/)}, groups)
    'overlap': ('ov', 'v6', 'v7', {'v6': ('m3-oracle-v6', 'ablation/m3_oracle_v6.yaml'),
                                   'v6ov': ('m3-oracle-ab-v6thr-ov', 'ablation/m3_oracle_v6thr_ov.yaml'),
                                   'v7no': ('m3-oracle-ab-v7thr-noov', 'ablation/m3_oracle_v7thr_noov.yaml'),
                                   'v7': ('m3-oracle-v7', 'm3_oracle.yaml')}, ['A01', 'A02', 'A03', 'A04', 'A05', 'A06']),
    'reentry': ('re', 'v5', 'v6', {'v5': ('m3-oracle-v5', 'ablation/m3_oracle_v5.yaml'),
                                   'v5re': ('m3-oracle-ab-v5thr-re', 'ablation/m3_oracle_v5thr_re.yaml'),
                                   'v6no': ('m3-oracle-ab-v6thr-nore', 'ablation/m3_oracle_v6thr_nore.yaml'),
                                   'v6': ('m3-oracle-v6', 'ablation/m3_oracle_v6.yaml')},
                ['A01', 'A02', 'A03', 'A04', 'A05', 'A06', 'A07']),
}


def setup(factor):
    """-> (switch tag, cells, groups, effects {name: (cell, reference cell)}, pairs for the bootstraps)."""
    sw, old, new, cells, groups = ABLATIONS[factor]
    on, off = [c for c in cells if c not in (old, new)]   # old thresholds + switch on, new thresholds + switch off
    effects = {f'{sw}|{old}thr': (on, old), f'{sw}|{new}thr': (new, off), 'thr|off': (off, old), 'thr|on': (new, on),
               'total': (new, old)}
    return sw, cells, groups, effects, [(f'{g}@{a}', f'{g}@{b}') for g in groups for a, b in effects.values()]


def decompose(p, sw, cells, effects):
    """p: pooled rows (camera_set, group, cell, idf1, handoff_f1) -> one row per (camera_set, group, metric)."""
    s_old, s_new = list(effects)[:2]
    out = []
    for (cs, g), d in p.groupby(['camera_set', 'group']):
        for m in ['idf1', 'handoff_f1']:
            v = d.set_index('cell')[m]
            e = {k: v[a] - v[b] for k, (a, b) in effects.items()}
            out.append({'camera_set': cs, 'group': g, 'metric': m, **{c: v[c] for c in cells}, **e,
                        'interaction': e[s_new] - e[s_old], f'shapley_{sw}': (e[s_old] + e[s_new]) / 2,
                        'shapley_thr': (e['thr|off'] + e['thr|on']) / 2})
    return pd.DataFrame(out)


def table(factor):
    sw, cells, groups, effects, pairs = setup(factor)
    d = pd.concat([pd.read_csv(os.path.join(ROOT, 'reports', f'm3_test_{v}.csv')).assign(cell=c) for c, (v, _) in cells.items()])
    d = d[d.group.isin(groups)]
    s = d[d.scene != 'pooled']
    p = pd.concat([pooled(g).assign(cell=c) for c, g in s.groupby('cell')], ignore_index=True)
    res = decompose(p, sw, cells, effects)
    res.to_csv(os.path.join(ROOT, 'reports', f'm3_test_{factor}_ablation.csv'), index=False)
    for m, r in res.groupby('metric', sort=False):
        print('==', m)
        print(r.drop(columns='metric').round(4).to_string(index=False))
    tagged = s.assign(group=s.group + '@' + s.cell)
    b = pd.concat([boot(g, pairs).assign(camera_set=cs) for cs, g in tagged.groupby('camera_set')], ignore_index=True)
    b.to_csv(os.path.join(ROOT, 'reports', f'm3_test_bootstrap_m3-{factor}-ablation.csv'), index=False)
    cols = ['camera_set', 'comparison', 'observed'] + [c for c in b if c.startswith('diff_')] + ['share_gt0', 'p2.5', 'p97.5']
    print('== scene-level bootstrap, idf1')
    print(b[b.metric == 'idf1'][cols].round(4).to_string(index=False))


def selftest():
    rows = [{'camera_set': 'x', 'group': 'A01', 'cell': c, 'idf1': v, 'handoff_f1': 0.0}
            for c, v in {'v6': 0.5, 'v6ov': 0.6, 'v7no': 0.45, 'v7': 0.62}.items()]
    sw, cells, _, effects, _ = setup('overlap')
    r = decompose(pd.DataFrame(rows), sw, cells, effects).set_index('metric').loc['idf1']
    assert abs(r['ov|v6thr'] - 0.1) < 1e-12 and abs(r['ov|v7thr'] - 0.17) < 1e-12 and abs(r['thr|off'] + 0.05) < 1e-12
    for a, b in [('ov|v6thr', 'thr|on'), ('thr|off', 'ov|v7thr'), ('shapley_ov', 'shapley_thr')]:
        assert abs(r[a] + r[b] - r.total) < 1e-12, (a, b)
    assert abs(r.interaction - 0.07) < 1e-12
    e = setup('reentry')[3]
    assert e == {'re|v5thr': ('v5re', 'v5'), 're|v6thr': ('v6', 'v6no'), 'thr|off': ('v6no', 'v5'), 'thr|on': ('v6', 'v5re'),
                 'total': ('v6', 'v5')}, e
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
    else:
        factor, mode = (sys.argv[1:] + ['overlap', 'table'][len(sys.argv[1:]):])[:2]
        if mode == 'table':
            table(factor)
        else:
            from m3_test_block_bootstrap import main
            _, cells, _, _, pairs = setup(factor)
            main(f'm3-{factor}-ablation', {c: f for c, (_, f) in cells.items()}, pairs)
