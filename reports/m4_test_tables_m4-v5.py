"""Tables for the M4 test report (m4-v5): reads the committed raw outputs, runs nothing, selects nothing; written after the raw-output
commit. No confirmatory verdict comes from here; the sensitivity labels it prints use the functions of the verdict script.

    python reports/m4_test_tables_m4-v5.py > reports/m4_test_tables_m4-v5.log

Writes (PREREG_m4_test.md section 2, appendix tables 1 and 2; section 6):
  reports/m4_test_appendix1_m4-v5.csv   every scene (and pooled) x 27 rows: IDF1, IDP, IDR, hand-off P / R / F1, GT hand-off pairs
  reports/m4_test_appendix2_m4-v5.csv   opponent + bonus - A01 (Cho wide bin included) and ours' topology with the alpha = 0.6
                                        gate - A01: pooled and per-scene IDF1 differences, point values only (not in PAIRS)
  reports/m4_history_test_m4-v5_summary.csv   per (camera set, row, k): IDF1 mean / min / max over the (scene, subset) jobs,
                                        camera-link P / R / F1 mean (descriptive, no test)
  reports/m4_history_test_m4-v5_summary_by_scene.csv   the same per evaluated scene: mean / min / max over the history subsets
Prints: the pooled table, the labels of the claim pairs under metric idf1 (re-matched in every resample) next to the
confirmatory idf1_fixed labels, the sensitivity rows whose label changes, hand-off F1 labels, unreliable-BCa rows.
"""
import importlib.util, os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: os.path.join(ROOT, 'reports', f)  # noqa: E731
pd.set_option('display.width', 250, 'display.max_columns', 60, 'display.max_rows', 500)
spec = importlib.util.spec_from_file_location('v', R('m4_test_verdicts_m4-v5.py'))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

t = pd.read_csv(R('m4_test_m4-v5.csv'))
assert len(t) == 4 * 2 * 27 and set(t.scene) == {'pooled', 's14', 's17', 's19'}, t.shape
t['idp'], t['idr'] = t.idtp / t.n_pred, t.idtp / t.n_gt
assert ((2 * t.idtp / (t.n_gt + t.n_pred) - t.idf1).abs() < 1e-12).all()
a1 = t[['scene', 'camera_set', 'group', 'idf1', 'idp', 'idr', 'handoff_p', 'handoff_r', 'handoff_f1', 'h_gt', 'h_pred', 'h_tp', 'h_hit']]
a1.to_csv(R('m4_test_appendix1_m4-v5.csv'), index=False)
print('n_gt == n_pred on every row (GT tracklet front end, so IDP = IDR = IDF1):', bool((t.n_gt == t.n_pred).all()))
p = t[t.scene == 'pooled'].set_index(['camera_set', 'group'])
print('\n== pooled table (three test scenes merged by counts)')
print(p[['idf1', 'handoff_p', 'handoff_r', 'handoff_f1', 'h_pred', 'h_gt']].round(4).to_string())

i = t.pivot_table(index=['camera_set', 'group'], columns='scene', values='idf1')
rows = []
for cs in ['cams11', 'cams16']:
    for sn in ['full', 'plain']:
        for a in ['cho_bonus', 'chow_bonus', 'lin_all_bonus', 'lin_gt_bonus', 'em_gate', 'em_gatea', 'em']:
            d = i.loc[(cs, f'{a}_{sn}')] - i.loc[(cs, f'a01_{sn}')]
            rows.append({'camera_set': cs, 'comparison': f'{a}_{sn}-a01_{sn}', **d.round(6).to_dict(), 'scenes_pos': int((d[['s14', 's17', 's19']] > 0).sum())})
a2 = pd.DataFrame(rows)
a2.to_csv(R('m4_test_appendix2_m4-v5.csv'), index=False)
print('\n== appendix 2: row - A01, IDF1, point values (em_gatea / em rows repeat PAIRS entries, as a cross-check)')
print(a2.to_string(index=False))

b = pd.read_csv(R('m4_test_block_bootstrap_m4-v5.csv'))
b30 = b[b.block_s == 30]
print('\nbca_reliable False rows (30 s):', int((~b30.bca_reliable).sum()), 'of', len(b30), '| 60 s:', int((~b[b.block_s == 60].bca_reliable).sum()))
print(b.groupby(['block_s', 'metric']).bca_reliable.agg(lambda x: int((~x).sum())).unstack().to_string())
claims = [c for sn in ('full', 'plain') for c in v.CLAIM_PAIRS(sn)]
out = []
for m in ['idf1_fixed', 'idf1']:
    for x in b30[(b30.metric == m) & b30.comparison.isin(claims)].itertuples():
        lo, hi = (x.bca_lo, x.bca_hi) if x.bca_reliable else (x.basic_lo, x.basic_hi)   # the rule of PREREG section 3
        lab = v.noninf(lo, hi, x.scenes_pos, x.scenes_neg, 3) if x.comparison in v.NONINF else v.robust(lo, hi, x.scenes_pos, x.scenes_neg, 3)[0]
        out.append({'camera_set': x.camera_set, 'comparison': x.comparison, 'metric': m, 'label': lab, 'lo': round(lo, 4), 'hi': round(hi, 4),
                    'interval': 'bca' if x.bca_reliable else 'basic'})
o = pd.DataFrame(out).pivot(index=['camera_set', 'comparison'], columns='metric', values=['label', 'lo', 'hi', 'interval'])
dif = o[o[('label', 'idf1')] != o[('label', 'idf1_fixed')]]
print('\n== claim pairs whose label under metric idf1 (re-matched) differs from idf1_fixed (30 s, BCa):', len(dif), 'of', len(o))
print(dif.to_string())

s = pd.read_csv(R('m4_test_verdicts_m4-v5_sensitivity.csv'))
print('\n== sensitivity rows whose label differs between interval types:', int((~s.all_equal).sum()), 'of', len(s))
print(s[~s.all_equal].to_string(index=False))
s60 = s.pivot(index=['camera_set', 'comparison'], columns='block_s', values='bca')
print('\n== BCa label 30 s vs 60 s blocks, rows that differ:')
print(s60[s60[30] != s60[60]].to_string())

# labels under every interval type and block length, beyond what the sensitivity csv holds (no BCa fallback here)
IV = {'bca': ('bca_lo', 'bca_hi'), 'basic': ('basic_lo', 'basic_hi'), 'percentile': ('p2.5', 'p97.5'), 'studentized': ('stud_lo', 'stud_hi')}


def labels(metric, comps, fn):
    d = b[(b.metric == metric) & b.comparison.isin(comps)]
    out = {}
    for _, x in d.iterrows():
        for bs_iv, (lo, hi) in IV.items():
            out[(x.camera_set, x.comparison, f'{int(x.block_s)}s {bs_iv}')] = fn(x[lo], x[hi], x.scenes_pos, x.scenes_neg, 3)
    return pd.Series(out).unstack()


rob = lambda *a_: v.robust(*a_)[0]  # noqa: E731
r1 = labels('idf1_fixed', v.NONINF, rob)
print('\n== robust label of the non-inferiority pairs (1a, 2, 2w) under every interval x block; rows that change:')
print(r1[r1.nunique(axis=1) > 1].to_string())
hf = labels('handoff_f1', list(b.comparison.unique()), rob)
print('\n== hand-off F1 robust label under every interval x block: rows that change', int((hf.nunique(axis=1) > 1).sum()), 'of', len(hf))
print(hf[hf.nunique(axis=1) > 1].to_string())
ni = labels('idf1_fixed', v.NONINF, v.noninf)
rank = {'refuted': 0, 'undecided': 1, 'holds': 2}
cell = {}
for cs in ['cams11', 'cams16']:
    for sn in ['full', 'plain']:
        g = lambda o: ni.loc[(cs, f'em_{sn}-{o}_{sn}')]  # noqa: E731
        w2 = pd.concat([g('cho_bonus'), g('lin_all_bonus'), g('lin_gt_bonus')], axis=1).apply(lambda r_: min(r_, key=rank.get), axis=1)
        w2w = pd.concat([w2, g('chow_bonus')], axis=1).apply(lambda r_: min(r_, key=rank.get), axis=1)
        cell[(cs, sn, '1a')], cell[(cs, sn, '2')], cell[(cs, sn, '2w')] = g('a01'), w2, w2w
cell = pd.DataFrame(cell).T
print('\n== per-cell 1a / 2 / 2w under every interval x block (the confirmatory one is 30s bca)')
print(cell.to_string())
vd = pd.read_csv(R('m4_test_verdicts_m4-v5.csv'))
h = vd[vd.metric == 'handoff_f1'].drop(columns=['metric', 'noninf'])
print('\n== hand-off F1, every pair (robust label only; not part of claims 1-3)')
print(h.round(4).to_string(index=False))

hist = pd.read_csv(R('m4_history_test_m4-v5.csv'))
assert len(hist) == 111 * 2 * 27 and sorted(hist.k.unique()) == [1, 2, 4, 6], hist.shape
g = hist.groupby(['camera_set', 'row', 'k'])
hs = g.idf1.agg(['mean', 'min', 'max', 'count']).join(g[['cam_link_p_vs_scene_reference', 'cam_link_r_vs_scene_reference',
                                                           'cam_link_f1_vs_scene_reference', 'n_cam_links', 'handoff_f1']].mean())
hs.round(6).to_csv(R('m4_history_test_m4-v5_summary.csv'))
hist.groupby(['camera_set', 'row', 'k', 'eval_scene']).idf1.agg(['mean', 'min', 'max', 'count']).round(6).to_csv(R('m4_history_test_m4-v5_summary_by_scene.csv'))
print('\n== history curve: IDF1 mean over the (scene, subset) jobs by k (count = 18, 45, 45, 3)')
print(hs['mean'].unstack('k').round(4).to_string())
print('\n== history curve: camera-link P / R / F1 vs the scene reference (mean over jobs), topology rows only')
top = hs.loc[(slice(None), ['em_full', 'em_plain', 'cho', 'chow', 'lin_all', 'lin_gt', 'oracle_bonus_full']), :]
print(top[['cam_link_p_vs_scene_reference', 'cam_link_r_vs_scene_reference', 'cam_link_f1_vs_scene_reference', 'n_cam_links']].round(3).to_string())
# k = 6 of the history run is the main run again: same rows, same values
k6 = hist[hist.k == 6].set_index(['eval_scene', 'camera_set', 'row']).idf1
main = t[t.scene != 'pooled'].set_index(['scene', 'camera_set', 'group']).idf1
main.index.names = k6.index.names
print('\nk = 6 history rows equal the main run (max abs IDF1 difference):', float((k6 - main.reindex(k6.index)).abs().max()))
