# m4-linsens-v1 独立核查记录（2026-11-19，写第 20 节之前）

Workflow verify-m4-linsens-v1（run wf_1bf540f5-624），两个子任务并行，对象是提交 9472569 的输出；子任务另写代码重算，不导入 `reports/m4_linsens.py` 或 `reports/m4_pred_analysis.py`，不改仓库文件。下面是各子任务交回的结构化结果原文（英文），未改动。

主会话在重跑前对第一次运行写出的两张 csv 记下的 md5（重跑后 `md5sum -c` 通过，与提交的文件相同）：

    03cd0c98370811812e5521cb07bce80f  reports/m4_linsens_grid_m4-linsens-v1.csv
    86a17415cfe0b7b83698c0ce17982fbc  reports/m4_linsens_contrasts_m4-linsens-v1.csv

## recompute-contrasts

verdict: all_match

Summary: I recomputed all 864 rows of reports/m4_linsens_contrasts_m4-linsens-v1.csv with my own code, using only the grid csv, reports/m4_pred_rows_m4-pred-v1.csv (front gt, em_bonus, F and R1) and configs/m4.yaml. Every row matches. The F min_score comes from configs/m4.yaml (lin bonus rows: controls[cs]['lin_<an>_bonus_<setting>'].min_score; own-scoring rows: min_score[cs]['lin_<an>']). R1 holds out each tune scene in turn and re-picks min_score on the other five by best mean IDF1, with ties going to the smaller min_score; s01 uses the pick over all six tune scenes. Numeric columns agree to 1.1e-16 at most, which is float rounding: the diff_tune, diff_s10..s20, diff_s01 and lin_s01 columns are exactly equal, lin_tune differs by at most 1.1e-16 and handoff_diff_tune by at most 2.8e-17. The wzl, class and below_margin columns agree on every row, and handoff_diff_tune is filled only on the 'self' rows, as I expected. The 16 summary lines rebuilt from my contrasts, with eps left out of the variant counts, are character-for-character identical to the 16 'cams...' lines in reports/m4_linsens_run_m4-linsens-v1.log.

Checked:

- Row keys: my code builds exactly the 864 keys (camera_set, setting, row, param, value, rule, contrast) found in the contrasts csv, with no duplicates, no missing keys and no extra ones. That is 12 (camera_set, setting, row) cells x 18 variants (frozen plus 17) x 2 rules x 2 contrasts.
- Grid shape: 216 (cs, setting, row, param, value) groups, each with 140 cells (7 scenes x 20 min_score values). The only scenes present are s10, s11, s13, s16, s18, s20 and s01, so no s14, s17 or s19.
- Lambda (h) in every grid row equals the frozen lam in configs/m4.yaml (controls[cs]['lin_<an>_bonus_<setting>'].lam for bonus rows, 0 for own-scoring rows): 0 mismatches.
- F rule: the value at the frozen min_score from configs/m4.yaml, for each tune scene and s01.
- R1 rule: nested leave-one-tune-scene-out re-pick of min_score by best mean IDF1 on the other five scenes, ties to the smaller min_score (exact float compare); s01 at the pick over all six tune scenes. The handoff F1 at the same picks feeds handoff_diff_tune.
- The 'self' contrast (variant minus frozen, same row and rule): diff_tune, diff_s10, diff_s11, diff_s13, diff_s16, diff_s18, diff_s20 and diff_s01 match exactly (max abs diff 0.0); handoff_diff_tune within 2.8e-17.
- The 2_lin_{all,gt} contrasts (em_bonus of the same camera set, setting and rule, taken from m4_pred_rows front gt, minus the Lin plus-additive row) and the s_lin_{all,gt} contrasts (em_bonus plain minus Lin's own scoring): all diff columns match exactly; handoff_diff_tune is empty on all of these rows, as in the csv.
- lin_tune within 1.1e-16 and lin_s01 exact.
- wzl (positive/zero/negative counts with an exact-zero test), class (mean > 0 and at most one negative scene -> 大于, the mirror -> 小于, otherwise 分不出) and below_margin (|mean| < 0.010, set on every row whatever the class): 0 mismatches over 864 rows.
- Log summary: the 16 lines (cams11/cams16 x full/plain x 2_lin_all/2_lin_gt x F/R1) give the frozen class, mean (+.4f) and wzl, 'same class in N of 16 variants' with frozen and eps excluded, and the changed variants as name=value class (mean). They are byte-identical to the log, including cams11 full 2_lin_all at 13 of 16 (dur_min_s=10.0, pre_dist=0.05, pre_dist=0.1 move to 大于), cams11 plain 2_lin_gt at 12 of 16, and every cams16 cell at 16 of 16 with no changes.

Findings:

- [note] Contrasts csv reproduced exactly from the grid and the m4-pred-v1 rows. Evidence: My script (C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\verify_linsens\contrasts\recompute.py), which imports neither reports/m4_linsens.py nor reports/m4_pred_analysis.py, prints: rows theirs 864 mine 864 extra mine 0; largest abs diff 0.0 on diff_tune, every diff_s* column and lin_s01, 1.1e-16 on lin_tune, 2.8e-17 on handoff; 0 mismatches on wzl, class and below_margin.
- [note] The 16 summary lines in the run log are identical to my recomputation. Evidence: Output: 'summary lines 16 16' and 'summary identical'. My lines, rebuilt with eps excluded from the counts, equal the log's 'cams...' lines character for character.
- [note] below_margin is set on every row whatever the class. Evidence: The spec says the 0.010 note is added only to 大于 or 小于, but the csv column is plain |mean| < 0.010 on all rows (for example the frozen self rows are 分不出 with below_margin True). My recomputation follows that reading and matches on all 864 rows. This affects only how the column should be read in the report, not any value.

Not checked:

- The grid csv itself (whether the IDF1, handoff F1 and edge counts per variant are correct) was taken as input and not re-derived from tracking; checks 1, 1b and 2 in the log were not repeated.
- reports/m4_pred_grid_m4-pred-v1.csv, reports/m4_pred_contrasts_m4-pred-v1.csv, reports/m4_tune_lin_grid.csv and reports/m4_tune_lin_edge.csv were not used, because this task limits the inputs to the grid and the rows csv.
- The run records under runs/20261119_m4_linsens_m4-linsens-v1*/, the failed-run log, the n_edges and n_pairs columns, and the check lines at the top of the log were not inspected.

## audit-grid

verdict: all_match

Summary: I found no mismatch in m4-linsens-v1. I used my own pandas code and did not import m4_linsens.py or m4_pred_analysis.py. The grid has 14 jobs (scenes s01, s10, s11, s13, s16, s18, s20 x cams11/cams16) with 2160 rows each. Every (camera set, adjacency) has exactly the spec's variant list minus the frozen value: 18 variants including 'frozen', none missing or extra. There are 20 min_score values and no duplicate keys. My own code reproduces checks 1, 1b and 2 exactly (max diff 0). I also recomputed all 864 contrast rows (F and R1, per scene, wzl, class, margin flag, lin_tune) with 0 mismatches, and the 16 summary lines in the log match. n_edges moves in the expected direction for every variant. The failed first run wrote both csvs before the summary print crashed, and the rerun reused all 14 parts under an unchanged runner. Re-serialising the parts gives a file byte-identical to the committed grid csv. Git order and the frozen src/scripts/configs hold. There are two notes on bookkeeping and conventions; neither changes any number.

Checked:

- (1) Structure: 30240 rows; 14 (scene, camera_set) jobs, 2160 rows each; scenes are only s01 s10 s11 s13 s16 s18 s20 (no s14/s17/s19); 20 min_score values 0.00..0.95, each of the 1512 (scene, cs, adj, param, value, setting, row) cells has all 20 and there are 0 duplicate keys; 6 (adjacency, setting, row) combos of 5040 rows each (lin_X_bonus full, lin_X_bonus plain, lin_X plain own scoring)
- (1) Variant lists: built from the spec table minus the configs/m4.yaml frozen value (lin_fixed + lin[cs][adj]). cams11 all (dur 5, disp 0, pre 0.2, bw 5), cams11 gt (bw 10), cams16 all (dur 0, disp 0.1, pre 0.1, bw 20), cams16 gt (pre 0.2, bw 10) each give 18 variants (frozen + 17); every scene's set in the grid equals this set exactly: 0 missing, 0 extra
- (1) h column: constant per (cs, setting, row) and equal to the configs/m4.yaml controls lam (cams11 full .05/.1, plain .05/.05; cams16 full .05/.1, plain .01/.02; own-scoring rows 0); n_edges takes one value per (scene, cs, adj, variant)
- (2) Check 1: outer merge of frozen rows with m4_pred_grid_m4-pred-v1.csv (front gt, lin* rows) on (scene, cs, setting, row, min_score): 1680 both, 0 left_only, 0 right_only; max abs diff 0.0 for idf1, handoff_f1, n_pairs, n_edges, h
- (2) Check 1b: union of m4_tune_lin_grid.csv and m4_tune_lin_edge.csv (0 duplicate keys, so no conflicts); own-scoring rows of frozen + P5 variants on tune scenes: 22 (cs, adj, variant) groups lie inside the original grid, 30 outside; 1452 matched items (same count as the log), max diff 0 for idf1 and handoff_f1; extra: n_edges equals the tune grid's n_zone_links exactly on all matched items
- (2) Check 2: all 1120 eps=-0.5 additive (bonus) rows equal frozen exactly in idf1, handoff_f1, n_pairs and n_edges
- (3) eps own-scoring rows: 507 of 560 idf1 values differ from frozen (cams11 all 133, cams11 gt 132, cams16 all 121, cams16 gt 121), n_pairs differ in 270; mean tune-grid idf1 delta -0.0025/-0.0013/-0.0008/-0.0007. So eps reaches the own-scoring row only, as the spec says
- (3) n_edges vs frozen over 7 scenes x 4 (cs, adj) (frozen range 33..107): n_min=5 0 up / 21 down (-30..0); n_min=2 21 up / 0 down; rho=0.023 and rho=0 no change in all 28 cells. This is consistent with src/cnt/lin.py, which applies rho only in KdeEdge.score (line 40), not when edges are built. kde_bw_s, var_unit_s, eps: always 0 change; dur_min_s=0 >= frozen, 10 always fewer (-40..-7); disp_min monotone (0.0 adds 2..11; 0.1/0.2 remove); pre_dist monotone (0.05 removes 33..107, 0.3 adds up to 189, cams16-all 0.2 adds 152..169; all-adjacency max is 240 ordered pairs for cams16, so this is feasible)
- Extra: recomputed every one of the 864 contrast rows: F at the frozen min_score from m4.yaml; R1 by nested leave-one-out over the 5 other tune scenes, with first-max tie-break and s01 picked on all 6; em_bonus from m4_pred_rows (front gt); 'self' = variant - frozen; class rule; wzl. 0 mismatches for F and R1. The 16 log summary lines (2_lin, eps excluded, same-class counts and changed variants) reproduce exactly
- (4) Failed run: its .err shows a UnicodeEncodeError (cp1252) at line 269, the summary print with Chinese class labels. In main(), checks -> grid.to_csv -> con.to_csv -> run.metrics.update -> print('rows ...') all come before that loop. The run1 log reaches 'rows 30240 contrasts 864', and the _failed1 metrics.json holds grid_rows=30240/contrast_rows=864, so both csvs were written before the crash
- (4) Second run: the log shows 'part exists, reused' for all 14 jobs and 'rc 0'; the .err is empty. runner.json = {runner_sha256 534693a6..., m4_pred_sha256 52d579ed...}, equal to sha256 of the committed reports/m4_linsens.py (986f45b and HEAD) and reports/m4_pred.py, so the reuse assert passed legitimately. Part files have mtimes 02:17..02:36, all before the first run ended (02:36:36). Both run config.yaml files are identical (sha 526cf081..., matching both ledger rows)
- (4) Byte-identity claim: concatenating the 14 part files in the runner's args order and serialising them with lineterminator '\n' gives a string equal to the committed grid csv. The analysis has no randomness (pure pandas groupby/merge on the same input), so the commit's claim fits the code. The committed csvs equal the working tree
- (5) Git: 986f45b (spec + runner only, 02:14:48) is an ancestor of 9472569 (outputs only, 02:38:25); the runner and spec did not change between them; git diff 4a3f458 is empty for src scripts configs at 986f45b, at 9472569 and in the working tree; configs/m4.yaml version m4-v5

Findings:

- [note] below_margin is set whatever the class, including for 分不出. Evidence: In the contrasts csv, below_margin == (|diff_tune| < 0.010) for all 864 rows, including 315 rows of class 分不出 (e.g. the frozen 'self' rows). m4_pred_analysis.read() returns bool(abs(mean) < MARGIN) without checking the class, so this follows the earlier versions (check 3 against m4_pred_contrasts passes). The spec words the note as applying only after 大于/小于, so the section 20 report must attach the note only to 大于/小于, not copy the flag as is. A first pass of my code that tied the flag to the class gave 158 F / 157 R1 'mismatches' from this alone; with the flag defined as above there are 0.
- [note] Bookkeeping of the failed run: ledger output_path and file mtimes. Evidence: manifests/run_manifest.csv has two rows with the same run_id 20261119_m4_linsens_m4-linsens-v1 (status failed 02:15:18-02:36:36, finished 02:37:40-02:37:52). Both give output_path runs\20261119_m4_linsens_m4-linsens-v1; the failed run's records now live in ..._failed1 (renamed by hand, as the commit message says). Separately, the committed csvs, logs, both config.yaml files and the _failed1 metrics.json carry whole-second mtimes of 02:38:24-02:38:26, after the second run finished (02:37:52) and around the commit (02:38:25). There are no git hooks, and the contents equal HEAD, so this is cosmetic, but something touched these files after the run.

Not checked:

- The first run's own csvs cannot be compared byte for byte: the second run overwrote them and they were never committed. The byte-identity claim is supported by the code being deterministic and by a re-serialisation of the parts matching the committed grid, not by a direct diff
- I did not regenerate any part from raw data: no rerun of cnt.lin.infer or of the evaluator. The grid values themselves are taken as given and checked only against m4-pred-v1 and the original Lin tune grid
- Check 3 (frozen contrasts vs m4_pred_contrasts) was not recomputed against that file. I recomputed the frozen 2_lin/s_lin contrasts from em_bonus rows and grid values instead, and they match the committed contrasts
- The spec's wording vs the register (M4_parameter_register.csv L rows) and the selftest / probe paths were not reviewed
- The untracked reports/m4_linsens_sec20.py and m4_linsens_sec20_template.md (report work in progress) were not examined
