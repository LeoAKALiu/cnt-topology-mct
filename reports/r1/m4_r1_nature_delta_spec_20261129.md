# MTMMC Second-Review Delta Controls Specification (`m4-r1-nature-delta-v1`, 2026-11-29)

> **Evidence Tier**: `R` (*Peer-review post-hoc test controls*; Author Decision 5 — Option A, *Automation in Construction*).  
> **Freeze Invariant**: Primary results `m4-v5` (`4a3f458`) and tracked `src/`, `scripts/m*.py`, `configs/` remain untouched (`git diff --quiet 4a3f458 -- src scripts configs` = `0`).

## 1. Selection & Inference Protocol
- **Hyperparameter Selection**: Strictly on the 6 `tune` scenes (`s10, s11, s13, s16, s18, s20`, leave-one-tune-scene-out unlabeled history of `5` scenes) maximizing 6-scene mean global `IDF1` (`1e-12` tolerance, breaking ties toward smaller complexity parameter `alpha`/`lam`/`k`/`1/p_min`, then smaller `min_score`).
- **Single-Pass Evaluation (`Delta-1`, `Delta-2`, `Delta-3`)**: `dev` (`s01`) and `test` (`s14, s17, s19`) with topology fitted on all 6 `tune` scenes; `B = 10,000` (`SEED = 0`) 30s paired block bootstrap (`idf1_fixed` and `handoff_f1`).
- **Reference Parity Gate**: Frozen `m4-v5` baselines (`a01_{full,plain}`, `em_{full,plain}`, `em_gatea_{full,plain}`, `oracle_bonus_{full,plain}`, `oracle_gatea_{full,plain}`) recomputed in pipeline must match `reports/m4_test_m4-v5.csv` within `< 1e-12`.

## 2. Delta-1: Gate Window Width (`k`) & Edge-Admission (`min_trans`, `p_min`) Joint Tuning (`R1-M1`, `S4`)
- **Grids**:
  - `K_GRID = [1.5, 2.0, 2.5, 3.0, 4.0, 6.0]`
  - `ADM_GRID = [(2, 0.02), (3, 0.05), (5, 0.10)]`
  - `ALPHA_7 = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]`
  - `GRID = [0.00, 0.05, ..., 0.95]` (`20` thresholds for `gate` / `cWin` / `A01`)
  - `GRID_BONUS = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]` (`6` thresholds matching `m4_controls.py` `GRID_BONUS` domain, preventing dense degenerate `<0.70` clustering on `sAdd` / `A01` in `LOSO-10`); `GRID_SCONV_ALL = [0.35, 0.40, ..., 0.95]` (`13` thresholds covering `>= 0.70 * alpha` for `C_all x sConv`).
- **Arms**:
  1. `em_gatea_bmatch_{full,plain}`: Tuned on `V_gate` EM final trajectory pairs strictly within the additive budget (`<= 1,056` cells `full`: `10` `(k, mt, pm)` configs × `5` `alpha in [0.6, 0.8, 0.9, 0.95, 1.0]` × `20` `min_score` = `1,000` cells; `<= 297` cells `plain`: `7` `(k, mt, pm)` configs × `2` `alpha in [0.8, 0.9]` × `20` `min_score` = `280` cells).
  2. `em_gatea_tunedwin_{full,plain}`: Unrestricted `6 × 3 × 7 × 20 = 2,520`-cell sweep on `V_gate` trajectory pairs.
  3. `em_gatea_infitwin_{full,plain}`: `k in [2.0, 3.0, 4.0]` × `(mt, pm) in [(2, 0.02), (3, 0.05)]` applied inside iterative EM fitting (`m4_em.fit`) itself × `ALPHA_7 × 20 = 840` cells.
  4. `oracle_gatea_tunedwin_{full,plain}` (`2,520` cells) and `oracle_bonus_tunedwin_{full,plain}` (`6 × 3 × 5 × 20 = 1,800` cells) on Oracle GT pairs (`signed_share = 0.0`, `min_trans_signed = mt`).

## 3. Delta-2: Exact `2×2` Candidate Set × Score Form Ablation (`R2-M3`, `S1`)
- Crosses `Candidate Set ∈ {All A01 (C_all), Window-only (C_win)}` × `Score Form ∈ {Additive s + lam*g (sAdd), Convex alpha*s + (1-alpha)*g (sConv)}` on frozen `em` and `oracle` topologies (`cams11, cams16` × `full, plain`).
  - `sAdd`: `lam ∈ [0.05, 0.1, 0.2, 0.3, 0.5]` × `20` `min_score` (`100` cells).
  - `sConv`: `alpha ∈ [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]` × `20` `min_score` (`140` cells).

## 4. Delta-3: `(w_p, w_t)` Sensitivity, `IDTP` Within/Cross Decomposition, & Out-of-Window Recall (`R1-m6`, `R1-M2`, `R2-M2`, `R3-M2`, `R3-M7`)
- `(w_p, w_t) ∈ [(0.0, 1.0), (0.25, 0.75), (0.5, 0.5), (0.75, 0.25), (1.0, 0.0)]` on frozen `em` & `oracle` topologies.
- Exact `IDTP` partition into `idtp_a00`, `d_idtp_within` (same-camera connected components only), and `d_idtp_cross` (`idtp_total - idtp_within_only`), plus cross-camera headroom `IDF1` and out-of-window vs in-window vs missing-edge realized GT hand-off recall (exact adjacent & trajectory-connected) and worker-hour rates.

## 5. Delta-4: `10`-Scene Nested Leave-One-Scene-Out Cross-Validation (`LOSO-10`, `R1-M3`, `S6`)
- Outer loop over all `10` labelled MTMMC factory scenes (`s01, s10, s11, s13, s14, s16, s17, s18, s19, s20`). For each outer held-out scene `s_eval`, inner `3`-fold CV (`6` history scenes, `3` validation scenes per fold) over the remaining `9` scenes picks hyperparameters for `a01`, `em_b140`, `em_gatea_b140`, `em_gatea_win`, `oracle_bonus`, and `oracle_gatea`; topologies are refitted on all `9` scenes `H_9` and evaluated once on `s_eval`.
- Scene-level inference reports `B = 10,000` (`SEED = 0`) scene-cluster bootstrap 95% CIs (`N = 10`), exact two-sided binomial sign test, and Wilcoxon signed-rank p-values.
