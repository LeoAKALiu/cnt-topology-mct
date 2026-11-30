"""M3 skeleton run: oracle camera-level topology from the history (tune) scenes, topology-only association on one
scene (GT tracklets): appearance alone (app_only, no topology), Aff_st alone (topo_only), joint (cnt.reid features),
and joint on a node-level oracle topology (nodes: GMM+BIC entry/exit nodes fitted on the history scenes, cnt.nodes),
and joint on a node-level topology inferred without labels from appearance match events (infer: A05, cnt.infer),
and the same after weak-link removal (weak: A06, cnt.weak), and A05 with overlap merge nodes (merge: A07).
Dev only: refuses test scenes while configs/m3_oracle.yaml is a draft.

Usage: PYTHONPATH=src python -P scripts/m3_oracle_topo_only.py [scene=s01] [config=m3_oracle.yaml, path under configs/]
Per camera set: oracle edges vs the scene's own GT reference edges, gating retention/reduction against the fixed
unpruned candidate set, hand-off P/R/F1 and global IDF1 of the Hungarian assignment on time scores alone.
"""
import os, sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2_reference_topology import load, topo  # noqa: E402
from cnt import ROOT, assoc, evaluate, infer, nodes, reid, tracklets, weak  # noqa: E402
from cnt.runlog import Run  # noqa: E402

FPS = 23


def variants(tr, tp, trn, tpn, feat, cfg):
    """(name, tracklets, topology, assoc kwargs) of the T05 A-groups run here: A01 app_only, A02 topo_only, A03 joint
    (camera level), A04 nodes (node level, tracklets labelled by cnt.nodes, scored like A03)."""
    j = {'feat': feat, 'alpha': cfg['alpha']}
    return [('app_only', tr, None, {'feat': feat, 'alpha': 1.0, 'reentry': cfg.get('reentry', False), 'overlap': cfg.get('overlap', False)}), ('topo_only', tr, tp, {}), ('joint', tr, tp, j),
            ('nodes', trn, tpn, j)]


def load_ep(scene):
    """GT tracklets with box-centre endpoints (cnt.nodes.endpoints) and the scene's clean GT rows (ignore dropped)."""
    d = pd.read_csv(os.path.join(ROOT, 'data', 'derived', scene, 'gt_clean.csv'))
    d = d[~d.ignore]
    return nodes.endpoints(load(scene), d), d


def run_scene(scene, sp, gtc, cfg, metrics):
    """All A-groups on one scene; fills metrics (dict) and returns (GT boxes, tracklets, {camera set: {variant: pid}})."""
    hist = [s.split('/')[1] for s in sp['scenes'][cfg['history']]]
    tr, d = load_ep(scene)
    pids = {}
    assert cfg['reid_model'] == reid.MODEL
    feat = reid.load(scene)
    rows, _ = tracklets.label_rows(d, scene, gtc['tracklet_gap'])
    gt = rows.rename(columns={'gid': 'id'})
    hist_ep = [load_ep(s)[0] for s in hist]
    gms = nodes.fit(hist_ep)   # per camera, independent of the camera set
    hist_n, trn = [nodes.label(gms, h) for h in hist_ep], nodes.label(gms, tr)
    metrics['n_nodes'] = {c: int(g.n_components) for c, g in gms.items()}
    print('nodes per camera', metrics['n_nodes'])
    for cs, cams in sp['camera_sets'].items():
        pids[cs] = {}
        r = cfg.get('reentry', False)   # v6: same-camera re-entry (self-edges / same-camera events); off = thesis (v5)
        o = cfg.get('overlap', False)   # v7: overlap hand-offs for A01-A06 (signed edges / overlap events); off = thesis
        tp = assoc.fit(topo(hist_ep, cams, self_loops=r, overlap=o)['pairs'], cfg)
        tpn = assoc.fit(topo(hist_n, cams, nodes=True, self_loops=r, overlap=o)['pairs'], cfg)
        a5 = cfg['infer'][cs]   # A05: no gid; tau_sim / max gap chosen on tune (scripts/m3_tune_a05.py)
        hc = [h[h.cam.isin(cams)].reset_index(drop=True) for h in hist_n]
        cands = [infer.candidates(h, reid.load(s), FPS, a5['tau_sim'], overlap=o, reentry=r) for h, s in zip(hc, hist)]
        tpi = assoc.fit(infer.pairs(cands, a5['tau_sim'], a5['max_gap_s']), {**cfg, 'min_trans': cfg['tau_freq'] + 1})
        # A06: weak-link removal on the A05 edges (cnt.weak; theta_rel chosen on tune, scripts/m3_tune_a06.py)
        tpw = weak.prune(tpi, weak.reliability(tpi, hc, FPS, cfg['tau_freq'], a5['max_gap_s']), cfg['weak'][cs]['theta_rel'])
        # A07: A05 + overlap events (merge nodes = signed edges, cnt.infer overlap=True); no new parameter; = A05 when o
        tpm = assoc.fit(infer.pairs([infer.candidates(h, reid.load(s), FPS, a5['tau_sim'], overlap=True, reentry=r) for h, s in zip(hc, hist)],
                                    a5['tau_sim'], a5['max_gap_s']), {**cfg, 'min_trans': cfg['tau_freq'] + 1})
        ref = topo([tr], cams, overlap=o)   # same transition definition as the oracle (self-edges excluded below)
        cand = evaluate.unpruned_candidates(tr, cams)
        metrics[cs] = {'n_oracle_edges': len(tp), 'edges_vs_scene_reference': evaluate.edge_prf([e for e in tp if e[0] != e[1]], ref['edges']),
                           'n_oracle_node_edges': len(tpn),
                           'node_edges_as_camera_edges_vs_scene_reference': evaluate.edge_prf(
                               sorted({(a.split('#')[0], b.split('#')[0]) for a, b in tpn} - {(c, c) for c in cams}), ref['edges']),
                           'n_infer_edges': len(tpi), 'infer_edges_vs_oracle_node_edges': evaluate.edge_prf(list(tpi), list(tpn)),
                           'n_weak_edges': len(tpw), 'weak_edges_vs_oracle_node_edges': evaluate.edge_prf(list(tpw), list(tpn)),
                           'n_merge_edges': len(tpm), 'n_merge_signed_edges': sum(e.signed for e in tpm.values())}
        for lvl, tt, top in [('gating', tr, tp), ('gating_nodes', trn, tpn), ('gating_infer', trn, tpi),
                             ('gating_weak', trn, tpw), ('gating_merge', trn, tpm)]:
            t = tt[tt.cam.isin(cams)].reset_index(drop=True)
            idx = pd.Series(np.arange(len(t)), t.tracklet_id)
            metrics[cs][lvl] = evaluate.gating(cand, assoc.gate(top, t, FPS)[idx[cand.a].to_numpy(), idx[cand.b].to_numpy()] > 0)
        g = metrics[cs]
        print(cs, 'edges', len(tp), 'edge F1 vs scene ref %.3f' % g['edges_vs_scene_reference']['f1'], '| node edges', len(tpn),
              '| retention cam %.3f node %.3f' % (g['gating']['true_match_retention'], g['gating_nodes']['true_match_retention']),
              '| reduction cam %.4f node %.4f' % (g['gating']['candidate_reduction'], g['gating_nodes']['candidate_reduction']))
        print('   inferred edges', len(tpi), '| vs oracle node edges P %.3f R %.3f' % (
            g['infer_edges_vs_oracle_node_edges']['precision'], g['infer_edges_vs_oracle_node_edges']['recall']),
              '| retention %.3f reduction %.4f' % (g['gating_infer']['true_match_retention'], g['gating_infer']['candidate_reduction']))
        print('   after weak-link removal', len(tpw), '| vs oracle node edges P %.3f R %.3f' % (
            g['weak_edges_vs_oracle_node_edges']['precision'], g['weak_edges_vs_oracle_node_edges']['recall']),
              '| retention %.3f reduction %.4f' % (g['gating_weak']['true_match_retention'], g['gating_weak']['candidate_reduction']))
        print('   with merge nodes', len(tpm), 'edges, signed', g['n_merge_signed_edges'],
              '| retention %.3f reduction %.4f' % (g['gating_merge']['true_match_retention'], g['gating_merge']['candidate_reduction']))
        w, j = (cfg['w_p'], cfg['w_t']), {'feat': feat, 'alpha': cfg['alpha']}
        for var, tv, top, kw in variants(tr, tp, trn, tpn, feat, cfg) + [('infer', trn, tpi, j), ('weak', trn, tpw, j),
                                                                          ('merge', trn, tpm, j)]:
            ids = assoc.associate(tv, top, cams, FPS, w=w, min_score=cfg.get('min_score', {}).get(cs, {}).get(var, 0.0), **kw)
            pid = pd.Series(tr.tracklet_id.values, tr.tracklet_id).where(~tr.tracklet_id.isin(ids.index).values)
            pid = pid.fillna(ids.astype(str))  # tracklets outside the camera set keep their own id (not evaluated)
            pids[cs][var] = pid
            m = evaluate.id_measures(gt, gt.assign(id=gt.tracklet_id.map(pid)), cams=cams)
            h = evaluate.handoff_prf(tr, pid, cams=cams)
            metrics[cs][var] = {'handoff': h, 'global': m['global']}
            print('  ', var, '| handoff P %.3f R %.3f F1 %.3f (non-overlap R %.3f)' % (
                h['precision'], h['recall'], h['f1'], h['recall_nonoverlap']), '| global IDF1 %.4f' % m['global']['idf1'])
    return gt, tr, pids


def main(scene='s01', cfg_name='m3_oracle.yaml'):
    y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731
    sp, gtc, cfg = y('splits.yaml'), y('gt_clean.yaml'), y(cfg_name)
    role = next(k for k, v in sp['scenes'].items() if any(s.endswith('/' + scene) for s in v))
    if role == 'test' and 'draft' in cfg['version']:
        sys.exit('draft config: test scenes are not evaluated')
    hist = [s.split('/')[1] for s in sp['scenes'][cfg['history']]]
    conf = {'scene': scene, 'history': hist, 'splits': sp['version'], 'gt_clean': gtc['version'], **cfg}
    with Run(f"m3_oracle_topo_only_{scene}_{cfg['version']}", conf, f'manifests/{scene}_rgb_gt.sha256',
             experiment_group='M3-skeleton', stage='M3', gt_version=gtc['version'], evaluator_version='cnt.evaluate',
             evaluation_fps='23') as run:
        run_scene(scene, sp, gtc, cfg, run.metrics)


if __name__ == '__main__':
    main(*sys.argv[1:3])
