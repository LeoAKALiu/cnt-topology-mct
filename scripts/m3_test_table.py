"""M3 test table (P-cross, test scenes) from the saved run records only; no recomputation.

Usage: PYTHONPATH=src python -P scripts/m3_test_table.py [version=m3-oracle-v5]
Reads runs/*_m3_oracle_topo_only_<scene>_<version>/metrics.json and, for A00, runs/*_m2_bounds_<scene>_<gt>/metrics.json
(zero association, 23 FPS). Per scene and pooled over the test scenes: global IDF1 = 2*sum(IDTP) / (sum(n_gt) + sum(n_pred));
hand-off P from summed (predicted pairs that are GT pairs) / predicted pairs, R from summed (GT pairs joined
by the prediction) / GT pairs; the two hit counts differ (cnt.evaluate.handoff_prf). Writes reports/m3_test_<version>.csv.
"""
import glob, json, os, sys

import pandas as pd
import yaml

from cnt import ROOT

GROUPS = [('A00', None), ('A01', 'app_only'), ('A02', 'topo_only'), ('A03', 'joint'), ('A04', 'nodes'), ('A05', 'infer'),
          ('A06', 'weak'), ('A07', 'merge')]


def one(path):
    (p,) = glob.glob(os.path.join(ROOT, 'runs', path, 'metrics.json'))
    return json.load(open(p, encoding='utf-8'))


def rows(version):
    sp = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'splits.yaml'), encoding='utf-8'))
    gtv = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'gt_clean.yaml'), encoding='utf-8'))['version']
    out = []
    for s in [x.split('/')[1] for x in sp['scenes']['test']]:
        m, b = one(f'*_m3_oracle_topo_only_{s}_{version}'), one(f'*_m2_bounds_{s}_{gtv}')
        for cs in sp['camera_sets']:
            for g, var in GROUPS:
                r = b[f'{cs}/zero_association/23fps'] if var is None else m[cs][var]
                h, gl = r['handoff'], r['global']
                out.append({'scene': s, 'camera_set': cs, 'group': g, 'variant': var or 'zero_association',
                            'idtp': gl['idtp'], 'n_gt': gl['n_gt'], 'n_pred': gl['n_pred'], 'idf1': gl['idf1'],
                            'h_tp': round(h['precision'] * h['n_pred_pairs']), 'h_pred': h['n_pred_pairs'],
                            'h_hit': round(h['recall'] * h['n_gt_pairs']),
                            'h_gt': h['n_gt_pairs'], 'handoff_f1': h['f1']})
    return pd.DataFrame(out)


def pooled(d):
    g = d.groupby(['camera_set', 'group'])[['idtp', 'n_gt', 'n_pred', 'h_tp', 'h_hit', 'h_pred', 'h_gt']].sum()
    g['idf1'] = 2 * g.idtp / (g.n_gt + g.n_pred)
    g['handoff_p'] = (g.h_tp / g.h_pred).fillna(0)
    g['handoff_r'] = g.h_hit / g.h_gt
    g['handoff_f1'] = (2 * g.handoff_p * g.handoff_r / (g.handoff_p + g.handoff_r)).fillna(0)
    return g.reset_index()


def main(version='m3-oracle-v5'):
    d = rows(version)
    p = pooled(d).assign(scene='pooled')
    out = pd.concat([d, p], ignore_index=True)
    out.to_csv(os.path.join(ROOT, 'reports', f'm3_test_{version}.csv'), index=False)
    t = out.pivot_table(index=['camera_set', 'group'], columns='scene', values='idf1').round(4)
    print(t.to_string())
    print(p[['camera_set', 'group', 'handoff_p', 'handoff_r', 'handoff_f1']].round(3).to_string(index=False))


def selftest():
    d = pd.DataFrame({'camera_set': ['c'] * 2, 'group': ['A01'] * 2, 'idtp': [1, 3], 'n_gt': [2, 4], 'n_pred': [2, 4],
                      'h_tp': [1, 0], 'h_hit': [1, 1], 'h_pred': [2, 0], 'h_gt': [2, 2]})
    p = pooled(d).iloc[0]
    assert p.idf1 == 2 * 4 / 12 and p.handoff_p == 0.5 and p.handoff_r == 0.5   # pooled counts, not mean of scene scores
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main(*sys.argv[1:2])
