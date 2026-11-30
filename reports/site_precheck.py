"""site-precheck-v1: cross-camera pseudo-matches on the 10-min site pilot, read against MTMMC (spec reports/site_precheck_spec_20261119.md).

    PYTHONPATH=src python -P reports/site_precheck.py > reports/construction_videos/site_precheck_site-precheck-v1.log \
        2> reports/construction_videos/site_precheck_site-precheck-v1.err
    PYTHONPATH=src python -P reports/site_precheck.py --selftest

No image is shown or saved: jpgs are read by code only to crop person boxes for cnt.reid. The site features are personal data:
they stay in data/ (gitignored) on this machine. Pseudo-match = mutual nearest neighbour across two cameras within a time window.
Thresholds: tau* and tau*_lo calibrated on MTMMC tune (m4-pred-v1 predicted tracklets with mapped identities), tau_site = the site
threshold with MTMMC's false-positive rate on same-camera overlapping pairs (negative control). All checks run before any file is
written; nothing is reused from earlier runs.
"""
import hashlib
import os
import subprocess
import sys

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
V = 'site-precheck-v1'
PILOT = 'data/pilot_20231016_0750-0800'
OUT = 'reports/construction_videos'
CAMS = ['D01', 'D02', 'D12', 'D15', 'D16', 'D17', 'D18', 'D19', 'D20']
CAMS7 = ['D01', 'D02', 'D15', 'D16', 'D17', 'D18', 'D19']   # cameras with people in the window (D12, D20: 3 and 2 tracks)
TAUS = [round(0.50 + 0.05 * i, 2) for i in range(10)]
G = 60.0
TARGET, N_MIN = 0.90, 100   # tau*: pooled precision >= TARGET with at least N_MIN known matches
K = 6                       # 7 cameras need at least 6 links to be connected: the 6th-busiest pair
OVERLAP = 2.0               # negative control: same-camera tracks overlapping >= 2 s
SAME_ID_MAX = 0.02          # ... of which at most 2% may share a mapped identity on MTMMC
TUNE = ['s10', 's11', 's13', 's16', 's18', 's20']
FPS_M = 23
N_TRACKS = 2173   # video_inventory_20261108.md, section 8.4
FEAT = os.path.join('data', 'features', 'pilot_20231016_0750-0800')
MANIFEST = 'reports/m4_pred_frontend_files_m4-pred-v1.csv'
OWN = ['reports/site_precheck.py', 'reports/site_precheck_spec_20261119.md', MANIFEST]


def guards():
    r = subprocess.run(['git', 'status', '--porcelain', '--', *OWN], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == '', r.stdout
    assert subprocess.run(['git', 'diff', '--quiet', '4a3f458', '--', 'src', 'scripts', 'configs']).returncode == 0


def n_at(sim, tau):
    return int((np.asarray(sim) >= tau).sum())


def mutual(t, F, g=G):
    """t: DataFrame cam, t0, t1 (row i <-> F[i], unit rows). Returns DataFrame cam_a, cam_b, a, b, sim of mutual nearest neighbours
    between every camera pair, among candidates that overlap in time or are at most g s apart (max start - min end <= g)."""
    out = []
    cams = sorted(t.cam.unique())
    idx = {c: np.flatnonzero(t.cam.to_numpy() == c) for c in cams}
    t0, t1 = t.t0.to_numpy(), t.t1.to_numpy()
    for i, ca in enumerate(cams):
        for cb in cams[i + 1:]:
            A, B = idx[ca], idx[cb]
            S = F[A] @ F[B].T
            gap = np.maximum.outer(t0[A], t0[B]) - np.minimum.outer(t1[A], t1[B])
            S = np.where(gap <= g, S, -np.inf)
            if not np.isfinite(S).any():
                continue
            ab, ba = S.argmax(1), S.argmax(0)
            for ia, jb in enumerate(ab):
                if np.isfinite(S[ia, jb]) and ba[jb] == ia:
                    out.append((ca, cb, A[ia], B[jb], float(S[ia, jb])))
    return pd.DataFrame(out, columns=['cam_a', 'cam_b', 'a', 'b', 'sim'])


def negatives(t, F):
    """same-camera pairs overlapping >= OVERLAP s: (i, j, sim) with i < j."""
    out = []
    for c, g in t.groupby('cam'):
        ix = g.index.to_numpy()
        ov = np.minimum.outer(t.t1.to_numpy()[ix], t.t1.to_numpy()[ix]) - np.maximum.outer(t.t0.to_numpy()[ix], t.t0.to_numpy()[ix])
        a, b = np.nonzero(np.triu(ov >= OVERLAP, 1))
        out.append(pd.DataFrame({'i': ix[a], 'j': ix[b], 'sim': np.einsum('ij,ij->i', F[ix[a]], F[ix[b]])}))
    return pd.concat(out, ignore_index=True)


def busiest(counts, k=K):
    """counts over pairs -> (number of pairs with >= 30, the k-th largest count)."""
    c = np.sort(np.asarray(counts, float))[::-1]
    return int((c >= 30).sum()), float(c[k - 1]) if len(c) >= k else 0.0


# ---------------------------------------------------------------- MTMMC calibration (runs before any site data is touched)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def mtmmc_scene(s, man):
    from cnt import reid
    d = os.path.join('data', 'derived', s, 'pred_m4-pred-v1')
    fd = os.path.join('data', 'features', s)
    files = [os.path.join(d, 'tracklets.csv'), os.path.join(d, 'map.csv'),
             os.path.join(fd, f'{reid.MODEL}_pred_m4-pred-v1.npy'), os.path.join(fd, f'{reid.MODEL}_pred_m4-pred-v1_ids.txt')]
    for p in files:   # check 3: the committed m4-pred-v1 outputs, byte for byte
        assert sha(p) == man[p.replace(os.sep, '/')], p
    tr, mp, F = pd.read_csv(files[0]), pd.read_csv(files[1]).set_index('tracklet_id'), np.load(files[2])
    ids = open(files[3]).read().split()
    assert ids == tr.tracklet_id.tolist() and set(mp.index) == set(ids), s
    t = pd.DataFrame({'cam': tr.cam, 't0': tr.f_start / FPS_M, 't1': tr.f_end / FPS_M, 'gid': mp.loc[ids, 'gt_gid'].to_numpy()})
    keep = np.isfinite(F[:, 0])   # m4-pred-v1 already keeps only tracklets of >= 23 boxes (1 s); no confidence is stored
    t, F = t[keep].reset_index(drop=True), F[keep]
    m = mutual(t, F)
    ga, gb = t.gid.to_numpy()[m.a], t.gid.to_numpy()[m.b]
    m['known'], m['correct'], m['gid'] = (ga >= 0) & (gb >= 0), (ga >= 0) & (ga == gb), ga
    neg = negatives(t, F)
    gi, gj = t.gid.to_numpy()[neg.i], t.gid.to_numpy()[neg.j]
    same = float(((gi >= 0) & (gi == gj)).sum() / max(1, ((gi >= 0) & (gj >= 0)).sum()))
    return m, neg.sim.to_numpy(), same, (tr.f_end.max() + 1) / FPS_M / 60, sorted(t.cam.unique())


def calibrate():
    man = pd.read_csv(MANIFEST).set_index('file').sha256.to_dict()
    cal, pairs, negs = [], [], []
    for s in TUNE:
        m, neg, same, minutes, cams = mtmmc_scene(s, man)
        assert same <= SAME_ID_MAX, (s, same)   # the negative control is (almost) all different people
        negs.append(neg)
        for tau in TAUS:
            x = m[m.sim >= tau]
            cal.append({'scene': s, 'tau': tau, 'n': len(x), 'known': int(x.known.sum()), 'correct': int(x.correct.sum()),
                        'distinct_correct': int(x[x.correct].drop_duplicates(['cam_a', 'cam_b', 'gid']).shape[0]),
                        'neg_pairs': len(neg), 'neg_above': n_at(neg, tau), 'neg_same_id_share': same})
        allp = [(a, b) for i, a in enumerate(cams) for b in cams[i + 1:]]
        for ca, cb in allp:   # every pair of cameras that appears in the scene, zero counts included
            y = m[(m.cam_a == ca) & (m.cam_b == cb)]
            for tau in TAUS:
                pairs.append({'scene': s, 'cam_a': ca, 'cam_b': cb, 'tau': tau, 'n': n_at(y.sim, tau), 'minutes': minutes})
        print(f'MTMMC {s}: {len(m)} mutual nearest neighbours (G = {G:.0f} s), {minutes:.2f} min, {len(allp)} camera pairs, '
              f'{len(neg)} negative-control pairs (same mapped identity {same:.4f})')
    cal = pd.DataFrame(cal)
    tot = cal.groupby('tau')[['n', 'known', 'correct', 'distinct_correct', 'neg_pairs', 'neg_above']].sum().reset_index().assign(scene='pooled')
    cal = pd.concat([cal, tot], ignore_index=True)
    cal['precision'] = cal.correct / cal.known.where(cal.known > 0)
    cal['precision_lo'] = cal.correct / cal.n.where(cal.n > 0)   # unknown ends counted as wrong: a lower bound
    cal['unknown_share'] = 1 - cal.known / cal.n.where(cal.n > 0)
    cal['neg_share'] = cal.neg_above / cal.neg_pairs
    pairs = pd.DataFrame(pairs)
    pairs['per_10min'] = pairs.n / pairs.minutes * 10
    return cal, pairs


def pick(pooled, col):
    ok = pooled.index[(pooled[col] >= TARGET) & (pooled.known >= N_MIN)]
    return float(min(ok)) if len(ok) else None


def mtmmc_ref(mpairs, tau):
    """per tune scene: share of pairs with >= 30 per 10 min x 21, and the K-th of 21 by quantile; median over the scenes."""
    r = []
    for s, x in mpairs[mpairs.tau == tau].groupby('scene'):
        v = x.per_10min.to_numpy()
        r.append(((v >= 30).mean() * 21, float(np.quantile(v, 1 - K / 21))))
    r = np.array(r)
    return float(np.median(r[:, 0])), float(np.median(r[:, 1]))


def reading(s6, ref6):
    if s6 >= ref6:
        return 'not_excluded'
    return 'leans_yi_bing' if s6 < 0.5 * ref6 else 'undetermined'


# ---------------------------------------------------------------- site
def site_rows():
    rows, n_ids = [], 0
    for c in CAMS:
        d = pd.read_csv(os.path.join(PILOT, 'preannot', f'{c}.txt'), header=None, usecols=range(7), names=['frame', 'id', 'x', 'y', 'w', 'h', 'conf'])
        fr = pd.read_csv(os.path.join(PILOT, 'preannot', f'{c}_frames.csv'), encoding='utf-8-sig')
        assert d.frame.isin(fr.frame).all(), c   # check 1: every box has a frame row
        d = d.merge(fr[['frame', 'jpg', 'screen_time']], on='frame', validate='many_to_one')
        d['cam'], d['tracklet_id'] = c, [f'{c}_{i:05d}' for i in d.id]
        n_ids += d.id.nunique()
        rows.append(d)
    rows = pd.concat(rows, ignore_index=True)
    assert n_ids == N_TRACKS, n_ids   # check 1
    t = pd.to_datetime(rows.screen_time)
    assert (t.dt.date == pd.Timestamp('2023-10-16').date()).all()
    rows['t'] = (t - pd.Timestamp('2023-10-16 07:50:00')).dt.total_seconds()
    g = rows.groupby('tracklet_id')
    tr = pd.DataFrame({'cam': g.cam.first(), 'n': g.size(), 'med_conf': g.conf.median(), 't0': g.t.min(), 't1': g.t.max()})
    tr['keep'] = (tr.n >= 5) & (tr.med_conf >= 0.5)
    return rows, tr


def site_features(rows, tr):
    """computed fresh every run (no cache); checked before it is written (check 2)."""
    import cv2
    import torch
    from cnt import reid
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    net = reid.build_model(device=dev)
    jpg = rows.drop_duplicates(['cam', 'frame']).set_index(['cam', 'frame']).jpg

    def read(cam, frame):
        p = os.path.join(PILOT, jpg.loc[(cam, frame)])
        img = cv2.imread(p)
        assert img is not None, p   # check 1: every sampled jpg exists and decodes
        return img
    feats = reid.tracklet_features(rows.assign(flag_black=False), read, net, dev)
    ids = tr.index.tolist()
    F = np.stack([feats.get(t, np.full(512, np.nan, np.float32)) for t in ids]).astype(np.float32)
    ok = np.isfinite(F[:, 0])
    assert np.isfinite(F[ok]).all() and np.allclose(np.linalg.norm(F[ok], axis=1), 1, atol=1e-5)   # check 2
    return F


# ---------------------------------------------------------------- main
def selftest():
    # 1. mutual nearest neighbours and the time window (A1-B2: gap 100 - 20 = 80 > 60, not a candidate)
    t = pd.DataFrame({'cam': ['A', 'A', 'B', 'B', 'C'], 't0': [0, 100, 10, 500, 0], 't1': [5, 105, 20, 505, 5]})
    F = np.array([[1, 0], [0, 1], [1, 0], [0, 1], [0.6, 0.8]], float)
    got = {(r.cam_a, r.cam_b, r.a, r.b) for r in mutual(t, F, g=60).itertuples()}
    assert got == {('A', 'B', 0, 2), ('A', 'C', 0, 4), ('B', 'C', 2, 4)}, got
    # 2. one-way neighbour: a0's best is b0 but b0's best is a1, so only (a1, b0)
    b0 = np.array([0.9, 0.436]) / np.linalg.norm([0.9, 0.436])
    t2 = pd.DataFrame({'cam': ['A', 'A', 'B'], 't0': [0, 0, 0], 't1': [10, 10, 10]})
    got = {(r.a, r.b) for r in mutual(t2, np.array([[1, 0], [0.8, 0.6], b0]), g=60).itertuples()}
    assert got == {(1, 2)}, got
    # 3. window boundary: gap exactly 60 is in, 60.001 is out
    t3 = pd.DataFrame({'cam': ['A', 'B'], 't0': [0, 65], 't1': [5, 70]})
    F3 = np.array([[1, 0], [1, 0]], float)
    assert len(mutual(t3, F3, g=60)) == 1 and len(mutual(t3.assign(t0=[0, 65.001]), F3, g=60)) == 0
    # 4. threshold, busiest pairs, negatives, reading
    assert n_at([0.7, 0.75, 0.8], 0.75) == 2
    assert busiest([40, 31, 30, 29, 10, 9, 8, 1]) == (3, 9.0) and busiest([5, 4]) == (0, 0.0)
    t4 = pd.DataFrame({'cam': ['A', 'A', 'A'], 't0': [0, 8, 9.5], 't1': [10, 20, 11]})   # overlaps: 0-1 2 s, 0-2 1.5 s, 1-2 1.5 s
    nv = negatives(t4, np.array([[1, 0], [0, 1], [1, 0]], float))
    assert nv[['i', 'j']].values.tolist() == [[0, 1]] and abs(nv.sim[0]) < 1e-12
    assert reading(10, 10) == 'not_excluded' and reading(4.9, 10) == 'leans_yi_bing' and reading(5, 10) == 'undetermined'
    print('selftest ok')


SENT = {'not_excluded': 'the busiest site pairs reach the MTMMC tune level; the counts do not rule out tier 甲 (甲 still depends on the manual steps and permissions)',
        'leans_yi_bing': 'the busiest site pairs stay under half of the MTMMC tune level; per the plan this leans to tier 乙 or 丙',
        'undetermined': 'undetermined: the busiest site pairs are between half of and the MTMMC tune level, or the thresholds disagree'}


def main():
    guards()
    print(f'{V} | read-only on local pilot data; no image shown or saved; MTMMC tune scenes only ({" ".join(TUNE)})')
    print('check 0 passed: spec, script and the m4-pred-v1 manifest committed and unchanged; src / scripts / configs equal 4a3f458')
    selftest()
    print('check 4 passed: self-test (mutual nearest neighbours, one-way neighbour, window boundary, threshold, busiest pairs, negatives, reading)')
    cal, mpairs = calibrate()
    print(f'check 3 passed: the MTMMC files equal the m4-pred-v1 manifest (sha256), ids match; negative control same-identity share <= {SAME_ID_MAX}')
    pooled = cal[cal.scene == 'pooled'].set_index('tau')
    print('\n== MTMMC calibration, pooled over the tune scenes (G = 60 s)')
    print(pooled[['n', 'known', 'correct', 'distinct_correct', 'precision', 'precision_lo', 'unknown_share', 'neg_share']].round(4).to_string())
    tau, tau_lo = pick(pooled, 'precision'), pick(pooled, 'precision_lo')
    assert tau is not None, f'check 5 failed: no tau with pooled precision >= {TARGET} and >= {N_MIN} known matches'
    print(f'check 5 passed: tau* = {tau:.2f} (known {int(pooled.known[tau])}, correct {int(pooled.correct[tau])}); '
          f'tau*_lo = {"not reached" if tau_lo is None else f"{tau_lo:.2f}"}')
    rows, tr = site_rows()
    print(f'check 1 (part): {len(tr)} site tracks (= {N_TRACKS}), every box has a frame row; filter F keeps {int(tr.keep.sum())}; '
          'jpg reads are asserted during feature extraction')
    F = site_features(rows, tr)
    ok = np.isfinite(F[:, 0])
    print(f'check 1 and 2 passed: features for {int(ok.sum())} of {len(tr)} tracks (no usable crop: {int((~ok).sum())}); finite, unit norm')
    t = tr[tr.keep.to_numpy() & ok].reset_index()
    Fk = F[tr.keep.to_numpy() & ok]
    q = float(pooled.neg_share[tau])
    neg = negatives(t, Fk).sim.to_numpy()
    tau_site = float(np.quantile(neg, 1 - q)) if q > 0 else float(neg.max())
    print(f'\n== negative control (same-camera pairs overlapping >= {OVERLAP:.0f} s): MTMMC share >= tau* {q:.4f}; site share >= tau* '
          f'{n_at(neg, tau) / len(neg):.4f} over {len(neg)} pairs; tau_site (same false-positive rate) = {tau_site:.4f}')
    # site counts for the tables (both filters, both windows, the tau grid) and the main reading
    out = []
    for flt, sub in (('F', tr.keep.to_numpy() & ok), ('all', ok)):
        ts = tr[sub].reset_index()
        for g, gname in ((G, '60'), (np.inf, 'inf')):
            m = mutual(ts, F[sub], g)
            m['bin'] = (np.maximum(ts.t0.to_numpy()[m.a], ts.t0.to_numpy()[m.b]) // 60).astype(int)
            for ca, cb in [(a, b) for i, a in enumerate(CAMS) for b in CAMS[i + 1:]]:
                y = m[(m.cam_a == ca) & (m.cam_b == cb)]
                for tt in TAUS + [round(tau_site, 4)]:
                    out.append({'filter': flt, 'G': gname, 'cam_a': ca, 'cam_b': cb, 'tau': tt, 'n': n_at(y.sim, tt),
                                'bins_60s': int(y[y.sim >= tt].bin.nunique())})
    pairs = pd.DataFrame(out)
    main_rows = pairs[(pairs['filter'] == 'F') & (pairs.G == '60') & pairs.cam_a.isin(CAMS7) & pairs.cam_b.isin(CAMS7)]
    verdicts = {}
    for name, ts_, tm in (('tau*', tau, tau), ('tau*_lo', tau_lo, tau_lo), ('tau_site', round(tau_site, 4), tau)):
        if ts_ is None:
            verdicts[name] = 'undetermined'
            print(f'\n== site at {name}: not reached on MTMMC -> undetermined')
            continue
        x = main_rows[main_rows.tau == ts_]
        assert len(x) == 21
        s1, s6 = busiest(x.n)
        r1, r6 = mtmmc_ref(mpairs, tm)
        verdicts[name] = reading(s6, r6)
        print(f'\n== site at {name} = {ts_:.4f} (G = 60 s, filter F; MTMMC reference at {tm:.2f}): 21 pairs of {" ".join(CAMS7)}')
        print(x.pivot(index='cam_a', columns='cam_b', values='n').fillna('').to_string())
        print(f'pairs with >= 30: {s1} (MTMMC, per 10 min scaled to 21 pairs, median over tune scenes: {r1:.1f}); '
              f'{K}th-busiest pair: {s6:g} (MTMMC {K}th of 21 by quantile: {r6:.1f}); 21-pair median {x.n.median():g} -> {verdicts[name]}')
    final = set(verdicts.values()).pop() if len(set(verdicts.values())) == 1 else 'undetermined'
    print(f'\n== reading (spec): {verdicts} -> {SENT[final]}')
    os.makedirs(OUT, exist_ok=True)
    cal.to_csv(f'{OUT}/site_precheck_calib_{V}.csv', index=False, lineterminator='\n')
    pairs.to_csv(f'{OUT}/site_precheck_pairs_{V}.csv', index=False, lineterminator='\n')
    mpairs.to_csv(f'{OUT}/site_precheck_mtmmc_pairs_{V}.csv', index=False, lineterminator='\n')
    os.makedirs(FEAT, exist_ok=True)   # personal data: local only, never committed, uploaded or copied
    np.save(os.path.join(FEAT, f'osnet_ain_x1_0_msmt17_{V}.npy'), F)
    open(os.path.join(FEAT, f'osnet_ain_x1_0_msmt17_{V}_ids.txt'), 'w').write('\n'.join(tr.index) + '\n')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main()
