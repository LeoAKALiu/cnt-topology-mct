"""Fills the tables and the placeholders of report section 16 from the full-precision tables of m4-pred-v1.

    python reports/m4_pred_sec16.py reports/m4_pred_sec16_template.md <out.md>
Tables: {T_FRONT} {T_ROOM} {T_TOPO} {T_ROWS_<camera set>_<setting>} {T_CON_F} {T_CON_R1} {T_CON_R2} {T_SEC} {T_TRANS} {T_SWITCH} {T_EDGE} {T_THR} {T_EQ}; counts {N_SWITCH} {N_EQ} {N_EQ_LESS} {N_EQ_LESS_TIE} {N_EQ_GT_TIE}.
Numbers: {c|<camera set>_<setting>.<contrast>.<rule>|<column>} (predicted front; signed, 3 decimals),
{r|<front>.<camera set>_<setting>.<row>.<rule>|<column>} and {f|<scene>_<camera set>|<column>} (unsigned, 3 decimals),
{g|<camera set or all>|<column>} = "min 至 max" of a front-end column over the six tune scenes (unsigned, 3 decimals).
Modifiers after a colon: s = signed, u = unsigned, 4 / 5 = that many decimals, 1 / 0 = that many decimals unsigned, w = the positive / zero / negative
counts spaced out; strings as they are.
"""
import re, sys

import pandas as pd

V = 'm4-pred-v1'
r = pd.read_csv(f'reports/m4_pred_rows_{V}.csv')
c = pd.read_csv(f'reports/m4_pred_contrasts_{V}.csv')
fe = pd.read_csv(f'reports/m4_pred_frontend_{V}.csv')
g = pd.read_csv(f'reports/m4_pred_grid_{V}.csv')
CELLS = [('cams11', 'full'), ('cams16', 'full'), ('cams11', 'plain'), ('cams16', 'plain')]   # as in section 15
PRIMARY = ['1a', '1b', '1c', 'ref', '2_cho', '2_lin_all', '2_lin_gt', '3a', '3b']
CN = {'1a': '1a 本文 − A01', '1b': '1b 调参门控 − A01', '1c': '1c 本文 − 调参门控', 'ref': '参照 oracle 加性 − oracle 门控', '2_cho': '2 本文 − Cho + 加性',
      '2_lin_all': '2 本文 − Lin(all) + 加性', '2_lin_gt': '2 本文 − Lin(gt) + 加性', '3a': '3a oracle 加性 − A01', '3b': '3b 本文 − oracle 加性',
      '2w': '2w 本文 − Cho 宽 + 加性', 's_gate_em': '本文 − 未调门控（EM）', 's_gate_oracle': 'oracle 加性 − 未调门控（oracle）', 's_cho': '本文 − Cho 自己的打分',
      's_chow': '本文 − Cho 宽 自己的打分', 's_lin_all': '本文 − Lin(all) 自己的打分', 's_lin_gt': '本文 − Lin(gt) 自己的打分'}
RN = {'a01': 'A01 只用外观', 'em_bonus': '本文（EM 拓扑 + 加性）', 'em_gatea': 'EM 拓扑 + 调参门控', 'em_gate': 'EM 拓扑 + 未调门控', 'oracle_bonus': 'oracle 拓扑 + 加性',
      'oracle_gatea': 'oracle 拓扑 + 调参门控', 'oracle_gate': 'oracle 拓扑 + 未调门控', 'cho_bonus': 'Cho + 加性', 'chow_bonus': 'Cho 宽 + 加性',
      'lin_all_bonus': 'Lin(all) + 加性', 'lin_gt_bonus': 'Lin(gt) + 加性', 'cho': 'Cho 自己的打分', 'chow': 'Cho 宽 自己的打分', 'lin_all': 'Lin(all) 自己的打分',
      'lin_gt': 'Lin(gt) 自己的打分'}
ci = c[c.front == 'pred'].set_index(['camera_set', 'setting', 'contrast', 'rule'])
ri = r.set_index(['front', 'camera_set', 'setting', 'row', 'rule'])
fi = fe.set_index(['scene', 'camera_set'])


def f(v, d=3):
    x = round(float(v), d)
    return ('+' if x > 0 else '−' if x < 0 else '') + f'{abs(x):.{d}f}'


def u(v, d=3):
    return f'{float(v):.{d}f}'


def w(s):
    return s.replace('/', ' / ')


def cls(k, m):
    return k + ('（小于 0.010）' if m and k != '分不出' else '')


def table(head, rows):
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(x) + ' |' for x in rows])


T = {}
T['T_FRONT'] = table(
    ['场景', '相机集', 'GT 轨迹段', '预测轨迹段', '框召回', '框精度', '有身份的轨迹段份额', '平均纯度', '每个（相机，身份）的段数：GT / 预测', '多重匹配上界',
     'a00：GT / 预测', '多数身份参照（预测）'],
    [[x.scene, x.camera_set, str(x.gt_tracklets), str(x.pred_tracklets), u(x.box_recall), u(x.box_precision), u(x.share_with_identity), u(x.mean_purity),
      f'{u(x.gt_tracklets_per_cam_identity, 2)} / {u(x.pred_tracklets_per_gt_cam_identity, 2)}', u(x.multi_match_bound), f'{u(x.a00_gt)} / {u(x.a00_pred)}',
      u(x.ceil_pred)] for x in fe.itertuples()])
room = []
for k in CELLS:
    a = ri.loc[('pred', *k, 'a01', 'F')]
    best = r[(r.front == 'pred') & (r.camera_set == k[0]) & (r.setting == k[1]) & (r.rule == 'R1')].sort_values('idf1_tune').iloc[-1]
    room.append([f'{k[0]} {k[1]}', u(a.a00_tune), u(a.ceil_tune), u(a.ceil_tune - a.a00_tune), f(a.idf1_tune - a.a00_tune),
                 f'{f(best.idf1_tune - a.a00_tune)}（{RN[best.row]}）'])
T['T_ROOM'] = table(['格子', 'a00', '多数身份参照', '参照 − a00', 'A01（冻结取值）− a00', 'R1 下最好一行 − a00'], room)
t = g[g.scene != 's01']
pur = t.dropna(subset=['em_purity_p']).groupby(['front', 'camera_set', 'setting'])[['em_purity_p', 'em_purity_r']].mean()
ne = t.groupby(['front', 'camera_set', 'setting', 'row']).n_edges.mean()
T['T_TOPO'] = table(
    ['格子', '前端', 'EM 拓扑的边数', 'oracle 拓扑的边数', 'Cho / Cho 宽 的边数', 'Lin(all) / Lin(gt) 的边数', 'EM 伪标签的纯度：精度 / 召回'],
    [[f'{k[0]} {k[1]}', {'gt': 'GT', 'pred': '预测'}[fr], u(ne[fr, *k, 'em_bonus'], 1), u(ne[fr, *k, 'oracle_bonus'], 1),
      f"{u(ne[fr, *k, 'cho_bonus'], 1)} / {u(ne[fr, *k, 'chow_bonus'], 1)}", f"{u(ne[fr, *k, 'lin_all_bonus'], 1)} / {u(ne[fr, *k, 'lin_gt_bonus'], 1)}",
      f"{u(pur.loc[(fr, *k), 'em_purity_p'])} / {u(pur.loc[(fr, *k), 'em_purity_r'])}"] for k in CELLS for fr in ('gt', 'pred')])
for k in CELLS:
    rows = []
    for row in RN:
        if ('pred', *k, row, 'F') not in ri.index:
            continue
        gF, pF, p1 = ri.loc[('gt', *k, row, 'F')], ri.loc[('pred', *k, row, 'F')], ri.loc[('pred', *k, row, 'R1')]
        p2 = u(ri.loc[('pred', *k, row, 'R2')].idf1_tune) if ('pred', *k, row, 'R2') in ri.index else '—'
        rows.append([RN[row], u(gF.idf1_tune), u(pF.idf1_tune), u(p1.idf1_tune), p2, u(pF.pos_tune), u(pF.idf1_s01), f'{gF.links_tune:.0f} / {pF.links_tune:.0f}',
                     f'{gF.cross_pairs_tune:.0f} / {pF.cross_pairs_tune:.0f}', f'{u(gF.handoff_f1_tune)} / {u(pF.handoff_f1_tune)}'])
    T[f'T_ROWS_{k[0]}_{k[1]}'] = table(
        ['行', 'GT 前端（F）', '预测（F）', '预测（R1）', '预测（R2）', '预测（F）在 a00 与参照之间的位置', 's01 预测（F）', '连接数（F）：GT / 预测',
         '其中相邻跨相机对：GT / 预测', '交接 F1（F）：GT / 预测'], rows)
for rule in ['F', 'R1', 'R2']:
    rows = []
    for k in CELLS:
        for con in PRIMARY:
            if (*k, con, rule) not in ci.index:
                continue
            x = ci.loc[(*k, con, rule)]
            rows.append([f'{k[0]} {k[1]}', CN[con], f'{f(x.diff_tune)}（{w(x.wzl)}）', cls(x['class'], x.below_margin), f'{f(x.diff_tune_gt)}（{w(x.wzl_gt)}）',
                         cls(x.class_gt, x.below_margin_gt), x.transition, f(x.diff_s01), f'{f(x.handoff_diff_tune)}（{w(x.handoff_wzl)}）'])
    T[f'T_CON_{rule}'] = table(['格子', '对比', '预测前端：差（正 / 零 / 负）', '类别', 'GT 前端：差（正 / 零 / 负）', '类别', '归类', 's01 上的差（预测）',
                                '交接 F1 的差（预测；只列数）'], rows)
rows = []
for k in CELLS:
    for con in ['2w', 's_gate_em', 's_gate_oracle', 's_cho', 's_chow', 's_lin_all', 's_lin_gt']:
        if (*k, con, 'F') not in ci.index:
            continue
        x, y = ci.loc[(*k, con, 'F')], ci.loc[(*k, con, 'R1')]
        rows.append([f'{k[0]} {k[1]}', CN[con], f'{f(x.diff_tune)}（{w(x.wzl)}）', cls(x['class'], x.below_margin), f'{f(y.diff_tune)}（{w(y.wzl)}）',
                     cls(y['class'], y.below_margin), f'{f(x.diff_tune_gt)}（{w(x.wzl_gt)}）', cls(x.class_gt, x.below_margin_gt)])
T['T_SEC'] = table(['格子', '对比', '预测 F：差（正 / 零 / 负）', '类别', '预测 R1：差（正 / 零 / 负）', '类别', 'GT 前端 F：差（正 / 零 / 负）', '类别'], rows)
p = c[(c.front == 'pred') & c.primary]
KINDS = ['同向，两种前端都不小于 0.010', '同向，预测前端小于 0.010', '同向，GT 前端已小于 0.010', '两种前端都分不出', '类别变了']
assert set(p.transition) <= set(KINDS)
T['T_TRANS'] = table(['归类', 'F（36 项）', 'R1（36 项）', 'R2（24 项）'],
                     [[kd] + [str(int(((p.rule == rule) & (p.transition == kd)).sum())) for rule in ['F', 'R1', 'R2']] for kd in KINDS])
sw = p[(p.rule == 'F') & (p[['class', 'class_gt']].apply(set, axis=1) == {'大于', '小于'})]
T['T_SWITCH'] = '\n'.join(f'- {x.camera_set} {x.setting}，{CN[x.contrast]}：GT 前端 {f(x.diff_tune_gt)}（{w(x.wzl_gt)}，{cls(x.class_gt, x.below_margin_gt)}）→ 预测前端 '
                          f'{f(x.diff_tune)}（{w(x.wzl)}，{cls(x["class"], x.below_margin)}）；R1 下预测前端 {f(ci.loc[(x.camera_set, x.setting, x.contrast, "R1")].diff_tune)}'
                          f'（{cls(ci.loc[(x.camera_set, x.setting, x.contrast, "R1")]["class"], ci.loc[(x.camera_set, x.setting, x.contrast, "R1")].below_margin)}）'
                          for k in CELLS for _, x in sw[(sw.camera_set == k[0]) & (sw.setting == k[1])].iterrows())
T['N_SWITCH'] = str(len(sw))
e = r[(r.front == 'pred') & (r.rule == 'R2')].set_index(['camera_set', 'setting', 'row'])
T['T_EDGE'] = table(['格子', '行', '冻结取值（λ 或 α / 阈值）', '六场景标准选点（λ 或 α / 阈值）', '选点在网格边界上的折数（共 6）', '各折选点'],
                    [[f'{k[0]} {k[1]}', RN[row], f'{x.frozen_h:g} / {x.frozen_min_score:g}', f'{x.h:g} / {x.min_score:g}', str(int(x.fold_on_edge)), x.fold_picks]
                     for k in CELLS for row in ['em_bonus', 'em_gatea', 'oracle_bonus', 'oracle_gatea'] for x in [e.loc[(*k, row)]]])

TUNE = sorted(set(g.scene) - {'s01'})


def at(front, k, row, h, thr):
    """per-scene IDF1 of a row at (h, threshold), tune scenes in order."""
    x = g[(g.front == front) & (g.camera_set == k[0]) & (g.setting == k[1]) & (g.row == row) & ((g.h - h).abs() < 1e-9) & ((g.min_score - thr).abs() < 1e-9)]
    x = x[x.scene != 's01']
    assert len(x) == len(TUNE), (front, k, row, h, thr, len(x))
    return x.set_index('scene').idf1[TUNE]


def read(d):
    """the class of six per-scene differences (the rule of the spec) with the below-0.010 note."""
    m, pos, neg = d.mean(), int((d > 0).sum()), int((d < 0).sum())
    k = '大于' if m > 0 and neg <= 1 else '小于' if m < 0 and pos <= 1 else '分不出'
    return f'{f(m)}（{pos} / {int((d == 0).sum())} / {neg}），{cls(k, abs(m) < 0.010)}', k


def picks(s):
    v = [x.split('/')[1] for x in s.split()]
    return '、'.join(f'{t}（{v.count(t)} 折）' for t in sorted(set(v), key=float))


rows, eq, n_eq = [], [], {}
for k in CELLS:
    a01 = ri.loc[('pred', *k, 'a01', 'F')]
    for row in ['a01', 'em_bonus', 'oracle_bonus', 'cho_bonus', 'lin_all_bonus', 'lin_gt_bonus', 'em_gatea', 'oracle_gatea']:
        x, y = ri.loc[('pred', *k, row, 'F')], ri.loc[('pred', *k, row, 'R1')]
        rows.append([f'{k[0]} {k[1]}', RN[row], '—' if row == 'a01' else f'{x.frozen_h:g}', f'{x.frozen_min_score:g}',
                     f(x.frozen_min_score - a01.frozen_min_score, 2) if row != 'a01' else '—', picks(y.fold_picks)])
    for con, ra, rb in [('1a', 'em_bonus', 'a01'), ('2_cho', 'em_bonus', 'cho_bonus'), ('2_lin_all', 'em_bonus', 'lin_all_bonus'),
                        ('2_lin_gt', 'em_bonus', 'lin_gt_bonus'), ('3a', 'oracle_bonus', 'a01')]:
        x, y, q = ri.loc[('pred', *k, ra, 'F')], ri.loc[('pred', *k, rb, 'F')], ci.loc[(*k, con, 'F')]
        if abs(x.frozen_min_score - y.frozen_min_score) < 1e-9:
            continue   # equal frozen thresholds: nothing to align
        d = {fr: at(fr, k, ra, x.frozen_h, y.frozen_min_score) - at(fr, k, rb, y.frozen_h, y.frozen_min_score) for fr in ('pred', 'gt')}
        assert (ri.loc[('gt', *k, ra, 'F')].frozen_min_score, ri.loc[('gt', *k, rb, 'F')].frozen_min_score) == (x.frozen_min_score, y.frozen_min_score)
        n_eq[k, con] = (q['class'], read(d['pred'])[1], q.class_gt, read(d['gt'])[1])
        eq.append([f'{k[0]} {k[1]}', CN[con], f'{x.frozen_min_score:g} / {y.frozen_min_score:g}', f'{f(q.diff_tune)}（{w(q.wzl)}），{cls(q["class"], q.below_margin)}',
                   read(d['pred'])[0], f'{f(q.diff_tune_gt)}（{w(q.wzl_gt)}），{cls(q.class_gt, q.below_margin_gt)}', read(d['gt'])[0]])
T['T_THR'] = table(['格子', '行', '冻结的 λ 或 α', '冻结阈值', '比 A01 的冻结阈值高', 'R1 各折选的阈值'], rows)
T['T_EQ'] = table(['格子', '对比', '前一行 / 后一行的冻结阈值', '预测前端 F', '预测前端，前一行改取后一行的冻结阈值（λ 不变）', 'GT 前端 F', 'GT 前端，同样取齐'], eq)
T['N_EQ'] = str(len(eq))
T['N_EQ_LESS'] = str(sum(v[0] == '小于' for v in n_eq.values()))                                  # of them, 小于 on the predicted front under F
T['N_EQ_LESS_TIE'] = str(sum(v[0] == '小于' and v[1] == '分不出' for v in n_eq.values()))          # ... that read 分不出 once aligned
T['N_EQ_GT_TIE'] = str(sum(v[0] == '小于' and v[2] == '大于' and v[3] == '分不出' for v in n_eq.values()))   # swaps whose GT-front 大于 also reads 分不出 once aligned

t = open(sys.argv[1], encoding='utf-8').read().replace('\r\n', '\n')
for k, v in T.items():
    assert len(sys.argv) > 3 or (t.count('{' + k + '}') >= 1 if k.startswith('N_') else t.count('{' + k + '}') == 1), k   # a third argument: partial template (tests)
    t = t.replace('{' + k + '}', v)


def sub(m):
    kind, key, col, mod = m.group(1), m.group(2).split('.'), m.group(3), m.group(4)
    if kind == 'c':
        v = ci.loc[(*key[0].split('_'), '.'.join(key[1:-1]), key[-1]), col]
    elif kind == 'r':
        v = ri.loc[(key[0], *key[1].split('_'), '.'.join(key[2:-1]), key[-1]), col]
    elif kind == 'g':
        x = fe[(fe.scene != 's01') & ((fe.camera_set == key[0]) | (key[0] == 'all'))][col]
        d = {'2': 2, '1': 1, '0': 0}.get(mod, 3)
        return f'{u(x.min(), d)} 至 {u(x.max(), d)}'
    else:
        v = fi.loc[tuple(key[0].split('_')), col]
    if isinstance(v, str):
        return w(v) if mod == 'w' else v
    signed = mod == 's' or (kind == 'c' and mod in (None, '4', '5'))
    d = {'5': 5, '4': 4, '2': 2, '1': 1, '0': 0}.get(mod, 3)
    return f(v, d) if signed else u(v, d)


t = re.sub(r'\{([crfg])\|([^{}|]+)\|(\w+?)(?::(\w))?\}', sub, t)
assert '{' not in t, t[t.index('{') - 30:t.index('{') + 60]
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t)
print('ok', len(t))
