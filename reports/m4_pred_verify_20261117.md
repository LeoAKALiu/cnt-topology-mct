
# LENS recompute

SUMMARY:
Independent recomputation agrees with the outputs everywhere: no class, win/zero/loss count, below-0.010 note, pick or transition differs.

I wrote my own script from the spec and configs/m4.yaml, without opening reports/m4_pred_analysis.py. It reads reports/m4_pred_grid_m4-pred-v1.csv (34776 rows, no duplicate keys) and nothing was modified inside D:\cnt-exp.

**Config naming:** em_bonus takes lam from em.<cams>.<setting> and its threshold from min_score.<cams>.em_<setting>. em_gatea and oracle_gatea are the grid rows em_gate / oracle_gate at the tuned alpha in controls.*_gatea_*; em_gate and oracle_gate are the same grid rows at alpha 0.6. The frozen_h and frozen_min_score columns of all 240 rows match this mapping.

**Rows (reports/m4_pred_rows_m4-pred-v1.csv, 240 of 240 keys):**
- Per-scene IDF1 and s01 IDF1 under F, R1 and R2: max absolute difference 0.
- Tune mean IDF1 and tune mean hand-off F1: max absolute difference 8.3e-17.
- Six-scene pick (h, min_score) and all 6 fold picks per row: 0 differences.

**Contrasts (reports/m4_pred_contrasts_m4-pred-v1.csv, 272 of 272 keys, primary and secondary):**
- All numeric columns (diff per scene, diff_tune, diff_s01, hand-off diffs, diff_tune_gt): max absolute difference 1.0e-16.
- wzl, class, below_margin, the GT-side columns, same_class, transition, primary, a, b: 0 differences.
- diff_tune_strict / class_strict (56 predicted-front F rows): max absolute difference 9.2e-17, 0 class differences.

**Transition tallies (primary, predicted vs GT front)**, in the order both ≥ 0.010 / GT already below / predicted below / class changed / both 分不出:
- F: 12/1/1/22/0 (n = 36)
- R1: 11/1/1/19/4 (n = 36)
- R2: 11/1/3/9/0 (n = 24)

These equal the log, as do the three GT-class × predicted-class tables cell by cell. No primary item has the same direction with both fronts below 0.010, so the label precedence between the two (b) variants is never exercised. The GT front under F has 11 of 36 primary items 分不出, as the spec states.

**Log at printed precision (reports/m4_pred_analysis_m4-pred-v1.log):**
- 480 values of the rows tables (tune mean and s01): max difference 0 at 4 decimals.
- 136 contrast lines over the three rule tables: 0 differing lines.
- List of changed primary items: 50 lines (22 + 19 + 9), identical to my set.

**Room table (predicted front; ceil − a00 / a01(F) − a00 / best R1 row − a00):**

| Cell | ceil − a00 | a01(F) − a00 | best R1 − a00 | Best R1 row |
|---|---|---|---|---|
| cams11 full | 0.485284 | 0.148285 | 0.155675 | oracle_bonus |
| cams11 plain | 0.485284 | 0.051308 | 0.055555 | lin_gt_bonus |
| cams16 full | 0.559098 | 0.137676 | 0.176497 | oracle_bonus |
| cams16 plain | 0.559098 | 0.078193 | 0.079677 | lin_gt_bonus |

These equal the log at 4 decimals; no cell is below 0.010 on either criterion.

**F-rule primary items switching between 大于 and 小于:** 8, all GT 大于 → predicted 小于 (details in the findings).

**Not checked:** the grid itself was taken as given (nothing rerun), and the position columns (pos_tune / pos_s01) and the links / cross-pairs / n_edges columns of the rows file were not recomputed.

Files are in C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\:
- recompute.py
- recompute_out.txt
- extras.py
- extras_out.txt

## [minor] R1 cams16 full 1a: the below-0.010 note, and one cell of the R1 tally, rest on a 1.7e-5 margin  -- holds: True
DETAIL: Predicted front, cams16 full, 1a (em_bonus - a01), R1: mean = 0.009982947700044662 (mean(A)-mean(B) form 0.009982947700044653), wzl 5/0/1, class 大于, below_margin True; the log prints 0.0100. Per-scene diffs: s10 -0.001100, s11 +0.002112, s13 +0.012021, s16 +0.022569, s18 +0.020411, s20 +0.003884. GT side 0.0516, 6/0/0. This is the only primary item under R1 with transition 同向，预测前端小于 0.010. At 1.7e-5 higher it would be 同向，两种前端都不小于 0.010 and the R1 tally would read 12/1/0/19/4.
CONSEQUENCE: The report should give this item at more than 4 decimals (0.00998) and say that its (b) classification, and the 11-vs-12 count of (a) under R1, sit on the 0.010 line. It should not print it as 0.0100 next to a below-0.010 note without comment.
VERDICT: Could not refute; every number in the finding reproduces.

Own recomputation from reports/m4_pred_grid_m4-pred-v1.csv (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\r1_cams16.py; nested leave-one-tune-scene-out pick of min_score at frozen h, written independently of the analysis script's pick/folds helpers):
- Predicted front, cams16 full, 1a (em_bonus at lam 0.1 minus a01), R1: all six folds pick 0.80 on both rows. Per-scene diffs s10 -0.001100, s11 +0.002112, s13 +0.012021, s16 +0.022569, s18 +0.020411, s20 +0.003884. Mean 0.009982947700044662 (mean(A)-mean(B) form 0.009982947700044653), W/Z/L 5/0/1, 0.010 minus mean = 1.705e-5.
- reports/m4_pred_contrasts_m4-pred-v1.csv row 205 has the same: diff_tune 0.0099829477000446, wzl 5/0/1, class 大于, below_margin True, transition 同向，预测前端小于 0.010. The rows file gives idf1_tune 0.3007386891 (em_bonus) and 0.2907557414 (a01).
- GT front, same cell: 0.0516328823, 6/0/0, below_margin False (all folds pick 0.85).
- reports/m4_pred_analysis_m4-pred-v1.log line 366 prints this item as "0.0100  5/0/1  大于  True ... 同向，预测前端小于 0.010".
- R1 tally, log lines 424-430 and my crosstab of the csv: (a) 11, GT already below 1, predicted below 1, changed 19, both indistinguishable 4. The single "predicted below" item under R1 is this one, so with a mean 1.7e-5 higher the tally would be 12/1/0/19/4.
- The cell is not excluded from the summary: the room table (log line 193) has cams16 full no_room False, frozen_makes_no_links False.

Three things I found that the finding does not mention, all reinforcing it:
1. The uncommitted draft reports/m4_pred_sec16.py formats differences with f(v, d=3) (lines 35-37), so it would print "+0.010" beside "大于（小于 0.010）". A grep of the script and reports/m4_pred_sec16_template.md finds no remark on this item.
2. diff_s01 for the same row is 0.009957 and also prints as 0.0100 in the log.
3. The margin is far below the spec's own multi-match bound for cams16 (reports/m4_pred_frontend_m4-pred-v1.csv: 0.0106 to 0.0309 on the tune scenes), which spec item 4 says must accompany full-setting differences.

One addition on scope: this is not the only primary item near the line, but it is the nearest and the only near-line item with a same-direction transition on the below side. R1 cams16 full 2_cho is 0.010283 (6/0/0), in (a) by 2.8e-4, so the 11 is also soft from the other side. F cams11 full 1c at 0.010036 and GT R1 cams11 full ref at -0.010030 are near the line too, but both are 类别变了, so the (a)/(b) counts do not depend on them.

Not checked: the grid values themselves were taken as given (no rerun of the detector, tracker, features or grid runner). Severity minor is appropriate: no number in the outputs is wrong; this is a rounding and presentation issue.
CORRECTED: Holds as stated. Predicted front, cams16 full, 1a, R1: mean 0.009982947700 (5/0/1, 大于, below_margin True), 1.705e-5 under the 0.010 line; GT front 0.051633 (6/0/0). It is the only primary R1 item with transition 同向，预测前端小于 0.010; the R1 tally is 11/1/1/19/4 as (a) / GT already below / predicted below / changed / both indistinguishable, and would be 12/1/0/19/4 if the mean were 1.7e-5 higher. The log prints it as 0.0100 (line 366), and the uncommitted draft reports/m4_pred_sec16.py would print +0.010 (3 decimals, lines 35-37). Additions: R1 cams16 full 2_cho sits at 0.010283, in (a) by 2.8e-4, so the 11 is near the line from both sides; diff_s01 of the same row is 0.009957; the cams16 multi-match bound (0.011 to 0.031 on tune scenes) is far larger than the margin.

## [minor] F cams11 full 1c: 0.010036 is just above the margin, and falls below it in the ignore-as-error sensitivity  -- holds: True
DETAIL: Predicted front, cams11 full, 1c (em_bonus - em_gatea), F: mean = 0.010035825436149151, wzl 6/0/0, class 大于, below_margin False; the log prints 0.0100. Per-scene diffs: +0.004254, +0.007621, +0.028839, +0.001716, +0.007225, +0.010560. The GT side is 分不出 (0.0038, 4/0/2), so the transition is 类别变了 either way and the tally is unaffected. With ignore boxes counted as errors, diff_tune_strict = 0.0098846019550886 (class_strict 大于), which is below 0.010; the strict table has no below-0.010 column. Other F rows near the line: cams11 plain 2_lin_gt -0.010349 (strict -0.010300, same side) and cams16 plain 2_lin_gt -0.009726 (strict -0.009630, same side).
CONSEQUENCE: The report should state this value as 0.01004 and note that its below-0.010 status flips under the ignore-as-error sensitivity (0.00988). The class and the transition are unchanged.
VERDICT: Could not refute; every number in the finding reproduces. Own recompute straight from reports/m4_pred_grid_m4-pred-v1.csv + configs/m4.yaml, without importing the project's analysis code (script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\chk.py).

1. cams11 full 1c, rule F, predicted front (em_bonus lam 0.2 / min_score 0.9 minus em_gate alpha 0.9 / min_score 0.75): per-scene diffs +0.004254, +0.007621, +0.028839, +0.001716, +0.007225, +0.010560; mean 0.010035825436149151; 6 positive / 0 negative; |mean| < 0.010 is False. The contrasts csv has diff_tune 0.0100358254361491, wzl 6/0/0, class 大于, below_margin False. The log prints 0.0100 (reports/m4_pred_analysis_m4-pred-v1.log lines 280, 472, 531).

2. GT side of the same contrast: diffs +0.009835, -0.027181, +0.015094, -0.008323, +0.006265, +0.026880; mean 0.0037616; 4/0/2; 分不出, below margin True. transition() in reports/m4_pred_analysis.py line 119 returns 类别变了 whenever the classes differ, before the margin flags are looked at, so the four-way tally (log lines 426-430: F = 0 / 1 / 12 / 1 / 22) does not depend on this row's below-0.010 status.

3. Strict sensitivity: factors recomputed from the grid's own counts as (n_gt + n_pred) / (n_gt + n_pred + n_ign) on the pred a00 rows give cams11 s10 0.995501, s11 1.000000, s13 0.969557, s16 0.994764, s18 0.999828, s20 1.000000 (log lines 520-526 print the same to 4 dp). Strict diffs +0.004234, +0.007621, +0.027961, +0.001707, +0.007224, +0.010560; mean 0.009884601955088628, which is below 0.010; csv diff_tune_strict 0.0098846019550886, class_strict 大于. The log prints 0.0099 (line 531). The drop comes almost entirely from s13 (factor 0.9696 on the largest diff).

4. "No below-0.010 column in the strict table": confirmed. Analysis line 203 stores only read(...)[0]; the csv has diff_tune_strict and class_strict only; the printed table (line 239) has four columns. The spec (scoring rule 2) only asks for the numbers of the primary contrasts in that table, so this is a reporting gap, not a deviation from the spec.

5. The other two rows quoted: cams11 plain 2_lin_gt -0.010348538836718 (strict -0.010300251273049, both not below 0.010); cams16 plain 2_lin_gt -0.009726135074394 (strict -0.009630304734574, both below). Both match the csv to 1e-12.

Additions the finding does not state (they do not contradict it):
- cams11 full 1c is the only one of the 56 predicted-front F rows (36 primary) whose below-0.010 status differs between the main and the strict mean; no class changes under strict in any of the 56.
- Two more primary F rows lie within 0.001 of the line and stay on the same side under strict: cams11 plain 2_lin_all -0.009142 (strict -0.009099) and cams16 full 3b -0.009398 (strict -0.009323).
- In the rule-F class x annotation table (log line 437) this row is the single entry of the cell GT (分不出, below) x predicted (大于, not below). Under the strict scoring it would be (大于, below), a column that does not exist in the F table. That table is defined on the main scoring, so it is correct as printed, but the report should not lean on that cell.

Severity minor is appropriate: class 大于, 6/0/0 and transition 类别变了 are unchanged; only the 0.010 annotation is fragile (0.01004 against 0.00988).

Not checked: the strict factor was taken from the grid's n_gt / n_pred / n_ign columns, not recounted from box_map.csv / gt_clean.csv; I relied on the analysis log's "check 3 passed" for the equality of those counts with the front-end files, and on the agreement of my factors with the csv to 1e-12. That ignore boxes cannot be true positives (so the single-factor identity is exact) was checked by reading m4_pred_frontend.py line 180 (ign requires box_gid < 0, i.e. best IoU with every non-ignore GT box below 0.5), not by re-running the evaluator. No image was opened, nothing was written inside D:\cnt-exp, no test scene was touched.
CORRECTED: Holds as stated. Predicted front, cams11 full, 1c (em_bonus - em_gatea), rule F: tune mean 0.010036 (6/0/0, 大于, not below 0.010; printed 0.0100); with ignore boxes counted as errors the mean is 0.009885 (class still 大于), i.e. below 0.010. It is the only one of the 56 predicted-front F contrasts (36 primary) whose below-0.010 status flips under that sensitivity; class and transition (类别变了, GT side 分不出 0.0038, 4/0/2) are unchanged and the four-way tally is unaffected. Near-line F rows that keep their side: cams11 plain 2_lin_gt -0.010349 (strict -0.010300), cams16 plain 2_lin_gt -0.009726 (strict -0.009630), and additionally cams11 plain 2_lin_all -0.009142 (strict -0.009099) and cams16 full 3b -0.009398 (strict -0.009323). The report should give the value as 0.01004 and note the flip to 0.00988.

## [note] Rows, contrasts, classes, transitions and tallies reproduce exactly
DETAIL: recompute.py vs reports/m4_pred_rows_m4-pred-v1.csv: 240/240 keys; per-scene and s01 IDF1 max abs diff 0; idf1_tune and handoff_f1_tune 8.3e-17; six-scene picks, 1440 fold picks and frozen values 0 differences. Vs reports/m4_pred_contrasts_m4-pred-v1.csv: 272/272 keys; numeric max abs diff 1.0e-16; wzl / class / below_margin / class_gt / below_margin_gt / wzl_gt / transition / same_class 0 differences; diff_tune_strict 9.2e-17, class_strict 0 differences (56 rows). Tallies F 12/1/1/22/0, R1 11/1/1/19/4, R2 11/1/3/9/0 equal the log; the log's 480 row values, 136 contrast lines and 50-line changed list all match.
CONSEQUENCE: No change to the outputs. The report can quote the tables and tallies as they stand.

## [note] R1 GT cams11 full ref: -0.010030, just beyond the margin
DETAIL: GT front, cams11 full, ref (oracle_bonus - oracle_gatea), R1: mean = -0.010029820122708108, wzl 1/0/5, class 小于, below_margin False; printed -0.0100 as diff_tune_gt. The predicted side is 分不出 (+0.008795, 4/0/2), so the transition is 类别变了 regardless of the note. The cell 小于|not-below -> 分不出|below of the R1 transition table would move to the 小于|below row if the mean were 3e-5 smaller in magnitude.
CONSEQUENCE: No tally change. If the R1 GT x predicted table is shown, give this value at 5 decimals.

## [note] No class is decided by a mean near 0 or by a zero difference
DETAIL: Over all 272 contrasts there is no per-scene difference equal to 0 (every wzl has 0 zeros). The only mean within 1e-4 of 0 is predicted cams11 plain 1a R2 = 6.669614670244683e-05 with wzl 3/0/3, which is 分不出 whatever the sign of the mean. Computing the mean as mean(A)-mean(B) instead of mean(A-B) changes values by at most 2e-16 and no class.
CONSEQUENCE: None.

## [note] Exact ties in threshold picks: 10 folds, resolved to the smaller threshold as specified; no class depends on them
DETAIL: Bit-exact ties of the five-scene mean occur in 10 fold picks, all in plain cells (thresholds 0 to about 0.5 give identical IDF1): GT oracle_gatea R1 (cams11 s20; cams16 s13, s18), GT cams16 oracle_gatea R2 (s13, s18), GT oracle_gate R1 (cams11 s16; cams16 s18, s20), GT cams16 lin_all R1 (s16), predicted cams16 lin_gt R1 (s18). My picks equal the file's fold_picks in all of them. The held-out value differs among tied candidates in only three: (1) GT cams11 plain oracle_gatea R1 fold s20, 0.6469617 at thresholds 0-0.50 (picked) vs 0.6478965 at 0.55; (2) GT cams11 plain oracle_gate R1 fold s16, 0.5797769 vs 0.5817778; (3) predicted cams16 plain lin_gt R1 fold s18, 0.1169113 vs 0.1172149. Only (1) touches a primary contrast: GT cams11 plain ref R1 = 0.009777 (6/0/0, below 0.010); with the other tie-break it would be about 0.009621, same class and same note.
CONSEQUENCE: None for classes or tallies. The fold-pick strings 's20:0.95/0' and similar in the edge table are tie artefacts, not real picks at threshold 0; say so if that table is shown.

## [note] F-rule primary items switching between 大于 and 小于: 8, all GT 大于 -> predicted 小于
DETAIL: Recomputed list (GT mean, wzl -> predicted mean, wzl): cams11 full 1a +0.025745 5/0/1 -> -0.014706 0/0/6; cams11 plain 1a +0.002560 5/0/1 -> -0.006102 0/0/6; cams11 plain 3a +0.030654 6/0/0 -> -0.005298 1/0/5; cams16 plain 1a +0.021328 6/0/0 -> -0.008242 0/0/6; cams16 plain 2_cho +0.015238 6/0/0 -> -0.007167 0/0/6; cams16 plain 2_lin_all +0.021424 6/0/0 -> -0.007805 0/0/6; cams16 plain 2_lin_gt +0.020934 6/0/0 -> -0.009726 0/0/6; cams16 plain 3a +0.022233 6/0/0 -> -0.002339 1/0/5. Only cams11 full 1a is at least 0.010 on both fronts; the other seven are below 0.010 on the predicted front, and cams11 plain 1a is below on both. All eight match class_gt / class in the contrasts file. For reference, R1 has 3 switches (cams11 plain 3a, cams11 plain 3b 小于 -> 大于, cams16 plain 3a) and R2 has 1 (cams11 full ref 小于 -0.007978 -> 大于 +0.026987).
CONSEQUENCE: The report must say that the outcome the spec defined as contrary to expectation occurred, in 8 of the 36 F items, and list them with the below-0.010 notes. The log has no separate switch list; these are a subset of its 22 changed F items.

## [note] Several classes hinge on the sign of one sub-0.002 scene difference
DETAIL: The class rule counts signs, so a single small difference can decide a class. Predicted-front examples: cams11 plain 2_lin_gt R1 is 小于 at 1/0/5 with s13 = -0.000064; cams11 full 2_lin_all R1 is 大于 at 5/0/1 with s13 = +0.000182; cams16 plain 3a F is 小于 at 1/0/5 with s11 = -0.000251 and s10 = -0.000568; cams11 plain 3b R1 is 大于 at 5/0/1 with s18 = +0.000505. GT-front example: cams11 plain 1a (all rules) is 大于 at 5/0/1 with s13 = +0.000194. All have |mean| below 0.010. The full list is in extras_out.txt, section 2.
CONSEQUENCE: No change to the outputs; the rule was applied as written. The report should read the R1 changed items 2_lin_all (cams11 full) and 2_lin_gt (cams11 plain), and the 大于 <-> 小于 switches on 3a / 3b plain, as sign counts on differences of order 1e-4 to 1e-3, not as direction changes of substance.

## [note] Room table reproduces; the best R1 row is an identity-reading row in both full cells
DETAIL: Tune means on the predicted front: a00 0.190853 (cams11) / 0.136887 (cams16); ceil 0.676137 / 0.695986. Best R1 row minus a00: cams11 full 0.155675 (oracle_bonus), cams11 plain 0.055555 (lin_gt_bonus), cams16 full 0.176497 (oracle_bonus), cams16 plain 0.079677 (lin_gt_bonus). Among rows that do not use the history oracle topology, the best in the full cells is cho_bonus 0.152885 (cams11) and em_bonus 0.163851 (cams16). All values equal the log at 4 decimals (0.4853 / 0.1483 / 0.1557; 0.4853 / 0.0513 / 0.0556; 0.5591 / 0.1377 / 0.1765; 0.5591 / 0.0782 / 0.0797).
CONSEQUENCE: No cell is flagged for frozen thresholds making no links or for no readable room, as in the log. If the report names the best R1 row, it should say that in the full cells it is oracle_bonus, a reference row that reads ground truth.

## [note] Untracked file reports/m4_pred_sec16.py appeared during the check; not created by this check
DETAIL: git status --short showed only manifests/construction_videos_filelist_raw.tsv at the start of my work. After my first script run it also showed '?? reports/m4_pred_sec16.py'. My scripts write only to stdout, redirected to the scratchpad verify_pred directory; I did not create, open or run that file.
CONSEQUENCE: None for this check. It is presumably being written by another step of the workflow.

# LENS frontend

SUMMARY:
Independent recheck of the m4-pred-v1 front end, with my own code (per-frame numpy IoU, no import of reports/m4_pred_frontend.py or reports/m4_pred.py). Nothing in D:\cnt-exp was written, no image was opened, and no s14/s17/s19 file was read (directory names only).

**What agreed**
1. **Identity mapping, s13 and s18, all 16 cameras each.** Recomputed from boxes.csv and gt_clean.csv (non-ignore rows as GT, `ignore` rows as ignore).
   - s13: 0 box_gid mismatches and 0 ign mismatches of 599,644 boxes; 0 gt_gid mismatches of 3,084 tracklets.
   - s18: 0 / 0 of 812,453 boxes; 0 of 4,023 tracklets.
   - n, n_matched, n_ignore: 0 mismatches; max purity difference 1.1e-16.
   - Totals equal reports/m4_pred_map_m4-pred-v1.log (s13: 2,187 with identity, 22,519 ignored; s18: 3,092 / 5,603).
   - Tie-breaks are immaterial: 0 boxes with a tied best GT box; 2 tracklets in s18 with a tied majority, both below purity 0.5.
2. **Scoring, with cnt.evaluate.id_measures.** The largest IDF1 difference to the grid is 8.3e-17, which is the csv's printed precision.

   | Cell | a00 mine | ceil mine |
   |---|---|---|
   | s13 cams16 | 0.15066239118677296 | 0.7243043685662224 |
   | s13 cams11 | 0.20297220988102768 | 0.698378149959262 |
   | s18 cams11 | 0.15741388860146202 | 0.6918614913599483 |

   Counts equal the grid in all four cells, and 2*n_multi/(n_gt+n_pred) equals the table's multi_match_bound:

   | Cell | n_gt | n_pred | n_ign | n_multi | bound |
   |---|---|---|---|---|---|
   | s13 cams16 | 645,038 | 577,125 | 22,519 | 9,757 | 0.015967 |
   | s13 cams11 | 361,137 | 329,864 | 21,697 | 4,506 | 0.013042 |
   | s18 cams16 | 1,017,850 | 806,850 | 5,603 | 9,676 | 0.010606 |
   | s18 cams11 | 547,814 | 437,944 | 170 | 4,980 | 0.010104 |
3. **Hashes and test scenes.**
   - All 22 listed files of s13 and all 22 of s18 match on sha256 and byte size; no unlisted file sits in either pred directory.
   - runner.json's three hashes equal the files now on disk.
   - No data/derived/{s14,s17,s19}/pred_* directory and no *pred* feature file for those scenes exist; only the old GT-front files are there.
   - No s14/s17/s19 string appears in the files list, the grid, the 29 part files or the m4-pred logs.
4. **Front-end table, four rows (s13 and s18, both camera sets).** All 12 columns I recomputed agree to 1.1e-16 or better, including the five asked for: box_recall, box_precision, share_with_identity, mean_purity, pred_tracklets.
5. **Structure of the front-end files (s13, s18).** Minimum 23 boxes per tracklet, maximum in-tracklet gap 23 frames, 0 tracklets spanning two cameras or two track ids, 0 exact duplicate boxes. tracklets.csv n / f_start / f_end equal boxes.csv, and sx/sy/ex/ey equal the first/last box centre to 1e-4.

**Mechanisms (task 5)**
No bug found in the predicted path. The individual mechanisms are in the findings. As a side check, my own zone fit and oracle topology for fold s13 reproduce the grid's n_edges on both fronts (gt 313/123/170/106, pred 420/239/237/143).

**Not checked**
- Mapping for s10, s11, s16, s20, s01, and hashes for those scenes.
- The actual multi-match inflation of any row (only the bound).
- The effect of any mechanism on IDF1, and the EM/Cho/Lin topology composition; nothing was re-associated.

reports/m4_pred_sec16.py and reports/m4_pred_sec16_template.md appeared untracked in git status during my session; I did not create or read them.

Scripts and outputs: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\ (v1_map.py, v2_grid.py, v3_mech.py, v4_phantom.py and their .out files).

## [major] Multi-match bound is at or above 0.010 in every cell, so the spec's own caveat applies to ceil and to every full-setting difference  -- holds: True
DETAIL: Pre-declared in the spec (scoring rule 4), not a bug. reports/m4_pred_frontend_m4-pred-v1.csv, column multi_match_bound: minimum 0.0101 (s18 cams11), maximum 0.0309 (s11 cams16), all 14 rows at or above 0.010. I recomputed 4 of the 14 (s13 0.01597 / 0.01304, s18 0.01061 / 0.01010); the other 10 are read from the file. Source of the multi-matches: 325 (s13) and 375 (s18) same-camera pairs of tracklets with the same mapped identity that overlap in time, involving 547 of 3,084 and 642 of 4,023 tracklets. The actual inflation of any row was not measured, because it needs each row's predicted ids.
CONSEQUENCE: The report section must state, for every cell, that ceil and all full-setting row differences are described with this caveat (spec rule 4). A full-setting difference smaller than the cell's bound, which includes the 0.010 margin itself, cannot be attributed to association rather than to merged duplicate tracks. Positions between a00 and ceil carry the same caveat.
VERDICT: I could not refute the core of the finding; every number in it reproduces. Three of its statements need correcting.

**What I reproduced** (script `C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\multi.py`, output `multi_out.csv` beside it; scenes s10 s11 s13 s16 s18 s20 s01 only):
- **Bound:** recomputing n_multi from `gt_clean.csv`, `boxes.csv` and `box_map.csv` gives all 14 `multi_match_bound` values of `reports/m4_pred_frontend_m4-pred-v1.csv` to within 1e-16. Minimum is 0.010104 (s18 cams11), maximum 0.030916 (s11 cams16), and all 14 are at or above 0.010.
- **Evaluator path:** my recomputed ceil and a00 rows equal `ceil_pred` and `a00_pred` in the file (max difference 0.0 and 8e-17).
- **Pair counts:** s13 cams16 has 325 same-camera, same-mapped-identity, time-overlapping pairs involving 547 of 3,084 tracklets; s18 cams16 has 375 pairs involving 642 of 4,023. Both match the finding.
- **Spec rule 4** (`reports/m4_pred_spec_20261117.md` line 30) does say that when the bound is not far below 0.010, ceil and full-setting row differences are described only with the note. With every bound at or above 0.0101, it applies to every cell.

**Corrections:**
1. **Ceil inflation can be measured.** The finding says no row's inflation could be measured without that row's predicted ids. For ceil the ids are in `map.csv`. Counting each GT box at most once per merged id and re-running the identity assignment, the ceil row drops by 0.0026 (s16 cams11) to 0.0083 (s01 cams16). That is below 0.010 in all 14 cells and 13% to 48% of the cell's bound. Tune means are 0.0058 (cams16) and 0.0044 (cams11), against mean bounds of 0.0203 and 0.0162.
2. **Positions between a00 and ceil are barely affected.** The a00 inflation is exactly 0 in all 14 cells, and the ceil inflation is at most 1.5% of ceil − a00 in any cell (tune mean ceil − a00 is 0.559 on cams16 and 0.485 on cams11).
3. **The named source explains under half of the multi-matches.** Only 13% to 48% of n_multi are double matches between boxes whose tracklets both carry the GT box's mapped identity (s13 cams16 42%, s18 cams16 30%). The rest involve a tracklet with another or no mapped identity. Ceil never merges those, but an association row can, so the measured ceil inflation is not an upper bound for the full-setting method rows.

**Why the full-setting part stands:** the grid stores no per-row ids, so the spec bound is the only guaranteed limit for those rows. On the predicted front, of the 12 full-setting contrasts under rule F per camera set in `reports/m4_pred_contrasts_m4-pred-v1.csv`, |diff_tune| is below the mean tune bound in 6 (cams16) and 5 (cams11). Per scene, 32 and 33 of 84 differences are below their cell's bound.

**Not checked:** the actual inflation of any full-setting method row (it would need the association rerun, which the rules forbid), and whether plain-setting rows are truly unaffected (taken from the spec, not verified).
CORRECTED: The multi-match bound is at or above 0.010 in all 14 cells (0.0101 at s18 cams11 to 0.0309 at s11 cams16; all 14 recomputed and equal to the file), so spec rule 4 applies to every cell: ceil and full-setting row differences are described only with the caveat.

The inflation of the ceil row is measurable from map.csv and is 0.0026 to 0.0083 per cell: below 0.010 in all 14 cells, 13% to 48% of the bound, with tune means of 0.0058 (cams16) and 0.0044 (cams11). The a00 row has exactly zero inflation. Positions between a00 and ceil therefore move by at most 1.5% of the denominator, so their caveat is small and quantified.

For full-setting method rows the actual inflation is not measured, because the grid stores no per-row ids. The ceil figure does not bound it: 52% to 87% of the multi-matches involve a tracklet without the GT box's mapped identity, which an association row may merge but ceil does not. The spec bound therefore stays the only guaranteed limit. Under rule F on the predicted front, 6 of 12 (cams16) and 5 of 12 (cams11) full-setting tune-mean differences are below the mean tune bound (0.0203 and 0.0162).

The same-identity overlapping tracklet pairs (325 on s13 cams16, 375 on s18 cams16; counts confirmed) account for well under half of n_multi (42% and 30% in those two cells), so they are not the whole source.

## [minor] Oracle transitions on the predicted front include entries into duplicate / overlapping tracklets (12.7-15.6%)  -- holds: True
DETAIL: Undeclared in this specific form; the spec only says the oracle is no longer a strict bound. scripts/camera_pairs.py transitions() gives every interval a transition from the latest interval that ended before it starts. A predicted tracklet that starts while another tracklet of the same mapped identity is still running in the same camera therefore gets a transition although the person never entered. Fold s13 (history s10 s11 s16 s18 s20), predicted front: cams16 full 1,829 of 11,870 transitions (0.154), cams16 plain 552 of 3,905 (0.141), cams11 full 975 of 6,252 (0.156), cams11 plain 273 of 2,153 (0.127). On the GT front this cannot occur (one box per identity, camera and frame). It affects oracle_bonus / oracle_gate(a), the lin_gt adjacency and the hand-off GT pairs; it does not touch a01 or em. Effect on IDF1 not measured. Output: v4_phantom.out.
CONSEQUENCE: The report section should name this mechanism next to the 'oracle is a reference, not a bound' limit, for contrasts 3a, 3b, ref and 2_lin_gt. No output needs to change.
VERDICT: I could not refute it. The counts reproduce exactly, the mechanism is real, and it is larger at node level than the finding says. Three sub-claims need narrowing.

**What I checked**

- **Counts (fold s13, predicted front).** I re-implemented the transition rule and it agrees with `scripts/camera_pairs.py` `transitions()` on every (front, camera set, scene, mode). Predicted tracklets were loaded as `reports/m4_pred.py` `load()` does.
  - cams16 full: 1829 of 11870 = 0.154
  - cams16 plain: 552 of 3905 = 0.141
  - cams11 full: 975 of 6252 = 0.156
  - cams11 plain: 273 of 2153 = 0.127
- **GT front.** 0 such transitions in all 6 tune scenes, both camera sets, all modes.
- **Code path.** `transitions()` only looks for running intervals in other cameras (`t[2] != c`), then takes the latest interval with end < s. A tracklet that starts while a same-camera tracklet of the same identity is running therefore gets a transition from an older interval.
- **"The person never entered".** `tracklets_gt.csv` has the same gid already in that camera at start−1 for 1828/1829, 551/552, 975/975 and 273/273 of the flagged transitions. This test discriminates weakly on its own: 88–96% of all predicted-front oracle transitions pass it.
- **Undeclared.** Spec line 116 only says the oracle is no longer a strict bound. Scoring rule 4 names duplicate tracks for IDF1 multi-matching only; rule 5 names only the sequential A1/A2 split. The draft `reports/m4_pred_sec16_template.md` line 76 says the extra edges were not analysed for spurious ones.
- **a01 and em untouched.** a01 is scored with `topo=None`; em is fitted on `h.assign(gid=-1)` (`reports/m4_pred.py` `job()`).

**Where the finding is too weak**

Rebuilding the node-level oracle topology of fold s13 (zones via `fit_nodes` as the runner does, no association run) gives the grid's `n_edges` exactly: 420 / 239 / 237 / 143. Dropping the flagged transitions changes the edge set:

| Cell | Edges | Without flagged | Lost | Gained |
|---|---|---|---|---|
| cams16 full | 420 | 396 | 36 (23 cross-camera) | 12 |
| cams16 plain | 239 | 198 | 43 | 2 |
| cams11 full | 237 | 221 | 23 (9 cross-camera) | 7 |
| cams11 plain | 143 | 127 | 18 | 2 |

So 9–18% of the oracle edges in this fold exist only because of these transitions.

**Where the finding is too strong or imprecise**

- **Range.** 12.7–15.6% is fold s13 only. Over all 7 histories it is 0.152–0.165 (full) and 0.124–0.143 (plain).
- **"Duplicate".** Of the 1872 flagged cams16 tracklets in the s13 history, 860 (46%) have a frame where both tracklets' boxes map to the gid. 884 (47%) share frames but never both on the gid, i.e. one track has drifted or switched. 128 (7%) start inside a gap of the running tracklet.
- **lin_gt adjacency.** In fold s13 it is identical with and without the flagged transitions (cams16 44 = 44 pairs, cams11 33 = 33). In other folds at most 1 pair is lost and 1 gained; for s01 cams11, 2 are lost of 35. Contrast 2_lin_gt is essentially unaffected.
- **Hand-off GT pairs.** These come from `evaluate._adjacent_pairs`, not `transitions()`. My `n_gt_pairs` match the grid in all 12 (scene, camera set) cells. GT pairs whose second tracklet is a flagged start: cams16 40/1135 on s13 (3.5%), 3.5–8.1% over scenes; cams11 0/388 on s13, 0 in 4 of 6 scenes, at most 5/317.

**Not checked**

- The effect on IDF1 (would need the association rerun, which is not allowed).
- Node-level edges for folds other than s13.

Two untracked files, `b_out.csv` and `c_out.csv`, appeared in `D:\cnt-exp` at 07:00–07:03 during my run. They are not mine (my scripts only read) and I left them alone.

Files are in C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic:
- phantom_check.py
- phantom_check.out
- phantom_check2.py
- phantom_check2.out
CORRECTED: Holds, with these corrections.

On the predicted front, `camera_pairs.transitions()` gives an oracle transition to a tracklet that starts while another tracklet of the same mapped identity spans the previous frame in the same camera.

- **Size, fold s13:** cams16 full 1829/11870 (0.154), cams16 plain 552/3905 (0.141), cams11 full 975/6252 (0.156), cams11 plain 273/2153 (0.127). Over all 7 histories: 0.152–0.165 full, 0.124–0.143 plain. On the GT front: 0.
- **Nature:** GT has the person already in the camera in at least 99.8% of these. Only 46% are frame-level duplicates on the same GT person; 47% overlap a track that has drifted or switched identity; 7% start inside a gap of the running track.
- **Effect on the oracle topology (oracle_bonus / oracle_gate(a); contrasts 3a, 3b, ref):** material. In fold s13, removing these transitions takes the node-level edges from 420 to 396 (cams16 full), 239 to 198 (cams16 plain), 237 to 221 (cams11 full) and 143 to 127 (cams11 plain). 36 / 43 / 23 / 18 edges exist only because of them.
- **Effect on the lin_gt adjacency (contrast 2_lin_gt):** negligible. 0 camera pairs change in fold s13; at most 2 of 33–48 pairs in any other fold.
- **Effect on hand-off GT pairs:** these come from `evaluate._adjacent_pairs`, a different code path. Pairs whose second tracklet is such a start are 3.5–8.1% on cams16 (s13: 40/1135) and 0–1.6% on cams11 (s13: 0/388).
- **a01 and em** do not read identities.
- **Effect on IDF1:** not measured.

The report should name the mechanism for 3a, 3b and ref. For 2_lin_gt a one-line note that the adjacency is practically unchanged is enough.

## [minor] Full setting: oracle topology on the predicted front is largely same-camera tracker-break transitions  -- holds: True
DETAIL: Pre-declared limit (the meaning of full differs on the predicted front), now with numbers. Fold s13, oracle transitions that are same-camera: predicted cams16 3,274 of 11,870 (0.276), median gap 2.35 s, 47.0% at or below 2 s; predicted cams11 4,027 of 6,252 (0.644), median 3.65 s. GT front: 789 of 6,498 (0.121), median 18.74 s; 1,267 of 3,373 (0.376), median 19.65 s. Same-camera oracle edges: predicted 135 of 420 and 121 of 237; GT 55 of 313 and 68 of 170. These transitions also sit in the denominator of p = n(src->dst)/n(src->any), so cross-camera edge priors are diluted. The grid shows the same at the frozen values (tune mean, cams11 full, predicted): em_bonus makes 1,524 links of which 131 are adjacent cross-camera pairs; a01 makes 1,490 / 327.5. Signed same-camera edges: 0 on both fronts, so no gate row can directly link two simultaneous same-camera tracklets.
CONSEQUENCE: The report section should give these shares when reading full-setting contrasts against a01: on cams11 full most of what the topology prior rewards is re-joining tracker fragments, not cross-camera hand-off. The links / cross-pairs table of the analysis already supports this.
VERDICT: Could not refute. Every number in the finding reproduces exactly from my own recomputation through the runner's code path (m4_pred.load -> fit_nodes -> nodes.label -> topo(nodes=True, self_loops=True, overlap=True) -> assoc.fit; no detector / tracker / features / grid rerun, tune scenes only).

Fold s13, full, oracle (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\oracle_same_cam.py, output oracle_same_cam_s13.csv in the same folder):
- pred cams16: 3,274 of 11,870 same-camera (0.2758), median gap 2.348 s, 47.04% <= 2 s; edges 135 of 420.
- pred cams11: 4,027 of 6,252 (0.6441), median 3.652 s; edges 121 of 237.
- GT cams16: 789 of 6,498 (0.1214), median 18.739 s; edges 55 of 313. GT cams11: 1,267 of 3,373 (0.3756), median 19.652 s; edges 68 of 170.
- My edge totals equal the grid's n_edges for oracle rows of s13 full (420 / 237 / 313 / 170), so the reconstruction is the run's topology.
- Signed same-camera edges: 0 in all four cells, and 0 same-camera dt <= 0. This is structural: scripts/camera_pairs.py transitions() records a same-camera transition only in the self_loops branch where the previous interval ended before s (gap > 0); overlap transitions require another camera. Edge.score (src/cnt/assoc.py line 40) needs gap > 0 unless signed. I also refitted the EM topology of fold s13 (em_and_grid.py): edge counts equal the grid (pred 257 / 340, GT 204 / 208), same-camera edges 182 / 191 and 112 / 81, signed same-camera 0, so "no gate row" holds for em rows too on this fold.
- Denominator: src/cnt/assoc.py fit() lines 51-55 sums n over all pairs of a src node, self-loop pairs included. Confirmed by reading; the size of the dilution was not quantified.
- Grid at frozen values, tune mean, cams11 full, pred (recomputed from reports/m4_pred_grid_m4-pred-v1.csv and matching the analysis log lines 200-208): em_bonus 1,524.0 links / 131.0 cross pairs; a01 1,490.2 / 327.5. "Of which" is accurate: links = n_tracklets - n_ids = all time-adjacent pairs inside predicted ids, cross pairs are the cross-camera subset (evaluate._adjacent_pairs).

Additional checks that sharpen but do not overturn it:
1. Direct test of the "tracker-break" label (not in the finding): share of predicted same-camera oracle transitions whose two ends lie inside ONE GT tracklet of that identity and camera: cams16 2,612 of 3,274 (0.798), cams11 2,959 of 4,027 (0.735). The rest span separate GT tracklets (real re-entries). On the GT front this is 0 by construction.
2. Other five folds: pred same-camera share cams11 0.598-0.650, cams16 0.284-0.298; GT cams11 0.369-0.380, cams16 0.119-0.130. s13 is representative.
3. Two wording points. (a) The title's "largely" fits cams11 only: on cams16 same-camera is 27.6% of transitions and 32.1% of edges. (b) The grid evidence cited is em_bonus (EM topology), not the oracle. The oracle rows at cams11 full pred are oracle_bonus 1,587.5 / 265.5 and oracle_gatea 1,556.2 / 326.5, against a01 1,490.2 / 327.5; on GT oracle_bonus 596.0 / 330.2 against a01 548.8 / 224.3. So the oracle shows the same direction (more links, fewer cross pairs than a01 on pred, the opposite on GT) but much less strongly than em_bonus. a01 itself, with no topology, already has 1,162.7 of 1,490.2 links (78%) same-camera. em_bonus has fewer cross pairs than a01 on the GT front too (177.8 vs 224.3). On cams16 pred oracle_bonus has more cross pairs than a01 (1,085.2 vs 933.0), so limiting the consequence to cams11 is right.

Not checked: s01 fold; the EM topology on folds other than s13; the numeric effect of the denominator dilution on p or on p_min pruning.

Housekeeping: git status shows two untracked files in the repo root, D:\cnt-exp\b_out.csv and D:\cnt-exp\c_out.csv (07:00 / 07:03). They were written by other scripts in the shared scratch folder (b.py line 69, c.py line 59 use a relative path), not by mine; I left them in place.
CORRECTED: Full setting, oracle topology, fold s13 (other five folds within +-0.05): on the predicted front same-camera transitions are 4,027 of 6,252 (0.644; median gap 3.65 s; edges 121 of 237) on cams11 and 3,274 of 11,870 (0.276; median 2.35 s, 47.0% <= 2 s; edges 135 of 420) on cams16, against 1,267 of 3,373 (0.376; 19.65 s; 68 of 170) and 789 of 6,498 (0.121; 18.74 s; 55 of 313) on the GT front. Of the predicted same-camera transitions, 73.5% (cams11) and 79.8% (cams16) fall inside a single GT tracklet, i.e. are front-end breaks: 47.3% of all oracle transitions on cams11 (the largest group; cross-camera 35.6%, real re-entry 17.1%) and 22.0% on cams16. So "largely same-camera" applies to cams11 only. These transitions are in the denominator of p (assoc.fit). Signed same-camera edges are 0 on both fronts for the oracle and, on fold s13, for the EM topology, so no gate row can link two simultaneous same-camera tracklets. At the frozen values (tune mean, cams11 full, predicted) links / adjacent cross-camera pairs are: a01 1,490.2 / 327.5, oracle_bonus 1,587.5 / 265.5, oracle_gatea 1,556.2 / 326.5, em_bonus 1,524.0 / 131.0 (GT front: a01 548.8 / 224.3, oracle_bonus 596.0 / 330.2, em_bonus 534.5 / 177.8). The em_bonus row cited in the finding is the EM topology, not the oracle; the oracle effect has the same direction but is smaller, and a01 without any topology already makes 78% same-camera links. On cams16 predicted, oracle_bonus makes more cross pairs than a01 (1,085.2 vs 933.0). The report should give these shares when reading the cams11 full contrasts against a01.

## [minor] Spec statement that plain rows cannot be affected by multi-matches does not hold by construction for the cho / chow own-scoring rows  -- holds: True
DETAIL: Undeclared; code reading only, not measured. src/cnt/cho.py line 39: WindowEdge.signed = self.lo <= 0, and windows start at [-T, T]. cnt.assoc.gate then admits cross-camera pairs with b starting while a is still visible (fs[b] > fs[a]). A chain A(c1) -> X(c2, overlapping) -> A'(c1, simultaneous duplicate of A) can therefore share one id in the plain rows 'cho' and 'chow' (m4_pred.py line 200: S = (G > 0) * cho.sim(X)). For a01, em, oracle, lin and all *_bonus rows in plain, every link needs fs[b] > fe[a] (A01 plain candidates; unsigned edges because overlap=False; lin.py signed = False), so chains are time-disjoint and the statement holds.
CONSEQUENCE: Only the secondary, list-only contrasts s_cho and s_chow (em_bonus minus cho / chow, plain) are touched. The report should restrict the 'plain rows are unaffected' sentence to a01, em, oracle, Lin and the additive rows, or add the bound as a caveat on those two contrasts.
VERDICT: Could not refute; the finding holds, and I measured what it left unmeasured. The effect on IDF1 is zero at every frozen row.

**Code reading (confirmed)**
- `src/cnt/cho.py` line 39: `self.signed = self.lo <= 0`; line 43 admits gap <= 0 on a signed edge.
- `src/cnt/assoc.py` line 70: the gate only requires `fs[b] > fs[a]`.
- `reports/m4_pred.py` line 171 builds `(G > 0) * cho.sim(X)` and line 200 links it in plain with no A01 mask.
- One detail in the finding is imprecise: the gate edges are the zone windows `[mu - z*sd, mu + z*sd]` from `link_stats` (cho.py line 127), not the `[-T, T]` camera windows. The conclusion is unchanged.

**Measured on the predicted front** (14 scene x camera-set groups, tune + s01, cho and chow, all 20 min_score values = 560 rows). My rebuild reproduces the grid exactly: max |idf1 - grid idf1| = 0.0, `n_ids` and `n_edges` equal in all 560 rows.
- **Signed zone edges exist in every group:** cho 20-60 of 97-218 zones, chow 71-167 of 279-482. Candidate pairs with `fs[b] <= fe[a]`: cho 250-1990, chow 1866-3925 per group.
- **Overlap links are made:** at the frozen min_score, 40-119 per group for cho and 51-167 for chow.
- **Simultaneous same-camera tracklets do share an id:** in 169 of 560 rows, and in 11 of 28 frozen rows. Example: s13 cams11 cho at 0.45 has 2 pairs sharing 135 frames and 38 doubly matched GT boxes; s01 cams11 chow at 0.50 has 4 pairs, 151 frames, 63 extra matches.
- **IDF1 effect is nil:** IDF1 minus IDF1 with each GT box counted once per global id is exactly 0 in all 28 frozen rows. It is non-zero in 1 of 560 rows: 8.1e-6 at s20 cams11 chow, min_score 0.40, which is not the frozen value. The spec bound for these groups is 0.0101-0.0309.

**Other plain rows (the finding's complementary claim)**
- Oracle and EM plain topologies: 0 signed edges in all 14 groups (135-260 and 289-436 edges), measured. `scripts/camera_pairs.py` lines 88-95 produce only gap > 0 when `overlap=False`.
- Lin: `lin.py` line 30 sets `signed = False` and line 40 requires `g > 0`.
- a01 and all `*_bonus` rows: `assoc.py` line 86 and `m4_ablate.bonus` (`A > 0`) require `fs[b] > fe[a]`. With one successor and one predecessor per tracklet, chains are time-disjoint. This is code reading only; I did not run a structural check on those rows.

**Consequence**
Only the list-only contrasts s_cho and s_chow are touched, and by nothing at the frozen rows (their tune differences are 0.031-0.068). Quoting the 0.010-0.031 bound as a caveat on them would overstate the effect by more than three orders of magnitude.

**Not checked:** the GT front (not rebuilt), and the hand-off metrics.

**Unrelated observation:** two untracked files, `D:\cnt-exp\b_out.csv` and `D:\cnt-exp\c_out.csv` (timestamps 07:00 and 07:03), appeared in the repository root during this session. They are not from my scripts, which write only under the scratchpad.

Files are in C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic:
- cho_overlap.py
- cho_overlap_sum.py
- cho_overlap_pred.csv
CORRECTED: The spec sentence (reports/m4_pred_spec_20261117.md line 30) that plain method rows cannot be affected by multi-matches is true by construction for a01, em_gate / em_bonus, oracle_gate / oracle_bonus, lin_all / lin_gt and every *_bonus row, but not for the own-scoring rows cho and chow. Their zone windows are signed when lo <= 0 (20-60 of 97-218 cho zones and 71-167 of 279-482 chow zones per group on the predicted front), so overlap links are made and two simultaneous same-camera tracklets can share an id. This happens in 169 of the 560 predicted-front (scene, camera set, row, min_score) rows and in 11 of the 28 frozen rows. The measured effect on IDF1 is exactly 0 in all 28 frozen cho / chow rows and at most 8.1e-6 over the whole grid (one row: s20 cams11 chow, min_score 0.40), against a spec bound of 0.010-0.031. The report should restrict the sentence to the other rows and state for s_cho / s_chow that the measured inflation is 0 at the frozen rows, rather than attach the bound as a caveat.

## [note] Identity mapping (box_map.csv, map.csv) reproduces exactly for s13 and s18, all 16 cameras
DETAIL: Own per-frame numpy IoU against D:\cnt-exp\data\derived\<scene>\gt_clean.csv (non-ignore rows as GT, ignore rows as ignore). s13: 0 box_gid and 0 ign mismatches of 599,644 boxes; 0 gt_gid mismatches of 3,084 tracklets. s18: 0 / 0 of 812,453; 0 of 4,023. n / n_matched / n_ignore: 0 mismatches; max purity difference 1.1e-16. Totals equal reports/m4_pred_map_m4-pred-v1.log (s13: 2,187 with identity, 22,519 ignored; s18: 3,092 / 5,603). Ties: 0 boxes with a tied best GT box; 2 s18 tracklets with a tied majority, both below purity 0.5. Output: v1_map.out in the scratch directory.
CONSEQUENCE: None. The report may say the mapping was recomputed independently for 2 of 7 scenes with 0 mismatches; the other five scenes were not rechecked.

## [note] a00 / ceil IDF1, n_gt, n_pred, n_ign, n_multi and the multi-match bound reproduce
DETAIL: cnt.evaluate.id_measures on my own kept boxes and my own mapped ids. s13 cams16: a00 0.15066239118677296 vs grid 0.1506623911867729; ceil 0.7243043685662224 vs the same. s13 cams11: 0.20297220988102768 / 0.698378149959262. s18 cams11: 0.15741388860146202 / 0.6918614913599483. Max difference 8.3e-17 (csv print precision). Counts equal the grid in four cells, e.g. s13 cams16 n_gt 645,038, n_pred 577,125, n_ign 22,519, n_multi 9,757; bound 0.0159667736627602 equals the table's multi_match_bound. IDF1 for s18 cams16 was not recomputed (counts only).
CONSEQUENCE: None.

## [note] sha256 of front-end files match; no predicted-front output exists for s14 / s17 / s19
DETAIL: sha256sum and byte size of all 22 listed files for s13 and all 22 for s18 equal reports/m4_pred_frontend_files_m4-pred-v1.csv; no unlisted file in either pred directory. runs/m4_pred_parts_m4-pred-v1/runner.json hashes equal the current reports/m4_pred.py, reports/m4_pred_frontend.py and the files csv. data/derived/{s14,s17,s19} hold only gt_clean.csv, gt_clean_counts.csv, tracklets_gt.csv; data/features/{s14,s17,s19} hold only the GT-front osnet files. grep for s14|s17|s19 gives 0 hits in the files csv, the grid, the part file names and the m4-pred logs. File mtimes: map.csv 05:27 after commit c8d439b (01:18Z); det_c01.csv 00:40 / 02:41 after commit 393058f (00:36Z).
CONSEQUENCE: None. Hashes of s01, s10, s11, s16, s20 were not rechecked.

## [note] Front-end quality table reproduces for four rows
DETAIL: reports/m4_pred_frontend_m4-pred-v1.csv, rows s13 and s18 for cams16 and cams11. Own counts for gt_boxes, pred_boxes, ign_boxes, box_recall, box_precision, pred_tracklets, share_with_identity, mean_purity, share_all_ignore, multi_match_bound, identities_seen, strict_factor all agree to 1.1e-16 or better. Example s13 cams16: box_recall 0.7447964305978872, box_precision 0.8150054147714967, share_with_identity 0.7091439688715954, mean_purity 0.662818504573239, pred_tracklets 3084.
CONSEQUENCE: None. box_recall and box_precision are not one-to-one, as the spec already states.

## [note] Zone fit on fragment endpoints: pre-declared limit, zone count hardly changes
DETAIL: Pre-declared (spec limits, zone bullet). Fold s13 history: 17,663 predicted tracklets against 7,239 GT. Share of tracklets whose first / last box does not touch the border: predicted 0.849 / 0.814, GT 0.454 / 0.434. BIC pick of K (range 2..10): predicted 8 of 16 cameras at the cap of 10, 136 zones in total; GT 7 of 16 at the cap, 141 zones. So more than twice as many endpoints, mostly mid-frame, are described by about the same number of zones. 5,083 history tracklets (0.288) have no identity and enter the zone fit and the label-free fits (EM, Cho, Lin), as any label-free method must; they never enter oracle transitions (unique negative id in m4_pred.py load()). Output: v3_mech.out.
CONSEQUENCE: No change. The report may quote the 0.85 / 0.81 against 0.45 / 0.43 non-border share as the size of the declared limit. a01 is unaffected; 1a, 1b and 3a contain this term, as the spec says.

## [note] Ignore handling: symmetric across rows; two small undeclared edges
DETAIL: The ign flag reproduces exactly and is applied to the predicted boxes once, before any row is scored, so it cannot favour topology rows over a01. (a) Undeclared: tracklets whose boxes are all ignore stay in the association and in the hand-off metric. A link into one costs nothing in IDF1 but counts as a wrong pair in hand-off precision, and it can bridge two real tracklets. Counts from map.csv: s10 8, s11 1, s13 31, s16 20, s18 6, s20 1, s01 1 (share_all_ignore at most 0.015). (b) As specified (rule 3): purity is taken over all boxes including ignore ones; with the non-ignore boxes as denominator 17 / 0 / 3 / 4 / 4 / 0 / 1 tracklets (s10 s11 s13 s16 s18 s20 s01) would gain an identity. (c) Boxes kept because they match a real GT box although they also overlap an ignore row at IoU 0.5 or more: s13 1,884, s18 64 (as specified).
CONSEQUENCE: No change to outputs. One sentence in the report: all-ignore tracklets (at most 31 per scene) remain association candidates for every row; hand-off numbers are list-only anyway.

## [note] No bug found in the predicted path of the runner; time-gap handling is the same for a01 and topology rows
DETAIL: Read reports/m4_pred.py load() and job() against src/cnt/assoc.py, nodes.py, tracklets.py, evaluate.py and scripts/m2_reference_topology.py, m4_em.py, camera_pairs.py. Tracklets without identity get unique negative ids per scene and topo() works per scene, so no cross-scene collisions. EM receives gid = -1. The additive rows use the a01 candidate matrix A (bonus = where(A > 0, A + lam * g, 0)), so the same pairs are admissible as for a01. Gaps are (f_start_b - f_end_a) / 23 everywhere. Cross-check: my own zone fit plus oracle topology for fold s13 gives the grid's n_edges on both fronts (gt 313 / 123 / 170 / 106, pred 420 / 239 / 237 / 143 for cams16 full / cams16 plain / cams11 full / cams11 plain). Structure of boxes.csv / tracklets.csv for s13 and s18: minimum 23 boxes, maximum in-tracklet gap 23 frames, 0 exact duplicate boxes, endpoints equal first / last box centre to 1e-4.
CONSEQUENCE: None. Not verified: the EM, Cho and Lin topologies (not refitted) and the size of any mechanism's effect on IDF1.

# LENS protocol

SUMMARY:
Protocol and provenance audit of m4-pred-v1 at HEAD f793f17, done read-only (git log/show/diff/reflog, stat mtimes and birth times in epoch seconds, logs, code reading, two small scripts under C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\). No image opened, nothing run on s14/s17/s19, nothing written in D:\cnt-exp, no detector/tracker/feature/grid rerun.

All eight protocol items hold; no blocker and no finding that changes a number. Five undisclosed process deviations and one record mismatch are listed as findings.

(1) Commit order and timestamps: PASS.
- 393058f 00:36:29 (spec + front end) -> c8d439b 01:18:15 (runner + analysis + revised spec/front end) -> 07dd3b2 05:32:33 (runner fix) -> f793f17 06:26:19 (outputs). Reflog shows four plain commits, no amend or rebase.
- Detection started after 393058f: detect_A/B .err birth 00:36:43 / 00:36:48; all 112 det_cXX.csv have mtime and birth >= 00:40:49.
- All 14 box_map.csv / map.csv have mtime 05:27:14 to 05:30:32, about 4 h after c8d439b; map log birth 05:27:04.
- All 28 grid parts have birth >= 05:33:58 and mtime 05:34:00 to 06:24:38, after 07dd3b2; grid file birth 06:24:38.
- The committed grid is byte-identical (after CRLF to LF) to the concatenation of the 28 parts in the runner's order: 34776 rows, 1242 per part.
- detect / track / feat read no identity (code read): they open only configs/splits.yaml, configs/gt_clean.yaml, seqinfo.ini, the rgb directory listing and frames, det_cXX.csv, boxes.csv, tracklets.csv and model weights. The helpers they call (cnt.gt.cameras, cnt.gt.black_frames, cnt.tracklets.label_rows/build, cnt.nodes.endpoints, cnt.reid.build_model/tracklet_features) open no gt.txt, gt_clean.csv or tracklets_gt.csv. The 'gid' column in these stages is the ByteTrack id. gt_clean.csv is opened only in map_scene().

(2) Frozen code: PASS. git diff 4a3f458 -- src scripts configs is 0 bytes for the working tree and for each of the four commits; no untracked file under src/scripts/configs. The four commits touch only reports/m4_pred*, runs/20261117_m4_pred_m4-pred-v1/{config.yaml,metrics.json} and manifests/run_manifest.csv.

(3) Test scenes: PASS.
- 0 matches for s14|s17|s19 in all 14 m4_pred .log/.err files, config.yaml, stdout.log, runner.json, the front-end file list, and the frontend/rows/contrasts csv.
- Grid scene values are exactly s01 s10 s11 s13 s16 s18 s20 (2484 rows per front and scene).
- pred_m4-pred-v1 directories and *_pred_m4-pred-v1 feature files exist only for those 7 scenes. data/derived/s14|s17|s19 and data/features/s14|s17|s19 hold only the old files, last modified 2026-11-09/10 (names and mtimes only).
- Code guards: frontend SCENES list, rgb_dir() looks up dev/tune only, the runner asserts s in tune + ['s01'].

(4) Script identity: PASS.
- sha256(reports/m4_pred.py) = 52d579ed...ace48 = runner_sha256 in config.yaml and runner.json = blob at 07dd3b2 and HEAD.
- sha256(reports/m4_pred_frontend.py) = 1a53a050...4cb5 = frontend_sha256 in both = blob at c8d439b and HEAD.
- sha256 of the front-end file list = 03a724e8...c743 = frontend_files_sha256.
- reports/m4_pred_analysis.py sha e58e4d5d...0a19 equals the blob at c8d439b; its only commit is c8d439b; mtime 01:17:50.
- All 155 files in the front-end list re-hashed: 0 sha or size mismatches, none modified after the list was written (05:30:42), no unlisted file under any pred_* directory.

(5) 07dd3b2: PASS. The diff is 1 line in reports/m4_pred.py (torch.__version__ wrapped in str()) plus 4 added lines in the spec (the deviation section). The first start ran 05:31:32 to 05:31:41 with rc 1; the traceback ends in cnt.runlog Run.__init__ at yaml.safe_dump, before the Pool is created. runs/20261117_m4_pred_m4-pred-v1_failed1 is empty; no manifest row for it (rows are appended only in __exit__); earliest part birth is 05:33:58.

(6) Leave-one-out in job(): PASS by code reading. hs = [h for h in tune if h != s]; for s01 that is all six tune scenes; H = [load(front, h) for h in hs] uses the same front. Node GMMs, Cho/Lin topologies, EM and the oracle topology are fitted on history only. em_fit gets gid = -1; cnt/assoc.py, cho.py and lin.py contain no use of 'gid'. Not checked empirically (would need a rerun).

(7) Manifest: PASS. Rows went from 102 to 103 lines; the first 102 lines are identical to 07dd3b2; header identical; all 103 rows parse to 24 fields. The new row is 20261117_m4_pred_m4-pred-v1, finished, code_version 07dd3b28..., config_sha256 b4cd77da... = sha256 of the run's config.yaml, started 05:32:51, finished 06:24:38.

(8) Undisclosed deviations: see findings. None can change a number on the evidence available.

Could not be checked: the actual command lines and environment variables of the map, grid and analysis launches (only the track/feat wrapper survives); whether any --probe run took place; whether quantize=16 actually ran FP16 inference (only the argument mapping was read); file access times.

## [minor] Runner guard file runner.json was removed between the failed first start and the rerun; not disclosed  -- holds: True
DETAIL: main() in reports/m4_pred.py writes runs/m4_pred_parts_m4-pred-v1/runner.json (line 266) before Run() (line 274), so the failed first start (05:31:32 to 05:31:41, runner sha 0f36a64a... of c8d439b) wrote it. The rerun's runner has sha 52d579ed..., so the assert at line 265 ('the parts were written by another version of this runner') would have fired had the file still existed. The parts directory has birth 05:31:39.84 (first start), but runner.json has birth 05:32:51.02 (second start); an overwrite with open(..., 'w') keeps the birth time, so the file was deleted in between. The spec's deviation section says the only change was str() and that the run directory was renamed. No number is affected: the traceback shows the first start died in Run.__init__ before the Pool, the earliest part birth is 05:33:58, and the failed run directory is empty. That no part file was deleted along with it rests on the traceback and timing, not on a listing from that moment.
CONSEQUENCE: Add to the report's deviation list: runner.json from the failed start was deleted by hand before the rerun, with no part present. No output changes.
VERDICT: I could not refute the finding; every checkable element reproduces.

**The first start did write runner.json**
- At c8d439b, `reports/m4_pred.py` has `json.dump(mark, open(tag, 'w'))` at line 266 and `with Run(` at line 274.
- `reports/m4_pred_run_failed1_m4-pred-v1.err` shows the traceback at line 274, in `Run.__init__` (`runlog.py` line 55, `yaml.safe_dump`).
- `runlog.py` line 54 creates the run directory just before that. The failed directory has birth 05:31:40.04, 0.2 s after the parts directory (05:31:39.84), so execution passed line 266.
- The failed log runs 05:31:32 to 05:31:41, rc 1.

**The guard would have fired on the rerun**
- sha256 of the c8d439b blob of `reports/m4_pred.py` is 0f36a64a...; the 07dd3b2 blob and the current file are 52d579ed... (autocrlf is false).
- `runner.json` and `config.yaml` both record `runner_sha256` 52d579ed..., so `mark` differs and the assert at line 265 would have failed on a surviving file.

**The file was removed, not overwritten**
- `runs/m4_pred_parts_m4-pred-v1` has birth 05:31:39.840; `runner.json` inside it has birth 05:32:51.020, 0.15 s before the rerun's `config.yaml` (05:32:51.170).
- D: is exFAT. `.git/COMMIT_EDITMSG`, which git truncates and rewrites at every commit, has birth 2026-11-09 03:54:51 and write 2026-11-17 06:26:20, so a truncating overwrite keeps the birth time on this volume.
- My scratch test with Python `open(..., 'w')` on NTFS: overwrite keeps birth; delete and recreate after 20 s gives a new birth.
- Not checked: Python `open('w')` directly on D:, because writing there is not allowed.

**Nothing in the code removes it**
- A grep of `reports/m4_pred.py` and `src/cnt/runlog.py` for remove / rmtree / unlink / replace finds only the part `.tmp` replace (line 206) and the runlog selftest's temp-directory cleanup.

**It is not disclosed**
- Spec line 149 says the only change was `str()` and that the run directory was renamed.
- The runner docstring (lines 18-19) prescribes only the rename.
- The 07dd3b2 commit message does not mention it, and `runner.json` appears in no md / log / err file in the repository.

**No number is affected**
- The 28 parts have births 05:33:58.27 to 06:24:37.47, all after the rerun started at 05:32:45.
- The run log has 28 "done" lines and 0 "reused" lines.
- The failed run directory holds 0 entries.
- The parts directory did not exist before the first start (birth 05:31:39.84), so no probe or earlier part could have been there.

**Two small corrections**
- "By hand" is an inference. The files show only that the removal happened outside the committed code, between 05:31:41 and 05:32:51; who or what did it is not recorded.
- That no part file was removed with it rests on the traceback (death before the Pool) and the timings, as the finding itself says.
CORRECTED: The finding holds as stated, with one wording correction. The guard file `runs/m4_pred_parts_m4-pred-v1/runner.json` written by the failed first start (05:31:32 to 05:31:41, runner sha 0f36a64a... of c8d439b; parts directory birth 05:31:39.84) was removed before the rerun: the present file has birth 05:32:51.02 and holds runner sha 52d579ed..., which the assert at `reports/m4_pred.py` line 265 would have rejected. No committed code removes it, so it was removed outside the code ("by hand" is an inference; the actor and command are not recorded). Spec line 149 ("the only change is `str()`", plus the run directory rename), the runner docstring and the 07dd3b2 commit message do not mention it. No output is affected: all 28 parts have births 05:33:58 to 06:24:37, the run log has 28 "done" and 0 "reused" lines, and the failed run directory is empty. Add the removal of runner.json to the deviation list in the report.

## [minor] Identity mapping of six scenes ran while feature extraction of s20 was still running; not disclosed  -- holds: True
DETAIL: reports/m4_pred_map_m4-pred-v1.log has birth 05:27:04.97. box_map.csv / map.csv mtimes: s01 05:27:14, s10 05:27:18, s11 05:27:22, s13 05:27:24, s16 05:27:28, s18 05:27:38. The s20 feature files (osnet_ain_x1_0_msmt17_pred_m4-pred-v1.npy and _ids.txt) have mtime 05:29:48, and the wrapper log's 'feat rc 0' was written at 05:29:50. s20's map files are from 05:30:32 and the summary from 05:30:42. So identities of six scenes were read about 2.5 minutes before the last label-free step finished. The spec only says map was done before the grid start and after c8d439b. No number is affected: feat(s20) opens only s20's boxes.csv / tracklets.csv, frames and OSNet weights; s20's boxes.csv / tracklets.csv keep their track-stage mtime 04:37:02 ('dropped without feature 0') and match the hashed list; map(X) reads and writes only scene X. Each of the six mapped scenes had finished its own feat first (latest: s18 at 05:21:36).
CONSEQUENCE: State in the report that map for s01 s10 s11 s13 s16 s18 started at 05:27 while feat of s20 was still running (finished 05:29:48), and that label-freeness of feat(s20) rests on its code path, not on ordering. No output changes.
VERDICT: Not refuted on the facts; "not disclosed" is only true for the committed files.

**Timing (all reproduced with stat on D:\cnt-exp):**
- reports/m4_pred_map_m4-pred-v1.log and its empty .err were both created at 05:27:04.97.
- box_map.csv / map.csv mtimes: s01 05:27:14, s10 05:27:18, s11 05:27:22, s13 05:27:24, s16 05:27:28, s18 05:27:38.
- s20 feature files (.npy and _ids.txt) were created at 05:29:46.2, mtime 05:29:48.
- reports/m4_pred_frontend_m4-pred-v1.log has mtime 05:29:50. That is the time of its last line (the per-scene "pred tracklets ... gt tracklets" counts), so "feat rc 0" was written between 05:29:48 and 05:29:50.
- s20 box_map.csv / map.csv were created at 05:30:30.8 / 05:30:31.5, mtime 05:30:32; reports/m4_pred_frontend_files_m4-pred-v1.csv has mtime 05:30:42.
- Each of the six scenes finished its own feat before its map; the latest is s18 at 05:21:36.
- The gap from map start to the s20 feature files is about 2 min 41 s, slightly more than the "about 2.5 minutes" stated.

**No number affected (checked):**
- s20 boxes.csv / tracklets.csv keep mtime 04:37:02, and their sha256 (62a2a353..., b16b3445...) equal rows 135 / 153 of the hashed list. The s20 .npy and _ids.txt hashes also match rows 154 / 155.
- My script (C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\chk.py) found, for all 7 scenes, 0 NaN feature rows, ids.txt equal to the tracklets.csv order, and the same tracklet set in boxes.csv and map.csv (s20: 3604 tracklets, 627182 boxes).
- Code path: feat() (reports/m4_pred_frontend.py lines 137-159) reads only the scene's boxes.csv / tracklets.csv, frames and OSNet weights. It calls reid.build_model and reid.tracklet_features, neither of which opens gt_clean.csv; only reid.main does, and feat() does not call it. map_scene (lines 191-197) reads and writes only its own scene.

**Disclosure:**
- Committed files at f793f17 do not mention it. The spec's deviation section says only that map and the file list were done before the grid start, after c8d439b.
- The untracked draft reports/m4_pred_sec16_template.md (mtime 06:40:38) already discloses it at line 19, under deviations from the spec: map of 6 scenes ran while s20 feature extraction was unfinished, s20 was mapped afterwards, and no number is affected.
- That draft gives the time as 05:26 (line 13 "05:26 – 05:30", line 19 "05:26"). The file evidence says 05:27:04.97; I found nothing recording 05:26.
- The draft's argument is that map does not read features and that no tracklet was dropped. It does not say in that item that feat(s20) is label-free by its code path rather than by ordering.

Not checked: whether the reviewer saw the draft template, and the actual launch commands (no wrapper script is in the repo; the times come from file birth / mtime only). No images opened, nothing rerun, nothing written in D:\cnt-exp.
CORRECTED: Identity mapping of s01 s10 s11 s13 s16 s18 started at 05:27:05 (map log birth 05:27:04.97; outputs 05:27:14 to 05:27:38) while feat of s20 was still running (feature files written 05:29:46 to 05:29:48, about 2 min 41 s after map start). s20 was mapped at 05:30:32 and the file list written at 05:30:42. No number is affected: 0 tracklets dropped in feat, s20 boxes.csv / tracklets.csv are unchanged since 04:37:02 and match the hashed list, and feat() opens no GT file. This is undisclosed only in the committed files (spec and logs at f793f17). The uncommitted draft reports/m4_pred_sec16_template.md line 19 already lists it as a deviation, but gives the time as 05:26 (lines 13 and 19) where the files show 05:27, and does not state that label-freeness of feat(s20) rests on its code path rather than on ordering. Remaining action: correct 05:26 to 05:27 and add that sentence when section 16 is written.

## [minor] Detection was produced by the 393058f front-end script, not the one whose hash is in the run record  -- holds: True
DETAIL: Both detection processes started at 00:36:43 / 00:36:48 and ran to 04:28:56. reports/m4_pred_frontend.py was rewritten at 01:17:50 (c8d439b) while they were running, so the 112 det_cXX.csv files come from the 393058f blob (sha256 d5d09394...68c9). config.yaml and runner.json record frontend_sha256 1a53a050...4cb5 (the c8d439b blob), which is what ran track, feat, map and summary. git diff 393058f c8d439b on that file touches only the module docstring and feat() (the drop rule for tracklets without a feature, and its print); detect(), DET, BATCH, WEIGHTS, rgb_dir() and save() are unchanged. The spec says the detect code was not touched and detection was not rerun, which is true, but the run record's hash alone does not identify the detecting script.
CONSEQUENCE: The report's provenance paragraph should name both hashes: detection ran from the 393058f version (d5d09394...), the later stages from the c8d439b version (1a53a050...), with detect() identical in both. No number changes.
VERDICT: Could not refute; every checkable element reproduces, with one timing slip.

Verified by command:
- Hashes: `git show 393058f:reports/m4_pred_frontend.py | sha256sum` = d5d09394a82f06dd0f6a0bdc00f3ce55f795f2ef32d193aee08442cf0f9b68c9 (blob 6f9cce8). Same at c8d439b, 07dd3b2, HEAD and the working file = 1a53a050f7848531fdbe2872e4468655fc6fcd4bb1984acc0f60ec8a30674cb5 (blob 87da5ec).
- Run record: runs/20261117_m4_pred_m4-pred-v1/config.yaml line 20 and runs/m4_pred_parts_m4-pred-v1/runner.json (gitignored, on disk) both record frontend_sha256 1a53a050...4cb5 only. d5d09394 / 6f9cce8 appears in no reports/m4_pred* file.
- Timing: m4_pred_detect_A .err created 00:36:43.13, B .err 00:36:48.38. reports/m4_pred_frontend.py mtime 01:17:50; commit c8d439b 01:18:15; commit 393058f 00:36:29. A log last written 04:28:56. B log last written 03:49:12, not 04:28:56 as the finding says.
- One load per process: my script (scratchpad/verify_pred/skeptic/gaps.py) compared each det_cXX.csv mtime minus its logged seconds with the previous file's mtime. The gap before the first camera is 7.9 s (A, s10) and 7.6 s (B, s18). The gaps at the later scene boundaries (s11, s13, s16, s20, s01) are -2 to +1 s, the same as the 105 within-scene gaps (-2 to +2 s). So A (s10 s11 s13 s16, 64 cameras) and B (s18 s20 s01, 48 cameras) were each one Python process that loaded the script once before 01:17:50. No det file is newer than 04:28:54.
- Diff: `git diff 393058f c8d439b -- reports/m4_pred_frontend.py` has two hunks only: docstring line 16 and feat() (drop rule plus print text). Lines 37-84 (VERSION, WEIGHTS, DET, BATCH, rgb_dir, save, detect) and the __main__ block are untouched.
- Later stages: m4_pred_frontend .err created 04:30:37 (track / feat), map .err 05:27:04, files csv 05:30:42 — all after 01:17:50, so they ran the 1a53a050 file.
- Disclosure today: spec line 142 says the feat rule was added and the detect code was not touched; the draft reports/m4_pred_sec16_template.md line 11 names commits 393058f and c8d439b but says only the spec was revised at c8d439b and gives neither sha256. Its line 12 says detection ran "00:40 – 04:29"; the processes started at 00:36:43 (00:40:50 is when the first det file was finished).

Not checked: that the working file at 00:36:43 was byte-identical to the 393058f blob (committed 14 s earlier; no direct evidence either way), and the 112 det files were not re-hashed against the files csv. No number in any output depends on this.
CORRECTED: Detection ran in two single Python processes started at 00:36:43 (A: s10 s11 s13 s16; log ends 04:28:56) and 00:36:48 (B: s18 s20 s01; log ends 03:49:12), i.e. after commit 393058f (00:36:29) and before reports/m4_pred_frontend.py was rewritten at 01:17:50 (c8d439b). The 112 det_cXX.csv files therefore come from the 393058f version of the script (sha256 d5d09394...68c9), while config.yaml and runs/m4_pred_parts_m4-pred-v1/runner.json record only 1a53a050...4cb5 (the c8d439b version, which ran track, feat, map and summary). The diff between the two versions touches only the module docstring and feat(); detect(), DET, BATCH, WEIGHTS, rgb_dir(), save() and the __main__ block are identical. The section-16 execution record should name both hashes, say that the front-end script (not only the spec) was revised at c8d439b, and give the detection start as 00:36:43 rather than 00:40. No number changes.

## [note] Process count 6, parallel detection and parallel tracking are not in the spec; thread settings and launch commands are not on file
DETAIL: config.yaml records 'processes: 6' where the code default is 4 (m4_pred.py line 268, CNT_PROCS); the spec does not mention a process count. Detection ran as two concurrent processes (log A: s10 s11 s13 s16; log B: s01 s18 s20). The wrapper after_detect.sh in the session scratchpad ran track with xargs -P 4 and then feat sequentially. Neither the repository nor the run record holds the command lines or environment variables of the map, grid or analysis launches; no script sets OMP/MKL/OPENBLAS variables (grep over src, scripts, reports found none). Effect on numbers: none expected. Each grid job is a deterministic function of (front, scene, camera set) with random_state 0 in the node GMMs and no other RNG. Check 1a in the analysis log reports 14340 GT-front rows equal to the older grids within 1e-12, and those were produced under other process settings. Detection batches are 32 frames of one camera regardless of how scenes were split across processes. For the predicted front there is no independent reference, so bit-level independence from thread count is not verified.
CONSEQUENCE: The report should give the process count as 6 (from config.yaml) and say that thread environment variables and the map / grid launch commands were not recorded and cannot be re-checked from files.

## [note] Detector prints a 'half is deprecated' warning on every predict call; half precision is applied through an argument mapping
DETAIL: reports/m4_pred_detect_A_m4-pred-v1.log has 14656 and detect_B 11088 lines of "WARNING 'half' is deprecated and will be removed in the future. Use 'quantize' instead.", one per batch (e.g. A: 231 x 48 + 223 x 16 = 14656). In the installed ultralytics 8.4.207, cfg/__init__.py lines 621 to 624 map half=True to quantize=16 and then warn, so the flag was not dropped. I read only the mapping; that quantize=16 runs FP16 inference in the predictor was not traced further. The spec and config.yaml say 'half: true'.
CONSEQUENCE: If the report describes the detector as half-precision, add that in ultralytics 8.4.207 this is passed as quantize=16 via a deprecated alias. No number changes: all downstream results come from the stored detections, whose hashes match.

## [note] The pre-track check 'frames = seqLength' was not compared automatically, but it holds
DETAIL: The spec requires checking before track that each of the 112 cameras has a log line with frames = seqLength. after_detect.sh only prints the counts into reports/m4_pred_frontend_m4-pred-v1.log (16 cameras each: s01 s10 s11 s13 s18 s20 at 7362, s16 at 7132) and goes straight on to track. I read seqinfo.ini of the seven dev/tune scenes: seqLength is 7362 for six scenes and 7132 for s16, 1920 x 1080, 23 fps, so the counts match. track() also asserts that detection frames lie in 0..seqLength-1.
CONSEQUENCE: None for the outputs. The report may state the check as satisfied: 112 cameras, frame counts equal seqLength, s16 = 7132.

## [note] The wrapper's closing block opened tracklets_gt.csv for counts although its header comment says no identity is read
DETAIL: after_detect.sh (written 01:18, session scratchpad) ends with a block that reads data/derived/<scene>/tracklets_gt.csv for the 7 non-test scenes and prints GT tracklet counts next to predicted counts (the last 7 lines of reports/m4_pred_frontend_m4-pred-v1.log, written 05:29:50). Only len() and the cam column are used. This is after c8d439b, when all code and values were already committed, so the spec's ordering rule is not broken. The pre-commit scratch scripts I could find (det_speed.py 00:27, t1.py, t2.py, t3.py, gt_classes.py, synth_analysis.py, 00:52 to 01:11) use synthetic data or the existing GT-front grids only; none reads predicted-front files against GT. This covers only scripts left on disk, not commands typed inline.
CONSEQUENCE: None for the outputs. If the report says the label-free stages' log contains no GT-derived number, qualify it: the log's last 7 lines show GT tracklet counts, printed after the runner commit.

## [note] Items (1) to (7) of the audit hold as stated
DETAIL: Commit epochs: 393058f 1794875789, c8d439b 1794878295, 07dd3b2 1794893553, f793f17 1794896779. Earliest identity-reading file: s01 box_map.csv at 1794893234. Earliest part birth: 1794893638. sha256 of the runner 52d579ed... and of the front end 1a53a050... equal the values in config.yaml and runner.json; the analysis script e58e4d5d... is unchanged since c8d439b. git diff 4a3f458 -- src scripts configs is 0 bytes at all four commits and in the working tree. The manifest gained exactly 1 row with code_version 07dd3b28caededd8bc1240a353e93a381d3709a6 and an unchanged 24-field header. 155 of 155 front-end files match their recorded sha256. The grid equals the 28 parts byte for byte. There are 0 occurrences of s14 / s17 / s19 in any log, record or output of this run. An untracked reports/m4_pred_sec16.py appeared at 06:31:10, after the outputs commit; it is not part of this audit.
CONSEQUENCE: The report's provenance statements on commit-before-identity order, frozen src/scripts/configs, untouched test scenes, script hashes and the single ledger row can stand as written.

# LENS interpret

SUMMARY:
Scope: interpretation check of m4-pred-v1 (HEAD f793f17). Read the spec, analysis log, the three code files, configs/m4.yaml, and the grid / rows / contrasts / frontend csv. Wrote four read-only scripts under C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\ (v1.py, v2.py, v3.py, v4.py; outputs v1_frozen_rows.csv, v3_cos.csv, v3_ceil.csv). No detector, tracker, feature extraction, linking or grid job was run; no image opened; no test scene touched; nothing written in D:\cnt-exp (no new .pyc; git status shows two untracked files reports/m4_pred_sec16.py and reports/m4_pred_sec16_template.md that I neither wrote nor read).

What agreed with the outputs:
- a00 and ceil IDF1 recomputed from boxes.csv / box_map.csv / map.csv / gt_clean.csv with cnt.evaluate.id_measures for all 12 (tune scene, camera set): equal to the grid within 1e-12 (assert in v3.py).
- Room table recomputed from m4_pred_rows: 4 of 4 cells equal the log to 4 decimals (a01(F)-a00 = 0.1483 / 0.0513 / 0.1377 / 0.0782; best R1 row - a00 = 0.1557 / 0.0556 / 0.1765 / 0.0797).
- Primary contrasts 36 / 36 / 24 (F / R1 / R2); transition counts 22 / 19 / 9 changed, 12 / 11 / 11 same direction with both fronts at or above 0.010, as in the log.
- Links and cross-camera pairs at the frozen values recomputed from the grid match the log's table to 0.1 (e.g. cams11 full pred a01 1490.2 / 327.5, em_bonus 1524.0 / 131.0).
- multi_match_bound 0.0101 to 0.0309 over the 12 tune (scene, camera set), means 0.0162 (cams11) and 0.0203 (cams16).
- Headline numbers given in the task are the ones in the log (1a under F: -0.0147, -0.0061, +0.0161, -0.0082).

No computational error found in the outputs. The findings are about what the numbers can and cannot be said to show. Main result of the check: every one of the 8 'greater/less' swaps under F is a contrast in which the additive row's frozen threshold is 0.05 above the comparison row's; R1 moves those thresholds down by exactly one grid step in all six folds and the swaps become 'cannot tell'. What survives all three rules is narrower: the positive em_bonus - a01 difference seen on the GT front is absent in three of four cells.

Not checked / could not be checked: realised double counting for the method rows (predicted ids are not stored; only the ceil row could be recomputed); overlap between the topologies learned on the two fronts (edges are not saved, zones are refit per front); the purity diagnostic per pair; anything on s01 beyond reading its point values; detection logs; the plain-setting claim of 'no double counting' was checked from code only for a01 and the additive rows, not for the gate rows.

## [major] All 8 swaps under F are contrasts where the additive row's frozen threshold is one grid step above the other row's; the F deficit equals the one-step threshold shift  -- holds: True
DETAIL: configs/m4.yaml frozen thresholds: cams11 full em_bonus 0.90 (lam 0.2) vs a01 0.85; cams11 plain em_bonus 0.85 vs a01 0.80; cams16 plain em_bonus 0.85 vs a01 0.80; cams16 full em_bonus 0.85 vs a01 0.85. v4.py crosstab over the 36 F primary contrasts on the predicted front, by (threshold of A - threshold of B): +0.05 -> 14 less, 1 cannot tell, 0 greater; 0.00 -> 5 greater, 3 less, 1 cannot tell. The 8 swaps (cams11 full 1a; cams11 plain 1a, 3a; cams16 plain 1a, 2_cho, 2_lin_all, 2_lin_gt, 3a) all sit in the +0.05 group; cams16 full, where every additive row and a01 share 0.85, has none. m4_pred_rows R1 picks: em_bonus moves 0.90->0.85, 0.85->0.80, 0.85->0.80, 0.85->0.80 and a01 moves 0.85->0.80 in full and stays 0.80 in plain, the same pick in all six folds. Since R1 changes only the threshold, F diff = R1 diff - gain(em_bonus) + gain(a01): cams11 full -0.0008 - 0.0171 + 0.0033 = -0.0146 (log -0.0147); cams11 plain +0.0006 - 0.0067 + 0 = -0.0061; cams16 plain -0.0009 - 0.0074 + 0 = -0.0083 (log -0.0082). At equal thresholds with frozen lam (v2.py) em_bonus - a01 on the predicted front is +0.0024 (3/0/3) at 0.85 and -0.0087 (2/0/4) at 0.80 in cams11 full, +0.0006 (3/0/3) at 0.80 in cams11 plain, -0.0009 (4/0/2) at 0.80 in cams16 plain. Front-end data (v3.py, stored features): cosine of adjacent cross-camera same-identity pairs has median 0.818 (GT front) vs 0.786 (predicted) in cams11 and 0.844 vs 0.811 in cams16; share at or above 0.85 falls 0.264 -> 0.162 and 0.460 -> 0.283.
CONSEQUENCE: The section must not present 'em_bonus below a01 under F' as a property of the topology or of the additive prior. It has to state, next to the F classes, that the 8 swaps are exactly the contrasts with a +0.05 frozen-threshold offset, that R1 moves each additive row down one step in six of six folds, and that the three cells then read 'cannot tell' (-0.0008 / +0.0006 / -0.0009). Equally it must not say the re-pick restores the GT-front relation: under R1 and R2 the three cells stay within +/-0.005 of zero.
VERDICT: Not refuted at its core, but it holds only in part: the title and two sentences of the consequence over-generalise from the three 1a cells to all 8 swaps. Everything below was recomputed from reports/m4_pred_contrasts_m4-pred-v1.csv, reports/m4_pred_rows_m4-pred-v1.csv, reports/m4_pred_grid_m4-pred-v1.csv, configs/m4.yaml and the stored features (scripts s1-s4.py under C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\).

CONFIRMED
- Swaps: predicted front, rule F, primary: exactly 8 contrasts go from GT 'greater' to predicted 'less' (cams11 full 1a; cams11 plain 1a, 3a; cams16 plain 1a, 2_cho, 2_lin_all, 2_lin_gt, 3a); none go the other way.
- Frozen thresholds (m4.yaml = frozen_min_score in the rows csv): cams11 full em_bonus 0.90 (lam 0.2) / a01 0.85; cams11 plain 0.85 / 0.80; cams16 plain 0.85 / 0.80; cams16 full 0.85 / 0.85.
- Crosstab by threshold(A) - threshold(B): +0.05 -> 14 less, 1 cannot tell, 0 greater; 0.00 -> 5 greater, 3 less, 1 cannot tell. These are 24 of the 36 contrasts; the other 12 (1b, 1c, ref) involve gate rows with other offsets. All 8 swaps are in the +0.05 group; cams16 full has no swap.
- R1 picks: em_bonus 0.90->0.85, 0.85->0.80, 0.85->0.80, 0.85->0.80 (cams11 full, cams11 plain, cams16 full, cams16 plain), a01 0.85->0.80 in full and 0.80 in plain, same pick in 6/6 folds.
- Decomposition for the three 1a cells (exact, since R1 changes only the threshold and the pick is the same in every fold): cams11 full -0.000825 - 0.017100 + 0.003219 = -0.014706; cams11 plain +0.000628 - 0.006730 = -0.006102; cams16 plain -0.000900 - 0.007343 = -0.008242. All match the contrasts csv.
- R1 class of the three 1a cells: cannot tell, -0.000825 (3/0/3), +0.000628 (3/0/3), -0.000900 (4/0/2). R2: cannot tell, +0.005006 (4/0/2), +0.000067 (3/0/3), +0.000208 (4/0/2). GT front is 'greater' in all three under every rule, so the re-pick does not restore the GT relation.
- Equal thresholds at frozen lam (grid): cams11 full +0.002394 (3/0/3) at 0.85 and -0.008684 (2/0/4) at 0.80; cams11 plain +0.000628 (3/0/3) at 0.80; cams16 plain -0.000900 (4/0/2) at 0.80.
- Feature data (my pair counts equal n_gt_pairs of the grid in all 24 scene x camera-set x front cases): the reviewer's numbers are means of per-scene values: median 0.818 vs 0.786 (cams11), 0.844 vs 0.811 (cams16); share >= 0.85 0.264 -> 0.162 and 0.460 -> 0.283. Pooled over pairs they are 0.818 / 0.785, 0.844 / 0.811, 0.259 -> 0.160, 0.457 -> 0.280.

NOT CONFIRMED
1. 'The F deficit equals the one-step threshold shift' is false for the two 3a swaps (oracle_bonus - a01, plain). cams11 plain 3a: R1 moves oracle_bonus 0.85->0.80 but the contrast stays 'less', -0.002351 (1/0/5); the shift accounts for 0.0029 of the 0.0053. cams16 plain 3a: R1 keeps oracle_bonus at 0.85 in 6/6 folds (fold_picks 0.2/0.85), so R1 = F = -0.002339, 'less' (1/0/5); at equal threshold 0.80 it is -0.007693 (1/0/5), i.e. worse. Both change only under R2, where lam drops from 0.3 / 0.2 to 0.05-0.1: +0.004366 and +0.005108, 'greater' 5/0/1, below 0.010. For these two the frozen lam is what matters, not the threshold step.
2. 'The 8 swaps are exactly the contrasts with a +0.05 offset' is wrong: 15 contrasts have that offset, 8 are swaps. The other 7: cams11 full 2_cho / 2_lin_all / 2_lin_gt (cannot tell -> less), cams11 full 3a (greater -> cannot tell), cams11 plain 2_cho / 2_lin_all / 2_lin_gt (cannot tell -> less).
3. 'R1 moves each additive row down one step in six of six folds' is true for em_bonus in all four cells but not for every additive row: oracle_bonus cams16 plain stays at 0.85, and cho_bonus / lin_*_bonus in the plain cells stay at 0.80.
4. In cams11 full R1 does not equalise the thresholds: a01 also moves down, so the R1 value -0.0008 is still taken at a +0.05 offset (0.85 vs 0.80).
5. 'Within +/-0.005 under R1 and R2': the cams11 full R2 value is +0.005006, so this is true only to three decimals.

For the three cams16 plain claim-2 swaps the title does hold: R1 gives +0.000176 (4/0/2), -0.000462 (4/0/2), -0.002384 (2/0/4), all cannot tell; the F deficit is em_bonus's own step, 0.007343.

Added context from the same grid: 7 of the 8 swap deficits are below 0.010 under F (only cams11 full 1a, -0.0147, is not). On the GT front the 'greater' class of these contrasts also depends on the offset: with both rows at B's threshold, cams11 plain 1a is -0.0054 (3/0/3), cams16 plain 1a +0.0085 (4/0/2), cams16 plain 2_cho / 2_lin_all / 2_lin_gt +0.0024 / +0.0085 / +0.0081 (cannot tell).

Not checked: the reviewer's own scripts v2-v4 were not located or read (numbers were recomputed independently); the analysis log lines were not compared, only the csv outputs. Nothing was rerun; no file in D:\cnt-exp was written.
CORRECTED: All 8 F swaps on the predicted front (GT 'greater' -> predicted 'less') lie among the 15 primary contrasts in which row A's frozen threshold is one grid step (+0.05) above row B's; none lies among the 9 contrasts with equal thresholds or in cams16 full. The 8 are a subset of the 15, not all of them: the other 7 are cams11 full 2_cho / 2_lin_all / 2_lin_gt and cams11 plain 2_cho / 2_lin_all / 2_lin_gt (cannot tell -> less) and cams11 full 3a (greater -> cannot tell). Seven of the 8 swap deficits are below 0.010; only cams11 full 1a (-0.0147) is not.

For 6 of the 8 swaps the F deficit is the em_bonus row's own one-step threshold move. R1 moves em_bonus down one step in 6/6 folds (0.90->0.85 in cams11 full, 0.85->0.80 elsewhere) and the contrasts then read 'cannot tell': 1a -0.0008 (3/0/3, cams11 full; a01 also moves 0.85->0.80 there, so the offset remains), +0.0006 (3/0/3, cams11 plain), -0.0009 (4/0/2, cams16 plain); cams16 plain 2_cho +0.0002 (4/0/2), 2_lin_all -0.0005 (4/0/2), 2_lin_gt -0.0024 (2/0/4). At equal thresholds and frozen lam, 1a is +0.0024 (3/0/3) at 0.85 and -0.0087 (2/0/4) at 0.80 in cams11 full, +0.0006 at 0.80 in cams11 plain, -0.0009 at 0.80 in cams16 plain. Under R2 the three 1a cells are +0.0050 (4/0/2), +0.0001 (3/0/3), +0.0002 (4/0/2), all 'cannot tell'.

For the two 3a swaps (oracle_bonus - a01, plain) the threshold step does not account for the deficit. cams11 plain: R1 moves 0.85->0.80 and the contrast stays 'less', -0.0024 (1/0/5), against -0.0053 under F. cams16 plain: R1 keeps 0.85 in 6/6 folds, R1 = F = -0.0023 (1/0/5), and at equal threshold 0.80 it is -0.0077 (1/0/5). Both turn 'greater, below 0.010' only under R2, where lam drops from 0.3 / 0.2 to 0.05-0.1: +0.0044 and +0.0051 (5/0/1).

The section should therefore not present 'em_bonus below a01 under F' as a property of the topology or of the additive prior: next to the F classes it should give the +0.05 offset, the R1 picks and the R1 / R2 classes above. It should not say the re-pick restores the GT-front relation either: the six em_bonus contrasts stay 'cannot tell' within about 0.005 of zero, and the two 3a contrasts return to 'greater' only under R2 and below 0.010. Supporting front-end data (stored features, same-identity adjacent cross-camera pairs, mean of per-scene values): median cosine 0.818 (GT front) vs 0.786 (predicted) in cams11 and 0.844 vs 0.811 in cams16; share at or above 0.85 0.264 -> 0.162 and 0.460 -> 0.283 (pooled over pairs: 0.259 -> 0.160 and 0.457 -> 0.280).

## [major] What the spec's rules require the section to say (room, contrary-to-expectation, categories)  -- holds: True
DETAIL: Room table (log lines 189-194, recomputed): no cell has a01(F) - a00 below 0.010 (0.1483, 0.0513, 0.1377, 0.0782) and none has best R1 row - a00 below 0.010 (0.1557, 0.0556, 0.1765, 0.0797). Contrasts csv, rule F, predicted front, 36 primary items: 22 class changed, 12 same direction with both at or above 0.010, 1 same direction with predicted below 0.010 (cams16 full 3b), 1 same direction with GT already below 0.010 (cams11 plain ref), 0 'both cannot tell'. Breakdown of the 22: greater->less 8, greater->cannot tell 1 (cams11 full 3a), cannot tell->less 10, cannot tell->greater 1 (cams11 full 1c), less->cannot tell 2 (cams11 full ref, cams11 plain 3b). R1: 19 changed, 4 both cannot tell; R2 (24 items): 9 changed. The 8 greater<->less swaps under F: cams11 full 1a (+0.0257 -> -0.0147, 0/0/6); cams11 plain 1a (+0.0026 -> -0.0061), 3a (+0.0307 -> -0.0053); cams16 plain 1a (+0.0213 -> -0.0082), 2_cho (+0.0152 -> -0.0072), 2_lin_all (+0.0214 -> -0.0078), 2_lin_gt (+0.0209 -> -0.0097), 3a (+0.0222 -> -0.0023). Seven of the eight have a predicted-front mean below 0.010 in absolute value; only cams11 full 1a does not.
CONSEQUENCE: Neither pre-declared phrase ('冻结阈值在这种前端上几乎不产生关联', '关联没有可读的余量') applies to any cell, so all four cells go into the summary with their F classes as listed and none can be set aside. The section must name the 8 swaps as 'contrary to the expectation written in the spec' (the spec expected no reversal), write each of the 22 as '类别变了：从……到……', not count the 4 'both cannot tell' items under R1 as agreement, and not write the 2 below-0.010 same-direction items as the relation being kept. F, R1 and R2 disagree on 1a and 3a, so the three must be printed side by side.
VERDICT: Could not refute. I recomputed every class from reports/m4_pred_grid_m4-pred-v1.csv with my own script (own frozen-value lookup from configs/m4.yaml, own nested leave-one-out, own class and transition rules; no repo analysis code imported). The script is C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\recheck.py.

**Agreement with the outputs**
- All 96 primary predicted-front rows of reports/m4_pred_contrasts_m4-pred-v1.csv match my recompute: max |diff_tune − mine| 3.2e-13 (GT side 3.1e-13); class, below_margin and wzl identical on both fronts.

**Room table (log lines 189-194)**
- a01(F) − a00: 0.1483 / 0.0513 / 0.1377 / 0.0782, as stated.
- Best R1 row − a00: 0.1557 / 0.0556 / 0.1765 / 0.0797, as stated (best rows: oracle_bonus, lin_gt_bonus, oracle_bonus, lin_gt_bonus).
- No value is below 0.010, so neither pre-declared phrase of spec line 92 applies to any cell.

**Counts (match log lines 424-430)**
- F, 36 items: 22 changed, 12 same direction with both at or above 0.010, 1 same direction with predicted below 0.010 (cams16 full 3b, −0.0138 -> −0.0094), 1 with GT already below 0.010 (cams11 plain ref, +0.0095 -> +0.0163), 0 both cannot tell.
- Breakdown of the 22: greater->less 8, greater->cannot tell 1 (cams11 full 3a), cannot tell->less 10, cannot tell->greater 1 (cams11 full 1c), less->cannot tell 2 (cams11 full ref, cams11 plain 3b).
- R1: 19 changed, 4 both cannot tell (cams11 full 2_cho and 2_lin_gt; cams11 plain 2_cho and 2_lin_all). R2: 24 items, 9 changed.

**The 8 swaps**
- All eight reproduce with the stated means, including cams11 full 1a at +0.0257 -> −0.0147 with 0/0/6.
- Seven have a predicted mean below 0.010 in absolute value; only cams11 full 1a does not.

**Consequences against the spec**
- Contrary-to-expectation definition (line 11), (c) not counted as same class and (b) not written as the relation being kept (line 90), the wording for (d) and the side-by-side rule (lines 96-97) all read as the finding says.

**Two omissions, neither a contradiction**
- Rule disagreement is wider than 1a and 3a: the predicted class differs among the available rules in 19 of 36 primary items, across 7 of 9 contrasts.
- Spec line 30 qualifies the full cells: the multi-match bound is at or above 0.010 in every tune scene (recomputed from the grid; equals the frontend csv), so full-setting differences may only be written as description with that note.

Not checked: the grid itself was taken as given (nothing rerun), and no report section exists yet to compare the wording against.
CORRECTED: All numbers in the finding stand as stated: the room values, the F / R1 / R2 counts, the breakdown of the 22, and the 8 swaps with their means. Two additions.

1. The side-by-side rule (spec line 97) covers more than 1a and 3a. The predicted-front class differs among the available rules in 19 of 36 primary items, across 7 of 9 contrasts:
- 1a: 4 cells.
- 3a: 3 cells; cams16 full is 大于 under all three rules.
- 3b: 3 cells.
- 2_cho: 3 cells; 2_lin_all: 3 cells; 2_lin_gt: 2 cells.
- ref: 1 cell.
- Only 1b and 1c keep one class under every rule in every cell.
- F and R1 alone differ in 14 of 36.

What happens to the 8 F swaps under the other rules:
- Six become 分不出 under R1 with |mean| at or below 0.0024: cams11 full 1a (−0.0008, 3/0/3), cams11 plain 1a (+0.0006, 3/0/3), cams16 plain 1a (−0.0009, 4/0/2), 2_cho (+0.0002, 4/0/2), 2_lin_all (−0.0005, 4/0/2), 2_lin_gt (−0.0024, 2/0/4).
- The two 3a swaps stay 小于 with the below-0.010 note under R1 (cams11 plain −0.0024, cams16 plain −0.0023, both 1/0/5) and turn 大于 with the note under R2 (+0.0044, +0.0051, both 5/0/1).
- For cams11 plain 1a the GT side is itself below 0.010 (+0.0026), so that swap is between two sub-0.010 means.

2. "None can be set aside" is right for the room rule, but the two full cells carry a separate spec qualification (line 30). The multi-match bound 2·n_multi/(n_gt+n_pred) is not below 0.010 in any tune scene:
- cams11: 0.0101 to 0.0261, mean 0.0162.
- cams16: 0.0106 to 0.0309, mean 0.0203.
So the full-setting differences may only be written as description with that note. This includes the one swap whose predicted mean is at or above 0.010 (cams11 full 1a, −0.0147), which is smaller than the cams11 mean bound of 0.0162.

## [major] Multi-match bound is at or above 0.010 in all 12 (scene, camera set): every full-setting difference and every statement using ceil is a caveated description  -- holds: True
DETAIL: m4_pred_frontend csv, tune scenes: bound min 0.0101 (s18 cams11), max 0.0309 (s11 cams16), mean 0.0162 (cams11) and 0.0203 (cams16). The two full-cell 1a values under F are -0.0147 (cams11) and +0.0161 (cams16), i.e. no larger than the mean bound of their camera set; median absolute F primary difference in full is 0.0178 (cams11) and 0.0161 (cams16). Own computation for the ceil row (v3.py): GT boxes matched by more than one predicted box of the box's own mapped identity add 0.0026 to 0.0073 to ceil IDF1 (mean 0.0044 cams11, 0.0058 cams16), about a third of the bound. For method rows the realised amount cannot be computed from the saved outputs. The same formula on the GT-front a00 rows of the grid gives 0.062 to 0.279 (mean 0.155 cams11, 0.163 cams16), so the bound counts any overlapping match and is loose on both fronts.
CONSEQUENCE: Per scoring rule 4 the section has to attach the double-counting note to: all contrasts in cams11 full and cams16 full under all three rules (including the only 'greater' 1a cell, cams16 full +0.0161), the ceil row, the ceil - a00 room (0.4853 / 0.5591) and every 'position between a00 and ceil' in full. Plain rows do not need it. The section should not write that the GT front is free of the issue on the strength of this bound, and may add that the realised amount in ceil is 0.003 to 0.007.
VERDICT: I could not refute it. Every number in the finding reproduces, and rule 4 of the spec (line 30) is triggered in every (scene, camera set). Two parts of the finding need qualifying: the method-row claim and the plain-row claim.

**Reproduced from the saved csv files** (script `a.py`):
- **Bound, tune:** min 0.010104 (s18 cams11), max 0.030916 (s11 cams16), mean 0.016210 (cams11) and 0.020304 (cams16). s01 is 0.0138 / 0.0171, so all 14 cells are at or above 0.010.
- **1a under F, pred front:** cams11 full is -0.014706 (0/0/6, 小于) and cams16 full is +0.016126 (6/0/0, 大于). The cams16 full cell is the only 大于 1a cell under F; it is also 大于 under R1 (+0.009983, below margin).
- **Median |diff_tune| of the 9 primary F contrasts in full:** 0.017785 (cams11) and 0.016126 (cams16).
- **ceil − a00 room:** 0.485284 / 0.559098.
- **Same formula on the GT front:** 0.0623 (s13 cams11) to 0.2785 (s11 cams11), mean 0.1545 (cams11) and 0.1626 (cams16). `m4_pred.py` line 123 counts every predicted box with IoU >= 0.5 on a GT box regardless of identity, so the bound is loose on both fronts. Realised double counting in GT-front ceil is exactly 0, since ceil_gt = 1.0.

**Reproduced by my own computation for ceil** (script `b.py`; it first matches the grid's n_gt, n_pred, n_multi and ceil idf1 to 1e-12 in all 14 cells):
- Counting each GT box at most once per id pair lowers tune ceil IDF1 by 0.00258 (s16 cams11) to 0.00729 (s20 cams16), mean 0.00438 (cams11) and 0.00579 (cams16). The reviewer's own-identity definition gives identical numbers.
- This is 0.27 / 0.285 of the mean bound, and 0.135 to 0.425 per cell, so "about a third" is slightly generous.
- On s01 the amount is 0.0063 / 0.0083, so "0.003 to 0.007" is a tune-only range.
- a00 has no double counting (0 repeated GT-box/tracklet matches), so the room is inflated only through ceil.

**Qualification 1: method rows.** The grid and the run directory hold no per-tracklet ids, so the claim is true for those files. But a01 needs no fit and can be recomputed from the saved tracklets and features. My recomputation (script `c.py`) reproduces the grid a01 idf1 to 1e-12 and n_ids in all 24 tune cells at the frozen thresholds (0.85 full, 0.80 plain). Realised double counting for a01 is:
- exactly 0 in all 12 plain cells;
- 0 to 0.00030 in full (largest: s20 cams16 0.00030, s11 cams11 0.00017), mean 0.00003 (cams11) and 0.00006 (cams16).

For topology rows the amount remains unknown. `assoc.gate` admits overlapping pairs on signed edges, so it could be larger there. Since a01's is about 0, any inflation in 1a, 1b and 3a goes one way, in favour of the topology row. It cannot explain the negative cams11 full 1a (-0.0147) or the negative 1b cells; it could only shrink positive cells such as cams16 full 1a (+0.0161).

**Qualification 2: plain rows.** Plain IDF1 values and plain contrasts need no note, but plain positions between a00 and ceil divide by a ceil that is inflated by about 0.004 to 0.006, which is roughly 1% of the position.

**Not checked:** the realised amount for em, oracle, cho and lin rows (it would need the topology fits rerun), and method rows on the GT front.
CORRECTED: The multi-match bound is at or above 0.010 in all 12 tune (scene, camera set) cells: min 0.0101 (s18 cams11), max 0.0309 (s11 cams16), mean 0.0162 (cams11) and 0.0203 (cams16). It is also above 0.010 on s01 (0.0138 cams11, 0.0171 cams16). Scoring rule 4 therefore requires the double-counting note on every full-setting contrast under F, R1 and R2, on the ceil row, on the ceil − a00 room (0.4853 / 0.5591) and on every position between a00 and ceil. That includes plain positions, whose denominator uses ceil (effect about 1%). Plain IDF1 values and plain contrasts do not need it.

The bound is loose. It counts any predicted box overlapping a GT box regardless of identity, and the same formula gives 0.062 to 0.279 on the GT front, so it cannot be used to say the GT front is free of the issue. The realised amounts are:
- **ceil, tune:** 0.0026 to 0.0073, mean 0.0044 (cams11) and 0.0058 (cams16), about 0.27 to 0.29 of the mean bound. On s01 it is 0.0063 / 0.0083. Without it the room is about 0.481 / 0.553.
- **a00:** 0.
- **a01 at the frozen threshold** (recomputable from the saved tracklets and features; reproduces the grid to 1e-12): 0 in all 12 plain cells and at most 0.0003 in full, mean 0.00003 (cams11) and 0.00006 (cams16).
- **Topology rows (em, oracle, cho, lin):** not computable from the saved outputs; only the bound is known.

Because a01 is essentially unaffected, any double counting in the full contrasts against a01 (1a, 1b, 3a) can only favour the topology row. It cannot account for the negative cells (cams11 full 1a at -0.0147; 1b at -0.0247 / -0.0332). It could only reduce the positive ones (cams16 full 1a at +0.0161, 3a at +0.0255), each by at most the bound.

## [major] Full setting on the predicted front is mostly same-camera fragment merging  -- holds: True
DETAIL: Grid at frozen values, tune mean (v1.py; links = n_tracklets - n_ids, cross = n_pred_pairs): cams11 full a01 1490.2 links of which 327.5 cross-camera adjacent (78% same-camera), em_bonus 1524.0 / 131.0 (91%); cams16 full a01 2691.8 / 933.0 (65%), em_bonus 2903.0 / 944.3 (67%). GT front for comparison: cams11 full a01 548.8 / 224.3, em_bonus 534.5 / 177.8. In cams11 full em_bonus has 33.8 more links but 196.5 fewer cross-camera pairs than a01; in cams16 full it has 211.2 more links of which 11.3 are cross-camera pairs (true hand-off pairs +92.2 per scene). a01 full - a01 plain is 0.097 (cams11) and 0.060 (cams16) on the predicted front against 0.018 and 0.050 on the GT front. Own reference row from the front-end files (v3.py): merging only same-camera tracklets of one mapped identity gives 0.4632 (cams11) and 0.3188 (cams16), against a00 0.1909 / 0.1369 and ceil 0.6761 / 0.6960; every full method row at the frozen values is below it (cams11 0.289 to 0.344; cams16 0.221 to 0.300). Front end: 2.95 / 3.08 predicted tracklets per GT (camera, identity) against 1.69 / 1.78 GT tracklets.
CONSEQUENCE: Full-cell contrasts on the predicted front cannot be described as cross-camera association results. The section must report the link counts and the cross-camera share per row (the spec asks for it) and say that in cams16 full, the one cell where 1a stays 'greater', em_bonus adds 211 links per scene of which 11 are cross-camera adjacent pairs. No sentence may compare full with plain on the predicted front as the value of re-entry or overlap handling.
VERDICT: Not refuted: every number in the finding reproduces, and the consequence stands. Three parts of the wording are stronger than the data and are corrected below.

**Reproduced from the grid (frozen values, tune mean; `fm_grid.py`)**
- Links / cross-camera pairs, predicted front, full: cams11 a01 1490.2 / 327.5 (78.0% same-camera), em_bonus 1524.0 / 131.0 (91.4%); cams16 a01 2691.8 / 933.0 (65.3%), em_bonus 2903.0 / 944.3 (67.5%).
- GT front, cams11 full: a01 548.8 / 224.3, em_bonus 534.5 / 177.8.
- em_bonus − a01, predicted full: cams11 +33.8 links, −196.5 cross; cams16 +211.2 links, +11.3 cross, true hand-off pairs +92.2 (183.8 to 276.0).
- a01 full − plain: predicted 0.0970 / 0.0595, GT 0.0179 / 0.0501.
- a00 0.1909 / 0.1369, ceil 0.6761 / 0.6960; full rows span 0.2893–0.3439 (cams11) and 0.2209–0.3001 (cams16).
- Front end: 2.953 / 3.077 predicted against 1.693 / 1.775 GT tracklets per (camera, identity).
- 1a under F on the predicted front is "greater" only in cams16 full (+0.0161, 6/0/0), matching the contrasts csv.

**Confirmed by my own recomputation (`fm_decomp.py`, 6 tune scenes × 2 camera sets)**
- I recomputed the a01 and em_bonus links at the frozen values. IDF1 matched the grid within 1e-12, and n_ids and n_pred_pairs matched exactly, in all 48 rows.
- The number of cross-camera Hungarian links equals n_pred_pairs in every row, so links − cross is exactly the number of same-camera links. The "or chains through a third tracklet" caveat in the runner comment and the section 16 template is not needed.
- The same-camera reference row reproduces: 0.4632 (cams11) and 0.3188 (cams16).

**Where the finding overstates**
1. **"Fragment merging" is too specific.** Only 37–46% of the same-camera links join two tracklets with the same mapped identity; 41–47% involve a tracklet with no mapped identity and 13–16% join different identities (a01 cams11: 43% / 44% / 13%).
2. **"Mostly" holds for IDF1 only in cams11.** Keeping only the same-camera links gives 77% (a01) and 84% (em_bonus) of the gain over a00 in cams11, but 45% and 41% in cams16. Cross-camera links alone give 16% / 10% in cams11 and 36% / 32% in cams16.
3. **The 211 / 11 sentence does not locate the cams16 full 1a difference.** With same-camera links only, em_bonus − a01 is +0.0008 (3 of 6 scenes positive); with cross-camera links only it is −0.0004 (2 of 6). The +0.0161 appears only with both sets together.
4. **"Every full row is below the reference" is true for tune means only.** Per scene, 4 of 132 (scene, row) cells in cams16 exceed it: s16 em_bonus 0.3090, oracle_bonus 0.3090 and chow_bonus 0.3059 against 0.2854; s10 oracle_bonus 0.3002 against 0.2932.

**Context the finding omits**
- The GT front in cams11 full is already majority same-camera by link count (a01 59.1%, em_bonus 66.7%); cams16 GT is 36.6% / 30.5%.
- Not every predicted full row is majority same-camera: cams16 oracle_gate is 47.1%.
- 1a in cams16 full is "greater" under F only; R1 gives +0.00998 (5/0/1, below 0.010) and R2 is undecided (+0.0061, 4/0/2).
- The uncommitted `reports/m4_pred_sec16_template.md` (line 70) already gives the cams11 a01 link example and says the relation to IDF1 was not analysed; the per-row table is in `reports/m4_pred_analysis_m4-pred-v1.log` (lines 196 on).

**Not checked:** the split was done for a01 and em_bonus only (no other rows, not s01, not R1/R2 picks); the 2×2 mix of one method's same-camera links with the other's cross-camera links is not a valid chain structure and I did not use it.

Scripts and outputs are in `C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\`: `fm_grid.py` / `fm_grid.out`, `fm_decomp.py` / `fm_decomp.csv` / `fm_decomp.out`, `fm_post.py` / `fm_post.out`.
CORRECTED: On tune (post hoc), predicted front, full setting, frozen values: most links are same-camera links. For a01 and em_bonus the share is 78% and 91% in cams11 and 65% and 67% in cams16; on the GT front it is 59% and 67% in cams11 and 37% and 31% in cams16. Across all predicted full rows the share runs from 64% to 92% in cams11 and from 47% (oracle_gate) to 74% in cams16. Links minus cross-camera pairs is exactly the number of same-camera Hungarian links (recomputed, equal in 48 of 48 rows).

These same-camera links are not all fragment merges: 37–46% join two tracklets of the same mapped identity, 41–47% involve a tracklet without a mapped identity, and 13–16% join different identities.

In IDF1 terms, same-camera links alone give 77% (a01) and 84% (em_bonus) of the gain over a00 in cams11, but only 45% and 41% in cams16, where cross-camera links alone give 36% and 32%.

In cams16 full, the one cell where 1a is "greater" under F (+0.0161, 6/0/0; R1 +0.00998, below 0.010; R2 undecided), em_bonus makes 211.2 more links per scene than a01. Net, 11.3 of these are cross-camera, with 92.2 more true hand-off pairs. The difference is not located in either part: same-camera links only give +0.0008 (3 of 6 scenes), cross-camera links only give −0.0004 (2 of 6).

An identity-reading reference that merges only same-camera tracklets of one mapped identity gives 0.4632 (cams11) and 0.3188 (cams16) against a00 0.1909 / 0.1369 and ceil 0.6761 / 0.6960. Every full row's tune mean is below it (0.289–0.344; 0.221–0.300); per scene, 4 of 132 cams16 cells exceed it (s16 em_bonus, oracle_bonus, chow_bonus; s10 oracle_bonus).

a01 full − plain is 0.097 / 0.060 on the predicted front against 0.018 / 0.050 on the GT front; in cams11 the same-camera links of full a01 alone (0.3049) already exceed plain a01 (0.2422).

Consequence: full-cell contrasts on the predicted front cannot be described as cross-camera association results, nor as pure fragment merging. Section 16 should give links and the same-camera share per row, and should not read full − plain as the value of re-entry or overlap handling.

## [major] 'Oracle topology (3a) also stops helping in three cells' holds under F and R1 only; under R2 it reads 'greater' in all four cells, with picks on the lam grid's lower edge  -- holds: True
DETAIL: 3a predicted front: F +0.0048 cannot tell (3/0/3), -0.0053 less (1/0/5), +0.0255 greater (6/0/0), -0.0023 less (1/0/5) for cams11 full, cams11 plain, cams16 full, cams16 plain; R1 +0.0042 cannot tell, -0.0024 less, +0.0226 greater, -0.0023 less; R2 +0.0189 greater (5/0/1), +0.0044 greater (5/0/1, below 0.010), +0.0226 greater (6/0/0), +0.0051 greater (5/0/1, below 0.010). Frozen oracle_bonus lam is 0.3 / 0.3 / 0.1 / 0.2 with thresholds 0.90 / 0.85 / 0.85 / 0.85; R2 picks (0.1, 0.85), (0.05, 0.80), (0.1, 0.80), (0.05, 0.80). Fold picks at lam = 0.05, the smallest value on the grid: oracle_bonus plain 3 of 6 (cams11) and 6 of 6 (cams16); em_bonus plain 5 of 6 and 6 of 6. In-sample best additive row minus best a01 on the predicted front (v2.py): oracle_bonus +0.0189, +0.0058, +0.0226, +0.0051; em_bonus +0.0078, +0.0017, +0.0100, +0.0002; on the GT front oracle_bonus +0.1034, +0.0307, +0.0654, +0.0222.
CONSEQUENCE: The section must give 3a under the three rules side by side and must not use '3a also disappears' to argue that the loss is due to association difficulty and not to the learned topology: the design cannot separate these (history and evaluation front changed together; the oracle topology uses IoU-mapped identities). It must say that the R2 values of 1a, 3a and 3b in the two plain cells come from picks at the bottom of the lam grid (0.05), so R2 there is the additive row closest to a01 that the grid allows.
VERDICT: Could not refute. Every number in the finding reproduces, both from the analysis tables and from my own nested leave-one-out recomputation on reports/m4_pred_grid_m4-pred-v1.csv (34776 rows). Two points of wording are looser than the data, and two caveats are missing.

**What I reproduced**

- **3a, predicted front** (reports/m4_pred_contrasts_m4-pred-v1.csv, rows 154-156, 184-186, 222-224, 252-254; cells in the order cams11 full, cams11 plain, cams16 full, cams16 plain):
  - F: +0.004760 cannot tell (3/0/3), -0.005298 less (1/0/5), +0.025524 greater (6/0/0), -0.002339 less (1/0/5).
  - R1: +0.004171 cannot tell, -0.002351 less, +0.022629 greater, -0.002339 less.
  - R2: +0.018947 greater (5/0/1), +0.004366 greater (5/0/1, below 0.010), +0.022629 greater (6/0/0), +0.005108 greater (5/0/1, below 0.010).
  - My recomputation of R2 gives the same four means and the same win/loss counts.
- **Frozen oracle_bonus values** (configs/m4.yaml lines 80-81, 102-103): lam 0.3 / 0.3 / 0.1 / 0.2, thresholds 0.90 / 0.85 / 0.85 / 0.85.
- **R2 picks** (rows csv, columns h and min_score): (0.1, 0.85), (0.05, 0.80), (0.1, 0.80), (0.05, 0.80).
- **Folds at lam = 0.05** (fold_picks, and my recomputation): oracle_bonus plain 3 of 6 (cams11) and 6 of 6 (cams16); em_bonus plain 5 of 6 and 6 of 6.
- **In-sample best additive row minus best a01:**
  - Predicted front, oracle_bonus: +0.018947, +0.005759, +0.022629, +0.005108.
  - Predicted front, em_bonus: +0.007762, +0.001704, +0.009983, +0.000208.
  - GT front, oracle_bonus: +0.103377, +0.030654, +0.065436, +0.022233.
- **"Closest to a01":** the additive score is cos + lam * Aff_st (reports/m4_pred.py line 15), and a01's R1 threshold on the predicted front is 0.80 in all four cells. So (0.05, 0.80) is the grid point nearest a01.
- **Confound:** the spec states it itself at lines 116, 119 and 120 (IoU-mapped identities, history and evaluation front changed together, regions refit on predicted endpoints).

**Where the wording is too broad**

1. The title's "picks on the lam grid's lower edge" is true only in the two plain cells. In both full cells oracle_bonus picks lam = 0.1 in 6 of 6 folds, and 0.1 is an interior maximum. In-sample gain over best a01 at lam 0.05 / 0.1 / 0.2 / 0.3:
   - cams11 full: +0.0137 / +0.0189 / +0.0122 / +0.0042.
   - cams16 full: +0.0135 / +0.0226 / +0.0127 / -0.0063.
   
   The cams11 full value at lam 0.3 equals the R1 value, so the F/R1 "cannot tell" there comes from the frozen lam 0.3.
2. In cams11 plain only 3 of 6 oracle_bonus folds sit at 0.05; the other three are at 0.1. In-sample the two are nearly tied (+0.0058 against +0.0054).

**Caveats the finding omits**

- **Multi-match bound.** I computed 2 * n_multi / (n_gt + n_pred) from the predicted-front a00 rows: tune mean 0.0162 (cams11) and 0.0203 (cams16), per scene 0.010 to 0.031. Under scoring rule 4 of the spec, full-cell differences of this size (+0.0189, +0.0226) are descriptive only.
- **s01 under R2.** The point values are +0.0300, -0.0023, +0.0229, -0.0003, so the two plain "greater" readings are negative on the dev scene.

**Relation to the draft section**

By grep only, in the untracked reports/m4_pred_sec16_template.md:
- Line 117 already gives 3a under F, R1 and R2 side by side.
- Line 99 ("so the change in 1a cannot be put on the learned topology alone") is the inference the finding objects to.
- Line 144 ("joint re-selection pushes lam to the grid minimum") is not true for oracle_bonus in the full cells, where 0 of 6 folds are at 0.05.

**Not checked:** I did not rerun the grid or the front end, and did not read the full draft section. I did not verify the handoff figures or anything about em_gatea.

Scripts are in C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\ (o3a_1.py, o3a_2.py, o3a_3.py).
CORRECTED: On tune (post hoc), predicted front, 3a (oracle_bonus - a01) for cams11 full / cams11 plain / cams16 full / cams16 plain:

- F: +0.0048 cannot tell (3/0/3), -0.0053 less (1/0/5), +0.0255 greater (6/0/0), -0.0023 less (1/0/5).
- R1: +0.0042 cannot tell, -0.0024 less, +0.0226 greater, -0.0023 less.
- R2: +0.0189 greater (5/0/1), +0.0044 greater (5/0/1, below 0.010), +0.0226 greater (6/0/0), +0.0051 greater (5/0/1, below 0.010).

So "the oracle topology no longer beats a01 in three cells" holds under F and R1 only.

The lower-edge caveat applies to the two plain cells only. There, oracle_bonus folds pick lam = 0.05 in 3 of 6 (cams11, the other three at 0.1) and 6 of 6 (cams16); em_bonus in 5 of 6 and 6 of 6. The threshold is 0.80, the same as a01, so R2 is at or next to the additive row closest to a01 that the grid allows. No lam below 0.05 was computed.

In the two full cells the R2 pick is interior: lam = 0.1 in 6 of 6 folds, against frozen 0.3 (cams11) and 0.1 (cams16). The cams11 full F/R1 "cannot tell" is the frozen lam 0.3, which gives +0.0042 in-sample against +0.0189 at lam 0.1.

Two caveats belong next to the R2 "greater" readings:
- The full-cell differences (+0.0189, +0.0226) are of the same order as the multi-match bound (tune mean 0.016 for cams11, 0.020 for cams16), so by the spec they are descriptive only.
- On s01 the R2 point values are +0.0300, -0.0023, +0.0229, -0.0003: the plain cells are negative.

The section should give 3a under the three rules side by side. It should not use the F-only 3a result to attribute the 1a loss to association difficulty over the learned topology: history and evaluation front changed together, the oracle topology uses IoU-mapped identities, and regions are refit (spec lines 116, 119, 120). It should also not say that joint re-selection pushes lam to the grid minimum in general; for oracle_bonus that is true only in the plain cells.

## [major] 1c 'greater everywhere' on the predicted front means the additive row loses less than the gate; both are at or below a01 in three cells  -- holds: True
DETAIL: F predicted front: 1c +0.0100 (exact 0.010036) / +0.0199 / +0.0494 / +0.0251, all 6/0/0; 1b -0.0247 / -0.0260 / -0.0332 / -0.0333, all 0/0/6 (GT front 1b: +0.0220 cannot tell, -0.0211 less, -0.0078 cannot tell, -0.0061 cannot tell); 1a -0.0147 / -0.0061 / +0.0161 / -0.0082. 1c = 1a - 1b. cams11 full 1c is a class change under all three rules (GT +0.0038 cannot tell, 4/0/2). R2 picks alpha = 1.0, the top of the alpha grid, in 6 of 6 folds for em_gatea in cams11 full and cams16 plain.
CONSEQUENCE: The section may state the 1c numbers and that 1c is 'greater' in 12 of 12 (cell, rule) on the predicted front, but must print 1a and 1b beside it and say that in cams11 full, cams11 plain and cams16 plain both rows are not above a01. It must list cams11 full 1c as '类别变了：从分不出到大于', not as agreement, and must not present the two fronts as two independent observations of claim 1 (same six scenes, same people).
VERDICT: I could not refute it. Every number in the finding reproduces from my own recomputation off the raw grid (reports/m4_pred_grid_m4-pred-v1.csv; F at the configs/m4.yaml picks, R1/R2 by nested leave-one-out with the spec's tie rule), and matches reports/m4_pred_contrasts_m4-pred-v1.csv and reports/m4_pred_rows_m4-pred-v1.csv. Script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\c3.py.

Verified, predicted front, rule F (cell order cams11 full / cams11 plain / cams16 full / cams16 plain):
- 1c: +0.010036 / +0.019851 / +0.049356 / +0.025077, all 6/0/0.
- 1b: -0.024742 / -0.025952 / -0.033230 / -0.033320, all 0/0/6. GT front 1b: +0.021983 (4/0/2, cannot tell) / -0.021068 (1/0/5, less) / -0.007811 (2/0/4, cannot tell) / -0.006058 (3/0/3, cannot tell).
- 1a: -0.014706 / -0.006102 / +0.016126 / -0.008242 (0/0/6, 0/0/6, 6/0/0, 0/0/6).
- 1c = 1a - 1b holds to 1e-6 in all 12 (cell, rule), because a01 is the same row in both.
- 1c is "greater", 6/0/0, mean >= 0.010 in 12 of 12 (cell, rule) on the predicted front.
- cams11 full 1c is a class change under F, R1 and R2 (transition column says 类别变了 in all three).
- R2 fold picks for em_gatea on the predicted front: alpha = 1.0 in 6/6 folds in cams11 full and in cams16 plain (2/6 in cams11 plain, 0/6 in cams16 full).
- Spec line 96 already says the two fronts share scenes and people and are not an independent repeat.

The finding has bite on the draft: the untracked reports/m4_pred_sec16_template.md says at line 7 "四格里方向都没变的是…（1c）" and at line 143 "方向没变…（1c，四格、三种取值规则）", while its own line 96 lists cams11 full as 类别变了.

Four refinements, none of which overturns it:
1. "Both at or below a01 in three cells" is literal only under F. Under R1 em vs a01 in those cells is -0.000825 / +0.000628 / -0.000900, under R2 +0.005006 / +0.000067 / +0.000208, all "cannot tell". Under R2 cams16 full is also "cannot tell" (+0.006126, 4/0/2); under R1 it is "greater" but below 0.010 (+0.009983, 5/0/1). em is above a01 by >= 0.010 in only 1 of 12 (cell, rule): F cams16 full.
2. The parenthetical "GT +0.0038 cannot tell, 4/0/2" is the F and R1 value; under R2 the GT value is -0.001178, 3/0/3.
3. The cams11 full F value +0.010036 is at the margin. Under the ignore-as-error sensitivity it is 0.009885 (class still greater). Per scene it is 0.0043 / 0.0076 / 0.0288 / 0.0017 / 0.0072 / 0.0106, so the mean is carried by s13. The multi-match bound 2*n_multi/(n_gt+n_pred) for cams11 averages 0.0162 (0.0101 to 0.0261), not below 0.010, so spec scoring rule 4 says this full-setting difference is description with that note only.
4. alpha = 1.0 is the end of the parameter range, not a truncated grid: src/cnt/assoc.py line 91 makes the score appearance-only on the pairs the topology keeps. The finding omits the symmetric fact that R2 also pushes the additive row to the grid bottom lambda = 0.05: 6/6 folds in cams16 plain, 5/6 in cams11 plain, 2/6 in each full cell.

Not checked: I did not rerun the grid, detector or evaluator, so grid IDF1 values are taken as given; s01 point values were read from the CSV only. Severity "major" is a judgment I did not test beyond the draft-template lines quoted.
CORRECTED: On the predicted front (tune, post hoc), 1c (em - em_gatea) is "greater", 6/0/0, in 12 of 12 (cell, rule). Under F it is +0.0100 (0.010036) / +0.0199 / +0.0494 / +0.0251 for cams11 full / cams11 plain / cams16 full / cams16 plain. This means the additive row loses less than the gate, not that it gains.

- em_gatea is below a01 with 0/0/6 in all 12 (cell, rule). Under F: -0.0247 / -0.0260 / -0.0332 / -0.0333.
- em vs a01 under F is -0.0147 / -0.0061 / +0.0161 / -0.0082: less, 0/0/6, in three cells. Under R1 those three cells are "cannot tell" (-0.0008 / +0.0006 / -0.0009). Under R2 all four cells are "cannot tell" (+0.0050 / +0.0001 / +0.0061 / +0.0002). em is above a01 by >= 0.010 in 1 of 12 (cell, rule): F cams16 full.
- cams11 full 1c is 类别变了：从分不出到大于 under all three rules. GT is +0.0038, 4/0/2 under F and R1, and -0.0012, 3/0/3 under R2.
- The cams11 full F value is at the margin: 0.009885 under the ignore-as-error sensitivity, five of six scenes at or below 0.0106, and the cams11 multi-match bound averages 0.016.
- R2 moves both rows toward appearance-only. em_gatea picks alpha = 1.0 (end of the parameter range: appearance-only score on topology-kept pairs) in 6/6 folds in cams11 full and cams16 plain. em_bonus picks lambda = 0.05 (grid bottom) in 6/6 folds in cams16 plain and 5/6 in cams11 plain.

The section should print 1a and 1b beside 1c, list cams11 full as a class change, and not call 1c "direction unchanged in four cells" (draft template lines 7 and 143 do) nor treat the two fronts as independent observations.

## [major] Hand-off columns: numbers and positive-scene counts only; the opposite direction to IDF1 is not explained by the data at hand  -- holds: True
DETAIL: F, predicted front, 1a hand-off F1 difference: +0.1157 / +0.0276 / +0.0807 / +0.0294, 6/0/0 in each cell; R2 cams11 full +0.0035 (4/0/2). Pieces from the grid (v4.py): precision +0.324 / +0.025 / +0.095 / +0.032 (6/0/0 each); recall +0.048 (6/0/0) / +0.007 (4/0/2) / +0.070 (6/0/0) / +0.014 (5/1/0); true pairs per scene +19.2 / +3.3 / +92.2 / +20.8; links +33.8 / -385.0 / +211.2 / -677.3. The spec's declared bias (precision lower for rows that link more) favours em_bonus in the two plain cells. It is not shown to be the whole story: on a01 itself, lowering the threshold from 0.85 to 0.70 in cams11 plain raises links 682 -> 1882 and hand-off F1 0.058 -> 0.084 with precision flat at 0.046 to 0.053, and a01 at 0.85 (682 links, F1 0.058) is below em_bonus (950 links, F1 0.105). Hand-off pairs are defined on predicted tracklets with a mapped identity (share with identity 0.67 cams11, 0.71 cams16).
CONSEQUENCE: The spec allows: listing handoff_diff_tune and the number of positive scenes per cell and rule, with the note of scoring rule 5 (unit = predicted tracklet pairs, denominators differ between fronts, precision biased low and more so for rows with more links). It does not allow: reading the 6/0/0 as the topology still finding hand-offs, setting it against the IDF1 result, or comparing hand-off values across fronts. The section should say in one sentence that hand-off F1 and IDF1 point in opposite directions for 1a in three cells and that this experiment does not explain it.
VERDICT: I could not refute it. Every number in the finding reproduces from reports/m4_pred_grid_m4-pred-v1.csv and reports/m4_pred_contrasts_m4-pred-v1.csv, and the spec text is as quoted. Three points need tightening.

**Verified as stated (predicted front, rule F, 1a = em_bonus − a01, six tune scenes; cell order cams11 full / cams11 plain / cams16 full / cams16 plain):**
- **Hand-off F1 difference:** +0.1157 / +0.0276 / +0.0807 / +0.0294, each 6/0/0 (contrasts csv rows 136, 166, 204, 234, and my recomputation from the grid).
- **R2 cams11 full:** +0.0035 (4/0/2), contrasts csv row 138.
- **Precision:** +0.3243 / +0.0245 / +0.0950 / +0.0319, 6/0/0 each.
- **Recall:** +0.0479 (6/0/0) / +0.0069 (4/0/2) / +0.0704 (6/0/0) / +0.0143 (5/1/0).
- **True pairs per scene (handoff_p × n_pred_pairs):** +19.2 / +3.3 / +92.2 / +20.8.
- **Links (n_tracklets − n_ids):** +33.8 / −385.0 / +211.2 / −677.3.
- **a01 sweep, cams11 plain:** at 0.85, 681.7 links, F1 0.0583, P 0.0460; at 0.70, 1881.5 links, F1 0.0840, P 0.0505; P at 0.80 and 0.75 is 0.0499 and 0.0532. em_bonus at its frozen (0.1, 0.85): 949.8 links, F1 0.1048.
- **Share with identity:** tune mean 0.6664 (cams11) and 0.7113 (cams16), from reports/m4_pred_frontend_m4-pred-v1.csv.
- **IDF1 for 1a under F:** −0.0147 / −0.0061 / +0.0161 / −0.0082, with 0/0/6 in the three negative cells and 6/0/0 in cams16 full. So the signs are opposite in three cells.
- **Spec:** line 98 says hand-off F1 is listed with the number of positive scenes and not read; rule 5 (line 31) says the fronts cannot be compared and precision is biased low, more so for rows that link more.
- **Identity:** reports/m4_pred.py line 72 gives tracklets without identity a unique negative gid, so they create no true pairs.

**Corrections:**
1. **The opposite sign exists only under F.** Under R1 the IDF1 difference in the three cells is −0.0008 (3/0/3), +0.0006 (3/0/3) and −0.0009 (4/0/2), all "分不出"; under R2 it is +0.0050 (4/0/2), +0.0001 (3/0/3) and +0.0002 (4/0/2). Hand-off stays positive: R1 +0.0667 / +0.0208 / +0.0278, 6/0/0 each; R2 +0.0035 (4/0/2) / +0.0139 (5/0/1) / +0.0179 (6/0/0).
2. **"The bias favours em_bonus in the two plain cells" understates it.** The precision denominator is predicted cross-camera pairs, not links. In cams11 full em_bonus makes 33.8 more links but has 131.0 predicted pairs against 327.5 for a01 (−196.5, 0/0/6). In cams16 full the denominators are about equal (944.3 vs 933.0, 3/0/3). In the plain cells links equal predicted pairs.
3. **The a01 point at 0.85 is not a01's frozen value in cams11 plain.** The frozen a01 threshold there is 0.80 (configs/m4.yaml a01_plain): 1334.8 links, F1 0.0772, P 0.0499. The sweep numbers themselves are right.

**Extra support for "not the whole story" (my computation):** with both rows at the same threshold (0.70, 0.80 or 0.85) in all four cells, em_bonus has more true pairs and higher precision in 6/0/0 scenes in all 12 cases, and higher recall in 6/0/0 in 11 of them (5/0/1 in cams11 full at 0.70). This includes cases where it links more, for example cams11 plain at 0.85: links +268.2, P +0.0285, true pairs +38.7.

**Not checked:** why IDF1 and hand-off diverge. That needs the predicted ids, which means rerunning association, and that is forbidden here. Nothing in the outputs decomposes it, which matches the claim.

**Tension in the recommendation:** the finding says the spec forbids setting hand-off against IDF1, then recommends a sentence doing exactly that. It is only defensible as a bare statement of signs. The draft reports/m4_pred_sec16_template.md line 135 already has such a sentence, joined by "所以" to the declared bias.

Scripts: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\h1.py, h2.py and h3.py in the same folder. Nothing in D:\cnt-exp was changed (git status is the same as at the start).
CORRECTED: Predicted front, rule F, 1a (em_bonus − a01), cells in the order cams11 full / cams11 plain / cams16 full / cams16 plain.

- **Hand-off F1 difference:** +0.1157 / +0.0276 / +0.0807 / +0.0294, 6/0/0 in each cell.
- **IDF1 difference:** −0.0147 (0/0/6) / −0.0061 (0/0/6) / +0.0161 (6/0/0) / −0.0082 (0/0/6). The signs are opposite in three cells, under F only.
- **Under R1 and R2:** IDF1 in those three cells is "分不出" (R1 −0.0008 / +0.0006 / −0.0009; R2 +0.0050 / +0.0001 / +0.0002). Hand-off stays positive: R1 +0.0667 / +0.0208 / +0.0278, 6/0/0 each; R2 +0.0035 (4/0/2) / +0.0139 (5/0/1) / +0.0179 (6/0/0).
- **Pieces at F:**
  - precision +0.324 / +0.025 / +0.095 / +0.032, 6/0/0 each
  - recall +0.048 (6/0/0) / +0.007 (4/0/2) / +0.070 (6/0/0) / +0.014 (5/1/0)
  - true pairs per scene +19.2 / +3.3 / +92.2 / +20.8
  - links +33.8 / −385.0 / +211.2 / −677.3
  - predicted cross-camera pairs (the precision denominator) −196.5 (0/0/6) / −385.0 / +11.3 (3/0/3) / −677.3
- **Declared bias (rule 5):** measured by the precision denominator, it can favour em_bonus in three cells (both plain cells and cams11 full, 131.0 vs 327.5 predicted pairs), not two.
- **It is not shown to be the whole story:**
  - On a01 in cams11 plain, going from threshold 0.85 to 0.70 raises links 682 → 1882 and F1 0.058 → 0.084, with precision at 0.046–0.053. The frozen a01 threshold there is 0.80: 1335 links, F1 0.077.
  - With both rows at the same threshold (0.70 / 0.80 / 0.85), em_bonus has more true pairs and higher precision in 6/0/0 scenes in all four cells, also where it links more.
- **Definition:** hand-off pairs are defined only on predicted tracklets with a mapped identity (share 0.67 cams11, 0.71 cams16).

The spec (line 98, rule 5) allows listing handoff_diff_tune and the positive-scene counts with the rule-5 note. It does not allow reading the 6/0/0, comparing across fronts, or attributing the pattern to anything. If the section mentions the sign difference against IDF1 at all, it should be a bare statement of signs: under F in three cells, absent under R1 and R2, source not analysed in this experiment. It should not be joined by "所以" to the declared bias.

## [minor] Contrast 2 in the plain cells largely repeats 1a; the 8 swaps are not 8 separate observations  -- holds: True
DETAIL: Frozen competitor additive rows in plain use a01's threshold 0.80 and small lam: cams16 plain lin_all_bonus lam 0.01, lin_gt_bonus 0.02, cho_bonus 0.05. On the predicted front their tune IDF1 is 0.2146 / 0.2166 / 0.2140 against a01 0.2151, and n_pairs 119737 / 120059 / 120349 against 119494. em_bonus sits at 0.2068 (threshold 0.85). All additive rows and a01 in plain lie within 0.2361 to 0.2464 (cams11) and 0.2028 to 0.2166 (cams16).
CONSEQUENCE: The section should say that in cams16 plain the three contrast-2 swaps and the 1a swap are the same comparison (em_bonus at 0.85 against rows that are a01 at 0.80 to within 0.0015), so 'eight items reversed' should not be read as eight independent pieces of evidence. Under R1 all three contrast-2 items there read 'cannot tell' (+0.0002, -0.0005, -0.0024).
VERDICT: I could not refute it. Every number in the finding reproduces from the output files, and the draft section does not state the dependence. The one overreach is the title's "plain cells": the near-identity is tight only in cams16 plain.

**Numbers checked (all match)**
- **Frozen values:** `configs/m4.yaml` lines 109-113 and the `h` / `min_score` columns of `reports/m4_pred_rows_m4-pred-v1.csv` give cams16 plain lin_all_bonus lam 0.01, lin_gt_bonus 0.02, cho_bonus 0.05, all at threshold 0.80. a01_plain is at 0.80 and em_plain at 0.85.
- **Tune IDF1, pred front, F:** lin_all_bonus 0.214643, lin_gt_bonus 0.216565, cho_bonus 0.214005, a01 0.215081, em_bonus 0.206838.
- **n_pairs:** the reviewer's figures are 6-scene means of the grid column `n_pairs`. My sums from `reports/m4_pred_grid_m4-pred-v1.csv` are 718422 / 720352 / 722091 against 716965 for a01, which gives means 119737 / 120059 / 120349 against 119494.
- **Ranges of a01 and additive rows in plain:** cams11 0.2361 (em_bonus) to 0.2464 (lin_gt_bonus); cams16 0.2028 (chow_bonus) to 0.2166 (lin_gt_bonus).
- **R1, cams16 plain:** 2_cho +0.0002 (4/0/2), 2_lin_all -0.0005 (4/0/2), 2_lin_gt -0.0024 (2/0/4), all three classed "分不出" in `reports/m4_pred_contrasts_m4-pred-v1.csv`.
- **The eight swaps:** the F primary table has exactly 8 items going 大于 to 小于: cams11 full 1a; cams11 plain 1a and 3a; cams16 plain 1a, 2_cho, 2_lin_all, 2_lin_gt and 3a.

**Is it the same comparison in cams16 plain?**
- **Competitor minus a01 (pred, F):** tune means are -0.0011 (cho), -0.0004 (lin_all) and +0.0015 (lin_gt). Per scene the gap is at most 0.0041 (cho, s20).
- **Contrast means:** 1a is -0.0082; the three contrast-2 items are -0.0072 / -0.0078 / -0.0097. All four are 0/0/6.
- **Link counts (`links_tune`):** a01 2724.5, lin_all 2725.3, lin_gt 2730.5, cho 2738.5, against em_bonus 2047.2.
- **Threshold as the driver:** em_bonus at lam 0.1 and threshold 0.80 scores 0.214181, which is -0.0009 against a01. So most of the -0.0082 comes from 0.85 versus 0.80.

So four of the eight swaps are em_bonus at 0.85 against a row at 0.80 that equals a01 to within 0.0015 on the tune mean.

**Draft section:** `reports/m4_pred_sec16_template.md` lines 88, 98 and 142 list and count the swaps without this caveat.

**Qualifications**
- **Not identical per scene:** the rows are not literally a01. The per-scene correlation of the contrast-2 differences with 1a is 0.96, but it rests on s13; without s13 it is -0.01 / -0.54 / +0.64.
- **cams11 plain is looser:** competitor minus a01 is -0.0010 / +0.0030 / +0.0042 on the mean and up to 0.0107 per scene (lin_all, s16). Per-scene correlation with 1a is 0.13 to 0.34. Those three items are not among the eight swaps (GT class was 分不出).
- **Partly pre-existing:** on the GT front the two Lin rows already equal a01 in cams16 plain (-0.0001 and +0.0004), while cho_bonus was +0.0061 above a01. For Lin the redundancy comes from the frozen lam values, not from the new front end.

I could not check link-level identity between the competitor rows and a01: no per-link output is stored and the grid was not rerun. Scripts and outputs are in `C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\` (`a.py`, `b.py`, `c.py`, `d.py`, `b.out`, `c.out`).
CORRECTED: In cams16 plain (pred front, F), the three contrast-2 swaps and the 1a swap are close to one comparison. The frozen competitor rows (lin_all_bonus lam 0.01, lin_gt_bonus 0.02, cho_bonus 0.05, threshold 0.80) have tune IDF1 0.2146 / 0.2166 / 0.2140 against a01 0.2151. That is -0.0004 / +0.0015 / -0.0011 on the mean and at most 0.0041 per scene, with 2725 / 2731 / 2739 links against 2724.5. em_bonus at threshold 0.85 is 0.2068, so 1a is -0.0082 and the contrast-2 items are -0.0078 / -0.0097 / -0.0072, all 0/0/6. With em_bonus at 0.80 it is 0.2142, which is -0.0009 against a01. Four of the eight 大于-to-小于 swaps (cams16 plain 1a, 2_cho, 2_lin_all, 2_lin_gt) should therefore not be counted as four independent pieces of evidence. Under R1 the three contrast-2 items are "分不出" (+0.0002 / -0.0005 / -0.0024). The statement is tight only for cams16 plain. In cams11 plain the competitor rows differ from a01 by -0.0010 / +0.0030 / +0.0042 on the mean and up to 0.0107 per scene, and those contrast-2 items are not among the eight swaps (GT class 分不出). For the two Lin rows the near-identity with a01 already exists on the GT front (-0.0001 / +0.0004).

## [minor] em_purity and n_edges do not show how different the learned topology is  -- holds: True
DETAIL: Grid, tune mean, GT -> predicted: em_purity_p 0.287 -> 0.187 (cams11 full), 0.131 -> 0.062 (cams11 plain), 0.322 -> 0.179 (cams16 full), 0.173 -> 0.091 (cams16 plain); em_purity_r 0.286 -> 0.246, 0.150 -> 0.067, 0.346 -> 0.208, 0.132 -> 0.079. n_edges em 201 -> 247, 208 -> 308, 201 -> 339, 279 -> 420; oracle 163 -> 230, 104 -> 140, 298 -> 412, 124 -> 229; lin_all 106 -> 76 and 52 -> 49. scripts/m4_em.py purity() counts every pseudo-identity pair that involves a tracklet without a mapped identity as wrong (m4_pred.py gives such tracklets unique negative ids); 33% (cams11) and 29% (cams16) of predicted tracklets have none. Edges themselves are not stored and zones are refit per front.
CONSEQUENCE: The section may list these columns but must not write that the pseudo labels or the learned topology are 'about half as pure' or 'worse' on the predicted front: the precision falls by definition when a third of the tracklets carry no identity, and the recall denominator contains more same-camera fragment pairs. It should state that the overlap between the two fronts' topologies was not measured.
VERDICT: Could not refute; every number and code claim reproduces, and a direct decomposition confirms the precision argument. One part of the stated mechanism (recall) is incomplete.

**Numbers (my recomputation from reports/m4_pred_grid_m4-pred-v1.csv, six tune scenes)**
- em_purity_p GT -> pred: 0.287 -> 0.187 (cams11 full), 0.131 -> 0.062 (cams11 plain), 0.322 -> 0.179 (cams16 full), 0.173 -> 0.091 (cams16 plain). All match.
- em_purity_r: 0.286 -> 0.246, 0.150 -> 0.067, 0.346 -> 0.208, 0.132 -> 0.079. All match.
- n_edges em: 201.3 -> 247.0, 207.5 -> 307.7, 200.7 -> 339.2, 278.5 -> 420.3. Oracle: 163.2 -> 229.8, 104.3 -> 139.5, 298.2 -> 412.0, 124.3 -> 229.0. lin_all: 105.7 -> 76.0 and 52.2 -> 48.7. All match after rounding.
- Share of predicted tracklets without identity (reports/m4_pred_frontend_m4-pred-v1.csv, 1 - share_with_identity, tune mean): 0.334 cams11, 0.289 cams16. Matches 33% / 29%.

**Code claims**
- scripts/m4_em.py lines 59-64: purity() counts true pairs by (pseudo id, gid) group over all pseudo-id pairs.
- reports/m4_pred.py line 72 gives tracklets without identity a unique negative gid, so any pseudo pair containing one can never be a true pair.
- Zones are refit per front (m4_pred.py lines 109-110; node keys are 'cam#GMM component').
- Edges are not stored: the grid has only an n_edges column; runs/m4_pred_parts_m4-pred-v1 holds only per-job csv files and runner.json; the run directory holds config.yaml, metrics.json, stdout.log.

**Direct test of "falls by definition"**
I recomputed the EM pseudo ids for the s10 fold only (history s11 s13 s16 s18 s20), calling the same functions as job(). My script asserts equality with the grid's em_purity_p/r (< 1e-12) and n_edges for all 8 front x cell combinations; it passed.
- 46% to 56% of all pseudo-identity pairs on the predicted front contain a tracklet without identity (0.533 / 0.557 / 0.464 / 0.495).
- Precision restricted to tracklets with identity, pred vs GT: 0.401 vs 0.301 (cams11 full), 0.142 vs 0.127 (cams11 plain), 0.338 vs 0.335 (cams16 full), 0.184 vs 0.177 (cams16 plain). The whole precision drop comes from the no-identity tracklets.
- Restricted further to cross-camera pairs: 0.311 vs 0.310, 0.147 vs 0.135, 0.278 vs 0.340, 0.186 vs 0.186. Only cams16 full is lower.

**Where the finding is incomplete (recall)**
- The fact is right: same-camera pairs are 18.8% -> 48.8% (cams11) and 10.6% -> 27.8% (cams16) of the recall denominator.
- But in the full setting these pairs raise recall rather than lower it: same-camera recall on the predicted front is 0.341 / 0.333 against cross-camera 0.159 / 0.165.
- Cross-camera-only recall falls more than the reported column: 0.257 -> 0.159 (cams11 full), 0.164 -> 0.103 (cams11 plain), 0.347 -> 0.165 (cams16 full), 0.142 -> 0.096 (cams16 plain).
- So the recall fall is not a same-camera denominator effect alone. It is still not comparable across fronts, because fragmentation multiplies the number of cross-camera identity pairs.

**n_edges**
Collapsing my recomputed s10-fold edges to camera pairs, the EM topology has 52 -> 40, 46 -> 52, 67 -> 64, 79 -> 82 camera pairs (GT -> pred), not the node-level growth of 189 -> 243 etc. So n_edges mostly reflects the refit zones. Camera-pair Jaccard between fronts on this fold: EM 0.61 / 0.66 / 0.77 / 0.71, oracle 0.96 / 0.97 / 0.87 / 0.86. No such overlap exists in the committed outputs.

**Relevance**
The untracked draft reports/m4_pred_sec16_template.md line 76 does write that EM pseudo-label purity is lower on the predicted front (precision 0.13-0.32 down to 0.06-0.19) with only "this is description" as a caveat, so the finding applies to it.

**Not checked**
- The decomposition and camera-level overlap cover one fold only (s10 as evaluation scene); the other five folds and s01 were not recomputed.
- Whether links to no-identity tracklets are actually wrong is unknown.
- No images opened, nothing written in the repo, no test scene touched. Two untracked files b_out.csv and c_out.csv appeared in D:\cnt-exp at 07:00 / 07:03 during my session; my scripts did not write them (mine write only under the scratchpad skeptic folder).

Scripts and output: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\a.py, C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\b.py, C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\purity_decomp_s10.csv
CORRECTED: The finding holds; all quoted grid numbers reproduce. Precision: on the s10 fold, 46-56% of pseudo-identity pairs on the predicted front contain a tracklet without mapped identity and are counted wrong by construction. Restricted to tracklets with identity, pseudo-label precision is not lower than on the GT front (0.401 vs 0.301, 0.142 vs 0.127, 0.338 vs 0.335, 0.184 vs 0.177 for cams11 full / cams11 plain / cams16 full / cams16 plain), so the section must not write that pseudo labels are less pure or about half as pure (the draft template line 76 currently says "lower"). Recall: the same-camera share of the denominator does rise (18.8% -> 48.8% cams11, 10.6% -> 27.8% cams16), but that does not explain the fall. In the full setting same-camera pairs raise recall, and cross-camera-only recall falls further (0.257 -> 0.159, 0.164 -> 0.103, 0.347 -> 0.165, 0.142 -> 0.096). Recall is therefore not comparable across fronts because fragmentation multiplies identity pairs, not merely because of same-camera pairs. n_edges: node-level counts rise mainly because zones are refit per front; at camera-pair level the EM topology on the s10 fold has 52 -> 40, 46 -> 52, 67 -> 64, 79 -> 82 pairs. Edges are not stored and the committed outputs contain no overlap measure, so the section should say the overlap between the two fronts' topologies was not measured. A one-fold camera-level check (my own, not in the outputs) gives Jaccard 0.61-0.77 for EM and 0.86-0.97 for oracle.

## [minor] Borderline values printed as 0.0100 with opposite below-margin flags; secondary plain contrasts are against rows that barely leave a00  -- holds: True
DETAIL: Contrasts csv: cams11 full 1c F = 0.010036 (below_margin False); cams16 full 1a R1 = 0.009983 (below_margin True, so it is 'same direction, predicted below 0.010'); cams16 plain 2_lin_gt F = -0.009726 (True); cams11 plain 2_lin_gt F = -0.010349 (False). Rows csv, predicted front, plain, F: cho 0.1965 and lin_all 0.1996 against a00 0.1909 (cams11); cho 0.1460, lin_all 0.1449 against a00 0.1369 (cams16); positions 0.012 to 0.019 between a00 and ceil.
CONSEQUENCE: Print these four differences with five decimals or mark them as within 0.0004 of the 0.010 line, so the category of each does not look inconsistent. For the secondary contrasts s_cho / s_lin_all / s_lin_gt (+0.036 to +0.062, 6/0/0) say that the competitor's own scoring gains 0.006 to 0.009 over no association on this front.
VERDICT: Could not refute; every number in the finding reproduces, with two small corrections (the borderline list is incomplete, and the gain range is wrong for lin_gt on cams16).

Checked by reading reports/m4_pred_contrasts_m4-pred-v1.csv, reports/m4_pred_rows_m4-pred-v1.csv and reports/m4_pred_analysis_m4-pred-v1.log, and by an independent recompute from reports/m4_pred_grid_m4-pred-v1.csv (F at the frozen h / min_score; R1 by my own nested leave-one-scene-out threshold pick, ties to the smaller threshold). Scripts: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\border.py and C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_pred\skeptic\recompute.py.

Part 1, borderline values (my recompute equals the csv to 6 decimals in all cases):
- pred cams11 full 1c F = 0.010036, 6/0/0, below_margin False. Log line 280 prints 0.0100.
- pred cams16 full 1a R1 = 0.009983, 5/0/1, below_margin True, transition "同向，预测前端小于 0.010". Log line 366 prints 0.0100.
- pred cams16 plain 2_lin_gt F = -0.009726, 0/0/6, True. Log prints -0.0097.
- pred cams11 plain 2_lin_gt F = -0.010349, 0/0/6, False. Log prints -0.0103.
So two values print identically as 0.0100 with opposite flags, as claimed. The flag logic itself is correct (read() in reports/m4_pred_analysis.py line 52: abs(mean) < MARGIN).

Correction to part 1: "these four" is not the full set within 0.0004 of the line.
- pred cams16 full 2_cho R1 = 0.010283 (6/0/0, False), a fifth predicted-front primary value, 0.00028 above the line.
- GT side, feeding class_gt / transition: cams11 full ref R1 = -0.010030 (1/0/5, False; log lines 341 and 476 print -0.0100) and cams11 plain ref R1 = 0.009777 (True). cams11 plain ref F = 0.009531 is 0.00047 away, just outside.
- The ignore-as-error sensitivity moves 1c cams11 full F from 0.010036 to 0.009885 (diff_tune_strict; log line 531 prints 0.0100 next to 0.0099), so that value crosses the 0.010 line under the spec's own sensitivity. class_strict stays 大于; the csv stores no below-margin flag for strict.

Part 2, secondary plain contrasts (predicted front, plain, F; recomputed from the grid):
- cams11: a00 0.1909; cho 0.1965 (gain +0.0057, pos 0.0118); lin_all 0.1996 (+0.0088, pos 0.0183); lin_gt 0.1994 (+0.0086, pos 0.0178).
- cams16: a00 0.1369; cho 0.1460 (+0.0091, pos 0.0163); lin_all 0.1449 (+0.0081, pos 0.0145); lin_gt 0.1474 (+0.0105, pos 0.0188).
- Positions 0.012 to 0.019 confirmed.
- s_cho / s_lin_all / s_lin_gt under F: 0.0395 / 0.0364 / 0.0367 (cams11) and 0.0609 / 0.0619 / 0.0595 (cams16), all 6/0/0, so +0.036 to +0.062 is confirmed for F. Under R1 they are +0.043 to +0.070, also all 6/0/0.

Correction to part 2: "gains 0.006 to 0.009" is right for cho and lin_all only. The consequence also names s_lin_gt, and lin_gt on cams16 gains +0.0105, so the range for the three named rows is 0.006 to 0.010 (0.0057 to 0.0105 under F; 0.0053 to 0.0103 under R1).

Context that does not refute it: on the GT front the same three rows gain +0.013 to +0.023 over a00 (pos 0.021 to 0.050), so they are weak there too, only 2 to 3 times less so. For comparison, a01 and em_bonus on the predicted front gain +0.045 to +0.078.

Not checked: how the untracked draft reports/m4_pred_sec16.py / m4_pred_sec16_template.md format these numbers; "printed as 0.0100" was verified in the analysis log only. Severity minor is appropriate: no number is wrong, this is presentation.
CORRECTED: Holds, with two corrections.

(1) Borderline values. The four cited values are exact: pred cams11 full 1c F = 0.010036 (below_margin False), pred cams16 full 1a R1 = 0.009983 (True), pred cams16 plain 2_lin_gt F = -0.009726 (True), pred cams11 plain 2_lin_gt F = -0.010349 (False). The first two both print as 0.0100 in the analysis log (lines 280 and 366) with opposite flags. But the set within 0.0004 of the 0.010 line is larger than four:
- pred cams16 full 2_cho R1 = 0.010283 (False);
- GT front cams11 full ref R1 = -0.010030 (False, prints -0.0100);
- GT front cams11 plain ref R1 = 0.009777 (True).
In addition, under the ignore-as-error sensitivity 1c cams11 full F drops from 0.010036 to 0.009885, i.e. below the line. All of these should get five decimals or a "within 0.0004 of 0.010" mark.

(2) Secondary plain contrasts. s_cho / s_lin_all / s_lin_gt are +0.036 to +0.062 under F (+0.043 to +0.070 under R1), 6/0/0 in all 12 cases. They are against rows whose own gain over a00 on the predicted front is 0.006 to 0.010, not 0.006 to 0.009: cho +0.0057 / +0.0091, lin_all +0.0088 / +0.0081, lin_gt +0.0086 / +0.0105 (cams11 / cams16). Positions between a00 and ceil are 0.012 to 0.019. On the GT front the same rows gain 0.013 to 0.023.

## [note] Statements that would over-claim, and statements that are safe
DETAIL: Over-claims given the design (same six scenes on both fronts, post hoc, history and evaluation front changed together, GT-side fitting options in sample, one detector and tracker with default values): (1) 'the additive prior or the learned topology hurts on predicted tracklets' (F only; tied to a one-step threshold offset). (2) 'the relation carries over', citing cams16 full, 1c, hand-off F1 or R2 (R2 1a is 'cannot tell' in all four cells: +0.0050, +0.0001, +0.0061, +0.0002). (3) attributing the change to topology learning or to association difficulty. (4) calling agreement on the two fronts a repeat. (5) comparing sizes of differences across fronts, e.g. 'the gap shrank from 0.026 to ...'. (6) any reading of hand-off F1. (7) using ceil as an upper bound or 'share of achievable'. (8) reading the purity drop as a worse topology. (9) reading s01 point values as a second confirmation (1a F on s01: -0.0079, -0.0141, +0.0197, -0.0038). (10) treating R1 / R2 as unbiased (nested over the same six scenes, edge picks). (11) anything about test scenes, report section 12, or other front ends. Safe: absolute IDF1 per row and rule; a00, ceil and front-end quality numbers; the class of each contrast per rule with its win/loss count; the list of 22 changes and 8 swaps; the observation that all 8 swaps have a +0.05 frozen-threshold offset and that R1 shifts those thresholds one step in six of six folds; that 1a is not 'greater' in cams11 full, cams11 plain and cams16 plain under any of the three rules; link counts and cross-camera shares; the multi-match bound.
CONSEQUENCE: Use the safe list as the content of the section and check the draft against the eleven over-claims. Note that the spec's own limit says the class comparison is biased toward 'weaker' for 1a, 1b, 1c, 2, 3b and not for 3a and ref; 3a nevertheless changes class in three cells under F, which the section should state without attributing it.

## [note] Sentences the section should contain (each tied to a table cell or file)
DETAIL: 1. tune 上（事后），预测前端 a01 在冻结取值处的 IDF1 是 0.3391 / 0.2422 / 0.2746 / 0.2151（cams11 full、cams11 plain、cams16 full、cams16 plain；GT 前端 0.6382 / 0.6204 / 0.4979 / 0.4478），a00 是 0.1909 / 0.1369，多数身份参照行是 0.6761 / 0.6960；四个格子的 a01(F) − a00（0.1483 / 0.0513 / 0.1377 / 0.0782）和 R1 最好一行 − a00（0.1557 / 0.0556 / 0.1765 / 0.0797）都不小于 0.010，四个格子都进汇总（m4_pred_rows，分析日志 188–194 行）。
2. tune 上（事后），预测前端 F 下 36 项主要对比里 22 项类别变了，12 项方向与 GT 前端相同且两边都不小于 0.010，2 项同向但有一边小于 0.010；其中 8 项在“大于”和“小于”之间互换，这与规格里写下的预期相反：1a 在 cams11 full（+0.0257 → −0.0147）、cams11 plain（+0.0026 → −0.0061）、cams16 plain（+0.0213 → −0.0082），3a 在两个 plain 格子（+0.0307 → −0.0053，+0.0222 → −0.0023），三个对手的对比在 cams16 plain（−0.0072 / −0.0078 / −0.0097）；8 项里 7 项在预测前端的均值绝对值小于 0.010（m4_pred_contrasts，rule F）。
3. tune 上（事后），预测前端这 8 项都是加性行的冻结阈值比对照行高 0.05 的对比（em_bonus 0.90 对 a01 0.85；em_bonus、oracle_bonus 0.85 对 0.80），阈值相同的 cams16 full 没有互换；R1 下这些加性行的阈值在六折里都下移一格，1a 在三个格子变成分不出（−0.0008 / +0.0006 / −0.0009），R2 下 1a 在四个格子都是分不出（+0.0050 / +0.0001 / +0.0061 / +0.0002）；F、R1、R2 三者并排，不挑（configs/m4.yaml；m4_pred_rows 的 fold_picks）。
4. tune 上（事后），预测前端 1a 在 cams11 full、cams11 plain、cams16 plain 三种规则下都不是“大于”（GT 前端 F：+0.0257 / +0.0026 / +0.0213）；3a 在 F 和 R1 下只有 cams16 full 是大于（+0.0255 / +0.0226），R2 下四个格子都是大于、两个 plain 格子小于 0.010（+0.0189 / +0.0044 / +0.0226 / +0.0051），plain 的 R2 选点落在 λ 网格下端 0.05（em_bonus 5/6、6/6 折，oracle_bonus 3/6、6/6 折）。
5. tune 上（事后），预测前端 em_bonus 的均值在四个格子、三种规则下都大于 em_gatea（F：+0.0100 / +0.0199 / +0.0494 / +0.0251，6/0/0），同时 1b 在四个格子都是小于（F：−0.0247 / −0.0260 / −0.0332 / −0.0333）；在三个格子里这是加性行比门控行少掉一些，两行都不高于 a01；cams11 full 的 1c 类别变了：从分不出到大于。
6. tune 上（事后），预测前端 full 设定下的差只作描述：多重匹配上界在 12 个（场景，相机集）上是 0.0101–0.0309（均值 0.0162 / 0.0203），与 full 两个格子的 1a（−0.0147、+0.0161）同量级；冻结取值处 a01 的连接里同一相机内的相邻片段对占 78%（cams11）和 65%（cams16），em_bonus 占 91% 和 67%；cams16 full 里 em_bonus 比 a01 每个场景多连 211 对，其中相邻跨相机对多 11 对（m4_pred_frontend 的 multi_match_bound；网格的 n_ids、n_pred_pairs）。
7. tune 上（事后），预测前端交接 F1 的差 em_bonus − a01 在 F 下是 +0.1157 / +0.0276 / +0.0807 / +0.0294，六个场景全为正；按规格只列数：单位是预测轨迹段对，分母和精度的含义都与 GT 前端不同，plain 下 a01 每个场景比 em_bonus 多连 385 / 677 对。它与 IDF1 在三个格子里方向相反，本实验没有给出原因。
8. tune 上（事后），预测前端的这组结果只来自一种检测器和一种跟踪器的默认取值、与 GT 前端相同的 6 个场景；历史和评估的前端一起换，拟合选项没有重选，区域在含跟踪断点的端点上重新拟合，所以分不清三个格子里正差消失是拓扑学差了、关联变难了，还是取值不合适。
CONSEQUENCE: None of the eight sentences uses 验证 / 支持 / 成立 / 稳健 / 复现; each opens with the wording the spec prescribes. Sentences 2, 3, 4 and 6 are the ones the draft is most likely to lack; 3 and 6 qualify the headline as it was summarised to me (three 'less' cells, one 'greater' cell).

## [note] What remains unexplained
DETAIL: (1) Why the additive prior does not raise the best tune mean above a01's best on the predicted front even with the identity-read topology in plain (in-sample best-vs-best oracle_bonus - a01 +0.0058 / +0.0051; GT front +0.0307 / +0.0222) and why the preferred lam falls to the grid's lower edge. Candidates the outputs cannot separate: similarity shift of about 0.03 at the median for true cross-camera pairs; zones refit on endpoints that include tracker breaks; identity-correct links between non-adjacent fragments, which IDF1 rewards and a time-window prior does not favour (v3.py: 4358 same-identity cross-camera candidate pairs against 389 adjacent ones per scene in cams11, 2361 against 417 on the GT front); one-to-one linking with about 3 fragments per (camera, identity). (2) Why cams16 full differs from cams11 full for 1a (+0.0161 vs -0.0147 under F; +0.0100 vs -0.0008 under R1): the cells differ in frozen threshold offset, in fit options (n_iter 2 with signed_share 0.25 vs n_iter 0 with e0_overlap false) and in same-camera link share, all at once. (3) Why hand-off F1, recall and true-pair counts favour em_bonus in every cell while IDF1 does not in three. (4) How much of any full-cell difference is double counting (not computable from saved outputs).
CONSEQUENCE: The section should carry these as open points in plain words and not offer any of the candidate mechanisms as the reason. If a follow-up is wanted it would be a new version declared post hoc (for example storing predicted ids per row so realised double counting and same-camera vs cross-camera IDF1 contributions can be computed); nothing here was rerun or retuned.
