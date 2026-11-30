"""Fills the tables and the placeholders of report section 14 from the full-precision outputs of m4-sym-v1.

    python reports/m4_sym_select_sec14.py reports/m4_sym_select_sec14_template.md <out.md>
Placeholders: {T1} {T2} {T3} {T4} (tables), {<camera set>_<setting>.<column>} (signed, 3 decimals; strings as they are),
{<camera set>_<setting>.<column>:u} (unsigned, 4 decimals), {<camera set>_<setting>.pick:<quantity>} (a pick in words),
{F.<camera set>_<setting>.<diff|dsym>.<scene|min|max>} (per-fold nested values), {X.evals} {X.checks} (run log).
Beyond the cells csv it computes: edges of the standard picks (grid), per-fold differences (folds csv), the fold signs and the
standard value of the alpha-fixed bracket (the functions of reports/m4_sym_select_analysis.py on the grid).
"""
import ast, importlib.util, math, re, sys

import pandas as pd

c = pd.read_csv('reports/m4_sym_select_cells_m4-sym-v1.csv').set_index(['camera_set', 'setting'])
CELLS = [('cams11', 'full'), ('cams11', 'plain'), ('cams16', 'full'), ('cams16', 'plain')]
spec = importlib.util.spec_from_file_location('an', 'reports/m4_sym_select_analysis.py')
an = importlib.util.module_from_spec(spec)
spec.loader.exec_module(an)
g = an.prepare(pd.read_csv('reports/m4_sym_select_grid_m4-sym-v1.csv', low_memory=False))
fo = pd.read_csv('reports/m4_sym_select_folds_m4-sym-v1.csv')
fo['diff'] = fo['gate_Vgate:idf1_nested'] - fo['gate_Vadd:idf1_nested']
fo['dsym'] = fo['add_Vadd:idf1_nested'] - fo['gate_Vgate:idf1_nested']
fo = fo.set_index(['camera_set', 'setting', 'scene'])
topo_of = lambda s: s.split(' | ')[0].split('=', 1)[1]  # noqa: E731
for k in CELLS:   # edges of the standard picks; the alpha-fixed bracket per fold
    x = g[(g.camera_set == k[0]) & (g.setting == k[1])]
    for q in ['add_Vadd', 'gate_Vgate']:
        e = x[x.topo == topo_of(c.loc[k, q + '_pick'])].drop_duplicates('scene')
        assert len(e) == 6
        c.loc[k, q + '_edges'] = e.n_edges.mean()
    cell = an.Cell(x[x.usage == 'add'], x[x.usage == 'gate'], k[1], topo_of(c.loc[k, 'add_Vadd_pick']))
    res, _, _ = cell.run({'full': 0.9, 'plain': 0.95}[k[1]])
    assert abs(res['gate_Vgate'][1].mean() - c.loc[k, 'gate_Vgate_alpha_fixed_nested']) < 1e-12
    d = fo.loc[k]['add_Vadd:idf1_nested'] - res['gate_Vgate'][1]
    assert abs(d.mean() - c.loc[k, 'd_sym_alpha_fixed_nested']) < 1e-12
    c.loc[k, 'alpha_fixed_wzl'] = ' / '.join(map(str, an.wzl(d)))
    c.loc[k, 'd_sym_alpha_fixed_std'] = c.loc[k, 'add_Vadd_std'] - c.loc[k, 'gate_Vgate_alpha_fixed_std']
n_eval = [int(v) for v in re.findall(r"'n_eval': (\d+)", open('reports/m4_sym_select_m4-sym-v1.log', encoding='utf-8').read())]
assert len(n_eval) == 12
X = {'evals': sum(n_eval), 'checks': sum(math.ceil(v / 500) for v in n_eval)}
EDGE = {'n_iter': '迭代 = 2', 'lam': 'E 步 λ 在网格端点', 's0': 's0 在网格端点', 'signed_share': 'signed_share = 0.25', 'min_trans_signed': 'min_trans_signed = 10'}
Q = [('add_Vadd', '加性(V_加)'), ('gate_Vadd', '门控(V_加)'), ('gate_Vgate', '门控(V_门)'), ('add_Vgate', '加性(V_门)')]


def f(v, d=3):
    x = round(float(v), d)
    return ('+' if x > 0 else '−' if x < 0 else '') + f'{abs(x):.{d}f}'


def u(v, d=4):
    return f'{float(v):.{d}f}'


def wzl(s):
    return s.replace('/', ' / ')


def pick(s):
    """'topo=(...) | lam=0.2 | min_score=0.9' -> words."""
    p = dict(x.split('=', 1) for x in s.split(' | '))
    sn, s0, o, it, lam = ast.literal_eval(p['topo'])
    w = [f's0 {s0:g}'] + ([f"e0_overlap {'是' if o[0] else '否'}", f'signed_share {o[1]:g}', f'min_trans_signed {int(o[2])}'] if o else []) + \
        [f'迭代 {it}' + (f'（E 步 λ {lam:g}）' if it else '')]
    w += [f"λ {float(p['lam']):g}"] if 'lam' in p else [f"α {float(p['alpha']):g}"]
    return '，'.join(w + [f"阈值 {float(p['min_score']):.2f}"])


out = []
w = out.append
w('| 格子 | ' + ' | '.join(n for _, n in Q) + ' |')
w('|---|' + '---|' * len(Q))
for k in CELLS:
    w(f'| {k[0]} {k[1]} | ' + ' | '.join(f"{u(c.loc[k, q + '_std'])} / {u(c.loc[k, q + '_nested'])}" for q, _ in Q) + ' |')
T1 = '\n'.join(out); out.clear()
D = [('d_orig', 'Δ_原'), ('d_sym', 'Δ_对称'), ('diff', '差')]
w('| 格子 | ' + ' | '.join(f'{n}：标准 / 嵌套（正 / 零 / 负）' for _, n in D) + ' |')
w('|---|' + '---|' * len(D))
for k in CELLS:
    w(f'| {k[0]} {k[1]} | ' + ' | '.join(f"{f(c.loc[k, q + '_std'])} / {f(c.loc[k, q + '_nested'])}（{wzl(c.loc[k, q + '_nested_wzl'])}）" for q, _ in D) + ' |')
w('')
w('| 格子 | Δ_原 的判读 | Δ_对称 的判读 | “差”的判读 |')
w('|---|---|---|---|')
for k in CELLS:
    w(f"| {k[0]} {k[1]} | {c.loc[k, 'read_d_orig']} | {c.loc[k, 'read_d_sym']} | {c.loc[k, 'read_diff']} |")
T2 = '\n'.join(out); out.clear()
w('| 格子 | V_加（加性选出的配方与取值） | 门控在 V_加 上的取值 | V_门（门控选出的配方与取值） | 同一个拓扑 | 每场景平均边数：V_加 / V_门 | V_门 落在的网格边界 |')
w('|---|---|---|---|---|---|---|')
for k in CELLS:
    e = c.loc[k, 'Vgate_edge_axes']
    w(f"| {k[0]} {k[1]} | {pick(c.loc[k, 'add_Vadd_pick'])} | {'，'.join(pick(c.loc[k, 'gate_Vadd_pick']).split('，')[-2:])} | "
      f"{pick(c.loc[k, 'gate_Vgate_pick'])} | {'是' if c.loc[k, 'Vgate_same_as_Vadd'] else '否'} | {c.loc[k, 'add_Vadd_edges']:.1f} / {c.loc[k, 'gate_Vgate_edges']:.1f} | "
      f"{'；'.join(EDGE[a] for a in e.split()) if isinstance(e, str) and e else '—'} |")
T3 = '\n'.join(out); out.clear()
w('| 量 | ' + ' | '.join(f'{a} {b}' for a, b in CELLS) + ' |')
w('|---|' + '---|' * 4)
rows = [(f'选参乐观量（标准 − 嵌套）：{n}', q + '_optimism', f) for q, n in Q] + \
       [('门控(V_门) − A01：标准', 'gate_Vgate_minus_a01_std', f), ('门控(V_门) − A01：嵌套', 'gate_Vgate_minus_a01_nested', f),
        ('门控(V_加) − A01：标准', 'gate_Vadd_minus_a01_std', f), ('门控(V_加) − A01：嵌套', 'gate_Vadd_minus_a01_nested', f),
        ('规模对照（α 固定）：门控(V_门) 标准', 'gate_Vgate_alpha_fixed_std', u), ('规模对照（α 固定）：门控(V_门) 嵌套', 'gate_Vgate_alpha_fixed_nested', u),
        ('规模对照（α 固定）：Δ_对称 标准', 'd_sym_alpha_fixed_std', f), ('规模对照（α 固定）：Δ_对称 嵌套', 'd_sym_alpha_fixed_nested', f),
        ('规模对照（α 固定）：Δ_对称 嵌套的 正 / 零 / 负', 'alpha_fixed_wzl', str), ('加性(V_门) − 门控(V_门)：嵌套（下界，不下判读）', 'd_on_Vgate_nested', f),
        ('加性(V_加，嵌套) − 门控(冻结配方，嵌套)', 'd_orig_frozen_nested', f)] + \
       [(f'交接 F1（标准选点）：{n}', q + '_handoff_std', lambda v: u(v, 3)) for q, n in Q] + \
       [('配方数 / 不同的边集数', None, None), ('6 折里门控选中的不同配方数', 'n_fold_topos_gate', int), ('6 折里加性选中的不同配方数', 'n_fold_topos_add', int),
        ('门控与加性选中同一配方的折数', 'folds_gate_topo_eq_add_topo', int), ('加性选中冻结配方的折数', 'folds_add_topo_frozen', int)]
for name, col, fmt in rows:
    w(f'| {name} | ' + ' | '.join(f"{int(c.loc[k, 'n_topologies'])} / {int(c.loc[k, 'n_distinct_edge_sets'])}" if col is None else str(fmt(c.loc[k, col])) for k in CELLS) + ' |')
T4 = '\n'.join(out); out.clear()

t = open(sys.argv[1], encoding='utf-8').read().replace('\r\n', '\n')
for k, v in dict(T1=T1, T2=T2, T3=T3, T4=T4).items():
    assert t.count('{' + k + '}') == 1, k
    t = t.replace('{' + k + '}', v)


def subf(m):
    key, col, sc = tuple(m.group(1).rsplit('_', 1)), m.group(2), m.group(3)
    v = fo.loc[key][col]
    return f(v.min() if sc == 'min' else v.max() if sc == 'max' else v[sc])


t = re.sub(r'\{F\.(cams1[16]_(?:full|plain))\.(diff|dsym)\.(s\d\d|min|max)\}', subf, t)
t = re.sub(r'\{X\.(\w+)\}', lambda m: str(X[m.group(1)]), t)


def sub(m):
    key, col, mod = tuple(m.group(1).rsplit('_', 1)), m.group(2), m.group(3)
    if col == 'pick':
        return pick(c.loc[key, mod + '_pick'])
    v = c.loc[key, col]
    return v if isinstance(v, str) else u(v) if mod == 'u' else str(int(v)) if mod == 'i' else f(v)


t = re.sub(r'\{(cams1[16]_(?:full|plain))\.(\w+?)(?::(\w+))?\}', sub, t)
assert '{' not in t, t[t.index('{') - 30:t.index('{') + 60]
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t)
print('ok', len(t))
