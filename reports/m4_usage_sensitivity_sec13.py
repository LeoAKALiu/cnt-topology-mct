"""Builds section 13 of the M4 report from the full-precision outputs (no hand-typed numbers in tables or ranges)."""
import ast, sys

import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
s = pd.read_csv('reports/m4_usage_sensitivity_20261116.csv')
q = pd.read_csv('reports/m4_same_threshold_20261116.csv')
c = pd.read_csv('reports/m4_controls_grid_m4-v4.csv')
I = s[s.metric == 'idf1'].set_index(['camera_set', 'setting', 'topology', 'usage'])
H = s[s.metric == 'handoff_f1'].set_index(['camera_set', 'setting', 'topology', 'usage'])
CELLS = [('cams11', 'full'), ('cams11', 'plain'), ('cams16', 'full'), ('cams16', 'plain')]
TOP = {'em': '本文', 'oracle': 'oracle'}
USE = {'add': '加性', 'gate': '门控'}


def f(v, d=3):
    x = round(float(v), d)
    return ('+' if x > 0 else '−' if x < 0 else '') + f'{abs(x):.{d}f}'


def fp(v, n):
    return f'{f(v)}（{int(n)}/6）'


def pt(v):
    a, b = ast.literal_eval(v) if isinstance(v, str) else v
    return f'{a:g}，{b:.2f}'


def rng(vals, d=3):
    return f'{f(min(vals), d)} 至 {f(max(vals), d)}'


out = []
w = out.append
# ---- table A
w('| 拓扑 | 格子 | 用法 | 冻结选点（λ 或 α，阈值） | 选点处 D | 阈值低一步 | 阈值高一步 | N1 最小 D（所在点） | 选点 − N1 | 阈值取 0 |')
w('|---|---|---|---|---|---|---|---|---|---|')
for top in TOP:
    for cs, sn in CELLS:
        for u in USE:
            r = I.loc[(cs, sn, top, u)]
            w(f"| {TOP[top]} | {cs} {sn} | {USE[u]} | {r.pick_h:g}，{r.pick_ms:.2f} | {fp(r.D_pick, r.pos_pick)} | {fp(r.ms_down, r.ms_down_pos)} | "
              f"{fp(r.ms_up, r.ms_up_pos)} | {fp(r.N1_min, r.N1_pos)}（{pt(r.N1_argmin)}） | {abs(round(r.drop_N1, 3)):.3f} | {fp(r.ms0, r.ms0_pos)} |")
A = '\n'.join(out); out.clear()
# ---- table B
w('| 拓扑 | 格子 | 用法 | W 占比 | B 占比 | O 占比（规格外） | T | S |')
w('|---|---|---|---|---|---|---|---|')
for top in TOP:
    for cs, sn in CELLS:
        for u in USE:
            r = I.loc[(cs, sn, top, u)]
            own = (round(r.pick_h, 4), round(r.pick_ms, 4))
            T = '同选点' if ast.literal_eval(r.T_point) == own else fp(r['T'], r.T_pos)
            S = '同选点' if ast.literal_eval(r.S_point) == own else fp(r['S'], r.S_pos)
            w(f"| {TOP[top]} | {cs} {sn} | {USE[u]} | {r.W_share_gt_margin:.2f} | {r.B_share_gt_margin:.2f} | {r.O_share_gt_margin:.2f} | {T} | {S} |")
Bt = '\n'.join(out); out.clear()


def reading(share):
    lab = {}
    for top in TOP:
        for cs, sn in CELLS:
            a, b = I.loc[(cs, sn, top, 'add')], I.loc[(cs, sn, top, 'gate')]
            k = [a.N1_min - b.N1_min, a[share] - b[share], a['T'] - b['T']]
            lab[(top, cs, sn)] = (k, '加性先验较不敏感' if k[0] > .01 and k[1] > 0 and k[2] > .01 else
                                  '门控较不敏感' if k[0] < -.01 and k[1] < 0 and k[2] < -.01 else '没有清楚的差别')
    return lab


rb, ro, rw = reading('B_share_gt_margin'), reading('O_share_gt_margin'), reading('W_share_gt_margin')
w('| 拓扑 | 格子 | N1 最小 D：加性 − 门控 | B 占比：加性 − 门控 | T：加性 − 门控 | 判读（按规格，用 B） | 把 B 换成 O / W（规格外） |')
w('|---|---|---|---|---|---|---|')
for k, (v, lab) in rb.items():
    alt = '不变' if ro[k][1] == lab and rw[k][1] == lab else f'{ro[k][1]} / {rw[k][1]}'
    w(f'| {TOP[k[0]]} | {k[1]} {k[2]} | {f(v[0])} | {f(v[1], 2)} | {f(v[2])} | {lab} | {alt} |')
Rt = '\n'.join(out); out.clear()
n_add = sum(v[1] == '加性先验较不敏感' for v in rb.values()); n_gate = sum(v[1] == '门控较不敏感' for v in rb.values())
assert (n_add, n_gate) == (2, 0)
changed = [k for k in rb if ro[k][1] != rb[k][1] or rw[k][1] != rb[k][1]]
assert changed == [('oracle', 'cams11', 'full')] and ro[changed[0]][1] == rw[changed[0]][1] == '门控较不敏感'

# ---- A01's own threshold sensitivity
a = c[c.topology == 'none'].set_index(['camera_set', 'setting', 'min_score', 'scene']).idf1
frozen = {'full': 0.85, 'plain': 0.8}
w('| 格子 | A01 冻结阈值 | 阈值低一步 | 阈值高一步 |')
w('|---|---|---|---|')
a01 = {}
for cs, sn in CELLS:
    m0 = frozen[sn]
    d = {m: (a[(cs, sn, m)] - a[(cs, sn, m0)]) for m in (round(m0 - .05, 2), round(m0 + .05, 2))}
    a01[(cs, sn)] = [float(x.mean()) for x in d.values()]
    w(f'| {cs} {sn} | {m0:.2f} | ' + ' | '.join(fp(x.mean(), (x > 0).sum()) for x in d.values()) + ' |')
A01t = '\n'.join(out); out.clear()

# ---- narrative numbers, analysis 1
em = lambda u, col: [I.loc[(cs, sn, 'em', u), col] for cs, sn in CELLS]  # noqa: E731
orc = lambda u, col: [I.loc[(cs, sn, 'oracle', u), col] for cs, sn in CELLS]  # noqa: E731
n1_lower_add_em = sum(x < y for x, y in zip(em('add', 'N1_min'), em('gate', 'N1_min')))
n1_gate_higher = n1_lower_add_em + sum(x < y for x, y in zip(orc('add', 'N1_min'), orc('gate', 'N1_min')))
drop_more = sum(x > y for x, y in zip(em('add', 'drop_N1') + orc('add', 'drop_N1'), em('gate', 'drop_N1') + orc('gate', 'drop_N1')))
assert (n1_lower_add_em, n1_gate_higher, drop_more) == (3, 6, 8)
assert all(x < 0 for x in em('add', 'N1_min') + em('gate', 'N1_min'))
h_pick = sum(H.loc[(cs, sn, t_, 'gate'), 'D_pick'] > H.loc[(cs, sn, t_, 'add'), 'D_pick'] for t_ in TOP for cs, sn in CELLS)
h_n1 = sum(H.loc[(cs, sn, t_, 'gate'), 'N1_min'] > H.loc[(cs, sn, t_, 'add'), 'N1_min'] for t_ in TOP for cs, sn in CELLS)
assert (h_pick, h_n1) == (8, 8)
thesis = lambda top: ' / '.join(fp(I.loc[(cs, sn, top, 'gate'), 'thesis'], I.loc[(cs, sn, top, 'gate'), 'thesis_pos']) for cs, sn in CELLS)  # noqa: E731

# ---- analysis 2
Q = q[q.metric == 'idf1'].set_index(['camera_set', 'setting', 'comparison', 'threshold'])
QH = q[q.metric == 'handoff_f1'].set_index(['camera_set', 'setting', 'comparison', 'threshold'])
NAME = {'ours-a01': '本文 − A01', 'ours-cho_bonus': '本文 − Cho + 加性', 'ours-chow_bonus': '本文 − Cho 宽分箱 + 加性',
        'ours-lin_all_bonus': '本文 − Lin all + 加性', 'ours-lin_gt_bonus': '本文 − Lin gt + 加性'}
OPP = list(NAME)[1:]
TH = ['0.75', '0.8', '0.85', '0.9', '0.95']
g = lambda cs, sn, n, th, T_=Q: (T_.loc[(cs, sn, n, th), 'diff'], T_.loc[(cs, sn, n, th), 'scenes_pos'])  # noqa: E731
w('| 格子 | 比较 | 各用各的冻结阈值 | 0.75 | 0.80 | 0.85 | 0.90 | 0.95 |')
w('|---|---|---|---|---|---|---|---|')
for cs, sn in CELLS:
    for n in NAME:
        fr = Q.loc[(cs, sn, n, 'frozen')]
        w(f'| {cs} {sn} | {NAME[n]}（{fr.ms_a:.2f} / {fr.ms_b:.2f}） | {fp(*g(cs, sn, n, "frozen"))} | ' + ' | '.join(fp(*g(cs, sn, n, th)) for th in TH) + ' |')
T2 = '\n'.join(out); out.clear()
same = {(cs, sn, n): all((g(cs, sn, n, th)[0] > 0) == (g(cs, sn, n, 'frozen')[0] > 0) for th in TH) for cs, sn in CELLS for n in NAME}
flips = {k: [th for th in TH if (g(*k, th)[0] > 0) != (g(*k, 'frozen')[0] > 0)] for k in same if not same[k]}
c16 = lambda sn, names: [g('cams16', sn, n, th)[0] for n in names for th in TH]  # noqa: E731
three = ['ours-a01', 'ours-cho_bonus', 'ours-lin_all_bonus', 'ours-lin_gt_bonus']
assert all(same[('cams16', sn, n)] for sn in ('full', 'plain') for n in three) and same[('cams11', 'full', 'ours-a01')]
assert flips[('cams16', 'full', 'ours-chow_bonus')] == ['0.8'] and flips[('cams16', 'plain', 'ours-chow_bonus')] == ['0.95']
h_a01 = all(QH.loc[(cs, sn, 'ours-a01', th), 'scenes_pos'] == 6 for cs, sn in CELLS for th in TH)
h_lin = all(QH.loc[(cs, sn, n, th), 'diff'] > 0 for cs, sn in CELLS for th in TH for n in ('ours-lin_all_bonus', 'ours-lin_gt_bonus'))
assert h_a01 and h_lin
fl = lambda k: '、'.join(f'{float(th):.2f}（{fp(*g(*k, th))}）' for th in flips[k])  # noqa: E731

P = dict(A=A, Bt=Bt, Rt=Rt, A01t=A01t, T2=T2,
         em_add_n1=rng(em('add', 'N1_min')), em_gate_n1=rng(em('gate', 'N1_min')),
         drop_add=rng(em('add', 'drop_N1') + orc('add', 'drop_N1')).replace('+', ''), drop_gate=rng(em('gate', 'drop_N1') + orc('gate', 'drop_N1')).replace('+', ''),
         ms0_gate_em=rng(em('gate', 'drop_ms0')).replace('+', ''), ms0_gate_or=rng(orc('gate', 'drop_ms0')).replace('+', ''),
         ms0_add=rng(em('add', 'drop_ms0') + orc('add', 'drop_ms0')).replace('+', ''),
         ms0_gate_vs_a01=' / '.join(fp(I.loc[(cs, sn, 'em', 'gate'), 'ms0'], I.loc[(cs, sn, 'em', 'gate'), 'ms0_pos']) for cs, sn in CELLS),
         a01_rng=rng([x for v in a01.values() for x in v]),
         thesis_em=thesis('em'), thesis_or=thesis('oracle'),
         T_c11=fp(I.loc[('cams11', 'full', 'em', 'add'), 'T'], I.loc[('cams11', 'full', 'em', 'add'), 'T_pos']),
         T_c16=fp(I.loc[('cams16', 'full', 'em', 'add'), 'T'], I.loc[('cams16', 'full', 'em', 'add'), 'T_pos']),
         S_c11p=fp(I.loc[('cams11', 'plain', 'em', 'add'), 'S'], I.loc[('cams11', 'plain', 'em', 'add'), 'S_pos']),
         h_c16=f"{f(H.loc[('cams16', 'full', 'em', 'add'), 'ms_down'])} 对 {f(H.loc[('cams16', 'full', 'em', 'gate'), 'ms_up'])}",
         c16f=rng(c16('full', three)), c16p=rng(c16('plain', three)),
         chow_f=fl(('cams16', 'full', 'ours-chow_bonus')), chow_p=fl(('cams16', 'plain', 'ours-chow_bonus')),
         c11f_a01=rng([g('cams11', 'full', 'ours-a01', th)[0] for th in TH]),
         c11p_a01=fl(('cams11', 'plain', 'ours-a01')),
         c11f_opp=rng([g('cams11', 'full', n, '0.85')[0] for n in OPP]), c11p_opp=rng([g('cams11', 'plain', n, '0.8')[0] for n in OPP]),
         c11f_own=rng([g('cams11', 'full', n, '0.9')[0] for n in OPP]), c11p_own=rng([g('cams11', 'plain', n, '0.85')[0] for n in OPP]),
         linall=fp(*g('cams11', 'full', 'ours-lin_all_bonus', '0.85')),
         c11_flips='；'.join(f'{k[1]} {NAME[k[2]]}：{fl(k)}' for k in flips if k[0] == 'cams11' and k[2] in OPP),
         gate_ex=f"{f(Q.loc[('cams11', 'full', 'ours-gate', '0.75'), 'diff'])}，在 0.90 是 {f(Q.loc[('cams11', 'full', 'ours-gate', '0.9'), 'diff'])}")
tpl = open(sys.argv[1], encoding='utf-8').read().replace('\r\n', '\n')
missing = [k for k in P if '{' + k + '}' not in tpl]
assert not missing, missing
for k, v in P.items():
    tpl = tpl.replace('{' + k + '}', v)
assert '{' not in tpl, tpl[tpl.index('{') - 40:tpl.index('{') + 40]
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(tpl)
print('ok', len(tpl))
