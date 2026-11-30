"""Analysis of m4-predx-v1 (read-only; spec reports/m4_predx_spec_20261117.md; committed before the run).

    PYTHONPATH=src python -P reports/m4_predx_analysis.py > reports/m4_predx_analysis_m4-predx-v1.log

Checks first (any failure stops the script before anything is written): the spec, the scripts and the m4-pred-v1 outputs equal their
commit; the cross grid's a00 / ceil / a01 rows equal the predicted-front rows of m4-pred-v1 (every column); its topologies have the
edge counts, and its EM fit the purity, of the GT-front job; every all-links IDF1 of the decomposition equals the grid; link counts
add up; the picks of the points equal the fold picks of reports/m4_pred_rows_m4-pred-v1.csv (gt / pred) and of analyse (cross); the
link sets reproduce the net link counts. Then
  B1  the primary contrasts on the cross under F / R1 / R2 (reports/m4_pred_analysis.analyse, unchanged), side by side with the
      predicted front (own history) and the GT front;
  B2  the history effect: cross - pred of every row that uses a topology, per value rule; the contrary-to-expectation test of the spec;
  B3  the history effect on the decomposition (cross - pred at the same point; only F is the same point in both modes);
  A   per mode the contrasts of section 16 on the decomposed IDF1 (all links, same-camera links only, cross-camera links only, the
      interaction, the two Shapley shares, GT boxes counted once per predicted id), on the link counts, and on the link sets
      (links only one of the two rows makes, by kind; change of successor per tracklet).
Writes reports/m4_predx_{rows,contrasts,history,history_decomp,decomp_contrasts,linkdiff}_m4-predx-v1.csv.
"""
import os, sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m4_pred_analysis as A  # noqa: E402
from m4_completeness_analysis import SCENES, TOL, W  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: os.path.join(ROOT, 'reports', f)  # noqa: E731
VERSION = 'm4-predx-v1'
LINKS = os.path.join(ROOT, 'data', 'derived', f'predx_{VERSION}')
ALL = SCENES + ['s01']
TOPO_ROWS = ['em_bonus', 'em_gatea', 'em_gate', 'oracle_bonus', 'oracle_gatea', 'oracle_gate', 'cho_bonus', 'chow_bonus', 'lin_all_bonus',
             'lin_gt_bonus', 'cho', 'chow', 'lin_all', 'lin_gt']
IDF = ['idf1', 'idf1_same', 'idf1_cross', 'idf1_dedup', 'idf1_inter', 'same_sh', 'cross_sh']
COUNTS = ['n_links', 'n_same', 'n_cross', 'same_ok', 'same_wrong', 'same_unknown', 'cross_ok', 'cross_wrong', 'cross_unknown', 'n_detour']
LINK_A2 = ['1a', '3a', '2_cho', '2_lin_all', '2_lin_gt']
KINDS = ['同向，两边都不小于 0.010', '同向，本侧小于 0.010', '同向，参照一侧已小于 0.010', '两边都分不出', '类别变了']
pd.set_option('display.width', 250, 'display.max_columns', 60, 'display.max_rows', 3000)


def committed():
    from cnt.runlog import git
    from m4_predx import OWN, V1_OUT
    st = git('status', '--porcelain', '--', *OWN, *V1_OUT)
    assert not st, 'the spec / scripts / m4-pred-v1 outputs differ from their commit:\n' + st


def trans(cr, br, c, b):
    """how one contrast reads on this side against a reference side (the five kinds of section 16, named neutrally)."""
    if cr != c:
        return KINDS[4]
    if c == '分不出':
        return KINDS[3]
    return KINDS[0] if not br and not b else KINDS[1] if not br else KINDS[2]


def shares(d):
    """interaction and Shapley shares of the two kinds of links; a00 (no link) is the IDF1 of the empty set and cancels in every contrast."""
    a0 = d[d.label == 'a00'].set_index(['mode', 'scene', 'camera_set']).idf1
    z = a0.loc[pd.MultiIndex.from_frame(d[['mode', 'scene', 'camera_set']])].to_numpy()
    return d.assign(idf1_inter=d.idf1 - d.idf1_same - d.idf1_cross + z, same_sh=((d.idf1_same - z) + (d.idf1 - d.idf1_cross)) / 2,
                    cross_sh=((d.idf1_cross - z) + (d.idf1 - d.idf1_same)) / 2)


def checks(g1, gx, d, rows1):
    k = ['scene', 'camera_set', 'setting', 'row', 'h', 'min_score']
    r4 = lambda x: x.assign(h=x.h.round(4), min_score=x.min_score.round(4))  # noqa: E731
    p, x = r4(g1[g1.front == 'pred']), r4(gx)
    cols = ['idf1', 'handoff_p', 'handoff_r', 'handoff_f1', 'n_gt_pairs', 'n_pred_pairs', 'n_ids', 'n_pairs', 'n_tracklets', 'n_gt', 'n_pred', 'n_ign', 'n_multi']
    for rows in (['a00', 'ceil'], ['a01']):
        m = x[x.row.isin(rows)].merge(p[p.row.isin(rows)], on=k, suffixes=('', '_p'), validate='one_to_one')
        assert len(m) == len(x[x.row.isin(rows)]) == len(p[p.row.isin(rows)]) > 0
        for c in cols:
            assert m[[c, f'{c}_p']].notna().all().all() and (m[c] - m[f'{c}_p']).abs().max() < TOL, ('check failed: cross differs from the predicted front', rows, c)
    print(f'check 1 passed: the cross rows a00, ceil and a01 equal the predicted-front rows of m4-pred-v1 in every column ({len(x[x.row.isin(["a00", "ceil", "a01"])])} rows)')
    e = lambda y: y[y.setting != 'none'].groupby(['scene', 'camera_set', 'setting', 'row', 'h']).n_edges.agg(['min', 'max', 'count'])  # noqa: E731
    eg, ex = e(r4(g1[g1.front == 'gt'])), e(x)
    assert (eg['min'] == eg['max']).all() and (ex['min'] == ex['max']).all() and eg.index.equals(ex.index) and (eg['min'] == ex['min']).all() \
        and (eg['count'] == ex['count']).all(), 'check failed: the cross topologies differ from the GT-front topologies (edge counts)'
    pu = lambda y: y[y.row.isin(['em_gate', 'em_bonus'])].groupby(['scene', 'camera_set', 'setting', 'row', 'h'])[['em_purity_p', 'em_purity_r']].agg(['min', 'max', 'count'])  # noqa: E731
    pg, px = pu(r4(g1[g1.front == 'gt'])), pu(x)
    assert len(px) > 0 and pg.index.equals(px.index) and (pg - px).abs().max().max() < TOL and \
        (px.xs('min', axis=1, level=1) == px.xs('max', axis=1, level=1)).all().all(), 'check failed: the cross EM fit differs from the GT-front EM fit (purity)'
    print(f'check 2 passed: every topology of the cross has the edge count of the GT-front job ({len(ex)} (scene, camera set, setting, row, h));'
          f' the EM fit has the GT-front purity ({len(px)})')
    assert (d.idf1 - d.grid_idf1).abs().max() < TOL and (d.n_ids == d.grid_n_ids).all()
    lk = d[d.setting != 'none']
    assert (lk.n_links == lk.grid_n_tracklets - lk.grid_n_ids).all() and (lk.n_same + lk.n_cross == lk.n_links).all()
    assert (lk.same_ok + lk.same_wrong + lk.same_unknown == lk.n_same).all() and (lk.cross_ok + lk.cross_wrong + lk.cross_unknown == lk.n_cross).all()
    assert (d[d['mode'] == 'gt'][['same_unknown', 'cross_unknown']].fillna(0) == 0).all().all()
    print(f'check 3 passed: {len(d)} decomposition points, all-links IDF1 and n_ids equal the grid; link counts add up; no unknown identity on the GT front')
    rr = rows1.set_index(['front', 'camera_set', 'setting', 'row', 'rule'])
    n = 0
    for (mode, cs, sn, lab, rule), q in d[d['mode'].isin(['gt', 'pred']) & (d.setting != 'none')].groupby(['mode', 'camera_set', 'setting', 'label', 'rule']):
        q, ref = q.set_index('scene'), rr.loc[(mode, cs, sn, lab, rule)]
        assert ' '.join(f'{s}:{q.h[s]:g}/{q.min_score[s]:g}' for s in SCENES) == ref.fold_picks, (mode, cs, sn, lab, rule)
        assert abs(q.h['s01'] - ref.h) < 1e-9 and abs(q.min_score['s01'] - ref.min_score) < 1e-9, (mode, cs, sn, lab, rule)
        n += 1
    print(f'check 4 passed: the picks of the gt / pred points equal reports/m4_pred_rows_m4-pred-v1.csv ({n} (mode, cell, row, rule))')
    pl = lk[(lk.setting == 'plain') & ~lk.label.isin(A.OPP)]
    print(f'report: plain points (competitor own scoring left out) with a same-camera link: {int((pl.n_same > 0).sum())} of {len(pl)};',
          'by label', pl[pl.n_same > 0].groupby(['mode', 'label']).size().to_dict())


def history(rows):
    """B2: cross - pred of every row with a topology (and a01, which must be 0), per cell and value rule."""
    out = []
    r = rows.set_index(['front', 'camera_set', 'setting', 'row', 'rule'])
    for (cs, sn, row, rule) in r.loc['cross'].index:
        if row not in TOPO_ROWS + ['a01']:
            continue
        a, b = r.loc[('cross', cs, sn, row, rule)], r.loc[('pred', cs, sn, row, rule)]
        dd = pd.Series({s: a[f'idf1_{s}'] - b[f'idf1_{s}'] for s in SCENES})
        c, small = A.read(dd)
        out.append({'camera_set': cs, 'setting': sn, 'row': row, 'rule': rule, 'cross_tune': a.idf1_tune, 'pred_tune': b.idf1_tune,
                    'gt_tune': r.loc[('gt', cs, sn, row, rule)].idf1_tune, 'diff_tune': dd.mean(), 'wzl': W(dd), 'class': c, 'below_margin': small,
                    **{f'diff_{s}': dd[s] for s in SCENES}, 'diff_s01': a.idf1_s01 - b.idf1_s01,
                    'pick_cross': f'{a.h:g}/{a.min_score:g}', 'pick_pred': f'{b.h:g}/{b.min_score:g}'})
    return pd.DataFrame(out)


def pairs(d, m4):
    """the (mode, cell, contrast, rule) of section 16 with the (label, rule) of each side, the rule pairing of m4_pred_analysis.analyse."""
    have = set(map(tuple, d[['mode', 'camera_set', 'setting', 'label', 'rule']].drop_duplicates().to_numpy()))
    for mode in ['gt', 'pred', 'cross']:
        for cs in m4['controls']:
            for sn in m4['em_settings']:
                for lab, a, b in A.PRIMARY + A.SECONDARY + (A.PLAIN_ONLY if sn == 'plain' else []):
                    for rule in ['F', 'R1', 'R2']:
                        ra, rb = [rule if (mode, cs, sn, x, rule) in have else 'R1' for x in (a, b)]
                        if rule == 'R2' and not (a in A.CORE or b in A.CORE) or rule == 'R2' and {ra, rb} == {'R1', 'R2'} and 'a01' not in (a, b):
                            continue
                        yield mode, cs, sn, lab, rule, (lab, a, b) in A.PRIMARY, (a, ra), (b, rb)


def decomp_contrasts(d, m4):
    """A: the contrasts of section 16 on the decomposed IDF1 and on the link counts, per mode, cell and value rule."""
    v = d.set_index(['mode', 'camera_set', 'setting', 'label', 'rule', 'scene']).sort_index()
    out = []
    for mode, cs, sn, lab, rule, prim, (a, ra), (b, rb) in pairs(d, m4):
        xa, xb = v.loc[(mode, cs, sn, a, ra)], v.loc[(mode, cs, sn, b, rb)]
        for met in IDF + COUNTS:
            dd = (xa[met] - xb[met])[SCENES].astype(float)
            c, small = A.read(dd) if met in IDF else (None, None)
            out.append({'mode': mode, 'camera_set': cs, 'setting': sn, 'contrast': lab, 'rule': rule, 'primary': prim, 'metric': met,
                        'diff_tune': dd.mean(), 'wzl': W(dd), 'class': c, 'below_margin': small, **{f'diff_{s}': dd[s] for s in SCENES},
                        'diff_s01': float(xa[met]['s01'] - xb[met]['s01']), 'a_tune': xa[met][SCENES].mean(), 'b_tune': xb[met][SCENES].mean()})
    return pd.DataFrame(out)


def history_decomp(d):
    """B3: cross - pred of the same (cell, label, rule) on the decomposed IDF1 and the link counts (only F is the same point in both modes)."""
    k = ['camera_set', 'setting', 'label', 'rule', 'scene']
    q = d[d.setting != 'none']
    x, p = (q[q['mode'] == m].set_index(k)[IDF + COUNTS] for m in ('cross', 'pred'))
    assert x.index.is_unique and x.index.sort_values().equals(p.index.sort_values())
    dd = (x - p.loc[x.index]).reset_index()
    assert (dd[dd.label == 'a01'][IDF + COUNTS].fillna(0).abs().to_numpy() < TOL).all(), 'a01 must not change with the history'
    out = []
    for (cs, sn, lab, rule), gg in dd[dd.scene.isin(SCENES)].groupby(['camera_set', 'setting', 'label', 'rule']):
        gg = gg.set_index('scene')
        for met in IDF + COUNTS:
            s = gg[met].astype(float)
            c, small = A.read(s) if met in IDF else (None, None)
            out.append({'camera_set': cs, 'setting': sn, 'label': lab, 'rule': rule, 'metric': met, 'diff_tune': s.mean(), 'wzl': W(s),
                        'class': c, 'below_margin': small, **{f'diff_{z}': s[z] for z in SCENES}})
    return pd.DataFrame(out)


def kinds(cam, gid, r, k):
    """kind of every link: same / cross camera x ok / wrong / unknown identity (as m4_predx.measure)."""
    same = cam[r] == cam[k]
    unk = (gid[r] < 0) | (gid[k] < 0)
    ok = (gid[r] == gid[k]) & ~unk
    idt = np.where(unk, 'unknown', np.where(ok, 'ok', 'wrong'))
    return np.char.add(np.where(same, 'same_', 'cross_'), idt)


def linkdiff(d, m4):
    """A2 link sets: per contrast 1a / 3a / 2_* and scene, the links only row A makes and only row B makes, by kind, and per predecessor
    tracklet the change of its successor. Checks that the set differences reproduce the net link counts of the two points."""
    v = d.set_index(['mode', 'camera_set', 'setting', 'label', 'rule', 'scene']).sort_index()
    cache, out = {}, []
    K = [f'{a}_{b}' for a in ('same', 'cross') for b in ('ok', 'wrong', 'unknown')]
    for mode, cs, sn, lab, rule, prim, (a, ra), (b, rb) in pairs(d, m4):
        if lab not in LINK_A2:
            continue
        for s in ALL:
            if (mode, s, cs) not in cache:
                z = np.load(os.path.join(LINKS, f'links_{mode}_{s}_{cs}.npz'))
                cache.clear()
                cache[mode, s, cs] = z
            z = cache[mode, s, cs]
            pa, pb = v.loc[(mode, cs, sn, a, ra, s)], v.loc[(mode, cs, sn, b, rb, s)]
            (r1, k1), (r2, k2) = z[f'{int(pa.link_key)}_rk'], z[f'{int(pb.link_key)}_rk']
            cam, gid = z['cam'], z['gid']
            la, lb = set(zip(r1.tolist(), k1.tolist())), set(zip(r2.tolist(), k2.tolist()))
            oa, ob = np.array(sorted(la - lb)).reshape(-1, 2), np.array(sorted(lb - la)).reshape(-1, 2)
            ka = pd.Series(kinds(cam, gid, oa[:, 0], oa[:, 1])).value_counts().reindex(K, fill_value=0)
            kb = pd.Series(kinds(cam, gid, ob[:, 0], ob[:, 1])).value_counts().reindex(K, fill_value=0)
            for kk in K:   # the set differences reproduce the net counts of the two points
                assert ka[kk] - kb[kk] == pa[kk] - pb[kk], (mode, cs, sn, lab, rule, s, kk)
            sa, sb = dict(zip(r1.tolist(), k1.tolist())), dict(zip(r2.tolist(), k2.tolist()))
            ty = lambda i, j: 'same' if cam[i] == cam[j] else 'cross'  # noqa: E731
            ch = {'unchanged': 0, 'same_to_cross': 0, 'cross_to_same': 0, 'changed_same_kind': 0, 'gained': 0, 'lost': 0}
            for i in set(sa) | set(sb):
                if i not in sb:
                    ch['gained'] += 1
                elif i not in sa:
                    ch['lost'] += 1
                elif sa[i] == sb[i]:
                    ch['unchanged'] += 1
                else:
                    ch[{('same', 'cross'): 'same_to_cross', ('cross', 'same'): 'cross_to_same'}.get((ty(i, sb[i]), ty(i, sa[i])), 'changed_same_kind')] += 1
            out.append({'mode': mode, 'camera_set': cs, 'setting': sn, 'contrast': lab, 'rule': rule, 'scene': s, 'n_a': len(la), 'n_b': len(lb),
                        'n_common': len(la & lb), **{f'only_a_{kk}': int(ka[kk]) for kk in K}, **{f'only_b_{kk}': int(kb[kk]) for kk in K}, **ch})
    return pd.DataFrame(out)


def contrary(hi, cx):
    """the spec's contrary-to-expectation test (rule F only)."""
    f = hi[hi.rule == 'F']
    n = {row: int((f[(f.row == row)]['class'] == '小于').sum()) for row in ('em_bonus', 'oracle_bonus')}
    pl = cx[(cx.rule == 'F') & (cx.contrast == '1a') & (cx.setting == 'plain')].set_index('camera_set')['class'].to_dict()
    flag = any(v >= 2 for v in n.values()) or '大于' in pl.values()
    print(f"\n== contrary to the expectation of the spec (rule F): cells with a 'smaller' history effect: {n} (contrary if any row has >= 2);"
          f" 1a on the cross, plain: {pl} (contrary if any is 大于) -> {'CONTRARY TO EXPECTATION' if flag else 'not contrary'}")
    for rule in ['F', 'R1', 'R2']:
        q = hi[hi.rule == rule]
        print(f"   rule {rule}: cells with a 'smaller' history effect per row:",
              {row: int((q[q.row == row]['class'] == '小于').sum()) for row in ('em_bonus', 'oracle_bonus') if (q.row == row).any()},
              '| 1a on the cross, plain:', cx[(cx.rule == rule) & (cx.contrast == '1a') & (cx.setting == 'plain')].set_index('camera_set')['class'].to_dict())


def main():
    from m4_pred import N_ROWS
    sys.stdout.reconfigure(encoding='utf-8')
    committed()
    m4 = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'm4.yaml'), encoding='utf-8'))
    g1 = pd.read_csv(R(f'm4_pred_grid_{A.VERSION}.csv'))
    gx = pd.read_csv(R(f'm4_predx_grid_{VERSION}.csv'))
    d = shares(pd.read_csv(R(f'm4_predx_decomp_{VERSION}.csv')))
    rows1 = pd.read_csv(R(f'm4_pred_rows_{A.VERSION}.csv'))
    assert set(gx.scene) == set(ALL) and len(gx) == 7 * 2 * N_ROWS and (gx.front == 'cross').all()
    checks(g1, gx, d, rows1)
    rows, cons = A.analyse(pd.concat([g1, gx], ignore_index=True), m4)
    r1 = rows1.set_index(['front', 'camera_set', 'setting', 'row', 'rule']).idf1_tune
    rr = rows[rows.front != 'cross'].set_index(['front', 'camera_set', 'setting', 'row', 'rule']).idf1_tune
    assert (rr - r1.loc[rr.index]).abs().max() < TOL, 'the gt / pred rows differ from m4-pred-v1'
    rx, n = rows[rows.front == 'cross'].set_index(['camera_set', 'setting', 'row', 'rule']), 0
    for (cs, sn, lab, rule), q in d[(d['mode'] == 'cross') & (d.setting != 'none')].groupby(['camera_set', 'setting', 'label', 'rule']):
        q, ref = q.set_index('scene'), rx.loc[(cs, sn, lab, rule)]
        assert ' '.join(f'{s}:{q.h[s]:g}/{q.min_score[s]:g}' for s in SCENES) == ref.fold_picks and abs(q.h['s01'] - ref.h) < 1e-9 \
            and abs(q.min_score['s01'] - ref.min_score) < 1e-9, ('cross picks', cs, sn, lab, rule)
        n += 1
    print(f'check 4b passed: the picks of the cross points equal analyse ({n})')
    k = ['camera_set', 'setting', 'contrast', 'rule']
    cx = cons[cons.front == 'cross'].join(cons[cons.front == 'pred'].set_index(k)[['class', 'below_margin', 'diff_tune', 'wzl']].add_suffix('_pred'), on=k)
    cx['vs_pred'] = [trans(*z) for z in zip(cx.class_pred, cx.below_margin_pred, cx['class'], cx.below_margin)]
    cx['vs_gt'] = [trans(*z) for z in zip(cx.class_gt, cx.below_margin_gt, cx['class'], cx.below_margin)]
    cx = cx.drop(columns=['transition', 'same_class'])   # analyse() names the non-GT side 'predicted front'; vs_gt carries it with neutral labels
    hi = history(rows)
    assert (hi[hi.row == 'a01'].diff_tune.abs() < TOL).all(), 'a01 does not use a topology: its history effect must be 0'
    hd = history_decomp(d)
    dc = decomp_contrasts(d, m4)
    ci = cons.rename(columns={'front': 'mode'}).set_index(['mode', 'camera_set', 'setting', 'contrast', 'rule'])
    di = dc[dc.metric == 'idf1'].set_index(['mode', 'camera_set', 'setting', 'contrast', 'rule'])
    assert di.index.is_unique and di.index.sort_values().equals(ci.index.sort_values()), 'check 5 failed: the contrast sets differ'
    assert (di.diff_tune - ci.diff_tune.loc[di.index]).abs().max() < TOL and (di['class'] == ci['class'].loc[di.index]).all()
    print(f'check 5 passed: the all-links contrasts of the decomposition equal the contrasts of the grids, same set ({len(di)})')
    sh = dc[dc.metric.isin(['same_sh', 'cross_sh', 'idf1'])].pivot_table(index=['mode', 'camera_set', 'setting', 'contrast', 'rule'], columns='metric', values='diff_tune')
    assert ((sh.same_sh + sh.cross_sh - sh.idf1).abs() < 1e-9).all(), 'the two Shapley shares must add up to the all-links difference'
    ld = linkdiff(d, m4)
    print(f'check 6 passed: the link sets reproduce the net link counts of both points ({len(ld)} (mode, cell, contrast, rule, scene))')
    rows.to_csv(R(f'm4_predx_rows_{VERSION}.csv'), index=False)
    cx.to_csv(R(f'm4_predx_contrasts_{VERSION}.csv'), index=False)
    hi.to_csv(R(f'm4_predx_history_{VERSION}.csv'), index=False)
    hd.to_csv(R(f'm4_predx_history_decomp_{VERSION}.csv'), index=False)
    dc.to_csv(R(f'm4_predx_decomp_contrasts_{VERSION}.csv'), index=False)
    ld.to_csv(R(f'm4_predx_linkdiff_{VERSION}.csv'), index=False)

    print('\n== B. the cross: GT-front history (zones and topologies), predicted tracklets evaluated')
    print('\nrows, mean tune IDF1 (F / R1 / R2) on the three modes')
    print(rows.pivot(index=['camera_set', 'setting', 'row'], columns=['front', 'rule'], values='idf1_tune').round(4).to_string())
    show = ['diff_tune', 'wzl', 'class', 'below_margin', 'diff_s01', 'diff_tune_pred', 'class_pred', 'below_margin_pred', 'vs_pred', 'diff_tune_gt',
            'class_gt', 'below_margin_gt', 'vs_gt', 'handoff_diff_tune', 'handoff_wzl']
    for rule in ['F', 'R1', 'R2']:
        print(f'\n== B1 contrasts on the cross, rule {rule} (vs_pred: against the predicted front with its own history; vs_gt: against the GT front)')
        print(cx[cx.rule == rule].set_index(['camera_set', 'setting', 'contrast'])[show].round(5).to_string())
    p = cx[cx.primary]
    for ref in ['vs_pred', 'vs_gt']:
        print(f'\nprimary contrasts on the cross, {ref}: kinds per rule')
        print(pd.crosstab(p[ref], p.rule).reindex(KINDS).fillna(0).astype(int).to_string())
    print('\nprimary contrasts whose class on the cross differs from the predicted front (own history)')
    print(p[p.vs_pred == KINDS[4]].set_index(['rule', 'camera_set', 'setting', 'contrast'])[['class_pred', 'diff_tune_pred', 'wzl_pred', 'class', 'diff_tune', 'wzl']].round(5).to_string())
    print('\n== B2 history effect: cross - pred per row (six tune scenes; a01 is 0)')
    print(hi.set_index(['camera_set', 'setting', 'row', 'rule'])[['pred_tune', 'cross_tune', 'gt_tune', 'diff_tune', 'wzl', 'class', 'below_margin', 'diff_s01', 'pick_pred', 'pick_cross']].round(5).to_string())
    contrary(hi, cx)
    print('\n== B3 history effect on the decomposition, rule F (the same point in both modes), cross - pred, tune mean (class, positive / zero / negative)')
    q = hd[(hd.rule == 'F') & (hd.label != 'a01')]
    print(q.assign(v=q.diff_tune.round(4).astype(str) + ' ' + q['class'].fillna('') + ' (' + q.wzl + ')').pivot_table(
        index=['camera_set', 'setting', 'label'], columns='metric', values='v', aggfunc='first')[IDF + COUNTS].to_string())

    print('\n== A. decomposition (links of the association at the points of the value rules)')
    sel = d[(d.setting != 'none') & d.scene.isin(SCENES)].groupby(['mode', 'camera_set', 'setting', 'label', 'rule'])[COUNTS + IDF].mean()
    sel['share_same'] = sel.n_same / sel.n_links
    print('\nlink counts, share of same-camera links and decomposed IDF1, tune means (rule F; the other rules in the csv)')
    print(sel.xs('F', level='rule').round(4).to_string())
    print('\nrealised double counting, tune mean of IDF1 - IDF1 (each GT box once per predicted id), rule F')
    rd = d[d.scene.isin(SCENES) & (d.rule == 'F')].assign(dc=lambda q: q.idf1 - q.idf1_dedup)
    print(rd.pivot_table(index=['camera_set', 'setting', 'label'], columns='mode', values='dc', aggfunc='mean').round(5).to_string())
    print('\nper-point maximum of the realised double counting by mode and setting:',
          d.assign(dc=d.idf1 - d.idf1_dedup).groupby(['mode', 'setting']).dc.max().round(5).to_dict())
    pr = dc[dc.primary & dc.metric.isin(IDF)]
    a = pr[pr.metric == 'idf1'].set_index(['mode', 'camera_set', 'setting', 'contrast', 'rule'])
    b = pr[pr.metric == 'idf1_dedup'].set_index(['mode', 'camera_set', 'setting', 'contrast', 'rule'])
    ch = (a['class'] != b['class']) | (a.below_margin != b.below_margin)
    print(f'\n== A1 primary contrasts whose class or below-0.010 note changes when every GT box counts once per predicted id (picks unchanged): {int(ch.sum())} of {len(ch)}')
    if ch.any():
        print(pd.concat([a[ch][['diff_tune', 'wzl', 'class', 'below_margin']], b[ch][['diff_tune', 'wzl', 'class', 'below_margin']].add_suffix('_dedup')], axis=1).round(5).to_string())
    print('\n== A2 where the difference sits, full setting (plain: both rows of these contrasts have cross-camera links only, see the link tables)')
    for mode in ['pred', 'cross', 'gt']:
        q = pr[(pr['mode'] == mode) & (pr.setting == 'full') & (pr.metric != 'idf1_dedup') & pr.contrast.isin(LINK_A2)]
        q = q.assign(v=q.diff_tune.round(4).astype(str) + ' ' + q['class'] + ' (' + q.wzl + ')')
        print(f'\nmode {mode}: all links / same-camera only / cross-camera only / interaction / Shapley share same / Shapley share cross')
        print(q.pivot_table(index=['camera_set', 'contrast', 'rule'], columns='metric', values='v', aggfunc='first')[[m for m in IDF if m != 'idf1_dedup']].to_string())
    print('\n== A2 link counts: contrast differences (tune mean, positive / zero / negative scenes); full: all counts, plain: cross-camera counts only')
    for sn, cols in [('full', COUNTS), ('plain', ['n_cross', 'cross_ok', 'cross_wrong', 'cross_unknown', 'n_detour'])]:
        q = dc[dc.metric.isin(cols) & (dc.setting == sn) & dc.contrast.isin(LINK_A2)]
        print(f'\nsetting {sn}')
        print(q.assign(v=q.diff_tune.round(1).astype(str) + ' (' + q.wzl + ')').pivot_table(
            index=['mode', 'camera_set', 'contrast', 'rule'], columns='metric', values='v', aggfunc='first')[cols].to_string())
    print('\n== A2 link sets: links only ours / the other row makes, by kind; successor changes per tracklet (tune means)')
    cols = [c for c in ld.columns if c.startswith('only_')] + ['unchanged', 'same_to_cross', 'cross_to_same', 'changed_same_kind', 'gained', 'lost']
    print(ld[ld.scene.isin(SCENES)].groupby(['mode', 'camera_set', 'setting', 'contrast', 'rule'])[['n_a', 'n_b', 'n_common'] + cols].mean().round(1).to_string())


if __name__ == '__main__':
    main()
