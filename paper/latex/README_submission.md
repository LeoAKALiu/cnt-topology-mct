# Automation in Construction (Elsevier) Submission Package

Generated mechanically by `paper/build_manuscript.py` from `paper/draft/*.md` and `paper/lit/build_bibliography.py`.

## Journal Compliance Summary
- **Layout**: Elsevier Model 5p two-column (`final,5p,times,twocolumn,numbers,sort&compress` in `elsarticle`, single-anonymized)
- **Main-text length**: `9530` prose words (`s1..s9` excluding tables & HTML comments; AiC limit `5,000-10,000` words)
- **Abstract length**: `149` words (AiC limit `<= 150` words)
- **Keywords**: `6` terms (AiC limit `<= 6` terms)
- **Highlights**: `5` items (`highlights.txt` / `highlights.tex`, max length `84` chars <= 85)
- **References**: `65` cited bibliography keys in `references.bib` (`elsarticle-num`)
- **Figures & Tables**: `Fig. 1-16` (all 16 vector PDFs copied to `paper/latex/figures/`, with `Fig. 10` and `Fig. 14` kept gitignored via `.gitignore`) and `Table 1-9` in sequential order + `Appendices A-B` + companion `supplementary.tex` (`S1-S8`) + `main_tracked_changes.tex`

## Pre-Submission Checklist (`WP4_SLOT` Status: `7/7` Resolved)
1. All 7 empirical and administrative metadata slots are resolved (`0` `[WP4_SLOT]` placeholders remaining across manuscript, declarations, appendices, and Response Letter: WP4 blind supplement, intra-rater kappa, 120-crop redaction audit, GitHub `v1.0.0` / `b8ebe1d` provenance, Zenodo DOI `10.5281/zenodo.24678082`, MTMMC Section 1(c) agreement citation, and retrospective non-interventional ethics/notice statement).
2. Visually inspect `Fig. 10` (`fig_frames_blurhead.pdf`) and `Fig. 14` (`fig_site_workers_blurhead.pdf`) inside the compiled PDF to confirm head/face redaction quality and MTMMC publication clearance before upload.
3. Re-compile locally with TinyTeX (`%APPDATA%\TinyTeX\bin\windows`) for `main.tex`, `supplementary.tex`, `main_tracked_changes.tex`, and `Response_Letter.tex`.
4. Upload separate `highlights.txt` / `highlights.tex` alongside the manuscript in Editorial Manager.

## Figure Mapping
- Fig. 1: `fig_overview.pdf` (`paper/figures/fig_overview.pdf`) — copied to paper/latex/figures/
- Fig. 2: `fig_algorithm.pdf` (`paper/figures/fig_algorithm.pdf`) — copied to paper/latex/figures/
- Fig. 3: `fig_cameras.pdf` (`paper/figures/fig_cameras.pdf`) — copied to paper/latex/figures/
- Fig. 4: `fig_maintable.pdf` (`paper/figures/fig_maintable.pdf`) — copied to paper/latex/figures/
- Fig. 5: `fig_forest.pdf` (`paper/figures/fig_forest.pdf`) — copied to paper/latex/figures/
- Fig. 6: `fig_history.pdf` (`paper/figures/fig_history.pdf`) — copied to paper/latex/figures/
- Fig. 7: `fig_topology.pdf` (`paper/figures/fig_topology.pdf`) — copied to paper/latex/figures/
- Fig. 8: `fig_candidates.pdf` (`paper/figures/fig_candidates.pdf`) — copied to paper/latex/figures/
- Fig. 9: `fig_timelines.pdf` (`paper/figures/fig_timelines.pdf`) — copied to paper/latex/figures/
- Fig. 10: `fig_frames_blurhead.pdf` (`paper/figures/fig_frames_blurhead.pdf`) — gitignored worker visual, copied to paper/latex/figures/ for visual review
- Fig. 11: `fig_completeness.pdf` (`paper/figures/fig_completeness.pdf`) — copied to paper/latex/figures/
- Fig. 12: `fig_clock.pdf` (`paper/figures/fig_clock.pdf`) — copied to paper/latex/figures/
- Fig. 13: `fig_predfront.pdf` (`paper/figures/fig_predfront.pdf`) — copied to paper/latex/figures/
- Fig. 14: `fig_site_workers_blurhead.pdf` (`paper/figures/fig_site_workers_blurhead.pdf`) — gitignored worker visual, copied to paper/latex/figures/ for visual review
- Fig. 15: `fig_site_topology.pdf` (`paper/figures/fig_site_topology.pdf`) — copied to paper/latex/figures/
- Fig. 16: `fig_site_timelines.pdf` (`paper/figures/fig_site_timelines.pdf`) — copied to paper/latex/figures/
