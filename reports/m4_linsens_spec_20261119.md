# Lin 未给参数的单因素敏感性（`m4-linsens-v1`；2026-11-19，先于输出提交）

对应 `PLAN_next_20261116.md` 3.2 第 8 项（用户 2026-11-19 选择做 3.2 第 5 – 8 项，顺序预检 → 第 8 项 → 第 7 项；“Start item 8”）。**性质：test 之后、仅 tune（s10 s11 s13 s16 s18 s20）和 dev（s01）、GT tracklet 前端的事后分析。** 不读 test（s14 / s17 / s19）。`m4-v5` 和之前各版本的任何行都不改；`src/`、`scripts/`、`configs/` 保持冻结提交 4a3f458；新脚本只放在 `reports/`，只导入已有模块。不验证、不替代、不修正、也不解释第 12 节的任何判定。

## 要回答的问题

第 12 节在 IDF1 上能写“高于”的对手只有 Lin（cams16），而 Lin 论文没有给出的几个值是我们在 tune 上按 Lin 自己打分的 IDF1 选的（`scripts/m4_tune_lin.py`，冻结在 `configs/m4.yaml` 的 `lin` / `lin_fixed`），没有做过敏感性：Lin 自己打分的调参网格只覆盖了 dur_min_s、disp_min、pre_dist、kde_bw_s、var_unit_s 的部分值，n_min、rho、eps、Lin + 加性行和与本文的对比从未变过。本版本问：**一次只改一个 Lin 未给出（或原文有歧义）的值、其余取冻结值时，Lin 的各行和“本文 − Lin”的对比在 tune 上的类别各是什么。** 只描述，不回答“Lin 调得是否公平”。

## 改哪些值（一次一个；登记表 `reports/M4_parameter_register.csv` 的 L 行）

| 值 | 登记 | 冻结值（cams11 all / gt；cams16 all / gt） | 改成（一次一个，冻结值本身不重复） |
|---|---|---|---|
| dur_min_s 高置信时长下限 | L03，原文未给 | 5 / 5；0 / 0 | 0、5、10 |
| disp_min 高置信位移下限 | L03，原文未给 | 0 / 0；0.1 / 0.1 | 0、0.1、0.2 |
| pre_dist 预匹配距离 | L04，原文未给 | 0.2 / 0.2；0.1 / 0.2 | 0.05、0.1、0.2、0.3 |
| kde_bw_s KDE 带宽（s） | L07，原文未给 | 5 / 10；20 / 10 | 1、5、10、20、40（40 让 cams16 all 冻结在网格上端的 20 s 也能往上动） |
| var_unit_s Var 的单位（s） | L05，原文未给单位 | 60（四处） | 1、60 |
| n_min 最少正转移数 | L06，我们加的 | 3 | 2、3、5 |
| rho KDE 过滤（每秒密度） | L08，原文未给单位 | 0.001 | 0、0.001、0.023（= 0.001 按每帧密度读，换成每秒 × 23） |
| eps KDE 权重的符号 | L10，原文印 −0.5，与正文矛盾 | +0.5 | +0.5、−0.5 |

全部按冻结值本身（`frozen`）各算一遍，作参照。eps 只进 Lin 自己的打分（加性行用 Lin 的区域和转移时间，不用 eps），所以 eps 的变体下加性行必须与冻结值逐项相同（核对 2）。区域模型（cnt.nodes，L02）、alpha / beta / gamma（原文给出）、λ 和 min_score 网格不改。

## 算什么

每个（场景，相机集，邻接 all / gt，变体）：照 `reports/m4_pred.py` 的 `job()`（GT 前端）重建历史、区域和外观分数，用变体的 Lin 配置推断区域对（`cnt.lin.infer`），评估：
- Lin(all) / Lin(gt) + 加性，full 和 plain，λ 取冻结值，min_score 取 GRID 的 20 个值；
- Lin(all) / Lin(gt) 自己的打分，plain，min_score 取 GRID。
记 IDF1、交接 F1、边数（区域对数）。

取值规则（与第 16 – 19 节相同，用 `reports/m4_pred_analysis.py` 的 `table` / `values` / `read`）：F = 冻结的 min_score；R1 = 嵌套留一只重选 min_score（λ 不动），s01 取 6 个 tune 场景上的标准选点。本文的值取 `reports/m4_pred_rows_m4-pred-v1.csv`（front = gt；`em_bonus` 的 F 和 R1）。

对比（前一行 − 后一行，6 个 tune 场景的差）：
- 2_lin_{all,gt}：本文 − Lin(all / gt) + 加性（full、plain）；
- s_lin_{all,gt}：本文 − Lin(all / gt) 自己的打分（plain）；
- Lin 行自身：变体 − 冻结值（同一行、同一规则）。

类别规则不变：均值为正且至多 1 个场景为负记“大于”，反过来“小于”，其余“分不出”；均值绝对值小于 0.010 时在“大于”“小于”后加注。

## 读法（事先定）

- **写句子的项（全部写）：** 2_lin_all、2_lin_gt × 4 格 × F、R1：冻结值下的类别，以及全部变体（不含 eps：eps 不进加性行，核对 2 保证它与冻结值相同）里类别与冻结值相同的个数和类别变了的变体（值名和改成的值）。句子以“tune 上（事后），GT tracklet 前端上，”开头。
- 其余（s_lin、Lin 行自身的变化、交接 F1、边数、s01）只进表。
- 没有事先预期，但有一点是按构造的：冻结值是 Lin 自己打分的网格上的联合最优，所以落在原网格内的变体，F 下 Lin 自己打分的 tune 均值不会高于冻结值（s_lin 不会低于冻结值）。核对 1b 用原网格逐项核对这些变体。
- **不写：** 验证、支持、成立、稳健、复现、证明；“Lin 调得不公平 / 公平”；“对 Lin 的结论不依赖参数”；任何改变或重新解释第 12 节判定的话；把 tune 上的类别当作 test 上的判定。

## 事先声明的限制

1. 一次只改一个值，没有组合；变体的值是冻结值附近和原文歧义处的几个点，不是 Lin 参数空间的全部。我们对原文的几处结构性读法不改（改它们要动冻结在 4a3f458 的 `cnt.lin`）：Eq.4 的 N_pair 和 Var(T_tran) 用该区域对全部预匹配对（含 T_tran ≤ 0），KDE 和 n_min 只用正的 T_tran（L05、L06）；每个有序相机对只取一个区域对（L05）；预匹配是每个历史场景内的贪心 1:1（L04）；冲突掩码要求 b 在 a 之后开始且 T_tran > 0（L09）。KDE 带宽的单位原文没给（L07），EASE-MCVT 的 5.0 若按帧计会远小于 1 s，本版本没有这个变体。
2. 冻结值是按 Lin 自己打分的 IDF1 在同样 6 个 tune 场景上选的；变体的读数和冻结值的读数都在这 6 个场景上，不是留出结果。
3. λ 和 min_score 在变体下不重选（F），R1 只重选 min_score；Lin 的变体若需要另一个 λ，本版本看不到。
4. 同样 6 个 tune 场景、同样的人；一个前端（GT tracklet）；s01 只列点值。

## 核对（不过就停，什么都不写）

0. 规格和脚本已提交、工作区里没有改动；`git diff --quiet 4a3f458 -- src scripts configs`；场景里没有 s14 / s17 / s19；`m4.yaml` 是 `m4-v5`。
1. 冻结值（`frozen`）的各行与 `reports/m4_pred_grid_m4-pred-v1.csv`（front = gt）的 lin 各行逐项相同：每个（场景，相机集，设定，行，min_score）的 IDF1、交接 F1、n_pairs、边数，差 < 1e-12。
1b. 整个配置都落在原调参网格里的变体（n_min、rho、eps 为冻结值），它们 Lin 自己打分的行在 tune 场景、两边都有的阈值上与 `reports/m4_tune_lin_grid.csv` / `m4_tune_lin_edge.csv` 逐项相同（差 < 1e-12）。
2. eps 的变体下，加性行与冻结值逐项相同。
3. 冻结值下的 2_lin、s_lin 对比（F、R1，逐场景）与 `reports/m4_pred_contrasts_m4-pred-v1.csv`（front = gt）相同。
4. 自检（合成数据上的变体展开、R1 的嵌套留一和类别规则）。

## 运行与输出

    CNT_PROCS=3 PYTHONPATH=src python -P reports/m4_linsens.py > reports/m4_linsens_run_m4-linsens-v1.log 2> reports/m4_linsens_run_m4-linsens-v1.err

14 个作业（7 个场景 × 2 个相机集），分片在 `runs/m4_linsens_parts_m4-linsens-v1/`（不入库），作业失败时把当天的运行目录改名后用同一条命令重跑。输出：`reports/m4_linsens_grid_m4-linsens-v1.csv`（全部变体的行）、`reports/m4_linsens_contrasts_m4-linsens-v1.csv`（每个变体、规则的 Lin 行的值、对比和类别；“self”行 = 变体 − 冻结值）、运行记录 `runs/<日期>_m4_linsens_m4-linsens-v1/`、日志。

顺序：本文件和脚本一起提交（之前做独立评审）→ 运行 → 原始输出单独提交 → 独立核查和重算 → 写报告第 20 节 → 核对轮次 → 提交，更新计划。

## 评审后的修订（2026-11-19，提交前）

提交前做了一轮独立评审（设计、代码两个视角，每条意见再单独派一个反驳者核实）：8 条意见，7 条核实后成立，都已改；1 条不成立（rho 的每帧读法按 MTMMC 的 23 fps 换算，与我们的时钟一致）。改动：分片从 csv 读回时冻结值的空“值”会变成缺失、分析会在全部作业跑完后出错——改成按文本读回并加自检；eps 不进加性行，不计入 2_lin 的“类别相同”个数；kde_bw_s 加 40 s；加核对 1b（原调参网格内的变体逐项对原网格）；“没有事先预期”改成写明按构造的一点；限制 1 写明不改的结构性读法和 KDE 带宽的单位。
