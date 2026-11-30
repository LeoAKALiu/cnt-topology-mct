
# LENS numbers-a
SUMMARY: Scope: sec16.md lines 1-186 (intro / 结果概要, 16.1, 16.2, 16.3), plus consistency against 16.4-16.8. Scripts are in C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\ (a2.py-a5.py); nothing in D:\cnt-exp was written, no image opened, no test scene touched.

No wrong number found. 13 findings, all imprecision or wording (7 imprecise, 6 wording).

TABLES (every cell, not five per table): 768 of 768 cells agree with my own recomputation from reports/m4_pred_grid_m4-pred-v1.csv + configs/m4.yaml (own frozen-value mapping, own nested leave-one-out for R1 / R2, own links = n_tracklets - n_ids, position, edges, purity): front-end table L51-64 168 cells, room table L83-86 24, four row tables L98-164 520, topology table L177-184 56. Rows printed per cell = rows in the csv (11 / 11 / 15 / 15).

HAND-WRITTEN NUMBERS THAT AGREE:
- Intro: 0.34-0.55 (0.3427 cams11 plain oracle 未调门控 to 0.5515 cams16 full A01); 36 / 12 / 2 (1+1) / 22 / 8; 15 contrasts with threshold +0.05 (three cells x 1a, three rivals, 3a), all 8 swaps inside them, none in cams16 full; R1: 6 分不出 + 2 小于 (3a plain); 7 of 8 below 0.010; 1a never 大于 in the three cells under F / R1 / R2 while GT is 大于 in all; 1c 大于 6/0/0 in 4 cells x 3 rules. My own recomputation of all 192 primary readings equals the contrasts csv (max diff 1e-16, 0 class differences).
- 16.1: 393058f 00:36:29, c8d439b 01:18:15, 07dd3b2 05:32:33, f793f17 06:26:19; 112 detection parts, 7362 / s16 7132 frames, .err files 0 bytes; tracking 04:30-04:37; mapping 05:27:04-05:30:32; grid 05:32:45-06:24:40, processes 6, rc 0, ledger row finished / 07dd3b28 / M4-posttest; 28 jobs x 1242 = 34776, 0 reused parts, no traceback; 14340 / 540 / 52 in the analysis log; git diff 4a3f458 -- src scripts configs empty; 155 files in the hash list; first start 05:31:32; s20 features ended 05:29:48 (about 3 min after 05:27); front-end script diff 393058f..c8d439b touches only the docstring and feat; Ultralytics 8.4.207; all-ignore tracklets at most 31 (s13); log tail 7 lines.
- Verification record: 240 rows, 272 contrasts, max diff 1.0e-16; s13 + s18 = 599644 + 812453 = 1412097 boxes, 3084 + 4023 = 7107 tracklets, 0 mismatches; 155 of 155 hashes; 23 = 4 lenses + 19 refutation-checked findings (8 major + 11 minor), inferred from the record's structure.
- 16.2: 1.9-3.4 (1.885 to 3.384); 12 cells at or above 0.010 (min 0.010104); s01 0.014 / 0.017 is cams11 / cams16; strict factor 0.970-1.000, 0 class changes in 36, only cams11 full 1c flips below 0.010 (+0.01004 to +0.00988); 核查另算 a01 0 in 12 plain cells and at most 0.0003 in full, a00 0, Cho / Cho 宽 0 at frozen values: all as in the record.
- 16.3: 0.49-0.56 (0.485 / 0.559); 0.06-0.18 (0.0556 to 0.1765); best R1 row oracle 加性 in full, Lin(gt) 加性 in plain, 0.0042 / 0.0015 above A01; 2-2.9 (1.96 to 2.85) and 0.8-2.5 (0.81 to 2.47); same-camera share 78% / 65% (A01 cams11 / cams16), 91% / 67% (本文), GT 59% / 37% = A01 cams11 / cams16 and 67% / 31% = 本文 cams11 / cams16 (30.5% as ratio of means, 30.46% as mean of per-scene ratios); +34 links (33.8), 197 fewer cross pairs (131.0 vs 327.5), +211 (211.2), +11 (11.3); 37-46% / 41-47% / 13-16% and the s10-fold purity statement as in the record; about one third without identity (33% cams11, 29% cams16).

Cross-section: intro counts match the 16.4 tally table and L239 / L289-293; s01 1a values in L456 match the 16.3 s01 column; positions 0.01-0.04 in L453 match the 16.3 tables.

Not checked: the 核查另算 numbers were compared with reports/m4_pred_verify_20261117.md only, not recomputed; the thread limit of 4 and the launch commands are not on file. One item outside this scope looked off and was not pursued: L475 gives 12% to 17% while the heading at line 209 of the record says 12.7-15.6%.

## 1. L13 [imprecise] holds=True
QUOTE: 本文 − 调参门控（1c）在四格、三种规则下都是“大于”。在其中三格，这是加性行比门控行少掉一些，两行都不高于外观基线。
PROBLEM: The second sentence holds under F only, but it follows a statement about all three rules. Own recomputation from the grid, predicted front, 本文 − A01 in cams11 full / cams11 plain / cams16 plain: F −0.0147 / −0.0061 / −0.0082; R1 −0.0008 / +0.0006 / −0.0009; R2 +0.0050 / +0.0001 / +0.0002 (all 分不出 under R1 and R2, means of either sign). 调参门控 − A01 is −0.025 to −0.036 in these cells under every rule. The same wording recurs in 16.7 item 4 (L465); 16.4 L315 is correctly scoped.
FIX(reviewer): 本文 − 调参门控（1c）在四格、三种规则下都是“大于”。在 1a 于 F 下为负的三格里，F 下这是加性行比门控行少掉一些，两行都不高于外观基线；R1、R2 下门控行仍低于外观基线，加性行与外观基线分不出（均值 −0.001 到 +0.005）。
VERDICT: Could not refute; the finding holds as "imprecise". No arithmetic error: the second sentence of L13 is true under F only, yet it follows a statement about all three rules.

Checked myself from reports/m4_pred_contrasts_m4-pred-v1.csv (predicted front, primary rows) and re-derived from reports/m4_pred_rows_m4-pred-v1.csv (idf1_tune and per-scene columns; a01 has no R2 row, so the R2 contrasts use the R1 a01 row, and the differences reproduce the contrasts csv to 1e-6). Scripts: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l13.py and C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l13b.py.

Cells in order cams11 full / cams11 plain / cams16 plain:
- 1a (em_bonus − a01), F: −0.014706 / −0.006102 / −0.008242, all 0/0/6, 小于.
- 1a, R1: −0.000825 (3/0/3) / +0.000628 (3/0/3) / −0.000900 (4/0/2), all 分不出.
- 1a, R2: +0.005006 (4/0/2) / +0.000067 (3/0/3) / +0.000208 (4/0/2), all 分不出.
- 1b (em_gatea − a01), F: −0.024742 / −0.025952 / −0.033320; R1: −0.027962 / −0.025952 / −0.036291; R2: −0.026775 / −0.027491 / −0.032894; all nine 0/0/6, 小于. Range −0.025 to −0.036, as the reviewer says.
- 1c is 大于, 6/0/0, in all 12 (cell, rule), so the first sentence of L13 is correct.

Under R1 and R2 the additive row does not lose against the baseline: four of the six means are positive and all six are 分不出. So "加性行比门控行少掉一些" does not describe R1 / R2, and "两行都不高于外观基线" is false on means there. It survives only if read as "neither row is classed 大于", which is not what "少掉一些" says.

Refutation attempts that failed:
- Reading "不高于" as a class statement rescues the second clause only, not "少掉一些".
- The verification record supports the reviewer. reports/m4_pred_verify_20261117.md L758-759, L781 and L963 make this statement directly after the F numbers ("F predicted front: ... the additive row loses less than the gate"). The draft's summary line dropped that scoping.
- The draft is otherwise consistent with the reviewer: L315 scopes it correctly ("在 1a 为负的三格里", inside the F subsection), and L395 gives the same R1 / R2 values (−0.001 / +0.001 / −0.001; +0.005 / 0.000 / 0.000).

L465 (16.7 item 4) carries the same unscoped wording, "在三格里两行都不高于外观基线", and sits beside L463, which says "重选后本文与外观基线分不出".

The reviewer's range in the proposed fix is correct: min −0.000900, max +0.005006, i.e. −0.001 to +0.005.

Not checked: I did not recompute the nested leave-one-out selection from the 34776-row grid. I relied on the rows / contrasts csv, which the verification record says match the grid to 1e-16. dev s01 was not part of this claim.
FIX(final): L13, replace with:
- 本文 − 调参门控（1c）在四格、三种规则下都是“大于”。在 cams11 full、cams11 plain、cams16 plain 三格，F 下这是加性行比门控行少掉一些，两行都低于外观基线；R1、R2 下门控行仍低于外观基线（−0.025 到 −0.036），加性行与外观基线分不出（均值 −0.001 到 +0.005）。三种规则下这三格的加性行都不是“大于”外观基线。

L465, replace the quoted phrasing with:
写法是“换成这种预测前端后，tune 上加性行仍高于调参门控行；在三格里门控行低于外观基线，加性行在冻结取值下也低于外观基线，重选后与外观基线分不出”，不能写成重复验证，也不能写成加性先验在预测前端上有收益。

L315 needs no change (already scoped to F). Both edits go into reports/m4_pred_sec16_template.md, since sec16.md is generated from it.

## 2. L168 [imprecise] holds=True
QUOTE: **full 设定下，预测前端的连接多数是同一相机内的连接。**
PROBLEM: Not true for every full row. From the rows csv (F, tune mean, links − cross pairs over links): cams11 full 64% (Cho 宽 + 加性) to 92% (EM 调参门控); cams16 full 47% to 74%, where oracle 拓扑 + 未调门控 has 2835.0 links of which 1500.2 are cross-camera pairs, i.e. 47.1% same-camera. The verification record (line 672, 679) states the same exception.
FIX(reviewer): **full 设定下，预测前端的连接多数是同一相机内的连接**（各行的同相机份额：cams11 是 64% 到 92%，cams16 是 47% 到 74%；只有 cams16 的 oracle 拓扑 + 未调门控一行不到一半，47%）。
VERDICT: Could not refute; the finding holds as "imprecise".

What I computed (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l168b.py):
- Source: reports/m4_pred_rows_m4-pred-v1.csv, front=pred, setting=full, rule=F, same-camera share = 1 − cross_pairs_tune / links_tune, 11 rows per camera set.
- Cross-check: recomputed from reports/m4_pred_grid_m4-pred-v1.csv at the frozen (h, min_score), links = n_tracklets − n_ids, cross = n_pred_pairs, mean over the 6 tune scenes. All 22 rows match the rows csv within 1e-6.

Results, sec16.md line 168 ("**full 设定下，预测前端的连接多数是同一相机内的连接。**"):
- cams11 full: 64.5% (chow_bonus = Cho 宽 + 加性, 1591.7 links / 565.8 cross) to 91.8% (em_gatea = EM 拓扑 + 调参门控, 1540.0 / 127.0). No row below half.
- cams16 full: 47.1% (oracle_gate = oracle 拓扑 + 未调门控, 2835.0 / 1500.2) to 74.3% (em_gatea 2514.3 / 645.8; em_gate also 74.3%). One row below half.
- So 21 of 22 predicted full rows are majority same-camera; the exception is exactly the one the reviewer names. The draft's own table (line 120: "1143 / 2835 | 977 / 1500") shows it.
- The a01 / em_bonus shares in line 168 (78% / 65%, 91% / 67%) reproduce: 78.0, 65.3, 91.4, 67.5.
- reports/m4_pred_verify_20261117.md line 672 ("cams16 oracle_gate is 47.1%") and line 679 (64% to 92%, 47% (oracle_gate) to 74%) say the same.

Why it is not refuted: the bold sentence is unqualified and is followed only by the a01 and em_bonus shares, so it reads as true for every full row. "多数" can be read as "most rows", which is true (21 of 22), but the text does not say that and the verification record's corrected wording carries the range and the exception.

The proposed fix's numbers are all correct. One addition needed: "只有 ... 一行不到一半" is true only at F on the tune mean, so the scope should be stated. Outside that scope (my computation, same sources):
- R1 picks, cams16 full: two rows below half (oracle_gate 45.9%, chow_bonus also below 50%).
- Per scene at F: oracle_gate cams16 is below half in 5 of 6 tune scenes (0.427 to 0.500); chow_bonus cams16 in 1 of 6 (min 0.485).
- s01 at F: chow_bonus cams16 49.6%, oracle_gate cams16 50.6%.

Not checked: the links / cross-pairs definitions in the runner code (taken from the verify record, line 661); the "核查另算" numbers in line 169; nothing was rerun, no file in D:\cnt-exp touched.
FIX(final): Replace the first sentence of line 168 (keep the rest of the line from "连接数减去相邻跨相机对..." unchanged) with:

**full 设定下，预测前端的连接多数是同一相机内的连接**（F，tune 均值；各行的同相机份额：cams11 是 64% 到 92%，cams16 是 47% 到 74%；22 行里只有 cams16 的 oracle 拓扑 + 未调门控一行不到一半，2835 个连接里 1500 对是相邻跨相机对，同相机占 47%）。

## 3. L167 [imprecise] holds=True
QUOTE: 连接数：外观基线和带加性打分的各行在预测前端上连的对数是 GT 前端的 2 到 2.9 倍；对手自己的打分例外（0.8 到 2.5 倍）。
PROBLEM: The two ranges are right (1.96 to 2.85; 0.81 to 2.47), but the six gate rows per cell are covered by neither, and “例外” reads as if every other row were inside 2 to 2.9. Gate rows, pred / GT links at F: 1.73 (cams11 plain oracle 调参门控) to 3.28 (cams16 plain oracle 未调门控).
FIX(reviewer): 连接数：外观基线和带加性打分的各行在预测前端上连的对数是 GT 前端的 2 到 2.9 倍；门控各行是 1.7 到 3.3 倍，对手自己的打分是 0.8 到 2.5 倍。
VERDICT: Could not refute. Recomputed pred / GT of links_tune at rule F from reports/m4_pred_rows_m4-pred-v1.csv (script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l167.py).

Line 167 of sec16.md: "连接数：外观基线和带加性打分的各行在预测前端上连的对数是 GT 前端的 2 到 2.9 倍；对手自己的打分例外（0.8 到 2.5 倍）。"

- a01 + additive rows (28 rows, 4 cells x 7): 1.964 (cams11 plain oracle_bonus, 492.3 / 966.8) to 2.851 (cams11 full em_bonus, 534.5 / 1524.0). "2 到 2.9" is right.
- Rivals' own scoring (8 rows, plain cells only): 0.808 (cams11 plain lin_gt, 212.7 / 171.8) to 2.466 (cams11 plain chow, 202.5 / 499.3). "0.8 到 2.5" is right.
- Gate rows (em_gate, em_gatea, oracle_gate, oracle_gatea; 16 rows) are covered by neither clause: 1.727 (cams11 plain oracle_gatea = "oracle 拓扑 + 调参门控", 412.0 / 711.7; table line 135 shows 412 / 712) to 3.284 (cams16 plain oracle_gate = "oracle 拓扑 + 未调门控", 640.5 / 2103.2; table line 156 shows 640 / 2103). 5 of the 16 fall outside 2 to 2.9 (1.727, 1.735, 2.868 rounds inside, 3.109, 3.284 -- strictly outside after rounding to one decimal: 1.7, 1.7, 3.1, 3.3).

So the sentence is literally true for the rows it names, but the gate rows, which sit in the tables directly above and include the largest ratio in the whole table (3.28), are left unstated, and "例外" invites the reading that everything else is within 2 to 2.9. Severity "imprecise" is appropriate.

One correction to the reviewer's wording, which does not affect the fix: there are four gate rows per cell (16 in total), not six.
FIX(final): 连接数：外观基线和带加性打分的各行在预测前端上连的对数是 GT 前端的 2 到 2.9 倍；门控各行是 1.7 到 3.3 倍，对手自己的打分是 0.8 到 2.5 倍。

## 4. L72 [imprecise] holds=True
QUOTE: 多数身份参照行是 0.003 到 0.007
PROBLEM: This is the range over the 12 tune cells only (verification record lines 621-623 and 638: 0.0026 to 0.0073; s01 is 0.0063 / 0.0083). The sentence does not say tune, while the parent bullet L70 quotes s01 separately for the bound.
FIX(reviewer): 多数身份参照行在 tune 的 12 个格子上是 0.003 到 0.007（s01 是 0.006 / 0.008）
VERDICT: Not refuted: the finding holds, at "imprecise" severity.

What I checked:
- sec16.md L72 reads "实际重复计分的量只有两行能算（核查另算）：多数身份参照行是 0.003 到 0.007；…". It does not say tune.
- Verification record D:\cnt-exp\reports\m4_pred_verify_20261117.md: L621 gives tune 0.00258 (s16 cams11) to 0.00729 (s20 cams16); L623 says "On s01 the amount is 0.0063 / 0.0083, so '0.003 to 0.007' is a tune-only range"; L638 repeats both.
- D:\cnt-exp\b_out.csv (untracked output of the verification script b.py), column `realised`: the 12 tune rows run from 0.002585 (s16 cams11) to 0.007285 (s20 cams16); s01 is 0.006306 (cams11) and 0.008296 (cams16). Its `ceil` column matches the 多数身份参照 column of the draft table at L51-64 to three decimals in all 14 rows (e.g. s01 0.693 / 0.641), so the rows are the same cells.
- So s01 cams16 (0.0083, rounds to 0.008) falls outside the stated range, and it is the largest of the 14 values.

Refutation attempt: the surrounding bullets do use tune ranges (L66 labels its range as tune; L70 says "12 个（场景，相机集）"; L72 itself later says "plain 的 12 个格子"), so a careful reader could infer tune. That does not rescue the sentence. The section covers s01 as well (table rows L63-64), the parent bullet L70 quotes s01 separately for the bound, and here the s01 value is outside the range.

The proposed fix is numerically right. Its s01 order (0.006 / 0.008 = cams11 / cams16) matches the order L70 uses (0.014 / 0.017 = cams11 0.0138 / cams16 0.0171).

Not checked: I did not recompute the amounts from map.csv; the numbers rest on the verification record and b_out.csv, which is where the draft says 核查另算 numbers come from.

Related, outside this finding: L69 "预测前端是 0.650 至 0.724" has the same pattern. It is the tune range, unlabelled, and s01 cams11 is 0.641 (table L64; b_out.csv ceil 0.6407).
FIX(final): L72, replace "多数身份参照行是 0.003 到 0.007；" with "多数身份参照行在 tune 的 12 个格子上是 0.003 到 0.007（s01 是 0.006 / 0.008）；" and leave the rest of the line unchanged.

Full corrected line 72:
  - 实际重复计分的量只有两行能算（核查另算）：多数身份参照行在 tune 的 12 个格子上是 0.003 到 0.007（s01 是 0.006 / 0.008）；外观基线在冻结阈值处，plain 的 12 个格子全是 0，full 至多 0.0003。a00 是 0。拓扑各行的实际量从存下来的输出里算不出来，只知道上界。

## 5. L69 [imprecise] holds=True
QUOTE: 每个轨迹段直接取映射身份（多数身份参照）时预测前端是 0.650 至 0.724
PROBLEM: The range is over the tune scenes only (placeholder {g|all|ceil_pred} excludes s01), but only L66 says so. The table directly above shows s01 cams11 = 0.641 (L64), outside the stated range. ceil_pred is the only ranged column in L67-L70 where s01 falls outside.
FIX(reviewer): 每个轨迹段直接取映射身份（多数身份参照）时预测前端是 0.650 至 0.724（tune；s01 是 0.641 / 0.693）
VERDICT: Could not refute; the finding holds as "imprecise".

Checked myself (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l69.py, source D:\cnt-exp\reports\m4_pred_frontend_m4-pred-v1.csv, column ceil_pred):
- 12 tune rows (s10 s11 s13 s16 s18 s20 x 2 camera sets): min 0.65030 (s20 cams11), max 0.72430 (s13 cams16). So "0.650 至 0.724" is right for tune.
- s01: cams11 0.64067, cams16 0.69327. cams11 (0.641, shown in the table at sec16.md L64) is below the stated range.
- The range is tune-only by construction: D:\cnt-exp\reports\m4_pred_sec16.py L173 filters fe.scene != 's01' for every {g|...} placeholder; template L54 uses {g|all|ceil_pred}.
- sec16.md L69 gives no scope. Only L66 says "6 个 tune 场景 × 2 个相机集的范围", and that parenthesis sits on the box bullet. L70 handles s01 explicitly ("s01 是 0.014 / 0.017"); L69 does not.
- Reviewer's side claim also checks out: in L67-L70, s01 is inside the tune range for a00_gt (0.353 / 0.521 in 0.312-0.651), a00_pred (0.133 / 0.184 in 0.113-0.205), share_with_identity, mean_purity, both per-(camera, identity) segment counts, the tracklet ratio (2.36 / 2.65 in 1.9-3.4) and multi_match_bound. ceil_pred is the only one outside.
- One more s01 value is outside a tune range: box precision cams11 0.692 vs 0.716-0.824 at L66. That line states its tune scope, so it is not an error.

The proposed fix's numbers are correct (0.641 / 0.693, in the cams11 / cams16 order L70 already uses).

Not checked: the other hand-written numbers on L69-L72 (e.g. 0.003 到 0.007 from the verify record), and whether the s01 rows in the csv match the run logs.
FIX(final): sec16.md L69, replace the sentence with:
每个轨迹段直接取映射身份（多数身份参照）时预测前端是 0.650 至 0.724（6 个 tune 场景；s01 是 0.641 / 0.693，cams11 低于这个范围）；这一行不是严格的上界。

Same change in the template (D:\cnt-exp\reports\m4_pred_sec16_template.md L54), using the s01 placeholder form already used on L55:
每个轨迹段直接取映射身份（多数身份参照）时预测前端是 {g|all|ceil_pred}（6 个 tune 场景；s01 是 {f|s01_cams11|ceil_pred} / {f|s01_cams16|ceil_pred}，cams11 低于这个范围）；这一行不是严格的上界。

## 6. L19 [imprecise] holds=True
QUOTE: 检测 00:36 – 04:29
PROBLEM: Last detection file data/derived/s16/pred_m4-pred-v1/det_c16.csv has mtime 04:28:54 and reports/m4_pred_detect_A_m4-pred-v1.log 04:28:56. Every other time in 16.1 is truncated to the minute (commits 00:36:29 and 01:18:15, grid 05:32:45 and 06:24:40, first start 05:31:32), so this one is a minute late.
FIX(reviewer): 检测 00:36 – 04:28
VERDICT: Could not refute; the finding holds as an "imprecise" item.

What I checked myself (file mtimes via ls --time-style=full-iso, git log %ci, log tails; no script needed):
- sec16.md line 19 (same text in reports/m4_pred_sec16_template.md line 19): "检测 00:36 – 04:29".
- Last detection output: data/derived/s16/pred_m4-pred-v1/det_c16.csv mtime 04:28:54. It is the latest of all 112 det_cXX.csv in the 7 scenes (s01 ends 03:49:10, s10 01:35:56, s11 02:37:00, s13 03:47:00, s18 01:36:36, s20 02:38:42).
- reports/m4_pred_detect_A_m4-pred-v1.log mtime 04:28:56; its last line is "s16 c16 frames 7132 boxes 142961 seconds 155". Process B's log ends 03:49:12. Nothing in the sources records 04:29 for detection; the next event is the front-end .err created 04:30:37 (tracking start). reports/m4_pred_verify_20261117.md lines 469 and 483 also say detection "ran to 04:28:56".
- Mtimes here have 2 s granularity, so 04:28:56 cannot reach 04:29:00.
- Convention of the other times in 16.1: commits 393058f 00:36:29 -> "00:36", c8d439b 01:18:15 -> "01:18"; tracking start 04:30:37 -> "04:30"; map 05:27:04 – 05:30:32 -> "05:27 – 05:30"; first grid start 05:31:32 (failed1 log 05:31:42) -> "05:31"; grid 05:32:45 – 06:24:40 (run log lines 1 and 32) -> "05:32 – 06:24". Five of these would read differently if rounded to nearest (04:31, 05:31, 05:32, 05:33, 06:25), so the section truncates to the minute, and 04:28:56 truncates to 04:28.

One correction to the reviewer's wording: "every other time is truncated" is not fully true. On the same line 19, "特征 04:37 – 05:30" has the same one-minute overshoot: s20 feature files have mtime 05:29:48 and the front-end log (which ends after "feat rc 0") 05:29:50, per my ls and verify record lines 448-449, so truncation gives 05:29. This does not weaken the finding about 04:29; it is a second instance of it.

Not checked: process exit time of detector A beyond its last log write (no source records it); file birth times (only mtimes read).
FIX(final): Line 19 of sec16.md (edit in reports/m4_pred_sec16_template.md line 19): replace "检测 00:36 – 04:29" with "检测 00:36 – 04:28".

Optional, same line, same convention: replace "特征 04:37 – 05:30" with "特征 04:37 – 05:29" (s20 feature files mtime 05:29:48, front-end log 05:29:50).

## 7. L19 [imprecise] holds=True
QUOTE: 特征 04:37 – 05:30
PROBLEM: Last feature file data/features/s20/osnet_ain_x1_0_msmt17_pred_m4-pred-v1.npy has mtime 05:29:48 and reports/m4_pred_frontend_m4-pred-v1.log 05:29:50. With the truncation used for the other times this is 05:29. It also sits better with L32, where the s20 mapping (map.csv 05:30:32) runs after its feature extraction ended.
FIX(reviewer): 特征 04:37 – 05:29
VERDICT: Could not refute the factual core; the reviewer's "truncation used for the other times" premise is only mostly true. Severity stays "imprecise" (05:30 is a valid nearest-minute rounding, not a wrong number).

What I checked myself (stat on the files, no scripts needed; file clock matches git commit times, e.g. c8d439b 01:18:15):
- sec16.md L19: "跟踪 04:30 – 04:37（4 个场景并行），特征 04:37 – 05:30".
- data/features/s20/osnet_ain_x1_0_msmt17_pred_m4-pred-v1.npy: birth 05:29:46.23, mtime 05:29:48; its _ids.txt: mtime 05:29:48. It is the last of the 7 feature files (s01 04:43:26, s10 04:52:38, s11 05:01:22, s13 05:09:02, s16 05:12:32, s18 05:21:36).
- reports/m4_pred_frontend_m4-pred-v1.log: mtime 05:29:50 (contains "feat rc 0" plus the 7 summary lines). So the feature step ended 05:29:48 to 05:29:50; truncated to the minute that is 05:29, rounded it is 05:30.
- s20 map.csv / box_map.csv mtime 05:30:32, map log mtime 05:30:32, map log birth 05:27:04.97. So L20 "05:27 – 05:30" truncates 05:30:32, and with L19 saying 05:30 as well, the feature end (05:29:48) and the s20 mapping (05:30:32) land in the same minute although L32 says the s20 mapping came after its feature extraction; 05:29 makes that order visible. reports/m4_pred_verify_20261117.md (lines 441-442, 448-449) also records "finished 05:29:48".

Convention in the draft's other clock times (computed from file times / logs):
- truncated: detection start 00:36:43 -> 00:36; track start 04:30:36.9 -> 04:30; map end 05:30:32 -> 05:30; grid start 05:32:45 -> 05:32; grid end 06:24:40 -> 06:24; first failed start 05:31:32 -> 05:31.
- NOT truncated (one exception, same line 19): detection end, detect_A log mtime 04:28:56 and last det file s16/det_c16.csv 04:28:54, written as 04:29.
So truncation is the dominant convention (both other end times next to it, 05:30 and 06:24, are truncated), and 05:30 for 05:29:48 is one of two rounded-up end times. The reviewer's claim holds as an inconsistency/imprecision, with the caveat that "检测 00:36 – 04:29" on the same line is rounded the same way (truncated it would be 04:28); if 05:29 is adopted for consistency, that one should be changed too or the mix stays.

L32 "约 3 分钟后结束" is unaffected: 05:27:05 to 05:29:48 is 2 min 43 s.

The fix must be made in the source D:\cnt-exp\reports\m4_pred_sec16_template.md line 19 (same text there), since sec16.md is generated from it.

Not checked: the 04:37 start of the feature step has no own timestamp; I took it from the last tracklets.csv (s18, 04:37:10). I did not run the generator or modify any file.
FIX(final): L19 (and reports/m4_pred_sec16_template.md line 19): replace "特征 04:37 – 05:30" with "特征 04:37 – 05:29". Optional, for the same consistency on the same line: replace "检测 00:36 – 04:29" with "检测 00:36 – 04:28" (detect_A log ends 04:28:56, last det file 04:28:54).

## 8. L3 [imprecise] holds=True
QUOTE: YOLO11l COCO 权重 + ByteTrack，全部默认取值，不调
PROBLEM: The tracker values are the package defaults, but the detector is not all defaults: runs/20261117_m4_pred_m4-pred-v1/config.yaml has imgsz 1280, classes [0], half true, and the spec (line 18) says the input size and the class were changed. The same phrase is in 16.8 L470.
FIX(reviewer): YOLO11l COCO 权重 + ByteTrack；跟踪器全部默认取值，检测器只改了输入边长（1280）、只留 person 类、用半精度，都不调
VERDICT: Could not refute; the finding holds (severity "imprecise" is right, no number is affected).

What I checked myself:
- sec16.md L3: "YOLO11l COCO 权重 + ByteTrack，全部默认取值，不调". L470: "一个检测器、一个跟踪器、默认取值，没有调，没有第二种前端。"
- D:\cnt-exp\runs\20261117_m4_pred_m4-pred-v1\config.yaml L9-16: detector = classes [0], conf 0.1, half true, imgsz 1280, iou 0.7, max_det 300. Same dict in D:\cnt-exp\reports\m4_pred_frontend.py L39.
- Installed package (ultralytics 8.4.207, the version in the run record) cfg/default.yaml: imgsz 640, classes empty (all classes), half empty (off), iou 0.7, max_det 300, conf empty; engine/model.py track() sets conf 0.1 when none is given. So three detector values differ from the defaults (imgsz 1280 vs 640, classes [0] vs all, half on vs off) and three equal them (conf 0.1 = track-mode default, iou 0.7, max_det 300).
- Tracker: config.yaml L64-71 equals the package's cfg/trackers/bytetrack.yaml on all 7 keys, so "默认取值" is correct for the tracker.
- Spec D:\cnt-exp\reports\m4_pred_spec_20261117.md L17 lists 1280 / person only / half precision, and L18 itself says "只改了输入边长和类别". So the draft's "全部默认取值" is stronger than the spec it summarises.
- No cure elsewhere in the draft: a grep of sec16.md for 1280 / imgsz / person / 输入边长 finds nothing; half precision appears only at L35 (as a deprecated-alias note). A reader of section 16 alone cannot learn the input size or the class filter.

Mitigation that does not rescue it: L470 copies the spec's own limitation sentence (spec L113: "一个检测器、一个跟踪器、默认取值，没有调，也没有第二种前端"), so the draft is faithful to the spec's loose wording there; the wording is still wrong against config.yaml and spec L17-18.

Two small adjustments to the reviewer's text:
- The reviewer cites spec "line 18" for the detector settings; the settings are on L17, and L18 holds the "只改了输入边长和类别" sentence. Spec L18 omits half precision, so the reviewer's fix (which includes 半精度) is more complete than the spec.
- Side observation, outside this finding and not in the draft: in ultralytics 8.4.207 cfg/default.yaml has "tracker: tracktrack.yaml", so ByteTrack is not the package's default tracker; spec L18's "该软件包 track 模式的默认做法" is loose on that point. The corrected text below therefore says the ByteTrack values are those of the package's bytetrack.yaml and avoids calling ByteTrack "the default tracker".

Not checked: whether the detector logs record imgsz per batch (I relied on config.yaml, the front-end script constant and the spec); the .err log does confirm half was passed (deprecation warning per batch). Nothing was written inside D:\cnt-exp; no script file was needed (two read-only one-liners).
FIX(final): sec16.md L3 (edit in reports/m4_pred_sec16_template.md), replace
"（YOLO11l COCO 权重 + ByteTrack，全部默认取值，不调）"
with
"（YOLO11l COCO 权重 + ByteTrack；跟踪器的取值是包里 `bytetrack.yaml` 的原值，检测器只改了三处：输入边长 1280（默认 640）、只留 person 类、半精度，其余是 track 模式的默认值；都没有调）"

sec16.md L470 (16.8), replace
"一个检测器、一个跟踪器、默认取值，没有调，没有第二种前端。"
with
"一个检测器、一个跟踪器，没有调，没有第二种前端：跟踪器是包里 `bytetrack.yaml` 的原值，检测器除输入边长 1280、只留 person 类、半精度三处外是默认值。"
(the rest of L470, "检测器没有在 MTMMC 上训练或微调。换前端 = 新版本，标事后。", stays unchanged)

## 9. L90 [wording] holds=True
QUOTE: 最好一行在 full 两格是读真值的 oracle 拓扑加性行；在 plain 两格是 Lin(gt) 加同样的加性打分，它与外观基线的差不到 0.005。
PROBLEM: Numbers agree (best R1 row − A01: 0.0042 cams11 plain, 0.0015 cams16 plain). But the sentence sets “读真值的” oracle row against Lin(gt) as if the latter read no identities; spec scoring rule 6 lists the Lin gt camera adjacency among the rows that read ground truth. So the best R1 row reads identities in all four cells.
FIX(reviewer): 最好一行在 full 两格是读真值的 oracle 拓扑加性行；在 plain 两格是 Lin(gt) 加同样的加性打分（它的相机邻接也读映射身份），它与外观基线的差不到 0.005。
VERDICT: Could not refute; the finding holds as a wording issue (numbers are right).

Numbers (own script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l90.py, from reports/m4_pred_rows_m4-pred-v1.csv, front=pred, rule=R1, idf1_tune):
- Best R1 row per cell: cams11 full oracle_bonus 0.34653; cams16 full oracle_bonus 0.31338; cams11 plain lin_gt_bonus 0.24641; cams16 plain lin_gt_bonus 0.21656. Matches line 90 and the table at lines 83-86.
- Best R1 row minus a00: +0.1557 / +0.1765 / +0.0556 / +0.0797, so "0.06 到 0.18" is right. ceil minus a00: 0.4853 (cams11), 0.5591 (cams16), so "0.49 到 0.56" is right.
- lin_gt_bonus (R1) minus A01 in plain: +0.00425 (cams11), +0.00148 (cams16); identical against A01 at F and at R1. "不到 0.005" is right.

Wording: line 90 attaches "读真值的" only to the oracle row and then names Lin(gt) after a semicolon, which reads as a contrast. Lin(gt) also reads identities:
- Spec reports/m4_pred_spec_20261117.md line 32 (scoring rule 6) lists "Lin gt 的相机邻接（同上）" among the truth-reading rows, where 同上 means history-scene identities taken from the rule-3 mapping. It names only 本文方法、Cho、Lin all、外观基线 as reading no identity.
- Code: reports/m4_pred.py line 172 calls adjacency(cams, hist, m3). scripts/m4_tune_lin.py line 45 sets 'gt': oracle_edges(hist, cams, m3), and scripts/m4_tune_cho.py line 37 fits those edges from the history tracklets' identities. On the predicted front end that identity is the mapped gid (m4_pred.py lines 71-72).
- Nothing else in sec16.md says Lin(gt) reads identities: line 41 mentions only the oracle topology, and "读真值" appears only at lines 20, 90 and 480. So the reader is not corrected elsewhere, and the best R1 row reads mapped identities in all four cells.

Mitigating points, which keep this at wording severity: the row name contains "gt", and line 41 says row names follow sections 11 and 12. I did not open sections 11 and 12 to see how they define Lin(gt).
FIX(final): Line 90, replace the second sentence so the full line reads:

余量用掉得很少：多数身份参照比不做关联高 0.49 到 0.56，R1 下最好一行只高出 0.06 到 0.18。最好一行在 full 两格是读真值的 oracle 拓扑加性行；在 plain 两格是 Lin(gt) 加同样的加性打分（它的相机邻接也由历史场景的映射身份定出，同样读真值），它与外观基线的差不到 0.005。

The reviewer's shorter parenthetical "（它的相机邻接也读映射身份）" is also accurate. The edit belongs in reports/m4_pred_sec16_template.md, since sec16.md is generated from it.

## 10. L168 [wording] holds=True
QUOTE: 冻结取值处，同相机连接在外观基线里占 78%（cams11）和 65%（cams16），在本文里占 91% 和 67%；GT 前端是 59% / 37% 和 67% / 31%。
PROBLEM: All eight percentages agree with the rows csv (pred A01 78.0 / 65.3, 本文 91.4 / 67.5; GT A01 59.1 / 36.6, 本文 66.7 / 30.5). The GT part is unlabelled: 59% / 37% is A01 cams11 / cams16 and 67% / 31% is 本文 cams11 / cams16. The order matches the first clause, but 67% appears twice with different meanings and the separator changes from 和 to /.
FIX(reviewer): 冻结取值处，同相机连接在外观基线里占 78%（cams11）和 65%（cams16），在本文里占 91%（cams11）和 67%（cams16）；GT 前端上，外观基线是 59%（cams11）和 37%（cams16），本文是 67%（cams11）和 31%（cams16）。
VERDICT: Could not refute; the finding holds as a wording issue, with no numeric error.

Own computation (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l168.py) from reports/m4_pred_rows_m4-pred-v1.csv, setting=full, rule=F, same-camera share = (links_tune - cross_pairs_tune) / links_tune:
- pred cams11 a01: 1490.17 / 327.50 -> 78.02%
- pred cams16 a01: 2691.83 / 933.00 -> 65.34%
- pred cams11 em_bonus: 1524.00 / 131.00 -> 91.40%
- pred cams16 em_bonus: 2903.00 / 944.33 -> 67.47%
- gt cams11 a01: 548.83 / 224.33 -> 59.13%
- gt cams16 a01: 1149.67 / 728.50 -> 36.63%
- gt cams11 em_bonus: 534.50 / 177.83 -> 66.73%
- gt cams16 em_bonus: 1215.17 / 844.33 -> 30.52%

All eight percentages on line 168 of sec16.md round correctly. reports/m4_pred_verify_20261117.md lines 646 and 651 give the same predicted-front shares (78.0 / 91.4 / 65.3 / 67.5).

The ambiguity is real. In the first clause "和" separates cams11 from cams16. In the GT clause "59% / 37% 和 67% / 31%" the "和" separates the two methods and "/" separates the camera sets. A reader who carries the first convention over reads cams11 = 59% / 37% and cams16 = 67% / 31% (baseline / 本文), which is wrong: the true cams11 pair is 59% / 67% and the cams16 pair is 37% / 31%. Nothing in the sentence says which reading applies. The repeated 67% (pred 本文 cams16 and GT 本文 cams11) adds to the confusion but is not itself an error.

The proposed fix matches the csv value for value. The same sentence is hand-written on line 92 of reports/m4_pred_sec16_template.md, so the correction belongs there; sec16.md is generated from it.

Not checked: the other sentences of line 168 (the claim that 核查 recomputed links minus cross pairs) beyond seeing the matching statement at line 661 of the verify record.
FIX(final): 冻结取值处，同相机连接在外观基线里占 78%（cams11）和 65%（cams16），在本文里占 91%（cams11）和 67%（cams16）；GT 前端上，外观基线是 59%（cams11）和 37%（cams16），本文是 67%（cams11）和 31%（cams16）。

## 11. L11 [wording] holds=True
QUOTE: 所以 F 下的“小于”主要是在 GT 前端上调出的阈值搬到这种前端后错了一格
PROBLEM: Read on its own, “F 下的小于” covers all 21 小于 readings on the predicted front under F. Only 14 of them are in the 15 threshold-offset contrasts; the other 7 are the four 1b (gate threshold below A01, 小于 under all three rules) and three 3b (equal thresholds). The claim is meant for the 8 swaps.
FIX(reviewer): 所以这 8 项在 F 下的“小于”主要是在 GT 前端上调出的阈值搬到这种前端后错了一格
VERDICT: Could not refute; the reviewer's counts are exact and the unqualified wording is wrong for 7 of the 21 readings.

Checked myself from reports/m4_pred_contrasts_m4-pred-v1.csv (front=pred, primary=True, rule=F; script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l11.py) and configs/m4.yaml lines 72-115:

- sec16.md line 11, "所以 F 下的“小于”主要是在 GT 前端上调出的阈值搬到这种前端后错了一格". Predicted front under F: 12 大于 / 21 小于 / 3 分不出 (36 primary contrasts). Line 239 of the draft itself states 21 小于, so "F 下的小于" read literally is 21, not 8.
- The 15 threshold-offset contrasts (1a, 2_cho, 2_lin_all, 2_lin_gt, 3a in cams11 full, cams11 plain, cams16 plain): 14 小于, 1 分不出 (matches line 290). All 8 大于-to-小于 swaps are inside these 15.
- The other 7 小于 are outside: 1b in all four cells (em_gatea − a01: −0.025 / −0.033 / −0.026 / −0.033, all 0/0/6) and 3b in cams11 full, cams16 full, cams16 plain (−0.019 / −0.009 / −0.006).
- 1b: frozen gate threshold is 0.75 in every cell vs A01 0.85 (full) / 0.80 (plain), i.e. lower, not one step higher; class is 小于 under F, R1 and R2 in all four cells, so reselecting does not remove it.
- 3b: em_bonus and oracle_bonus frozen thresholds are equal in all four cells (0.9/0.9, 0.85/0.85, 0.85/0.85, 0.85/0.85), so no offset can explain those.
- For the 8 swaps the claim is supported as "主要": under R1, 6 become 分不出 (three 1a cells, three cams16 plain rival contrasts) and 2 stay 小于 (3a plain, −0.002 each); 7 of 8 have |mean| < 0.010 (only cams11 full 1a, −0.0147, does not).

Refutation attempts that failed: (a) context: the bullet's subject is the 8, but the sentence drops the qualifier exactly where it draws the general conclusion "不能读成拓扑或加性先验在预测前端上有害", which invites the all-21 reading; (b) "主要" on the broad reading: only 11 of 21 (10 分不出 + 1 大于 among the 14 offset ones) lose the 小于 under R1, and the four 1b readings are a topology (gate) row below the appearance baseline under every rule, which the threshold-offset explanation does not cover. Severity "wording" is right; no number changes.

The line is hand-written in reports/m4_pred_sec16_template.md line 11 (only the leading count is the {N_SWITCH} placeholder), so the edit goes in the template.

Not checked / out of scope: sec16.md line 463 (template line 186) has the same unqualified "F 下的“小于”与冻结阈值错一格绑在一起，阈值取齐或重选后是“分不出”，差在 ±0.005 以内", which by the same numbers is true only of the three 1a cells; I did not review that line further. The "加性行也取 A01 阈值" column of the 16.4 table was not recomputed.
FIX(final): In reports/m4_pred_sec16_template.md line 11 (sec16.md line 11), replace the last sentence of the bullet:

所以 F 下的“小于”主要是在 GT 前端上调出的阈值搬到这种前端后错了一格，不能读成拓扑或加性先验在预测前端上有害。

with:

所以这 8 项在 F 下的“小于”主要是在 GT 前端上调出的阈值搬到这种前端后错了一格，不能读成拓扑或加性先验在预测前端上有害。

## 12. L73 [wording] holds=True
QUOTE: 只可能让为正的格子（cams16 full 的 1a、3a）变小
PROBLEM: cams11 full 3a also has a positive mean under F (+0.005, 3 / 0 / 3, 分不出; L199). The two cells named are the ones that read 大于, not all the positive ones.
FIX(reviewer): 只可能让读成“大于”的格子（cams16 full 的 1a、3a）变小
VERDICT: Could not refute; the finding holds as a wording issue, and the reviewer's proposed fix needs one more qualifier.

Checked in reports/m4_pred_contrasts_m4-pred-v1.csv (front=pred, setting=full, contrasts 1a / 1b / 3a vs a01), script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l73.py.

Under F, three of the six items have a positive tune mean, not two:
- cams16 full 1a: +0.016126, 6/0/0, 大于
- cams16 full 3a: +0.025524, 6/0/0, 大于
- cams11 full 3a: +0.004760, 3/0/3, 分不出, below 0.010 (matches sec16.md L199: +0.005 (3 / 0 / 3) 分不出)
The other three are negative: cams11 1a -0.014706, cams11 1b -0.024742, cams16 1b -0.033230 (all 0/0/6).

So sec16.md L73 "为正的格子（cams16 full 的 1a、3a）" lists the two items that read 大于 under F as if they were all the positive ones; cams11 full 3a is also positive. The sentence is set against "为负的格子", so "为正" reads as the sign of the difference, and by sign the parenthesis is incomplete.

The reviewer's replacement "读成“大于”的格子（cams16 full 的 1a、3a）" is only correct under F, and L73 names no rule. Under R2, cams11 full 3a is also 大于 (+0.018947, 5/0/1); under R2, cams16 full 1a is 分不出 (+0.006126, 4/0/2). The fix therefore needs "F 下".

The text is hand-written in reports/m4_pred_sec16_template.md line 58 (same wording), so the correction belongs there. Not checked: whether the duplicate-scoring argument itself (bias only toward topology rows) is right; only the cell enumeration was verified.
FIX(final): sec16.md L73 (source: reports/m4_pred_sec16_template.md L58). Replace
"它解释不了为负的格子，只可能让为正的格子（cams16 full 的 1a、3a）变小，至多变小上界那么多。"
with
"它解释不了为负的格子，只可能让 F 下读成“大于”的格子（cams16 full 的 1a、3a）变小，至多变小上界那么多。"

Fuller alternative, if the third positive item should be named (adds one hand-written number, +0.005 = 0.004760 rounded):
"它解释不了为负的格子，只可能让为正的差变小，至多变小上界那么多；F 下读成“大于”的是 cams16 full 的 1a、3a，cams11 full 的 3a 均值也为正（+0.005，3 / 0 / 3），但分不出。"

## 13. L170 [wording] holds=True
QUOTE: cams11 full 里，本文比外观基线每个场景多 34 个连接，相邻跨相机对却少 197 对（131 对 328）。cams16 full 里，本文多 211 个连接，其中相邻跨相机对净多 11 对。
PROBLEM: Values agree (33.8, −196.5 with 131.0 vs 327.5, 211.2, 11.3), but they are tune means, not counts in each scene. Per scene from the grid: cams11 links +16 to +61, cross pairs −145 to −240; cams16 links +182 to +236, cross pairs −10 to +44 (negative in 3 of 6 scenes).
FIX(reviewer): cams11 full 里，本文比外观基线平均每个场景多 34 个连接，相邻跨相机对却少 197 对（131 对 328）。cams16 full 里，本文平均多 211 个连接，其中相邻跨相机对净多 11 对（6 个场景里 3 个为负）。
VERDICT: Could not refute; the finding holds as a wording issue. The four numbers on line 170 of sec16.md are tune means over the 6 scenes, not counts that hold in each scene.

Own recomputation from reports/m4_pred_grid_m4-pred-v1.csv (front=pred, setting=full, at the frozen h / min_score taken from reports/m4_pred_rows_m4-pred-v1.csv; links = n_tracklets - n_ids, cross pairs = n_pred_pairs, as in m4_pred_analysis.py line 93). My recomputed means reproduce links_tune / cross_pairs_tune in the rows csv exactly.

cams11 full, em_bonus (0.2 / 0.9) minus a01 (0 / 0.85), scenes s10 s11 s13 s16 s18 s20:
- links: +26, +61, +21, +42, +16, +37; mean +33.83 (draft "34").
- cross pairs: -231, -183, -167, -145, -240, -213; mean -196.5 (draft "197"); means 131.0 vs 327.5 (draft "131 对 328").
- Direction is the same in all 6 scenes, but no scene has +34 or -197.

cams16 full, em_bonus (0.1 / 0.85) minus a01 (0 / 0.85):
- links: +236, +214, +215, +202, +182, +218; mean +211.17 (draft "211").
- cross pairs: -8, +44, +10, +40, -8, -10; mean +11.33 (draft "净多 11 对"); negative in 3 of 6 scenes (s10, s18, s20).

The reviewer's ranges and the 3-of-6 count all check out. "每个场景多 34 个连接" reads as a statement about each scene, and this bullet carries no "tune 均值" label, unlike line 92 (the tables), line 166 and line 173. The substantive gap is cams16: "净多 11 对" is a mean of mixed signs. The bullet's conclusion (line 171: full cells cannot be read as cross-camera association) is not affected.

The sentence is hand-written in reports/m4_pred_sec16_template.md line 94; only "131" and "328" are placeholders, so the fix goes there. reports/m4_pred_verify_20261117.md line 964 has the same "每个场景多连 211 对" wording; it is a record and I did not touch it.

Not checked: the 78% / 65% / 91% / 67% shares on line 168 and anything else outside line 170. No file in D:\cnt-exp was changed; the script is C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l170.py.
FIX(final): Replace line 170 of sec16.md (template reports/m4_pred_sec16_template.md line 94; keep the two placeholders for 131 and 328) with:

  - cams11 full 里，按 tune 均值，本文比外观基线平均每个场景多 34 个连接（6 个场景都为正，+16 到 +61），相邻跨相机对却少 197 对（131 对 328；6 个场景都为负，−145 到 −240）。cams16 full 里，本文平均多 211 个连接（+182 到 +236），其中相邻跨相机对平均净多 11 对（−10 到 +44，6 个场景里 3 个为负）。

Minimal variant (the reviewer's proposal, also correct against the grid):

  - cams11 full 里，本文比外观基线平均每个场景多 34 个连接，相邻跨相机对却少 197 对（131 对 328）。cams16 full 里，本文平均多 211 个连接，其中相邻跨相机对净多 11 对（6 个场景里 3 个为负）。

# LENS numbers-b
SUMMARY: Scope: sections 16.4, 16.5, 16.6 of C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\sec16.md (lines 188-456). Method: my own scripts (C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\nb_core.py, nb1.py, nb2.py) recompute everything from reports/m4_pred_grid_m4-pred-v1.csv plus configs/m4.yaml only: frozen values, nested leave-one-out picks for R1 and R2 (ties to smaller h, then smaller threshold), per-scene differences, classes, the 0.010 note, hand-off differences, s01 values at the six-scene pick. Nothing in D:\cnt-exp was modified; no images, no test scenes, nothing rerun.

Result 1 (csv): all 272 rows of reports/m4_pred_contrasts_m4-pred-v1.csv (both fronts, F/R1/R2, primary and secondary) equal my recomputation: mean, per-scene diffs, +/0/- counts, class, below-0.010 flag, s01 diff, hand-off diff and counts, GT-side columns (tolerance 1e-12). No pick of the predicted front in these sections depends on a tie (only tie on the predicted front: lin_gt own scoring, cams16 plain, fold s18).

Result 2 (tables): every cell of the seven tables in these sections was compared with my recomputation, not just eight per table: F table (lines 192-227), tally table (233-237), threshold table (256-287), equal-threshold table (299-306), R1 table (329-364), R2 table (370-393), R2 pick table (407-422), secondary table (432-451). 1047 cells, 0 mismatches. The eight-item list at lines 243-250 was compared by eye with the F and R1 tables: agrees.

Result 3 (hand-written prose): about 75 statements checked; all agree except the 9 findings below (2 wrong numbers, 4 imprecise, 3 wording). Confirmed in particular: GT F 20 / 5 / 11; predicted F 12 / 21 / 3 with 11 of the 21 below 0.010; 22 changes = 8 / 10 / 1 / 1 / 2; 15 contrasts with frozen-threshold offset +0.05 (three cells x 1a, three competitors, 3a) = 14 less / 1 cannot tell / 0 greater, and all 8 swaps are among them; 9 equal-threshold contrasts = 5 / 3 / 1; R1 moves the em_bonus threshold one step down in 6 of 6 folds in all four cells, a01 moves in both full cells (0.85 to 0.8) and not in plain; cams16 plain competitor lambdas 0.05 / 0.01 / 0.02 in the order Cho, Lin(all), Lin(gt), thresholds equal to a01; equal-threshold 1a values +0.00239 / +0.00063 / -0.00090 and costs 0.01710 / 0.00673 / 0.00734 (0.017 / 0.007 / 0.007); 7 of 8 swaps below 0.010 (cams11 full 1a = -0.01471); 1c cams11 full mean 0.010036 with per-scene 0.0043, 0.0076, 0.0288, 0.0017, 0.0072, 0.0106 (5 of 6 at most 0.011); all per-contrast sentences of 16.4; 19 of 36 items differ between rules by base class (21 if the below-0.010 note counts), only 1b and 1c constant; 1b twelve readings 0/0/6 and 1c twelve readings 6/0/0; claim 2 under R1 in the other three cells 7 / 1 / 1 with max |mean| 0.00393; cams16 full 1a R1 = 0.0099829 (0.0000171 below 0.010), 2_cho R1 = 0.0102830; 3a and 3b and reference sentences; R2 picks: plain lambda 0.05 in 5 and 6 folds (ours) and 3 and 6 folds (oracle), threshold 0.8 in all 24 folds; full lambda 0.1 in 4 folds per cell (ours) and 6 folds per cell (oracle); alpha 1.0 in 5 of 8 standard picks; alpha = 1 semantics (src/cnt/assoc.py line 91); 16.6: 32 secondary readings (F and R1) all greater, minimum mean 0.0211 predicted and 0.0215 GT; Cho wide minus a00 = 0.0138 / 0.0216; positions 0.012 to 0.039; 2w classes; hand-off 1a F +0.116 / +0.081 / +0.028 / +0.029 all 6/0/0; s01 sign count 0 of 36 (no exact zeros; cams16 plain 3a s01 = -0.000076); 3a R2 s01 in plain = -0.002275 and -0.000318, both negative.

Not checked: the grid csv itself was taken as the source (no comparison with upstream run files); sections 16.1-16.3, 16.7, 16.8; the judgement "same order of magnitude as the multi-match bound" was only compared with the tune-mean bounds 0.016 (cams11) and 0.020 (cams16).

## 14. L292 [wrong] holds=True
QUOTE: 它们的 tune 均值与外观基线只差 −0.001 / 0.000 / +0.002
PROBLEM: Third value is rounded wrongly. From the grid (and rows csv idf1_tune), predicted front, cams16 plain, F, competitor additive row minus a01: Cho -0.001076, Lin(all) -0.000438, Lin(gt) +0.001484. At three decimals Lin(gt) is +0.001, not +0.002 (the verify record gives +0.0015 at four decimals; rounding that again gives the 0.002).
FIX(reviewer): −0.001 / 0.000 / +0.001
VERDICT: Could not refute; the finding holds. sec16.md line 292 (hand-written, from reports/m4_pred_sec16_template.md line 124, no placeholder) says the three cams16 plain competitor additive rows differ from the appearance baseline on the tune mean by "−0.001 / 0.000 / +0.002". The third value is wrong at three decimals.

My own computation (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l292.py), predicted front, cams16, plain, rule F, row minus a01:
- reports/m4_pred_rows_m4-pred-v1.csv, idf1_tune: cho_bonus (frozen lam 0.05, threshold 0.8) −0.0010756; lin_all_bonus (0.01, 0.8) −0.0004376; lin_gt_bonus (0.02, 0.8) +0.0014837. The mean of the six per-scene differences gives the same values.
- reports/m4_pred_grid_m4-pred-v1.csv, recomputed independently as the six-scene mean at the frozen values (a01 at h 0 / 0.8): −0.0010756, −0.0004376, +0.0014837.
- reports/m4_pred_contrasts_m4-pred-v1.csv cross-check: 1a (−0.008242) minus 2_lin_gt (−0.009726) = +0.001484.

At three decimals these are −0.001 / 0.000 / +0.001. +0.0014837 is not near a rounding tie, so +0.002 is not defensible. The first two values and the lam triple 0.05 / 0.01 / 0.02 on the same line are correct. reports/m4_pred_verify_20261117.md line 854 gives −0.0011 / −0.0004 / +0.0015 at four decimals, consistent with the csv; the draft's +0.002 matches either re-rounding that 0.0015 or subtracting the already-rounded contrasts (−0.008 − (−0.010)).

The conclusion of the sentence (the 8 items are not 8 independent pieces of evidence) is unaffected. No other use of this triple exists in the template ("只差" appears only at template lines 124 and 157, the latter unrelated).

Not checked: nothing else on line 292 beyond the lam triple and these three differences (the "4 of 8 items" count was not re-derived here). No files in D:\cnt-exp were touched.
FIX(final): In sec16.md line 292 (source: reports/m4_pred_sec16_template.md line 124) replace
"它们的 tune 均值与外观基线只差 −0.001 / 0.000 / +0.002"
with
"它们的 tune 均值与外观基线只差 −0.001 / 0.000 / +0.001"

Optional four-decimal form that matches the verify record exactly: "只差 −0.0011 / −0.0004 / +0.0015".

## 15. L453 [wrong] holds=True
QUOTE: Cho 和两个 Lin 比不做关联高 0.006 到 0.011
PROBLEM: Upper end is off. Predicted front, plain, F, tune mean of own-scoring row minus a00: cams11 Cho 0.00566, Lin(all) 0.00880, Lin(gt) 0.00855; cams16 Cho 0.00909, Lin(all) 0.00806, Lin(gt) 0.01049. The maximum 0.01049 rounds to 0.010 (under R1 the maximum is 0.01031). Source: grid, same as idf1_tune - a00_tune in the rows csv.
FIX(reviewer): 0.006 到 0.010
VERDICT: Could not refute; the upper end 0.011 is not supported by any reported row.

sec16.md line 453 (hand-written; same text in reports/m4_pred_sec16_template.md line 176, no placeholder): "Cho 和两个 Lin 比不做关联高 0.006 到 0.011，Cho 宽 高 0.014 / 0.022".

Computed from reports/m4_pred_rows_m4-pred-v1.csv (front=pred, setting=plain, idf1_tune - a00_tune) and recomputed independently from reports/m4_pred_grid_m4-pred-v1.csv (mean over s10 s11 s13 s16 s18 s20 of idf1 at the row's frozen h/min_score minus the a00 row); the two agree to 6 decimals for every F row:
- cams11: cho F 0.005664 (R1 0.005315); lin_all F 0.008796 (R1 0.008881); lin_gt F 0.008552 (R1 0.008552)
- cams16: cho F 0.009090 (R1 0.009090); lin_all F 0.008055 (R1 0.007766); lin_gt F 0.010494 (R1 0.010305)
Maximum under F is 0.010494 (cams16 lin_gt: 0.147381 - 0.136887), which rounds to 0.010; maximum under R1 is 0.010305, also 0.010. Lower end 0.005664 -> 0.006 is correct under F (R1 minimum 0.005315 would be 0.005, but the sentence is on F, as shown by the Cho 宽 pair 0.013805 / 0.021604 = 0.014 / 0.022, which only matches F; R1 cams11 chow is 0.015374).

Refutation attempts that failed:
- R1 instead of F: max 0.010305 -> 0.010.
- These rows exist only in setting=plain with h=0 on the predicted front (0 own-scoring rows in full), so no other cell is in scope.
- The only way to reach 0.011 on tune means is the unreported best grid point for cams16 lin_gt (min_score 0.6, 0.010732), which is neither the F nor the R1 row, or subtracting 4-decimal rounded values (0.1474 - 0.1369 = 0.0105), which is a rounding artifact.
- s01 margins (0.006 to 0.015) are a different quantity; the sentence is about tune.

Not checked: nothing beyond line 453 / template line 176; the 16.3 "位置" 0.01 - 0.04 cross-reference at the end of the sentence was not verified.
FIX(final): In reports/m4_pred_sec16_template.md line 176 (renders to sec16.md line 453), replace "Cho 和两个 Lin 比不做关联高 0.006 到 0.011" with "Cho 和两个 Lin 比不做关联高 0.006 到 0.010". The rest of the sentence ("Cho 宽 高 0.014 / 0.022") stays as is.

## 16. L292 [imprecise] holds=True
QUOTE: 8 项里有 4 项在 cams16 plain（1a 和三个对手）
PROBLEM: Five of the eight swaps are in cams16 plain: 1a, 2_cho, 2_lin_all, 2_lin_gt and also 3a (line 250). The four that are near-duplicates are correctly named, but the count of swaps in that cell is 5.
FIX(reviewer): 8 项里有 5 项在 cams16 plain，其中 4 项（1a 和三个对手）
VERDICT: The finding holds; I could not refute it.

**Check.** From `reports/m4_pred_contrasts_m4-pred-v1.csv` (front=pred, rule=F, primary=True, 36 rows), the rows with class_gt=大于 and class=小于 number exactly 8. Per cell they split: cams11 full 1 (1a), cams11 plain 2 (1a, 3a), cams16 plain 5, cams16 full 0.

The five in cams16 plain are:
- 1a: −0.008242
- 2_cho: −0.007167
- 2_lin_all: −0.007805
- 2_lin_gt: −0.009726
- 3a (oracle_bonus − a01): −0.002339, 1/0/5, against GT front +0.022233, 6/0/0

The draft's own list agrees: lines 246-250 of sec16.md give five cams16 plain items, including 3a on line 250. So line 292, "8 项里有 4 项在 cams16 plain（1a 和三个对手）", understates the count in that cell: it is 5, of which the 4 named are the near-duplicates.

The only reading that saves the sentence is a non-exclusive "有 4 项" ("there are four that..."). A reader would still take it as the cell count, so "imprecise" is the right severity. The conclusion "8 项不是 8 条独立的证据" is unaffected.

**Second error on the same line (not in the reviewer's report).** The line says the three rival additive rows differ from the appearance baseline by "−0.001 / 0.000 / +0.002". From `reports/m4_pred_rows_m4-pred-v1.csv` (pred, F, cams16 plain, idf1_tune; a01 = 0.215081):
- cho_bonus 0.214005: −0.001076, rounds to −0.001
- lin_all_bonus 0.214643: −0.000438, rounds to 0.000
- lin_gt_bonus 0.216565: +0.001484, rounds to +0.001, not +0.002

The same value follows from the contrasts csv: −0.008242 − (−0.009726) = +0.001484. The +0.002 looks like a subtraction of already-rounded values (0.217 − 0.215).

**Rest of the line checks out.** Frozen λ is 0.05 / 0.01 / 0.02 and frozen threshold is 0.80 for all three rivals, equal to a01's 0.80.

The line is entirely hand-written, at `reports/m4_pred_sec16_template.md` line 124 (no placeholders), so the correction belongs in the template.

Scripts: `C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l292.py` and `C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l292b.py`.

Not checked: other lines of the draft, the R1/R2 values, and anything from the verification record. No files in D:\cnt-exp were touched.
FIX(final): Replace line 292 of sec16.md (= line 124 of reports/m4_pred_sec16_template.md) with:

- 8 项里有 5 项在 cams16 plain，其中 4 项（1a 和三个对手）接近同一个比较：该格三个对手加性行的冻结 λ 很小（0.05 / 0.01 / 0.02）、阈值与外观基线相同，它们的 tune 均值与外观基线只差 −0.001 / 0.000 / +0.001。所以 8 项不是 8 条独立的证据。

Two changes: "有 4 项在 cams16 plain（1a 和三个对手），它们接近" becomes "有 5 项在 cams16 plain，其中 4 项（1a 和三个对手）接近"; and the last difference "+0.002" becomes "+0.001" (lin_gt_bonus − a01 = +0.001484 at full precision).

## 17. L308 [imprecise] holds=True
QUOTE: R1、R2 下也都“分不出”，均值的绝对值不超过 0.005
PROBLEM: The largest of the six means is cams11 full 1a under R2 = +0.005010, which is just above 0.005 (the others: R1 -0.00083 / +0.00063 / -0.00090, R2 +0.00007 / +0.00021). The classes (all cannot tell) are right.
FIX(reviewer): 均值的绝对值不超过 0.0051（三位小数下至多 0.005）
VERDICT: Could not refute; the finding holds, but only as a boundary imprecision of 6e-6, and the reviewer's own figure is slightly off.

Checked sec16.md line 308: "R1、R2 下也都“分不出”，均值的绝对值不超过 0.005". The three swap cells for 1a are cams11 full, cams11 plain and cams16 plain (pred front, F class 小于).

Values from reports/m4_pred_contrasts_m4-pred-v1.csv (front=pred, contrast=1a, column diff_tune):

| Cell | R1 | R2 |
|---|---|---|
| cams11 full | -0.000825 (3/0/3) | +0.0050062667 (4/0/2) |
| cams11 plain | +0.000628 (3/0/3) | +0.000067 (3/0/3) |
| cams16 plain | -0.000900 (4/0/2) | +0.000208 (4/0/2) |

- All six are class 分不出, so the class statement is right.
- The largest absolute mean is cams11 full R2 = 0.0050063, which is strictly above 0.005. The reviewer wrote +0.005010; the csv value is +0.005006.
- Each diff_tune equals the mean of its six per-scene diffs (max deviation 1e-16).
- The cams11 full R2 value is reproduced from reports/m4_pred_rows_m4-pred-v1.csv: em_bonus R2 idf1_tune 0.347364 minus a01 R1 0.342357 = 0.0050063, per-scene mean. The spec (line 58) says a01's R1 is its R2.

At the draft's three-decimal display (table line 299 shows +0.005) the sentence reads as true. It is still worth fixing because the draft treats boundaries at full precision elsewhere (line 315: "+0.01004，贴着 0.010").

Not checked: the other numbers on line 308 (+0.002 / +0.001 / -0.001 and 0.017 / 0.007 / 0.007).

Script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l308b.py
FIX(final): Line 308, replace "R1、R2 下也都“分不出”，均值的绝对值不超过 0.005。" with:

R1、R2 下也都“分不出”，均值的绝对值按三位小数都不超过 0.005（最大的是 cams11 full 的 R2，+0.00501）。

The reviewer's proposed wording "不超过 0.0051（三位小数下至多 0.005）" is also numerically correct, since the maximum is 0.0050063.

## 18. L425 [imprecise] holds=True
QUOTE: 加性先验的 λ 选在 0.1（本文 4 折，oracle 6 折），不在边界上
PROBLEM: For the paper's row the other 2 folds of each full cell pick lambda 0.05, the grid edge (cams11 full: s11, s16; cams16 full: s16, s20; the table at lines 407 and 411 lists 2 edge folds each). 'Not on the edge' holds for the oracle row and for the six-scene pick only. The counts 4 and 6 are per cell and are correct.
FIX(reviewer): 加性先验的 λ 多数选在 0.1（本文每格 4 折，其余 2 折在边界 0.05 上；oracle 每格 6 折）；六场景标准选点都是 0.1，不在边界上
VERDICT: Could not refute; the finding holds as "imprecise" (no number is wrong, the closing clause over-generalises).

What I checked myself (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l425.py):

1. reports/m4_pred_rows_m4-pred-v1.csv, front=pred, rule=R2, setting=full:
- cams11 em_bonus (本文): six-scene pick 0.1/0.85, on_edge=False, fold_on_edge=2, fold_picks s10:0.1 s11:0.05 s13:0.1 s16:0.05 s18:0.1 s20:0.1
- cams11 oracle_bonus: 0.1/0.85, on_edge=False, fold_on_edge=0, all six folds 0.1
- cams16 em_bonus (本文): 0.1/0.8, on_edge=False, fold_on_edge=2, fold_picks s10:0.1 s11:0.1 s13:0.1 s16:0.05 s18:0.1 s20:0.05
- cams16 oracle_bonus: 0.1/0.8, on_edge=False, fold_on_edge=0, all six folds 0.1

2. Independent recomputation from reports/m4_pred_grid_m4-pred-v1.csv (argmax of mean tune IDF1 over (h, min_score), six-scene and leave-one-scene-out) reproduces exactly the same picks: pred cams11 full em_bonus 4 folds at 0.1 and 2 folds (s11, s16 held out) at 0.05; pred cams16 full em_bonus 4 folds at 0.1 and 2 folds (s16, s20) at 0.05; oracle_bonus 6/6 at 0.1 in both cells. The λ grid for em_bonus/oracle_bonus runs 0.05 to 0.5, so 0.05 is the lower grid edge (also stated in sec16.md line 403 and coded as EDGE in reports/m4_pred_analysis.py lines 90-92; thresholds 0.85/0.8 are not edge values, so the 2 edge folds are edge-by-λ).

3. sec16.md lines 407 and 411 (generated table) already show "2" in the column 选点在网格边界上的折数 for the paper's row in both full cells.

So in line 425 the counts "本文 4 折，oracle 6 折" are correct per cell, and the cams11 frozen λ 0.2 / 0.3 in the second sentence match frozen_h. But "不在边界上" is true only for the oracle row (all folds) and for the six-scene standard picks; for the paper's row the remaining 2 folds per full cell sit on the edge 0.05, which the sentence leaves unsaid and which contradicts the table directly above it. The only defence is reading "不在边界上" as "the value 0.1 is not an edge value", which is literally true but leaves the reader with the wrong impression; the parallel plain bullet (line 424) happens to be harmless because its unstated remainder folds are off-edge. Reviewer's proposed fix is consistent with the data.

Not checked: the R2 contrast numbers themselves (outside this finding); nothing rerun, no file in D:\cnt-exp touched.
FIX(final): Line 425, replace the first sentence (second sentence unchanged):

- **full 两格**：加性先验的 λ 多数选在 0.1（本文每格 4 折，其余 2 折落在网格边界 0.05 上；oracle 每格 6 折都是 0.1）；四个六场景标准选点都是 0.1，不在边界上。cams11 full 的冻结 λ 是 0.2（本文）和 0.3（oracle），比重选的大。

## 19. L455 [imprecise] holds=True
QUOTE: 它与 IDF1 的差在三格符号相反，只在 F 下如此（R1、R2 下那三格的 IDF1 差是“分不出”）
PROBLEM: By the sign of the tune means this also happens under R1 in two of the three cells: cams11 full IDF1 -0.00083 against hand-off +0.0667, cams16 plain IDF1 -0.00090 against hand-off +0.0278 (cams11 plain is +0.00063 / +0.0208). Under R2 all three IDF1 means are positive (+0.00501 / +0.00007 / +0.00021). Only the class-based reading (cannot tell under R1 and R2) is F-only.
FIX(reviewer): 它与 IDF1 的差在三格符号相反；按类别读只在 F 下如此（R1、R2 下那三格的 IDF1 差是“分不出”，R1 下其中两格的均值仍是 −0.001）
VERDICT: Could not refute; the finding holds at severity "imprecise" (wording, not a wrong number).

Checked myself against reports/m4_pred_contrasts_m4-pred-v1.csv (front=pred, contrast=1a, em_bonus − a01) and recomputed the same differences from reports/m4_pred_rows_m4-pred-v1.csv (idf1_tune, handoff_f1_tune) for F and R1; both sources agree.

1a on the predicted front end, tune mean IDF1 diff (W/Z/L, class) against hand-off F1 diff:
- F: cams11 full −0.014706 (0/0/6, 小于) vs +0.115745; cams11 plain −0.006102 (0/0/6, 小于) vs +0.027624; cams16 plain −0.008242 (0/0/6, 小于) vs +0.029389; cams16 full +0.016126 vs +0.080655. So "三格符号相反" under F and the four hand-off values +0.116 / +0.081 / +0.028 / +0.029 (all 6/0/0) are correct.
- R1: cams11 full −0.000825 (3/0/3, 分不出) vs +0.066675 (6/0/0); cams16 plain −0.000900 (4/0/2, 分不出) vs +0.027784 (6/0/0); cams11 plain +0.000628 (3/0/3, 分不出) vs +0.020775. By the sign of the tune mean, two of the three cells are still opposite under R1.
- R2: IDF1 means +0.005006 / +0.000067 / +0.000208 (all 分不出), hand-off +0.003464 / +0.013918 / +0.017945. No opposite sign.

So line 455 "只在 F 下如此" is true only on the class reading (the parenthetical does say R1/R2 are 分不出, which is the strongest argument for refuting), but it is literally false for "符号" of the mean, and the draft's own R1 table contradicts it visibly: line 329 (cams11 full, −0.001 vs +0.067) and line 356 (cams16 plain, −0.001 vs +0.028). The reviewer's numbers are all correct, and the proposed fix is accurate (−0.00083 and −0.00090 both round to −0.001).

Not checked: the fold-level (per-scene) hand-off diffs, and the grid csv was not re-aggregated — the contrasts and rows csv were taken as the full-precision source. Line 482 ("在 F 下的三格符号相反") stays correct as written and needs no change.

Script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l455.py
FIX(final): Line 455, replace the sentence "它与 IDF1 的差在三格符号相反，只在 F 下如此（R1、R2 下那三格的 IDF1 差是“分不出”）。" with:

它与 IDF1 的差在三格（cams11 full、cams11 plain、cams16 plain）符号相反；按类别读只在 F 下如此：R1、R2 下那三格的 IDF1 差都是“分不出”。只看 tune 均值的符号，R1 下 cams11 full 和 cams16 plain 两格仍为负（都是 −0.001，3 / 0 / 3 和 4 / 0 / 2；交接 F1 差 +0.067 / +0.028），R2 下三格的均值都不为负。

(Shorter alternative, the reviewer's wording, also accurate: 它与 IDF1 的差在三格符号相反；按类别读只在 F 下如此（R1、R2 下那三格的 IDF1 差是“分不出”，R1 下其中两格的均值仍是 −0.001）。)

## 20. L399 [wording] holds=True
QUOTE: 两个 plain 格在 s01 上是负的（−0.002 / 0.000）
PROBLEM: Both values are negative as stated (-0.002275 and -0.000318), but the second prints as 0.000, which reads as not negative.
FIX(reviewer): 两个 plain 格在 s01 上是负的（−0.0023 / −0.0003）
VERDICT: Could not refute; the finding holds as a wording issue.

sec16.md line 399 reads: "两个 plain 格在 s01 上是负的（−0.002 / 0.000）".

What I computed (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l399b.py):
- reports/m4_pred_contrasts_m4-pred-v1.csv, front=pred, contrast 3a (oracle_bonus − a01), setting plain, rule R2, column diff_s01: cams11 = −0.002275354, cams16 = −0.000317617.
- Same two differences recomputed from reports/m4_pred_rows_m4-pred-v1.csv (idf1_s01 of oracle_bonus R2 at h=0.05 / threshold 0.8 minus a01 at h=0 / threshold 0.8) and again from the s01 rows of reports/m4_pred_grid_m4-pred-v1.csv at those same picks: identical to the last digit (cams11 0.246771 − 0.249046; cams16 0.224794 − 0.225112).

So "是负的" is factually correct for both cells, but the second number prints as "0.000" with no sign. Cause: reports/m4_pred_sec16.py line 35-37, f() rounds to 3 decimals first and only then picks the sign, so −0.000318 becomes unsigned "0.000". The sentence therefore asserts a negative value and shows a zero next to it.

The proposed replacement numbers are right: −0.002275 rounds to −0.0023 and −0.000318 rounds to −0.0003 at 4 decimals.

Not checked: the 16 other "0.000" occurrences in the draft (lines 226-438) for the same sign-loss pattern; only line 399 was in scope. Line 392's table cell ("s01 上的差" = 0.000 for cams16 plain 3a) is the same value at 3 decimals and will still read 0.000 after this fix; that is a table column at uniform precision, not a sign claim.
FIX(final): Corrected text for sec16.md line 399 (last clause): 两个 plain 格在 s01 上是负的（−0.0023 / −0.0003）。

Because the draft is generated, make the change in reports/m4_pred_sec16_template.md line 160, not in sec16.md: replace
{c|cams11_plain.3a.R2|diff_s01} / {c|cams16_plain.3a.R2|diff_s01}
with
{c|cams11_plain.3a.R2|diff_s01:4} / {c|cams16_plain.3a.R2|diff_s01:4}

The ":4" modifier already exists in reports/m4_pred_sec16.py (lines 180-181: signed, 4 decimals for kind 'c'), so no script change is needed; it renders exactly "−0.0023 / −0.0003".

## 21. L396 [wording] holds=True
QUOTE: R1 归类表里“同向且两边都不小于 0.010”的 11 项和“同向但预测前端小于 0.010”的 1 项，各有一项压在这条线上
PROBLEM: Correct as far as it goes, but one more tally item sits on the line and is not mentioned: cams11 plain reference, the single item in '同向，GT 前端已小于 0.010' under F and R1, has a GT mean of +0.00953 (F) and +0.00978 (R1). The tables at lines 213 and 350 therefore print '+0.010 ... 大于（小于 0.010）' without explanation.
FIX(reviewer): 在该句后加：“同向，GT 前端已小于 0.010”的 1 项（cams11 plain 的参照）在 GT 一侧也贴着线：F 下 +0.0095，R1 下 +0.0098（表里印成 +0.010）。
VERDICT: Could not refute; the finding holds (severity wording is right, no number in the draft is wrong).

Checked myself in reports/m4_pred_contrasts_m4-pred-v1.csv (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l396.py):

1. cams11 plain, contrast ref (oracle_bonus - oracle_gatea), pred-front primary rows: diff_tune_gt = +0.009531 (F), +0.009777 (R1), +0.011276 (R2); wzl_gt 6/0/0, below_margin_gt True / True / False; transition = "同向，GT 前端已小于 0.010" under F and R1, "同向，两种前端都不小于 0.010" under R2. Recomputed the GT means from the gt-front per-scene diffs (s10..s20): 0.009531 / 0.009777 / 0.011276, identical.

2. It is the only item in that tally class under F and under R1 (class counts from the csv: F 12/1/1/0/22, R1 11/1/1/4/19, matching lines 233-237).

3. Among R1 same-direction items, exactly three have a side within 0.001 of 0.010: cams16 full 1a pred +0.009983 (distance 0.00002), cams16 full 2_cho pred +0.010283 (0.00028), cams11 plain ref GT +0.009777 (0.00022). So the omitted item is closer to the line in R1 than the Cho item that line 396 does cite, and each of the three sits in a different tally class. The existing sentence of line 396 is correct for the two it names.

4. sec16.md lines 213 (F) and 350 (R1) print the GT side as "+0.010（6 / 0 / 0） | 大于（小于 0.010）". The only prose on it is lines 313 and 316 ("cams11 plain 的 GT 一侧小于 0.010"), with no value and no note that +0.010 is a rounded 0.0095 / 0.0098. No occurrence of 0.0095 / 0.0098 / a rounding remark anywhere in the draft.

5. Line 385 (R2) shows the same item as "+0.011 ... 大于 ... 同向，两种前端都不小于 0.010", so the item's tally class changes between R1 and R2 only because the GT mean crosses 0.010; the R2 "1" in line 235 is a different item (cams16 full 3b, line 381). This supports calling it an on-the-line item.

Refinement to the proposed fix: line 396 quotes five decimals (+0.00998, +0.01028), so the added values should be +0.00953 / +0.00978 rather than 0.0095 / 0.0098.

Seen in passing, outside this finding: lines 225 and 249 print cams16 plain Lin(gt) F pred as "−0.010（小于 0.010）" (csv: -0.009726), the same rounding effect without a note.

Not checked: the grid csv behind these contrast rows was not recomputed (only contrasts csv and its own per-scene columns); nothing in D:\cnt-exp was modified.
FIX(final): Replace line 396 with (existing text unchanged, one sentence appended):

- **贴着 0.010 的几项。** cams16 full 的 1a 在 R1 下是 +0.00998，离 0.010 只差 0.00002；同一格的“本文 − Cho 加性”在 R1 下是 +0.01028。R1 归类表里“同向且两边都不小于 0.010”的 11 项和“同向但预测前端小于 0.010”的 1 项，各有一项压在这条线上。“同向但 GT 前端已小于 0.010”的 1 项（cams11 plain 的参照 oracle 加性 − oracle 门控）也贴着线，贴的是 GT 一侧：F 下 +0.00953，R1 下 +0.00978（表里印成 +0.010，所以带“小于 0.010”的加注）；R2 下 GT 一侧是 +0.01128，这一项归到“两边都不小于 0.010”。

## 22. L426 [wording] holds=True
QUOTE: 调参门控的 α 多数选在 1.0（8 个标准选点里 5 个）
PROBLEM: True for the six-scene standard picks (EM gate 3 of 4 cells, oracle gate 2 of 4). At fold level alpha 1.0 is picked in 19 of 48 folds (EM gate 14 of 24, oracle gate 5 of 24), so 'mostly' holds only for the standard picks.
FIX(reviewer): 调参门控的 α 在 8 个标准选点里有 5 个选在 1.0（各折合计是 48 折里 19 折）
VERDICT: Could not refute; the reviewer's counts are all confirmed. It is a wording issue only: the draft sentence is literally true as scoped by its own parenthesis.

Source: reports/m4_pred_rows_m4-pred-v1.csv, front=pred, rule=R2, rows em_gatea / oracle_gatea (columns h, fold_picks, fold_on_edge). Script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\alpha.py

Six-scene standard pick of alpha, and number of folds picking alpha = 1.0 (of 6):
- cams11 full: EM gate 1.0, 6 folds; oracle gate 1.0, 2 folds
- cams11 plain: EM gate 1.0, 2 folds; oracle gate 0.95, 0 folds
- cams16 full: EM gate 0.95, 0 folds; oracle gate 1.0, 3 folds
- cams16 plain: EM gate 1.0, 6 folds; oracle gate 0.95, 0 folds

Totals: standard picks at 1.0 = 5 of 8 (EM 3 of 4, oracle 2 of 4), which matches sec16.md line 426. Fold picks at 1.0 = 19 of 48 (EM 14 of 24, oracle 5 of 24), i.e. 39.6%, a minority. These match the table at sec16.md lines 404-419 (edge-fold column 6, 2, 0, 3, 2, 0, 6, 0 for the gate rows; every edge fold is an alpha = 1.0 fold).

Why it still holds as a wording problem:
- The two bullets just above (lines 424-425) count folds ("5 折和 6 折", "4 折, 6 折"). Line 426 silently switches to standard picks, the only unit in which "多数" is true.
- Three of the five standard picks at 1.0 sit in cells where at most half the folds pick 1.0 (2, 2 and 3 of 6).

Other checks:
- Line 426 is hand-written (reports/m4_pred_sec16_template.md line 170).
- "α = 1.0 是参数范围的端点" is correct: the spec (reports/m4_pred_spec_20261117.md line 50) gives alpha in {0.5, ..., 1.0}.
- The proposed fix is numerically accurate. It keeps the predicted-front scope from the lead-in at line 400; on the GT front, 0 of 8 standard picks are at 1.0.

Not checked: I did not recompute the picks from the grid csv; the counts rest on the fold_picks and h columns of the rows csv as written by the analysis script.
FIX(final): Replace the first sentence of line 426 of sec16.md (reports/m4_pred_sec16_template.md line 170); the second sentence stays unchanged:

- 调参门控的 α 在 8 个标准选点里有 5 个选在 1.0（各折合计是 48 折里 19 折：EM 门控 24 折里 14 折，oracle 门控 24 折里 5 折）。α = 1.0 是参数范围的端点：门控只保留拓扑允许的候选对，打分只用外观。

# LENS wording
SUMMARY: Wording check of C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\sec16.md against reports/m4_pred_spec_20261117.md, reports/m4_pred_verify_20261117.md (all 972 lines read) and my own recomputation from reports/m4_pred_grid / rows / contrasts csv. Scripts and output: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\c1.py, c2.py, c3.py, c1_out.csv. Nothing was written in D:\cnt-exp, no image opened, no test scene touched, nothing rerun.

AGREED (about 45 hand-written statements in the intro and 16.4-16.8 reproduce): F tallies 12/1/1/22/0, R1 11/1/1/19/4, R2 11/1/3/9/0; GT F 20/5/11 and predicted F 12/21/3 with 11 of the 21 'less' below 0.010; breakdown of the 22 (8/10/1/1/2); the 8 swaps and '7 of 8 below 0.010'; 15 offset items = 14 less + 1 cannot tell, 9 equal-threshold items = 5/3/1; the equal-threshold values and costs for 1a (+0.0024/+0.0006/-0.0009; 0.017/0.007/0.007) and 3a; R1 fold picks; '19 of 36 differ between rules, only 1b and 1c stable'; '1 of 12 readings of 1a is greater and at least 0.010'; 1b 0/0/6 and 1c 6/0/0 in 12 of 12; the nine claim-2 items under R1 (7/1/1, max |mean| 0.0039); alpha = 1.0 in 5 of 8 six-scene picks; plain lambda fold counts 5, 6, 3, 6; all 32 secondary non-2w items 'greater' and at least 0.010 on both fronts; s01 sign differs from the tune mean in 0 of 36 F items; IDF1 ratio 0.34-0.55; '23 subtasks' (4 lenses + 19 verdicts).

SPEC RULES: the banned words appear only inside statements of what must not be claimed (lines 5, 462, 465). 'Both cannot tell' is never counted as agreement. ceil is never called an upper bound (line 69 says it is not), but line 90 reads it as room used. Hand-off F1 is list-only. No attribution to topology learning or association difficulty, no claim about test scenes or section 12, no cross-front reading of purity / edge counts. Violations found: relation-kept wording for 1c (line 465) and 2w (line 454); missing prescribed opening and multi-match note in the summary and in 16.5; one cross-front size comparison (line 480); an s01 agreement count (line 456).

TASK ITEM 3: the summary sentence and 16.7 item 2 over-generalise. Putting the additive row at the comparison row's frozen threshold (lambda frozen) turns 11 of the 21 F 'less' items into 'cannot tell': 6 of the 8 swaps, and 5 of the 10 'cannot tell -> less' items (the six cams11 claim-2 items except cams11 plain 2_lin_gt). Not covered: the two 3a swaps, cams11 plain 2_lin_gt, all four 1b (gate threshold is below a01's; 0/0/6 under all three rules), three 3b (equal thresholds). Replacement text is in the findings.

27 findings follow (3 wrong, 15 imprecise, 9 wording).

Not checked: the numbers of 16.1-16.3 were not systematically recomputed (only where a wording issue touched them); figures the draft marks 核查另算 were compared with the record, not re-derived; the GT-front equal-threshold values for cams11 full 1a, cams11 plain 3a and cams16 plain 3a in the proposed line-309 addition are my own computation and are not in the verification record, so they need their own source label. The spec file changed in the working tree during this check (7 added lines, now mentions runner.json), so line 31 '已补上' is true as of now.

## 23. L11 [imprecise] holds=True
QUOTE: 所以 F 下的“小于”主要是在 GT 前端上调出的阈值搬到这种前端后错了一格，不能读成拓扑或加性先验在预测前端上有害。
PROBLEM: Over-generalises. Predicted front, F: 21 items are 小于 (contrasts csv). With row A at row B's frozen threshold and lambda frozen (own computation from the grid, check16/c1.py) only 11 become 分不出: 1a x3 (+0.0024 / +0.0006 / -0.0009), cams11 full claim 2 x3 (-0.0022 / -0.0007 / -0.0013), cams11 plain 2_cho (+0.0016) and 2_lin_all (-0.0024), cams16 plain claim 2 x3 (+0.0002 / -0.0005 / -0.0024). Ten do not: 3a plain x2 (-0.0024 and -0.0077, both 1/0/5), cams11 plain 2_lin_gt (-0.0036, 1/0/5), 1b x4 (gate threshold 0.05-0.10 below a01's; 0/0/6 under F, R1 and R2, -0.025 to -0.048), 3b x3 (equal thresholds). So it covers 6 of the 8 swaps and 5 of the 10 分不出->小于 items. The record's own refutation (verify lines 525, 538-541) already says the step from the three 1a cells to all swaps does not hold.
FIX(reviewer): 所以 F 下本文这一行（加性）对外观基线和对手加性行的“小于”，多数可以由它的冻结阈值比对照行高一格来说明：把它放到对照行的冻结阈值上（λ 不变），这 15 项里的 14 项“小于”有 11 项变成“分不出”，8 项互换里的 6 项在内。这条说明管不到另外 10 项“小于”：两项 3a 互换（oracle 加性 − A01，plain；取齐后仍是 1 / 0 / 5，只在 R2 下、λ 降下来之后变号）；cams11 plain 的本文 − Lin(gt) 加性（取齐后 −0.004，1 / 0 / 5）；四格的 1b（调参门控的冻结阈值比外观基线低，三种规则下都是 0 / 0 / 6）；三格的 3b（两行阈值相同）。F 下的“小于”不能读成拓扑或加性先验在预测前端上有害；1b 和 3b 的“小于”也不能用阈值来说明，原因没有分析。
VERDICT: Not refuted. The reviewer's numbers all reproduce, and the unrestricted wording of line 11 ("F 下的“小于”主要是…错了一格") covers more than the data supports. Severity "imprecise" is right: the numbers in the bullet are correct, only the scope of the last sentence is too wide.

Own recomputation: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l11.py, written independently of check16/c1.py. It reads reports/m4_pred_grid_m4-pred-v1.csv, reports/m4_pred_rows_m4-pred-v1.csv and reports/m4_pred_contrasts_m4-pred-v1.csv. All 36 F primary differences recomputed from the grid equal the contrasts csv within 1e-12, with the same class and W/Z/L.

What I confirmed (predicted front, rule F, primary):
- 21 "小于", 12 "大于", 3 "分不出". Of the 21, 8 are swaps from GT "大于", 10 come from GT "分不出", 3 are "小于" on both fronts.
- Frozen-threshold offset (row A minus row B): 15 contrasts at +0.05, of which 14 are "小于" and 1 "分不出". The other 7 "小于" have no +0.05 offset: 1b x4 (offset -0.10 / -0.10 / -0.05 / -0.05) and 3b x3 (offset 0).
- Row A moved to row B's frozen threshold, lambda frozen: 11 of the 21 become "分不出":
  - 1a x3: +0.0024 / +0.0006 / -0.0009
  - cams11 full claim 2 x3: -0.0022 / -0.0007 / -0.0013
  - cams11 plain 2_cho +0.0016 and 2_lin_all -0.0024
  - cams16 plain claim 2 x3: +0.0002 / -0.0005 / -0.0024
- 10 stay "小于":
  - 3a plain x2: -0.0024 and -0.0077, both 1/0/5; R2 gives +0.0044 / +0.0051, "大于" 5/0/1
  - cams11 plain 2_lin_gt: -0.0036, 1/0/5
  - 1b x4: 0/0/6 under F, R1 and R2, means -0.0247 to -0.0483
  - 3b x3: thresholds equal, nothing to align
- So the one-step explanation covers 6 of the 8 swaps, 5 of the 10 "分不出"->"小于" items, and 11 of 21 overall.
- Under R1 (classes read from the contrasts csv, nested leave-one-out not recomputed): of the 21, 11 "分不出", 2 "大于", 8 still "小于" (1b x4, cams16 full 3b, cams11 plain 2_lin_gt, 3a plain x2).
- reports/m4_pred_verify_20261117.md, the VERDICT / NOT CONFIRMED block around lines 525-541, already says the step from the three 1a cells to all swaps does not hold.

Refutation attempt: read in context, "F 下的“小于”" could mean only the 8 swaps, where "主要" (6 of 8) is true and the two 3a exceptions are named in the same bullet. But the sentence is not restricted to them, and its second half ("不能读成拓扑或加性先验…有害") is a general statement about F. Among the "小于" it would cover, the tuned gate (1b) is below the appearance baseline 0/0/6 in all four cells under all three rules, which no threshold step explains. The literal reading is therefore over-general.

Two defects in the reviewer's proposed fix, corrected in mine:
1. Its subject is "本文这一行…对外观基线和对手加性行" (12 items), but it then counts "这 15 项里的 14 项", which includes the oracle-additive 3a items. The count is true but belongs to a different set.
2. "1b 和 3b 的“小于”也不能用阈值来说明" is too strong for 3b. Under R1 (threshold only) cams11 full 3b becomes "分不出" (-0.0050, 3/0/3) and cams16 plain 3b becomes "大于" (+0.0014, 5/0/1). Only the one-step offset between the two rows is ruled out for 3b, not the threshold as such.

Outside this task: line 463 of sec16.md carries the same unrestricted wording ("F 下的“小于”与冻结阈值错一格绑在一起，阈值取齐或重选后是“分不出”"). I did not check it further.

Skipped: nothing was rerun, no file in D:\cnt-exp was touched, and R1/R2 values were not recomputed.
FIX(final): Replace the last sentence of line 11 (from "所以 F 下的“小于”主要是…" to the end of the bullet) with:

所以 F 下的 21 项“小于”里，有 11 项可以由本文这一行的冻结阈值比对照行高一格来说明：把它放到对照行的冻结阈值上（λ 不变），三格的 1a、cams11 full 和 cams16 plain 的三个对手、cams11 plain 的 Cho 和 Lin(all) 都变成“分不出”，8 项互换里的 6 项在内。这 11 项不能读成拓扑或加性先验在预测前端上有害。另外 10 项“小于”不能用阈值错一格来说明：两项 3a 互换（oracle 加性 − A01，plain；取齐后仍是 1 / 0 / 5，只在 R2 下、λ 降下来之后变成“大于”）；cams11 plain 的本文 − Lin(gt) 加性（取齐后 −0.004，1 / 0 / 5）；四格的 1b（调参门控的冻结阈值比外观基线低 0.05 到 0.10，三种规则下都是 0 / 0 / 6，−0.025 到 −0.048）；三格的 3b（两行的冻结阈值相同）。

## 24. L463 [wrong] holds=True
QUOTE: F 下的“小于”与冻结阈值错一格绑在一起，阈值取齐或重选后是“分不出”，差在 ±0.005 以内。能写的是：在 GT tracklet 上调出的取值搬到这种前端后，阈值错一格就让本文低于外观基线 0.006 到 0.015；重选后本文与外观基线分不出。
PROBLEM: As written it is false for 10 of the 21 F 小于 items (see line 11): 1b stays 小于 with 0/0/6 in 12 of 12 (cell, rule), -0.025 to -0.048; the two 3a plain items stay 小于 at equal threshold and under R1; cams11 plain 2_lin_gt stays 小于 (-0.0036, 1/0/5) under R1; 3b has no threshold offset. '±0.005 以内' is also not exact: R2 cams11 full 1a is +0.005006 (contrasts csv; verify line 542). It contradicts line 309 of the draft itself. The statement is exact only for the three 1a cells.
FIX(reviewer): 2. **也不能写成“拓扑或加性先验在预测前端上有害”。** F 下本文低于外观基线的三格（1a）与本文这一行的冻结阈值比外观基线高一格绑在一起：阈值取齐（λ 不变）或重选后，三格都是“分不出”，均值在 −0.001 到 +0.005 之间（R1、R2 带选参乐观量）。能写的是：在 GT tracklet 上调出的取值原样搬到这种前端时，本文在三格低于外观基线 0.006 到 0.015，大小与阈值高一格的代价（0.007 到 0.017）相当；重选后本文与外观基线分不出。这条说明只管本文的加性行对外观基线和对手加性行的对比（F 下 21 项“小于”里的 11 项）。它不管：oracle 加性 − A01 在 plain 两格的“小于”（取齐后还在，只在 R2 下变号，且小于 0.010）；调参门控 − A01（1b），四格、三种规则下都是“小于”（0 / 0 / 6，−0.025 到 −0.048）；本文 − oracle 加性（3b）。这几项同样只是 tune 上的事后读数，原因没有分析，既不能写成拓扑有害，也不能写成阈值问题。
VERDICT: The finding holds; I could not refute it. The proposed fix has one count error and one omission, corrected in `fix`.

Scripts: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l463.py (contrasts csv) and C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\eq.py (equal-threshold values recomputed from the grid; all 21 F values reproduce the contrasts csv within 1e-12).

**What line 463 says versus the sources** (predicted front, F, primary: 21 "小于" = 1a x3, 1b x4, 2 x9, 3a x2, 3b x3):

- **1b (em_gatea - a01), 4 items:** "小于" 0/0/6 in all 12 (cell, rule) combinations. F is -0.0247 / -0.0260 / -0.0332 / -0.0333; R1 is -0.0280 / -0.0260 / -0.0483 / -0.0363; R2 is -0.0268 / -0.0275 / -0.0467 / -0.0329. The gate row's frozen threshold is below a01's (0.75 against 0.85 / 0.80), so "one step too high" does not apply. With the gate row at a01's threshold it is still 0/0/6 (-0.054 / -0.033 / -0.080 / -0.038).
- **3a plain, 2 items:** cams11 plain at equal threshold and under R1 is -0.002351 (1/0/5, "小于"); cams16 plain at equal threshold is -0.007693 (1/0/5), R1 = F = -0.002339 (1/0/5). Only R2 flips them: +0.004366 and +0.005108, "大于" 5/0/1, below 0.010.
- **3b, 3 items:** threshold offset is 0 in all three. cams11 full: R1 -0.004996 "分不出", R2 -0.013941 "小于". cams16 full: R1 -0.012646 "小于", R2 -0.016503 "小于". cams16 plain: R1 +0.001439 "大于", R2 -0.004900 "小于".
- **cams11 plain 2_lin_gt:** at equal threshold and under R1 it is -0.003619 (1/0/5), still "小于".
- **"±0.005 以内":** cams11 full 1a under R2 is +0.005006 (4/0/2), so this is true only to three decimals.

So the unqualified sentence is false for at least 10 of the 21 items. It also contradicts the draft's own line 309 (3a) and line 313 (1b). It is exact only for the three 1a cells:

| | cams11 full | cams11 plain | cams16 plain |
|---|---|---|---|
| Equal threshold | +0.002394 (3/0/3) | +0.000628 (3/0/3) | -0.000900 (4/0/2) |
| R1 | -0.000825 | +0.000628 | -0.000900 |
| R2 | +0.005006 | +0.000067 | +0.000208 |
| F deficit | 0.0147 | 0.0061 | 0.0082 |
| One-step cost of em_bonus | 0.0171 | 0.0067 | 0.0073 |

All nine values in the first three rows are "分不出".

**Defects in the proposed fix:**

- **Count.** "本文的加性行对外观基线和对手加性行的对比（F 下 21 项“小于”里的 11 项）" is wrong: 1a (3) + 2 (9) = 12 items. All 12 have a +0.05 threshold offset.
- **Omission.** Of those 12, 11 are "分不出" at equal threshold. The exception, cams11 plain 本文 - Lin(gt), is missing from the fix's "它不管" list.
- **Not strictly an error in the fix:** under R1, cams11 full 2_lin_all becomes "大于" (+0.002894, 5/0/1, below 0.010), not "分不出"; at equal threshold it is "分不出" (-0.000684, 3/0/3).

All other numbers in the proposed fix check out: -0.001 to +0.005, 0.006 to 0.015, 0.007 to 0.017, 1b -0.025 to -0.048 with 0/0/6, and 3a "只在 R2 下变号且小于 0.010".

The same sentence is at line 186 of D:\cnt-exp\reports\m4_pred_sec16_template.md, which is where the edit has to be made. Nothing was modified in the repository.

Not checked: equal-threshold values come from tune means on the grid at the frozen lambda only; s01 was not looked at. Line 11 of the draft ("主要是…错了一格") has the same over-generalisation and was not part of this item.
FIX(final): 2. **也不能写成“拓扑或加性先验在预测前端上有害”。** F 下本文低于外观基线的三格（1a；cams11 full、cams11 plain、cams16 plain）与本文这一行的冻结阈值比外观基线高一格绑在一起：阈值取齐（λ 不变）或重选后，三格都是“分不出”，均值在 −0.001 到 +0.005 之间（R1、R2 带选参乐观量）。能写的是：在 GT tracklet 上调出的取值原样搬到这种前端时，本文在这三格低于外观基线 0.006 到 0.015，大小与阈值高一格的代价（0.007 到 0.017）相当；重选后本文与外观基线分不出。这条说明只管本文的加性行对外观基线（1a，3 项）和对对手加性行（2，9 项）的对比，即 F 下 21 项“小于”里的 12 项；其中 11 项在阈值取齐后是“分不出”，cams11 plain 的本文 − Lin(gt) 加性一项在取齐后和 R1 下仍是“小于”（−0.004，1 / 0 / 5）。它不管其余 9 项：oracle 加性 − A01 在 plain 两格的“小于”（取齐后和 R1 下还在，只在 R2 下变成“大于”，且小于 0.010）；调参门控 − A01（1b），四格、三种规则下都是“小于”（0 / 0 / 6，−0.025 到 −0.048）；本文 − oracle 加性（3b）的三项，两行的冻结阈值相同。这几项同样只是 tune 上的事后读数，原因没有分析，既不能写成拓扑有害，也不能写成阈值问题。

## 25. L308 [wrong] holds=True
QUOTE: R1、R2 下也都“分不出”，均值的绝对值不超过 0.005。
PROBLEM: R2 cams11 full 1a is +0.005006 (contrasts csv, diff_tune; verify line 542 notes it holds only to three decimals).
FIX(reviewer): R1、R2 下也都“分不出”，均值在 −0.001 到 +0.005 之间（最大的是 R2 下 cams11 full 的 +0.00501）。
VERDICT: Could not refute. sec16.md line 308: "R1、R2 下也都“分不出”，均值的绝对值不超过 0.005。" Recomputed from reports/m4_pred_contrasts_m4-pred-v1.csv (front=pred, contrast=1a, mean of diff_s10..diff_s20, which equals diff_tune to the last digit) with C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l308.py. The six values for the three swap cells are: cams11 full R1 -0.000825 (3/0/3), R2 +0.0050062667 (4/0/2); cams11 plain R1 +0.000628 (3/0/3), R2 +0.000067 (3/0/3); cams16 plain R1 -0.000900 (4/0/2), R2 +0.000208 (4/0/2). All six are class 分不出, so that half of the sentence is right. The bound is not: |+0.0050062667| > 0.005, so "不超过 0.005" is false at full precision and true only after rounding to three decimals. reports/m4_pred_verify_20261117.md line 542 says the same ("+0.005006, so this is true only to three decimals"). The draft itself prints five decimals when a value hugs a bound (line 315, "+0.01004，贴着 0.010"), so the same care applies here. The hand-written text is at reports/m4_pred_sec16_template.md line 131, which is where the fix belongs (sec16.md is generated). One objection to the reviewer's proposed fix: "在 −0.001 到 +0.005 之间" followed by "+0.00501" repeats the same off-by-rounding problem inside one sentence (0.00501 is not within +0.005), so I give a wording that is literally true instead. Not checked: the rest of line 308 (the equal-threshold values +0.002 / +0.001 / −0.001 and the 0.017 / 0.007 / 0.007 costs) was outside this task.
FIX(final): Replace in reports/m4_pred_sec16_template.md line 131 (sec16.md line 308) the clause
"R1、R2 下也都“分不出”，均值的绝对值不超过 0.005。"
with
"R1、R2 下也都“分不出”：六个均值里最大的是 R2 下 cams11 full 的 +0.00501，其余五个的绝对值都不超过 0.001。"
(Checked: the other five are -0.000825, +0.000628, -0.000900, +0.000067, +0.000208.)

## 26. L425 [wrong] holds=True
QUOTE: **full 两格**：加性先验的 λ 选在 0.1（本文 4 折，oracle 6 折），不在边界上。
PROBLEM: Contradicts the table directly above (lines 407, 411: 2 folds on the grid edge for 本文 in each full cell). rows csv fold_picks: cams11 full em_bonus s11 and s16 at 0.05, cams16 full em_bonus s16 and s20 at 0.05. Verify line 778 says the same (2/6 in each full cell). Only oracle_bonus is interior in 6 of 6.
FIX(reviewer): **full 两格**：加性先验的 λ 多数选在 0.1（本文每格 4 折，另外 2 折在网格最小值 0.05；oracle 两格都是 6 折，不在边界上）。
VERDICT: Could not refute; the finding holds, though "wrong" is slightly strong (the sentence is true for the six-scene standard pick and for oracle, false as a blanket statement about the 本文 folds).

What I checked (script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l425.py):

1. sec16.md line 425: "**full 两格**：加性先验的 λ 选在 0.1（本文 4 折，oracle 6 折），不在边界上。" Line 403 of the same draft defines the edge as λ = 0.05 or 0.5; lines 407 and 411 give "选点在网格边界上的折数" = 2 for 本文 in cams11 full and cams16 full.

2. reports/m4_pred_rows_m4-pred-v1.csv, front=pred, rule=R2, setting=full:
- cams11 em_bonus: h=0.1, min_score=0.85, on_edge=False, fold_on_edge=2, fold_picks s10:0.1/0.85 s11:0.05/0.85 s13:0.1/0.85 s16:0.05/0.85 s18:0.1/0.85 s20:0.1/0.85
- cams16 em_bonus: h=0.1, min_score=0.8, on_edge=False, fold_on_edge=2, fold_picks s10:0.1/0.8 s11:0.1/0.8 s13:0.1/0.8 s16:0.05/0.8 s18:0.1/0.8 s20:0.05/0.8
- cams11 oracle_bonus: 0.1/0.85 in 6/6 folds, fold_on_edge=0
- cams16 oracle_bonus: 0.1/0.8 in 6/6 folds, fold_on_edge=0

3. Independent recomputation from reports/m4_pred_grid_m4-pred-v1.csv (pred front, full, λ grid {0.05, 0.1, 0.2, 0.3, 0.5} as in spec line 50; per held-out scene, argmax of mean IDF1 over the other five tune scenes; no ties occurred): identical picks. em_bonus at λ=0.05 in 2 of 6 folds in each full cell (cams11: held-out s11, s16; cams16: held-out s16, s20), λ=0.1 in the other 4; oracle_bonus λ=0.1 in 6 of 6 in both cells. The two 0.05 folds are narrow: best(λ 0.05) − best(λ 0.1) on the five selection scenes is +0.0006 / +0.0005 (cams11) and +0.0011 / +0.0005 (cams16); for oracle_bonus λ=0.1 leads by 0.003 to 0.013 in every fold.

4. reports/m4_pred_verify_20261117.md line 778: "R2 also pushes the additive row to the grid bottom lambda = 0.05: 6/6 folds in cams16 plain, 5/6 in cams11 plain, 2/6 in each full cell"; lines 717 and 734 say 0 of 6 at 0.05 only for oracle_bonus in the full cells. Agrees.

5. reports/m4_pred_analysis.py line 38 and 92: EDGE['bonus'] = (0.05, 0.5), fold_on_edge counts folds with λ in that set under R2, so the table column and the sentence use the same edge definition.

So "不在边界上" is true only for the six-scene standard pick (0.1 in all four rows, on_edge False) and for all oracle folds; for 本文, 2 of 6 folds in each full cell sit on the lower edge 0.05, which the sentence omits and, as worded, denies. The parallel plain bullet (line 424) counts folds on 0.05, so the full bullet reads as a fold statement too.

Rest of line 425 is correct: frozen λ in cams11 full is 0.2 (em_bonus) and 0.3 (oracle_bonus) per rows csv frozen_h and configs/m4.yaml lines 51 and 80, both above the re-picked 0.1.

The reviewer's proposed fix is factually correct. The source of the sentence is reports/m4_pred_sec16_template.md line 169 (hand-written, identical text), which is where the change has to be made.

Not checked: nothing was rerun; the grid csv was taken as given; I did not look at whether any other section's wording depends on this sentence beyond a grep for "不在边界" (only this line).
FIX(final): Replace sec16.md line 425 (= reports/m4_pred_sec16_template.md line 169) with:

- **full 两格**：加性先验的六场景标准选点 λ 都是 0.1，不在边界上。按折看，oracle 两格的 6 折都选 0.1；本文两格各有 4 折选 0.1，另外 2 折选在网格最小值 0.05（cams11 full 是留出 s11、s16 的两折，cams16 full 是留出 s16、s20 的两折）。cams11 full 的冻结 λ 是 0.2（本文）和 0.3（oracle），比重选的大。

## 27. L13 [imprecise] holds=True
QUOTE: 本文 − 调参门控（1c）在四格、三种规则下都是“大于”。在其中三格，这是加性行比门控行少掉一些，两行都不高于外观基线。
PROBLEM: (1) '两行都不高于外观基线' is literal only under F, but the sentence is scoped to all three rules. Under R1 本文 − A01 in the three cells is -0.0008 / +0.0006 / -0.0009 and under R2 +0.0050 / +0.0001 / +0.0002, all 分不出 (contrasts csv; verify line 775). (2) '少掉一些' can be parsed as 'is lower by some', the opposite of the intended 'loses less'. (3) The record requires cams11 full 1c to be named as a class change (GT front 分不出), and the summary omits it.
FIX(reviewer): 本文 − 调参门控（1c）在四格、三种规则下都是“大于”（6 / 0 / 0）；cams11 full 这一格在 GT 前端上是“分不出”，属于类别变了，F 下的均值 +0.01004 贴着 0.010。1c 要和 1a、1b 并排读：调参门控在四格、三种规则下都低于外观基线；在 cams11 full、cams11 plain、cams16 plain 三格，F 下本文也低于外观基线，“大于”只表示加性行比门控行掉得少；R1、R2 下这三格本文与外观基线分不出。
VERDICT: Could not refute; points (1) and (2) hold, point (3) holds only in a weaker form. Severity "imprecise" is right: no number or class in line 13 is wrong.

Checked against reports/m4_pred_contrasts_m4-pred-v1.csv (front = pred) with my own script, C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l13_assert.py; all asserts passed.

What line 13 gets right:
- 1c (em_bonus - em_gatea) is 大于, 6/0/0, not below 0.010, in 12 of 12 (cell, rule).
- 1b (em_gatea - a01) is 小于, 0/0/6, in 12 of 12.
- 1c = 1a - 1b to 1e-9.

(1) HOLDS. "在其中三格…两行都不高于外观基线" inherits the three-rule scope of the sentence before it, but the additive row is below a01 only under F. 1a (em_bonus - a01) in cams11 full / cams11 plain / cams16 plain:
- F: -0.014706 / -0.006102 / -0.008242, all 0/0/6, 小于; the two plain cells are below 0.010.
- R1: -0.000825 (3/0/3) / +0.000628 (3/0/3) / -0.000900 (4/0/2), all 分不出.
- R2: +0.005006 (4/0/2) / +0.000067 (3/0/3) / +0.000208 (4/0/2), all 分不出.
The additive mean is above a01 in 4 of the 6 (cell, R1/R2) readings, so "不高于" is not literal there, and 分不出 does not license "不高于" under the spec's reading rule (spec lines 85-88). The reviewer's six numbers are exact. The verification record made the same refinement (m4_pred_verify_20261117.md line 775) and its corrected text separates F from R1/R2 (line 784). "少掉" has the same problem: under R1/R2 the additive row does not measurably drop.

(2) HOLDS as a wording judgment; no data test is possible. "A 比 B 少掉一些" reads either as "drops less" or, with 少掉 as the common compound for "lose / be short of", as "is lower by some". Context favours the intended reading, but this clause is the gloss that explains "大于". "掉得少" is unambiguous. The phrase comes from the record's own safe list (verify line 963).

(3) PARTLY REFUTED. The record (verify lines 759, 789) requires the section to list cams11 full 1c as 类别变了 and not as agreement; it does not name the summary. The draft body complies at lines 194, 315, 331, 372 and 397, and line 13 no longer says "方向没变". The weaker point stands: line 5 says the section's question is whether relations stay in the same class, and line 13 follows line 12's GT comparison, so a reader can take "都是大于" as "kept". The csv has cams11 full 1c as GT 分不出 (4/0/2 +0.003762 under F and R1; 3/0/3 -0.001178 under R2), transition 类别变了 under all three rules, with the other 9 readings 同向，两种前端都不小于 0.010. Adding it is cheap and matches what the record intended.

Proposed fix: every statement reproduces. F cams11 full 1c is 0.010036, which rounds to +0.01004. One addition: the two plain 1a cells under F are below 0.010 and should carry the spec's note (line 88).

Not checked: the grid was not rerun, so csv values are taken as given. Lines 315 and 465 of sec16.md reuse "两行都不高于外观基线"; line 315 is F-scoped and literal, line 465 is unscoped and has the same issue, but I did not review it further.
FIX(final): Replace line 13 of sec16.md (and the matching line in reports/m4_pred_sec16_template.md) with:

- 本文 − 调参门控（1c）在四格、三种规则下都是“大于”（12 个读数都是 6 / 0 / 0）。其中 cams11 full 一格在 GT 前端上是“分不出”，三种规则下都属于类别变了，不是与 GT 前端一致；它在 F 下的均值是 +0.01004，贴着 0.010。1c 要和 1a、1b 并排读：调参门控在四格、三种规则下都是“小于”外观基线（12 个读数都是 0 / 0 / 6）。在 cams11 full、cams11 plain、cams16 plain 三格，F 下本文也“小于”外观基线（两个 plain 格的差小于 0.010），这时的“大于”只表示加性行比门控行掉得少；R1、R2 下这三格本文与外观基线“分不出”。

## 28. L465 [wording] holds=True
QUOTE: 写法是“换成这种预测前端后，tune 上加性行仍高于调参门控行；在三格里两行都不高于外观基线”，不能写成重复验证，也不能写成加性先验在预测前端上有收益。
PROBLEM: '仍高于' writes the relation as kept in four cells. In cams11 full the GT front is 分不出 (+0.0038, 4/0/2), so that cell is 类别变了, as line 397 of the draft says; the record forbids calling 1c 'direction unchanged in four cells' (verify line 789). '两行都不高于外观基线' holds only under F (see line 13).
FIX(reviewer): 写法是“换成这种预测前端后，tune 上加性行高于调参门控行（四格、三种规则都是 6 / 0 / 0；cams11 full 在 GT 前端上分不出，这一格是类别变了）；调参门控行在四格都低于外观基线，加性行在三格不高于外观基线（F 下低于，重选后分不出）”。不能写成“关系仍在”或重复验证，也不能写成加性先验在预测前端上有收益。
VERDICT: Could not refute; the finding holds as a wording problem, with one of its two sub-claims overstated.

What I checked (own scripts C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l465.py and C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l465b.py; the second recomputes per-scene differences from reports/m4_pred_rows_m4-pred-v1.csv and matches reports/m4_pred_contrasts_m4-pred-v1.csv to 6 decimals):

1. sec16.md line 465 (hand-written; template reports/m4_pred_sec16_template.md line 188): "换成这种预测前端后，tune 上加性行仍高于调参门控行；在三格里两行都不高于外观基线".

2. "仍高于" - holds.
- Predicted front, 1c (em_bonus - em_gatea) is 大于, 6/0/0, in 12 of 12 (cell, rule). F values: cams11 full +0.010036, cams16 full +0.049356, cams11 plain +0.019851, cams16 plain +0.025077.
- GT front, cams11 full 1c is 分不出 under every rule: +0.003762 (4/0/2) under F and R1, -0.001178 (3/0/3) under R2. The contrasts csv transition column is 类别变了 for that cell in all three rules.
- So "仍" (still) is accurate in three cells only. The sentence is unqualified and is the wording recommended for the paper, so it reads as "kept in all four cells".
- That contradicts the draft's own lines 315 and 397 ("cams11 full ... 类别变了：从分不出到大于，不是与 GT 前端一致") and the verify record line 789 ("list cams11 full as a class change, and not call 1c 'direction unchanged in four cells'").

3. "在三格里两行都不高于外观基线 holds only under F" - partly overstated by the reviewer, but the draft text is still ambiguous.
- Gate row (1b) is 小于, 0/0/6, in 12 of 12 (cell, rule): no problem under any rule.
- Additive row (1a) in the three cells (cams11 full / cams11 plain / cams16 plain):
  - F: -0.014706 / -0.006102 / -0.008242, all 0/0/6, 小于.
  - R1: -0.000825 (3/0/3) / +0.000628 (3/0/3) / -0.000900 (4/0/2), all 分不出.
  - R2: +0.005006 (4/0/2) / +0.000067 (3/0/3) / +0.000208 (4/0/2), all 分不出.
- Read as a class statement ("not 大于"), "不高于" holds under all three rules (9 of 9 readings), consistent with line 12. Read literally by mean, it holds only under F: 4 of the 6 reselected means are positive. Verify record line 775 says the same ("literal only under F").
- Line 465 names no rule, so the reader cannot tell which reading is meant. Making it explicit is warranted; it is not a numeric error.

4. The reviewer's proposed replacement is numerically correct on every clause (1c 6/0/0 in 4 cells x 3 rules; gate below a01 in four cells; additive row 小于 under F and 分不出 after reselection in three cells; cams11 full GT side 分不出). I only tightened it: named the three cells, used the class vocabulary of line 12, and added "（事后）" per spec line 96.

Not checked: grid IDF1 values are taken as given from the csv files (nothing rerun). Line 13 of the draft has the same rule-free "两行都不高于外观基线" phrasing; I did not draft a fix for it because it is outside this finding.
FIX(final): Replace sec16.md line 465 (template reports/m4_pred_sec16_template.md line 188) with:

4. **1c（加性大于调参门控）可以写，但要和 1a、1b 并排。** 写法是“换成这种预测前端后，tune 上（事后）加性行高于调参门控行（四格、三种规则都是 6 / 0 / 0；cams11 full 在 GT 前端上分不出，这一格是类别变了，不是关系保持）；调参门控行在四格、三种规则下都低于外观基线，加性行在 cams16 full 以外的三格里三种规则下都不是‘大于’外观基线（F 下小于，重选后分不出）”。不能写成“关系仍在”或重复验证，也不能写成加性先验在预测前端上有收益。

## 29. L462 [imprecise] holds=True
QUOTE: 在这一种预测前端上，tune 给不出同样的读数：1a 在三格里三种规则下都不是“大于”，唯一不小于 0.010 的“大于”（cams16 full，F）在重选后变成小于 0.010 或“分不出”。
PROBLEM: The item is about two kinds of claim but gives evidence for 1a only, and 'tune 给不出同样的读数' is not accurate for claim 2. Contrasts csv, predicted front: in cams16 full the three competitor items are 大于 and at least 0.010 under F (+0.0121 / +0.0134 / +0.0126) and under R1 (+0.0103 / +0.0122 / +0.0112), i.e. form (a), with the multi-match note (cams16 mean bound 0.0203). cams16 plain: GT 大于, predicted 小于 under F and 分不出 under R1. The six cams11 items are 分不出 on the GT front already. The only-greater 1a cell is a full cell and lacks the multi-match note.
FIX(reviewer): 在这一种预测前端上，tune 的读数是：1a 在 cams11 full、cams11 plain、cams16 plain 三格里三种规则下都不是“大于”，唯一不小于 0.010 的“大于”（cams16 full，F；full 格，带多重匹配说明）在重选后变成小于 0.010（R1）或“分不出”（R2）。对手的三个对比只在 cams16 full 方向与 GT 前端相同、两边都不小于 0.010（F 和 R1；差 0.010 到 0.013，小于该相机集多重匹配上界的均值 0.020）；cams16 plain 在 GT 前端上是“大于”，在预测前端上 F 下“小于”、R1 下“分不出”；cams11 两格在 GT 前端上本来就“分不出”。
VERDICT: Could not refute; the reviewer's problem holds (severity "imprecise" is right). sec16.md line 462 names two claim classes but gives evidence for 1a only, and the blanket "tune 给不出同样的读数" omits that claim 2 is form (a) in cams16 full. The draft's own lines 317 and 398 already say so, so line 462 is also inconsistent with them.

Checked myself against reports/m4_pred_contrasts_m4-pred-v1.csv (front=pred), and recomputed em_bonus minus each competitor from reports/m4_pred_rows_m4-pred-v1.csv per-scene IDF1 (same means and win/loss counts):

- 1a (em − a01): the draft's 1a statement is correct.
  - cams11 full: F −0.0147 小于, R1 −0.0008 分不出, R2 +0.0050 分不出.
  - cams11 plain: F −0.0061 小于, R1 +0.0006 分不出, R2 +0.0001 分不出.
  - cams16 plain: F −0.0082 小于, R1 −0.0009 分不出, R2 +0.0002 分不出.
  - cams16 full: F +0.0161 大于 (6/0/0); R1 +0.00998 大于 with below_margin=True (5/0/1); R2 +0.0061 分不出 (4/0/2).
- Claim 2, cams16 full (2_cho / 2_lin_all / 2_lin_gt): transition is "同向，两种前端都不小于 0.010" in all six rows.
  - F: +0.0121 (5/0/1), +0.0134 (6/0/0), +0.0126 (5/0/1), all 大于, below_margin=False.
  - R1: +0.0103, +0.0122, +0.0112, all 6/0/0, 大于, below_margin=False.
  - GT front: +0.0237 / +0.0413 / +0.0437, 大于.
- Claim 2, cams16 plain: GT front 大于 (+0.0152 / +0.0214 / +0.0209, 6/0/0). Predicted F −0.0072 / −0.0078 / −0.0097, all 0/0/6 小于. Predicted R1 +0.0002 / −0.0005 / −0.0024, all 分不出.
- Claim 2, cams11 (both cells, three competitors): class_gt is 分不出 for all six items under F and R1.
- Multi-match bound (reports/m4_pred_frontend_m4-pred-v1.csv, multi_match_bound, six tune scenes): cams16 mean 0.0203 (range 0.0106 to 0.0309). The cams16 full differences of 0.010 to 0.013 are below that mean.
- cams16 full is a full cell, so the spec's scoring rule 4 requires the multi-match note; line 462 does not carry it.

Counter-argument considered: the next sentence ("也不能只挑 cams16 full 一格") hints at the cell, and across the four cells the predicted front indeed does not give the GT reading for claim 2. That makes the sentence incomplete rather than false, so "imprecise" fits.

One refinement to the proposed fix: "变成小于 0.010（R1）" can be misread as class "小于"; the R1 class is "大于" with the below-0.010 note, so the fix below says that explicitly and adds "tune" to the bound mean.

Not checked: nothing outside line 462 and the csv rows it depends on; nothing was rerun; no files in D:\cnt-exp were touched. Scripts: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l462.py, l462b.py and l462c.py in the same folder.
FIX(final): Replace the second sentence of line 462 (from "在这一种预测前端上，tune 给不出同样的读数：" through "……变成小于 0.010 或“分不出”。") with:

在这一种预测前端上，tune 的读数是：1a 在 cams11 full、cams11 plain、cams16 plain 三格里三种规则下都不是“大于”，唯一不小于 0.010 的“大于”（cams16 full，F；full 格，带多重匹配说明）在重选后，R1 下仍是“大于”但小于 0.010，R2 下“分不出”。对手的三个对比只在 cams16 full 方向与 GT 前端相同、两边都不小于 0.010（F 和 R1；差 0.010 到 0.013，小于该相机集多重匹配上界的 tune 均值 0.020，带同一条说明）；cams16 plain 在 GT 前端上是“大于”，在预测前端上 F 下“小于”、R1 下“分不出”；cams11 两格在 GT 前端上本来就“分不出”。

The first (bold) sentence and the last sentence of the item ("预测前端的结果作为局限如实放进论文，……也不能只挑 cams16 full 一格、1c、交接 F1 或 R2 的数。") stay unchanged.

## 30. L14 [wording] holds=True
QUOTE: 变化的原因没有分析，本实验的设计也分不开（16.8）。
PROBLEM: Internal contradiction with the bullet at line 11, which gives a cause introduced by '所以'. A reader cannot tell which part is explained. Computed: the F deficit of 1a is exactly decomposed by the threshold step (verify line 532); why the positive 1a difference is absent after re-picking, and why 1b is 小于 in 12 of 12, is not analysed.
FIX(reviewer): F 下互换的直接来源有计算（上一条：阈值高一格，只管本文的加性行）。重选后三格里 1a 的正差为什么没有了、1b 为什么在四格都是“小于”，没有分析，本实验的设计也分不开（16.8）。
VERDICT: Could not refute; the problem holds as a wording issue. The reviewer's proposed fix has two defects of its own, corrected in my fix.

WHAT THE DRAFT SAYS
- sec16.md line 11 (3rd summary bullet) gives a cause with "所以": "所以 F 下的“小于”主要是在 GT 前端上调出的阈值搬到这种前端后错了一格".
- Line 14 (6th bullet) then says without qualification: "变化的原因没有分析，本实验的设计也分不开（16.8）".
- The body does analyse part of the change: line 308 ("F 下这三格的负差基本等于本文这一行阈值高一格的代价（0.017 / 0.007 / 0.007）"), the equal-threshold table at lines 297-306, and line 28, which lists this as a reading written into the section.
- So both halves of line 14 are too broad. "没有分析" is false for the F swaps. "设计也分不开" is false for the threshold step, which R1 and the equal-threshold column do separate.
- 16.8 (lines 472, 479-483) shows the intended scope is the residual: why the GT-front relation is not recovered. Line 14 does not say that.

WHAT I RECOMPUTED (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l14.py, from the contrasts, rows and grid csv; tune scenes only)
- Threshold step for 1a, predicted front, grid means over 6 tune scenes:
  - cams11 full: F -0.014706 = R1 -0.000825 - em_bonus step 0.017100 + a01 step 0.003219.
  - cams11 plain: F -0.006102 = +0.000628 - 0.006730.
  - cams16 plain: F -0.008242 = -0.000900 - 0.007342.
  - These match verify line 532 (differences only in the 6th decimal). R1 picks are identical in 6 of 6 folds.
- The 8 F swaps (GT 大于 to predicted 小于): 6 have em_bonus as row A (1a in three cells; cams16 plain 2_cho / 2_lin_all / 2_lin_gt) and 2 are 3a in the plain cells.
  - The six read 分不出 under R1. For the three cams16 plain claim-2 items, F minus R1 is -0.007343 / -0.007343 / -0.007342, which is em_bonus's own step.
  - The two 3a items stay 小于 under R1 (-0.002351 and -0.002339, both 1/0/5), so the threshold step does not account for them.
- 1a after re-picking, three cells: R1 -0.000825 (3/0/3), +0.000628 (3/0/3), -0.000900 (4/0/2); R2 +0.005006 (4/0/2), +0.000067 (3/0/3), +0.000208 (4/0/2). All are 分不出. The GT front is 大于 in these cells under all three rules.
- 1b on the predicted front: 小于 with 0/0/6 in 12 of 12 (cell, rule) readings, means -0.0247 to -0.0483. On the GT front under F only cams11 plain is 小于 (-0.0211, 1/0/5); the other three are 分不出.
- No sentence in the draft analyses why 1b is 小于 (lines 314 and 397 only state it). Line 472 says the design cannot separate "拓扑学差了 / 关联难了 / 取值不合适了".

DEFECTS IN THE REVIEWER'S PROPOSED FIX
1. "上一条" points to the wrong bullet. The bullet immediately above line 14 is line 13 (1c). The threshold bullet is line 11, the 3rd of the six.
2. "1b" is not defined anywhere in the summary (lines 9-13 introduce only 1a and 1c), so it has to be spelled out as 调参门控 − A01.
Smaller point: "只管本文的加性行" is correct (6 of 8) but cryptic; my fix states the 6 / 2 split.

NOT CHECKED
- Line 466 carries the same unqualified "原因没有分析（16.8）", two items after line 463 gives the threshold reading. It has the same ambiguity; I did not draft a fix for it.
- The feature-level number behind why the threshold is off by one step (cosine about 0.03 lower, 核查另算) was not recomputed.
- Nothing was rerun, no image was opened, and no file in D:\cnt-exp was written.
FIX(final): Replace line 14 of sec16.md (the same sentence in reports/m4_pred_sec16_template.md) with:

- F 下的 8 项互换里，本文这一行的 6 项的直接来源算过了（第 3 条和 16.4：冻结阈值高一格）；oracle 加性的 2 项不是阈值那一格。重选之后 1a 在那三格为什么不再是“大于”，调参门控 − A01（1b）为什么在四格、三种规则下都是“小于”（GT 前端 F 下只有一格是），没有分析，本实验的设计也分不开（16.8）。

## 31. L400 [imprecise] holds=True
QUOTE: **3b。** R2 下四格都是“小于”（−0.014 / −0.017 / −0.004 / −0.005；两个 plain 格小于 0.010）。
PROBLEM: R1 for 3b is missing from 16.5, although the R1 table shows it and it contains a 小于 -> 大于 swap. Contrasts csv, predicted front, R1: cams11 full -0.0050 (3/0/3, 分不出), cams16 full -0.0126 (1/0/5, 小于), cams11 plain +0.0030 (5/0/1, 大于, below 0.010; GT 小于 -0.0281), cams16 plain +0.0014 (5/0/1, 大于, below 0.010). The record (verify lines 119, 124) requires these plain 3a / 3b switches to be read as sign counts on differences of 1e-4 to 1e-3 (cams11 plain 3b: s18 = +0.000505).
FIX(reviewer): **3b。** R1 下：cams11 full“分不出”（−0.005，3 / 0 / 3），cams16 full“小于”（−0.013，1 / 0 / 5），两个 plain 格是“大于”但小于 0.010（+0.003 / +0.001，都是 5 / 0 / 1）；cams11 plain 在 GT 前端上是“小于”，所以这一格在 R1 下是由“小于”到“大于”的互换。这两个 plain 格和 3a 的两个 plain 格一样，类别是在 0.001 到 0.003 的均值上数符号数出来的（cams11 plain 有一个场景的差是 +0.0005），不读成方向变了。R2 下四格都是“小于”（−0.014 / −0.017 / −0.004 / −0.005；两个 plain 格小于 0.010）。
VERDICT: Could not refute; the finding holds.

What I checked (script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l400_3b.py, reading reports/m4_pred_contrasts_m4-pred-v1.csv; means and sign counts recomputed from the six per-scene columns and equal to the file's diff_tune / wzl):

1. sec16.md line 400 is the only 3b bullet in 16.5 and gives R2 only: "R2 下四格都是“小于”（−0.014 / −0.017 / −0.004 / −0.005；两个 plain 格小于 0.010）". The R2 numbers are right (−0.013941 0/0/6, −0.016503 0/0/6, −0.004299 1/0/5, −0.004900 1/0/5). The only other prose on 3b is line 319 (16.4), which is F only. No prose anywhere gives 3b under R1.

2. Predicted front, 3b, R1 (contrasts csv):
- cams11 full −0.004996, 3/0/3, 分不出 (GT −0.077632, 0/0/6, 小于; 类别变了)
- cams16 full −0.012646, 1/0/5, 小于, not below 0.010 (GT −0.013804, 0/0/6, 小于)
- cams11 plain +0.002979, 5/0/1, 大于, below 0.010 (GT −0.028095, 0/0/6, 小于, not below) -> a 小于 -> 大于 swap; scene differences +0.003050 +0.005724 +0.009841 −0.005012 +0.000505 (s18) +0.003767
- cams16 plain +0.001439, 5/0/1, 大于, below 0.010 (GT −0.000905, 2/0/4, 分不出)
These match the draft's own R1 table (lines 336, 345, 354, 363) and the reviewer's figures.

3. For comparison, predicted F is 小于 (−0.019467) / 小于, below 0.010 (−0.009398) / 分不出 (−0.000804, 3/0/3) / 小于, below 0.010 (−0.005904, 0/0/6). So 3b differs across the three rules in three cells (cams11 full, cams11 plain, cams16 plain); in cams16 plain the predicted class itself goes 小于 (F) -> 大于 (R1) -> 小于 (R2). Line 323 of the draft and spec line 97 both say inconsistent rules are written side by side without picking; the neighbouring bullets (1a, 2, 3a, 参照) do give R1. Reporting only R2, the one rule where all four cells agree, is a selective reading.

4. Verify record: line 119 lists the R1 switches as cams11 plain 3a, cams11 plain 3b (小于 -> 大于), cams16 plain 3a; lines 123-124 give cams11 plain 3b R1 = 大于 at 5/0/1 with s18 = +0.000505 and say the 3a / 3b plain switches are to be read as sign counts on differences of 1e-4 to 1e-3, "not as direction changes of substance".

5. Checks on the reviewer's proposed text: all numbers are correct. "0.001 到 0.003 的均值" covers the four R1 plain means (3b +0.002979 / +0.001439; 3a −0.002351 / −0.002339). Two adjustments in my version: (a) spec line 11 defines "与预期相反" for F only, and line 241 says of the 8 F items "没有反方向的", so the bullet should say that this R1 swap is not one of those 8, otherwise the two statements read as contradictory; (b) "不读成方向变了" is stronger than the record's "of substance", so I use "不读成实质的方向变化". I also added the F classes so the three rules really are side by side.

Not checked: the grid rows behind the contrasts csv (the verify record reports 272/272 contrasts reproduced; I did not redo that), and why R1 flips the plain cells (threshold picks per fold). No repository file was touched.
FIX(final): Replace line 400 with:

- **3b。** R1 下：cams11 full“分不出”（−0.005，3 / 0 / 3；F 下是“小于”），cams16 full“小于”（−0.013，1 / 0 / 5；F 下也是“小于”，−0.009），两个 plain 格是“大于”但均值小于 0.010（+0.003 / +0.001，都是 5 / 0 / 1；F 下分别是“分不出”和“小于”）。cams11 plain 在 GT 前端上是“小于”（−0.028，0 / 0 / 6），所以这一格在 R1 下是由“小于”到“大于”的互换；规格里“与预期相反”只按 F 定义，它不在 16.4 的 8 项里。这两个 plain 格与 R1 下 3a 的两个 plain 格一样，类别是在绝对值 0.001 到 0.003 的均值上数符号数出来的（cams11 plain 的 5 个正差里最小的是 s18 的 +0.0005），不读成实质的方向变化。R2 下四格都是“小于”（−0.014 / −0.017 / −0.004 / −0.005；两个 plain 格小于 0.010）。

The same change goes into reports/m4_pred_sec16_template.md line 161 (the R2 placeholders there stay as they are; the R1 and F numbers can use the existing placeholder form, e.g. {c|cams11_full.3b.R1|diff_tune}, {c|cams11_plain.3b.R1|wzl:w}).

## 32. L396 (also 213, 225, 249, 317, 332, 350) [imprecise] holds=True
QUOTE: R1 归类表里“同向且两边都不小于 0.010”的 11 项和“同向但预测前端小于 0.010”的 1 项，各有一项压在这条线上。 / （−0.007 / −0.008 / −0.010，都小于 0.010）
PROBLEM: The record's list of near-line values (verify lines 946-950) is only partly carried over. Still printed as ±0.010 next to a 小于 0.010 note without comment: predicted cams16 plain 2_lin_gt F = -0.009726 (lines 225, 249, 317; line 317 reads as a contradiction), GT cams11 plain ref F = +0.009531 and R1 = +0.009777 (lines 213, 350). GT cams11 full ref R1 = -0.010030 (line 332) is on the other side by 3e-5. Predicted cams11 plain 2_lin_gt F = -0.010349 carries no note. All values from the contrasts csv.
FIX(reviewer): Line 317: （−0.0072 / −0.0078 / −0.0097，都小于 0.010）. Append to line 396: F 下 cams16 plain 的“本文 − Lin(gt) 加性”是 −0.00973（表里印成 −0.010，带“小于 0.010”），cams11 plain 的同一项是 −0.01035（不带）。GT 前端一侧：cams11 plain 的参照在 F 和 R1 下是 +0.00953 / +0.00978（表里印成 +0.010，带“小于 0.010”），cams11 full 的参照在 R1 下是 −0.01003（不带）。这几项的加注都取决于第五位小数。
VERDICT: Could not refute. Every value was recomputed from reports/m4_pred_contrasts_m4-pred-v1.csv (scripts: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\nearline.py and vals.py).

Values that print as ±0.010 at three decimals (8 rows in the whole csv, all primary):
- pred cams16 plain 2_lin_gt F = -0.0097261, 0/0/6, below_margin True. sec16.md lines 225 and 249 print "−0.010（0 / 0 / 6）| 小于（小于 0.010）"; line 317 prints "（−0.007 / −0.008 / −0.010，都小于 0.010）". Reads as a contradiction; not explained anywhere.
- pred cams11 plain 2_lin_gt F = -0.0103485, below_margin False. Line 216 prints "−0.010 | 小于" with no note, nine rows above the same printed number with a note.
- GT cams11 plain ref F = +0.0095314 and R1 = +0.0097768, both below_margin True. Lines 213 and 350 print "+0.010（6 / 0 / 0）| 大于（小于 0.010）".
- GT cams11 full ref R1 = -0.0100298, below_margin False. Line 332 prints "−0.010（1 / 0 / 5）| 小于", no note.
- Already handled in the draft: pred cams11 full 1c F = +0.0100358 (lines 75, 315), pred cams16 full 1a R1 = +0.0099829 and pred cams16 full 2_cho R1 = +0.0102830 (lines 395, 396).

The only five-decimal values in sec16.md are 0.01004, 0.00988, 0.00998, 0.00002, 0.01028 (grep). No sentence says tables are rounded to three decimals while the note uses the unrounded mean (line 38 only names the generator). So the verify record's list (lines 946-950) is only partly carried over, as reported. Record line 950 asks for five decimals or a mark on all of them.

Line 396's existing sentence is itself correct: in the R1 table the 11 "both not below" items contain exactly one near-line item (2_cho cams16 full) and the 1 "predicted below" item is 1a cams16 full.

Two corrections to the reviewer's proposed fix:
1. "这几项的加注都取决于第五位小数" is wrong. Only -0.01003 needs the fifth decimal; -0.00973, -0.01035, +0.00953, +0.00978 are decided at the fourth.
2. It omits that the single R1 item in the third category "同向，GT 前端已小于 0.010" (cams11 plain ref, GT +0.00978) is also on the line; at 0.010 or above it would move to the 11.

No count or class in the draft is wrong; severity "imprecise" is right. One dependency worth knowing: cams16 plain 2_lin_gt is one of the 8 swaps, so "8 项里 7 项的均值小于 0.010" (lines 11, 293) rests on -0.00973.

Not checked: the flag code in reports/m4_pred_analysis.py (only that csv flags agree with the unrounded values); that the :5 placeholder renders as I assume (inferred from f(v, d) in reports/m4_pred_sec16.py and its use on template lines 138, 156, 157). The fix must go into the template, otherwise regeneration overwrites it.
FIX(final): Edit reports/m4_pred_sec16_template.md (sec16.md is generated from it).

(1) sec16.md line 317 (template line 140). Replace
（−0.007 / −0.008 / −0.010，都小于 0.010）
with
（−0.007 / −0.008 / −0.010，都小于 0.010；第三项未取整是 −0.00973）
Template form: after the third placeholder write "，都小于 0.010；第三项未取整是 {c|cams16_plain.2_lin_gt.F|diff_tune:5}）".

(2) sec16.md line 396 (template line 157). Keep the existing text and append:
F 下 cams16 plain 的“本文 − Lin(gt) 加性”是 −0.00973（表里印成 −0.010，带“小于 0.010”），cams11 plain 的同一项是 −0.01035（同样印成 −0.010，不带）。GT 前端一侧：cams11 plain 的参照在 F 和 R1 下是 +0.00953 / +0.00978（表里印成 +0.010，带“小于 0.010”；F 和 R1 归类表里“同向但 GT 前端已小于 0.010”的 1 项就是它），cams11 full 的参照在 R1 下是 −0.01003（印成 −0.010，不带）。表里的数取三位小数，加注按未取整的均值判，所以这几项印出来相同而加注不同。
Template placeholders for the five numbers, in order: {c|cams16_plain.2_lin_gt.F|diff_tune:5}, {c|cams11_plain.2_lin_gt.F|diff_tune:5}, {c|cams11_plain.ref.F|diff_tune_gt:5}, {c|cams11_plain.ref.R1|diff_tune_gt:5}, {c|cams11_full.ref.R1|diff_tune_gt:5}.

Do not use the reviewer's closing sentence “这几项的加注都取决于第五位小数”: only −0.01003 depends on the fifth decimal.

Lines 213, 216, 225, 249, 332, 350 (generated table cells) stay as they are; the appended sentence covers them.

## 33. L309 (addition after it) [imprecise] holds=True
QUOTE: 对它们起作用的是冻结的 λ，不是阈值那一格。
PROBLEM: The equal-threshold column exists for the predicted front only, so '阈值错了一格' reads as a pure transfer effect. Same computation on the GT front (grid, check16/c1.py): in 6 of the 8 swaps the GT 大于 also becomes 分不出 when row A is put at row B's frozen threshold: cams11 plain 1a -0.0054 (3/0/3), cams16 plain 1a +0.0085 (4/0/2), cams16 plain 2_cho / 2_lin_all / 2_lin_gt +0.0024 / +0.0085 / +0.0081 (these five are in verify line 546), cams11 plain 3a +0.0103 (3/0/3). Still 大于: cams11 full 1a +0.0132 (5/0/1), cams16 plain 3a +0.0152 (5/0/1). The last three values are my own computation and are not in the verification record.
FIX(reviewer): Add a bullet: 同样的取齐放到 GT 前端上：8 项互换里有 6 项，GT 前端的“大于”也变成“分不出”（cams11 plain 1a −0.005；cams16 plain 1a +0.008、三个对手 +0.002 / +0.009 / +0.008；cams11 plain 3a +0.010，3 / 0 / 3），仍是“大于”的只有 cams11 full 1a（+0.013，5 / 0 / 1）和 cams16 plain 3a（+0.015，5 / 0 / 1）。GT 前端上这些“大于”本身就含着各行各自调出的阈值；取齐只用来说明预测前端 F 下的负差从哪来，不是把两种前端放回可比的位置。（前五个数核查另算；后三个数要么由分析脚本补算，要么删去。）
VERDICT: Not refuted. I recomputed all eight swaps on both fronts from reports/m4_pred_grid_m4-pred-v1.csv with frozen picks from reports/m4_pred_rows_m4-pred-v1.csv (rule F). Script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l309gt.py. It reproduces the rows-csv tune means to 1e-12 and finds the same 8 swaps as the contrasts csv.

**GT front, row A at row B's frozen threshold, lam unchanged (my values):**

| Cell | Contrast | GT under F | GT at equal threshold | Class |
|---|---|---|---|---|
| cams11 full | 1a | +0.025745 (5/0/1) | +0.013204 (5/0/1) | 大于 |
| cams11 plain | 1a | +0.002560 (5/0/1) | -0.005395 (3/0/3) | 分不出 |
| cams11 plain | 3a | +0.030654 (6/0/0) | +0.010294 (3/0/3) | 分不出 |
| cams16 plain | 1a | +0.021328 (6/0/0) | +0.008450 (4/0/2) | 分不出 |
| cams16 plain | 2_cho | +0.015238 (6/0/0) | +0.002359 (3/0/3) | 分不出 |
| cams16 plain | 2_lin_all | +0.021424 (6/0/0) | +0.008546 (4/0/2) | 分不出 |
| cams16 plain | 2_lin_gt | +0.020934 (6/0/0) | +0.008056 (4/0/2) | 分不出 |
| cams16 plain | 3a | +0.022233 (6/0/0) | +0.015150 (5/0/1) | 大于 |

So 6 of 8 GT "大于" become "分不出" and 2 stay "大于", exactly as the reviewer reported. Five of the values match reports/m4_pred_verify_20261117.md line 546; the other three (cams11 full 1a, cams11 plain 3a, cams16 plain 3a) are not in that record.

**Why it is a real gap in the draft:**
- sec16.md lines 295-309 give the equal-threshold column for the predicted front only. The generator's `at()` (reports/m4_pred_sec16.py line 132) reads only the predicted grid.
- Lines 11 and 463 frame the F "小于" as "在 GT 前端上调出的阈值搬到这种前端后错了一格".
- Nothing in the draft says the GT-side "大于" of these contrasts hinges on the same one-step offset. I grepped sec16.md for 取齐 / 高一格 / 各自 next to "GT 前端" and found nothing.
- A reader therefore compares "GT 大于" with "预测前端取齐后分不出" as if the GT side were threshold-robust. Severity "imprecise" is right: no stated number is wrong, context is missing.

**One thing the fix must make explicit: the direction of the equalisation.** In the other direction (row B raised to row A's threshold), my computation gives "大于" for all 8 on the GT front (+0.019 to +0.047, all 6/0/0) and also for all 8 on the predicted front (+0.004 to +0.026, 5/0/1 or 6/0/0). So "取齐后分不出" holds only for "前一行取后一行的阈值", on either front. The draft's table header already says this for the predicted column; the new bullet should say it too. The reverse-direction numbers are my own and are not in the verification record; I left them out of the fix.

**Provenance:** the five values in verify line 546 can be marked 核查另算. The three others must either be computed by reports/m4_pred_sec16.py (same `at()` pattern on the GT rows of the grid, which would let all eight come from the csv) or be dropped.

Not checked: whether lines 11 and 463 need matching rewording, and I did not rerun the reviewer's check16/c1.py. Nothing in D:\cnt-exp was modified.
FIX(final): Insert as a new bullet after line 309 of sec16.md (template reports/m4_pred_sec16_template.md, after line 132):

- 同样的取齐（前一行取后一行的冻结阈值，λ 不变）放到 GT 前端上：8 项互换里有 6 项，GT 前端的“大于”也变成“分不出”：cams11 plain 1a −0.005（3 / 0 / 3）；cams16 plain 1a +0.008（4 / 0 / 2），三个对手 +0.002（3 / 0 / 3）/ +0.009（4 / 0 / 2）/ +0.008（4 / 0 / 2）；cams11 plain 3a +0.010（3 / 0 / 3）。仍是“大于”的只有 cams11 full 1a（+0.013，5 / 0 / 1）和 cams16 plain 3a（+0.015，5 / 0 / 1）。GT 前端上这些“大于”本身就含着各行各自调出的阈值，这样取齐只动前一行；取齐只用来说明预测前端 F 下的负差从哪来，不是把两种前端放回可比的位置。

Provenance for the author (not part of the bullet): cams11 plain 1a, cams16 plain 1a and the three cams16 plain competitor values are in reports/m4_pred_verify_20261117.md line 546 and can be marked 核查另算. cams11 plain 3a, cams11 full 1a and cams16 plain 3a are not in the verification record: either compute them in reports/m4_pred_sec16.py (the existing at() pattern on the GT-front rows of the grid, which would let all eight be generated from the csv), or delete those three and keep only the five.

## 34. L475 [imprecise] holds=True
QUOTE: oracle 拓扑在预测前端上有 12% 到 17% 的转移是进入一条与同身份另一条轨迹重叠的轨迹段（GT 前端是 0；核查另算）；full 设定下它的转移里很大一部分是同相机内跟踪中断造成的。3a、3b、参照三个对比含这一项。
PROBLEM: (1) '很大一部分' is stronger than the record: front-end breaks are 47.3% of oracle transitions on cams11 but 22.0% on cams16, and the record says 'largely same-camera applies to cams11 only' (verify line 295). (2) The record's size of the effect on the topology is missing: 36/420, 43/239, 23/237, 18/143 edges of fold s13 exist only through these transitions, 9% to 18% (verify lines 229-238, 265). (3) The one-line note the record asks for on 2_lin_gt (adjacency practically unchanged, at most 2 pairs per fold; verify lines 266, 271) is missing. (4) The first clause is hard to parse.
FIX(reviewer): oracle 拓扑在预测前端上有 12% 到 17% 的转移，终点是这样一条轨迹段：它开始时，同一相机里映射到同一身份的另一条轨迹段还没有结束，人并没有新进入画面（GT 前端是 0；核查另算）。留出 s13 的一折里，oracle 拓扑有 9% 到 18% 的边只靠这类转移才存在（核查另算）。full 设定下，转移里由同相机内跟踪中断造成的在 cams11 约占 47%，是最大的一类，在 cams16 约占 22%（核查另算，一折）。3a、3b、参照三个对比含这一项；Lin(gt) 的相机邻接几乎不受影响（每折至多变 2 对），“本文 − Lin(gt) 加性”不含这一项。对 IDF1 的影响没有测。
VERDICT: Could not refute; all four parts hold at severity "imprecise" (no number in line 475 is wrong; it is an over-broad qualifier plus two omissions). The proposed fix needs three small corrections, built into the corrected text.

Checked myself (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l475.py; sources: reports/m4_pred_verify_20261117.md, reports/m4_pred_grid_m4-pred-v1.csv, and the earlier check's stored outputs phantom_check.out, phantom_check2.out, oracle_same_cam_*.csv under scratchpad\verify_pred\skeptic):

(1) sec16.md line 475, "full 设定下它的转移里很大一部分是同相机内跟踪中断造成的" is unqualified by camera set. Fold s13, full, predicted front: front-end breaks are 2959/6252 = 47.3% (cams11) and 2612/11870 = 22.0% (cams16); same-camera transitions overall are 64.4% and 27.6%. Verify line 295 says "largely same-camera applies to cams11 only" (also line 290 point 3a). Line 475 is the only place in the draft that makes this statement (grep for 跟踪中断 / 断点), so the narrowing is missing. Holds.

(2) The topology effect size is absent from the draft (grep for 只靠 / 9% 到 18%: no hit). Verify lines 229-238 and 265 give 36/420, 43/239, 23/237, 18/143 lost edges and call the effect "material". I computed 8.57%, 17.99%, 9.70%, 12.59%, so "9% 到 18%" is right. The grid's n_edges for the oracle rows, scene s13, predicted front, are 420 / 239 / 237 / 143 (cams16 full, cams16 plain, cams11 full, cams11 plain), matching the denominators. Holds as an omission. Verify line 271 only requires naming the mechanism, so this is an addition, not a contradiction.

(3) No note on Lin(gt) adjacency exists anywhere in the draft (grep for 邻接: no hit), while verify line 271 asks for a one-line note. phantom_check2.out section b: fold s13 has 0 pairs changed in both camera sets; the other tune folds have at most 1 lost + 1 gained; s01 cams11 has 2 lost of 35. So "每折至多变 2 对" is right. Holds.

(4) Wording: the clause "进入一条与同身份另一条轨迹重叠的轨迹段" omits "same camera" and that the overlap is at the start of the destination tracklet (verify line 261). Parseable but ambiguous. Holds weakly.

The 12% to 17% range itself is correct: over the 7 histories it is 0.1515-0.1653 (full) and 0.1244-0.1433 (plain), recomputed from the counts in phantom_check.out.

Corrections to the proposed fix:
(a) "“本文 − Lin(gt) 加性”不含这一项" is too absolute. The adjacency does change by 1-2 camera pairs in 12 of the 14 (history, camera set) cases; only fold s13 (both sets) is unchanged... and cams16 s18. Say "几乎不受影响".
(b) "人并没有新进入画面" is 1828/1829, 551/552, 975/975, 273/273 (verify line 223), i.e. at least 99.8%, not all. Say "几乎都".
(c) "是最大的一类" is true for fold s13 (47.3% vs cross-camera 35.6% vs re-entry 17.1%) but does not generalise: in the stored fold-s18 output, cams11 breaks are 40.2% against cross-camera 40.2% (2315 vs 2314 of 5753). Those other-fold shares are not in the verify record, so the draft cannot cite them. Replace the superlative with the fold-s13 comparison number that is in the record (cross-camera 35.6%).

Also note that "这一项" becomes ambiguous once the bullet names two mechanisms; the Lin(gt) note is supported by the record only for the first one.

Not checked: I did not recompute the transitions from the tracklet files. The counts are taken from the verify record and the earlier check's stored outputs (which agree with each other); I only redid the ratios and the grid n_edges cross-check. Effect on IDF1 is unmeasured in the record as well.
FIX(final): Replace line 475 of sec16.md with:

- oracle 拓扑在预测前端上有 12% 到 17% 的转移，终点是这样一条轨迹段：它开始时，同一相机里映射到同一身份的另一条轨迹段还没有结束；按真值，这个人几乎都早已在该相机里，并不是新进入（GT 前端是 0；核查另算）。留出 s13 的一折里，oracle 拓扑有 9% 到 18% 的边只靠这类转移才存在（核查另算）。full 设定下，这一折的 oracle 转移里由同相机内跟踪中断造成的在 cams11 约占 47%（跨相机转移约 36%），在 cams16 约占 22%（核查另算）。3a、3b、参照三个对比含这两项，后一项只在 full。Lin(gt) 的相机邻接几乎不受前一项影响（每折至多变 2 对相机，s13 一折不变；核查另算），“本文 − Lin(gt) 加性”只需这一句说明。这两项对 IDF1 的影响没有测。

## 35. L170 [imprecise] holds=True
QUOTE: cams16 full 里，本文多 211 个连接，其中相邻跨相机对净多 11 对。
PROBLEM: Stated without the record's correction that the 211 / 11 split does not locate the cams16 full 1a difference (verify lines 667, 685): with same-camera links only, 本文 − A01 is +0.0008 (3 of 6 scenes positive); with cross-camera links only, -0.0004 (2 of 6). A reader will infer that the +0.016 comes from same-camera links. Line 481 lists the cell as unexplained but does not give this.
FIX(reviewer): Append: 这一格 1a 的 +0.016 落不到哪一部分上：只留同相机连接时本文 − 外观基线是 +0.0008（6 个场景里 3 个为正），只留跨相机连接时是 −0.0004（2 个为正），两部分合在一起才有（核查另算）。
VERDICT: Could not refute. The sentence at sec16.md line 170 is numerically right but drops correction 3 of the verification record, and nothing else in the draft supplies it.

What I checked (script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l170.py):

1. The 211 / 11 figures are correct. From reports/m4_pred_grid_m4-pred-v1.csv (pred, cams16, full, a01 at 0.85 vs em_bonus at h 0.1 / 0.85, six tune scenes): links (n_tracklets - n_ids) differ by +211.17 per scene and n_pred_pairs by +11.33 (per scene -8, +44, +10, +40, -8, -10). reports/m4_pred_rows_m4-pred-v1.csv gives the same: 2691.83 -> 2903.00 links, 933.00 -> 944.33 cross pairs.

2. The 1a difference is +0.016126 (6/0/0, class 大于) under F in reports/m4_pred_contrasts_m4-pred-v1.csv; the draft prints +0.016 at lines 201, 301 and 313.

3. The record does carry the correction. reports/m4_pred_verify_20261117.md line 667: "The 211 / 11 sentence does not locate the cams16 full 1a difference", with +0.0008 (3 of 6) same-camera only and -0.0004 (2 of 6) cross-camera only. Line 685, the CORRECTED text, repeats it: "The difference is not located in either part".

4. The two numbers match the verifier's stored per-scene output (scratchpad\verify_pred\skeptic\fm_decomp.csv, cams16 full, em_bonus - a01):
   - same-camera links only: mean +0.00084; per scene +0.00181, -0.00383, +0.00133, -0.00167, -0.00259, +0.01001 (3 positive, 3 negative)
   - cross-camera links only: mean -0.00038; per scene +0.00019, -0.00041, -0.00553, +0.01198, -0.00106, -0.00748 (2 positive, 4 negative)
   - all links: mean +0.01613, 6 positive; idf1_all in that file equals the grid idf1 exactly for both rows in all six scenes
   I did not rerun the decomposition itself (it needs the association re-run on identities); these numbers are 核查另算 and I only re-derived the means and counts from the stored csv.

5. The draft has the caveat nowhere. Searching sec16.md for 0.0008, 0.0004, 落不到 and 同相机连接 finds only lines 168-170, 466 and 481. Line 481 lists the cams16 / cams11 direction difference as unexplained without this result.

6. The misreading is the natural one. Line 170 follows line 168 (most links are same-camera) and leads into line 171 ("所以...不能写成跨相机关联的结果"). 200 of the 211 extra links are same-camera (fm_decomp: +199.83), so a reader will attribute the +0.016 to them, which the split contradicts (+0.0008). Line 171's own conclusion still stands (cross-only is -0.0004).

The reviewer's proposed sentence is numerically accurate; my version adds "IDF1" and the scope (frozen values, tune mean).

Related, not part of the reported issue: line 466 lists "分开算同相机连接和跨相机连接各自对 IDF1 的贡献" as needing a new version with stored predicted ids. Once the fix is in, that reads as contradictory, because the verification already did this split for 外观基线 and 本文 at the frozen values. A qualifier there would resolve it, e.g. "(核查只对外观基线和本文两行在冻结取值处另算过)".

Not checked: other rows, s01, and R1/R2 picks (the record says the split covers a01 and em_bonus at frozen values only).
FIX(final): Replace line 170 of sec16.md (make the change in reports/m4_pred_sec16_template.md, since the draft is generated from it) with:

  - cams11 full 里，本文比外观基线每个场景多 34 个连接，相邻跨相机对却少 197 对（131 对 328）。cams16 full 里，本文多 211 个连接，其中相邻跨相机对净多 11 对。但这一格 1a 的 +0.016 落不到哪一部分上：只留同相机连接时，本文 − 外观基线的 IDF1 差是 +0.0008（6 个场景里 3 个为正），只留跨相机连接时是 −0.0004（2 个为正），两部分合在一起才有 +0.016（核查另算，冻结取值，tune 均值）。

## 36. L168 [imprecise] holds=True
QUOTE: **full 设定下，预测前端的连接多数是同一相机内的连接。**
PROBLEM: Not true for every row. rows csv, F, full, predicted front, 1 − cross_pairs / links: cams11 0.645 to 0.918; cams16 0.471 (oracle 拓扑 + 未调门控, 2835 / 1500 in the draft's own table) to 0.743. Verify line 679 gives the same range.
FIX(reviewer): **full 设定下，预测前端各行的连接多数是同一相机内的连接（cams11 各行 64% 到 92%；cams16 各行 47% 到 74%，只有 oracle 拓扑 + 未调门控一行不到一半）。**
VERDICT: Could not refute; the reviewer's numbers reproduce exactly. Own computation (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l168.py) on reports/m4_pred_rows_m4-pred-v1.csv, front=pred, setting=full, rule=F, share = 1 - cross_pairs_tune / links_tune, 11 rows per camera set (same 11 rows as the draft's full tables, lines 94-122):
- cams11: min 0.6445 (chow_bonus, 1591.7 / 565.8), max 0.9175 (em_gatea, 1540.0 / 127.0); 0 of 11 rows below 0.5.
- cams16: min 0.4708 (oracle_gate, 2835.0 / 1500.2), max 0.7431 (em_gatea, 2514.3 / 645.8); 1 of 11 rows below 0.5. Next lowest is chow_bonus 0.5511.
- oracle_gate is labelled 'oracle 拓扑 + 未调门控' in reports/m4_pred_sec16.py (RN dict, line 27), and the draft's own cams16 full table (sec16.md line 120) shows 2835 links / 1500 cross pairs for that row, so the bold sentence at line 168 is contradicted by a row 48 lines above it.
- The earlier verification record agrees: reports/m4_pred_verify_20261117.md line 672 ('Not every predicted full row is majority same-camera: cams16 oracle_gate is 47.1%') and line 679 (64% to 92% in cams11, 47% (oracle_gate) to 74% in cams16).
- The a01 / em_bonus shares in the rest of line 168 are correct (0.7802, 0.9140, 0.6534, 0.6747 -> 78 / 91 / 65 / 67%).
So the unqualified bold sentence is over-general by one row out of 22: imprecise, not wrong in substance. Severity 'imprecise' is right.

Two adjustments to the reviewer's proposed fix (both small):
1. '各行的连接多数是…' followed by '只有…一行不到一半' contradicts itself inside one sentence; say 22 行里 21 行.
2. The ranges are for the frozen values (F) only. Under R1 (same csv, my computation) cams16 has two rows below one half: oracle_gate 0.4585 and chow_bonus 0.4833 (cams11 unchanged, 0.6445 to 0.9175). The bold sentence should therefore carry the '冻结取值（F）' scope, which the draft currently puts only on the following sentence.

Not checked: per-scene shares (only the tune-mean columns links_tune / cross_pairs_tune were used, i.e. ratio of means); s01; I did not recompute links or cross pairs from raw run outputs, only from the rows csv.
FIX(final): Replace the bold sentence at line 168 of sec16.md (and the same sentence in reports/m4_pred_sec16_template.md) with:

**full 设定下，冻结取值（F）处预测前端 22 行里有 21 行的连接多数是同一相机内的连接（tune 均值；cams11 各行 64% 到 92%，cams16 各行 47% 到 74%，只有 cams16 的 oracle 拓扑 + 未调门控一行不到一半）。**

The rest of line 168 ('连接数减去相邻跨相机对就是…' onward) stays unchanged.

## 37. L455 [imprecise] holds=True
QUOTE: 它与 IDF1 的差在三格符号相反，只在 F 下如此（R1、R2 下那三格的 IDF1 差是“分不出”）。
PROBLEM: '只在 F 下如此' is not literally true of the signs: under R1 the IDF1 means in cams11 full and cams16 plain are still negative (-0.0008, -0.0009) while the hand-off differences are positive (+0.067, +0.028; contrasts csv). What changes is the class, not the sign.
FIX(reviewer): 它与 IDF1 的差在三格符号相反；IDF1 一侧只有 F 下是“小于”，R1、R2 下那三格的 IDF1 差是“分不出”（均值 −0.001 到 +0.005），三种规则下交接 F1 的差都为正。
VERDICT: Could not refute. sec16.md line 455: "它与 IDF1 的差在三格符号相反，只在 F 下如此（R1、R2 下那三格的 IDF1 差是“分不出”）。"

Values for contrast 1a (em_bonus − a01), front=pred, from reports/m4_pred_contrasts_m4-pred-v1.csv (diff_tune recomputed as the mean of diff_s10..s20, equal to the csv column; F and R1 also reproduced from reports/m4_pred_rows_m4-pred-v1.csv as em_bonus − a01 of idf1_tune / handoff_f1_tune):

| cell | rule | IDF1 diff (w/z/l, class) | hand-off F1 diff (w/z/l) |
| cams11 full | F | −0.014706 (0/0/6, 小于) | +0.115745 (6/0/0) |
| cams11 full | R1 | −0.000825 (3/0/3, 分不出) | +0.066675 (6/0/0) |
| cams11 full | R2 | +0.005006 (4/0/2, 分不出) | +0.003464 (4/0/2) |
| cams11 plain | F | −0.006102 (0/0/6, 小于) | +0.027624 (6/0/0) |
| cams11 plain | R1 | +0.000628 (3/0/3, 分不出) | +0.020775 (6/0/0) |
| cams11 plain | R2 | +0.000067 (3/0/3, 分不出) | +0.013918 (5/0/1) |
| cams16 plain | F | −0.008242 (0/0/6, 小于) | +0.029389 (6/0/0) |
| cams16 plain | R1 | −0.000900 (4/0/2, 分不出) | +0.027784 (6/0/0) |
| cams16 plain | R2 | +0.000208 (4/0/2, 分不出) | +0.017945 (6/0/0) |
(cams16 full: IDF1 +0.016 / +0.010 / +0.006, hand-off +0.081 / +0.058 / +0.048, same sign throughout.)

So under R1 the tune-mean signs are still opposite in 2 of the 3 cells (cams11 full −0.0008 vs +0.067; cams16 plain −0.0009 vs +0.028); only under R2 are all three same-signed. "只在 F 下如此" is false for the sign of the mean. The only way to rescue it is to read "符号" as the class (小于 / 大于), but the draft itself uses "符号" for the sign of the mean on the next line (456: "s01 上的差与 tune 均值符号不同"), and the spec's reading rule (reports/m4_pred_spec_20261117.md lines 83-88) keeps mean sign and class as separate things. What changes from F to R1/R2 is the class (小于 → 分不出), exactly as the reviewer says. Severity "imprecise" is right: the parenthesis already gives the correct fact, and no table number is wrong.

The reviewer's proposed fix checks out numerically: the six R1/R2 IDF1 means in those three cells span −0.0009 to +0.0050 (−0.001 到 +0.005), all six are 分不出, and all hand-off differences are positive under all three rules (in all four cells). Two weaknesses of the proposed wording: it drops the fact that two R1 means are still negative, and "都为正" hides that one R2 value is +0.003 with 4/0/2 (spec line 98 asks for the count of positive scenes alongside the number). The fix below keeps the reviewer's content and adds those two facts.

Not checked: R2 values come from the contrasts csv only (the rows csv has no a01 R2 row to rebuild them from); line 482 ("为什么交接 F1 与 IDF1 在 F 下的三格符号相反") is true as written and needs no change.
FIX(final): Replace the sentence in line 455 "它与 IDF1 的差在三格符号相反，只在 F 下如此（R1、R2 下那三格的 IDF1 差是“分不出”）。" with:

F 下它与 IDF1 的差在三格（cams11 full、cams11 plain、cams16 plain）符号相反，这三格的 IDF1 差是“小于”（−0.015 / −0.006 / −0.008）。R1、R2 下这三格的 IDF1 差都是“分不出”（均值 −0.001 到 +0.005，其中 R1 下 cams11 full、cams16 plain 的均值仍为负），交接 F1 的差仍都为正（+0.003 到 +0.067；R2 下 cams11 full 是 4 / 0 / 2、cams11 plain 是 5 / 0 / 1，其余都是 6 / 0 / 0）。

(Shorter alternative, the reviewer's text, also numerically correct: 它与 IDF1 的差在三格符号相反；IDF1 一侧只有 F 下是“小于”，R1、R2 下那三格的 IDF1 差是“分不出”（均值 −0.001 到 +0.005），三种规则下交接 F1 的差都为正。)

## 38. L399 [imprecise] holds=True
QUOTE: 两个 plain 格在 s01 上是负的（−0.002 / 0.000）。
PROBLEM: '0.000' is called negative. Contrasts csv, 3a, R2, diff_s01: -0.002275 (cams11 plain), -0.000318 (cams16 plain); verify line 753 gives -0.0023 / -0.0003.
FIX(reviewer): 两个 plain 格在 s01 上的点值是 −0.0023 / −0.0003。
VERDICT: Could not refute. sec16.md line 399 reads "两个 plain 格在 s01 上是负的（−0.002 / 0.000）". Source values, reports/m4_pred_contrasts_m4-pred-v1.csv, front=pred, contrast 3a, rule R2, column diff_s01: cams11 plain (csv line 188) = -0.002275354084183001; cams16 plain (csv line 256) = -0.0003176173255712844. reports/m4_pred_verify_20261117.md line 753 gives the same: "+0.0300, -0.0023, +0.0229, -0.0003: the plain cells are negative". So the claim "negative" is true for both cells, but the second printed value "0.000" carries no sign and reads as zero, contradicting "是负的" on its face. Cause: the two numbers are not hand-written; template reports/m4_pred_sec16_template.md line 160 uses {c|cams11_plain.3a.R2|diff_s01} / {c|cams16_plain.3a.R2|diff_s01}, and f() in reports/m4_pred_sec16.py (lines 35-37) rounds to 3 decimals first, so -0.000318 -> 0.000 with the sign dropped. Severity "imprecise" is right: the fact is correct, the display hides it. The reviewer's proposed numbers (-0.0023 / -0.0003) match the csv at 4 decimals. Not checked: I did not recompute the R2 s01 values from the raw grid; I took the contrasts csv (a named source of truth) and the verify record, which agree. Same sign loss exists in the R2 table cell at sec16.md line 392 (s01 column "0.000" for cams16 plain 3a), which is a generated table cell and outside this finding.
FIX(final): Edit the template, not the generated file. In reports/m4_pred_sec16_template.md line 160, add the existing 4-decimal modifier to the two s01 placeholders (":4" is supported and signed for kind c, see m4_pred_sec16.py lines 180-181):

两个 plain 格在 s01 上是负的（{c|cams11_plain.3a.R2|diff_s01:4} / {c|cams16_plain.3a.R2|diff_s01:4}）。

Rendered text at sec16.md line 399 then becomes:

两个 plain 格在 s01 上是负的（−0.0023 / −0.0003）。

(The reviewer's wording "两个 plain 格在 s01 上的点值是 −0.0023 / −0.0003。" is equally correct; keeping "是负的" is fine once both printed values show the sign.)

## 39. L453 [imprecise] holds=True
QUOTE: tune 上（事后），预测前端在 F 和 R1 下全部是“大于”，方向与 GT 前端相同，两边都不小于 0.010。按规格这些只列数。对手自己的打分在预测前端上几乎不离开 a00：Cho 和两个 Lin 比不做关联高 0.006 到 0.011
PROBLEM: (1) The sentence reads the contrasts with the (a) form and then says they are list-only; the spec makes them list-only. The counts themselves agree: 16 of 16 大于 and at least 0.010 under F and under R1 on both fronts (contrasts csv). (2) The gains over a00 are 0.0057 to 0.0105 (rows csv: cho 0.0057 / 0.0091, lin_all 0.0088 / 0.0081, lin_gt 0.0086 / 0.0105); the record gives 0.006 to 0.010 (verify line 952).
FIX(reviewer): 本文 − 未调的门控、本文 − 对手自己的打分（只有 plain）、oracle 加性 − 未调的门控：按规格只列数，不判读。tune 上（事后），预测前端在 F 和 R1 下这 16 项的类别都是“大于”，都不小于 0.010（GT 前端 F、R1 下也是）。对手自己的打分在预测前端上几乎不离开 a00：Cho 和两个 Lin 比不做关联高 0.006 到 0.010
VERDICT: Could not refute; both parts hold (severity "imprecise" is right, part 2 is a wrong digit).

Part 2 (number) - sec16.md line 453 "Cho 和两个 Lin 比不做关联高 0.006 到 0.011". Own computation from reports/m4_pred_rows_m4-pred-v1.csv (front=pred, setting=plain, idf1_tune - a00_tune):
- rule F: cho 0.005664 (cams11) / 0.009090 (cams16); lin_all 0.008796 / 0.008055; lin_gt 0.008552 / 0.010494. Range 0.0057 to 0.0105 -> 0.006 to 0.010 at three decimals. The maximum 0.010494 rounds to 0.010, not 0.011 (0.011 only arises by rounding 0.0105 a second time).
- rule R1: 0.005315 / 0.009090; 0.008881 / 0.007766; 0.008552 / 0.010305 -> 0.005 to 0.010. So no rule gives 0.011.
- reports/m4_pred_verify_20261117.md line 952 gives "0.006 to 0.010 ... cho +0.0057 / +0.0091, lin_all +0.0088 / +0.0081, lin_gt +0.0086 / +0.0105"; line 939 gives the same for F and 0.0053 to 0.0103 for R1.
Extra finding: the draft's 0.006 lower bound and the following "Cho 宽 高 0.014 / 0.022" (chow F 0.013805 / 0.021604; R1 0.015374 / 0.021604) are F values, while the sentence before speaks of "F 和 R1"; under R1 the lower bound is 0.005. The corrected text should say F. "位置 0.01 - 0.04" is fine (pos_tune F 0.0118 to 0.0388, matching sec16.md lines 141-144, 161-164).

Part 1 (wording) - counts confirmed from reports/m4_pred_contrasts_m4-pred-v1.csv: the secondary contrasts s_gate_em (4 cells), s_gate_oracle (4), s_cho / s_chow / s_lin_all / s_lin_gt (plain, 2 cells each) are 16 per rule per front, rules F and R1 only. Pred F: 16/16 大于, below_margin False, diff 0.0211 to 0.0698. Pred R1: 16/16, 0.0236 to 0.0792. GT F: 16/16, 0.0215 to 0.0844. GT R1: 16/16, 0.0218 to 0.0844. So nothing in the sentence is numerically wrong. The wording point stands: spec line 79 defines these as "次要（只列数）", and spec line 96 reserves the phrase "方向与 GT 前端相同，两边都不小于 0.010" as the written form of reading category (a); spec line 97 limits the main reading to the 36 primary items, and the analysis log's reading summary (line 423) covers primary contrasts only. The draft applies the (a) reading form verbatim to list-only contrasts and only afterwards says "按规格这些只列数". Mild, but self-inconsistent; the proposed reordering fixes it and its counts ("这 16 项", "GT 前端 F、R1 下也是") check out against the csv. Note the 16.6 table shows GT F only; GT R1 is from the csv.

The draft is generated, so the edit belongs in D:\cnt-exp\reports\m4_pred_sec16_template.md line 176 (same hand-written sentence), not in sec16.md.

Not checked: nothing beyond line 453 / template line 176; no scripts rerun other than my two read-only pandas scripts in C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\ (l453.py, l453b.py). No repo file was changed.
FIX(final): Replace the bullet at sec16.md line 453 (template reports/m4_pred_sec16_template.md line 176) with:

- 本文 − 未调的门控、本文 − 对手自己的打分（只有 plain）、oracle 加性 − 未调的门控：按规格只列数，不判读。tune 上（事后），预测前端在 F 和 R1 下这 16 项的类别都是“大于”，都不小于 0.010（GT 前端 F、R1 下也是）。对手自己的打分在预测前端上几乎不离开 a00：冻结取值处（F），Cho 和两个 Lin 比不做关联高 0.006 到 0.010，Cho 宽 高 0.014 / 0.022（16.3 的“位置”0.01 – 0.04）。

(Only change beyond the reviewer's proposed fix: "冻结取值处（F），" added, because under R1 the range is 0.005 to 0.010 and Cho 宽 is 0.015 / 0.022.)

## 40. L480 [imprecise] holds=True
QUOTE: 为什么在预测前端上，连读真值的拓扑加加性先验，在 plain 里的最好成绩也只比外观基线的最好成绩高约 0.005（GT 前端约 0.02 到 0.03），以及为什么选出的 λ 落到网格下端。存下来的输出分不开这几种可能：同身份跨相机对的外观相似度整体低了约 0.03（核查另算）
PROBLEM: (1) Compares the size of a difference across fronts ('只…（GT 前端约 0.02 到 0.03）'), which the spec forbids. (2) '最好成绩' is undefined: it is the in-sample best over the grid on the six tune scenes. Own computation from the grid: oracle_bonus − a01 best-vs-best, plain, predicted +0.0058 / +0.0051, GT +0.0307 / +0.0222, so '约 0.005' should be 0.005 to 0.006. (3) λ falls to the grid bottom only in the plain cells (line 425). (4) '整体低了约 0.03' is the median over adjacent same-identity cross-camera pairs (0.818 vs 0.786, 0.844 vs 0.811; verify line 555).
FIX(reviewer): 为什么在预测前端的 plain 两格里，连读真值的拓扑加加性先验，样本内（六个 tune 场景上各自取最好的取值）也只比外观基线高 0.005 到 0.006，以及为什么这两格选出的 λ 落到网格下端。（GT 前端同样算是 0.02 到 0.03；差的大小按规格不在两种前端之间比，这里只并列。）存下来的输出分不开这几种可能：相邻的同身份跨相机对的外观相似度中位数低约 0.03（核查另算）
VERDICT: Could not refute; all four sub-points hold against the sources (sec16.md line 480 = reports/m4_pred_sec16_template.md line 203).

(1) Cross-front size comparison. Spec reports/m4_pred_spec_20261117.md line 99 says: "差的大小不与 GT 前端的差直接比". Line 480 writes "也只…高约 0.005（GT 前端约 0.02 到 0.03）", which uses the GT-front difference as the yardstick for "只". The draft itself applies the rule elsewhere (line 319: "差的大小不与 GT 前端的差直接比").

(2) "最好成绩" is undefined and the number is loose. My computation from reports/m4_pred_grid_m4-pred-v1.csv (script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l480.py): for each row, the (h, min_score) grid point with the highest mean IDF1 over the six tune scenes, then oracle_bonus minus a01.
- Predicted front, plain: cams11 0.247920 - 0.242161 = +0.0058; cams16 0.220189 - 0.215081 = +0.0051. Both picks are (lam 0.05, threshold 0.80); a01 best is at 0.80.
- GT front, plain: cams11 +0.0307; cams16 +0.0222.
- These equal the verify record (reports/m4_pred_verify_20261117.md, "In-sample best additive row minus best a01": +0.005759 / +0.005108 and +0.030654 / +0.022233).
So "约 0.005" is really 0.005 to 0.006, and it is an in-sample best. It is not the R2 value (3a R2 in the contrasts csv is +0.004366 / +0.005108). The draft uses "最好一行" at lines 81-90 for a different thing (best row under R1), which adds to the ambiguity.

(3) lam at the grid bottom is plain-only. The lam grid for oracle_bonus is 0.05, 0.1, 0.2, 0.3, 0.5. In-sample picks on the predicted front are 0.05 in both plain cells and 0.1 in both full cells. Draft lines 425-426 say the same ("plain 两格…最小值 0.05"; "full 两格…选在 0.1…不在边界上"). The clause "以及为什么选出的 λ 落到网格下端" in line 480 has no scope, so it reads as covering all cells.

(4) "整体低了约 0.03". The verify record (lines 535 and 555) gives the statistic as the median cosine over same-identity adjacent cross-camera pairs, mean of per-scene values: 0.818 (GT) vs 0.786 (predicted) for cams11, 0.844 vs 0.811 for cams16, i.e. differences of 0.032 and 0.033. "约 0.03" is right; "整体" and the missing "相邻" / "中位数" are imprecise. I did not recompute this from features; it is a 核查另算 number and matches its only allowed source.

On the proposed fix: correct in substance. Two refinements: GT "0.02 到 0.03" understates 0.0307, so give the four values; and "网格下端" should be "网格的最小值 0.05" to match line 425.

Not checked: the remaining items of line 480 after the first semicolon (区域拟合, 不相邻碎片对, 约 3 段碎片).
FIX(final): Replace the start of sec16.md line 480 (template line 203), up to and including "（核查另算）", with:

  - 为什么在预测前端的 plain 两格里，连读真值的拓扑加加性先验，样本内（两行各自取六个 tune 场景均值最高的网格取值）也只比外观基线高 0.0058（cams11）和 0.0051（cams16），小于 0.010，以及为什么这两格选出的 λ 落在网格的最小值 0.05 上（full 两格选在 0.1，不在边界上）。GT 前端同样算是 0.0307 和 0.0222；差的大小按规格不与 GT 前端的差直接比，这里只并列。存下来的输出分不开这几种可能：相邻的同身份跨相机对的外观相似度中位数低约 0.03（cams11 0.818 → 0.786，cams16 0.844 → 0.811；核查另算）

The rest of the line ("；区域拟合在含跟踪断点的端点上；…") stays unchanged.

## 41. L73 [imprecise] holds=True
QUOTE: 外观基线几乎不受影响，所以在与它相比的 full 对比（1a、1b、3a）里，重复计分只可能偏向拓扑行
PROBLEM: The causal step rests on a01's realised double counting, which the record measured only at the frozen thresholds (0.85 full, 0.80 plain; verify line 626). Under R1 and R2 a01 sits at 0.80 in both full cells (draft lines 256, 264), where it was not measured. The sentence is not scoped to F.
FIX(reviewer): 外观基线在冻结阈值处几乎不受影响，所以 F 下与它相比的 full 对比（1a、1b、3a）里，重复计分只可能偏向拓扑行 … (and append) R1、R2 下外观基线在 full 两格的阈值是 0.80，那一处的实际量没有算。
VERDICT: Not refuted as a wording/scope problem; refuted as a substantive risk (the conclusion also holds at 0.80, by my own computation).

What I checked:

1. sec16.md line 73 (template reports/m4_pred_sec16_template.md line 58) reads: "外观基线几乎不受影响，所以在与它相比的 full 对比（1a、1b、3a）里，重复计分只可能偏向拓扑行：它解释不了为负的格子，只可能让为正的格子（cams16 full 的 1a、3a）变小，至多变小上界那么多。" No rule is named. Line 72 limits the measurement to "冻结阈值处", but lines 70 and 311 attach the 16.2 note to full differences under all three rules, and line 399 reads R2 full 3a against it, so a reader applies line 73 to R1/R2 too.

2. The record measured a01 only at frozen thresholds: reports/m4_pred_verify_20261117.md line 626 ("at the frozen thresholds (0.85 full, 0.80 plain)"), line 640 ("a01 at the frozen threshold"), line 634 lists what was not checked. No 0.80-full figure exists in the record.

3. reports/m4_pred_rows_m4-pred-v1.csv, front=pred, row=a01, setting=full: rule F min_score 0.85 in both cells; rule R1 fold_picks are 0.8 in all six folds in both cams11 and cams16 (matches draft lines 256, 264). a01 has no R2 row; spec line 58 says its R1 is its R2. So every R1/R2 full contrast against a01 uses a01 at 0.80, a point the record did not measure.

4. The parenthesis "(cams16 full 的 1a、3a)" is the F picture only (contrasts csv, pred, full): F cams16 1a +0.01613 (6/0/0), 3a +0.02552 (6/0/0). Under R2 cams11 full 3a is +0.01895 (5/0/1, 大于) and cams11 full 1a is +0.00501, neither listed. So the sentence is implicitly about F without saying so.

5. Refutation attempt (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l73_b.py, a two-threshold variant of the record's c.py; tune scenes only, saved tracklets + features, a01 needs no fit; grid idf1 and n_ids reproduced to 1e-12 in all 24 (scene, camera set, threshold) cases by assert). Realised a01 double counting in full:
- at 0.85: 0 to 0.00030 (s20 cams16 0.00030, s11 cams11 0.00017), mean 0.00003 cams11 / 0.00006 cams16 -- equals the record.
- at 0.80: 0 to 0.00045 (largest s20 cams11 0.00045; next s16 cams16 and s20 cams16 0.00009), mean 0.00008 cams11 / 0.00004 cams16.
So a01 is also essentially unaffected at 0.80 and the direction argument is true under R1/R2 as well. This number is NOT in reports/m4_pred_verify_20261117.md, so under the draft's own rule (核查另算 only from the record) the draft cannot state it unless it is first added to the record.

Verdict: the reviewer's facts are right and the sentence over-reaches what the record measured, so severity "imprecise" stands. The proposed fix is acceptable, with one edit: "没有算" should say the verification record did not compute it ("核查没有算"), since a computation now exists outside the record.

Not checked: s01; topology rows' realised amount (still unknown, as the draft says); plain cells at other thresholds. Side observation outside this finding: under F cams11 full 3a is +0.00476 (3/0/3, 分不出), also numerically positive but not in the parenthesis; this follows the record's wording (verify line 643) and I left it alone.
FIX(final): Replace sec16.md line 73 (template reports/m4_pred_sec16_template.md line 58) with the following, which uses only what the verify record supports:

  - 外观基线在冻结阈值处几乎不受影响，所以 F 下与它相比的 full 对比（1a、1b、3a）里，重复计分只可能偏向拓扑行：它解释不了为负的格子，只可能让为正的格子（cams16 full 的 1a、3a）变小，至多变小上界那么多。R1、R2 下外观基线在 full 两格取的阈值是 0.80（6 折都是），核查没有算那一处的实际量。

Alternative, only if my computation (scratchpad\check16\skeptic\l73_b.py; reproduces the grid to 1e-12) is first added to reports/m4_pred_verify_20261117.md as a recorded check; replace the last sentence by:

R1、R2 下外观基线在 full 两格取的阈值是 0.80（6 折都是）；那一处另算是 0 至 0.0005（cams11 均值 0.00008，cams16 均值 0.00004），方向相同。

## 42. L424 [imprecise] holds=True
QUOTE: 所以 plain 两格 R2 下的 1a、3a、3b 是在“把拓扑的权重压到网格最低”之后得到的。
PROBLEM: For oracle_bonus in cams11 plain only 3 of 6 folds pick λ = 0.05; the other three pick 0.1 (rows csv fold_picks; the same sentence gives '3 折'). The record's wording is 'at or next to' the grid bottom (verify line 747).
FIX(reviewer): 所以 plain 两格 R2 下的 1a、3a、3b 是在“把拓扑的权重压到网格最低或次低（λ = 0.05 或 0.1）”之后得到的。
VERDICT: Could not refute; the problem holds as "imprecise".

What I checked (script: C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l424.py, reading reports/m4_pred_rows_m4-pred-v1.csv, column fold_picks, front=pred, rule=R2):

- cams11 plain em_bonus: lam per fold s10..s20 = 0.05, 0.05, 0.05, 0.1, 0.05, 0.05 -> 5 of 6 at 0.05, 1 at 0.1 (s16).
- cams11 plain oracle_bonus: 0.1, 0.05, 0.05, 0.05, 0.1, 0.1 -> 3 of 6 at 0.05, 3 at 0.1 (s10, s18, s20).
- cams16 plain em_bonus and oracle_bonus: 6 of 6 at 0.05.
- All 24 fold thresholds are 0.8.
- Total: 20 of 24 plain fold picks at 0.05, 4 at 0.1, all four in cams11 plain.

These match the fold counts in the first half of sec16.md line 424 ("本文 5 折和 6 折，oracle 3 折和 6 折") and the table at lines 415, 417, 419, 421.

Why the closing sentence overstates:
- R2 is nested leave-one-out (spec lines 58 and 83), so each scene's R2 difference is taken at that fold's own pick, not at the six-scene standard pick (0.05, 0.8).
- In cams11 plain, three of the six oracle_bonus scores behind 3a and 3b, and one of the six em_bonus scores behind 1a and 3b, are therefore at lam = 0.1, not at the grid minimum.
- runs/20261117_m4_pred_m4-pred-v1/config.yaml gives lam_grid = 0.05, 0.1, 0.2, 0.3, 0.5, so 0.1 is the second-lowest grid value and "最低或次低" is accurate.
- reports/m4_pred_verify_20261117.md line 747 words it as "at or next to the additive row closest to a01 that the grid allows", and line 722 notes the 3-of-6 split explicitly.

The refutation attempt (the same sentence already gives the fold counts, and the standard pick is 0.05 in both cells) does not rescue "压到网格最低" as a description of how the R2 values of 1a / 3a / 3b were obtained.

The sentence is hand-written in reports/m4_pred_sec16_template.md line 168, so the fix belongs there. Not checked: I did not recompute the fold picks from the grid csv; I read them from the rows csv only.
FIX(final): Replace the last sentence of sec16.md line 424 (template reports/m4_pred_sec16_template.md line 168) with:

所以 plain 两格 R2 下的 1a、3a、3b 是在“把拓扑的权重压到网格最低或次低”（λ = 0.05 或 0.1；0.1 只出现在 cams11 plain，本文 1 折、oracle 3 折）之后得到的。

The reviewer's shorter version is also factually correct: 所以 plain 两格 R2 下的 1a、3a、3b 是在“把拓扑的权重压到网格最低或次低（λ = 0.05 或 0.1）”之后得到的。

## 43. L33 [imprecise] holds=True
QUOTE: 检测用的是 393058f 版本的前端脚本，跟踪、特征、映射用的是 c8d439b 版本；运行记录里只记了后者的 sha256。
PROBLEM: The record asks the execution record to name both hashes (verify lines 470, 483); the draft names neither.
FIX(reviewer): 检测用的是 393058f 版本的前端脚本（sha256 d5d09394…68c9），跟踪、特征、映射用的是 c8d439b 版本（sha256 1a53a050…4cb5）；运行记录里只记了后者。
VERDICT: Could not refute. Checked myself:

1. Draft sec16.md line 33 reads "检测用的是 393058f 版本的前端脚本，跟踪、特征、映射用的是 c8d439b 版本；运行记录里只记了后者的 sha256。两个版本的差别只在文件头的说明和特征一步，检测的代码和取值相同。" A grep of sec16.md for "d5d09394" and "1a53a050" gives 0 hits; "sha256" appears only on lines 20, 27, 31, 33, 35, none with a script hash value. So the draft names neither hash.

2. The verification record asks for both: reports/m4_pred_verify_20261117.md line 470 ("The report's provenance paragraph should name both hashes: detection ran from the 393058f version (d5d09394...), the later stages from the c8d439b version (1a53a050...)") and line 483 ("The section-16 execution record should name both hashes").

3. Hash values recomputed (autocrlf=false): `git show 393058f:reports/m4_pred_frontend.py | sha256sum` = d5d09394a82f06dd0f6a0bdc00f3ce55f795f2ef32d193aee08442cf0f9b68c9; `git show c8d439b:reports/m4_pred_frontend.py | sha256sum` = 1a53a050f7848531fdbe2872e4468655fc6fcd4bb1984acc0f60ec8a30674cb5 = working file = frontend_sha256 in runs/20261117_m4_pred_m4-pred-v1/config.yaml line 20 and runs/m4_pred_parts_m4-pred-v1/runner.json. The abbreviations in the proposed fix (d5d09394…68c9, 1a53a050…4cb5) match.

4. Refutation attempt: the draft does disclose the fact (two script versions, only the later hash recorded), and spec line 152 says the same, so nothing is false; and the first hash is derivable from git. But d5d09394 appears in no committed file (grep of spec and runner.json: 0 hits; only the untracked verify record has it), so the hash that identifies the detecting script is written nowhere unless section 16 states it. Severity "imprecise" is right; no number changes.

The edit belongs in D:\cnt-exp\reports\m4_pred_sec16_template.md line 33 (identical hand-written text; sec16.md is generated from it).

Not checked: the timing argument that detection really ran the 393058f blob (taken from the verify record, not re-derived); the rest of line 33 (diff limited to docstring and feat) only via `git diff --stat` (1 file, 9 insertions, 2 deletions), not hunk by hunk.
FIX(final): Replace the first sentence of line 33 (template line 33) so the item reads:

  - 检测用的是 393058f 版本的前端脚本（sha256 d5d09394…68c9），跟踪、特征、映射用的是 c8d439b 版本（sha256 1a53a050…4cb5）；运行记录里只记了后者。两个版本的差别只在文件头的说明和特征一步，检测的代码和取值相同。

Optional, if full values are preferred for the hash that is recorded in no committed file: d5d09394a82f06dd0f6a0bdc00f3ce55f795f2ef32d193aee08442cf0f9b68c9 (reproducible with `git show 393058f:reports/m4_pred_frontend.py | sha256sum`); the other is 1a53a050f7848531fdbe2872e4468655fc6fcd4bb1984acc0f60ec8a30674cb5 (config.yaml line 20).

## 44. L7, 252, 323 [wording] holds=True
QUOTE: **结果概要（细节见下）。** / **这 8 项与冻结阈值的关系。** / R1 和 R2 是嵌套留一，带选参乐观量。
PROBLEM: Spec line 96: every reading sentence opens with 'tune 上（事后），预测前端……' and full-setting differences carry the multi-match note (rule 4). The summary bullets (lines 10-13), the bullets at 289-293 and 308-309, and most 16.5 bullets (397, 398, 400, 401) neither open that way nor stand under a header that says it. 16.5 also lacks the multi-match note that the 16.4 header has: line 398 reads cams16 full +0.010 / +0.012 / +0.011 as 大于 without it, although these are below the cams16 mean bound of 0.0203.
FIX(reviewer): Line 7: **结果概要（都是 tune 上、事后、这一种预测前端上的读数；full 两格的差带 16.2 的多重匹配说明；细节见下）。** Line 252: **这 8 项与冻结阈值的关系（tune 上，事后，预测前端）。** Line 323, add as second sentence: 下面各条都是 tune 上（事后）、预测前端的读数；full 两格的差都带 16.2 的多重匹配说明。
VERDICT: Could not refute; the finding holds at wording severity, with one part weaker than stated and two of the three proposed texts needing a small correction.

What I checked:
- Spec D:\cnt-exp\reports\m4_pred_spec_20261117.md line 96: "每句以“tune 上（事后），预测前端……”开头". Spec line 30 (scoring rule 4): "上界不远小于 0.010 时，ceil 和 full 设定下各行的差只作带此说明的描述".
- sec16.md: 16.4 follows both rules (header at line 311 carries "tune 上，事后；full 两格的差都带 16.2 的多重匹配说明", and bullets 313-319 each open with "tune 上（事后），预测前端"). The same device is missing in three places:
  - Line 7 header "结果概要（细节见下）" and bullets 10-13: no opening, no multi-match note. Bullets 12 and 13 read full cells (cams11 full 1a; 1c in all four cells).
  - Line 252 header and bullets 289-293, 308-309: no opening. Only line 293 carries the note, for one item. Line 290 counts classes over cams16 full items and line 308 reads cams11 full 1a, both before the line-311 header.
  - 16.5 (line 323 on): "tune 上（事后）" appears only mid-sentence in line 395. The multi-match note appears only in 395 (F cams16 full 1a) and 399 (3a full cells). Bullets 397, 398, 400, 401 have neither.
- Numbers behind the line-398 example, computed from the csv files (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\w_tune_open.py):
  - reports/m4_pred_frontend_m4-pred-v1.csv, multi_match_bound, 6 tune scenes: cams16 mean 0.020304 (min 0.010606, max 0.030916); cams11 mean 0.016210.
  - reports/m4_pred_contrasts_m4-pred-v1.csv, front=pred, cams16 full, R1: 2_cho +0.010283, 2_lin_all +0.012192, 2_lin_gt +0.011208, all 6/0/0, class 大于.
  - So line 398 reads three full-cell differences of 0.010-0.012 as "大于" with no note, and all three are below the cams16 mean bound of 0.0203. The reviewer's figures are correct.
- Other unqualified full-cell readings in 16.5, same source: line 400, 3b R2 full −0.013941 / −0.016503; line 401, ref cams11 full R2 +0.026987 (6/0/0); line 397, 1b/1c full cells (e.g. 1c cams11 full F +0.010036).

Partial refutation: the claim that the summary bullets do not "stand under a header that says it" is overstated. The section title (line 1) says "事后、仅 tune 和 dev、探索性" and line 5, directly above the summary, says "只有 tune（和一个 dev 场景）证据，在 test 结果读过之后做". The tune / post-hoc framing is therefore already present for the summary; what is actually missing there is the multi-match note and the literal form the spec asks for. For 16.5 and for 289-309 the finding stands in full.

Corrections to the proposed fix:
- Line 323: "下面各条都是 tune 上" is not accurate, because line 399 cites s01 (dev) values and lines 397 and 401 cite GT-front-end classes. It needs an exception clause.
- Line 252: the proposed header omits the multi-match note although lines 290 and 308 read full cells before the line-311 header.

Not checked: whether every other subsection (16.3, 16.6-16.8) satisfies the opening rule; only the lines named in the finding and their headers.
FIX(final): sec16.md is generated, so make the edits in D:\cnt-exp\reports\m4_pred_sec16_template.md (template lines 7, 117, 146) and regenerate.

sec16.md line 7 (template line 7), replace with:
**结果概要（都是 tune 上、事后、这一种预测前端上的读数；full 两格的差带 16.2 的多重匹配说明；细节见下）。**

sec16.md line 252 (template line 117, keep the placeholder), replace the bold header with:
**这 {N_SWITCH} 项与冻结阈值的关系（tune 上，事后，预测前端；full 两格的差带 16.2 的多重匹配说明）。** 各行的冻结阈值和 R1 各折选的阈值：
(renders as: **这 8 项与冻结阈值的关系（tune 上，事后，预测前端；full 两格的差带 16.2 的多重匹配说明）。** …)

sec16.md line 323 (template line 146), insert as the second sentence, after "R1 和 R2 是嵌套留一，带选参乐观量。":
下面各条除标明 s01 或 GT 前端的数以外，都是 tune 上（事后）、预测前端的读数；full 两格的差都带 16.2 的多重匹配说明。

Skipped: per-bullet rewording of lines 397, 398, 400, 401. The header sentence covers them the same way line 311 covers 16.4.

## 45. L456 [wording] holds=True
QUOTE: F 下 36 项里，s01 上的差与 tune 均值符号不同的有 0 项（16.4 的表里“s01 上的差”一列）。
PROBLEM: The count is correct (0 of 36, contrasts csv), but counting agreement between s01 and the tune mean is a reading of s01, which the spec limits to point values (spec line 60), and it invites the 'second confirmation' reading the record lists as over-claim 9 (verify line 955). The last sentence should also name the shared front end and the m4-v5 rehearsal (spec line 114).
FIX(reviewer): **s01（一个场景，只报点值，不判读）。** 点值在 16.4、16.5 各表的“s01 上的差”一列。1a 在 s01 上 F 下是 −0.008 / +0.020 / −0.014 / −0.004。s01 与 tune 共用相机网络、同一种前端和同一套取值，还做过 m4-v5 的彩排，不是独立的重复，这些点值不能当作第二次观察。
VERDICT: Could not refute; the problem holds (wording), and my own computation makes it somewhat stronger than reported.

Checked myself (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\s01_l456.py, source D:\cnt-exp\reports\m4_pred_contrasts_m4-pred-v1.csv, front=pred, primary=True):

1. The count on line 456 is correct: rule F, 36 primary contrasts, sign(diff_s01) != sign(diff_tune) in 0 of 36 (also 0 of 56 including the secondary ones; no diff_s01 is exactly 0, smallest |diff_s01| = 0.000076 for cams16 plain 3a, which prints as 0.000 in the table).

2. The same count is not 0 under the other two rules, which the draft sentence leaves out: R1 7 of 36 differ (1a in cams11 full, cams11 plain, cams16 plain; 2_cho cams11 full; 2_lin_all both plain cells; 2_lin_gt cams16 plain), R2 4 of 24 differ (3a and 3b in both plain cells). On the GT front under F it is 7 of 36. So the "0 项" is an F-only agreement statistic; spec line 60 says s01 is reported at F and at the R1/R2 picks, "只报点值，不判读", and spec line 97 says the three rules are written side by side, "不挑". A sign-agreement count between s01 and the tune mean is a derived comparison, not a point value, and the bullet's own header on line 456 says "只报点值，不判读". Verify record line 955 lists as over-claim (9) "reading s01 point values as a second confirmation (1a F on s01: -0.0079, -0.0141, +0.0197, -0.0038)". The trailing caveat "不是独立的重复" does not undo this, because the 0/36 sentence is exactly the consistency reading.

3. The 1a values on line 456 are correct for F in the order cams11 full / cams16 full / cams11 plain / cams16 plain: -0.007882 / +0.019735 / -0.014118 / -0.003768 (draft: −0.008 / +0.020 / −0.014 / −0.004). The sentence does not say F or the cell order. Under R1 the same four are +0.021263 / +0.009957 / -0.002692 / +0.001266; under R2 +0.019197 / +0.009957 / +0.000344 / +0.004554.

4. The last sentence is incomplete against the spec: spec line 114 says s01 "做过 m4-v5 的彩排（GT 前端）" (confirmed: runs/20261115_m4_run_s01_m4-v5 exists; M4_progress_20261112.md section 11.11); spec line 36 and runs/20261117_m4_pred_m4-pred-v1/config.yaml line 59 say the history for s01 is the six tune scenes with the same front end. The draft names only "相机网络和取值".

5. The reviewer's pointer "16.4、16.5 各表" is right: the column "s01 上的差（预测）" is in the tables at sec16.md lines 190 (16.4, F), 327 (16.5, R1) and 368 (16.5, R2).

Two small adjustments to the reviewer's proposed text: the rehearsal should carry "（GT 前端）" as in spec line 114, and giving only the F values of 1a is itself a pick, so the fix below lists F, R1 and R2 side by side with the cell order stated.

Not checked: the grid itself (nothing rerun); how the generator script would format 0.000344 (written as 0.000 below, following the draft's line 399 and 438 usage).
FIX(final): Replace line 456 of sec16.md (i.e. the s01 bullet in reports/m4_pred_sec16_template.md) with:

- **s01（一个场景，只报点值，不判读）。** 点值在 16.4、16.5 各表的“s01 上的差”一列。1a 在 s01 上（cams11 full / cams16 full / cams11 plain / cams16 plain）：F 下是 −0.008 / +0.020 / −0.014 / −0.004，R1 下是 +0.021 / +0.010 / −0.003 / +0.001，R2 下是 +0.019 / +0.010 / 0.000 / +0.005。s01 与 tune 共用相机网络、同一种前端和同一套取值，它的历史就是这 6 个 tune 场景，还做过 m4-v5 的彩排（GT 前端），不是独立的重复，这些点值不能当作第二次观察。

(The sentence "F 下 36 项里，s01 上的差与 tune 均值符号不同的有 0 项…" is deleted. If the author prefers the shorter version, the reviewer's text is acceptable with two changes: write "还做过 m4-v5 的彩排（GT 前端）" and keep "F 下" plus the cell order on the 1a values.)

## 46. L454 [wording] holds=True
QUOTE: cams16 两格仍是“大于”但小于 0.010。
PROBLEM: '仍是' writes a (b) case as the relation being kept. Contrasts csv, 2w, F: cams16 full +0.0049 (5/0/1) against GT +0.0137; cams16 plain +0.0041 (5/0/1) against GT +0.0109; both are '同向，预测前端小于 0.010'.
FIX(reviewer): cams16 两格与 GT 前端同向，但预测前端的均值小于 0.010（+0.005 / +0.004）。
VERDICT: Could not refute; the finding holds as a wording issue.

Facts checked myself (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l454.py, reading D:\cnt-exp\reports\m4_pred_contrasts_m4-pred-v1.csv, contrast 2w, rule F; class recomputed from the six per-scene diffs with the spec rule):
- pred cams16 full: mean +0.004943, 5/0/1, "大于", |mean| < 0.010. GT: +0.013698, 6/0/0, "大于", not below 0.010. csv transition = "同向，预测前端小于 0.010".
- pred cams16 plain: mean +0.004073, 5/0/1, "大于", |mean| < 0.010. GT: +0.010887, 5/0/1, "大于", not below 0.010. csv transition = "同向，预测前端小于 0.010".
- My recomputed classes and below-0.010 flags match the csv columns class / below_margin for all 16 2w rows.
So both cells are type (b), and the reviewer's numbers (+0.0049 / +0.0041 against +0.0137 / +0.0109) are right.

Wording: spec D:\cnt-exp\reports\m4_pred_spec_20261117.md line 90 says "(b) 也不能写成'关系保持'". sec16.md line 454 "cams16 两格仍是"大于"但小于 0.010" sits in a sentence whose first half is a GT-to-predicted transition ("由"分不出"变成"小于""), so "仍是" reads as the GT relation being kept on the predicted front.

Refutation attempt: the clause does carry the qualifier "但小于 0.010", so it is not a bare claim of preservation. That does not rescue it, for two reasons:
- "仍是" is still the "kept" framing the spec rules out for (b).
- "但小于 0.010" does not say which side is below 0.010. Here only the predicted side is; GT is +0.014 / +0.011.
The draft's own (b) sentences elsewhere avoid "仍是" and use "与 GT 前端同向（…小于 0.010）" (sec16.md lines 316, 319), so the fix also matches the draft's convention.

The reviewer's proposed fix is numerically correct (+0.005 / +0.004). I added the GT values, as lines 317-319 do.

Not checked: the first half of line 454 beyond confirming that cams11 full / plain under F are GT "分不出" to predicted "小于" (−0.012687, 1/0/5; −0.007134, 0/0/6). Line 454 also lacks the spec's opener "tune 上（事后），预测前端……" (spec line 96); that is outside this finding. Line 398 has a similar "仍是"大于"", which I did not assess.
FIX(final): Replace, in sec16.md line 454 (template: reports/m4_pred_sec16_template.md, same sentence), the clause

cams16 两格仍是“大于”但小于 0.010。

with

cams16 两格是“大于”，与 GT 前端同向，但预测前端的均值小于 0.010（+0.005 / +0.004；GT 前端 +0.014 / +0.011）。

Full corrected line 454:
- 2w（本文 − Cho 宽分箱加同样的打分）：F 下 cams11 两格由“分不出”变成“小于”，cams16 两格是“大于”，与 GT 前端同向，但预测前端的均值小于 0.010（+0.005 / +0.004；GT 前端 +0.014 / +0.011）。

## 47. L464 [wording] holds=True
QUOTE: 这与第 13 节“取值对阈值敏感”的方向一致。对“取值规则走甲还是走乙”的待决事项：甲（取值用同一网络带标签的场景调）还要加上“同一种前端”这个条件。
PROBLEM: 甲 / 乙 are undefined for a reader outside the project (乙 is never explained); they are item 6 of section 5 of PLAN_next_20261116.md (line 156). The headline does not say what the unfavourable fact is. '方向一致' with another section is close to the 'supports' wording the spec avoids.
FIX(reviewer): 3. **取值的可迁移性多了一条不利的事实：冻结阈值在这种前端上比重选的阈值高一格。** 第 13 节已经报告过取值对阈值敏感。`PLAN_next_20261116.md` 第 5 节第 6 项的待决事项是取值规则走哪条路：（甲）把论文的说法限定在“取值用同一网络带标签的场景调过”，（乙）给出并检验一条不读标签的取值规则。如果走甲，限定条件里还要加上“同一种前端”。
VERDICT: The finding holds as a wording problem; I could not refute its two main points, one sub-point is weaker than stated, and the proposed fix needs one factual narrowing.

**Checked and confirmed**
- **甲 / 乙 undefined.** They occur in sec16.md only at line 464 (template `reports/m4_pred_sec16_template.md` line 187). No other report file under `D:\cnt-exp\reports` uses them; section 13.3 (`reports/M4_progress_20261112.md` line 1324) describes the two paths without labels. The only definition is `PLAN_next_20261116.md` line 156, section 5 item 6, which is not struck through, so it is still pending.
- **Headline names no fact.** "取值的可迁移性多了一条不利的事实。" is followed by no statement of what the fact is.
- **The quoted phrase is not a quote.** “取值对阈值敏感” does not appear in section 13. Section 13.3 (line 1322) says "加性先验和外观基线都需要一个阈值，而且对它敏感：偏一步的代价与效应本身同量级".

**Weaker than the reviewer states**
- "方向一致" is not on the spec's banned list (spec line 96: 验证 / 支持 / 成立 / 稳健 / 复现), and the spec itself prescribes "方向与 GT 前端相同". It is not a literal spec violation. It is still vague, since no direction is defined, and stating the fact removes the need for it.

**Correction to the proposed fix**
The headline "冻结阈值在这种前端上比重选的阈值高一格" is true only for some rows. From `reports/m4_pred_rows_m4-pred-v1.csv`, front = pred, frozen threshold vs reselected:

| Row | R1 | R2 |
|---|---|---|
| em_bonus (本文) | one step (0.05) higher in all 4 cells, all 6 folds (0.90→0.85 cams11 full; 0.85→0.80 the other three) | same as R1 |
| oracle_bonus | higher in 3 of 4 cells (cams16 plain stays 0.85) | higher in 4 of 4 |
| a01 | higher in the two full cells (0.85→0.80), unchanged in plain (0.80) | n/a |
| em_gatea | 0.75→0.70 in the two cams16 cells, unchanged in cams11 | unchanged (0.75) in 4 of 4 |
| oracle_gatea | frozen is lower than reselected in the two plain cells, equal in full | frozen is lower in 4 of 4 (1 to 3 steps) |

On the GT front end, the standard reselected threshold equals the frozen one for every row. So the headline must name the row (本文 / 加性先验). The fix should also drop the non-verbatim "取值对阈值敏感" and keep "所有" from the PLAN wording.

Script: `C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l464.py`

Not checked: the 0.006 到 0.015 range on line 463 and the 1a classes, which are a different line. The edit belongs in template line 187, since sec16.md is generated.
FIX(final): Replace sec16.md line 464 (= reports/m4_pred_sec16_template.md line 187) with:

3. **取值的可迁移性多了一条不利的事实：tune 上（事后），在这种预测前端上，本文一行（加性先验）的冻结阈值在四格里都比重选的阈值高一格（0.05）。** R1 和 R2 下 6 个折的选点都是如此（R2 的选点见 16.5 的表）；GT 前端上按同样规则重选，标准选点就是冻结值。第 13 节在 GT 前端上已经报告过：加性先验和外观基线对阈值敏感，偏一步的代价与效应本身同量级。`PLAN_next_20261116.md` 第 5 节第 6 项的待决事项是取值规则走哪条路：（甲）把论文的所有说法限定在“取值用同一网络带标签的场景调过”，（乙）给出并检验一条不读标签的取值规则。如果走甲，限定条件里还要加上“同一种前端”。

## 48. L40-45, 405 [wording] holds=True
QUOTE: 记号： … 四格并列的数按 cams11 full / cams16 full / cams11 plain / cams16 plain 的顺序。 / 冻结取值（h / 阈值） | 六场景标准选点（h / 阈值）
PROBLEM: Labels used throughout but not defined in the section: cams11 / cams16, full / plain, '格', 'h', '六场景标准选点'. Definitions exist only in other files (PLAN_next_20261109.md line 71; PREREG_m4_test.md line 14; spec line 60).
FIX(reviewer): Add to 记号: - 相机集：cams16 = 全部 16 路相机（含 6 对视野重叠的相机对）；cams11 = 其中不重叠的子集。设定：full = 同相机再进入和重叠交接都开；plain = 两者都关。“格”= 一个（相机集，设定）。 - 16.5 的选点表里 h = 该行的 λ（加性行）或 α（门控行）；“六场景标准选点”= 在全部 6 个 tune 场景的均值上选出的取值（s01 用它）。
VERDICT: Not refuted; holds as a wording issue, but two details of the reviewer's statement and two phrases of the proposed fix are wrong.

WHAT I CHECKED (sec16.md = the scratchpad draft)
1. cams11 / cams16: used from line 12 on, table column "相机集" at line 49, ordering rule at line 45. No definition anywhere in sec16.md (grep for 不重叠 / 重叠 / 16 路 / 11 路: only line 19 "16 路相机" as a count, line 21 "2 个相机集"). Also not defined in the host report D:\cnt-exp\reports\M4_progress_20261112.md (first use line 34, no definition; lines 1095/1098 only gloss "视野重叠多" / "低重叠"). Actual definition: D:\cnt-exp\configs\splits.yaml lines 20-24 (cams16 = c01..c16; cams11 = 11 cameras with "the 6 main overlap pairs removed ... small edge overlaps remain: c09-c13 (s17, s20), c09-c14 (s13)"; overlap_pairs lists 6 pairs), PLAN_next_20261109.md line 71, reports/M0-M2_checkpoint_20261109.md line 85 ("cams11 并非在所有场景都完全没有重叠").
2. full / plain: not defined in sec16.md (line 45 only gives the order; lines 70, 74, 168, 171 use them; line 171 only hints "再进入或重叠处理"). Source: configs/m4.yaml lines 46-47 (full: reentry true, overlap true; plain: both false), spec line 36, PREREG_m4_test.md line 14. The reviewer's "definitions exist only in other files" is WRONG here: the same report that section 16 is appended to defines them in section 7 (M4_progress_20261112.md lines 224-226), and sections 13-15 do not redefine them either.
3. "格 / 格子": never defined in sec16.md; line 45 and the table column "格子" (values like "cams11 full") imply it. In addition the draft uses "格" in a second sense, a threshold grid step: lines 11 (twice), 28, 289, 308, 317, 463 ("高一格（0.05）", "错了一格", "错一格"). The reviewer's proposed sentence "“格”= 一个（相机集，设定）" would contradict those lines as written.
4. "h": occurs exactly once in sec16.md, the table header at line 405; it is the csv column name (reports/m4_pred_rows_m4-pred-v1.csv columns h, frozen_h; reports/m4_pred_analysis.py line 10 "h (alpha / lam)"), hand-written in reports/m4_pred_sec16.py line 124. Not defined in the section nor anywhere in M4_progress_20261112.md. Own check (script C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\labels_h.py): in the grid csv the h values are {0.05,0.1,0.2,0.3,0.5} for em_bonus / oracle_bonus and {0.5,...,0.95,1.0} for the gate rows, i.e. h = λ on 加性 rows and α on 门控 rows; frozen column of lines 407-422 equals lam / alpha, min_score of configs/m4.yaml (e.g. cams11 em full lam 0.2 / 0.9, em_gatea_full alpha 0.9 / 0.75, oracle_bonus_full 0.3 / 0.9).
5. "六场景标准选点": only at line 405 (plus "8 个标准选点" at line 426), not defined in sec16.md. Reviewer's "only in other files" is again partly wrong: "标准 = 在 6 个场景上选" is defined in section 14's 记号 of the same report (M4_progress_20261112.md line 1357). Own recomputation from reports/m4_pred_grid_m4-pred-v1.csv (pred front, argmax over (h, threshold) of the mean of the 6 tune scenes, ties to smaller h then smaller threshold): all 16 entries of column 4 in lines 407-422 reproduced, 0 mismatches. That it is the pick used for s01: reports/m4_pred_analysis.py lines 63-64 (std = pick(sub, SCENES); s01 value read at std) and spec line 60.

CORRECTIONS TO THE PROPOSED FIX
- "cams11 = 其中不重叠的子集" overstates: small overlaps remain in tune scenes s13 and s20 (splits.yaml 21-23).
- "格 = 一个（相机集，设定）" must be limited to the cell sense and the threshold-step sense named, see item 3.
- For h it is simpler to remove the csv name from the header than to define it.
FIX(final): In reports/m4_pred_sec16_template.md, 记号 block (sec16.md lines 40-45): replace the last bullet (line 45) with the following three bullets.

- 相机集：cams16 = 全部 16 路相机（含 6 对视野重叠的相机对）；cams11 = 去掉这 6 对主要重叠之后剩下的 11 路（个别场景仍有小范围重叠，`configs/splits.yaml`）。设定（定义同第 7 节）：full = 同相机再进入和重叠交接都开；plain = 两者都关。
- “格子”或“四格、三格”里的“格”= 一个（相机集，设定）；四格并列的数按 cams11 full / cams16 full / cams11 plain / cams16 plain 的顺序。“阈值高一格、错一格”里的“一格”指阈值网格的一步（0.05）。
- 标准选点（同第 14 节）= 在全部 6 个 tune 场景的均值上选出的取值，不嵌套；s01 的 R1 / R2 值取在这个选点上。

In reports/m4_pred_sec16.py line 124 (table header, sec16.md line 405), replace the header row with:

| 格子 | 行 | 冻结取值（λ 或 α / 阈值） | 六场景标准选点（λ 或 α / 阈值） | 选点在网格边界上的折数（共 6） | 各折选点 |

and append to the sentence above the table (sec16.md line 403), before the colon: "加性行的第一个数是 λ，门控行是 α；各折选点的写法相同".

## 49. L90 [wording] holds=True
QUOTE: 余量用掉得很少：多数身份参照比不做关联高 0.49 到 0.56，R1 下最好一行只高出 0.06 到 0.18。
PROBLEM: Reads ceil − a00 as achievable room and the best row as a share of it. The spec says ceil is a reference, not a strict bound (lines 41, 99), and the record lists 'share of achievable' as over-claim 7 (verify line 955). The numbers agree with the room table (0.485 / 0.559; 0.056 to 0.176).
FIX(reviewer): 与参照行的距离：多数身份参照比不做关联高 0.49 到 0.56，R1 下最好一行高出 0.06 到 0.18。参照行不是严格的上界，这两个数只并列，不读成“可达到的份额”。
VERDICT: Could not refute; the finding holds as a wording problem. The numbers are right, but the framing is not.

**Numbers (my own recomputation, script `C:\Users\leobo\AppData\Local\Temp\claude\aca16734da6d32c8\308ff730-bf2b-44ea-a129-162ed00d8c0c\scratchpad\check16\skeptic\l90.py`):**
- a00 and ceil tune means on the predicted front, from `reports/m4_pred_grid_m4-pred-v1.csv` (6 scenes each): a00 0.190853 / 0.136887, ceil 0.676137 / 0.695986 (cams11 / cams16).
- ceil − a00 is 0.485284 / 0.559098, so "0.49 到 0.56" is correct.
- Best R1 row − a00, from `reports/m4_pred_rows_m4-pred-v1.csv`: cams11 full 0.155675 (oracle_bonus), cams16 full 0.176497 (oracle_bonus), cams11 plain 0.055555 (lin_gt_bonus), cams16 plain 0.079677 (lin_gt_bonus). "0.06 到 0.18" is correct.
- These match the analysis log room table (lines 189-194) and the draft table at lines 83-86.

**Why the wording fails (sec16.md line 90, "余量用掉得很少 … 只高出"):**
- "用掉" treats ceil − a00 as room a method could use up, and "很少" / "只" grade the best row as a share of it. The spec says ceil is a reference and "不是严格的上界" (spec lines 41 and 99).
- The verification record lists this as over-claim 7: "using ceil as an upper bound or 'share of achievable'" (`reports/m4_pred_verify_20261117.md` line 955).
- The single range 0.06 to 0.18 pools plain and full cells against the same reference. The implied ratios are 0.32 / 0.32 in full and 0.11 / 0.14 in plain. Spec line 41 says no plain method row can do the same-camera merging ceil does, and line 99 says the plain position cannot reach 1 and is not compared with full. So part of "很少" is true by construction in plain.

**Refutation attempts that failed:**
- The spec does require reporting ceil − a00 and each row's position between a00 and ceil (lines 92, 99). But that is a described value with caveats; draft line 92 carries them, line 90 does not, and line 90 adds the evaluative words.
- "余量" is spec vocabulary, but spec line 92 ties "没有可读的余量" to best R1 row − a00 < 0.010, not to a share of ceil − a00. The heading at line 79 and the sentence at line 88 are therefore fine; only the first sentence of line 90 is affected.

**On the reviewer's proposed fix:** the direction is right, but its lead-in "与参照行的距离" mislabels the numbers (both are differences from a00, not distances to the reference), and it keeps the pooled plain + full range. My corrected text fixes both.

The rest of line 90 stands: the best row is oracle_bonus in both full cells and lin_gt_bonus in both plain cells, and lin_gt_bonus − a01 under R1 in plain is 0.0042 / 0.0015, below 0.005.

Not checked: nothing was rerun; R1 picks were taken from the rows csv rather than re-derived by my own nested leave-one-out.
FIX(final): Replace the first sentence of sec16.md line 90 ("余量用掉得很少：多数身份参照比不做关联高 0.49 到 0.56，R1 下最好一行只高出 0.06 到 0.18。") with:

两个差并列：多数身份参照比不做关联高 0.49（cams11）和 0.56（cams16）；R1 下最好一行比不做关联高 0.16 到 0.18（full 两格）和 0.06 到 0.08（plain 两格）。参照行不是严格的上界（见 16.2），plain 下的位置到不了 1，所以这两个差不读成“余量用掉了多少”，full 与 plain 也不相比。

Keep the rest of line 90 unchanged ("最好一行在 full 两格是读真值的 oracle 拓扑加性行；在 plain 两格是 Lin(gt) 加同样的加性打分，它与外观基线的差不到 0.005。").
