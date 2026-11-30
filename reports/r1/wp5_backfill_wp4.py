r"""WP4-to-WP5 Backfill Utility: ingests manual administrative metadata JSON (and optional
supplement JSON) and resolves the 4 remaining [WP4_SLOT: <id> — ...] placeholders across the
manuscript, declarations, and Response Letter, then rebuilds Appendices + LaTeX targets.
All 3 empirical audit slots (r1_supplement_pairs, intra_rater_kappa, deid_120crop_audit) are
already resolved from verified_r1_supplement.json (deck_hash = 99925e0a89e3).

Read-only over src/, configs/, scripts/, and F:\.
Usage:
  python -P D:\cnt-exp\reports\r1\wp5_backfill_wp4.py --selftest
  python -P D:\cnt-exp\reports\r1\wp5_backfill_wp4.py --apply --meta-json <path>
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAPER_DIR = os.path.join(REPO_ROOT, 'paper')
DRAFT_DIR = os.path.join(PAPER_DIR, 'draft')
LATEX_DIR = os.path.join(PAPER_DIR, 'latex')

RESOLVED_EMPIRICAL_SLOTS = (
    'r1_supplement_pairs',
    'intra_rater_kappa',
    'deid_120crop_audit',
)

RESOLVED_ADMIN_SLOTS = (
    'code_repo_and_b8ebe1d_deposit',
    'zenodo_doi',
    'mtmmc_journal_permission_date',
    'ethics_irb_and_consent',
)

EXPECTED_SLOTS: tuple[str, ...] = ()

TARGET_FILES = (
    os.path.join(DRAFT_DIR, 's4.md'),
    os.path.join(DRAFT_DIR, 's7.md'),
    os.path.join(DRAFT_DIR, 's8.md'),
    os.path.join(DRAFT_DIR, 'sd.md'),
    os.path.join(PAPER_DIR, 'build_appendices.py'),
    os.path.join(PAPER_DIR, 'Response_Letter.md'),
    os.path.join(LATEX_DIR, 'Response_Letter.tex'),
)


def wilson_ci95(k: int, n: int) -> tuple[float, float, float]:
    """Return (rate, lo95, hi95) using 95% Wilson score interval."""
    if n <= 0:
        return 0.0, 0.0, 0.0
    z = 1.959963984540054
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return p, max(0.0, center - half), min(1.0, center + half)


def cohens_kappa(y1: list[str], y2: list[str]) -> tuple[float, float]:
    """Compute exact agreement share (%) and Cohen's kappa over categorical labels."""
    assert len(y1) == len(y2) and len(y1) > 0
    n = len(y1)
    agree = sum(1 for a, b in zip(y1, y2) if a == b)
    po = agree / n
    labels = sorted(set(y1) | set(y2))
    pe = sum((y1.count(c) / n) * (y2.count(c) / n) for c in labels)
    kappa = 1.0 if abs(1.0 - pe) < 1e-12 else (po - pe) / (1.0 - pe)
    return 100.0 * po, kappa


def replace_slot_in_text(text: str, slot_id: str, replacement: str) -> tuple[str, int]:
    r"""Replace all occurrences of [WP4_SLOT: <slot_id> ...] (or [WP4\_SLOT: ...] in TeX)."""
    tex_sid = slot_id.replace('_', r'(?:\\?_)')
    pat = re.compile(rf'\[WP4\\?_SLOT:\s*{tex_sid}(?:[^\]]*)\]')
    return pat.subn(lambda _: replacement, text)


def scan_slots() -> dict[str, list[str]]:
    found: dict[str, list[str]] = {sid: [] for sid in RESOLVED_EMPIRICAL_SLOTS + RESOLVED_ADMIN_SLOTS + EXPECTED_SLOTS}
    pat = re.compile(r'\[WP4\\?_SLOT:\s*([a-zA-Z0-9_\\]+)')
    for path in TARGET_FILES:
        if not os.path.exists(path):
            continue
        txt = open(path, encoding='utf-8').read()
        for m in pat.finditer(txt):
            sid = m.group(1).replace(r'\_', '_')
            found.setdefault(sid, []).append(os.path.relpath(path, REPO_ROOT).replace('\\', '/'))
    return found


def selftest() -> None:
    found = scan_slots()
    for sid in RESOLVED_EMPIRICAL_SLOTS + RESOLVED_ADMIN_SLOTS:
        assert not found.get(sid), f'Resolved [WP4_SLOT: {sid}] should already be filled, still in: {found[sid]}'
    for sid in EXPECTED_SLOTS:
        assert found.get(sid), f'Missing remaining admin [WP4_SLOT: {sid}] across target manuscript files'

    # Math smoke tests
    p, lo, hi = wilson_ci95(0, 120)
    assert p == 0.0 and 0.0 <= lo <= hi < 0.035, (p, lo, hi)
    pct, kap = cohens_kappa(['same'] * 15 + ['diff'] * 15, ['same'] * 16 + ['diff'] * 14)
    assert abs(pct - 96.6667) < 0.01 and abs(kap - 0.9333) < 0.001, (pct, kap)

    # In-memory substitution dry-run over all targets
    mock_map = {sid: f'MOCK_RESOLVED_{sid}' for sid in EXPECTED_SLOTS}
    total_subs = 0
    for path in TARGET_FILES:
        txt = open(path, encoding='utf-8').read()
        for sid, val in mock_map.items():
            txt, cnt = replace_slot_in_text(txt, sid, val)
            total_subs += cnt
        leftover = re.findall(r'\[WP4(?:\\_)?SLOT:', txt)
        assert not leftover, f'Unresolved slot left after mock substitution in {path}: {leftover}'

    print('=== WP4 Backfill Slot Inventory ===')
    print(f'  Resolved empirical slots (0 left): {list(RESOLVED_EMPIRICAL_SLOTS)}')
    print(f'  Resolved archival slots (0 left): {list(RESOLVED_ADMIN_SLOTS)}')
    for sid in EXPECTED_SLOTS:
        print(f'  - {sid}: {sorted(set(found[sid]))}')
    print(f'selftest passed: {len(EXPECTED_SLOTS)} remaining admin slots verified ({len(RESOLVED_EMPIRICAL_SLOTS)} empirical + {len(RESOLVED_ADMIN_SLOTS)} archival resolved), {total_subs} total mock substitutions cleanly resolved (dry-run)')


def apply_backfill(meta_json_path: str, supp_json_path: str | None = None) -> None:
    meta = json.load(open(meta_json_path, encoding='utf-8'))
    replacements = {sid: meta[sid] for sid in EXPECTED_SLOTS}
    for sid in RESOLVED_ADMIN_SLOTS:
        if sid in meta:
            replacements[sid] = meta[sid]
    if supp_json_path:
        supp = json.load(open(supp_json_path, encoding='utf-8'))
        y1 = supp['intra_rater_retest']['first_pass']
        y2 = supp['intra_rater_retest']['second_pass']
        pct, kap = cohens_kappa(y1, y2)
        k_miss = int(supp['deid_120crop_audit']['precise_face_v3_visible_faces'])
        n_tot = int(supp['deid_120crop_audit'].get('n_crops', 120))
        rate, lo95, hi95 = wilson_ci95(k_miss, n_tot)
        replacements['r1_supplement_pairs'] = supp['r1_supplement_summary_text']
        replacements['intra_rater_kappa'] = f'{pct:.1f}% exact agreement, Cohen\'s kappa = {kap:.3f} across 30 re-sampled pairs'
        replacements['deid_120crop_audit'] = f'{k_miss}/{n_tot} visible faces ({100.0 * rate:.2f}%, Wilson 95% CI [{100.0 * lo95:.2f}%, {100.0 * hi95:.2f}%])'
    for path in TARGET_FILES:
        txt = open(path, encoding='utf-8').read()
        for sid, val in replacements.items():
            txt, _ = replace_slot_in_text(txt, sid, val)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(txt)
    subprocess.run([sys.executable, '-P', os.path.join(PAPER_DIR, 'build_appendices.py'), '--check'], check=True)
    subprocess.run([sys.executable, '-P', os.path.join(PAPER_DIR, 'build_manuscript.py'), '--check'], check=True)
    print('Backfill --apply completed and rebuilt cleanly.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--supplement-json')
    ap.add_argument('--meta-json')
    args = ap.parse_args()
    if args.selftest:
        selftest()
    elif args.apply:
        if not args.meta_json:
            ap.error('--apply requires --meta-json')
        apply_backfill(args.meta_json, args.supplement_json)
    else:
        ap.print_help()
