"""M4 test table (P-cross, test scenes) from the saved m4_run records only; no recomputation.

Usage: PYTHONPATH=src python -P scripts/m4_test_table.py [version=that of configs/m4.yaml] [scenes=the test scenes]
       PYTHONPATH=src python -P scripts/m4_test_table.py --selftest
scenes: comma separated override, e.g. s01 (dev). The output is then named after the scenes, so it cannot pass for the test table.
Reads runs/*_m4_run_<scene>_<version>/metrics.json (full history; history-subset records end in _hist-... and do not
match). Rows (column 'group', as in the M3 tables) = every row scripts/m4_run.py wrote. Per scene and pooled over the
scenes exactly as scripts/m3_test_table.py (its pooled is imported): global IDF1 = 2*sum(IDTP) / (sum(n_gt) + sum(n_pred));
hand-off P from summed (predicted pairs that are GT pairs) / predicted pairs, R from summed (GT pairs joined by the
prediction) / GT pairs; the two hit counts differ (cnt.evaluate.handoff_prf).
Writes reports/m4_test_<version>.csv, or reports/m4_test_<version>_<scenes joined by +>.csv with a scenes override.
"""
import contextlib, glob, io, json, os, sys, tempfile

import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_test_table import pooled  # noqa: E402
from cnt import ROOT  # noqa: E402

y = lambda n: yaml.safe_load(open(os.path.join(ROOT, 'configs', n), encoding='utf-8'))  # noqa: E731


def scene_list(arg, sp):
    """-> (scenes, file tag): the test scenes and '' by default, an override and '_<scenes joined by +>'."""
    test = [x.split('/')[1] for x in sp['scenes']['test']]
    s = arg.split(',') if arg else test
    return s, '' if s == test else '_' + '+'.join(s)


def scene_rows(scene, m, css):
    """m: metrics of one m4_run record -> one dict per (camera set, row); counts as scripts/m3_test_table.rows."""
    out = []
    for cs in css:
        for g, r in m[cs].items():
            h, gl = r['handoff'], r['global']
            out.append({'scene': scene, 'camera_set': cs, 'group': g, 'idtp': gl['idtp'], 'n_gt': gl['n_gt'],
                        'n_pred': gl['n_pred'], 'idf1': gl['idf1'], 'h_tp': round(h['precision'] * h['n_pred_pairs']),
                        'h_pred': h['n_pred_pairs'], 'h_hit': round(h['recall'] * h['n_gt_pairs']), 'h_gt': h['n_gt_pairs'],
                        'handoff_f1': h['f1'], 'handoff_p': h['precision'], 'handoff_r': h['recall']})
    return out


def rows(version, scenes, css, root=ROOT):
    out = []
    for s in scenes:
        (p,) = glob.glob(os.path.join(root, 'runs', f'*_m4_run_{s}_{version}', 'metrics.json'))
        out += scene_rows(s, json.load(open(p, encoding='utf-8')), css)
    d = pd.DataFrame(out)
    assert (d.groupby(['camera_set', 'group']).size() == len(scenes)).all(), 'rows differ between scenes'   # pooled sums
    # a failed run also leaves a metrics.json: a row missing from one camera set in every scene must not pass
    assert (d.groupby('group').size() == len(scenes) * len(css)).all(), 'rows differ between camera sets'
    return d


def main(version=None, scenes=None, root=ROOT):
    sp = y('splits.yaml')
    version = version or y('m4.yaml')['version']
    scenes, tag = scene_list(scenes, sp)
    d = rows(version, scenes, sp['camera_sets'], root)
    p = pooled(d).assign(scene='pooled')
    out = pd.concat([d, p], ignore_index=True)
    out.to_csv(os.path.join(root, 'reports', f'm4_test_{version}{tag}.csv'), index=False)
    t = out.pivot_table(index=['camera_set', 'group'], columns='scene', values='idf1').round(4)
    print(t.to_string())
    print(p[['camera_set', 'group', 'handoff_p', 'handoff_r', 'handoff_f1']].round(3).to_string(index=False))


def selftest():
    sp = y('splits.yaml')
    assert scene_list(None, sp) == (['s14', 's17', 's19'], '') and scene_list('s01,s10', sp) == (['s01', 's10'], '_s01+s10')
    rec = lambda tp, n, p, r, hp, hg: {  # noqa: E731
        'global': {'idtp': tp, 'n_gt': n, 'n_pred': n, 'idf1': 2 * tp / (2 * n)},
        'handoff': {'precision': p, 'recall': r, 'f1': 2 * p * r / (p + r) if p + r else 0.0, 'n_pred_pairs': hp,
                    'n_gt_pairs': hg}}
    fake = {'sA': {'a00': rec(1, 2, 0.0, 0.0, 0, 2), 'em_full': rec(1, 2, 0.5, 0.5, 2, 2)},
            'sB': {'a00': rec(3, 4, 0.0, 0.0, 0, 2), 'em_full': rec(3, 4, 0.0, 0.5, 0, 2)}}
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, 'reports'))
        # decoys that must not match: a history-subset record and a longer version name
        for name, s in [('20990101_m4_run_sA_vT', 'sA'), ('20990101_m4_run_sB_vT', 'sB'),
                        ('20990102_m4_run_sA_vT_hist-s10', 'sB'), ('20990102_m4_run_sA_vT-draft', 'sB')]:
            os.makedirs(os.path.join(tmp, 'runs', name))
            json.dump({cs: fake[s] for cs in sp['camera_sets']}, open(os.path.join(tmp, 'runs', name, 'metrics.json'), 'w'))
        with contextlib.redirect_stdout(io.StringIO()):
            main('vT', 'sA,sB', tmp)
        out = pd.read_csv(os.path.join(tmp, 'reports', 'm4_test_vT_sA+sB.csv'))
    assert len(out) == 3 * 2 * len(sp['camera_sets']) and set(out.scene) == {'sA', 'sB', 'pooled'}
    d = out[out.scene != 'pooled']
    assert d[(d.scene == 'sA') & (d.group == 'em_full')].idtp.tolist() == [1] * len(sp['camera_sets'])   # not the decoys' 3
    p = out[(out.scene == 'pooled') & (out.group == 'em_full')].iloc[0]
    assert p.idf1 == 2 * 4 / 12 and p.handoff_p == 0.5 and p.handoff_r == 0.5   # pooled counts, not mean of scene scores
    q = pooled(d).set_index(['camera_set', 'group']).loc[(p.camera_set, 'em_full')]   # = scripts/m3_test_table.pooled
    assert (p.idf1, p.handoff_p, p.handoff_r, p.handoff_f1) == (q.idf1, q.handoff_p, q.handoff_r, q.handoff_f1)
    assert out[(out.scene == 'pooled') & (out.group == 'a00')].handoff_f1.tolist() == [0.0] * len(sp['camera_sets'])
    print('selftest ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main(*sys.argv[1:3])
