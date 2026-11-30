# Appendices

These in-text appendices summarize terminology mappings (`Appendix A`), predicted-front-end diagnostics (`Tier T`), post-hoc robustness test controls (`Tier R`), and external construction-site transfer equations, diagnostics, and unblinded checks (`Appendix B`, `Tier L`). Detailed archival tables appear in `Supplementary Material S1–S8`.

## Appendix A. Terminology Crosswalk, Predicted-Front-End Diagnostics, and Post-Hoc Robustness Controls

> **Evidence levels**: Tables A.1 provides archive code mapping; Tables A.2–A.3 report Tier T predicted-front-end diagnostics (`YOLO11l + ByteTrack`, six MTMMC tune scenes); Table A.4 summarizes Tier R post-hoc robustness test controls (evaluated on the frozen MTMMC GT front end). None modifies the Tier C verdicts in Section 5.

### Table A.1. Manuscript-to-archive method and protocol crosswalk

| Manuscript label | Archive row / comparison code | Definition and role |
|---|---|---|
| Zero association | `a00` | Within-camera tracklets kept distinct; zero cross-camera links (`IDF1` floor). |
| Appearance-only baseline (A01) | `a01_full`, `a01_plain` | Cosine appearance similarity only (`λ = 0`, no topology or time prior). |
| Learned + additive prior | `em_full`, `em_plain`, `em_bonus` | EM-inferred topology + soft additive KDE/histogram prior (`s + λ π`, full $\mathcal{C}_{\mathrm{all}}$). |
| Learned + tuned window gate | `em_gatea_full`, `em_gatea_plain` | EM topology with hard window gate and α-weighted prior inside window (`α = 0.90` full, `0.95` plain). |
| Learned + fixed gate (α = 0.6) | `em_gate_full`, `em_gate_plain` | Pre-specified α = 0.60 window gate (`Tier D` co-reported rows). |
| Learned + pure gate (α = 1.0) | `em_puregate_full`, `em_puregate_plain` | Window-only candidate restriction without inside-window prior bonus (`Tier R` control). |
| Window-tuned gate (Delta-1) | `em_gatea_tunedwin_*`, `em_gatea_bmatch_*` | Jointly selected window `(K_w, min_tr, min_pct, w_p, w_t)` and 140-cell budget match (`Tier R`). |
| Opponents (`Cho 1.0 s / 3 s`, `Lin all / GT`) | `cho`, `chow`, `lin_all`, `lin_gt` (`_bonus` for additive) | Unlabelled topology baselines under native scoring or additive scoring on their fitted topology. |
| Oracle topology | `oracle_bonus_*`, `oracle_gatea_*` | Ground-truth-fitted transition topology (`Claims 3a–3b` reference). |
| Protocols (`full` / `plain`) | `_full`, `_plain` | `full` retains same-camera re-entry and zero-gap overlap pairs; `plain` excludes both. |

### Table A.2. Primary contrasts on the predicted tracklet front end (`YOLO11l + ByteTrack`, six tune scenes; Tier T)

| Cell | Contrast | GT front end (`F`) | Predicted, frozen (`F`) | Predicted, reselected `τ` (`R1`) | Predicted, joint reselection (`R2`) |
|---|---|---|---|---|---|
| cams11 full | Learned + additive − A01 | +0.0257 (larger) | −0.0147 (smaller [switch]) | −0.0008 (not separated) | +0.0050 (not separated) |
| cams11 full | Learned + tuned gate − A01 | +0.0220 (not separated) | −0.0247 (smaller) | −0.0280 (smaller) | −0.0268 (smaller) |
| cams11 full | Learned + additive − learned + tuned gate | +0.0038 (not separated) | +0.0100 (larger) | +0.0271 (larger) | +0.0318 (larger) |
| cams11 full | Oracle + additive − oracle + tuned gate | −0.0159 (smaller) | +0.0035 (not separated) | +0.0088 (not separated) | +0.0270 (larger) |
| cams11 full | Learned + additive − Cho (1.0 s) + additive | +0.0066 (not separated) | −0.0193 (smaller) | −0.0022 (not separated) | — |
| cams11 full | Learned + additive − Lin all + additive | +0.0146 (not separated) | −0.0178 (smaller) | +0.0029 (larger, below 0.010) | — |
| cams11 full | Learned + additive − Lin GT-masked + additive | +0.0109 (not separated) | −0.0184 (smaller) | +0.0039 (not separated) | — |
| cams11 full | Oracle + additive − A01 | +0.1034 (larger) | +0.0048 (not separated) | +0.0042 (not separated) | +0.0189 (larger) |
| cams11 full | Learned + additive − oracle + additive | −0.0776 (smaller) | −0.0195 (smaller) | −0.0050 (not separated) | −0.0139 (smaller) |
| cams11 plain | Learned + additive − A01 | +0.0026 (larger, below 0.010) | −0.0061 (smaller, below 0.010 [switch]) | +0.0006 (not separated) | +0.0001 (not separated) |
| cams11 plain | Learned + tuned gate − A01 | −0.0211 (smaller) | −0.0260 (smaller) | −0.0260 (smaller) | −0.0275 (smaller) |
| cams11 plain | Learned + additive − learned + tuned gate | +0.0236 (larger) | +0.0199 (larger) | +0.0266 (larger) | +0.0276 (larger) |
| cams11 plain | Oracle + additive − oracle + tuned gate | +0.0095 (larger, below 0.010) | +0.0163 (larger) | +0.0168 (larger) | +0.0256 (larger) |
| cams11 plain | Learned + additive − Cho (1.0 s) + additive | −0.0014 (not separated) | −0.0051 (smaller, below 0.010) | +0.0016 (not separated) | — |
| cams11 plain | Learned + additive − Lin all + additive | −0.0018 (not separated) | −0.0091 (smaller, below 0.010) | −0.0024 (not separated) | — |
| cams11 plain | Learned + additive − Lin GT-masked + additive | −0.0019 (not separated) | −0.0103 (smaller) | −0.0036 (smaller, below 0.010) | — |
| cams11 plain | Oracle + additive − A01 | +0.0307 (larger) | −0.0053 (smaller, below 0.010 [switch]) | −0.0024 (smaller, below 0.010) | +0.0044 (larger, below 0.010) |
| cams11 plain | Learned + additive − oracle + additive | −0.0281 (smaller) | −0.0008 (not separated) | +0.0030 (larger, below 0.010) | −0.0043 (smaller, below 0.010) |
| cams16 full | Learned + additive − A01 | +0.0516 (larger) | +0.0161 (larger) | +0.00998 (larger, below 0.010) | +0.0061 (not separated) |
| cams16 full | Learned + tuned gate − A01 | −0.0078 (not separated) | −0.0332 (smaller) | −0.0483 (smaller) | −0.0467 (smaller) |
| cams16 full | Learned + additive − learned + tuned gate | +0.0594 (larger) | +0.0494 (larger) | +0.0583 (larger) | +0.0528 (larger) |
| cams16 full | Oracle + additive − oracle + tuned gate | +0.0273 (larger) | +0.0429 (larger) | +0.0602 (larger) | +0.0537 (larger) |
| cams16 full | Learned + additive − Cho (1.0 s) + additive | +0.0237 (larger) | +0.0121 (larger) | +0.0103 (larger) | — |
| cams16 full | Learned + additive − Lin all + additive | +0.0413 (larger) | +0.0134 (larger) | +0.0122 (larger) | — |
| cams16 full | Learned + additive − Lin GT-masked + additive | +0.0437 (larger) | +0.0126 (larger) | +0.0112 (larger) | — |
| cams16 full | Oracle + additive − A01 | +0.0654 (larger) | +0.0255 (larger) | +0.0226 (larger) | +0.0226 (larger) |
| cams16 full | Learned + additive − oracle + additive | −0.0138 (smaller) | −0.0094 (smaller, below 0.010) | −0.0126 (smaller) | −0.0165 (smaller) |
| cams16 plain | Learned + additive − A01 | +0.0213 (larger) | −0.0082 (smaller, below 0.010 [switch]) | −0.0009 (not separated) | +0.0002 (not separated) |
| cams16 plain | Learned + tuned gate − A01 | −0.0061 (not separated) | −0.0333 (smaller) | −0.0363 (smaller) | −0.0329 (smaller) |
| cams16 plain | Learned + additive − learned + tuned gate | +0.0274 (larger) | +0.0251 (larger) | +0.0354 (larger) | +0.0331 (larger) |
| cams16 plain | Oracle + additive − oracle + tuned gate | +0.0466 (larger) | +0.0300 (larger) | +0.0287 (larger) | +0.0369 (larger) |
| cams16 plain | Learned + additive − Cho (1.0 s) + additive | +0.0152 (larger) | −0.0072 (smaller, below 0.010 [switch]) | +0.0002 (not separated) | — |
| cams16 plain | Learned + additive − Lin all + additive | +0.0214 (larger) | −0.0078 (smaller, below 0.010 [switch]) | −0.0005 (not separated) | — |
| cams16 plain | Learned + additive − Lin GT-masked + additive | +0.0209 (larger) | −0.0097 (smaller, below 0.010 [switch]) | −0.0024 (not separated) | — |
| cams16 plain | Oracle + additive − A01 | +0.0222 (larger) | −0.0023 (smaller, below 0.010 [switch]) | −0.0023 (smaller, below 0.010) | +0.0051 (larger, below 0.010) |
| cams16 plain | Learned + additive − oracle + additive | −0.0009 (not separated) | −0.0059 (smaller, below 0.010) | +0.0014 (larger, below 0.010) | −0.0049 (smaller, below 0.010) |

*Note:* `[switch]` marks the eight frozen contrasts (`F`) that switched from `larger` on GT tracklets to `smaller` on predicted tracklets (seven of eight have magnitude below `0.010`). `R1` reselects the acceptance threshold via nested leave-one-scene-out; `R2` jointly reselects threshold and prior weight (`—`: not run for opponent rows; `1a` under `R2` uses the `R1` threshold of `A01`). Differences under `full` include same-camera re-entry links and carry duplicate GT credit upper bounds of `0.010–0.031` across tune scenes.

### Table A.3. Predicted-front-end error channels and short-tracklet filtering bridge (six tune scenes; Tier T)

| Camera set | Front end / split | Negative `p98` | Pos. cosine mean (pure / mixed) | Purity: pure / mixed / unmapped | Adjacent neg.-`Δt` share | Short `<46` f share (`unmapped` rate) | Filtered `1a` (`Filter_len46`, `full` / `plain`) |
|---|---|---:|---|---|---|---|---|
| cams16 | GT tracklets (tune mean) | 0.8904 | 0.8298 / — | 1.000 / 0.000 / 0.000 | 0.437 | — | Baseline reference |
| cams16 | Predicted tracklets (tune mean) | 0.8797 | 0.7734 / 0.8006 | 0.178 / 0.534 / 0.289 | 0.398 (pure) / 0.471 (mixed) | 0.212 (0.527) | +0.0175 / −0.0066 |
| cams11 | GT tracklets (tune mean) | 0.8928 | 0.8097 / — | 1.000 / 0.000 / 0.000 | 0.012 | — | Baseline reference |
| cams11 | Predicted tracklets (tune mean) | 0.8822 | 0.7527 / 0.7780 | 0.155 / 0.512 / 0.334 | 0.009 (pure) / 0.033 (mixed) | 0.222 (0.580) | −0.0128 / −0.0133 |

### Table A.4. Summary of post-hoc robustness test controls on MTMMC (GT tracklets; Tier R)

| Control family | Cell | Comparison | Point diff (`30 s` `95%` BCa CI) | Scenes pos (`B = 10,000` / `LOSO-10`) | Reading |
|---|---|---|---:|---:|---|
| Pure gate (`α = 1.0`) | cams11 | Learned additive − pure gate (full) | +0.0022 ([−0.0160, +0.0223]) | 2/3 | interval contains 0 |
| Pure gate (`α = 1.0`) | cams11 | Learned additive − pure gate (plain) | +0.0250 ([+0.0081, +0.0435]) | 3/3 | higher |
| Pure gate (`α = 1.0`) | cams16 | Learned additive − pure gate (full) | +0.0490 ([+0.0372, +0.0622]) | 3/3 | higher |
| Pure gate (`α = 1.0`) | cams16 | Learned additive − pure gate (plain) | +0.0291 ([+0.0135, +0.0452]) | 3/3 | higher |
| Symmetric `V` (`Add−Gate`) | cams11 | Additive(`V_add`) − tuned gate(`V_gate`, full) | −0.0048 ([−0.0205, +0.0102]) | 1/3 | interval contains 0 |
| Symmetric `V` (`Add−Gate`) | cams16 | Additive(`V_add`) − tuned gate(`V_gate`, full) | +0.0418 ([+0.0231, +0.0620]) | 3/3 | higher |
| Equal budget (`140` cells) | cams11 | Learned additive (140-cell) − A01 (full) | +0.0025 ([−0.0154, +0.0222]) | 2/3 | interval contains 0 |
| Equal budget (`140` cells) | cams16 | Learned additive (140-cell) − A01 (full) | +0.0225 ([+0.0103, +0.0356]) | 3/3 | higher |
| `Delta-1` window-tuned gate | cams11 | Learned additive − tuned-window gate (full) | −0.0096 ([−0.0229, +0.0037]) | 1/3 | mixed scenes, interval contains 0 |
| `Delta-1` window-tuned gate | cams16 | Learned additive − tuned-window gate (full) | +0.0236 ([+0.0086, +0.0384]) | 3/3 | higher |
| `Delta-2` `2×2` main effects | cams16 | Candidate expansion (`C_all − C_win`, full) | +0.0402 ([+0.0317, +0.0494]) | 3/3 | higher |
| `Delta-2` `2×2` main effects | cams16 | Score form (`additive − convex`, fixed `C`, full) | +0.0096 ([+0.0010, +0.0177]) | 3/3 | higher |
| `Delta-4` `LOSO-10` (10 scenes) | cams11 | LOSO-10: Learned additive (140) − A01 (full) | +0.0124 ([+0.0054, +0.0199]) | 9/10 | Wilcoxon p = 0.0059 |
| `Delta-4` `LOSO-10` (10 scenes) | cams16 | LOSO-10: Learned additive (140) − A01 (full) | +0.0464 ([+0.0334, +0.0604]) | 10/10 | Wilcoxon p = 0.0020 |
| `Delta-4` `LOSO-10` (10 scenes) | cams11 | LOSO-10: Learned additive (140) − window-tuned gate (full) | +0.0140 ([−0.0021, +0.0304]) | 7/10 | Wilcoxon p = 0.1055 |
| `Delta-4` `LOSO-10` (10 scenes) | cams16 | LOSO-10: Learned additive (140) − window-tuned gate (full) | +0.0278 ([+0.0128, +0.0402]) | 9/10 | Wilcoxon p = 0.0098 |
| `Delta-4` `LOSO-10` (10 scenes) | cams11 | LOSO-10: Learned additive (140) − window-tuned gate (plain) | +0.0190 ([+0.0143, +0.0247]) | 10/10 | Wilcoxon p = 0.0020 |
| `Delta-4` `LOSO-10` (10 scenes) | cams16 | LOSO-10: Learned additive (140) − window-tuned gate (plain) | +0.0108 ([+0.0048, +0.0161]) | 9/10 | Wilcoxon p = 0.0195 |

## Appendix B. Construction-Site Exploratory Study: Transfer Equations, Diagnostics, and Unblinded Checks

> **Evidence level**: Tier L (external exploratory construction-site study across 3 sites and 25 active cameras; no target-site identity labels used in topology learning, calibration, or association; not confirmatory). Both regimes start from MTMMC tune values selected on labelled scenes of that single network (`N = 155,563` MTMMC predicted-front-end negative pairs used as false-positive anchor).

### B.1 Unlabelled transfer equations (`Regime S`) and self-edge isolation (`Section 7`)

1. **Unlabelled quantile transfer (`Regime S`)**: Let $\mathcal{N}_d$ be the empirical cosine distribution of temporally overlapping ($\ge 2\text{ s}$) same-camera tracklet pairs on site $d$ (necessarily distinct workers; $615 / 5{,}498 / 467$ pairs on `site-SH / site-JN / site-XA`), and let $q_{\mathrm{MTMMC}}(\tau)$ be the tail exceedance rate of $\tau$ on the $N = 155{,}563$ MTMMC negative pairs. The calibrated site threshold is $\tau_{\mathrm{site}, d}(\tau) = \mathrm{clip}\!(Q_{\mathcal{N}_d}(1 - q_{\mathrm{MTMMC}}(\tau)),\; \tau,\; 0.95)$, giving shift $\Delta\tau_d = \tau_{\mathrm{site}, d}(0.85) - 0.85$ (`full`) or $\tau_{\mathrm{site}, d}(0.80) - 0.80$ (`plain`). `A01` adopts $\tau_{\mathrm{site}, d}$ directly; additive-prior arms and `Lin all` shift their MTMMC acceptance threshold by $+\Delta\tau_d$ (capped at `0.98`); `α`-gate arms shift by $+\alpha\,\Delta\tau_d$ (capped at `0.95`); and `Cho` thresholds map through Cho’s score transform.
2. **Outdoor horizon and EM guard**: Under `Regime S`, the E0 outdoor horizon is set to `180 s`, per-camera outgoing degree is capped at $K_{\max}(\mathrm{cam}) = 3$, minimum signed transitions per edge at `3`, minimum directional sample at $n_{\min} = 8$, and EM restarts when `self_edge_share >= 0.25`. For the self-edge isolation control (`em_full_iso`), self-edges are zeroed inside the column-stochastic normalization denominator so only cross-camera edges compete during association prior scoring.
3. **Protocol contrast (`W` vs `CF2`)**: The whole-window protocol (`W`) learns topology and performs association over the full site recording; the two-fold temporal cross-fit (`CF2`) splits the recording chronologically into halves, fits topology on one half, and evaluates association on the held-out half.

### Table B.1. Active 25-camera clock alignment, same-camera negative pairs, and `Regime S` cluster bootstrap CIs (`B = 5,000` over cameras)

| Site | Active cams ($G$) | Cleaned `keep` tracklets | Duration (min) | Wall-clock coverage min–max (`%`) | Median grid error min–max (ms) | Same-cam neg pairs (95% cluster CI) | Observed `tau_site (0.75 / 0.80 / 0.85)` | `95%` cluster CI on `tau_site(0.85)` |
|---|---:|---:|---:|---|---|---|---|---|
| `site-SH` | 8 | 505 | 29.83 | 99.77–100.00 | 9.7–59.5 | 615 ([835, 1,291]) | 0.8433 / 0.8813 / 0.9098 | [0.9034, 0.9255] |
| `site-JN` | 10 | 2,330 | 60.00 | 45.19–93.74 | 9.8–20.0 | 5,498 ([9,052, 10,491]) | 0.7837 / 0.8376 / 0.8867 | [0.8907, 0.9071] |
| `site-XA` | 7 | 461 | 29.83 | 36.51–100.00 | 6.7–14.2 | 467 ([559, 840]) | 0.7999 / 0.8631 / 0.9093 | [0.9152, 0.9500] |

*Note:* Cluster bootstrap resamples the $G \in \{8, 10, 7\}$ cameras with replacement (`B = 5,000`); when an observed site percentile falls slightly below the bootstrap `95%` lower percentile (`site-JN` and `site-XA`), this reflects finite-$G$ resampling with replacement over duplicated camera self-pairs rather than bias in calibration.

### Table B.2. Stage-1 raw vs Stage-2 cleaned baseline, `precise_face_ensemble_v4` ReID invariance, and `60–300 s` horizon sweep (`Regime S / W`)

| Site | Check / Variant | Tracklets (`keep`) | `em_full` undir F1 / spec | `A01` / `Add` / `Gate` links | Extra metric (`self_cos` / `Jaccard` vs raw / known TP:FP) |
|---|---|---:|---|---|---|
| `site-SH` | Stage-1 raw tracklets (unedited) | 511 | 0.533 / 1.000 | 43 / 76 / 85 | neg pairs = 640, self edges = 21 |
| `site-SH` | Stage-2 cleaned tracklets | 505 | 0.625 / 1.000 | 56 / 81 / 88 | neg pairs = 615, self edges = 24 |
| `site-SH` | De-ID shift (`5pt_yunet` vs raw) | 505 | 0.625 / 1.000 | 56 / 79 / 90 | self cos = 0.9979; Jaccard (Add/Gate) = 0.756/0.636 |
| `site-SH` | De-ID shift (`precise_face_ensemble_v4` vs raw) | 505 | 0.625 / 1.000 | 61 / 77 / 84 | self cos = 0.9968; Jaccard (Add/Gate) = 0.625/0.673 |
| `site-SH` | Physical horizon $T = 60\text{ s}$ | — | 0.625 / 1.000 | 56 / 57 / 64 | recall = 0.455 |
| `site-SH` | Physical horizon $T = 120\text{ s}$ | — | 0.625 / 1.000 | 56 / 75 / 82 | recall = 0.455 |
| `site-SH` | Physical horizon $T = 240\text{ s}$ | — | 0.625 / 1.000 | 56 / 87 / 93 | recall = 0.455 |
| `site-SH` | Physical horizon $T = 300\text{ s}$ | — | 0.625 / 1.000 | 56 / 90 / 97 | recall = 0.455 |
| `site-JN` | Stage-1 raw tracklets (unedited) | 2,389 | 0.000 / 0.921 | 27 / 14 / 24 | neg pairs = 5,710, self edges = 51 |
| `site-JN` | Stage-2 cleaned tracklets | 2,330 | 0.000 / 0.895 | 25 / 14 / 24 | neg pairs = 5,498, self edges = 52 |
| `site-JN` | De-ID shift (`5pt_yunet` vs raw) | 2,330 | 0.000 / 0.921 | 22 / 7 / 15 | self cos = 0.9935; Jaccard (Add/Gate) = 0.167/0.308 |
| `site-JN` | De-ID shift (`precise_face_ensemble_v4` vs raw) | 2,330 | 0.000 / 0.895 | 24 / 12 / 25 | self cos = 0.9978; Jaccard (Add/Gate) = 0.357/0.517 |
| `site-JN` | Physical horizon $T = 60\text{ s}$ | — | 0.000 / 0.947 | 25 / 8 / 12 | recall = 0.000 |
| `site-JN` | Physical horizon $T = 120\text{ s}$ | — | 0.000 / 0.921 | 25 / 11 / 24 | recall = 0.000 |
| `site-JN` | Physical horizon $T = 240\text{ s}$ | — | 0.000 / 0.921 | 25 / 12 / 22 | recall = 0.000 |
| `site-JN` | Physical horizon $T = 300\text{ s}$ | — | 0.000 / 0.921 | 25 / 10 / 10 | recall = 0.000 |
| `site-XA` | Stage-1 raw tracklets (unedited) | 462 | 0.000 / 1.000 | 1 / 0 / 0 | neg pairs = 473, self edges = 20 |
| `site-XA` | Stage-2 cleaned tracklets | 461 | 0.000 / 1.000 | 1 / 0 / 0 | neg pairs = 467, self edges = 21 |
| `site-XA` | De-ID shift (`5pt_yunet` vs raw) | 461 | 0.000 / 1.000 | 0 / 0 / 0 | self cos = 0.9966; Jaccard (Add/Gate) = 1.000/1.000 |
| `site-XA` | De-ID shift (`precise_face_ensemble_v4` vs raw) | 461 | 0.000 / 1.000 | 0 / 0 / 0 | self cos = 0.9991; Jaccard (Add/Gate) = 1.000/1.000 |
| `site-XA` | Physical horizon $T = 60\text{ s}$ | — | 0.000 / 0.950 | 1 / 3 / 3 | recall = 0.000 |
| `site-XA` | Physical horizon $T = 120\text{ s}$ | — | 0.000 / 0.950 | 1 / 2 / 1 | recall = 0.000 |
| `site-XA` | Physical horizon $T = 240\text{ s}$ | — | 0.000 / 1.000 | 1 / 0 / 0 | recall = 0.000 |
| `site-XA` | Physical horizon $T = 300\text{ s}$ | — | 0.000 / 0.950 | 1 / 1 / 2 | recall = 0.000 |

### Table B.3. Additional site sensitivity controls: self-edge isolation (`em_full_iso`), pure gate (`α = 1.0`), `a01_win180`, threshold-matched additive, `CF2` cross-fit, and post-hoc crop pruning (`29` tracklets)

| Site | Control / Protocol | Arm | Undir F1 / Spec (topo) | Cross-cam links | Resolved known TP / FP (unsure; unseen) |
|---|---|---|---:|---:|---|
| `site-SH` | `Regime S / W` | A01 (180 s horizon, full) | 0.625 / 1.000 | 34 | 28 / 4 (0 unsure; 2 unseen) |
| `site-SH` | `Regime S / W` | Learned + pure gate (α = 1.00, full) | 0.625 / 1.000 | 25 | 23 / 2 (0 unsure; 0 unseen) |
| `site-SH` | `Regime S / W` | Learned + threshold-matched additive (full) | 0.625 / 1.000 | 105 | 68 / 30 (4 unsure; 3 unseen) |
| `site-SH` | `Regime S / W` | em_bonus_full_iso | 0.625 / 1.000 | 85 | 59 / 25 (1 unsure; 0 unseen) |
| `site-SH` | `Regime S / W` | em_gatea_full_iso | 0.625 / 1.000 | 94 | 61 / 29 (1 unsure; 3 unseen) |
| `site-SH` | `Regime S / CF2` (2-fold split) | A01 (full) | — | 41 | see `Supplementary S8` |
| `site-SH` | `Regime S / CF2` (2-fold split) | Learned + additive (full) | — | 54 | see `Supplementary S8` |
| `site-SH` | `Regime S / CF2` (2-fold split) | Learned + tuned gate (α = 0.90, full) | — | 66 | see `Supplementary S8` |
| `site-SH` | Post-hoc crop pruning (`24` tr, `72` crops) | Learned `full` / `plain` (`after`) | 0.625 / 1.000 (`plain`: 0.600 / 0.824) | `A01/Add/Gate` = 57/87/101 | pooled `known_only` ΔTP/ΔFP = `+21 / −8` (`Add−A01`), `+28 / +4` (`Gate−A01`), `−7 / −12` (`Add−Gate`; `0` unseen) |
| `site-JN` | `Regime S / W` | A01 (180 s horizon, full) | 0.000 / 0.895 | 5 | 1 / 2 (2 unsure; 0 unseen) |
| `site-JN` | `Regime S / W` | Learned + pure gate (α = 1.00, full) | 0.000 / 0.895 | 0 | 0 / 0 (0 unsure; 0 unseen) |
| `site-JN` | `Regime S / W` | Learned + threshold-matched additive (full) | 0.000 / 0.895 | 45 | 1 / 25 (17 unsure; 2 unseen) |
| `site-JN` | `Regime S / W` | em_bonus_full_iso | 0.000 / 0.868 | 59 | 0 / 25 (29 unsure; 5 unseen) |
| `site-JN` | `Regime S / W` | em_gatea_full_iso | 0.000 / 0.868 | 74 | 1 / 32 (32 unsure; 9 unseen) |
| `site-JN` | `Regime S / CF2` (2-fold split) | A01 (full) | — | 14 | see `Supplementary S8` |
| `site-JN` | `Regime S / CF2` (2-fold split) | Learned + additive (full) | — | 3 | see `Supplementary S8` |
| `site-JN` | `Regime S / CF2` (2-fold split) | Learned + tuned gate (α = 0.90, full) | — | 5 | see `Supplementary S8` |
| `site-JN` | Post-hoc crop pruning (`5` tr, `5` crops) | Learned `full` / `plain` (`after`) | 0.000 / 0.895 (`plain`: 0.190 / 0.684) | `A01/Add/Gate` = 25/13/24 | pooled `known_only` ΔTP/ΔFP = `+21 / −8` (`Add−A01`), `+28 / +4` (`Gate−A01`), `−7 / −12` (`Add−Gate`; `0` unseen) |
| `site-XA` | `Regime S / W` | A01 (180 s horizon, full) | 0.000 / 1.000 | 1 | 0 / 1 (0 unsure; 0 unseen) |
| `site-XA` | `Regime S / W` | Learned + pure gate (α = 1.00, full) | 0.000 / 1.000 | 0 | 0 / 0 (0 unsure; 0 unseen) |
| `site-XA` | `Regime S / W` | Learned + threshold-matched additive (full) | 0.000 / 1.000 | 2 | 0 / 2 (0 unsure; 0 unseen) |
| `site-XA` | `Regime S / W` | em_bonus_full_iso | 0.000 / 1.000 | 0 | 0 / 0 (0 unsure; 0 unseen) |
| `site-XA` | `Regime S / W` | em_gatea_full_iso | 0.000 / 1.000 | 0 | 0 / 0 (0 unsure; 0 unseen) |
| `site-XA` | `Regime S / CF2` (2-fold split) | A01 (full) | — | 1 | see `Supplementary S8` |
| `site-XA` | `Regime S / CF2` (2-fold split) | Learned + additive (full) | — | 0 | see `Supplementary S8` |
| `site-XA` | `Regime S / CF2` (2-fold split) | Learned + tuned gate (α = 0.90, full) | — | 0 | see `Supplementary S8` |
| `site-XA` | Post-hoc crop pruning (`0` tr, `0` crops) | Learned `full` / `plain` (`after`) | 0.000 / 1.000 (`plain`: 0.333 / 0.800) | `A01/Add/Gate` = 1/0/0 | pooled `known_only` ΔTP/ΔFP = `+21 / −8` (`Add−A01`), `+28 / +4` (`Gate−A01`), `−7 / −12` (`Add−Gate`; `0` unseen) |

*Note (post-hoc crop pruning)*: Re-running after deleting `77` background-contaminated crops from `29` tracklets spotted during blinded review changes `site-SH` learned `plain` undirected F1 from `0.667` to `0.600`. With all `35`, `41`, and `34` newly induced disagreements resolved in the supplementary blinded audit (`0` unseen), pooled `known_only` differences stand at `+21 / −8` (`Add−A01`, `p_TP = 0.0170`), `+28 / +4` (`Gate−A01`, `p_TP = 0.0018`), and `−7 / −12` (`Add−Gate`, `p_FP = 0.0576`; strict `−7 / −18`, `p_FP = 0.0096`; Table B.4).

### Table B.4. Stage-3 `2×2` discordant McNemar tests, `K`-matched / threshold-matched controls, and post-pruning blinded resolutions

| Scope | Contrast / Stage | Treatment / Matching | Discordant (`only A` / `only B`, unseen) | `ΔTP` (`95%` 5-min CI; jack SE) | `ΔFP` (`95%` 5-min CI; jack SE) | Exact McNemar `p_TP` / `p_FP` |
|---|---|---|---:|---|---|---|
| Pooled: Learned + add − tuned gate | `em_bonus_full` − `em_gatea_full` | Stage-2 (`known_only`, `95 vs 112`) | 17 / 34 (0) | +0 ([−5.0, +6.0]; SE 4.00) | −12 ([−22.0, −3.0]; SE 5.33) | 1.0000 / 0.0227 |
| Pooled: Learned + add − A01 | `em_bonus_full` − `a01_full` | Stage-2 (`known_only`, `95 vs 82`) | 81 / 68 (0) | +17 ([+1.0, +32.0]; SE 24.40) | −6 ([−28.0, +15.0]; SE 9.85) | 0.0604 / 0.5190 |
| Pooled: Learned + gate − A01 | `em_gatea_full` − `a01_full` | Stage-2 (`known_only`, `112 vs 82`) | 101 / 71 (0) | +17 ([+4.0, +30.0]; SE 22.21) | +6 ([−19.0, +30.0]; SE 15.03) | 0.0712 / 0.5560 |
| `site-SH`: Learned + add − tuned gate | `em_bonus_full` − `em_gatea_full` | Stage-2 (`known_only`, `81 vs 88`) | 13 / 20 (0) | +0 ([−5.0, +6.0]; SE 3.79) | −7 ([−14.0, −2.0]; SE 4.66) | 1.0000 / 0.1185 |
| `site-JN`: Learned + add − tuned gate | `em_bonus_full` − `em_gatea_full` | Stage-2 (`known_only`, `14 vs 24`) | 4 / 14 (0) | +0 ([+0.0, +0.0]; SE 0.00) | −5 ([−12.0, +1.0]; SE 1.89) | 1.0000 / 0.1797 |
| Pooled: `Add_K(Gate) − Gate` | `em_bonus_k_gate_full` − `em_gatea_full` | Stage-2 `K`-matched (`112 vs 112`) | 25 / 25 (0) | +1 ([−2.0, +4.0]; SE 4.12) | +0 ([−5.0, +5.0]; SE 1.90) | 1.0000 / 1.0000 |
| Pooled: `Add − Gate_K(Add)` | `em_bonus_full` − `em_gatea_k_add_full` | Stage-2 `K`-matched (`95 vs 95`) | 21 / 21 (0) | +3 ([−2.0, +8.0]; SE 3.48) | −4 ([−17.0, +6.0]; SE 4.77) | 0.5811 / 0.5235 |
| `site-SH`: `Add_K(Gate) − Gate` | `em_bonus_k_gate_full` − `em_gatea_full` | Stage-2 `K`-matched (`88 vs 88`) | 14 / 14 (0) | +1 ([−2.0, +4.0]; SE 3.88) | −1 ([−4.0, +2.0]; SE 0.80) | 1.0000 / 1.0000 |
| `site-JN`: `Add_K(Gate) − Gate` | `em_bonus_k_gate_full` − `em_gatea_full` | Stage-2 `K`-matched (`24 vs 24`) | 11 / 11 (0) | +0 ([+0.0, +0.0]; SE 0.00) | +1 ([−2.0, +4.0]; SE 1.50) | 1.0000 / 1.0000 |
| Pooled: `Add_matched − Gate` | `em_bonus_matched_full` − `em_gatea_full` | Stage-2 threshold-matched (`152 vs 112`) | 80 / 40 (5) | +11 ([+5.0, +17.0]; SE 5.42) | +17 ([+6.0, +27.0]; SE 4.83) | 0.0347 / 0.0430 |
| Pooled: `Add_iso − Gate_iso` | `em_bonus_full_iso` − `em_gatea_full_iso` | Stage-2 self-isolated (`144 vs 168`) | 36 / 60 (17) | −3 ([−10.0, +5.0]; SE 4.04) | −11 ([−27.0, +2.0]; SE 4.34) | 0.5078 / 0.1608 |
| Pooled: `Add_iso,K − Gate_iso` | `em_bonus_iso_k_gateiso_full` − `em_gatea_full_iso` | Stage-2 `K`-matched isolated (`169 vs 168`) | 60 / 59 (12) | −2 ([−7.0, +5.0]; SE 1.85) | +11 ([−3.0, +23.0]; SE 6.49) | 0.7744 / 0.2215 |
| `site-SH`: `Add_iso,K − Gate_iso` | `em_bonus_iso_k_gateiso_full` − `em_gatea_full_iso` | Stage-2 `K`-matched isolated (`94 vs 94`) | 20 / 20 (3) | −2 ([−8.0, +4.0]; SE 1.60) | +2 ([−4.0, +7.0]; SE 0.98) | 0.7744 / 0.8238 |
| Pooled: Post-pruning `Add − A01` | `em_bonus_full` − `a01_full` | Stage-3 post-pruning (`known_only`) | 83 / 66 (0) | +21 ([+6.0, +37.0]; SE 26.15) | −8 ([−33.0, +19.0]; SE 8.08) | 0.0170 / 0.3742 |
| Pooled: Post-pruning `Gate − A01` | `em_gatea_full` − `a01_full` | Stage-3 post-pruning (`known_only`) | 107 / 65 (0) | +28 ([+11.0, +45.0]; SE 30.01) | +4 ([−19.0, +26.0]; SE 11.00) | 0.0018 / 0.7275 |
| Pooled: Post-pruning `Add − Gate` | `em_bonus_full` − `em_gatea_full` | Stage-3 post-pruning (`known_only`) | 18 / 43 (0) | −7 ([−10.0, −4.0]; SE 3.47) | −12 ([−21.0, −2.0]; SE 2.67) | 0.1435 / 0.0576 |
| Pooled: Post-pruning `Add − Gate` | `em_bonus_full` − `em_gatea_full` | Stage-3 post-pruning (`strict`) | 18 / 43 (0) | −7 ([−10.0, −4.0]; SE 3.47) | −18 ([−31.0, −5.0]; SE 4.42) | 0.1435 / 0.0096 |
| Pooled: Post-pruning `Add_K(Gate) − Gate` | `em_bonus_k_gate_full` − `em_gatea_full` | Stage-3 `K`-matched (`125 vs 125`) | 32 / 32 (0) | +0 ([−4.0, +4.0]; SE 1.35) | +4 ([−3.0, +12.0]; SE 3.10) | 1.0000 / 0.6076 |

- **Blinded supplementary verification summary (`285` new pairs + `30` re-test)**: Resolved `55/55` `postclean_triad_disc` (`17` same, `35` different, `3` unsure), `85/85` `kmatched_disc` (`6` same, `52` different, `27` unsure; yielding `0` unseen in both `K`-matched pooled contrasts), `112` `new_arm_disc` (`12` same, `76` different, `24` unsure), `3/3` remaining `agreed_triad` (`2` same, `1` different; total unanimous triad precision `10/11` Stage-2 and `15/16` post-pruning), and `30` stratified `unlinked_high_cos` candidates out of $N = 7,261$ (`1` same, `19` different, `10` unsure; Horvitz–Thompson $\widehat{N}_{\mathrm{same}} = 205.8$, `2.83%`, SE `205.3`, 95% CI `[0.0, 608.2]`).
- **Intra-rater repeatability audit**: Across `30` blinded re-sampled pairs (`15` prior-same, `15` prior-different), exact agreement was `96.7%` (`29/30`; Cohen’s $\kappa = 0.933$; `15/15` prior-same and `14/15` prior-different reproduced).
- **Face-redaction 120-crop human visual audit (`precise_face_ensemble_v4`)**: Across `120` stratified crops (`40` per site), identifiable face leaks were `0/120` (`0.00%`, Wilson `95%` CI `[0.00%, 3.10%]`; `0/30` visible-face leaks = `[0.00%, 11.35%]`), misplaced non-face blurs were `0/120` (`0.00%`, CI `[0.00%, 3.10%]`), with `21` fully masked (`12 / 4 / 5` on `site-SH / site-JN / site-XA`), `9` minor non-identifiable edge exposure (`5 / 3 / 1`), and `90` rear/no-visible-face crops left unblurred (`23 / 33 / 34`).
