"""Analysis of the m4-pred-v1 grid (read-only; spec reports/m4_pred_spec_20261117.md; committed before any step that reads identities).

    PYTHONPATH=src python -P reports/m4_pred_analysis.py > reports/m4_pred_analysis_m4-pred-v1.log
    PYTHONPATH=src python -P reports/m4_pred_analysis.py --selftest

Order: the grid is complete; check 1 (GT-front rows = the existing tune grids and the s01 record of m4-v5) and check 3 (predicted
front: box and id counts) stop the script before anything else is computed. Then, per front, camera set, setting and row, the
three value rules of the spec:
  F   every value frozen (configs/m4.yaml)
  R1  h (alpha / lam) frozen, min_score re-picked by nested leave-one-tune-scene-out
  R2  (h, min_score) re-picked jointly, nested; only the rows of CORE (the others have no h grid)
s01: the value at the frozen values (F) and at the pick over all six tune scenes (R1 / R2). Per contrast the six differences, their
reading class (spec) and, for the predicted front, the class of the GT front under the same rule.
Writes reports/m4_pred_rows_m4-pred-v1.csv, m4_pred_contrasts_m4-pred-v1.csv, m4_pred_frontend_m4-pred-v1.csv.
"""
import json, os, sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m4_completeness_analysis import MARGIN, SCENES, TOL, W, at, folds, pick, wzl  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: os.path.join(ROOT, 'reports', f)  # noqa: E731
VERSION = 'm4-pred-v1'
ALL = SCENES + ['s01']
CORE = ['em_bonus', 'em_gatea', 'oracle_bonus', 'oracle_gatea']
OPP = ['cho', 'chow', 'lin_all', 'lin_gt']
GRID_ROW = {'em_gatea': 'em_gate', 'oracle_gatea': 'oracle_gate'}   # the tuned and the untuned gate are two picks of one grid row
# (label, A, B): A - B. The nine primary contrasts of the spec, the wide-bin row 2w, then the secondary ones.
PRIMARY = [('1a', 'em_bonus', 'a01'), ('1b', 'em_gatea', 'a01'), ('1c', 'em_bonus', 'em_gatea'), ('ref', 'oracle_bonus', 'oracle_gatea'),
           ('2_cho', 'em_bonus', 'cho_bonus'), ('2_lin_all', 'em_bonus', 'lin_all_bonus'), ('2_lin_gt', 'em_bonus', 'lin_gt_bonus'),
           ('3a', 'oracle_bonus', 'a01'), ('3b', 'em_bonus', 'oracle_bonus')]
SECONDARY = [('2w', 'em_bonus', 'chow_bonus'), ('s_gate_em', 'em_bonus', 'em_gate'), ('s_gate_oracle', 'oracle_bonus', 'oracle_gate')]
PLAIN_ONLY = [(f's_{o}', 'em_bonus', o) for o in OPP]   # ours against the competitors' own scoring
EDGE = {'bonus': (0.05, 0.5), 'gate': (0.5, 1.0)}        # ends of the lam / alpha grids; thresholds 0 and 0.95
pd.set_option('display.width', 250, 'display.max_columns', 60, 'display.max_rows', 800)


def table(x, col):
    """rows (h, min_score) ascending, columns the six tune scenes and s01."""
    t = x.assign(h=x.h.round(4), min_score=x.min_score.round(4)).pivot(index=['h', 'min_score'], columns='scene', values=col)[ALL].sort_index()
    assert t.notna().all().all()
    return t


def read(d):
    """reading class of six differences A - B (spec) -> (class, mean below MARGIN in absolute value)."""
    w, _, l = wzl(d)
    return ('大于' if d.mean() > 0 and l <= 1 else '小于' if d.mean() < 0 and w <= 1 else '分不出'), bool(abs(d.mean()) < MARGIN)


def values(t, th, fz, row, rule):
    """one row under one value rule -> (IDF1 on the six tune scenes, on s01, hand-off F1 likewise, the pick used for s01, the fold picks).
    t / th: table() of IDF1 / hand-off F1; fz: (h, min_score) frozen."""
    h, ms = round(fz[0], 4), round(fz[1], 4)
    if rule == 'F':
        return t.loc[(h, ms), SCENES], t.loc[(h, ms), 's01'], th.loc[(h, ms), SCENES], th.loc[(h, ms), 's01'], (h, ms), {s: (h, ms) for s in SCENES}
    sub = t if rule == 'R2' and row in CORE else t[t.index.get_level_values('h') == h]
    assert len(sub)
    pk, std = folds(sub), pick(sub, SCENES)
    return at(sub, pk), sub.loc[std, 's01'], at(th, pk), th.loc[std, 's01'], std, pk


def analyse(g, m4):
    from m4_pred import frozen
    rows, cons, val = [], [], {}
    b = g[g.setting == 'none'].set_index(['front', 'camera_set', 'row', 'scene']).idf1
    for (front, cs), gg in g[g.setting != 'none'].groupby(['front', 'camera_set']):
        fz = frozen(m4, cs)
        lo, hi = b[front, cs, 'a00'][ALL], b[front, cs, 'ceil'][ALL]
        for (sn, row), f in fz.items():
            x = gg[(gg.setting == sn) & (gg.row == GRID_ROW.get(row, row))]
            t, th = table(x, 'idf1'), table(x, 'handoff_f1')
            for rule in ['F', 'R1', 'R2']:
                if rule == 'R2' and row not in CORE:
                    continue
                v, v01, hv, h01, std, pk = values(t, th, f, row, rule)
                xs = x[x.scene.isin(SCENES)].assign(h=lambda d: d.h.round(4), min_score=lambda d: d.min_score.round(4)).set_index(['scene', 'h', 'min_score'])
                made = pd.DataFrame([xs.loc[(s, *pk[s]), ['n_tracklets', 'n_ids', 'n_pred_pairs']] for s in SCENES]).astype(float)
                val[front, cs, sn, row, rule] = (v, v01, hv, h01)
                kind = 'gate' if 'gate' in row else 'bonus'
                rows.append({'front': front, 'camera_set': cs, 'setting': sn, 'row': row, 'rule': rule, 'idf1_tune': v.mean(),
                             **{f'idf1_{s}': v[s] for s in SCENES}, 'idf1_s01': v01, 'handoff_f1_tune': hv.mean(), 'handoff_f1_s01': h01,
                             'pos_tune': ((v - lo[SCENES]) / (hi[SCENES] - lo[SCENES])).mean(), 'pos_s01': (v01 - lo['s01']) / (hi['s01'] - lo['s01']),
                             'a00_tune': lo[SCENES].mean(), 'ceil_tune': hi[SCENES].mean(), 'a00_s01': lo['s01'], 'ceil_s01': hi['s01'],
                             'h': std[0], 'min_score': std[1], 'frozen_h': f[0], 'frozen_min_score': f[1],
                             'on_edge': bool(rule != 'F' and (std[1] in (0.0, 0.95) or (rule == 'R2' and std[0] in EDGE[kind]))),
                             'fold_picks': ' '.join(f'{s}:{pk[s][0]:g}/{pk[s][1]:g}' for s in SCENES),
                             'fold_on_edge': sum(p[1] in (0.0, 0.95) or (rule == 'R2' and p[0] in EDGE[kind]) for p in pk.values()) if rule != 'F' else 0,
                             'links_tune': (made.n_tracklets - made.n_ids).mean(), 'cross_pairs_tune': made.n_pred_pairs.mean(),
                             'n_edges_tune': x[x.scene.isin(SCENES)].n_edges.mean(), 'n_edges_s01': x[x.scene == 's01'].n_edges.mean()})
        for sn in m4['em_settings']:
            for lab, A, B in PRIMARY + SECONDARY + (PLAIN_ONLY if sn == 'plain' else []):
                for rule in ['F', 'R1', 'R2']:
                    ra, rb = [rule if (front, cs, sn, r, rule) in val else 'R1' for r in (A, B)]
                    if rule == 'R2' and not (A in CORE or B in CORE) or rule == 'R2' and {ra, rb} == {'R1', 'R2'} and 'a01' not in (A, B):
                        continue   # R2 only where both sides have it (a01 has no h: its R1 is its R2)
                    (va, a01, ha, ha01), (vb, b01, hb, hb01) = val[front, cs, sn, A, ra], val[front, cs, sn, B, rb]
                    d, dh = va - vb, ha - hb
                    c, small = read(d)
                    cons.append({'front': front, 'camera_set': cs, 'setting': sn, 'contrast': lab, 'a': A, 'b': B, 'rule': rule,
                                 'primary': (lab, A, B) in PRIMARY, 'diff_tune': d.mean(), 'wzl': W(d), 'class': c, 'below_margin': small,
                                 **{f'diff_{s}': d[s] for s in SCENES}, 'diff_s01': a01 - b01,
                                 'handoff_diff_tune': dh.mean(), 'handoff_wzl': W(dh), 'handoff_diff_s01': ha01 - hb01})
    rows, cons = pd.DataFrame(rows), pd.DataFrame(cons)
    k = ['camera_set', 'setting', 'contrast', 'rule']
    ref = cons[cons.front == 'gt'].set_index(k)[['class', 'below_margin', 'diff_tune', 'wzl']].add_suffix('_gt')
    cons = cons.join(ref, on=k)
    cons['same_class'] = cons['class'] == cons.class_gt
    cons['transition'] = [transition(*r) for r in zip(cons.class_gt, cons.below_margin_gt, cons['class'], cons.below_margin)]
    return rows, cons


def transition(cg, bg, c, b):
    """how one contrast reads on the two fronts (spec): never 'same class' for two indistinguishable readings."""
    if cg != c:
        return '类别变了'
    if c == '分不出':
        return '两种前端都分不出'
    return '同向，两种前端都不小于 0.010' if not bg and not b else '同向，预测前端小于 0.010' if not bg else '同向，GT 前端已小于 0.010'


def check1(g, m4):
    from m4_pred import N_ROWS, frozen, same_as_old
    ok, n, miss = same_as_old(g)
    # the old grids hold the chow / low-lam competitor additive rows on 5 thresholds only: 30 rows per cams11 job and 60 per cams16 job have no counterpart
    assert ok and n == 6 * (N_ROWS - 2 - 30) + 6 * (N_ROWS - 2 - 60), ('check 1 failed: GT-front tune rows differ from the existing grids', ok, n, miss)
    print(f'check 1a passed: {n} GT-front tune rows equal the existing grids (IDF1 and hand-off F1 within {TOL}); {miss} rows have no counterpart')
    rec = json.load(open(os.path.join(ROOT, 'runs', '20261115_m4_run_s01_m4-v5', 'metrics.json')))
    x = g[(g.front == 'gt') & (g.scene == 's01')].assign(h=lambda d: d.h.round(4), min_score=lambda d: d.min_score.round(4))
    x, n = x.set_index(['camera_set', 'setting', 'row', 'h', 'min_score']), 0
    for cs in m4['controls']:
        for (sn, row), (h, ms) in frozen(m4, cs).items():
            name = row if row in OPP else f'em_{sn}' if row == 'em_bonus' else f'{row}_{sn}'
            new, old = x.loc[(cs, sn, GRID_ROW.get(row, row), round(h, 4), round(ms, 4))], rec[cs][name]
            assert abs(new.idf1 - old['global']['idf1']) < TOL and abs(new.handoff_f1 - old['handoff']['f1']) < TOL, ('check 1 failed', cs, name)
            n += 1
        assert abs(x.loc[(cs, 'none', 'a00', 0.0, -1.0)].idf1 - rec[cs]['a00']['global']['idf1']) < TOL
        assert abs(x.loc[(cs, 'none', 'ceil', 0.0, -1.0)].idf1 - 1) < TOL   # GT tracklets with their own identities
    print(f'check 1b passed: {n} GT-front s01 rows at the frozen values equal runs/20261115_m4_run_s01_m4-v5 (+ a00; ceil = 1)')


def gt_hit(F, d, b):
    """per GT box: some predicted box of its frame has IoU >= F.IOU (not one-to-one)."""
    c = ['cam', 'frame', 'x', 'y', 'w', 'h']
    return F.best_iou(d[c].assign(gid=0), b[c].assign(gid=0)).iou.to_numpy() >= F.IOU


def frontend(g):
    """front-end quality per scene and camera set (descriptive; the only place besides the grid where GT boxes are read)."""
    import m4_pred_frontend as F
    sp = F.y('splits.yaml')
    out = []
    for s in ALL:
        d = pd.read_csv(os.path.join(ROOT, 'data', 'derived', s, 'gt_clean.csv'))
        d = d[~d.ignore]
        P = lambda f: pd.read_csv(os.path.join(F.out_dir(s), f))  # noqa: E731
        b, bm, mp, tr, tg = P('boxes.csv'), P('box_map.csv'), P('map.csv'), P('tracklets.csv'), pd.read_csv(os.path.join(ROOT, 'data', 'derived', s, 'tracklets_gt.csv'))
        assert len(b) == len(bm) == mp.n.sum() and set(mp.tracklet_id) == set(tr.tracklet_id) and int(bm.ign.sum()) == int(mp.n_ignore.sum())
        hit = gt_hit(F, d, b)
        tm = tr[['tracklet_id', 'cam']].merge(mp, on='tracklet_id')
        for cs, cams in sp['camera_sets'].items():
            ib, ig, it = b.cam.isin(cams).to_numpy(), d.cam.isin(cams).to_numpy(), tm.cam.isin(cams)
            kept = ib & ~bm.ign.to_numpy()
            x = g[(g.scene == s) & (g.camera_set == cs) & (g.setting == 'none')].set_index(['front', 'row'])
            assert int(x.loc[('pred', 'a00'), 'n_pred']) == int(kept.sum()) and int(x.loc[('pred', 'a00'), 'n_ign']) == int((ib & ~kept).sum()), ('check 3 failed', s, cs)
            assert int(x.loc[('pred', 'a00'), 'n_gt']) == int(ig.sum()) and int(x.loc[('pred', 'a00'), 'n_tracklets']) == int(it.sum()), ('check 3 failed', s, cs)
            m = tm[it]
            n_frag = m[m.gt_gid >= 0].groupby(['cam', 'gt_gid']).size()   # predicted tracklets per (camera, identity)
            n_gt_tr = tg[tg.cam.isin(cams)].groupby(['cam', 'gid']).size()
            p = x.loc[('pred', 'a00')]
            out.append({'scene': s, 'camera_set': cs, 'gt_boxes': int(ig.sum()), 'pred_boxes': int(kept.sum()), 'ign_boxes': int((ib & ~kept).sum()),
                        'box_recall': hit[ig].mean(), 'box_precision': (bm.box_gid.to_numpy()[kept] >= 0).mean(),
                        'gt_tracklets': int(tg.cam.isin(cams).sum()), 'pred_tracklets': int(it.sum()), 'share_with_identity': (m.gt_gid >= 0).mean(),
                        'mean_purity': m.purity.mean(), 'pred_tracklets_per_cam_identity': n_frag.mean(), 'gt_tracklets_per_cam_identity': n_gt_tr.mean(),
                        'pred_tracklets_per_gt_cam_identity': n_frag.reindex(n_gt_tr.index).fillna(0).mean(),   # people never tracked count as 0
                        'share_all_ignore': (m.n_ignore == m.n).mean(), 'matched_boxes_without_identity': m[m.gt_gid < 0].n_matched.sum() / m.n_matched.sum(),
                        'multi_match_bound': 2 * p.n_multi / (p.n_gt + p.n_pred),
                        'identities_seen': m[m.gt_gid >= 0].gt_gid.nunique(), 'identities_gt': tg[tg.cam.isin(cams)].gid.nunique(),
                        **{f'{r}_{f}': x.loc[(f, r), 'idf1'] for f in ('gt', 'pred') for r in ('a00', 'ceil')},
                        'gt_handoff_pairs': int(x.loc[('gt', 'a00'), 'n_gt_pairs']), 'pred_handoff_pairs': int(x.loc[('pred', 'a00'), 'n_gt_pairs']),
                        'strict_factor': (ig.sum() + kept.sum()) / (ig.sum() + ib.sum())})   # IDF1 with the ignore boxes counted as errors = IDF1 * this
    print('check 3 passed: box, tracklet and ignore counts of the grid equal the front-end files')
    return pd.DataFrame(out)


def main():
    from m4_pred import N_ROWS
    sys.stdout.reconfigure(encoding='utf-8')
    m4 = yaml.safe_load(open(os.path.join(ROOT, 'configs', 'm4.yaml'), encoding='utf-8'))
    g = pd.read_csv(R(f'm4_pred_grid_{VERSION}.csv'))
    assert set(g.scene) == set(ALL) and len(g) == 2 * 7 * 2 * N_ROWS and not g.duplicated(['front', 'scene', 'camera_set', 'setting', 'row', 'h', 'min_score']).any()
    check1(g, m4)
    fe = frontend(g)
    rows, cons = analyse(g, m4)
    # ignore boxes counted as errors: every IDF1 of a (scene, camera set) is multiplied by one factor (rule F, predicted front)
    strict = fe.set_index(['scene', 'camera_set']).strict_factor
    f = cons[(cons.front == 'pred') & (cons.rule == 'F')]
    sd = pd.DataFrame({s: f[f'diff_{s}'] * f.camera_set.map(lambda cs, s=s: strict[(s, cs)]) for s in SCENES})
    cons.loc[f.index, 'diff_tune_strict'], cons.loc[f.index, 'class_strict'] = sd.mean(axis=1), [read(sd.loc[i])[0] for i in f.index]
    fe.to_csv(R(f'm4_pred_frontend_{VERSION}.csv'), index=False)
    rows.to_csv(R(f'm4_pred_rows_{VERSION}.csv'), index=False)
    cons.to_csv(R(f'm4_pred_contrasts_{VERSION}.csv'), index=False)
    print('\n== front end (per scene and camera set)')
    print(fe.round(4).to_string(index=False))
    print('\n== rows: mean tune IDF1 / s01 IDF1 / position between a00 and ceil (tune), per value rule')
    print(rows.pivot(index=['camera_set', 'setting', 'row'], columns=['front', 'rule'], values='idf1_tune').round(4).to_string())
    print(rows.pivot(index=['camera_set', 'setting', 'row'], columns=['front', 'rule'], values='idf1_s01').round(4).to_string())
    print(rows[rows.front == 'pred'].pivot(index=['camera_set', 'setting', 'row'], columns='rule', values='pos_tune').round(3).to_string())
    print('\n== room for association per cell, predicted front (spec: a01 at F - a00 below 0.010 -> the frozen thresholds make almost no links, read R1;'
          ' best R1 row - a00 below 0.010 -> no readable room)')
    q = rows[rows.front == 'pred'].set_index(['camera_set', 'setting'])
    room = pd.DataFrame({'ceil_minus_a00': (q.ceil_tune - q.a00_tune).groupby(level=[0, 1]).first(),
                         'a01_F_minus_a00': q[(q.row == 'a01') & (q.rule == 'F')].eval('idf1_tune - a00_tune'),
                         'best_R1_minus_a00': q[q.rule == 'R1'].eval('idf1_tune - a00_tune').groupby(level=[0, 1]).max()})
    print(room.assign(frozen_makes_no_links=room.a01_F_minus_a00 < MARGIN, no_room=room.best_R1_minus_a00 < MARGIN).round(4).to_string())
    print('\n== links made at the frozen values (tune mean): all links / adjacent cross-camera pairs in the predicted ids')
    print(rows[rows.rule == 'F'].pivot(index=['camera_set', 'setting', 'row'], columns='front', values=['links_tune', 'cross_pairs_tune']).round(1).to_string())
    print('\n== picks on a grid edge (R1 / R2: the pick over the six tune scenes, and how many of the six fold picks)')
    print(rows[rows.on_edge | (rows.fold_on_edge > 0)][['front', 'camera_set', 'setting', 'row', 'rule', 'h', 'min_score', 'on_edge', 'fold_on_edge', 'fold_picks']].to_string(index=False))
    show = ['diff_tune', 'wzl', 'class', 'below_margin', 'diff_s01', 'diff_tune_gt', 'wzl_gt', 'class_gt', 'below_margin_gt', 'transition', 'handoff_diff_tune', 'handoff_wzl']
    for rule in ['F', 'R1', 'R2']:
        print(f'\n== contrasts, predicted front, rule {rule} (IDF1; class_gt = the GT front under the same rule)')
        print(cons[(cons.front == 'pred') & (cons.rule == rule)].set_index(['camera_set', 'setting', 'contrast'])[show].round(4).to_string())
    p = cons[(cons.front == 'pred') & cons.primary]
    print('\n== primary contrasts: how each reads on the two fronts (R2 exists for 1a, 1b, 1c, ref, 3a, 3b only)')
    print(pd.crosstab(p.transition, p.rule).to_string())
    for rule, pp in p.groupby('rule'):
        print(f'\nrule {rule}: GT class (below 0.010) x predicted class (below 0.010)')
        print(pd.crosstab([pp.class_gt, pp.below_margin_gt], [pp['class'], pp.below_margin]).to_string())
    print('\nprimary contrasts whose class changed; contrary to the expectation of the spec = a change between 大于 and 小于 under F')
    print(p[~p.same_class].set_index(['rule', 'camera_set', 'setting', 'contrast'])[['class_gt', 'diff_tune_gt', 'wzl_gt', 'class', 'diff_tune', 'wzl']].round(4).to_string())
    print('\n== ignore boxes counted as errors: every IDF1 of a (scene, camera set) is multiplied by one factor, so no sign of a per-scene difference changes')
    print(strict.unstack('camera_set').round(4).to_string())
    f = cons[(cons.front == 'pred') & (cons.rule == 'F') & cons.primary]
    print(f.set_index(['camera_set', 'setting', 'contrast'])[['diff_tune', 'class', 'diff_tune_strict', 'class_strict']].round(4).to_string())


def selftest():
    idx = pd.MultiIndex.from_product([[0.1, 0.2], [0.0, 0.5]], names=['h', 'min_score'])
    t = pd.DataFrame(0.5, index=idx, columns=ALL)
    t.loc[(0.2, 0.5)] = 0.6
    t.loc[(0.2, 0.5), 's10'] = 0.1          # the joint pick is bad on s10 only
    t.loc[(0.1, 0.5)] = 0.55
    v, v01, _, _, std, _ = values(t, t, (0.1, 0.0), 'em_bonus', 'F')
    assert v.tolist() == [0.5] * 6 and v01 == 0.5 and std == (0.1, 0.0)
    v, v01, _, _, std, _ = values(t, t, (0.1, 0.0), 'em_bonus', 'R1')   # threshold re-picked at h = 0.1
    assert v.tolist() == [0.55] * 6 and std == (0.1, 0.5) and v01 == 0.55
    v, v01, _, _, std, _ = values(t, t, (0.1, 0.0), 'em_bonus', 'R2')   # joint: held-out s10 picks (0.2, 0.5) and gets 0.1; the other
    assert v['s10'] == 0.1 and v['s11'] == 0.55 and std == (0.1, 0.5)   # folds see s10 = 0.1 there and pick (0.1, 0.5)
    assert values(t, t, (0.1, 0.0), 'cho_bonus', 'R2')[4] == (0.1, 0.5)   # not a core row: h stays frozen
    d = pd.Series([0.02, 0.03, 0.01, 0.02, -0.001, 0.02], index=SCENES)
    assert read(d) == ('大于', False) and read(-d) == ('小于', False) and read(d / 10) == ('大于', True)
    assert read(pd.Series([0.05, 0.05, -0.01, -0.01, 0.0, 0.0], index=SCENES))[0] == '分不出'
    assert transition('大于', False, '大于', True) == '同向，预测前端小于 0.010' and transition('分不出', True, '分不出', False) == '两种前端都分不出'
    assert transition('大于', False, '分不出', True) == '类别变了' and transition('小于', False, '小于', False).startswith('同向，两种')
    import m4_pred_frontend as F
    box = lambda rows_: pd.DataFrame(rows_, columns=['cam', 'frame', 'x', 'y', 'w', 'h'])  # noqa: E731
    hit = gt_hit(F, box([('c01', 0, 0, 0, 10, 10), ('c01', 1, 0, 0, 10, 10), ('c02', 0, 0, 0, 10, 10)]), box([('c01', 0, 1, 0, 10, 10), ('c01', 1, 8, 0, 10, 10)]))
    assert hit.tolist() == [True, False, False]
    print('selftest ok')


if __name__ == '__main__':
    selftest() if '--selftest' in sys.argv else main()
