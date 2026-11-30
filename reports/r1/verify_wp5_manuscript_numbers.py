r"""Automated Numerical, Structural, and Guardrail Verification for WP5 Manuscript Refactoring.

Read-only over src/, configs/, scripts/, reports/, paper/, and F:\.
Never opens or views any image (.jpg/.png) or compiled (.pdf) file.
Usage:
  python -P D:\cnt-exp\reports\r1\verify_wp5_manuscript_numbers.py --selftest
  python -P D:\cnt-exp\reports\r1\verify_wp5_manuscript_numbers.py --selftest --check-latex-logs
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAPER_DIR = os.path.join(REPO_ROOT, 'paper')
DRAFT_DIR = os.path.join(PAPER_DIR, 'draft')
LATEX_DIR = os.path.join(PAPER_DIR, 'latex')
REPORTS_DIR = os.path.join(REPO_ROOT, 'reports')
R1_DIR = os.path.join(REPORTS_DIR, 'r1')
SITE_DIR = os.path.join(REPORTS_DIR, 'construction_videos', 'dataset_v1')

sys.path.insert(0, PAPER_DIR)
import build_manuscript as bm  # noqa: E402


def check_git_freeze() -> None:
    res = subprocess.run(
        ['git', 'diff', '--quiet', '4a3f458', '--', 'src', 'scripts', 'configs'],
        cwd=REPO_ROOT,
    )
    assert res.returncode == 0, f'Frozen core tree (4a3f458 src/scripts/configs) modified! exit={res.returncode}'


def check_front_and_prose() -> tuple[int, str]:
    fm = bm.parse_front_matter(bm.read_draft('front_matter.md'))
    abs_wc = len(fm['abstract'].split())
    assert abs_wc <= 150, f'Abstract words > 150: {abs_wc}'
    assert len(fm['keywords']) == 6, f'Expected 6 keywords, got {len(fm["keywords"])}'
    assert len(fm['highlights']) == 5, f'Expected 5 highlights, got {len(fm["highlights"])}'
    for i, h in enumerate(fm['highlights'], 1):
        assert len(h) <= 85, f'Highlight {i} exceeds 85 chars ({len(h)}): {h}'

    secs = [bm.read_draft(f's{i}.md') for i in range(1, 10)]
    prose_wc = 0
    seen_figs, seen_tables = [], []
    banned = [
        r'\bbeats\b', r'\bwins\b', r'\bloses\b', r'\btrails\b', r'\bdominates\b',
        r'\bindistinguishable\b', r'\bours\b', r'\bPREREG\b', r'report Section',
        r'\bdeck_hash\b', r'\bsuhexi\b', r'\bjinan_ch\b', r'dense overlapping',
        r'without discarding out-of-window', r'reversed 22', r'\b0\.191\b',
    ]
    for idx, raw in enumerate(secs, 1):
        assert '\x60' not in raw, f'Backtick left in s{idx}.md'
        for pat in banned:
            m = re.findall(pat, raw, flags=re.I)
            assert not m, f'Banned token {pat!r} in s{idx}.md: {m}'
        prose_lines = [l for l in raw.splitlines() if not l.lstrip().startswith('|') and not l.startswith('[^bounds]:')]
        prose_wc += len(' '.join(prose_lines).split())
        for m in re.findall(r'Fig\.\s*(\d+)', raw):
            n = int(m)
            if n not in seen_figs:
                seen_figs.append(n)
        for m in re.findall(r'Table\s*(\d+)', raw):
            n = int(m)
            if n not in seen_tables:
                seen_tables.append(n)
    assert 7500 <= prose_wc <= 9800, f's1..s9 prose_wc out of [7500, 9800]: {prose_wc}'
    assert seen_figs == list(range(1, 17)), f'Fig order invalid: {seen_figs}'
    assert seen_tables == list(range(1, 10)), f'Table order invalid: {seen_tables}'
    return prose_wc, '\n\n'.join(secs)


def check_csv_parity(s_all: str) -> None:
    s5 = bm.read_draft('s5.md')
    s6 = bm.read_draft('s6.md')
    s7 = bm.read_draft('s7.md')
    app = bm.read_draft('appendices.md')
    supp = open(os.path.join(PAPER_DIR, 'supplementary.md'), encoding='utf-8').read()

    # Table 4 parity vs m4_test_appendix1_m4-v5.csv
    a1 = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_test_appendix1_m4-v5.csv'))
    p = a1[a1['scene'] == 'pooled'].set_index(['camera_set', 'group'])
    for grp, needle_11, needle_16 in [
        ('em_full', '0.7022', '0.5445'),
        ('em_gatea_full', '0.7069', '0.4946'),
        ('a01_full', '0.6760', '0.5173'),
        ('oracle_bonus_full', '0.7595', '0.5764'),
    ]:
        assert abs(float(p.loc[('cams11', grp), 'idf1']) - float(needle_11)) < 1e-4
        assert abs(float(p.loc[('cams16', grp), 'idf1']) - float(needle_16)) < 1e-4
        assert needle_11 in s5 and needle_16 in s5, f'Missing Table 4 value for {grp}'

    # Table 5 parity vs m4_test_verdicts_m4-v5.csv
    vt = pd.read_csv(os.path.join(REPORTS_DIR, 'm4_test_verdicts_m4-v5.csv'))
    r1b = vt[(vt['metric'] == 'idf1_fixed') & (vt['camera_set'] == 'cams16') & (vt['comparison'] == 'em_gatea_full-a01_full')].iloc[0]
    assert float(r1b['lo']) < float(r1b['hi']) < 0 and int(r1b['scenes_pos']) == 1
    assert 'interval excludes 0, scenes inconsistent' in s5
    assert '0.00198' in s5

    # Table 7 Tier R parity vs bootstrap & LOSO-10
    cb = pd.read_csv(os.path.join(R1_DIR, 'mtmmc_r1_controls_bootstrap.csv'))
    db = pd.read_csv(os.path.join(R1_DIR, 'r1_delta1_2_3_bootstrap.csv'))
    lo = pd.read_csv(os.path.join(R1_DIR, 'r1_loso10_summary_ci.csv'))
    pg16 = cb[(cb['block_s'] == 30) & (cb['metric'] == 'idf1_fixed') & (cb['camera_set'] == 'cams16') & (cb['comparison'] == 'em_full-em_puregate_full')].iloc[0]
    assert f'+{pg16["observed"]:.4f}' in s6
    d1_16 = db[(db['block_s'] == 30) & (db['metric'] == 'idf1_fixed') & (db['camera_set'] == 'cams16') & (db['comparison'] == 'em_full-em_gatea_tunedwin_full')].iloc[0]
    assert f'+{d1_16["observed"]:.4f}' in s6
    l10_16 = lo[(lo['camera_set'] == 'cams16') & (lo['comparison'] == 'em_b140_full-a01_full') & (lo['metric'] == 'idf1')].iloc[0]
    assert f'+{l10_16["pooled_diff"]:.4f}' in s6

    # Table 8 30 rows parity vs stage3_topology_prf_v1.csv (enforcing 0.190, forbidding 0.191)
    st = pd.read_csv(os.path.join(SITE_DIR, 'stage3_topology_prf_v1.csv'))
    st_fs = st[st['regime'].isin(['F', 'S'])]
    assert len(st_fs) == 30
    jn_p = st_fs[(st_fs['site'] == 'jinan_ch') & (st_fs['method'] == 'em_plain')]
    assert all(f'{2 * r.undir_tp / (2 * r.undir_tp + r.undir_fp + r.undir_fn):.3f}' == '0.190' for r in jn_p.itertuples())
    assert '0.190' in s7 and not re.search(r'\b0\.191\b', s7)

    # Table 9 & WP4 post-audit parity vs r1_wp4_resolved_contrasts.csv & r1_wp4_unblind_summary.json
    import json
    mc = pd.read_csv(os.path.join(R1_DIR, 'wp1_stage3_discordant_2x2_mcnemar.csv'))
    pm = mc[(mc['site'] == 'pooled') & (mc['arm_a'] == 'em_bonus_full') & (mc['arm_b'] == 'em_gatea_full')].iloc[0]
    assert int(pm['delta_tp_known']) == 0 and int(pm['delta_fp_known']) == -12
    assert f'{pm["p_mcnemar_fp_known"]:.4f}' in s7

    rc = pd.read_csv(os.path.join(R1_DIR, 'r1_wp4_resolved_contrasts.csv'))
    wp4 = json.load(open(os.path.join(R1_DIR, 'r1_wp4_unblind_summary.json'), encoding='utf-8'))
    kg = rc[(rc['stage'] == 'stage2_cleaned') & (rc['site'] == 'pooled') & (rc['arm_a'] == 'em_bonus_k_gate_full') & (rc['treatment'] == 'known_only')].iloc[0]
    ka = rc[(rc['stage'] == 'stage2_cleaned') & (rc['site'] == 'pooled') & (rc['arm_b'] == 'em_gatea_k_add_full') & (rc['treatment'] == 'known_only')].iloc[0]
    pc1 = rc[(rc['stage'] == 'stage3_postclean') & (rc['site'] == 'pooled') & (rc['arm_a'] == 'em_bonus_full') & (rc['arm_b'] == 'a01_full') & (rc['treatment'] == 'known_only')].iloc[0]
    pc3 = rc[(rc['stage'] == 'stage3_postclean') & (rc['site'] == 'pooled') & (rc['arm_a'] == 'em_bonus_full') & (rc['arm_b'] == 'em_gatea_full') & (rc['treatment'] == 'known_only')].iloc[0]
    assert int(kg['n_unseen']) == 0 and int(kg['delta_tp']) == 1 and int(kg['delta_fp']) == 0
    assert int(ka['n_unseen']) == 0 and int(ka['delta_tp']) == 3 and int(ka['delta_fp']) == -4
    assert int(pc1['n_unseen']) == 0 and int(pc1['delta_tp']) == 21 and int(pc1['delta_fp']) == -8
    assert int(pc3['n_unseen']) == 0 and int(pc3['delta_tp']) == -7 and int(pc3['delta_fp']) == -12
    assert abs(wp4['intra_rater_retest_3way']['kappa'] - 0.9333) < 0.001
    assert wp4['deid_120crop_audit']['pooled']['miss_identifiable'] == 0
    assert wp4['deid_120crop_audit']['pooled']['misplaced_nonface'] == 0

    for tok in ('+17 / −6', '+17 / +6', '0 / −12', '+1 / 0', '+3 / −4', '+21 / −8', '−7 / −12', '0.933', '0/120', '3.10%'):
        assert tok in s7, f'Missing Table 9 / WP4 token {tok!r} in s7.md'
    for tok in ('+1 ([−2.0, +4.0]; SE 4.12)', '+3 ([−2.0, +8.0]; SE 3.48)', '+21 ([+6.0, +37.0]; SE 26.15)', '−7 ([−10.0, −4.0]; SE 3.47)', '0.933', '0/120', '3.10%'):
        assert tok in app, f'Missing Appendix B resolved WP4 token {tok!r} in appendices.md'

    # Appendix A Table A.2 +0.00998 & below 0.010; Supplementary S4.3 separated full/plain
    assert '+0.00998' in app and 'below 0.010' in app
    assert '0.9805' in supp and '0.5631' in supp
    s43_block = supp.split('### Table S4.3.')[1].split('### Table S4.4.')[0]
    assert not re.search(r'\b0\.772\b', s43_block), 'Mixed clock bug 0.772 detected in Table S4.3!'


def check_latex_logs() -> None:
    targets = ('main', 'supplementary', 'main_tracked_changes', 'Response_Letter')
    for tgt in targets:
        log_p = os.path.join(LATEX_DIR, f'{tgt}.log')
        assert os.path.exists(log_p), f'Missing LaTeX log: {log_p}'
        txt = open(log_p, encoding='utf-8', errors='ignore').read()
        fatal = [ln for ln in txt.splitlines() if ln.startswith('!') or 'Emergency stop' in ln or 'Fatal error' in ln]
        assert not fatal, f'LaTeX errors in {tgt}.log: {fatal[:5]}'
        undef_refs = re.findall(r'(?:LaTeX Warning: Reference `([^\']+)\'.*undefined|Warning--I didn\'t find a database entry for "([^"]+)"|Citation `([^\']+)\' on page)', txt)
        assert not undef_refs, f'Undefined refs/cites in {tgt}.log: {undef_refs[:5]}'
        blg_p = os.path.join(LATEX_DIR, f'{tgt}.blg')
        if os.path.exists(blg_p):
            blg = open(blg_p, encoding='utf-8', errors='ignore').read()
            bad_bib = [ln for ln in blg.splitlines() if 'error message' in ln.lower() or "didn't find a database entry" in ln.lower()]
            assert not bad_bib, f'BibTeX errors in {tgt}.blg: {bad_bib[:5]}'
        pdf_p = os.path.join(LATEX_DIR, f'{tgt}.pdf')
        assert os.path.exists(pdf_p) and os.path.getsize(pdf_p) > 20_000, f'Compiled PDF missing/tiny: {pdf_p}'
        overfull = [float(x) for x in re.findall(r'Overfull \\hbox \(([0-9.]+)pt too wide\)', txt)]
        big_over = [x for x in overfull if x > 5.0]
        assert not big_over, f'Overfull hbox > 5.0pt in {tgt}.log: {big_over[:10]}'
        max_pt = max(overfull) if overfull else 0.0
        print(f'  [OK] {tgt}.pdf compiled cleanly ({os.path.getsize(pdf_p):,d} bytes; 0 errors, 0 undef refs, 0 Overfull>5pt, max={max_pt:.2f}pt)')


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--check-latex-logs', action='store_true')
    args = ap.parse_args()

    check_git_freeze()
    prose_wc, s_all = check_front_and_prose()
    check_csv_parity(s_all)
    # Also check 0 resolved empirical/archival/ethics slots across drafts, Response Letter, and TeX targets
    sys.path.insert(0, R1_DIR)
    import wp5_backfill_wp4 as bf  # noqa: E402
    found_slots = bf.scan_slots()
    for sid in bf.RESOLVED_EMPIRICAL_SLOTS + bf.RESOLVED_ADMIN_SLOTS:
        assert not found_slots.get(sid), f'Resolved WP4 slot {sid} still unresolved: {found_slots[sid]}'
    for sid in bf.EXPECTED_SLOTS:
        assert found_slots.get(sid), f'Missing remaining admin WP4 slot {sid}'
    for target_p in bf.TARGET_FILES:
        ttxt = open(target_p, encoding='utf-8').read()
        assert not re.findall(r'\[WP4(?:\\_)?SLOT:', ttxt), f'Residual WP4_SLOT marker in {target_p}'
        assert r'\authortoconfirm{[' not in ttxt, f'Residual authortoconfirm marker in {target_p}'
    sd_txt = bm.read_draft('sd.md')
    s4_txt = bm.read_draft('s4.md')
    assert '10.5281/zenodo.24678082' in sd_txt and '10.5281/zenodo.24678082' in s4_txt, 'Missing Zenodo DOI backfill'
    assert 'LeoAKALiu/cnt-topology-mct' in sd_txt and 'LeoAKALiu/cnt-topology-mct' in s4_txt, 'Missing GitHub release backfill'
    assert '17 December 2024' in sd_txt and 'Section 1(c)' in sd_txt, 'Missing MTMMC Section 1(c) backfill'
    assert 'retrospective, non-interventional observations' in sd_txt, 'Missing finalized ethics statement in sd.md'

    for pat in (r'Round-1', r'Disposition in Revision'):
        for chk_p in [
            *(os.path.join(DRAFT_DIR, f's{i}.md') for i in range(1, 10)),
            os.path.join(DRAFT_DIR, 'sd.md'),
            os.path.join(DRAFT_DIR, 'appendices.md'),
            os.path.join(PAPER_DIR, 'supplementary.md'),
        ]:
            ctxt = open(chk_p, encoding='utf-8').read()
            assert not re.search(pat, ctxt, flags=re.I), f'Internal review wording {pat!r} left in {chk_p}'
    print(f'WP5 numeric & structural verification passed (4a3f458 freeze=0, prose_wc={prose_wc}, 3/3 empirical + 4/4 archival/ethics WP4 slots resolved, 0 remaining, Fig 1-16, Table 1-9, Appendix A-B).')
    if args.check_latex_logs:
        check_latex_logs()
        print('All 4 LaTeX targets (.log/.blg/.pdf) verified cleanly.')


if __name__ == '__main__':
    main()
