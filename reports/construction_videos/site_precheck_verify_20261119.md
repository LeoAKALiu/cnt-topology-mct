# site-precheck-v1 独立核查记录（2026-11-19）

Workflow verify-site-precheck-v1（run wf_92276a84-0bf），三个子任务并行，对象是提交 0769624 的输出；子任务另写代码重算，不导入 `reports/site_precheck.py`，不看任何图像，不打印、不复制工地特征的数值，不改仓库文件。下面是各子任务交回的结构化结果原文（英文），未改动。

## recompute-site

verdict: all_match

Summary: I rebuilt the site tracks and pseudo-matches with my own code, and every committed site number in site-precheck-v1 matches. Tracks: 2,173 rebuilt from the 9 preannot files, with every box's frame present in its frame table, all screen times on 2023-10-16 and screen time never going backwards within a track. Filter F keeps 573, and the track keys equal the 2,173 ids in _ids.txt with no duplicates. Features: shape (2173, 512), all finite, unit norm (largest |norm - 1| is 1.2e-7). Pseudo-match counts and 60 s bin counts agree on all 1,584 rows of reports/construction_videos/site_precheck_pairs_site-precheck-v1.csv (36 camera pairs x {F, all} x {G = 60, unlimited} x 11 taus), with 0 mismatches. That holds both at the exact tau_site and at the rounded value 0.9159 written in the csv. Negative control: 3,540 same-camera pairs overlapping at least 2 s under filter F, and a site share at or above 0.90 of 0.0172; both equal the log. q, the pooled neg_share at 0.90 from the calib csv (sum of neg_above over sum of neg_pairs), is 0.009308, which the log shows as 0.0093. tau_site, the (1 - q) quantile with numpy's default linear method, is 0.915945, which rounds to the logged 0.9159; other quantile methods give values between 0.91594 and 0.91603. The highest cross-camera similarity among candidate pairs (G = 60, filter F) is 0.8903, both over all 36 pairs and over the 21 busy pairs. That is below 0.90, so the csv's zeros everywhere at tau* = 0.90 and at tau_site under F/60 follow necessarily. For comparison, the highest under filter all at G = 60 is 0.9045, which fits the one nonzero all/60 row at tau 0.90 (D18-D19, n = 1).

Checked:

- Track count rebuilt from preannot Dxx.txt plus Dxx_frames.csv for 9 cameras: 2,173, matching the log and spec; 0 tracks with a frame missing from the frame table; 0 frame rows not on 2023-10-16; 0 tracks whose screen time goes backwards
- Filter F (at least 5 boxes and median conf at least 0.5) keeps 573 tracks, matching the log
- The _ids.txt rows equal my rebuilt track keys (camera_id, 5-digit), with no duplicates; features are 2173x512, finite and unit norm (largest |norm - 1| is 1.19e-7); no feature values printed or copied
- Mutual-nearest-neighbour pseudo-matches per camera pair, where a candidate pair needs max(start) - min(end) <= G: filters F and all, G = 60 and unlimited, all 11 taus including tau_site, the n count and the 60 s bin count (bin taken from the later of the two starts). All 1,584 csv rows compared, 0 mismatches
- tau_site counts give the same result at the exact value 0.915945 and at the rounded csv value 0.9159
- Negative control (same-camera pairs overlapping at least 2 s, filter F): 3,540 pairs, share at or above 0.90 is 0.0172; both match the log
- q from the calib csv pooled at tau 0.90 is 0.009308 (log shows 0.0093); tau_site = (1 - q) quantile = 0.915945 (log shows 0.9159); other quantile methods give 0.915939 to 0.916034
- Highest cross-camera candidate similarity (G = 60, F): 0.8903, over all 36 pairs and over the 21 busy pairs; below 0.90, consistent with zero counts at 0.90 and 0.9159 under F/60. Under filter all at G = 60 it is 0.9045, consistent with the single nonzero all/60/0.90 row (D18-D19, n = 1)

Findings:

- [note] tau_site is written to the pairs csv rounded to 0.9159. Evidence: The exact tau_site is 0.915945; the csv tau column shows 0.9159. Counting at either value gives the same n and bins on all 144 tau_site rows, so the rounding changes nothing here, but anyone recomputing from the csv tau column depends on that being true.
- [note] Max site cross-camera similarity among candidates (G = 60, F) is 0.8903. Evidence: Computed over all 36 camera pairs; the same value over the 21 busy pairs. It is below tau* = 0.90 and tau_site = 0.9159, so every F/60 pair count at those thresholds is 0, as the csv says.

Not checked:

- MTMMC calibration (calib csv and mtmmc_pairs csv): taken as given; only the calib csv's neg_above and neg_pairs at tau 0.90 were used, to get q
- Feature extraction itself (cnt.reid on the jpg crops): not rerun; no images opened, so the saved features were only checked for shape, finiteness and norm
- The reading logic (6th-busiest pair compared with the MTMMC reference, final undetermined verdict) and the MTMMC reference values 0.7 and 1.9 were not recomputed
- Check 0 (git state) and the script's self-test were not rerun; reports/site_precheck.py was neither read nor imported
- Spec ambiguity: start and end times were taken from the first and last frame by frame number; screen time never goes backwards within a track, so using the min and max screen time would give the same result

## recompute-mtmmc

verdict: all_match

Summary: I wrote my own code (it does not import reports/site_precheck.py) and recomputed the site-precheck-v1 MTMMC calibration from the m4-pred-v1 tracklets.csv, map.csv and feature files of the six tune scenes. Every number matches. All 70 rows of site_precheck_calib_site-precheck-v1.csv match on every column, to 1e-12. All 7200 rows of site_precheck_mtmmc_pairs_site-precheck-v1.csv match: the counts n exactly, minutes exactly, and per_10min to 6e-14. Pooled at tau = 0.90 there are 1305 known matches, 1214 of them correct, so precision is 0.9303. 0.90 is the smallest tau with precision >= 0.90 and at least 100 known, so tau* = 0.90 is confirmed. tau*_lo is not reached: the best pooled lower-bound precision among the tau values with at least 100 matches is 0.796, at 0.90. At tau* the MTMMC reference statistics are 0.7 for the median over scenes of the share of pairs with >= 30 per 10 min, times 21 (per scene 0.7, 0.875, 0.7, 0.525, 0.525, 1.05). The median over scenes of the 1 - 6/21 quantile is 1.8745 (per scene 0, 1.8745, 1.8745, 1.9349, 1.8745, 1.8745), which the log rounds to 1.9. Both match the log. The quantile is the same under every numpy interpolation method. The only definition I had to work out is neg_same_id_share. The reported value counts same-identity pairs among negative-control pairs where both tracklets have a mapped identity. Under that definition it matches exactly in all six scenes, and every value is at most 0.0081, well under the 0.02 stop rule. Code: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_precheck\calib\recalc.py and neg_variants.py in the same folder.

Checked:

- Inputs: data/derived/<s>/pred_m4-pred-v1/tracklets.csv and map.csv, plus data/features/<s>/osnet_ain_x1_0_msmt17_pred_m4-pred-v1.npy and _ids.txt for s10 s11 s13 s16 s18 s20. The feature ids match tracklets.csv and map.csv one to one. gt_gid is -1 exactly when purity < 0.5.
- Mutual nearest neighbours: for each camera pair (120 per scene), a candidate pair must satisfy max(start) - min(end) <= 60 s, with times = frame / 23. Total MNN per scene is 4177, 3380, 3686, 3383, 3392 and 3709, the same as the per-scene lines in the log.
- Calibration csv, all 70 rows (6 scenes x 10 tau, plus 10 pooled): n, known, correct, distinct_correct (distinct camera pair x identity among correct matches), neg_pairs, neg_above, neg_same_id_share, precision, precision_lo, unknown_share and neg_share. 0 cell mismatches at atol 1e-12.
- Negative control: same-camera pairs overlapping >= 2 s; the pair count per scene is 22754, 22953, 19176, 18530, 48366 and 23784. Pooled share >= 0.90 is 0.009308, which matches the log's 'MTMMC share >= tau* 0.0093'.
- neg_same_id_share: of the three definitions I tried, only 'same identity / pairs where both identities are known' reproduces the csv exactly. 'Same / all pairs' gives 0.002 to 0.0049, and counting -1 == -1 as the same identity gives 0.04 to 0.11.
- MTMMC pairs csv: an outer merge on (scene, cam_a, cam_b, tau) gives 7200 rows on both sides with none left over. minutes = (max f_end + 1) / 23 / 60, which is 5.3348 for all scenes except s16 (5.1681).
- tau*: the pooled precision rule (>= 0.90 with known >= 100) is first met at 0.90, with known 1305 and precision 0.9302682. tau*_lo: no tau reaches precision_lo >= 0.90 with n >= 100 (or with known >= 100); at 0.95 there are only 24 matches.
- MTMMC reference at tau* = 0.90: (share of 120 pairs with per_10min >= 30) x 21 has a median over scenes of 0.7; the 1 - 6/21 quantile has a median over scenes of 1.8745 (the log shows 1.9). The quantile median is the same under the linear, lower, higher, nearest and midpoint methods.

Findings:

- [note] neg_same_id_share uses only pairs where both identities are known as the denominator. Evidence: The spec does not state the denominator of the negative-control same-identity share. Measured against all negative-control pairs, the shares would be 0.0042, 0.0049, 0.0047, 0.0044, 0.0020 and 0.0044. The csv reports 0.0073, 0.0081, 0.0077, 0.0071, 0.0027 and 0.0081, which is the share among pairs where both tracklets are mapped. That is the stricter (larger) of the two, and all values still pass the <= 0.02 check. Worth stating in the write-up.
- [note] s10 has a 1 - 6/21 quantile of 0 at tau*. Evidence: At tau = 0.90, s10's quantile over its 120 pairs is 0.0, while the other five scenes are about 1.87 to 1.93. The median over scenes (1.8745) is not affected. It shows how sparse the MTMMC reference is at tau*.

Not checked:

- Site-side numbers (the site pair counts csv, tau_site = 0.9159, the site negative-control share of 0.0172, filter F, the 2173 tracks) were not in this task. I did not load the site features.
- Check 3 (sha256 against reports/m4_pred_frontend_files_m4-pred-v1.csv) was not re-run; I read the input files as they are in the working tree.
- How ties in the nearest-neighbour argmax are broken was not examined separately (I used numpy's first-maximum rule). Every count matched exactly, so ties do not change anything here.
- The final reading logic (half of / at the reference level) and the self-test were not re-run.

## audit

verdict: all_match

Summary: site-precheck-v1 checks out. The script follows the spec, every number in the log matches the committed csvs, and my own recomputation from the raw inputs reproduces all three csvs with 0 mismatches (MTMMC calibration and pair counts across 6 tune scenes and 10 tau values; all 1584 site pair rows, n and bins_60s). Git history is in the right order: spec and script in d52ebe1, then outputs in 0769624, which descends from it; src, scripts and configs are identical to 4a3f458. No tracked file, now or in history, is an image, crop or feature file, and data/ is gitignored. The final 'undetermined' comes only from tau*_lo being unreachable. At tau* = 0.90 and tau_site = 0.9159, all 21 site pairs have 0 pseudo-matches. That is below half the MTMMC reference (6th of 21 = 1.87, half = 0.94), so both readings lean to 乙/丙. I found a few spec-level edge cases, none of which affects this run.

Checked:

- Reading rule (script lines 168-171): s6 >= ref gives not_excluded, s6 < 0.5*ref gives leans_yi_bing, anything between gives undetermined. This matches the spec. The self-test covers all three cases, including the boundaries (10 vs 10, 4.9 vs 10, 5 vs 10).
- tau* is the smallest grid tau where pooled precision (unknowns excluded) is at least 0.90 and known is at least 100. Recomputed from the calib csv: 0.90 (precision 0.9303, known 1305, correct 1214), as logged.
- tau*_lo uses the same condition but counts unknowns as wrong. It is not reached: at 0.90 precision_lo is 0.7961, and at 0.95 precision_lo is 0.9583 but known is only 23. Using n >= 100 instead of known >= 100 also gives 'not reached'.
- tau_site: q = pooled MTMMC negative-control share >= tau* = 0.009308. I recomputed it from the raw negatives, and it matches the csv neg_share of 0.0093. tau_site = the (1-q) quantile of site negatives. My own recomputation from the local site features gives 3540 pairs, a share >= 0.90 of 0.0172, and tau_site 0.9159, all as logged. Only aggregates were printed.
- MTMMC reference (script line 158): per scene, (share of pairs >= 30 per 10 min) x 21 and the 1-6/21 quantile; median over the 6 scenes. At 0.90 this gives 0.7 and 1.87 (logged as 1.9 at one decimal). Per scene: s10 0.0, s11 1.87, s13 1.87, s16 1.93, s18 1.87, s20 1.87. The per_10min column equals n/minutes*10.
- As the spec requires, the tau_site reading is compared with the MTMMC reference at tau*, and the final reading is the shared reading when all three agree, otherwise 'undetermined'. A threshold that cannot be reached is mapped to 'undetermined' (script lines 293-306).
- Log vs csv: all 10 pooled table rows (n, known, correct, distinct_correct and four shares at 4 dp) match the pooled csv rows. The pooled rows equal the sums of the scene rows, and the shares equal their ratios. The per-scene lines match the csvs: minutes, 120 camera pairs, negative-control pairs and same-identity shares (0.0027-0.0081, all <= 0.02). The site 21-pair tables at 0.9 and 0.9159 are all 0, with 0 pairs >= 30, a 6th-busiest pair of 0 and a median of 0, matching pairs csv rows filter F, G 60.
- Log 'mutual nearest neighbours' for s16 is 3383, but the csv n at tau 0.5 is 3381. My recomputation shows exactly 2 mutual pairs in s16 with sim < 0.5, so this is not a mismatch. The other five scenes agree exactly.
- Independent MTMMC recompute (own code: sha256 against reports/m4_pred_frontend_files_m4-pred-v1.csv, own mutual-NN and negative-control code): 0 mismatches over every calib field (n, known, correct, distinct_correct, neg_pairs, neg_above, same share) and every mtmmc_pairs row (n, minutes).
- Independent site recompute from preannot and frame csvs plus the local features: 2173 tracks, filter F keeps 573, every box has a frame row, all screen times on 2023-10-16 within 0.02-599.98 s. The feature file has 2173 rows, its ids equal the track set, no row lacks a feature, and all rows have unit norm. All 1584 pairs-csv rows (2 filters x 2 windows x 36 pairs x 11 taus) match n and bins_60s.
- Pairs csv sanity: counts never increase as tau rises, bins_60s <= n, and bins_60s <= 10.
- Git: d52ebe1 (spec and script) is an ancestor of 0769624 (outputs only: 3 csvs, log, empty err). No later commit touches these paths. git diff 4a3f458 HEAD and the working tree are both empty for src, scripts and configs. Working tree is clean for reports.
- Privacy: git ls-files has 0 files with jpg/jpeg/png/bmp/gif/mp4/avi/mkv/npy/npz/pt/pth/pkl/h5/dav/webp/tif extensions, and git log --all --diff-filter=A never added any jpg/png/mp4/npy/npz. The committed csv columns are counts and shares only. .gitignore line 2 'data/' covers the site feature .npy and the pilot preannot (confirmed with git check-ignore); *.npy and *.jpg are also ignored.
- Spec order (check 0, then self-test, then MTMMC checks 3 and 5, then site checks 1 and 2, then counts, then writes) matches main(). The features are written last.
- Is 'undetermined' driven only by tau*_lo? Yes. tau* and tau_site both give leans_yi_bing (site 6th-busiest 0 < 0.94, half the reference), and only the unreachable tau*_lo gives 'undetermined'. The zero is not borderline: in filter F with G 60, no site pair has any pseudo-match at or above 0.90. The highest grid value with any match is 0.85, with 10 in total. At every grid tau from 0.50 to 0.90 the site reading leans to 乙/丙 (for example, at 0.85 the site 6th-busiest is 1 against an MTMMC reference of 19.98).

Findings:

- [note] When the MTMMC reference is 0 the reading rule degenerates to 'not excluded' (latent, not triggered). Evidence: At tau 0.95 both the MTMMC reference (6th of 21 = 0.0, >=30 x21 = 0.0) and the site 6th-busiest pair (0) are zero, so reading(0, 0) returns 'not_excluded' because the rule is s6 >= ref. If tau*_lo had landed on 0.95, it would have produced a spurious 'not excluded'. It cannot here, because known at 0.95 is 23, below 100. Scene s10's own 6th-of-21 reference at 0.90 is also 0.0; the median over scenes protects against it.
- [note] The spec does not say which site tracks form the negative-control population for tau_site. Evidence: Script line 270-273 computes site negatives on filter-F tracks with features: 3540 pairs, tau_site 0.9159. The spec only says '工地负对照'. Using all tracks would give 16641 pairs and possibly a different tau_site. The site counts are 0 at both 0.90 and 0.9159, so the reading would not change.
- [note] MTMMC minutes are estimated from the last tracklet end, not the video length. Evidence: Script line 119 uses (tr.f_end.max()+1)/23/60. That gives 5.1681 min for s16 and 5.3348 min for the other scenes. The per-10-min scaling is therefore slightly approximate for s16; the effect is small.
- [note] 'No files on failure' and check 0 are slightly weaker than the spec says. Evidence: The three csvs are written before the features (script lines 309-314), so a failure while saving the features would leave csvs behind. The log and err files are created by the shell redirect whatever happens. The git diff --quiet guard on src, scripts and configs ignores untracked files there. None of this applied in this run: the working tree is clean and the err file is empty.
- [note] The log's mutual-NN count for s16 differs from the csv n at tau 0.5 by 2; this is expected, not an error. Evidence: The log prints 3383 mutual nearest neighbours, while the calib csv has n = 3381 at tau 0.5. My recomputation finds exactly 2 s16 mutual pairs with similarity < 0.5, which the grid does not count.

Not checked:

- I did not recompute the site ReID features from the jpgs. That would mean reading worker images, which the privacy rule forbids. I took the committed-run features as given and checked only their shape, ids, finiteness and unit norm.
- I did not check the m4-pred-v1 manifest itself against its own commit. I only checked the input files' sha256 against it.
- I did not check the plan text or video_inventory section 9; they have not been written yet.
