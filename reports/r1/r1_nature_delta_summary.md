# MTMMC Second-Review Delta Controls & Mechanistic Summary (`m4-r1-nature-delta-v1`, Evidence Tier `R`, `2026-11-29 08:25`)

## 1. Delta-1: Joint Gate Window-Width (`k`) & Edge-Admission Tuning (`R1-M1`, `S4`)
- `cams11 em_full-em_gatea_bmatch_full` (gate pick `k3_m3_p0.05`, α=`0.9`, ms=`0.75`, n_cells=`1000`): obs `-0.0096`, 30s CI `[-0.0229, +0.0037]` (`1/3` pos, `mixed scenes, interval contains 0`)
- `cams11 em_sym_add_full-em_gatea_bmatch_full` (gate pick `k3_m3_p0.05`, α=`0.9`, ms=`0.75`, n_cells=`1000`): obs `-0.0096`, 30s CI `[-0.0229, +0.0037]` (`1/3` pos, `mixed scenes, interval contains 0`)
- `cams11 em_full-em_gatea_tunedwin_full` (gate pick `k3_m3_p0.05`, α=`0.9`, ms=`0.75`, n_cells=`2520`): obs `-0.0096`, 30s CI `[-0.0229, +0.0037]` (`1/3` pos, `mixed scenes, interval contains 0`)
- `cams11 em_sym_add_full-em_gatea_tunedwin_full` (gate pick `k3_m3_p0.05`, α=`0.9`, ms=`0.75`, n_cells=`2520`): obs `-0.0096`, 30s CI `[-0.0229, +0.0037]` (`1/3` pos, `mixed scenes, interval contains 0`)
- `cams11 em_full-em_gatea_infitwin_full` (gate pick `k3_m3_p0.05`, α=`0.9`, ms=`0.75`, n_cells=`840`): obs `-0.0096`, 30s CI `[-0.0229, +0.0037]` (`1/3` pos, `mixed scenes, interval contains 0`)
- `cams11 oracle_bonus_full-oracle_gatea_tunedwin_full` (gate pick `k6_m3_p0.05`, α=`0.9`, ms=`0.6`, n_cells=`2520`): obs `-0.0496`, 30s CI `[-0.0662, -0.0348]` (`0/3` pos, `lower`)
- `cams11 oracle_bonus_tunedwin_full-oracle_gatea_tunedwin_full` (gate pick `k6_m3_p0.05`, α=`0.9`, ms=`0.6`, n_cells=`2520`): obs `-0.0298`, 30s CI `[-0.0482, -0.0141]` (`0/3` pos, `lower`)
- `cams11 em_plain-em_gatea_bmatch_plain` (gate pick `k6_m2_p0.02`, α=`0.9`, ms=`0.75`, n_cells=`280`): obs `+0.0079`, 30s CI `[-0.0060, +0.0204]` (`2/3` pos, `mixed scenes, interval contains 0`)
- `cams11 em_sym_add_plain-em_gatea_bmatch_plain` (gate pick `k6_m2_p0.02`, α=`0.9`, ms=`0.75`, n_cells=`280`): obs `+0.0079`, 30s CI `[-0.0060, +0.0204]` (`2/3` pos, `mixed scenes, interval contains 0`)
- `cams11 em_plain-em_gatea_tunedwin_plain` (gate pick `k3_m2_p0.02`, α=`1`, ms=`0.8`, n_cells=`2520`): obs `+0.0042`, 30s CI `[-0.0062, +0.0160]` (`2/3` pos, `mixed scenes, interval contains 0`)
- `cams11 em_sym_add_plain-em_gatea_tunedwin_plain` (gate pick `k3_m2_p0.02`, α=`1`, ms=`0.8`, n_cells=`2520`): obs `+0.0042`, 30s CI `[-0.0062, +0.0160]` (`2/3` pos, `mixed scenes, interval contains 0`)
- `cams11 em_plain-em_gatea_infitwin_plain` (gate pick `k3_m2_p0.02`, α=`1`, ms=`0.8`, n_cells=`840`): obs `+0.0042`, 30s CI `[-0.0062, +0.0160]` (`2/3` pos, `mixed scenes, interval contains 0`)
- `cams11 oracle_bonus_plain-oracle_gatea_tunedwin_plain` (gate pick `k4_m3_p0.05`, α=`0.9`, ms=`0.6`, n_cells=`2520`): obs `+0.0187`, 30s CI `[+0.0073, +0.0297]` (`3/3` pos, `higher`)
- `cams11 oracle_bonus_tunedwin_plain-oracle_gatea_tunedwin_plain` (gate pick `k4_m3_p0.05`, α=`0.9`, ms=`0.6`, n_cells=`2520`): obs `+0.0166`, 30s CI `[+0.0046, +0.0287]` (`3/3` pos, `higher`)
- `cams16 em_full-em_gatea_bmatch_full` (gate pick `k4_m3_p0.05`, α=`0.95`, ms=`0.75`, n_cells=`1000`): obs `+0.0351`, 30s CI `[+0.0170, +0.0524]` (`3/3` pos, `higher`)
- `cams16 em_sym_add_full-em_gatea_bmatch_full` (gate pick `k4_m3_p0.05`, α=`0.95`, ms=`0.75`, n_cells=`1000`): obs `+0.0351`, 30s CI `[+0.0170, +0.0524]` (`3/3` pos, `higher`)
- `cams16 em_full-em_gatea_tunedwin_full` (gate pick `k6_m3_p0.05`, α=`0.9`, ms=`0.75`, n_cells=`2520`): obs `+0.0236`, 30s CI `[+0.0086, +0.0384]` (`3/3` pos, `higher`)
- `cams16 em_sym_add_full-em_gatea_tunedwin_full` (gate pick `k6_m3_p0.05`, α=`0.9`, ms=`0.75`, n_cells=`2520`): obs `+0.0236`, 30s CI `[+0.0086, +0.0384]` (`3/3` pos, `higher`)
- `cams16 em_full-em_gatea_infitwin_full` (gate pick `k4_m3_p0.05`, α=`0.9`, ms=`0.75`, n_cells=`840`): obs `+0.0329`, 30s CI `[+0.0197, +0.0464]` (`3/3` pos, `higher`)
- `cams16 oracle_bonus_full-oracle_gatea_tunedwin_full` (gate pick `k6_m2_p0.02`, α=`0.8`, ms=`0.7`, n_cells=`2520`): obs `+0.0056`, 30s CI `[-0.0100, +0.0210]` (`2/3` pos, `mixed scenes, interval contains 0`)
- `cams16 oracle_bonus_tunedwin_full-oracle_gatea_tunedwin_full` (gate pick `k6_m2_p0.02`, α=`0.8`, ms=`0.7`, n_cells=`2520`): obs `+0.0115`, 30s CI `[-0.0032, +0.0263]` (`1/3` pos, `mixed scenes, interval contains 0`)
- `cams16 em_plain-em_gatea_bmatch_plain` (gate pick `k4_m3_p0.05`, α=`0.9`, ms=`0.75`, n_cells=`280`): obs `+0.0201`, 30s CI `[+0.0074, +0.0345]` (`3/3` pos, `higher`)
- `cams16 em_sym_add_plain-em_gatea_bmatch_plain` (gate pick `k4_m3_p0.05`, α=`0.9`, ms=`0.75`, n_cells=`280`): obs `+0.0201`, 30s CI `[+0.0074, +0.0345]` (`3/3` pos, `higher`)
- `cams16 em_plain-em_gatea_tunedwin_plain` (gate pick `k4_m3_p0.05`, α=`0.95`, ms=`0.75`, n_cells=`2520`): obs `+0.0181`, 30s CI `[+0.0039, +0.0325]` (`3/3` pos, `higher`)
- `cams16 em_sym_add_plain-em_gatea_tunedwin_plain` (gate pick `k4_m3_p0.05`, α=`0.95`, ms=`0.75`, n_cells=`2520`): obs `+0.0181`, 30s CI `[+0.0039, +0.0325]` (`3/3` pos, `higher`)
- `cams16 em_plain-em_gatea_infitwin_plain` (gate pick `k4_m3_p0.05`, α=`0.95`, ms=`0.75`, n_cells=`840`): obs `+0.0181`, 30s CI `[+0.0039, +0.0325]` (`3/3` pos, `higher`)
- `cams16 oracle_bonus_plain-oracle_gatea_tunedwin_plain` (gate pick `k6_m2_p0.02`, α=`0.8`, ms=`0.65`, n_cells=`2520`): obs `+0.0350`, 30s CI `[+0.0230, +0.0459]` (`3/3` pos, `higher`)
- `cams16 oracle_bonus_tunedwin_plain-oracle_gatea_tunedwin_plain` (gate pick `k6_m2_p0.02`, α=`0.8`, ms=`0.65`, n_cells=`2520`): obs `+0.0345`, 30s CI `[+0.0221, +0.0461]` (`3/3` pos, `higher`)

## 2. Delta-2: Exact 2x2 Candidate Set x Score Form Ablation (`R2-M3`, `S1`)
- `cams11 em full`: ME_cand=`-0.0041` `[-0.0150, +0.0057]` | ME_form=`-0.0007` `[-0.0111, +0.0092]` | C_all(Add-Conv)=`-0.0033` | C_win(Add-Conv)=`+0.0020`
- `cams11 oracle full`: ME_cand=`-0.0271` `[-0.0416, -0.0119]` | ME_form=`-0.0037` `[-0.0101, +0.0028]` | C_all(Add-Conv)=`-0.0042` | C_win(Add-Conv)=`-0.0033`
- `cams11 em plain`: ME_cand=`+0.0284` `[+0.0171, +0.0400]` | ME_form=`-0.0045` `[-0.0135, +0.0034]` | C_all(Add-Conv)=`-0.0045` | C_win(Add-Conv)=`-0.0046`
- `cams11 oracle plain`: ME_cand=`+0.0173` `[+0.0079, +0.0270]` | ME_form=`+0.0018` `[-0.0017, +0.0050]` | C_all(Add-Conv)=`+0.0036` | C_win(Add-Conv)=`+0.0000`
- `cams16 em full`: ME_cand=`+0.0402` `[+0.0317, +0.0494]` | ME_form=`+0.0096` `[+0.0010, +0.0177]` | C_all(Add-Conv)=`+0.0192` | C_win(Add-Conv)=`+0.0001`
- `cams16 oracle full`: ME_cand=`+0.0264` `[+0.0158, +0.0380]` | ME_form=`+0.0017` `[-0.0069, +0.0119]` | C_all(Add-Conv)=`+0.0041` | C_win(Add-Conv)=`-0.0007`
- `cams16 em plain`: ME_cand=`+0.0254` `[+0.0126, +0.0401]` | ME_form=`+0.0033` `[-0.0012, +0.0080]` | C_all(Add-Conv)=`+0.0055` | C_win(Add-Conv)=`+0.0011`
- `cams16 oracle plain`: ME_cand=`+0.0450` `[+0.0323, +0.0569]` | ME_form=`+0.0009` `[-0.0042, +0.0063]` | C_all(Add-Conv)=`+0.0023` | C_win(Add-Conv)=`-0.0005`

## 3. Delta-3a: `(w_p, w_t)` Sensitivity (`R1-m6`)
- `cams11 em_bonus_full`: wp0:0.6838, wp100:0.7039, wp25:0.6919, wp50:0.7022, wp75:0.7069
- `cams11 oracle_bonus_full`: wp0:0.7535, wp100:0.7494, wp25:0.7605, wp50:0.7595, wp75:0.7706
- `cams11 em_bonus_plain`: wp0:0.6494, wp100:0.6532, wp25:0.6501, wp50:0.6516, wp75:0.6492
- `cams11 oracle_bonus_plain`: wp0:0.6677, wp100:0.6685, wp25:0.6712, wp50:0.6740, wp75:0.6701
- `cams16 em_bonus_full`: wp0:0.5339, wp100:0.5405, wp25:0.5415, wp50:0.5445, wp75:0.5484
- `cams16 oracle_bonus_full`: wp0:0.5631, wp100:0.5462, wp25:0.5503, wp50:0.5764, wp75:0.5808
- `cams16 em_bonus_plain`: wp0:0.4618, wp100:0.4592, wp25:0.4653, wp50:0.4672, wp75:0.4610
- `cams16 oracle_bonus_plain`: wp0:0.4685, wp100:0.4611, wp25:0.4666, wp50:0.4671, wp75:0.4677

## 4. Delta-3b: Exact IDTP Within vs Cross-Cam + Out-of-Window Recall (`S1`, `R3-M7`)
> Note: `pid_within = cam::pid` retains all within-camera cluster merges (direct self-reentry in `full` plus indirect 2-hop cross-camera round-trips `cam_A -> cam_B -> cam_A` in `plain`/`full`), while `d_idtp_cross = idtp_total - idtp_within_only` isolates purely cross-camera identity bridging.
- `cams11 em_full vs em_gatea_full`: `d_IDF1=-0.0048`, `d_IDTP_tot=-6548` (`d_within=-3143`, `d_cross=-3405`, `-0.15 w-min/wh`), nonwin_GT=`475` (`exact R`: `0.036` vs `0.000`, `conn R`: `0.036` vs `0.004`)
- `cams11 em_plain vs em_gatea_plain`: `d_IDF1=+0.0239`, `d_IDTP_tot=+32726` (`d_within=+4842`, `d_cross=+27884`, `+1.22 w-min/wh`), nonwin_GT=`376` (`exact R`: `0.128` vs `0.000`, `conn R`: `0.128` vs `0.000`)
- `cams11 em_full vs a01_full`: `d_IDF1=+0.0261`, `d_IDTP_tot=+35769` (`d_within=+22636`, `d_cross=+13133`, `+0.58 w-min/wh`), nonwin_GT=`475` (`exact R`: `0.036` vs `0.145`, `conn R`: `0.036` vs `0.149`)
- `cams11 em_plain vs a01_plain`: `d_IDF1=-0.0040`, `d_IDTP_tot=-5443` (`d_within=-398`, `d_cross=-5045`, `-0.22 w-min/wh`), nonwin_GT=`376` (`exact R`: `0.128` vs `0.239`, `conn R`: `0.128` vs `0.255`)
- `cams16 em_full vs em_gatea_full`: `d_IDF1=+0.0499`, `d_IDTP_tot=+124641` (`d_within=-13660`, `d_cross=+138301`, `+3.32 w-min/wh`), nonwin_GT=`1283` (`exact R`: `0.193` vs `0.000`, `conn R`: `0.197` vs `0.002`)
- `cams16 em_plain vs em_gatea_plain`: `d_IDF1=+0.0287`, `d_IDTP_tot=+71813` (`d_within=+3002`, `d_cross=+68811`, `+1.65 w-min/wh`), nonwin_GT=`1783` (`exact R`: `0.048` vs `0.000`, `conn R`: `0.049` vs `0.001`)
- `cams16 em_full vs a01_full`: `d_IDF1=+0.0272`, `d_IDTP_tot=+67995` (`d_within=+2687`, `d_cross=+65308`, `+1.57 w-min/wh`), nonwin_GT=`1283` (`exact R`: `0.193` vs `0.186`, `conn R`: `0.197` vs `0.189`)
- `cams16 em_plain vs a01_plain`: `d_IDF1=+0.0195`, `d_IDTP_tot=+48777` (`d_within=+203`, `d_cross=+48574`, `+1.17 w-min/wh`), nonwin_GT=`1783` (`exact R`: `0.048` vs `0.073`, `conn R`: `0.049` vs `0.075`)

## 5. Delta-4: 10-Scene Nested LOSO-10 Cross-Validation (`R1-M3`, `S6`)
- `cams11 em_b140_full-a01_full`: pooled=`+0.0124` `[+0.0054, +0.0199]`, mean=`+0.0133` (`9/10` pos, sign `p=0.02148`, Wilcoxon `p=0.005859`)
- `cams11 em_gatea_b140_full-a01_full`: pooled=`-0.0154` `[-0.0351, +0.0042]`, mean=`-0.0155` (`4/10` pos, sign `p=0.7539`, Wilcoxon `p=0.2324`)
- `cams11 em_gatea_win_full-a01_full`: pooled=`-0.0016` `[-0.0185, +0.0151]`, mean=`-0.0026` (`4/10` pos, sign `p=0.7539`, Wilcoxon `p=0.625`)
- `cams11 em_b140_full-em_gatea_b140_full`: pooled=`+0.0278` `[+0.0099, +0.0448]`, mean=`+0.0288` (`8/10` pos, sign `p=0.1094`, Wilcoxon `p=0.01953`)
- `cams11 em_b140_full-em_gatea_win_full`: pooled=`+0.0140` `[-0.0021, +0.0304]`, mean=`+0.0159` (`7/10` pos, sign `p=0.3438`, Wilcoxon `p=0.1055`)
- `cams11 em_gatea_win_full-em_gatea_b140_full`: pooled=`+0.0138` `[+0.0071, +0.0208]`, mean=`+0.0129` (`9/10` pos, sign `p=0.02148`, Wilcoxon `p=0.003906`)
- `cams11 oracle_bonus_full-oracle_gatea_full`: pooled=`-0.0156` `[-0.0250, -0.0072]`, mean=`-0.0162` (`1/10` pos, sign `p=0.02148`, Wilcoxon `p=0.009766`)
- `cams11 oracle_bonus_full-a01_full`: pooled=`+0.1107` `[+0.0967, +0.1247]`, mean=`+0.1111` (`10/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams11 em_b140_full-oracle_bonus_full`: pooled=`-0.0983` `[-0.1110, -0.0853]`, mean=`-0.0977` (`0/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams11 em_b140_plain-a01_plain`: pooled=`-0.0013` `[-0.0041, +0.0014]`, mean=`-0.0013` (`5/10` pos, sign `p=1`, Wilcoxon `p=0.5566`)
- `cams11 em_gatea_b140_plain-a01_plain`: pooled=`-0.0245` `[-0.0304, -0.0187]`, mean=`-0.0246` (`0/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams11 em_gatea_win_plain-a01_plain`: pooled=`-0.0203` `[-0.0257, -0.0153]`, mean=`-0.0203` (`0/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams11 em_b140_plain-em_gatea_b140_plain`: pooled=`+0.0232` `[+0.0182, +0.0291]`, mean=`+0.0233` (`10/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams11 em_b140_plain-em_gatea_win_plain`: pooled=`+0.0190` `[+0.0143, +0.0247]`, mean=`+0.0190` (`10/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams11 em_gatea_win_plain-em_gatea_b140_plain`: pooled=`+0.0042` `[+0.0016, +0.0072]`, mean=`+0.0043` (`9/10` pos, sign `p=0.02148`, Wilcoxon `p=0.01367`)
- `cams11 oracle_bonus_plain-oracle_gatea_plain`: pooled=`+0.0126` `[+0.0074, +0.0178]`, mean=`+0.0129` (`9/10` pos, sign `p=0.02148`, Wilcoxon `p=0.003906`)
- `cams11 oracle_bonus_plain-a01_plain`: pooled=`+0.0278` `[+0.0188, +0.0374]`, mean=`+0.0293` (`10/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams11 em_b140_plain-oracle_bonus_plain`: pooled=`-0.0291` `[-0.0400, -0.0194]`, mean=`-0.0305` (`0/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams16 em_b140_full-a01_full`: pooled=`+0.0464` `[+0.0334, +0.0604]`, mean=`+0.0480` (`10/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams16 em_gatea_b140_full-a01_full`: pooled=`+0.0035` `[-0.0123, +0.0212]`, mean=`+0.0059` (`5/10` pos, sign `p=1`, Wilcoxon `p=0.625`)
- `cams16 em_gatea_win_full-a01_full`: pooled=`+0.0186` `[-0.0011, +0.0380]`, mean=`+0.0217` (`8/10` pos, sign `p=0.1094`, Wilcoxon `p=0.04883`)
- `cams16 em_b140_full-em_gatea_b140_full`: pooled=`+0.0429` `[+0.0277, +0.0572]`, mean=`+0.0421` (`10/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams16 em_b140_full-em_gatea_win_full`: pooled=`+0.0278` `[+0.0128, +0.0402]`, mean=`+0.0263` (`9/10` pos, sign `p=0.02148`, Wilcoxon `p=0.009766`)
- `cams16 em_gatea_win_full-em_gatea_b140_full`: pooled=`+0.0151` `[+0.0044, +0.0267]`, mean=`+0.0158` (`7/10` pos, sign `p=0.3438`, Wilcoxon `p=0.02734`)
- `cams16 oracle_bonus_full-oracle_gatea_full`: pooled=`+0.0092` `[-0.0089, +0.0267]`, mean=`+0.0080` (`7/10` pos, sign `p=0.3438`, Wilcoxon `p=0.4316`)
- `cams16 oracle_bonus_full-a01_full`: pooled=`+0.0608` `[+0.0530, +0.0702]`, mean=`+0.0613` (`10/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams16 em_b140_full-oracle_bonus_full`: pooled=`-0.0144` `[-0.0285, +0.0014]`, mean=`-0.0133` (`2/10` pos, sign `p=0.1094`, Wilcoxon `p=0.1309`)
- `cams16 em_b140_plain-a01_plain`: pooled=`+0.0174` `[+0.0111, +0.0238]`, mean=`+0.0187` (`9/10` pos, sign `p=0.02148`, Wilcoxon `p=0.003906`)
- `cams16 em_gatea_b140_plain-a01_plain`: pooled=`-0.0074` `[-0.0138, +0.0003]`, mean=`-0.0064` (`3/10` pos, sign `p=0.3438`, Wilcoxon `p=0.1055`)
- `cams16 em_gatea_win_plain-a01_plain`: pooled=`+0.0066` `[-0.0022, +0.0162]`, mean=`+0.0083` (`6/10` pos, sign `p=0.7539`, Wilcoxon `p=0.1309`)
- `cams16 em_b140_plain-em_gatea_b140_plain`: pooled=`+0.0248` `[+0.0186, +0.0312]`, mean=`+0.0251` (`10/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams16 em_b140_plain-em_gatea_win_plain`: pooled=`+0.0108` `[+0.0048, +0.0161]`, mean=`+0.0103` (`9/10` pos, sign `p=0.02148`, Wilcoxon `p=0.01953`)
- `cams16 em_gatea_win_plain-em_gatea_b140_plain`: pooled=`+0.0140` `[+0.0103, +0.0181]`, mean=`+0.0148` (`10/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams16 oracle_bonus_plain-oracle_gatea_plain`: pooled=`+0.0412` `[+0.0366, +0.0467]`, mean=`+0.0417` (`10/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams16 oracle_bonus_plain-a01_plain`: pooled=`+0.0182` `[+0.0133, +0.0238]`, mean=`+0.0192` (`10/10` pos, sign `p=0.001953`, Wilcoxon `p=0.001953`)
- `cams16 em_b140_plain-oracle_bonus_plain`: pooled=`-0.0008` `[-0.0044, +0.0030]`, mean=`-0.0005` (`4/10` pos, sign `p=0.7539`, Wilcoxon `p=0.6953`)
