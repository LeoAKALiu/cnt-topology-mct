"""M4 run on one scene: unsupervised topology methods learned from the history (tune) scenes, GT tracklets.
Methods so far: cho (Cho et al. 2019, cnt.cho; chow = the same with the config's cho_wide values, a sensitivity row,
mandatory from m4-v5: the test bootstrap's PAIRS hold it); lin_all / lin_gt (Lin et al. 2024, cnt.lin, all-pairs / GT
adjacency: scripts/m4_tune_lin.adjacency); em_full / em_plain (ours, scripts/m4_em.py: pseudo-label EM topology, bonus
scoring; full = re-entry + overlap hand-offs as M3 v7, plain = both off as Cho / Lin).
Test scenes: only with a frozen (non-draft) config that has the section 'controls', i.e. after the pre-registration.
For em_*, the candidate set is A01's (bonus scoring gates nothing): 'gating' is the coverage of the inferred node edges
(pairs that receive a bonus), 'candidates' that of the A01 candidate set; 'history_purity' is the pairwise precision /
recall of the final pseudo identities on the history scenes against GT (diagnostic, never used for learning).
Control rows: only with a config section 'controls' (configs/m4_v5_draft.yaml; without it the method rows above), per
camera set {row: values}, every value from the config. <setting> = a key of em_settings:
  a00                         zero association (every tracklet its own id)
  a01_<setting>               appearance only (M3 A01; min_score)
  oracle|em_gate_<setting>    A04 gate scoring alpha*cos + (1-alpha)*Aff_st on the topology's edges only (alpha, min_score);
                              oracle = GT identities of the history, M3 A04 procedure (reads GT; reference);
                              alpha = the thesis value, never tuned (oracle_gate_full = M3 A04)
  oracle|em_gatea_<setting>   the same gate, alpha tuned jointly with min_score (the tuning the bonus weight lam got)
  oracle|cho|lin_all|lin_gt_bonus_<setting>   bonus scoring exactly as scripts/m4_ablate.py: cos on every A01 candidate
                              pair + lam * g on the topology's edges, g = Aff_st / Cho window / Lin KDE over its peak
                              (lam, min_score); em + bonus = the em_<setting> rows
  'gating' = coverage of the topology's edges, 'candidates' = coverage of the pairs with a score.
Config key cho_wide (optional, from m4-v5): Cho once more with these values over cho_fixed (report 11.9: bin_s 3 s, the
paper gives no bin), everything else as cho -> row chow (min_score in the min_score section) and the control rows
chow_bonus_<setting>; sensitivity rows, picked on reports/CHOW (scripts/m4_controls.py --cho-wide).

Usage: PYTHONPATH=src python -P scripts/m4_run.py [scene=s01] [config=m4.yaml, path under configs/] [history=s10,s11,...]
       PYTHONPATH=src python -P scripts/m4_run.py --check-picks <config> | --selftest
Config key sync_jitter {max_frames, seed} (sensitivity runs only, scripts/m4_history.py loo): see jitter().
history: the scenes the zones and every topology (Cho, Lin, ours, oracle) are learned from; default all scenes of the
config's history split; it must not hold the evaluated scene.
--check-picks: the controls values against the picks recomputed from the tune grids (picks()).
Per camera set and method: camera links vs the oracle camera edges of the same history (GT transitions, overlap
included, >= min_trans, p >= p_min, self-edges excluded; scripts/m4_tune_cho.oracle_edges) and vs the scene's own GT
reference edges; gating retention / reduction against the fixed unpruned candidate set; hand-off P/R/F1 and global
IDF1 of the Hungarian assignment (pairs below min_score dropped).
"""
import glob, os, sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2_reference_topology import topo  # noqa: E402
from m3_oracle_topo_only import load_ep  # noqa: E402
from m4_ablate import Scaled, bonus, pick, y  # noqa: E402
from m4_controls import GRID_BONUS, best  # noqa: E402
from m4_tune_cho import oracle_edges  # noqa: E402
from m4_tune_lin import adjacency  # noqa: E402
from m4_em import fit as em_fit, options, purity, scores as em_scores  # noqa: E402
from cnt import ROOT, assoc, cho, evaluate, lin, nodes, reid, tracklets  # noqa: E402
from cnt.runlog import Run  # noqa: E402

FPS = 23
GRID = 'm4_ablate_grid_m4-v4.csv'   # reports/: tune grid the oracle / em / cho / lin control rows are picked from
CONTROLS = 'm4_controls_grid_m4-v4.csv'   # reports/: scripts/m4_controls.py, gate alpha grid + cho / lin bonus at low lam
CHOW = 'm4_controls_chow_grid_m4-v4.csv'   # reports/: scripts/m4_controls.py --cho-wide, Cho with cfg['cho_wide']
VAL = ['idf1', 'handoff_p', 'handoff_r', 'handoff_f1']
A01 = {'full': ('m3_oracle.yaml', 'm3_tune_min_score_grid_m3-oracle-v7-draft.csv'),   # setting -> frozen M3 config, its
       'plain': ('ablation/m3_oracle_v5.yaml', 'm3_tune_min_score_grid.csv')}         # tune grid (reports/)


def parse(name):
    """control row -> (topology, scoring, setting): lin_all_bonus_full -> ('lin_all', 'bonus', 'full'),
    a01_plain -> ('a01', None, 'plain'), a00 -> ('a00', None, None). Scoring gatea = gate with a tuned alpha."""
    if name == 'a00':
        return name, None, None
    kind, sn = name.rsplit('_', 1)
    top, sc = (kind, None) if kind == 'a01' else kind.rsplit('_', 1)
    assert sc in (None, 'bonus') or (sc in ('gate', 'gatea') and top in ('oracle', 'em')), name   # Cho / Lin gate = cho, lin_*
    return top, sc, sn


def fit_nodes(hist_ep):
    """cnt.nodes.fit on the cameras with >= 2 history tracklets (fewer: no GMM can be fitted; nodes.label then gives
    the camera one node). Drops nothing on the full tune history."""
    n = pd.concat(hist_ep).cam.value_counts()
    return nodes.fit([h[h.cam.isin(n.index[n > 1])] for h in hist_ep])


def jitter(t, scene, j):
    """tracklets with every camera's clock shifted by its own offset, uniform in +-j['max_frames'] frames, drawn per
    (j['seed'], scene): a synchronisation error between cameras that differs from recording to recording. j None: t."""
    if not j:
        return t
    cams = sorted(t.cam.unique())
    off = np.random.default_rng([j['seed'], int(scene[1:])]).integers(-j['max_frames'], j['max_frames'] + 1, len(cams))
    o = t.cam.map(dict(zip(cams, off))).to_numpy()
    return t.assign(f_start=t.f_start + o, f_end=t.f_end + o)


def run_scene(scene, sp, gtc, m3, cfg, metrics, hist=None):
    """Fills metrics; -> (GT boxes, tracklets, {camera set: {row: pid}}) as scripts/m3_oracle_topo_only.run_scene.
    hist: history scenes (default: all of the config's history split)."""
    hist = hist or [s.split('/')[1] for s in sp['scenes'][cfg['history']]]
    assert 'cho_wide' not in cfg or all('chow' in ms for ms in cfg['min_score'].values()), 'cho_wide without min_score.chow'
    tr, d = load_ep(scene)
    gt = tracklets.label_rows(d, scene, gtc['tracklet_gap'])[0].rename(columns={'gid': 'id'})
    hist_ep = [load_ep(s)[0] for s in hist]
    gms = fit_nodes(hist_ep)
    j = cfg.get('sync_jitter')   # sensitivity only: what every method sees; GT pairs / references keep the true times
    hn, trn = [jitter(nodes.label(gms, h), s, j) for h, s in zip(hist_ep, hist)], jitter(nodes.label(gms, tr), scene, j)
    hf, feat = [reid.load(s) for s in hist], reid.load(scene)
    w, pids = (m3['w_p'], m3['w_t']), {}
    for cs, cams in sp['camera_sets'].items():
        hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hn]
        t = trn[trn.cam.isin(cams)].reset_index(drop=True)
        ref_h, ref_s = oracle_edges(hist_ep, cams, m3), topo([tr], cams, overlap=True)['edges']
        cand = evaluate.unpruned_candidates(tr, cams)
        idx = pd.Series(np.arange(len(t)), t.tracklet_id)
        X = feat.loc[t.tracklet_id].to_numpy()
        cover = lambda K: evaluate.gating(cand, K[idx[cand.a].to_numpy(), idx[cand.b].to_numpy()])  # noqa: E731
        cam_links = lambda tp: {(a.split('#')[0], b.split('#')[0]) for a, b in tp} - {(c, c) for c in cams}  # noqa: E731
        tops = {}   # for the control rows: topology (, setting) -> (camera links, node edges, Aff_st weights)

        def report(name, links, n_zones, G, S, extra, thr=None):
            ids = assoc.link(t, S, cfg['min_score'][cs][name] if thr is None else thr)
            pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
            pid = pids.setdefault(cs, {})[name] = pid.fillna(ids.astype(str))
            m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)['global']
            h = evaluate.handoff_prf(tr, pid, cams=cams)
            g = metrics.setdefault(cs, {})[name] = {
                'n_cam_links': len(links), 'n_zone_links': n_zones,
                'cam_links_vs_history_oracle': evaluate.edge_prf(list(links), ref_h),
                'cam_links_vs_scene_reference': evaluate.edge_prf(list(links), ref_s),
                'gating': cover(G), 'handoff': h, 'global': m, **extra}
            print(cs, name, '| cam links %d (vs history oracle P %.3f R %.3f) zone links %d | retention %.3f reduction %.4f'
                  % (len(links), g['cam_links_vs_history_oracle']['precision'], g['cam_links_vs_history_oracle']['recall'],
                     n_zones, g['gating']['true_match_retention'], g['gating']['candidate_reduction']),
                  '| handoff P %.3f R %.3f F1 %.3f | global IDF1 %.4f' % (h['precision'], h['recall'], h['f1'], m['idf1']))

        links, zones, log = cho.infer(hc, hf, FPS, {**cfg['cho_fixed'], **cfg['cho'][cs]})
        G = assoc.gate(zones, t, FPS) > 0
        tops['cho'] = (links, zones, None)
        report('cho', links, len(zones), G, G * cho.sim(X), {'n_iter': len(log), 'links': {
            f'{a}->{b}': {k: v[k] for k in ['n', 'mu', 'sigma', 'E', 'conf', 'window', 'iter']} for (a, b), v in links.items()}})
        if 'cho_wide' in cfg:
            links, zones, log = cho.infer(hc, hf, FPS, {**cfg['cho_fixed'], **cfg['cho'][cs], **cfg['cho_wide']})
            G = assoc.gate(zones, t, FPS) > 0
            tops['chow'] = (links, zones, None)
            report('chow', links, len(zones), G, G * cho.sim(X), {'n_iter': len(log)})
        for an, pairs in adjacency(cams, hist_ep, m3).items():
            lc = {**cfg['lin_fixed'], **cfg['lin'][cs][an]}
            zones, links = lin.infer(hc, hf, FPS, lc, pairs)
            G = assoc.gate(zones, t, FPS)
            tops[f'lin_{an}'] = (links, zones, None)
            report(f'lin_{an}', links, len(zones), G > 0, (G > 0) * (X @ X.T + lc['eps'] * G),
                   {'n_adjacent_pairs': len(pairs), 'links': {f'{a}->{b}': v for (a, b), v in links.items()}})
        for sn, st in cfg['em_settings'].items():
            e = cfg['em'][cs][sn]
            ec = {**m3, **st, **options(e)}
            tp, ids = em_fit([h.assign(gid=-1) for h in hn], hf, cams, ec, e['s0'], e['s0'], e['n_iter'], e['lam'])[-1]
            _, S = em_scores(t, tp, cams, feat, ec, e['lam'])
            E = assoc.scores(t, tp, cams, FPS, None, None, (ec['w_p'], ec['w_t']))[1] > 0
            cl = cam_links(tp)
            tops['em', sn] = (cl, tp, w)
            pur = [purity(i, h.set_index('tracklet_id').gid) for i, h in zip(ids, hn)]
            report(f'em_{sn}', cl, len(tp), E, S, {
                'n_self_edges': sum(a.split('#')[0] == b.split('#')[0] for a, b in tp),
                'candidates': cover(S > 0),
                'history_purity': {k: float(np.mean([q[k] for q in pur])) for k in ['precision', 'recall']}})

        A = {}   # A01 scores per setting
        for name, c in cfg.get('controls', {}).get(cs, {}).items():
            top, sc, sn = parse(name)
            if top == 'a00':
                Z = np.zeros((len(t), len(t)))
                report(name, (), 0, Z, Z, {}, 0.0)
                continue
            st = cfg['em_settings'][sn]
            if sn not in A:
                A[sn] = assoc.scores(t, None, cams, FPS, feat, 1.0, reentry=st['reentry'], overlap=st['overlap'])[1]
            if top == 'oracle' and (top, sn) not in tops:   # GT identities of the history, as M3 A04 / m4_ablate
                tp = assoc.fit(topo(hn, cams, nodes=True, self_loops=st['reentry'], overlap=st['overlap'])['pairs'], {**m3, **st})
                tops[top, sn] = (cam_links(tp), tp, w)
            # a01 = bonus on an empty topology: what every bonus row falls back to when its topology has no edges
            links, tp, tw = ((), {}, None) if top == 'a01' else tops[top] if top in tops else tops[top, sn]
            g = assoc.gate({k: Scaled(v) for k, v in tp.items()} if top.startswith('lin') else tp, t, FPS, tw)
            S = (assoc.scores(t, tp, cams, FPS, feat, c['alpha'], tw)[1] if sc in ('gate', 'gatea') else
                 bonus(A[sn], g, c.get('lam', 0.0)))
            report(name, links, len(tp), g > 0, S, {'candidates': cover(S > 0)}, c['min_score'])
    return gt, tr, pids


def controls_grid(f=CONTROLS):
    """reports/f (CONTROLS or CHOW), or None while it is absent or incomplete: a (tune scene, camera set) job not written
    yet, jobs of unequal size (read during a rewrite) or a NaN value."""
    sp = y('splits.yaml')
    try:
        g = pd.read_csv(os.path.join(ROOT, 'reports', f))
    except (OSError, ValueError):   # absent, or read while scripts/m4_controls.py rewrites it
        return None
    n = g.groupby(['scene', 'camera_set']).size()
    ok = set(n.index) == {(s.split('/')[1], cs) for s in sp['scenes']['tune'] for cs in sp['camera_sets']}
    return g if ok and n.nunique() == 1 and g[['min_score', *VAL]].notna().all(axis=None) else None


def picks(cfg, m3):
    """{camera set: {control row: values}} recomputed from the tune grids: max mean IDF1 over the 6 tune scenes, ties ->
    smaller alpha / lam, then smaller min_score (m4_controls.best = m4_ablate.pick).
    gate, oracle bonus: reports/GRID (gate: its alpha = m3 alpha). gatea: the gate rows of GRID + those of reports/CONTROLS,
    alpha and min_score jointly. cho / lin bonus: GRID with min_score on GRID_BONUS + the low-lam rows of CONTROLS.
    CONTROLS only when complete (controls_grid()), else GRID alone. a01: same rule on the M3 tune grid of the setting (A01).
    chow bonus: reports/CHOW. The raw chow row's min_score is checked in check_picks()."""
    R = lambda f: pd.read_csv(os.path.join(ROOT, 'reports', f))  # noqa: E731
    ab, ct, out = R(GRID).assign(alpha=m3['alpha']), controls_grid(), {}
    print('picks: gatea and cho / lin bonus rows from', GRID,
          f'+ {CONTROLS}' if ct is not None else f'only ({CONTROLS} absent or incomplete)')
    for cs, rows in cfg.get('controls', {}).items():
        for name in rows:
            top, sc, sn = parse(name)
            if top == 'a00':
                p = {}
            elif top == 'a01':
                g = R(A01[sn][1])
                p = {'min_score': pick(g[(g.camera_set == cs) & (g.variant == 'app_only')].assign(lam=0.0))['min_score']}
                frozen = y(A01[sn][0])['min_score'][cs]['app_only']
                if frozen != p['min_score']:
                    print(f'{cs} {name}: frozen {A01[sn][0]} app_only {frozen} != pick {p} of {A01[sn][1]}')
            elif top == 'chow':
                g = controls_grid(CHOW)
                if g is None:
                    sys.exit(f'{CHOW} absent or incomplete: run scripts/m4_controls.py --cho-wide <config> to the end')
                p = best(g[(g.camera_set == cs) & (g.setting == sn) & (g.scoring == 'bonus')], ['lam'])[0]
            else:
                q = lambda g: g[(g.camera_set == cs) & (g.setting == sn) & (g.topology == top) &  # noqa: E731
                                (g.scoring == ('bonus' if sc == 'bonus' else 'gate'))]
                g = q(ab)
                if ct is not None and sc == 'gatea':
                    g = pd.concat([g, q(ct)])
                elif ct is not None and sc == 'bonus' and top != 'oracle':
                    g = pd.concat([g[g.min_score.isin(GRID_BONUS)], q(ct)])
                p = best(g, ['lam' if sc == 'bonus' else 'alpha'])[0]
            out.setdefault(cs, {})[name] = p
    return out


def check_picks(cfg_name=None):
    if cfg_name is None:
        sys.exit('usage: m4_run.py --check-picks <config, path under configs/>')
    cfg = y(cfg_name)
    want = picks(cfg, y('m3_oracle.yaml'))
    bad = [(cs, n, c, want[cs][n]) for cs, rows in cfg.get('controls', {}).items() for n, c in rows.items() if c != want[cs][n]]
    if 'cho_wide' in cfg:   # raw chow row: min_score = max mean tune IDF1, ties -> smaller, as cho's (m4_tune_cho)
        g = controls_grid(CHOW)
        if g is None:
            sys.exit(f'{CHOW} absent or incomplete: run scripts/m4_controls.py --cho-wide <config> to the end')
        for cs, ms in cfg['min_score'].items():
            p = {'min_score': best(g[(g.camera_set == cs) & (g.scoring == 'raw')], ['lam'])[0]['min_score']}
            bad += [(cs, 'chow', ms.get('chow'), p)] * (ms.get('chow') != p['min_score'])
        rec = sorted(glob.glob(os.path.join(ROOT, 'runs', '*_m4_controls_chow_m4-v4', 'config.yaml')))   # the grid's own values
        made = yaml.safe_load(open(rec[-1], encoding='utf-8')) if rec else {}
        for k in ['cho_wide', 'cho_fixed', 'cho']:
            bad += [('grid', k, cfg[k], made.get(k))] * (cfg[k] != made.get(k))
    for b in bad:
        print('%s %s: config %s != grid pick %s' % b)
    print('%s controls: %d rows, %d differ from the grid picks' % (cfg['version'], sum(map(len, want.values())), len(bad)))
    sys.exit(1 if bad else 0)


def main(scene='s01', cfg_name='m4.yaml', hist=None):
    sp, gtc, m3, cfg = y('splits.yaml'), y('gt_clean.yaml'), y('m3_oracle.yaml'), y(cfg_name)
    role = next(k for k, v in sp['scenes'].items() if any(s.endswith('/' + scene) for s in v))
    if role == 'test' and ('draft' in cfg['version'] or 'controls' not in cfg):   # before any data is read
        sys.exit('test scene: only the frozen config with controls (after the pre-registration)')
    pool = [s.split('/')[1] for s in sp['scenes'][cfg['history']]]
    hist = hist.removeprefix('history=').removeprefix('hist=').split(',') if hist else None
    assert scene not in (hist or pool), f'{scene} is in its own history {hist or pool}: pass history=...'
    assert hist is None or (set(hist) <= set(pool) and len(set(hist)) == len(hist)), hist
    conf = {'scene': scene, 'history': pool, 'splits': sp['version'], 'gt_clean': gtc['version'],
            'oracle_ref': {k: m3[k] for k in ['min_trans', 'p_min', 'k']}, **cfg}
    if hist:
        conf['history_scenes'] = hist
    with Run(f"m4_run_{scene}_{cfg['version']}" + ('_hist-' + '+'.join(hist) if hist else ''), conf,
             f'manifests/{scene}_rgb_gt.sha256', experiment_group='M4', stage='M4', gt_version=gtc['version'],
             evaluator_version='cnt.evaluate', evaluation_fps='23') as run:
        run_scene(scene, sp, gtc, m3, cfg, run.metrics, hist)


def selftest():
    # sync jitter: one offset per camera, same shift for start and end, reproducible per (seed, scene); None = unchanged
    tj = pd.DataFrame({'cam': ['c01', 'c01', 'c02'], 'f_start': [0, 50, 10], 'f_end': [20, 60, 30]})
    a, b = jitter(tj, 's10', {'max_frames': 23, 'seed': 0}), jitter(tj, 's11', {'max_frames': 23, 'seed': 0})
    d = (a.f_start - tj.f_start).to_numpy()
    assert d[0] == d[1] and (abs(d) <= 23).all() and ((a.f_end - a.f_start) == (tj.f_end - tj.f_start)).all()
    assert a.equals(jitter(tj, 's10', {'max_frames': 23, 'seed': 0})) and not a.equals(b) and jitter(tj, 's10', None) is tj
    # Cho zone windows through cnt.assoc.gate: a (exit c01#0) -> b (entry c02#1) 5 s later is kept, c (10 s) is not
    t = pd.DataFrame({'tracklet_id': ['a', 'b', 'c'], 'cam': ['c01', 'c02', 'c02'], 'f_start': [0, 215, 330],
                      'f_end': [100, 300, 400], 'n_start': ['c01#1', 'c02#1', 'c02#1'], 'n_end': ['c01#0', 'c02#0', 'c02#0']})
    G = assoc.gate({('c01#0', 'c02#1'): cho.WindowEdge(3, 7)}, t, FPS) > 0
    assert G.sum() == 1 and G[0, 1]
    ids = assoc.link(t, G * cho.sim(np.eye(3)[[0, 0, 0]]), 0.5)
    assert ids['a'] == ids['b'] != ids['c']
    # control rows: names; a00 (no score) links nothing; bonus on an empty topology = A01
    assert [parse(n) for n in ['a00', 'a01_plain', 'em_gate_full', 'oracle_gatea_plain', 'lin_all_bonus_full',
                               'chow_bonus_plain']] == [
        ('a00', None, None), ('a01', None, 'plain'), ('em', 'gate', 'full'), ('oracle', 'gatea', 'plain'),
        ('lin_all', 'bonus', 'full'), ('chow', 'bonus', 'plain')]
    assert assoc.link(t, np.zeros((3, 3)), 0.0).nunique() == 3
    A = assoc.scores(t, None, None, FPS, pd.DataFrame(np.eye(3)[[0, 0, 1]], index=t.tracklet_id), 1.0)[1]
    assert A[0, 1] == 1 and (bonus(A, assoc.gate({}, t, FPS, None), 0.2) == A).all()
    # zones on a short history: c01 has one tracklet -> no GMM, one node; c02 is fitted
    h = pd.DataFrame({'cam': ['c01'] + ['c02'] * 4, 'sx': [0., 0, 3, 50, 54], 'sy': [0., 0, 2, 1, 5],
                      'ex': [9., 50, 53, 1, 4], 'ey': [0., 3, 0, 2, 6]})
    gms = fit_nodes([h])
    assert set(gms) == {'c02'} and set(nodes.label(gms, h).n_start[:1]) == {'c01#0'}
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    selftest() if a == ['--selftest'] else check_picks(*a[1:2]) if a[:1] == ['--check-picks'] else main(*a[:3])
