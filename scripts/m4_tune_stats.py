"""M4 tune statistics from the existing grid csvs only (nothing is recomputed; PLAN_next_20261115.md stage 1 items 5-6).

Usage: PYTHONPATH=src python -P scripts/m4_tune_stats.py [--selftest | --controls CSV OUT_DIR] > reports/m4_tune_stats.log
(--controls: another controls grid, the two csvs go to OUT_DIR instead of reports/; for format tests with a made-up file)
A method = one selection family: grid cells (hyper-parameter values), each with a value on the 6 tune scenes.
  a01                     appearance only, min_score (m3_tune_min_score grids: full = m3-oracle-v7-draft, plain = the v5 grid)
  em_bonus                ours as it was selected: full = the m4-v4 family of m4_tune_fix (options x lam x iterations x
                          min_score), plain = the m4_tune_em family (s0 x lam x iterations x min_score)
  em_bonus_v3             full only: the m4-v3 family of m4_tune_em (as plain; without its edge cells), to compare m4-v4
                          with m4-v3 under the same selection (em_bonus - em_bonus_v3, standard and nested)
  em_bonus_abl            ours on the frozen topology, lam x min_score only (m4_ablate; same family shape as the rivals)
  <topology>_gate/_bonus  m4_ablate rows (gate: min_score; bonus: lam x min_score); cho / lin gate exist in plain only
  from reports/m4_controls_grid_m4-v4.csv if it exists (complete camera sets only; otherwise skipped, see line 1 of stdout):
  oracle_gate_a, em_gate_a   gate with alpha in the family (0.6 from m4_ablate + the m4_controls alphas)
  <cho, lin_*>_bonus_lo      bonus with the lower lam of m4_controls added (min_score on its coarser grid, as m4_controls)
  em_shuffled_s<seed>, em_shuffled_cross_s<seed>   placebos (lam x min_score, 20 cells), one method per seed of
                             m4_controls.SEEDS; the single-cell rows of SEEDS_POINT are in no family (table C)
  em_bonus_ctl               em_bonus_abl on the placebo grid (the same 20 cells): the partner of the placebos
standard = the cell with the best mean over the 6 scenes, by the pick function of the script that made the family (its
tie rules); nested = for each held-out scene the cell is picked on the other 5 scenes and that scene is read at it.
A pick by hand-off F1 calls the same pick function with handoff_f1 in place of idf1, so its ties go by the key order of
that function (smaller lam / min_score), not by IDF1: tied cells differ by up to 0.0054 mean IDF1 (cams11 plain
lin_gt_bonus), which is the arbitrariness of the handoff_f1_pick rows and of hfpick_idf1. Tied IDF1 picks differ by up to
0.0021 hand-off F1.
Not nested: whatever was frozen before these grids on all 6 scenes (the em topology values behind em_bonus_abl, em_gate
and em_shuffled; s0 = 0.8 of em_bonus full, picked by m4_tune_em and single-valued in the m4_tune_fix family; the Cho /
Lin topology values; the m3-oracle-v7 procedure). The edge-check cells (m4_tune_*_edge.csv) are not in the families; none
of them was picked.
A. paired differences a - b per scene at the standard and at the nested picks, for idf1 and handoff_f1 (hand-off F1 is
   read at the cell picked by IDF1): mean, wins, exact two-sided sign test and Wilcoxon signed-rank p. The 6 folds share
   their history scenes and are not independent: the p values are descriptive only (smallest possible with n = 6: 0.031).
   ours against a01 / the rivals / oracle is given for em_bonus (nested over its whole family while the rivals' topology
   values are not nested: conservative) and for em_bonus_abl (topology frozen on all 6 scenes: optimistic).
   -> reports/m4_tune_stats_paired.csv
B. IDF1 vs hand-off F1: each method at its pick by mean IDF1 and by mean hand-off F1 (standard and nested), and its
   min_score curve with the other values at the IDF1 pick (6-scene means) -> reports/m4_tune_stats_tradeoff.csv.
   Gate vs bonus per topology (stdout), against the gate at its IDF1 pick. verdict = on the 6-scene means, with the bonus
   cell found after the fact (not nested: a description, not a claim):
     higher            bonus has the higher hand-off F1 at its own IDF1 pick
     op_point          some bonus cell has hand-off F1 and IDF1 both >= the gate's (idf1_cost = bonus pick IDF1 - that cell's)
     op_point_low_idf1 bonus cells reach the gate's hand-off F1, but only with IDF1 below the gate's
     never             no bonus cell reaches the gate's hand-off F1
   nested = the same question with the held-out scene left out: on the other 5 scenes the gate at its IDF1 pick and the
   bonus cell with the best IDF1 among those whose hand-off F1 is not below the gate's (no such cell: the one with the best
   hand-off F1, counted in nested_infeasible); bonus - gate is read on the held-out scene (nested_d_*, nested_wins_*):
     both              both mean differences > 0, each on at least 5 of the 6 scenes
     weak              both mean differences > 0, one of them on fewer scenes (read the sizes: near 0 is a tie)
     idf1_only / hf1_only / neither   by the sign of the mean differences
   "bonus is not worse than the gate at the same IDF1 level" is not supported where nested is idf1_only / hf1_only /
   neither or a weak tie, and elsewhere only against the gate with the thesis alpha 0.6; the gate with alpha tuned is
   the *_gate_a rows (controls grid).
C. (controls grid) same cell = ours' frozen lam / min_score: em (m4_ablate row) - shuffled for all 20 seeds, per seed the
   6-scene mean difference, then mean / min / max over the seeds and per scene the difference averaged over the seeds.
   The A01 rows of the controls grid (topology none) at their best min_score are compared with a01 (warning if different).
"""
import os, sys

import numpy as np
import pandas as pd
from scipy.stats import binomtest, wilcoxon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m3_tune_min_score as m3t, m4_ablate as abl, m4_controls as ctl, m4_tune_em as em, m4_tune_fix as fix  # noqa: E401,E402
from cnt import ROOT  # noqa: E402

REP = os.path.join(ROOT, 'reports')
CONTROLS = os.path.join(REP, 'm4_controls_grid_m4-v4.csv')
METRICS = ['idf1', 'handoff_f1']
VALS = ['idf1', 'handoff_p', 'handoff_r', 'handoff_f1']
TOPOS = ['oracle', 'em', 'cho', 'lin_all', 'lin_gt']
RIVALS = TOPOS[2:]
KNOWN = {('cams11', 'full', 'em_bonus'): 0.6640, ('cams16', 'full', 'em_bonus'): 0.5495,   # standard picks, mean IDF1
         ('cams11', 'plain', 'em_bonus'): 0.6229, ('cams16', 'plain', 'em_bonus'): 0.4691,
         ('cams11', 'full', 'a01'): 0.6382, ('cams16', 'full', 'a01'): 0.4979,
         ('cams11', 'plain', 'a01'): 0.6204, ('cams16', 'plain', 'a01'): 0.4478,
         ('cams11', 'full', 'oracle_bonus'): 0.7416, ('cams16', 'full', 'oracle_bonus'): 0.5633}


def read_controls(path, tune):
    """the m4_controls grid restricted to its complete camera sets: all 6 scenes, as many rows for each, no missing value
    (the file is rewritten after every job, not atomically)."""
    if not os.path.exists(path):
        print('controls grid: not found, skipped')
        return None
    try:
        c = pd.read_csv(path)
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as e:   # read in the middle of a rewrite
        print('controls grid: unreadable, skipped |', e)
        return None
    ok = [cs for cs, g in c.groupby('camera_set')
          if set(g.scene) == set(tune) and g.scene.value_counts().nunique() == 1 and not g[VALS].isna().any().any()]
    print('controls grid: complete camera sets', ok, '(incomplete ones are skipped) | scenes written',
          c.groupby('camera_set').scene.nunique().to_dict())
    return c[c.camera_set.isin(ok)]


def methods(controls=None):
    """-> {(camera set, setting): {method: (grid rows, key columns, pick function)}}."""
    rd = lambda n: pd.read_csv(os.path.join(REP, n))  # noqa: E731
    a01 = {'full': rd('m3_tune_min_score_grid_m3-oracle-v7-draft.csv'), 'plain': rd('m3_tune_min_score_grid.csv')}
    fx, eg, ab = rd('m4_tune_fix_grid.csv'), rd('m4_tune_em_grid.csv'), rd('m4_ablate_grid_m4-v4.csv')
    assert set(fx.setting) == {'full'}
    alpha = abl.y('m3_oracle.yaml')['alpha']   # the gate rows of m4_ablate
    by_alpha = lambda g: ctl.best(g, ['alpha'])[0]  # noqa: E731
    out = {}
    for cs in sorted(ab.camera_set.unique()):
        for sn in ['full', 'plain']:
            m = out[cs, sn] = {}
            a, e = a01[sn], eg[(eg.camera_set == cs) & (eg.setting == sn)]
            m['a01'] = (a[(a.camera_set == cs) & (a.variant == 'app_only')], ['min_score'], lambda g: {'min_score': m3t.pick(g)})
            m['em_bonus'] = (fx[fx.camera_set == cs], fix.KEYS, fix.pick) if sn == 'full' else (e, em.KEYS, em.pick)
            if sn == 'full':
                m['em_bonus_v3'] = (e, em.KEYS, em.pick)
            for (tp, sc), g in ab[(ab.camera_set == cs) & (ab.setting == sn)].groupby(['topology', 'scoring']):
                m[f'{tp}_{sc}' + ('_abl' if (tp, sc) == ('em', 'bonus') else '')] = (g, abl.KEYS, abl.pick)
            c = None if controls is None else controls[(controls.camera_set == cs) & (controls.setting == sn)]
            if c is None or not len(c):
                continue
            for tp in ['oracle', 'em']:
                g = pd.concat([m[f'{tp}_gate'][0].assign(alpha=alpha), c[(c.topology == tp) & (c.scoring == 'gate')]])
                m[f'{tp}_gate_a'] = (g, ['alpha', 'min_score'], by_alpha)
            for tp in RIVALS:
                g = pd.concat([m[f'{tp}_bonus'][0], c[(c.topology == tp) & (c.scoring == 'bonus')]])
                m[f'{tp}_bonus_lo'] = (g[g.min_score.isin(ctl.GRID_BONUS)], abl.KEYS, abl.pick)
            for tp in ['em_shuffled', 'em_shuffled_cross']:   # the seeds with the whole grid; SEEDS_POINT: table C
                for seed, g in c[(c.topology == tp) & c.seed.isin(ctl.SEEDS)].groupby('seed'):
                    m[f'{tp}_s{int(seed)}'] = (g, abl.KEYS, abl.pick)
            g = m['em_bonus_abl'][0]
            m['em_bonus_ctl'] = (g[g.lam.isin(ctl.LAM_EM) & g.min_score.isin(ctl.GRID_BONUS)], abl.KEYS, abl.pick)
    return out


def pairs(names):
    """(a, b) comparisons a - b among the methods present."""
    p = [('em_bonus', 'a01'), ('em_bonus', 'oracle_bonus')]
    p += [('em_bonus', f'{t}_bonus{x}') for t in RIVALS for x in ('', '_lo')]
    p += [('em_bonus', f'{t}_gate') for t in RIVALS]   # the rivals as published (plain only)
    p += [(f'{t}_bonus', f'{t}_gate{x}') for t in TOPOS for x in ('', '_a')]
    p += [('em_bonus_abl', f'em_gate{x}') for x in ('', '_a')]   # same topology, only the scoring differs
    # the same family shape on both sides (lam x min_score on a frozen topology)
    p += [('em_bonus_abl', b) for b in ['a01', 'oracle_bonus'] + [f'{t}_bonus{x}' for t in RIVALS for x in ('', '_lo')]]
    p += [('em_bonus', 'em_bonus_v3')]
    p += [(x, n) for n in names if n.startswith('em_shuffled') for x in ('em_bonus', 'em_bonus_ctl')]
    return [(a, b) for a, b in p if a in names and b in names]


def rows(g, keys, p):
    """the rows of g at the values p[keys] (no keys: all rows)."""
    return g[(g[keys] == pd.Series(p)[keys]).all(axis=1)]


def select(g, keys, pick, by='idf1'):
    """-> (standard pick by the mean of `by`, its per-scene values, per-scene values at the nested picks,
    {held-out scene: pick})."""
    gp = g.assign(idf1=g[by])   # the pick functions maximise the column idf1
    at = lambda p: rows(g, keys, p).set_index('scene')[VALS]  # noqa: E731
    p, scenes = pick(gp), sorted(g.scene.unique())
    ps = {s: pick(gp[gp.scene != s]) for s in scenes}
    std = at(p).loc[scenes]
    assert len(std) == len(scenes), p
    return p, std, pd.concat([at(q).loc[[s]] for s, q in ps.items()]), ps


def paired(a, b):
    """per-scene values a, b -> differences a - b, means, wins / losses, exact sign test p, Wilcoxon signed-rank p
    (two-sided)."""
    d = (a - b).round(12)   # the same result recomputed can differ by 1 ulp
    w, n = int((d > 0).sum()), int((d != 0).sum())
    return {**{f'd_{s}': v for s, v in d.items()}, 'mean_a': a.mean(), 'mean_b': b.mean(), 'mean_diff': d.mean(), 'wins': w,
            'losses': n - w, 'p_sign': binomtest(w, n).pvalue if n else 1.0, 'p_wilcoxon': wilcoxon(d).pvalue if n else np.nan}


def constrained(ga, ka, gb, kb, ps):
    """nested constrained pick of the bonus family ga (ka: two or more keys) against the gate family gb at its nested
    picks ps: for each held-out scene the bonus cell with the best IDF1 among those whose hand-off F1 on the other scenes
    is not below the gate's there (none: the cell with the best hand-off F1; ties -> first in key order)
    -> (bonus - gate on the held-out scenes, number of folds without such a cell)."""
    d, miss = {}, 0
    for s, q in ps.items():
        g5 = rows(gb[gb.scene != s], kb, q)[VALS].mean()
        b5 = ga[ga.scene != s].groupby(ka)[VALS].mean()
        ok = b5[b5.handoff_f1 >= g5.handoff_f1 - 1e-12]
        miss += not len(ok)
        c = dict(zip(ka, ok.idf1.idxmax() if len(ok) else b5.handoff_f1.idxmax()))
        d[s] = rows(ga[ga.scene == s], ka, c)[VALS].iloc[0] - rows(gb[gb.scene == s], kb, q)[VALS].iloc[0]
    return pd.DataFrame(d).T, miss


def over_seeds(C):
    """table C per placebo and metric: mean / min / max over the seeds of the 6-scene mean difference em - shuffled and the
    seeds with em ahead; per scene the difference averaged over the seeds and the scenes with em ahead."""
    d = [c for c in C if c.startswith('d_')]
    g = C.groupby(['camera_set', 'setting', 'topology', 'lam', 'min_score', 'metric'], sort=False)
    r = g.agg(em=('em', 'first'), seeds=('seed', 'size'), mean=('mean_diff', 'mean'), min=('mean_diff', 'min'),
              max=('mean_diff', 'max'), seeds_ahead=('mean_diff', lambda v: int((v > 0).sum()))).join(g[d].mean())
    return r.assign(scenes_ahead=(r[d].round(12) > 0).sum(axis=1)).reset_index()


def compute(controls=None):
    """-> (method table, nested picks of em_bonus, paired differences (A), trade-off points and curves (B), gate vs bonus
    (B), em - shuffled per seed at ours' frozen cell (C), A01 rows of the controls grid vs a01)."""
    tune = [s.split('/')[1] for s in abl.y('splits.yaml')['scenes']['tune']]
    m4 = abl.y('m4.yaml')
    cell = lambda p, keys: ' '.join(f'{k}={p[k]}' for k in keys)  # noqa: E731
    distinct = lambda ps: len({tuple(q.values()) for q in ps.values()})  # noqa: E731
    M, F, P, T, S, C, N = ([] for _ in range(7))
    for (cs, sn), meth in methods(controls).items():
        key = {'camera_set': cs, 'setting': sn}
        sel, cm, curve = {}, {}, {}
        for name, (g, keys, pick) in meth.items():
            whole = (g.groupby(keys).scene.count() == len(tune)).all() and not g[VALS].isna().any().any()
            assert sorted(g.scene.unique()) == tune and whole, (cs, sn, name)
            cm[name] = g.groupby(keys)[VALS].mean()
            for by in METRICS:
                p, std, nest, ps = sel[name, by] = select(g, keys, pick, by)
                T.append({**key, 'method': name, 'point': f'{by}_pick', 'cell': cell(p, keys), 'min_score': p['min_score'],
                          **std.mean().to_dict()})
                T.append({**key, 'method': name, 'point': f'{by}_pick_nested', 'cell': f'{distinct(ps)} distinct',
                          **nest.mean().to_dict()})
            p, std, nest, ps = sel[name, 'idf1']
            if (cs, sn, name) in KNOWN:
                assert round(std.idf1.mean(), 4) == KNOWN[cs, sn, name], (cs, sn, name, std.idf1.mean())
            M.append({**key, 'method': name, 'cells': len(cm[name]), 'pick': cell(p, keys), 'idf1': std.idf1.mean(),
                      'idf1_nested': nest.idf1.mean(), 'hf1': std.handoff_f1.mean(), 'hf1_nested': nest.handoff_f1.mean(),
                      'nested_picks': distinct(ps)})
            if name == 'em_bonus':
                F += [{**key, 'held_out': s, 'picked_on_other_5': cell(q, keys), 'idf1': nest.idf1[s],
                       'idf1_at_standard': std.idf1[s]} for s, q in ps.items()]
            rest = [k for k in keys if k != 'min_score']
            curve[name] = rows(g, rest, p).groupby('min_score')[VALS].mean()
            T += [{**key, 'method': name, 'point': 'curve', 'cell': cell(p, rest), 'min_score': x, **v.to_dict()}
                  for x, v in curve[name].iterrows()]
        for a, b in pairs(meth):
            for i, how in ((1, 'standard'), (2, 'nested')):
                P += [{**key, 'a': a, 'b': b, 'metric': mt, 'select': how, **paired(sel[a, 'idf1'][i][mt], sel[b, 'idf1'][i][mt])}
                      for mt in METRICS]
            if a == 'em_bonus' or a.split('_bonus')[0] != b.split('_gate')[0]:   # em_bonus: its cells differ in topology
                continue
            gate, bon, hf = sel[b, 'idf1'][1].mean(), sel[a, 'idf1'][1].mean(), sel[a, 'handoff_f1'][1].mean()
            ok = cm[a][cm[a].handoff_f1 >= gate.handoff_f1 - 1e-12]
            dom, top = ok.idf1.max() if len(ok) else np.nan, curve[a].loc[curve[a].handoff_f1.idxmax()]
            d, miss = constrained(*meth[a][:2], *meth[b][:2], sel[b, 'idf1'][3])
            dm, w = d[METRICS].mean(), (d[METRICS].round(12) > 0).sum()
            S.append({**key, 'bonus': a, 'gate': b, 'gate_idf1': gate.idf1, 'gate_hf1': gate.handoff_f1,
                      'bonus_idf1': bon.idf1, 'bonus_hf1': bon.handoff_f1, 'hfpick_idf1': hf.idf1, 'hfpick_hf1': hf.handoff_f1,
                      'hfpick_hf1_nested': sel[a, 'handoff_f1'][2].handoff_f1.mean(),
                      'gate_hf1_nested': sel[b, 'idf1'][2].handoff_f1.mean(), 'curve_max_hf1': top.handoff_f1,
                      'idf1_there': top.idf1,
                      'curve_idf1_hf1>=gate': curve[a][curve[a].handoff_f1 >= gate.handoff_f1 - 1e-12].idf1.max(),
                      'best_idf1_hf1>=gate': dom, 'idf1_cost': bon.idf1 - dom,
                      'verdict': 'higher' if bon.handoff_f1 >= gate.handoff_f1 else 'op_point' if dom >= gate.idf1 else
                                 'op_point_low_idf1' if len(ok) else 'never',
                      'nested_d_idf1': dm.idf1, 'nested_wins_idf1': w.idf1, 'nested_d_hf1': dm.handoff_f1,
                      'nested_wins_hf1': w.handoff_f1, 'nested_infeasible': miss,
                      'nested': ('both' if w.min() >= len(tune) - 1 else 'weak') if dm.min() > 0 else
                                'idf1_only' if dm.idf1 > 0 else 'hf1_only' if dm.handoff_f1 > 0 else 'neither'})
        c = None if controls is None else controls[(controls.camera_set == cs) & (controls.setting == sn)]
        if c is None or not len(c):
            continue
        fz = {'lam': m4['em'][cs][sn]['lam'], 'min_score': m4['min_score'][cs][f'em_{sn}']}   # ours' frozen cell
        e = rows(meth['em_bonus_abl'][0], abl.KEYS, fz).set_index('scene')[METRICS]
        for (tp, seed), x in rows(c[c.topology.str.startswith('em_shuffled')], abl.KEYS, fz).groupby(['topology', 'seed']):
            d = (e - x.set_index('scene')[METRICS]).round(12)
            assert len(x) == len(d) == len(tune) and d.notna().all().all(), (cs, sn, tp, seed)
            C += [{**key, 'topology': tp, **fz, 'seed': int(seed), 'metric': mt, 'em': e[mt].mean(),
                   **{f'd_{s}': v for s, v in d[mt].items()}, 'mean_diff': d[mt].mean()} for mt in METRICS]
        n = c[c.topology == 'none'].groupby('min_score').idf1.mean()   # A01 as m4_controls computed it
        if len(n):
            ref = sel['a01', 'idf1']
            N.append({**key, 'min_score': n.idxmax(), 'idf1': n.max(), 'm3_min_score': ref[0]['min_score'],
                      'm3_idf1': ref[1].idf1.mean(), 'same': abs(n.max() - ref[1].idf1.mean()) < 5e-5})
    return [pd.DataFrame(x) for x in (M, F, P, T, S, C, N)]


def main(controls=CONTROLS, out=REP):
    tune = [s.split('/')[1] for s in abl.y('splits.yaml')['scenes']['tune']]
    M, F, P, T, S, C, N = compute(read_controls(controls, tune))
    P.to_csv(os.path.join(out, 'm4_tune_stats_paired.csv'), index=False)
    T.to_csv(os.path.join(out, 'm4_tune_stats_tradeoff.csv'), index=False)
    f4 = lambda v: '%.4f' % v  # noqa: E731
    show = lambda d: print(d.to_string(index=False, float_format=f4), '\n')  # noqa: E731
    print('standard picks reproduce the', len(KNOWN), 'known tune values (4 decimals)\n')
    if len(N):
        print('controls grid, A01 rows (topology none) at their best min_score vs a01 of the M3 grids (6-scene mean IDF1)')
        show(N)
        if not N.same.all():
            print('WARNING: the A01 rows of the controls grid differ from the M3 grids in', (~N.same).sum(), 'of', len(N),
                  'cells\n')
    print('methods: standard pick vs nested leave-one-scene-out (6-scene means; hf1 = hand-off F1 at the IDF1 pick)')
    show(M)
    print('em_bonus: the cell picked without each held-out scene, and that scene at it / at the standard pick')
    show(F)
    print('A. paired differences a - b: mean  wins-losses  sign p / Wilcoxon p (n = 6 dependent folds: descriptive only)')
    v = P.assign(v=['%+.4f %d-%d %.2f/%.2f' % t for t in zip(P.mean_diff, P.wins, P.losses, P.p_sign, P.p_wilcoxon)])
    print(v.pivot(index=['camera_set', 'setting', 'a', 'b'], columns=['metric', 'select'], values='v').to_string(), '\n')
    print("A. ours - b under both selection families: em_bonus = as selected (nested over its whole family, the rivals'\n"
          '   topology values not nested: conservative), em_bonus_abl = frozen topology (set on all 6 scenes: optimistic)')
    w = v[v.a.isin(['em_bonus', 'em_bonus_abl']) & v.b.str.fullmatch('a01|.*_bonus(_lo)?')]
    print(w.pivot(index=['camera_set', 'setting', 'b', 'metric'], columns=['a', 'select'], values='v').to_string(), '\n')
    print('B. each method at its pick by IDF1 and by hand-off F1 (6-scene means)')
    show(T[T.point != 'curve'].drop(columns='min_score'))
    print('B. gate vs bonus per topology (verdicts: see the docstring; gate and bonus at their IDF1 picks; hfpick = the bonus\n'
          '   cell with the best hand-off F1; curve = the bonus min_score curve at its IDF1 pick; *_hf1>=gate = the best bonus\n'
          '   IDF1 with hand-off F1 not below that of the gate, on that curve / over all bonus cells)')
    nc = [c for c in S if c.startswith('nested')]
    show(S.drop(columns=nc))
    print('B. the same nested (constrained pick on the other 5 scenes, bonus - gate on the held-out scene; see the docstring).\n'
          '   verdict is found after the fact on the 6-scene means; "not worse than the gate at the same IDF1 level" is not\n'
          '   supported where nested is idf1_only / hf1_only / neither or a weak tie (weak: read the sizes and wins).\n'
          '   Gates *_gate have the thesis alpha 0.6; alpha tuned = *_gate_a (controls grid only).')
    show(S[['camera_set', 'setting', 'bonus', 'gate', 'verdict', 'idf1_cost'] + nc])
    print(pd.crosstab([S.gate.str.endswith('_a').map({False: 'alpha 0.6', True: 'alpha tuned'}).rename('gate'), S.verdict],
                      S.nested).to_string(), '\n')
    if len(C):
        print("C. same cell (ours' frozen lam / min_score): em - shuffled, 6-scene mean difference per seed")
        print(C.pivot(index='seed', columns=['camera_set', 'setting', 'topology', 'metric'], values='mean_diff')
              .to_string(float_format=f4), '\n')
        print('C. over the seeds: mean / min / max of that difference, seeds with em ahead; d_<scene> = the difference on\n'
              '   the scene averaged over the seeds, scenes_ahead = scenes where it is > 0 (em = ours at the cell)')
        show(over_seeds(C))


def selftest():
    # scene a likes lam 0.1 only: the standard pick is lam 0.1, with a held out the other two pick lam 0.2
    g = pd.DataFrame({'scene': list('abc') * 2, 'lam': [0.1] * 3 + [0.2] * 3, 'min_score': 0.5, 'idf1': [1, .2, .2, .3, .3, .3],
                      'handoff_p': 0.0, 'handoff_r': 0.0, 'handoff_f1': [0, 0, 0, .1, .2, .3]})
    p, std, nest, ps = select(g, abl.KEYS, abl.pick)
    assert (p == {'lam': 0.1, 'min_score': 0.5} and std.idf1.tolist() == [1, .2, .2]
            and [q['lam'] for q in ps.values()] == [.2, .1, .1])
    assert nest.idf1.tolist() == [.3, .2, .2] and nest.handoff_f1.tolist() == [.1, 0, 0] and list(nest.index) == list('abc')
    assert select(g, abl.KEYS, abl.pick, 'handoff_f1')[0]['lam'] == 0.2 and len(rows(g, [], p)) == 6
    z = pd.Series(0.0, index=range(6))
    r = paired(z + 1, z)
    assert (r['wins'], r['losses'], r['mean_diff']) == (6, 0, 1) and r['p_sign'] == 2 / 64 == r['p_wilcoxon']
    r = paired(pd.Series([1., 2, 3, 4, 5, -6]), z)
    assert (r['wins'], r['losses']) == (5, 1) and abs(r['p_sign'] - 14 / 64) < 1e-12 and abs(r['p_wilcoxon'] - 28 / 64) < 1e-12
    r = paired(pd.Series([1., 1, 0, 0, 0, 0]), z)   # ties are dropped
    assert (r['wins'], r['losses'], r['p_sign']) == (2, 0, 0.5)
    r = paired(z, z)
    assert r['p_sign'] == 1 and np.isnan(r['p_wilcoxon'])
    assert pairs(['em_bonus', 'a01', 'cho_bonus', 'cho_gate', 'em_shuffled_s0']) == [
        ('em_bonus', 'a01'), ('em_bonus', 'cho_bonus'), ('em_bonus', 'cho_gate'), ('cho_bonus', 'cho_gate'),
        ('em_bonus', 'em_shuffled_s0')]
    assert pairs(['em_bonus', 'em_bonus_abl', 'em_bonus_ctl', 'em_bonus_v3', 'a01', 'cho_bonus_lo', 'em_shuffled_cross_s1']) == [
        ('em_bonus', 'a01'), ('em_bonus', 'cho_bonus_lo'), ('em_bonus_abl', 'a01'), ('em_bonus_abl', 'cho_bonus_lo'),
        ('em_bonus', 'em_bonus_v3'), ('em_bonus', 'em_shuffled_cross_s1'), ('em_bonus_ctl', 'em_shuffled_cross_s1')]
    # gate with hand-off F1 0.05: only lam 0.2 reaches it on any 5 scenes; gate with 0.5: no cell does -> best hand-off F1
    gate = pd.DataFrame({'scene': list('abc'), 'lam': 0.0, 'min_score': 0.5, 'idf1': 0.25, 'handoff_p': 0.0, 'handoff_r': 0.0,
                         'handoff_f1': 0.05})
    q = {s: {'lam': 0.0, 'min_score': 0.5} for s in 'abc'}
    d, miss = constrained(g, abl.KEYS, gate, abl.KEYS, q)
    assert miss == 0 and np.allclose(d.idf1, .05) and np.allclose(d.handoff_f1, [.05, .15, .25]) and list(d.index) == list('abc')
    d, miss = constrained(g, abl.KEYS, gate.assign(handoff_f1=0.5), abl.KEYS, q)
    assert miss == 3 and np.allclose(d.idf1, .05) and np.allclose(d.handoff_f1, [-.4, -.3, -.2])
    C = pd.DataFrame({'camera_set': 'c', 'setting': 'f', 'topology': 't', 'lam': 0.1, 'min_score': 0.5, 'metric': 'idf1',
                      'em': 0.5, 'seed': [0, 1], 'd_a': [.1, .3], 'd_b': [-.2, 0.], 'mean_diff': [-.05, .15]})
    r = over_seeds(C).iloc[0]
    assert (r.seeds, r.seeds_ahead, r.scenes_ahead) == (2, 1, 1) and np.allclose([r['mean'], r['min'], r['max'], r.d_a, r.d_b],
                                                                                 [.05, -.05, .15, .2, -.1])
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    selftest() if a == ['--selftest'] else main(a[1], a[2]) if a[:1] == ['--controls'] else main()
