"""Fills the tables and the placeholders of report section 15 from the full-precision cells table of m4-comp-v1.

    python reports/m4_completeness_sec15.py reports/m4_completeness_sec15_template.md <out.md>
Placeholders: {T_PRIMARY} {T_BASE} {T_DOSE} {T_CHANGES} {T_<camera set>_<setting>} {T2_<camera set>_<setting>} (tables / lists);
{<camera set>_<setting>@<condition>.<column>} (signed, 3 decimals; strings as they are; :u = unsigned 3 decimals; :w = the
positive / zero / negative counts spaced out), condition = base, del0.2 ... del0.8, rare0.2 ... rare0.8, add0.25, add0.5, add1.0,
both, del_self, del_signed, del_cross.
"""
import re, sys

import pandas as pd

c = pd.read_csv('reports/m4_completeness_cells_m4-comp-v1.csv')
c['cond'] = [k if k in ('base', 'both') or k.startswith('del_') else f'{k}{p if k != "add" else q:g}' for k, p, q in zip(c.kind, c.p_del, c.q_add)]
c['cond'] = c.cond.replace({'add1': 'add1.0'})
c['add_fixed_minus_a01'] = c.add_minus_a01_nested - c.add_reselect_gain   # the additive prior at the picks of the unmanipulated topology, against A01
c = c.set_index(['camera_set', 'setting', 'cond'])
CELLS = [('cams11', 'full'), ('cams16', 'full'), ('cams11', 'plain'), ('cams16', 'plain')]   # full first, plain secondary (spec)
NAME = {'base': '未操纵', 'both': '删 0.4 + 加 0.5', 'del_self': '删全部再进入边', 'del_signed': '删全部带符号边', 'del_cross': '删全部其余跨相机边',
        **{f'del{p:g}': f'随机删 {p:g}' for p in (0.2, 0.4, 0.6, 0.8)}, **{f'rare{p:g}': f'少见的先删 {p:g}' for p in (0.2, 0.4, 0.6, 0.8)},
        'add0.25': '加虚假边 0.25', 'add0.5': '加虚假边 0.5', 'add1.0': '加虚假边 1.0'}
ORDER = ['base', 'del0.2', 'del0.4', 'del0.6', 'del0.8', 'rare0.2', 'rare0.4', 'rare0.6', 'rare0.8', 'add0.25', 'add0.5', 'add1.0', 'both', 'del_self', 'del_signed', 'del_cross']
CAT = {'加性先验的 tune 均值大于门控': '加性先验更大', '门控的 tune 均值大于加性先验': '门控更大', '分不出': '分不出'}


def f(v, d=3):
    x = round(float(v), d)
    return ('+' if x > 0 else '−' if x < 0 else '') + f'{abs(x):.{d}f}'


def u(v, d=3):
    return f'{float(v):.{d}f}'


def w(s):
    return s.replace('/', ' / ')


def fw(r, col, wz):
    return f'{f(r[col])}（{w(r[wz])}）'


def cat(s):
    """the category of a delta label, with the 'below 0.010' note kept short."""
    a, *b = s.split('；')
    return CAT[a] + ('（差别小于 0.010）' if b else '')


def conds(k):
    return [x for x in ORDER if (*k, x) in c.index]


out = []
a = out.append
a('| 格子 | 对比 | 移动量（重选；正 / 零 / 负） | 判读（重选） | 移动量（固定选点） | 判读（固定选点） | 该条件上的 Δ 及类别 | 5 个种子的移动量均值 |')
a('|---|---|---|---|---|---|---|---|')
for k in CELLS:
    for cond in ['del0.2', 'del0.6', 'add1.0']:
        r = c.loc[(*k, cond)]
        a(f"| {k[0]} {k[1]} | {NAME[cond]} | {fw(r, 'did_nested', 'did_wzl')} | {r.read_did.replace(' -', ' −').replace('（各折 -', '（各折 −')} | {fw(r, 'did_fixed', 'did_fixed_wzl')} | "
          f"{r.read_did_fixed.replace(' -', ' −').replace('（各折 -', '（各折 −')} | {fw(r, 'delta_nested', 'delta_wzl')}；{cat(r.read_delta)} | {f(r.did_seed_min)} 至 {f(r.did_seed_max)} |")
T = {'T_PRIMARY': '\n'.join(out)}
out.clear()
a('| 格子 | 边数 | 其中再进入 / 带符号 / 其余跨相机 | 真匹配通过率 | 加性的标准选点（λ / 阈值） | 门控的标准选点（α / 阈值） | 加性 / 门控 的交接 F1（嵌套选点处） |')
a('|---|---|---|---|---|---|---|')
for k in CELLS:
    r = c.loc[(*k, 'base')]
    ty = ' / '.join(f"{c.loc[(*k, 'del_' + t), 'n_del']:.1f}" for t in ('self', 'signed', 'cross')) if k[1] == 'full' else f'0 / 0 / {r.n_edges:.1f}'
    a(f'| {k[0]} {k[1]} | {r.n_edges:.1f} | {ty} | {u(r.gt_retention)} | {r.add_pick.replace("/", " / ")} | {r.gate_pick.replace("/", " / ")} | '
      f'{u(r.add_handoff_nested)} / {u(r.gate_handoff_nested)} |')
T['T_BASE'] = '\n'.join(out)
out.clear()
a('| 格子 | 条件 | 加进的边 | 其中两端节点都在评估场景出现 | 通过拓扑的候选对：未操纵 → 该条件 | 真匹配通过率：未操纵 → 该条件 |')
a('|---|---|---|---|---|---|')
for k in CELLS:
    b = c.loc[(*k, 'base')]
    for cond in ['add0.25', 'add0.5', 'add1.0']:
        r = c.loc[(*k, cond)]
        a(f'| {k[0]} {k[1]} | {NAME[cond]} | {r.n_add:.1f} | {r.n_add_live:.1f} | {b.n_gated:.0f} → {r.n_gated:.0f}（{f(100 * (r.n_gated / b.n_gated - 1), 0)}%） | {u(b.gt_retention)} → {u(r.gt_retention)} |')
T['T_DOSE'] = '\n'.join(out)
for k in CELLS:
    out.clear()
    a('| 条件 | 边数 | 删掉的转移份额 | 真匹配通过率 | 加性 − A01 | 门控 − A01 | Δ = 加性 − 门控 | Δ 的类别 | 移动量 | 交接 F1 的 Δ |')
    a('|---|---|---|---|---|---|---|---|---|---|')
    for cond in conds(k):
        r = c.loc[(*k, cond)]
        a(f"| {NAME[cond]} | {r.n_edges:.1f} | {u(r.share_trans_del, 2)} | {u(r.gt_retention)} | {fw(r, 'add_minus_a01_nested', 'add_minus_a01_wzl')} | "
          f"{fw(r, 'gate_minus_a01_nested', 'gate_minus_a01_wzl')} | {fw(r, 'delta_nested', 'delta_wzl')} | {cat(r.read_delta)} | "
          f"{'—' if cond == 'base' else fw(r, 'did_nested', 'did_wzl')} | {fw(r, 'handoff_delta_nested', 'handoff_delta_wzl')} |")
    T[f'T_{k[0]}_{k[1]}'] = '\n'.join(out)
    out.clear()
    a('| 条件 | 加性相对未操纵 | 门控相对未操纵 | 加性的重选增益 | 门控的重选增益 | Δ（固定选点）及类别 | 移动量（固定选点） | 交接 F1 的 Δ（固定选点） |')
    a('|---|---|---|---|---|---|---|---|')
    for cond in conds(k)[1:]:
        r = c.loc[(*k, cond)]
        a(f"| {NAME[cond]} | {fw(r, 'add_drop_nested', 'add_drop_wzl')} | {fw(r, 'gate_drop_nested', 'gate_drop_wzl')} | {fw(r, 'add_reselect_gain', 'add_reselect_gain_wzl')} | "
          f"{fw(r, 'gate_reselect_gain', 'gate_reselect_gain_wzl')} | {fw(r, 'delta_fixed', 'delta_fixed_wzl')}；{cat(r.read_delta_fixed)} | {fw(r, 'did_fixed', 'did_fixed_wzl')} | {f(r.handoff_delta_fixed)} |")
    T[f'T2_{k[0]}_{k[1]}'] = '\n'.join(out)
out.clear()
core = lambda s: s.split('；')[0]  # noqa: E731
for k in CELLS:
    b = core(c.loc[(*k, 'base'), 'read_delta'])
    ch = {}
    for cond in conds(k)[1:]:
        r = c.loc[(*k, cond)]
        if core(r.read_delta) != b:
            ch.setdefault(CAT[core(r.read_delta)], []).append(f'{NAME[cond]}（{fw(r, "delta_nested", "delta_wzl")}）')
    fx = [f'{NAME[cond]}（重选：{cat(c.loc[(*k, cond), "read_delta"])}，{fw(c.loc[(*k, cond)], "delta_nested", "delta_wzl")}；固定：{cat(c.loc[(*k, cond), "read_delta_fixed"])}，'
          f'{fw(c.loc[(*k, cond)], "delta_fixed", "delta_fixed_wzl")}）' for cond in conds(k) if core(c.loc[(*k, cond), 'read_delta']) != core(c.loc[(*k, cond), 'read_delta_fixed'])]
    a(f'- **{k[0]} {k[1]}**（未操纵：{CAT[b]}）。重选版里类别与未操纵不同的条件：' + ('；'.join(f'变成“{n}”——' + '、'.join(v) for n, v in ch.items()) if ch else '没有') + '。'
      + ('重选版与固定选点版类别不同的条件：' + '；'.join(fx) + '。' if fx else '重选版与固定选点版的类别在全部条件上相同。'))
T['T_CHANGES'] = '\n'.join(out)

t = open(sys.argv[1], encoding='utf-8').read().replace('\r\n', '\n')
for k, v in T.items():
    assert t.count('{' + k + '}') == 1, k
    t = t.replace('{' + k + '}', v)


def sub(m):
    key, cond, col, mod = tuple(m.group(1).rsplit('_', 1)), m.group(2), m.group(3), m.group(4)
    v = c.loc[(*key, cond), col]
    return (w(v) if mod == 'w' else v) if isinstance(v, str) else u(v) if mod == 'u' else f(v)


t = re.sub(r'\{(cams1[16]_(?:full|plain))@([a-z_]+[0-9.]*)\.(\w+?)(?::(\w))?\}', sub, t)
assert '{' not in t, t[t.index('{') - 30:t.index('{') + 60]
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t)
print('ok', len(t))
