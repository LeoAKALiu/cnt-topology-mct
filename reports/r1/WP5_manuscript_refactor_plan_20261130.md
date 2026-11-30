# WP5 Manuscript Refactoring & Numerical Verification Plan (`2026-11-30`)

> **Scope**: Execution blueprint for Phase 2 / WP5 of the *Automation in Construction* Round-1 Major Revision. Consolidates [`PLAN_major_revision_20261128.md`](file:///D:/cnt-exp/PLAN_major_revision_20261128.md), all empirical summaries and CSV/JSON artifacts in [`reports/r1/`](file:///D:/cnt-exp/reports/r1/), archival verification in [`reports/lit/`](file:///D:/cnt-exp/reports/lit/), and all 751 items of [`reports/r1/language_logic_review_20261129/`](file:///D:/cnt-exp/reports/r1/language_logic_review_20261129/).

---

## 1. Non-Negotiable Red Lines & Global Conventions

1. **Frozen Core Code (`4a3f458`)**: `src/`, `configs/`, and `scripts/` remain untouched (`git diff --quiet 4a3f458 -- src scripts configs` must return exit code `0` at every checkpoint). All new build, verification, and backfill scripts live exclusively in `paper/` and `reports/r1/`.
2. **Zero Human-Visual Viewing**: AI agents never open or view any `.jpg`, `.jpeg`, `.png`, `.mp4`, `.avi`, or `.pdf` file containing human frames/crops or compiled PDFs. Figures are verified via programmatic bounding-box geometry checks (`verify_no_overlaps`) and byte-size checks; PDFs are verified solely via `.log`, `.blg`, and `.aux` assertions.
3. **NAS Read-Only**: No reads/writes/modifications to `F:\`.
4. **Terminology & Typography (`S10`, `X2-02/04/05/06/08/09`)**:
   - **Prose names** (no internal run codes or backticks around numbers/cells/verdicts in `front_matter.md`, `s1.md`–`s9.md`):
     - `appearance-only baseline` (noted once as `A01` in `§3.3` / `§4.1`)
     - `learned + additive prior` (never `ours` or `em_full`)
     - `learned + tuned window gate` (noted in `§1.2`, `§3.4–3.5`, `§4.1` that the frozen test arm uses $\alpha = 0.8$ inside $\mathcal{W}_{c_a \to c_b}$; pure $\alpha = 1.0$ filtering reported in `§6.8`)
     - `learned + fixed-weight window gate` ($\alpha = 0.6$)
     - `Cho 1.0 s` and `Cho 3.0 s` (`+ additive prior` / `native`)
     - `Lin all-pairs` and `Lin GT-masked` (`+ additive prior` / `native`)
     - `oracle + additive prior` and `oracle + tuned window gate`
     - `Stage 1` (automated detection/tracking), `Stage 2` (manual tracklet cleaning + blinded transition-graph labeling), `Stage 3` (100% blinded census of arm-disagreement cross-camera links)
     - `full-window protocol` / `cross-fitted two-fold protocol` (avoiding unexplained `W` / `CF2` jargon in prose)
     - Exact code-to-prose crosswalk provided in `Appendix A, Table A.1`.
   - **Six Evidence Tiers (`C`, `D`, `P`, `T`, `R`, `L`)** defined once in `§4.3 (Table 3)` and isolated strictly across prose sentences, paragraphs, and tables:
     - `C` — Confirmatory pre-specified test (`m4-v5`, `s14/s17/s19`, $B = 2{,}000$, non-blindness disclosed in `§4.4`).
     - `D` — Descriptive / co-reported pre-specified test outputs (`m4-v5`, no inferential test verdicts).
     - `P` — Pre-test or frozen-output diagnostic analyses (`dev s01` candidates, `tune` sensitivity/placebo/completeness, `clock`/random-mask/interval sweeps).
     - `T` — Post-hoc predicted-tracklet (`YOLO11l + ByteTrack`) evaluation and failure decomposition (`§6.7`, `tune + dev`, `Table A.2–A.3`, `Supplementary S3`).
     - `R` — Peer-review post-hoc test controls (`m4-r1-controls-v1`, `Delta-1..4`, nested `LOSO-10`, $B = 10{,}000$ multiplicity, `s17` counterfactual, reported in `§6.8` & `Supplementary S8`, strictly segregated from `Section 5`).
     - `L` — Exploratory three-site construction study without target-site identity labels or IDF1 (`§7`, `site-SH`, `site-JN`, `site-XA`, single-rater blinded census + Stage-2 transition graphs).

---

## 2. WP4-Independent Finalizable Scope vs. WP4-Dependent Slots

### A. Finalizable Immediately (`100%` Locked on Existing Verified Data)
- `paper/draft/front_matter.md` (Title, `<= 150`-word Abstract restoring per-cell `N/U/H/L/D` + exploratory 3-site sentence, `6` Keywords, `5` `<= 85`-char Highlights)
- `paper/draft/s1.md` (`§1` Introduction: AEC safety/productivity motivation, `tuned window gate` $\alpha$-weighted definition, bounded contributions, section roadmap)
- `paper/draft/s2.md` (`§2` Related work: `Table 1` Panel (a) `compares_hard_vs_soft = 3` aligned to Panel (b), scoped 2021–2026 AEC/MTMMC literature, Search Bounds moved cleanly to `Supplementary S1`)
- `paper/draft/s3.md` (`§3` Problem setting & formulations: unified notation $\mathcal{C}_{\mathrm{all}}, \mathcal{C}_{\mathrm{win}}, g_{ab}, \pi_{ab}, s_{ab}, \lambda, \alpha, \theta$; greedy linking & frame-0 tie handling; EM equations + self-edge share denominator; `Cho`/`Lin` equations; `§3.5` algebraic order-equivalence $\alpha s + (1-\alpha)\pi = \alpha(s + \lambda'\pi)$ with $\lambda'=(1-\alpha)/\alpha$; `Fig. 2`)
- `paper/draft/s4.md` (`§4` Pre-specified design: `Fig. 3`, `Table 2`, `Table 3` claims `1a–3b` & rules + Evidence Tiers `C/D/P/T/R/L`, `§4.4` complete non-blindness & `Claim 1` deviation & `s17` counterfactual disclosure)
- `paper/draft/s5.md` (`§5` Pre-specified test results: strictly `Tier C`/`D` `m4-v5`, expanded `Table 4` metrics & `Table 5` full verdicts with `interval excludes 0, scenes inconsistent` flag, tightened `§5.3–5.6`, `§5.7` hand-off F1 vs IDF1 & worker-hour errors, `§5.8` all 4 cells + 3-cell $\theta$ step analysis, `Fig. 4–6`)
- `paper/draft/s6.md` (`§6.1–6.6` frozen mechanisms & Table 6 sensitivity + `§6.7` predicted-tracklet balanced findings & `Fig. 13` moved from `§8.4` + `§6.8` Tier `R` post-hoc test controls, `Delta-1..4`, `LOSO-10`, ID-free deployment rule, `Table 7`)
- `paper/draft/s7.md` (`§7.1` exact active/excluded cameras incl. `site-JN` `ch26/ch27`, `site-XA` 5 isolated + 1 overlap pair, clock-slot gaps, `6,309 -> 3,362 -> 3,296` funnel, `<= 8` h audit effort, `precise_face_v3` architecture & ReID shift + `[WP4_SLOT: deid_120crop_audit]`; `§7.2` full 30-row `Table 8`, two-sided `Regime S` bundled effects, `60–300 s` horizon & `B=5,000` $\tau_{\mathrm{site}}$ cluster CIs, `Fig. 15`; `§7.3` verified Stage-3 census `Table 9`, `AUD-11`, `em_full_iso`, `K`-matched CIs & jackknife SEs, discordant `2×2` McNemar & adversarial `unsure` bounds, Stage-1 raw baseline, corrected `Fig. 14` & `Fig. 16`)
- `paper/draft/s8.md` (`§8` Discussion: `§8.1` per-cell + `Claim 1` completeness + `2×2` candidate-set mechanism; `§8.2` AiC safety vs productivity error cost + worker-hour trade-offs + stakeholder governance parity; `§8.3` relation to prior art without `dense overlap` error; `§8.4` 4-part structured limitations)
- `paper/draft/s9.md` (`§9` Conclusion: complete per-cell `1a..3b` + mechanisms + balanced exploratory 3-site summary)
- `paper/draft/appendices.md` (`Appendix A` & `Appendix B`) + `paper/supplementary.md` (`Supplementary Material S1–S8`)
- `paper/figures/` (all `16` re-indexed vector PDFs matching sequential `Fig. 1–16` across `s1..s7`) + `paper/lit/build_bibliography.py` (`References`)

### B. WP4-Dependent Slots (`[WP4_SLOT: <id> — ...]`, Ready for One-Command Ingestion)

| Slot ID | Target Files | Exact Empirical Input Needed |
|---|---|---|
| `r1_supplement_pairs` | `s7.md` (`§7.3`, `Table 9`), `appendices.md` (`Table B.4`), `Response_Letter.md` | Author verdict export `verified_r1_supplement.json` resolving the unseen pairs in `review_r1_supplement.html` Tab 1 (`35/41/34` post-pruning new disagreements, `23/12/54` `K`-matched/threshold-matched unseen pairs, `76` `em_full_iso` unseen pairs, agreed-triad & unlinked HT samples) |
| `intra_rater_kappa` | `s7.md` (`§7.3`), `appendices.md` (`Table B.4`), `Response_Letter.md` | 30-pair blinded test-retest exact agreement (`%`) and Cohen's $\kappa$ computed from `verified_r1_supplement.json` via `wp5_backfill_wp4.py` |
| `deid_120crop_audit` | `s7.md` (`§7.1`), `appendices.md` (`Table B.4`), `Response_Letter.md` | 120-crop human visual face-redaction miss-rate audit (`k/120`, Wilson `95%` CI) from `review_r1_supplement.html` Tab 2 |
| `ethics_irb_and_consent` | `sd.md` (`Ethics statement`), `Response_Letter.md` | Institutional IRB exemption/approval reference and site-operator notice/redaction governance wording |
| `mtmmc_journal_permission_date` | `sd.md` (`Data & ethics`), `Response_Letter.md` | Date of written confirmation from Nota Inc. permitting journal publication of head-blurred MTMMC `s01` images in `Fig. 10` |
| `code_repo_and_b8ebe1d_deposit` | `sd.md` (`Data and code availability`), `s4.md` | Public GitHub repository URL/release tag and third-party deposit URL for `b8ebe1d` |
| `zenodo_doi` | `sd.md` (`Data and code availability`), `Response_Letter.md` | Reserved Zenodo DOI covering open trajectory/clock/graph/Stage-3 truth files and Restricted Academic Access tier for `precise_face_v3` visual crops |

---

## 3. Chapter-by-Chapter Revision & Numerical Traceability Matrix

| Target File | Review & Revision Items Closed | Authoritative Numeric / Fact Sources |
|---|---|---|
| `paper/lit/build_bibliography.py` | `R5 (#2)`, `S1 (#13)`, `README` §五 | `reports/lit/r1_archival_verification_20261128.md`, `reports/lit/r1_database_search_log_20261128.csv`, `paper/lit/raw/*.json` |
| `paper/figures/*.py` (`Fig. 1–16`) | `S2`, `S7`, `S10`, `R10 (#3)`, `c07-LG-13`, `c07-LO-03` | `data/site_dataset_v1_open_deid/`, `reports/construction_videos/dataset_v1/stage3_*.{csv,json}`, `reports/m4_*.csv` |
| `paper/draft/front_matter.md` | `Q3`, `R10`, `S1`, `S3/AUD-01`, `X1-01..14`, `c00-*` | `git show HEAD:paper/draft/front_matter.md`, `reports/m4_test_verdicts_m4-v5.csv` |
| `paper/draft/s1.md` | `R8`, `R10`, `S1`, `S8`, `X4-18/19/26`, `c01-*` | `PREREG_m4_test.md`, `reports/m4_test_m4-v5.csv` |
| `paper/draft/s2.md` | `R5 (#2)`, `S9`, `X3-35/36`, `X4-25`, `c02-*` | `paper/lit/annotated_bibliography.md`, `reports/lit/r1_database_search_log_20261128.csv` |
| `paper/draft/s3.md` | `R11 (#11)`, `R10`, `X2-06/12/15/19`, `X4-14`, `c03-*` | `PLAN_major_revision_20261128.md`, `reports/r1/wp1_clock_reach_and_frame0.csv`, `r1_delta1_2_3_bootstrap.csv` |
| `paper/draft/s4.md` | `R6–R8`, `X3-19/25`, `X4-07`, `c04-*` | `PREREG_m4_test.md`, `reports/r1/wp1_s17_gt_clean_sensitivity.csv` |
| `paper/draft/s5.md` | `R2 (#4)`, `R7 (#6)`, `S1/S6`, `X3-10/16/21`, `X4-20`, `c05-*` | `reports/m4_test_m4-v5.csv`, `m4_test_verdicts_m4-v5.csv`, `m4_history_test_m4-v5.csv`, `wp1_idf1_vs_handoff_decomposition.csv` |
| `paper/draft/s6.md` (`§6.1–6.8`) | `R6/R7/R10`, `S1/S4/S6/S7`, `Delta-1..4`, `AUD-04/15`, `c06-*` | `reports/r1/mtmmc_r1_controls_*.csv`, `r1_delta1_2_3_bootstrap.csv`, `r1_2x2_cand_score_verdicts.csv`, `r1_idtp_and_outofwindow_decomposition.csv`, `r1_loso10_summary_ci.csv`, `appb_error_channels.csv`, `appb_regimes_bridge.csv`, `r1_id_free_heuristic.csv` |
| `paper/draft/s7.md` (`§7.1–7.3`) | `R1/R3/R4/R9/R11/R12`, `S2/S8`, `Delta-5`, `AUD-02/05/06/07/11/12/17`, `R3-m9`, `c07-*` | `stage3_topology_prf_v1.csv`, `stage3_association_summary_v1.csv`, `stage3_disagreements_summary_v1.csv`, `r1_site_raw_vs_cleaned_baseline.csv`, `r1_site_self_iso_and_puregate.csv`, `r1_site_kmatched_and_ci.csv`, `r1_site_horizon_and_tau_ci.csv`, `wp1_stage3_discordant_2x2_mcnemar.csv`, `r1_deid_audit.json`, `r1_deid_reid_shift.csv`, `r1_id_free_heuristic.csv` |
| `paper/draft/s8.md`, `s9.md` | `S1/S3/S7/S8/S10`, `R8/R12`, `X1-22..35`, `X4-03..05/13/23`, `c08-*` | Synthesizes strictly verified `§5` (`C/D`), `§6` (`P/T/R`), and `§7` (`L`) outputs without cross-tier conflation |
| `paper/draft/sd.md` | `Decision 2a`, `Decision 4`, `R1`, `c08-LG-02/09/24/25/34` | `r1_deid_audit.json`, `PLAN_major_revision_20261128.md` + 4 `[WP4_SLOT]` markers |
| `paper/build_appendices.py` (`Appendix A–B`, `Supplementary S1–S8`) | `S2 (#14)`, `AUD-03`, `X3-01/15/17/18/23`, `c09-*`, `c10-*` | `reports/m4_*.csv`, `reports/r1/*.csv`, `reports/lit/r1_database_search_log_20261128.csv`, `reports/construction_videos/dataset_v1/stage3_*.csv` |
| `paper/build_manuscript.py`, `Response_Letter.md/.tex`, `main_tracked_changes.tex`, `supplementary.tex` | `X2-36`, `X3-36`, `S1–S10`, `#1–#14` | `paper/draft/*.md`, `paper/supplementary.md`, `paper/lit/build_bibliography.py` |

---

## 4. Automated Numerical Consistency Assertions (`reports/r1/verify_wp5_manuscript_numbers.py`)

Before final LaTeX compilation and submission readiness sign-off, `verify_wp5_manuscript_numbers.py --selftest` checks:
1. **Git Freeze**: `git diff --quiet 4a3f458 -- src scripts configs` exit status `0`.
2. **Word/Length Caps**: Abstract `<= 150` words; `5` Highlights each `<= 85` chars; `6` Keywords; `s1..s9` prose word count in `[7500, 9800]`.
3. **CSV-to-Table Exact Match**: Programmatic check of key benchmark values in `Table 4` (`m4_test_m4-v5.csv`), `Table 5` (`m4_test_verdicts_m4-v5.csv` + `Interval excludes 0, scenes inconsistent`), `Table 6` (`m4_usage_sensitivity` / `r1`), `Table 7` (`mtmmc_r1_controls` / `r1_loso10_summary_ci.csv` / `r1_2x2`), `Table 8` (`stage3_topology_prf_v1.csv`, enforcing `0.190` instead of `0.191`), `Table 9` (`stage3_disagreements_summary_v1.csv`, `wp1_stage3_discordant_2x2_mcnemar.csv`, `r1_site_kmatched_and_ci.csv`), `Table A.2` (`(<0.010)` tags on `below_margin` rows), and `Supplementary S4.3` (`0.981` and `0.563`, forbidding `0.772`).
4. **Prohibition Sweep**: Zero occurrences of banned causal/comparison phrasing (`dense overlapping views`, `without discarding out-of-window`, `reversed 22/36`, `beats`, `wins`, `loses`, `dominates`, `indistinguishable`, `PREREG`, `report Section`, `deck_hash`, `suhexi`, `jinan_ch`, `0.772` mixed clock mean, `0.191` rounding artifact, or backticked run keys/numbers in `s1..s9`).
5. **Sequential Assets & LaTeX Logs**: `Fig. 1–16` and `Table 1–9` in exact order; `Appendix A–B`; zero LaTeX errors, zero undefined citations/references, zero missing BibTeX keys across `main.tex`, `supplementary.tex`, `main_tracked_changes.tex`, and `Response_Letter.tex`.
