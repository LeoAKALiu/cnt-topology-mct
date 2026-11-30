"""Fills the tables, the per-item sentences and the placeholders of report section 17 from the full-precision tables of m4-predx-v1.

    python reports/m4_predx_sec17.py reports/m4_predx_sec17_template.md <out.md>
Tables / sentence blocks: {T_DUP} {T_B1_F} {T_B1_R1} {T_B1_R2} {T_B1S} {T_KINDS} {S_B1} {T_B2} {S_B2} {T_EXP} {T_B3} {T_B3N} {T_A2_<mode>} {T_A2N_<mode>}
{T_SHARE} {T_A2P} {S_A2} {T_LS} {S_PRED11} {S_PRED16}; counts and strings N_*.
Numbers: {b|<camera set>_<setting>.<contrast>.<rule>|<column>} (cross contrasts, signed), {h|<camera set>_<setting>.<row>.<rule>|<column>} (history effect,
signed), {d|<mode>.<camera set>_<setting>.<contrast>.<rule>.<metric>|<column>} (decomposition contrasts, signed), {r|<front>.<camera set>_<setting>.<row>.<rule>|<column>}
(rows, unsigned), {p|<mode>.<camera set>_<setting>.<label>|<column>} (decomposition, rule F, tune mean, unsigned), {x|<camera set>_<setting>.<row>.<item>|<column>}
(B3, rule F, signed), {n|<camera set>_<setting>.<row>.<item>|less|more} (B3 rule F count difference as a magnitude, one decimal; its sign is asserted).
The column 'class' prints with the below-0.010 note. Modifiers after a colon as in m4_pred_sec16.py: s / u, 5 / 4 / 2 / 1 / 0 decimals, w = positive / zero /
negative counts spaced out.
"""
import re, sys

import pandas as pd

V = 'm4-predx-v1'
R = lambda k: pd.read_csv(f'reports/m4_predx_{k}_{V}.csv')  # noqa: E731
rows, con, his, hd, dc, ld, dp = (R(k) for k in ('rows', 'contrasts', 'history', 'history_decomp', 'decomp_contrasts', 'linkdiff', 'decomp'))
TUNE = ['s10', 's11', 's13', 's16', 's18', 's20']
CELLS = [('cams11', 'full'), ('cams16', 'full'), ('cams11', 'plain'), ('cams16', 'plain')]   # as in sections 15 and 16
FULL = CELLS[:2]
PRIMARY = ['1a', '1b', '1c', 'ref', '2_cho', '2_lin_all', '2_lin_gt', '3a', '3b']
A2 = ['1a', '3a', '2_cho', '2_lin_all', '2_lin_gt']
MODES = {'cross': '预测轨迹段上（GT 历史）', 'pred': '预测轨迹段上（预测历史）', 'gt': 'GT 轨迹段上（GT 历史）'}
CN = {'1a': '1a 本文 − A01', '1b': '1b 调参门控 − A01', '1c': '1c 本文 − 调参门控', 'ref': '参照 oracle 加性 − oracle 门控', '2_cho': '2 本文 − Cho + 加性',
      '2_lin_all': '2 本文 − Lin(all) + 加性', '2_lin_gt': '2 本文 − Lin(gt) + 加性', '3a': '3a oracle 加性 − A01', '3b': '3b 本文 − oracle 加性'}
RN = {'a01': 'A01 只用外观', 'em_bonus': '本文（EM 拓扑 + 加性）', 'em_gatea': 'EM 拓扑 + 调参门控', 'em_gate': 'EM 拓扑 + 未调门控', 'oracle_bonus': 'oracle 拓扑 + 加性',
      'oracle_gatea': 'oracle 拓扑 + 调参门控', 'oracle_gate': 'oracle 拓扑 + 未调门控', 'cho_bonus': 'Cho + 加性', 'chow_bonus': 'Cho 宽 + 加性',
      'lin_all_bonus': 'Lin(all) + 加性', 'lin_gt_bonus': 'Lin(gt) + 加性', 'cho': 'Cho 自己的打分', 'chow': 'Cho 宽 自己的打分', 'lin_all': 'Lin(all) 自己的打分',
      'lin_gt': 'Lin(gt) 自己的打分', 'ceil': '多数身份参照', 'a00': 'a00 不做关联'}
MN = {'idf1': '全部连接', 'idf1_same': '只留同相机', 'idf1_cross': '只留跨相机', 'idf1_inter': '交互项', 'same_sh': 'Shapley 同相机', 'cross_sh': 'Shapley 跨相机',
      'idf1_dedup': '去重'}
NN = {'n_same': '同相机', 'same_ok': '同·对', 'same_wrong': '同·错', 'same_unknown': '同·不明', 'n_cross': '跨相机', 'cross_ok': '跨·对', 'cross_wrong': '跨·错',
      'cross_unknown': '跨·不明', 'n_detour': 'n_detour'}
ci = con.set_index(['camera_set', 'setting', 'contrast', 'rule'])
hi = his.set_index(['camera_set', 'setting', 'row', 'rule'])
hdi = hd.set_index(['camera_set', 'setting', 'label', 'rule', 'metric'])
dci = dc.set_index(['mode', 'camera_set', 'setting', 'contrast', 'rule', 'metric'])
ri = rows.set_index(['front', 'camera_set', 'setting', 'row', 'rule'])
pt = dp[dp.scene.isin(TUNE) & (dp.rule == 'F')].assign(dup=lambda x: x.idf1 - x.idf1_dedup)
pti = pt.groupby(['mode', 'camera_set', 'setting', 'label']).mean(numeric_only=True)
assert len(pt) == 3 * len(TUNE) * 2 * 28, len(pt)   # 28 F points per (mode, scene, camera set): 11 full + 15 plain + a00 + ceil


def f(v, d=3):
    x = round(float(v), d)
    return ('+' if x > 0 else '−' if x < 0 else '') + f'{abs(x):.{d}f}'


def fm(v, m, d=3):
    """f() for a mean that carries the below-0.010 note m: never prints as 0.010."""
    if m == m and bool(m):
        while round(abs(float(v)), d) >= 0.010:
            d += 1
    return f(v, d)


def u(v, d=3):
    return f'{float(v):.{d}f}'


def w(s):
    return s.replace('/', ' / ')


def cls(k, m):
    return k + ('（小于 0.010）' if m == m and bool(m) and k != '分不出' else '')   # m: True / False, numpy bool or NaN (count metrics)


def full(x, d=3):
    """'class（diff，p / z / n）' of a row of any of the tables."""
    return f"{cls(x['class'], x.below_margin)}（{fm(x.diff_tune, x.below_margin, d)}，{w(x.wzl)}）"


def cnt(x):
    """a count difference: mean with one decimal and the scene counts (no class: counts are not read)."""
    return f'{f(x.diff_tune, 1)}（{w(x.wzl)}）'


def table(head, body):
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(x) + ' |' for x in body])


def rules(setting_rows):
    return ['F', 'R1', 'R2'] if setting_rows else ['F', 'R1']


T = {}
# ---- A1: realised double counting (rule F, tune mean; per-point maximum over every rule and scene)
dup_rows = []
for lab in ['ceil', 'a01', 'em_bonus', 'em_gatea', 'em_gate', 'oracle_bonus', 'oracle_gatea', 'oracle_gate', 'cho_bonus', 'chow_bonus', 'lin_all_bonus', 'lin_gt_bonus']:
    st = 'none' if lab == 'ceil' else 'full'
    dup_rows.append([RN[lab]] + [' / '.join(u(pti.loc[(m, cs, st, lab), 'dup'], 5) for m in ('cross', 'pred', 'gt')) for cs in ('cams11', 'cams16')])
T['T_DUP'] = table(['行（full；多数身份参照不分设定）', 'cams11：GT 历史 / 预测历史 / GT 前端', 'cams16：GT 历史 / 预测历史 / GT 前端'], dup_rows)
alld = dp.assign(dup=dp.idf1 - dp.idf1_dedup)
T['N_DUP_PLAIN'] = u(alld[alld.setting == 'plain'].dup.abs().max(), 5)
mx = alld[alld.setting == 'full'].groupby('mode').dup.max()
T['N_DUP_FULL'] = ' / '.join(u(mx[m], 5) for m in ('cross', 'pred', 'gt'))
T['N_DUP_FULL_PRED'] = u(max(mx['cross'], mx['pred']), 5)
mx = alld[alld.label == 'ceil'].groupby('mode').dup.max()
T['N_DUP_CEIL'] = ' / '.join(u(mx[m], 5) for m in ('cross', 'pred'))
a1 = dc[dc.primary & dc.metric.isin(['idf1', 'idf1_dedup'])].pivot_table(index=['mode', 'camera_set', 'setting', 'contrast', 'rule'], columns='metric',
                                                                           values=['class', 'below_margin'], aggfunc='first')
T['N_A1_ITEMS'] = str(len(a1))
T['N_A1'] = str(int(((a1['class', 'idf1'] != a1['class', 'idf1_dedup']) | (a1['below_margin', 'idf1'] != a1['below_margin', 'idf1_dedup'])).sum()))
assert T['N_A1_ITEMS'] == '288', T['N_A1_ITEMS']
assert T['N_A1'] == '0', T['N_A1']   # the template writes the spec's sentence for "no item changes"
T['N_DUP_CEIL_MEAN'] = ' / '.join(u(pti.loc[('pred', cs, 'none', 'ceil'), 'dup'], 5) for cs in ('cams11', 'cams16'))
assert (pti.loc[('pred', slice(None), 'none', 'ceil'), 'dup'].values == pti.loc[('cross', slice(None), 'none', 'ceil'), 'dup'].values).all()
T['N_DUP_FULL_PRED_MEAN'] = u(pti.loc[(['cross', 'pred'], slice(None), 'full', slice(None)), 'dup'].max(), 5)
T['N_DUP_FULL_GT_MEAN'] = u(pti.loc[('gt', slice(None), 'full', slice(None)), 'dup'].max(), 5)

# ---- B1: primary contrasts on the cross, against the predicted front with its own history and the GT front
for rule in ['F', 'R1', 'R2']:
    body = []
    for k in CELLS:
        for c in PRIMARY:
            if (*k, c, rule) not in ci.index:
                continue
            x = ci.loc[(*k, c, rule)]
            body.append([f'{k[0]} {k[1]}', CN[c], f'{fm(x.diff_tune, x.below_margin)}（{w(x.wzl)}）', cls(x['class'], x.below_margin), f'{fm(x.diff_tune_pred, x.below_margin_pred)}（{w(x.wzl_pred)}）',
                         cls(x.class_pred, x.below_margin_pred), x.vs_pred, f'{fm(x.diff_tune_gt, x.below_margin_gt)}（{w(x.wzl_gt)}）', cls(x.class_gt, x.below_margin_gt), x.vs_gt,
                         f(x.diff_s01), f'{f(x.handoff_diff_tune)}（{w(x.handoff_wzl)}）'])
    T[f'T_B1_{rule}'] = table(['格子', '对比', 'GT 历史：差（正 / 零 / 负）', '类别', '预测历史：差', '类别', '与预测历史的归类', 'GT 前端：差', '类别', '与 GT 前端的归类',
                               's01 上的差（GT 历史）', '交接 F1 的差（GT 历史；只列数）'], body)
SN = {'2w': '2w 本文 − Cho 宽 + 加性', 's_gate_em': '本文 − 未调门控（EM）', 's_gate_oracle': 'oracle 加性 − 未调门控（oracle）', 's_cho': '本文 − Cho 自己的打分',
      's_chow': '本文 − Cho 宽 自己的打分', 's_lin_all': '本文 − Lin(all) 自己的打分', 's_lin_gt': '本文 − Lin(gt) 自己的打分'}
sec = con[~con.primary]
assert len(sec) == 40 and set(sec.contrast) == set(SN), (len(sec), set(sec.contrast))
T['T_B1S'] = table(['格子', '对比', '规则', 'GT 历史：差（正 / 零 / 负）', '类别', '预测历史：差', '类别', 'GT 前端：差', '类别', 's01 上的差（GT 历史）',
                    '交接 F1 的差（GT 历史；只列数）'],
                   [[f'{k[0]} {k[1]}', SN[c], r, f'{fm(x.diff_tune, x.below_margin)}（{w(x.wzl)}）', cls(x['class'], x.below_margin), f'{fm(x.diff_tune_pred, x.below_margin_pred)}（{w(x.wzl_pred)}）',
                     cls(x.class_pred, x.below_margin_pred), f'{fm(x.diff_tune_gt, x.below_margin_gt)}（{w(x.wzl_gt)}）', cls(x.class_gt, x.below_margin_gt), f(x.diff_s01),
                     f'{f(x.handoff_diff_tune)}（{w(x.handoff_wzl)}）']
                    for k in CELLS for c in SN for r in ('F', 'R1') if (*k, c, r) in ci.index for x in [ci.loc[(*k, c, r)]]])
p = con[con.primary]
KINDS = ['同向，两边都不小于 0.010', '同向，本侧小于 0.010', '同向，参照一侧已小于 0.010', '两边都分不出', '类别变了']
assert set(p.vs_pred) | set(p.vs_gt) <= set(KINDS)
T['T_KINDS_F_GT_CHANGED'] = str(int(((p.rule == 'F') & (p.vs_gt == '类别变了')).sum()))
T['T_KINDS'] = table(['归类', '与预测历史：F（36）', 'R1（36）', 'R2（24）', '与 GT 前端：F（36）', 'R1（36）', 'R2（24）'],
                     [[kd] + [str(int(((p.rule == r) & (p[col] == kd)).sum())) for col in ('vs_pred', 'vs_gt') for r in ('F', 'R1', 'R2')] for kd in KINDS])
s = []
for k in CELLS:
    for c in PRIMARY:
        x = {r: ci.loc[(*k, c, r)] for r in ('F', 'R1', 'R2') if (*k, c, r) in ci.index}
        F, oth = x['F'], '，'.join(f'{r} {full(y)}' for r, y in x.items() if r != 'F')
        own = f"预测历史下 F 是{full(pd.Series({'class': F.class_pred, 'below_margin': F.below_margin_pred, 'diff_tune': F.diff_tune_pred, 'wzl': F.wzl_pred}))}" \
              f"（{F.vs_pred}），GT 前端 F 是{full(pd.Series({'class': F.class_gt, 'below_margin': F.below_margin_gt, 'diff_tune': F.diff_tune_gt, 'wzl': F.wzl_gt}))}" \
              f"（{F.vs_gt}）"
        head = f'- tune 上（事后），预测轨迹段上，{k[0]} {k[1]}，{CN[c]}：'
        if c in ('1a', '3a') and F['class'] == '大于' and F.class_pred != '大于':
            who = '本文大于外观基线' if c == '1a' else 'oracle 加性在预测轨迹段上大于外观基线'
            s.append(f"{head}这一格把历史换成 GT 轨迹段后，{who}{'（差小于 0.010）' if F.below_margin else ''}，换的是区域和拓扑两样"
                     f"（F {f(F.diff_tune)}，{w(F.wzl)}；{oth}）；{own}。")
        elif c == '3a' and F['class'] != '大于':
            same = '，与预测前端自己的历史下相同，都不是“大于”' if F.class_pred != '大于' else ''
            s.append(f'{head}历史一侧换成 GT 轨迹段（区域和拓扑两样）后，这一格 oracle 加性 − 外观基线 F 是{full(F)}，{oth}{same}；{own}。')
        else:
            s.append(f'{head}历史一侧换成 GT 轨迹段（区域和拓扑两样）后，F 是{full(F)}，{oth}；{own}。')
T['S_B1'] = '\n'.join(s)

# ---- B2: history effect (cross - pred) per row
TOPO = ['em_bonus', 'oracle_bonus', 'em_gatea', 'oracle_gatea', 'em_gate', 'oracle_gate', 'cho_bonus', 'chow_bonus', 'lin_all_bonus', 'lin_gt_bonus',
        'cho', 'chow', 'lin_all', 'lin_gt', 'a01']
body = []
for k in CELLS:
    for row in TOPO:
        if (*k, row, 'F') not in hi.index:
            continue
        x = {r: hi.loc[(*k, row, r)] for r in ('F', 'R1', 'R2') if (*k, row, r) in hi.index}
        body.append([f'{k[0]} {k[1]}', RN[row], u(x['F'].pred_tune), u(x['F'].cross_tune), u(x['F'].gt_tune)] + [full(x[r]) if r in x else '—' for r in ('F', 'R1', 'R2')])
T['T_B2'] = table(['格子', '行', '预测历史（F）', 'GT 历史（F）', 'GT 前端（F）', '换历史效应 F', 'R1', 'R2'], body)
D = [f'diff_{s}' for s in TUNE] + ['diff_s01', 'diff_tune']
assert (his[his.row == 'a01'][D].abs() < 1e-12).all().all()
gate = his[his.row.isin(['em_gatea', 'em_gate', 'oracle_gatea', 'oracle_gate']) & (his.rule == 'F')].diff_tune
assert (gate < 0).all()
for k in CELLS:   # the template says the gate rows drop more than the additive rows in every cell under F
    assert max(hi.loc[(*k, g, 'F'), 'diff_tune'] for g in ['em_gatea', 'em_gate', 'oracle_gatea', 'oracle_gate']) < \
        min(hi.loc[(*k, b, 'F'), 'diff_tune'] for b in ['em_bonus', 'oracle_bonus']), k
T['N_GATE_RANGE'] = f'{u(-gate.max())} 至 {u(-gate.min())}'
GATES = ['em_gatea', 'em_gate', 'oracle_gatea', 'oracle_gate']
gp = his[his.row.isin(GATES) & (his.setting == 'plain') & (his.rule == 'F')].diff_tune
T['N_GATE_PLAIN_RANGE'] = f'{u(-gp.max())} 至 {u(-gp.min())}'
assert (his[his.row.isin(GATES) & (his.setting == 'plain') & (his.rule == 'R1')]['class'] == '小于').all()   # "R1 下仍是小于" in 17.6
OWNS = ['cho', 'chow', 'lin_all', 'lin_gt']   # 17.6 item 1: own scorings are 小于 under F and R1, below 0.010 except chow under both
assert (his[his.row.isin(OWNS) & his.rule.isin(['F', 'R1'])]['class'] == '小于').all()
assert (his[his.row.isin(OWNS) & his.rule.isin(['F', 'R1'])].set_index('row').below_margin.groupby(level=0).all() == pd.Series({'cho': True, 'chow': False, 'lin_all': True, 'lin_gt': True})).all()
T['S_B2'] = '\n'.join(f"- tune 上（事后），预测轨迹段上，{k[0]} {k[1]}，{RN[row]}的换历史效应（GT 历史 − 预测历史）：F {full(hi.loc[(*k, row, 'F')])}，"
                      f"R1 {full(hi.loc[(*k, row, 'R1')])}，R2 {full(hi.loc[(*k, row, 'R2')])}。" for row in ('em_bonus', 'oracle_bonus') for k in CELLS)
exp, ncount = [], {}
for r in ('F', 'R1', 'R2'):
    n = {row: sum(hi.loc[(*k, row, r), 'class'] == '小于' for k in CELLS) for row in ('em_bonus', 'oracle_bonus')}
    raw = {cs: ci.loc[(cs, 'plain', '1a', r), 'class'] for cs in ('cams11', 'cams16')}
    exp.append([r, str(n['em_bonus']), str(n['oracle_bonus'])] + [cls(raw[cs], ci.loc[(cs, 'plain', '1a', r), 'below_margin']) for cs in raw])
    ncount[r] = (n['em_bonus'], n['oracle_bonus'])
    if r == 'F':
        T['N_EXP_CONTRARY'] = '与预期相反' if max(n.values()) >= 2 or '大于' in raw.values() else '不与预期相反'
        assert '大于' not in raw.values()   # the template says the 1a half did not trigger
assert ncount == {'F': (4, 4), 'R1': (2, 2), 'R2': (2, 4)}, ncount   # the counts written in the summary and in 17.4
assert [cls(*ci.loc[(*k, '1a', 'F'), ['class', 'below_margin']]) for k in CELLS] == ['小于', '分不出', '小于', '小于']
assert [ci.loc[(*k, '1a', 'R1'), 'class'] for k in CELLS] == ['分不出'] * 4
assert [cls(*ci.loc[(*k, '1a', 'R2'), ['class', 'below_margin']]) for k in CELLS] == ['分不出', '分不出', '分不出', '小于（小于 0.010）']
T['T_EXP'] = table(['规则', '本文：换历史效应“小于”的格数（共 4）', 'oracle 加性：同左', '1a（GT 历史）cams11 plain', '1a（GT 历史）cams16 plain'], exp)

# ---- B3: history effect on the decomposition, rule F, full
B3R = ['em_bonus', 'oracle_bonus', 'em_gatea', 'oracle_gatea', 'em_gate', 'oracle_gate', 'cho_bonus', 'chow_bonus', 'lin_all_bonus', 'lin_gt_bonus']
R2ROWS = ('em_bonus', 'em_gatea', 'oracle_bonus', 'oracle_gatea')
for r in ('F', 'R1', 'R2'):
    rr = [row for row in B3R if r != 'R2' or row in R2ROWS]
    T[f'T_B3_{r}'] = table(['格子', '行'] + [MN[m] for m in MN], [[f'{k[0]} {k[1]}', RN[row]] + [full(hdi.loc[(*k, row, r, m)]) for m in MN] for k in FULL for row in rr])
    T[f'T_B3N_{r}'] = table(['格子', '行', '全部连接数'] + list(NN.values()),
                            [[f'{k[0]} {k[1]}', RN[row]] + [cnt(hdi.loc[(*k, row, r, m)]) for m in ['n_links', *NN]] for k in FULL for row in rr])

# ---- A2: where the difference sits
for mode in MODES:
    T[f'T_A2_{mode}'] = table(['格子', '对比', '规则'] + [MN[m] for m in MN if m != 'idf1_dedup'],
                              [[f'{k[0]} {k[1]}', CN[c], r] + [full(dci.loc[(mode, *k, c, r, m)]) for m in MN if m != 'idf1_dedup']
                               for k in FULL for c in A2 for r in rules(c in ('1a', '3a'))])
    T[f'T_A2N_{mode}'] = table(['格子', '对比', '规则', '全部连接数'] + list(NN.values()),
                               [[f'{k[0]} {k[1]}', CN[c], r] + [cnt(dci.loc[(mode, *k, c, r, m)]) for m in ['n_links', *NN]]
                                for k in FULL for c in A2 for r in rules(c in ('1a', '3a'))])
T['T_A2P'] = table(['模式', '格子', '对比', '规则', '全部连接（= 只留跨相机）', '去重', '跨相机连接数', '跨·对', '跨·错', '跨·不明'],
                   [[MODES[mode], f'{k[0]} {k[1]}', CN[c], r, full(dci.loc[(mode, *k, c, r, 'idf1')]), full(dci.loc[(mode, *k, c, r, 'idf1_dedup')])]
                    + [cnt(dci.loc[(mode, *k, c, r, m)]) for m in ('n_cross', 'cross_ok', 'cross_wrong', 'cross_unknown')]
                    for mode in MODES for k in CELLS[2:] for c in A2 for r in rules(c in ('1a', '3a'))])
for mode in MODES:   # plain: no same-camera link in these rows (spec); checked per scene here, not only in the analysis
    for k in CELLS[2:]:
        for c in A2:
            for r in rules(c in ('1a', '3a')):
                g = lambda m: dci.loc[(mode, *k, c, r, m), D].astype(float)  # noqa: E731
                assert (g('n_same').abs() < 1e-12).all() and (g('idf1_same').abs() < 1e-12).all() and ((g('idf1') - g('idf1_cross')).abs() < 1e-12).all()

# same-camera share of all links per (mode, cell, row), ratio of the tune means as in the analysis log
sp = dp[dp.scene.isin(TUNE) & (dp.setting != 'none')]
assert (sp[(sp.setting == 'plain') & ~sp.label.isin(['cho', 'chow', 'lin_all', 'lin_gt'])].n_same == 0).all()
sh = sp[sp.rule == 'F'].groupby(['mode', 'camera_set', 'setting', 'label'])[['n_same', 'n_links']].mean()
sh = sh.n_same / sh.n_links
SHR = ['a01', 'em_bonus', 'em_gatea', 'em_gate', 'oracle_bonus', 'oracle_gatea', 'oracle_gate', 'cho_bonus', 'chow_bonus', 'lin_all_bonus', 'lin_gt_bonus']
T['T_SHARE'] = table(['行'] + [f'{MODES[m]}：{cs} {st}' for m in MODES for cs, st in FULL],
                     [[RN[lab]] + [u(sh[(m, cs, st, lab)]) for m in MODES for cs, st in FULL] for lab in SHR])
own = sp[(sp.setting == 'plain') & sp.label.isin(['cho', 'chow', 'lin_all', 'lin_gt'])]
T['N_OWN_SAME'] = f'{int((own.n_same > 0).sum())} / {len(own)}'


def more(x, what=''):
    m = round(float(x.diff_tune), 1)
    return f"{what}{'多' if m > 0 else '少' if m < 0 else '持平'} {abs(m):.1f}（{w(x.wzl)}）"


def side(rs, g, metric, fmt=full):
    return '，'.join(f'{r} {fmt(g(r, metric))}' for r in rs)


def a2(mode, k, c):
    """the A2 sentence of one item: every component with F first and R1 / R2 beside it (spec A2 and B, 判读)."""
    rs = rules(c in ('1a', '3a'))
    g = lambda r, m: dci.loc[(mode, *k, c, r, m)]  # noqa: E731
    out = f'全部连接 {side(rs, g, "idf1")}'
    if k[1] == 'plain':
        return out + '；跨相机连接，' + '；'.join(f'{what}的 ' + '，'.join(f'{r} {more(g(r, m))}' for r in rs)
                                            for what, m in (('对', 'cross_ok'), ('错', 'cross_wrong'), ('不明', 'cross_unknown'))) + '。'
    ok = [r for r in rs if abs(g(r, 'idf1_inter').diff_tune) < 0.010]   # rules where the single-class sentences may be written
    big = [r for r in rs if r not in ok]
    if ok:
        det = [r for r in ok if round(float(g(r, 'n_detour').diff_tune), 6) != 0]
        dt = '' if not det else '，含经另一相机连回同一相机的段' if det == ok else f'，{"、".join(det)} 下含经另一相机连回同一相机的段'
        out += f'。只留跨相机连接时 {side(ok, g, "idf1_cross")}{dt}；只留同相机连接时 {side(ok, g, "idf1_same")}；交互项之差 {side(ok, g, "idf1_inter")}'
    if big:
        out += (f'。{"、".join(big)} 下' if ok else '。') + '这一格的差有相当一部分只在两类连接同时存在时出现（交互项之差 ' + \
            '，'.join(f'{r} 为 {f(g(r, "idf1_inter").diff_tune)}（{w(g(r, "idf1_inter").wzl)}）' for r in big) + '）'
    return out + '。'


s = []
for mode, md in MODES.items():
    for k in CELLS:
        for c in A2:
            s.append(f'- tune 上（事后），{md}，{k[0]} {k[1]}，{CN[c]}：{a2(mode, k, c)}')
T['S_A2'] = '\n'.join(s)
T['S_PRED11'] = a2('pred', ('cams11', 'full'), '1a')
T['S_PRED16'] = a2('pred', ('cams16', 'full'), '1a')

# ---- link sets (tune means with positive / zero / negative scene counts; only this row / only the other row by kind; successor changes)
LG = ld[ld.scene.isin(TUNE)].groupby(['mode', 'camera_set', 'setting', 'contrast', 'rule'], sort=False)
K6 = [f'{a}_{b}' for a in ('same', 'cross') for b in ('ok', 'wrong', 'unknown')]


def sc(x, col):
    v = x[col]
    assert len(v) == len(TUNE)
    return f'{u(v.mean(), 1)}（{int((v > 0).sum())}/{int((v == 0).sum())}/{int((v < 0).sum())}）'


LSI = [(mode, *k, c, r) for mode in MODES for k in CELLS for c in A2 for r in rules(c in ('1a', '3a'))]
T['N_LS'] = str(len(LSI))
T['T_LS'] = table(['模式', '格子', '对比', '规则', '只有前一行的连接：同 对 / 错 / 不明；跨 对 / 错 / 不明', '只有后一行的：同上', '共有',
                   '后继（从后一行到前一行）：不变 / 同→跨 / 跨→同 / 同类换 / 只前一行有 / 只后一行有'],
                  [[MODES[i[0]], f'{i[1]} {i[2]}', CN[i[3]], i[4], ' / '.join(sc(x, f'only_a_{q}') for q in K6[:3]) + '；' + ' / '.join(sc(x, f'only_a_{q}') for q in K6[3:]),
                    ' / '.join(sc(x, f'only_b_{q}') for q in K6[:3]) + '；' + ' / '.join(sc(x, f'only_b_{q}') for q in K6[3:]), sc(x, 'n_common'),
                    ' / '.join(sc(x, q) for q in ('unchanged', 'same_to_cross', 'cross_to_same', 'changed_same_kind', 'gained', 'lost'))]
                   for i in LSI for x in [LG.get_group(i)]])

t = open(sys.argv[1], encoding='utf-8').read().replace('\r\n', '\n')
for k, v in T.items():
    assert len(sys.argv) > 3 or (t.count('{' + k + '}') >= 1 if k.startswith('N_') else t.count('{' + k + '}') == 1), k   # a third argument: partial template
    t = t.replace('{' + k + '}', v)


def sub(m):
    kind, key, col, mod = m.group(1), m.group(2).split('.'), m.group(3), m.group(4)
    cell = tuple(key[1 if kind in 'drp' else 0].split('_'))
    if kind == 'n':   # a count difference of B3 (rule F) as a magnitude, one decimal; the sign is written in the text, so it is asserted
        v = hdi.loc[(*cell, key[1], 'F', key[2]), 'diff_tune']
        assert (v < 0) == (col == 'less') and v != 0, (key, v)
        return f'{abs(v):.1f}'
    if kind == 'x':   # B3 (rule F): history effect on one decomposition item
        row = hdi.loc[(*cell, key[1], 'F', key[2])]
    elif kind == 'b':
        row = ci.loc[(*cell, key[1], key[2])]
    elif kind == 'h':
        row = hi.loc[(*cell, key[1], key[2])]
    elif kind == 'd':
        row = dci.loc[(key[0], *cell, key[2], key[3], key[4])]
    elif kind == 'r':
        row = ri.loc[(key[0], *cell, key[2], key[3])]
    else:
        row = pti.loc[(key[0], *cell, key[2])]
    v = row[col]
    if col in ('class', 'class_pred', 'class_gt'):
        return cls(v, row[col.replace('class', 'below_margin')])
    if isinstance(v, str):
        return w(v) if mod == 'w' else v
    signed = mod == 's' or (kind in 'bhdx' and mod != 'u')
    d = {'5': 5, '4': 4, '2': 2, '1': 1, '0': 0}.get(mod, 3)
    bm = {'diff_tune': 'below_margin', 'diff_tune_pred': 'below_margin_pred', 'diff_tune_gt': 'below_margin_gt'}.get(col)
    if signed and bm in row.index:
        return fm(v, row[bm], d)
    return f(v, d) if signed else u(v, d)


t = re.sub(r'\{([bhdrpnx])\|([^{}|]+)\|(\w+?)(?::(\w))?\}', sub, t)
assert '{' not in t, t[t.index('{') - 30:t.index('{') + 60]
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t)
print('ok', len(t))
