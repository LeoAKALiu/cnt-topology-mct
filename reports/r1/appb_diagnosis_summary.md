# Appendix B Predicted Tracklet (`YOLO11l + ByteTrack`) Diagnosis & Zero-Label Bridge (`2026-11-28 16:40`)

> Scope: Strictly `tune` (`s10, s11, s13, s16, s18, s20`) + `dev` (`s01`); zero `test` scenes (`s14/s17/s19`) read.

## 1. Three-Channel Failure Mechanisms (`tune` 6-scene means)
- `cams11`: pure_1.0=0.155, mixed=[0.5,1)=0.512, unmapped=0.334 | pos_cos GT=0.8097 vs pred_pure=0.7527 vs pred_mixed=0.7780 | midframe_breaks_gt30px GT=0.280 vs pred=0.690 | short_lt46_share=0.222 (unmapped=0.580 vs ge46=0.263)
- `cams16`: pure_1.0=0.178, mixed=[0.5,1)=0.534, unmapped=0.289 | pos_cos GT=0.8298 vs pred_pure=0.7734 vs pred_mixed=0.8006 | midframe_breaks_gt30px GT=0.235 vs pred=0.648 | short_lt46_share=0.212 (unmapped=0.527 vs ge46=0.225)

## 2. Why `oracle` `D=pred` Hurts (`m4_predz_effects_m4-predz-v1.csv`, rule `F`)
- `cams11 full em_bonus Z|D=p`: `diff_tune=-0.0093` (`小于`)
- `cams11 full em_bonus D|Z=p`: `diff_tune=-0.0014` (`分不出`)
- `cams11 full em_bonus total`: `diff_tune=-0.0266` (`小于`)
- `cams11 full oracle_bonus Z|D=p`: `diff_tune=-0.0117` (`小于`)
- `cams11 full oracle_bonus D|Z=p`: `diff_tune=-0.0231` (`小于`)
- `cams11 full oracle_bonus total`: `diff_tune=-0.0467` (`小于`)
- `cams11 plain em_bonus Z|D=p`: `diff_tune=+0.0007` (`分不出`)
- `cams11 plain em_bonus D|Z=p`: `diff_tune=-0.0052` (`小于`)
- `cams11 plain em_bonus total`: `diff_tune=-0.0067` (`小于`)
- `cams11 plain oracle_bonus Z|D=p`: `diff_tune=-0.0008` (`分不出`)
- `cams11 plain oracle_bonus D|Z=p`: `diff_tune=-0.0050` (`小于`)
- `cams11 plain oracle_bonus total`: `diff_tune=-0.0091` (`小于`)
- `cams16 full em_bonus Z|D=p`: `diff_tune=+0.0007` (`分不出`)
- `cams16 full em_bonus D|Z=p`: `diff_tune=-0.0002` (`分不出`)
- `cams16 full em_bonus total`: `diff_tune=-0.0120` (`小于`)
- `cams16 full oracle_bonus Z|D=p`: `diff_tune=-0.0023` (`分不出`)
- `cams16 full oracle_bonus D|Z=p`: `diff_tune=-0.0064` (`小于`)
- `cams16 full oracle_bonus total`: `diff_tune=-0.0205` (`小于`)
- `cams16 plain em_bonus Z|D=p`: `diff_tune=+0.0023` (`大于`)
- `cams16 plain em_bonus D|Z=p`: `diff_tune=+0.0021` (`分不出`)
- `cams16 plain em_bonus total`: `diff_tune=-0.0030` (`小于`)
- `cams16 plain oracle_bonus Z|D=p`: `diff_tune=-0.0052` (`小于`)
- `cams16 plain oracle_bonus D|Z=p`: `diff_tune=-0.0075` (`小于`)
- `cams16 plain oracle_bonus total`: `diff_tune=-0.0094` (`小于`)

## 3. Automated Zero-Label Regime Bridge (`tune` means, identical scored box denominators)
- `cams11 full F_frozen`: `a00=0.1909`, `a01=0.3391`, `em=0.3244`, `gatea=0.3144`, `oracle=0.3439` | `em-a01=-0.0147`, `em-gatea=+0.0100`, `em-a00=+0.1336`
- `cams11 full Filter_len46`: `a00=0.1909`, `a01=0.3424`, `em=0.3297`, `gatea=0.3104`, `oracle=0.3441` | `em-a01=-0.0128`, `em-gatea=+0.0193`, `em-a00=+0.1388`
- `cams11 full Regime_S_plus_Filter46`: `a00=0.1909`, `a01=0.3391`, `em=0.3244`, `gatea=0.3144`, `oracle=0.3439` | `em-a01=-0.0147`, `em-gatea=+0.0100`, `em-a00=+0.1336`
- `cams11 full Regime_S_transfer`: `a00=0.1909`, `a01=0.3391`, `em=0.3244`, `gatea=0.3144`, `oracle=0.3439` | `em-a01=-0.0147`, `em-gatea=+0.0100`, `em-a00=+0.1336`
- `cams11 plain F_frozen`: `a00=0.1909`, `a01=0.2422`, `em=0.2361`, `gatea=0.2162`, `oracle=0.2369` | `em-a01=-0.0061`, `em-gatea=+0.0199`, `em-a00=+0.0452`
- `cams11 plain Filter_len46`: `a00=0.1909`, `a01=0.2463`, `em=0.2330`, `gatea=0.2133`, `oracle=0.2437` | `em-a01=-0.0133`, `em-gatea=+0.0197`, `em-a00=+0.0421`
- `cams11 plain Regime_S_plus_Filter46`: `a00=0.1909`, `a01=0.2422`, `em=0.2361`, `gatea=0.2162`, `oracle=0.2369` | `em-a01=-0.0061`, `em-gatea=+0.0199`, `em-a00=+0.0452`
- `cams11 plain Regime_S_transfer`: `a00=0.1909`, `a01=0.2422`, `em=0.2361`, `gatea=0.2162`, `oracle=0.2369` | `em-a01=-0.0061`, `em-gatea=+0.0199`, `em-a00=+0.0452`
- `cams16 full F_frozen`: `a00=0.1369`, `a01=0.2746`, `em=0.2907`, `gatea=0.2413`, `oracle=0.3001` | `em-a01=+0.0161`, `em-gatea=+0.0494`, `em-a00=+0.1538`
- `cams16 full Filter_len46`: `a00=0.1369`, `a01=0.2818`, `em=0.2993`, `gatea=0.2450`, `oracle=0.3046` | `em-a01=+0.0175`, `em-gatea=+0.0543`, `em-a00=+0.1624`
- `cams16 full Regime_S_plus_Filter46`: `a00=0.1369`, `a01=0.2746`, `em=0.2907`, `gatea=0.2413`, `oracle=0.3001` | `em-a01=+0.0161`, `em-gatea=+0.0494`, `em-a00=+0.1538`
- `cams16 full Regime_S_transfer`: `a00=0.1369`, `a01=0.2746`, `em=0.2907`, `gatea=0.2413`, `oracle=0.3001` | `em-a01=+0.0161`, `em-gatea=+0.0494`, `em-a00=+0.1538`
- `cams16 plain F_frozen`: `a00=0.1369`, `a01=0.2151`, `em=0.2068`, `gatea=0.1818`, `oracle=0.2127` | `em-a01=-0.0082`, `em-gatea=+0.0251`, `em-a00=+0.0700`
- `cams16 plain Filter_len46`: `a00=0.1369`, `a01=0.2181`, `em=0.2115`, `gatea=0.1875`, `oracle=0.2140` | `em-a01=-0.0066`, `em-gatea=+0.0240`, `em-a00=+0.0746`
- `cams16 plain Regime_S_plus_Filter46`: `a00=0.1369`, `a01=0.2151`, `em=0.2068`, `gatea=0.1818`, `oracle=0.2127` | `em-a01=-0.0082`, `em-gatea=+0.0251`, `em-a00=+0.0700`
- `cams16 plain Regime_S_transfer`: `a00=0.1369`, `a01=0.2151`, `em=0.2068`, `gatea=0.1818`, `oracle=0.2127` | `em-a01=-0.0082`, `em-gatea=+0.0251`, `em-a00=+0.0700`
