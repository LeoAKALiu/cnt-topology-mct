# WP1 Zero-Compute Statistical & Mechanistic Summary (`2026-11-28 14:34`)

## 1. Re-matched `IDF1`, `B = 10,000` Block Bootstrap & Multiplicity (`R7`)
- `idf1` (re-matched per resample) ran at `B = 5,000`; `idf1_fixed` and `handoff_f1` ran at `B = 10,000` (exact `SEED = 0`).
- **30s confirmatory claim verdict changes (`idf1_fixed` B=10k vs re-matched `idf1` B=5k)**: 2 robust/noninf flips across 36 pairs; specific shifts:
  - `cams11 em_full-a01_full`: fix `+0.0261` BCa `[+0.0004, +0.0492]` (`holds`) vs rematched `+0.0261` BCa `[+0.0053, +0.0392]` (`holds`)
  - `cams11 em_full-lin_all_bonus_full`: fix `+0.0151` BCa `[-0.0112, +0.0407]` (`undecided`) vs rematched `+0.0151` BCa `[-0.0084, +0.0262]` (`holds`)
  - `cams16 em_full-a01_full`: fix `+0.0272` BCa `[+0.0170, +0.0373]` (`holds`) vs rematched `+0.0272` BCa `[+0.0188, +0.0367]` (`holds`)
- **60s Table F.3 studentized vs BCa claim flips (`B=10,000`)**: 4 rows.
  - `cams11 em_full-a01_full`: obs `+0.0261`, BCa `[-0.0083, +0.0552]` (`holds`), stud `[-0.0190, +0.0619]` (`undecided`, `se_jack=0.0158`, `n_t_dropped=0`)
  - `cams11 em_gatea_full-a01_full`: obs `+0.0309`, BCa `[+0.0031, +0.0544]` (`higher`), stud `[-0.0038, +0.0605]` (`undistinguished`, `se_jack=0.0126`, `n_t_dropped=0`)
  - `cams11 oracle_bonus_plain-oracle_gatea_plain`: obs `+0.0191`, BCa `[+0.0041, +0.0312]` (`higher`), stud `[-0.0031, +0.0334]` (`undistinguished`, `se_jack=0.0067`, `n_t_dropped=0`)
  - `cams16 em_full-cho_bonus_full`: obs `+0.0138`, BCa `[-0.0063, +0.0304]` (`holds`), stud `[-0.0123, +0.0349]` (`undecided`, `se_jack=0.0090`, `n_t_dropped=0`)
- **BH-FDR (q <= 0.05 across 36 confirmatory family, studentized 2-sided p)**: `idf1_fixed` significant = 24/36 (Holm: 11/36); `handoff_f1` = 32/36.

## 2. `IDF1` vs `handoff_f1` Structural Reversal Decomposition (`R2`, `DA-C1`)
- `cams11 em_full - em_gatea_full`: `d_IDF1=-0.0048` (`d_IDTP=-6548`), `d_HF1=-0.0111` (`d_hTP=-10`, `d_skip_FP=+28`, `d_wrong_FP=-28`, `d_samecam_reentry_TP=+35`)
- `cams11 em_plain - em_gatea_plain`: `d_IDF1=+0.0239` (`d_IDTP=+32726`), `d_HF1=-0.0845` (`d_hTP=-86`, `d_skip_FP=+321`, `d_wrong_FP=-178`, `d_samecam_reentry_TP=+0`)
- `cams11 cho_bonus_plain - cho`: `d_IDF1=+0.0469` (`d_IDTP=+64111`), `d_HF1=-0.0366` (`d_hTP=+159`, `d_skip_FP=+324`, `d_wrong_FP=+756`, `d_samecam_reentry_TP=+0`)
- `cams11 em_full - a01_full`: `d_IDF1=+0.0261` (`d_IDTP=+35769`), `d_HF1=+0.2189` (`d_hTP=+161`, `d_skip_FP=-211`, `d_wrong_FP=-147`, `d_samecam_reentry_TP=+89`)
- `cams16 em_full - em_gatea_full`: `d_IDF1=+0.0499` (`d_IDTP=+124641`), `d_HF1=+0.0030` (`d_hTP=+131`, `d_skip_FP=+218`, `d_wrong_FP=+185`, `d_samecam_reentry_TP=-6`)
- `cams16 em_plain - em_gatea_plain`: `d_IDF1=+0.0287` (`d_IDTP=+71813`), `d_HF1=-0.0483` (`d_hTP=-59`, `d_skip_FP=+455`, `d_wrong_FP=+126`, `d_samecam_reentry_TP=+0`)
- `cams16 cho_bonus_plain - cho`: `d_IDF1=+0.0547` (`d_IDTP=+136785`), `d_HF1=-0.1371` (`d_hTP=+16`, `d_skip_FP=+753`, `d_wrong_FP=+1511`, `d_samecam_reentry_TP=+0`)
- `cams16 em_full - a01_full`: `d_IDF1=+0.0272` (`d_IDTP=+67995`), `d_HF1=+0.1488` (`d_hTP=+442`, `d_skip_FP=-223`, `d_wrong_FP=+68`, `d_samecam_reentry_TP=+30`)

## 3. Table C.3 Clock-Reach Fix & Frame-0 Ties (`R2`, `R11`)
- `cams16 base full`: `admitted_true_dir_ratio_of_means=0.9805` (`admitted_either=0.9805`, `n_rows=6`)
- `cams16 base plain`: `admitted_true_dir_ratio_of_means=0.5631` (`admitted_either=0.5631`, `n_rows=6`)
- `cams16 base MIXED_BUG_ALL`: `admitted_true_dir_ratio_of_means=0.7718` (`admitted_either=0.7718`, `n_rows=12`)
- `s14 cams16`: `h_gt=1107`, `overlap_le_0=471`, `sim_entry=15`, `frame0_ties=13` (`all_frame0_cross=2026`)
- `s14 cams11`: `h_gt=406`, `overlap_le_0=5`, `sim_entry=0`, `frame0_ties=0` (`all_frame0_cross=325`)
- `s17 cams16`: `h_gt=1069`, `overlap_le_0=480`, `sim_entry=16`, `frame0_ties=14` (`all_frame0_cross=1879`)
- `s17 cams11`: `h_gt=417`, `overlap_le_0=16`, `sim_entry=0`, `frame0_ties=0` (`all_frame0_cross=545`)
- `s19 cams16`: `h_gt=800`, `overlap_le_0=379`, `sim_entry=28`, `frame0_ties=27` (`all_frame0_cross=2619`)
- `s19 cams11`: `h_gt=314`, `overlap_le_0=3`, `sim_entry=0`, `frame0_ties=0` (`all_frame0_cross=606`)

## 4. `s17` GT Cleaning Counterfactual Sensitivity (`R8`)
- `cams16 v2_drop_losers a01_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams16 v2_drop_losers em_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams16 v2_drop_losers em_gatea_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams11 v2_drop_losers a01_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams11 v2_drop_losers em_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams11 v2_drop_losers em_gatea_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams16 v2_keep_both_nonignore a01_full`: `d_IDF1=-0.000406`, `d_HF1=+0.000000`
- `cams16 v2_keep_both_nonignore em_full`: `d_IDF1=-0.000437`, `d_HF1=+0.000000`
- `cams16 v2_keep_both_nonignore em_gatea_full`: `d_IDF1=-0.000413`, `d_HF1=+0.000000`
- `cams11 v2_keep_both_nonignore a01_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams11 v2_keep_both_nonignore em_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams11 v2_keep_both_nonignore em_gatea_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams16 v2_area_first_dedup a01_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams16 v2_area_first_dedup em_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams16 v2_area_first_dedup em_gatea_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams11 v2_area_first_dedup a01_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams11 v2_area_first_dedup em_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`
- `cams11 v2_area_first_dedup em_gatea_full`: `d_IDF1=+0.000000`, `d_HF1=+0.000000`

## 5. Stage-3 2x2 Discordant McNemar & Adversarial `unsure` Bounds (`R9`)
- `pooled em_bonus_full vs a01_full`: `A\B=45S/27D/9U` (`st2=6`), `B\A=28S/33D/7U` (`st2=10`), `both=14` (`st2=9`), `dTP=+17` (`p=0.06037`, adv `[+10, +26]`), `dFP=-6` (`p=0.519`, adv `[-13, +3]`)
- `pooled em_gatea_full vs a01_full`: `A\B=48S/39D/14U` (`st2=9`), `B\A=31S/33D/7U` (`st2=12`), `both=11` (`st2=7`), `dTP=+17` (`p=0.07116`, adv `[+10, +31]`), `dFP=+6` (`p=0.556`, adv `[-1, +20]`)
- `pooled em_gatea_full vs em_bonus_full`: `A\B=8S/18D/8U` (`st2=3`), `B\A=8S/6D/3U` (`st2=2`), `both=78` (`st2=13`), `dTP=+0` (`p=1`, adv `[-3, +8]`), `dFP=+12` (`p=0.02266`, adv `[+9, +20]`)
- `pooled em_bonus_full vs em_gatea_full`: `A\B=8S/6D/3U` (`st2=2`), `B\A=8S/18D/8U` (`st2=3`), `both=78` (`st2=13`), `dTP=+0` (`p=1`, adv `[-8, +3]`), `dFP=-12` (`p=0.02266`, adv `[-20, -9]`)
