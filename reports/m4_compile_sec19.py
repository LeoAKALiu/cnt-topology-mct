"""Fills the tables, the per-item sentences and the placeholders of report section 19 from the full-precision tables of m4-compile-v1.

    python reports/m4_compile_sec19.py reports/m4_compile_sec19_template.md <out.md>
Blocks: {S_C1} {S_C2} {S_C2B} {S_C3} {T_SCENE_idf1} {T_SCENE_handoff_f1} {T_HIST_<metric>_<camera set>_<setting>} {CONFOUND}; strings N_*.
Numbers have 4 decimals with a sign; counts are integers. Every table renders all csv rows (row counts asserted); history rows follow
the spec order as typed in ORDER (not asserted); scene rows follow the verdict-csv order (asserted).
"""
import sys

import pandas as pd

V = 'm4-compile-v1'
a = pd.read_csv(f'reports/m4_compile_hist_{V}.csv')
s = pd.read_csv(f'reports/m4_compile_scene_{V}.csv')
TEST = ['s14', 's17', 's19']
CELLS = [('cams11', 'full'), ('cams16', 'full'), ('cams11', 'plain'), ('cams16', 'plain')]   # as in sections 15 - 18
RN = {'a01': 'A01', 'em': '本文', 'em_gatea': '调参门控', 'em_gate': '未调门控（α = 0.6）', 'oracle_bonus': 'oracle 加性', 'oracle_gatea': 'oracle 调参门控',
      'oracle_gate': 'oracle 未调门控（α = 0.6）', 'cho_bonus': 'Cho + 加性', 'chow_bonus': 'Cho 宽 + 加性', 'lin_all_bonus': 'Lin(all) + 加性',
      'lin_gt_bonus': 'Lin(gt) + 加性', 'a00': 'a00', 'cho': 'Cho 自己的打分', 'chow': 'Cho 宽 自己的打分', 'lin_all': 'Lin(all) 自己的打分', 'lin_gt': 'Lin(gt) 自己的打分'}
ORDER = [('em', 'a01'), ('cho_bonus', 'a01'), ('chow_bonus', 'a01'), ('lin_all_bonus', 'a01'), ('lin_gt_bonus', 'a01'), ('oracle_bonus', 'a01'),
         ('em_gatea', 'a01'), ('em_gate', 'a01'), ('oracle_gatea', 'a01'), ('oracle_gate', 'a01'),
         ('em', 'cho_bonus'), ('em', 'chow_bonus'), ('em', 'lin_all_bonus'), ('em', 'lin_gt_bonus'), ('em', 'oracle_bonus'), ('em', 'em_gatea'), ('em', 'em_gate'),
         ('oracle_bonus', 'oracle_gatea'), ('oracle_bonus', 'oracle_gate'), ('chow_bonus', 'cho_bonus')]   # spec, section-19 tables, item 1
MN = {'idf1': 'IDF1', 'handoff_f1': '交接 F1'}


def f(v, d=4):
    """signed; the sign comes from the value rounded to 12 decimals (a non-zero value that rounds to 0 prints as ±0.0000)."""
    y = round(float(v), 12)
    return ('+' if y > 0 else '−' if y < 0 else '') + f'{abs(round(float(v), d)):.{d}f}'


def w(x):
    return x.replace('/', ' / ')


def table(head, body):
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(map(str, x)) + ' |' for x in body])


def name(code):
    """'em_full' -> '本文'; codes without a setting suffix (a00, cho, ...) stay as they are."""
    base = code.rsplit('_', 1)[0] if code.endswith(('_full', '_plain')) else code
    return RN[base]


def worst(r):
    return f"最差作业 {f(r.worst_job)}" + (f"（并列 {int(r.n_worst)} 个）" if r.n_worst > 1 else '')


def cell_of(comp):
    return 'full' if 'full' in comp else 'plain'


T = {}
ai = a.set_index(['metric', 'camera_set', 'pair', 'k']).sort_index()
assert not ai.index.duplicated().any() and len(a) == 640
# ---- history tables (all rows, fixed order)
n_rendered = 0
for m in MN:
    for cs, st in CELLS:
        body = []
        for x, y in ORDER:
            p = f'{x}_{st} - {y}_{st}'
            body.append([f'{name(x + "_" + st)} − {name(y + "_" + st)}'] +
                        [(lambda r: f"{f(r['mean'])}（{w(r.scenes)}；{w(r.jobs)}；{f(r.worst_job)}{'，并列 %d' % r.n_worst if r.n_worst > 1 else ''}）")(ai.loc[(m, cs, p, k)])
                         for k in (1, 2, 4, 6)])
            n_rendered += 4
        T[f'T_HIST_{m}_{cs}_{st}'] = table(['对（前一行 − 后一行）', 'k = 1', 'k = 2', 'k = 4', 'k = 6'], body)
assert n_rendered == len(a), n_rendered   # every csv row is in a table

# ---- scene table (all rows, in the order of reports/m4_test_verdicts_m4-v5.csv)
for m in MN:
    x = s[s.metric == m]
    body = []
    for r in x.itertuples():
        same = '—（由逐场景符号决定）' if m == 'idf1' and r.loo_implied_by_scene_signs else f'{r.loo_same_sign} / 3'   # spec B: IDF1 with 3 same-sign scenes
        cnt = (f'{f(r.d_idtp, 0)}（{f(r.d_person_cam_s, 1)} 人 × 相机 × 秒；n_gt {int(r.n_gt)}）' if m == 'idf1' else
               f'{f(r.d_h_tp, 0)} / {f(r.d_h_pred, 0)} / {f(r.d_h_hit, 0)}（真值 {int(r.h_gt)}）')
        body.append([f'{r.camera_set} {cell_of(r.comparison)}', f'{name(r.a)} − {name(r.b)}', *(f(getattr(r, f'diff_{q}')) for q in TEST), w(r.scenes), f(r.diff_pooled),
                     *(f(getattr(r, f'loo_{q}')) for q in TEST), same, cnt])
    head = ['格子', '比较（前一行 − 后一行）', 's14', 's17', 's19', '场景 正 / 零 / 负', '合并差', '去掉 s14', '去掉 s17', '去掉 s19', '与合并差同号的去法数',
            '两行正确识别框总数之差（净差；人 × 相机 × 秒；n_gt）' if m == 'idf1' else '两行总数之差：预测交接里对的（净差） / 预测交接个数（对错都算） / 命中真值交接（净差）']
    T[f'T_SCENE_{m}'] = table(head, body)
    assert len(body) == 72
si = s.set_index(['metric', 'camera_set', 'comparison'])


# ---- sentences
def c1(cs, st):
    out = []
    for m in MN:
        r = si.loc[(m, cs, f'em_{st}-a01_{st}')]
        head = f'- test 上（事后汇编），GT tracklet 前端上，{cs} {st}，1a 本文 − A01 的{" " if m == "idf1" else ""}{MN[m]}：'
        sc = '、'.join(f'{q} {f(r[f"diff_{q}"])}' for q in TEST) + f'（正 / 零 / 负 {w(r.scenes)}）'
        loo = ' / '.join(f(r[f'loo_{q}']) for q in TEST)
        if m == 'idf1':
            tail = (f'；两行正确识别框总数之差（净差）{f(r.d_idtp, 0)}（n_gt {int(r.n_gt)}），按 23 fps 折合 {f(r.d_person_cam_s, 1)} 人 × 相机 × 秒。'
                    + ('三个场景同号，三种去法必然同号（合并差是逐场景差按 n_gt 加权的均值）。' if r.loo_implied_by_scene_signs else ''))
            out.append(f'{head}三个场景的差 {sc}，合并差 {f(r.diff_pooled)}；去掉 s14 / s17 / s19 后的合并差 {loo}{tail}')
        else:
            out.append(f'{head}三个场景的差 {sc}，合并差 {f(r.diff_pooled)}；去掉 s14 / s17 / s19 后的合并差 {loo}（与合并差同号的去法 {r.loo_same_sign} / 3）；'
                       f'两行总数之差：预测交接里对的个数（净差）{f(r.d_h_tp, 0)}，预测交接个数（对错都算）{f(r.d_h_pred, 0)}，命中真值交接个数（净差）{f(r.d_h_hit, 0)}（真值交接 {int(r.h_gt)} 个）。')
    return out


T['S_C1'] = '\n'.join(x for k in CELLS for x in c1(*k))


def ks(m, cs, p, idf1_short=False):
    parts = []
    for k in (1, 2, 4, 6):
        r = ai.loc[(m, cs, p, k)]
        lead = '场景均值的均值，与合并差口径不同（同 12.6）；' if k == 6 else ''
        if idf1_short:
            parts.append(f'k = {k} 作业 {w(r.jobs)}，{worst(r)}')
        else:
            parts.append(f"k = {k} {f(r['mean'])}（{lead}场景 {w(r.scenes)}；作业 {w(r.jobs)}；{worst(r)}）")
    return '；'.join(parts)


s2 = []
for cs, st in CELLS:
    for x in ('em', 'em_gatea'):
        p = f'{x}_{st} - a01_{st}'
        s2.append(f'- test 上（事后汇编），历史曲线，{cs} {st}，{name(x + "_" + st)} − A01 的交接 F1（每个 k 先写场景均值的均值）：{ks("handoff_f1", cs, p)}。')
        ptr = '见 12.6 的表和 19.3“IDF1 的全部对”表' if x == 'em' else '见 19.3“IDF1 的全部对”表；12.6 只写了 k = 6 和 k = 1 两端'
        s2.append(f'- test 上（事后汇编），历史曲线，{cs} {st}，{name(x + "_" + st)} − A01 的 IDF1（场景均值的均值{ptr}）：{ks("idf1", cs, p, True)}。')
T['S_C2'] = '\n'.join(s2)
T['S_C2B'] = '\n'.join(f'- test 上（事后汇编），历史曲线，{cs} {st}，{name(x + "_" + st)} − {name(y + "_" + st)} 的交接 F1（每个 k 先写场景均值的均值）：{ks("handoff_f1", cs, f"{x}_{st} - {y}_{st}")}。'
                       for cs, st in CELLS for x, y in (('em', 'em_gatea'), ('oracle_bonus', 'oracle_gatea')))
r = si.loc[('idf1', 'cams16', 'em_full-a01_full')]
T['S_C3'] = (f'test 上（事后汇编），GT tracklet 前端上、3 个 test 场景合计：cams16 full 的 1a 本文 − A01 合并 IDF1 差 {f(r.diff_pooled)}（第 12 节的 +0.027），'
             f'乘 n_gt {int(r.n_gt)} 个框，等于两行正确识别框总数之差（净差）{f(r.d_idtp, 0)} 个框；按 23 fps 折合 {f(r.d_person_cam_s, 1)} 人 × 相机 × 秒。'
             '同一时刻同一个人在几台相机里就算几个框，所以这不是视频时长。')
assert f(r.diff_pooled, 3) == '+0.027' and round(r.diff_pooled * r.n_gt) == round(r.d_idtp)
n_tie = int((a.n_worst > 1).sum())
T['N_TIES'] = f'{n_tie} 项最差作业'
cmp = s[s.metric == 'idf1'].assign(st=lambda x: x.comparison.map(cell_of)).groupby(['camera_set', 'st']).size()
assert cmp.loc['cams11'].equals(cmp.loc['cams16'])
T['N_CMP_FULL'], T['N_CMP_PLAIN'] = str(cmp.loc[('cams16', 'full')]), str(cmp.loc[('cams16', 'plain')])
nps = a.groupby('setting').pair.nunique()
assert nps['full'] == nps['plain'] == len(ORDER)
T['N_PAIRS_SET'] = str(len(ORDER))
vd = pd.read_csv('reports/m4_test_verdicts_m4-v5.csv')
for m, vm in (('idf1', 'idf1_fixed'), ('handoff_f1', 'handoff_f1')):   # the scene tables keep the order of the verdict csv
    assert list(zip(s[s.metric == m].camera_set, s[s.metric == m].comparison)) == list(zip(vd[vd.metric == vm].camera_set, vd[vd.metric == vm].comparison))
# the confound passage of 12.6, quoted verbatim (spec A, reading rules); asserted to be in the report
rep = open('reports/M4_progress_20261112.md', encoding='utf-8').read()
q = [ln for ln in rep.split('\n') if ln.startswith('- 已知混杂（预注册第 6 节）：')]
assert len(q) == 1
T['CONFOUND'] = '> ' + q[0][2:]

t = open(sys.argv[1], encoding='utf-8').read().replace('\r\n', '\n')
for k, v in T.items():
    assert (t.count('{' + k + '}') >= 1 if k.startswith('N_') or k == 'S_C3' else t.count('{' + k + '}') == 1), k   # S_C3: summary and 19.2
    t = t.replace('{' + k + '}', v)
assert '{' not in t, t[t.index('{') - 30:t.index('{') + 60]
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t)
print('ok', len(t))
