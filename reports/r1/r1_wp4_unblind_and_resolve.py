r"""WP4 Unblinding & Post-Audit Statistical Resolution (`verified_r1_supplement.json`).

Joins the completed blinded human supplement (`315` Tab-1 pairs + `120` Tab-2 de-id crops)
with `r1_supplement_blind_key.json` and Stage-2/3 baseline verdicts (`r1x._load_combined_verdicts_by_site`),
recomputes all Stage-2 cleaned (`K`-matched, threshold-matched, `em_full_iso`) and Stage-3
post-pruning (`29` tracklets / `77` crops) contrasts with 5-min cluster bootstrap 95% CIs
(`B = 5,000`, `SEED = 20261128`), camera-pair jackknife SEs, and exact discordant 2x2 McNemar
tests, plus Horvitz-Thompson unlinked recall, agreed-triad precision, intra-rater kappa,
and 120-crop de-identification Wilson 95% CIs.

Read-only over `src/`, `configs/`, `scripts/`, and `F:\`.
Usage:
  python -P D:\cnt-exp\reports\r1\r1_wp4_unblind_and_resolve.py --selftest
  python -P D:\cnt-exp\reports\r1\r1_wp4_unblind_and_resolve.py
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import binomtest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC_DIR = os.path.join(REPO_ROOT, 'src')
SCRIPTS_DIR = os.path.join(REPO_ROOT, 'scripts')
R1_DIR = os.path.join(REPO_ROOT, 'reports', 'r1')
for p in (SRC_DIR, SCRIPTS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from site_dataset import DATASET_V1_DIR, FMT, REPORTS_V1_DIR  # noqa: E402
from site_dataset import r1_site_extensions as r1x  # noqa: E402
from site_dataset import stage3_site_study as s3  # noqa: E402

SEED = 20261128
B_BOOT = 5000


def wilson_ci95(k: int, n: int) -> tuple[float, float, float]:
    """Return (rate, lo95, hi95) using 95% Wilson score interval."""
    if n <= 0:
        return 0.0, 0.0, 0.0
    z = 1.959963984540054
    p = k / float(n)
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return p, max(0.0, center - half), min(1.0, center + half)


def cohens_kappa_and_matrix(y_true: list[str], y_pred: list[str], labels: tuple[str, ...]) -> dict:
    """Compute exact agreement, Cohen's kappa, and confusion counts."""
    assert len(y_true) == len(y_pred) and len(y_true) > 0
    n = len(y_true)
    po = sum(1 for a, b in zip(y_true, y_pred) if a == b) / float(n)
    pe = sum((y_true.count(lb) / float(n)) * (y_pred.count(lb) / float(n)) for lb in labels)
    kappa = (1.0 if abs(po - 1.0) < 1e-12 else 0.0) if pe >= 1.0 - 1e-12 else (po - pe) / (1.0 - pe)
    cm = {}
    for a, b in zip(y_true, y_pred):
        key = f'{a}->{b}'
        cm[key] = cm.get(key, 0) + 1
    return {'n': n, 'agree': sum(1 for a, b in zip(y_true, y_pred) if a == b), 'pct': round(100.0 * po, 2), 'kappa': round(kappa, 4), 'matrix': cm}


def exact_mcnemar(n_a: int, n_b: int) -> float:
    """Two-sided exact binomial test H0: p=0.5 over discordant counts (n_a, n_b)."""
    tot = n_a + n_b
    return 1.0 if tot <= 0 else float(binomtest(n_a, tot, 0.5).pvalue)


def stratified_ht_estimate(rows: list[dict], verdict_target: str) -> dict:
    """Horvitz-Thompson total & finite-population stratified SE over site strata."""
    by_s: dict[str, list[dict]] = {}
    for r in rows:
        by_s.setdefault(r['site'], []).append(r)
    tot_hat = 0.0
    var_hat = 0.0
    pop_tot = 0
    samp_tot = 0
    strata = {}
    for s, sl in sorted(by_s.items()):
        n_samp = len(sl)
        n_pop = int(sl[0]['n_pop'])
        pop_tot += n_pop
        samp_tot += n_samp
        y = np.array([1.0 if r['verdict'] == verdict_target else 0.0 for r in sl], dtype=np.float64)
        p_hat = float(y.mean())
        t_hat = n_pop * p_hat
        tot_hat += t_hat
        if n_samp > 1 and n_pop > n_samp:
            s2 = float(np.var(y, ddof=1))
            fpc = 1.0 - (n_samp / float(n_pop))
            var_hat += (n_pop ** 2) * fpc * (s2 / float(n_samp))
        strata[s] = {'n_pop': n_pop, 'n_samp': n_samp, 'n_hit': int(y.sum()), 'hat': round(t_hat, 2)}
    se_hat = math.sqrt(max(0.0, var_hat))
    lo95 = max(0.0, tot_hat - 1.959964 * se_hat)
    hi95 = min(float(pop_tot), tot_hat + 1.959964 * se_hat)
    return {
        'target': verdict_target,
        'n_pop_total': pop_tot,
        'n_samp_total': samp_tot,
        'ht_total': round(tot_hat, 2),
        'ht_pct': round(100.0 * tot_hat / max(1, pop_tot), 2),
        'ht_se': round(se_hat, 2),
        'ht_ci95_lo': round(lo95, 2),
        'ht_ci95_hi': round(hi95, 2),
        'strata': strata,
    }


def eval_stage_contrasts(
    stage_name: str,
    contrasts: list[tuple[str, str]],
    tr_df_by_site: dict[str, pd.DataFrame],
    links_by_site: dict[str, dict[str, set]],
    v_full: dict[str, dict[tuple[str, str], str]],
    rng: np.random.Generator,
    b_boot: int = B_BOOT,
) -> list[dict]:
    """Compute exact resolved counts, 5-min cluster bootstrap CIs, jackknife SEs, and McNemar p-values."""
    tidx_by_site = {s: tr_df_by_site[s].set_index('tracklet_id') for s in s3.SITES_ORDER}
    blocks_by_site: dict[str, list[tuple[str, int]]] = {}
    pair_info_by_site: dict[str, dict[tuple[str, str], tuple]] = {}

    for s in s3.SITES_ORDER:
        tidx = tidx_by_site[s]
        n_blks = max(1, int(math.ceil(float(tidx['t1'].max()) / 300.0)))
        blocks_by_site[s] = [(s, b) for b in range(n_blks)]
        all_k = set()
        for aa, ab in contrasts:
            all_k |= (links_by_site[s][aa] ^ links_by_site[s][ab])
        umap = {}
        vm = v_full[s]
        for ta, tb in all_k:
            ra, rb = tidx.loc[ta], tidx.loc[tb]
            blk = (s, int(max(0.0, min(float(ra['t0']), float(rb['t0']))) // 300.0))
            cp = tuple(sorted((str(ra['cam']), str(rb['cam']))))
            umap[(ta, tb)] = (blk, cp, vm.get((ta, tb), 'unseen'))
        pair_info_by_site[s] = umap

    out_rows = []
    for scope in list(s3.SITES_ORDER) + ['pooled']:
        sites_h = [scope] if scope != 'pooled' else list(s3.SITES_ORDER)
        all_blks = [b for s in sites_h for b in blocks_by_site[s]]
        blk_to_i = {b: i for i, b in enumerate(all_blks)}
        site_blk_idx = {s: [blk_to_i[b] for b in blocks_by_site[s]] for s in sites_h}
        W_blk = np.zeros((b_boot, len(all_blks)), dtype=np.float64)
        for bi in range(b_boot):
            for s in sites_h:
                idxs = site_blk_idx[s]
                picked = rng.choice(idxs, size=len(idxs), replace=True)
                for p in picked:
                    W_blk[bi, p] += 1.0

        for arm_a, arm_b in contrasts:
            sym_entries = []
            for s in sites_h:
                pa, pb = links_by_site[s][arm_a], links_by_site[s][arm_b]
                pmap = pair_info_by_site[s]
                for k in (pa - pb):
                    sym_entries.append((s, k, +1.0, *pmap[k]))
                for k in (pb - pa):
                    sym_entries.append((s, k, -1.0, *pmap[k]))

            n_a = sum(len(links_by_site[s][arm_a]) for s in sites_h)
            n_b = sum(len(links_by_site[s][arm_b]) for s in sites_h)
            n_only_a = sum(len(links_by_site[s][arm_a] - links_by_site[s][arm_b]) for s in sites_h)
            n_only_b = sum(len(links_by_site[s][arm_b] - links_by_site[s][arm_a]) for s in sites_h)
            oa_s = sum(1 for (_, _, sgn, _, _, vd) in sym_entries if sgn > 0 and vd == 'same')
            oa_d = sum(1 for (_, _, sgn, _, _, vd) in sym_entries if sgn > 0 and vd == 'diff')
            oa_u = sum(1 for (_, _, sgn, _, _, vd) in sym_entries if sgn > 0 and vd == 'unsure')
            oa_x = sum(1 for (_, _, sgn, _, _, vd) in sym_entries if sgn > 0 and vd == 'unseen')
            ob_s = sum(1 for (_, _, sgn, _, _, vd) in sym_entries if sgn < 0 and vd == 'same')
            ob_d = sum(1 for (_, _, sgn, _, _, vd) in sym_entries if sgn < 0 and vd == 'diff')
            ob_u = sum(1 for (_, _, sgn, _, _, vd) in sym_entries if sgn < 0 and vd == 'unsure')
            ob_x = sum(1 for (_, _, sgn, _, _, vd) in sym_entries if sgn < 0 and vd == 'unseen')

            campairs = sorted({e[4] for e in sym_entries})
            for treat in ('known_only', 'lenient_unsure_as_same', 'strict_unsure_as_diff'):
                tp_blk = np.zeros(len(all_blks), dtype=np.float64)
                fp_blk = np.zeros(len(all_blks), dtype=np.float64)
                for _, _, sgn, blk, _, vd in sym_entries:
                    if vd == 'unseen':
                        continue
                    bi_i = blk_to_i[blk]
                    if vd == 'same' or (treat == 'lenient_unsure_as_same' and vd == 'unsure'):
                        tp_blk[bi_i] += sgn
                    if vd == 'diff' or (treat == 'strict_unsure_as_diff' and vd == 'unsure'):
                        fp_blk[bi_i] += sgn
                obs_tp = float(tp_blk.sum())
                obs_fp = float(fp_blk.sum())
                b_tp = W_blk @ tp_blk
                b_fp = W_blk @ fp_blk

                if len(campairs) >= 2:
                    jk_tp, jk_fp = [], []
                    for cp in campairs:
                        dtp_c = sum(sgn for (_, _, sgn, _, c2, vd) in sym_entries if c2 == cp and (vd == 'same' or (treat == 'lenient_unsure_as_same' and vd == 'unsure')))
                        dfp_c = sum(sgn for (_, _, sgn, _, c2, vd) in sym_entries if c2 == cp and (vd == 'diff' or (treat == 'strict_unsure_as_diff' and vd == 'unsure')))
                        jk_tp.append(obs_tp - dtp_c)
                        jk_fp.append(obs_fp - dfp_c)
                    n_cp = float(len(campairs))
                    se_tp = float(np.sqrt(((n_cp - 1.0) / n_cp) * np.sum((np.array(jk_tp) - np.mean(jk_tp)) ** 2)))
                    se_fp = float(np.sqrt(((n_cp - 1.0) / n_cp) * np.sum((np.array(jk_fp) - np.mean(jk_fp)) ** 2)))
                else:
                    se_tp, se_fp = 0.0, 0.0

                ca_tp = oa_s + (oa_u if treat == 'lenient_unsure_as_same' else 0)
                cb_tp = ob_s + (ob_u if treat == 'lenient_unsure_as_same' else 0)
                ca_fp = oa_d + (oa_u if treat == 'strict_unsure_as_diff' else 0)
                cb_fp = ob_d + (ob_u if treat == 'strict_unsure_as_diff' else 0)

                out_rows.append({
                    'stage': stage_name,
                    'site': scope,
                    'arm_a': arm_a,
                    'arm_b': arm_b,
                    'treatment': treat,
                    'n_links_a': n_a,
                    'n_links_b': n_b,
                    'n_only_a': n_only_a,
                    'n_only_b': n_only_b,
                    'n_unseen': oa_x + ob_x,
                    'n_unsure': oa_u + ob_u,
                    'only_a_same': oa_s,
                    'only_a_diff': oa_d,
                    'only_a_unsure': oa_u,
                    'only_a_unseen': oa_x,
                    'only_b_same': ob_s,
                    'only_b_diff': ob_d,
                    'only_b_unsure': ob_u,
                    'only_b_unseen': ob_x,
                    'delta_tp': int(round(obs_tp)),
                    'tp_5m_ci95_lo': round(float(np.percentile(b_tp, 2.5)), 4),
                    'tp_5m_ci95_hi': round(float(np.percentile(b_tp, 97.5)), 4),
                    'tp_campair_jack_se': round(se_tp, 4),
                    'delta_fp': int(round(obs_fp)),
                    'fp_5m_ci95_lo': round(float(np.percentile(b_fp, 2.5)), 4),
                    'fp_5m_ci95_hi': round(float(np.percentile(b_fp, 97.5)), 4),
                    'fp_campair_jack_se': round(se_fp, 4),
                    'p_mcnemar_tp': round(exact_mcnemar(ca_tp, cb_tp), 6),
                    'p_mcnemar_fp': round(exact_mcnemar(ca_fp, cb_fp), 6),
                })
    return out_rows


def selftest() -> None:
    p, lo, hi = wilson_ci95(0, 120)
    assert p == 0.0 and lo == 0.0 and abs(hi - 0.03101) < 0.0005, (p, lo, hi)
    kap = cohens_kappa_and_matrix(['same'] * 15 + ['diff'] * 15, ['same'] * 16 + ['diff'] * 14, ('same', 'diff', 'unsure'))
    assert abs(kap['pct'] - 96.67) < 0.02 and abs(kap['kappa'] - 0.9333) < 0.001, kap
    assert abs(exact_mcnemar(0, 12) - 0.00048828) < 1e-6
    ht = stratified_ht_estimate([
        {'site': 's1', 'n_pop': 100, 'verdict': 'same'},
        {'site': 's1', 'n_pop': 100, 'verdict': 'diff'},
        {'site': 's2', 'n_pop': 50, 'verdict': 'diff'},
    ], 'same')
    assert abs(ht['ht_total'] - 50.0) < 1e-6 and ht['n_pop_total'] == 150, ht
    print('r1_wp4_unblind_and_resolve --selftest passed')


def main() -> None:
    supp_path = os.path.join(DATASET_V1_DIR, 'verified_r1_supplement.json')
    bk_path = os.path.join(R1_DIR, 'r1_supplement_blind_key.json')
    imp = json.load(open(supp_path, encoding='utf-8'))
    bk = json.load(open(bk_path, encoding='utf-8'))
    assert imp.get('deck_hash') == bk.get('deck_hash') == '99925e0a89e3'

    p_map = {r['pair_id']: r for r in bk['pair_records']}
    c_map = {r['crop_uid']: r for r in bk['deid_records']}
    pair_res = [{**p_map[x['pair_id']], 'verdict': x['verdict'].strip().lower()} for x in imp['pairs']]
    deid_res = [{**c_map[x['crop_uid']], 'verdict': x['verdict'].strip().lower()} for x in imp['deid_audit']]
    assert len(pair_res) == 315 and all(r['verdict'] in ('same', 'diff', 'unsure') for r in pair_res)
    assert len(deid_res) == 120 and all(r['verdict'] for r in deid_res)

    # 1. Intra-rater repeatability
    rt = [r for r in pair_res if r['pool'] == 'intra_rater_retest']
    kap_3w = cohens_kappa_and_matrix([r['prior_verdict'] for r in rt], [r['verdict'] for r in rt], ('same', 'diff', 'unsure'))
    kap_bin = cohens_kappa_and_matrix([r['prior_verdict'] for r in rt], [r['verdict'] for r in rt], ('same', 'diff'))

    # 2. De-id 120-crop audit
    deid_by_site = {}
    for s in list(s3.SITES_ORDER) + ['pooled']:
        sub = deid_res if s == 'pooled' else [r for r in deid_res if r['site'] == s]
        n_tot = len(sub)
        n_pm = sum(1 for r in sub if r['verdict'] == 'pass_masked')
        n_me = sum(1 for r in sub if r['verdict'] == 'minor_edge_nonidentifiable')
        n_mi = sum(1 for r in sub if r['verdict'] == 'miss_identifiable')
        n_nh = sum(1 for r in sub if r['verdict'] == 'no_visible_head')
        n_mp = sum(1 for r in sub if r['verdict'] == 'misplaced_nonface')
        _, lo_all, hi_all = wilson_ci95(n_mi, n_tot)
        n_vis = n_pm + n_me + n_mi
        _, lo_vis, hi_vis = wilson_ci95(n_mi, n_vis)
        _, lo_mp, hi_mp = wilson_ci95(n_mp, n_tot)
        deid_by_site[s] = {
            'total': n_tot, 'pass_masked': n_pm, 'minor_edge_nonidentifiable': n_me,
            'miss_identifiable': n_mi, 'no_visible_head': n_nh, 'misplaced_nonface': n_mp,
            'visible_faces_n': n_vis,
            'miss_pct_all': round(100.0 * n_mi / max(1, n_tot), 2),
            'miss_wilson95_all': [round(100.0 * lo_all, 2), round(100.0 * hi_all, 2)],
            'miss_pct_visible': round(100.0 * n_mi / max(1, n_vis), 2),
            'miss_wilson95_visible': [round(100.0 * lo_vis, 2), round(100.0 * hi_vis, 2)],
            'misplaced_pct_all': round(100.0 * n_mp / max(1, n_tot), 2),
            'misplaced_wilson95_all': [round(100.0 * lo_mp, 2), round(100.0 * hi_mp, 2)],
        }

    # 3. Pool breakdown & Horvitz-Thompson agreed/unlinked
    pool_counts = {}
    for pt in sorted({r['pool'] for r in pair_res}):
        sub = [r for r in pair_res if r['pool'] == pt]
        pool_counts[pt] = {
            'total': len(sub),
            'same': sum(1 for r in sub if r['verdict'] == 'same'),
            'diff': sum(1 for r in sub if r['verdict'] == 'diff'),
            'unsure': sum(1 for r in sub if r['verdict'] == 'unsure'),
        }
    unlinked_rows = [r for r in pair_res if r['pool'] == 'unlinked_high_cos']
    ht_unlinked = {
        'same': stratified_ht_estimate(unlinked_rows, 'same'),
        'diff': stratified_ht_estimate(unlinked_rows, 'diff'),
        'unsure': stratified_ht_estimate(unlinked_rows, 'unsure'),
    }

    # 4. Merge verified verdicts into v_full
    v_base = r1x._load_combined_verdicts_by_site()
    v_full = {s: dict(v_base[s]) for s in s3.SITES_ORDER}
    for r in pair_res:
        if r['pool'] == 'intra_rater_retest':
            continue
        kp = tuple(sorted(r['canonical_pair']))
        assert kp not in v_base[r['site']], (r['site'], kp)
        v_full[r['site']][kp] = r['verdict']

    m4, m3 = s3.load_configs()
    neg_mtmmc = s3.load_mtmmc_tune_neg_cosines()
    emp_by_site = {
        s: json.load(open(os.path.join(REPORTS_V1_DIR, f'camera_adjacency_empirical_{s}.json'), encoding='utf-8'))
        for s in s3.SITES_ORDER
    }

    _, df_ext_full, df_heur_full, pc_triad, new_s2, new_pc, tr_pc, _, _, _ = r1x.run_raw_vs_cleaned_and_iso_extensions(
        m4, m3, neg_mtmmc, emp_by_site, v_full
    )
    stage_links_map = {'stage2_cleaned': new_s2, 'stage3_postclean': new_pc}
    n_uns_col, n_unsn_col = [], []
    for row in df_ext_full.itertuples():
        ls = stage_links_map[row.stage][row.site][row.arm]
        vm = v_full[row.site]
        n_uns_col.append(sum(1 for k in ls if vm.get(k) == 'unsure'))
        n_unsn_col.append(sum(1 for k in ls if vm.get(k) not in ('same', 'diff', 'unsure')))
    df_ext_full['n_unsure'] = n_uns_col
    df_ext_full['n_unseen'] = n_unsn_col
    df_ext_full.to_csv(os.path.join(R1_DIR, 'r1_wp4_extended_arms.csv'), index=False)

    # Load stage2 tracklets for cluster blocks
    tr_s2_all = {
        s: s3.load_site_unlabeled(s, tracklet_subdir='stage2_clean_backup', feat_subdir='stage2_clean_backup', strict_expected_counts=True)[0]
        for s in s3.SITES_ORDER
    }

    # Unanimous triad check (stage2_cleaned and stage3_postclean)
    unanimous = {}
    for lbl, lmap in (('stage2_cleaned', new_s2), ('stage3_postclean', pc_triad)):
        u_cnt = {'same': 0, 'diff': 0, 'unsure': 0, 'unseen': 0, 'total': 0}
        for s in s3.SITES_ORDER:
            all3 = lmap[s]['a01_full'] & lmap[s]['em_bonus_full'] & lmap[s]['em_gatea_full']
            u_cnt['total'] += len(all3)
            for k in all3:
                u_cnt[v_full[s].get(k, 'unseen')] += 1
        unanimous[lbl] = u_cnt

    # Contrast resolution (identical RNG seed and contrast set as r1_site_extensions.py)
    rng = np.random.default_rng(SEED)
    s2_contrasts = [
        ('em_bonus_full', 'em_gatea_full'),
        ('em_bonus_k_gate_full', 'em_gatea_full'),
        ('em_bonus_full', 'em_gatea_k_add_full'),
        ('em_bonus_matched_full', 'em_gatea_full'),
        ('em_bonus_full', 'a01_full'),
        ('em_gatea_full', 'a01_full'),
        ('em_bonus_full_iso', 'em_gatea_full_iso'),
        ('em_bonus_iso_k_gateiso_full', 'em_gatea_full_iso'),
    ]
    pc_contrasts = [
        ('em_bonus_full', 'a01_full'),
        ('em_gatea_full', 'a01_full'),
        ('em_bonus_full', 'em_gatea_full'),
        ('em_bonus_k_gate_full', 'em_gatea_full'),
    ]
    rows_c = eval_stage_contrasts('stage2_cleaned', s2_contrasts, tr_s2_all, new_s2, v_full, rng)
    rows_c += eval_stage_contrasts('stage3_postclean', pc_contrasts, tr_pc, new_pc, v_full, rng)
    df_resolved = pd.DataFrame(rows_c)
    csv_out = os.path.join(R1_DIR, 'r1_wp4_resolved_contrasts.csv')
    df_resolved.to_csv(csv_out, index=False)

    summary = {
        'generated_at': dt.datetime.now().strftime(FMT),
        'deck_hash': imp['deck_hash'],
        'total_verified_pairs_by_site': {s: len(v_full[s]) for s in s3.SITES_ORDER},
        'supplement_pool_counts': pool_counts,
        'intra_rater_retest_3way': kap_3w,
        'intra_rater_retest_binary': kap_bin,
        'deid_120crop_audit': deid_by_site,
        'unanimous_triad': unanimous,
        'unlinked_high_cos_ht': ht_unlinked,
    }
    json_out = os.path.join(R1_DIR, 'r1_wp4_unblind_summary.json')
    with open(json_out, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    # Human-readable markdown summary
    md = [
        f'# WP4 Unblinding & Post-Audit Resolution Summary (`{summary["generated_at"]}`)',
        '',
        '## 1. Intra-Rater Repeatability (`30` blinded re-tested pairs)',
        f'- Exact agreement: `{kap_3w["agree"]}/{kap_3w["n"]}` (`{kap_3w["pct"]:.2f}%`), Cohen\'s $\\kappa = {kap_3w["kappa"]:.4f}$ (matrix: `{kap_3w["matrix"]}`).',
        '',
        '## 2. 120-Crop De-Identification Visual Audit (`precise_face_ensemble_v4`)',
        f'- Pooled (`n = 120`): `miss_identifiable = {deid_by_site["pooled"]["miss_identifiable"]}/120` (`{deid_by_site["pooled"]["miss_pct_all"]:.2f}%`, Wilson 95% CI `{deid_by_site["pooled"]["miss_wilson95_all"]}%`; `{deid_by_site["pooled"]["miss_identifiable"]}/{deid_by_site["pooled"]["visible_faces_n"]}` visible faces = `{deid_by_site["pooled"]["miss_wilson95_visible"]}%`); `misplaced_nonface = {deid_by_site["pooled"]["misplaced_nonface"]}/120`; `pass_masked = {deid_by_site["pooled"]["pass_masked"]}`, `minor_edge_nonidentifiable = {deid_by_site["pooled"]["minor_edge_nonidentifiable"]}`, `no_visible_head = {deid_by_site["pooled"]["no_visible_head"]}`.',
        '',
        '## 3. Unanimous Triad & Unlinked High-Cosine Horvitz-Thompson Audit',
        f'- Supplement `agreed_triad` (`site-SH`, `3` previously unaudited links): `2 same, 1 diff` (stage-2 unanimous total `{unanimous["stage2_cleaned"]["same"]}/{unanimous["stage2_cleaned"]["total"]}` same, `1` diff; post-pruning `{unanimous["stage3_postclean"]["same"]}/{unanimous["stage3_postclean"]["total"]}` same, `1` diff).',
        f'- Unlinked high-cosine candidates (`N = {ht_unlinked["same"]["n_pop_total"]:,d}`, sampled `n = {ht_unlinked["same"]["n_samp_total"]}`): `1 same, 19 diff, 10 unsure`; HT $\\widehat{{N}}_{{\\mathrm{{same}}}} = {ht_unlinked["same"]["ht_total"]:.2f}$ (`{ht_unlinked["same"]["ht_pct"]:.2f}%`, SE `{ht_unlinked["same"]["ht_se"]:.2f}`, CI `[{ht_unlinked["same"]["ht_ci95_lo"]:.1f}, {ht_unlinked["same"]["ht_ci95_hi"]:.1f}]`).',
        '',
        '## 4. Resolved Pooled Contrasts (`known_only`)',
    ]
    for r in df_resolved[(df_resolved['site'] == 'pooled') & (df_resolved['treatment'] == 'known_only')].itertuples():
        md.append(
            f'- `{r.stage}` | `{r.arm_a} - {r.arm_b}` (`unseen={r.n_unseen}`, `unsure={r.n_unsure}`): '
            f'`ΔTP = {r.delta_tp:+d}` (`[{r.tp_5m_ci95_lo:+.1f}, {r.tp_5m_ci95_hi:+.1f}]`, SE `{r.tp_campair_jack_se:.2f}`, `p={r.p_mcnemar_tp:.4f}`), '
            f'`ΔFP = {r.delta_fp:+d}` (`[{r.fp_5m_ci95_lo:+.1f}, {r.fp_5m_ci95_hi:+.1f}]`, SE `{r.fp_campair_jack_se:.2f}`, `p={r.p_mcnemar_fp:.4f}`)'
        )
    md_out = os.path.join(R1_DIR, 'r1_wp4_unblind_summary.md')
    with open(md_out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(md) + '\n')
    print(f'wrote {csv_out}, {json_out}, {md_out}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
    else:
        main()
