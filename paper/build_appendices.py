r"""Generate paper/draft/appendices.md (Appendices A-B) and paper/supplementary.md (Supplementary S1-S8),
and verify Table 1a literature counts from repository CSV/JSON data.

Read-only over manifests/, reports/, and paper/lit/.
Usage:
  python -P D:\cnt-exp\paper\build_appendices.py --check
"""
import argparse
import json
import os
import re
import sys
from collections import Counter

import pandas as pd

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(THIS_DIR)
REPORTS_DIR = os.path.join(REPO_ROOT, 'reports')
R1_DIR = os.path.join(REPORTS_DIR, 'r1')
LIT_REPORTS_DIR = os.path.join(REPORTS_DIR, 'lit')
SITE_REPORTS_DIR = os.path.join(REPORTS_DIR, 'construction_videos', 'dataset_v1')
DRAFT_DIR = os.path.join(THIS_DIR, 'draft')
MANIFEST_CSV = os.path.join(REPO_ROOT, 'manifests', 'run_manifest.csv')

sys.path.insert(0, os.path.join(THIS_DIR, 'lit'))
import build_bibliography as bb  # noqa: E402

MINUS = '−'
NDASH = '–'

ARM_LABEL_PROSE = {
    'a00': 'Zero association',
    'a01': 'Appearance only (A01)',
    'a01_full': 'A01 (full)',
    'a01_plain': 'A01 (plain)',
    'a01_win180_full': 'A01 (180 s horizon, full)',
    'em_full': 'Learned + additive (full)',
    'em_plain': 'Learned + additive (plain)',
    'em_bonus': 'Learned + additive',
    'em_bonus_full': 'Learned + additive (full)',
    'em_bonus_plain': 'Learned + additive (plain)',
    'em_gatea': 'Learned + tuned gate',
    'em_gatea_full': 'Learned + tuned gate (α = 0.90, full)',
    'em_gatea_plain': 'Learned + tuned gate (α = 0.95, plain)',
    'em_gate_full': 'Learned + fixed gate (α = 0.60, full)',
    'em_gate_plain': 'Learned + fixed gate (α = 0.60, plain)',
    'em_puregate_full': 'Learned + pure gate (α = 1.00, full)',
    'em_puregate_plain': 'Learned + pure gate (α = 1.00, plain)',
    'em_gatea_bmatch_full': 'Learned + 140-cell window gate (full)',
    'em_gatea_bmatch_plain': 'Learned + 140-cell window gate (plain)',
    'em_gatea_tunedwin_full': 'Learned + tuned-window gate (full)',
    'em_gatea_tunedwin_plain': 'Learned + tuned-window gate (plain)',
    'oracle_bonus': 'Oracle + additive',
    'oracle_bonus_full': 'Oracle + additive (full)',
    'oracle_bonus_plain': 'Oracle + additive (plain)',
    'oracle_gatea': 'Oracle + tuned gate',
    'oracle_gatea_full': 'Oracle + tuned gate (α = 0.95 cams11 / 0.80 cams16, full)',
    'oracle_gatea_plain': 'Oracle + tuned gate (α = 0.95, plain)',
    'oracle_gate_full': 'Oracle + fixed gate (α = 0.60, full)',
    'oracle_gate_plain': 'Oracle + fixed gate (α = 0.60, plain)',
    'oracle_puregate_full': 'Oracle + pure gate (α = 1.00, full)',
    'oracle_puregate_plain': 'Oracle + pure gate (α = 1.00, plain)',
    'cho': 'Cho (1.0 s) native',
    'chow': 'Cho (3 s) native',
    'cho_bonus_full': 'Cho (1.0 s) + additive (full)',
    'cho_bonus_plain': 'Cho (1.0 s) + additive (plain)',
    'chow_bonus_full': 'Cho (3 s) + additive (full)',
    'chow_bonus_plain': 'Cho (3 s) + additive (plain)',
    'lin_all': 'Lin all native',
    'lin_gt': 'Lin GT-masked native',
    'lin_all_bonus_full': 'Lin all + additive (full)',
    'lin_all_bonus_plain': 'Lin all + additive (plain)',
    'lin_gt_bonus_full': 'Lin GT-masked + additive (full)',
    'lin_gt_bonus_plain': 'Lin GT-masked + additive (plain)',
}


def _fmt(v, nd=4, signed=False, use_unicode_minus=True):
    if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == '':
        return '—'
    f = float(v)
    if signed and 0.00995 <= abs(f) < 0.01000 and nd == 4:
        # Preserve visibility below 0.010 when 4dp rounds to ±0.0100
        nd_eff = 5
    else:
        nd_eff = nd
    s = f'{f:+.{nd_eff}f}' if signed else f'{f:.{nd_eff}f}'
    if use_unicode_minus:
        s = s.replace('-', MINUS)
    return s


def _fmt_int(v, signed=False):
    n = int(round(float(v)))
    s = f'{n:+,d}' if signed else f'{n:,d}'
    return s.replace('-', MINUS)


def _en_class(c, below_margin=False):
    raw = str(c).strip()
    mp = {
        '大于': 'larger',
        '大于 (小于 0.010)': 'larger, below 0.010',
        '小于': 'smaller',
        '小于 (小于 0.010)': 'smaller, below 0.010',
        '分不出': 'not separated',
    }
    lbl = mp.get(raw, raw)
    if below_margin and lbl in ('larger', 'smaller'):
        lbl = f'{lbl}, below 0.010'
    return lbl


def _en_reading(r):
    s = str(r).strip()
    if '加性先验的 tune 均值大于门控' in s or '加性更大' in s:
        return 'additive larger'
    if '分不出' in s or '没有清楚差别' in s:
        return 'not separated'
    return s


def _en_verdict(v):
    mp = {
        'holds': 'not worse than',
        'undecided': 'undetermined',
        'undistinguished': 'not distinguishable',
        'noninf': 'non-inferiority',
        'robust': 'robust',
        'higher': 'higher',
        'lower': 'lower',
    }
    s = str(v).strip()
    return mp.get(s, s)


def _format_robust_with_half(r):
    lbl = _en_verdict(r.robust)
    if str(r.robust).strip() == 'undistinguished':
        lo = float(r.lo)
        hi = float(r.hi)
        spos = int(r.scenes_pos)
        if lo * hi > 0 and spos in (1, 2):
            lbl = 'not distinguishable (interval excludes 0, scenes inconsistent)'
    return lbl


def _fmt_cmp_label(raw_cmp):
    parts = str(raw_cmp).split('-')
    if len(parts) == 2:
        a, b = parts
        return f'{a} {MINUS} {b}'
    return str(raw_cmp).replace(' - ', f' {MINUS} ')


def classify_lit_source(key, entry):
    form = bb.form(entry)
    if form == 'none':
        return 'none'
    src = entry['prior_usage']['prior_source'].lower()
    if key in ('ChoYoon2019PRL', 'Assari2016arXiv_PSE', 'Gilbert2008CVIU', 'Pasula1999IJCAI'):
        return 'topo_nolabel'
    if key in ('Hsu2021TCLM', 'Ren2021InSTD', 'Wang2019stReID', 'Specker2022EUSIPCO', 'Dietlmeier2022TemporalConstraints', 'Hsu2020TrafficAware', 'Javed2003Disjoint', 'Kim2023STVehicleReID', 'Kim2026ARGOS', 'Kim2026CIM'):
        return 'topo_labelled'
    if key in ('Huang2023TransformerCLM', 'Liu2021CrossroadZones', 'Ryu2025EC3CameraNetwork', 'Cherdchusakulchai2024CVPRW_AIC', 'Chung2022Contextual', 'Yang2022BoxGrained', 'Yao2022ZoneGateTimeDecay', 'Ye2021RobustMTMC'):
        return 'topo_given'
    if 'no topology' in src or 'camera identity only' in src or key in ('KonstantinouBrilakis2018MatchingAcrossViews', 'Li2019DiDiSoftTime', 'Li2022AICity', 'Li2026_ISARC_HRC', 'Tang2019CityFlow', 'Zhang2018MultiViewMatchingISARC', 'Tran2024CVPRW_AIC'):
        return 'geom_ttl'
    if any(t in src for t in ('no identity label', 'pseudo-label', 'unlabelled', 'unsupervised', 'self-estimated', 'learned online', 'environment statistics', 'geometry (camera path')):
        return 'topo_nolabel'
    raise ValueError(f'Unmapped deep lit entry: {key} ({src})')


def compute_table1a_markdown():
    themes, checks, _ = bb.load()
    ents, _ = bb.merge(themes)
    gone = {k for k, cs in checks.items() if not any(c['exists'] for _, c in cs)}
    keep = {k: e for k, e in ents.items() if k not in gone}

    deep = [
        (k, e) for k, e in sorted(keep.items())
        if e['read_scope'] in bb.DEEP and e['prior_usage']['fusion_form'] != 'not_applicable' and k not in bb.RETRACTED
    ]
    assert len(deep) == 54, f'Expected 54 non-retracted deep-read classifiable entries, got {len(deep)}'

    rows_meta = [
        ('topo_given', 'Topology / transit time: given or hand-set'),
        ('topo_labelled', 'Topology / transit time: learned from labelled IDs'),
        ('topo_nolabel', 'Topology / transit time: learned without ID labels'),
        ('geom_ttl', 'Calibrated geometry, overlap or fixed TTL only'),
        ('none', 'No spatio-temporal or geometric prior'),
    ]
    cols = ['hard_gate', 'soft_mb', 'mixed', 'learned_fusion', 'soft_additive', 'none', 'unknown']

    counts = {rk: Counter() for rk, _ in rows_meta}
    cmps = Counter()
    for k, e in deep:
        cat = classify_lit_source(k, e)
        f = bb.form(e)
        if f in ('soft_multiplicative', 'bayesian_or_probabilistic'):
            fc = 'soft_mb'
        elif f in ('hard_gate', 'mixed', 'learned_fusion', 'soft_additive', 'none', 'unknown'):
            fc = f
        else:
            raise ValueError(f'Unexpected form {f} for {k}')
        counts[cat][fc] += 1
        if e['prior_usage']['compares_hard_vs_soft'] == 'yes':
            cmps[cat] += 1

    tot = Counter()
    for rk, _ in rows_meta:
        for c in cols:
            tot[c] += counts[rk][c]
    assert sum(tot.values()) == 54
    assert tot['hard_gate'] == 19
    assert tot['soft_mb'] == 9
    assert tot['mixed'] == 19
    assert tot['learned_fusion'] == 1
    assert tot['soft_additive'] == 2
    assert tot['none'] == 3
    assert tot['unknown'] == 1
    assert counts['topo_given']['soft_additive'] + counts['topo_labelled']['soft_additive'] + counts['topo_nolabel']['soft_additive'] == 0
    assert sum(cmps.values()) == 3

    md = [
        '| Prior category and source | Entries | Hard gate / window | Soft mult. / Bayesian | Mixed | Learned fusion | Pure additive (no gate) | No prior | Unstated | Hard vs soft compared |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for rk, label in rows_meta:
        c = counts[rk]
        n_ent = sum(c[col] for col in cols)
        md.append(
            f'| {label} | {n_ent} | {c["hard_gate"]} | {c["soft_mb"]} | {c["mixed"]} | '
            f'{c["learned_fusion"]} | {c["soft_additive"]} | {c["none"]} | {c["unknown"]} | {cmps[rk]} |'
        )
    md.append(
        f'| **Total (method read, non-retracted)** | **54** | **{tot["hard_gate"]}** | **{tot["soft_mb"]}** | '
        f'**{tot["mixed"]}** | **{tot["learned_fusion"]}** | **{tot["soft_additive"]}** | **{tot["none"]}** | **{tot["unknown"]}** | **{sum(cmps.values())}** |'
    )
    return '\n'.join(md), counts, tot


# ==============================================================================
# IN-TEXT APPENDICES (Appendix A & Appendix B -> paper/draft/appendices.md)
# ==============================================================================

def build_in_text_app_a():
    pc = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_pred_contrasts_m4-pred-v1.csv'))
    ec = pd.read_csv(os.path.join(R1_DIR, 'appb_error_channels.csv'))
    br = pd.read_csv(os.path.join(R1_DIR, 'appb_regimes_bridge.csv'))
    cb = pd.read_csv(os.path.join(R1_DIR, 'mtmmc_r1_controls_bootstrap.csv'))
    db = pd.read_csv(os.path.join(R1_DIR, 'r1_delta1_2_3_bootstrap.csv'))
    lo = pd.read_csv(os.path.join(R1_DIR, 'r1_loso10_summary_ci.csv'))

    L = [
        '## Appendix A. Terminology Crosswalk, Predicted-Front-End Diagnostics, and Post-Hoc Robustness Controls',
        '',
        '> **Evidence levels**: Tables A.1 provides archive code mapping; Tables A.2–A.3 report Tier T predicted-front-end diagnostics (`YOLO11l + ByteTrack`, six MTMMC tune scenes); Table A.4 summarizes Tier R post-hoc robustness test controls (evaluated on the frozen MTMMC GT front end). None modifies the Tier C verdicts in Section 5.',
        '',
        '### Table A.1. Manuscript-to-archive method and protocol crosswalk',
        '',
        '| Manuscript label | Archive row / comparison code | Definition and role |',
        '|---|---|---|',
        '| Zero association | `a00` | Within-camera tracklets kept distinct; zero cross-camera links (`IDF1` floor). |',
        '| Appearance-only baseline (A01) | `a01_full`, `a01_plain` | Cosine appearance similarity only (`λ = 0`, no topology or time prior). |',
        '| Learned + additive prior | `em_full`, `em_plain`, `em_bonus` | EM-inferred topology + soft additive KDE/histogram prior (`s + λ π`, full $\\mathcal{C}_{\\mathrm{all}}$). |',
        '| Learned + tuned window gate | `em_gatea_full`, `em_gatea_plain` | EM topology with hard window gate and α-weighted prior inside window (`α = 0.90` full, `0.95` plain). |',
        '| Learned + fixed gate (α = 0.6) | `em_gate_full`, `em_gate_plain` | Pre-specified α = 0.60 window gate (`Tier D` co-reported rows). |',
        '| Learned + pure gate (α = 1.0) | `em_puregate_full`, `em_puregate_plain` | Window-only candidate restriction without inside-window prior bonus (`Tier R` control). |',
        '| Window-tuned gate (Delta-1) | `em_gatea_tunedwin_*`, `em_gatea_bmatch_*` | Jointly selected window `(K_w, min_tr, min_pct, w_p, w_t)` and 140-cell budget match (`Tier R`). |',
        '| Opponents (`Cho 1.0 s / 3 s`, `Lin all / GT`) | `cho`, `chow`, `lin_all`, `lin_gt` (`_bonus` for additive) | Unlabelled topology baselines under native scoring or additive scoring on their fitted topology. |',
        '| Oracle topology | `oracle_bonus_*`, `oracle_gatea_*` | Ground-truth-fitted transition topology (`Claims 3a–3b` reference). |',
        '| Protocols (`full` / `plain`) | `_full`, `_plain` | `full` retains same-camera re-entry and zero-gap overlap pairs; `plain` excludes both. |',
        '',
        '### Table A.2. Primary contrasts on the predicted tracklet front end (`YOLO11l + ByteTrack`, six tune scenes; Tier T)',
        '',
        '| Cell | Contrast | GT front end (`F`) | Predicted, frozen (`F`) | Predicted, reselected `τ` (`R1`) | Predicted, joint reselection (`R2`) |',
        '|---|---|---|---|---|---|',
    ]
    cmp_names_a2 = {
        '1a': 'Learned + additive − A01',
        '1b': 'Learned + tuned gate − A01',
        '1c': 'Learned + additive − learned + tuned gate',
        'ref': 'Oracle + additive − oracle + tuned gate',
        '2_cho': 'Learned + additive − Cho (1.0 s) + additive',
        '2_lin_all': 'Learned + additive − Lin all + additive',
        '2_lin_gt': 'Learned + additive − Lin GT-masked + additive',
        '3a': 'Oracle + additive − A01',
        '3b': 'Learned + additive − oracle + additive',
    }
    for cs in ('cams11', 'cams16'):
        for st in ('full', 'plain'):
            sub = pc[(pc['camera_set'] == cs) & (pc['setting'] == st) & (pc['primary'] == True)]
            for cname in ('1a', '1b', '1c', 'ref', '2_cho', '2_lin_all', '2_lin_gt', '3a', '3b'):
                gt_r = sub[(sub['front'] == 'gt') & (sub['rule'] == 'F') & (sub['contrast'] == cname)]
                if gt_r.empty:
                    continue
                g_row = gt_r.iloc[0]
                g_bm = bool(g_row['below_margin']) if 'below_margin' in g_row else False
                g_str = f'{_fmt(g_row.diff_tune, signed=True)} ({_en_class(g_row["class"], g_bm)})'
                parts = [g_str]
                for rule in ('F', 'R1', 'R2'):
                    pr_r = sub[(sub['front'] == 'pred') & (sub['rule'] == rule) & (sub['contrast'] == cname)]
                    if pr_r.empty:
                        parts.append('—')
                    else:
                        prow = pr_r.iloc[0]
                        p_bm = bool(prow['below_margin']) if 'below_margin' in prow else False
                        sw = ' [switch]' if (rule == 'F' and str(g_row['class']).startswith('大于') and str(prow['class']) == '小于') else ''
                        parts.append(f'{_fmt(prow.diff_tune, signed=True)} ({_en_class(prow["class"], p_bm)}{sw})')
                L.append(f'| {cs} {st} | {cmp_names_a2[cname]} | ' + ' | '.join(parts) + ' |')
    L += [
        '',
        '*Note:* `[switch]` marks the eight frozen contrasts (`F`) that switched from `larger` on GT tracklets to `smaller` on predicted tracklets (seven of eight have magnitude below `0.010`). `R1` reselects the acceptance threshold via nested leave-one-scene-out; `R2` jointly reselects threshold and prior weight (`—`: not run for opponent rows; `1a` under `R2` uses the `R1` threshold of `A01`). Differences under `full` include same-camera re-entry links and carry duplicate GT credit upper bounds of `0.010–0.031` across tune scenes.',
        '',
        '### Table A.3. Predicted-front-end error channels and short-tracklet filtering bridge (six tune scenes; Tier T)',
        '',
        '| Camera set | Front end / split | Negative `p98` | Pos. cosine mean (pure / mixed) | Purity: pure / mixed / unmapped | Adjacent neg.-`Δt` share | Short `<46` f share (`unmapped` rate) | Filtered `1a` (`Filter_len46`, `full` / `plain`) |',
        '|---|---|---:|---|---|---|---|---|',
    ]
    ec_t = ec[ec['split'] == 'tune']
    for cs in ('cams16', 'cams11'):
        sub = ec_t[ec_t['camera_set'] == cs]
        br_f46 = br[(br['split'] == 'tune') & (br['camera_set'] == cs) & (br['regime'] == 'Filter_len46')]
        f46_full = (
            br_f46[(br_f46['setting'] == 'full') & (br_f46['row'] == 'em_bonus')]['idf1'].mean()
            - br_f46[(br_f46['setting'] == 'full') & (br_f46['row'] == 'a01')]['idf1'].mean()
        )
        f46_plain = (
            br_f46[(br_f46['setting'] == 'plain') & (br_f46['row'] == 'em_bonus')]['idf1'].mean()
            - br_f46[(br_f46['setting'] == 'plain') & (br_f46['row'] == 'a01')]['idf1'].mean()
        )
        L.append(
            f'| {cs} | GT tracklets (tune mean) | {sub["gt_neg_p98"].mean():.4f} | {sub["gt_pos_cos_mean"].mean():.4f} / — | 1.000 / 0.000 / 0.000 | '
            f'{sub["gt_adj_neg_dt_share"].mean():.3f} | — | Baseline reference |'
        )
        L.append(
            f'| {cs} | Predicted tracklets (tune mean) | {sub["pred_neg_p98"].mean():.4f} | '
            f'{sub["pred_pure_pos_cos_mean"].mean():.4f} / {sub["pred_mixed_pos_cos_mean"].mean():.4f} | '
            f'{sub["pred_frac_pure_100"].mean():.3f} / {sub["pred_frac_mixed_maj"].mean():.3f} / {sub["pred_frac_unmapped"].mean():.3f} | '
            f'{sub["pred_pure_adj_neg_dt_share"].mean():.3f} (pure) / {sub["pred_mixed_adj_neg_dt_share"].mean():.3f} (mixed) | '
            f'{sub["pred_short_lt46_share"].mean():.3f} ({sub["pred_short_lt46_unmapped_rate"].mean():.3f}) | '
            f'{_fmt(f46_full, signed=True)} / {_fmt(f46_plain, signed=True)} |'
        )
    L += [
        '',
        '### Table A.4. Summary of post-hoc robustness test controls on MTMMC (GT tracklets; Tier R)',
        '',
        '| Control family | Cell | Comparison | Point diff (`30 s` `95%` BCa CI) | Scenes pos (`B = 10,000` / `LOSO-10`) | Reading |',
        '|---|---|---|---:|---:|---|',
    ]
    t_a4_specs = [
        ('Pure gate (`α = 1.0`)', cb, 'cams11', 'em_full-em_puregate_full', 'Learned additive − pure gate (full)'),
        ('Pure gate (`α = 1.0`)', cb, 'cams11', 'em_plain-em_puregate_plain', 'Learned additive − pure gate (plain)'),
        ('Pure gate (`α = 1.0`)', cb, 'cams16', 'em_full-em_puregate_full', 'Learned additive − pure gate (full)'),
        ('Pure gate (`α = 1.0`)', cb, 'cams16', 'em_plain-em_puregate_plain', 'Learned additive − pure gate (plain)'),
        ('Symmetric `V` (`Add−Gate`)', cb, 'cams11', 'em_sym_add_full-em_sym_gate_full', 'Additive(`V_add`) − tuned gate(`V_gate`, full)'),
        ('Symmetric `V` (`Add−Gate`)', cb, 'cams16', 'em_sym_add_full-em_sym_gate_full', 'Additive(`V_add`) − tuned gate(`V_gate`, full)'),
        ('Equal budget (`140` cells)', cb, 'cams11', 'ours_b140_full-a01_full', 'Learned additive (140-cell) − A01 (full)'),
        ('Equal budget (`140` cells)', cb, 'cams16', 'ours_b140_full-a01_full', 'Learned additive (140-cell) − A01 (full)'),
        ('`Delta-1` window-tuned gate', db, 'cams11', 'em_full-em_gatea_tunedwin_full', 'Learned additive − tuned-window gate (full)'),
        ('`Delta-1` window-tuned gate', db, 'cams16', 'em_full-em_gatea_tunedwin_full', 'Learned additive − tuned-window gate (full)'),
        ('`Delta-2` `2×2` main effects', db, 'cams16', 'em_2x2_ME_cand_full', 'Candidate expansion (`C_all − C_win`, full)'),
        ('`Delta-2` `2×2` main effects', db, 'cams16', 'em_2x2_ME_form_full', 'Score form (`additive − convex`, fixed `C`, full)'),
    ]
    for fam, df_src, cs, cmp_k, label in t_a4_specs:
        r = df_src[(df_src['block_s'] == 30) & (df_src['metric'] == 'idf1_fixed') & (df_src['camera_set'] == cs) & (df_src['comparison'] == cmp_k)].iloc[0]
        rd = str(r['verdict_r1m2']) if 'verdict_r1m2' in r else ('higher' if float(r['lo_used']) > 0 and int(r['scenes_pos']) == 3 else ('interval excludes 0, scenes inconsistent' if float(r['lo_used']) * float(r['hi_used']) > 0 and int(r['scenes_pos']) in (1, 2) else 'interval contains 0'))
        L.append(
            f'| {fam} | {cs} | {label} | {_fmt(r["observed"], signed=True)} ([{_fmt(r["lo_used"], signed=True)}, {_fmt(r["hi_used"], signed=True)}]) | '
            f'{int(r["scenes_pos"])}/3 | {rd} |'
        )
    # Add LOSO-10 key rows
    l10_specs = [
        ('cams11', 'em_b140_full-a01_full', 'LOSO-10: Learned additive (140) − A01 (full)'),
        ('cams16', 'em_b140_full-a01_full', 'LOSO-10: Learned additive (140) − A01 (full)'),
        ('cams11', 'em_b140_full-em_gatea_win_full', 'LOSO-10: Learned additive (140) − window-tuned gate (full)'),
        ('cams16', 'em_b140_full-em_gatea_win_full', 'LOSO-10: Learned additive (140) − window-tuned gate (full)'),
        ('cams11', 'em_b140_plain-em_gatea_win_plain', 'LOSO-10: Learned additive (140) − window-tuned gate (plain)'),
        ('cams16', 'em_b140_plain-em_gatea_win_plain', 'LOSO-10: Learned additive (140) − window-tuned gate (plain)'),
    ]
    for cs, cmp_k, label in l10_specs:
        r = lo[(lo['camera_set'] == cs) & (lo['comparison'] == cmp_k) & (lo['metric'] == 'idf1')].iloc[0]
        rd = f'Wilcoxon p = {r["p_wilcoxon"]:.4f}'
        L.append(
            f'| `Delta-4` `LOSO-10` (10 scenes) | {cs} | {label} | {_fmt(r["pooled_diff"], signed=True)} ([{_fmt(r["pooled_ci95_lo"], signed=True)}, {_fmt(r["pooled_ci95_hi"], signed=True)}]) | '
            f'{int(r["scenes_pos"])}/10 | {rd} |'
        )
    L.append('')
    return L


def build_in_text_app_b():
    calib = json.load(open(os.path.join(SITE_REPORTS_DIR, 'stage3_calibrated_params_v1.json'), encoding='utf-8'))
    assoc = pd.read_csv(os.path.join(SITE_REPORTS_DIR, 'stage3_association_summary_v1.csv'))
    post = json.load(open(os.path.join(SITE_REPORTS_DIR, 'stage3_postclean_sensitivity_v1.json'), encoding='utf-8'))
    cg = pd.read_csv(os.path.join(SITE_REPORTS_DIR, 'clock_grid_summary_v2.csv'))
    ht = pd.read_csv(os.path.join(R1_DIR, 'r1_site_horizon_and_tau_ci.csv'))
    rb = pd.read_csv(os.path.join(R1_DIR, 'r1_site_raw_vs_cleaned_baseline.csv'))
    ds = pd.read_csv(os.path.join(R1_DIR, 'r1_deid_reid_shift.csv'))
    ext_w = pd.read_csv(os.path.join(R1_DIR, 'r1_wp4_extended_arms.csv'))
    res_c = pd.read_csv(os.path.join(R1_DIR, 'r1_wp4_resolved_contrasts.csv'))
    wp4_sum = json.load(open(os.path.join(R1_DIR, 'r1_wp4_unblind_summary.json'), encoding='utf-8'))

    site_code = {'suhexi': 'site-SH', 'jinan_ch': 'site-JN', 'xian': 'site-XA'}
    tau_ci = ht[ht['kind'] == 'tau_cluster_ci']

    L = [
        '## Appendix B. Construction-Site Exploratory Study: Transfer Equations, Diagnostics, and Unblinded Checks',
        '',
        '> **Evidence level**: Tier L (external exploratory construction-site study across 3 sites and 25 active cameras; no target-site identity labels used in topology learning, calibration, or association; not confirmatory). Both regimes start from MTMMC tune values selected on labelled scenes of that single network (`N = 155,563` MTMMC predicted-front-end negative pairs used as false-positive anchor).',
        '',
        '### B.1 Unlabelled transfer equations (`Regime S`) and self-edge isolation (`Section 7`)',
        '',
        '1. **Unlabelled quantile transfer (`Regime S`)**: Let $\\mathcal{N}_d$ be the empirical cosine distribution of temporally overlapping ($\\ge 2\\text{ s}$) same-camera tracklet pairs on site $d$ (necessarily distinct workers; $615 / 5{,}498 / 467$ pairs on `site-SH / site-JN / site-XA`), and let $q_{\\mathrm{MTMMC}}(\\tau)$ be the tail exceedance rate of $\\tau$ on the $N = 155{,}563$ MTMMC negative pairs. The calibrated site threshold is $\\tau_{\\mathrm{site}, d}(\\tau) = \\mathrm{clip}\\!(Q_{\\mathcal{N}_d}(1 - q_{\\mathrm{MTMMC}}(\\tau)),\\; \\tau,\\; 0.95)$, giving shift $\\Delta\\tau_d = \\tau_{\\mathrm{site}, d}(0.85) - 0.85$ (`full`) or $\\tau_{\\mathrm{site}, d}(0.80) - 0.80$ (`plain`). `A01` adopts $\\tau_{\\mathrm{site}, d}$ directly; additive-prior arms and `Lin all` shift their MTMMC acceptance threshold by $+\\Delta\\tau_d$ (capped at `0.98`); `α`-gate arms shift by $+\\alpha\\,\\Delta\\tau_d$ (capped at `0.95`); and `Cho` thresholds map through Cho’s score transform.',
        '2. **Outdoor horizon and EM guard**: Under `Regime S`, the E0 outdoor horizon is set to `180 s`, per-camera outgoing degree is capped at $K_{\\max}(\\mathrm{cam}) = 3$, minimum signed transitions per edge at `3`, minimum directional sample at $n_{\\min} = 8$, and EM restarts when `self_edge_share >= 0.25`. For the self-edge isolation control (`em_full_iso`), self-edges are zeroed inside the column-stochastic normalization denominator so only cross-camera edges compete during association prior scoring.',
        '3. **Protocol contrast (`W` vs `CF2`)**: The whole-window protocol (`W`) learns topology and performs association over the full site recording; the two-fold temporal cross-fit (`CF2`) splits the recording chronologically into halves, fits topology on one half, and evaluates association on the held-out half.',
        '',
        '### Table B.1. Active 25-camera clock alignment, same-camera negative pairs, and `Regime S` cluster bootstrap CIs (`B = 5,000` over cameras)',
        '',
        '| Site | Active cams ($G$) | Cleaned `keep` tracklets | Duration (min) | Wall-clock coverage min–max (`%`) | Median grid error min–max (ms) | Same-cam neg pairs (95% cluster CI) | Observed `tau_site (0.75 / 0.80 / 0.85)` | `95%` cluster CI on `tau_site(0.85)` |',
        '|---|---:|---:|---:|---|---|---|---|---|',
    ]
    for site in ('suhexi', 'jinan_ch', 'xian'):
        so = calib['sites'][site]
        mt, dg = so['meta'], so['calibration_diag']
        csub = cg[cg['site'] == site]
        tci = tau_ci[tau_ci['site'] == site].set_index('metric')
        n_ci = tci.loc['n_neg_pairs']
        t85_ci = tci.loc['tau_085']
        sc = site_code[site]
        L.append(
            f'| `{sc}` | {len(mt["cameras"])} | {_fmt_int(mt["n_tracks"])} | {mt["duration_min"]:.2f} | '
            f'{csub["grid_coverage_pct"].min():.2f}{NDASH}{csub["grid_coverage_pct"].max():.2f} | '
            f'{csub["grid_err_med_ms"].min():.1f}{NDASH}{csub["grid_err_med_ms"].max():.1f} | '
            f'{_fmt_int(dg["n_neg_pairs"])} ([{_fmt_int(n_ci["ci95_lo"])}, {_fmt_int(n_ci["ci95_hi"])}]) | '
            f'{dg["tau_site_075"]:.4f} / {dg["tau_site_080"]:.4f} / {dg["tau_site_085"]:.4f} | '
            f'[{t85_ci["ci95_lo"]:.4f}, {t85_ci["ci95_hi"]:.4f}] |'
        )
    L += [
        '',
        '*Note:* Cluster bootstrap resamples the $G \\in \\{8, 10, 7\\}$ cameras with replacement (`B = 5,000`); when an observed site percentile falls slightly below the bootstrap `95%` lower percentile (`site-JN` and `site-XA`), this reflects finite-$G$ resampling with replacement over duplicated camera self-pairs rather than bias in calibration.',
        '',
        '### Table B.2. Stage-1 raw vs Stage-2 cleaned baseline, `precise_face_ensemble_v4` ReID invariance, and `60–300 s` horizon sweep (`Regime S / W`)',
        '',
        '| Site | Check / Variant | Tracklets (`keep`) | `em_full` undir F1 / spec | `A01` / `Add` / `Gate` links | Extra metric (`self_cos` / `Jaccard` vs raw / known TP:FP) |',
        '|---|---|---:|---|---|---|',
    ]
    for site in ('suhexi', 'jinan_ch', 'xian'):
        sc = site_code[site]
        for stg, stg_lbl in (('stage1_raw_unedited', 'Stage-1 raw tracklets (unedited)'), ('stage2_cleaned', 'Stage-2 cleaned tracklets')):
            rr = rb[(rb['site'] == site) & (rb['clean_stage'] == stg) & (rb['method'] == 'em_full')].iloc[0]
            L.append(
                f'| `{sc}` | {stg_lbl} | {_fmt_int(rr["n_tracks"])} | {rr["undir_f1"]:.3f} / {rr["specificity"]:.3f} | '
                f'{int(rr["a01_full_links"])} / {int(rr["em_bonus_full_links"])} / {int(rr["em_gatea_full_links"])} | '
                f'neg pairs = {_fmt_int(rr["n_neg_pairs"])}, self edges = {int(rr["n_self_edges"])} |'
            )
        for vname, vlbl in (('5pt_yunet', 'De-ID shift (`5pt_yunet` vs raw)'), ('precise_face_v3', 'De-ID shift (`precise_face_ensemble_v4` vs raw)')):
            dr_b = ds[(ds['site'] == site) & (ds['variant'] == vname) & (ds['arm'] == 'em_bonus_full')].iloc[0]
            dr_g = ds[(ds['site'] == site) & (ds['variant'] == vname) & (ds['arm'] == 'em_gatea_full')].iloc[0]
            dr_a = ds[(ds['site'] == site) & (ds['variant'] == vname) & (ds['arm'] == 'a01_full')].iloc[0]
            L.append(
                f'| `{sc}` | {vlbl} | {_fmt_int(dr_b["n_tracks"])} | {dr_b["em_full_topo_undir_f1"]:.3f} / {dr_b["em_full_topo_spec"]:.3f} | '
                f'{int(dr_a["n_pred_handoff_links"])} / {int(dr_b["n_pred_handoff_links"])} / {int(dr_g["n_pred_handoff_links"])} | '
                f'self cos = {dr_b["self_cos_mean_vs_raw"]:.4f}; Jaccard (Add/Gate) = {dr_b["jaccard_vs_raw_crop"]:.3f}/{dr_g["jaccard_vs_raw_crop"]:.3f} |'
            )
        for ts_v in (60, 120, 240, 300):
            hr = ht[(ht['kind'] == 'horizon_sweep') & (ht['site'] == site) & (ht['T_s'] == ts_v)].iloc[0]
            L.append(
                f'| `{sc}` | Physical horizon $T = {ts_v}\\text{{ s}}$ | — | {hr["em_full_undir_f1"]:.3f} / {hr["em_full_spec"]:.3f} | '
                f'{int(hr["a01_full_links"])} / {int(hr["em_bonus_full_links"])} / {int(hr["em_gatea_full_links"])} | '
                f'recall = {hr["em_full_rec"]:.3f} |'
            )
    L += [
        '',
        '### Table B.3. Additional site sensitivity controls: self-edge isolation (`em_full_iso`), pure gate (`α = 1.0`), `a01_win180`, threshold-matched additive, `CF2` cross-fit, and post-hoc crop pruning (`29` tracklets)',
        '',
        '| Site | Control / Protocol | Arm | Undir F1 / Spec (topo) | Cross-cam links | Resolved known TP / FP (unsure; unseen) |',
        '|---|---|---|---:|---:|---|',
    ]
    b3_arms = ('a01_win180_full', 'em_puregate_full', 'em_bonus_matched_full', 'em_bonus_full_iso', 'em_gatea_full_iso')
    for site in ('suhexi', 'jinan_ch', 'xian'):
        sc = site_code[site]
        for arm in b3_arms:
            r = ext_w[(ext_w['site'] == site) & (ext_w['stage'] == 'stage2_cleaned') & (ext_w['arm'] == arm)]
            if r.empty:
                continue
            r = r.iloc[0]
            arm_lbl = 'Learned + threshold-matched additive (full)' if arm == 'em_bonus_matched_full' else ARM_LABEL_PROSE.get(arm, arm)
            L.append(
                f'| `{sc}` | `Regime S / W` | {arm_lbl} | {r["topo_undir_f1"]:.3f} / {r["topo_spec"]:.3f} | '
                f'{int(r["n_pred_handoff_links"])} | {int(r["known_same_tp"])} / {int(r["known_diff_fp"])} ({int(r["n_unsure"])} unsure; {int(r["n_unseen"])} unseen) |'
            )
        # CF2 triad from stage3_association_summary_v1.csv
        for arm in ('a01_full', 'em_bonus_full', 'em_gatea_full'):
            ca = assoc[(assoc['site'] == site) & (assoc['regime'] == 'S') & (assoc['protocol'] == 'CF2') & (assoc['arm'] == arm)]
            if ca.empty:
                continue
            ca = ca.iloc[0]
            L.append(
                f'| `{sc}` | `Regime S / CF2` (2-fold split) | {ARM_LABEL_PROSE.get(arm, arm)} | — | {int(ca["n_pred_handoff_links"])} | see `Supplementary S8` |'
            )
        # Post-clean pruning sensitivity
        sd = post['sites'][site]
        es = post['edits_summary'][site]
        ac = sd['association_counts']
        em_t = sd['topology']['em_full']
        ep_t = sd['topology']['em_plain']
        def _exact_f1_spec(td):
            tp, fp, fn = td['undir_tp'], td['undir_fp'], td['undir_fn']
            f1 = (2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) > 0 else 0.0
            np_, nfp = td['null_pairs'], td['null_fp']
            spec = ((np_ - nfp) / np_) if np_ > 0 else 1.0
            return f'{f1:.3f} / {spec:.3f}'
        L.append(
            f'| `{sc}` | Post-hoc crop pruning (`{es["n_edited"]}` tr, `{es["n_deleted_crops"]}` crops) | Learned `full` / `plain` (`after`) | '
            f'{_exact_f1_spec(em_t)} (`plain`: {_exact_f1_spec(ep_t)}) | '
            f'`A01/Add/Gate` = {ac["a01_full"]["n_pred_handoff_links"]}/{ac["em_bonus_full"]["n_pred_handoff_links"]}/{ac["em_gatea_full"]["n_pred_handoff_links"]} | '
            f'pooled `known_only` ΔTP/ΔFP = `+21 / −8` (`Add−A01`), `+28 / +4` (`Gate−A01`), `−7 / −12` (`Add−Gate`; `0` unseen) |'
        )
    L += [
        '',
        '*Note (post-hoc crop pruning)*: Re-running after deleting `77` background-contaminated crops from `29` tracklets spotted during blinded review changes `site-SH` learned `plain` undirected F1 from `0.667` to `0.600`. With all `35`, `41`, and `34` newly induced disagreements resolved in the supplementary blinded audit (`0` unseen), pooled `known_only` differences stand at `+21 / −8` (`Add−A01`, `p_TP = 0.0170`), `+28 / +4` (`Gate−A01`, `p_TP = 0.0018`), and `−7 / −12` (`Add−Gate`, `p_FP = 0.0576`; strict `−7 / −18`, `p_FP = 0.0096`; Table B.4).',
        '',
        '### Table B.4. Stage-3 `2×2` discordant McNemar tests, `K`-matched / threshold-matched controls, and post-pruning blinded resolutions',
        '',
        '| Scope | Contrast / Stage | Treatment / Matching | Discordant (`only A` / `only B`, unseen) | `ΔTP` (`95%` 5-min CI; jack SE) | `ΔFP` (`95%` 5-min CI; jack SE) | Exact McNemar `p_TP` / `p_FP` |',
        '|---|---|---|---:|---|---|---|',
    ]
    b4_specs = [
        ('stage2_cleaned', 'pooled', 'em_bonus_full', 'em_gatea_full', 'known_only', 'Pooled: Learned + add − tuned gate', 'Stage-2 (`known_only`, `95 vs 112`)'),
        ('stage2_cleaned', 'pooled', 'em_bonus_full', 'a01_full', 'known_only', 'Pooled: Learned + add − A01', 'Stage-2 (`known_only`, `95 vs 82`)'),
        ('stage2_cleaned', 'pooled', 'em_gatea_full', 'a01_full', 'known_only', 'Pooled: Learned + gate − A01', 'Stage-2 (`known_only`, `112 vs 82`)'),
        ('stage2_cleaned', 'suhexi', 'em_bonus_full', 'em_gatea_full', 'known_only', '`site-SH`: Learned + add − tuned gate', 'Stage-2 (`known_only`, `81 vs 88`)'),
        ('stage2_cleaned', 'jinan_ch', 'em_bonus_full', 'em_gatea_full', 'known_only', '`site-JN`: Learned + add − tuned gate', 'Stage-2 (`known_only`, `14 vs 24`)'),
        ('stage2_cleaned', 'pooled', 'em_bonus_k_gate_full', 'em_gatea_full', 'known_only', 'Pooled: `Add_K(Gate) − Gate`', 'Stage-2 `K`-matched (`112 vs 112`)'),
        ('stage2_cleaned', 'pooled', 'em_bonus_full', 'em_gatea_k_add_full', 'known_only', 'Pooled: `Add − Gate_K(Add)`', 'Stage-2 `K`-matched (`95 vs 95`)'),
        ('stage2_cleaned', 'suhexi', 'em_bonus_k_gate_full', 'em_gatea_full', 'known_only', '`site-SH`: `Add_K(Gate) − Gate`', 'Stage-2 `K`-matched (`88 vs 88`)'),
        ('stage2_cleaned', 'jinan_ch', 'em_bonus_k_gate_full', 'em_gatea_full', 'known_only', '`site-JN`: `Add_K(Gate) − Gate`', 'Stage-2 `K`-matched (`24 vs 24`)'),
        ('stage2_cleaned', 'pooled', 'em_bonus_matched_full', 'em_gatea_full', 'known_only', 'Pooled: `Add_matched − Gate`', 'Stage-2 threshold-matched (`152 vs 112`)'),
        ('stage2_cleaned', 'pooled', 'em_bonus_full_iso', 'em_gatea_full_iso', 'known_only', 'Pooled: `Add_iso − Gate_iso`', 'Stage-2 self-isolated (`144 vs 168`)'),
        ('stage2_cleaned', 'pooled', 'em_bonus_iso_k_gateiso_full', 'em_gatea_full_iso', 'known_only', 'Pooled: `Add_iso,K − Gate_iso`', 'Stage-2 `K`-matched isolated (`169 vs 168`)'),
        ('stage2_cleaned', 'suhexi', 'em_bonus_iso_k_gateiso_full', 'em_gatea_full_iso', 'known_only', '`site-SH`: `Add_iso,K − Gate_iso`', 'Stage-2 `K`-matched isolated (`94 vs 94`)'),
        ('stage3_postclean', 'pooled', 'em_bonus_full', 'a01_full', 'known_only', 'Pooled: Post-pruning `Add − A01`', 'Stage-3 post-pruning (`known_only`)'),
        ('stage3_postclean', 'pooled', 'em_gatea_full', 'a01_full', 'known_only', 'Pooled: Post-pruning `Gate − A01`', 'Stage-3 post-pruning (`known_only`)'),
        ('stage3_postclean', 'pooled', 'em_bonus_full', 'em_gatea_full', 'known_only', 'Pooled: Post-pruning `Add − Gate`', 'Stage-3 post-pruning (`known_only`)'),
        ('stage3_postclean', 'pooled', 'em_bonus_full', 'em_gatea_full', 'strict_unsure_as_diff', 'Pooled: Post-pruning `Add − Gate`', 'Stage-3 post-pruning (`strict`)'),
        ('stage3_postclean', 'pooled', 'em_bonus_k_gate_full', 'em_gatea_full', 'known_only', 'Pooled: Post-pruning `Add_K(Gate) − Gate`', 'Stage-3 `K`-matched (`125 vs 125`)'),
    ]
    for stg, sc_key, aa, ab, trt, lbl, trt_lbl in b4_specs:
        rr = res_c[(res_c['stage'] == stg) & (res_c['site'] == sc_key) & (res_c['arm_a'] == aa) & (res_c['arm_b'] == ab) & (res_c['treatment'] == trt)].iloc[0]
        tp_s = f'{_fmt_int(rr["delta_tp"], signed=True)} ([{_fmt(rr["tp_5m_ci95_lo"], 1, signed=True)}, {_fmt(rr["tp_5m_ci95_hi"], 1, signed=True)}]; SE {rr["tp_campair_jack_se"]:.2f})'
        fp_s = f'{_fmt_int(rr["delta_fp"], signed=True)} ([{_fmt(rr["fp_5m_ci95_lo"], 1, signed=True)}, {_fmt(rr["fp_5m_ci95_hi"], 1, signed=True)}]; SE {rr["fp_campair_jack_se"]:.2f})'
        L.append(
            f'| {lbl} | `{aa}` {MINUS} `{ab}` | {trt_lbl} | '
            f'{int(rr["n_only_a"])} / {int(rr["n_only_b"])} ({int(rr["n_unseen"])}) | '
            f'{tp_s} | {fp_s} | {rr["p_mcnemar_tp"]:.4f} / {rr["p_mcnemar_fp"]:.4f} |'
        )
    pc_d = wp4_sum['supplement_pool_counts']
    rt_d = wp4_sum['intra_rater_retest_3way']
    dd_p = wp4_sum['deid_120crop_audit']['pooled']
    dd_sh = wp4_sum['deid_120crop_audit']['suhexi']
    dd_jn = wp4_sum['deid_120crop_audit']['jinan_ch']
    dd_xa = wp4_sum['deid_120crop_audit']['xian']
    ht_s = wp4_sum['unlinked_high_cos_ht']['same']
    u2 = wp4_sum['unanimous_triad']['stage2_cleaned']
    u3 = wp4_sum['unanimous_triad']['stage3_postclean']
    L += [
        '',
        f'- **Blinded supplementary verification summary (`285` new pairs + `30` re-test)**: Resolved `55/55` `postclean_triad_disc` (`17` same, `35` different, `3` unsure), `85/85` `kmatched_disc` (`6` same, `52` different, `27` unsure; yielding `0` unseen in both `K`-matched pooled contrasts), `112` `new_arm_disc` (`12` same, `76` different, `24` unsure), `3/3` remaining `agreed_triad` (`2` same, `1` different; total unanimous triad precision `{u2["same"]}/{u2["total"]}` Stage-2 and `{u3["same"]}/{u3["total"]}` post-pruning), and `30` stratified `unlinked_high_cos` candidates out of $N = {ht_s["n_pop_total"]:,d}$ (`1` same, `19` different, `10` unsure; Horvitz–Thompson $\\widehat{{N}}_{{\\mathrm{{same}}}} = {ht_s["ht_total"]:.1f}$, `{ht_s["ht_pct"]:.2f}%`, SE `{ht_s["ht_se"]:.1f}`, 95% CI `[{ht_s["ht_ci95_lo"]:.1f}, {ht_s["ht_ci95_hi"]:.1f}]`).',
        f'- **Intra-rater repeatability audit**: Across `{rt_d["n"]}` blinded re-sampled pairs (`15` prior-same, `15` prior-different), exact agreement was `{rt_d["pct"]:.1f}%` (`{rt_d["agree"]}/{rt_d["n"]}`; Cohen’s $\\kappa = {rt_d["kappa"]:.3f}$; `15/15` prior-same and `14/15` prior-different reproduced).',
        f'- **Face-redaction 120-crop human visual audit (`precise_face_ensemble_v4`)**: Across `120` stratified crops (`40` per site), identifiable face leaks were `{dd_p["miss_identifiable"]}/120` (`{dd_p["miss_pct_all"]:.2f}%`, Wilson `95%` CI `[{dd_p["miss_wilson95_all"][0]:.2f}%, {dd_p["miss_wilson95_all"][1]:.2f}%]`; `0/{dd_p["visible_faces_n"]}` visible-face leaks = `[0.00%, {dd_p["miss_wilson95_visible"][1]:.2f}%]`), misplaced non-face blurs were `{dd_p["misplaced_nonface"]}/120` (`0.00%`, CI `[0.00%, 3.10%]`), with `{dd_p["pass_masked"]}` fully masked (`{dd_sh["pass_masked"]} / {dd_jn["pass_masked"]} / {dd_xa["pass_masked"]}` on `site-SH / site-JN / site-XA`), `{dd_p["minor_edge_nonidentifiable"]}` minor non-identifiable edge exposure (`{dd_sh["minor_edge_nonidentifiable"]} / {dd_jn["minor_edge_nonidentifiable"]} / {dd_xa["minor_edge_nonidentifiable"]}`), and `{dd_p["no_visible_head"]}` rear/no-visible-face crops left unblurred (`{dd_sh["no_visible_head"]} / {dd_jn["no_visible_head"]} / {dd_xa["no_visible_head"]}`).',
        '',
    ]
    return L


# ==============================================================================
# SUPPLEMENTARY MATERIAL S1-S8 -> paper/supplementary.md
# ==============================================================================

def build_supp_s1(t1a_md):
    slog = pd.read_csv(os.path.join(LIT_REPORTS_DIR, 'r1_database_search_log_20261128.csv'))
    L = [
        '## Supplementary S1. Literature Search Log, Search Bounds, and Classification Notes',
        '',
        'The literature synthesis in `Section 2` covers 54 non-retracted deep-read studies across five scholarly databases queried through `2026-11-28` (`ScienceDirect`, `ASCE Library`, `IEEE Xplore`, `ACM Digital Library`, and `SpringerLink / arXiv`), separating full-text reads from paywalled title/abstract-only AEC items (`Section 2.4` and `Table 1`, Panel `(a)` reproduced verbatim below for archival completeness).',
        '',
        '### Table S1.1. Database search and archival verification log',
        '',
        '| Database / Platform | Search Date | Query Scope | Venue Targets | Key Hits Verified | Synthesis Scope and Notes |',
        '|---|---|---|---|---|---|',
    ]
    for r in slog.itertuples():
        disp = str(r.disposition_for_r1).replace('in lit notes', 'in Section 2')
        L.append(
            f'| {r.database} | {r.search_date} | {r.query_scope} | {r.venue_or_targets} | '
            f'{r.key_hits_identified} | {disp} |'
        )
    L += [
        '',
        '### Table S1.2. Method classification ledger (verbatim match to `Table 1`, Panel `(a)` of main manuscript)',
        '',
        t1a_md,
        '',
        '*Scope and search bounds:* `Table 1`, Panel `(a)` counts the `54` non-retracted studies examined at method-level depth from our curated corpus (`140` total bib keys incl. archival metadata updates). Coded hard-versus-soft comparison entries (`3` in Panel (a) alongside related partial studies in Panel (b)) include [Hsu2021TCLM], [Dietlmeier2022TemporalConstraints], [Li2019DiDiSoftTime], [Tang2019CityFlow], and [Lin2024SelfSupCLM], none combining an unlabelled EM transition prior with soft additive cosine combination across overlapping and non-overlapping camera topologies under matched candidate rules.',
        '',
    ]
    return L


def build_supp_s2():
    df = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_sym_select_cells_m4-sym-v1.csv'))
    us = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_usage_sensitivity_20261116.csv'))
    assert len(df) == 4
    expected_sym = {
        ('cams11', 'full'): -0.017175,
        ('cams11', 'plain'): 0.012206,
        ('cams16', 'full'): 0.031337,
        ('cams16', 'plain'): 0.034903,
    }
    L = [
        '## Supplementary S2. Pre-Test Symmetric Topology Selection and Hyperparameter Grid Sensitivity (Evidence Tier P)',
        '',
        '> **Evidence level**: Tier P (tune-only pre-test / exploratory mechanisms on six MTMMC tune scenes with GT tracklets). Serves to characterize sensitivity; does not alter `Section 5` verdicts (`Tier C`).',
        '',
        '### Table S2.1. Nested leave-one-scene-out IDF1 under symmetric topology selection (`m4-sym-v1`, six MTMMC tune scenes)',
        '',
        '| Cell | Candidate topologies in `V` (distinct edge sets) | `Add(V_add)` | `Gate(V_add)` | `Gate(V_gate)` | `Add(V_gate)` | Original gap, `Add(V_add) − Gate(V_add)` | Symmetric gap, `Add(V_add) − Gate(V_gate)` | Symmetric gap, gate `α` fixed | Reading (symmetric gap) |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---|',
    ]
    for r in df.itertuples():
        key = (r.camera_set, r.setting)
        assert abs(float(r.d_sym_nested) - expected_sym[key]) < 1e-4, (key, r.d_sym_nested)
        L.append(
            f'| {r.camera_set} {r.setting} | {int(r.n_topologies)} ({int(r.n_distinct_edge_sets)}) | '
            f'{_fmt(r.add_Vadd_nested)} | {_fmt(r.gate_Vadd_nested)} | {_fmt(r.gate_Vgate_nested)} | {_fmt(r.add_Vgate_nested)} | '
            f'{_fmt(r.d_orig_nested, signed=True)} ({r.d_orig_nested_wzl}) | '
            f'{_fmt(r.d_sym_nested, signed=True)} ({r.d_sym_nested_wzl}) | '
            f'{_fmt(r.d_sym_alpha_fixed_nested, signed=True)} | {_en_reading(r.read_d_sym)} |'
        )
    L += [
        '',
        '*Note:* `V` comprises `86` candidate topology fitting recipes under `full` (`83` distinct edge sets) and `21` under `plain` (`21` distinct edge sets). `V_add` is the topology maximizing tune IDF1 under additive scoring; `V_gate` is the topology maximizing tune IDF1 under the tuned gate (`α` free). Triples `(a/b/c)` count positive / zero / negative held-out folds of 6. In the `α`-fixed column, `α` is held at its six-scene tuned value (`0.90` `full`, `0.95` `plain`) while reselecting only topology and threshold (not fully nested). Where `V_gate` has non-zero E-step iterations (`cams16 full`, `2` iterations), `Add(V_gate)` keeps `λ` bound to the E-step setting and serves only as a descriptive lower bound.',
        '',
        '### Table S2.2. Hyperparameter grid stability across tune scenes (additive vs gate usage, `IDF1`)',
        '',
        '| Cell | Topology | Usage | Picked `(hp, min_score)` | Tune mean gain over A01 (`pos/6`) | Grid min across `(W)` cells | Share of grid cells `> 0` (`> 0.010`) | Neighbouring-threshold step (`ms_down` / `ms_up`) |',
        '|---|---|---|---|---|---|---|---|',
    ]
    us_idf = us[us['metric'] == 'idf1']
    for r in us_idf.itertuples():
        L.append(
            f'| {r.camera_set} {r.setting} | {r.topology} | {r.usage} | `({r.pick_h:.2f}, {r.pick_ms:.2f})` | '
            f'{_fmt(r.D_pick, signed=True)} ({int(r.pos_pick)}/6) | {_fmt(r.W_min, signed=True)} ({int(r.W_n)} cells) | '
            f'{r.W_share_gt0:.3f} ({r.W_share_gt_margin:.3f}) | {_fmt(r.ms_down, signed=True)} / {_fmt(r.ms_up, signed=True)} |'
        )
    L.append('')
    return L


def build_supp_s3():
    fe = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_pred_frontend_m4-pred-v1.csv'))
    pr = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_pred_rows_m4-pred-v1.csv'))
    pc = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_pred_contrasts_m4-pred-v1.csv'))
    px = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_predx_history_m4-predx-v1.csv'))
    pz = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_predz_expect_m4-predz-v1.csv'))
    br = pd.read_csv(os.path.join(R1_DIR, 'appb_regimes_bridge.csv'))

    L = [
        '## Supplementary S3. Full Predicted Tracklet Front-End Tables (`YOLO11l + ByteTrack`; Tier T)',
        '',
        '> **Evidence level**: Tier T (post-hoc predicted tracklet evaluation on the six labelled MTMMC tune scenes and dev `s01`). An untuned `YOLO11l` detector and untuned `ByteTrack` tracker replace the GT tracklet front end under three value rules: `F` (frozen GT-tuned values), `R1` (nested LOSO threshold reselection), and `R2` (nested LOSO joint threshold and prior-weight reselection). Differences under `full` carry duplicate GT credit upper bounds of `0.010–0.031` across scenes and camera sets; most `full`-protocol links are within-camera links, so `full` differences are not read as cross-camera results.',
        '',
        '### Table S3.1. Predicted tracklet quality across six tune scenes and dev `s01`',
        '',
        '| Camera set | Split | Box recall (`IoU ≥ 0.5`) | Box precision (`IoU ≥ 0.5`) | Tracklets per (camera, worker), GT | Tracklets per (camera, worker), predicted | Mean tracklet purity | Upper bound on duplicate GT credit (`IDF1`) |',
        '|---|---|---|---|---|---|---|---|',
    ]
    for cs in ('cams11', 'cams16'):
        sub_t = fe[(fe['camera_set'] == cs) & (fe['scene'] != 's01')]
        sub_d = fe[(fe['camera_set'] == cs) & (fe['scene'] == 's01')].iloc[0]
        L.append(
            f'| {cs} | Tune (6 scenes, range; purity: mean) | {sub_t["box_recall"].min():.3f}{NDASH}{sub_t["box_recall"].max():.3f} | '
            f'{sub_t["box_precision"].min():.3f}{NDASH}{sub_t["box_precision"].max():.3f} | '
            f'{sub_t["gt_tracklets_per_cam_identity"].min():.2f}{NDASH}{sub_t["gt_tracklets_per_cam_identity"].max():.2f} | '
            f'{sub_t["pred_tracklets_per_gt_cam_identity"].min():.2f}{NDASH}{sub_t["pred_tracklets_per_gt_cam_identity"].max():.2f} | '
            f'{sub_t["mean_purity"].mean():.3f} | {sub_t["multi_match_bound"].min():.3f}{NDASH}{sub_t["multi_match_bound"].max():.3f} |'
        )
        L.append(
            f'| {cs} | Dev `s01` | {sub_d["box_recall"]:.3f} | {sub_d["box_precision"]:.3f} | '
            f'{sub_d["gt_tracklets_per_cam_identity"]:.2f} | {sub_d["pred_tracklets_per_gt_cam_identity"]:.2f} | '
            f'{sub_d["mean_purity"]:.3f} | {sub_d["multi_match_bound"]:.3f} |'
        )

    L += [
        '',
        '### Table S3.2. Key rows on GT vs predicted tracklet front end (six-scene tune means; predicted dev `s01` in parentheses)',
        '',
        '| Cell | Rule (predicted front end) | A01, GT / predicted | Learned + additive, GT / predicted | Learned + tuned gate, GT / predicted | Oracle + additive, GT / predicted | Oracle + tuned gate, GT / predicted |',
        '|---|---|---|---|---|---|---|',
    ]
    key_r = ('a01', 'em_bonus', 'em_gatea', 'oracle_bonus', 'oracle_gatea')
    for cs in ('cams11', 'cams16'):
        for st in ('full', 'plain'):
            for rule in ('F', 'R1', 'R2'):
                gt_sub = pr[(pr['front'] == 'gt') & (pr['camera_set'] == cs) & (pr['setting'] == st) & (pr['rule'] == 'F')].set_index('row')
                pr_sub = pr[(pr['front'] == 'pred') & (pr['camera_set'] == cs) & (pr['setting'] == st) & (pr['rule'] == rule)].set_index('row')
                if pr_sub.empty:
                    continue
                vals = []
                for rn in key_r:
                    g_val = _fmt(gt_sub.loc[rn, 'idf1_tune']) if rn in gt_sub.index else '—'
                    if rn in pr_sub.index:
                        p_val = f'{_fmt(pr_sub.loc[rn, "idf1_tune"])} ({_fmt(pr_sub.loc[rn, "idf1_s01"], 3)})'
                    else:
                        p_val = '—'
                    vals.append(f'{g_val} / {p_val}')
                L.append(f'| {cs} {st} | {rule} | ' + ' | '.join(vals) + ' |')

    L += [
        '',
        '*Note:* GT columns always use frozen rule `F` and are repeated for reference. `A01` has no prior weight, so `R2` does not apply (`—`); contrasts against `A01` under `R2` use `A01` at `R1`.',
        '',
        '### Table S3.3. Follow-up decomposition runs on predicted tracklets (`m4-predx-v1` and `m4-predz-v1`; each swap alters multiple factors simultaneously)',
        '',
        '| Study | Descriptive result (`F`, tune scenes only; no single factor is causally isolated) |',
        '|---|---|',
    ]
    eb_f = px[(px['row'] == 'em_bonus') & (px['rule'] == 'F')].set_index(['camera_set', 'setting'])
    px_parts = []
    for cs, st in (('cams11', 'full'), ('cams11', 'plain'), ('cams16', 'full'), ('cams16', 'plain')):
        rr = eb_f.loc[(cs, st)]
        px_parts.append(f'{cs} {st}: {_fmt(rr["diff_tune"], signed=True)} ({_en_class(rr["class"], bool(rr["below_margin"]))})')
    L.append(
        '| Topology history from GT tracklets vs from predicted tracklets (both evaluated on predicted tracklets) | '
        'With duplicate GT credit removed, zero primary contrasts changed category. Under GT-tracklet history, learned + additive had lower tune IDF1 than under predicted-tracklet history in all four cells ('
        + '; '.join(px_parts)
        + '). Because swapping history alters zones, topology data, self-transitions, fitting options, and identity mapping together, this is not read as GT history being inferior. |'
    )
    L.append(
        '| `2 × 2` swap holding the other factor at predicted history: zones (`Z`) vs topology data (`D`) | '
        'Holding topology data at predicted history, swapping only `Z` to GT gives: `cams11 full` `smaller, below 0.010` (`−0.0093`), `cams16 full` `not separated`, `cams11 plain` `not separated`, `cams16 plain` `larger, below 0.010` (`+0.0023`). Holding `Z` at predicted history, swapping only `D` to GT gives: `cams11 full` `not separated`, `cams16 full` `not separated`, `cams11 plain` `smaller, below 0.010` (`−0.0052`), `cams16 plain` `not separated`. Both learned and oracle additive rows match the pre-specified contrary pattern (`oracle + additive`, `D`: `smaller` in all four cells, three below `0.010`). Cell order stated explicitly; conditional effects only. |'
    )

    L += [
        '',
        '### Table S3.4. Regime-transfer and short-tracklet filter bridge on predicted tracklets (six-scene tune means, `appb_regimes_bridge.csv`)',
        '',
        '| Cell | Regime | `A01` `IDF1` / `HF1` | Learned + additive `IDF1` / `HF1` | Learned + tuned gate `IDF1` / `HF1` | Oracle + additive `IDF1` / `HF1` |',
        '|---|---|---|---|---|---|',
    ]
    br_t = br[br['split'] == 'tune'].groupby(['camera_set', 'setting', 'regime', 'row'], as_index=False)[['idf1', 'handoff_f1']].mean()
    for cs in ('cams11', 'cams16'):
        for st in ('full', 'plain'):
            for reg in ('F_frozen', 'Regime_S_transfer', 'Filter_len46', 'Regime_S_plus_Filter46'):
                sub = br_t[(br_t['camera_set'] == cs) & (br_t['setting'] == st) & (br_t['regime'] == reg)].set_index('row')
                if sub.empty:
                    continue
                cols_s = [f'{sub.loc[rn, "idf1"]:.4f} / {sub.loc[rn, "handoff_f1"]:.4f}' for rn in ('a01', 'em_bonus', 'em_gatea', 'oracle_bonus')]
                L.append(f'| {cs} {st} | {reg} | ' + ' | '.join(cols_s) + ' |')
    L.append('')
    return L


def build_supp_s4():
    cc = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_clock_contrasts_m4-clock-v1.csv'))
    cr = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_clock_reach_m4-clock-v1.csv'))
    lc = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_linsens_contrasts_m4-linsens-v1.csv'))
    base_h = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_history_tune_m4-v5-draft.csv'))
    base_k5 = base_h[base_h['k'] == 5]

    L = [
        '## Supplementary S4. Full Synthetic Camera-Clock Perturbation and Lin Sensitivity Analyses (Evidence Tier P)',
        '',
        '> **Evidence level**: Tier P (six MTMMC tune scenes with GT tracklets and frozen values; actual MTMMC clock offsets were unmeasured). `c5/c10/c25` inject zero-mean per-camera constant offsets scaled to `±5/±10/±25 s`; `d10` adds linear drift; `p10` uses persistent unidirectional offsets (`6` random seeds per condition).',
        '',
        '### Table S4.1. Pre-test constant clock offsets (`±0.5 s`, `±1.0 s`, `±2.0 s`): six-scene tune means (`IDF1` diff; positive folds of `6`)',
        '',
        '| Cell | Contrast | Unperturbed | `±0.5 s` (`±12 f`) | `±1.0 s` (`±23 f`, s0) | `±1.0 s` (`±23 f`, s1) | `±2.0 s` (`±46 f`) |',
        '|---|---|---:|---:|---:|---:|---:|',
    ]
    jit_tags = ('jit12', 'jit23', 'jit23s1', 'jit46')
    jits = {t: pd.read_csv(os.path.join(REPORTS_DIR, f'm4_history_loo_m4-v5-draft_{t}.csv')) for t in jit_tags}
    pairs_c1 = [
        ('cams11', 'em_full', 'a01_full', 'Learned + additive − A01 (full)'),
        ('cams11', 'em_full', 'em_gatea_full', 'Additive − tuned gate (full)'),
        ('cams11', 'em_full', 'cho_bonus_full', 'Learned − Cho (1.0 s), both additive (full)'),
        ('cams11', 'em_full', 'lin_all_bonus_full', 'Learned − Lin all, both additive (full)'),
        ('cams11', 'em_full', 'lin_gt_bonus_full', 'Learned − Lin GT-masked, both additive (full)'),
        ('cams11', 'em_plain', 'a01_plain', 'Learned + additive − A01 (plain)'),
        ('cams11', 'em_plain', 'em_gatea_plain', 'Additive − tuned gate (plain)'),
        ('cams11', 'em_plain', 'cho_bonus_plain', 'Learned − Cho (1.0 s), both additive (plain)'),
        ('cams11', 'em_plain', 'lin_all_bonus_plain', 'Learned − Lin all, both additive (plain)'),
        ('cams11', 'em_plain', 'lin_gt_bonus_plain', 'Learned − Lin GT-masked, both additive (plain)'),
        ('cams16', 'em_full', 'a01_full', 'Learned + additive − A01 (full)'),
        ('cams16', 'em_full', 'em_gatea_full', 'Additive − tuned gate (full)'),
        ('cams16', 'em_full', 'cho_bonus_full', 'Learned − Cho (1.0 s), both additive (full)'),
        ('cams16', 'em_full', 'lin_all_bonus_full', 'Learned − Lin all, both additive (full)'),
        ('cams16', 'em_full', 'lin_gt_bonus_full', 'Learned − Lin GT-masked, both additive (full)'),
        ('cams16', 'em_plain', 'a01_plain', 'Learned + additive − A01 (plain)'),
        ('cams16', 'em_plain', 'em_gatea_plain', 'Additive − tuned gate (plain)'),
        ('cams16', 'em_plain', 'cho_bonus_plain', 'Learned − Cho (1.0 s), both additive (plain)'),
        ('cams16', 'em_plain', 'lin_all_bonus_plain', 'Learned − Lin all, both additive (plain)'),
        ('cams16', 'em_plain', 'lin_gt_bonus_plain', 'Learned − Lin GT-masked, both additive (plain)'),
    ]
    for cs, ra, rb, label in pairs_c1:
        def _mean_diff(df):
            sub_a = df[(df['camera_set'] == cs) & (df['row'] == ra)].set_index('eval_scene')['idf1']
            sub_b = df[(df['camera_set'] == cs) & (df['row'] == rb)].set_index('eval_scene')['idf1']
            d = sub_a - sub_b
            return float(d.mean()), int((d > 0).sum())
        m0, p0 = _mean_diff(base_k5)
        vals = [f'{_fmt(m0, signed=True)} ({p0}/6)']
        for t in jit_tags:
            mt, pt = _mean_diff(jits[t])
            vals.append(f'{_fmt(mt, signed=True)} ({pt}/6)')
        L.append(f'| {cs} | {label} | ' + ' | '.join(vals) + ' |')

    L += [
        '',
        '### Table S4.2. Post-hoc clock perturbation extension (`m4-clock-v1`; `6` patterns per condition; base class and `larger` counts)',
        '',
        '| Cell | Contrast | Base class (`diff`) | `c5` (`±5 s`) | `c10` (`±10 s`) | `c25` (`±25 s`) | `d10` (`±10 s + drift`) | `p10` (persistent `±10 s`) |',
        '|---|---|---|---|---|---|---|---|',
    ]
    key_c2_labels = {
        'em_full - a01_full': 'Learned + additive − A01',
        'em_full - cho_bonus_full': 'Learned − Cho (1.0 s), both additive',
        'em_full - chow_bonus_full': 'Learned − Cho (3 s), both additive',
        'em_full - lin_all_bonus_full': 'Learned − Lin all, both additive',
        'em_full - lin_gt_bonus_full': 'Learned − Lin GT-masked, both additive',
        'em_full - em_gatea_full': 'Additive − tuned gate (learned topology)',
        'em_plain - a01_plain': 'Learned + additive − A01',
        'em_plain - cho_bonus_plain': 'Learned − Cho (1.0 s), both additive',
        'em_plain - chow_bonus_plain': 'Learned − Cho (3 s), both additive',
        'em_plain - lin_all_bonus_plain': 'Learned − Lin all, both additive',
        'em_plain - lin_gt_bonus_plain': 'Learned − Lin GT-masked, both additive',
        'em_plain - em_gatea_plain': 'Additive − tuned gate (learned topology)',
    }
    for cs in ('cams16', 'cams11'):
        for pr_name, plabel in key_c2_labels.items():
            st = 'full' if pr_name.endswith('_full') else 'plain'
            sub = cc[(cc['camera_set'] == cs) & (cc['pair'] == pr_name)]
            if sub.empty:
                continue
            base_row = sub[sub['condition'] == 'base'].iloc[0]
            b_cls = _en_class(base_row['class'])
            cond_cells = []
            for cond in ('c5', 'c10', 'c25', 'd10', 'p10'):
                csub = sub[sub['condition'] == cond]
                n_same = int(csub['same_class_as_base'].sum())
                n_lg = int(csub['class'].astype(str).str.startswith('大于').sum())
                c_min, c_max = float(csub['diff_tune'].min()), float(csub['diff_tune'].max())
                cond_cells.append(f'{n_same}/6 same ({n_lg}/6 larger; {_fmt(c_min, 3, signed=True)}..{_fmt(c_max, 3, signed=True)})')
            L.append(f'| {cs} {st} | {plabel} | {b_cls} ({_fmt(base_row["diff_tune"], signed=True)}) | ' + ' | '.join(cond_cells) + ' |')

    L += [
        '',
        '### Table S4.3. Share of GT cross-camera hand-off pairs admitted to the candidate set under clock perturbation (separated by `full` and `plain` protocols; six-scene tune means)',
        '',
        '| Camera set | Protocol | Condition | GT cross-camera hand-off pairs (mean / scene) | Admitted (either order) | Admitted (true direction) |',
        '|---|---|---|---:|---:|---:|',
    ]
    for cs in ('cams11', 'cams16'):
        for st in ('full', 'plain'):
            for cond in ('base', 'c5', 'c10', 'c25', 'd10', 'p10'):
                rsub = cr[(cr['camera_set'] == cs) & (cr['setting'] == st) & (cr['condition'] == cond)]
                gt_m = float(rsub['gt_pairs'].mean())
                ae_m = float(rsub['admitted_either'].mean()) / gt_m
                at_m = float(rsub['admitted_true_direction'].mean()) / gt_m
                L.append(f'| {cs} | {st} | {cond} | {int(round(gt_m)):,d} | {ae_m:.4f} | {at_m:.4f} |')
    # Hard verification against MIXED_BUG_ALL regression (0.772)
    chk_16_full = float(cr[(cr['camera_set'] == 'cams16') & (cr['setting'] == 'full') & (cr['condition'] == 'base')]['admitted_either'].mean()) / float(cr[(cr['camera_set'] == 'cams16') & (cr['setting'] == 'full') & (cr['condition'] == 'base')]['gt_pairs'].mean())
    chk_16_plain = float(cr[(cr['camera_set'] == 'cams16') & (cr['setting'] == 'plain') & (cr['condition'] == 'base')]['admitted_either'].mean()) / float(cr[(cr['camera_set'] == 'cams16') & (cr['setting'] == 'plain') & (cr['condition'] == 'base')]['gt_pairs'].mean())
    assert abs(chk_16_full - 0.9805) < 0.001, chk_16_full
    assert abs(chk_16_plain - 0.5631) < 0.001, chk_16_plain

    sub_lin = lc[(lc['rule'] == 'F') & (lc['contrast'].isin(['2_lin_all', '2_lin_gt']))]
    L += [
        '',
        '### Table S4.4. One-at-a-time sensitivity of [Lin2024SelfSupCLM] open implementation parameters on additive scoring (`m4-linsens-v1`, 16 variants excluding `eps`)',
        '',
        '| Camera set | Protocol | Contrast | Difference at frozen Lin values (`F`) | Variants classed `larger` (of 16) | Range over variants, tune mean difference | Range over variants, dev `s01` difference |',
        '|---|---|---|---|---:|---|---|',
    ]
    for cs in ('cams11', 'cams16'):
        for st in ('full', 'plain'):
            for cname, clbl in (('2_lin_all', 'Learned − Lin all (both additive)'), ('2_lin_gt', 'Learned − Lin GT-masked (both additive)')):
                s_df = sub_lin[(sub_lin['camera_set'] == cs) & (sub_lin['setting'] == st) & (sub_lin['contrast'] == cname)]
                frz = s_df[s_df['param'] == 'frozen'].iloc[0]
                var = s_df[(s_df['param'] != 'frozen') & (s_df['param'] != 'eps')]
                assert len(var) == 16
                n_lg = int(var['class'].astype(str).str.startswith('大于').sum())
                L.append(
                    f'| {cs} | {st} | {clbl} | {_fmt(frz.diff_tune, signed=True)} ({_en_class(frz["class"], bool(frz["below_margin"]))}) | '
                    f'{n_lg}/16 | {_fmt(var["diff_tune"].min(), signed=True)} to {_fmt(var["diff_tune"].max(), signed=True)} | '
                    f'{_fmt(var["diff_s01"].min(), 3, signed=True)} to {_fmt(var["diff_s01"].max(), 3, signed=True)} |'
                )
    L.append('')
    return L


def build_supp_s5():
    rm = pd.read_csv(MANIFEST_CSV)
    L = [
        '## Supplementary S5. Earlier Development-Ledger Test Runs (`m3-oracle-v5/v6/v7` and `A05`; Motivation Only, Not Tier C or P)',
        '',
        '> **Scope and non-blindness disclosure**: Earlier exploratory test runs on `s14/s17/s19` are summarized here strictly for methodological provenance (`Section 4.4`). `A05` used an earlier heuristic inferred topology (not the EM-learned formulation of Sections 3–5) with untuned gate weight `α = 0.6`, so the tune-scene value-selection qualifier does not apply to it. Within the three version series below, `m3-oracle-v6` test runs (`3/3`) carried `dirty` run-ledger flags (uncommitted repository edits during execution), as did four earlier ablation configurations and tune run `m3_tune_a05`. Because `Claim 1b` direction was visible from `A05–A07` (`A06–A07` were intermediate ablation variants not tabulated below), the confirmatory `Claim 1b` verdict in `Section 5` is disclosed as non-blind.',
        '',
        '### Table S5.1. Earlier development-ledger test runs `m3-oracle-v5/v6/v7` and their run-ledger status (only `m3-oracle-v6` flagged `dirty` among these three)',
        '',
        '| Run version | Protocol | Test runs flagged `dirty` | Row | `cams11` IDF1 | `cams11` hand-off F1 | `cams16` IDF1 | `cams16` hand-off F1 |',
        '|---|---|---|---|---:|---:|---:|---:|',
    ]
    desc = {
        'v5': 'plain (inter-camera only)',
        'v6': '+ same-camera re-entry',
        'v7': '+ overlap hand-offs (matches `full`)',
    }
    row_names = {
        'A00': 'Zero association (`A00`)',
        'A01': 'Appearance only (`A01`)',
        'A04': 'Zone-level oracle + untuned gate (`A04`, α = 0.6)',
        'A05': 'Earlier inferred topology + untuned gate (`A05`, α = 0.6)',
    }
    for v in ('v5', 'v6', 'v7'):
        df = pd.read_csv(os.path.join(REPORTS_DIR, f'm3_test_m3-oracle-{v}.csv'))
        p = df[df['scene'] == 'pooled']
        m3_rows = rm[rm['run_id'].astype(str).str.contains(f'_s1.*_m3-oracle-{v}$', regex=True)]
        dirty_cnt = int(m3_rows['notes'].astype(str).str.contains('dirty').sum())
        d_str = f'{dirty_cnt}/{len(m3_rows)} dirty'
        for grp in ('A00', 'A01', 'A04', 'A05'):
            r11 = p[(p['camera_set'] == 'cams11') & (p['group'] == grp)].iloc[0]
            r16 = p[(p['camera_set'] == 'cams16') & (p['group'] == grp)].iloc[0]
            L.append(
                f'| `m3-oracle-{v}` | {desc[v]} | {d_str} | {row_names[grp]} | '
                f'{r11["idf1"]:.4f} | {r11["handoff_f1"]:.4f} | {r16["idf1"]:.4f} | {r16["handoff_f1"]:.4f} |'
            )
    L.append('')
    return L


def build_supp_s6():
    cs = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_compile_scene_m4-compile-v1.csv'))
    ch = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_compile_hist_m4-compile-v1.csv'))
    rm = pd.read_csv(os.path.join(R1_DIR, 'wp1_rematched_idf1_and_multiplicity.csv'))
    s17 = pd.read_csv(os.path.join(R1_DIR, 'wp1_s17_gt_clean_sensitivity.csv'))

    chk = cs[(cs['camera_set'] == 'cams16') & (cs['comparison'] == 'em_full-a01_full') & (cs['metric'] == 'idf1')].iloc[0]
    assert int(round(chk['d_idtp'])) == 67995, chk['d_idtp']

    L = [
        '## Supplementary S6. Post-Hoc Test Compilations, Re-Matched IDF1, Multiplicity Adjustments, and Counterfactuals',
        '',
        '> **Evidence level**: Tier T (`Tables S6.1–S6.2` post-hoc compilations of frozen `m4-v5` outputs) and Tier R (`Tables S6.3–S6.4` post-hoc multiplicity `B = 10,000`, re-matched `IDF1`, and `s17` ground-truth cleaning counterfactual). Re-matched IDF1 (`Section 4.3`) recomputes optimal identity matching in every bootstrap resample (`55` of `72` rows at `30 s` blocks had unreliable BCa intervals and fell back to basic intervals; `3` of `40` claim comparisons differed in label on `cams11`: learned + additive minus Cho `3 s` + additive and minus Lin all + additive under `full`, and minus Cho `1.0 s` + additive under `plain`). Neither these sensitivity runs nor interval-type variants override `Table 4` / `Table 5` (`Tier C`).',
        '',
        '### Table S6.1. Per-scene (`s14, s17, s19`) and pooled fixed-match `IDF1` differences, leave-one-scene-out signs, and net `ΔIDTP` (boxes; `Tier T`)',
        '',
        '| Camera set | Comparison | `s14` diff | `s17` diff | `s19` diff | Pooled diff | Net `ΔIDTP` (boxes) | Leave-one-scene-out same sign (of 3) |',
        '|---|---|---:|---:|---:|---:|---:|---:|',
    ]
    key_c = [
        'em_full-a01_full', 'em_gatea_full-a01_full', 'em_full-em_gatea_full',
        'em_full-oracle_bonus_full', 'em_full-cho_bonus_full', 'em_full-chow_bonus_full',
        'em_plain-a01_plain', 'em_gatea_plain-a01_plain', 'em_plain-em_gatea_plain',
        'em_plain-cho_bonus_plain', 'em_plain-chow_bonus_plain',
    ]
    idf_cs = cs[cs['metric'] == 'idf1']
    for cset in ('cams11', 'cams16'):
        for cmp_n in key_c:
            sub = idf_cs[(idf_cs['camera_set'] == cset) & (idf_cs['comparison'] == cmp_n)]
            if sub.empty:
                continue
            r = sub.iloc[0]
            L.append(
                f'| {cset} | {_fmt_cmp_label(cmp_n)} | {_fmt(r.diff_s14, signed=True)} | {_fmt(r.diff_s17, signed=True)} | '
                f'{_fmt(r.diff_s19, signed=True)} | {_fmt(r.diff_pooled, signed=True)} | {_fmt_int(r.d_idtp, signed=True)} | {int(r.loo_same_sign)}/3 |'
            )
    L += [
        '',
        '*Note:* Net `ΔIDTP` counts person × camera × frame identity true-positive boxes over the three test scenes (neither newly unique tracks nor duration). Per-scene differences that also appear in `Table S7.2` represent the exact same numerical evaluations (`Tier D` pre-specified vs `Tier T` compiled). Descriptive only; confirmatory verdicts appear in `Table 5`.',
        '',
        '### Table S6.2. History-length curves on test scenes (`k = 1, 2, 4, 6` tune scenes; frozen hyperparameters; descriptive only)',
        '',
        '| Camera set | Metric | Comparison | `k = 1`: mean (`jobs +/0/−`) | `k = 2`: mean (`jobs +/0/−`) | `k = 4`: mean (`jobs +/0/−`) | `k = 6`: mean (`jobs +/0/−`) |',
        '|---|---|---|---|---|---|---|',
    ]
    met_lbl = {'idf1': 'IDF1', 'handoff_f1': 'Hand-off F1'}
    for cset in ('cams11', 'cams16'):
        for met in ('idf1', 'handoff_f1'):
            for pr_n in ('em_full - a01_full', 'em_gatea_full - a01_full', 'em_full - em_gatea_full'):
                vals = []
                for k_v in (1, 2, 4, 6):
                    rr = ch[(ch['camera_set'] == cset) & (ch['metric'] == met) & (ch['pair'] == pr_n) & (ch['k'] == k_v)].iloc[0]
                    vals.append(f'{_fmt(rr["mean"], signed=True)} ({rr["jobs"]})')
                L.append(f'| {cset} | {met_lbl[met]} | {_fmt_cmp_label(pr_n)} | ' + ' | '.join(vals) + ' |')

    # Table S6.3 Multiplicity & s17 counterfactual summary (exact dynamic counts)
    rm30_c36 = rm[(rm['block_s'] == 30) & (rm['in_claim36'] == True)]
    n_bh_idf = int((rm30_c36[rm30_c36['metric'] == 'idf1_fixed']['bh_c36_stud2s'] <= 0.05).sum())
    n_ho_idf = int((rm30_c36[rm30_c36['metric'] == 'idf1_fixed']['holm_c36_stud2s'] <= 0.05).sum())
    n_bh_hf1 = int((rm30_c36[rm30_c36['metric'] == 'handoff_f1']['bh_c36_stud2s'] <= 0.05).sum())
    n_ho_hf1 = int((rm30_c36[rm30_c36['metric'] == 'handoff_f1']['holm_c36_stud2s'] <= 0.05).sum())
    max_s17_idf = float(s17['delta_idf1_vs_v3'].abs().max())
    max_s17_hf1 = float(s17['delta_hf1_vs_v3'].abs().max())

    L += [
        '',
        '*Note:* A job denotes one `(test scene, history subset)` combination (`18`, `45`, `45`, and `3` jobs over `6`, `15`, `15`, and `1` subsets for `k = 1, 2, 4, 6`). Each cell averages equally over subsets within scene and then across the three test scenes, explaining slight differences from frame-weighted pooled rows in `Table S6.1` (`+0.0281` vs `+0.0272` for `cams16`). Hyperparameters remained frozen across all `k`.',
        '',
        '### Table S6.3. Post-hoc multiplicity (`B = 10,000`), re-matched `IDF1`, and `s17` ground-truth cleaning counterfactual (`Tier R`)',
        '',
        '| Diagnostic item | Scope | Summary result |',
        '|---|---|---|',
        f'| Holm / Benjamini–Hochberg (`30 s` studentized 2-sided) | `36` confirmatory pairs | Fixed-match `IDF1`: `{n_ho_idf}/36` Holm $\\le 0.05$, `{n_bh_idf}/36` BH-FDR $\\le 0.05$; Hand-off F1: `{n_ho_hf1}/36` Holm $\\le 0.05$, `{n_bh_hf1}/36` BH-FDR $\\le 0.05$. |',
        '| Re-matched `IDF1` (`B = 5,000` per resample) | `72` (`30 s`) / `40` claim comparisons | `55/72` lacked reliable BCa and used basic intervals; `3/40` claim labels shifted on `cams11` (`em_full − lin_all_bonus_full` and `em_full − chow_bonus_full` shifted to `not worse than`; `em_plain − cho_bonus_plain` shifted to `undetermined`). |',
        '| Block `60 s` studentized vs BCa sensitivity | `36` confirmatory pairs (`IDF1`) | `4` rows differed under studentized vs BCa (`cams11 em_full − a01_full`, `cams11 em_gatea_full − a01_full`, `cams11 oracle_bonus_plain − oracle_gatea_plain`, `cams16 em_full − cho_bonus_full`). |',
        f'| `s17` duplicate ground-truth resolution counterfactual | `4` GT variants × `24` test arms | Maximum `|ΔIDF1|` across all 96 `(variant, arm)` evaluations = `{max_s17_idf:.6f}` (max `|ΔHand-off F1| = {max_s17_hf1:.6f}`), producing `0` verdict changes across all confirmatory comparisons. |',
        '',
    ]
    return L


def build_supp_s7():
    a1 = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_test_appendix1_m4-v5.csv'))
    a2 = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_test_appendix2_m4-v5.csv'))
    vt = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_test_verdicts_m4-v5.csv'))
    vs = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_test_verdicts_m4-v5_sensitivity.csv'))

    L = [
        '## Supplementary S7. Pre-Specified Secondary Output Tables (`m4-v5`; Evidence Tier D)',
        '',
        '> **Evidence level**: Tier D (pre-specified in the analysis specification committed before test execution and publicly archived post-run per `Section 4.4`; co-reported, decides no confirmatory claim). Four specification items appear below: (1) all `27` test rows per camera set (`Table S7.1`, abridged); (2) point differences vs `A01` for opponents + additive and `α = 0.6` gate (`Table S7.2`); (3) interval-type × block-length sensitivity (`Table S7.4`, pre-specified rule columns; robust/hand-off sensitivity noted post hoc); (4) boundary proximity flags (four pre-specified borderline rows documented in `Section 5.2`; `0` rows flagged in `Table S7.3`). System-level comparisons (`Table S7.3`, e.g., learned + additive vs Cho/Lin native scoring) vary both topology and score rule simultaneously and are not evidence for `Claim 2`.',
        '',
        '### Table S7.1. Pre-specified item `(1)`, abridged: per-scene (`s14, s17, s19`) and pooled `IDF1`, with pooled hand-off `P / R / F1` (`27` rows × `2` camera sets)',
        '',
        '| Camera set | Row | `s14` IDF1 | `s17` IDF1 | `s19` IDF1 | Pooled IDF1 | Pooled hand-off `P / R / F1` |',
        '|---|---|---:|---:|---:|---:|---|',
    ]
    groups_order = a1[a1['scene'] == 'pooled']['group'].tolist()[:27]
    for cset in ('cams11', 'cams16'):
        for grp in groups_order:
            sub = a1[(a1['camera_set'] == cset) & (a1['group'] == grp)].set_index('scene')
            rp = sub.loc['pooled']
            hp = '—' if float(rp['h_pred']) == 0 else f'{rp["handoff_p"]:.4f}'
            L.append(
                f'| {cset} | `{grp}` | {sub.loc["s14", "idf1"]:.4f} | {sub.loc["s17", "idf1"]:.4f} | '
                f'{sub.loc["s19", "idf1"]:.4f} | **{rp["idf1"]:.4f}** | {hp} / {rp["handoff_r"]:.4f} / {rp["handoff_f1"]:.4f} |'
            )

    L += [
        '',
        '*Note:* `IDP = IDR = IDF1` identically under this front-end evaluator (`Section 5.1`). Per-scene hand-off metrics and GT hand-off counts are archived in CSV; pooled rows match `Table 4`. Zero-association (`a00`) predicts no hand-off links, leaving hand-off precision undefined (`—`).',
        '',
        '### Table S7.2. Pre-specified item `(2)`: fixed-match `IDF1` point differences vs `A01` (no confidence intervals; `Claims 1a/1b` rows repeated for reference)',
        '',
        '| Camera set | Comparison | Pooled diff | `s14` diff | `s17` diff | `s19` diff | Positive scenes |',
        '|---|---|---:|---:|---:|---:|---:|',
    ]
    for r in a2.itertuples():
        L.append(
            f'| {r.camera_set} | {_fmt_cmp_label(r.comparison)} | {_fmt(r.pooled, signed=True)} | '
            f'{_fmt(r.s14, signed=True)} | {_fmt(r.s17, signed=True)} | {_fmt(r.s19, signed=True)} | {int(r.scenes_pos)}/3 |'
        )

    sys_cmps = ['em_plain-cho', 'em_plain-chow', 'em_plain-lin_all', 'em_plain-lin_gt', 'cho_bonus_plain-cho', 'chow_bonus_plain-chow', 'lin_all_bonus_plain-lin_all', 'lin_gt_bonus_plain-lin_gt']
    L += [
        '',
        '### Table S7.3. Plain-protocol system-level comparisons (`learned + additive` vs native `Cho / Lin`) and same-topology scoring contrasts (`opponent + additive` vs `opponent native`)',
        '',
        '| Metric | Camera set | Comparison | Pooled diff | `95%` interval (`30 s` block BCa) | Positive scenes | Label (robust rule) / borderline |',
        '|---|---|---|---:|---|---:|---|',
    ]
    met_s7 = {'idf1_fixed': 'Fixed-match IDF1', 'handoff_f1': 'Hand-off F1'}
    for met in ('idf1_fixed', 'handoff_f1'):
        for cset in ('cams11', 'cams16'):
            for cmp_n in sys_cmps:
                sub = vt[(vt['metric'] == met) & (vt['camera_set'] == cset) & (vt['comparison'] == cmp_n)]
                if sub.empty:
                    continue
                r = sub.iloc[0]
                lbl = _format_robust_with_half(r)
                bflag = ' [borderline]' if bool(r['borderline']) else ''
                L.append(
                    f'| {met_s7[met]} | {cset} | {_fmt_cmp_label(cmp_n)} | {_fmt(r.observed, signed=True)} | '
                    f'[{_fmt(r.lo, signed=True)}, {_fmt(r.hi, signed=True)}] | {int(r.scenes_pos)}/3 | {lbl}{bflag} |'
                )

    diffs = vs[~vs['all_equal']]
    assert len(diffs) == 9, f'Expected 9 sensitivity mismatch rows, got {len(diffs)}'
    L += [
        '',
        '*Note:* All intervals in Table S7.3 follow the robust rule; `0` of `32` rows are within `0.002` of `0` (`borderline`). Neither group decides `Claim 2`.',
        '',
        '### Table S7.4. Pre-specified interval sensitivity (item `(3)`): claim comparisons whose verdict differs across `BCa / basic / percentile / studentized` at `30 s` or `60 s` blocks (`9` of `80` rows)',
        '',
        '| Block (`s`) | Camera set | Comparison | Pre-specified rule | `BCa` | `Basic` | `Percentile` | `Studentized` |',
        '|---:|---|---|---|---|---|---|---|',
    ]
    for r in diffs.itertuples():
        L.append(
            f'| {int(r.block_s)} | {r.camera_set} | {_fmt_cmp_label(r.comparison)} | {_en_verdict(r.rule)} | '
            f'{_en_verdict(r.bca)} | {_en_verdict(r.basic)} | {_en_verdict(r.percentile)} | {_en_verdict(r.studentized)} |'
        )
    L += [
        '',
        '*Note:* Each row uses its claim’s pre-specified verdict rule (`non-inferiority` for `1a`, `2`, `2w`; `robust` otherwise); `30 s` `BCa` entries match the primary verdicts in `Table 5`. Post-hoc sensitivity of secondary robust tags on non-inferiority claims and hand-off F1 (computed outside item `(3)`): `1a` (`cams11 full`) shifts from `higher` to `not distinguishable` under `30 s` studentized and all `60 s` intervals (`60 s` BCa `[−0.0095, +0.0550]`); `em − cho_bonus` (`cams16 full`) holds `higher` only under `30 s` BCa/percentile, and `em_plain − cho_bonus_plain` (`cams16 plain`) shifts only under `60 s` studentized; for hand-off F1 (`Tier D`), `3/72` robust labels change across the `8` combinations.',
        '',
    ]
    return L


def build_supp_s8():
    cb = pd.read_csv(os.path.join(R1_DIR, 'mtmmc_r1_controls_bootstrap.csv'))
    db = pd.read_csv(os.path.join(R1_DIR, 'r1_delta1_2_3_bootstrap.csv'))
    idtp = pd.read_csv(os.path.join(R1_DIR, 'r1_idtp_and_outofwindow_decomposition.csv'))
    lo = pd.read_csv(os.path.join(R1_DIR, 'r1_loso10_summary_ci.csv'))
    ht = pd.read_csv(os.path.join(R1_DIR, 'r1_site_horizon_and_tau_ci.csv'))
    assoc = pd.read_csv(os.path.join(SITE_REPORTS_DIR, 'stage3_association_summary_v1.csv'))
    heu = pd.read_csv(os.path.join(R1_DIR, 'r1_id_free_heuristic.csv'))

    site_code = {'suhexi': 'site-SH', 'jinan_ch': 'site-JN', 'xian': 'site-XA'}

    L = [
        '## Supplementary S8. Post-Hoc Orthogonal Controls (`Delta-1..4`, `LOSO-10`, ID-Free Rule, and 25-Camera Site Records)',
        '',
        '> **Evidence level**: Tier R (`Tables S8.1–S8.4`, post-hoc MTMMC GT-tracklet controls with $B = 10{,}000$ block bootstrap and 10-scene `LOSO-10`) and Tier L (`Tables S8.5–S8.6`, 25-camera construction-site wall-clock alignment slots and full `Regime F / S` association ledger).',
        '',
        '### Table S8.1. Complete post-hoc MTMMC controls (`30 s` block BCa, $B = 10{,}000$, fixed-match `IDF1`)',
        '',
        '| Camera set | Control group | Comparison | Pooled diff (`95%` CI) | `s14 / s17 / s19` (`pos/3`) |',
        '|---|---|---|---:|---|',
    ]
    s81_rows = [
        ('Pure gate (`α = 1.0`)', 'em_puregate_full-a01_full'),
        ('Pure gate (`α = 1.0`)', 'em_full-em_puregate_full'),
        ('Pure gate (`α = 1.0`)', 'em_puregate_plain-a01_plain'),
        ('Pure gate (`α = 1.0`)', 'em_plain-em_puregate_plain'),
        ('Symmetric `V_gate` vs `V_add`', 'em_sym_add_full-em_sym_gate_full'),
        ('Symmetric `V_gate` vs `V_add`', 'em_sym_add_plain-em_sym_gate_plain'),
        ('Budget-matched (`140` cells)', 'ours_b140_full-a01_full'),
        ('Budget-matched (`140` cells)', 'ours_b140_full-cho_b140_bonus_full'),
        ('Budget-matched (`140` cells)', 'ours_b140_full-lin_all_b140_bonus_full'),
        ('Budget-matched (`140` cells)', 'ours_b140_plain-a01_plain'),
        ('Temporal prior ablation (`full`)', 'ours_kde_only_full-a01_full'),
        ('Temporal prior ablation (`full`)', 'ours_bin_only_full-a01_full'),
        ('Temporal prior ablation (`full`)', 'em_full-ours_kde_only_full'),
        ('Multi-threshold Lin (`full`)', 'em_full-lin_all_multi_bonus_full'),
        ('Multi-threshold Lin (`full`)', 'em_full-lin_gt_multi_bonus_full'),
    ]
    for cs in ('cams11', 'cams16'):
        for grp_lbl, cmp_k in s81_rows:
            r = cb[(cb['block_s'] == 30) & (cb['metric'] == 'idf1_fixed') & (cb['camera_set'] == cs) & (cb['comparison'] == cmp_k)].iloc[0]
            L.append(
                f'| {cs} | {grp_lbl} | {_fmt_cmp_label(cmp_k)} | {_fmt(r["observed"], signed=True)} ([{_fmt(r["lo_used"], signed=True)}, {_fmt(r["hi_used"], signed=True)}]) | '
                f'{_fmt(r["diff_s14"], signed=True)} / {_fmt(r["diff_s17"], signed=True)} / {_fmt(r["diff_s19"], signed=True)} ({int(r["scenes_pos"])}/3) |'
            )

    L += [
        '',
        '### Table S8.2. `Delta-1` (joint window sweep), `Delta-2` (`2 × 2` candidate set × score form), and `Delta-3a` (`w_p` weight sweep) (`30 s` BCa, $B = 10{,}000$, `IDF1`)',
        '',
        '| Camera set | Contrast (`Delta-1/2/3a`) | Pooled diff (`95%` CI) | Pos. scenes (`B = 10k`) | Pre-specified Tier R label |',
        '|---|---|---:|---:|---|',
    ]
    d_cmps = [
        'em_full-em_gatea_tunedwin_full', 'em_plain-em_gatea_tunedwin_plain',
        'em_gatea_tunedwin_full-em_gatea_full', 'em_gatea_tunedwin_plain-em_gatea_plain',
        'em_2x2_ME_cand_full', 'em_2x2_ME_form_full', 'em_2x2_inter_full',
        'em_2x2_ME_cand_plain', 'em_2x2_ME_form_plain', 'em_2x2_inter_plain',
        'oracle_2x2_ME_cand_full', 'oracle_2x2_ME_form_full', 'oracle_2x2_ME_cand_plain',
        'em_bonus_wp0_full-em_gatea_wp0_full', 'em_bonus_wp100_full-em_gatea_wp100_full',
    ]
    for cs in ('cams11', 'cams16'):
        for cmp_k in d_cmps:
            r = db[(db['block_s'] == 30) & (db['metric'] == 'idf1_fixed') & (db['camera_set'] == cs) & (db['comparison'] == cmp_k)].iloc[0]
            L.append(
                f'| {cs} | {_fmt_cmp_label(cmp_k)} | {_fmt(r["observed"], signed=True)} ([{_fmt(r["lo_used"], signed=True)}, {_fmt(r["hi_used"], signed=True)}]) | '
                f'{int(r["scenes_pos"])}/3 | {r["verdict_r1m2"]} |'
            )

    L += [
        '',
        '### Table S8.3. `Delta-3b`: Cross-camera vs within-camera `IDTP` gains and out-of-window hand-off recall (`pooled_test` across `s14, s17, s19`)',
        '',
        '| Camera set | Arm (`full` protocol) | `IDTP` cross gain vs `A00` (`boxes`) | Cross-cam `w-min / wh` | Non-window GT pairs | Non-window exact / connected recall | Within-window exact / connected recall |',
        '|---|---|---:|---:|---:|---:|---:|',
    ]
    idtp_p = idtp[idtp['scene'] == 'pooled_test']
    for cs in ('cams11', 'cams16'):
        for arm in ('a01_full', 'em_full', 'em_gatea_full', 'em_gatea_tunedwin_full', 'oracle_bonus_full', 'oracle_gatea_full'):
            r = idtp_p[(idtp_p['camera_set'] == cs) & (idtp_p['arm'] == arm)]
            if r.empty:
                continue
            r = r.iloc[0]
            nw = int(r['n_nonwin'])
            iw = int(r['n_in_win'])
            r_nw_e = float(r['tp_nonwin_exact']) / nw if nw else 0.0
            r_nw_c = float(r['hit_nonwin_conn']) / nw if nw else 0.0
            r_iw_e = float(r['tp_in_win_exact']) / iw if iw else 0.0
            r_iw_c = float(r['hit_in_win_conn']) / iw if iw else 0.0
            L.append(
                f'| {cs} | {ARM_LABEL_PROSE.get(arm, arm)} | {_fmt_int(r["d_idtp_cross"], signed=True)} | {r["d_idtp_cross_wmin_per_wh"]:.2f} | '
                f'{nw:,d} | {r_nw_e:.3f} / {r_nw_c:.3f} | {r_iw_e:.3f} / {r_iw_c:.3f} |'
            )

    L += [
        '',
        '### Table S8.4. `Delta-4`: Complete nested leave-one-scene-out (`LOSO-10`, all 10 MTMMC labelled scenes; `IDF1` and `Hand-off F1`)',
        '',
        '| Camera set | Metric | Comparison (`LOSO-10`) | Pooled diff (`95%` CI) | Scene mean (`95%` CI) | Pos. scenes (`of 10`) | 2-sided sign `p` / Wilcoxon `p` |',
        '|---|---|---|---:|---:|---:|---|',
    ]
    for r in lo.itertuples():
        L.append(
            f'| {r.camera_set} | {met_lbl_s8(r.metric)} | {_fmt_cmp_label(r.comparison)} | '
            f'{_fmt(r.pooled_diff, signed=True)} ([{_fmt(r.pooled_ci95_lo, signed=True)}, {_fmt(r.pooled_ci95_hi, signed=True)}]) | '
            f'{_fmt(r.scene_mean_diff, signed=True)} ([{_fmt(r.scene_mean_ci95_lo, signed=True)}, {_fmt(r.scene_mean_ci95_hi, signed=True)}]) | '
            f'{int(r.scenes_pos)}/10 | {r.p_sign_2sided:.4f} / {r.p_wilcoxon:.4f} |'
        )

    L += [
        '',
        '### Table S8.5. `Section 6.8` / `7.3` label-free deployment diagnostic (`self_edge_share < 0.25` vs `em_full_iso` / `A01` rule on construction sites)',
        '',
        '| Site | Total EM `full` edges | Self-edges (`share`) | Cross-cam links (std / `iso`) | Dilution guard triggered (`>= 0.25`) | Selected rule | Resolved known TP / FP |',
        '|---|---:|---:|---:|---|---|---|',
    ]
    ext_s8 = pd.read_csv(os.path.join(R1_DIR, 'r1_wp4_extended_arms.csv'))
    for r in heu.itertuples():
        e_sel = ext_s8[(ext_s8['site'] == r.site) & (ext_s8['stage'] == 'stage2_cleaned') & (ext_s8['arm'] == r.selected_add_arm)].iloc[0]
        e_a01 = ext_s8[(ext_s8['site'] == r.site) & (ext_s8['stage'] == 'stage2_cleaned') & (ext_s8['arm'] == 'a01_full')].iloc[0]
        L.append(
            f'| `{site_code[r.site]}` | {int(r.n_edges_em_full)} | {int(r.n_self_edges_em_full)} ({r.self_edge_share:.4f}) | '
            f'{int(r.n_cross_cam_links_std)} / {int(r.n_cross_cam_links_iso)} | {bool(r.triggered_self_dilution_guard)} | '
            f'`{r.selected_add_arm}` / `{r.selected_gate_arm}` | {int(e_sel["known_same_tp"])} / {int(e_sel["known_diff_fp"])} (`A01`: {int(e_a01["known_same_tp"])}/{int(e_a01["known_diff_fp"])}) |'
        )

    cg_rows = ht[ht['kind'] == 'clock_slot_gaps']
    L += [
        '',
        '### Table S8.6. Per-camera wall-clock OCR alignment coverage across all 25 active site cameras (`200 ms` grid)',
        '',
        '| Site | Camera | Aligned / Total slots (`%`) | Unaligned slots | Gap runs | Max contiguous gap (`s`) |',
        '|---|---|---:|---:|---:|---:|',
    ]
    for r in cg_rows.itertuples():
        L.append(
            f'| `{site_code[r.site]}` | `{r.camera}` | {int(r.n_slots_ok):,d} / {int(r.n_slots_total):,d} ({r.pct_ok:.2f}%) | '
            f'{int(r.n_slots_unaligned):,d} | {int(r.n_gap_runs)} | {r.max_gap_s:.1f} |'
        )

    L += [
        '',
        '### Table S8.7. Full construction-site association ledger under `Regime F` and `Regime S` (`W` and `CF2`)',
        '',
        '| Site | Regime / Protocol | Arm | Effective score threshold | Predicted clusters | Cross-camera hand-off links | Camera pairs covered (`in emp. graph`) |',
        '|---|---|---|---:|---:|---:|---|',
    ]
    sel_arms = ('a01_full', 'em_bonus_full', 'em_gatea_full', 'em_gate_full', 'a01_plain', 'em_bonus_plain', 'em_gatea_plain', 'cho', 'lin_all', 'a01_win180_full')
    for r in assoc.itertuples():
        if r.regime not in ('F', 'S') or r.arm not in sel_arms:
            continue
        pc_cov = '—' if pd.isna(r.pred_cam_pairs_covered) or str(r.pred_cam_pairs_covered) == '' else f'{int(float(r.pred_cam_pairs_covered))} ({int(float(r.pred_cam_pairs_in_emp))})'
        cl_n = '—' if pd.isna(r.n_pred_clusters) or str(r.n_pred_clusters) == '' else _fmt_int(r.n_pred_clusters)
        sc = site_code.get(r.site, r.site)
        L.append(
            f'| `{sc}` | `{r.regime} / {r.protocol}` | {ARM_LABEL_PROSE.get(r.arm, r.arm)} | {float(r.min_score):.4f} | '
            f'{cl_n} | {int(r.n_pred_handoff_links)} | {pc_cov} |'
        )
    L.append('')
    return L


def met_lbl_s8(m):
    return 'IDF1' if m == 'idf1' else ('Hand-off F1' if m == 'handoff_f1' else m)


def generate_all(write=True):
    t1a_md, _, _ = compute_table1a_markdown()

    app_lines = [
        '# Appendices',
        '',
        'These in-text appendices summarize terminology mappings (`Appendix A`), predicted-front-end diagnostics (`Tier T`), post-hoc robustness test controls (`Tier R`), and external construction-site transfer equations, diagnostics, and unblinded checks (`Appendix B`, `Tier L`). Detailed archival tables appear in `Supplementary Material S1–S8`.',
        '',
    ]
    app_lines += build_in_text_app_a()
    app_lines += build_in_text_app_b()
    app_content = '\n'.join(app_lines)
    app_path = os.path.join(DRAFT_DIR, 'appendices.md')

    supp_lines = [
        '# Supplementary Material (`S1–S8`)',
        '',
        'This Supplementary Material companion provides complete archival tables, sensitivity checks, post-hoc compilations, multiplicity controls, and construction-site records under strict evidence-tier isolation (`Section 4.3`, `Table 3`: `C`, `D`, `P`, `T`, `R`, `L`). None of these supplementary tables overrides the confirmatory verdicts in `Section 5` (`Table 5`).',
        '',
    ]
    supp_lines += build_supp_s1(t1a_md)
    supp_lines += build_supp_s2()
    supp_lines += build_supp_s3()
    supp_lines += build_supp_s4()
    supp_lines += build_supp_s5()
    supp_lines += build_supp_s6()
    supp_lines += build_supp_s7()
    supp_lines += build_supp_s8()
    supp_content = '\n'.join(supp_lines)
    supp_path = os.path.join(THIS_DIR, 'supplementary.md')

    if write:
        with open(app_path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(app_content)
        with open(supp_path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(supp_content)
    return t1a_md, app_content, app_path, supp_content, supp_path


def selftest():
    t1a_md, app_content, app_path, supp_content, supp_path = generate_all(write=True)
    for sec in ('## Appendix A.', '## Appendix B.'):
        assert sec in app_content, f'Missing {sec} in appendices.md'
    for sec in tuple(f'## Supplementary S{i}.' for i in range(1, 9)):
        assert sec in supp_content, f'Missing {sec} in supplementary.md'
    assert '| **Total (method read, non-retracted)** | **54** |' in t1a_md
    for banned in ('PREREG', 'report Section', 'run_manifest.csv', 'deck_hash'):
        assert banned not in app_content, f'Banned token {banned!r} found in appendices.md'
        assert banned not in supp_content, f'Banned token {banned!r} found in supplementary.md'
    for bad_pat in (r'\b0\.772\b', r'\b0\.191\b'):
        assert not re.search(bad_pat, app_content), f'Banned pattern {bad_pat!r} found in appendices.md'
        assert not re.search(bad_pat, supp_content), f'Banned pattern {bad_pat!r} found in supplementary.md'
    combined = app_content + '\n' + supp_content
    assert '[WP4_SLOT:' not in combined, 'Residual [WP4_SLOT:] left in generated appendices/supplementary'
    for expected in ('+0.00998', 'below 0.010', '0.9805', '0.5631', '0/120', '0.933', '+21 / −8', '−7 / −12'):
        assert expected in combined, f'Expected token {expected!r} missing'
    print('=== Verified Table 1a + Appendix A-B + Supplementary S1-S8 ===')
    print(f'wrote {app_path} ({len(app_content.splitlines())} lines)')
    print(f'wrote {supp_path} ({len(supp_content.splitlines())} lines)')
    print('build_appendices --check passed')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    if args.check:
        selftest()
    else:
        _, _, ap_p, _, sp_p = generate_all(write=True)
        print('wrote', ap_p, sp_p)
