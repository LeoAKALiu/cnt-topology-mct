# MTMMC Peer-Review Post-Hoc Controls Specification (`m4-r1-controls-v1`, 2026-11-28)

> **Evidence Tier**: `R` (*Peer-review post-hoc test controls*; Author Decision 1 Option A).  
> **Non-interference Lock**: Frozen primary results `m4-v5` (`4a3f458`) and `src/`, `scripts/`, `configs/` remain untouched (`git diff --quiet 4a3f458 -- src scripts configs` = `0`). These controls are reported separately from the pre-registered confirmatory Section 5 suite.

## 1. Selection & Evaluation Protocol
- **Training / Hyperparameter Selection Split**: Strictly the 6 `tune` scenes (`s10, s11, s13, s16, s18, s20`) with leave-one-scene-out unlabeled history (`5` other `tune` scenes).
- **Deterministic Tie-Break**: Maximize 6-scene mean `IDF1` (`1e-12` tolerance), breaking ties toward smaller complexity/prior parameter (`alpha`, `lam`), then smaller `min_score` (matching `m4_sym_select_analysis.py`).
- **Evaluation Split**: Single-pass frozen evaluation of selected `(param, min_score)` on:
  - `dev`: `s01` (unlabeled history = all 6 `tune` scenes)
  - `test`: `s14, s17, s19` (unlabeled history = all 6 `tune` scenes; pooled `IDF1`, per-scene diffs, and `handoff_f1`)
- **Inference Engine**: Exact `30 s` paired block bootstrap (`B = 10,000`, `SEED = 0`) for `idf1_fixed` and `handoff_f1` with BCa/Basic/Percentile/Studentized 95% CIs against `em_{full,plain}`, `a01_{full,plain}`, and relevant comparator baselines.

## 2. Five Control Families (`cams11` & `cams16` × `full` & `plain`)
1. **Pure Hard Gate `α = 1.0` (`R10`)**:
   - `em_puregate_{full,plain}`, `oracle_puregate_{full,plain}`: frozen `m4.yaml` `em` and `oracle` topologies scored via `assoc.scores(..., alpha=1.0)` (zero `Aff_st` additive weight in score; topology acts strictly as a binary spatio-temporal feasibility mask); `min_score` picked from `GRID` (`0.00..0.95` step `0.05`) on `tune`.
2. **Symmetric Topology Selection `V_gate` vs `V_add` (`R6`)**:
   - Select winning `V_gate` (`usage=='gate'`) and `V_add` (`usage=='add'`) topology configs from `m4_sym_select_grid_m4-sym-v1.csv` per `(camera_set, setting)` maximizing 6-tune-scene mean `IDF1`, then fit those exact configs on the 6-scene `tune` history and evaluate on `dev` (`s01`) and `test` (`s14, s17, s19`) across `Gate(V_gate)`, `Add(V_add)`, `Gate(V_add)`, `Add(V_gate)`.
3. **Equal-Budget `140`-Cell Comparison (`R6`)**:
   - Exact `7 × 20 = 140`-cell budget per method on `tune`: `lam in {0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5}` × `GRID` (`20` `min_score` values) at fixed canonical structural defaults (`em`: `s0=0.80, n_iter=1, e0_overlap=True, signed_share=0.0, min_trans_signed=3`; `cho`: `theta_sim=0.45, T_s=24.0, sigma_unit_s=60.0`, bin `1s` / `3s`; `lin_{all,gt}`: `dur_min_s=2.0, disp_min=0.1, pre_dist=0.2, kde_bw_s=5.0, var_unit_s=60.0`), reported as `ours_b140`, `cho_b140_bonus`, `chow_b140_bonus`, `lin_all_b140_bonus`, `lin_gt_b140_bonus`.
4. **Harmonized `g_ab` Prior Encoding (`R6`)**:
   - `ours_kde_only_{full,plain}`: frozen `em` topology with `(w_p, w_t) = (0.0, 1.0)` (pure normalized KDE density `tau_e(dt)` matching Lin's density prior), tuning `lam in {0.05, 0.1, 0.2, 0.3, 0.5}` × `20` `min_score`.
   - `ours_bin_only_{full,plain}`: frozen `em` topology with binary indicator `1[g_ab > 0]` (matching Cho's binary window bonus), tuning `lam in {0.05, 0.1, 0.2, 0.3, 0.5}` × `20` `min_score`.
5. **Multi-Zone-Pair `Lin` Control (`R6`)**:
   - `lin_{all,gt}_multi` (plain native score) and `lin_{all,gt}_multi_bonus_{full,plain}` (additive `bonus` score): retain **all** `(za, zb)` zone-pairs per inferred camera link with `count >= n_min` rather than keeping only the single modal zone-pair per camera pair, tuning `20` `min_score` (and `lam` for `bonus`) on `tune`.

## 3. Baseline Reference Verification
`em_full`, `em_plain`, `a01_full`, `a01_plain`, `em_gatea_full`, `em_gatea_plain`, `oracle_bonus_{full,plain}`, `cho_bonus_{full,plain}`, `lin_all_bonus_{full,plain}`, `lin_gt_bonus_{full,plain}` are re-verified bit-for-bit (`< 1e-12`) against `reports/m4_test_m4-v5.csv` on `s14, s17, s19`.
