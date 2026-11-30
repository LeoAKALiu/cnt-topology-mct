"""Fills the tables, the per-item sentences and the placeholders of report section 20 from the full-precision tables of m4-linsens-v1.

    python reports/m4_linsens_sec20.py reports/m4_linsens_sec20_template.md <out.md>
Blocks: {S_2LIN} {T_2LIN_<camera set>_<setting>} {T_SLIN_<camera set>} {T_SELF_<camera set>_<setting>} {T_EDGES}; strings N_*.
Differences have 4 decimals with a sign (a non-zero value that rounds to 0 prints with more digits); a mean with the note never prints as 0.0100.
"""
import sys

import numpy as np
import pandas as pd
import yaml

V = 'm4-linsens-v1'
c = pd.read_csv(f'reports/m4_linsens_contrasts_{V}.csv', dtype={'value': str}).fillna({'value': ''})
grid = pd.read_csv(f'reports/m4_linsens_grid_{V}.csv', dtype={'value': str}).fillna({'value': ''})
TUNE = ['s10', 's11', 's13', 's16', 's18', 's20']
CELLS = [('cams11', 'full'), ('cams16', 'full'), ('cams11', 'plain'), ('cams16', 'plain')]
PN = {'frozen': '冻结值', 'dur_min_s': '时长下限 dur_min_s', 'disp_min': '位移下限 disp_min', 'pre_dist': '预匹配距离 pre_dist', 'kde_bw_s': 'KDE 带宽 kde_bw_s',
      'var_unit_s': 'Var 的单位 var_unit_s', 'n_min': '最少正转移数 n_min', 'rho': 'KDE 过滤 rho', 'eps': 'eps 的符号'}
ORDER = list(PN)
AN = {'all': 'Lin(all)', 'gt': 'Lin(gt)'}
ci = c.set_index(['camera_set', 'setting', 'row', 'adjacency', 'param', 'value', 'rule', 'contrast']).sort_index()
assert not ci.index.duplicated().any()


def f(v, d=4):
    y = round(float(v), 12)
    x = round(float(v), d)
    while y != 0 and x == 0:
        d += 1
        x = round(float(v), d)
    return ('+' if y > 0 else '−' if y < 0 else '') + f'{abs(x):.{d}f}'


def fm(v, m):
    d = 4
    if m:
        while round(abs(float(v)), d) >= 0.010:
            d += 1
    return f(v, d)


def w(s):
    return s.replace('/', ' / ')


def cls(r):
    return r['class'] + ('（小于 0.010）' if bool(r.below_margin) and r['class'] != '分不出' else '')


def full(r, s01=True):
    return f"{cls(r)}（{fm(r.diff_tune, bool(r.below_margin))}，{w(r.wzl)}" + (f"；s01 {f(r.diff_s01)}" if s01 else '') + '）'


def table(head, body):
    esc = lambda x: str(x).replace('|', '\\|')  # noqa: E731
    return '\n'.join(['| ' + ' | '.join(map(esc, head)) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(map(esc, b)) + ' |' for b in body])


def variants(cs, an):
    v = c[(c.camera_set == cs) & (c.adjacency == an)][['param', 'value']].drop_duplicates()
    v = v.assign(o=v.param.map(ORDER.index), x=pd.to_numeric(v.value, errors='coerce')).sort_values(['o', 'x'])
    return list(zip(v.param, v.value))


def vname(p, v):
    return PN[p] + ('' if p == 'frozen' else f" = {str(v).replace('-', '−')}")


T = {}
# ---- 2_lin tables (all variants, eps included and marked) and sentences
n_rendered = 0
for cs, sn in CELLS:
    vs_all, vs_gt = variants(cs, 'all'), variants(cs, 'gt')
    keys = sorted(set(vs_all) | set(vs_gt), key=lambda k: (ORDER.index(k[0]), float(k[1]) if k[1] else -1))
    body = []
    for p, v in keys:
        cells = []
        for an in ('all', 'gt'):
            for rule in ('F', 'R1'):
                k = (cs, sn, f'lin_{an}_bonus', an, p, v, rule, f'2_lin_{an}')
                cells.append(full(ci.loc[k]) if k in ci.index else '（该邻接下是冻结值）')
                n_rendered += k in ci.index
        body.append([vname(p, v) + ('（不进加性行）' if p == 'eps' else '')] + cells)
    assert len(body) == len(keys)
    T[f'T_2LIN_{cs}_{sn}'] = table(['变体', '本文 − Lin(all) + 加性：F', 'R1', '本文 − Lin(gt) + 加性：F', 'R1'], body)
assert n_rendered == int(c.contrast.str.startswith('2_lin').sum()), n_rendered

s, summary = [], {}
for cs, sn in CELLS:
    for an in ('all', 'gt'):
        parts, cnt = [], {}
        for rule in ('F', 'R1'):
            g = c[(c.camera_set == cs) & (c.setting == sn) & (c.adjacency == an) & (c.rule == rule) & (c.contrast == f'2_lin_{an}')]
            b = g[g.param == 'frozen'].iloc[0]
            v = g[(g.param != 'frozen') & (g.param != 'eps')]
            ch = v[v['class'] != b['class']]
            cnt[rule] = (len(v) - len(ch), len(v), b['class'], [(r.param, r.value, r['class']) for _, r in ch.iterrows()])
            changed = '；'.join(f"{vname(r.param, r.value)}：{full(r, False)}" for _, r in ch.iterrows()) or '无'
            parts.append(f"{rule} 下冻结值是{full(b, False)}，{len(v)} 个变体里类别相同的 {len(v) - len(ch)} 个，类别变了的：{changed}")
        summary[cs, sn, an] = cnt
        s.append(f"- tune 上（事后），GT tracklet 前端上，{cs} {sn}，本文 − {AN[an]} + 加性：" + '。'.join(parts) + '。')
T['S_2LIN'] = '\n'.join(s)
assert 's01' not in T['S_2LIN']   # s01 only in the tables (spec)
# the summary of the template is written by hand from these; asserted here
for sn in ('full', 'plain'):
    for an in ('all', 'gt'):
        for rule in ('F', 'R1'):
            same, n, k, ch = summary['cams16', sn, an][rule]
            assert k == '大于' and same == n == 16 and not ch, ('cams16', sn, an, rule)
            assert summary['cams11', sn, an][rule][2] == '分不出', ('cams11', sn, an, rule)
T['N_VAR'] = '16'
T['N_CAMS11'] = '、'.join(f"{sn} {AN[an]} {summary['cams11', sn, an]['F'][0]} / 16" for sn in ('full', 'plain') for an in ('all', 'gt'))
assert all(summary['cams11', sn, an]['F'][:3] == summary['cams11', sn, an]['R1'][:3] for sn in ('full', 'plain') for an in ('all', 'gt'))

# ---- s_lin tables (plain); variants inside the original Lin tune grid are marked, and their F tune mean cannot fall below frozen
M4 = yaml.safe_load(open('configs/m4.yaml', encoding='utf-8'))
P5 = ['dur_min_s', 'disp_min', 'pre_dist', 'kde_bw_s', 'var_unit_s']
TG = pd.concat([pd.read_csv('reports/m4_tune_lin_grid.csv'), pd.read_csv('reports/m4_tune_lin_edge.csv')])


def in_grid(cs, an, p, v):
    if p not in P5:
        return False
    cfg = {**M4['lin'][cs][an], p: float(v)}
    y = TG[(TG.camera_set == cs) & (TG.adjacency == an)]
    for k in P5:
        y = y[np.isclose(y[k], cfg[k])]
    return bool(len(y))


for cs in ('cams11', 'cams16'):
    for an in ('all', 'gt'):
        fr = ci.loc[(cs, 'plain', f'lin_{an}', an, 'frozen', '', 'F', f's_lin_{an}')].diff_tune
        for p, v in variants(cs, an):
            if in_grid(cs, an, p, v):
                assert ci.loc[(cs, 'plain', f'lin_{an}', an, p, v, 'F', f's_lin_{an}')].diff_tune >= fr - 1e-12, (cs, an, p, v)
n_marked = 0
for cs in ('cams11', 'cams16'):
    body = []
    keys = sorted(set(variants(cs, 'all')) | set(variants(cs, 'gt')), key=lambda k: (ORDER.index(k[0]), float(k[1]) if k[1] else -1))
    for p, v in keys:
        cells = []
        for an in ('all', 'gt'):
            for rule in ('F', 'R1'):
                k = (cs, 'plain', f'lin_{an}', an, p, v, rule, f's_lin_{an}')
                cells.append(full(ci.loc[k]) if k in ci.index else '（该邻接下是冻结值）')
        ins = [AN[an] for an in ('all', 'gt') if (p, v) in variants(cs, an) and in_grid(cs, an, p, v)]   # variants only, never a frozen cell
        n_marked += len(ins)
        mark = '（原网格内：' + '、'.join(ins) + '）' if ins else ''
        body.append([vname(p, v) + mark] + cells)
    T[f'T_SLIN_{cs}'] = table(['变体', '本文 − Lin(all) 自己的打分：F', 'R1', '本文 − Lin(gt) 自己的打分：F', 'R1'], body)

assert n_marked == 18, n_marked
assert all(len(T[f'T_SLIN_{cs}'].split(chr(10))) - 2 == {'cams11': 19, 'cams16': 20}[cs] for cs in ('cams11', 'cams16'))   # check 1b: 22 in-grid groups, 4 of them the frozen configurations
r11, r16 = (len(set(variants(cs, 'all')) | set(variants(cs, 'gt'))) for cs in ('cams11', 'cams16'))
T['N_ROWS'] = (f'本文 − Lin 的表（首行是冻结值）cams11 {r11} 行、cams16 {r16} 行；Lin 各行自身的表不列冻结值，cams11 {r11 - 1} 行、cams16 {r16 - 1} 行')

# ---- Lin rows themselves: variant - frozen (F), additive and own scoring
for cs, sn in CELLS:
    rows = ['lin_all_bonus', 'lin_gt_bonus'] + (['lin_all', 'lin_gt'] if sn == 'plain' else [])
    keys = sorted(set(variants(cs, 'all')) | set(variants(cs, 'gt')), key=lambda k: (ORDER.index(k[0]), float(k[1]) if k[1] else -1))
    body = []
    for p, v in keys:
        if p == 'frozen':
            continue
        cells = []
        for row in rows:
            an = row.split('_')[1]
            x = c[(c.camera_set == cs) & (c.setting == sn) & (c.row == row) & (c.param == p) & (c.value == v) & (c.rule == 'F') & (c.contrast == 'self')]
            if len(x):
                assert x.handoff_diff_tune.notna().all()
                cells.append(full(x.iloc[0]) + f'；交接 F1 {f(x.iloc[0].handoff_diff_tune)}')
            else:
                assert (p, v) not in variants(cs, an)   # really the frozen value of this adjacency, not a dropped row
                cells.append('（该邻接下是冻结值）')
        body.append([vname(p, v)] + cells)
    assert len(body) == {'cams11': r11, 'cams16': r16}[cs] - 1, (cs, sn, len(body))
    head = {'lin_all_bonus': 'Lin(all) + 加性', 'lin_gt_bonus': 'Lin(gt) + 加性', 'lin_all': 'Lin(all) 自己的打分', 'lin_gt': 'Lin(gt) 自己的打分'}
    T[f'T_SELF_{cs}_{sn}'] = table(['变体（F；变体 − 冻结值）'] + [head[r] + '（IDF1；交接 F1）' for r in rows], body)

# ---- the values: frozen per (camera set, adjacency) from configs/m4.yaml, and the values tried (asserted against the variants)
TRIED = {'dur_min_s': [0.0, 5.0, 10.0], 'disp_min': [0.0, 0.1, 0.2], 'pre_dist': [0.05, 0.1, 0.2, 0.3], 'kde_bw_s': [1.0, 5.0, 10.0, 20.0, 40.0],
         'var_unit_s': [1.0, 60.0], 'n_min': [2, 3, 5], 'rho': [0.0, 0.001, 0.023], 'eps': [0.5, -0.5]}
REG = {'dur_min_s': 'L03', 'disp_min': 'L03', 'pre_dist': 'L04', 'kde_bw_s': 'L07', 'var_unit_s': 'L05', 'n_min': 'L06', 'rho': 'L08', 'eps': 'L10'}
body = []
for p, vals in TRIED.items():
    fz = []
    for cs in ('cams11', 'cams16'):
        for an in ('all', 'gt'):
            fv = {**M4['lin_fixed'], **M4['lin'][cs][an]}[p]
            got = sorted(float(v) for q, v in variants(cs, an) if q == p)
            assert got == sorted(x for x in vals if not np.isclose(x, fv)), (cs, an, p, got)
            fz.append(f'{fv:+g}' if p == 'eps' else f'{fv:g}')
    body.append([PN[p], REG[p], ' / '.join(fz), '、'.join(f'{x:+g}' if p == 'eps' else f'{x:g}' for x in vals).replace('-', '−')])
T['T_VALUES'] = table(['值', '登记', '冻结值（cams11 all / gt；cams16 all / gt）', '试过的值'], body)

# ---- edges (zone pairs) per variant, tune mean
e = grid[grid.scene.isin(TUNE)].groupby(['camera_set', 'adjacency', 'param', 'value']).n_edges.mean()
body = []
for cs in ('cams11', 'cams16'):
    for an in ('all', 'gt'):
        for p, v in variants(cs, an):
            body.append([cs, AN[an], vname(p, v), f'{e[(cs, an, p, v)]:.1f}'])
T['T_EDGES'] = table(['相机集', '邻接', '变体', '区域对数（tune 均值）'], body)

t = open(sys.argv[1], encoding='utf-8').read().replace('\r\n', '\n')
for k, v in T.items():
    assert (t.count('{' + k + '}') >= 1 if k.startswith('N_') else t.count('{' + k + '}') == 1), k
    t = t.replace('{' + k + '}', v)
assert '{' not in t, t[t.index('{') - 30:t.index('{') + 60]
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t)
print('ok', len(t))
