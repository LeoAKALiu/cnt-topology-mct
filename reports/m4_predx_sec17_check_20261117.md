# 第 17 节草稿的核对记录（`m4-predx-v1`，2026-11-17）

草稿由 `reports/m4_predx_sec17.py` 从模板生成。每一轮：几个视角各自找问题，再对每条意见单独派一个反驳者去核实（默认按“能否证伪”判断）。下面是各轮意见的原文（英文，未改动）、反驳结论和处理。成立的意见都已改进生成脚本或模板后重新生成；不成立的不改。

## 第一轮：数、规格措辞、生成脚本（三个视角）

意见 31 条，反驳后成立 31 条。

### 1.0 [numbers / major] 成立=True，已改

- Where: 结果概要 bullet 1 (draft line 12), and the matching 17.5 bullet 2 (line 829)
- Problem: The draft says the 16.2 multi-match upper bound (0.010 to 0.031) is one to two orders of magnitude larger than the actual double counting. That holds for the full-setting topology rows, but not for the majority-identity reference row, which the same bound also covers (section 16 line 1814: '多数身份参照行和 full 设定下各行之间的差只作带这条说明的描述'). On predicted tracklets that row's actual double counting is 0.0044 to 0.0083, which is 1.2 to 7 times smaller than the bound, so less than one order of magnitude. 17.5 bullet 2 then gives only the non-reference per-point maximum (0.00057) as the actual amount for the 16.2 note, and leaves the reference row out.
- Evidence: reports/m4_predx_decomp_m4-predx-v1.csv, idf1 - idf1_dedup. Label ceil, predicted tracklets (pred and cross): tune mean at F is 0.00438 (cams11) and 0.00579 (cams16), per-point maximum 0.008296. All other full labels: per-point maximum 0.000567 (pred) and 0.000466 (cross). Section 16 bound: reports/M4_progress_20261112.md line 1814, 0.010 to 0.031.
- Proposed fix: Line 12: '第 16 节的多重匹配上界（0.010 至 0.031）比 full 下拓扑各行和外观基线的实际量大一到两个数量级；多数身份参照行的实际量（tune 均值 0.004 / 0.006，每点至多 0.0083）只比上界小 1.2 – 7 倍。' Line 829: '…在预测轨迹段上，full 下各行每个点至多 0.00057，多数身份参照行至多 0.0083；…'
- Refuter: The finding is right. Draft line 12 lists the majority-identity reference row's per-point maximum as 0.00830 and then says the section 16 bound (0.010 to 0.031) "比实际量大一到两个数量级". For that row the claim is false: 0.010/0.0083 is about 1.2 and 0.031/0.0083 is about 3.7, so the gap is well under one order of magnitude. That row is inside the bound's scope. Section 16 (M4_progress_20261112.md, near line 1814) says the note covers "多数身份参照行和 full 设定下各行之间的差", and its sub-bullet already gives the reference row's actual amount as 0.003 to 0.007. I recomputed idf1 - idf1_dedup from reports/m4_predx_decomp_m4-predx-v1.csv. For label ceil at rule F, pred and cross are identical: the cams11 tune mean is 0.00465 (range 0.00259 to 0.00631) and the cams16 mean is 0.00615 (range 0.00318 to 0.00830). The other full labels peak at 0.000567 (pred) and 0.000466 (cross), so for the full rows "一到两个数量级" does hold. One number in the finding is slightly off: the means are 0.0047 / 0.0061, not the 0.00438 / 0.00579 it quotes. This does not change the conclusion. Line 829 (17.5 bullet 2) gives only the full-row maximum, 0.00057, as the actual amount that completes the section 16 note. It leaves out the reference row, which that note also covers and where the actual amount reaches 0.0083.
- Fix applied (refuter's version where given): Line 12: replace '第 16 节的多重匹配上界（0.010 至 0.031）比实际量大一到两个数量级。' with '第 16 节的多重匹配上界（0.010 至 0.031）比 full 下各行在预测轨迹段上的实际量大一到两个数量级；多数身份参照行的实际量（tune 均值 cams11 0.005 / cams16 0.006，每个点至多 0.0083）只比上界小，不到一个数量级。' Line 829: replace '在预测轨迹段上每个点至多 0.00057，' with '在预测轨迹段上，full 下各行每个点至多 0.00057，多数身份参照行每个点至多 0.0083（与上界同一量级），'. Keep the rest of the sentence. Its claim that the category and annotation of the main contrasts do not change refers to the original selection points, and this fix does not touch it.

### 1.1 [numbers / major] 成立=True，已改

- Where: 结果概要 bullet 1 (line 12): '在冻结取值（F）处，full 设定下各行的 tune 均值在预测轨迹段上至多 0.0001（两种历史），GT 前端至多 0.002'
- Problem: '各行' includes the majority-identity reference row, the first row of the 17.2 table, which is 0.00438 / 0.00579 on predicted tracklets, 40 to 60 times the stated maximum. Even without that row, the largest predicted-tracklet mean is 0.000102 (oracle 未调门控, cams16, predicted history), which is slightly above 0.0001.
- Evidence: decomp csv, F, full, tune mean of idf1 - idf1_dedup: ceil pred/cross cams11 0.004380, cams16 0.005790; oracle_gate pred cams16 0.000102 (17.2 table row 'oracle 拓扑 + 未调门控' shows 0.00010). The GT-front maximum is 0.00162 (cho_bonus cams11), consistent with 至多 0.002.
- Proposed fix: '…full 设定下各行（多数身份参照除外）的 tune 均值在预测轨迹段上至多约 0.0001（0.00010，两种历史），GT 前端至多 0.002…'
- Refuter: I recomputed this from reports/m4_predx_decomp_m4-predx-v1.csv, using the gap idf1 − idf1_dedup with rule F on the 6 tune scenes (s01 excluded). The checker's numbers are right.
(1) The majority-identity reference row (row=ceil, setting=none) has tune means of 0.004376 at cams11 and 0.005791 at cams16 on predicted tracklets, under both pred and cross. That row is the first line of the 17.2 table, whose header reads "行（full；多数身份参照不分设定）" and shows 0.00438 and 0.00579. So "full 设定下各行 … 至多 0.0001" contradicts the table it summarises. One could argue setting=none places the row outside "full 设定", but the sentence never says so. The same sentence lists the per-point maximum for the reference row separately, which the reader may take to mean its mean is also under 0.0001.
(2) Leaving that row out, the largest predicted-tracklet mean is pred cams16 oracle_gate (the untuned gate) at 0.000102, shown as 0.00010 in the 17.2 table. The largest under GT history is cross cams16 cho_bonus at 0.000056. Rounded to four decimals, 0.000102 is 0.0001, so this part is only a precision point; the substantive error is the reference row.
The GT-front maximum is gt cams11 cho_bonus at 0.001616. That fits "至多 0.002" and the table value 0.00162.
- Fix applied (refuter's version where given): Replace with: "在冻结取值（F）处，full 设定下各行（多数身份参照行除外）的 tune 均值在预测轨迹段上至多 0.00010（两种历史），GT 前端至多 0.002；多数身份参照行在预测轨迹段上是 0.00438（cams11）/ 0.00579（cams16），GT 前端是 0；每个点的最大值，……". Keep the rest of the bullet as it is.

### 1.2 [numbers / major] 成立=True，已改

- Where: 17.5 bullet 4 (line 831) and 结果概要 bullet 2 (line 13): '预测历史、F 下 cams11 full 的 1a 的差在只留跨相机连接时是“小于”，只留同相机连接时和交互项都是“分不出”；R1、R2 下全部连接都是“分不出”。'
- Problem: This breaks the spec's binding rule (判读: each A2 sentence gives the F class with the R1 and R2 classes beside it in the same sentence, and where the three disagree they are written side by side without picking). For the decomposition parts only F is given, and R1 / R2 are reported only for all links. For the parts, R1 / R2 disagree with F. Under R2, the same-camera-only difference is 大于 at +0.018 (6/0/0, not below 0.010). Under R1 and R2, the interaction is 小于. Summary bullet 2's cams16 full clause has the same gap: R1 1a is 大于 (+0.010, below 0.010), the R1 interaction is only +0.004, so the single-class sentences apply there and same-camera-only is 大于 (+0.007).
- Evidence: reports/m4_predx_decomp_contrasts_m4-predx-v1.csv, mode=pred, cams11 full, 1a: R1 idf1_same +0.0110 4/0/2 分不出, idf1_cross -0.0055 1/0/5 小于*, idf1_inter -0.0063 1/0/5 小于*; R2 idf1_same +0.0178 6/0/0 大于 (below_margin False), idf1_cross -0.0029 2/0/4 分不出, idf1_inter -0.0099 0/0/6 小于*. cams16 full 1a: R1 idf1 +0.0100 5/0/1 大于*, idf1_same +0.0074 6/0/0 大于*, idf1_inter +0.0045 4/0/2. The generated 17.3 sentence (draft line ~497) already carries these.
- Proposed fix: 17.5 bullet 4: '…F 下只留跨相机连接时是“小于”（−0.011），只留同相机连接时和交互项是“分不出”；R1 下只留跨相机“小于”（小于 0.010）、只留同相机“分不出”（+0.011）、交互项“小于”（小于 0.010）；R2 下只留跨相机“分不出”、只留同相机“大于”（+0.018）、交互项“小于”（小于 0.010）；全部连接 R1、R2 都是“分不出”。' Summary bullet 2: add the same R1 / R2 parts, or drop the part classes and point to 17.3. For cams16 full, add 'R1 下 1a 是“大于”（小于 0.010），交互项之差 +0.004，只留同相机“大于”（小于 0.010）、只留跨相机“分不出”；R2 下 1a“分不出”'.
- Refuter: The finding is correct. Spec reports/m4_predx_spec_20261117.md line 45 is binding: in every A2 sentence the F class goes in the same sentence as the R1 and R2 classes, written side by side without picking one, and every listed item gets its sentence. Draft line 831 (17.5 bullet 4) gives the part classes (same-camera only, cross-camera only, interaction) for F only. It then gives R1 and R2 only for all links. Draft line 13 (summary bullet 2) does the same, adding only 'R1、R2 下全部连接都是"分不出"，其余并排见 17.3'. A pointer to another section is not the same sentence. One correction: the text the finding quotes for line 13 is really line 831. Line 13 is worded differently but has the same gap.

I checked the values in reports/m4_predx_decomp_contrasts_m4-predx-v1.csv (mode=pred, full, contrast 1a).

cams11:
- F: idf1 −0.0147 小于; same −0.0024 分不出*; cross −0.0106 小于; inter −0.0017 分不出*.
- R1: idf1 −0.0008 分不出*; same +0.0110 4/0/2 分不出 (no margin note); cross −0.0055 1/0/5 小于*; inter −0.0063 1/0/5 小于*.
- R2: idf1 +0.0050 分不出*; same +0.0178 6/0/0 大于 (below_margin False); cross −0.0029 2/0/4 分不出*; inter −0.0099 0/0/6 小于*.

So R1 and R2 disagree with F on all three parts. That is exactly the case where the spec requires them side by side.

cams16, where line 13 gives only F (interaction +0.016, so the "相当一部分" sentence is used):
- R1: idf1 +0.0100 5/0/1 大于*; inter +0.0045 4/0/2 分不出. Because |inter| is below 0.010 under R1, the single-class sentences apply: same +0.0074 6/0/0 大于*, cross −0.0019 分不出*.
- R2: idf1 +0.0061 分不出*; same +0.0062 大于*; cross −0.0006 分不出*; inter +0.0005 分不出*.

The 17.3 table rows (sec17.md lines 100-102 and 112-114) show the same values, so the draft already has the numbers and only leaves them out of the sentences.
- Fix applied (refuter's version where given): Replace line 831's first sentence with: '拆开连接后，预测历史下 cams11 full 的 1a：F 下只留跨相机连接时是"小于"（−0.011），只留同相机连接时是"分不出"（−0.002），交互项之差是"分不出"（−0.002）；R1 下分别是"小于"（小于 0.010）、"分不出"（+0.011）、"小于"（小于 0.010）；R2 下分别是"分不出"、"大于"（+0.018）、"小于"（小于 0.010）；全部连接 F 下"小于"（−0.015），R1、R2 下"分不出"。' Keep the rest of the bullet as it is.

In line 13, make the cams11 clause the same, so it no longer relies on '其余并排见 17.3'. For cams16, change it to: 'cams16 full 的 1a 在 F 下"大于"（+0.016），有相当一部分只在两类连接同时存在时出现（交互项之差 +0.016）；R1 下 1a"大于"（小于 0.010），交互项之差 +0.004，只留同相机连接时"大于"（小于 0.010）、只留跨相机连接时"分不出"；R2 下 1a"分不出"，只留同相机"大于"（小于 0.010）、只留跨相机和交互项"分不出"。'

If any only-cross-camera sentence has a nonzero n_detour difference, it needs the spec's tail clause '含经另一相机连回同一相机的段'. I did not check n_detour.

### 1.3 [numbers / major] 成立=True，已改

- Where: 17.6 item 2 (line 837): 'plain 两格没有 (a)，那里的降低都小于 0.010、R1 下分不出。'
- Problem: As written ('那里的降低都'), the sentence is false. In plain, the four gated rows drop by 0.014 to 0.040 and stay 小于 under R1 (and R2). Cho 宽's own scoring drops by 0.013 / 0.020 and is 小于 under R1. Only 本文 and oracle 加性 match the description. The sentence also contradicts summary bullet 3 ('用门控的四行在每一格都降得更多（0.014 至 0.094）') and the B2 table.
- Evidence: reports/m4_predx_history_m4-predx-v1.csv, plain: em_gate cams11 F -0.0143, R1 -0.0126 小于; em_gatea cams11 F -0.0197, R1 -0.0191; oracle_gate cams16 F -0.0318; oracle_gatea cams16 F -0.0390, R1 -0.0402; chow cams11 F -0.0128, R1 -0.0140 小于; chow cams16 F -0.0198, R1 -0.0196 小于 (all 0/0/6, below_margin False).
- Proposed fix: 'plain 两格没有 (a)，那里本文和 oracle 加性的降低都小于 0.010、R1 下分不出；用门控的四行和 Cho 宽自己的打分在 plain 也降低，不小于 0.010，R1 下仍是“小于”。'
- Refuter: I checked the plain rows of reports/m4_predx_history_m4-predx-v1.csv. Item 2's sentence is right only for 本文 (em_bonus) and oracle 加性 (oracle_bonus):
- em_bonus, F: cams11 -0.0067, cams16 -0.0030. R1: -0.0023 and -0.0001, both 分不出.
- oracle_bonus, F: -0.0091 and -0.0094. R1: +0.0014 and -0.0001, both 分不出.

All other topology rows break the literal claim '那里的降低都小于 0.010、R1 下分不出'. Every one of these rows is 0/0/6 with below_margin False:
- The four gated rows (em_gate, em_gatea, oracle_gate, oracle_gatea) under F: cams11 -0.0143, -0.0197, -0.0200, -0.0246; cams16 -0.0266, -0.0321, -0.0318, -0.0390.
- The same four rows under R1: cams11 -0.0126, -0.0191, -0.0205, -0.0269; cams16 -0.0252, -0.0296, -0.0320, -0.0402. All are 小于.
- Cho 宽 (chow), F: -0.0128 and -0.0198. R1: -0.0140 and -0.0196, both 小于.

The sentence also clashes with summary bullet 3 (line 14: '用门控的四行在每一格都降得更多（0.014 至 0.094）').

This matters for the point the sentence makes. Spec limit 2(a) covers the self transitions in the fitted EM and oracle topologies, and the gated rows use those same topologies. Plain has no self edges, yet the gated rows still drop by more than 0.010 there and stay 小于 under R1. So for the gated rows, (a) is not a necessary condition for the drop. As written, the sentence hides that.

The finding's '0.014 至 0.040' mixes the F and R1 values; under F alone the range is 0.014 to 0.039. Otherwise its evidence matches the file.
- Fix applied (refuter's version where given): Replace the clause with: 'plain 两格没有 (a)，那里本文和 oracle 加性的降低都小于 0.010、R1 下分不出；用同样拓扑的门控四行在 plain 两格 F 下降低 0.014 至 0.039、R1 下仍是“小于”，所以 (a) 对门控行不是这个降低的必要条件。' Cho 宽 in plain is already listed in item 1 (−0.013 / −0.020), so it does not need repeating here.

### 1.4 [numbers / minor] 成立=True，已改

- Where: 17.6 item 2 (line 837): '(b) 本文拓扑的拟合选项不是这个降低的必要条件（不用 EM 的 oracle 加性降得更多…）；(c) 映射身份与真值身份之别也不是必要条件（不用身份的本文也降低）'
- Problem: This draws a necessary-condition conclusion across rows, which goes beyond what the data show and beyond the spec ('B 分不开'; the section must not answer 'why'). (b) acts only on the EM rows. The fact that the oracle row drops does not show that 本文's own drop would occur without (b). Likewise, 本文 dropping does not show that oracle 加性's drop would occur without (c). The data show only that a drop occurs in a row that (b) does not touch, and in a row that (c) does not touch.
- Evidence: Spec line 60 (limitation 2: 'B 分不开'), spec line 12 ('不回答“为什么”'). History csv, F: oracle_bonus -0.0467 / -0.0205 / -0.0091 / -0.0094; em_bonus -0.0266 / -0.0120 / -0.0067 / -0.0030. These are separate rows.
- Proposed fix: '数据只给出：不受 (b) 影响的 oracle 加性也降低（四格都比本文降得多），不受 (c) 影响的本文也降低；(b)、(c) 在各自作用的那一行里有多大，分不出。'
- Refuter: The finding holds. Spec line 60 says (b), the EM fit options, acts only on 本文's topology, and (c), mapped versus true identities, acts only on the oracle. It says "B 分不开" for the three confounds. Spec line 12 says the section must not answer "为什么". The draft's "(b) … 不是这个降低的必要条件" and "(c) … 也不是必要条件" are counterfactual causal claims, and they rest only on cross-row comparisons.

The F rows in reports/m4_predx_history_m4-predx-v1.csv show oracle_bonus dropping by -0.0467, -0.0205, -0.0091 and -0.0094 (cams11 full, cams16 full, cams11 plain, cams16 plain). em_bonus drops by -0.0266, -0.0120, -0.0067 and -0.0030. So oracle 加性, which (b) does not touch, falls more than 本文 in all four F cells, and 本文, which (c) does not touch, also falls. That shows only that each row drops. It does not show that 本文's drop would happen without (b), or that the oracle's drop would happen without (c). Both rows also carry (a) in full and the zone change from limitation 1. The parenthetical "(b) 预期的方向又偏向 GT 历史" repeats the spec's a priori expectation; it is not a measured quantity.

The "not needed" wording comes from the verification record (reports/m4_predx_verify_20261117.md, lines 73 and 93). The draft repeats it, but that record does not make it a supported claim, and it conflicts with the draft's own first sentence of item 2 ("三样东西…都分不出各自的大小"). One gap in the proposed fix: "四格都比本文降得多" is true only under F, and the two plain cells are below 0.010, so the fix should say both.
- Fix applied (refuter's version where given): Replace the (b) and (c) clauses in 17.6 item 2, and the same text in reports/m4_predx_sec17_template.md line 151, with: '数据只给出：(b) 不作用的 oracle 加性在 F 下四格也降低，且四格都比本文降得多（cams11 / cams16 full −0.047 / −0.020 对 −0.027 / −0.012；plain 两格都小于 0.010）；规格预期 (b) 的方向偏向 GT 历史，本文在 F 下四格仍降低。(c) 不作用的本文也降低。(b) 在本文一行、(c) 在 oracle 一行各有多大，本实验分不出。' Keep the (a) clause after this unchanged.

### 1.5 [numbers / minor] 成立=True，已改

- Where: 17.6 item 3 (line 838): '（`reports/m4_pred.py` 的 `adjacency` 调用 `scripts/m4_tune_lin.py` 的 `oracle_edges`）'
- Problem: The call chain is attributed wrongly. `adjacency` is defined in scripts/m4_tune_lin.py, not in reports/m4_pred.py, and `oracle_edges` is defined in scripts/m4_tune_cho.py.
- Evidence: reports/m4_pred.py:40 'from m4_tune_lin import adjacency' and :172 'adjacency(cams, hist, m3)'; scripts/m4_tune_lin.py:27 'from m4_tune_cho import oracle_edges', :44-45 'def adjacency(...): ... 'gt': oracle_edges(hist, cams, m3)'.
- Proposed fix: '（`reports/m4_pred.py` 调用 `scripts/m4_tune_lin.py` 的 `adjacency`，其中 Lin(gt) 的邻接来自 `scripts/m4_tune_cho.py` 的 `oracle_edges`）'
- Refuter: The finding holds. Line 838 of sec17.md says that `adjacency` in reports/m4_pred.py calls `oracle_edges` in scripts/m4_tune_lin.py. Both locations are wrong. reports/m4_pred.py does not define `adjacency`. It imports it at line 40 (`from m4_tune_lin import adjacency`) and calls it at line 172 (`adjacency(cams, hist, m3)`). `adjacency` is defined in scripts/m4_tune_lin.py at lines 44-45, where it returns `'gt': oracle_edges(hist, cams, m3)`. `oracle_edges` itself comes from scripts/m4_tune_cho.py: m4_tune_lin.py imports it at line 27 (`from m4_tune_cho import oracle_edges`), and its docstring at line 8 also points to scripts/m4_tune_cho.oracle_edges. The substance of the sentence is still right. Lin(gt)'s adjacency is built from oracle_edges over whatever history it is given (mapped identities on the predicted history, GT identities on the GT history), so only the file and function attribution needs fixing.
- Fix applied (refuter's version where given): Replace the parenthetical on line 838 with: （`reports/m4_pred.py` 调用 `scripts/m4_tune_lin.py` 的 `adjacency`，其 `gt` 邻接来自 `scripts/m4_tune_cho.py` 的 `oracle_edges`）. Edit the same text in reports/m4_predx_sec17_template.md (or in reports/m4_predx_sec17.py if the generator holds it) and re-render.

### 1.6 [numbers / minor] 成立=True，已改

- Where: 17.6 item 1 (line 836) and 结果概要 bullet 5 (line 16): 'plain 下四个对手自己的打分…的换历史效应在 F 下也都是“小于”'
- Problem: The class rule requires a note whenever |mean| < 0.010. Six of the eight items are below 0.010 (Cho, Lin(all) and Lin(gt) in both plain cells), and the hand-written sentences carry no note. Only Cho 宽 is at or above 0.010.
- Evidence: History csv, F, plain: cho -0.0051 / -0.0081, lin_all -0.0077 / -0.0055, lin_gt -0.0079 / -0.0093 (below_margin True); chow -0.0128 / -0.0198 (below_margin False). The B2 table marks these as 小于（小于 0.010）.
- Proposed fix: Line 836: '…在 F 下也都是“小于”（除 Cho 宽外均小于 0.010）（cams11 plain：…）'. Line 16: add the same parenthesis.
- Refuter: The finding holds. I checked reports/m4_predx_history_m4-predx-v1.csv. For the four opponent rows (rule F, plain), all are 小于 with a 0/0/6 split. Six of the eight have below_margin=True: cams11 cho −0.00509, lin_all −0.00765, lin_gt −0.00793; cams16 cho −0.00811, lin_all −0.00553, lin_gt −0.00932. Only chow is at or above 0.010 (cams11 −0.01276, cams16 −0.01980; below_margin=False).

The spec, reports/m4_predx_spec_20261117.md line 28, says a note is added when |mean|<0.010. The draft's own tables write such cells as 小于（小于 0.010）. Line 16 of the same bullet already adds this note for 本文 and oracle 加性 (“F 下‘小于’都小于 0.010”). The next clause, about the opponents, drops it. Line 836 gives the raw numbers, but it still has no note, and its rounded −0.008/−0.009 values do not stand in for one. So both sentences call all eight effects plain “小于”, while six of them need the note.
- Fix applied (refuter's version where given): Line 16: change to ‘plain 下四个对手自己的打分（不用本文或 oracle 的拓扑）的换历史效应在 F 下也都是“小于”（除 Cho 宽外都小于 0.010）。’ Line 836 (17.6 item 1): change to ‘…它们的换历史效应在 F 下也都是“小于”（除 Cho 宽外都小于 0.010）（cams11 plain：Cho −0.005、Cho 宽 −0.013、Lin(all) −0.008、Lin(gt) −0.008；cams16 plain：−0.008、−0.020、−0.006、−0.009），…’. If line 836 comes from the template, make the edit in reports/m4_predx_sec17_template.md or in reports/m4_predx_sec17.py, not in the rendered file. Better still, have the generator write the parenthesis from the below_margin column, so the note stays in step with the data.

### 1.7 [numbers / minor] 成立=True，已改

- Where: 17.5 bullet 3 (line 830): '这个差在 plain 两格小于 0.010、R1 下分不出（…），只在 full 两格三种规则下都是“小于”。'
- Problem: The sentence sets plain ('小于 0.010') against full, which implies that every full item is at or above 0.010. 本文 in cams16 full is below 0.010 under R1 and R2, and the required note is missing.
- Evidence: History csv, em_bonus cams16 full: R1 -0.0086 1/0/5 小于 below_margin True; R2 -0.0058 1/0/5 小于 below_margin True.
- Proposed fix: '…只在 full 两格三种规则下都是“小于”（本文 cams16 full 的 R1、R2 小于 0.010）。'
- Refuter: I checked the finding against the files and it holds. The sentence at sec17.md line 830 puts plain ('小于 0.010') against full, where the difference is '小于' under all three rules. A reader takes that to mean no full item needs the 0.010 note. reports/m4_predx_history_m4-predx-v1.csv says otherwise for 本文 (em_bonus) in cams16 full:
- row 65: R1 -0.008634, 1/0/5, 小于, below_margin True
- row 66: R2 -0.005792, 1/0/5, 小于, below_margin True

The spec (reports/m4_predx_spec_20261117.md line 28) requires the note whenever |mean| < 0.010, and the sentence leaves it out.

The other full items for 本文 and oracle 加性 are at or above 0.010, so they need no note:
- em_bonus cams11 full: F -0.0266, R1 -0.0134, R2 -0.0104
- em_bonus cams16 full: F -0.0120
- oracle_bonus in both cams11 full and cams16 full: every |mean| is at least 0.0205

So the missing note covers exactly two items: cams16 full em_bonus under R1 and R2.
- Fix applied (refuter's version where given): Replace the end of the clause with: '…只在 full 两格三种规则下都是“小于”（其中本文在 cams16 full 的 R1、R2 下小于 0.010：−0.0086、−0.0058）。' Leave the rest of the sentence as it is.

### 1.8 [numbers / minor] 成立=True，已改

- Where: 17.1 bullet 1 (line 20): '提交前做过一轮独立评审（26 条意见，核实后 25 条照改，列在规格文末）'
- Problem: This misstates the spec. Per the spec, 25 of the 26 points were upheld, and the 26th was not upheld but was implemented anyway, so all 26 led to changes.
- Evidence: reports/m4_predx_spec_20261117.md line 95: '26 条意见，25 条成立…1 条（cross 选点的核对）不成立但照做了'.
- Proposed fix: '（26 条意见，核实后 25 条成立；26 条都照改，其中 1 条不成立但照做，列在规格文末）'
- Refuter: The finding holds. The draft sec17.md line 20 says '26 条意见，核实后 25 条照改'. The spec, reports/m4_predx_spec_20261117.md line 95, says '26 条意见，25 条成立……1 条（cross 选点的核对）不成立但照做了', and lines 97-101 list the changes. Line 100 includes '加 cross 选点核对', which is the change made for the point that was not upheld. So 25 points were upheld, but all 26 led to changes. Saying '25 条照改' is a miscount and reads as if one point was rejected. The proposed fix gets the facts right, but it uses '成立'. That word is on the banned list for results. This is not a result, but it is safer to leave it out.
- Fix applied (refuter's version where given): 提交前做过一轮独立评审（26 条意见，核实后 25 条有据，另 1 条（cross 选点的核对）无据但也照做；26 条都改了，改动列在规格文末“评审后的修订”一节）

### 1.9 [numbers / minor] 成立=True，已改

- Where: 17.1 bullet 1 (line 20): '另用合成数据把分析脚本从头跑通'
- Problem: Nothing in the repo or run record supports this claim. The spec, the dc8d6b3 commit message, the verification record and the analysis script do not mention a synthetic-data run.
- Evidence: grep for 合成 / synthetic in reports/m4_predx_spec_20261117.md, reports/m4_predx_analysis.py and reports/m4_predx.py: no hits. The dc8d6b3 commit message mentions only the pre-run review.
- Proposed fix: Cite where the synthetic run is recorded (file or commit), or delete the clause.
- Refuter: The finding holds. Nothing records a synthetic-data run of the analysis script. reports/m4_predx_analysis.py has no selftest, synthetic or random-data path: a grep for selftest, 自检, fake and random finds nothing in it. The spec (lines 78-101: 探测, 运行与输出, 评审后的修订) describes only the GT-front s10 cams11 probe and the pre-run review, and never mentions synthetic data. The dc8d6b3 commit message mentions only the pre-run review. The verification record, the run log, the analysis log and the run directory contain no 'selftest' or 'synthetic'. A repo-wide grep finds 合成数据 among the predx files only in the template line that produced this draft line (reports/m4_predx_sec17_template.md:20). Earlier specs (m4_sym_select, m4_completeness) say their analysis scripts have such self-tests, so the clause looks carried over from that pattern. One nuance the checker missed: the run script, not the analysis script, has a toy synthetic self-test (reports/m4_predx.py:348-368, `--selftest`, random 30-tracklet score matrices plus a toy IDF1 double-count case). Even so, no file or commit records that it was run. As written, the claim names the wrong script and has no record behind it.
- Fix applied (refuter's version where given): Edit the template reports/m4_predx_sec17_template.md line 20 and regenerate the section. Delete '，另用合成数据把分析脚本从头跑通' so the line reads '……（26 条意见，核实后 25 条照改，列在规格文末）；探测只在 GT 前端 s10 cams11 的 F 点上做，……'. Optionally write instead '运行脚本带一个用合成数据的自检（`reports/m4_predx.py --selftest`：连接与 assoc.link 一致、去重 IDF1 的玩具例），这次没有留下运行记录'. Write 'ran and passed' only if the self-test is first rerun now and its output is recorded.

### 1.10 [numbers / minor] 成立=True，已改

- Where: 17.1 bullet 3 (line 22): '分析脚本的核对 0 – 6 都通过（`reports/m4_predx_analysis_m4-predx-v1.log` 前 8 行）'
- Problem: The citation is imprecise. The first 8 log lines are checks 1, 2, 3, 4, the plain same-camera report, 4b, 5 and 6. Check 0 (git status clean) has no log line; it is an assertion in the script.
- Evidence: Analysis log lines 1-8 begin with 'check 1 passed' … 'check 6 passed'. reports/m4_predx_analysis.py:44-46 runs git status --porcelain with no print.
- Proposed fix: '核对 0（提交状态，脚本内断言，无日志行）和核对 1 – 6 都通过（日志前 8 行）'
- Refuter: I checked this and the finding holds. Draft line 22 of sec17.md says checks 0 – 6 all passed and cites the first 8 lines of reports/m4_predx_analysis_m4-predx-v1.log. Those 8 lines are, in order: 'check 1 passed', 'check 2 passed', 'check 3 passed', 'check 4 passed', a line starting 'report:' (plain points with a same-camera link: 0 of 1092), 'check 4b passed', 'check 5 passed' and 'check 6 passed'. None of them covers check 0. The spec (reports/m4_predx_spec_20261117.md:68) defines check 0 as git status being clean for the spec, the two scripts and the m4-pred-v1 grid, rows and front-end file list. In reports/m4_predx_analysis.py, check 0 is the function committed() (lines 43-46, called at line 240). It only asserts `not st` and prints nothing, so the log has no line for it. Check 0 did pass, because a failure would have stopped the script before it wrote the log. The problem is only that the cited log lines do not show it. The prose after the colon on line 22 also describes checks 1-6 and the plain-report line, but says nothing about what check 0 checked. This is a citation error, not a wrong number.
- Fix applied (refuter's version where given): Replace the opening of line 22 with: '分析脚本的核对 0 – 6 都通过：核对 0（规格、两个脚本和 `m4-pred-v1` 的输出与提交一致）是脚本里的断言，不过就停，日志没有对应的行；核对 1 – 6 见 `reports/m4_predx_analysis_m4-predx-v1.log` 前 8 行（第 5 行是 plain 同相机连接的报告，不是核对）：' and keep the rest of the line as it is.

### 1.11 [spec / major] 成立=True，已改

- Where: sec17.md line 830 (17.5, third bullet): "历史一侧换成 GT 轨迹段后，本文和 oracle 加性在预测轨迹段上的 IDF1 在四格、F 下都低于用预测历史时，1a 在四格、F 下仍没有一格是“大于”。"
- Problem: "仍" is wrong. With the predicted history, 1a was 大于 in cams16 full under F. With the GT history it is 分不出. So the swap removed the only 大于 cell; it did not leave things as they were. The sentence also does not open with "tune 上（事后），预测轨迹段上……".
- Evidence: Draft line 553 (B1 F table): cams16 full 1a, predicted history +0.016 (6/0/0) 大于, GT history +0.004 (4/0/2) 分不出, classified "类别变了". The same values are in reports/m4_predx_contrasts_m4-predx-v1.csv, front=cross, cams16, full, 1a, F: diff_tune_pred=+0.016 class_pred=大于.
- Proposed fix: Rewrite as: "tune 上（事后），预测轨迹段上，历史一侧换成 GT 轨迹段（区域和拓扑两样）后，1a 在四格、F 下没有一格是“大于”（预测历史下 cams16 full 是“大于”，+0.016，换后是“分不出”，+0.004）".
- Refuter: The finding holds. Line 830 of sec17.md says "1a 在四格、F 下仍没有一格是“大于”". The word 仍 says that 1a also had no 大于 under the predicted history, which is false. In reports/m4_predx_contrasts_m4-predx-v1.csv, row 70 (cross, cams16, full, 1a, F) has class_pred=大于, diff_tune_pred=+0.01613 (wzl_pred 6/0/0), class=分不出 and diff_tune=+0.00415 (4/0/2), and vs_pred=类别变了. Draft line 553 shows the same values. Section 16 of M4_progress_20261112.md (lines 1945 and 2149) also names cams16 full under F as the only 1a reading that is 大于 and not below 0.010 on the predicted front. So the swap turned the one 大于 cell into 分不出 instead of leaving things unchanged, and 仍 hides that change. The finding's second point also holds, though it matters less. Spec line 50 requires every result sentence to begin "tune 上（事后），预测轨迹段上……". The draft attaches the prefix to a different clause ("tune 上（事后）的交叉没有给出这种情形"), and the result clause never says it is about the predicted tracklets. A further gap: spec line 45 requires R1 and R2 classes in the same sentence as F, and the sentence gives only F. From the CSV, 1a on cross is never 大于 under R1 or R2 either: rows 3, 4, 33, 34, 71, 72 and 101 are 分不出, and row 102 (cams16 plain, R2) is 小于 at −0.003 (below 0.010).
- Fix applied (refuter's version where given): Replace the sentence after the colon on line 830 with: "tune 上（事后），预测轨迹段上，历史一侧换成 GT 轨迹段（区域和拓扑两样）后，本文和 oracle 加性的 IDF1 在四格、F 下都低于用预测前端自己的历史时；1a 在四格、F 下没有一格是“大于”（R1 下四格都是“分不出”，R2 下三格“分不出”、cams16 plain “小于”且小于 0.010）。预测历史下 1a 唯一的“大于”是 cams16 full（F，+0.016，6 / 0 / 0），换成 GT 历史后是“分不出”（+0.004，4 / 0 / 2）。" Keep the rest of the bullet ("所以论文里不能写……") unchanged.

### 1.12 [spec / major] 成立=True，已改

- Where: sec17.md line 830 (17.5): "能写的只到：在这一个检测器和跟踪器、6 个 tune 场景上，历史和被评估的轨迹段来自同一种前端时，本文和 oracle 加性的 IDF1 高于两者混用时"
- Problem: This overgeneralises. Only one mix was run: GT history with predicted evaluation. The GT-history / GT-evaluation case is on other tracklets and cannot be compared (spec A3: "两种前端之间不比差的大小"). "同一种前端 vs 混用" also reads the B2 "小于" as a front-matching effect. The spec says the full "小于" also fits limitation 2 and must not be read on its own; this sentence carries no limitation-2 caveat. The prefix "第 16 节留下的一个可能是“……历史一侧的轨迹段太碎”" is attributed to section 16, but section 16 has no such statement.
- Evidence: Spec line 49: "full 下的“小于”同时符合限制第 2 条的解释，不单独读成历史一侧更差". Spec line 36 (A3). reports/m4_predx_history_m4-predx-v1.csv only compares cross with pred on predicted tracklets. A grep of reports/M4_progress_20261112.md from line 1743 finds no "太碎"; section 16.8 (line ~2226) only says the history and evaluation fronts were swapped together.
- Proposed fix: Replace with: "tune 上（事后），预测轨迹段上，把历史一侧从预测轨迹段换成 GT 轨迹段（区域和拓扑两样）后，本文和 oracle 加性 F 下四格都是“小于”；full 两格的“小于”同时符合规格限制第 2 条的解释，不单独读成历史一侧更差". Rephrase the 第 16 节 attribution as this section's own question, or cite the section-16 line that raises it.
- Refuter: I checked this against the files and the finding holds. (1) The sentence is presented as what the paper "能写", but it drops the required opening "tune 上（事后），预测轨迹段上……" (spec line 50). It also reads as a general claim that "same front beats mixed fronts", yet reports/m4_predx_history_m4-predx-v1.csv only holds cross − pred. Both of those evaluate predicted tracklets, and the only mix tested is GT history with predicted evaluation. The GT/GT case is evaluated on other tracklets, and spec line 36 (A3) says "两种前端之间不比差的大小", so the general reading cannot be made. (2) The sentence says "只在 full 两格三种规则下都是'小于'" but does not add the binding caveat from spec line 49: "full 下的'小于'同时符合限制第 2 条的解释，不单独读成历史一侧更差". The "同一种前端 vs 混用" framing turns B2 into a front-matching effect, while limitation 1 (regions) and limitation 2 (a)/(b)/(c) are alternative explanations the spec says B cannot separate. Pointing to 17.6 for "why" does not stop the sentence's own framing from claiming a mechanism. (3) The history CSV also shows that cams16 full em_bonus is "小于" with |mean| < 0.010 under R1 (−0.0086) and R2 (−0.0058). The draft's "full 两格三种规则下都是'小于'" leaves out that note, which the class rule requires. (4) The quoted phrase attributed to section 16, "预测前端上 1a 不是'大于'，是历史一侧的轨迹段太碎", does not appear in section 16 (M4_progress lines 1743 onward have no "太碎"). The closest statements are section 16 lines ~2072 and ~2226, which name "拓扑学差了 / 关联难了 / 取值不合适了" and say the history and evaluation fronts were swapped together. Line ~2220 lists the GT-history × predicted-evaluation cross as a possible follow-up. The quotation marks therefore attribute words to section 16 that it does not contain. The class values I checked are right: F is "小于" in all four cells for both em_bonus and oracle_bonus, plain |mean| < 0.010, R1 plain is "分不出", and R2 plain oracle_bonus is "小于".
- Fix applied (refuter's version where given): Replace the 第 16 节 sentence and the "能写的只到" sentence of 17.5 with: "第 16 节（16.8）没有分开历史一侧和被评估一侧的前端（两者一起换），并把'GT 前端学拓扑、预测前端做关联'的交叉列为可做的事。tune 上（事后），预测轨迹段上，把历史一侧从预测轨迹段换成 GT 轨迹段（区域和拓扑两样）后，本文和 oracle 加性的换历史效应在 F 下四格都是'小于'：plain 两格均值小于 0.010，R1 下分不出（R2 下 oracle 加性仍是'小于'，小于 0.010）；full 两格三种规则下都是'小于'（cams16 full 本文 R1、R2 下均值小于 0.010）。full 两格的'小于'同时符合规格限制第 2 条的解释，不单独读成历史一侧更差；这里只比同一批预测轨迹段上的两种历史，不与 GT 前端比。1a 在 F 下四格仍没有一格是'大于'。所以论文里不能写'换成干净的历史就能把预测前端上的关系找回来'。为什么，本实验分不开（17.6）。" Do not write "同一种前端时……高于两者混用时".

### 1.13 [spec / major] 成立=True，已改

- Where: sec17.md line 829 (17.5, second bullet): "第 16 节 full 两格的多重匹配注可以补上实际量：在预测轨迹段上每个点至多 0.00057"; also line 12: "第 16 节的多重匹配上界（0.010 至 0.031）比实际量大一到两个数量级"
- Problem: Section 16's multi-match note covers the majority-identity reference row as well as the full rows. On predicted tracklets that row's actual double count reaches 0.0083, the same order as the 0.010 bound. "至多 0.00057" and "大一到两个数量级" are only true for the method rows. "可以补上实际量" also suggests editing section 16's note, but the spec allows only the forward reference.
- Evidence: reports/M4_progress_20261112.md line 1814: "按规格，多数身份参照行和 full 设定下各行之间的差只作带这条说明的描述". Draft line 59: "多数身份参照行（预测轨迹段，两种历史）0.00830 / 0.00830". Draft lines 46-47: reference row tune mean 0.00438 / 0.00579. Spec line 3: section 16's only change is the forward-reference sentence.
- Proposed fix: Bullet 2: "full 各行在预测轨迹段上每个点至多 0.00057；多数身份参照行至多 0.0083，与上界同量级". Drop "可以补上" and say the actual amounts are recorded here, with section 16 getting only the forward reference. Line 12: limit "大一到两个数量级" to the method rows.
- Refuter: The finding holds. The clearest error is in line 12; line 829 is unqualified and also implies editing section 16.

1. Line 12 is wrong for one of the values it just listed. The same sentence gives the majority-identity reference row on predicted tracklets as 0.00830 / 0.00830. It then says the bound (0.010 to 0.031) is one to two orders of magnitude larger than the actual amount. That is only true for the full method rows: 0.010/0.00057 ≈ 18 and 0.031/0.00057 ≈ 54. For the reference row it is false: 0.0083 is the same order as 0.010. The tune means in draft lines 46-47 (0.00438 / 0.00579) confirm this.

2. Section 16's note covers the reference row too. M4_progress line 1814 says "多数身份参照行和 full 设定下各行之间的差只作带这条说明的描述". Section 16 also already recorded the reference row's actual amount at line 1816 (0.003 to 0.007 on tune), so the reference row was never the unknown part. That makes "第 16 节 full 两格的多重匹配注" plus a bare "至多 0.00057" incomplete: 0.00057 is the maximum over the full method rows only.

3. "可以补上实际量" conflicts with spec line 3. That line says section 16's numbers, readings and multi-match note stay as they are, and its only change is the sentence "实际量见第 17 节（事后，m4-predx-v1）" after 16.2 and 16.8. Spec line 98 says the same.

Limits of the finding:
- Line 829's 0.00057 is accurate as a figure for the full method rows. The topology rows are the part section 16 could not compute (lines 1816 and 2230). So the error there is a missing qualifier and the "补上" wording, not a wrong number.
- The GT-front maximum of 0.00719 does not bear on the bound, because the bound is for the predicted front.
- Fix applied (refuter's version where given): Line 12: "full 下各行的实际量（预测轨迹段上每个点至多 0.00057）比第 16 节的多重匹配上界（0.010 至 0.031）小一到两个数量级；多数身份参照行（预测轨迹段，两种历史）至多 0.0083，与上界同量级（第 16 节已记 tune 上 0.003 到 0.007）。"

Line 829: "第 16 节 16.2 和 16.8 的多重匹配说明不改，只加一句前向引用；实际量记在本节 17.2：full 下各行在预测轨迹段上每个点至多 0.00057，多数身份参照行至多 0.0083、与上界同量级；在原选点上去重后，主要对比的类别和加注一项不变。R1 / R2 没有按去重 IDF1 重选，这一句只管原选点。"

Make both edits in reports/m4_predx_sec17_template.md and re-render, rather than editing sec17.md by hand.

### 1.14 [spec / major] 成立=True，已改

- Where: sec17.md line 837 (17.6 item 2): "数据只给出：(b) 本文拓扑的拟合选项不是这个降低的必要条件（不用 EM 的 oracle 加性降得更多…）；(c) 映射身份与真值身份之别也不是必要条件（不用身份的本文也降低）"
- Problem: This is a causal reading ("necessary condition"), which the spec rules out: B "不回答为什么" and changes several things at once. The inference also crosses rows. Oracle 加性 falling without (b) says nothing about whether (b) matters for 本文's fall, and 本文 falling without (c) says nothing about the oracle row. Region relabelling (limitation 1) and (a) change for every row, so neither confound is isolated.
- Evidence: Spec line 12: "不回答“为什么”：B 同时换了区域、拓扑和它们带的几样东西". Spec line 60: "B 分不开". The verification record (reports/m4_predx_verify_20261117.md line 93) is the source of the wording, but it is a reviewer note, not a spec-allowed sentence.
- Proposed fix: Keep only the descriptive part: "(b)(c) 都不在的行（例如 oracle 加性不经 EM 拟合，本文不用身份）在 F 下四格也都是“小于”；三样东西和区域一项各自的大小本实验分不开". Remove "必要条件".
- Refuter: The finding holds. Draft 17.6 item 2 (sec17.md line 837) calls (b) and (c) "不是这个降低的必要条件". That is a causal claim about what produces the drop. Spec line 12 says B does not answer why ("不回答“为什么”"), spec line 60 says "B 分不开", and spec line 50 bans inferential sentences. The draft's own 17.5 also says "为什么，本实验分不开（17.6）". The reasoning also crosses rows. (b) acts only on the EM row (本文), so the oracle row falling without (b) says nothing about whether (b) matters for 本文's drop. (c) acts only on the oracle row, so 本文 falling without (c) says nothing about the oracle's drop. Region relabelling (limitation 1) changes in every row, so neither (b) nor (c) is isolated. The wording comes from the reviewer note in reports/m4_predx_verify_20261117.md ("The data show only that (b) and (c) are not needed for the drop"), not from a spec-allowed sentence. The descriptive facts are right. In reports/m4_predx_history_m4-predx-v1.csv at rule F, both rows are 小于 in all four cells. em_bonus: cams11 full -0.0266 (0/0/6), cams16 full -0.0120 (1/0/5), cams11 plain -0.0067 (1/0/5, below 0.010), cams16 plain -0.0030 (1/0/5, below 0.010). oracle_bonus: -0.0467 (0/0/6), -0.0205 (0/0/6), -0.0091 (1/0/5, below 0.010), -0.0094 (1/0/5, below 0.010). The proposed fix has its own error, though. It says "(b)(c) 都不在的行（例如 oracle 加性…，本文…）", but each of those two rows carries one of the two (the oracle carries (c), 本文 carries (b)), so neither has both absent. Neither has (b) and (c) both absent. Its "四格也都是“小于”" also leaves out the below-0.010 notes on the plain cells.
- Fix applied (refuter's version where given): Replace the sentence "数据只给出：(b) 本文拓扑的拟合选项不是这个降低的必要条件（…）；(c) 映射身份与真值身份之别也不是必要条件（…）；" with: "数据只给出：不带 (b) 的 oracle 加性（不经 EM 拟合）和不带 (c) 的本文（不用身份），F 下换历史效应在四格都是“小于”（plain 两格小于 0.010）；oracle 加性在 full 两格降得比本文多（cams11 −0.047 对 −0.027，cams16 −0.020 对 −0.012），(b) 事先预期的方向偏向 GT 历史。区域一项（第 1 条）对每一行都在，(b)、(c) 又各只在一行上，这几样各自的大小本实验分不开；" Keep the remaining (a) clause unchanged. Do not use "必要条件" or any other causal wording.

### 1.15 [spec / major] 成立=True，已改

- Where: sec17.md lines 63-535 (17.3): no table of the same-camera share
- Problem: The spec requires the share of same-camera links among all links for every (mode, cell, row). The draft only reports the count of plain points with same-camera links (0 of 1092). No share table appears; every "份额" in the draft is a Shapley share.
- Evidence: Spec line 35: "每个（模式、格、行）报同相机连接占全部连接的份额". The values exist in reports/m4_predx_analysis_m4-predx-v1.log line 453ff (column share_same, e.g. cross cams11 full em_bonus 0.9394, a01 0.7802). A grep of the draft for "占|比例|share" finds no such table.
- Proposed fix: Add a table in 17.3: mode x cell x row, the share of same-camera links among all links (F, with R1 / R2 or a pointer to the csv), from decomp n_same / n_links.
- Refuter: Confirmed. Spec line 35 (reports/m4_predx_spec_20261117.md) is a separate reporting item: "每个（模式、格、行）报同相机连接占全部连接的份额". Its second clause says that for plain only the count of nonzero points is reported. That relaxation covers plain only, so full still needs the share for every (mode, cell, row). The values exist. reports/m4_predx_analysis.py line 308 computes share_same = n_same / n_links, and the log prints them at reports/m4_predx_analysis_m4-predx-v1.log lines 452-453ff. Examples: cross cams11 full a01 0.7802, em_bonus 0.9394, em_gate 0.9414, oracle_bonus 0.9216; every plain row is 0.0000. The draft never prints these values. Its only tables in 17.3 (header lines 69, 98, 127, 158, 187, 216, 245, 324) and 17.4 (lines 778, 803) are contrast or history differences. No table gives per-row absolute link counts or a per-row share. The values 0.78 and 0.93/0.94 appear nowhere in sec17.md. The only related statement is line 22, a check result: "plain 下各行（对手自己的打分除外）没有同相机连接（1092 个点中 0 个）". That line covers the plain half only. Every other "份额" in the draft is a Shapley share (lines 5, 16, 35 and the column headers).
- Fix applied (refuter's version where given): Add a short table to 17.3, generated by reports/m4_predx_sec17.py from the decomp csv in the same way as the log: filter setting != 'none' and the tune SCENES, group by (mode, camera_set, setting, label, rule), take the mean of n_same and n_links, then divide (share_same = mean n_same / mean n_links). Note that this is a ratio of means, as in the log, and not a mean of per-scene ratios. Use rows = mode (gt / pred / cross) x full cell (cams11, cams16) x row (a01, the three opponent +additive rows, ours em_bonus/gate/gatea, oracle bonus/gate/gatea), with columns for share_same under F, R1 and R2 (R2 only for rows that have it). Add one sentence for plain: in every mode, cell and row, including the opponents' own scores, the number of points with a nonzero same-camera share is 0 (of 1092 points for the non-opponent rows). If the table is too long, print F only and add a pointer: "R1 / R2 见 reports/m4_predx_decomp_m4-predx-v1.csv（share_same = n_same / n_links）". Describe it only; do not attach a class.

### 1.16 [spec / major] 成立=True，已改

- Where: sec17.md 17.4 (lines 536-825): no secondary contrasts for the cross
- Problem: The spec says the secondary contrasts are listed without reading ("照列，不判读"). The draft lists only the 9 primary contrasts. None of the secondary contrasts (2w, s_gate_em, s_gate_oracle, s_cho, s_chow, s_lin_all, s_lin_gt) appear anywhere.
- Evidence: Spec line 55: "次要对比和交接 F1 照列，不判读". reports/m4_predx_contrasts_m4-predx-v1.csv, front=cross, primary=False holds contrasts 2w, s_gate_em, s_gate_oracle, s_cho, s_chow, … A grep of the draft for "次要|2w|s_gate" finds nothing.
- Proposed fix: Add a collapsed table of the secondary contrasts on the cross (F / R1 / R2, class, difference, wzl, handoff F1 difference) next to the B1 tables, marked as listed and not read.
- Refuter: The finding is correct. Spec line 55 says "次要对比和交接 F1 照列，不判读", so the secondary contrasts have to be listed. In reports/m4_predx_contrasts_m4-predx-v1.csv, the cross front has primary=False rows for 2w, s_gate_em and s_gate_oracle in all four cells, and also for s_cho, s_chow, s_lin_all and s_lin_gt in the plain cells. Each has F and R1 rows. The generator reports/m4_predx_sec17.py only goes through PRIMARY = ['1a','1b','1c','ref','2_cho','2_lin_all','2_lin_gt','3a','3b'] (line 21). B1 at lines 99-120 uses only con[con.primary]. A1 at line 93 also filters dc.primary. Nothing in the script renders the non-primary rows. A grep of sec17.md for 次要|2w|s_gate|s_cho|s_lin|照列|不判读 finds nothing. The only mention is in the verification paragraph at line 25 ("R1 / R2 和其余对比没有重算"), which does not list them. Handoff F1 is listed, but only for the primary contrasts, in the last column of the B1 tables (lines 542/583/624). Section 16 does have the required item, as 16.6 "次要对比、交接指标和 s01": a table with columns for cell, contrast, F difference (pos/zero/neg), class, R1 difference, class, GT-front F, class. Section 17 has nothing equivalent, so a required item is missing.
- Fix applied (refuter's version where given): In reports/m4_predx_sec17.py, add a block after B1 that takes con[(con.front=='cross') & ~con.primary] and renders a collapsed table under the B1 tables, following the layout of section 16.6. Title it something like "次要对比（cross；照列，不判读）". Use one row per cell and contrast: 2w, s_gate_em and s_gate_oracle for all four cells, plus s_cho, s_chow, s_lin_all and s_lin_gt for the plain cells. Columns: F diff_tune (pos/zero/neg from diff_s*), class with the <0.010 note; the same for R1; the predicted-front F (diff_tune_pred/class_pred) and GT-front F (diff_tune_gt/class_gt) as references; s01 diff; and handoff_diff_tune. Use the same contrast labels as 16.6 (for example "2w 本文 − Cho 宽 + 加性", "本文 − 未调门控（EM）", "oracle 加性 − 未调门控（oracle）"). Add the matching placeholder to reports/m4_predx_sec17_template.md and re-render sec17.md. Add no sentences that read the table.

### 1.17 [spec / minor] 成立=True，已改

- Where: sec17.md lines 10-16 (结果概要), e.g. line 13: "预测历史、F 下，cams11 full 的 1a（小于，−0.015）：只留跨相机连接时是小于（−0.011），只留同相机连接时是分不出（−0.002），交互项之差是分不出（−0.002）；R1、R2 下全部连接都是“分不出”，其余并排见 17.3。" and line 16: "本文在 cams11 full 的两种 Shapley 份额之差是 同相机 −0.0172 / 跨相机 −0.0094 … 其余三处不是同相机一侧占大头"
- Problem: The summary bullets break the binding sentence rules in five ways:
- (a) They do not open with "tune 上（事后），预测轨迹段上……".
- (b) Line 13 gives the components under F only and defers R1 / R2 ("其余并排见 17.3"), instead of putting them side by side in the same sentence.
- (c) Line 13 leaves out the required "含经另一相机连回同一相机的段", although the n_detour difference is −27.2.
- (d) Line 16 writes sentences for B3, which has no spec-listed form, so B3 results belong only in the table. It gives raw numbers without classes and an interpretive "占大头". Line 28 repeats that wording.
- (e) Line 16 and 17.6 item 1 state the plain own-scoring rows under F only; their R1 classes (also all 小于) are not given alongside.
- Evidence: Spec line 45: "规格没有列出写法的结果只进表，不写句子" and "同一句里并排写出 R1、R2". Spec line 50: required opening. Spec line 31: the n_detour addition. reports/m4_predx_decomp_contrasts_m4-predx-v1.csv pred cams11 full 1a F n_detour = −27.17 (0/0/6). Draft lines 736-754 give R1 小于 for all eight own-scoring rows.
- Proposed fix: Rewrite each summary bullet in the spec form:
- Open with "tune 上（事后），预测轨迹段上……".
- Give each component's F class with R1 and R2 side by side.
- Add "含经另一相机连回同一相机的段".
- Drop the B3 sentences and "占大头" (refer to the B3 table only), here and in line 28.
- Add the R1 classes to the plain own-scoring statement.
- Refuter: I checked each part against the files. Parts (b), (c) and (e) hold. Part (d) holds, but on a narrower basis than the finding gives. Part (a) is weak.

(c) In reports/m4_predx_decomp_contrasts_m4-predx-v1.csv (line 2330), pred/cams11/full/1a/F has n_detour = −27.17 (0/0/6). Spec line 31 requires "含经另一相机连回同一相机的段" whenever this difference is not 0. Draft line 13 leaves it out, although the generated per-item sentence at draft line 495 includes it. This is a clear spec violation.

(b) Draft line 13 gives the component classes under F only. Spec line 45 requires R1 and R2 side by side in the same sentence, and side by side without picking when the rules disagree. Here they disagree (decomp_contrasts lines 2331-2337 and the R2 rows):
- Same-camera-only: F 分不出 (−0.002), but R2 大于 (+0.018, 6/0/0).
- Cross-camera-only: F 小于 (−0.011), R1 小于 with a below-0.010 note (−0.006, 1/0/5), R2 分不出 (−0.003).
- Interaction difference: F 分不出, R1 小于 (−0.006, 1/0/5), R2 小于 (−0.010, 0/0/6).
"其余并排见 17.3" hides a reversal in the same-camera-only component. So the problem goes beyond form.

(e) In reports/m4_predx_history_m4-predx-v1.csv, the R1 class of all 8 plain own-scoring rows (cho, chow, lin_all, lin_gt × cams11/cams16) is 小于. Draft line 16 and 17.6 item 1 give F only, which breaks spec line 45. The same bullet has a further gap the finding missed. It says the plain em_bonus and oracle_bonus effects are 小于 under F and 分不出 under R1, but leaves out R2. Under R2, oracle_bonus is 小于 in both plain cells (−0.0030, 1/0/5; −0.0053, 1/0/5), so the omission is selective.

(d) Spec line 45 names B3 among results whose sentences must carry the F class ("B1、B2、B3 和 A1、A2 的每一句都写 F 的类别"). So B3 sentences are not banned outright. They must, however, carry classes, and draft line 16 gives raw Shapley numbers without any. Per reports/m4_predx_history_decomp_m4-predx-v1.csv:
- em_bonus cams11 same_sh: −0.0172, 小于.
- em_bonus cams11 cross_sh: −0.0094, 小于, below 0.010.
- oracle_bonus cams16 cross_sh: −0.0128, 小于.
Spec line 48 says B3 is "只描述" and bans "差来自". "同相机一侧占大头" in line 16 and draft line 28 attributes the drop to one link class.

(a) Section 16's summary (M4_progress_20261112.md, from line 1751) also uses a bullet-group header ("都是 tune 上、事后……") rather than a per-bullet opening, under the same rule in spec m4_pred_spec line 96. The section-17 header ("tune 上、事后") follows that precedent. This part is weak, and it is the only one that is close to a style preference.
- Fix applied (refuter's version where given): The minimal fix is in reports/m4_predx_sec17_template.md, then regenerate the draft.

1. Line 13: replace the first sentence with "预测历史下，cams11 full 的 1a：全部连接 F 小于（−0.015，0 / 0 / 6），R1 分不出（−0.001，3 / 0 / 3），R2 分不出（+0.005，4 / 0 / 2）。只留跨相机连接时 F 小于（−0.011，0 / 0 / 6）、R1 小于（小于 0.010）（−0.006，1 / 0 / 5）、R2 分不出（−0.003，2 / 0 / 4），含经另一相机连回同一相机的段；只留同相机连接时 F 分不出（−0.002）、R1 分不出（+0.011）、R2 大于（+0.018，6 / 0 / 0）；交互项之差 F 分不出（−0.002）、R1 小于（小于 0.010）（−0.006）、R2 小于（小于 0.010）（−0.010）。" Give the cams16 full interaction sentence its R1 and R2 classes in the same way.

2. Line 16:
   - Drop "占大头" and the "其余三处不是同相机一侧占大头" clause.
   - Either cut the B3 part to "B3 的各项见 17.4 的表（只描述，不读 R1 / R2）", or state each Shapley difference with its F class, for example "本文 cams11 full：同相机份额之差 小于（−0.017，0 / 0 / 6），跨相机份额之差 小于（小于 0.010）（−0.009，0 / 0 / 6）".
   - Add R2 to the plain em_bonus and oracle_bonus statement: em_bonus R2 分不出 in both cells; oracle_bonus R2 小于 (below 0.010) in both cells.
   - Add R1 to the own-scoring statement: "F、R1 下都是“小于”".

3. Line 28: change "只在本文 cams11 full 占大头" to "同相机份额之差大于跨相机份额之差的只有本文 cams11 full（B3 表）".

4. 17.6 item 1: append "R1 下也都是‘小于’", and mark the below-0.010 entries.

5. Optional: lead the summary header with "tune 上（事后），预测轨迹段上（除第一条的 GT 前端数外）". Section 16 accepted header framing, so per-bullet openings are not required.

### 1.18 [spec / minor] 成立=True，已改

- Where: sec17.md lines 475-534 (17.3 逐项的句子), e.g. line 475: "…R2 分不出（−0.005，2 / 0 / 4）。F：只留跨相机连接时是小于…。R1：这一格的差有…。R2：…。"
- Problem: F and R1 / R2 are side by side only for "全部连接". The component readings (only-cross, only-same, interaction; for plain the 对 / 错 / 不明 counts) are split into separate sentences per rule. The spec requires every A2 sentence to give F with R1 / R2 alongside in the same sentence.
- Evidence: Spec line 45: "B1、B2、B3 和 A1、A2 的每一句都写 F 的类别，并在同一句里并排写出 R1、R2 的类别".
- Proposed fix: Write one sentence per component with the three rules inside it. For example: "只留跨相机连接时，本文 − 外观基线 F 是小于（…），R1 …，R2 …，含经另一相机连回同一相机的段；只留同相机连接时 F …，R1 …，R2 …；交互项之差 F …，R1 …，R2 …". Where the interaction rule applies to some rules only, give the interaction form inside the same sentence for those rules.
- Refuter: The finding holds. Spec reports/m4_predx_spec_20261117.md line 45 says "B1、B2、B3 和 A1、A2 的每一句都写 F 的类别，并在同一句里并排写出 R1、R2 的类别". In sec17.md lines 475-534 that is true only for the "全部连接" clause. Every component reading then follows as separate sentences, one per rule, each closed by 。: "F：只留跨相机连接时是…；只留同相机连接时是…；交互项之差是…。R1：…。R2：…。" A reader cannot put F, R1 and R2 side by side for a single component, which is what line 45 asks for ("三者不一致时并排写，不挑"). Three examples:
- Line 475 (cams11 full, predicted history (GT), 1a): F gives three component classes, but R1 and R2 each get only a separate interaction sentence (−0.013 and −0.014).
- Line 495 (1a, cams11 full, predicted history): only-same is F 分不出 (−0.002), R1 分不出 (+0.011), R2 大于 (+0.018). That disagreement is spread over three sentences.
- Plain lines 485-514 split the same way ("F：跨相机连接对的少…。R1：…。R2：…。"). The spec's plain format at line 32 is one sentence per contrast, and line 45 puts the rules in the same sentence.
Section 16 of M4_progress_20261112.md has no "F：/R1：" pattern, so no precedent excuses the split. The split comes from the template (reports/m4_predx_sec17_template.md lines 100 and 104 open separate "F：" and "R1：" blocks), so the fix belongs in the generator, not in hand edits.
- Fix applied (refuter's version where given): Change reports/m4_predx_sec17.py and the template so the A2 text is built per component, not per rule. Write one sentence per component, with F first and R1 / R2 (R2 only for 1a and 3a) beside it in the same sentence.

Full cells: "只留跨相机连接时，本文 − 外观基线 F 是小于（−0.016，0 / 0 / 6），R1 是…，R2 是…，含经另一相机连回同一相机的段；只留同相机连接时 F 是…，R1 是…，R2 是…；交互项之差 F 是…，R1 是…，R2 是…。" Add "含经另一相机连回同一相机的段" only for the rules whose n_detour difference is not 0, or say which rules it applies to.

When |mean interaction| ≥ 0.010 for some rules only, put the replacement wording in the same sentence for those rules. Line 475 would read: "只留跨相机连接时 F 是小于（−0.016，0 / 0 / 6），含经另一相机连回同一相机的段；只留同相机连接时 F 是小于（−0.016，0 / 0 / 6）；交互项之差 F 是小于（小于 0.010）（−0.009，0 / 0 / 6），R1、R2 下这一格的差有相当一部分只在两类连接同时存在时出现（交互项之差 R1 为 −0.013，1 / 0 / 5；R2 为 −0.014，0 / 0 / 6）。" When the interaction rule applies to all rules, use one sentence: "这一格的差有相当一部分只在两类连接同时存在时出现（交互项之差 F 为 …，R1 为 …，R2 为 …）。"

Plain cells: one sentence per count, for example "plain 下本文 − 外观基线的跨相机连接，对的 F 少 65.0（0 / 0 / 6），R1 少 2.8（1 / 1 / 4），R2 少 0.3（4 / 0 / 2）；错的 F 少 174.7（0 / 0 / 6），R1 多 26.2（6 / 0 / 0），R2 多 11.8（6 / 0 / 0）；不明的 F 少 334.5（0 / 0 / 6），R1 多 19.2（5 / 0 / 1），R2 多 8.5（5 / 0 / 1）。"

Regenerate sec17.md after the change and check that no "。R1：" or "。R2：" remains in 17.3.

### 1.19 [spec / minor] 成立=True，已改

- Where: sec17.md lines 776-824 (B3 table header: "F，两种模式取值相同…只读 full")
- Problem: B3 is given under F only. The spec requires R1 / R2 to be listed too, unread. The R1 / R2 rows exist in the output.
- Evidence: Spec line 48: "只读 full；R1 / R2 照列，不读（两种模式的选点不同）". reports/m4_predx_history_decomp_m4-predx-v1.csv has rule values F, R1, R2 and settings full, plain.
- Proposed fix: Add collapsed B3 tables for R1 and R2 (components and link counts), headed "照列，不读（两种模式的选点不同）".
- Refuter: The finding is correct. Spec line 48 says to read only full and also: "R1 / R2 照列，不读（两种模式的选点不同）". In the draft, the B3 block (sec17.md lines 776-824) has only rule-F tables, under the header "（F，两种模式取值相同，同一个点；只读 full；…）". The cause is in the generator. In reports/m4_predx_sec17.py, lines 169-171 build T_B3 and T_B3N only from hdi.loc[(*k, row, 'F', m)], and the template (reports/m4_predx_sec17_template.md lines 132-138) has only {T_B3} and {T_B3N}. The R1 and R2 rows exist in reports/m4_predx_history_decomp_m4-predx-v1.csv: 374 rows for (full, R1), 136 for (full, R2), 510 for (plain, R1) and 136 for (plain, R2). Under full, R1 has all 10 B3 rows (em_bonus, oracle_bonus, em_gatea, oracle_gatea, em_gate, oracle_gate, cho_bonus, chow_bonus, lin_all_bonus, lin_gt_bonus). R2 has only em_bonus, oracle_bonus, em_gatea and oracle_gatea. So data the spec says to list is missing from the report.
- Fix applied (refuter's version where given): In reports/m4_predx_sec17.py, add T_B3_R1 / T_B3N_R1 and T_B3_R2 / T_B3N_R2. Build each one like T_B3 / T_B3N, with 'F' replaced by 'R1' or 'R2' in hdi.loc. Use the same rows, the same component columns (MN) and the same count columns (n_links plus NN), for the full cells. For R2, use only the four rows in the CSV: em_bonus, oracle_bonus, em_gatea, oracle_gatea. In the template, put these after {T_B3N} as collapsed blocks, each headed "R1（照列，不读；两种模式的选点不同）" or "R2（照列，不读；两种模式的选点不同；只有四行）". Add no sentences and no reading for them. Regenerate sec17.md. Also change the main B3 header from "（F，…只读 full…）" to "（F 下读 full；R1 / R2 照列于下，不读）" so the header no longer suggests that F is the only rule given.

### 1.20 [spec / minor] 成立=True，已改

- Where: sec17.md line 320 (连接集合 table: "tune 均值；…只描述，不归类")
- Problem: The link-set differences are given as tune means only. The spec requires the positive / zero / negative scene counts for both full and plain.
- Evidence: Spec line 31: "连接数之差…和连接集合之差（下一条），都带正 / 零 / 负场景数". Spec line 32 (plain): "连接集合之差及其正 / 零 / 负场景数". reports/m4_predx_linkdiff_m4-predx-v1.csv has per-scene rows, so the counts are available.
- Proposed fix: Add (正 / 零 / 负) scene counts to each only-A / only-B / successor-change column, or add a parallel table of them; still no classes.
- Refuter: I confirmed the finding. Spec line 31 (full) says the link-count differences "和连接集合之差（下一条），都带正 / 零 / 负场景数". Spec line 32 (plain) says "连接集合之差及其正 / 零 / 负场景数". The draft's link-set table (sec17.md line 320, "tune 均值；…只描述，不归类") does not do this. Its header is at line 324, and its 144 rows run from line 326 to about line 469. Every cell holds only a six-scene mean, for example line 326: "144.3 / 154.8 / 320.8；22.7 / 5.3 / 15.0 | … | 569.2 | 569.2 / 17.0 / 122.7 / 431.2 / 92.2 / 350.2". None of these rows, full or plain, has a (正 / 零 / 负) triple, and no other place in sec17.md gives the counts for the link-set columns. The data needed is already there: reports/m4_predx_linkdiff_m4-predx-v1.csv has 1008 per-scene rows with the columns only_a_*, only_b_*, n_common, unchanged, same_to_cross, cross_to_same, changed_same_kind, gained and lost. The generator reports/m4_predx_sec17.py loads that file as `ld` but writes only means. Only the classes are optional, and the spec does rule them out ("只描述，不归类"). The scene counts are required. One wrinkle: the only-A, only-B and successor columns are non-negative counts, so the 负 count is always 0. The triple still shows in how many scenes a kind of link appears at all, and the spec asks for it either way.
- Fix applied (refuter's version where given): Change reports/m4_predx_sec17.py so that each link-set cell is written as "mean（正 / 零 / 负）", the same format the contrast tables already use, and compute the counts from the six per-scene values in m4_predx_linkdiff_m4-predx-v1.csv for the same (mode, camera_set, setting, contrast, rule). Example: "144.3（6 / 0 / 0）". Do this for all 14 only-A / only-B columns and for 共有 and the six successor columns, in both full and plain. Do not add a class. If the cells get too wide, the alternative is a second collapsed table with the same keys that holds only the triples. Then change the line 320 lead-in from "（tune 均值；…" to "（tune 均值，括号里是正 / 零 / 负场景数；…" and render again from the template.

### 1.21 [spec / minor] 成立=True，已改

- Where: sec17.md line 8: "不验证、不替代、不修正、也不解释第 12 节的任何判定，第 16 节的数和读法照旧。"
- Problem: The scope statement never records the one allowed change to section 16: the forward-reference sentence added after the multi-match note in 16.2 and the matching item in 16.8. Section 16 does now contain that sentence, so section 17 should disclose the edit.
- Evidence: Spec line 3: "第 16 节的数、读法和多重匹配说明照旧，唯一的改动是在 16.2 的多重匹配说明和 16.8 的对应一条后面各加一句“实际量见第 17 节（事后，`m4-predx-v1`）”". reports/M4_progress_20261112.md lines 1814 and 2230 contain it.
- Proposed fix: Append: "第 16 节的数、读法和多重匹配说明照旧，唯一的改动是 16.2 的多重匹配说明和 16.8 的对应一条后面各加了一句“实际量见第 17 节（事后，`m4-predx-v1`）”。"
- Refuter: The finding holds. Spec line 3 limits what may change in section 16: "报告第 16 节的数、读法和多重匹配说明照旧，唯一的改动是在 16.2 的多重匹配说明和 16.8 的对应一条后面各加一句“实际量见第 17 节（事后，`m4-predx-v1`）”". Spec line 98 repeats that both outcomes get only this one forward reference.

The edit has been made but not committed. `git diff reports/M4_progress_20261112.md` shows exactly 2 lines changed, and lines 1814 (16.2) and 2230 (16.8) now end with "实际量见第 17 节（事后，`m4-predx-v1`）".

sec17.md line 8, which comes from reports/m4_predx_sec17_template.md line 8, says only "第 16 节的数和读法照旧". It leaves out the spec's "多重匹配说明照旧" and the "唯一的改动" clause. A grep of sec17.md for 实际量见, 前向引用, 16.2, 16.8 and 多重匹配说明 finds no mention of the edit anywhere, including the 17.1 execution record.

What line 8 does say is literally true, because no number or reading changed. Even so, a section written after the test results were read quietly edits two lines of an earlier section without saying so. That is a missing disclosure against the spec's own scope statement, so it is not a style preference.
- Fix applied (refuter's version where given): Edit reports/m4_predx_sec17_template.md line 8, then re-render sec17.md with reports/m4_predx_sec17.py. Replace "第 16 节的数和读法照旧。" with "第 16 节的数、读法和多重匹配说明照旧，唯一的改动是在 16.2 的多重匹配说明和 16.8 的对应一条后面各加了一句“实际量见第 17 节（事后，`m4-predx-v1`）”（不论本节结果如何都加，规格事先定的）。" Optionally add the same fact as one bullet in 17.1 (执行记录), since the 16.2 and 16.8 edit is still uncommitted.

### 1.22 [spec / minor] 成立=True，已改

- Where: sec17.md line 836 (17.6 item 1): "plain 下四个对手自己的打分不用本文或 oracle 的拓扑，它们的换历史效应在 F 下也都是“小于”…，与区域（或转移时间窗）这一项对所有用历史的行都起作用相容"
- Problem: The competitors' own scoring rows also re-fit their own topologies (Cho / Lin transition windows, and for Lin(gt) the identity-based adjacency) on the GT history. Their drop therefore cannot single out the region term. As written, the sentence points at regions as the shared factor, a mechanism reading the design cannot separate. Only F is given; R1 is also all 小于 and is not shown alongside.
- Evidence: reports/m4_pred.py lines 168-176: cho.infer / lin.infer and adjacency are fitted on hc / hf / hist, which come from the GT front on the cross. Draft lines 736-754: the R1 column is 小于 for all eight rows.
- Proposed fix: Rephrase descriptively: "plain 下四个对手自己的打分（用各自在历史上拟合的拓扑，不用本文或 oracle 的拓扑）的换历史效应 F 下都是“小于”，R1 下也都是“小于”；区域和各自拓扑的作用本实验分不开".
- Refuter: I checked the finding against the files and it holds on both points.

(1) The competitors' own scoring re-fits their topology on the GT history. In reports/m4_pred.py lines 168-176, cho.infer, lin.infer and adjacency are all fitted on hc/hf/hist. Spec line 42 says the same: on cross, "Cho、Lin 的拓扑由同一代码在同样的 GT 历史上拟合". For Lin(gt), the adjacency also switches from mapped to true identities, which the draft's own 17.6 item 3 says (draft line 838). So saying these rows do not use 本文 or oracle topology is not a contrast with a no-topology baseline: their own Cho/Lin topology changes too. The only identity-free, topology-free row is the appearance baseline, whose effect is 0. The sentence is hedged (相容, 没有把它单独换掉), but it names only the region (or window) term as the factor shared by all rows. The design cannot tell that term apart from each row's re-fitted topology or from the Lin(gt) identity term. That is a mechanism reading the spec bars: spec line 12 says B does not answer why, and line 48 bans "差来自……".

(2) R1 is missing. Spec line 45 requires every sentence that gives an F category to give the R1 category in the same sentence (competitor contrasts have F and R1 only). In the B2 table (header at draft line 702: 换历史效应 F | R1 | R2), the R1 column for all eight own-scoring rows is 小于 (lines 736-739 and 751-754). The R1 values equal F except cams16 Lin(all), which is −0.005 under R1 against −0.006 under F. All are marked |mean|<0.010 except Cho 宽 (−0.014 / −0.020). The draft sentence gives only F, and so does the summary bullet at line 16 ("plain 下四个对手自己的打分……在 F 下也都是“小于”").
- Fix applied (refuter's version where given): Replace the 17.6 item 1 sentence from "plain 下四个对手自己的打分…" to the end with: "plain 下四个对手自己的打分不用本文或 oracle 的拓扑，但用各自在同一历史上重新拟合的区域和转移时间窗（Lin(gt) 的相机邻接还换成了真值身份，见第 3 条），它们的换历史效应 F 下都是“小于”（cams11 plain：Cho −0.005、Cho 宽 −0.013、Lin(all) −0.008、Lin(gt) −0.008；cams16 plain：−0.008、−0.020、−0.006、−0.009；除 Cho 宽外都小于 0.010），R1 下也都是“小于”（cams16 Lin(all) R1 为 −0.005，其余与 F 相同）。区域和各行自己的拓扑各起多少作用，本实验分不开。" In the summary bullet at draft line 16, change "在 F 下也都是“小于”" to "F、R1 下都是“小于”（用的是各自在 GT 历史上重新拟合的拓扑）". Make the same edits in reports/m4_predx_sec17_template.md and regenerate the section.

### 1.23 [generator / major] 成立=True，已改

- Where: reports/m4_predx_sec17.py lines 167-171 (T_B3, T_B3N)
- Problem: B3 tables list rule F and the two full cells only. The spec requires R1 / R2 to be listed (not read) and says only that full is the setting to read.
- Evidence: Spec line 48: '只读 full；R1 / R2 照列，不读'. The generator iterates `for k in FULL for row in B3R` with a hard-coded 'F' in hdi.loc[(*k, row, 'F', m)]. reports/m4_predx_history_decomp_m4-predx-v1.csv has R1 and R2 rows for every (cell, label), e.g. cams11 full em_bonus R1/R2. None of them reaches the report.
- Proposed fix: Add a rule column and loop `for r in rules(row in ('em_bonus','em_gatea','oracle_bonus','oracle_gatea'))` (hd has R2 only for those four rows), with the header noting that R1 / R2 are listed but not read. Optionally add the plain cells as listed-only rows.
- Refuter: The finding is correct, and I could not refute it.

1. **What the spec requires.** Spec line 48 (B3) says: "F 下（两种模式取值相同）……只读 full；R1 / R2 照列，不读（两种模式的选点不同）". R1 and R2 must therefore appear in the tables, with F as the only rule that is read.

2. **The data exists.** reports/m4_predx_history_decomp_m4-predx-v1.csv has full-setting rows for all three rules: F 374, R1 374, R2 136.
   - R1 covers every B3 row: a01, cho_bonus, chow_bonus, em_bonus, em_gate, em_gatea, lin_all_bonus, lin_gt_bonus, oracle_bonus, oracle_gate, oracle_gatea.
   - R2 covers em_bonus, em_gatea, oracle_bonus and oracle_gatea only.

3. **The generator drops it.** In reports/m4_predx_sec17.py, lines 169-171 build T_B3 and T_B3N with `hdi.loc[(*k, row, 'F', m)]` over `for k in FULL for row in B3R`. 'F' is hard-coded and there is no rule column.

4. **The draft confirms it.** In the rendered sec17.md, lines 776-780, the B3 header row is `| 格子 | 行 | 全部连接 | … |` with no rule column. The header text is "（F，两种模式取值相同，同一个点；只读 full；不写“差来自……”）" and never says that R1 / R2 are listed.

5. **The template has the same gap.** Template line 132 carries that same header, so the omission is in the template as well as the generator.

The missing R1 / R2 entries are a required item under spec line 48.
- Fix applied (refuter's version where given): Use the existing helper `rules(bool)` from line 75 and add a rule column to both B3 tables.

```python
R2ROWS = ('em_bonus', 'em_gatea', 'oracle_bonus', 'oracle_gatea')
T['T_B3'] = table(['格子', '行', '规则'] + [MN[m] for m in MN],
    [[f'{k[0]} {k[1]}', RN[row], r] + [full(hdi.loc[(*k, row, r, m)]) for m in MN]
     for k in FULL for row in B3R for r in rules(row in R2ROWS)])
T['T_B3N'] = table(['格子', '行', '规则', '全部连接数'] + list(NN.values()),
    [[f'{k[0]} {k[1]}', RN[row], r] + [cnt(hdi.loc[(*k, row, r, m)]) for m in ['n_links', *NN]]
     for k in FULL for row in B3R for r in rules(row in R2ROWS)])
```

In reports/m4_predx_sec17_template.md, line 132, change the header to: "（F 下两种模式取值相同，同一个点；只读 full、只读 F；R1 / R2 照列，不读（两种模式的选点不同）；不写“差来自……”）".

Keep plain cells out of B3. "只读 full" does not ask for them to be listed, and the B3 summary sentence about plain already draws on the B2 tables.

### 1.24 [generator / major] 成立=True，已改

- Where: reports/m4_predx_sec17.py lines 100-111 (T_B1_*) and line 21 (PRIMARY)
- Problem: Secondary contrasts are missing from the section. The B1 tables iterate PRIMARY only, so the 40 secondary-contrast rows of the contrasts table never appear.
- Evidence: Spec line 55: '次要对比和交接 F1 照列，不判读'. reports/m4_predx_contrasts_m4-predx-v1.csv has 40 rows with primary=False (2w, s_gate_em, s_gate_oracle, s_cho, s_chow, s_lin_all, s_lin_gt; F 20, R1 20). Neither the template nor the generator contains '次要'.
- Proposed fix: Add a T_B1S table built from con[~con.primary] with the same columns as T_B1 and the header '次要对比（照列，不判读）'. Add a {T_B1S} placeholder to the template under 17.4.
- Refuter: Checked and confirmed. reports/m4_predx_contrasts_m4-predx-v1.csv has 136 rows: 96 with primary=True and 40 with primary=False, all on front=cross. The 40 secondary rows are 2w (F 4, R1 4), s_gate_em (4+4), s_gate_oracle (4+4), s_cho, s_chow, s_lin_all and s_lin_gt (2+2 each). Each row carries diff_tune/wzl/class plus the pred-history and GT-front columns and the handoff F1 columns. Spec line 55 says '次要对比和交接 F1 照列，不判读', and spec line 45 says results the spec gives no wording for '只进表'. The generator (reports/m4_predx_sec17.py) builds T_B1_F/R1/R2 (lines 100-111) and T_KINDS (line 112, con[con.primary]) by iterating PRIMARY (line 21) only. CN (lines 24-25) has no labels for any secondary contrast, and nothing else in the script reads con[~con.primary]. Grep finds no '次要' in the template, the generator or the rendered sec17.md, and no 2w or s_* contrast row appears anywhere in sec17.md. Section 16 does list them, in its own subsection '### 16.6 次要对比、交接指标和 s01' (M4_progress_20261112.md lines 2182-2205), so section 17 drops a table the spec requires and the previous section had. Secondary handoff F1 values (handoff_diff_tune, e.g. 2w cams11 full F −0.053, 0/0/6) are also missing for the same reason.
- Fix applied (refuter's version where given): In m4_predx_sec17.py, add the secondary labels to CN, using section 16.6's wording: CN.update({'2w': '2w 本文 − Cho 宽 + 加性', 's_gate_em': '本文 − 未调门控（EM）', 's_gate_oracle': 'oracle 加性 − 未调门控（oracle）', 's_cho': '本文 − Cho 自己的打分', 's_chow': '本文 − Cho 宽 自己的打分', 's_lin_all': '本文 − Lin(all) 自己的打分', 's_lin_gt': '本文 − Lin(gt) 自己的打分'}). Then build one T_B1S table from sec = con[~con.primary], ordered by CELLS, then contrast, then rule (F, R1). Use the same 12 columns and the same cell formatting as T_B1 (cross diff/class, pred-history diff/class/vs_pred, GT-front diff/class/vs_gt, s01, handoff F1), with a 规则 column added or one table per rule. Add assert len(sec) == 40. In the template, add a subsection such as '### 17.x 次要对比和交接 F1（照列，不判读）' with {T_B1S} and one line: '按规格只列表，不判读。' Add no class sentences for these rows. Re-render sec17.md.

### 1.25 [generator / major] 成立=True，已改

- Where: reports/m4_predx_sec17.py, A section (lines 173-225); no table exists
- Problem: The required same-camera share of all links per (mode, cell, row) is not reported anywhere.
- Evidence: Spec line 35: '每个（模式、格、行）报同相机连接占全部连接的份额'. The analysis computes share_same only in the log (m4_predx_analysis.py line 308). The generator builds no table from dp.n_same / dp.n_links, and the template has no share placeholder (grep for 占/份额 finds only Shapley shares).
- Proposed fix: Add T_SHARE: g = dp[dp.scene.isin(TUNE) & (dp.setting!='none') & (dp.rule=='F')].groupby(['mode','camera_set','setting','label'])[['n_same','n_links']].mean(), share = n_same/n_links, printed with u(.,3), rows = labels, columns = mode x cell. Add the placeholder in 17.3.
- Refuter: The finding is correct. Spec line 35 (reports/m4_predx_spec_20261117.md) asks for two things: "每个（模式、格、行）报同相机连接占全部连接的份额", and, for plain, only the number of points where that share is not 0. The draft covers only the second part, in template line 22: "plain 下各行（对手自己的打分除外）没有同相机连接（1092 个点中 0 个）".

The per-(mode, cell, row) share itself is missing:
- The rendered draft (scratchpad\sec17.md) has no hit for 占 or 份额 except the Shapley-share lines 5, 16 and 35, and line 28, where 占大头 means "the largest part" and is not a share.
- None of the template's tables gives it. T_DUP, T_B1_*, T_KINDS, T_B2, T_EXP, T_B3, T_B3N, T_A2_*, T_A2N_*, T_A2P and T_LS hold IDF1 values, differences or link-set counts. T_A2N and T_B3N hold count differences (diff_tune), not per-row levels, so a reader cannot work the share out from them either.
- The value exists only in the analysis log: reports/m4_predx_analysis_m4-predx-v1.log line 452/453, column share_same. reports/m4_predx_analysis.py computes it as sel.n_same / sel.n_links over tune means (scenes in SCENES, setting != 'none'), grouped by mode, camera_set, setting, label and rule, and prints rule F.
- The generator loads dp from the decomp csv (line 17), which has n_same and n_links, but never builds a table from them.

So a required item of the spec is missing from section 17.
- Fix applied (refuter's version where given): In reports/m4_predx_sec17.py, next to the A2 block (about line 185), add a share table. Compute it the same way as the analysis log, as a ratio of tune means, so the two match:

```python
sh = dp[dp.scene.isin(TUNE) & (dp.setting != 'none') & (dp.rule == 'F')].groupby(['mode', 'camera_set', 'setting', 'label'])[['n_same', 'n_links']].mean()
sh = sh.n_same / sh.n_links
T['T_SHARE'] = table(['行'] + [f'{MODES[m]} {cs} {st}' for m in MODES for cs, st in CELLS],
                     [[RN.get(lab, lab)] + [u(sh.get((m, cs, st, lab), float('nan')), 3) for m in MODES for cs, st in CELLS]
                      for lab in sh.index.get_level_values('label').unique()])
```

Rows that are missing from a cell should print as a dash (–) rather than nan.

Add an assert that the share is 0 for every plain row except the opponents' own scores. This ties the table to the "0 of 1092" sentence.

In the template's 17.3, put {T_SHARE} after the count tables {T_A2N_gt}, with a short lead line: "各（模式、格、行）同相机连接占全部连接的份额（tune 六场景均值之比，F；R1 / R2 在 decomp 表里）". Keep the existing plain "0 of 1092" sentence: it covers the second half of spec line 35. Optionally add the R1 and R2 rules as further column groups, or say that the table shows F only.

### 1.26 [generator / minor] 成立=True，已改

- Where: reports/m4_predx_sec17.py lines 216-225 (T_LS)
- Problem: The link-set table gives tune means only. The spec asks for the link-set differences with their positive / zero / negative scene counts, in both the full and the plain cells.
- Evidence: Spec line 31: '同时报连接数之差…和连接集合之差（下一条），都带正 / 零 / 负场景数'. Spec line 32 (plain): '连接集合之差及其正 / 零 / 负场景数'. Line 217 averages linkdiff with .mean() and lines 222-224 print u(x[...],1) without any scene counts.
- Proposed fix: For each only_a/only_b kind, also print the per-scene count summary. A sensible form is only_a − only_b per kind with W() over the 6 tune scenes from ld (the six only_a_k − only_b_k columns). Alternatively, state in the template that these counts are non-negative and that the scene split is given for only_a − only_b.
- Refuter: The finding is correct. Spec reports/m4_predx_spec_20261117.md, A2 full-cell bullet: "同时报连接数之差（…）和连接集合之差（下一条），都带正 / 零 / 负场景数". The plain-cell bullet asks for "连接集合之差及其正 / 零 / 负场景数". In reports/m4_predx_sec17.py, line 217 builds L with ld[ld.scene.isin(TUNE)].groupby([...]).mean(numeric_only=True), and lines 219-224 print only u(x[...],1), which is the mean to one decimal. The rendered draft sec17.md (line 320 onward, the "连接集合" table, 144 rows) confirms this. Each cell holds means only, for example "144.3 / 154.8 / 320.8；22.7 / 5.3 / 15.0", and its caption says "tune 均值". Every other count table in the draft carries "(p / z / n)" scene counts, for example "−154.3（0 / 0 / 6）", and template line 37 itself says "计数之差只列均值和场景数". So the link-set table breaks both the spec and the section's own stated convention. One caveat on the proposed fix: only_a_k − only_b_k per kind equals the net link-count difference that is already reported with scene counts. Template line 22 records that check: "连接集合之差按类相减等于净连接数之差（1008 项）". Printing W(only_a − only_b) would therefore repeat the count table and drop the information the spec wants from the link-set table, namely that a zero net difference can hide different link sets.
- Fix applied (refuter's version where given): Keep the counts per entry and do not take differences. In reports/m4_predx_sec17.py, compute the scene split from the per-scene rows instead of the mean. Define g = ld[ld.scene.isin(TUNE)].groupby(['mode','camera_set','setting','contrast','rule'], sort=False). Then define a helper sc(col, i) that returns u(mean,1) followed by f"（{(v>0).sum()} / {(v==0).sum()} / {(v<0).sum()}）", where v = g.get_group(i)[col]. Use sc(...) in place of u(x[...],1) for every only_a_*, only_b_*, n_common and successor column in T_LS. For these non-negative counts the split reads as "scenes with at least one such link / scenes with none / 0", which is the 正 / 零 / 负 split the spec asks for. Change the caption in reports/m4_predx_sec17_template.md line 84 from "tune 均值" to "tune 均值和 正 / 零 / 负 场景数". Add one clause to the caption: "按类相减（只有前一行 − 只有后一行）等于上表的连接数之差，其场景数见上表". This covers the difference reading without repeating the numbers. Re-render sec17.md and check that each cell's split sums to 6.

### 1.27 [generator / minor] 成立=True，已改

- Where: reports/m4_predx_sec17.py lines 159-165 (T_EXP)
- Problem: The 1a class columns of the expectation table print the raw class without the below-0.010 note, contrary to the class rule.
- Evidence: Draft line 772 '| R2 | 2 | 4 | 分不出 | 小于 |'. contrasts.csv cams16 plain 1a R2: diff_tune −0.002922, below_margin True. The template's own summary (line 15) says 'R2 下 cams16 plain 是“小于”（小于 0.010）'. The same omission applies to any {b|…|class} or {d|…|class} placeholder, because sub() (lines 252-253) returns the string raw.
- Proposed fix: Line 161: a = {cs: cls(ci.loc[(cs,'plain','1a',r),'class'], ci.loc[(cs,'plain','1a',r),'below_margin']) …}, and keep the '大于' test on the raw class. In sub(), when col=='class', return cls(v, row.below_margin).
- Refuter: The finding is correct. In reports/m4_predx_sec17.py at line 161, the expectation table builds its 1a columns from the raw class: `a = {cs: ci.loc[(cs,'plain','1a',r),'class'] ...}`. It does not call cls(), so the below-0.010 note that full() and the other tables add is missing.

Evidence: reports/m4_predx_contrasts_m4-predx-v1.csv line 102 (cross, cams16, plain, 1a, em_bonus, a01, R2) has diff_tune −0.002922, wzl 0/0/6, class 小于 and below_margin True. The rendered sec17.md still prints the row as `| R2 | 2 | 4 | 分不出 | 小于 |`. The draft's own summary on line 15 says that cell is “小于”（小于 0.010）, so the table and the summary disagree.

The other 1a cells in the table are unaffected:
- F, cams11 plain (csv line 32): −0.0128, below_margin False.
- F, cams16 plain (csv line 100): −0.0112, below_margin False.
- R1 and R2, cams11 plain, and R1, cams16 plain: 分不出, which cls() never annotates.

So R2 cams16 plain is the only wrong cell.

The sub() part of the finding is real but latent. sub() returns the raw string for col=='class', but the only class placeholders in the template are the five {d|...|class} on summary line 13. Each renders correctly today: 1a.F.idf1 is 小于 at −0.015, idf1_cross is 小于 at −0.011, idf1_same and idf1_inter are 分不出, and cams16_full idf1 is 大于 at +0.016. It is a code defect with no wrong output yet.
- Fix applied (refuter's version where given): Line 161: keep the raw class for the 与预期相反 test and add the note only for display:
    raw = {cs: ci.loc[(cs,'plain','1a',r),'class'] for cs in ('cams11','cams16')}
    a = {cs: cls(raw[cs], ci.loc[(cs,'plain','1a',r),'below_margin']) for cs in raw}
and on line 165 change `'大于' in a.values()` to `'大于' in raw.values()`.

R2 then renders as `| R2 | 2 | 4 | 分不出 | 小于（小于 0.010） |`, which matches summary line 15.

In sub(), fetch the row instead of the scalar. For the b, h, d, r and p kinds, take `row = <table>.loc[idx]` and `v = row[col]`. For the x kind, also fetch `row = hdi.loc[idx]`. Then, before the isinstance(v, str) branch, add:
    if col == 'class': return cls(v, row.below_margin)
cls() already handles NaN in below_margin.

Re-run the generator with the template and check that the only change in the output is that R2 cell. The line-13 placeholders should render the same as before.

### 1.28 [generator / minor] 成立=True，已改

- Where: reports/m4_predx_sec17_template.md line 13 (summary, pred cams11 full 1a)
- Problem: The summary sentence for 'only cross-camera links' drops the n_detour clause and the R1 / R2 classes of the split items. The generated 17.3 sentence for the same item carries both.
- Evidence: Draft: '只留跨相机连接时是小于（−0.011），只留同相机连接时是分不出（−0.002），交互项之差是分不出（−0.002）；R1、R2 下全部连接都是“分不出”，其余并排见 17.3'. The S_A2 line for the same item (draft line 495) has '…小于（−0.011，0 / 0 / 6），含经另一相机连回同一相机的段'. Spec line 31 says the clause is added when the n_detour difference is not 0, and spec line 45 requires R1 / R2 side by side in the same sentence.
- Proposed fix: Insert '，含经另一相机连回同一相机的段' after the idf1_cross value and give the R1 / R2 classes of idf1_cross, idf1_same and idf1_inter in the same sentence (R1: 小于（小于 0.010）/ 分不出 / 小于（小于 0.010）; R2: 分不出 / 大于 / 小于（小于 0.010）). Alternatively, remove the split items from the summary and point to 17.3.
- Refuter: The finding is correct. Draft sec17.md line 13 (template line 13) gives the F classes of the split items for pred cams11 full 1a. It leaves out two things the spec requires.

1. The n_detour clause. reports/m4_predx_decomp_contrasts_m4-predx-v1.csv row pred,cams11,full,1a,F,n_detour has diff_tune −27.17 (0/0/6), which is not 0. Spec A2 says the 'only cross-camera links' sentence then gets '含经另一相机连回同一相机的段'. The draft's own 17.3 line 495 adds this clause; the summary does not.

2. The R1 / R2 classes of the split items. Spec B 判读 says each A2 sentence must give R1 and R2 side by side in the same sentence and must not pick. The summary gives R1 / R2 only for all links ('全部连接都是"分不出"') and sends the split items to 17.3. Those split items differ by rule in the same CSV:
- idf1_cross: R1 小于 (−0.0055, 1/0/5, below 0.010), R2 分不出 (−0.0029, 2/0/4).
- idf1_same: R1 分不出 (+0.0110, 4/0/2), R2 大于 (+0.0178, 6/0/0).
- idf1_inter: R1 小于 (−0.0063, 1/0/5, below 0.010), R2 小于 (−0.0099, 0/0/6, below 0.010).

Leaving these out hides that, under R2, the same-camera-only difference is 大于, the opposite of what the F-only summary suggests.

The same omission is repeated in the conclusion at draft line 831: '只留跨相机连接时是"小于"……；R1、R2 下全部连接都是"分不出"'. It also lacks the detour clause and the R1 / R2 split classes.
- Fix applied (refuter's version where given): Fix template line 13 (and the matching conclusion at sec17.md line 831) by rewriting the split-item clause with the rendered values:

'只留跨相机连接时是小于（−0.011），含经另一相机连回同一相机的段；只留同相机连接时是分不出（−0.002）；交互项之差是分不出（−0.002）。R1 下这三项依次是小于（小于 0.010）/ 分不出 / 小于（小于 0.010），R2 下是分不出 / 大于 / 小于（小于 0.010）；全部连接 R1、R2 都是"分不出"（17.3）。'

In the template, use the placeholders {d|pred.cams11_full.1a.R1.idf1_cross|class} etc. so the generator fills these values. Make the detour clause depend on the n_detour diff being non-zero, the same way the 17.3 generator does.

Alternative: drop the split items from both the summary and line 831 and say only '拆开后各项（三种规则并排）见 17.3'.

### 1.29 [generator / minor] 成立=True，已改

- Where: reports/m4_predx_sec17.py lines 95-97, 149, 185-189, and template lines 12, 14, 15, 48, 120, 130
- Problem: Several template claims are hard-coded but not asserted, and two asserts are weaker than what the template says was asserted. All of these claims are true on the current csvs; I recomputed each, so nothing printed is wrong now. The risk is silent contradiction if the data change.
- Evidence: (1) N_A1 is filled from the data, but lines 12 and 48 hard-code '类别和加注都不变'; N_A1 is currently 0 of 288, matching log line 674. (2) Line 130 hard-codes '四格中有四格“小于”' and '1a 这一半没有触发'; line 14 hard-codes 'R1 下两行各有 2 格，R2 下本文 2 格、oracle 加性 4 格'; line 15 hard-codes the 1a classes per cell and rule. (3) Line 189 checks only the tune mean (diff_tune == 0) of n_same and idf1_same, yet template line 80 says '恒为 0（生成脚本断言过）'. Per-scene and s01 values are in fact all 0, and idf1 − idf1_cross is also 0 per scene, which the header '全部连接（= 只留跨相机）' claims but nothing asserts. (4) Line 149 checks only the a01 mean, while template line 120 says the history effect '必须为 0，生成脚本断言过'.
- Proposed fix: Add: assert T['N_A1']=='0'; assert the T_EXP counts are {F:(4,4), R1:(2,2), R2:(2,4)} and that no plain 1a class is 大于 under F; assert the 1a class/below-margin tuples quoted on line 15. Change line 189 to check (dci.loc[...][[f'diff_{s}' for s in TUNE]+['diff_s01']]==0).all() for n_same and idf1_same, and equality of the per-scene idf1 and idf1_cross diffs. Change line 149 to check all diff_s* columns.
- Refuter: I checked this against reports/m4_predx_sec17.py and the template. Every point holds, though nothing printed today is wrong.

(1) N_A1 is filled from the data, but only N_A1_ITEMS=='288' is asserted. Template lines 12 and 48 hard-code '类别和加注都不变' whatever value N_A1 takes.

(2) T_EXP and N_EXP_CONTRARY are computed, but these fixed phrases are never checked against them:
- '四格中有四格“小于”' and '1a 这一半没有触发' (line 130)
- 'R1 下两行各有 2 格…R2 下本文 2 格、oracle 加性 4 格' (line 14)
- the per-cell 1a classes (line 15)
N_EXP_CONTRARY uses a max>=2 OR test, so it would still say '与预期相反' if the count dropped to 2 or if 1a became '大于'.

(3) The plain-row assert checks only the tune mean: dci.loc[..., 'n_same'/'idf1_same'), 'diff_tune'] == 0. Template line 80 says '恒为 0（生成脚本断言过）', and the A2P header '全部连接（= 只留跨相机）' is not asserted at all.

(4) For a01 the script asserts only `his[his.row=='a01'].diff_tune`, yet line 120 says '必须为 0，生成脚本断言过'.

My recomputation shows the current data agree with every claim. a01 has all diff_s10..s20, s01 and tune values equal to 0. The plain n_same and idf1_same values are 0 for every scene and s01. idf1 equals idf1_cross for every scene in the plain rows. So '断言过' says the check is stronger than it is, and the hard-coded text would not notice if the data changed.
- Fix applied (refuter's version where given): In reports/m4_predx_sec17.py, with D = [f'diff_{s}' for s in TUNE] + ['diff_s01', 'diff_tune']:

(a) After N_A1: `assert T['N_A1'] == '0', T['N_A1']`. This covers template lines 12 and 48.

(b) In the T_EXP loop, collect n and a for each rule, then assert:
- `cnt == {'F': (4, 4), 'R1': (2, 2), 'R2': (2, 4)}` as (em_bonus, oracle_bonus) per rule
- `'大于' not in a_F.values()`
- the exact line-15 tuples: F gives cams11 full, cams11 plain and cams16 plain = 小于, cams16 full = 分不出; R1 gives four 分不出; R2 gives three 分不出 and cams16 plain = 小于 with below_margin True.
Use `ci.loc[(cs, st, '1a', r), ['class', 'below_margin']]` for these. Alternatively, generate those phrases from the computed values instead of hard-coding them.

(c) Replace the a01 assert with `assert (his[his.row == 'a01'][D].abs() < 1e-12).all().all()`.

(d) Replace the plain-row assert with:
`assert (dci.loc[(mode, *k, c, r, m), D].abs() < 1e-12).all()` for m in ('n_same', 'idf1_same'), and
`assert ((dci.loc[(mode, *k, c, r, 'idf1'), D] - dci.loc[(mode, *k, c, r, 'idf1_cross'), D]).abs() < 1e-12).all()`.

I checked all of these against the current csvs and they pass.

### 1.30 [generator / minor] 成立=True，已改

- Where: reports/m4_predx_sec17.py line 254 (sub, signed)
- Problem: Latent bug: the modifiers ':2' and ':0' are accepted (line 255) but missing from the signed list, so a signed kind (b/h/d/x) with ':2' or ':0' would print unsigned and lose its sign. The current template uses only ':4', so the output is unaffected. The docstring also omits ':2' and the kinds n and x.
- Evidence: signed = mod == 's' or (kind in 'bhdx' and mod in (None, '4', '5', '1')), while d = {'5':5,'4':4,'2':2,'1':1,'0':0}.get(mod, 3).
- Proposed fix: signed = mod == 's' or (kind in 'bhdx' and mod != 'u'); list ':2', n and x in the docstring.
- Refuter: The finding is correct, but it is a latent bug only. In D:\cnt-exp\reports\m4_predx_sec17.py, line 254 reads `signed = mod == 's' or (kind in 'bhdx' and mod in (None, '4', '5', '1'))`. Line 255 maps '5', '4', '2', '1' and '0' to decimals. So `{b|...:2}` or `{x|...:0}` would go through u() and print without its sign. The regex on line 259 accepts any single \w modifier, so both forms would be accepted.

It does not change the current output. Every signed-kind placeholder in D:\cnt-exp\reports\m4_predx_sec17_template.md that has a digit modifier is on line 16, and all eight use ':4' (for example `{x|cams11_full.em_bonus.same_sh|diff_tune:4}`). So the rendered sec17.md is not affected.

The docstring is also incomplete:
- Line 9 lists '4 / 5 / 1 / 0 decimals' and leaves out 2.
- Lines 6-8 describe only the kinds b, h, d, r and p. The kinds n (count magnitude, sign asserted in the text) and x (B3 rule F history effect on one decomposition item) are missing, though both are in the regex and in sub().

The proposed `mod != 'u'` fix has a side effect. A numeric value with ':w' would then print signed to 3 decimals. Today 'w' is only used on string values, but listing the digit modifiers explicitly avoids the problem.
- Fix applied (refuter's version where given): On line 254, change the line to `signed = mod == 's' or (kind in 'bhdx' and mod in (None, '5', '4', '2', '1', '0'))` so the signed list matches the decimal map on line 255. In the docstring, change line 9 to 's / u, 5 / 4 / 2 / 1 / 0 decimals, w = ...'. Also add the kinds there: `{n|<camera set>_<setting>.<row>.<item>|less|more}` (B3 rule F count difference as a magnitude with one decimal, its sign asserted against the text) and `{x|<camera set>_<setting>.<row>.<item>|<column>}` (B3 rule F history effect on one decomposition item, signed). Re-render sec17.md and diff it to confirm the output does not change.

## 第二轮：第一轮的意见是否改对、数、规格（三个视角）

意见 14 条，反驳后成立 13 条。

### 2.0 [resolved / major] 成立=True，已改

- Where: Findings #0 / #13 (fixed wrongly). Summary bullet 1, sec17.md line 12 = template line 12
- Problem: The revised sentence compares every amount it has just listed with the section-16 bound, GT-front amounts included: '…GT 前端至多 0.00162；每个点的最大值…full 下 GT 历史 / 预测历史 / GT 前端分别是 0.00047 / 0.00057 / 0.00719，plain 下是 0.00000。这比第 16 节的多重匹配上界（0.010 至 0.031）小一到两个数量级。' Two things are wrong. First, the GT-front amounts are not one to two orders smaller: 0.010 / 0.00719 ≈ 1.4 and 0.010 / 0.00162 ≈ 6. Second, the section-16 bound is a predicted-front quantity, so the GT front is outside its scope. Both fixes asked for the bound to be compared only with the amounts on predicted tracklets: #0 wrote '比 full 下各行在预测轨迹段上的实际量', and #13 wrote 'full 下各行的实际量（预测轨迹段上每个点至多 0.00057）'. The revision dropped that restriction.
- Evidence: Draft line 12 values come from N_DUP_FULL_GT_MEAN = 0.00162 and N_DUP_FULL = 0.00047 / 0.00057 / 0.00719 (m4_predx_sec17.py lines 92-93, 106, from reports/m4_predx_decomp_m4-predx-v1.csv, idf1 − idf1_dedup). Section 16 (reports/M4_progress_20261112.md line 1814, and the 16.2 table column '多重匹配上界' at line 1793) gives the bound 0.010 – 0.031 for the predicted front.
- Proposed fix: Template line 12: change '这比第 16 节的多重匹配上界（0.010 至 0.031）小一到两个数量级。' to '预测轨迹段上的这些量（均值至多 {N_DUP_FULL_PRED_MEAN}，每个点至多 {N_DUP_FULL_PRED}）比第 16 节的多重匹配上界（0.010 至 0.031，预测前端上算的）小一到两个数量级；GT 前端不在这个上界的范围内，那里每个点至多 0.00719。' Then re-render.
- Refuter: The finding holds. Draft line 12 (sec17.md, matching template line 12) first lists the GT-front amounts ("GT 前端至多 0.00162" as a tune mean; "0.00047 / 0.00057 / 0.00719" per point for GT history / predicted history / GT front) and then says "这比第 16 节的多重匹配上界（0.010 至 0.031）小一到两个数量级。" Under any reading, "这" includes the GT-front values. For the GT-front per-point maximum the claim is false: 0.010 / 0.00719 ≈ 1.4 and 0.031 / 0.00719 ≈ 4.3, so the gap is under one order of magnitude. The comparison is also outside the bound's scope. Section 16.2 (reports/M4_progress_20261112.md, lines 1793-1800 and 1814) computes the bound as a column of the predicted-front table, and line 1814 attaches the note to differences on the predicted front. The fixes for #0 and #13 in check17_findings.md (lines 1-8 and 112-125) both limited the comparison to predicted tracklets ("full 下各行在预测轨迹段上的实际量"; "预测轨迹段上每个点至多 0.00057"), and the revision dropped that limit. The predicted-tracklet amounts do fit the claim: 0.010 / 0.00057 ≈ 18 and 0.031 / 0.00057 ≈ 54. One small issue with the proposed fix: it also puts the tune mean (0.00010) under "小一到两个数量级", but 0.031 / 0.00010 = 310, which is more than two orders. Using only the per-point maximum keeps the claim exact.
- Fix applied (refuter's version where given): In reports/m4_predx_sec17_template.md line 12, replace '这比第 16 节的多重匹配上界（0.010 至 0.031）小一到两个数量级。' with '预测轨迹段上每个点至多 {N_DUP_FULL_PRED}，比第 16 节在预测前端上算的多重匹配上界（0.010 至 0.031）小一到两个数量级；GT 前端不在这个上界的范围内。' N_DUP_FULL_PRED is already computed in m4_predx_sec17.py (max over cross and pred, which gives 0.00057). Then re-render sec17.md with m4_predx_sec17.py. Leave the tune mean out of the order-of-magnitude comparison, because 0.031 / 0.00010 is about 310, which is more than two orders.

### 2.1 [resolved / minor] 成立=True，已改

- Where: Finding #17 part (d) (not fully fixed). 17.1, independent-check bullet, sec17.md line 30 = template line 30
- Problem: '占大头' is gone, but B3 results are still written as a sentence: eight Shapley-share history effects, with no class and no below-0.010 note, followed by a reading of a count. This contradicts the draft's own summary line 18 ('B3 只进表…规格没有给它句子的写法') and the spec rule that every B3 sentence gives the F class. Four of the eight values are below 0.010 and carry no note. The count reading '跨相机连接数没有变少' rests on means of +4.2 and +24.5, and two of the six scenes are negative in each.
- Evidence: reports/m4_predx_history_decomp_m4-predx-v1.csv, setting=full, rule=F: cams11 em_bonus cross_sh −0.009407, below_margin True; cams16 em_bonus same_sh −0.005234 (True) and cross_sh −0.006740 (True); cams16 oracle_bonus same_sh −0.007726 (True). n_cross: cams16 em_bonus +4.17 (4/0/2) and oracle_bonus +24.5 (4/0/2). Draft line 30: '在本文 cams11 full 是 −0.0172 / −0.0094 … cams16 full 两行的跨相机连接数没有变少，所以不能概括成…'.
- Proposed fix: Template line 30: replace the clause from '同一个点上，换历史效应的两种 Shapley 份额之差' through '（B3 表；B3 只进表，不读）' with '不能把 B3 的换历史效应概括成“GT 历史下同相机连接变少”（数见 17.4 的 B3 表；B3 只进表，不读）'. Drop the eight {x|…} placeholders and the n_cross reading, then re-render.
- Refuter: I checked the finding against the files and it holds. The draft at sec17.md line 30 (template line 30) still writes the B3 results as a sentence. It gives eight Shapley-share history effects (−0.0172 / −0.0094, −0.0238 / −0.0229, −0.0052 / −0.0067, −0.0077 / −0.0128), with no F class, no R1 or R2 class and no below-0.010 note. It then reads the link counts: "cams16 full 两行的跨相机连接数没有变少，所以不能概括成…".

The spec (reports/m4_predx_spec_20261117.md line 45) says every B1/B2/B3 sentence must give the F class next to the R1 and R2 classes. It also says "规格没有列出写法的结果只进表，不写句子". B3 has no listed sentence form, and the draft's own line 18 says so: "B3 只进表（17.4），规格没有给它句子的写法".

In reports/m4_predx_history_decomp_m4-predx-v1.csv (full, F), four of the eight values have below_margin=True and carry no note: cams11 em_bonus cross_sh −0.009407, cams16 em_bonus same_sh −0.005234, cams16 em_bonus cross_sh −0.006740, and cams16 oracle_bonus same_sh −0.007726. The count reading rests on n_cross: em_bonus +4.17 (4/0/2; per-scene 54, −55, 27, 18, −66, 47) and oracle_bonus +24.5 (4/0/2; 55, 49, −21, −17, 26, 55). Two scenes are negative in each, so under the class rule both would be 分不出. Turning that into "没有变少" followed by "所以" is a reading of B3 that the spec does not allow.

The draft's "（B3 表；B3 只进表，不读）" contradicts the sentence it closes. The proposed fix is right, and the B3 table it points to exists at sec17.md line 843 in 17.4.
- Fix applied (refuter's version where given): In reports/m4_predx_sec17_template.md line 30, replace everything from "同一个点上，换历史效应的两种 Shapley 份额之差（同相机 / 跨相机）在本文 cams11 full 是 {x|cams11_full.em_bonus.same_sh|diff_tune:4}" through "（B3 表；B3 只进表，不读）" with: 不能把 B3 的换历史效应概括成“GT 历史下同相机连接变少”（数见 17.4 的 B3 表；B3 只进表，不读）. This drops all eight {x|…same_sh/cross_sh…} placeholders and the n_cross clause. Keep the rest of the line from "；规格限制 2 (c) 漏了 Lin(gt)（17.6）" onward unchanged. Then regenerate sec17.md with reports/m4_predx_sec17.py and confirm that line 30 no longer contains any B3 number or "跨相机连接数". Not checked: whether sec17.md line 982 (item 4, the per-scene unchanged-link counts) is a second B3-style reading. That is outside this finding.

### 2.2 [resolved / minor] 成立=True，已改

- Where: Findings #6 / #22 (partly fixed). 17.6 item 1, sec17.md line 979 = template line 180, R1 list
- Problem: The F list now carries '除 Cho 宽外都小于 0.010', but the R1 list that was added to the same sentence (in response to #17(e) and #22) gives six values below 0.010 with no note. The class rule requires the note whenever |mean| < 0.010. The generator assert on line 182 checks below_margin for F only.
- Evidence: reports/m4_predx_history_m4-predx-v1.csv, plain, rule R1: cho cams11 −0.004689 / cams16 −0.008076, lin_all −0.007695 / −0.005419, lin_gt −0.007840 / −0.008773, all below_margin True; chow −0.013983 / −0.019627, below_margin False. Draft: 'R1 下也都是“小于”（cams11 plain：Cho −0.005、Cho 宽 −0.014、Lin(all) −0.008、Lin(gt) −0.008；cams16 plain：Cho −0.008、Cho 宽 −0.020、Lin(all) −0.005、Lin(gt) −0.009）'.
- Proposed fix: Template line 180: append '；除 Cho 宽外都小于 0.010' before the closing parenthesis of the R1 list. In m4_predx_sec17.py line 182, assert the same below_margin pattern for rule R1 as well, by changing (his.rule == 'F') to his.rule.isin(['F','R1']) and grouping by row.
- Refuter: The finding is right. In reports/m4_predx_history_m4-predx-v1.csv (plain rows, rule R1), all eight values have class 小于. Six of them have below_margin=True: cams11 cho -0.004689, lin_all -0.007695, lin_gt -0.007840, and cams16 cho -0.008076, lin_all -0.005419, lin_gt -0.008773. Cho 宽 (chow) is the only one above 0.010: cams11 -0.013983 and cams16 -0.019627, both below_margin=False. The spec's class rule (line 28) says a note is added whenever |mean| < 0.010. In sec17.md section 17.6 item 1, the F list ends with '；除 Cho 宽外都小于 0.010', but the R1 list in the same sentence has no such note. The generator check on reports/m4_predx_sec17.py line 182 tests below_margin only for rule F, so nothing catches the gap. The draft's rounded R1 numbers do match the CSV, so the only defect is the missing note.
- Fix applied (refuter's version where given): Template line 180: in the R1 list, change '…Lin(gt) {h|cams16_plain.lin_gt.R1|diff_tune}）。区域和各行自己的拓扑' to '…Lin(gt) {h|cams16_plain.lin_gt.R1|diff_tune}；除 Cho 宽外都小于 0.010）。区域和各行自己的拓扑'. In reports/m4_predx_sec17.py line 182, change (his.rule == 'F') to his.rule.isin(['F', 'R1']). Keep .set_index('row').below_margin.groupby(level=0).all() and the expected Series {'cho': True, 'chow': False, 'lin_all': True, 'lin_gt': True} unchanged: grouping by row across both rules then checks the same pattern under F and R1, and the CSV values pass it. Update the comment on line 180 to say 'below 0.010 except chow under F and R1'. Then regenerate sec17.md.

### 2.3 [numbers / minor] 成立=True，已改

- Where: sec17.md 17.4 B1 tables, lines 583, 595, 612, 624 (generated by T_B1_F / T_B1_R1 in reports/m4_predx_sec17.py lines 116-118)
- Problem: Four difference cells print as ±0.010 right next to a class that carries the 'below 0.010' note. That reads as a contradiction. The 4-decimal fallback exists only in full(). The B1 table cells call f(x.diff_tune_pred) / f(x.diff_tune_gt) directly with 3 decimals.
- Evidence: reports/m4_predx_contrasts_m4-predx-v1.csv: cams11 plain ref F diff_tune_gt=0.0095314 (class_gt 大于, below_margin_gt True), draft line 583 shows '+0.010（6 / 0 / 0） | 大于（小于 0.010）'. cams16 plain 2_lin_gt F diff_tune_pred=-0.0097261 (小于, True), line 595 shows '−0.010（0 / 0 / 6） | 小于（小于 0.010）'. cams16 full 1a R1 diff_tune_pred=0.0099829 (大于, True), line 612 shows '+0.010（5 / 0 / 1） | 大于（小于 0.010）'. cams11 plain ref R1 diff_tune_gt=0.0097768 (大于, True), line 624 shows '+0.010（6 / 0 / 0） | 大于（小于 0.010）'.
- Proposed fix: In the B1 (and T_B1S) cell formatter, apply the same rule as full(): when below_margin is true and the 3-decimal rounding reaches 0.010, print more decimals. Then regenerate. The cells become +0.0095, −0.0097, +0.00998 and +0.0098.
- Refuter: The finding is correct. In reports/m4_predx_sec17.py, f() at line 46 always rounds to 3 decimals. The B1 and T_B1S cells call f(x.diff_tune_pred) and f(x.diff_tune_gt) directly. The 4-decimal fallback exists only in full() at line 63. I scanned reports/m4_predx_contrasts_m4-predx-v1.csv for rows where below_margin* is True and round(|diff|, 3) >= 0.010. The scan returned exactly the four cells named, and all four are on the cross front:
- the diff_tune_gt column for cams11 plain ref (oracle_bonus − oracle_gatea), under rules F and R1;
- the diff_tune_pred column for cams16 full 1a (em_bonus − a01), under R1;
- the diff_tune_pred column for cams16 plain 2_lin_gt, under F.

No row hits this in the diff_tune (GT history) column, and no secondary (T_B1S) row hits it either.

The four cells are lines 583, 595, 612 and 624 of sec17.md. Each prints ±0.010 next to '大于/小于（小于 0.010）'. Elsewhere the same tables print ±0.010 without the note when |diff| >= 0.010, for example in the cams11 full ref row under R1 (GT −0.010 小于) and the cams16 full row '2 本文 − Cho + 加性' under R1 (pred +0.010 大于). So the printed value contradicts the class annotation in four places.

One correction to the proposed fix: 4 decimals is not always enough. The value 0.0099829 rounds to +0.0100 at 4 decimals, so the cams16 full 1a R1 cell would still print 0.0100 next to the note. full() has the same latent flaw, because it switches to d=4 only once.
- Fix applied (refuter's version where given): In reports/m4_predx_sec17.py, add one helper next to f():

def fm(v, m, d=3):
    # a below-0.010 mean must not print as 0.010
    if m == m and bool(m):
        while round(abs(float(v)), d) >= 0.010:
            d += 1
    return f(v, d)

Use it in full() instead of the d=4 bump:

return f"{cls(x['class'], x.below_margin)}（{fm(x.diff_tune, x.below_margin, d)}，{w(x.wzl)}）"

In both T_B1_{rule} and T_B1S, make these replacements:
- f(x.diff_tune) becomes fm(x.diff_tune, x.below_margin)
- f(x.diff_tune_pred) becomes fm(x.diff_tune_pred, x.below_margin_pred)
- f(x.diff_tune_gt) becomes fm(x.diff_tune_gt, x.below_margin_gt)

Then regenerate sec17.md. The four cells become:
- line 583 (cams11 plain ref, F, GT front): +0.0095
- line 595 (cams16 plain 2_lin_gt, F, predicted history): −0.0097
- line 612 (cams16 full 1a, R1, predicted history): +0.00998 (4 decimals would still give +0.0100)
- line 624 (cams11 plain ref, R1, GT front): +0.0098

No other cell changes, because no other row has below_margin true and a 3-decimal rounding of 0.010.

### 2.4 [numbers / minor] 成立=True，已改

- Where: sec17.md line 14 (结果概要, S_PRED16), line 115 (A2 pred table, cams16 full 1a R1, 全部连接) and line 518 (A2 sentence pred cams16 full 1a)
- Problem: The 4-decimal fallback in full() is not enough for this value. It still prints '+0.0100' next to '大于（小于 0.010）', which is the case the generator comment says it prevents.
- Evidence: reports/m4_predx_decomp_contrasts_m4-predx-v1.csv row pred,cams16,full,1a,R1,idf1: diff_tune=0.0099829, class 大于, below_margin True, wzl 5/0/1. Draft: 'R1 大于（小于 0.010）（+0.0100，5 / 0 / 1）'.
- Proposed fix: In full(), raise the decimals until round(|v|, d) < 0.010 (d=5 here), so the cell prints '+0.00998'. Regenerate sec17.md. No other decomp/history/contrast row needs 5 decimals; my scan found only this one, plus pred cams11 full 1c R1 idf1_cross 0.009969, which is not printed.
- Refuter: I checked the finding and it holds. In reports/m4_predx_decomp_contrasts_m4-predx-v1.csv, the row pred,cams16,full,1a,R1,True,idf1 has diff_tune=0.009982947700044662, wzl 5/0/1, class 大于 and below_margin True. In reports/m4_predx_sec17.py, full() moves to 4 decimals when the 3-decimal rounding reaches 0.010. That is not enough here: round(0.0099829, 4) is still 0.0100, so f() prints '+0.0100'. The output keeps the contradiction the comment on line 66 says the code prevents.

A grep of sec17.md for '0.0100' finds only this value, in three places. Line 14 (S_PRED16) and line 518 both have 'R1 大于（小于 0.010）（+0.0100，5 / 0 / 1）'. Line 115 has the same text in the 全部连接 cell of the cams16 full 1a R1 row.

I scanned every float column of the m4_predx_*_m4-predx-v1.csv outputs for |v| in [0.00995, 0.010). Only two diff_tune values fall in that range: this one, and pred cams11 full 1c R1 idf1_cross (0.0099693), which sec17.md does not print with 4 decimals. contrasts diff_tune_pred row 69 (cross cams16 full 1a em_bonus a01 R1) is the same value again; it does not show up as 0.0100 in the draft. The other hits are per-scene columns (diff_sNN) or grid handoff_f1, and none of them is printed through full(). The neighbouring idf1_dedup value 0.0099028 prints as +0.0099, which is correct.
- Fix applied (refuter's version where given): In reports/m4_predx_sec17.py, replace the one-step fallback in full() with a loop. This keeps 3 decimals in every other case:
    if x.below_margin == x.below_margin and bool(x.below_margin):
        while round(abs(float(x.diff_tune)), d) >= 0.010:
            d += 1   # a mean just below 0.010 must not print as 0.010 next to the below-0.010 note
Regenerate sec17.md. Lines 14, 115 and 518 should then read 'R1 大于（小于 0.010）（+0.00998，5 / 0 / 1）'. After regenerating, grep sec17.md to confirm that '0.0100' and '+0.010（' never appear next to '（小于 0.010）'.

### 2.5 [numbers / minor] 成立=True，已改

- Where: sec17.md line 12 (结果概要 first bullet): '…full 下 GT 历史 / 预测历史 / GT 前端分别是 0.00047 / 0.00057 / 0.00719，plain 下是 0.00000。这比第 16 节的多重匹配上界（0.010 至 0.031）小一到两个数量级。'
- Problem: '这' covers the GT-front values listed just before it: tune mean at most 0.00162 and per-point maximum 0.00719. Those are only about 1.4 to 6 times below 0.010, not one to two orders of magnitude. The section-16 bound (16.2) is also a predicted-front quantity, so it does not apply to the GT front. The claim holds only for the predicted-tracklet values: 0.00010 mean, 0.00047 / 0.00057 per point.
- Evidence: reports/m4_predx_decomp_m4-predx-v1.csv, idf1 − idf1_dedup: full per-point max by mode is cross 0.000466, pred 0.000567, gt 0.007189. Rule-F tune-mean max is gt 0.001616 and cross/pred 0.000102. M4_progress_20261112.md line 1814 (16.2, predicted front): '多重匹配上界是 0.010 至 0.031，12 个（场景，相机集）上都不小于 0.010'.
- Proposed fix: Replace the sentence with: '预测轨迹段上的这些量（两种历史）比第 16 节预测前端的多重匹配上界（0.010 至 0.031）小一到两个数量级；GT 前端的量不与这个上界比。'
- Refuter: I recomputed idf1 − idf1_dedup from reports/m4_predx_decomp_m4-predx-v1.csv and the finding holds. In full, the largest per-point values are cross (GT history) 0.000466 (cho_bonus), pred 0.000567 (em_bonus) and gt 0.007189 (cho_bonus). In plain every value is 0. The largest rule-F tune mean over the 6 tune scenes, excluding s01, is gt 0.001616. The draft's "0.00162" and "0.00719" are therefore correct, but they sit only 1.4 times (0.00719) to 6 times (0.00162) below the lower end of the bound, 0.010. "一到两个数量级" does not hold for them. The bound is also a predicted-front quantity: 16.2, line 1814, is the predicted-front section, so it is the wrong reference for GT-front values. The claim does hold for the predicted-tracklet values under both histories. Their per-point values of 0.00047 and 0.00057 are about 18 to 66 times below the bound, and their tune means of 0.0001 or less are about 100 times below. One side note that does not change this finding: my tune-only F mean for pred came out at 0.000068, under the draft's "至多 0.00010", so the "至多" wording is still true.
- Fix applied (refuter's version where given): Replace '这比第 16 节的多重匹配上界（0.010 至 0.031）小一到两个数量级。' with '预测轨迹段上的这些量（两种历史）比第 16 节预测前端的多重匹配上界（0.010 至 0.031）小一到两个数量级；这个上界是预测前端的量，GT 前端的量（tune 均值至多 0.00162，每个点至多 0.00719）不与它比。'

### 2.6 [numbers / minor] 成立=True，已改

- Where: sec17.md line 973 (17.5, third bullet): '预测历史下 1a 唯一的“大于”是 cams16 full（F，+0.016，6 / 0 / 0），换成 GT 历史后是“分不出”（+0.004，4 / 0 / 2）。'
- Problem: The sentence gives F only. Under R1 the same cell on the predicted history is also 大于 (below 0.010). The spec (B 判读) requires every B1 reading to give F with R1 and R2 side by side. Read with the word '唯一', it suggests a single 大于 overall.
- Evidence: reports/m4_predx_contrasts_m4-predx-v1.csv, cams16 full 1a: R1 diff_tune_pred=0.0099829, class_pred 大于, below_margin_pred True, wzl_pred 5/0/1; R2 diff_tune_pred=0.006126, 分不出. Cross: F +0.004153 分不出 (4/0/2), R1 +0.001349 分不出 (3/0/3), R2 +0.000334 分不出 (3/0/3).
- Proposed fix: Replace with: '预测历史下 1a 的“大于”只在 cams16 full：F 大于（+0.016，6 / 0 / 0），R1 大于（小于 0.010）（+0.00998，5 / 0 / 1），R2 分不出（+0.006，4 / 0 / 2）；换成 GT 历史后 F 分不出（+0.004，4 / 0 / 2），R1 分不出（+0.001，3 / 0 / 3），R2 分不出（0.000，3 / 0 / 3）。'
- Refuter: The finding holds. The CSV values match it. In reports/m4_predx_contrasts_m4-predx-v1.csv, the cross rows for cams16 full 1a are lines 70 to 72. On the predicted history, F is 大于 (+0.016126, 6/0/0). R1 is also 大于 (+0.009983, 5/0/1, below_margin_pred True). R2 is 分不出 (+0.006126, 4/0/2). On the GT history (cross), all three are 分不出: F +0.004153 4/0/2, R1 +0.001349 3/0/3, R2 +0.000334 3/0/3. No other cell has 1a 大于 on the predicted history under any rule. The cams11 cells and cams16 plain are 小于 or 分不出.

Line 45 of the spec says every B1 sentence must give the F class and, in the same sentence, the R1 and R2 classes. Line 973 of the draft gives F only for both the predicted history and the GT history. That leaves out the second 大于, the one under R1 on the predicted history (below 0.010). So "唯一的'大于'" reads as if there were only one 大于 in total, which is wrong: the cell is the only one, but it is 大于 under two rules. That is a spec violation and a wording that understates the result, not a style point. The proposed fix gives the right numbers and classes. One small change: write the R1 value with enough digits not to round to 0.010, and mark it 小于 0.010 the way the rest of the draft does.
- Fix applied (refuter's version where given): Replace the clause with: '预测历史下 1a 的"大于"只在 cams16 full 一格：F"大于"（+0.016，6 / 0 / 0），R1"大于"且小于 0.010（+0.0100，5 / 0 / 1；实为 +0.00998），R2"分不出"（+0.006，4 / 0 / 2）；换成 GT 历史后三种规则都是"分不出"（F +0.004，4 / 0 / 2；R1 +0.001，3 / 0 / 3；R2 +0.000，3 / 0 / 3）。' Simpler and equally valid for the R1 value: write '+0.00998' directly. Also fix the same text in reports/m4_predx_sec17_template.md or reports/m4_predx_sec17.py, depending on which one makes this sentence, so the next regeneration keeps the change.

### 2.7 [numbers / minor] 成立=True，已改

- Where: sec17.md line 979 (17.6 item 1): '…R1 下也都是“小于”（cams11 plain：Cho −0.005、Cho 宽 −0.014、Lin(all) −0.008、Lin(gt) −0.008；cams16 plain：Cho −0.008、Cho 宽 −0.020、Lin(all) −0.005、Lin(gt) −0.009）。'
- Problem: The R1 list states the class 小于 for six values below 0.010 without the required below-0.010 note. The note appears only in the F parenthesis.
- Evidence: reports/m4_predx_history_m4-predx-v1.csv, rule R1, plain: cho cams11 −0.004689, lin_all −0.007695, lin_gt −0.007840, cho cams16 −0.008076, lin_all −0.005419, lin_gt −0.008773 (all below_margin True). chow −0.013983 and −0.019627 (below_margin False).
- Proposed fix: End the R1 parenthesis with '；除 Cho 宽外都小于 0.010', matching the F clause.
- Refuter: The finding holds. In 17.6 item 1, the R1 parenthesis gives the class 小于 for six differences whose |mean| is below 0.010, and it does not add the note the class rule requires. I checked reports/m4_predx_history_m4-predx-v1.csv (setting plain, rule R1). For cams11: cho −0.004689, lin_all −0.007695, lin_gt −0.007840, all with below_margin=True; chow −0.013983 with below_margin=False. For cams16: cho −0.008076, lin_all −0.005419, lin_gt −0.008773 (row present, below_margin=True); chow −0.019627 with below_margin=False. Every row is class 小于 with 0/0/6. The F parenthesis in the same sentence ends with '；除 Cho 宽外都小于 0.010'. The summary bullet (sec17.md line 17) already says 'F、R1 下都是“小于”（除 Cho 宽外都小于 0.010；17.6 第 1 条）', so the note is missing only from the R1 list. The rounded values in the draft match the CSV: −0.005, −0.014, −0.008, −0.008 for cams11 and −0.008, −0.020, −0.005, −0.009 for cams16.
- Fix applied (refuter's version where given): Edit reports/m4_predx_sec17_template.md, the source of sec17.md, so that the R1 parenthesis in 17.6 item 1 ends with the same note as the F parenthesis. The text becomes '…R1 下也都是“小于”（cams11 plain：Cho −0.005、Cho 宽 −0.014、Lin(all) −0.008、Lin(gt) −0.008；cams16 plain：Cho −0.008、Cho 宽 −0.020、Lin(all) −0.005、Lin(gt) −0.009；除 Cho 宽外都小于 0.010）。' Then regenerate the section with reports/m4_predx_sec17.py.

### 2.8 [spec / major] 成立=True，已改

- Where: 17.5 last bullet (sec17.md line 975; template reports/m4_predx_sec17_template.md line 176)
- Problem: Overstated and wrongly attributed. The bullet says the methods paper can only write "在预测前端上没有观察到 GT 前端上的关系，把历史一侧换成 GT 轨迹段后也没有观察到" and that this follows from 第 16 节 and 本节. On the predicted front, though, some GT-front relations were observed. Section 16 has no such wording: grep finds "没有观察到" only in the template.
- Evidence: reports/m4_predx_contrasts_m4-predx-v1.csv, cross cams16 full F rows. 1a: diff_tune_pred +0.0161 大于, GT +0.0516 大于. 3a: pred +0.0255 大于, GT +0.0654 大于; cross +0.0050 大于 (vs_gt 同向，本侧小于 0.010). 2_cho / 2_lin_all / 2_lin_gt: pred +0.012 / +0.013 / +0.013, all 大于. Under F, 1c and ref are 大于 on cross, pred and GT in three cells (vs_gt 同向，两边都不小于 0.010: 6 items). M4_progress_20261112.md line 2216 (16.7 item 1) says the predicted front was not 大于 in three cells, not that it was never 大于, and keeps cams16 full 1a and the opponents' cams16 full.
- Proposed fix: Replace the quoted sentence with one limited to what the data show, for example: “在预测前端上，本文 − 外观基线（1a）在 cams11 full、cams11 plain、cams16 plain 三格三种规则下都不是‘大于’，只有 cams16 full 在 F 下是‘大于’（第 16 节）；把历史一侧换成 GT 轨迹段（区域和拓扑两样）后，1a 和三个对手对比在四格、三种规则下都没有‘大于’”. After it, list the limitations of both sections. Drop “按第 16 节……只能写成”, or cite 16.7 item 1 for its own wording.
- Refuter: The finding holds. The quoted sentence at sec17.md line 975 (template line 176) is "按第 16 节和本节只能写成'在预测前端上没有观察到 GT 前端上的关系，把历史一侧换成 GT 轨迹段后也没有观察到'". The data in reports/m4_predx_contrasts_m4-predx-v1.csv contradict it on both sides, and section 16 does not say it.

Predicted history (diff_tune_pred / class_pred), with the GT front in the same cell also 大于:
- 1a, cams16 full: F +0.0161 大于, R1 +0.0100 大于.
- 2_cho / 2_lin_all / 2_lin_gt, cams16 full: F +0.0121 / +0.0134 / +0.0126 大于; R1 +0.0103 / +0.0122 / +0.0112 大于.
- 3a, cams16 full: F +0.0255 大于; R1 and R2 +0.0226 大于.
- 1c and ref under F: 大于 in cams11 plain, cams16 full and cams16 plain.

Cross (GT history, diff_tune / class):
- 3a, cams16 full F: +0.0050 大于, vs_gt "同向，本侧小于 0.010".
- 1c and ref under F: 大于 in the same three cells, vs_gt "同向，两边都不小于 0.010" in cams16 full and cams16 plain.

So relations from the GT front were observed on both sides. The grep confirms "没有观察到" appears only in the template line, not in M4_progress_20261112.md. Section 16.7 item 1 says something narrower: 1a is not 大于 in three cells under all three rules; the one 大于 is cams16 full; and the opponents keep the GT direction only in cams16 full. The "按第 16 节……只能写成" attribution is therefore wrong.

The checker's own fix has three errors:
- It says the predicted front has 1a 大于 in cams16 full "在 F 下" only. R1 is also 大于 (+0.0100, and 16.7 item 1 says R1 is still 大于 but below 0.010); R2 is 分不出 (+0.0061).
- It says the opponent contrasts are checked "三种规则下". The CSV has no R2 rows for the 2_* contrasts, only F and R1.
- It leaves out cross 3a in cams16 full under F (+0.0050 大于). That item is outside the 1a/opponent scope it names, but any wording claiming no 大于 under GT history must not cover 3a.

The cross half of the proposed fix does check out for 1a and the three opponent contrasts. 1a has no 大于 in the four cells under F, R1 or R2 (cams16 full: F +0.0042, R1 +0.0013, R2 +0.0003, all 分不出). The 2_* contrasts have no 大于 in the four cells under F or R1.
- Fix applied (refuter's version where given): Replace the template's line 176 bullet with this text:

"- 方法论文里与部署有关的讨论，只能按第 16.7 节第 1 条和本节 17.4 的读数写，不能概括成‘预测前端上没有 GT 前端上的关系’。预测历史下，1a 在 cams11 full、cams11 plain、cams16 plain 三格三种规则下都不是‘大于’；cams16 full 在 F 下是‘大于’（{b|cams16_full.1a.F|diff_tune_pred}），R1 下是‘大于’但小于 0.010，R2 下分不出。三个对手对比只在 cams16 full 与 GT 前端同向（F、R1）。把历史一侧换成 GT 轨迹段（区域和拓扑两样）后，1a 在四格三种规则下、三个对手对比在四格 F 和 R1 下都没有‘大于’；3a 在 cams16 full F 下仍是‘大于’但小于 0.010（{b|cams16_full.3a.F|diff_tune}）。1c 和参照在两种历史下的 F 都有与 GT 前端同向的格。这些都是 tune 上的事后读数，要同时列出两节的限制（16.8、17.6）。"

Also drop the clause "按第 16 节和本节只能写成" and its quotation. Fill the placeholder for the R1 value using the same field style the template already uses (diff_tune_pred, rule R1), or write it as a literal value. Then regenerate sec17.md with reports/m4_predx_sec17.py.

### 2.9 [spec / minor] 成立=True，已改

- Where: 结果概要 bullet 1 (sec17.md line 12): '每个点的最大值（全部规则和场景），full 下 GT 历史 / 预测历史 / GT 前端分别是 0.00047 / 0.00057 / 0.00719，plain 下是 0.00000。这比第 16 节的多重匹配上界（0.010 至 0.031）小一到两个数量级。'
- Problem: “这” takes in the GT-front per-point maximum 0.00719. That value is less than 1.5 times below 0.010, so it is the same order as the bound, not one to two orders smaller. The section 16 bound is also computed for the predicted front only (section 16 table column 多重匹配上界, line 1793/1814), so GT-front values should not be set against it.
- Evidence: Recomputed from reports/m4_predx_decomp_m4-predx-v1.csv, max of idf1 − idf1_dedup over setting=full: gt 0.007189, cross 0.000466, pred 0.000567. 0.010/0.00719 ≈ 1.4.
- Proposed fix: Change to: '…这在预测轨迹段上（0.00047 / 0.00057）比第 16 节的多重匹配上界（0.010 至 0.031，预测前端的量）小一到两个数量级；GT 前端的值只作参照，不与这个上界比。'
- Refuter: The finding holds. I recomputed max(idf1 − idf1_dedup) from reports/m4_predx_decomp_m4-predx-v1.csv. With setting=full, over all rows (the decomp file has no majority-identity reference row), the maxima are gt 0.0071887, cross 0.0004662 and pred 0.0005671. With setting=plain all three are 0.0. These match the draft's numbers. The sentence '这比第 16 节的多重匹配上界（0.010 至 0.031）小一到两个数量级' still covers all three values. For the GT-front value it is wrong: 0.010/0.00719 ≈ 1.39, which is the same order of magnitude, not one to two smaller. For the predicted-tracklet values it is right: 0.010/0.00057 ≈ 17.5 and 0.031/0.00047 ≈ 66. The comparison also crosses front ends. reports/m4_pred_spec_20261117.md line 30 defines the bound per (scene, camera set) as 2·n_multi/(n_gt+n_pred) over predicted boxes. Section 16 reports it in the 16.2 table (M4_progress_20261112.md line 1793), next to the predicted-front columns, and lines 1814-1816 tie it to duplicate predicted tracklets. No such bound is given for the GT front, so 0.00719 has no bound in section 16 to be set against. The draft's line 972 summary already quotes only the predicted-tracklet maximum (0.00057), so it is unaffected.
- Fix applied (refuter's version where given): Replace the sentence '这比第 16 节的多重匹配上界（0.010 至 0.031）小一到两个数量级。' with '预测轨迹段上的两个值（0.00047 / 0.00057）比第 16 节的多重匹配上界（0.010 至 0.031，只对预测前端算）小一到两个数量级；GT 前端的 0.00719 没有对应的上界，不与它比。' This avoids the word 参照 in the proposed fix, which already names the 多数身份参照 row. Make the same edit in reports/m4_predx_sec17_template.md and regenerate sec17.md with reports/m4_predx_sec17.py, so the template and the draft do not drift apart.

### 2.10 [spec / minor] 成立=False，不改（反驳成立）

- Where: 17.3 逐项的句子, lines 518, 520, 521, 522 (pred cams16 full: 1a, 2_cho, 2_lin_all, 2_lin_gt), and 结果概要 bullet 3 (line 14)
- Problem: F interaction is ≥ 0.010, so F correctly gets the interaction form. That F sentence, though, is placed after the R1 / R2 single-class sentences. This breaks the spec's “F is the main reading, written first” and the draft's own header at line 491: “每一项 F 在前，R1、R2 并排在同一句里”.
- Evidence: Line 520: '…只留跨相机连接时 R1 分不出（−0.002…），含经…；只留同相机连接时 R1 大于（小于 0.010）…；交互项之差 R1 大于（小于 0.010）（+0.005…）。F 下这一格的差有相当一部分只在两类连接同时存在时出现（交互项之差 F 为 +0.012（5 / 0 / 1））。' decomp_contrasts pred,cams16,full,2_cho,F,idf1_inter = +0.012, 5/0/1. The same order appears on line 14 (1a: F +0.016).
- Proposed fix: In the generator (reports/m4_predx_sec17.py), put the F interaction-form sentence directly after the 全部连接 clause and before the R1 / R2 single-class sentences, for example: '…F 下这一格的差有相当一部分只在两类连接同时存在时出现（交互项之差 F 为 +0.012（5 / 0 / 1））；R1 下只留跨相机连接时…'. Apply the same change to template line 14 and re-render.
- Refuter: The finding is refuted, and the numbers it cites are correct. decomp_contrasts has pred,cams16,full,idf1_inter under F at +0.0157 (6/0/0) for 1a, +0.0122 (5/0/1) for 2_cho, +0.0153 (6/0/0) for 2_lin_all and +0.0127 (6/0/0) for 2_lin_gt. All four are 大于 and at least 0.010, so the interaction form for F is correct. The draft writes them as +0.016 / +0.012 / +0.015 / +0.013, and the R1/R2 values on lines 518 and 520-522 match their rows.

The finding's premise does not hold, though. The spec (reports/m4_predx_spec_20261117.md) has no "F written first" rule. Line 45 says "主要读法是 F" and that each sentence writes F's class with R1 and R2 side by side in the same sentence. Line 31 requires a rule whose interaction mean is at least 0.010 to drop its single-class sentences and get the separate "相当一部分" sentence instead. So when F and R1/R2 fall on different sides of 0.010, the spec forces two sentences, and it sets no order between them.

The generator (reports/m4_predx_sec17.py lines 262-264) always writes the single-class sentence first and the interaction-form sentence second. It does this whichever rule is on which side. Lines 493, 494 and 497 (cams11 full on GT history) show the mirror case: F single-class first, then the R1/R2 interaction-form sentence. Lines 518 and 520-522 apply the same scheme with the roles swapped.

The header on line 491 also holds. Each item opens with the 全部连接 sentence led by F. In every sentence that names F, F comes before R1 and R2. The header itself says the single-class reading is replaced by the interaction sentence for rules at or above 0.010, which describes this split. Every value on lines 518, 520-522 and 14 is correct and present, so the order is a presentation choice, not an error, a spec violation or an overstated claim.
- Fix applied (refuter's version where given): No fix is required. If the author wants the F reading of the decomposition to come before R1/R2, change reports/m4_predx_sec17.py around lines 262-264. When F is the rule in the interaction-form list (`big`) and some other rule is not, emit the "F 下这一格的差有相当一部分……" sentence before the "只留跨相机连接时 …" sentence. Then re-render, which also changes 结果概要 line 14. Apply the same ordering to the mirror case on lines 493, 494 and 497, so each item writes its F-bearing sentence first. Doing only lines 518 and 520-522 would leave two different orderings in the section.

### 2.11 [spec / minor] 成立=True，已改

- Where: 记号 (line 35) vs every 分不出 item in tables and sentences, e.g. line 498 'R2 分不出（0.000，3 / 0 / 3）', line 13 'R1 分不出（−0.001，3 / 0 / 3）'
- Problem: The spec (line 28) and the draft's 记号 both say a note is added whenever |mean| < 0.010. The generator's cls() (m4_predx_sec17.py line 60, `k != '分不出'`) never adds it to 分不出. A reader of 记号 will expect the note on every |mean| < 0.010 item and finds it missing on 分不出. Section 16's tables follow the same practice, but the stated rule does not say so.
- Evidence: My check of the 60 A2 sentences against reports/m4_predx_decomp_contrasts_m4-predx-v1.csv: every mismatch is a 分不出 item with below_margin=True that has no note, e.g. cross,cams16,full,1a,R2,idf1 diff +0.00033 below_margin True, printed '分不出（0.000，3 / 0 / 3）'. Nothing else mismatched.
- Proposed fix: Make line 35 say what is done: '均值绝对值小于 0.010 时，“大于”“小于”后加注（小于 0.010）；“分不出”不加注（与第 16 节的表相同）'. Alternatively add the note to 分不出 in cls().
- Refuter: I could not refute it. The 记号 entry on draft line 35 says "均值绝对值小于 0.010 时加注" with no exception, and spec line 28 says the same. The generator does something different: cls() in reports/m4_predx_sec17.py line 60 adds the note only when `k != '分不出'`. So no 分不出 item ever gets the note. Two examples: draft line 13 prints "R1 分不出（−0.001，3 / 0 / 3）" and line 498 prints "R2 分不出（0.000，3 / 0 / 3）", although both means are below 0.010. "分不出（小于" appears 0 times in sec17.md and 0 times in M4_progress_20261112.md. Section 16 does the same thing in practice, but its own rule text (M4_progress line 1785, "均值的绝对值小于 0.010 时加注") does not state the exception either. Neither the draft, the spec nor section 16 discloses it anywhere. A reader who applies the stated rule will expect notes that are not there. No number or class changes, so this is a wording gap between the stated rule and what is printed, not a computation error.
- Fix applied (refuter's version where given): Change the rule text inside the parentheses of the 记号 line in reports/m4_predx_sec17_template.md, then rerun reports/m4_predx_sec17.py so sec17.md picks it up. New wording: "均值绝对值小于 0.010 时，在“大于”“小于”后加注（小于 0.010）；“分不出”不加注（第 14 – 16 节的表也是这样）". Do not change cls(). Adding the note to 分不出 would break the layout section 16 uses for these tables, and it would change what "加注改变" means in the A1 dedup count (0 of 288).

### 2.12 [spec / minor] 成立=True，已改

- Where: 17.1 独立核查 sub-bullet 4 (line 30): '同一个点上，换历史效应的两种 Shapley 份额之差（同相机 / 跨相机）在本文 cams11 full 是 −0.0172 / −0.0094 … 所以不能概括成“GT 历史下同相机连接变少”（B3 表；B3 只进表，不读）'
- Problem: This contradicts itself. Line 18 and the B3 header say B3 goes only into the table, with no sentences, because the spec gives B3 no sentence form ('规格没有列出写法的结果只进表'). Line 30 still states eight B3 values in prose, under F only, with no class and no R1 / R2, and draws a reading from them (cams16 cross-link counts did not drop, 所以…).
- Evidence: The values are correct: reports/m4_predx_history_decomp_m4-predx-v1.csv, full F: em_bonus cams11 same_sh −0.01718, cross_sh −0.00941; cams16 n_cross +4.17 (4/0/2); oracle_bonus cams16 n_cross +24.5 (4/0/2). The prose form is what conflicts with 'B3 只进表'.
- Proposed fix: Shorten to: '它对读法提出的修正都已写进本节：B3 的 Shapley 份额之差和连接数之差不能概括成“GT 历史下同相机连接变少”（见 17.4 B3 表，只进表）；规格限制 2 (c) 漏了 Lin(gt)（17.6）；…'. Drop the numbers.
- Refuter: The finding holds. I checked it against the draft. sec17.md line 18 says "同一个点上拆开的换历史效应（B3）只进表（17.4），规格没有给它句子的写法". The B3 header at line 843 says "不写句子". Line 30 then gives eight B3 Shapley-share values in prose (em_bonus cams11 full −0.0172 / −0.0094, oracle_bonus cams11 full −0.0238 / −0.0229, cams16 full −0.0052 / −0.0067 and −0.0077 / −0.0128). It adds a count statement, "cams16 full 两行的跨相机连接数没有变少". It then draws a reading from them: "所以不能概括成…". The same clause also says "B3 只进表，不读", so the line contradicts itself.

These sentences also break the spec's sentence form. Spec line 45 says every B1, B2, B3, A1 and A2 sentence gives the F class with R1 / R2 side by side. Line 30 gives raw F means with no class, no 正 / 零 / 负 counts and no R1 / R2. Spec line 48 also says "不写'差来自……'", and line 30's "所以" sentence is an inferential reading about where the difference comes from.

The first check round already upheld this point for the summary (check17_findings.md line 152 (d): "Line 16 writes sentences for B3 … B3 results belong only in the table"; fix at line 158: "Drop the B3 sentences"). The number values themselves are correct; they match reports/m4_predx_history_decomp_m4-predx-v1.csv full F and the verification record line 92. Only the prose form is wrong.

The proposed fix still keeps a B3 reading ("B3 的 Shapley 份额之差和连接数之差不能概括成…"), so it only partly removes the problem.
- Fix applied (refuter's version where given): In sec17.md line 30, and in its source in reports/m4_predx_sec17_template.md, replace everything from "同一个点上，换历史效应的两种 Shapley 份额之差" to "（B3 表；B3 只进表，不读）" with this text: "本节不按 B3 概括换历史效应来自哪一类连接，B3 只进表（17.4）". The rest of the bullet stays as it is, so the line reads: "它对读法提出的修正都已写进本节：本节不按 B3 概括换历史效应来自哪一类连接，B3 只进表（17.4）；规格限制 2 (c) 漏了 Lin(gt)（17.6）；连接集合表里后继变化的方向（17.3 表头）；R2 下与外观基线的对比用的是外观基线的 R1 选点（与第 16 节相同，记号）。本节引用的'核查另算'的数只在核查记录里。" Leave the per-cell values to the B3 table and to reports/m4_predx_verify_20261117.md. Regenerate sec17.md with reports/m4_predx_sec17.py.

### 2.13 [spec / minor] 成立=True，已改

- Where: 17.4 B2 sentences (lines 824-831) and 结果概要 bullet 4 (line 15)
- Problem: (1) The spec gives no sentence form for B2. Only the expectation report is required: the count of 小于 cells per row and rule, and the 1a plain classes, and that is already in the table at lines 833-839. The draft writes eight B2 sentences anyway, while treating B3 ('规格没有给它句子的写法', line 18) as table-only. (2) Summary bullet 4 states the B2 result (lower under GT history in all four cells) in bold, without the spec's required caveat that the full-cell 小于 also fits limitation 2 and is not to be read on its own as the history side being worse. It also lists the plain values −0.007 / −0.003 / −0.009 / −0.009 under 小于 without the <0.010 note; the note only comes in the next bullet.
- Evidence: Spec line 45: '规格没有列出写法的结果只进表，不写句子'. Spec line 49: 'full 下的“小于”同时符合限制第 2 条的解释，不单独读成历史一侧更差'. reports/m4_predx_history_m4-predx-v1.csv: em_bonus cams11 plain F −0.0067 below_margin True; cams16 plain F −0.0030 True; oracle_bonus −0.0091 / −0.0094 True.
- Proposed fix: Either drop the eight B2 sentences, since the B2 table and the expectation table carry them, or say that they are the spec's expectation report. In line 15, add after the numbers: '（plain 两格小于 0.010）；full 两格的“小于”同时符合规格限制第 2 条的解释，不单独读成历史一侧更差（17.4）'.
- Refuter: The finding is only partly right. Part (2) holds and part (1) does not.

Part (1) is refuted. The spec does provide for B2 sentences. Spec line 45 reads: "B1、B2、B3 和 A1、A2 的每一句都写 F 的类别，并在同一句里并排写出 R1、R2 的类别". Spec line 54 reads: "其余按第 16 节的写法". So B2 sentences in the section-16 form are allowed, and arguably expected. Draft lines 824-831 use that form ("tune 上（事后），预测轨迹段上…", with F, R1 and R2 side by side), cover every cell, and contain no banned words. The "只进表" clause on line 45 does not make them a violation. The draft keeping B3 table-only is a separate and more conservative choice; it does not show the B2 sentences are wrong.

Part (2) holds. Draft line 15 states in bold that the IDF1 of 本文 and oracle 加性 under GT history is "小于" the value under predicted history in all four cells under F. It gives no caveat for the two full cells. Spec line 49 requires that caveat: "full 下的“小于”同时符合限制第 2 条的解释，不单独读成历史一侧更差". The caveat appears only in 17.4 (line 841), not in the summary.

The same bullet lists the plain values −0.007, −0.003, −0.009 and −0.009 under the "小于" label without the <0.010 note that the class rule requires and that the draft uses everywhere else ("小于（小于 0.010）"). The note appears only two bullets later, on line 17.

Values checked in reports/m4_predx_history_m4-predx-v1.csv, F rows:
- cams11 plain em_bonus: diff −0.006700, below_margin True
- cams16 plain em_bonus: diff −0.002956, below_margin True
- cams11 plain oracle_bonus: diff −0.009114, below_margin True
- cams16 plain oracle_bonus: diff −0.009391, below_margin True
- full rows: em_bonus −0.026584 and −0.011974; oracle_bonus −0.046714 and −0.020491; all four below_margin False
- Fix applied (refuter's version where given): Keep the eight B2 sentences at lines 824-831; the spec (lines 45 and 54) provides for them. Fix only line 15 (summary bullet 4).

1. Replace the opening bold clause with: "**换成 GT 历史后，本文和 oracle 加性在预测轨迹段上的 IDF1 在四格、F 下都是“小于”预测历史下的值**（本文 −0.027 / −0.012 / −0.007 / −0.003；oracle 加性 −0.047 / −0.020 / −0.009 / −0.009；按 cams11 full / cams16 full / cams11 plain / cams16 plain 的顺序；plain 两格小于 0.010）。"

2. After "按规格这是**与预期相反**：规格事先写的是两行各自至少三格不降低。", insert: "full 两格的“小于”同时符合规格限制第 2 条 (a) 的解释，不单独读成 GT 历史更差（17.4）。"

## 第三轮：第二轮的改动是否改对、手写部分重读（两个视角）

意见 1 条，反驳后成立 1 条。之后没有再开一轮。

### 3.0 [fresh / minor] 成立=True，已改

- Where: 17.5, second bullet (sec17.md line 972; template reports/m4_predx_sec17_template.md line 173)
- Problem: The scope of '与上界同一量级' is ambiguous. The clause comes after two listed amounts, so it can be read as covering 0.00057 as well. For the full-setting rows that would be wrong. The summary (bullet 1) and 17.2 put 0.00057 one to two orders of magnitude below the bound. Only the 多数身份参照 row (0.00830) is the same order as the bound.
- Evidence: Draft text: 'full 下各行在预测轨迹段上每个点至多 0.00057，多数身份参照行每个点至多 0.00830 / 0.00830（GT 历史 / 预测历史），与上界同一量级。' Recomputed from m4_predx_decomp_m4-predx-v1.csv as idf1 − idf1_dedup: the per-point maximum on full is 0.00047 on cross and 0.00057 on pred, and the ceil row reaches 0.0083 on both. The section 16 bound is 0.010 to 0.031, so 0.010 / 0.00057 ≈ 18 and 0.031 / 0.00057 ≈ 54.
- Proposed fix: In template line 173, change '…每个点至多 {N_DUP_FULL_PRED}，多数身份参照行…' to '…每个点至多 {N_DUP_FULL_PRED}，比上界小一到两个数量级；多数身份参照行…'. The final '与上界同一量级' then applies only to the 多数身份参照 row. Regenerate sec17.md with reports/m4_predx_sec17.py.
- Refuter: Checked against the data and it holds. Draft line 972 (template line 173) reads '…full 下各行在预测轨迹段上每个点至多 0.00057，多数身份参照行每个点至多 0.00830 / 0.00830（GT 历史 / 预测历史），与上界同一量级。' The comma list ends with one trailing clause, so '与上界同一量级' can be read as covering both amounts. For the full rows that reading is wrong. I recomputed idf1 − idf1_dedup from reports/m4_predx_decomp_m4-predx-v1.csv. The per-point maximum for full is 0.000466 on cross (GT history) and 0.000567 on pred. The ceil row is stored with setting=none, so 'full 下各行' correctly leaves it out. The ceil row reaches 0.008296 on both cross and pred. Against the section 16 bound of 0.010 to 0.031, 0.00057 is about 18 to 54 times smaller, which is one to two orders of magnitude. Only 0.0083 is the same order as the bound. Summary bullet 1 (draft line 12) already splits the two cases. It says '比…上界（0.010 至 0.031）小一到两个数量级' for the full rows, and it puts '与上界同一量级' only on the ceil row after '多数身份参照行不同'. 17.5 bullet 2 loses that split, so on its own it can be read as contradicting bullet 1. This is a wording ambiguity, not a wrong number.
- Fix applied: In reports/m4_predx_sec17_template.md line 173, change '…full 下各行在预测轨迹段上每个点至多 {N_DUP_FULL_PRED}，多数身份参照行每个点至多 {N_DUP_CEIL}（GT 历史 / 预测历史），与上界同一量级。' to '…full 下各行在预测轨迹段上每个点至多 {N_DUP_FULL_PRED}，比第 16 节的多重匹配上界小一到两个数量级；多数身份参照行每个点至多 {N_DUP_CEIL}（GT 历史 / 预测历史），与上界同一量级。' This matches the wording of summary bullet 1. Then regenerate sec17.md with reports/m4_predx_sec17.py and check that line 972 now separates the two cases.
