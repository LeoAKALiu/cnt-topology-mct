# Stage-3 Pre-Specified Evaluation Specification (`site-study-v1`)

> **Pre-specification date**: 2026-11-28 (frozen **before** reading any empirical site graphs, human pair verdicts, or evaluation outputs in Stage-3).  
> **Upstream anchors**: `PLAN_next_20261116.md` §3.3 (steps 3–4), §5.1 (items 2–3), §5.3 (item 3); `configs/m4.yaml` (`m4-v5`); `configs/m3_oracle.yaml` (`m3-oracle-v7`); `reports/site_precheck_spec_20261119.md` (`site-precheck-v1`).

---

## 1. Purpose, Scope, and Scientific Boundary

1. **Purpose**: Evaluate whether the frozen unsupervised topology inference methods from MTMMC (`EM` ours `full`/`plain`, `Cho 2019` `1.0 s` / `3.0 s`, `Lin 2024` `all`) and the two cross-camera association usages (`additive` bonus prior vs `gate` / `gatea` hard gating vs `A01` appearance-only baseline) transfer to real-world multi-camera construction sites under **zero target-site identity labels**.
2. **Evaluated Construction Sites (`site_dataset_v1`, cleaned post-Stage-2 `keep == True` tracklets on unified `5.0 FPS` grid)**:
   - **`suhexi`** (`suhexi_20231216`, `2023-12-16 16:07:10–16:37:00`, `29.83 min`): `8` ground cameras (`L32858634` wall cam and `7` tower/hook cams excluded prior to Stage-2); `505` cleaned `keep == True` tracklets; empirical lower-bound reference: `11` undirected / `16` directed edges (`17/28` zero-same pairs, `1` isolated cam `L32858679`).
   - **`jinan_ch`** (`jinan_20231031`, `2023-10-31 08:00:00–09:00:00`, `60.00 min`): `10` outdoor construction cameras (`ch26, ch27` indoor non-PPE office cams excluded prior to Stage-2); `2,330` cleaned `keep == True` tracklets; empirical lower-bound reference: `7` undirected / `8` directed edges (`38/45` zero-same pairs, `1` isolated cam `ch14`).
   - **`xian`** (`xian_20231218`, Plan B isolated high-workface specificity control, `2023-12-18 08:00:10–08:30:00`, `29.83 min`): `7` steady cameras; `461` cleaned `keep == True` tracklets; empirical lower-bound reference: `1` overlap undirected/directed edge (`AF5939247 <-> J72304719` at `dt = -0.6 s`) and **`20/21` confirmed zero-transition camera pairs**.
3. **Strict Boundary vs Confirmatory MTMMC Claims**:
   - Construction-site results are external real-site evaluations (`PLAN_next_20261116.md` §3.3, Tier 甲 minimal identity evidence) kept strictly separate from the confirmatory `m4-v5` MTMMC `s14/s17/s19` verdicts.
   - No full-scene `IDF1` or full-scene tracklet recall is claimed on construction sites (no exhaustive global person ID annotation exists).
   - MTMMC tune files (`s10, s11, s13, s16, s18, s20`) from `m4-pred-v1` may be read ONLY to compute the unlabeled negative-control false-match tail distribution `q_mtmmc(tau)` (with SHA-256 verification against `reports/m4_pred_frontend_files_m4-pred-v1.csv`). MTMMC test scenes (`s14, s17, s19`) MUST NEVER be opened.
   - `src/`, tracked `scripts/m*.py`, and `configs/` remain untouched (`git diff --quiet 4a3f458 -- src scripts configs`).

---

## 2. Exact Port of `m4-v5` to the `5.0 FPS` Site Schema

1. **Time & Frame Mapping**:
   - `tracklets_<cam>.csv` uses unified wall-clock grid slots (`5.0 FPS`, `GRID_DT_S = 0.200 s`).
   - Map `f_start = int(g_start)`, `f_end = int(g_end)`, `FPS = 5.0`, satisfying `(f_end - f_start) / 5.0 == t1 - t0`.
2. **Coordinate Mapping (`cnt.nodes` vs `cnt.lin`)**:
   - `cnt.nodes.fit` and `cnt.nodes.label` take box centers `sx, sy, ex, ey` in pixels verbatim.
   - `cnt.lin.high_conf` expects normalized image coordinates `[0, 1]` (`entry_xn, entry_yn, exit_xn, exit_yn`), whereas `extract_workers.py` stores pixel foot points `entry_fx, entry_fy, exit_fx, exit_fy`. Convert via `entry_xn = entry_fx / img_w`, `entry_yn = entry_fy / img_h`, `exit_xn = exit_fx / img_w`, `exit_yn = exit_fy / img_h`, reading `(img_w, img_h)` from `done_<cam>.json`.
3. **FPS-Parameterized Ports**:
   - `cnt.cho.infer`, `cnt.lin.infer`, `cnt.assoc.{fit, gate, scores, associate}`, and `cnt.infer.candidates` already accept `fps` explicitly.
   - Implement `topo_at_fps(..., fps)`, `em_fit_at_fps(..., fps)`, and `em_scores_at_fps(..., fps)` matching `scripts/m2_reference_topology.topo` and `scripts/m4_em.{fit, scores}` bit-for-bit when `fps = 23` (asserted in `--selftest`).

---

## 3. Pre-Specified Zero-Label Parameter Regimes

All parameters below are derived **strictly without reading any site labels, verified pair verdicts, or empirical adjacency graphs**. Calibration outputs are written to disk **before** empirical reference files are opened.

### 3.1 Regime `F`: Frozen Factory Transfer (`m4-v5` `cams11`; appendix `F16` = `cams16`)
- Applies `configs/m4.yaml` `cams11` (and `m3_oracle.yaml`) constants verbatim at `FPS = 5.0`, because the 3 site networks contain `7, 8, 10 <= 11` active cameras (`cams16` is logged as secondary `F16` in CSV).
- `Cho`: `theta_sim = 0.45`, `T_s = 24.0`, `sigma_unit_s = 60.0`, `bin_s = 1.0`, `theta_conf = 0.4`, `R = 95`, `n_min = 3`, `max_iter = 10`, `min_score = 0.45`. `Chow`: same with `bin_s = 3.0`, `min_score = 0.50`.
- `Lin all`: every ordered pair `(A, B)`, `dur_min_s = 5.0`, `disp_min = 0.0`, `pre_dist = 0.20`, `kde_bw_s = 5.0`, `var_unit_s = 60.0`, `alpha = 0.7`, `beta = 0.3`, `gamma = 0.1`, `eps = 0.5`, `rho = 0.001`, `n_min = 3`, `min_score = 0.80`.
- `EM full`: `reentry = True`, `overlap = True`, `e0_overlap = False`, `signed_share = 0.0`, `min_trans_signed = 3`, `min_trans = 3`, `p_min = 0.05`, `k = 2`, `w_p = 0.5`, `w_t = 0.5`, `s0 = 0.80`, `lam = 0.20`, `n_iter = 0`, `min_score = 0.90`.
- `EM plain`: `reentry = False`, `overlap = False`, `min_trans = 3`, `p_min = 0.05`, `k = 2`, `s0 = 0.75`, `lam = 0.10`, `n_iter = 0`, `min_score = 0.85`.
- Control rows (`cams11`): `a01_full (0.85)`, `a01_plain (0.80)`, `em_gate_full (alpha=0.60, 0.60)`, `em_gate_plain (alpha=0.60, 0.65)`, `em_gatea_full (alpha=0.90, 0.75)`, `em_gatea_plain (alpha=0.95, 0.75)`, plus `cho_bonus_*`, `chow_bonus_*`, `lin_all_bonus_*`.

### 3.2 Regime `S`: Unlabeled Site-Scale Calibration (Primary Stage-3 Regime)
Designed before inspecting site GT to address three known physical/domain differences between indoor MTMMC (`~95 min`, `23 FPS`, diverse indoor clothing) and outdoor construction sites (`30–60 min`, `5 FPS`, uniform reflective PPE):

1. **Same-Camera Negative-Control Cosine Quantile Transfer (`site-precheck-v1` rule)**:
   - On the 6 MTMMC tune scenes of `m4-pred-v1`, collect all same-camera tracklet pairs overlapping by `>= 2.0 s` (`N = 155,563` pairs), giving continuous tail share `q_mtmmc(tau) = P(cos_neg,mtmmc >= tau)`.
   - On each target site `d`, collect unlabeled same-camera overlapping (`>= 2.0 s`) tracklet pair cosines `N_d` from the cleaned `keep == True` tracklets.
   - Define the clamped equal-FPR calibration map:
     `tau_site,d(tau) = clamp(quantile(N_d, 1.0 - q_mtmmc(tau)), lo=tau, hi=0.95)`
     (monotonic upward adjustment only; never loosens thresholds below MTMMC).
   - Map every cosine threshold identically across methods:
     - `EM s0`: `s0_site = tau_site,d(s0)` (`0.80` for `full`, `0.75` for `plain`).
     - `Lin pre_dist`: `pre_dist_site = 1.0 - tau_site,d(1.0 - 0.20) = 1.0 - tau_site,d(0.80)`.
     - `Cho theta_sim` and `cho/chow min_score`: using `Cho`'s exact monotone bijection `S_cho = exp(-sqrt(2 - 2*cos))` <=> `cos(S) = 1.0 - 0.5 * (-ln S)^2`, set `S_site(S) = exp(-sqrt(2 - 2 * tau_site,d(cos(S))))`.
     - `A01 min_score`: `tau_a01_site(sn) = tau_site,d(min_score_a01,sn)` (`0.85` `full`, `0.80` `plain`).
     - Define shift `Delta_tau(d, sn) = tau_a01_site(sn) - min_score_a01,sn >= 0`:
       - All `bonus` rows (`cos + lam * g`, including `em_bonus_*`, `cho_bonus_*`, `chow_bonus_*`, `lin_all_bonus_*`): `min_score_site = min(0.98, min_score_mtmmc + Delta_tau(d, sn))`.
       - All `gate`/`gatea` rows (`alpha * cos + (1 - alpha) * Aff_st`): `min_score_site = min(0.95, min_score_mtmmc + alpha * Delta_tau(d, sn))`.

2. **Outdoor Physical Transit Horizon (`T_h = 180.0 s`)**:
   - Scale physical time horizons to outdoor inter-camera walking times across construction yards: `T_s = 180.0`, `sigma_unit_s = 180.0`, `var_unit_s = 180.0`.
   - In `EM` E0 pseudo-labeling (`em_fit` `E0` only), cross-camera candidates are bounded to `gap_s <= 180.0` (`-15.0 <= gap_s <= 180.0` when `overlap=True`, `0.0 < gap_s <= 180.0` when `overlap=False`; same-camera re-entry also `<= 180.0`). In `Lin` prematch, retain positive cross-camera pairs with `0.0 < gap_s <= 180.0`.
   - In downstream cross-camera association (`a01`, `em_bonus`, `em_gate`, `em_gatea`, competitor `bonus`), evaluate standard unbounded candidate temporal reach (`fs > fe` / `fs > fs`) as primary so comparison against `Regime F` isolates prior & threshold effects cleanly, and also log a horizon-bounded `a01_win180_full` sensitivity row in CSV.

3. **Single-Window Sample-Size & Edge Stabilization**:
   - **Per-camera GMM zone cap** applied uniformly to `EM`, `Cho`, and `Lin`: `K_max(cam) = min(4, max(1, floor(N_ep(cam) / 60)))` where `N_ep(cam) = 2 * N_tracks(cam)` is the number of entry/exit endpoints on camera `cam` (prevents 10-component BIC fragmentation on sparse cameras in a 30–60 min recording).
   - **Duration-scaled transition floor** applied uniformly to `EM min_trans`, `Cho n_min`, and `Lin n_min`: `n_min(D_min) = max(2, round(3 * D_min / 60))` (`2` on 30-min `suhexi`/`xian`; `3` on 60-min `jinan_ch`).
   - **Signed overlap guard on `EM full`**: `e0_overlap = False`, `signed_share = 0.25`, `min_trans_signed = max(3, n_min + 1)` (`3` on 30-min `suhexi`/`xian`; `4` on 60-min `jinan_ch`) to prevent isolated overlapping false detections from inducing spurious signed edges.

---

## 4. Evaluation Protocols & Metrics

1. **Whole-Window Unsupervised (`W`, primary)** vs **2-Fold Temporal Cross-Fit (`CF2`, diagnostic sensitivity)**:
   - Under `W`, zones + topology are inferred from the unlabeled recording `[site_tr]` and applied to associate `[site_tr]`.
   - Under `CF2`, the recording is split at its temporal midpoint `f_mid = 0.5 * (g_min + g_max)`: half 1 (`f_end <= f_mid`) learns zones+topology to associate half 2 (`f_end > f_mid`), and half 2 learns zones+topology to associate half 1; predicted cross-camera links `(a, b)` internal to each evaluation half are pooled to verify whether out-of-sample learning alters triad ranking.
2. **Topology Metrics** (scored against `camera_adjacency_empirical_{site}.json` with self-edges removed, per `m4_run.py`):
   - `undir_p, undir_r, undir_f1, undir_tp, undir_fp, undir_fn` against empirical `undirected_edges` (`n_same >= 1`).
   - `rec_ge2_recall`: recall on recurrent empirical corridors (`n_same >= 2`).
   - `dir_p, dir_r, dir_f1` against empirical `directed_edges`.
   - **`xian` specificity control**: `xian_null_fp` (undirected false edges predicted among the `20` confirmed zero-transition camera pairs of `xian_20231218`) and `xian_specificity = 1 - xian_null_fp / 20`.
   - **Transit-time window alignment**: fraction of shared inferred-and-empirical edges whose `[lo, hi]` window contains empirical `dt_median_s` (`med_in_win`) and median absolute center offset `|0.5*(lo + hi) - dt_median_s|` (evaluated via `EM`/`Cho` windows and peak-scaled `Lin` `0.5`-level support).
3. **Association & Disagreement Verification (`PLAN_next_20261116.md` §3.3 step 4)**:
   - For each association arm `M`, extract consecutive cross-camera hand-off pairs `P(M) = cnt.evaluate._adjacent_pairs(tr, 'pid', cams)`, keyed canonically by unordered pair `frozenset({tracklet_a, tracklet_b})` for human identity truth (`same` / `diff` / `unsure`).
   - For any ordered pair `(A, B)`, the exact link-level identity differences satisfy:
     - `Delta_TP(A - B) = TP(P(A) \ P(B)) - TP(P(B) \ P(A))`
     - `Delta_FP(A - B) = FP(P(A) \ P(B)) - FP(P(B) \ P(A))`
   - **Primary disagreement triad**: `{a01_full, em_bonus_full, em_gatea_full}` under `Regime S` (`W`). Collect the union of all unordered cross-camera links where the three arms do not agree unanimously.
   - **Reuse of pre-Stage-3 human verdicts**: Any disagreement pair already present in `verified_transitions_{suhexi,jinan_ch,xian}.json` (`438` pairs) inherits its existing verdict (`stage2_preverified`) and is excluded from redundant re-labeling.
   - **Sample sizing & blinding for remaining unseen disagreement pairs**:
     - If total unseen disagreement pairs across all 3 sites `<= 200`, include **100% census** in `review_stage3_disagreements.html`.
     - If `> 200`, take 100% census on sites with `<= 60` unseen pairs and draw uniform simple random sample without replacement (`seed = 20261128`) from larger sites to cap total manual checks at `200`, estimating population counts via Horvitz–Thompson weights `N_site / n_sampled` with Wald 95% CIs.
     - **Strict blinding**: `review_stage3_disagreements.html` shuffles pair order per site (`seed = 20261128`) and omits all method identifiers, scores, and prediction memberships from HTML/DOM/JS payload. Report three `unsure` sensitivity treatments (`known_only`, `strict_unsure_as_diff`, `lenient_unsure_as_same`).

---

## 5. Pre-Specified Limitations
1. Empirical reference graphs reflect a lower bound on true inter-camera corridors derived from `438` stratified human-verified candidate pairs rather than exhaustive pixel-to-pixel multi-camera ID labeling; unverified extra edges could include genuine rare corridors missed during candidate selection (hence `xian`'s `20`-null-pair specificity control and Stage-3 disagreement checks are reported alongside edge P/R/F1).
2. No global `IDF1` can be computed without site-wide ground-truth IDs; association comparison is rigorously restricted to consecutive cross-camera hand-off precision/TP/FP differences (`Delta_TP`, `Delta_FP`).
3. Upstream tracklets come from `YOLO11l + ByteTrack` at `5.0 FPS` cleaned via Stage-2 intra-camera sequence pruning (`120` tracks edited, `66` non-worker tracks dropped), which improves intra-camera purity over raw ByteTrack and is fixed identically before all Stage-3 runs.
4. `site_dataset_v1` camera groups have `7–10` cameras and `30–60 min` windows on outdoor sites with `100%` uniform PPE, whereas `MTMMC` `m4-v5` was tuned on indoor factory recordings (`~95 min`, `23 FPS`, `11/16` cameras).
