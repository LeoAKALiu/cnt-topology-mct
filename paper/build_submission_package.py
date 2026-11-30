r"""Assemble the complete Automation in Construction initial-submission package under
`D:\cnt-exp\paper\submission_package\`, separating Manuscript, Highlights, Cover Letter
(with institutional header logo cloned from user-supplied template `.docx`), and
Supplementary Material, and verifying flat-directory LaTeX compilation for Editorial Manager.

Usage:
  python -P D:\cnt-exp\paper\build_submission_package.py --selftest
  python -P D:\cnt-exp\paper\build_submission_package.py --template-docx <path_to_CoverLetter.docx>
"""
from __future__ import annotations

import argparse
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import escape as xml_escape

PAPER_DIR = pathlib.Path(__file__).resolve().parent
LATEX_DIR = PAPER_DIR / 'latex'
DRAFT_DIR = PAPER_DIR / 'draft'
OUT_DIR = PAPER_DIR / 'submission_package'

COVER_BODY_TEMPLATE = [
    ('normal', [('Dear Editor-in-Chief,', {})]),
    ('normal', [
        ('We are pleased to submit our manuscript entitled ', {}),
        ('“Full-Candidate Additive Priors or Tuned Window Gating? A Controlled Comparison of Camera-Network Topology Priors for Cross-Camera Worker Tracklet Association”', {'style': '18'}),
        (' by Bo Liu, Wei Wei, and Yujie Lu for consideration as a Research Article in ', {}),
        ('Automation in Construction', {'style': '19'}),
        ('.', {}),
    ]),
    ('normal', [(
        'Cross-camera worker tracklet association on construction sites is challenging because similar personal '
        'protective equipment weakens appearance cues, making camera-network transition priors essential. '
        'Although hard spatio-temporal window gating is prevailing practice in computer vision and construction '
        'monitoring, prior studies have not isolated window gating from a full-candidate additive prior on '
        'identical transition topologies.',
        {},
    )]),
    ('normal', [(
        'We address this gap through a two-part investigation spanning an explicit six-tier evidence framework. '
        'First, in a controlled 16-camera MTMMC factory study under frozen test protocols, the full-candidate '
        'additive prior achieves higher worker IDF1 than tuned window gating across both 16-camera settings and '
        'the non-overlapping 11-camera plain protocol (+0.0499 to +0.0566), whereas tuned gating performs better '
        'on the overlapping 11-camera oracle topology (−0.0309). Orthogonal ablations isolate out-of-window '
        'candidate retention as the primary mechanism, and all primary additive contrasts remain consistent '
        'across 10-scene nested cross-validation and untuned predicted tracklets. Second, in an unlabelled '
        'external three-site construction study (25 active cameras; site-SH, site-JN, and site-XA), unlabelled '
        'quantile-matched calibration curbs false topology edges relative to frozen threshold transfer (reducing '
        'null false edges from 21/38 to 1/38 on site-JN), and blinded audit verification confirms that additive '
        'scoring matches gating on recovered hand-offs while producing 12 fewer false cross-camera worker links '
        'across 51 audited disagreements (McNemar p = 0.0227).',
        {},
    )]),
    ('normal', [(
        'To ensure full reproducibility and responsible privacy governance, frozen pipeline code and provenance '
        'specifications are publicly archived on GitHub (https://github.com/LeoAKALiu/cnt-topology-mct, release '
        'v1.0.0), and de-identified construction-site trajectory records alongside three-model face-redacted '
        'visual audit assets (7,168 crops verified with 0/120 identifiable leaks) are deposited under Zenodo '
        'Restricted Academic Access (DOI: 10.5281/zenodo.24678082). This manuscript has not been published '
        'elsewhere and is not under consideration by another journal, and all authors have approved the '
        'manuscript and declare no competing interests.',
        {},
    )]),
    ('normal', [('Thank you for considering our manuscript. We look forward to your response.', {})]),
    ('normal', [('Sincerely,', {})]),
    ('sig', [
        ('Bo Liu', {'style': '18'}),
        ('\nFirst Author\nSchool of Management Engineering, Shandong Jianzhu University, Jinan, China; College of Civil Engineering, Tongji University, Shanghai, China\nE-mail: liubo@sdjzu.edu.cn', {}),
    ]),
    ('sig', [
        ('Yujie Lu', {'style': '18'}),
        ('\nCorresponding Author (on behalf of Bo Liu, Wei Wei, and Yujie Lu)\nCollege of Civil Engineering & Shanghai Research Institute for Intelligent Autonomous Systems, Tongji University, Shanghai, China\nE-mail: lu6@tongji.edu.cn', {}),
    ]),
]


def _parse_highlights() -> list[str]:
    txt = (DRAFT_DIR / 'front_matter.md').read_text(encoding='utf-8')
    m = re.search(r'## Highlights\s+(.*?)(?=\n## |\Z)', txt, flags=re.S)
    assert m, 'Missing Highlights section in front_matter.md'
    bullets = [ln[2:].strip() for ln in m.group(1).splitlines() if ln.strip().startswith('- ')]
    assert 3 <= len(bullets) <= 5, f'Invalid highlights count: {len(bullets)}'
    for b in bullets:
        assert len(b) <= 85, f'Highlight exceeds 85 chars ({len(b)}): {b}'
    return bullets


def _make_cover_run(text: str, *, style: str | None = None) -> str:
    lines = text.split('\n')
    out: list[str] = []
    rfonts = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
    rstyle = f'<w:rStyle w:val="{style}"/>' if style else ''
    rpr = f'<w:rPr>{rstyle}{rfonts}</w:rPr>'
    for idx, seg in enumerate(lines):
        if idx > 0:
            out.append(f'<w:r><w:rPr>{rfonts}</w:rPr><w:br w:type="textWrapping"/></w:r>')
        if seg:
            out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{xml_escape(seg)}</w:t></w:r>')
    return ''.join(out)


def build_cover_letter_xml(sect_pr_xml: str) -> bytes:
    ns = (
        'xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" '
        'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
        'xmlns:o="urn:schemas-microsoft-com:office:office" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" '
        'mc:Ignorable="w14"'
    )
    ppr_std = '<w:pPr><w:pStyle w:val="14"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/></w:rPr></w:pPr>'
    paras = []
    for _, runs in COVER_BODY_TEMPLATE:
        inner = ''.join(_make_cover_run(t, style=opts.get('style')) for t, opts in runs)
        paras.append(f'<w:p>{ppr_std}{inner}</w:p>')
    xml_str = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document {ns}><w:body>{"".join(paras)}{sect_pr_xml}</w:body></w:document>'
    ET.fromstring(xml_str.encode('utf-8'))
    return xml_str.encode('utf-8')


def write_cover_letter_docx(dst: pathlib.Path, template_docx: pathlib.Path | None) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if template_docx and template_docx.is_file():
        with zipfile.ZipFile(template_docx, 'r') as zin:
            orig_doc = zin.read('word/document.xml').decode('utf-8')
            m_sect = re.search(r'(<w:sectPr\b.*?</w:sectPr>)', orig_doc, flags=re.S)
            assert m_sect, 'Could not locate <w:sectPr> in template CoverLetter.docx'
            new_doc = build_cover_letter_xml(m_sect.group(1))
            with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    data = new_doc if item.filename == 'word/document.xml' else zin.read(item.filename)
                    zout.writestr(item.filename, data)
    else:
        sect_pr = '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1800" w:bottom="1440" w:left="1800"/></w:sectPr>'
        write_minimal_docx(dst, build_cover_letter_xml(sect_pr))
    validate_docx(dst)


def write_minimal_docx(dst: pathlib.Path, document_xml: bytes) -> None:
    ct = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '</Types>'
    ).encode('utf-8')
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    ).encode('utf-8')
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('[Content_Types].xml', ct)
        zf.writestr('_rels/.rels', rels)
        zf.writestr('word/document.xml', document_xml)
    validate_docx(dst)


def write_highlights_docx(dst: pathlib.Path, bullets: list[str]) -> None:
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    rfonts = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
    title_p = (
        f'<w:p><w:pPr><w:spacing w:after="160"/></w:pPr>'
        f'<w:r><w:rPr>{rfonts}<w:b/><w:sz w:val="28"/></w:rPr><w:t>Highlights</w:t></w:r></w:p>'
    )
    items = []
    for b in bullets:
        items.append(
            f'<w:p><w:pPr><w:ind w:left="360" w:hanging="240"/><w:spacing w:after="120" w:line="280" w:lineRule="auto"/></w:pPr>'
            f'<w:r><w:rPr>{rfonts}<w:sz w:val="22"/></w:rPr><w:t xml:space="preserve">\u2022  {xml_escape(b)}</w:t></w:r></w:p>'
        )
    doc_xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document {ns}><w:body>{title_p}{"".join(items)}<w:sectPr/></w:body></w:document>'.encode('utf-8')
    ET.fromstring(doc_xml)
    write_minimal_docx(dst, doc_xml)


def validate_docx(path: pathlib.Path) -> None:
    assert path.is_file() and path.stat().st_size > 1000, f'Invalid docx: {path}'
    with zipfile.ZipFile(path, 'r') as zf:
        assert zf.testzip() is None
        names = zf.namelist()
        assert 'word/document.xml' in names and '[Content_Types].xml' in names
        for zname in names:
            if zname.endswith(('.xml', '.rels')):
                ET.fromstring(zf.read(zname))


def verify_flat_latex_compile(src_dir: pathlib.Path, fig_dir: pathlib.Path) -> None:
    tiny_bin = pathlib.Path(os.environ['APPDATA']) / 'TinyTeX' / 'bin' / 'windows'
    pdflatex = str(tiny_bin / 'pdflatex.exe')
    with tempfile.TemporaryDirectory() as tmp:
        tdir = pathlib.Path(tmp)
        for fn in ('main.tex', 'references.bib', 'main.bbl'):
            shutil.copy2(src_dir / fn, tdir / fn)
        for fig in fig_dir.glob('*.pdf'):
            shutil.copy2(fig, tdir / fig.name)
        for pass_no in (1, 2):
            r = subprocess.run([pdflatex, '-interaction=nonstopmode', '-halt-on-error', 'main.tex'], cwd=tdir, capture_output=True, text=True, errors='replace')
            assert r.returncode == 0, f'Flat pdflatex pass {pass_no} failed:\n{r.stdout[-2000:]}'
        log = (tdir / 'main.log').read_text(encoding='utf-8', errors='ignore')
        over = [float(x) for x in re.findall(r'Overfull \\hbox \(([0-9.]+)pt too wide\)', log)]
        assert not [x for x in over if x > 5.0], f'Flat build Overfull > 5pt: {over}'
        assert not re.findall(r'Reference `[^\']+\' on page .* undefined', log), 'Flat build undefined refs'
        print(f'Flat Editorial Manager pdflatex check passed (0 errors, max_overfull={max(over) if over else 0.0:.2f}pt)')


def build_package(template_docx: pathlib.Path | None, *, check_flat: bool = True) -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)

    opt_a = OUT_DIR / '1_Manuscript_OptionA_SinglePDF'
    opt_b_tex = OUT_DIR / '1_Manuscript_OptionB_LaTeX_Source' / 'LaTeX_source_files'
    opt_b_fig = OUT_DIR / '1_Manuscript_OptionB_LaTeX_Source' / 'Figures_upload_as_Figure'
    hl_dir = OUT_DIR / '2_Highlights'
    cl_dir = OUT_DIR / '3_Cover_Letter'
    sup_dir = OUT_DIR / '4_Supplementary_Material'
    for d in (opt_a, opt_b_tex, opt_b_fig, hl_dir, cl_dir, sup_dir):
        d.mkdir(parents=True, exist_ok=True)

    # Option A single PDF & Word
    shutil.copy2(LATEX_DIR / 'main.pdf', opt_a / 'Manuscript.pdf')
    shutil.copy2(PAPER_DIR / 'manuscript_submission_v1.docx', opt_a / 'Manuscript.docx')

    # Option B LaTeX source + separate figures
    for fn in ('main.tex', 'references.bib', 'main.bbl'):
        shutil.copy2(LATEX_DIR / fn, opt_b_tex / fn)
    figs = sorted((LATEX_DIR / 'figures').glob('*.pdf'))
    assert len(figs) == 16, f'Expected 16 figure PDFs, got {len(figs)}'
    for f in figs:
        shutil.copy2(f, opt_b_fig / f.name)

    # Highlights
    bullets = _parse_highlights()
    write_highlights_docx(hl_dir / 'Highlights.docx', bullets)
    (hl_dir / 'Highlights.txt').write_text('\n'.join(f'- {b}' for b in bullets) + '\n', encoding='utf-8')

    # Cover letter
    write_cover_letter_docx(cl_dir / 'CoverLetter.docx', template_docx)

    # Supplementary material
    shutil.copy2(LATEX_DIR / 'supplementary.pdf', sup_dir / 'Supplementary_Material_S1_S8.pdf')

    if check_flat:
        verify_flat_latex_compile(opt_b_tex, opt_b_fig)

    print(f'Built Editorial Manager submission package at {OUT_DIR}')


def selftest() -> None:
    bullets = _parse_highlights()
    assert len(bullets) == 5
    with tempfile.TemporaryDirectory() as tmp:
        td = pathlib.Path(tmp)
        write_highlights_docx(td / 'H.docx', bullets)
        write_cover_letter_docx(td / 'C.docx', None)
    print('build_submission_package --selftest passed')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--template-docx', default=None)
    ap.add_argument('--no-flat-check', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
    else:
        tpl = pathlib.Path(args.template_docx) if args.template_docx else None
        build_package(tpl, check_flat=not args.no_flat_check)
