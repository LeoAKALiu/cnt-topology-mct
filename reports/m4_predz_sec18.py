"""Fills the tables, the per-item sentences and the placeholders of report section 18 from the full-precision tables of m4-predz-v1.

    python reports/m4_predz_sec18.py reports/m4_predz_sec18_template.md <out.md>
Tables / sentence blocks: {T_FAC} {S_A} {S_B} {T_EXP} {T_ROWS_<rule>} {T_EFF_<rule>} {T_CON_<rule>} {T_DM} {T_DE} {T_DD} {T_ADJ}; counts and strings N_*.
Numbers: {e|<camera set>_<setting>.<row>.<rule>.<effect>|<column>} (effects, signed; effect names with '|' and '=' written as zp / zg / dp / dg,
see EFF), {x|<row>.<rule>|<column>} (the expectation table, as written). The column 'class' prints with the below-0.010 note.
Numbers in the effect tables and sentences have 4 decimals; a mean with the note never prints as 0.0100 (it gets more digits).
"""
import re, sys

import pandas as pd

V = 'm4-predz-v1'
R = lambda k: pd.read_csv(f'reports/m4_predz_{k}_{V}.csv')  # noqa: E731
rows, eff, exp, con, dg = (R(k) for k in ('rows', 'effects', 'expect', 'contrasts', 'diag_tables'))
TUNE = ['s10', 's11', 's13', 's16', 's18', 's20']
CELLS = [('cams11', 'full'), ('cams16', 'full'), ('cams11', 'plain'), ('cams16', 'plain')]   # as in sections 15 - 17
PLAIN = CELLS[2:]
FRONTS = ['pred', 'zg_dp', 'zp_dg', 'cross']
FN = {'pred': 'ZP-DP（第 16 节 pred）', 'zg_dp': 'ZG-DP', 'zp_dg': 'ZP-DG', 'cross': 'ZG-DG（第 17 节 cross）'}
EFF = {'zp': 'Z|D=p', 'zg': 'Z|D=g', 'dp': 'D|Z=p', 'dg': 'D|Z=g', 'int': 'interaction', 'zm': 'Z main', 'dm': 'D main', 'tot': 'total'}
EN = {'Z|D=p': 'Z|D=p', 'Z|D=g': 'Z|D=g', 'D|Z=p': 'D|Z=p', 'D|Z=g': 'D|Z=g', 'interaction': '交互项', 'Z main': 'Z 主效应', 'D main': 'D 主效应',
      'total': '总效应（= 第 17 节换历史效应）'}
CN = {'1a': '1a 本文 − A01', '1b': '1b 调参门控 − A01', '1c': '1c 本文 − 调参门控', 'ref': '参照 oracle 加性 − oracle 门控', '2_cho': '2 本文 − Cho + 加性',
      '2_lin_all': '2 本文 − Lin(all) + 加性', '2_lin_gt': '2 本文 − Lin(gt) + 加性', '3a': '3a oracle 加性 − A01', '3b': '3b 本文 − oracle 加性',
      '2w': '2w 本文 − Cho 宽 + 加性', 's_gate_em': '本文 − 未调门控（EM）', 's_gate_oracle': 'oracle 加性 − 未调门控（oracle）', 's_cho': '本文 − Cho 自己的打分',
      's_chow': '本文 − Cho 宽 自己的打分', 's_lin_all': '本文 − Lin(all) 自己的打分', 's_lin_gt': '本文 − Lin(gt) 自己的打分'}
RN = {'a01': 'A01 只用外观', 'em_bonus': '本文（EM 拓扑 + 加性）', 'em_gatea': 'EM 拓扑 + 调参门控', 'em_gate': 'EM 拓扑 + 未调门控', 'oracle_bonus': 'oracle 拓扑 + 加性',
      'oracle_gatea': 'oracle 拓扑 + 调参门控', 'oracle_gate': 'oracle 拓扑 + 未调门控', 'cho_bonus': 'Cho + 加性', 'chow_bonus': 'Cho 宽 + 加性',
      'lin_all_bonus': 'Lin(all) + 加性', 'lin_gt_bonus': 'Lin(gt) + 加性', 'cho': 'Cho 自己的打分', 'chow': 'Cho 宽 自己的打分', 'lin_all': 'Lin(all) 自己的打分',
      'lin_gt': 'Lin(gt) 自己的打分'}
SHORT = {'em_bonus': '本文', 'oracle_bonus': 'oracle 加性', 'cho': 'Cho 自己的打分', 'chow': 'Cho 宽 自己的打分', 'lin_all': 'Lin(all) 自己的打分', 'lin_gt': 'Lin(gt) 自己的打分'}
TOPO = ['em_bonus', 'oracle_bonus', 'em_gatea', 'oracle_gatea', 'em_gate', 'oracle_gate', 'cho_bonus', 'chow_bonus', 'lin_all_bonus', 'lin_gt_bonus',
        'cho', 'chow', 'lin_all', 'lin_gt']
CORE = ['em_bonus', 'em_gatea', 'oracle_bonus', 'oracle_gatea']
SENT_A, SENT_B = ['em_bonus', 'oracle_bonus'], ['cho', 'chow', 'lin_all', 'lin_gt']
ei = eff.set_index(['camera_set', 'setting', 'row', 'rule', 'effect']).sort_index()
ri = rows.set_index(['front', 'camera_set', 'setting', 'row', 'rule']).sort_index()
ci = con.set_index(['front', 'camera_set', 'setting', 'contrast', 'rule']).sort_index()
assert not ei.index.duplicated().any() and not ri.index.duplicated().any() and not ci.index.duplicated().any()
assert (eff[eff.row == 'a01'][[f'diff_{s}' for s in TUNE + ['s01']] + ['diff_tune']].fillna(0).abs() < 1e-12).all().all()   # a01 effects are 0 (main effects have no s01 value)
assert set(eff.rule[eff.row.isin(CORE)]) == {'F', 'R1', 'R2'} and set(eff.rule[~eff.row.isin(CORE)]) == {'F', 'R1'}


def f(v, d=4):
    x = round(float(v), d)
    return ('+' if x > 0 else '−' if x < 0 else '') + f'{abs(x):.{d}f}'


def fm(v, m, d=4):
    """f() for a mean that carries the below-0.010 note m: never prints as 0.010."""
    if m == m and bool(m):
        while round(abs(float(v)), d) >= 0.010:
            d += 1
        while float(v) != 0 and round(abs(float(v)), d) == 0:   # a noted 大于 / 小于 never prints as 0.0000
            d += 1
    return f(v, d)


def u(v, d=4):
    return f'{float(v):.{d}f}'


def w(s):
    return s.replace('/', ' / ')


def note(x):
    return bool(x.below_margin) and x['class'] != '分不出'


def cls(x):
    return x['class'] + ('（小于 0.010）' if note(x) else '')


def full(x, d=4):
    """'class（diff，p / z / n）' of an effect or contrast row."""
    return f"{cls(x)}（{fm(x.diff_tune, x.below_margin, d)}，{w(x.wzl)}）"


def p01(v):
    """an s01 point value (no class): a non-zero value never prints as 0.0000."""
    d = 4
    while v != 0 and round(abs(float(v)), d) == 0:
        d += 1
    return f(v, d)


def fulls(x):
    """full() with the s01 point value (no class) for the table cells; main effects have none."""
    return full(x)[:-1] + (f'；s01 {p01(x.diff_s01)}）' if x.diff_s01 == x.diff_s01 else '）')


def table(head, body):
    esc = lambda c: str(c).replace('|', '\\|')  # noqa: E731  (a bare | in Z|D=p would split the cell)
    return '\n'.join(['| ' + ' | '.join(map(esc, head)) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(map(esc, x)) + ' |' for x in body])


def rules(row):
    return ['F', 'R1', 'R2'] if row in CORE else ['F', 'R1']


def cell(k):
    return f'{k[0]} {k[1]}'


T = {}
# ---- the factor table and the sentences (spec, 判读): a factor's class only when both simple effects share it
SIMPLE = {'Z': ('Z|D=p', 'Z|D=g'), 'D': ('D|Z=p', 'D|Z=g')}


def factor(k, row, r, fac):
    a, b = (ei.loc[(*k, row, r, e)] for e in SIMPLE[fac])
    return (a['class'] if a['class'] == b['class'] else None), a, b


def simple(e, x):
    return f"{e} 差 {fm(x.diff_tune, x.below_margin)}，{w(x.wzl)}{'，小于 0.010' if note(x) else ''}"


def part(k, row, r, fac):
    k_, a, b = factor(k, row, r, fac)
    e1, e2 = SIMPLE[fac]
    if k_ is not None:
        return f'{r} 是“{k_}”（{simple(e1, a)}；{simple(e2, b)}）'
    return f'{r} 两个单因素效应类别不同（类别 {cls(a)} / {cls(b)}，差 {fm(a.diff_tune, a.below_margin)} / {fm(b.diff_tune, b.below_margin)}），不单独写这一项；交互项见表'


ZHEAD = '拓扑数据不变（预测或 GT 历史两个水平）、只把区域从预测历史端点换成 GT 历史端点时'
DHEAD = '区域不变（两个水平）、只把拟合拓扑的历史轨迹段（连同特征和身份）从预测换成 GT 时'
ZTAIL = '区域同时决定历史和被评估轨迹段的标签和分量数'


def dtail(row, k):
    base = {'em_bonus': ['(2b)'], 'oracle_bonus': ['(2c)'], 'lin_gt': ['(2c) 及邻接对之差']}.get(row, ['历史特征、碎片、端点几何和时间差分布'])
    if k[1] == 'full' and row in ('em_bonus', 'oracle_bonus'):
        base = ['(2a)'] + base
    return '本行仍捆在一起的有' + (' ' if base[0].startswith('(') else '') + '、'.join(base)


def sentence(k, row, fac):
    head, tail = (ZHEAD, ZTAIL) if fac == 'Z' else (DHEAD, dtail(row, k))
    return f"- tune 上（事后），预测轨迹段上，{head}，{SHORT[row]}在 {cell(k)}：{'；'.join(part(k, row, r, fac) for r in rules(row))}。{tail}。"


T['S_A'] = '\n'.join(sentence(k, row, fac) for row in SENT_A for fac in ('Z', 'D') for k in CELLS)
T['S_B'] = '\n'.join(sentence(k, row, fac) for row in SENT_B for fac in ('Z', 'D') for k in PLAIN)
fac_rows = []
for row in SENT_A + SENT_B:
    for fac in ('Z', 'D'):
        for r in rules(row):
            fac_rows.append([RN[row], fac, r] + [('—' if row in SENT_B and k[1] == 'full' else factor(k, row, r, fac)[0] or '类别不同') for k in CELLS])
T['T_FAC'] = table(['行', '因素', '规则'] + [cell(k) for k in CELLS], fac_rows)
fF = {(row, fac): [factor(k, row, 'F', fac)[0] or '类别不同' for k in CELLS] for row in SENT_A for fac in ('Z', 'D')}
# the summary of the template is written by hand from these; they are asserted here
assert fF[('em_bonus', 'Z')] == ['小于', '类别不同', '分不出', '类别不同'], fF[('em_bonus', 'Z')]
assert fF[('em_bonus', 'D')] == ['类别不同', '类别不同', '小于', '类别不同'], fF[('em_bonus', 'D')]
assert fF[('oracle_bonus', 'Z')] == ['小于', '类别不同', '类别不同', '小于'], fF[('oracle_bonus', 'Z')]
assert fF[('oracle_bonus', 'D')] == ['小于'] * 4, fF[('oracle_bonus', 'D')]
nsame = {r: sum(factor(k, row, r, fac)[0] is not None for row in SENT_A for fac in ('Z', 'D') for k in CELLS) for r in ('F', 'R1', 'R2')}
T['N_FAC_SAME'] = ' / '.join(str(nsame[r]) for r in ('F', 'R1', 'R2'))
nb = {r: sum(factor(k, row, r, fac)[0] is not None for row in SENT_B for fac in ('Z', 'D') for k in PLAIN) for r in ('F', 'R1')}
T['N_FAC_SAME_B'] = ' / '.join(str(nb[r]) for r in ('F', 'R1'))
# (b) rows: D 小于 under F and R1 for cho and chow in both plain cells; Z 类别不同 everywhere under F (written in the summary)
assert all(factor(k, row, r, 'D')[0] == '小于' for row in ('cho', 'chow') for k in PLAIN for r in ('F', 'R1'))
assert all(factor(k, row, 'F', 'Z')[0] is None for row in SENT_B for k in PLAIN)

# ---- the expectation (spec 事先写下的预期; only F decides)
xi = exp.set_index(['row', 'rule'])
body = []
for row in SENT_A:
    for r in ('F', 'R1', 'R2'):
        z = [ei.loc[(*k, row, r, 'Z|D=p')] for k in CELLS]
        d = [ei.loc[(*k, row, r, 'D|Z=p')] for k in CELLS]
        x = xi.loc[(row, r)]
        assert x.z_less == sum(y['class'] == '小于' for y in z) and x.z_greater == sum(y['class'] == '大于' for y in z)
        assert x.d_less == sum(y['class'] == '小于' for y in d) and x.d_greater == sum(y['class'] == '大于' for y in d)
        contrary = sum(y['class'] != '小于' for y in z) >= 2 or any(y['class'] == '小于' for y in d[2:])
        assert contrary == bool(x.contrary_part), (row, r)
        body.append([SHORT[row], r, f'{x.z_less} / {x.z_greater}', ' / '.join(cls(y) for y in z), f'{x.d_less} / {x.d_greater}', ' / '.join(cls(y) for y in d),
                     ('是' if contrary else '否') if r == 'F' else '—'])
T['T_EXP'] = table(['行', '规则', 'Z|D=p：“小于” / “大于”格数', 'Z|D=p 四格类别（cams11 full / cams16 full / cams11 plain / cams16 plain）', 'D|Z=p：“小于” / “大于”格数',
                    'D|Z=p 四格类别', '落在“与预期相反”的定义里（只用 F）'], body)
assert bool(xi.loc[('em_bonus', 'F'), 'contrary_part']) and bool(xi.loc[('oracle_bonus', 'F'), 'contrary_part'])
N10 = '小于（小于 0.010）'
for row, e, want in [('em_bonus', 'Z|D=p', [N10, '分不出', '分不出', '大于（小于 0.010）']), ('em_bonus', 'D|Z=p', ['分不出', '分不出', N10, '分不出']),
                     ('oracle_bonus', 'Z|D=p', ['小于', '分不出', '分不出', N10]), ('oracle_bonus', 'D|Z=p', ['小于', N10, N10, N10])]:
    assert [cls(ei.loc[(*k, row, 'F', e)]) for k in CELLS] == want, (row, e)   # written by hand in the summary and in 18.3
T['N_EXP'] = '与预期相反'

# ---- values of the four cells (tune means)
for r in ('F', 'R1', 'R2'):
    rr = ['a01'] + TOPO if r != 'R2' else [x for x in TOPO if x in CORE]
    T[f'T_ROWS_{r}'] = table(['格子', '行'] + [FN[x] for x in FRONTS],
                             [[cell(k), RN[row]] + [u(ri.loc[(fr, *k, row, r), 'idf1_tune']) for fr in FRONTS]
                              for k in CELLS for row in rr if (FRONTS[0], *k, row, r) in ri.index])
# ---- effect tables
EORD = ['Z|D=p', 'Z|D=g', 'D|Z=p', 'D|Z=g', 'interaction', 'Z main', 'D main', 'total']
for r in ('F', 'R1', 'R2'):
    T[f'T_EFF_{r}'] = table(['格子', '行'] + [EN[e] for e in EORD],
                            [[cell(k), RN[row]] + [fulls(ei.loc[(*k, row, r, e)]) for e in EORD]
                             for k in CELLS for row in TOPO if (*k, row, r, 'total') in ei.index])
# ---- contrasts in the four cells (tables only)
for r in ('F', 'R1', 'R2'):
    body = []
    for k in CELLS:
        for c in CN:
            if ('zg_dp', *k, c, r) not in ci.index:
                continue
            body.append([cell(k), CN[c]] + [fulls(ci.loc[(fr, *k, c, r)]) for fr in FRONTS]
                        + [f"{f(ci.loc[(fr, *k, c, r), 'handoff_diff_tune'])}（{w(ci.loc[(fr, *k, c, r), 'handoff_wzl'])}；s01 {p01(ci.loc[(fr, *k, c, r), 'handoff_diff_s01'])}）" for fr in ('zg_dp', 'zp_dg')])
    T[f'T_CON_{r}'] = table(['格子', '对比'] + [FN[x] for x in FRONTS] + ['交接 F1 的差（ZG-DP；只列数）', '交接 F1 的差（ZP-DG；只列数）'], body)

# ---- diagnostics (tables only)
ZN, DN = {'gt': 'GT 历史端点', 'pred': '预测历史端点'}, {'gt': 'GT 历史', 'pred': '预测历史'}
m = dg[dg.table == 'means']
assert len(m) == 32
T['T_DM'] = table(['区域（Z）', '拓扑数据（D）', '格子', '拓扑', '边数', 'self 边', '其中同节点', 'self 边上的历史转移份额', '门控候选对：同相机', '门控候选对：跨相机'],
                  [[ZN[x.zone], DN[x.data], f'{x.camera_set} {x.setting}', x.topology, u(x.n_edges, 1), u(x.n_self, 1), u(x.n_self_same_node, 1),
                    u(x.self_transition_share, 3), u(x.cand_same, 0), u(x.cand_cross, 0)] for x in m.itertuples()])
kz = m.groupby('zone').k_total.agg(['min', 'max'])
assert (pd.read_csv(f'reports/m4_predz_diag_{V}.csv').k.map(lambda s: len(eval(s))) == 16).all()   # '16 台相机之和' in N_K
assert (kz['min'] == kz['max']).all()   # zones are fitted once per Z job on all 16 cameras: same count for both D, camera sets and settings
T['N_K'] = (f"区域的 GMM 分量数（16 台相机之和，tune 均值）：GT 历史端点 {u(kz.loc['gt', 'min'], 1)}，预测历史端点 {u(kz.loc['pred', 'min'], 1)}。"
            '每个 Z 只拟合一次区域，cams11 的作业也在全部 16 台相机上拟合区域，所以同一个 Z 下两个 D、两个相机集、两个设定的分量数相同；这是按构造的，只记录。')
a01 = m.groupby(['camera_set', 'setting'])[['a01_same', 'a01_cross']].agg(['min', 'max'])
assert (a01.xs('min', axis=1, level=1) == a01.xs('max', axis=1, level=1)).all().all()   # the appearance candidates do not depend on Z or D
T['N_A01'] = '；'.join(f"{cs} {st} 同相机 {u(a01.loc[(cs, st), ('a01_same', 'min')], 0)}、跨相机 {u(a01.loc[(cs, st), ('a01_cross', 'min')], 0)}"
                      for cs, st in CELLS)
e = dg[dg.table == 'edge_overlap']
assert len(e) == 32
T['T_DE'] = table(['区域（Z）', '格子', '拓扑', '边的种类', '两个 D 都有', '只 D = g 有', '只 D = p 有', '只 g 有 − 只 p 有 的场景数（正 / 零 / 负）'],
                  [[ZN[x.zone], f'{x.camera_set} {x.setting}', x.topology, {'cross': '跨相机', 'self': 'self'}[x.kind], u(x.both, 1), u(x.only_gt, 1), u(x.only_pred, 1), w(x.wzl_only_gt_minus_only_pred)]
                   for x in e.itertuples()])
dd = dg[(dg.table == 'diff_gt_minus_pred') & (dg.topology != 'lin_gt adjacency')]
dd = dd[~dd['count'].isin(['a01_same', 'a01_cross'])]
QN = {'n_edges': '边数', 'n_self': 'self 边', 'n_self_same_node': '其中同节点', 'self_transition_share': 'self 边上的历史转移份额', 'cand_same': '门控候选对：同相机',
      'cand_cross': '门控候选对：跨相机'}
assert set(dd['count']) == set(QN), set(dd['count'])
T['T_DD'] = table(['区域（Z）', '格子', '拓扑'] + [QN[q] for q in QN],
                  [[ZN[z], f'{cs} {st}', tp] + [(lambda y: f"{f(y.diff_tune, 3 if q == 'self_transition_share' else 1)}（{w(y.wzl)}；s01 {f(y.diff_s01, 3 if q == 'self_transition_share' else 0)}）")(
                      g.set_index('count').loc[q]) for q in QN]
                   for (z, cs, st, tp), g in dd.groupby(['zone', 'camera_set', 'setting', 'topology'], sort=False)])
adj = dg[dg.topology == 'lin_gt adjacency']
assert len(adj) == 4
T['T_ADJ'] = table(['区域（Z）', '相机集', 'GT 历史的邻接对数 − 预测历史的（均值，正 / 零 / 负）', 's01'],
                   [[ZN[x.zone], x.camera_set, f'{f(x.diff_tune, 3)}（{w(x.wzl)}）', f(x.diff_s01, 0)] for x in adj.itertuples()])

t = open(sys.argv[1], encoding='utf-8').read().replace('\r\n', '\n')
for k, v in T.items():
    assert (t.count('{' + k + '}') >= 1 if k.startswith('N_') else t.count('{' + k + '}') == 1), k
    t = t.replace('{' + k + '}', v)


def sub(mt):
    kind, key, col = mt.group(1), mt.group(2).split('.'), mt.group(3)
    if kind == 'x':
        return str(xi.loc[(key[0], key[1]), col])
    cs, st = key[0].split('_')
    x = ei.loc[(cs, st, key[1], key[2], EFF[key[3]])]
    if col == 'class':
        return cls(x)
    if col == 'full':
        return full(x)
    return fm(x[col], x.below_margin) if col == 'diff_tune' else str(x[col])


t = re.sub(r'\{([ex])\|([^{}|]+)\|(\w+)\}', sub, t)
assert '{' not in t, t[t.index('{') - 30:t.index('{') + 60]
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t)
print('ok', len(t))
