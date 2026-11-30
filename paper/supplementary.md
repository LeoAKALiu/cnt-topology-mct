# Supplementary Material (`S1–S8`)

This Supplementary Material companion provides complete archival tables, sensitivity checks, post-hoc compilations, multiplicity controls, and construction-site records under strict evidence-tier isolation (`Section 4.3`, `Table 3`: `C`, `D`, `P`, `T`, `R`, `L`). None of these supplementary tables overrides the confirmatory verdicts in `Section 5` (`Table 5`).

## Supplementary S1. Literature Search Log, Search Bounds, and Classification Notes

The literature synthesis in `Section 2` covers 54 non-retracted deep-read studies across five scholarly databases queried through `2026-11-28` (`ScienceDirect`, `ASCE Library`, `IEEE Xplore`, `ACM Digital Library`, and `SpringerLink / arXiv`), separating full-text reads from paywalled title/abstract-only AEC items (`Section 2.4` and `Table 1`, Panel `(a)` reproduced verbatim below for archival completeness).

### Table S1.1. Database search and archival verification log

| Database / Platform | Search Date | Query Scope | Venue Targets | Key Hits Verified | Disposition in Revision |
|---|---|---|---|---|---|
| ScienceDirect | 2026-11-28 | AEC worker/resource tracking & cross-camera ReID (2018-2026) | Automation in Construction; Advanced Engineering Informatics; CVIU; Pattern Recognition Letters | Khan et al. 2026 (AiC 181 106610); Wang et al. 2025 (AiC 171 105984); Ahn et al. 2026 (AiC 181 106589); Liu et al. 2026 (AiC 192 107253); Kim & Chi 2020 (AiC 112 103121); Jeon et al. 2024 (AEI 62 102898); Zhao et al. 2026 (AEI 73 104535); Kim Moon & Cho 2026 (CVIU 268 104744) | Verified bibliographic metadata/DOIs; enforced title/abstract claim-scoping on paywalled AiC/AEI items (no prior hard-vs-soft comparison found in accessible text) |
| ASCE Library | 2026-11-28 | AEC multi-camera worker localization & identity tracking | JCEM; JCCE | Zhang & Wu 2026 (JCEM 152(11) DOI 10.1061/JCEMD4.COENG-18863); Zhang Wang Yang Lei Zhang & Liu 2021 (JCCE 35(6) 04021019 DOI 10.1061/(ASCE)CP.1943-5487.0000975); Konstantinou & Brilakis 2018 (JCEM 144(7)) | Confirmed archival metadata/DOIs for JCEM/JCCE construction ReID and multimodal tracking studies |
| IEEE Xplore | 2026-11-28 | Unsupervised/self-supervised multi-camera topology & MTMC tracking | IEEE TIP; IEEE TNNLS; IEEE CVPR/WACVW; IEEE Access | Hsu et al. 2021 (IEEE TIP 30 5198-5210); Hsu et al. 2019 (CVPRW 416-424); Cheng et al. 2023 (IEEE TNNLS 34(8) 5099-5111 DOI 10.1109/TNNLS.2021.3125368); Dietlmeier et al. 2022 (WACVW 540-549); Mao et al. 2026 (IEEE TIP 35 6123-6138) | Resolved IEEE TNNLS [29] DOI & pp.; clarified Hsu 2019 CVPRW / 2020 ACM MM / 2021 TIP lineage; logged Mao et al. 2026 language-supervised MTMC as non-overlapping supervision regime |
| ACM Digital Library | 2026-11-28 | Unsupervised topology/spatio-temporal person & vehicle ReID/MTMC | ACM Multimedia; ACM DL | Jiang et al. 2018 (ACM MM 1457-1465 DOI 10.1145/3240508.3240663 6 authors incl. Wu W.); Hsu et al. 2020 (ACM MM DOI 10.1145/3394171.3413863); Wu et al. 2021 MGH; Zhang et al. 2023 ACM MM | Corrected Jiang2018ACMMM 6th author Wu W. and pp. 1457-1465 in lit notes and removed unsupported DukeMTMC note; verified Hsu 2020 DOI |
| SpringerLink / arXiv | 2026-11-28 | Published versions of Lin 2024/2025 & YuNet & 2026 MTMMC benchmarks | CCIS; Machine Intelligence Research; ECCV/LNCS; IJCV; arXiv | Lin et al. 2025 (CCIS 2323 ICPAMI 2024 pp. 67-76 5 authors incl. Evans & Zarbock DOI 10.1007/978-981-96-3349-4_9); Wu Peng & Yu 2023 (MIR 20(5) 656-665 YuNet DOI 10.1007/s11633-023-1423-y); Lin et al. EASE-MCVT (arXiv:2511.13904v1 Nov 2025 v2 May 2026); Wu et al. 2026 ReWorld-Track (arXiv:2609.36677) | Completed full 5-author list & Springer CCIS 2323 metadata for [3]; added archival YuNet citation; corrected [30] arXiv v1/v2 date; documented ReWorld-Track (language-guided MTMMC) boundary in Sec. 2.4 |

### Table S1.2. Method classification ledger (verbatim match to `Table 1`, Panel `(a)` of main manuscript)

| Prior category and source | Entries | Hard gate / window | Soft mult. / Bayesian | Mixed | Learned fusion | Pure additive (no gate) | No prior | Unstated | Hard vs soft compared |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Topology / transit time: given or hand-set | 8 | 5 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| Topology / transit time: learned from labelled IDs | 10 | 3 | 3 | 3 | 1 | 0 | 0 | 0 | 1 |
| Topology / transit time: learned without ID labels | 20 | 3 | 6 | 11 | 0 | 0 | 0 | 0 | 1 |
| Calibrated geometry, overlap or fixed TTL only | 13 | 8 | 0 | 2 | 0 | 2 | 0 | 1 | 1 |
| No spatio-temporal or geometric prior | 3 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 |
| **Total (method read, non-retracted)** | **54** | **19** | **9** | **19** | **1** | **2** | **3** | **1** | **3** |

*Scope and search bounds:* `Table 1`, Panel `(a)` counts the `54` non-retracted studies examined at method-level depth from our curated corpus (`140` total bib keys incl. archival metadata updates). Coded hard-versus-soft comparison entries (`3` in Panel (a) alongside related partial studies in Panel (b)) include [Hsu2021TCLM], [Dietlmeier2022TemporalConstraints], [Li2019DiDiSoftTime], [Tang2019CityFlow], and [Lin2024SelfSupCLM], none combining an unlabelled EM transition prior with soft additive cosine combination across overlapping and non-overlapping camera topologies under matched candidate rules.

## Supplementary S2. Pre-Test Symmetric Topology Selection and Hyperparameter Grid Sensitivity (Evidence Tier P)

> **Evidence level**: Tier P (tune-only pre-test / exploratory mechanisms on six MTMMC tune scenes with GT tracklets). Serves to characterize sensitivity; does not alter `Section 5` verdicts (`Tier C`).

### Table S2.1. Nested leave-one-scene-out IDF1 under symmetric topology selection (`m4-sym-v1`, six MTMMC tune scenes)

| Cell | Candidate topologies in `V` (distinct edge sets) | `Add(V_add)` | `Gate(V_add)` | `Gate(V_gate)` | `Add(V_gate)` | Original gap, `Add(V_add) − Gate(V_add)` | Symmetric gap, `Add(V_add) − Gate(V_gate)` | Symmetric gap, gate `α` fixed | Reading (symmetric gap) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| cams11 full | 86 (83) | 0.6430 | 0.6457 | 0.6602 | 0.6590 | −0.0027 (3/0/3) | −0.0172 (2/0/4) | −0.0172 | not separated |
| cams11 plain | 21 (21) | 0.6151 | 0.5925 | 0.6029 | 0.6202 | +0.0226 (6/0/0) | +0.0122 (5/0/1) | +0.0107 | additive larger |
| cams16 full | 86 (83) | 0.5406 | 0.4890 | 0.5092 | 0.5308 | +0.0516 (6/0/0) | +0.0313 (6/0/0) | +0.0335 | additive larger |
| cams16 plain | 21 (21) | 0.4691 | 0.4417 | 0.4342 | 0.4656 | +0.0274 (6/0/0) | +0.0349 (6/0/0) | +0.0341 | additive larger |

*Note:* `V` comprises `86` candidate topology fitting recipes under `full` (`83` distinct edge sets) and `21` under `plain` (`21` distinct edge sets). `V_add` is the topology maximizing tune IDF1 under additive scoring; `V_gate` is the topology maximizing tune IDF1 under the tuned gate (`α` free). Triples `(a/b/c)` count positive / zero / negative held-out folds of 6. In the `α`-fixed column, `α` is held at its six-scene tuned value (`0.90` `full`, `0.95` `plain`) while reselecting only topology and threshold (not fully nested). Where `V_gate` has non-zero E-step iterations (`cams16 full`, `2` iterations), `Add(V_gate)` keeps `λ` bound to the E-step setting and serves only as a descriptive lower bound.

### Table S2.2. Hyperparameter grid stability across tune scenes (additive vs gate usage, `IDF1`)

| Cell | Topology | Usage | Picked `(hp, min_score)` | Tune mean gain over A01 (`pos/6`) | Grid min across `(W)` cells | Share of grid cells `> 0` (`> 0.010`) | Neighbouring-threshold step (`ms_down` / `ms_up`) |
|---|---|---|---|---|---|---|---|
| cams11 full | em | add | `(0.20, 0.90)` | +0.0257 (5/6) | −0.2109 (100 cells) | 0.070 (0.100) | +0.0132 / −0.0131 |
| cams11 full | em | gate | `(0.90, 0.75)` | +0.0220 (4/6) | −0.0869 (140 cells) | 0.079 (0.507) | +0.0134 / −0.0001 |
| cams11 full | oracle | add | `(0.30, 0.90)` | +0.1034 (6/6) | −0.1966 (100 cells) | 0.130 (0.140) | +0.0733 / +0.0789 |
| cams11 full | oracle | gate | `(0.95, 0.70)` | +0.1193 (6/6) | −0.0868 (140 cells) | 0.829 (0.836) | +0.1155 / +0.1098 |
| cams11 plain | em | add | `(0.10, 0.85)` | +0.0026 (5/6) | −0.0794 (100 cells) | 0.020 (0.050) | −0.0054 / −0.0389 |
| cams11 plain | em | gate | `(0.95, 0.75)` | −0.0211 (1/6) | −0.0691 (140 cells) | 0.000 (0.000) | −0.0260 / −0.0336 |
| cams11 plain | oracle | add | `(0.30, 0.85)` | +0.0307 (6/6) | −0.0701 (100 cells) | 0.130 (0.150) | +0.0103 / +0.0165 |
| cams11 plain | oracle | gate | `(0.95, 0.55)` | +0.0211 (5/6) | −0.0691 (140 cells) | 0.729 (0.771) | +0.0210 / +0.0210 |
| cams16 full | em | add | `(0.10, 0.85)` | +0.0516 (6/6) | −0.1169 (100 cells) | 0.080 (0.090) | −0.0106 / −0.0106 |
| cams16 full | em | gate | `(0.90, 0.75)` | −0.0078 (2/6) | −0.1263 (140 cells) | 0.000 (0.029) | −0.0097 / −0.0274 |
| cams16 full | oracle | add | `(0.10, 0.85)` | +0.0654 (6/6) | −0.1138 (100 cells) | 0.160 (0.180) | +0.0159 / +0.0077 |
| cams16 full | oracle | gate | `(0.80, 0.70)` | +0.0382 (5/6) | −0.1263 (140 cells) | 0.771 (0.786) | +0.0328 / +0.0212 |
| cams16 plain | em | add | `(0.10, 0.85)` | +0.0213 (6/6) | −0.0747 (100 cells) | 0.070 (0.770) | +0.0084 / −0.0261 |
| cams16 plain | em | gate | `(0.95, 0.75)` | −0.0061 (3/6) | −0.0763 (140 cells) | 0.000 (0.029) | −0.0139 / −0.0184 |
| cams16 plain | oracle | add | `(0.20, 0.85)` | +0.0222 (6/6) | −0.0749 (100 cells) | 0.730 (0.920) | +0.0152 / −0.0082 |
| cams16 plain | oracle | gate | `(0.95, 0.65)` | −0.0243 (0/6) | −0.0763 (140 cells) | 0.000 (0.000) | −0.0249 / −0.0250 |

## Supplementary S3. Full Predicted Tracklet Front-End Tables (`YOLO11l + ByteTrack`; Tier T)

> **Evidence level**: Tier T (post-hoc predicted tracklet evaluation on the six labelled MTMMC tune scenes and dev `s01`). An untuned `YOLO11l` detector and untuned `ByteTrack` tracker replace the GT tracklet front end under three value rules: `F` (frozen GT-tuned values), `R1` (nested LOSO threshold reselection), and `R2` (nested LOSO joint threshold and prior-weight reselection). Differences under `full` carry duplicate GT credit upper bounds of `0.010–0.031` across scenes and camera sets; most `full`-protocol links are within-camera links, so `full` differences are not read as cross-camera results.

### Table S3.1. Predicted tracklet quality across six tune scenes and dev `s01`

| Camera set | Split | Box recall (`IoU ≥ 0.5`) | Box precision (`IoU ≥ 0.5`) | Tracklets per (camera, worker), GT | Tracklets per (camera, worker), predicted | Mean tracklet purity | Upper bound on duplicate GT credit (`IDF1`) |
|---|---|---|---|---|---|---|---|
| cams11 | Tune (6 scenes, range; purity: mean) | 0.693–0.774 | 0.716–0.822 | 1.64–1.75 | 2.45–4.27 | 0.620 | 0.010–0.026 |
| cams11 | Dev `s01` | 0.701 | 0.692 | 1.65 | 2.66 | 0.566 | 0.014 |
| cams16 | Tune (6 scenes, range; purity: mean) | 0.693–0.764 | 0.770–0.824 | 1.69–1.87 | 2.60–4.39 | 0.664 | 0.011–0.031 |
| cams16 | Dev `s01` | 0.737 | 0.757 | 1.74 | 2.74 | 0.625 | 0.017 |

### Table S3.2. Key rows on GT vs predicted tracklet front end (six-scene tune means; predicted dev `s01` in parentheses)

| Cell | Rule (predicted front end) | A01, GT / predicted | Learned + additive, GT / predicted | Learned + tuned gate, GT / predicted | Oracle + additive, GT / predicted | Oracle + tuned gate, GT / predicted |
|---|---|---|---|---|---|---|
| cams11 full | F | 0.6382 / 0.3391 (0.316) | 0.6640 / 0.3244 (0.308) | 0.6602 / 0.3144 (0.287) | 0.7416 / 0.3439 (0.323) | 0.7575 / 0.3404 (0.308) |
| cams11 full | R1 | 0.6382 / 0.3424 (0.312) | 0.6640 / 0.3415 (0.333) | 0.6602 / 0.3144 (0.287) | 0.7416 / 0.3465 (0.343) | 0.7575 / 0.3377 (0.308) |
| cams11 full | R2 | 0.6382 / — | 0.6640 / 0.3474 (0.331) | 0.6602 / 0.3156 (0.292) | 0.7416 / 0.3613 (0.342) | 0.7575 / 0.3343 (0.307) |
| cams11 plain | F | 0.6204 / 0.2422 (0.249) | 0.6229 / 0.2361 (0.235) | 0.5993 / 0.2162 (0.206) | 0.6510 / 0.2369 (0.239) | 0.6415 / 0.2205 (0.219) |
| cams11 plain | R1 | 0.6204 / 0.2422 (0.249) | 0.6229 / 0.2428 (0.246) | 0.5993 / 0.2162 (0.206) | 0.6510 / 0.2398 (0.237) | 0.6415 / 0.2230 (0.224) |
| cams11 plain | R2 | 0.6204 / — | 0.6229 / 0.2422 (0.249) | 0.5993 / 0.2147 (0.204) | 0.6510 / 0.2465 (0.247) | 0.6415 / 0.2209 (0.224) |
| cams16 full | F | 0.4979 / 0.2746 (0.285) | 0.5495 / 0.2907 (0.305) | 0.4901 / 0.2413 (0.246) | 0.5633 / 0.3001 (0.312) | 0.5360 / 0.2572 (0.251) |
| cams16 full | R1 | 0.4979 / 0.2908 (0.293) | 0.5495 / 0.3007 (0.303) | 0.4901 / 0.2424 (0.243) | 0.5633 / 0.3134 (0.316) | 0.5360 / 0.2532 (0.251) |
| cams16 full | R2 | 0.4979 / — | 0.5495 / 0.2969 (0.303) | 0.4901 / 0.2441 (0.250) | 0.5633 / 0.3134 (0.316) | 0.5360 / 0.2597 (0.263) |
| cams16 plain | F | 0.4478 / 0.2151 (0.225) | 0.4691 / 0.2068 (0.221) | 0.4417 / 0.1818 (0.187) | 0.4700 / 0.2127 (0.225) | 0.4234 / 0.1827 (0.193) |
| cams16 plain | R1 | 0.4478 / 0.2151 (0.225) | 0.4691 / 0.2142 (0.226) | 0.4417 / 0.1788 (0.192) | 0.4700 / 0.2127 (0.225) | 0.4234 / 0.1841 (0.195) |
| cams16 plain | R2 | 0.4478 / — | 0.4691 / 0.2153 (0.230) | 0.4417 / 0.1822 (0.188) | 0.4700 / 0.2202 (0.225) | 0.4234 / 0.1833 (0.195) |

*Note:* GT columns always use frozen rule `F` and are repeated for reference. `A01` has no prior weight, so `R2` does not apply (`—`); contrasts against `A01` under `R2` use `A01` at `R1`.

### Table S3.3. Follow-up decomposition runs on predicted tracklets (`m4-predx-v1` and `m4-predz-v1`; each swap alters multiple factors simultaneously)

| Study | Descriptive result (`F`, tune scenes only; no single factor is causally isolated) |
|---|---|
| Topology history from GT tracklets vs from predicted tracklets (both evaluated on predicted tracklets) | With duplicate GT credit removed, zero primary contrasts changed category. Under GT-tracklet history, learned + additive had lower tune IDF1 than under predicted-tracklet history in all four cells (cams11 full: −0.0266 (smaller); cams11 plain: −0.0067 (smaller, below 0.010); cams16 full: −0.0120 (smaller); cams16 plain: −0.0030 (smaller, below 0.010)). Because swapping history alters zones, topology data, self-transitions, fitting options, and identity mapping together, this is not read as GT history being inferior. |
| `2 × 2` swap holding the other factor at predicted history: zones (`Z`) vs topology data (`D`) | Holding topology data at predicted history, swapping only `Z` to GT gives: `cams11 full` `smaller, below 0.010` (`−0.0093`), `cams16 full` `not separated`, `cams11 plain` `not separated`, `cams16 plain` `larger, below 0.010` (`+0.0023`). Holding `Z` at predicted history, swapping only `D` to GT gives: `cams11 full` `not separated`, `cams16 full` `not separated`, `cams11 plain` `smaller, below 0.010` (`−0.0052`), `cams16 plain` `not separated`. Both learned and oracle additive rows match the pre-specified contrary pattern (`oracle + additive`, `D`: `smaller` in all four cells, three below `0.010`). Cell order stated explicitly; conditional effects only. |

### Table S3.4. Regime-transfer and short-tracklet filter bridge on predicted tracklets (six-scene tune means, `appb_regimes_bridge.csv`)

| Cell | Regime | `A01` `IDF1` / `HF1` | Learned + additive `IDF1` / `HF1` | Learned + tuned gate `IDF1` / `HF1` | Oracle + additive `IDF1` / `HF1` |
|---|---|---|---|---|---|
| cams11 full | F_frozen | 0.3391 / 0.1113 | 0.3244 / 0.2270 | 0.3144 / 0.2431 | 0.3439 / 0.4300 |
| cams11 full | Regime_S_transfer | 0.3391 / 0.1113 | 0.3244 / 0.2270 | 0.3144 / 0.2431 | 0.3439 / 0.4300 |
| cams11 full | Filter_len46 | 0.3424 / 0.1169 | 0.3297 / 0.2129 | 0.3104 / 0.2376 | 0.3441 / 0.4157 |
| cams11 full | Regime_S_plus_Filter46 | 0.3391 / 0.1113 | 0.3244 / 0.2270 | 0.3144 / 0.2431 | 0.3439 / 0.4300 |
| cams11 plain | F_frozen | 0.2422 / 0.0772 | 0.2361 / 0.1048 | 0.2162 / 0.1128 | 0.2369 / 0.1965 |
| cams11 plain | Regime_S_transfer | 0.2422 / 0.0772 | 0.2361 / 0.1048 | 0.2162 / 0.1128 | 0.2369 / 0.1965 |
| cams11 plain | Filter_len46 | 0.2463 / 0.0917 | 0.2330 / 0.1187 | 0.2133 / 0.1274 | 0.2437 / 0.2185 |
| cams11 plain | Regime_S_plus_Filter46 | 0.2422 / 0.0772 | 0.2361 / 0.1048 | 0.2162 / 0.1128 | 0.2369 / 0.1965 |
| cams16 full | F_frozen | 0.2746 / 0.1634 | 0.2907 / 0.2441 | 0.2413 / 0.2671 | 0.3001 / 0.3040 |
| cams16 full | Regime_S_transfer | 0.2746 / 0.1634 | 0.2907 / 0.2441 | 0.2413 / 0.2671 | 0.3001 / 0.3040 |
| cams16 full | Filter_len46 | 0.2818 / 0.1682 | 0.2993 / 0.2540 | 0.2450 / 0.2709 | 0.3046 / 0.3034 |
| cams16 full | Regime_S_plus_Filter46 | 0.2746 / 0.1634 | 0.2907 / 0.2441 | 0.2413 / 0.2671 | 0.3001 / 0.3040 |
| cams16 plain | F_frozen | 0.2151 / 0.0839 | 0.2068 / 0.1133 | 0.1818 / 0.1352 | 0.2127 / 0.1607 |
| cams16 plain | Regime_S_transfer | 0.2151 / 0.0839 | 0.2068 / 0.1133 | 0.1818 / 0.1352 | 0.2127 / 0.1607 |
| cams16 plain | Filter_len46 | 0.2181 / 0.0954 | 0.2115 / 0.1233 | 0.1875 / 0.1406 | 0.2140 / 0.1676 |
| cams16 plain | Regime_S_plus_Filter46 | 0.2151 / 0.0839 | 0.2068 / 0.1133 | 0.1818 / 0.1352 | 0.2127 / 0.1607 |

## Supplementary S4. Full Synthetic Camera-Clock Perturbation and Lin Sensitivity Analyses (Evidence Tier P)

> **Evidence level**: Tier P (six MTMMC tune scenes with GT tracklets and frozen values; actual MTMMC clock offsets were unmeasured). `c5/c10/c25` inject zero-mean per-camera constant offsets scaled to `±5/±10/±25 s`; `d10` adds linear drift; `p10` uses persistent unidirectional offsets (`6` random seeds per condition).

### Table S4.1. Pre-test constant clock offsets (`±0.5 s`, `±1.0 s`, `±2.0 s`): six-scene tune means (`IDF1` diff; positive folds of `6`)

| Cell | Contrast | Unperturbed | `±0.5 s` (`±12 f`) | `±1.0 s` (`±23 f`, s0) | `±1.0 s` (`±23 f`, s1) | `±2.0 s` (`±46 f`) |
|---|---|---:|---:|---:|---:|---:|
| cams11 | Learned + additive − A01 (full) | +0.0257 (5/6) | +0.0427 (6/6) | +0.0386 (6/6) | +0.0357 (6/6) | +0.0405 (6/6) |
| cams11 | Additive − tuned gate (full) | +0.0038 (4/6) | +0.0080 (4/6) | +0.0020 (3/6) | +0.0017 (3/6) | +0.0054 (5/6) |
| cams11 | Learned − Cho (1.0 s), both additive (full) | +0.0066 (4/6) | +0.0225 (5/6) | +0.0212 (5/6) | +0.0226 (5/6) | +0.0254 (5/6) |
| cams11 | Learned − Lin all, both additive (full) | +0.0146 (3/6) | +0.0282 (5/6) | +0.0244 (4/6) | +0.0272 (5/6) | +0.0310 (5/6) |
| cams11 | Learned − Lin GT-masked, both additive (full) | +0.0109 (3/6) | +0.0290 (5/6) | +0.0249 (3/6) | +0.0208 (4/6) | +0.0240 (4/6) |
| cams11 | Learned + additive − A01 (plain) | +0.0026 (5/6) | +0.0020 (3/6) | −0.0021 (2/6) | −0.0017 (2/6) | −0.0013 (2/6) |
| cams11 | Additive − tuned gate (plain) | +0.0236 (6/6) | +0.0234 (6/6) | +0.0185 (6/6) | +0.0217 (6/6) | +0.0235 (6/6) |
| cams11 | Learned − Cho (1.0 s), both additive (plain) | −0.0014 (2/6) | +0.0016 (5/6) | −0.0072 (1/6) | −0.0039 (1/6) | −0.0013 (2/6) |
| cams11 | Learned − Lin all, both additive (plain) | −0.0018 (3/6) | +0.0003 (3/6) | −0.0053 (3/6) | −0.0038 (4/6) | +0.0002 (4/6) |
| cams11 | Learned − Lin GT-masked, both additive (plain) | −0.0019 (3/6) | −0.0011 (3/6) | −0.0042 (2/6) | −0.0029 (3/6) | −0.0026 (4/6) |
| cams16 | Learned + additive − A01 (full) | +0.0516 (6/6) | +0.0373 (6/6) | +0.0436 (6/6) | +0.0401 (5/6) | +0.0341 (6/6) |
| cams16 | Additive − tuned gate (full) | +0.0594 (6/6) | +0.0667 (6/6) | +0.0605 (6/6) | +0.0638 (6/6) | +0.0640 (6/6) |
| cams16 | Learned − Cho (1.0 s), both additive (full) | +0.0237 (6/6) | +0.0103 (5/6) | +0.0221 (5/6) | +0.0161 (4/6) | +0.0148 (5/6) |
| cams16 | Learned − Lin all, both additive (full) | +0.0413 (6/6) | +0.0297 (6/6) | +0.0385 (6/6) | +0.0328 (5/6) | +0.0285 (6/6) |
| cams16 | Learned − Lin GT-masked, both additive (full) | +0.0437 (6/6) | +0.0354 (6/6) | +0.0416 (6/6) | +0.0362 (6/6) | +0.0258 (5/6) |
| cams16 | Learned + additive − A01 (plain) | +0.0213 (6/6) | +0.0209 (6/6) | +0.0192 (6/6) | +0.0164 (6/6) | +0.0182 (5/6) |
| cams16 | Additive − tuned gate (plain) | +0.0274 (6/6) | +0.0280 (6/6) | +0.0276 (6/6) | +0.0265 (6/6) | +0.0308 (6/6) |
| cams16 | Learned − Cho (1.0 s), both additive (plain) | +0.0152 (6/6) | +0.0156 (6/6) | +0.0143 (6/6) | +0.0124 (6/6) | +0.0152 (6/6) |
| cams16 | Learned − Lin all, both additive (plain) | +0.0214 (6/6) | +0.0197 (6/6) | +0.0180 (6/6) | +0.0160 (6/6) | +0.0181 (5/6) |
| cams16 | Learned − Lin GT-masked, both additive (plain) | +0.0209 (6/6) | +0.0189 (6/6) | +0.0187 (6/6) | +0.0159 (6/6) | +0.0166 (6/6) |

### Table S4.2. Post-hoc clock perturbation extension (`m4-clock-v1`; `6` patterns per condition; base class and `larger` counts)

| Cell | Contrast | Base class (`diff`) | `c5` (`±5 s`) | `c10` (`±10 s`) | `c25` (`±25 s`) | `d10` (`±10 s + drift`) | `p10` (persistent `±10 s`) |
|---|---|---|---|---|---|---|---|
| cams16 full | Learned + additive − A01 | larger (+0.0516) | 6/6 same (6/6 larger; +0.023..+0.035) | 6/6 same (6/6 larger; +0.012..+0.021) | 1/6 same (1/6 larger; −0.001..+0.010) | 6/6 same (6/6 larger; +0.007..+0.021) | 6/6 same (6/6 larger; +0.034..+0.043) |
| cams16 full | Learned − Cho (1.0 s), both additive | larger (+0.0237) | 6/6 same (6/6 larger; +0.013..+0.031) | 6/6 same (6/6 larger; +0.011..+0.022) | 0/6 same (0/6 larger; −0.002..+0.007) | 3/6 same (3/6 larger; +0.006..+0.023) | 6/6 same (6/6 larger; +0.009..+0.020) |
| cams16 full | Learned − Cho (3 s), both additive | larger (+0.0137) | 5/6 same (5/6 larger; +0.010..+0.028) | 5/6 same (5/6 larger; +0.010..+0.022) | 3/6 same (3/6 larger; +0.004..+0.013) | 4/6 same (4/6 larger; +0.007..+0.019) | 2/6 same (2/6 larger; −0.002..+0.014) |
| cams16 full | Learned − Lin all, both additive | larger (+0.0413) | 6/6 same (6/6 larger; +0.018..+0.031) | 6/6 same (6/6 larger; +0.006..+0.017) | 0/6 same (0/6 larger; −0.007..+0.006) | 3/6 same (3/6 larger; −0.001..+0.014) | 6/6 same (6/6 larger; +0.026..+0.036) |
| cams16 full | Learned − Lin GT-masked, both additive | larger (+0.0437) | 6/6 same (6/6 larger; +0.020..+0.035) | 5/6 same (5/6 larger; +0.007..+0.026) | 4/6 same (4/6 larger; +0.004..+0.021) | 5/6 same (5/6 larger; +0.006..+0.022) | 6/6 same (6/6 larger; +0.027..+0.044) |
| cams16 full | Additive − tuned gate (learned topology) | larger (+0.0594) | 6/6 same (6/6 larger; +0.071..+0.082) | 6/6 same (6/6 larger; +0.074..+0.089) | 6/6 same (6/6 larger; +0.079..+0.092) | 6/6 same (6/6 larger; +0.073..+0.088) | 6/6 same (6/6 larger; +0.060..+0.075) |
| cams16 plain | Learned + additive − A01 | larger (+0.0213) | 6/6 same (6/6 larger; +0.008..+0.013) | 4/6 same (4/6 larger; +0.005..+0.014) | 1/6 same (1/6 larger; −0.001..+0.009) | 5/6 same (5/6 larger; +0.006..+0.010) | 6/6 same (6/6 larger; +0.014..+0.019) |
| cams16 plain | Learned − Cho (1.0 s), both additive | larger (+0.0152) | 6/6 same (6/6 larger; +0.009..+0.013) | 6/6 same (6/6 larger; +0.004..+0.015) | 1/6 same (1/6 larger; +0.000..+0.009) | 6/6 same (6/6 larger; +0.007..+0.012) | 6/6 same (6/6 larger; +0.010..+0.015) |
| cams16 plain | Learned − Cho (3 s), both additive | larger (+0.0109) | 6/6 same (6/6 larger; +0.007..+0.013) | 6/6 same (6/6 larger; +0.007..+0.015) | 5/6 same (5/6 larger; +0.001..+0.012) | 5/6 same (5/6 larger; +0.007..+0.010) | 4/6 same (4/6 larger; +0.000..+0.007) |
| cams16 plain | Learned − Lin all, both additive | larger (+0.0214) | 6/6 same (6/6 larger; +0.007..+0.012) | 5/6 same (5/6 larger; +0.007..+0.014) | 2/6 same (2/6 larger; −0.000..+0.008) | 6/6 same (6/6 larger; +0.007..+0.011) | 6/6 same (6/6 larger; +0.013..+0.017) |
| cams16 plain | Learned − Lin GT-masked, both additive | larger (+0.0209) | 6/6 same (6/6 larger; +0.009..+0.011) | 5/6 same (5/6 larger; +0.006..+0.013) | 1/6 same (1/6 larger; −0.001..+0.009) | 6/6 same (6/6 larger; +0.006..+0.012) | 6/6 same (6/6 larger; +0.012..+0.017) |
| cams16 plain | Additive − tuned gate (learned topology) | larger (+0.0274) | 6/6 same (6/6 larger; +0.031..+0.034) | 6/6 same (6/6 larger; +0.033..+0.039) | 6/6 same (6/6 larger; +0.042..+0.045) | 6/6 same (6/6 larger; +0.034..+0.041) | 6/6 same (6/6 larger; +0.026..+0.033) |
| cams11 full | Learned + additive − A01 | larger (+0.0257) | 4/6 same (4/6 larger; +0.025..+0.036) | 1/6 same (1/6 larger; +0.014..+0.028) | 0/6 same (0/6 larger; +0.005..+0.014) | 0/6 same (0/6 larger; +0.010..+0.029) | 2/6 same (2/6 larger; +0.017..+0.033) |
| cams11 full | Learned − Cho (1.0 s), both additive | not separated (+0.0066) | 3/6 same (3/6 larger; +0.019..+0.035) | 5/6 same (1/6 larger; +0.011..+0.027) | 6/6 same (0/6 larger; +0.003..+0.015) | 6/6 same (0/6 larger; +0.010..+0.028) | 5/6 same (1/6 larger; +0.009..+0.024) |
| cams11 full | Learned − Cho (3 s), both additive | not separated (+0.0045) | 5/6 same (1/6 larger; +0.005..+0.026) | 6/6 same (0/6 larger; +0.008..+0.023) | 6/6 same (0/6 larger; +0.003..+0.015) | 6/6 same (0/6 larger; +0.008..+0.023) | 6/6 same (0/6 larger; −0.003..+0.015) |
| cams11 full | Learned − Lin all, both additive | not separated (+0.0146) | 4/6 same (2/6 larger; +0.010..+0.027) | 6/6 same (0/6 larger; +0.007..+0.018) | 6/6 same (0/6 larger; −0.003..+0.013) | 6/6 same (0/6 larger; +0.004..+0.016) | 5/6 same (1/6 larger; +0.012..+0.028) |
| cams11 full | Learned − Lin GT-masked, both additive | not separated (+0.0109) | 5/6 same (1/6 larger; +0.007..+0.021) | 6/6 same (0/6 larger; +0.001..+0.015) | 6/6 same (0/6 larger; −0.001..+0.013) | 6/6 same (0/6 larger; +0.002..+0.013) | 6/6 same (0/6 larger; +0.007..+0.022) |
| cams11 full | Additive − tuned gate (learned topology) | not separated (+0.0038) | 4/6 same (2/6 larger; +0.009..+0.009) | 2/6 same (4/6 larger; +0.001..+0.014) | 0/6 same (6/6 larger; +0.011..+0.016) | 3/6 same (3/6 larger; +0.003..+0.013) | 4/6 same (2/6 larger; −0.004..+0.012) |
| cams11 plain | Learned + additive − A01 | larger (+0.0026) | 0/6 same (0/6 larger; −0.007..+0.005) | 0/6 same (0/6 larger; −0.010..−0.000) | 0/6 same (0/6 larger; −0.015..−0.006) | 0/6 same (0/6 larger; −0.013..−0.003) | 0/6 same (0/6 larger; −0.004..+0.002) |
| cams11 plain | Learned − Cho (1.0 s), both additive | not separated (−0.0014) | 4/6 same (1/6 larger; −0.009..+0.009) | 3/6 same (0/6 larger; −0.008..−0.000) | 2/6 same (0/6 larger; −0.014..−0.007) | 5/6 same (0/6 larger; −0.012..−0.001) | 3/6 same (0/6 larger; −0.006..−0.002) |
| cams11 plain | Learned − Cho (3 s), both additive | not separated (−0.0020) | 4/6 same (0/6 larger; −0.008..+0.005) | 3/6 same (0/6 larger; −0.011..−0.003) | 1/6 same (0/6 larger; −0.015..−0.008) | 5/6 same (0/6 larger; −0.014..−0.001) | 5/6 same (0/6 larger; −0.007..+0.000) |
| cams11 plain | Learned − Lin all, both additive | not separated (−0.0018) | 4/6 same (0/6 larger; −0.007..+0.006) | 4/6 same (0/6 larger; −0.008..+0.001) | 1/6 same (0/6 larger; −0.009..−0.006) | 4/6 same (0/6 larger; −0.012..+0.001) | 5/6 same (0/6 larger; −0.007..−0.000) |
| cams11 plain | Learned − Lin GT-masked, both additive | not separated (−0.0019) | 2/6 same (0/6 larger; −0.007..+0.002) | 2/6 same (0/6 larger; −0.011..+0.000) | 2/6 same (0/6 larger; −0.012..−0.004) | 4/6 same (0/6 larger; −0.012..−0.001) | 5/6 same (0/6 larger; −0.009..−0.001) |
| cams11 plain | Additive − tuned gate (learned topology) | larger (+0.0236) | 6/6 same (6/6 larger; +0.020..+0.031) | 6/6 same (6/6 larger; +0.026..+0.032) | 6/6 same (6/6 larger; +0.031..+0.035) | 6/6 same (6/6 larger; +0.023..+0.030) | 6/6 same (6/6 larger; +0.023..+0.029) |

### Table S4.3. Share of GT cross-camera hand-off pairs admitted to the candidate set under clock perturbation (separated by `full` and `plain` protocols; six-scene tune means)

| Camera set | Protocol | Condition | GT cross-camera hand-off pairs (mean / scene) | Admitted (either order) | Admitted (true direction) |
|---|---|---|---:|---:|---:|
| cams11 | full | base | 417 | 1.0000 | 1.0000 |
| cams11 | full | c5 | 417 | 1.0000 | 0.9947 |
| cams11 | full | c10 | 417 | 0.9997 | 0.9785 |
| cams11 | full | c25 | 417 | 0.9997 | 0.8664 |
| cams11 | full | d10 | 417 | 0.9998 | 0.9726 |
| cams11 | full | p10 | 417 | 0.9999 | 0.9829 |
| cams11 | plain | base | 417 | 0.9880 | 0.9880 |
| cams11 | plain | c5 | 417 | 0.9410 | 0.9408 |
| cams11 | plain | c10 | 417 | 0.8980 | 0.8954 |
| cams11 | plain | c25 | 417 | 0.7822 | 0.7341 |
| cams11 | plain | d10 | 417 | 0.8858 | 0.8818 |
| cams11 | plain | p10 | 417 | 0.8954 | 0.8937 |
| cams16 | full | base | 1,094 | 0.9805 | 0.9805 |
| cams16 | full | c5 | 1,094 | 0.9990 | 0.9130 |
| cams16 | full | c10 | 1,094 | 0.9993 | 0.8535 |
| cams16 | full | c25 | 1,094 | 0.9995 | 0.7167 |
| cams16 | full | d10 | 1,094 | 0.9994 | 0.8491 |
| cams16 | full | p10 | 1,094 | 0.9991 | 0.8674 |
| cams16 | plain | base | 1,094 | 0.5631 | 0.5631 |
| cams16 | plain | c5 | 1,094 | 0.5415 | 0.5367 |
| cams16 | plain | c10 | 1,094 | 0.5610 | 0.5317 |
| cams16 | plain | c25 | 1,094 | 0.6271 | 0.4899 |
| cams16 | plain | d10 | 1,094 | 0.5689 | 0.5304 |
| cams16 | plain | p10 | 1,094 | 0.5399 | 0.5151 |

### Table S4.4. One-at-a-time sensitivity of [Lin2024SelfSupCLM] open implementation parameters on additive scoring (`m4-linsens-v1`, 16 variants excluding `eps`)

| Camera set | Protocol | Contrast | Difference at frozen Lin values (`F`) | Variants classed `larger` (of 16) | Range over variants, tune mean difference | Range over variants, dev `s01` difference |
|---|---|---|---|---:|---|---|
| cams11 | full | Learned − Lin all (both additive) | +0.0146 (not separated) | 3/16 | +0.0113 to +0.0257 | −0.027 to +0.012 |
| cams11 | full | Learned − Lin GT-masked (both additive) | +0.0109 (not separated) | 4/16 | +0.0079 to +0.0257 | −0.035 to +0.018 |
| cams11 | plain | Learned − Lin all (both additive) | −0.0018 (not separated) | 1/16 | −0.0042 to +0.0093 | −0.010 to +0.008 |
| cams11 | plain | Learned − Lin GT-masked (both additive) | −0.0019 (not separated) | 2/16 | −0.0065 to +0.0031 | −0.008 to +0.019 |
| cams16 | full | Learned − Lin all (both additive) | +0.0413 (larger) | 16/16 | +0.0412 to +0.0516 | +0.027 to +0.058 |
| cams16 | full | Learned − Lin GT-masked (both additive) | +0.0437 (larger) | 16/16 | +0.0407 to +0.0516 | +0.031 to +0.052 |
| cams16 | plain | Learned − Lin all (both additive) | +0.0214 (larger) | 16/16 | +0.0209 to +0.0241 | +0.017 to +0.031 |
| cams16 | plain | Learned − Lin GT-masked (both additive) | +0.0209 (larger) | 16/16 | +0.0205 to +0.0246 | +0.024 to +0.035 |

## Supplementary S5. Earlier Development-Ledger Test Runs (`m3-oracle-v5/v6/v7` and `A05`; Motivation Only, Not Tier C or P)

> **Scope and non-blindness disclosure**: Earlier exploratory test runs on `s14/s17/s19` are summarized here strictly for methodological provenance (`Section 4.4`). `A05` used an earlier heuristic inferred topology (not the EM-learned formulation of Sections 3–5) with untuned gate weight `α = 0.6`, so the tune-scene value-selection qualifier does not apply to it. Within the three version series below, `m3-oracle-v6` test runs (`3/3`) carried `dirty` run-ledger flags (uncommitted repository edits during execution), as did four earlier ablation configurations and tune run `m3_tune_a05`. Because `Claim 1b` direction was visible from `A05–A07` (`A06–A07` were intermediate ablation variants not tabulated below), the confirmatory `Claim 1b` verdict in `Section 5` is disclosed as non-blind.

### Table S5.1. Earlier development-ledger test runs `m3-oracle-v5/v6/v7` and their run-ledger status (only `m3-oracle-v6` flagged `dirty` among these three)

| Run version | Protocol | Test runs flagged `dirty` | Row | `cams11` IDF1 | `cams11` hand-off F1 | `cams16` IDF1 | `cams16` hand-off F1 |
|---|---|---|---|---:|---:|---:|---:|
| `m3-oracle-v5` | plain (inter-camera only) | 0/3 dirty | Zero association (`A00`) | 0.5922 | 0.0000 | 0.3783 | 0.0000 |
| `m3-oracle-v5` | plain (inter-camera only) | 0/3 dirty | Appearance only (`A01`) | 0.6555 | 0.2344 | 0.4477 | 0.2098 |
| `m3-oracle-v5` | plain (inter-camera only) | 0/3 dirty | Zone-level oracle + untuned gate (`A04`, α = 0.6) | 0.6480 | 0.5889 | 0.4176 | 0.4277 |
| `m3-oracle-v5` | plain (inter-camera only) | 0/3 dirty | Earlier inferred topology + untuned gate (`A05`, α = 0.6) | 0.6170 | 0.3352 | 0.4233 | 0.2332 |
| `m3-oracle-v6` | + same-camera re-entry | 3/3 dirty | Zero association (`A00`) | 0.5922 | 0.0000 | 0.3783 | 0.0000 |
| `m3-oracle-v6` | + same-camera re-entry | 3/3 dirty | Appearance only (`A01`) | 0.7042 | 0.2310 | 0.4768 | 0.2452 |
| `m3-oracle-v6` | + same-camera re-entry | 3/3 dirty | Zone-level oracle + untuned gate (`A04`, α = 0.6) | 0.7583 | 0.6308 | 0.4540 | 0.4206 |
| `m3-oracle-v6` | + same-camera re-entry | 3/3 dirty | Earlier inferred topology + untuned gate (`A05`, α = 0.6) | 0.6637 | 0.2887 | 0.4513 | 0.1700 |
| `m3-oracle-v7` | + overlap hand-offs (matches `full`) | 0/3 dirty | Zero association (`A00`) | 0.5922 | 0.0000 | 0.3783 | 0.0000 |
| `m3-oracle-v7` | + overlap hand-offs (matches `full`) | 0/3 dirty | Appearance only (`A01`) | 0.6760 | 0.2269 | 0.5173 | 0.3198 |
| `m3-oracle-v7` | + overlap hand-offs (matches `full`) | 0/3 dirty | Zone-level oracle + untuned gate (`A04`, α = 0.6) | 0.7579 | 0.6363 | 0.5197 | 0.5565 |
| `m3-oracle-v7` | + overlap hand-offs (matches `full`) | 0/3 dirty | Earlier inferred topology + untuned gate (`A05`, α = 0.6) | 0.6580 | 0.2173 | 0.4663 | 0.2791 |

## Supplementary S6. Post-Hoc Test Compilations, Re-Matched IDF1, Multiplicity Adjustments, and Counterfactuals

> **Evidence level**: Tier T (`Tables S6.1–S6.2` post-hoc compilations of frozen `m4-v5` outputs) and Tier R (`Tables S6.3–S6.4` Round-1 post-hoc multiplicity `B = 10,000`, re-matched `IDF1`, and `s17` ground-truth cleaning counterfactual). Re-matched IDF1 (`Section 4.3`) recomputes optimal identity matching in every bootstrap resample (`55` of `72` rows at `30 s` blocks had unreliable BCa intervals and fell back to basic intervals; `3` of `40` claim comparisons differed in label on `cams11`: learned + additive minus Cho `3 s` + additive and minus Lin all + additive under `full`, and minus Cho `1.0 s` + additive under `plain`). Neither these sensitivity runs nor interval-type variants override `Table 4` / `Table 5` (`Tier C`).

### Table S6.1. Per-scene (`s14, s17, s19`) and pooled fixed-match `IDF1` differences, leave-one-scene-out signs, and net `ΔIDTP` (boxes; `Tier T`)

| Camera set | Comparison | `s14` diff | `s17` diff | `s19` diff | Pooled diff | Net `ΔIDTP` (boxes) | Leave-one-scene-out same sign (of 3) |
|---|---|---:|---:|---:|---:|---:|---:|
| cams11 | em_full − a01_full | +0.0336 | +0.0322 | +0.0150 | +0.0261 | +35,769 | 3/3 |
| cams11 | em_gatea_full − a01_full | +0.0101 | +0.0545 | +0.0263 | +0.0309 | +42,317 | 3/3 |
| cams11 | em_full − em_gatea_full | +0.0235 | −0.0223 | −0.0114 | −0.0048 | −6,548 | 2/3 |
| cams11 | em_full − oracle_bonus_full | −0.0555 | −0.0700 | −0.0477 | −0.0574 | −78,482 | 3/3 |
| cams11 | em_full − cho_bonus_full | +0.0155 | +0.0160 | −0.0118 | +0.0054 | +7,394 | 3/3 |
| cams11 | em_full − chow_bonus_full | +0.0191 | +0.0231 | +0.0038 | +0.0147 | +20,099 | 3/3 |
| cams11 | em_plain − a01_plain | +0.0023 | −0.0024 | −0.0103 | −0.0040 | −5,443 | 3/3 |
| cams11 | em_gatea_plain − a01_plain | −0.0333 | −0.0246 | −0.0266 | −0.0279 | −38,169 | 3/3 |
| cams11 | em_plain − em_gatea_plain | +0.0357 | +0.0222 | +0.0163 | +0.0239 | +32,726 | 3/3 |
| cams11 | em_plain − cho_bonus_plain | +0.0069 | +0.0067 | −0.0116 | −0.0001 | −149 | 2/3 |
| cams11 | em_plain − chow_bonus_plain | +0.0063 | −0.0021 | −0.0128 | −0.0037 | −5,011 | 2/3 |
| cams16 | em_full − a01_full | +0.0274 | +0.0381 | +0.0187 | +0.0272 | +67,995 | 3/3 |
| cams16 | em_gatea_full − a01_full | −0.0240 | +0.0075 | −0.0448 | −0.0227 | −56,646 | 3/3 |
| cams16 | em_full − em_gatea_full | +0.0513 | +0.0306 | +0.0635 | +0.0499 | +124,641 | 3/3 |
| cams16 | em_full − oracle_bonus_full | −0.0197 | −0.0362 | −0.0378 | −0.0319 | −79,694 | 3/3 |
| cams16 | em_full − cho_bonus_full | +0.0095 | +0.0206 | +0.0118 | +0.0138 | +34,439 | 3/3 |
| cams16 | em_full − chow_bonus_full | −0.0008 | +0.0037 | +0.0160 | +0.0072 | +18,050 | 3/3 |
| cams16 | em_plain − a01_plain | +0.0116 | +0.0348 | +0.0138 | +0.0195 | +48,777 | 3/3 |
| cams16 | em_gatea_plain − a01_plain | −0.0109 | +0.0012 | −0.0159 | −0.0092 | −23,036 | 3/3 |
| cams16 | em_plain − em_gatea_plain | +0.0225 | +0.0336 | +0.0297 | +0.0287 | +71,813 | 3/3 |
| cams16 | em_plain − cho_bonus_plain | +0.0103 | +0.0275 | +0.0084 | +0.0148 | +36,932 | 3/3 |
| cams16 | em_plain − chow_bonus_plain | −0.0031 | +0.0068 | +0.0003 | +0.0012 | +3,056 | 2/3 |

*Note:* Net `ΔIDTP` counts person × camera × frame identity true-positive boxes over the three test scenes (neither newly unique tracks nor duration). Per-scene differences that also appear in `Table S7.2` represent the exact same numerical evaluations (`Tier D` pre-specified vs `Tier T` compiled). Descriptive only; confirmatory verdicts appear in `Table 5`.

### Table S6.2. History-length curves on test scenes (`k = 1, 2, 4, 6` tune scenes; frozen hyperparameters; descriptive only)

| Camera set | Metric | Comparison | `k = 1`: mean (`jobs +/0/−`) | `k = 2`: mean (`jobs +/0/−`) | `k = 4`: mean (`jobs +/0/−`) | `k = 6`: mean (`jobs +/0/−`) |
|---|---|---|---|---|---|---|
| cams11 | IDF1 | em_full  −  a01_full | +0.0084 (11/0/7) | +0.0133 (33/0/12) | +0.0239 (41/0/4) | +0.0269 (3/0/0) |
| cams11 | IDF1 | em_gatea_full  −  a01_full | −0.0034 (9/0/9) | +0.0033 (28/0/17) | +0.0160 (35/0/10) | +0.0303 (3/0/0) |
| cams11 | IDF1 | em_full  −  em_gatea_full | +0.0118 (15/0/3) | +0.0100 (36/0/9) | +0.0080 (28/0/17) | −0.0034 (1/0/2) |
| cams11 | Hand-off F1 | em_full  −  a01_full | +0.0450 (12/0/6) | +0.1109 (45/0/0) | +0.1811 (45/0/0) | +0.2200 (3/0/0) |
| cams11 | Hand-off F1 | em_gatea_full  −  a01_full | +0.0475 (10/0/8) | +0.1190 (45/0/0) | +0.1986 (45/0/0) | +0.2328 (3/0/0) |
| cams11 | Hand-off F1 | em_full  −  em_gatea_full | −0.0025 (8/0/10) | −0.0081 (17/0/28) | −0.0175 (10/0/35) | −0.0128 (1/0/2) |
| cams16 | IDF1 | em_full  −  a01_full | +0.0113 (17/0/1) | +0.0123 (37/0/8) | +0.0224 (44/0/1) | +0.0281 (3/0/0) |
| cams16 | IDF1 | em_gatea_full  −  a01_full | −0.0873 (0/0/18) | −0.0600 (0/0/45) | −0.0318 (6/0/39) | −0.0204 (1/0/2) |
| cams16 | IDF1 | em_full  −  em_gatea_full | +0.0986 (18/0/0) | +0.0723 (45/0/0) | +0.0543 (45/0/0) | +0.0485 (3/0/0) |
| cams16 | Hand-off F1 | em_full  −  a01_full | +0.0798 (18/0/0) | +0.1010 (45/0/0) | +0.1367 (45/0/0) | +0.1480 (3/0/0) |
| cams16 | Hand-off F1 | em_gatea_full  −  a01_full | +0.0011 (10/0/8) | +0.0625 (33/0/12) | +0.1284 (45/0/0) | +0.1402 (3/0/0) |
| cams16 | Hand-off F1 | em_full  −  em_gatea_full | +0.0787 (18/0/0) | +0.0385 (31/0/14) | +0.0083 (15/0/30) | +0.0077 (1/0/2) |

*Note:* A job denotes one `(test scene, history subset)` combination (`18`, `45`, `45`, and `3` jobs over `6`, `15`, `15`, and `1` subsets for `k = 1, 2, 4, 6`). Each cell averages equally over subsets within scene and then across the three test scenes, explaining slight differences from frame-weighted pooled rows in `Table S6.1` (`+0.0281` vs `+0.0272` for `cams16`). Hyperparameters remained frozen across all `k`.

### Table S6.3. Round-1 multiplicity (`B = 10,000`), re-matched `IDF1`, and `s17` ground-truth cleaning counterfactual (`Tier R`)

| Diagnostic item | Scope | Summary result |
|---|---|---|
| Holm / Benjamini–Hochberg (`30 s` studentized 2-sided) | `36` confirmatory pairs | Fixed-match `IDF1`: `11/36` Holm $\le 0.05$, `24/36` BH-FDR $\le 0.05$; Hand-off F1: `31/36` Holm $\le 0.05$, `32/36` BH-FDR $\le 0.05$. |
| Re-matched `IDF1` (`B = 5,000` per resample) | `72` (`30 s`) / `40` claim comparisons | `55/72` lacked reliable BCa and used basic intervals; `3/40` claim labels shifted on `cams11` (`em_full − lin_all_bonus_full` and `em_full − chow_bonus_full` shifted to `not worse than`; `em_plain − cho_bonus_plain` shifted to `undetermined`). |
| Block `60 s` studentized vs BCa sensitivity | `36` confirmatory pairs (`IDF1`) | `4` rows differed under studentized vs BCa (`cams11 em_full − a01_full`, `cams11 em_gatea_full − a01_full`, `cams11 oracle_bonus_plain − oracle_gatea_plain`, `cams16 em_full − cho_bonus_full`). |
| `s17` duplicate ground-truth resolution counterfactual | `4` GT variants × `24` test arms | Maximum `|ΔIDF1|` across all 96 `(variant, arm)` evaluations = `0.000437` (max `|ΔHand-off F1| = 0.000000`), producing `0` verdict changes across all confirmatory comparisons. |

## Supplementary S7. Pre-Specified Secondary Output Tables (`m4-v5`; Evidence Tier D)

> **Evidence level**: Tier D (pre-specified in the analysis specification committed before test execution, third-party timestamped deposit pending per `Section 4.4`; co-reported, decides no confirmatory claim). Four specification items appear below: (1) all `27` test rows per camera set (`Table S7.1`, abridged); (2) point differences vs `A01` for opponents + additive and `α = 0.6` gate (`Table S7.2`); (3) interval-type × block-length sensitivity (`Table S7.4`, pre-specified rule columns; robust/hand-off sensitivity noted post hoc); (4) boundary proximity flags (four pre-specified borderline rows documented in `Section 5.2`; `0` rows flagged in `Table S7.3`). System-level comparisons (`Table S7.3`, e.g., learned + additive vs Cho/Lin native scoring) vary both topology and score rule simultaneously and are not evidence for `Claim 2`.

### Table S7.1. Pre-specified item `(1)`, abridged: per-scene (`s14, s17, s19`) and pooled `IDF1`, with pooled hand-off `P / R / F1` (`27` rows × `2` camera sets)

| Camera set | Row | `s14` IDF1 | `s17` IDF1 | `s19` IDF1 | Pooled IDF1 | Pooled hand-off `P / R / F1` |
|---|---|---:|---:|---:|---:|---|
| cams11 | `a00` | 0.5462 | 0.5714 | 0.6465 | **0.5922** | — / 0.0000 / 0.0000 |
| cams11 | `a01_full` | 0.6124 | 0.6159 | 0.7786 | **0.6760** | 0.2883 / 0.1871 / 0.2269 |
| cams11 | `a01_plain` | 0.6206 | 0.6353 | 0.7007 | **0.6555** | 0.1975 / 0.2881 / 0.2344 |
| cams11 | `cho` | 0.5603 | 0.5873 | 0.6550 | **0.6048** | 0.6429 / 0.2323 / 0.3412 |
| cams11 | `cho_bonus_full` | 0.6305 | 0.6322 | 0.8054 | **0.6968** | 0.4403 / 0.3200 / 0.3707 |
| cams11 | `cho_bonus_plain` | 0.6160 | 0.6262 | 0.7020 | **0.6517** | 0.2553 / 0.3777 / 0.3047 |
| cams11 | `chow` | 0.5703 | 0.5981 | 0.6576 | **0.6123** | 0.7047 / 0.3174 / 0.4377 |
| cams11 | `chow_bonus_full` | 0.6269 | 0.6250 | 0.7898 | **0.6875** | 0.4732 / 0.3768 / 0.4195 |
| cams11 | `chow_bonus_plain` | 0.6166 | 0.6350 | 0.7032 | **0.6552** | 0.2261 / 0.3307 / 0.2686 |
| cams11 | `em_full` | 0.6460 | 0.6481 | 0.7936 | **0.7022** | 0.7121 / 0.3245 / 0.4458 |
| cams11 | `em_gate_full` | 0.5949 | 0.6610 | 0.7729 | **0.6837** | 0.6317 / 0.3528 / 0.4528 |
| cams11 | `em_gate_plain` | 0.5670 | 0.6017 | 0.6693 | **0.6169** | 0.3702 / 0.3768 / 0.3735 |
| cams11 | `em_gatea_full` | 0.6225 | 0.6704 | 0.8050 | **0.7069** | 0.7176 / 0.3351 / 0.4569 |
| cams11 | `em_gatea_plain` | 0.5872 | 0.6107 | 0.6741 | **0.6276** | 0.4124 / 0.4184 / 0.4154 |
| cams11 | `em_plain` | 0.6229 | 0.6329 | 0.6904 | **0.6516** | 0.3211 / 0.3413 / 0.3309 |
| cams11 | `lin_all` | 0.5761 | 0.5905 | 0.6567 | **0.6112** | 0.2860 / 0.1427 / 0.1904 |
| cams11 | `lin_all_bonus_full` | 0.6235 | 0.6282 | 0.7885 | **0.6870** | 0.3359 / 0.2367 / 0.2777 |
| cams11 | `lin_all_bonus_plain` | 0.6197 | 0.6228 | 0.7023 | **0.6517** | 0.2247 / 0.3271 / 0.2664 |
| cams11 | `lin_gt` | 0.5610 | 0.5910 | 0.6571 | **0.6071** | 0.4189 / 0.1968 / 0.2678 |
| cams11 | `lin_gt_bonus_full` | 0.6295 | 0.6400 | 0.7877 | **0.6924** | 0.3974 / 0.3005 / 0.3422 |
| cams11 | `lin_gt_bonus_plain` | 0.6269 | 0.6305 | 0.7006 | **0.6558** | 0.2334 / 0.3404 / 0.2770 |
| cams11 | `oracle_bonus_full` | 0.7015 | 0.7181 | 0.8413 | **0.7595** | 0.7704 / 0.5957 / 0.6719 |
| cams11 | `oracle_bonus_plain` | 0.6346 | 0.6601 | 0.7169 | **0.6740** | 0.4885 / 0.5860 / 0.5328 |
| cams11 | `oracle_gate_full` | 0.6614 | 0.7199 | 0.8666 | **0.7579** | 0.6770 / 0.6002 / 0.6363 |
| cams11 | `oracle_gate_plain` | 0.6045 | 0.6315 | 0.6966 | **0.6480** | 0.5946 / 0.5833 / 0.5889 |
| cams11 | `oracle_gatea_full` | 0.7043 | 0.7655 | 0.8794 | **0.7904** | 0.7745 / 0.6392 / 0.7004 |
| cams11 | `oracle_gatea_plain` | 0.6059 | 0.6462 | 0.7006 | **0.6548** | 0.6588 / 0.6480 / 0.6534 |
| cams16 | `a00` | 0.3488 | 0.3844 | 0.3959 | **0.3783** | — / 0.0000 / 0.0000 |
| cams16 | `a01_full` | 0.4871 | 0.5035 | 0.5507 | **0.5173** | 0.3837 / 0.2741 / 0.3198 |
| cams16 | `a01_plain` | 0.4350 | 0.4580 | 0.4495 | **0.4477** | 0.1985 / 0.2225 / 0.2098 |
| cams16 | `cho` | 0.3699 | 0.4083 | 0.4107 | **0.3977** | 0.7683 / 0.2605 / 0.3891 |
| cams16 | `cho_bonus_full` | 0.5050 | 0.5210 | 0.5577 | **0.5307** | 0.4901 / 0.3860 / 0.4319 |
| cams16 | `cho_bonus_plain` | 0.4363 | 0.4653 | 0.4548 | **0.4524** | 0.2386 / 0.2670 / 0.2520 |
| cams16 | `chow` | 0.3880 | 0.4199 | 0.4215 | **0.4110** | 0.6843 / 0.2941 / 0.4114 |
| cams16 | `chow_bonus_full` | 0.5153 | 0.5379 | 0.5535 | **0.5373** | 0.4935 / 0.4013 / 0.4426 |
| cams16 | `chow_bonus_plain` | 0.4497 | 0.4860 | 0.4630 | **0.4660** | 0.2621 / 0.2439 / 0.2527 |
| cams16 | `em_full` | 0.5145 | 0.5416 | 0.5694 | **0.5445** | 0.5236 / 0.4240 / 0.4686 |
| cams16 | `em_gate_full` | 0.4367 | 0.4991 | 0.4891 | **0.4764** | 0.5593 / 0.3881 / 0.4582 |
| cams16 | `em_gate_plain` | 0.4099 | 0.4361 | 0.4306 | **0.4260** | 0.3023 / 0.2629 / 0.2812 |
| cams16 | `em_gatea_full` | 0.4631 | 0.5111 | 0.5060 | **0.4946** | 0.6045 / 0.3786 / 0.4656 |
| cams16 | `em_gatea_plain` | 0.4240 | 0.4592 | 0.4336 | **0.4385** | 0.3483 / 0.2737 / 0.3066 |
| cams16 | `em_plain` | 0.4466 | 0.4928 | 0.4633 | **0.4672** | 0.2633 / 0.2534 / 0.2583 |
| cams16 | `lin_all` | 0.3725 | 0.4032 | 0.4075 | **0.3957** | 0.2543 / 0.0899 / 0.1328 |
| cams16 | `lin_all_bonus_full` | 0.5030 | 0.5073 | 0.5422 | **0.5198** | 0.3710 / 0.2785 / 0.3182 |
| cams16 | `lin_all_bonus_plain` | 0.4309 | 0.4579 | 0.4507 | **0.4469** | 0.1985 / 0.2232 / 0.2101 |
| cams16 | `lin_gt` | 0.3699 | 0.4059 | 0.4010 | **0.3932** | 0.2866 / 0.1075 / 0.1564 |
| cams16 | `lin_gt_bonus_full` | 0.4784 | 0.5084 | 0.5579 | **0.5190** | 0.3964 / 0.3114 / 0.3488 |
| cams16 | `lin_gt_bonus_plain` | 0.4327 | 0.4612 | 0.4482 | **0.4475** | 0.2070 / 0.2320 / 0.2188 |
| cams16 | `oracle_bonus_full` | 0.5342 | 0.5778 | 0.6072 | **0.5764** | 0.5985 / 0.5132 / 0.5526 |
| cams16 | `oracle_bonus_plain` | 0.4491 | 0.4863 | 0.4660 | **0.4671** | 0.3350 / 0.3202 / 0.3274 |
| cams16 | `oracle_gate_full` | 0.4932 | 0.5118 | 0.5459 | **0.5197** | 0.5968 / 0.5214 / 0.5565 |
| cams16 | `oracle_gate_plain` | 0.3986 | 0.4376 | 0.4166 | **0.4176** | 0.5994 / 0.3324 / 0.4277 |
| cams16 | `oracle_gatea_full` | 0.5291 | 0.5450 | 0.5653 | **0.5483** | 0.6500 / 0.5305 / 0.5842 |
| cams16 | `oracle_gatea_plain` | 0.4052 | 0.4411 | 0.4180 | **0.4212** | 0.6221 / 0.3416 / 0.4410 |

*Note:* `IDP = IDR = IDF1` identically under this front-end evaluator (`Section 5.1`). Per-scene hand-off metrics and GT hand-off counts are archived in CSV; pooled rows match `Table 4`. Zero-association (`a00`) predicts no hand-off links, leaving hand-off precision undefined (`—`).

### Table S7.2. Pre-specified item `(2)`: fixed-match `IDF1` point differences vs `A01` (no confidence intervals; `Claims 1a/1b` rows repeated for reference)

| Camera set | Comparison | Pooled diff | `s14` diff | `s17` diff | `s19` diff | Positive scenes |
|---|---|---:|---:|---:|---:|---:|
| cams11 | cho_bonus_full − a01_full | +0.0207 | +0.0181 | +0.0162 | +0.0268 | 3/3 |
| cams11 | chow_bonus_full − a01_full | +0.0115 | +0.0145 | +0.0091 | +0.0112 | 3/3 |
| cams11 | lin_all_bonus_full − a01_full | +0.0110 | +0.0111 | +0.0123 | +0.0099 | 3/3 |
| cams11 | lin_gt_bonus_full − a01_full | +0.0164 | +0.0171 | +0.0240 | +0.0090 | 3/3 |
| cams11 | em_gate_full − a01_full | +0.0077 | −0.0175 | +0.0451 | −0.0057 | 1/3 |
| cams11 | em_gatea_full − a01_full | +0.0309 | +0.0101 | +0.0545 | +0.0263 | 3/3 |
| cams11 | em_full − a01_full | +0.0261 | +0.0336 | +0.0322 | +0.0150 | 3/3 |
| cams11 | cho_bonus_plain − a01_plain | −0.0039 | −0.0045 | −0.0091 | +0.0013 | 1/3 |
| cams11 | chow_bonus_plain − a01_plain | −0.0003 | −0.0039 | −0.0003 | +0.0025 | 1/3 |
| cams11 | lin_all_bonus_plain − a01_plain | −0.0038 | −0.0009 | −0.0125 | +0.0016 | 1/3 |
| cams11 | lin_gt_bonus_plain − a01_plain | +0.0002 | +0.0063 | −0.0048 | −0.0001 | 1/3 |
| cams11 | em_gate_plain − a01_plain | −0.0386 | −0.0536 | −0.0336 | −0.0314 | 0/3 |
| cams11 | em_gatea_plain − a01_plain | −0.0279 | −0.0333 | −0.0246 | −0.0266 | 0/3 |
| cams11 | em_plain − a01_plain | −0.0040 | +0.0023 | −0.0024 | −0.0103 | 1/3 |
| cams16 | cho_bonus_full − a01_full | +0.0134 | +0.0179 | +0.0174 | +0.0070 | 3/3 |
| cams16 | chow_bonus_full − a01_full | +0.0200 | +0.0282 | +0.0344 | +0.0027 | 3/3 |
| cams16 | lin_all_bonus_full − a01_full | +0.0025 | +0.0160 | +0.0037 | −0.0086 | 2/3 |
| cams16 | lin_gt_bonus_full − a01_full | +0.0017 | −0.0087 | +0.0049 | +0.0072 | 2/3 |
| cams16 | em_gate_full − a01_full | −0.0409 | −0.0504 | −0.0044 | −0.0616 | 0/3 |
| cams16 | em_gatea_full − a01_full | −0.0227 | −0.0240 | +0.0075 | −0.0448 | 1/3 |
| cams16 | em_full − a01_full | +0.0272 | +0.0274 | +0.0381 | +0.0187 | 3/3 |
| cams16 | cho_bonus_plain − a01_plain | +0.0047 | +0.0013 | +0.0073 | +0.0054 | 3/3 |
| cams16 | chow_bonus_plain − a01_plain | +0.0183 | +0.0147 | +0.0280 | +0.0135 | 3/3 |
| cams16 | lin_all_bonus_plain − a01_plain | −0.0008 | −0.0041 | −0.0001 | +0.0012 | 1/3 |
| cams16 | lin_gt_bonus_plain − a01_plain | −0.0002 | −0.0023 | +0.0032 | −0.0013 | 1/3 |
| cams16 | em_gate_plain − a01_plain | −0.0217 | −0.0251 | −0.0218 | −0.0189 | 0/3 |
| cams16 | em_gatea_plain − a01_plain | −0.0092 | −0.0109 | +0.0012 | −0.0159 | 1/3 |
| cams16 | em_plain − a01_plain | +0.0195 | +0.0116 | +0.0348 | +0.0138 | 3/3 |

### Table S7.3. Plain-protocol system-level comparisons (`learned + additive` vs native `Cho / Lin`) and same-topology scoring contrasts (`opponent + additive` vs `opponent native`)

| Metric | Camera set | Comparison | Pooled diff | `95%` interval (`30 s` block BCa) | Positive scenes | Label (robust rule) / borderline |
|---|---|---|---:|---|---:|---|
| Fixed-match IDF1 | cams11 | em_plain − cho | +0.0467 | [+0.0370, +0.0581] | 3/3 | higher |
| Fixed-match IDF1 | cams11 | em_plain − chow | +0.0392 | [+0.0252, +0.0523] | 3/3 | higher |
| Fixed-match IDF1 | cams11 | em_plain − lin_all | +0.0404 | [+0.0259, +0.0531] | 3/3 | higher |
| Fixed-match IDF1 | cams11 | em_plain − lin_gt | +0.0445 | [+0.0319, +0.0564] | 3/3 | higher |
| Fixed-match IDF1 | cams11 | cho_bonus_plain − cho | +0.0469 | [+0.0332, +0.0615] | 3/3 | higher |
| Fixed-match IDF1 | cams11 | chow_bonus_plain − chow | +0.0429 | [+0.0299, +0.0570] | 3/3 | higher |
| Fixed-match IDF1 | cams11 | lin_all_bonus_plain − lin_all | +0.0406 | [+0.0226, +0.0629] | 3/3 | higher |
| Fixed-match IDF1 | cams11 | lin_gt_bonus_plain − lin_gt | +0.0487 | [+0.0348, +0.0660] | 3/3 | higher |
| Fixed-match IDF1 | cams16 | em_plain − cho | +0.0695 | [+0.0545, +0.0835] | 3/3 | higher |
| Fixed-match IDF1 | cams16 | em_plain − chow | +0.0563 | [+0.0419, +0.0713] | 3/3 | higher |
| Fixed-match IDF1 | cams16 | em_plain − lin_all | +0.0715 | [+0.0569, +0.0835] | 3/3 | higher |
| Fixed-match IDF1 | cams16 | em_plain − lin_gt | +0.0741 | [+0.0594, +0.0864] | 3/3 | higher |
| Fixed-match IDF1 | cams16 | cho_bonus_plain − cho | +0.0547 | [+0.0410, +0.0682] | 3/3 | higher |
| Fixed-match IDF1 | cams16 | chow_bonus_plain − chow | +0.0550 | [+0.0398, +0.0707] | 3/3 | higher |
| Fixed-match IDF1 | cams16 | lin_all_bonus_plain − lin_all | +0.0513 | [+0.0426, +0.0586] | 3/3 | higher |
| Fixed-match IDF1 | cams16 | lin_gt_bonus_plain − lin_gt | +0.0543 | [+0.0462, +0.0624] | 3/3 | higher |
| Hand-off F1 | cams11 | em_plain − cho | −0.0103 | [−0.0478, +0.0351] | 1/3 | not distinguishable |
| Hand-off F1 | cams11 | em_plain − chow | −0.1068 | [−0.1413, −0.0728] | 0/3 | lower |
| Hand-off F1 | cams11 | em_plain − lin_all | +0.1405 | [+0.1099, +0.1840] | 3/3 | higher |
| Hand-off F1 | cams11 | em_plain − lin_gt | +0.0631 | [+0.0257, +0.1105] | 3/3 | higher |
| Hand-off F1 | cams11 | cho_bonus_plain − cho | −0.0366 | [−0.0682, −0.0078] | 1/3 | not distinguishable (interval excludes 0, scenes inconsistent) |
| Hand-off F1 | cams11 | chow_bonus_plain − chow | −0.1691 | [−0.2049, −0.1391] | 0/3 | lower |
| Hand-off F1 | cams11 | lin_all_bonus_plain − lin_all | +0.0760 | [+0.0477, +0.1052] | 3/3 | higher |
| Hand-off F1 | cams11 | lin_gt_bonus_plain − lin_gt | +0.0092 | [−0.0254, +0.0392] | 2/3 | not distinguishable |
| Hand-off F1 | cams16 | em_plain − cho | −0.1308 | [−0.1612, −0.1014] | 0/3 | lower |
| Hand-off F1 | cams16 | em_plain − chow | −0.1531 | [−0.1779, −0.1259] | 0/3 | lower |
| Hand-off F1 | cams16 | em_plain − lin_all | +0.1254 | [+0.1047, +0.1467] | 3/3 | higher |
| Hand-off F1 | cams16 | em_plain − lin_gt | +0.1019 | [+0.0802, +0.1245] | 3/3 | higher |
| Hand-off F1 | cams16 | cho_bonus_plain − cho | −0.1371 | [−0.1684, −0.1072] | 0/3 | lower |
| Hand-off F1 | cams16 | chow_bonus_plain − chow | −0.1587 | [−0.1864, −0.1315] | 0/3 | lower |
| Hand-off F1 | cams16 | lin_all_bonus_plain − lin_all | +0.0773 | [+0.0562, +0.1036] | 3/3 | higher |
| Hand-off F1 | cams16 | lin_gt_bonus_plain − lin_gt | +0.0624 | [+0.0411, +0.0848] | 3/3 | higher |

*Note:* All intervals in Table S7.3 follow the robust rule; `0` of `32` rows are within `0.002` of `0` (`borderline`). Neither group decides `Claim 2`.

### Table S7.4. Pre-specified interval sensitivity (item `(3)`): claim comparisons whose verdict differs across `BCa / basic / percentile / studentized` at `30 s` or `60 s` blocks (`9` of `80` rows)

| Block (`s`) | Camera set | Comparison | Pre-specified rule | `BCa` | `Basic` | `Percentile` | `Studentized` |
|---:|---|---|---|---|---|---|---|
| 30 | cams11 | em_full − lin_all_bonus_full | non-inferiority | undetermined | not worse than | undetermined | undetermined |
| 30 | cams11 | em_plain − cho_bonus_plain | non-inferiority | not worse than | undetermined | not worse than | undetermined |
| 60 | cams16 | em_full − cho_bonus_full | non-inferiority | not worse than | not worse than | not worse than | undetermined |
| 60 | cams16 | em_full − chow_bonus_full | non-inferiority | not worse than | not worse than | not worse than | undetermined |
| 60 | cams16 | em_plain − chow_bonus_plain | non-inferiority | not worse than | not worse than | not worse than | undetermined |
| 60 | cams11 | em_full − a01_full | non-inferiority | not worse than | not worse than | not worse than | undetermined |
| 60 | cams11 | em_gatea_full − a01_full | robust | higher | higher | higher | not distinguishable |
| 60 | cams11 | em_plain − oracle_bonus_plain | robust | lower | lower | lower | not distinguishable |
| 60 | cams11 | oracle_bonus_plain − oracle_gatea_plain | robust | higher | higher | higher | not distinguishable |

*Note:* Each row uses its claim’s pre-specified verdict rule (`non-inferiority` for `1a`, `2`, `2w`; `robust` otherwise); `30 s` `BCa` entries match the primary verdicts in `Table 5`. Post-hoc sensitivity of secondary robust tags on non-inferiority claims and hand-off F1 (computed outside item `(3)`): `1a` (`cams11 full`) shifts from `higher` to `not distinguishable` under `30 s` studentized and all `60 s` intervals (`60 s` BCa `[−0.0095, +0.0550]`); `em − cho_bonus` (`cams16 full`) holds `higher` only under `30 s` BCa/percentile, and `em_plain − cho_bonus_plain` (`cams16 plain`) shifts only under `60 s` studentized; for hand-off F1 (`Tier D`), `3/72` robust labels change across the `8` combinations.

## Supplementary S8. Full Round-1 Controls (`Delta-1..4`, `LOSO-10`, ID-Free Rule, and 25-Camera Site Records)

> **Evidence level**: Tier R (`Tables S8.1–S8.4`, post-hoc MTMMC GT-tracklet controls with $B = 10{,}000$ block bootstrap and 10-scene `LOSO-10`) and Tier L (`Tables S8.5–S8.6`, 25-camera construction-site wall-clock alignment slots and full `Regime F / S` association ledger).

### Table S8.1. Complete Round-1 MTMMC controls (`30 s` block BCa, $B = 10{,}000$, fixed-match `IDF1`)

| Camera set | Control group | Comparison | Pooled diff (`95%` CI) | `s14 / s17 / s19` (`pos/3`) |
|---|---|---|---:|---|
| cams11 | Pure gate (`α = 1.0`) | em_puregate_full − a01_full | +0.0239 ([−0.0010, +0.0465]) | +0.0106 / +0.0494 / +0.0118 (3/3) |
| cams11 | Pure gate (`α = 1.0`) | em_full − em_puregate_full | +0.0022 ([−0.0160, +0.0223]) | +0.0230 / −0.0172 / +0.0032 (2/3) |
| cams11 | Pure gate (`α = 1.0`) | em_puregate_plain − a01_plain | −0.0290 ([−0.0441, −0.0152]) | −0.0365 / −0.0217 / −0.0295 (0/3) |
| cams11 | Pure gate (`α = 1.0`) | em_plain − em_puregate_plain | +0.0250 ([+0.0081, +0.0435]) | +0.0388 / +0.0193 / +0.0193 (3/3) |
| cams11 | Symmetric `V_gate` vs `V_add` | em_sym_add_full − em_sym_gate_full | −0.0048 ([−0.0205, +0.0102]) | +0.0235 / −0.0223 / −0.0114 (1/3) |
| cams11 | Symmetric `V_gate` vs `V_add` | em_sym_add_plain − em_sym_gate_plain | +0.0215 ([+0.0072, +0.0382]) | +0.0330 / +0.0266 / +0.0081 (3/3) |
| cams11 | Budget-matched (`140` cells) | ours_b140_full − a01_full | +0.0025 ([−0.0154, +0.0222]) | +0.0179 / +0.0079 / −0.0143 (2/3) |
| cams11 | Budget-matched (`140` cells) | ours_b140_full − cho_b140_bonus_full | −0.0183 ([−0.0364, −0.0011]) | −0.0002 / −0.0083 / −0.0411 (0/3) |
| cams11 | Budget-matched (`140` cells) | ours_b140_full − lin_all_b140_bonus_full | −0.0134 ([−0.0291, +0.0032]) | +0.0039 / −0.0223 / −0.0189 (1/3) |
| cams11 | Budget-matched (`140` cells) | ours_b140_plain − a01_plain | −0.0011 ([−0.0098, +0.0070]) | +0.0016 / −0.0077 / +0.0026 (2/3) |
| cams11 | Temporal prior ablation (`full`) | ours_kde_only_full − a01_full | +0.0078 ([−0.0111, +0.0264]) | +0.0146 / −0.0009 / +0.0102 (2/3) |
| cams11 | Temporal prior ablation (`full`) | ours_bin_only_full − a01_full | +0.0249 ([+0.0047, +0.0429]) | +0.0265 / +0.0329 / +0.0167 (3/3) |
| cams11 | Temporal prior ablation (`full`) | em_full − ours_kde_only_full | +0.0184 ([+0.0030, +0.0334]) | +0.0190 / +0.0331 / +0.0048 (3/3) |
| cams11 | Multi-threshold Lin (`full`) | em_full − lin_all_multi_bonus_full | +0.0104 ([−0.0113, +0.0296]) | +0.0165 / +0.0063 / +0.0092 (3/3) |
| cams11 | Multi-threshold Lin (`full`) | em_full − lin_gt_multi_bonus_full | −0.0155 ([−0.0398, +0.0047]) | +0.0031 / −0.0048 / −0.0395 (1/3) |
| cams16 | Pure gate (`α = 1.0`) | em_puregate_full − a01_full | −0.0218 ([−0.0324, −0.0104]) | −0.0209 / +0.0062 / −0.0438 (1/3) |
| cams16 | Pure gate (`α = 1.0`) | em_full − em_puregate_full | +0.0490 ([+0.0372, +0.0622]) | +0.0483 / +0.0319 / +0.0625 (3/3) |
| cams16 | Pure gate (`α = 1.0`) | em_puregate_plain − a01_plain | −0.0096 ([−0.0222, +0.0011]) | −0.0109 / +0.0006 / −0.0164 (1/3) |
| cams16 | Pure gate (`α = 1.0`) | em_plain − em_puregate_plain | +0.0291 ([+0.0135, +0.0452]) | +0.0225 / +0.0342 / +0.0302 (3/3) |
| cams16 | Symmetric `V_gate` vs `V_add` | em_sym_add_full − em_sym_gate_full | +0.0418 ([+0.0231, +0.0620]) | +0.0485 / +0.0134 / +0.0584 (3/3) |
| cams16 | Symmetric `V_gate` vs `V_add` | em_sym_add_plain − em_sym_gate_plain | +0.0287 ([+0.0128, +0.0462]) | +0.0225 / +0.0336 / +0.0297 (3/3) |
| cams16 | Budget-matched (`140` cells) | ours_b140_full − a01_full | +0.0225 ([+0.0103, +0.0356]) | +0.0121 / +0.0138 / +0.0370 (3/3) |
| cams16 | Budget-matched (`140` cells) | ours_b140_full − cho_b140_bonus_full | +0.0140 ([+0.0048, +0.0225]) | +0.0080 / +0.0039 / +0.0262 (3/3) |
| cams16 | Budget-matched (`140` cells) | ours_b140_full − lin_all_b140_bonus_full | +0.0106 ([−0.0020, +0.0219]) | −0.0114 / +0.0056 / +0.0310 (2/3) |
| cams16 | Budget-matched (`140` cells) | ours_b140_plain − a01_plain | +0.0131 ([+0.0035, +0.0245]) | +0.0037 / +0.0289 / +0.0081 (3/3) |
| cams16 | Temporal prior ablation (`full`) | ours_kde_only_full − a01_full | +0.0166 ([+0.0004, +0.0311]) | −0.0016 / +0.0268 / +0.0227 (2/3) |
| cams16 | Temporal prior ablation (`full`) | ours_bin_only_full − a01_full | +0.0191 ([+0.0097, +0.0294]) | +0.0204 / +0.0370 / +0.0045 (3/3) |
| cams16 | Temporal prior ablation (`full`) | em_full − ours_kde_only_full | +0.0106 ([−0.0048, +0.0269]) | +0.0290 / +0.0112 / −0.0039 (2/3) |
| cams16 | Multi-threshold Lin (`full`) | em_full − lin_all_multi_bonus_full | +0.0267 ([+0.0149, +0.0391]) | +0.0228 / +0.0407 / +0.0190 (3/3) |
| cams16 | Multi-threshold Lin (`full`) | em_full − lin_gt_multi_bonus_full | +0.0243 ([+0.0117, +0.0371]) | +0.0306 / +0.0341 / +0.0121 (3/3) |

### Table S8.2. `Delta-1` (joint window sweep), `Delta-2` (`2 × 2` candidate set × score form), and `Delta-3a` (`w_p` weight sweep) (`30 s` BCa, $B = 10{,}000$, `IDF1`)

| Camera set | Contrast (`Delta-1/2/3a`) | Pooled diff (`95%` CI) | Pos. scenes (`B = 10k`) | Pre-specified Tier R label |
|---|---|---:|---:|---|
| cams11 | em_full − em_gatea_tunedwin_full | −0.0096 ([−0.0229, +0.0037]) | 1/3 | mixed scenes, interval contains 0 |
| cams11 | em_plain − em_gatea_tunedwin_plain | +0.0042 ([−0.0062, +0.0160]) | 2/3 | mixed scenes, interval contains 0 |
| cams11 | em_gatea_tunedwin_full − em_gatea_full | +0.0048 ([+0.0007, +0.0091]) | 2/3 | interval excludes 0, scenes inconsistent |
| cams11 | em_gatea_tunedwin_plain − em_gatea_plain | +0.0197 ([+0.0074, +0.0324]) | 3/3 | higher |
| cams11 | em_2x2_ME_cand_full | −0.0041 ([−0.0150, +0.0057]) | 2/3 | mixed scenes, interval contains 0 |
| cams11 | em_2x2_ME_form_full | −0.0007 ([−0.0111, +0.0092]) | 2/3 | mixed scenes, interval contains 0 |
| cams11 | em_2x2_inter_full | −0.0054 ([−0.0308, +0.0163]) | 2/3 | mixed scenes, interval contains 0 |
| cams11 | em_2x2_ME_cand_plain | +0.0284 ([+0.0171, +0.0400]) | 3/3 | higher |
| cams11 | em_2x2_ME_form_plain | −0.0045 ([−0.0135, +0.0034]) | 0/3 | scenes agree, interval contains 0 |
| cams11 | em_2x2_inter_plain | +0.0001 ([−0.0131, +0.0140]) | 2/3 | mixed scenes, interval contains 0 |
| cams11 | oracle_2x2_ME_cand_full | −0.0271 ([−0.0416, −0.0119]) | 1/3 | interval excludes 0, scenes inconsistent |
| cams11 | oracle_2x2_ME_form_full | −0.0037 ([−0.0101, +0.0028]) | 1/3 | mixed scenes, interval contains 0 |
| cams11 | oracle_2x2_ME_cand_plain | +0.0173 ([+0.0079, +0.0270]) | 3/3 | higher |
| cams11 | em_bonus_wp0_full − em_gatea_wp0_full | −0.0131 ([−0.0299, +0.0028]) | 1/3 | mixed scenes, interval contains 0 |
| cams11 | em_bonus_wp100_full − em_gatea_wp100_full | −0.0013 ([−0.0259, +0.0264]) | 1/3 | mixed scenes, interval contains 0 |
| cams16 | em_full − em_gatea_tunedwin_full | +0.0236 ([+0.0086, +0.0384]) | 3/3 | higher |
| cams16 | em_plain − em_gatea_tunedwin_plain | +0.0181 ([+0.0039, +0.0325]) | 3/3 | higher |
| cams16 | em_gatea_tunedwin_full − em_gatea_full | +0.0263 ([+0.0182, +0.0358]) | 3/3 | higher |
| cams16 | em_gatea_tunedwin_plain − em_gatea_plain | +0.0106 ([+0.0042, +0.0176]) | 3/3 | higher |
| cams16 | em_2x2_ME_cand_full | +0.0402 ([+0.0317, +0.0494]) | 3/3 | higher |
| cams16 | em_2x2_ME_form_full | +0.0096 ([+0.0010, +0.0177]) | 3/3 | higher |
| cams16 | em_2x2_inter_full | +0.0192 ([+0.0069, +0.0339]) | 3/3 | higher |
| cams16 | em_2x2_ME_cand_plain | +0.0254 ([+0.0126, +0.0401]) | 3/3 | higher |
| cams16 | em_2x2_ME_form_plain | +0.0033 ([−0.0012, +0.0080]) | 3/3 | scenes agree, interval contains 0 |
| cams16 | em_2x2_inter_plain | +0.0043 ([−0.0029, +0.0118]) | 3/3 | scenes agree, interval contains 0 |
| cams16 | oracle_2x2_ME_cand_full | +0.0264 ([+0.0158, +0.0380]) | 3/3 | higher |
| cams16 | oracle_2x2_ME_form_full | +0.0017 ([−0.0069, +0.0119]) | 2/3 | mixed scenes, interval contains 0 |
| cams16 | oracle_2x2_ME_cand_plain | +0.0450 ([+0.0323, +0.0569]) | 3/3 | higher |
| cams16 | em_bonus_wp0_full − em_gatea_wp0_full | +0.0384 ([+0.0224, +0.0517]) | 3/3 | higher |
| cams16 | em_bonus_wp100_full − em_gatea_wp100_full | +0.0450 ([+0.0322, +0.0588]) | 3/3 | higher |

### Table S8.3. `Delta-3b`: Cross-camera vs within-camera `IDTP` gains and out-of-window hand-off recall (`pooled_test` across `s14, s17, s19`)

| Camera set | Arm (`full` protocol) | `IDTP` cross gain vs `A00` (`boxes`) | Cross-cam `w-min / wh` | Non-window GT pairs | Non-window exact / connected recall | Within-window exact / connected recall |
|---|---|---:|---:|---:|---:|---:|
| cams11 | A01 (full) | +38,008 | 1.67 | 475 | 0.145 / 0.149 | 0.208 / 0.214 |
| cams11 | Learned + additive (full) | +51,141 | 2.24 | 475 | 0.036 / 0.036 | 0.534 / 0.534 |
| cams11 | Learned + tuned gate (α = 0.90, full) | +54,546 | 2.39 | 475 | 0.000 / 0.004 | 0.576 / 0.576 |
| cams11 | Learned + tuned-window gate (full) | +61,029 | 2.68 | 449 | 0.000 / 0.000 | 0.574 / 0.576 |
| cams11 | Oracle + additive (full) | +105,414 | 4.62 | 245 | 0.049 / 0.053 | 0.746 / 0.746 |
| cams11 | Oracle + tuned gate (α = 0.95 cams11 / 0.80 cams16, full) | +125,279 | 5.49 | 245 | 0.000 / 0.008 | 0.813 / 0.814 |
| cams16 | A01 (full) | +279,524 | 6.71 | 1,283 | 0.186 / 0.189 | 0.337 / 0.339 |
| cams16 | Learned + additive (full) | +344,832 | 8.28 | 1,283 | 0.193 / 0.197 | 0.597 / 0.599 |
| cams16 | Learned + tuned gate (α = 0.90, full) | +206,531 | 4.96 | 1,283 | 0.000 / 0.002 | 0.667 / 0.668 |
| cams16 | Learned + tuned-window gate (full) | +271,970 | 6.53 | 970 | 0.000 / 0.002 | 0.626 / 0.628 |
| cams16 | Oracle + additive (full) | +420,267 | 10.09 | 828 | 0.242 / 0.246 | 0.615 / 0.617 |
| cams16 | Oracle + tuned gate (α = 0.95 cams11 / 0.80 cams16, full) | +351,621 | 8.44 | 828 | 0.000 / 0.002 | 0.736 / 0.737 |

### Table S8.4. `Delta-4`: Complete nested leave-one-scene-out (`LOSO-10`, all 10 MTMMC labelled scenes; `IDF1` and `Hand-off F1`)

| Camera set | Metric | Comparison (`LOSO-10`) | Pooled diff (`95%` CI) | Scene mean (`95%` CI) | Pos. scenes (`of 10`) | 2-sided sign `p` / Wilcoxon `p` |
|---|---|---|---:|---:|---:|---|
| cams11 | IDF1 | em_b140_full − a01_full | +0.0124 ([+0.0054, +0.0199]) | +0.0133 ([+0.0063, +0.0207]) | 9/10 | 0.0215 / 0.0059 |
| cams11 | Hand-off F1 | em_b140_full − a01_full | +0.1340 ([+0.0943, +0.1729]) | +0.1350 ([+0.0956, +0.1734]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | em_gatea_b140_full − a01_full | −0.0154 ([−0.0351, +0.0042]) | −0.0155 ([−0.0344, +0.0040]) | 4/10 | 0.7539 / 0.2324 |
| cams11 | Hand-off F1 | em_gatea_b140_full − a01_full | +0.1938 ([+0.1534, +0.2307]) | +0.1924 ([+0.1535, +0.2287]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | em_gatea_win_full − a01_full | −0.0016 ([−0.0185, +0.0151]) | −0.0026 ([−0.0193, +0.0143]) | 4/10 | 0.7539 / 0.6250 |
| cams11 | Hand-off F1 | em_gatea_win_full − a01_full | +0.1567 ([+0.1258, +0.1852]) | +0.1549 ([+0.1238, +0.1839]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | em_b140_full − em_gatea_b140_full | +0.0278 ([+0.0099, +0.0448]) | +0.0288 ([+0.0105, +0.0452]) | 8/10 | 0.1094 / 0.0195 |
| cams11 | Hand-off F1 | em_b140_full − em_gatea_b140_full | −0.0598 ([−0.0879, −0.0326]) | −0.0574 ([−0.0864, −0.0295]) | 2/10 | 0.1094 / 0.0098 |
| cams11 | IDF1 | em_b140_full − em_gatea_win_full | +0.0140 ([−0.0021, +0.0304]) | +0.0159 ([−0.0013, +0.0316]) | 7/10 | 0.3438 / 0.1055 |
| cams11 | Hand-off F1 | em_b140_full − em_gatea_win_full | −0.0227 ([−0.0554, +0.0133]) | −0.0199 ([−0.0549, +0.0192]) | 2/10 | 0.1094 / 0.2324 |
| cams11 | IDF1 | em_gatea_win_full − em_gatea_b140_full | +0.0138 ([+0.0071, +0.0208]) | +0.0129 ([+0.0068, +0.0196]) | 9/10 | 0.0215 / 0.0039 |
| cams11 | Hand-off F1 | em_gatea_win_full − em_gatea_b140_full | −0.0371 ([−0.0571, −0.0170]) | −0.0375 ([−0.0595, −0.0162]) | 2/10 | 0.1094 / 0.0195 |
| cams11 | IDF1 | oracle_bonus_full − oracle_gatea_full | −0.0156 ([−0.0250, −0.0072]) | −0.0162 ([−0.0258, −0.0074]) | 1/10 | 0.0215 / 0.0098 |
| cams11 | Hand-off F1 | oracle_bonus_full − oracle_gatea_full | −0.0270 ([−0.0453, −0.0059]) | −0.0265 ([−0.0447, −0.0059]) | 2/10 | 0.1094 / 0.0371 |
| cams11 | IDF1 | oracle_bonus_full − a01_full | +0.1107 ([+0.0967, +0.1247]) | +0.1111 ([+0.0959, +0.1256]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | Hand-off F1 | oracle_bonus_full − a01_full | +0.4902 ([+0.4637, +0.5136]) | +0.4923 ([+0.4664, +0.5149]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | em_b140_full − oracle_bonus_full | −0.0983 ([−0.1110, −0.0853]) | −0.0977 ([−0.1116, −0.0836]) | 0/10 | 0.0020 / 0.0020 |
| cams11 | Hand-off F1 | em_b140_full − oracle_bonus_full | −0.3562 ([−0.3921, −0.3219]) | −0.3572 ([−0.3923, −0.3226]) | 0/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | em_b140_plain − a01_plain | −0.0013 ([−0.0041, +0.0014]) | −0.0013 ([−0.0042, +0.0016]) | 5/10 | 1.0000 / 0.5566 |
| cams11 | Hand-off F1 | em_b140_plain − a01_plain | +0.0366 ([+0.0246, +0.0513]) | +0.0363 ([+0.0243, +0.0504]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | em_gatea_b140_plain − a01_plain | −0.0245 ([−0.0304, −0.0187]) | −0.0246 ([−0.0305, −0.0185]) | 0/10 | 0.0020 / 0.0020 |
| cams11 | Hand-off F1 | em_gatea_b140_plain − a01_plain | +0.1397 ([+0.1197, +0.1600]) | +0.1416 ([+0.1207, +0.1621]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | em_gatea_win_plain − a01_plain | −0.0203 ([−0.0257, −0.0153]) | −0.0203 ([−0.0257, −0.0151]) | 0/10 | 0.0020 / 0.0020 |
| cams11 | Hand-off F1 | em_gatea_win_plain − a01_plain | +0.1301 ([+0.1170, +0.1438]) | +0.1313 ([+0.1176, +0.1452]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | em_b140_plain − em_gatea_b140_plain | +0.0232 ([+0.0182, +0.0291]) | +0.0233 ([+0.0184, +0.0292]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | Hand-off F1 | em_b140_plain − em_gatea_b140_plain | −0.1031 ([−0.1268, −0.0795]) | −0.1053 ([−0.1291, −0.0815]) | 0/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | em_b140_plain − em_gatea_win_plain | +0.0190 ([+0.0143, +0.0247]) | +0.0190 ([+0.0144, +0.0248]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | Hand-off F1 | em_b140_plain − em_gatea_win_plain | −0.0934 ([−0.1112, −0.0761]) | −0.0950 ([−0.1130, −0.0772]) | 0/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | em_gatea_win_plain − em_gatea_b140_plain | +0.0042 ([+0.0016, +0.0072]) | +0.0043 ([+0.0016, +0.0074]) | 9/10 | 0.0215 / 0.0137 |
| cams11 | Hand-off F1 | em_gatea_win_plain − em_gatea_b140_plain | −0.0096 ([−0.0226, +0.0017]) | −0.0103 ([−0.0230, +0.0014]) | 5/10 | 1.0000 / 0.3750 |
| cams11 | IDF1 | oracle_bonus_plain − oracle_gatea_plain | +0.0126 ([+0.0074, +0.0178]) | +0.0129 ([+0.0080, +0.0177]) | 9/10 | 0.0215 / 0.0039 |
| cams11 | Hand-off F1 | oracle_bonus_plain − oracle_gatea_plain | −0.1315 ([−0.1562, −0.1035]) | −0.1333 ([−0.1567, −0.1059]) | 0/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | oracle_bonus_plain − a01_plain | +0.0278 ([+0.0188, +0.0374]) | +0.0293 ([+0.0205, +0.0378]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | Hand-off F1 | oracle_bonus_plain − a01_plain | +0.3349 ([+0.3199, +0.3483]) | +0.3332 ([+0.3184, +0.3474]) | 10/10 | 0.0020 / 0.0020 |
| cams11 | IDF1 | em_b140_plain − oracle_bonus_plain | −0.0291 ([−0.0400, −0.0194]) | −0.0305 ([−0.0407, −0.0208]) | 0/10 | 0.0020 / 0.0020 |
| cams11 | Hand-off F1 | em_b140_plain − oracle_bonus_plain | −0.2983 ([−0.3129, −0.2836]) | −0.2969 ([−0.3117, −0.2821]) | 0/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_b140_full − a01_full | +0.0464 ([+0.0334, +0.0604]) | +0.0480 ([+0.0341, +0.0615]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | Hand-off F1 | em_b140_full − a01_full | +0.1919 ([+0.1700, +0.2117]) | +0.1892 ([+0.1671, +0.2109]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_gatea_b140_full − a01_full | +0.0035 ([−0.0123, +0.0212]) | +0.0059 ([−0.0095, +0.0215]) | 5/10 | 1.0000 / 0.6250 |
| cams16 | Hand-off F1 | em_gatea_b140_full − a01_full | +0.2095 ([+0.1843, +0.2311]) | +0.2057 ([+0.1788, +0.2307]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_gatea_win_full − a01_full | +0.0186 ([−0.0011, +0.0380]) | +0.0217 ([+0.0031, +0.0384]) | 8/10 | 0.1094 / 0.0488 |
| cams16 | Hand-off F1 | em_gatea_win_full − a01_full | +0.2226 ([+0.1988, +0.2421]) | +0.2186 ([+0.1925, +0.2418]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_b140_full − em_gatea_b140_full | +0.0429 ([+0.0277, +0.0572]) | +0.0421 ([+0.0269, +0.0575]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | Hand-off F1 | em_b140_full − em_gatea_b140_full | −0.0176 ([−0.0295, −0.0057]) | −0.0165 ([−0.0287, −0.0043]) | 2/10 | 0.1094 / 0.0371 |
| cams16 | IDF1 | em_b140_full − em_gatea_win_full | +0.0278 ([+0.0128, +0.0402]) | +0.0263 ([+0.0123, +0.0383]) | 9/10 | 0.0215 / 0.0098 |
| cams16 | Hand-off F1 | em_b140_full − em_gatea_win_full | −0.0307 ([−0.0409, −0.0205]) | −0.0295 ([−0.0405, −0.0180]) | 1/10 | 0.0215 / 0.0039 |
| cams16 | IDF1 | em_gatea_win_full − em_gatea_b140_full | +0.0151 ([+0.0044, +0.0267]) | +0.0158 ([+0.0051, +0.0277]) | 7/10 | 0.3438 / 0.0273 |
| cams16 | Hand-off F1 | em_gatea_win_full − em_gatea_b140_full | +0.0131 ([+0.0060, +0.0209]) | +0.0129 ([+0.0061, +0.0203]) | 8/10 | 0.1094 / 0.0098 |
| cams16 | IDF1 | oracle_bonus_full − oracle_gatea_full | +0.0092 ([−0.0089, +0.0267]) | +0.0080 ([−0.0096, +0.0251]) | 7/10 | 0.3438 / 0.4316 |
| cams16 | Hand-off F1 | oracle_bonus_full − oracle_gatea_full | −0.0247 ([−0.0478, −0.0025]) | −0.0245 ([−0.0477, −0.0019]) | 3/10 | 0.3438 / 0.1602 |
| cams16 | IDF1 | oracle_bonus_full − a01_full | +0.0608 ([+0.0530, +0.0702]) | +0.0613 ([+0.0528, +0.0714]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | Hand-off F1 | oracle_bonus_full − a01_full | +0.2667 ([+0.2429, +0.2890]) | +0.2651 ([+0.2422, +0.2875]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_b140_full − oracle_bonus_full | −0.0144 ([−0.0285, +0.0014]) | −0.0133 ([−0.0279, +0.0020]) | 2/10 | 0.1094 / 0.1309 |
| cams16 | Hand-off F1 | em_b140_full − oracle_bonus_full | −0.0748 ([−0.0971, −0.0529]) | −0.0760 ([−0.0998, −0.0528]) | 0/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_b140_plain − a01_plain | +0.0174 ([+0.0111, +0.0238]) | +0.0187 ([+0.0128, +0.0239]) | 9/10 | 0.0215 / 0.0039 |
| cams16 | Hand-off F1 | em_b140_plain − a01_plain | +0.0630 ([+0.0562, +0.0693]) | +0.0635 ([+0.0564, +0.0698]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_gatea_b140_plain − a01_plain | −0.0074 ([−0.0138, +0.0003]) | −0.0064 ([−0.0132, +0.0011]) | 3/10 | 0.3438 / 0.1055 |
| cams16 | Hand-off F1 | em_gatea_b140_plain − a01_plain | +0.1067 ([+0.0983, +0.1155]) | +0.1076 ([+0.0993, +0.1158]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_gatea_win_plain − a01_plain | +0.0066 ([−0.0022, +0.0162]) | +0.0083 ([−0.0003, +0.0170]) | 6/10 | 0.7539 / 0.1309 |
| cams16 | Hand-off F1 | em_gatea_win_plain − a01_plain | +0.1080 ([+0.0984, +0.1173]) | +0.1083 ([+0.0991, +0.1172]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_b140_plain − em_gatea_b140_plain | +0.0248 ([+0.0186, +0.0312]) | +0.0251 ([+0.0182, +0.0318]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | Hand-off F1 | em_b140_plain − em_gatea_b140_plain | −0.0437 ([−0.0518, −0.0359]) | −0.0442 ([−0.0517, −0.0367]) | 0/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_b140_plain − em_gatea_win_plain | +0.0108 ([+0.0048, +0.0161]) | +0.0103 ([+0.0042, +0.0163]) | 9/10 | 0.0215 / 0.0195 |
| cams16 | Hand-off F1 | em_b140_plain − em_gatea_win_plain | −0.0450 ([−0.0528, −0.0375]) | −0.0449 ([−0.0522, −0.0379]) | 0/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_gatea_win_plain − em_gatea_b140_plain | +0.0140 ([+0.0103, +0.0181]) | +0.0148 ([+0.0112, +0.0182]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | Hand-off F1 | em_gatea_win_plain − em_gatea_b140_plain | +0.0013 ([−0.0037, +0.0065]) | +0.0007 ([−0.0039, +0.0051]) | 6/10 | 0.7539 / 0.6953 |
| cams16 | IDF1 | oracle_bonus_plain − oracle_gatea_plain | +0.0412 ([+0.0366, +0.0467]) | +0.0417 ([+0.0369, +0.0473]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | Hand-off F1 | oracle_bonus_plain − oracle_gatea_plain | −0.1194 ([−0.1268, −0.1123]) | −0.1196 ([−0.1266, −0.1129]) | 0/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | oracle_bonus_plain − a01_plain | +0.0182 ([+0.0133, +0.0238]) | +0.0192 ([+0.0144, +0.0240]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | Hand-off F1 | oracle_bonus_plain − a01_plain | +0.1273 ([+0.1187, +0.1362]) | +0.1279 ([+0.1189, +0.1376]) | 10/10 | 0.0020 / 0.0020 |
| cams16 | IDF1 | em_b140_plain − oracle_bonus_plain | −0.0008 ([−0.0044, +0.0030]) | −0.0005 ([−0.0043, +0.0033]) | 4/10 | 0.7539 / 0.6953 |
| cams16 | Hand-off F1 | em_b140_plain − oracle_bonus_plain | −0.0643 ([−0.0704, −0.0589]) | −0.0645 ([−0.0711, −0.0586]) | 0/10 | 0.0020 / 0.0020 |

### Table S8.5. `Section 6.8` / `7.3` label-free deployment diagnostic (`self_edge_share < 0.25` vs `em_full_iso` / `A01` rule on construction sites)

| Site | Total EM `full` edges | Self-edges (`share`) | Cross-cam links (std / `iso`) | Dilution guard triggered (`>= 0.25`) | Selected rule | Resolved known TP / FP |
|---|---:|---:|---:|---|---|---|
| `site-SH` | 43 | 24 (0.5581) | 7 / 7 | False | `em_bonus_full` / `em_gatea_full` | 58 / 22 (`A01`: 38/17) |
| `site-JN` | 57 | 52 (0.9123) | 4 / 7 | True | `em_bonus_full_iso` / `em_gatea_full_iso` | 0 / 25 (`A01`: 3/16) |
| `site-XA` | 21 | 21 (1.0000) | 0 / 0 | True | `a01_full` / `a01_full` | 0 / 1 (`A01`: 0/1) |

### Table S8.6. Per-camera wall-clock OCR alignment coverage across all 25 active site cameras (`200 ms` grid)

| Site | Camera | Aligned / Total slots (`%`) | Unaligned slots | Gap runs | Max contiguous gap (`s`) |
|---|---|---:|---:|---:|---:|
| `site-SH` | `K98467919` | 8,950 / 8,950 (100.00%) | 0 | 0 | 0.0 |
| `site-SH` | `K98467934` | 8,934 / 8,950 (99.82%) | 16 | 1 | 3.2 |
| `site-SH` | `L32858653` | 8,941 / 8,950 (99.90%) | 9 | 1 | 1.8 |
| `site-SH` | `L32858679` | 8,940 / 8,950 (99.89%) | 10 | 1 | 2.0 |
| `site-SH` | `L32858681` | 8,950 / 8,950 (100.00%) | 0 | 0 | 0.0 |
| `site-SH` | `L32858686` | 8,929 / 8,950 (99.77%) | 21 | 1 | 4.2 |
| `site-SH` | `L32859191` | 8,942 / 8,950 (99.91%) | 8 | 1 | 1.6 |
| `site-SH` | `L32859255` | 8,941 / 8,950 (99.90%) | 9 | 1 | 1.8 |
| `site-XA` | `AF5939160` | 8,597 / 8,950 (96.06%) | 353 | 2 | 70.2 |
| `site-XA` | `AF5939247` | 8,617 / 8,950 (96.28%) | 333 | 2 | 65.8 |
| `site-XA` | `G64279480` | 3,268 / 8,950 (36.51%) | 5,682 | 1 | 1136.4 |
| `site-XA` | `J72304585` | 8,949 / 8,950 (99.99%) | 1 | 1 | 0.2 |
| `site-XA` | `J72304606` | 8,950 / 8,950 (100.00%) | 0 | 0 | 0.0 |
| `site-XA` | `J72304719` | 8,938 / 8,950 (99.87%) | 12 | 1 | 2.4 |
| `site-XA` | `J72304762` | 8,942 / 8,950 (99.91%) | 8 | 1 | 1.6 |
| `site-JN` | `ch02` | 9,001 / 18,000 (50.01%) | 8,999 | 15 | 171.4 |
| `site-JN` | `ch04` | 11,659 / 18,000 (64.77%) | 6,341 | 17 | 113.0 |
| `site-JN` | `ch11` | 11,420 / 18,000 (63.44%) | 6,580 | 65 | 145.0 |
| `site-JN` | `ch12` | 8,486 / 18,000 (47.14%) | 9,514 | 16 | 188.8 |
| `site-JN` | `ch13` | 9,101 / 18,000 (50.56%) | 8,899 | 18 | 404.2 |
| `site-JN` | `ch14` | 8,134 / 18,000 (45.19%) | 9,866 | 15 | 196.2 |
| `site-JN` | `ch16` | 16,559 / 18,000 (91.99%) | 1,441 | 17 | 69.8 |
| `site-JN` | `ch18` | 16,873 / 18,000 (93.74%) | 1,127 | 15 | 41.6 |
| `site-JN` | `ch22` | 15,942 / 18,000 (88.57%) | 2,058 | 35 | 92.0 |
| `site-JN` | `ch32` | 9,292 / 18,000 (51.62%) | 8,708 | 22 | 183.4 |

### Table S8.7. Full construction-site association ledger under `Regime F` and `Regime S` (`W` and `CF2`)

| Site | Regime / Protocol | Arm | Effective score threshold | Predicted clusters | Cross-camera hand-off links | Camera pairs covered (`in emp. graph`) |
|---|---|---|---:|---:|---:|---|
| `site-SH` | `F / W` | Cho (1.0 s) native | 0.4500 | 497 | 8 | 1 (1) |
| `site-SH` | `F / W` | Lin all native | 0.8000 | 445 | 60 | 6 (5) |
| `site-SH` | `F / W` | A01 (full) | 0.8500 | 140 | 156 | 15 (8) |
| `site-SH` | `F / W` | A01 (plain) | 0.8000 | 138 | 367 | 20 (8) |
| `site-SH` | `F / W` | Learned + fixed gate (α = 0.60, full) | 0.6000 | 188 | 80 | 3 (3) |
| `site-SH` | `F / W` | Learned + tuned gate (α = 0.90, full) | 0.7500 | 235 | 78 | 3 (3) |
| `site-SH` | `F / W` | Learned + tuned gate (α = 0.95, plain) | 0.7500 | 291 | 214 | 3 (3) |
| `site-SH` | `F / W` | Learned + additive (full) | 0.9000 | 187 | 105 | 9 (6) |
| `site-SH` | `F / W` | Learned + additive (plain) | 0.8500 | 213 | 292 | 17 (8) |
| `site-SH` | `S / W` | Cho (1.0 s) native | 0.4943 | 490 | 15 | 1 (1) |
| `site-SH` | `S / W` | Lin all native | 0.8813 | 446 | 59 | 5 (5) |
| `site-SH` | `S / W` | A01 (full) | 0.9098 | 362 | 56 | 7 (5) |
| `site-SH` | `S / W` | A01 (plain) | 0.8813 | 343 | 162 | 13 (6) |
| `site-SH` | `S / W` | Learned + fixed gate (α = 0.60, full) | 0.6359 | 101 | 129 | 5 (5) |
| `site-SH` | `S / W` | Learned + tuned gate (α = 0.90, full) | 0.8038 | 226 | 88 | 5 (5) |
| `site-SH` | `S / W` | Learned + tuned gate (α = 0.95, plain) | 0.8273 | 324 | 181 | 7 (6) |
| `site-SH` | `S / W` | A01 (180 s horizon, full) | 0.9098 | 404 | 34 | 6 (5) |
| `site-SH` | `S / W` | Learned + additive (full) | 0.9598 | 253 | 81 | 5 (5) |
| `site-SH` | `S / W` | Learned + additive (plain) | 0.9313 | 377 | 128 | 7 (6) |
| `site-SH` | `S / CF2` | A01 (full) | 0.9098 | — | 41 | — |
| `site-SH` | `S / CF2` | Learned + additive (full) | 0.9598 | — | 54 | — |
| `site-SH` | `S / CF2` | Learned + tuned gate (α = 0.90, full) | 0.8038 | — | 66 | — |
| `site-JN` | `F / W` | Cho (1.0 s) native | 0.4500 | 2,326 | 4 | 2 (0) |
| `site-JN` | `F / W` | Lin all native | 0.8000 | 2,208 | 122 | 22 (3) |
| `site-JN` | `F / W` | A01 (full) | 0.8500 | 593 | 99 | 26 (6) |
| `site-JN` | `F / W` | A01 (plain) | 0.8000 | 1,193 | 1137 | 35 (6) |
| `site-JN` | `F / W` | Learned + fixed gate (α = 0.60, full) | 0.6000 | 352 | 10 | 3 (1) |
| `site-JN` | `F / W` | Learned + tuned gate (α = 0.90, full) | 0.7500 | 502 | 10 | 3 (1) |
| `site-JN` | `F / W` | Learned + tuned gate (α = 0.95, plain) | 0.7500 | 1,202 | 1128 | 14 (2) |
| `site-JN` | `F / W` | Learned + additive (full) | 0.9000 | 484 | 17 | 9 (3) |
| `site-JN` | `F / W` | Learned + additive (plain) | 0.8500 | 1,507 | 823 | 28 (6) |
| `site-JN` | `S / W` | Cho (1.0 s) native | 0.4607 | 2,330 | 0 | 0 (0) |
| `site-JN` | `S / W` | Lin all native | 0.8376 | 2,315 | 15 | 1 (0) |
| `site-JN` | `S / W` | A01 (full) | 0.8867 | 1,015 | 25 | 16 (3) |
| `site-JN` | `S / W` | A01 (plain) | 0.8376 | 1,764 | 566 | 31 (6) |
| `site-JN` | `S / W` | Learned + fixed gate (α = 0.60, full) | 0.6220 | 534 | 42 | 4 (0) |
| `site-JN` | `S / W` | Learned + tuned gate (α = 0.90, full) | 0.7830 | 833 | 24 | 4 (0) |
| `site-JN` | `S / W` | Learned + tuned gate (α = 0.95, plain) | 0.7858 | 1,827 | 503 | 14 (2) |
| `site-JN` | `S / W` | A01 (180 s horizon, full) | 0.8867 | 1,442 | 5 | 5 (1) |
| `site-JN` | `S / W` | Learned + additive (full) | 0.9367 | 828 | 14 | 4 (0) |
| `site-JN` | `S / W` | Learned + additive (plain) | 0.8876 | 2,091 | 239 | 21 (2) |
| `site-JN` | `S / CF2` | A01 (full) | 0.8867 | — | 14 | — |
| `site-JN` | `S / CF2` | Learned + additive (full) | 0.9367 | — | 3 | — |
| `site-JN` | `S / CF2` | Learned + tuned gate (α = 0.90, full) | 0.7830 | — | 5 | — |
| `site-XA` | `F / W` | Cho (1.0 s) native | 0.4500 | 461 | 0 | 0 (0) |
| `site-XA` | `F / W` | Lin all native | 0.8000 | 445 | 16 | 3 (0) |
| `site-XA` | `F / W` | A01 (full) | 0.8500 | 165 | 13 | 5 (0) |
| `site-XA` | `F / W` | A01 (plain) | 0.8000 | 341 | 120 | 13 (1) |
| `site-XA` | `F / W` | Learned + fixed gate (α = 0.60, full) | 0.6000 | 121 | 0 | 0 (0) |
| `site-XA` | `F / W` | Learned + tuned gate (α = 0.90, full) | 0.7500 | 166 | 0 | 0 (0) |
| `site-XA` | `F / W` | Learned + tuned gate (α = 0.95, plain) | 0.7500 | 400 | 61 | 2 (0) |
| `site-XA` | `F / W` | Learned + additive (full) | 0.9000 | 133 | 2 | 1 (0) |
| `site-XA` | `F / W` | Learned + additive (plain) | 0.8500 | 386 | 75 | 7 (0) |
| `site-XA` | `S / W` | Cho (1.0 s) native | 0.4562 | 461 | 0 | 0 (0) |
| `site-XA` | `S / W` | Lin all native | 0.8631 | 456 | 5 | 1 (0) |
| `site-XA` | `S / W` | A01 (full) | 0.9093 | 266 | 1 | 1 (0) |
| `site-XA` | `S / W` | A01 (plain) | 0.8631 | 423 | 38 | 5 (0) |
| `site-XA` | `S / W` | Learned + fixed gate (α = 0.60, full) | 0.6356 | 146 | 0 | 0 (0) |
| `site-XA` | `S / W` | Learned + tuned gate (α = 0.90, full) | 0.8034 | 200 | 0 | 0 (0) |
| `site-XA` | `S / W` | Learned + tuned gate (α = 0.95, plain) | 0.8100 | 409 | 52 | 5 (1) |
| `site-XA` | `S / W` | A01 (180 s horizon, full) | 0.9093 | 301 | 1 | 1 (0) |
| `site-XA` | `S / W` | Learned + additive (full) | 0.9593 | 201 | 0 | 0 (0) |
| `site-XA` | `S / W` | Learned + additive (plain) | 0.9131 | 427 | 34 | 4 (0) |
| `site-XA` | `S / CF2` | A01 (full) | 0.9093 | — | 1 | — |
| `site-XA` | `S / CF2` | Learned + additive (full) | 0.9593 | — | 0 | — |
| `site-XA` | `S / CF2` | Learned + tuned gate (α = 0.90, full) | 0.8034 | — | 0 | — |
