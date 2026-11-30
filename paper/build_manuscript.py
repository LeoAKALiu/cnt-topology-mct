"""Assemble the submission-ready Automation in Construction (Elsevier) LaTeX package,
standalone Markdown manuscript, and zero-dependency OpenXML .docx from paper/draft/*.md
and paper/lit/build_bibliography.py.

Run:
  python -P D:\\cnt-exp\\paper\\build_manuscript.py --check
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import unicodedata
import zipfile
import xml.etree.ElementTree as ET

PAPER_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(PAPER_DIR)
DRAFT_DIR = os.path.join(PAPER_DIR, 'draft')
LATEX_DIR = os.path.join(PAPER_DIR, 'latex')
LATEX_FIG_DIR = os.path.join(LATEX_DIR, 'figures')
MAIN_FIGS_DIR = os.path.join(PAPER_DIR, 'figures')
SITE_FIGS_DIR = os.path.join(REPO_DIR, 'reports', 'construction_videos', 'dataset_v1')

sys.path.insert(0, os.path.join(PAPER_DIR, 'lit'))
import build_bibliography as bb  # noqa: E402

MAIN_SECTIONS = [f's{i}.md' for i in range(1, 10)]

# Strict 16-figure mapping (Fig. 10 and Fig. 14 are gitignored locally and copied into paper/latex/figures/)
FIG_MAP: dict[int, tuple[str, str]] = {
    1: (MAIN_FIGS_DIR, 'fig_overview.pdf'),
    2: (MAIN_FIGS_DIR, 'fig_algorithm.pdf'),
    3: (MAIN_FIGS_DIR, 'fig_cameras.pdf'),
    4: (MAIN_FIGS_DIR, 'fig_maintable.pdf'),
    5: (MAIN_FIGS_DIR, 'fig_forest.pdf'),
    6: (MAIN_FIGS_DIR, 'fig_history.pdf'),
    7: (MAIN_FIGS_DIR, 'fig_topology.pdf'),
    8: (MAIN_FIGS_DIR, 'fig_candidates.pdf'),
    9: (MAIN_FIGS_DIR, 'fig_timelines.pdf'),
    10: (MAIN_FIGS_DIR, 'fig_frames_blurhead.pdf'),
    11: (MAIN_FIGS_DIR, 'fig_completeness.pdf'),
    12: (MAIN_FIGS_DIR, 'fig_clock.pdf'),
    13: (MAIN_FIGS_DIR, 'fig_predfront.pdf'),
    14: (MAIN_FIGS_DIR, 'fig_site_workers_blurhead.pdf'),
    15: (MAIN_FIGS_DIR, 'fig_site_topology.pdf'),
    16: (MAIN_FIGS_DIR, 'fig_site_timelines.pdf'),
}

CITE_RE = re.compile(r'\[([A-Z][A-Za-z]+\d{4}[A-Za-z0-9_]*)\]')


def strip_comments(text: str) -> str:
    return re.sub(r'<!--.*?-->', '', text, flags=re.S)


def read_draft(name: str) -> str:
    with open(os.path.join(DRAFT_DIR, name), encoding='utf-8') as f:
        return strip_comments(f.read()).strip() + '\n'


def parse_front_matter(text: str) -> dict:
    title = ''
    abstract = ''
    keywords: list[str] = []
    highlights: list[str] = []
    cur = None
    buf: list[str] = []

    def flush():
        nonlocal title, abstract, keywords, highlights
        body = '\n'.join(buf).strip()
        if cur == 'Title':
            title = ' '.join(body.split())
        elif cur == 'Abstract':
            abstract = ' '.join(body.split())
        elif cur == 'Keywords':
            keywords = [k.strip() for k in body.split(';') if k.strip()]
        elif cur == 'Highlights':
            highlights = [
                re.sub(r'^[-*]\s+', '', ln).strip()
                for ln in body.splitlines()
                if ln.strip().startswith(('-', '*'))
            ]

    for line in text.splitlines():
        m = re.match(r'^##\s+(Title|Abstract|Keywords|Highlights)\s*$', line.strip())
        if m:
            flush()
            cur = m.group(1)
            buf = []
        else:
            buf.append(line)
    flush()
    return {'title': title, 'abstract': abstract, 'keywords': keywords, 'highlights': highlights}


def load_bib_entries() -> dict[str, dict]:
    themes, checks, _ = bb.load()
    ents, _ = bb.merge(themes)
    gone = {k for k, cs in checks.items() if not any(c['exists'] for _, c in cs)}
    return {k: e for k, e in ents.items() if k not in gone}


# ------------------------------------------------------------------ ASCII & LaTeX helpers
CHAR_LATEX = {
    '\u2014': '---',
    '\u2013': '--',
    '\u2212': r'\ensuremath{-}',
    '\u00b1': r'\ensuremath{\pm}',
    '\u00d7': r'\ensuremath{\times}',
    '\u2264': r'\ensuremath{\leq}',
    '\u2265': r'\ensuremath{\geq}',
    '\u2282': r'\ensuremath{\subset}',
    '\u2208': r'\ensuremath{\in}',
    '\u2260': r'\ensuremath{\neq}',
    '\u2192': r'\ensuremath{\to}',
    '\u03b1': r'\ensuremath{\alpha}',
    '\u03b2': r'\ensuremath{\beta}',
    '\u03b4': r'\ensuremath{\delta}',
    '\u0394': r'\ensuremath{\Delta}',
    '\u03bb': r'\ensuremath{\lambda}',
    '\u03b8': r'\ensuremath{\theta}',
    '\u03bc': r'\ensuremath{\mu}',
    '\u03c3': r'\ensuremath{\sigma}',
    '\u03c4': r'\ensuremath{\tau}',
    '\u03ba': r'\ensuremath{\kappa}',
    '\u2018': "`",
    '\u2019': "'",
    '\u201c': "``",
    '\u201d': "''",
    '\u00b2': r'\textsuperscript{2}',
    '\u00a0': ' ',
    '\u2009': ' ',
    '\u200b': '',
    'ã': r'\~{a}',
    'ü': r'\"{u}',
    'ä': r'\"{a}',
    'ö': r'\"{o}',
    'é': r"\'{e}",
    'á': r"\'{a}",
    'ó': r"\'{o}",
    'í': r"\'{i}",
    'ú': r"\'{u}",
    'ñ': r'\~{n}',
    'ç': r'\c{c}',
    'ł': r'{\l}',
    'ø': r'{\o}',
}

CHAR_TEXTTT = {
    '\u2014': '-',
    '\u2013': '-',
    '\u2212': '-',
    '\u00b1': '+/-',
    '\u00d7': 'x',
    '\u2264': '<=',
    '\u2265': '>=',
    '\u2282': ' in ',
    '\u2208': ' in ',
    '\u2260': '!=',
    '\u2192': '->',
    '\u03b1': 'alpha',
    '\u03b2': 'beta',
    '\u03b4': 'delta',
    '\u0394': 'Delta ',
    '\u03bb': 'lambda',
    '\u03b8': 'theta',
    '\u03bc': 'mu',
    '\u03c3': 'sigma',
    '\u03c4': 'tau',
    '\u03ba': 'kappa',
    '\u2018': "'",
    '\u2019': "'",
    '\u201c': '"',
    '\u201d': '"',
    '\u00a0': ' ',
    '\u2009': ' ',
    '\u200b': '',
}


def to_ascii_latex(s: str) -> str:
    out = []
    for ch in s:
        if ord(ch) < 128:
            out.append(ch)
        elif ch in CHAR_LATEX:
            out.append(CHAR_LATEX[ch])
        else:
            decomp = unicodedata.normalize('NFKD', ch)
            ascii_fb = ''.join(c for c in decomp if ord(c) < 128)
            if not ascii_fb:
                raise ValueError(f'Unmapped non-ASCII character U+{ord(ch):04X}: {ch!r}')
            out.append(ascii_fb)
    return ''.join(out)


def escape_tex_plain(s: str, *, for_tt: bool = False) -> str:
    if for_tt:
        s = ''.join(CHAR_TEXTTT.get(ch, ch) for ch in s)
        s = ''.join(
            ch if ord(ch) < 128 else ''.join(c for c in unicodedata.normalize('NFKD', ch) if ord(c) < 128)
            for ch in s
        )
        s = s.replace('\\', r'\textbackslash{}')
        s = s.replace('{', r'\{').replace('}', r'\}')
        for a, b in [('&', r'\&'), ('%', r'\%'), ('$', r'\$'), ('#', r'\#'),
                     ('_', r'\_\allowbreak{}'), ('/', r'/\allowbreak{}'),
                     ('~', r'\~{}'), ('^', r'\^{}')]:
            s = s.replace(a, b)
        return s
    s = s.replace('\\', r'\textbackslash{}')
    for a, b in [('&', r'\&'), ('%', r'\%'), ('$', r'\$'), ('#', r'\#'),
                 ('_', r'\_'), ('~', r'\~{}'), ('^', r'\^{}')]:
        s = s.replace(a, b)
    s = to_ascii_latex(s)
    return re.sub(r'(?<=[A-Za-z0-9])/(?=[A-Za-z0-9])', lambda _: r'/\allowbreak{}', s)


def convert_inline_tex(
    text: str,
    cite_order: list[str],
    *,
    fn_bounds_tex: str = '',
    fn_bounds_used: list[bool] | None = None,
    link_refs: bool = False,
    _tokens: list[str] | None = None,
) -> str:
    """Convert Markdown inline spans ($...$, `...`, **...**, *...*, [Key], [^bounds], [AUTHOR TO CONFIRM]) to pure ASCII LaTeX."""
    is_top = _tokens is None
    tokens: list[str] = [] if _tokens is None else _tokens

    def stash(val: str) -> str:
        idx = len(tokens)
        tokens.append(val)
        return f'\x00TOK{idx}\x00'

    # 1. Display math $$...$$
    def _dmath(m):
        inner = m.group(1).strip()
        return stash(f'\n\\begin{{equation*}}\n{to_ascii_latex(inner)}\n\\end{{equation*}}\n')
    text = re.sub(r'\$\$(.*?)\$\$', _dmath, text, flags=re.S)

    # 2. Inline math $...$
    def _imath(m):
        return stash(f'${to_ascii_latex(m.group(1))}$')
    text = re.sub(r'\$([^$\n]+?)\$', _imath, text)

    # 3. Inline code `...` (render clean HTTP/HTTPS URLs via breakable \url{...})
    def _code(m):
        raw_c = m.group(1).strip()
        if re.fullmatch(r'https?://[A-Za-z0-9._~:/?#\[\]@!()*+,;=-]+', raw_c):
            return stash(r'\url{' + to_ascii_latex(raw_c) + '}')
        return stash(r'\texttt{' + escape_tex_plain(m.group(1), for_tt=True) + '}')
    text = re.sub(r'`([^`\n]+?)`', _code, text)

    # 4. Footnote [^bounds]
    if fn_bounds_used is None:
        fn_bounds_used = [False]
    while '[^bounds]' in text:
        if not fn_bounds_used[0] and fn_bounds_tex:
            fn_bounds_used[0] = True
            rep = stash(rf'\footnote{{\label{{fn:bounds}}{fn_bounds_tex}}}')
        else:
            rep = stash(r'\textsuperscript{\ref{fn:bounds}}')
        text = text.replace('[^bounds]', rep, 1)

    # 5. Groups of adjacent citations: [Key1] [Key2] or [Key1], [Key2]
    cite_grp_re = re.compile(r'\[([A-Z][A-Za-z]+\d{4}[A-Za-z0-9_]*)\](?:\s*,?\s*\[([A-Z][A-Za-z]+\d{4}[A-Za-z0-9_]*)\])*')

    def _cites(m):
        keys = CITE_RE.findall(m.group(0))
        for k in keys:
            if k not in cite_order:
                cite_order.append(k)
        return stash(r'\cite{' + ','.join(keys) + '}')
    text = cite_grp_re.sub(_cites, text)

    # 6. [AUTHOR TO CONFIRM...] and [WP4_SLOT: ...] markers
    def _confirm(m):
        inner = convert_inline_tex(m.group(1), cite_order, link_refs=False, _tokens=tokens)
        return stash(rf'\authortoconfirm{{[{inner}]}}')
    text = re.sub(r'\[((?:AUTHOR TO CONFIRM|WP4_SLOT:)[^\]]*)\]', _confirm, text)

    # 7. Bold **...** and Italic *...* (share outer tokens list!)
    def _bold(m):
        sub = convert_inline_tex(m.group(1), cite_order, link_refs=False, _tokens=tokens)
        return stash(r'\textbf{' + sub + '}')
    text = re.sub(r'\*\*([^*\n]+?)\*\*', _bold, text)

    def _ital(m):
        sub = convert_inline_tex(m.group(1), cite_order, link_refs=False, _tokens=tokens)
        return stash(r'\textit{' + sub + '}')
    text = re.sub(r'(?<!\*)\*([^*\n]+?)\*(?!\*)', _ital, text)

    # 8. Escape plain remainder safely (keep tokens intact until top-level unpack)
    parts = re.split(r'(\x00TOK\d+\x00)', text)
    out = []
    for p in parts:
        if p.startswith('\x00TOK') and p.endswith('\x00'):
            out.append(p)
        else:
            out.append(escape_tex_plain(p))
    res = ''.join(out)
    if is_top:
        for _ in range(5):
            if '\x00TOK' not in res:
                break
            res = re.sub(r'\x00TOK(\d+)\x00', lambda mm: tokens[int(mm.group(1))], res)
    return res


def format_bib_authors(raw: str) -> str:
    raw = raw.strip()
    if raw == 'CONSORT Group':
        return '{CONSORT Group}'
    # Normalize '; ' or ', & ' or ' & ' or ', <NextAuthor>' after Initial.
    chunks = re.split(r'\s*;\s*|\s*,\s*&\s*|\s+&\s+|(?<=\.),\s+(?=[A-Z])', raw)
    cleaned: list[str] = []
    has_others = False
    for ch in chunks:
        ch = ch.strip()
        if not ch:
            continue
        if ch.lower() in ('et al.', 'et al'):
            has_others = True
            continue
        ch = re.sub(r'\s*\([^)]*\)', '', ch).strip()
        if ch == 'CONSORT Group':
            cleaned.append('{CONSORT Group}')
        elif ch:
            cleaned.append(to_ascii_latex(ch))
    if has_others:
        cleaned.append('others')
    return ' and '.join(cleaned)


def escape_bib_text(s: str) -> str:
    for a, b in [('^', r'\^{}'), ('~', r'\~{}'), ('_', r'\_'),
                 ('%', r'\%'), ('&', r'\&'), ('#', r'\#')]:
        s = s.replace(a, b)
    return to_ascii_latex(s)


def build_bibtex(keys: list[str], ents: dict[str, dict]) -> str:
    lines = [
        '% Auto-generated by paper/build_manuscript.py from paper/lit/build_bibliography.py',
        '',
    ]
    for k in keys:
        e = ents[k]
        pt = (e.get('pub_type') or '').lower()
        venue = (e.get('venue') or '').strip()
        # Strip inline '; doi:...' or ', doi ...' suffixes when extracting structured fields
        venue_clean = re.sub(r'[;,]\s*doi\s*[: ]+\S+', '', venue, flags=re.I).strip(' ,;')
        pages_val = ''
        vol_val = ''
        num_val = ''
        m_pp = re.search(r'(?:,\s*|\s+)pp\.\s*([A-Za-z0-9]+\s*[-\u2013]+\s*[A-Za-z0-9]+)', venue_clean)
        if m_pp:
            pages_val = re.sub(r'[-\u2013\s]+', '--', m_pp.group(1).strip())
            venue_clean = (venue_clean[:m_pp.start()] + venue_clean[m_pp.end():]).strip(' ,;')

        title = escape_bib_text((e.get('title') or '').strip())
        # Preserve capitals in title for acronyms/proper nouns
        title = re.sub(r'\b([A-Z]{2,}[A-Za-z0-9.-]*)\b', r'{\1}', title)
        author = format_bib_authors(e.get('authors') or '')
        year = re.sub(r'[^0-9]', '', str(e.get('year') or ''))[:4] or '2026'
        doi = (e.get('doi') or '').strip()
        arxiv = (e.get('arxiv') or '').strip()
        url_used = (e.get('url_used') or '').strip()

        if any(w in pt for w in ('journal', 'magazine', 'reporting guideline')):
            entry_type = 'article'
            # Parse patterns like "Journal Name 34(8):5099-5111" or "Journal Name 90(1), 106-129" or "Journal Name 139, 104312"
            m_art = re.match(
                r'^(.*?)\s+(?:vol\.\s*)?(\d+)\s*(?:\((\d+)\))?\s*(?::|,\s*|\s+)\s*([A-Za-z0-9]+(?:\s*[-\u2013]+\s*[A-Za-z0-9]+)?)(?:\s*\(([^)]+)\))?$',
                venue_clean,
                flags=re.I,
            )
            if m_art:
                j_name = m_art.group(1).strip(' ,;')
                vol_val = m_art.group(2)
                num_val = m_art.group(3) or ''
                pg_raw = m_art.group(4).strip()
                if not pages_val and pg_raw:
                    pages_val = re.sub(r'[-\u2013\s]+', '--', pg_raw)
                venue_field = ('journal', escape_bib_text(j_name))
            else:
                m_vol = re.match(r'^(.*?)\s+(\d+)(?:\s*\((\d+)\))?(?:\s*\(([^)]+)\))?$', venue_clean)
                if m_vol:
                    venue_field = ('journal', escape_bib_text(m_vol.group(1).strip(' ,;')))
                    vol_val = m_vol.group(2)
                    num_val = m_vol.group(3) or ''
                else:
                    venue_field = ('journal', escape_bib_text(venue_clean))
        elif any(w in pt for w in ('conference', 'workshop', 'challenge overview', 'proceedings preface')):
            entry_type = 'inproceedings'
            venue_field = ('booktitle', escape_bib_text(venue_clean))
        else:
            entry_type = 'misc'
            venue_field = ('howpublished', escape_bib_text(venue_clean)) if venue_clean else None

        fields = [
            f'  author = {{{author}}}',
            f'  title = {{{title}}}',
            f'  year = {{{year}}}',
        ]
        if venue_field:
            fields.append(f'  {venue_field[0]} = {{{venue_field[1]}}}')
        if vol_val:
            fields.append(f'  volume = {{{vol_val}}}')
        if num_val:
            fields.append(f'  number = {{{num_val}}}')
        if pages_val:
            fields.append(f'  pages = {{{pages_val}}}')
        notes = []
        if doi:
            m_doi = re.match(r'^(10\.\d{4,9}/[^\s,;()]+)', doi)
            if m_doi:
                clean_doi = m_doi.group(1).rstrip('.')
                fields.append(f'  doi = {{{to_ascii_latex(clean_doi)}}}')
                rest_doi = doi[m_doi.end():].strip(' ;,')
                if rest_doi:
                    notes.append(f'DOI note: {rest_doi}')
            else:
                notes.append(f'DOI raw: {doi}')
        if arxiv and entry_type == 'misc':
            fields.append(f'  eprint = {{{to_ascii_latex(arxiv)}}}')
            fields.append('  archivePrefix = {arXiv}')
        if arxiv and entry_type != 'misc':
            notes.append(f'arXiv:{arxiv}')
        if k in bb.RETRACTED:
            notes.append('Retracted article')
        if not doi and not arxiv and url_used.startswith('http'):
            first_url = url_used.split()[0].rstrip(';,)')
            fields.append(f'  url = {{{to_ascii_latex(first_url)}}}')
        if notes:
            fields.append(f'  note = {{{escape_bib_text("; ".join(notes))}}}')
        lines.append(f'@{entry_type}{{{k},')
        lines.append(',\n'.join(fields))
        lines.append('}')
        lines.append('')
    return '\n'.join(lines)


def parse_md_table(block_lines: list[str]) -> tuple[list[str], list[str], list[list[str]]]:
    rows = []
    aligns: list[str] = []
    for idx, ln in enumerate(block_lines):
        cells = [c.strip() for c in ln.strip().strip('|').split('|')]
        if idx == 1 and all(re.match(r'^:?-+:?$', c.replace(' ', '')) for c in cells):
            aligns = ['r' if c.endswith(':') and not c.startswith(':') else ('c' if c.startswith(':') and c.endswith(':') else 'l') for c in cells]
            continue
        rows.append(cells)
    headers = rows[0] if rows else []
    body = rows[1:] if len(rows) > 1 else []
    if not aligns:
        aligns = ['l'] * len(headers)
    return headers, aligns, body


def _visible_md_len(cell: str) -> int:
    s = re.sub(r'`([^`]*)`', r'\1', cell)
    s = s.replace('**', '').replace('*', '').replace('$', '')
    return len(s.strip())


def render_tex_table(
    headers: list[str],
    aligns: list[str],
    body: list[list[str]],
    caption_tex: str,
    label: str | None,
    cite_order: list[str],
    *,
    panel_heading: str | None = None,
    standalone_env: bool = True,
    starred_cap: bool = False,
    max_rows_per_chunk: int = 30,
) -> str:
    ncols = len(headers)
    is_wide = ncols >= 4
    vis_lens = [
        max([_visible_md_len(headers[c])] + [_visible_md_len(r[c]) if c < len(r) else 0 for r in body])
        for c in range(ncols)
    ]
    align_col = {'l': 'L', 'c': 'C', 'r': 'R'}
    if ncols == 2:
        colspec = r'L{0.28\linewidth}L{0.65\linewidth}'
    elif ncols == 3:
        colspec = r'L{0.20\linewidth}L{0.28\linewidth}L{0.44\linewidth}'
    elif max(vis_lens, default=0) > 55:
        long_cols = {c for c in range(ncols) if vis_lens[c] > 32}
        short_est = sum(
            min(0.16, 0.0085 * max(vis_lens[c], 4) + 0.025)
            for c in range(ncols) if c not in long_cols
        )
        avail = max(0.32, 0.94 - short_est)
        weights = {c: max(20.0, min(float(vis_lens[c]), 140.0)) ** 0.72 for c in long_cols}
        w_sum = sum(weights.values()) or 1.0
        colspec = ''.join(
            f'{align_col.get(aligns[c], "L")}{{{avail * weights[c] / w_sum:.3f}\\linewidth}}'
            if c in long_cols else aligns[c]
            for c in range(ncols)
        )
    else:
        colspec = ''.join(aligns)

    def _cell(c: str) -> str:
        return convert_inline_tex(c, cite_order)

    chunks = [body[j:j + max_rows_per_chunk] for j in range(0, len(body), max_rows_per_chunk)] if (standalone_env and len(body) > max_rows_per_chunk) else [body]
    envs_out: list[str] = []
    hdr_row = ' & '.join(_cell(h) for h in headers) + r' \\'
    env_name = 'table*' if is_wide else 'table'
    pos_spec = '[tbp]' if is_wide else '[htbp]'

    for c_idx, chunk in enumerate(chunks):
        tab_lines = [
            rf'\begin{{tabular}}{{{colspec}}}',
            r'\toprule',
            hdr_row,
            r'\midrule',
        ]
        for r in chunk:
            padded = r + [''] * (ncols - len(r))
            tab_lines.append(' & '.join(_cell(c) for c in padded[:ncols]) + r' \\')
        tab_lines += [r'\bottomrule', r'\end{tabular}']
        tab_code = '\n'.join([
            r'\begin{adjustbox}{max width=\linewidth, max totalheight=0.82\textheight}',
            '\n'.join(tab_lines),
            r'\end{adjustbox}',
        ])
        if not standalone_env:
            hdr = f'\\textbf{{{panel_heading}}}\\par\\smallskip\n' if panel_heading else ''
            envs_out.append(hdr + tab_code)
            continue
        if c_idx == 0:
            cap_line = rf'\caption*{{{caption_tex}}}' if starred_cap else rf'\caption{{{caption_tex}}}'
            if label:
                cap_line += f'\n\\label{{{label}}}'
        else:
            cont_cap = f'(Continued) {caption_tex}' if caption_tex else '(Continued)'
            cap_line = rf'\caption*{{{cont_cap}}}'
        envs_out.append('\n'.join([
            rf'\begin{{{env_name}}}{pos_spec}',
            r'\centering',
            r'\footnotesize',
            r'\setlength{\tabcolsep}{4pt}' if ncols >= 6 else '',
            cap_line,
            tab_code,
            rf'\end{{{env_name}}}',
        ]).replace('\n\n', '\n'))
    return '\n\n'.join(envs_out)


def strip_caption_prefix(raw: str) -> tuple[str | None, str]:
    raw = raw.strip()
    if raw.startswith('**') and '.**' in raw:
        m = re.match(r'^\*\*([^*]+?)\.\*\*\s*(.*)$', raw, flags=re.S)
        if m:
            return m.group(1).strip(), m.group(2).strip()
    if raw.startswith('*') and raw.endswith('*') and not raw.startswith('**'):
        inner = raw[1:-1].strip()
    else:
        inner = raw
    m = re.match(r'^((?:Fig\.|Table)\s+(?:[A-B]\.\d+|S\d+\.\d+|\d+(?:,\s*panel\s*\([ab]\))?))\.?\s+(.*)$', inner, flags=re.S)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return None, inner


def convert_markdown_blocks(
    md_text: str,
    cite_order: list[str],
    *,
    is_appendix: bool = False,
    is_supplementary: bool = False,
    fn_bounds_tex: str = '',
    fn_bounds_used: list[bool] | None = None,
) -> str:
    """Convert section, appendix, or supplementary Markdown to LaTeX."""
    lines = md_text.splitlines()
    # Extract [^bounds]: footnote if present (legacy safeguard)
    clean_lines: list[str] = []
    for ln in lines:
        if ln.startswith('[^bounds]:'):
            raw_fn = ln[len('[^bounds]:'):].strip()
            fn_bounds_tex = convert_inline_tex(raw_fn, cite_order)
        else:
            clean_lines.append(ln)

    out: list[str] = []
    i = 0
    n = len(clean_lines)
    pending_table_cap: tuple[str, str] | None = None  # (id_str, cap_text)
    pending_table1_panels: list[tuple[str, list[str]]] = []
    last_table_id: str | None = None

    SINGLE_COL_FIGS = {3}

    def _emit_figure(fig_num: int, cap_tex: str) -> str:
        _, fname = FIG_MAP[fig_num]
        is_single = fig_num in SINGLE_COL_FIGS
        env = 'figure' if is_single else 'figure*'
        width = r'\columnwidth' if is_single else r'\textwidth'
        gfx = rf'\includegraphics[width={width}]{{{fname}}}'
        return '\n'.join([
            rf'\begin{{{env}}}[tbp]',
            r'\centering',
            gfx,
            rf'\caption{{{cap_tex}}}',
            rf'\label{{fig:fig{fig_num}}}',
            rf'\end{{{env}}}',
        ])

    while i < n:
        start_i = i
        ln = clean_lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue

        # Top-level H1 title (e.g. '# Appendices' in appendices.md)
        if re.match(r'^#\s+', s):
            i += 1
            continue

        # Headings
        if s.startswith('## '):
            title = s[3:].strip()
            if is_supplementary:
                m_sup = re.match(r'^Supplementary\s+(S\d+)\.\s*(.*)$', title)
                if m_sup:
                    sid, rest = m_sup.group(1), m_sup.group(2)
                    out.append(r'\FloatBarrier')
                    out.append(rf'\section{{{convert_inline_tex(rest, cite_order)}}}')
                    out.append(rf'\label{{supp:{sid}}}')
                else:
                    out.append(r'\FloatBarrier')
                    out.append(rf'\section*{{{convert_inline_tex(title, cite_order)}}}')
            elif is_appendix:
                m_app = re.match(r'^Appendix\s+([A-B])\.\s*(.*)$', title)
                if m_app:
                    ltr, rest = m_app.group(1), m_app.group(2)
                    out.append(r'\FloatBarrier')
                    out.append(rf'\section{{{convert_inline_tex(rest, cite_order)}}}')
                    out.append(rf'\label{{app:{ltr}}}')
                else:
                    out.append(r'\FloatBarrier')
                    out.append(rf'\section{{{convert_inline_tex(title, cite_order)}}}')
            else:
                m_sec = re.match(r'^(\d+)\s+(.*)$', title)
                if m_sec:
                    sec_n, rest = m_sec.group(1), m_sec.group(2)
                    out.append(rf'\section{{{convert_inline_tex(rest, cite_order)}}}')
                    out.append(rf'\label{{sec:{sec_n}}}')
                else:
                    out.append(rf'\section*{{{convert_inline_tex(title, cite_order)}}}')
            i += 1
            continue

        if s.startswith('### '):
            title = s[4:].strip()
            if is_appendix or is_supplementary:
                m_tab = re.match(r'^(Table\s+(?:[A-B]\.\d+|S\d+\.\d+))\.\s*(.*)$', title)
                if m_tab:
                    pending_table_cap = (m_tab.group(1), m_tab.group(2))
                    i += 1
                    continue
            m_sub = re.match(r'^((?:\d+|[A-B])\.\d+)\s+(.*)$', title)
            if m_sub:
                sub_n, rest = m_sub.group(1), m_sub.group(2)
                out.append(rf'\subsection{{{convert_inline_tex(rest, cite_order)}}}')
                out.append(rf'\label{{sec:{sub_n}}}')
            else:
                out.append(rf'\subsection*{{{convert_inline_tex(title, cite_order)}}}')
            i += 1
            continue

        # Blockquote > ...
        if s.startswith('> '):
            q_lines = []
            while i < n and clean_lines[i].strip().startswith('> '):
                q_lines.append(clean_lines[i].strip()[2:])
                i += 1
            q_tex = convert_inline_tex(' '.join(q_lines), cite_order)
            out.append(rf'\begin{{quote}}\small {q_tex}\end{{quote}}')
            continue

        # Display math $$...$$ block
        if s.startswith('$$'):
            math_buf = [ln]
            if not (s.endswith('$$') and len(s) > 2):
                i += 1
                while i < n and '$$' not in clean_lines[i]:
                    math_buf.append(clean_lines[i])
                    i += 1
                if i < n:
                    math_buf.append(clean_lines[i])
            i += 1
            out.append(convert_inline_tex('\n'.join(math_buf), cite_order))
            continue

        # Markdown table block
        if s.startswith('|'):
            tbl_lines = []
            while i < n and clean_lines[i].strip().startswith('|'):
                tbl_lines.append(clean_lines[i])
                i += 1
            headers, aligns, body = parse_md_table(tbl_lines)
            if pending_table1_panels:
                p_head, cap_txt = pending_table1_panels.pop(0)
                if '(a)' in p_head:
                    cap_tex = r'\textbf{Panel (a):} ' + convert_inline_tex(cap_txt, cite_order)
                    out.append(render_tex_table(headers, aligns, body, cap_tex, 'tab:table1', cite_order))
                else:
                    cap_tex = r'\textbf{Table 1, panel (b).} ' + convert_inline_tex(cap_txt, cite_order)
                    out.append(render_tex_table(headers, aligns, body, cap_tex, 'tab:table1b', cite_order, starred_cap=True))
                continue

            if pending_table_cap:
                tid, cap_raw = pending_table_cap
                pending_table_cap = None
                is_star = tid.endswith('_panel_b')
                base_tid = tid[:-len('_panel_b')] if is_star else tid
                m_tnum = re.match(r'^Table\s+(\d+)$', base_tid)
                m_anum = re.match(r'^Table\s+([A-B]\.\d+)$', base_tid)
                m_snum = re.match(r'^Table\s+(S\d+\.\d+)$', base_tid)
                if is_star and m_tnum:
                    lbl = f'tab:table{m_tnum.group(1)}b'
                    cap_tex = rf'\textbf{{{base_tid}, panel (b).}} ' + convert_inline_tex(cap_raw, cite_order)
                elif m_tnum:
                    last_table_id = base_tid
                    lbl = f'tab:table{m_tnum.group(1)}'
                    cap_tex = convert_inline_tex(cap_raw, cite_order)
                elif m_anum:
                    lbl = f'tab:app{m_anum.group(1).replace(".", "")}'
                    cap_tex = convert_inline_tex(cap_raw, cite_order)
                elif m_snum:
                    lbl = f'tab:supp{m_snum.group(1).replace(".", "")}'
                    cap_tex = convert_inline_tex(cap_raw, cite_order)
                else:
                    lbl = None
                    cap_tex = convert_inline_tex(cap_raw, cite_order)
                rendered_tbl = render_tex_table(headers, aligns, body, cap_tex, lbl, cite_order, starred_cap=is_star)
                if is_supplementary:
                    rendered_tbl = rendered_tbl.replace(r'\begin{table*}[tbp]', r'\begin{table}[htbp]').replace(r'\end{table*}', r'\end{table}')
                out.append(rendered_tbl)
            else:
                out.append(render_tex_table(headers, aligns, body, '', None, cite_order))
            continue

        # Bullet / numbered list
        if re.match(r'^([-*]|\d+\.)\s+', s):
            is_enum = bool(re.match(r'^\d+\.\s+', s))
            env = 'enumerate' if is_enum else 'itemize'
            items = []
            while i < n and re.match(r'^([-*]|\d+\.)\s+', clean_lines[i].strip()):
                it = re.sub(r'^([-*]|\d+\.)\s+', '', clean_lines[i].strip())
                items.append(r'\item ' + convert_inline_tex(it, cite_order, fn_bounds_tex=fn_bounds_tex, fn_bounds_used=fn_bounds_used))
                i += 1
            out.append(f'\\begin{{{env}}}\n' + '\n'.join(items) + f'\n\\end{{{env}}}')
            continue

        # Paragraph (could be Figure caption or Table caption!)
        para_lines = []
        while i < n and clean_lines[i].strip() and not clean_lines[i].strip().startswith(('#', '|', '>', '$$')) and not re.match(r'^([-*]|\d+\.)\s+', clean_lines[i].strip()):
            para_lines.append(clean_lines[i].strip())
            i += 1
        if not para_lines:
            para_lines.append(clean_lines[i].strip())
            i += 1
        para = ' '.join(para_lines)

        # Figure caption paragraph *Fig. N. ...*
        if re.match(r'^\*Fig\.\s*\d+\.', para):
            tag, cap_body = strip_caption_prefix(para)
            m_f = re.match(r'^Fig\.\s*(\d+)', tag or '')
            if m_f:
                fnum = int(m_f.group(1))
                out.append(_emit_figure(fnum, convert_inline_tex(cap_body, cite_order)))
                continue

        # Table caption paragraph
        if re.match(r'^(\*|\*\*)Table\s+\d+', para):
            tag, cap_body = strip_caption_prefix(para)
            if tag and 'panel' in tag:
                pending_table1_panels.append((tag, cap_body))
            elif tag:
                pending_table_cap = (tag, cap_body)
            continue

        # Sub-panel header in multi-panel tables: (a) ... / (b) ...
        if re.match(r'^\([ab]\)\s+', para):
            if pending_table_cap:
                tid, prev_cap = pending_table_cap
                pending_table_cap = (tid, prev_cap + ' ' + para)
            else:
                pending_table_cap = (f'{last_table_id or "Table 6"}_panel_b', para)
            continue

        out.append(convert_inline_tex(para, cite_order, fn_bounds_tex=fn_bounds_tex, fn_bounds_used=fn_bounds_used))

    return '\n\n'.join(out)


def render_inline_md_numbered(text: str, cite_num: dict[str, int], *, strip_authors: bool = False) -> str:
    """Replace [Key] citations with sequential numeric brackets [1], [1-3], [1,3] in Markdown/DOCX."""
    if strip_authors:
        text = strip_comments(text)
    grp_re = re.compile(r'\[([A-Z][A-Za-z]+\d{4}[A-Za-z0-9_]*)\](?:\s*,?\s*\[([A-Z][A-Za-z]+\d{4}[A-Za-z0-9_]*)\])*')

    def _fmt_nums(nums: list[int]) -> str:
        nums = sorted(set(nums))
        ranges: list[str] = []
        s = e = nums[0]
        for x in nums[1:]:
            if x == e + 1:
                e = x
            else:
                ranges.append(f'{s}–{e}' if e >= s + 2 else (f'{s},{e}' if e == s + 1 else str(s)))
                s = e = x
        ranges.append(f'{s}–{e}' if e >= s + 2 else (f'{s},{e}' if e == s + 1 else str(s)))
        return '[' + ','.join(ranges) + ']'

    def _sub(m):
        keys = CITE_RE.findall(m.group(0))
        return _fmt_nums([cite_num[k] for k in keys])

    text = grp_re.sub(_sub, text)
    text = text.replace('[^bounds]: ', '**Note (Search bounds).** ')
    text = text.replace('[^bounds]', ' *(see Search bounds note)*')
    return text


def format_plain_reference(idx: int, k: str, e: dict) -> str:
    a = e.get('authors', '')
    y = e.get('year', '')
    t = e.get('title', '')
    v = e.get('venue', '')
    doi = f' https://doi.org/{e["doi"]}.' if e.get('doi') else ''
    arx = f' arXiv:{e["arxiv"]}.' if e.get('arxiv') and not e.get('doi') else ''
    ret = ' [RETRACTED]' if k in bb.RETRACTED else ''
    return f'[{idx}] {a} ({y}). {t}. {v}.{doi}{arx}{ret}'


# ------------------------------------------------------------------ Zero-dependency OpenXML .docx builder
W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
XML_NS = 'http://www.w3.org/XML/1998/namespace'

UNICODE_MATH_PRETTY = {
    r'\alpha': 'α', r'\beta': 'β', r'\lambda': 'λ', r'\theta': 'θ',
    r'\delta': 'δ', r'\Delta': 'Δ', r'\mu': 'μ', r'\sigma': 'σ', r'\tau': 'τ',
    r'\leq': '≤', r'\geq': '≥', r'\neq': '≠', r'\subset': '⊂', r'\in': '∈',
    r'\times': '×', r'\pm': '±', r'\to': '→', r'\mathcal{C}': 'C', r'\mathcal{T}': 'T',
    r'\mathrm{IDP}': 'IDP', r'\mathrm{IDR}': 'IDR', r'\mathrm{IDF1}': 'IDF1',
    r'\mathrm{A01}': 'A01', r'\mathrm{add}': 'add', r'\mathrm{gate}': 'gate',
    r'\mathrm{s}': 's', r'\mathrm{med}': 'med', r'\mathrm{same}': 'same', r'\mathrm{iter}': 'iter',
    r'\mathrm{in}': 'in', r'\mathrm{out}': 'out', r'\mathbf{x}': 'x',
    r'\lVert': '||', r'\rVert': '||', r'\top': '^T', r'\,': ' ', r'\ ': ' ',
}


def pretty_math_for_docx(text: str) -> str:
    """Clean simple LaTeX inline expressions to readable Unicode for Word prose."""
    def _clean(m):
        s = m.group(1)
        for k, v in UNICODE_MATH_PRETTY.items():
            s = s.replace(k, v)
        s = re.sub(r'\\text(?:rm)?\{([^}]*)\}', r'\1', s)
        s = s.replace('{', '').replace('}', '').replace('\\', '')
        return ' '.join(s.split())
    text = re.sub(r'\$\$(.*?)\$\$', lambda m: '\n' + _clean(m) + '\n', text, flags=re.S)
    text = re.sub(r'\$([^$\n]+?)\$', _clean, text)
    return text


def build_docx(out_path: str, sections_md: list[str], fm: dict, refs: list[str]) -> None:
    """Create valid submission OpenXML .docx using standard-library zipfile + ElementTree."""
    ET.register_namespace('w', W_NS)
    ET.register_namespace('r', R_NS)

    def w(tag: str) -> str:
        return f'{{{W_NS}}}{tag}'

    doc = ET.Element(w('document'))
    body = ET.SubElement(doc, w('body'))

    def add_p(
        runs_spec: list[tuple[str, dict]],
        *,
        style: str | None = None,
        align: str | None = None,
        space_after: int = 120,
        space_before: int = 0,
        line_spacing: int = 360,
    ):
        p = ET.SubElement(body, w('p'))
        pPr = ET.SubElement(p, w('pPr'))
        if style:
            ET.SubElement(pPr, w('pStyle'), {w('val'): style})
        if align:
            ET.SubElement(pPr, w('jc'), {w('val'): align})
        ET.SubElement(pPr, w('spacing'), {
            w('before'): str(space_before),
            w('after'): str(space_after),
            w('line'): str(line_spacing),
            w('lineRule'): 'auto',
        })
        for txt, props in runs_spec:
            r = ET.SubElement(p, w('r'))
            rPr = ET.SubElement(r, w('rPr'))
            font = props.get('font', 'Times New Roman')
            ET.SubElement(rPr, w('rFonts'), {w('ascii'): font, w('hAnsi'): font, w('cs'): font})
            if props.get('bold'):
                ET.SubElement(rPr, w('b'))
            if props.get('italic'):
                ET.SubElement(rPr, w('i'))
            if props.get('size'):
                ET.SubElement(rPr, w('sz'), {w('val'): str(props['size'])})
                ET.SubElement(rPr, w('szCs'), {w('val'): str(props['size'])})
            if props.get('color'):
                ET.SubElement(rPr, w('color'), {w('val'): props['color']})
            t = ET.SubElement(r, w('t'))
            if txt.startswith(' ') or txt.endswith(' ') or '  ' in txt:
                t.set(f'{{{XML_NS}}}space', 'preserve')
            t.text = txt

    def parse_runs(text: str, *, base_size: int = 24, base_italic: bool = False) -> list[tuple[str, dict]]:
        text = pretty_math_for_docx(text)
        res: list[tuple[str, dict]] = []
        pattern = re.compile(r'(\*\*[^*\n]+?\*\*|\*[^*\n]+?\*|`[^`\n]+?`|\[(?:AUTHOR TO CONFIRM|WP4_SLOT:)[^\]]*\])')
        pos = 0
        for m in pattern.finditer(text):
            if m.start() > pos:
                res.append((text[pos:m.start()], {'size': base_size, 'italic': base_italic}))
            tok = m.group(0)
            if tok.startswith('**') and tok.endswith('**'):
                res.append((tok[2:-2], {'size': base_size, 'bold': True, 'italic': base_italic}))
            elif tok.startswith('*') and tok.endswith('*'):
                res.append((tok[1:-1], {'size': base_size, 'italic': True}))
            elif tok.startswith('`') and tok.endswith('`'):
                res.append((tok[1:-1], {'size': max(18, base_size - 2), 'font': 'Consolas'}))
            else:
                res.append((tok, {'size': base_size, 'bold': True, 'color': '9A0000'}))
            pos = m.end()
        if pos < len(text):
            res.append((text[pos:], {'size': base_size, 'italic': base_italic}))
        return res or [('', {'size': base_size})]

    def add_table(headers: list[str], rows: list[list[str]]):
        tbl = ET.SubElement(body, w('tbl'))
        tblPr = ET.SubElement(tbl, w('tblPr'))
        ET.SubElement(tblPr, w('tblW'), {w('w'): '5000', w('type'): 'pct'})
        borders = ET.SubElement(tblPr, w('tblBorders'))
        for bname in ('top', 'bottom', 'insideH'):
            ET.SubElement(borders, w(bname), {w('val'): 'single', w('sz'): '4', w('space'): '0', w('color'): '888888'})
        for bname in ('left', 'right', 'insideV'):
            ET.SubElement(borders, w(bname), {w('val'): 'none'})
        all_rows = [(True, headers)] + [(False, r) for r in rows]
        ncols = len(headers)
        for is_hdr, rdata in all_rows:
            tr = ET.SubElement(tbl, w('tr'))
            if is_hdr:
                trPr = ET.SubElement(tr, w('trPr'))
                ET.SubElement(trPr, w('tblHeader'))
            padded = rdata + [''] * (ncols - len(rdata))
            for cell_txt in padded[:ncols]:
                tc = ET.SubElement(tr, w('tc'))
                tcPr = ET.SubElement(tc, w('tcPr'))
                if is_hdr:
                    ET.SubElement(tcPr, w('shd'), {w('val'): 'clear', w('color'): 'auto', w('fill'): 'EFEFEF'})
                p = ET.SubElement(tc, w('p'))
                pPr = ET.SubElement(p, w('pPr'))
                ET.SubElement(pPr, w('spacing'), {w('before'): '40', w('after'): '40', w('line'): '240', w('lineRule'): 'auto'})
                for seg_t, seg_p in parse_runs(cell_txt, base_size=18):
                    r = ET.SubElement(p, w('r'))
                    rPr = ET.SubElement(r, w('rPr'))
                    ET.SubElement(rPr, w('rFonts'), {w('ascii'): seg_p.get('font', 'Times New Roman'), w('hAnsi'): seg_p.get('font', 'Times New Roman')})
                    if is_hdr or seg_p.get('bold'):
                        ET.SubElement(rPr, w('b'))
                    if seg_p.get('italic'):
                        ET.SubElement(rPr, w('i'))
                    ET.SubElement(rPr, w('sz'), {w('val'): '18'})
                    ET.SubElement(rPr, w('szCs'), {w('val'): '18'})
                    t = ET.SubElement(r, w('t'))
                    t.text = seg_t

    # Title block
    add_p([(fm['title'], {'size': 32, 'bold': True})], align='center', space_after=160, line_spacing=280)
    add_p([('Bo Liu (a,b), Wei Wei (b,d), Yujie Lu (b,c,*)  |  liubo@sdjzu.edu.cn; weilucky@ust.hk; lu6@tongji.edu.cn (*corresponding author)', {'size': 22, 'bold': True})], align='center', space_after=80, line_spacing=260)
    add_p([("(a) School of Management Engineering, Shandong Jianzhu University, Jinan 250101, China;  (b) College of Civil Engineering, Tongji University, Shanghai 200092, China;  (c) Shanghai Research Institute for Intelligent Autonomous Systems, Tongji University, Shanghai 201210, China;  (d) School of Human Settlements and Civil Engineering, Xi'an Jiaotong University, Xi'an 710049, China", {'size': 19, 'italic': True})], align='center', space_after=180, line_spacing=260)
    add_p([('Abstract', {'size': 26, 'bold': True})], style='Heading1', space_before=120, space_after=80)
    add_p(parse_runs(fm['abstract']), space_after=120)
    add_p([('Keywords: ', {'size': 22, 'bold': True}), ('; '.join(fm['keywords']), {'size': 22})], space_after=160)
    add_p([('Highlights', {'size': 26, 'bold': True})], style='Heading1', space_before=80, space_after=80)
    for hl in fm['highlights']:
        add_p([('• ' + hl, {'size': 22})], space_after=60, line_spacing=280)

    # Sections + Declarations + Appendices
    for sec_md in sections_md:
        lines = sec_md.splitlines()
        i = 0
        n = len(lines)
        while i < n:
            s = lines[i].strip()
            if not s or s.startswith('[^bounds]:') or re.match(r'^#\s+', s):
                i += 1
                continue
            if s.startswith('## '):
                add_p([(s[3:].strip(), {'size': 28, 'bold': True})], style='Heading1', space_before=240, space_after=100)
                i += 1
            elif s.startswith('### '):
                add_p([(s[4:].strip(), {'size': 24, 'bold': True})], style='Heading2', space_before=180, space_after=80)
                i += 1
            elif s.startswith('>'):
                qbuf = []
                while i < n and lines[i].strip().startswith('>'):
                    qbuf.append(lines[i].strip().lstrip('>').strip())
                    i += 1
                add_p(parse_runs(' '.join(qbuf), base_size=21, base_italic=True), space_after=100)
            elif s.startswith('|'):
                tlines = []
                while i < n and lines[i].strip().startswith('|'):
                    tlines.append(lines[i])
                    i += 1
                h, _, b = parse_md_table(tlines)
                add_table(h, b)
                add_p([('', {'size': 12})], space_after=60)
            elif s.startswith('$$'):
                mbuf = [s.strip('$')]
                if not (s.endswith('$$') and len(s) > 2):
                    i += 1
                    while i < n and '$$' not in lines[i]:
                        mbuf.append(lines[i].strip())
                        i += 1
                    if i < n:
                        mbuf.append(lines[i].strip().strip('$'))
                i += 1
                add_p(parse_runs('$$' + ' '.join(mbuf) + '$$'), align='center', space_after=120)
            elif re.match(r'^([-*]|\d+\.)\s+', s):
                while i < n and re.match(r'^([-*]|\d+\.)\s+', lines[i].strip()):
                    it = lines[i].strip()
                    add_p(parse_runs(it), space_after=80)
                    i += 1
            else:
                pbuf = []
                while i < n and lines[i].strip() and not lines[i].strip().startswith(('#', '|', '>', '$$', '[^bounds]:')) and not re.match(r'^([-*]|\d+\.)\s+', lines[i].strip()):
                    pbuf.append(lines[i].strip())
                    i += 1
                if not pbuf:
                    pbuf.append(lines[i].strip())
                    i += 1
                ptxt = ' '.join(pbuf)
                m_fig = re.match(r'^\*(Fig\.\s*(\d+)\..*)\*$', ptxt)
                if m_fig:
                    fnum = int(m_fig.group(2))
                    _, fname = FIG_MAP[fnum]
                    add_p([(f'[Figure {fnum}: see paper/latex/figures/{fname}]', {'size': 20, 'bold': True, 'color': '1F4E79'})], align='center', space_before=100, space_after=40)
                    add_p(parse_runs(m_fig.group(1), base_size=21, base_italic=True), space_after=140, line_spacing=280)
                else:
                    add_p(parse_runs(ptxt), space_after=120)

    # References
    add_p([('References', {'size': 28, 'bold': True})], style='Heading1', space_before=240, space_after=100)
    for ref_line in refs:
        add_p([(ref_line, {'size': 20})], space_after=60, line_spacing=260)

    # Page setup section properties (A4, 1 inch margins)
    sectPr = ET.SubElement(body, w('sectPr'))
    ET.SubElement(sectPr, w('pgSz'), {w('w'): '11906', w('h'): '16838'})
    ET.SubElement(sectPr, w('pgMar'), {
        w('top'): '1440', w('right'): '1440', w('bottom'): '1440', w('left'): '1440',
        w('header'): '708', w('footer'): '708', w('gutter'): '0',
    })

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '</Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    )
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:styles xmlns:w="{W_NS}">'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:outlineLvl w:val="0"/></w:pPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:pPr><w:outlineLvl w:val="1"/></w:pPr></w:style>'
        '</w:styles>'
    )
    doc_bytes = ET.tostring(doc, encoding='utf-8', xml_declaration=True)
    with zipfile.ZipFile(out_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('[Content_Types].xml', content_types)
        zf.writestr('_rels/.rels', rels)
        zf.writestr('word/_rels/document.xml.rels', doc_rels)
        zf.writestr('word/styles.xml', styles_xml)
        zf.writestr('word/document.xml', doc_bytes)


# ------------------------------------------------------------------ Structural Verification
def _check_brace_and_env(name: str, src: str) -> None:
    bad = [(i + 1, ch) for i, ch in enumerate(src) if ord(ch) >= 128]
    assert not bad, f'Non-ASCII char in {name}: {bad[:5]}'
    depth = 0
    for line_no, ln in enumerate(src.splitlines(), 1):
        stripped = re.sub(r'^\s*%.*$', '', ln) if name.endswith('.bib') else re.sub(r'(?<!\\)%.*$', '', ln)
        j = 0
        while j < len(stripped):
            if stripped[j] == '\\' and j + 1 < len(stripped) and stripped[j + 1] in '{}':
                j += 2
                continue
            if stripped[j] == '{':
                depth += 1
            elif stripped[j] == '}':
                depth -= 1
                assert depth >= 0, f'Negative brace depth at {name}:{line_no}'
            j += 1
    assert depth == 0, f'Unbalanced braces in {name}: final depth={depth}'
    if not name.endswith('.bib'):
        envs = re.findall(r'\\(begin|end)\{([^}]+)\}', src)
        stack: list[str] = []
        for kind, ename in envs:
            if kind == 'begin':
                stack.append(ename)
            else:
                assert stack and stack[-1] == ename, f'Mismatched \\end{{{ename}}} in {name} (stack={stack})'
                stack.pop()
        assert not stack, f'Unclosed LaTeX environments in {name}: {stack}'
        align_depth = 0
        in_body = False
        for line_no, ln in enumerate(src.splitlines(), 1):
            code = re.sub(r'(?<!\\)%.*$', '', ln)
            if r'\begin{document}' in code:
                in_body = True
            if not in_body:
                continue
            align_depth += len(re.findall(r'\\begin\{(?:tabular|cases|align\*?|array)\}', code))
            if align_depth == 0:
                assert not re.search(r'(?<!\\)&', code), f'Unescaped & outside tabular/cases at {name}:{line_no}: {ln}'
            assert not re.search(r'(?<!\\)%', code), f'Unescaped % in {name}:{line_no}: {ln}'
            align_depth = max(0, align_depth - len(re.findall(r'\\end\{(?:tabular|cases|align\*?|array)\}', code)))


def verify_tex_and_outputs(
    fm: dict,
    tex_src: str,
    supp_tex_src: str,
    tracked_tex_src: str,
    bib_src: str,
    docx_path: str,
    draft_prose_wc: int,
    seen_figs: list[int],
    seen_tables: list[int],
    copied_pdfs: list[str],
) -> None:
    # 1. Abstract / Highlights / Keywords / Word count / Order
    abs_wc = len(fm['abstract'].split())
    assert abs_wc <= 150, f'Abstract exceeds 150 words: {abs_wc}'
    assert 3 <= len(fm['highlights']) <= 5, f'Highlights count invalid: {len(fm["highlights"])}'
    for idx, hl in enumerate(fm['highlights'], 1):
        assert len(hl) <= 85, f'Highlight {idx} exceeds 85 chars ({len(hl)}): {hl}'
    assert 1 <= len(fm['keywords']) <= 6, f'Keywords count invalid: {len(fm["keywords"])}'
    assert 7500 <= draft_prose_wc <= 9800, f'Main prose wc out of [7500, 9800]: {draft_prose_wc}'
    assert seen_figs == list(range(1, 17)), f'Figures out of sequence: {seen_figs}'
    assert seen_tables == list(range(1, 10)), f'Tables out of sequence: {seen_tables}'

    # 2. Banned wording check across s1..s9
    banned = [
        r'\bbeats\b', r'\bwins\b', r'\bloses\b', r'\btrails\b', r'\bdominates\b',
        r'\bindistinguishable\b', r'favours gating', r'passes non-inferiority',
        r'pre-registered', r'Counts to be filled', r'\bPREREG\b', r'report Section',
        r'\bdeck_hash\b', r'\bours\b', r'dense overlapping', r'without discarding out-of-window',
        r'reversed 22', r'suhexi', r'jinan_ch',
    ]
    for fn in MAIN_SECTIONS:
        raw = read_draft(fn)
        assert '\x60' not in raw, f'Backtick leaked in {fn}'
        for pat in banned:
            m = re.findall(pat, raw, flags=re.I)
            assert not m, f'Banned pattern {pat} in {fn}: {m}'

    # 3-5. Pure ASCII, balanced braces/envs, escaped &/% across all 3 .tex targets + references.bib
    for name, src in (
        ('main.tex', tex_src),
        ('supplementary.tex', supp_tex_src),
        ('main_tracked_changes.tex', tracked_tex_src),
        ('references.bib', bib_src),
    ):
        _check_brace_and_env(name, src)

    # 6. Resolved \label / \ref and \cite / references.bib keys + appendix A..B sequence
    bib_keys = set(re.findall(r'^@\w+\{([^,]+),', bib_src, flags=re.M))
    for name, src in (('main.tex', tex_src), ('supplementary.tex', supp_tex_src), ('main_tracked_changes.tex', tracked_tex_src)):
        labels = set(re.findall(r'\\label\{([^}]+)\}', src))
        refs = set(re.findall(r'\\ref\{([^}]+)\}', src))
        missing_refs = sorted(refs - labels)
        assert not missing_refs, f'Unresolved LaTeX \\ref in {name}: {missing_refs}'
        cited_tex = set()
        for cgrp in re.findall(r'\\cite\{([^}]+)\}', src):
            for k in cgrp.split(','):
                cited_tex.add(k.strip())
        assert cited_tex <= bib_keys, f'Missing BibTeX keys in {name}: {sorted(cited_tex - bib_keys)}'
        assert r'\caption{}' not in src, f'Empty LaTeX \\caption{{}} detected in {name}'
        assert not re.search(r'suhexi|jinan_ch', src, flags=re.I), f'Raw site folder/name leaked into {name}'

    app_lbls = re.findall(r'\\label\{app:([A-B])\}', tex_src)
    assert app_lbls == ['A', 'B'], f'Appendix order broken: {app_lbls}'
    assert 50 <= len(bib_keys) <= 95, f'Cited bibliography count out of [50, 95]: {len(bib_keys)}'
    for sc in ('site-SH', 'site-JN', 'site-XA'):
        assert sc in tex_src, f'Missing anonymized site code {sc} in main.tex'

    # 7. All 16 PDF figures exist and are non-empty (no opening/rendering!)
    assert len(copied_pdfs) == 16, f'Expected 16 PDFs, got {len(copied_pdfs)}'
    for p in copied_pdfs:
        assert os.path.exists(p) and os.path.getsize(p) > 0, f'Missing/empty figure PDF: {p}'

    # 8. OpenXML .docx structural XML validation
    assert os.path.exists(docx_path) and os.path.getsize(docx_path) > 0
    with zipfile.ZipFile(docx_path, 'r') as zf:
        names = zf.namelist()
        assert 'word/document.xml' in names and '[Content_Types].xml' in names
        for zname in names:
            if zname.endswith(('.xml', '.rels')):
                ET.fromstring(zf.read(zname))


def build_tracked_changes_tex(main_tex: str) -> str:
    """Create a Round-1 highlighted LaTeX companion with zero brace/env drift."""
    banner = (
        r'\par\medskip\noindent\fbox{\parbox{\dimexpr\columnwidth-2\fboxsep-2\fboxrule\relax}{\small\textcolor{blue!65!black}{'
        r'\textbf{Round-1 Major Revision Tracked Changes Summary:} Blue highlights mark new Round-1 empirical subsections '
        r'(\textbf{Sections 6.7--6.8}, \textbf{Section 7}, \textbf{Appendix A}, \textbf{Appendix B}), new Evidence-Tier '
        r'isolation (\textbf{Table 3}), new \textbf{Tables 7--9}, re-indexed \textbf{Figs. 13--16}, and Ethics/Data Availability '
        r'revisions; archival tables moved to companion \textit{Supplementary Material S1--S8}.}}}\par\medskip'
    )
    tracked = main_tex.replace(
        r'\hypersetup{pdfauthor={Bo Liu, Wei Wei, Yujie Lu}}',
        r'\hypersetup{pdfauthor={Bo Liu, Wei Wei, Yujie Lu}}' + '\n' + r'\newcommand{\rOneNote}[1]{\textcolor{blue!65!black}{\textbf{[#1]}}}',
    )
    tracked = tracked.replace(r'\end{frontmatter}', banner + '\n' + r'\end{frontmatter}', 1)
    # Highlight major Round-1 sections cleanly via color switches outside inner groups
    for heading in (
        r'\subsection{Predicted tracklet front-end diagnostics',
        r'\section{Exploratory three-site construction-site study}',
        r'\section{Terminology Crosswalk, Predicted-Front-End Diagnostics, and Post-Hoc Robustness Controls}',
        r'\section*{Ethics statement}',
    ):
        if heading in tracked:
            tracked = tracked.replace(heading, r'\color{blue!65!black}' + '\n' + heading, 1)
    tracked = tracked.replace(r'\section{Discussion}', r'\color{black}' + '\n' + r'\section{Discussion}', 1)
    tracked = tracked.replace(r'\bibliographystyle{elsarticle-num}', r'\color{black}' + '\n' + r'\bibliographystyle{elsarticle-num}', 1)
    tracked = tracked.replace(r'\end{document}', r'\color{black}' + '\n' + r'\end{document}', 1)
    return tracked


def main(check: bool = False) -> None:
    os.makedirs(LATEX_DIR, exist_ok=True)
    os.makedirs(LATEX_FIG_DIR, exist_ok=True)

    # Remove stale obsolete docx if present
    obsolete_docx = os.path.join(PAPER_DIR, 'manuscript_draft_20261121.docx')
    if os.path.exists(obsolete_docx):
        os.remove(obsolete_docx)

    fm_raw = read_draft('front_matter.md')
    fm = parse_front_matter(fm_raw)
    ents = load_bib_entries()

    secs_raw = [read_draft(fn) for fn in MAIN_SECTIONS]
    sd_raw = read_draft('sd.md')
    app_raw = read_draft('appendices.md')

    # Word count and Figure/Table first-mention tracking on s1..s9
    prose_wc = 0
    seen_figs: list[int] = []
    seen_tables: list[int] = []
    for raw in secs_raw:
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

    # Build LaTeX body while recording exact first-appearance citation order
    cite_order: list[str] = []
    fn_bounds_used = [False]
    tex_secs = [
        convert_markdown_blocks(raw, cite_order, is_appendix=False, fn_bounds_used=fn_bounds_used)
        for raw in secs_raw
    ]
    tex_decl = convert_markdown_blocks(sd_raw, cite_order, is_appendix=False)
    tex_apps = convert_markdown_blocks(app_raw, cite_order, is_appendix=True)

    with open(os.path.join(PAPER_DIR, 'supplementary.md'), encoding='utf-8') as f:
        supp_raw = strip_comments(f.read()).strip() + '\n'
    tex_supp_body = convert_markdown_blocks(supp_raw, cite_order, is_supplementary=True)

    # Copy all 16 PDF figures (Fig. 10 and Fig. 14 stay gitignored via .gitignore)
    copied_pdfs: list[str] = []
    for fig_num, (src_dir, fname) in sorted(FIG_MAP.items()):
        src_p = os.path.join(src_dir, fname)
        dst_p = os.path.join(LATEX_FIG_DIR, fname)
        assert os.path.exists(src_p) and os.path.getsize(src_p) > 0, f'Missing source figure: {src_p}'
        shutil.copy2(src_p, dst_p)
        copied_pdfs.append(dst_p)

    # Assemble references.bib
    bib_src = build_bibtex(cite_order, ents)
    bib_path = os.path.join(LATEX_DIR, 'references.bib')
    with open(bib_path, 'w', encoding='ascii', newline='\n') as f:
        f.write(bib_src)

    # Highlights files (.tex and .txt)
    hl_txt = '\n'.join(f'- {h}' for h in fm['highlights']) + '\n'
    with open(os.path.join(LATEX_DIR, 'highlights.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(hl_txt)

    hl_tex_items = '\n'.join(rf'  \item {to_ascii_latex(escape_tex_plain(h))}' for h in fm['highlights'])
    hl_tex = (
        '% Highlights for Automation in Construction (Elsevier): 3-5 bullets, <=85 chars each\n'
        '\\begin{highlights}\n'
        f'{hl_tex_items}\n'
        '\\end{highlights}\n'
    )
    with open(os.path.join(LATEX_DIR, 'highlights.tex'), 'w', encoding='ascii', newline='\n') as f:
        f.write(hl_tex)

    # Assemble main.tex (Elsevier Automation in Construction Model 5p double-column)
    kw_tex = ' \\sep '.join(escape_tex_plain(k) for k in fm['keywords'])
    abs_tex = convert_inline_tex(fm['abstract'], cite_order)
    title_tex = escape_tex_plain(fm['title'])

    # Convert Declarations to unnumbered sections right before References (AiC style)
    tex_decl_clean = re.sub(r'^\\section\*\{Declarations\}\s*', '', tex_decl).strip()
    tex_decl_clean = tex_decl_clean.replace(r'\subsection*{', r'\section*{')

    main_tex = '\n'.join([
        r'\documentclass[final,5p,times,twocolumn,numbers,sort&compress]{elsarticle}',
        r'\usepackage[T1]{fontenc}',
        r'\usepackage[utf8]{inputenc}',
        r'\usepackage{amsmath,amssymb}',
        r'\usepackage{array}',
        r'\usepackage{booktabs}',
        r'\usepackage{caption}',
        r'\usepackage{adjustbox}',
        r'\usepackage{graphicx}',
        r'\graphicspath{{figures/}{./}}',
        r'\usepackage{placeins}',
        r'\usepackage{chngcntr}',
        r'\usepackage{xcolor}',
        r'\PassOptionsToPackage{hyphens}{url}',
        r'\usepackage[colorlinks=true,linkcolor=blue,citecolor=blue,urlcolor=blue]{hyperref}',
        r'\makeatletter\g@addto@macro{\UrlBreaks}{\do\_\do\/\do\-\do\.\do\:}\makeatother',
        r'\setlength{\emergencystretch}{1.5em}',
        r'\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}',
        r'\newcolumntype{C}[1]{>{\centering\arraybackslash}p{#1}}',
        r'\newcolumntype{R}[1]{>{\raggedleft\arraybackslash}p{#1}}',
        r'\hypersetup{pdfauthor={Bo Liu, Wei Wei, Yujie Lu}}',
        r'\newcommand{\authortoconfirm}[1]{\textcolor{red}{\textbf{#1}}}',
        r'\pdfstringdefDisableCommands{\def\authortoconfirm#1{#1}\def\allowbreak{}}',
        r'\makeatletter\@ifundefined{highlights}{\newenvironment{highlights}{\section*{Highlights}\begin{itemize}}{\end{itemize}}}{}\makeatother',
        r'\journal{Automation in Construction}',
        '',
        r'\begin{document}',
        '',
        r'\begin{frontmatter}',
        rf'\title{{{title_tex}}}',
        r'\author[inst1,inst2]{Bo Liu}',
        r'\ead{liubo@sdjzu.edu.cn}',
        r'\author[inst2,inst4]{Wei Wei}',
        r'\ead{weilucky@ust.hk}',
        r'\author[inst2,inst3]{Yujie Lu\corref{cor1}}',
        r'\cortext[cor1]{Corresponding author.}',
        r'\ead{lu6@tongji.edu.cn}',
        r'\affiliation[inst1]{organization={School of Management Engineering, Shandong Jianzhu University},',
        r'  city={Jinan},',
        r'  postcode={250101},',
        r'  country={China}}',
        r'\affiliation[inst2]{organization={College of Civil Engineering, Tongji University},',
        r'  city={Shanghai},',
        r'  postcode={200092},',
        r'  country={China}}',
        r'\affiliation[inst3]{organization={Shanghai Research Institute for Intelligent Autonomous Systems, Tongji University},',
        r'  city={Shanghai},',
        r'  postcode={201210},',
        r'  country={China}}',
        r"\affiliation[inst4]{organization={School of Human Settlements and Civil Engineering, Xi'an Jiaotong University},",
        r"  city={Xi'an},",
        r'  postcode={710049},',
        r'  country={China}}',
        '',
        r'\begin{abstract}',
        abs_tex,
        r'\end{abstract}',
        '',
        hl_tex.strip(),
        '',
        r'\begin{keyword}',
        kw_tex,
        r'\end{keyword}',
        r'\end{frontmatter}',
        '',
        '% Main manuscript sections (Sections 1-9)',
        '\n\n'.join(tex_secs),
        '',
        '% Mandatory Automation in Construction unnumbered declarations before References',
        tex_decl_clean,
        '',
        r'\bibliographystyle{elsarticle-num}',
        r'\bibliography{references}',
        '',
        r'\FloatBarrier',
        r'\appendix',
        r'\counterwithin{table}{section}',
        r'\renewcommand{\thetable}{\thesection.\arabic{table}}',
        tex_apps,
        '',
        r'\end{document}',
        '',
    ])
    main_tex_path = os.path.join(LATEX_DIR, 'main.tex')
    with open(main_tex_path, 'w', encoding='ascii', newline='\n') as f:
        f.write(main_tex)

    supp_tex = '\n'.join([
        r'\documentclass[final,3p,times,onecolumn,numbers,sort&compress]{elsarticle}',
        r'\usepackage[T1]{fontenc}',
        r'\usepackage[utf8]{inputenc}',
        r'\usepackage{amsmath,amssymb}',
        r'\usepackage{array}',
        r'\usepackage{booktabs}',
        r'\usepackage{caption}',
        r'\usepackage{adjustbox}',
        r'\usepackage{placeins}',
        r'\usepackage{chngcntr}',
        r'\usepackage{xcolor}',
        r'\PassOptionsToPackage{hyphens}{url}',
        r'\usepackage[colorlinks=true,linkcolor=blue,citecolor=blue,urlcolor=blue]{hyperref}',
        r'\makeatletter\g@addto@macro{\UrlBreaks}{\do\_\do\/\do\-\do\.\do\:}\makeatother',
        r'\setlength{\emergencystretch}{1.5em}',
        r'\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}',
        r'\newcolumntype{C}[1]{>{\centering\arraybackslash}p{#1}}',
        r'\newcolumntype{R}[1]{>{\raggedleft\arraybackslash}p{#1}}',
        r'\hypersetup{pdfauthor={Bo Liu, Wei Wei, Yujie Lu}}',
        r'\newcommand{\authortoconfirm}[1]{\textcolor{red}{\textbf{#1}}}',
        r'\pdfstringdefDisableCommands{\def\authortoconfirm#1{#1}\def\allowbreak{}}',
        r'\journal{Automation in Construction (Supplementary Material)}',
        r'\renewcommand{\thesection}{S\arabic{section}}',
        r'\counterwithin{table}{section}',
        r'\renewcommand{\thetable}{\thesection.\arabic{table}}',
        '',
        r'\begin{document}',
        r'\begin{frontmatter}',
        rf'\title{{Supplementary Material (S1--S8) for: {title_tex}}}',
        r'\author[inst1,inst2]{Bo Liu}',
        r'\ead{liubo@sdjzu.edu.cn}',
        r'\author[inst2,inst4]{Wei Wei}',
        r'\ead{weilucky@ust.hk}',
        r'\author[inst2,inst3]{Yujie Lu\corref{cor1}}',
        r'\cortext[cor1]{Corresponding author.}',
        r'\ead{lu6@tongji.edu.cn}',
        r'\affiliation[inst1]{organization={School of Management Engineering, Shandong Jianzhu University}, city={Jinan}, postcode={250101}, country={China}}',
        r'\affiliation[inst2]{organization={College of Civil Engineering, Tongji University}, city={Shanghai}, postcode={200092}, country={China}}',
        r'\affiliation[inst3]{organization={Shanghai Research Institute for Intelligent Autonomous Systems, Tongji University}, city={Shanghai}, postcode={201210}, country={China}}',
        r"\affiliation[inst4]{organization={School of Human Settlements and Civil Engineering, Xi'an Jiaotong University}, city={Xi'an}, postcode={710049}, country={China}}",
        r'\end{frontmatter}',
        '',
        tex_supp_body,
        '',
        r'\bibliographystyle{elsarticle-num}',
        r'\bibliography{references}',
        r'\end{document}',
        '',
    ])
    supp_tex_path = os.path.join(LATEX_DIR, 'supplementary.tex')
    with open(supp_tex_path, 'w', encoding='ascii', newline='\n') as f:
        f.write(supp_tex)

    tracked_tex = build_tracked_changes_tex(main_tex)
    tracked_tex_path = os.path.join(LATEX_DIR, 'main_tracked_changes.tex')
    with open(tracked_tex_path, 'w', encoding='ascii', newline='\n') as f:
        f.write(tracked_tex)

    # README_submission.md checklist & file map
    readme_lines = [
        '# Automation in Construction (Elsevier) Submission Package',
        '',
        'Generated mechanically by `paper/build_manuscript.py` from `paper/draft/*.md` and `paper/lit/build_bibliography.py`.',
        '',
        '## Journal Compliance Summary',
        '- **Layout**: Elsevier Model 5p two-column (`final,5p,times,twocolumn,numbers,sort&compress` in `elsarticle`, single-anonymized)',
        f'- **Main-text length**: `{prose_wc}` prose words (`s1..s9` excluding tables & HTML comments; AiC limit `5,000-10,000` words)',
        f'- **Abstract length**: `{len(fm["abstract"].split())}` words (AiC limit `<= 150` words)',
        f'- **Keywords**: `{len(fm["keywords"])}` terms (AiC limit `<= 6` terms)',
        f'- **Highlights**: `{len(fm["highlights"])}` items (`highlights.txt` / `highlights.tex`, max length `{max(len(h) for h in fm["highlights"])}` chars <= 85)',
        f'- **References**: `{len(cite_order)}` cited bibliography keys in `references.bib` (`elsarticle-num`)',
        '- **Figures & Tables**: `Fig. 1-16` (all 16 vector PDFs copied to `paper/latex/figures/`, with `Fig. 10` and `Fig. 14` kept gitignored via `.gitignore`) and `Table 1-9` in sequential order + `Appendices A-B` + companion `supplementary.tex` (`S1-S8`) + `main_tracked_changes.tex`',
        '',
        '## Pre-Submission Checklist (`WP4_SLOT` Status: `7/7` Resolved)',
        '1. All 7 empirical and administrative metadata slots are resolved (`0` `[WP4_SLOT]` placeholders remaining across manuscript, declarations, appendices, and Response Letter: WP4 blind supplement, intra-rater kappa, 120-crop redaction audit, GitHub `v1.0.0` / `b8ebe1d` provenance, Zenodo DOI `10.5281/zenodo.24678082`, MTMMC Section 1(c) agreement citation, and retrospective non-interventional ethics/notice statement).',
        '2. Visually inspect `Fig. 10` (`fig_frames_blurhead.pdf`) and `Fig. 14` (`fig_site_workers_blurhead.pdf`) inside the compiled PDF to confirm head/face redaction quality and MTMMC publication clearance before upload.',
        '3. Re-compile locally with TinyTeX (`%APPDATA%\\TinyTeX\\bin\\windows`) for `main.tex`, `supplementary.tex`, `main_tracked_changes.tex`, and `Response_Letter.tex`.',
        '4. Upload separate `highlights.txt` / `highlights.tex` alongside the manuscript in Editorial Manager.',
        '',
        '## Figure Mapping',
    ]
    for fnum, (sdir, fn) in sorted(FIG_MAP.items()):
        rel = os.path.relpath(os.path.join(sdir, fn), REPO_DIR).replace('\\', '/')
        st = 'gitignored worker visual, copied to paper/latex/figures/ for visual review' if fnum in (10, 14) else 'copied to paper/latex/figures/'
        readme_lines.append(f'- Fig. {fnum}: `{fn}` (`{rel}`) — {st}')
    with open(os.path.join(LATEX_DIR, 'README_submission.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(readme_lines) + '\n')

    # Build manuscript_full.md & manuscript_submission_v1.docx with sequential [1]..[N] citations
    cite_num = {k: i + 1 for i, k in enumerate(cite_order)}
    num_secs = [render_inline_md_numbered(raw, cite_num) for raw in secs_raw]
    num_decl = render_inline_md_numbered(sd_raw, cite_num)
    num_app = render_inline_md_numbered(app_raw, cite_num)
    plain_refs = [format_plain_reference(i + 1, k, ents[k]) for i, k in enumerate(cite_order)]

    full_md = '\n\n'.join([
        f'# {fm["title"]}',
        '',
        '**Authors:** Bo Liu^{a,b}, Wei Wei^{b,d}, Yujie Lu^{b,c,*}  ',
        '**Emails:** liubo@sdjzu.edu.cn; weilucky@ust.hk; lu6@tongji.edu.cn (corresponding author)  ',
        "**Affiliations:** (a) School of Management Engineering, Shandong Jianzhu University, Jinan 250101, China; (b) College of Civil Engineering, Tongji University, Shanghai 200092, China; (c) Shanghai Research Institute for Intelligent Autonomous Systems, Tongji University, Shanghai 201210, China; (d) School of Human Settlements and Civil Engineering, Xi'an Jiaotong University, Xi'an 710049, China",
        '',
        '## Abstract',
        fm['abstract'],
        '',
        '## Keywords',
        '; '.join(fm['keywords']),
        '',
        '## Highlights',
        '\n'.join(f'- {h}' for h in fm['highlights']),
        '',
        *num_secs,
        num_decl,
        '## References',
        '\n\n'.join(plain_refs),
        num_app,
        '',
    ])
    full_md_path = os.path.join(PAPER_DIR, 'manuscript_full.md')
    with open(full_md_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(full_md)

    docx_path = os.path.join(PAPER_DIR, 'manuscript_submission_v1.docx')
    build_docx(docx_path, num_secs + [num_decl, num_app], fm, plain_refs)

    if check:
        verify_tex_and_outputs(fm, main_tex, supp_tex, tracked_tex, bib_src, docx_path, prose_wc, seen_figs, seen_tables, copied_pdfs)

    print(
        f'build_manuscript complete: prose_wc={prose_wc}, abstract_wc={len(fm["abstract"].split())}, '
        f'keywords={len(fm["keywords"])}, highlights={len(fm["highlights"])}, '
        f'cited={len(cite_order)}, pdf_figs={len(copied_pdfs)} -> {LATEX_DIR} & {docx_path}'
    )


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', help='Run strict structural & compliance checks')
    args = ap.parse_args()
    main(check=args.check)
