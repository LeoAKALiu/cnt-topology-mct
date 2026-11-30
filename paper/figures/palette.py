"""Unified restrained, colorblind-safe scientific palette across manuscript figures (Fig. 1-16).

Separates Method Roles (for algorithms/priors/baselines) from Evaluation/Audit Outcome
Roles (for edge classification, pairwise verdicts, and threshold diagnostics) so no method
shares an error color.

Run self-test:
    python -P D:\\cnt-exp\\paper\\figures\\palette.py --selftest
"""
from __future__ import annotations

import argparse
import re

# --- Method Family ---
ADDITIVE = '#2B5C8F'
ADDITIVE_BG = '#E7EFF7'

GATE = '#B5653B'
GATE_BG = '#F7ECE6'

A01 = '#6E7781'
A01_BG = '#F1F3F5'

ORACLE = '#6A5182'
ORACLE_BG = '#EFEBF4'

CHO = '#488496'
LIN = '#8C7A3E'
CONTRAST = '#1E3A5F'

# --- Evaluation / Audit Outcome Family ---
TRUE_SAME = '#2D7D61'
TRUE_BG = '#DFEFE9'

FALSE_DIFF = '#A63A4B'
FALSE_BG = '#F5E3E6'

UNSURE_WARN = '#C48A2C'
UNVERIFIED = '#5B7C99'

# --- Neutral / Structural Family ---
INK = '#24292F'
MUTED_INK = '#57606A'
NEUTRAL = '#8C959F'
NEUTRAL_LIGHT = '#B8C0C8'
NEUTRAL_CELL = '#EAECEF'
PANEL_BG = '#F6F7F9'
GRID = '#E1E4E8'

BADGE_COLORS = (
    '#2B5C8F',
    '#2D7D61',
    '#B5653B',
    '#6A5182',
    '#488496',
    '#8C7A3E',
    '#5B7C99',
    '#A63A4B',
)

ALL_TOKENS = {
    'ADDITIVE': ADDITIVE,
    'ADDITIVE_BG': ADDITIVE_BG,
    'GATE': GATE,
    'GATE_BG': GATE_BG,
    'A01': A01,
    'A01_BG': A01_BG,
    'ORACLE': ORACLE,
    'ORACLE_BG': ORACLE_BG,
    'CHO': CHO,
    'LIN': LIN,
    'CONTRAST': CONTRAST,
    'TRUE_SAME': TRUE_SAME,
    'TRUE_BG': TRUE_BG,
    'FALSE_DIFF': FALSE_DIFF,
    'FALSE_BG': FALSE_BG,
    'UNSURE_WARN': UNSURE_WARN,
    'UNVERIFIED': UNVERIFIED,
    'INK': INK,
    'MUTED_INK': MUTED_INK,
    'NEUTRAL': NEUTRAL,
    'NEUTRAL_LIGHT': NEUTRAL_LIGHT,
    'NEUTRAL_CELL': NEUTRAL_CELL,
    'PANEL_BG': PANEL_BG,
    'GRID': GRID,
}


def _luminance(hex_col: str) -> float:
    r = int(hex_col[1:3], 16) / 255.0
    g = int(hex_col[3:5], 16) / 255.0
    b = int(hex_col[5:7], 16) / 255.0
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def selftest() -> None:
    hex_re = re.compile(r'^#[0-9A-F]{6}$')
    for k, v in ALL_TOKENS.items():
        assert hex_re.match(v), f'Invalid hex for {k}: {v}'
    for c in BADGE_COLORS:
        assert hex_re.match(c), f'Invalid badge color: {c}'

    fg_methods = [ADDITIVE, GATE, A01, ORACLE, CHO, LIN, CONTRAST]
    assert len(set(fg_methods)) == len(fg_methods), 'Method palette colors must be distinct'
    fg_outcomes = [TRUE_SAME, FALSE_DIFF, UNSURE_WARN, UNVERIFIED]
    assert len(set(fg_outcomes)) == len(fg_outcomes), 'Outcome palette colors must be distinct'
    # Ensure no method shares a primary error/outcome color
    assert set(fg_methods).isdisjoint(set(fg_outcomes)), 'Methods and outcomes must be disjoint'
    # Ensure tinted fill backgrounds remain light enough for dark text readability
    for bg_name in ('ADDITIVE_BG', 'GATE_BG', 'A01_BG', 'ORACLE_BG', 'TRUE_BG', 'FALSE_BG', 'NEUTRAL_CELL', 'PANEL_BG'):
        assert _luminance(ALL_TOKENS[bg_name]) > 0.75, f'Background {bg_name} too dark: {ALL_TOKENS[bg_name]}'
    assert _luminance(INK) < 0.25
    print(f'palette.py --selftest passed: {len(ALL_TOKENS)} tokens verified, method/outcome separation OK')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
    else:
        for k, v in ALL_TOKENS.items():
            print(f'{k:15s} = {v}')
