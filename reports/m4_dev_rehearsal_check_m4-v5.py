"""One-off check of the dev s01 rehearsal of the frozen m4-v5 pipeline (run from the repo root; reads run records and
report CSVs only). Kept outside scripts/ so that scripts/ stays identical to the freeze commit.
    python reports/m4_dev_rehearsal_check_m4-v5.py > reports/m4_dev_rehearsal_m4-v5.log"""
import json

import pandas as pd

VAL = [('global', 'idf1'), ('handoff', 'precision'), ('handoff', 'recall'), ('handoff', 'f1')]
m5 = json.load(open('runs/20261115_m4_run_s01_m4-v5/metrics.json'))
m4 = json.load(open('runs/20261114_m4_run_s01_m4-v4/metrics.json'))
m3 = json.load(open('runs/20261111_m3_oracle_topo_only_s01_m3-oracle-v7/metrics.json'))
print('rows per camera set:', {cs: len(v) for cs, v in m5.items()})
print('== 1 the five method rows against the m4-v4 record of s01 (max abs difference over IDF1, hand-off P / R / F1; edges)')
for cs in m5:
    for r in ['cho', 'lin_all', 'lin_gt', 'em_full', 'em_plain']:
        d = max(abs(m5[cs][r][a][b] - m4[cs][r][a][b]) for a, b in VAL)
        print(cs, r, '%.1e' % d, 'zone links', m5[cs][r]['n_zone_links'], m4[cs][r]['n_zone_links'], 'IDF1 %.4f' % m5[cs][r]['global']['idf1'])
print('== 2 a01_full and oracle_gate_full against the M3 v7 record of s01')
print('M3 v7 groups:', {cs: list(m3[cs]) for cs in ['cams11']})
for cs in m5:
    for r, cands in [('a01_full', ['A01', 'app_only', 'a01']), ('oracle_gate_full', ['A04', 'A04_nodes', 'oracle_nodes', 'nodes'])]:
        hit = [k for k in m3[cs] if any(c.lower() in k.lower() for c in cands)]
        for k in hit:
            x = m3[cs][k]
            if 'global' in x:
                d = max(abs(m5[cs][r][a][b] - x[a][b]) for a, b in VAL if a in x and b in x[a])
                print(cs, r, 'vs M3', k, 'max abs difference %.1e' % d, '| IDF1 %.4f vs %.4f' % (m5[cs][r]['global']['idf1'], x['global']['idf1']))
print('== 3 table and bootstrap files')
t = pd.read_csv('reports/m4_test_m4-v5_s01.csv')
b = pd.read_csv('reports/m4_test_block_bootstrap_m4-v5_s01.csv')
print('table rows', len(t), 'scenes', sorted(t.scene.unique()), 'groups per camera set', t[t.scene == 's01'].groupby('camera_set').group.nunique().to_dict())
tt = t[t.scene == 's01'].set_index(['camera_set', 'group'])
d = max(abs(tt.loc[(cs, r), 'idf1'] - m5[cs][r]['global']['idf1']) for cs in m5 for r in m5[cs])
print('table IDF1 vs run record, max abs difference %.1e' % d)
print('bootstrap rows', len(b), '=', b.comparison.nunique(), 'pairs x', b.camera_set.nunique(), 'camera sets x', b.metric.nunique(),
      'metrics', sorted(b.metric.unique()), 'x block lengths', sorted(b.block_s.unique()), '| B', sorted(b.B.unique()))
o = b[(b.block_s == 30) & (b.metric == 'idf1')]
chk = [abs(r.observed - (tt.loc[(r.camera_set, r.comparison.split('-')[0]), 'idf1'] - tt.loc[(r.camera_set, r.comparison.split('-')[1]), 'idf1']))
       for r in o.itertuples()]
print('bootstrap observed IDF1 difference vs table difference, max abs %.1e' % max(chk))
print('bca_reliable False:', b.groupby(['block_s', 'metric']).bca_reliable.apply(lambda x: int((~x).sum())).to_dict(), 'of', len(o), 'per cell')
print('== 4 dev s01 differences, 30 s blocks (observed; BCa 95% interval; bca_reliable). ONE dev scene: descriptive only')
pd.set_option('display.width', 250)
keep = ['em_full-a01_full', 'em_plain-a01_plain', 'em_full-cho_bonus_full', 'em_full-chow_bonus_full', 'em_full-lin_all_bonus_full',
        'em_full-lin_gt_bonus_full', 'em_plain-cho_bonus_plain', 'em_plain-chow_bonus_plain', 'em_plain-lin_all_bonus_plain',
        'em_plain-lin_gt_bonus_plain', 'em_full-em_gatea_full', 'em_plain-em_gatea_plain', 'em_gatea_full-a01_full',
        'em_gatea_plain-a01_plain', 'oracle_bonus_full-oracle_gatea_full', 'oracle_bonus_plain-oracle_gatea_plain',
        'em_full-oracle_bonus_full', 'em_plain-oracle_bonus_plain', 'oracle_gate_full-a01_full', 'a01_full-a00']
for m in ['idf1_fixed', 'handoff_f1']:   # idf1_fixed = fixed-matching IDF1, the metric the pre-registration judges
    x = b[(b.block_s == 30) & (b.metric == m) & b.comparison.isin(keep)].copy()
    x['v'] = x.apply(lambda r: '%+.4f [%+.4f, %+.4f]%s' % (r.observed, r.bca_lo, r.bca_hi, '' if r.bca_reliable else ' (BCa unreliable)'), axis=1)
    print(m)
    print(x.pivot(index='comparison', columns='camera_set', values='v').reindex(keep).to_string())
print('== 5 rows (IDF1, hand-off F1) on s01')
print(tt[['idf1', 'handoff_f1']].round(4).unstack(0).to_string())
