"""Fills the tables, the per-item sentences and the placeholders of report section 21 from the full-precision tables of m4-clock-v1.

    python reports/m4_clock_sec21.py reports/m4_clock_sec21_template.md <out.md>
Blocks: {S_MAIN} {T_SUM} {T_PAIRS_<camera set>_<setting>} {T_HAND_<camera set>_<setting>} {T_SELF_<camera set>_<setting>} {T_REACH}; strings N_*.
Differences have 4 decimals with a sign (a non-zero value that rounds to 0 prints with more digits); a mean with the note never prints as 0.0100.
Shares have 3 decimals.
"""
import sys

import numpy as np
import pandas as pd

V = 'm4-clock-v1'
g = pd.read_csv(f'reports/m4_clock_rows_{V}.csv')
c = pd.read_csv(f'reports/m4_clock_contrasts_{V}.csv')
rc = pd.read_csv(f'reports/m4_clock_reach_{V}.csv')
TUNE = ['s10', 's11', 's13', 's16', 's18', 's20']
CELLS = [('cams11', 'full'), ('cams16', 'full'), ('cams11', 'plain'), ('cams16', 'plain')]   # as in sections 15 - 20
CONDS = ['c5', 'c10', 'c25', 'd10', 'p10']
SEEDS = {k: list(range(s, s + 6)) for k, s in zip(CONDS, (100, 200, 300, 400, 500))}
RN = {'a01': 'A01', 'em': '本文', 'em_gatea': '调参门控', 'em_gate': '未调门控（α = 0.6）', 'oracle_bonus': 'oracle 加性', 'oracle_gatea': 'oracle 调参门控',
      'oracle_gate': 'oracle 未调门控（α = 0.6）', 'cho_bonus': 'Cho + 加性', 'chow_bonus': 'Cho 宽 + 加性', 'lin_all_bonus': 'Lin(all) + 加性',
      'lin_gt_bonus': 'Lin(gt) + 加性', 'cho': 'Cho 自己的打分', 'chow': 'Cho 宽 自己的打分', 'lin_all': 'Lin(all) 自己的打分', 'lin_gt': 'Lin(gt) 自己的打分'}
MAIN = [('em', 'a01'), ('em', 'cho_bonus'), ('em', 'lin_all_bonus'), ('em', 'lin_gt_bonus'), ('em', 'em_gatea')]   # spec: the sentence items
TIMED = {'cho_bonus': 'Cho 每个相机对的初始窗口是 [−T_s, T_s]，T_s = 24 s', 'lin_all_bonus': 'Lin 只用正的转移时间', 'lin_gt_bonus': 'Lin 只用正的转移时间'}
MAXD = {'c5': '10 s', 'c10': '20 s', 'c25': '50 s', 'd10': '到场景末尾至多 40 s', 'p10': '20 s'}   # spec limit 5: twice the bound (offset + drift)
FULL_ROWS = ['a01', 'em', 'em_gatea', 'em_gate', 'oracle_bonus', 'oracle_gatea', 'oracle_gate', 'cho_bonus', 'chow_bonus', 'lin_all_bonus', 'lin_gt_bonus']
PLAIN_RAW = ['cho', 'chow', 'lin_all', 'lin_gt']

# ---- the inputs are what the spec says they are
assert set(g.eval_scene) == set(TUNE) and set(rc.eval_scene) == set(TUNE)
assert sorted(c.condition.unique()) == sorted(['base'] + CONDS)
for k in CONDS:
    for x in (g, c, rc):
        assert sorted(x[x.condition == k].seed.unique()) == SEEDS[k], k
assert len(c) == 31 * 2 * 30 and not c.duplicated(['condition', 'seed', 'camera_set', 'pair']).any()
assert len(rc) == 31 * 6 * 2 * 2 and (rc.gt_pairs > 0).all()
assert (rc.admitted_true_direction <= rc.admitted_either).all() and (rc.admitted_either <= rc.gt_pairs).all()
# the true pairs are fixed by the true times: the same count under every condition
assert rc.groupby(['eval_scene', 'camera_set', 'setting']).gt_pairs.nunique().max() == 1
assert not g.duplicated(['condition', 'seed', 'eval_scene', 'camera_set', 'row']).any()


def split(name):
    """m4_run row name -> (row, setting); the raw Cho / Lin rows exist in plain only."""
    if name.endswith(('_full', '_plain')):
        b, s = name.rsplit('_', 1)
        return b, s
    return name, 'plain'


c[['a', 'sa']] = [split(x) for x in c.pair.str.split(' - ').str[0]]
c[['b', 'sb']] = [split(x) for x in c.pair.str.split(' - ').str[1]]
assert (c.sa == c.sb).all()
c['setting'] = c.sa
ci = c.set_index(['condition', 'seed', 'camera_set', 'setting', 'a', 'b']).sort_index()
# same_class_as_base is recomputed here, not taken from the csv
bc = c[c.condition == 'base'].set_index(['camera_set', 'setting', 'a', 'b'])['class']
assert (c.same_class_as_base == [r['class'] == bc.loc[(r.camera_set, r.setting, r.a, r.b)] for _, r in c.iterrows()]).all()


def f(v, d=4):
    y = round(float(v), 12)
    x = round(float(v), d)
    while (y != 0 and x == 0) or abs(float(v)) < 0.010 <= abs(x):   # never print a difference below 0.010 as 0.0100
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


def table(head, body):
    esc = lambda x: str(x).replace('|', '\\|')  # noqa: E731
    return '\n'.join(['| ' + ' | '.join(map(esc, head)) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(map(esc, b)) + ' |' for b in body])


def pname(a, b):
    return f'{RN[a]} − {RN[b]}'


def base(cs, sn, a, b):
    return ci.loc[('base', 0, cs, sn, a, b)]


def per_cond(cs, sn, a, b, k):
    x = c[(c.condition == k) & (c.camera_set == cs) & (c.setting == sn) & (c.a == a) & (c.b == b)]
    assert len(x) == 6
    return x


def same(x, bclass):
    n = int((x['class'] == bclass).sum())
    other = x[x['class'] != bclass].apply(cls, axis=1).value_counts()   # the changed classes carry the margin note
    return n, '、'.join(f'{k} {v}' for k, v in sorted(other.items()))


def share(cs, sn, k, col='admitted_either'):
    """mean over seeds and scenes of the per-(seed, scene) share; also the per-seed six-scene means (min, max)."""
    x = rc[(rc.condition == k) & (rc.camera_set == cs) & (rc.setting == sn)]
    assert len(x) == (6 if k == 'base' else 36)
    s = x[col] / x.gt_pairs
    per_seed = s.groupby(x.seed).mean()
    return s.mean(), per_seed.min(), per_seed.max()


T = {}
# ---- the sentence items (spec): four cells x five pairs
s = []
for cs, sn in CELLS:
    for a, b in MAIN:
        r0 = base(cs, sn, a, b)
        parts = []
        for k in CONDS:
            x = per_cond(cs, sn, a, b, k)
            n, other = same(x, r0['class'])
            parts.append(f"{k} {n} / 6" + (f"（其余：{other}）" if other else '') + f"，{f(x.diff_tune.min())} 至 {f(x.diff_tune.max())}")
        rch = '，'.join([f"基线 {share(cs, sn, 'base')[0]:.3f}"] + [f"{k} {share(cs, sn, k)[0]:.3f}" for k in ('c10', 'c25', 'd10', 'p10')])
        line = (f"- tune 上（事后），GT tracklet 前端上，{cs} {sn}，{pname(a, b)}：基线{cls(r0)}（{fm(r0.diff_tune, bool(r0.below_margin))}，{w(r0.wzl)}）；"
                f"各条件 6 个样式里类别与基线相同的个数和差的范围：" + '；'.join(parts) + f"。真值交接对被共用候选集（任一方向）放进的比例：{rch}。")
        if b in TIMED:
            line += f"并列：c25 下相机两两的时钟差至多 {MAXD['c25']}，d10 下{MAXD['d10']}；{TIMED[b]}。"
        s.append(line)
T['S_MAIN'] = '\n'.join(s)
for bad in ('验证', '支持', '成立', '稳健', '复现', '证明', '说明', '来自', '因为'):
    assert bad not in T['S_MAIN'], bad

# ---- overview: base class and same-class counts of the sentence items
body = []
for cs, sn in CELLS:
    for a, b in MAIN:
        r0 = base(cs, sn, a, b)
        body.append([f'{cs} {sn}', pname(a, b), f"{cls(r0)}（{fm(r0.diff_tune, bool(r0.below_margin))}）"] +
                    [f"{same(per_cond(cs, sn, a, b, k), r0['class'])[0]} / 6" for k in CONDS])
T['T_SUM'] = table(['格', '对', '基线'] + [f'{k}：类别相同' for k in CONDS], body)
SUM = {(cs, sn, a, b): [same(per_cond(cs, sn, a, b, k), base(cs, sn, a, b)['class'])[0] for k in CONDS] for cs, sn in CELLS for a, b in MAIN}


# ---- the summary: hand-written classes asserted here, counts generated
def rng6(xs):
    lo, hi = min(xs), max(xs)
    return f'都是 {lo} / 6' if lo == hi else f' {lo} / 6 至 {hi} / 6'


CORE = MAIN[:4]
C16 = [(cs, sn, a, b) for cs, sn in CELLS if cs == 'cams16' for a, b in CORE]
assert all(base(cs, sn, a, b)['class'] == '大于' for cs, sn, a, b in C16)
for i, k in enumerate(CONDS):
    T[f'N16_{k}'] = rng6([SUM[x][i] for x in C16])
ch16 = c[(c.condition != 'base') & ~c.same_class_as_base & c.camera_set.eq('cams16') & c.setting.isin(['full', 'plain']) & c.a.eq('em')
         & c.b.isin([b for _, b in CORE])].apply(cls, axis=1).value_counts()
assert set(ch16.index) == {'分不出', '小于（小于 0.010）'} and ch16['小于（小于 0.010）'] == 1
x = c[(c.condition != 'base') & ~c.same_class_as_base & (c.camera_set == 'cams16') & (c.a == 'em') & c.b.isin([b for _, b in CORE]) & (c['class'] == '小于')]
assert len(x) == 1 and x.iloc[0].setting == 'full' and x.iloc[0].b == 'lin_all_bonus' and x.iloc[0].condition == 'c25'
assert ch16.sum() == sum(6 - n for x in C16 for n in SUM[x])
for cs, sn in [('cams16', 'full'), ('cams16', 'plain'), ('cams11', 'plain')]:
    assert base(cs, sn, 'em', 'em_gatea')['class'] == '大于' and sum(SUM[(cs, sn, 'em', 'em_gatea')]) == 30
gf = SUM[('cams11', 'full', 'em', 'em_gatea')]
assert base('cams11', 'full', 'em', 'em_gatea')['class'] == '分不出'
x = c[(c.condition != 'base') & (c.camera_set == 'cams11') & (c.setting == 'full') & (c.a == 'em') & (c.b == 'em_gatea') & ~c.same_class_as_base]
assert set(x['class']) == {'大于'}
T['N_GATE11F'] = '、'.join(f'{k} {n} / 6' for k, n in zip(CONDS, gf))
assert set(x.apply(cls, axis=1)) == {'大于', '大于（小于 0.010）'}
y = x[x.condition == 'c25']
assert len(y) == 6 and (y.apply(cls, axis=1) == '大于').all()
r = base('cams11', 'plain', 'em', 'a01')
assert r['class'] == '大于' and bool(r.below_margin) and sum(SUM[('cams11', 'plain', 'em', 'a01')]) == 0
x = c[(c.condition != 'base') & (c.camera_set == 'cams11') & (c.setting == 'plain') & (c.a == 'em') & (c.b == 'a01')]
assert set(x['class']) == {'分不出', '小于'}
assert set(x.apply(cls, axis=1)) == {'分不出', '小于', '小于（小于 0.010）'}
y = x[x.apply(cls, axis=1) == '小于'].condition.value_counts()
T['N_A11P_LESS'] = '、'.join(f'{k}（{y[k]} 个）' for k in CONDS if k in y)
r = base('cams11', 'full', 'em', 'a01')
assert r['class'] == '大于'
T['N_A11F'] = '、'.join(f'{k} {n} / 6' for k, n in zip(CONDS, SUM[('cams11', 'full', 'em', 'a01')]))
x = c[(c.condition != 'base') & (c.camera_set == 'cams11') & (c.setting == 'full') & (c.a == 'em') & (c.b == 'a01')]
assert set(x[~x.same_class_as_base]['class']) == {'分不出'} and (x.diff_tune > 0).all()
O11 = [('cams11', sn, a, b) for sn in ('full', 'plain') for a, b in MAIN[1:4]]
assert all(base(*x)['class'] == '分不出' for x in O11)
T['N_O11'] = rng6([n for x in O11 for n in SUM[x]])
o11 = c[(c.condition != 'base') & ~c.same_class_as_base & (c.camera_set == 'cams11') & (c.a == 'em') & c.b.isin([b for _, b in MAIN[1:4]])]
assert set(o11[o11.setting == 'full'].apply(cls, axis=1)) == {'大于'}
op = o11[o11.setting == 'plain']
assert set(op.apply(cls, axis=1)) == {'小于（小于 0.010）', '小于', '大于（小于 0.010）'}
x = op[op['class'] == '大于']
assert len(x) == 1 and x.iloc[0].b == 'cho_bonus' and x.iloc[0].condition == 'c5'
for cs in ('cams11', 'cams16'):
    sh = [share(cs, 'plain', k)[0] for k in CONDS]
    T[f'N_R_{cs}'] = f"基线 {share(cs, 'plain', 'base')[0]:.3f}，五个条件 {min(sh):.3f} 至 {max(sh):.3f}"
fe = [share(cs, 'full', k)[0] for cs in ('cams11', 'cams16') for k in ['base'] + CONDS]
assert min(fe) == share('cams16', 'full', 'base')[0]
T['N_R_FULL'] = f'{min(fe):.4f}'
ft = [share(cs, 'full', k, 'admitted_true_direction')[0] for cs in ('cams11', 'cams16') for k in CONDS]
T['N_R_FULL_TRUE'] = f'{min(ft):.3f} 至 {max(ft):.3f}'
T['N_R_FULL_TRUE_MIN'] = f"{min(share(cs, 'full', k, 'admitted_true_direction')[1] for cs in ('cams11', 'cams16') for k in CONDS):.3f}"

# ---- all pairs per cell (IDF1) and their hand-off F1 differences
for cs, sn in CELLS:
    pairs = c[(c.condition == 'base') & (c.camera_set == cs) & (c.setting == sn)][['a', 'b']].values.tolist()
    assert len(pairs) == 15
    bi, bh = [], []
    for a, b in pairs:
        r0 = base(cs, sn, a, b)
        row, hrow = [pname(a, b), f"{cls(r0)}（{fm(r0.diff_tune, bool(r0.below_margin))}，{w(r0.wzl)}）"], [pname(a, b), f(r0.handoff_diff_tune)]
        for k in CONDS:
            x = per_cond(cs, sn, a, b, k)
            row.append(f"{same(x, r0['class'])[0]} / 6；{f(x.diff_tune.median())}（{f(x.diff_tune.min())} 至 {f(x.diff_tune.max())}）")
            assert x.handoff_diff_tune.notna().all()
            hrow.append(f"{f(x.handoff_diff_tune.median())}（{f(x.handoff_diff_tune.min())} 至 {f(x.handoff_diff_tune.max())}）")
        bi.append(row)
        bh.append(hrow)
    T[f'T_PAIRS_{cs}_{sn}'] = table(['对', '基线：类别（差，正 / 零 / 负）'] + [f'{k}：类别相同；差的中位（范围）' for k in CONDS], bi)
    T[f'T_HAND_{cs}_{sn}'] = table(['对', '基线'] + [f'{k}：中位（范围）' for k in CONDS], bh)

# ---- each row's own change: perturbed - base, IDF1, six-scene mean; median and range over the six patterns
g[['r', 'setting']] = [split(x) for x in g.row]
m = g[g.row != 'a00'].groupby(['condition', 'seed', 'camera_set', 'setting', 'r'])[['idf1', 'handoff_f1']].mean()
assert (g[g.row != 'a00'].groupby(['condition', 'seed', 'camera_set', 'setting', 'r']).size() == 6).all()
for cs, sn in CELLS:
    rows = FULL_ROWS + (PLAIN_RAW if sn == 'plain' else [])
    body = []
    for rw in rows:
        b0 = m.loc[('base', 0, cs, sn, rw)]
        cells = []
        for k in CONDS:
            d = pd.Series([m.loc[(k, sd, cs, sn, rw), 'idf1'] - b0.idf1 for sd in SEEDS[k]])
            cells.append(f'{f(d.median())}（{f(d.min())} 至 {f(d.max())}）')
        body.append([RN[rw], f'{b0.idf1:.4f}'] + cells)
    T[f'T_SELF_{cs}_{sn}'] = table(['行', '基线 IDF1'] + [f'{k}：中位（范围）' for k in CONDS], body)

# ---- A01's own change in plain (perturbed - base, six-scene mean IDF1, per pattern): 11.8 recorded about +-0.003 in plain
for cs in ('cams11', 'cams16'):
    b0 = m.loc[('base', 0, cs, 'plain', 'a01'), 'idf1']
    d = pd.Series([m.loc[(k, sd, cs, 'plain', 'a01'), 'idf1'] - b0 for k in CONDS for sd in SEEDS[k]])
    assert len(d) == 30
    T[f'N_A01P_{cs}'] = f'{int((d < 0).sum())} / 30 个样式低于基线、{int((d.abs() > 0.003).sum())} / 30 个超出 ±0.003，{f(d.min())} 至 {f(d.max())}'
    assert 0 < (d.abs() > 0.003).sum() < 30   # hence 部分样式 in the template
# ---- the shared candidate-set diagnostic
body = []
for cs, sn in CELLS:
    for k in ['base'] + CONDS:
        e, el, eh = share(cs, sn, k)
        t, tl, th = share(cs, sn, k, 'admitted_true_direction')
        rng = lambda lo, hi: '' if k == 'base' else f'（{lo:.3f} 至 {hi:.3f}）'  # noqa: E731
        body.append([f'{cs} {sn}', '基线' if k == 'base' else k, f'{e:.3f}{rng(el, eh)}', f'{t:.3f}{rng(tl, th)}'])
T['T_REACH'] = table(['格', '条件', '任一方向放进（均值；各样式的 6 场景均值的范围）', '按真实方向放进'], body)
npairs = rc[rc.condition == 'base'].groupby(['camera_set', 'setting']).gt_pairs.sum()
assert npairs[('cams11', 'full')] == npairs[('cams11', 'plain')] and npairs[('cams16', 'full')] == npairs[('cams16', 'plain')]
rb = rc[rc.condition == 'base'].set_index(['eval_scene', 'camera_set', 'setting']).admitted_either
rp = rc[rc.condition != 'base']
up = (rp.admitted_either.to_numpy() > rb.loc[list(zip(rp.eval_scene, rp.camera_set, rp.setting))].to_numpy())
assert len(rp) == 5 * 6 * 6 * 2 * 2
T['N_REACH_UP'] = f'{len(rp)} 个扰动下的（样式，场景，相机集，设定）组合里有 {int(up.sum())} 个'
# the base share is exactly 1 only in cams11 full; the other three base cells are below 1; cams16 plain is not monotone in the offset size
assert (rc[(rc.condition == 'base') & (rc.camera_set == 'cams11') & (rc.setting == 'full')].eval('admitted_either == gt_pairs')).all()
assert all(share(cs, sn, 'base')[0] < 1 for cs, sn in CELLS if (cs, sn) != ('cams11', 'full'))
assert share('cams16', 'plain', 'c5')[0] < share('cams16', 'plain', 'base')[0] < share('cams16', 'plain', 'c25')[0]
assert (rc[rc.condition == 'base'].admitted_either == rc[rc.condition == 'base'].admitted_true_direction).all()   # true times: only the true direction
T['N_GTPAIRS'] =f"cams11 {npairs[('cams11', 'full')]} 对、cams16 {npairs[('cams16', 'full')]} 对"

import re
ck = open('reports/m4_clock_sec21_check_20261119.md', encoding='utf-8').read()
rounds = re.findall(r'^## 第 (\d+) 轮\n\n.*?(\d+) 条意见，(\d+) 条核实后成立', ck, re.M)
assert rounds and [int(r[0]) for r in rounds] == list(range(1, len(rounds) + 1))
CN = '一二三四五六七八九十'
T['N_CHECK'] = (f'{"两" if len(rounds) == 2 else CN[len(rounds) - 1]}轮核对，每轮三个视角（规格、数和事实、读者）找问题，每条意见再单独派一个反驳者核实：'
                + '，'.join(f'第{CN[int(k) - 1]}轮 {n} 条意见中 {u} 条成立' for k, n, u in rounds))
t = open(sys.argv[1], encoding='utf-8').read().replace('\r\n', '\n')
for k, v in T.items():
    assert (t.count('{' + k + '}') >= 1 if k.startswith('N_') else t.count('{' + k + '}') == 1), k
    t = t.replace('{' + k + '}', v)
assert '{' not in t, t[t.index('{') - 30:t.index('{') + 60]
for bad in ('因为', '来自', '说明', '所以', '稳健', '复现', '证明'):   # 验证 / 成立 appear only as 不验证 / 核实后成立; 鲁棒 / 不敏感 only in 21.4's list of what is not written
    assert bad not in t, bad
assert '〔' not in t
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t)
print('ok', len(t))
