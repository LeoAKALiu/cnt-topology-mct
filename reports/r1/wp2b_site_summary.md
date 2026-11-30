# WP2b + Delta-5/6 Site Dataset De-ID, K-Matched & Extended Summary (`2026-11-29 03:33`)

## 1. Raw vs Cleaned Baseline (`r1_site_raw_vs_cleaned_baseline.csv`)
- `suhexi stage1_raw_unedited`: `n_tracks=511`, `em_full_F1=0.533`, `spec=1.000`, `a01/add/gate=43/76/85`
- `suhexi stage2_cleaned`: `n_tracks=505`, `em_full_F1=0.625`, `spec=1.000`, `a01/add/gate=56/81/88`
- `suhexi stage3_postclean`: `n_tracks=505`, `em_full_F1=0.625`, `spec=1.000`, `a01/add/gate=57/87/101`
- `jinan_ch stage1_raw_unedited`: `n_tracks=2389`, `em_full_F1=0.000`, `spec=0.921`, `a01/add/gate=27/14/24`
- `jinan_ch stage2_cleaned`: `n_tracks=2330`, `em_full_F1=0.000`, `spec=0.895`, `a01/add/gate=25/14/24`
- `jinan_ch stage3_postclean`: `n_tracks=2330`, `em_full_F1=0.000`, `spec=0.895`, `a01/add/gate=25/13/24`
- `xian stage1_raw_unedited`: `n_tracks=462`, `em_full_F1=0.000`, `spec=1.000`, `a01/add/gate=1/0/0`
- `xian stage2_cleaned`: `n_tracks=461`, `em_full_F1=0.000`, `spec=1.000`, `a01/add/gate=1/0/0`
- `xian stage3_postclean`: `n_tracks=461`, `em_full_F1=0.000`, `spec=1.000`, `a01/add/gate=1/0/0`

## 2. Self-Edge Isolation, Pure Gate, Matched Threshold & K-Matched (`stage2_cleaned`)
- `suhexi a01_full` (`ms=0.90982`): `topo_F1=0.625` (`spec=1.000`), `links=56`, `known_TP=35`, `known_FP=16`
- `suhexi a01_win180_full` (`ms=0.90982`): `topo_F1=0.625` (`spec=1.000`), `links=34`, `known_TP=24`, `known_FP=3`
- `suhexi em_bonus_full` (`ms=0.95982`): `topo_F1=0.625` (`spec=1.000`), `links=81`, `known_TP=55`, `known_FP=21`
- `suhexi em_bonus_matched_full` (`ms=0.90982`): `topo_F1=0.625` (`spec=1.000`), `links=105`, `known_TP=62`, `known_FP=14`
- `suhexi em_gatea_full` (`ms=0.803838`): `topo_F1=0.625` (`spec=1.000`), `links=88`, `known_TP=55`, `known_FP=28`
- `suhexi em_puregate_full` (`ms=0.90982`): `topo_F1=0.625` (`spec=1.000`), `links=25`, `known_TP=17`, `known_FP=1`
- `suhexi em_bonus_full_iso` (`ms=0.95982`): `topo_F1=0.625` (`spec=1.000`), `links=85`, `known_TP=55`, `known_FP=19`
- `suhexi em_gatea_full_iso` (`ms=0.803838`): `topo_F1=0.625` (`spec=1.000`), `links=94`, `known_TP=59`, `known_FP=16`
- `suhexi em_bonus_k_gate_full` (`ms=0.940598`): `topo_F1=0.625` (`spec=1.000`), `links=88`, `known_TP=54`, `known_FP=18`
- `suhexi em_gatea_k_add_full` (`ms=0.820731`): `topo_F1=0.625` (`spec=1.000`), `links=81`, `known_TP=51`, `known_FP=18`
- `suhexi em_bonus_iso_k_gateiso_full` (`ms=0.933841`): `topo_F1=0.625` (`spec=1.000`), `links=94`, `known_TP=55`, `known_FP=16`
- `jinan_ch a01_full` (`ms=0.886708`): `topo_F1=0.000` (`spec=0.895`), `links=25`, `known_TP=3`, `known_FP=16`
- `jinan_ch a01_win180_full` (`ms=0.886708`): `topo_F1=0.000` (`spec=0.895`), `links=5`, `known_TP=1`, `known_FP=2`
- `jinan_ch em_bonus_full` (`ms=0.936708`): `topo_F1=0.000` (`spec=0.895`), `links=14`, `known_TP=0`, `known_FP=6`
- `jinan_ch em_bonus_matched_full` (`ms=0.886708`): `topo_F1=0.000` (`spec=0.895`), `links=45`, `known_TP=1`, `known_FP=9`
- `jinan_ch em_gatea_full` (`ms=0.783038`): `topo_F1=0.000` (`spec=0.895`), `links=24`, `known_TP=0`, `known_FP=11`
- `jinan_ch em_puregate_full` (`ms=0.886708`): `topo_F1=0.000` (`spec=0.895`), `links=0`, `known_TP=0`, `known_FP=0`
- `jinan_ch em_bonus_full_iso` (`ms=0.936708`): `topo_F1=0.000` (`spec=0.868`), `links=59`, `known_TP=0`, `known_FP=7`
- `jinan_ch em_gatea_full_iso` (`ms=0.783038`): `topo_F1=0.000` (`spec=0.868`), `links=74`, `known_TP=0`, `known_FP=7`
- `jinan_ch em_bonus_k_gate_full` (`ms=0.911419`): `topo_F1=0.000` (`spec=0.895`), `links=24`, `known_TP=0`, `known_FP=6`
- `jinan_ch em_gatea_k_add_full` (`ms=0.810536`): `topo_F1=0.000` (`spec=0.895`), `links=14`, `known_TP=0`, `known_FP=5`
- `jinan_ch em_bonus_iso_k_gateiso_full` (`ms=0.907645`): `topo_F1=0.000` (`spec=0.868`), `links=75`, `known_TP=0`, `known_FP=8`
- `xian a01_full` (`ms=0.909281`): `topo_F1=0.000` (`spec=1.000`), `links=1`, `known_TP=0`, `known_FP=1`
- `xian a01_win180_full` (`ms=0.909281`): `topo_F1=0.000` (`spec=1.000`), `links=1`, `known_TP=0`, `known_FP=1`
- `xian em_bonus_full` (`ms=0.959281`): `topo_F1=0.000` (`spec=1.000`), `links=0`, `known_TP=0`, `known_FP=0`
- `xian em_bonus_matched_full` (`ms=0.909281`): `topo_F1=0.000` (`spec=1.000`), `links=2`, `known_TP=0`, `known_FP=1`
- `xian em_gatea_full` (`ms=0.803352`): `topo_F1=0.000` (`spec=1.000`), `links=0`, `known_TP=0`, `known_FP=0`
- `xian em_puregate_full` (`ms=0.909281`): `topo_F1=0.000` (`spec=1.000`), `links=0`, `known_TP=0`, `known_FP=0`
- `xian em_bonus_full_iso` (`ms=0.959281`): `topo_F1=0.000` (`spec=1.000`), `links=0`, `known_TP=0`, `known_FP=0`
- `xian em_gatea_full_iso` (`ms=0.803352`): `topo_F1=0.000` (`spec=1.000`), `links=0`, `known_TP=0`, `known_FP=0`
- `xian em_bonus_k_gate_full` (`ms=0.9999`): `topo_F1=0.000` (`spec=1.000`), `links=0`, `known_TP=0`, `known_FP=0`
- `xian em_gatea_k_add_full` (`ms=0.977629`): `topo_F1=0.000` (`spec=1.000`), `links=0`, `known_TP=0`, `known_FP=0`
- `xian em_bonus_iso_k_gateiso_full` (`ms=0.9999`): `topo_F1=0.000` (`spec=1.000`), `links=0`, `known_TP=0`, `known_FP=0`

## 3. Pooled 5-min Block Bootstrap CI & K-Matched Contrasts (`r1_site_kmatched_and_ci.csv`)
- `pooled known_only em_bonus_full vs em_gatea_full` (`unseen=0`): `dTP=+0` (`5m CI [-5.0, +6.0]`, `cam_se=4.00`), `dFP=-12` (`5m CI [-22.0, -3.0]`, `cam_se=5.33`)
- `pooled lenient_unsure_as_same em_bonus_full vs em_gatea_full` (`unseen=0`): `dTP=-5` (`5m CI [-11.0, +2.0]`, `cam_se=5.01`), `dFP=-12` (`5m CI [-22.0, -3.0]`, `cam_se=5.33`)
- `pooled known_only em_bonus_k_gate_full vs em_gatea_full` (`unseen=23`): `dTP=-1` (`5m CI [-4.0, +2.0]`, `cam_se=2.49`), `dFP=-15` (`5m CI [-26.0, -5.0]`, `cam_se=6.18`)
- `pooled lenient_unsure_as_same em_bonus_k_gate_full vs em_gatea_full` (`unseen=23`): `dTP=-8` (`5m CI [-13.0, -3.0]`, `cam_se=3.23`), `dFP=-15` (`5m CI [-26.0, -5.0]`, `cam_se=6.18`)
- `pooled known_only em_bonus_full vs em_gatea_k_add_full` (`unseen=12`): `dTP=+4` (`5m CI [-1.0, +9.0]`, `cam_se=3.97`), `dFP=+4` (`5m CI [-5.0, +14.0]`, `cam_se=3.50`)
- `pooled lenient_unsure_as_same em_bonus_full vs em_gatea_k_add_full` (`unseen=12`): `dTP=+8` (`5m CI [+1.0, +16.0]`, `cam_se=4.18`), `dFP=+4` (`5m CI [-5.0, +14.0]`, `cam_se=3.50`)
- `pooled known_only em_bonus_matched_full vs em_gatea_full` (`unseen=54`): `dTP=+8` (`5m CI [+4.0, +13.0]`, `cam_se=3.75`), `dFP=-15` (`5m CI [-30.0, -2.0]`, `cam_se=10.84`)
- `pooled lenient_unsure_as_same em_bonus_matched_full vs em_gatea_full` (`unseen=54`): `dTP=+3` (`5m CI [-6.0, +11.0]`, `cam_se=6.21`), `dFP=-15` (`5m CI [-30.0, -2.0]`, `cam_se=10.84`)
- `pooled known_only em_bonus_full vs a01_full` (`unseen=0`): `dTP=+17` (`5m CI [+1.0, +32.0]`, `cam_se=24.40`), `dFP=-6` (`5m CI [-28.0, +15.0]`, `cam_se=9.85`)
- `pooled lenient_unsure_as_same em_bonus_full vs a01_full` (`unseen=0`): `dTP=+19` (`5m CI [+0.0, +39.0]`, `cam_se=25.81`), `dFP=-6` (`5m CI [-28.0, +15.0]`, `cam_se=9.85`)
- `pooled known_only em_gatea_full vs a01_full` (`unseen=0`): `dTP=+17` (`5m CI [+4.0, +30.0]`, `cam_se=22.21`), `dFP=+6` (`5m CI [-19.0, +30.0]`, `cam_se=15.03`)
- `pooled lenient_unsure_as_same em_gatea_full vs a01_full` (`unseen=0`): `dTP=+24` (`5m CI [+8.0, +42.0]`, `cam_se=23.77`), `dFP=+6` (`5m CI [-19.0, +30.0]`, `cam_se=15.03`)
- `pooled known_only em_bonus_full_iso vs em_gatea_full_iso` (`unseen=76`): `dTP=-4` (`5m CI [-9.0, +1.0]`, `cam_se=2.75`), `dFP=+3` (`5m CI [-5.0, +11.0]`, `cam_se=4.46`)
- `pooled lenient_unsure_as_same em_bonus_full_iso vs em_gatea_full_iso` (`unseen=76`): `dTP=-5` (`5m CI [-10.0, +0.0]`, `cam_se=2.77`), `dFP=+3` (`5m CI [-5.0, +11.0]`, `cam_se=4.46`)
- `pooled known_only em_bonus_iso_k_gateiso_full vs em_gatea_full_iso` (`unseen=90`): `dTP=-4` (`5m CI [-11.0, +4.0]`, `cam_se=3.15`), `dFP=+1` (`5m CI [-6.0, +7.0]`, `cam_se=2.87`)
- `pooled lenient_unsure_as_same em_bonus_iso_k_gateiso_full vs em_gatea_full_iso` (`unseen=90`): `dTP=-10` (`5m CI [-18.0, -1.0]`, `cam_se=4.11`), `dFP=+1` (`5m CI [-6.0, +7.0]`, `cam_se=2.87`)

## 4. AUD-11 & R3-m9 Diagnostics
- `aud11_check jinan_ch em_plain_F`: `val1=2.0`, `val2=12.0`, `tp=[('ch11', 'ch12'), ('ch13', 'ch22')]; rec2=[]; fp=[('ch02', 'ch12'), ('ch11', 'ch18'), ('ch12', 'ch13'), ('ch12', 'ch14'), ('ch12', 'ch16'), ('ch12', 'ch18'), ('ch12', 'ch22'), ('ch12', 'ch32'), ('ch14', 'ch16'), ('ch14', 'ch22'), ('ch18', 'ch22'), ('ch22', 'ch32')]`
- `aud11_check jinan_ch em_plain_S`: `val1=2.0`, `val2=12.0`, `tp=[('ch11', 'ch12'), ('ch11', 'ch16')]; rec2=[('ch11', 'ch16')]; fp=[('ch02', 'ch12'), ('ch12', 'ch13'), ('ch12', 'ch14'), ('ch12', 'ch16'), ('ch12', 'ch18'), ('ch12', 'ch22'), ('ch13', 'ch14'), ('ch14', 'ch16'), ('ch14', 'ch22'), ('ch16', 'ch22'), ('ch18', 'ch22'), ('ch22', 'ch32')]`
- `r3m9_uncovered_clock_impact suhexi stage2_cleaned`: `val1=0.0158`, `val2=0.0`, `tr_ep_1s=6/505 (0.0119); tr_ep_5s=8/505; cand_cross_bad=0/1026`
- `r3m9_uncovered_clock_impact jinan_ch stage2_cleaned`: `val1=0.3107`, `val2=0.6149`, `tr_ep_1s=587/2330 (0.2519); tr_ep_5s=724/2330; cand_cross_bad=3310/5383`
- `r3m9_uncovered_clock_impact xian stage2_cleaned`: `val1=0.0217`, `val2=0.1856`, `tr_ep_1s=8/461 (0.0174); tr_ep_5s=10/461; cand_cross_bad=93/501`

## 5. ID-Free Observable Selection Heuristic (`r1_id_free_heuristic.csv`)
- `suhexi`: `self_share=0.558`, `n_cross_std=7`, `n_cross_iso=7` -> `em_bonus_full` (`TP=55, FP=21` vs std `TP=55, FP=21`)
- `jinan_ch`: `self_share=0.912`, `n_cross_std=4`, `n_cross_iso=7` -> `em_bonus_full_iso` (`TP=0, FP=7` vs std `TP=0, FP=6`)
- `xian`: `self_share=1.000`, `n_cross_std=0`, `n_cross_iso=0` -> `a01_full` (`TP=0, FP=1` vs std `TP=0, FP=0`)

## 6. Consolidated Blinded Audit Deck Ready
- HTML: `D:\cnt-exp\data\site_dataset_v1\review_r1_supplement.html` (`Tab 1 = 315 pairs` [orig<=200 + kmatched=85 + retest=30], `Tab 2 = 120 crops`, `deck_hash = 99925e0a89e3`)
