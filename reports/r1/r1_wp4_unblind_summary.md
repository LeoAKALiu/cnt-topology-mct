# WP4 Unblinding & Post-Audit Resolution Summary (`2026-11-30 07:09:23`)

## 1. Intra-Rater Repeatability (`30` blinded re-tested pairs)
- Exact agreement: `29/30` (`96.67%`), Cohen's $\kappa = 0.9333$ (matrix: `{'same->same': 15, 'diff->same': 1, 'diff->diff': 14}`).

## 2. 120-Crop De-Identification Visual Audit (`precise_face_ensemble_v4`)
- Pooled (`n = 120`): `miss_identifiable = 0/120` (`0.00%`, Wilson 95% CI `[0.0, 3.1]%`; `0/30` visible faces = `[0.0, 11.35]%`); `misplaced_nonface = 0/120`; `pass_masked = 21`, `minor_edge_nonidentifiable = 9`, `no_visible_head = 90`.

## 3. Unanimous Triad & Unlinked High-Cosine Horvitz-Thompson Audit
- Supplement `agreed_triad` (`site-SH`, `3` previously unaudited links): `2 same, 1 diff` (stage-2 unanimous total `10/11` same, `1` diff; post-pruning `15/16` same, `1` diff).
- Unlinked high-cosine candidates (`N = 7,261`, sampled `n = 30`): `1 same, 19 diff, 10 unsure`; HT $\widehat{N}_{\mathrm{same}} = 205.80$ (`2.83%`, SE `205.30`, CI `[0.0, 608.2]`).

## 4. Resolved Pooled Contrasts (`known_only`)
- `stage2_cleaned` | `em_bonus_full - em_gatea_full` (`unseen=0`, `unsure=11`): `ΔTP = +0` (`[-5.0, +6.0]`, SE `4.00`, `p=1.0000`), `ΔFP = -12` (`[-22.0, -3.0]`, SE `5.33`, `p=0.0227`)
- `stage2_cleaned` | `em_bonus_k_gate_full - em_gatea_full` (`unseen=0`, `unsure=13`): `ΔTP = +1` (`[-2.0, +4.0]`, SE `4.12`, `p=1.0000`), `ΔFP = +0` (`[-5.0, +5.0]`, SE `1.90`, `p=1.0000`)
- `stage2_cleaned` | `em_bonus_full - em_gatea_k_add_full` (`unseen=0`, `unsure=7`): `ΔTP = +3` (`[-2.0, +8.0]`, SE `3.48`, `p=0.5811`), `ΔFP = -4` (`[-17.0, +6.0]`, SE `4.77`, `p=0.5235`)
- `stage2_cleaned` | `em_bonus_matched_full - em_gatea_full` (`unseen=5`, `unsure=29`): `ΔTP = +11` (`[+5.0, +17.0]`, SE `5.42`, `p=0.0347`), `ΔFP = +17` (`[+6.0, +27.0]`, SE `4.83`, `p=0.0430`)
- `stage2_cleaned` | `em_bonus_full - a01_full` (`unseen=0`, `unsure=16`): `ΔTP = +17` (`[+1.0, +32.0]`, SE `24.40`, `p=0.0604`), `ΔFP = -6` (`[-28.0, +15.0]`, SE `9.85`, `p=0.5190`)
- `stage2_cleaned` | `em_gatea_full - a01_full` (`unseen=0`, `unsure=21`): `ΔTP = +17` (`[+4.0, +30.0]`, SE `22.21`, `p=0.0712`), `ΔFP = +6` (`[-19.0, +30.0]`, SE `15.03`, `p=0.5560`)
- `stage2_cleaned` | `em_bonus_full_iso - em_gatea_full_iso` (`unseen=17`, `unsure=19`): `ΔTP = -3` (`[-10.0, +5.0]`, SE `4.04`, `p=0.5078`), `ΔFP = -11` (`[-27.0, +2.0]`, SE `4.34`, `p=0.1608`)
- `stage2_cleaned` | `em_bonus_iso_k_gateiso_full - em_gatea_full_iso` (`unseen=12`, `unsure=28`): `ΔTP = -2` (`[-7.0, +5.0]`, SE `1.85`, `p=0.7744`), `ΔFP = +11` (`[-3.0, +23.0]`, SE `6.49`, `p=0.2215`)
- `stage3_postclean` | `em_bonus_full - a01_full` (`unseen=0`, `unsure=16`): `ΔTP = +21` (`[+6.0, +37.0]`, SE `26.15`, `p=0.0170`), `ΔFP = -8` (`[-33.0, +19.0]`, SE `8.08`, `p=0.3742`)
- `stage3_postclean` | `em_gatea_full - a01_full` (`unseen=0`, `unsure=22`): `ΔTP = +28` (`[+11.0, +45.0]`, SE `30.01`, `p=0.0018`), `ΔFP = +4` (`[-19.0, +26.0]`, SE `11.00`, `p=0.7275`)
- `stage3_postclean` | `em_bonus_full - em_gatea_full` (`unseen=0`, `unsure=10`): `ΔTP = -7` (`[-10.0, -4.0]`, SE `3.47`, `p=0.1435`), `ΔFP = -12` (`[-21.0, -2.0]`, SE `2.67`, `p=0.0576`)
- `stage3_postclean` | `em_bonus_k_gate_full - em_gatea_full` (`unseen=0`, `unsure=14`): `ΔTP = +0` (`[-4.0, +4.0]`, SE `1.35`, `p=1.0000`), `ΔFP = +4` (`[-3.0, +12.0]`, SE `3.10`, `p=0.6076`)
