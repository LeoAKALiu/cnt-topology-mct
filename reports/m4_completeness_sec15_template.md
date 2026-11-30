
## 15. 拓扑完整度的操纵（`m4-comp-v1`，2026-11-16；事后、仅 tune、探索性）

对应 `PLAN_next_20261116.md` 3.2 第 2 项（用户 2026-11-16 决定做）。从 oracle 拓扑里删掉一部分边、或加进一部分虚假边，在每个水平上让加性先验和调参门控各自在自己的网格上重选取值（100 / 140 格），看“加性 − 门控”的 IDF1 差在 tune 上往哪边动、动多少。

**本节给出的是 oracle 拓扑上的剂量-反应，不是对“拓扑不完整时”这个限定的检验。** 只有 tune 证据，在 test 结果读过之后做；不验证、不替代、不修正、也不解释第 12 节的任何判定，没有留出数据可以验证它。本节的“均值更大”“向某一侧移动”都是 6 个彼此相关的 tune 留一折上的均值，一套相机网络，不是预注册意义上的判定；结果不套到学到的拓扑上。

### 15.1 执行记录

- 规格 `reports/m4_completeness_spec_20261116.md`、运行脚本 `reports/m4_completeness.py`、分析脚本 `reports/m4_completeness_analysis.py` 在运行之前一起提交（abd23e2）。规格经过一轮独立质疑（设计、代码各一人）后改定，改动包括：不对那个限定下“支持 / 不支持”的结论；主对比增加删 0.2；加“固定选点”的对照；逐行记录剂量的实际大小；虚假边只从历史里没有转移的节点对里抽；full 另加按类型删边的三个条件。改定后的规格没有再送第二轮。提交之前只运行过规格里说明的计时探针。
- 运行 `runs/20261116_m4_completeness_m4-comp-v1/`：2026-11-16 14:10 – 15:28，4 个进程，退出码 0，台账 finished，提交号 abd23e2，实验组 `M4-posttest`，`.err` 为空。12 个作业各 22320 行，共 267840 行。没有失败，没有重跑。
- 原始输出先单独提交（61c44b7），再写本节。
- 分析脚本的两个核对都通过：未操纵拓扑的 5760 行与现有的 oracle 行（`m4_ablate_grid_m4-v4.csv`、`m4_controls_grid_m4-v4.csv`）逐行相等；它的标准选点达到 `configs/m4.yaml` 里冻结的 oracle 选点的 IDF1 均值。
- **运行相对规格没有改动。分析和本节与规格文字的出入：**
  - “选点在网格边界上”的加注只看该条件自己的选点（两种用法、六折和标准选点），不看未操纵拓扑的选点；固定选点版没有做这项加注。cams16 plain 未操纵拓扑的门控在两折（留出 s13、s18）选在阈值 0，这两个选点进入该格全部对比的固定选点版和移动量。
  - 门控的选点有并列的情形：同一个 α 下，阈值从 0 到 0.5 左右的一段给出相同的均值，按规则取最小的阈值 0，于是记作网格边界。三个主对比的加注（cams11 full 删 0.6、cams11 plain 删 0.6、cams16 plain 删 0.2）都只来自一折门控的这种并列，留出场景的值在并列的阈值之间相同。只有 cams11 full 加虚假边 1.0 是真的边界（两折选中 α = 1.0）。
  - 规格说“少见的先删”、按类型删边、同时删加和其余水平“只列数”。15.4 对它们写了读法，都标明是描述。
  - 虚假边的候选是“该设定下历史里没有转移的有向节点对”。plain 设定不把时间重叠的交接算作转移，所以 plain 的虚假边可以落在历史上只有重叠交接的节点对上。
- 本节的表、类别变化的列表和带占位符的数由 `reports/m4_completeness_sec15.py` 从 `reports/m4_completeness_cells_m4-comp-v1.csv` 的全精度值填入模板 `reports/m4_completeness_sec15_template.md` 生成。读法里的格数、折数、类别名、“约”字后面的概数，以及取自 tune 历史曲线表的 0.60 / 0.58、0.33 / 0.29 是手写的。逐场景的值和逐折的选点在 `reports/m4_completeness_scenes_m4-comp-v1.csv`。

记号：
- Δ = 加性 − 门控（各自的取值在该条件上重选，嵌套留一）；移动量 = Δ(该条件) − Δ(未操纵)，逐场景相减后取均值；括号里是 6 个留出场景上的 正 / 零 / 负 个数。
- “固定选点”= 取值用未操纵拓扑上选出的那一组。重选增益 = 重选版 − 固定版。
- 真匹配通过率 = 评估场景里同一身份相邻两段跨相机轨迹（含时间重叠的）中，有对应的边且时间差落在该边时间窗内的比例。它不含同相机再进入；plain 没有带符号边，时间重叠的交接对通不过。
- 删掉的转移份额 = 被删的边上的转移次数占 oracle 拓扑全部边上转移次数的比例。
- 四格并列的数按 cams11 full / cams16 full / cams11 plain / cams16 plain 的顺序。

### 15.2 未操纵的 oracle 拓扑

{T_BASE}

未操纵时 Δ 的类别：cams11 full 是“门控的 tune 均值大于加性先验（差别小于 0.010）”（{cams11_full@base.delta_nested}，{cams11_full@base.delta_wzl:w}），其余三格是“加性先验的 tune 均值大于门控”（{cams16_full@base.delta_nested} / {cams11_plain@base.delta_nested} / {cams16_plain@base.delta_nested}，都是 6 / 0 / 0）。这与 11.2 的嵌套值相同。所以类别能不能随操纵改变，只在 cams11 full 一格看得到；另外三格只能显示差距是否变大。

### 15.3 三个主对比（按规格的判读标准）

{T_PRIMARY}

读法（tune 上，事后；oracle 拓扑，均匀随机删边或加虚假边）。按规格，“相容”只在某格某水平上移动量判为“向加性先验一侧移动”且 Δ 判为“加性先验更大”时才写。先写两个 full 格，plain 为次要：

- **cams11 full**
  - 删 0.2：移动量分不出（{cams11_full@del0.2.did_nested}，4 折为正）。该水平上 Δ 是 {cams11_full@del0.2.delta_nested}（{cams11_full@del0.2.delta_wzl:w}），类别由“门控更大（差别小于 0.010）”变成“加性先验更大（差别小于 0.010）”。不写“相容”。
  - 删 0.6：向加性先验一侧移动约 0.050（6 折都为正），Δ 是 {cams11_full@del0.6.delta_nested}（{cams11_full@del0.6.delta_wzl:w}），“加性先验更大”。该格在 p = 0.6 上与那个限定相容。
- **cams16 full**
  - 删 0.2：向加性先验一侧移动约 0.038（6 折都为正），Δ 是 {cams16_full@del0.2.delta_nested}，“加性先验更大”（未操纵时就是）。相容。
  - 删 0.6：移动约 0.073，Δ 是 {cams16_full@del0.6.delta_nested}。相容。
- **cams11 plain（次要）**：删 0.2 移动约 0.014、删 0.6 约 0.041（都是 6 折为正），两个水平上 Δ 都是“加性先验更大”（未操纵时就是）。相容。
- **cams16 plain（次要）**：删 0.2 的均值移动不到 0.010（{cams16_plain@del0.2.did_nested}，6 折都为正，各折 {cams16_plain@del0.2.did_min} 至 {cams16_plain@del0.2.did_max}），不写“相容”；删 0.6 移动约 0.014，相容。两个水平上 Δ 都是“加性先验更大”，未操纵时就是。
- **加虚假边（每条真边配 1 条）：四格的均值移动都不到 0.010**（{cams11_full@add1.0.did_nested} / {cams16_full@add1.0.did_nested} / {cams11_plain@add1.0.did_nested} / {cams16_plain@add1.0.did_nested}）。cams11 full、cams16 full、cams16 plain 三格里种子之间符号不一致。这只是这一种虚假边下的结果（见 15.4 的剂量表）；不写“虚假边没有影响”。
- **固定选点版的移动量判读与重选版相同**（12 个主对比都是）。大小不都相同：cams11 plain 删 0.6 固定选点时是 {cams11_plain@del0.6.did_fixed}，重选时 {cams11_plain@del0.6.did_nested}，差的部分是加性先验的重选增益；其余 11 个对比相差不超过 0.006。

与事先写下的预期对照：
- “p = 0.6 时四格都向加性先验一侧移动”：出现了；按规格的定义，没有出现与预期相反的结果。规格事先说明过，这个方向在 p 很大时由构造决定（边删光后门控不再关联，加性先验退回 A01），所以它本身信息量不大。
- “p = 0.2 方向相同，大小没有把握”：四格的均值都为正；cams16 full 和 cams11 plain 达到判读门槛，cams11 full 分不出，cams16 plain 不到 0.010。
- 加虚假边没有方向预期。
- 预期的理由（门控丢掉被删边上的真匹配，加性先验只丢掉加分）只作描述，不是本实验检验的机制：均匀删边时，门控相对未操纵的下降在四格各水平上都大于加性先验（15.4 的第二张表）；“少见的先删”在 cams11 full 不是这样。

### 15.4 各格的全部条件

每格两张表。第一张是重选版；第二张是两种用法各自相对未操纵拓扑的变化、重选增益和固定选点版。括号里是 正 / 零 / 负。

**cams11 full**

{T_cams11_full}

{T2_cams11_full}

**cams16 full**

{T_cams16_full}

{T2_cams16_full}

**cams11 plain（次要）**

{T_cams11_plain}

{T2_cams11_plain}

**cams16 plain（次要）**

{T_cams16_plain}

{T2_cams16_plain}

Δ 的类别在哪些条件上变了（按规格单独列出，两个方向都列）：

{T_CHANGES}

加虚假边的剂量：

{T_DOSE}

读法（描述性，不下判读）：
- **类别的变化只出现在 cams11 full，而且两个方向都有。** 均匀删边的四个水平、“删 0.4 + 加 0.5”和删全部再进入边把类别变成“加性先验更大”；加虚假边 0.5 / 1.0、删全部带符号边、删全部其余跨相机边、“少见的先删”0.6 / 0.8 把类别变成“分不出”；“少见的先删”0.2 / 0.4 和加虚假边 0.25 仍是“门控更大”。
- **“少见的先删”与均匀删边。** 同样的删边比例下，“少见的先删”删掉的转移少得多（cams11 full 删 0.6：份额 {cams11_full@rare0.6.share_trans_del:u} 对 {cams11_full@del0.6.share_trans_del:u}），移动量也小。按删掉的转移份额对齐来看：
  - cams11 full “少见的先删”0.6 与均匀删 0.2 的份额相近，结果也相近（Δ {cams11_full@rare0.6.delta_nested} 对 {cams11_full@del0.2.delta_nested}，移动量 {cams11_full@rare0.6.did_nested} 对 {cams11_full@del0.2.did_nested}）。
  - “少见的先删”0.8 与均匀删 0.4 的份额相近。另外三格的移动量相近（{cams16_full@rare0.8.did_nested} 对 {cams16_full@del0.4.did_nested}，{cams11_plain@rare0.8.did_nested} 对 {cams11_plain@del0.4.did_nested}，{cams16_plain@rare0.8.did_nested} 对 {cams16_plain@del0.4.did_nested}）；cams11 full 不同：{cams11_full@rare0.8.did_nested} 对 {cams11_full@del0.4.did_nested}（固定选点 {cams11_full@rare0.8.did_fixed} 对 {cams11_full@del0.4.did_fixed}）。
  - cams11 full 在重选版里，“少见的先删”的四个水平都没有把类别变成“加性先验更大”；固定选点版在删 0.8 上是“加性先验更大（差别小于 0.010）”。
  - 另外三格“少见的先删”在 p = 0.4–0.8 的移动量与均匀删同号、更小；p = 0.2 时三格都在 ±0.005 以内，看不出方向。
- **按类型整类删边（full，只列数）。** cams11 full：删全部再进入边 {cams11_full@del_self.did_nested}，删全部带符号边 {cams11_full@del_signed.did_nested}，删全部其余跨相机边 {cams11_full@del_cross.did_nested}。cams16 full：{cams16_full@del_self.did_nested} / {cams16_full@del_signed.did_nested} / {cams16_full@del_cross.did_nested}。这是整类删除，各类的剂量不同，不是对均匀删边移动量的分解。cams11 full 删掉全部其余（不带符号的）跨相机边之后还留着再进入边和 9 条带符号边，真匹配通过率是 {cams11_full@del_cross.gt_retention:u}，两种用法的均值都落在 A01 附近（{cams11_full@del_cross.add_minus_a01_nested} / {cams11_full@del_cross.gate_minus_a01_nested}）。两个 full 格的移动量不互相比较，也不归因于相机集。
- **相对外观基线。** 重选取值时，加性 − A01 的嵌套均值在均匀删边的各水平上都为正（删 0.8：{cams11_full@del0.8.add_minus_a01_nested} / {cams16_full@del0.8.add_minus_a01_nested} / {cams11_plain@del0.8.add_minus_a01_nested} / {cams16_plain@del0.8.add_minus_a01_nested}；各折的正负见表，cams16 plain 删 0.6 是 {cams16_plain@del0.6.add_minus_a01_wzl:w}）。取值固定在未操纵拓扑的选点时它会变负：cams11 plain 删 0.6 / 0.8 是 {cams11_plain@del0.6.add_fixed_minus_a01} / {cams11_plain@del0.8.add_fixed_minus_a01}，cams11 full 删 0.8 是 {cams11_full@del0.8.add_fixed_minus_a01}，cams16 plain 删 0.8 是 {cams16_plain@del0.8.add_fixed_minus_a01}（= 表一的“加性 − A01”减去表二的加性重选增益）。门控 − A01 随均匀删边变负：cams16 full 和 cams11 plain 从删 0.2 起（{cams16_full@del0.2.gate_minus_a01_nested} / {cams11_plain@del0.2.gate_minus_a01_nested}），cams11 full 在删 0.6（{cams11_full@del0.6.gate_minus_a01_nested}），cams16 plain 未操纵时就为负（{cams16_plain@base.gate_minus_a01_nested}）。A01 只在 5 个阈值里选。
- **交接 F1（并列）。** 未操纵时门控的交接 F1 更大（加性 − 门控：{cams11_full@base.handoff_delta_nested} / {cams16_full@base.handoff_delta_nested} / {cams11_plain@base.handoff_delta_nested} / {cams16_plain@base.handoff_delta_nested}）。均匀删到 0.4 时，门控仍更大的有三格（cams11 full {cams11_full@del0.4.handoff_delta_nested}，cams11 plain {cams11_plain@del0.4.handoff_delta_nested}，cams16 plain {cams16_plain@del0.4.handoff_delta_nested}），cams16 full 从 0.4 起反过来（{cams16_full@del0.4.handoff_delta_nested}）。删 0.8 时四格都为正，这个方向同样由构造决定。变化不单调：cams11 full 删 0.6 时与未操纵相同（{cams11_full@del0.6.handoff_delta_nested}）。“少见的先删”的四个水平上，四格都是门控的交接 F1 更大。
- **剂量。** 均匀删边时真匹配通过率大致按 1 − p 下降（cams11 full：未操纵 {cams11_full@base.gt_retention:u}，删 0.2 / 0.4 / 0.6 / 0.8 为 {cams11_full@del0.2.gt_retention:u} / {cams11_full@del0.4.gt_retention:u} / {cams11_full@del0.6.gt_retention:u} / {cams11_full@del0.8.gt_retention:u}）。按 tune 历史曲线的口径（相近但不完全相同），本文拓扑全历史时的通过率是 0.60 / 0.58（cams11 / cams16 full），cams16 的落在均匀删 0.2 附近，cams11 的在删 0.2 与删 0.4 之间；最短历史时是 0.33 / 0.29，落在删 0.6 附近。这只是通过率的量级对照，不表示学到的拓扑与删边后的 oracle 拓扑等价：学到的拓扑缺的边不是均匀抽的，还有虚假边和错的时间模型。每条真边配 1 条虚假边时，通过拓扑的候选对只多约两成，真匹配通过率基本不变。
- **同时删 0.4、加 0.5** 的移动量与只删 0.4 相近（cams11 full {cams11_full@both.did_nested} 对 {cams11_full@del0.4.did_nested}，cams16 full {cams16_full@both.did_nested} 对 {cams16_full@del0.4.did_nested}）。

### 15.5 对论文定位的含义

- tune 上（事后），oracle 拓扑，均匀随机删边：移动量的嵌套均值在四格、四个水平上都为正。按规格的判读，删 0.2 时 cams16 full 和 cams11 plain 向加性先验一侧移动，cams11 full 分不出，cams16 plain 不到 0.010；删 0.6 时四格都移动，但这个方向由构造决定。这是剂量-反应，不是对“拓扑不完整时”这个限定的检验，也不能当作对 12.3 任何判定的解释。
- 这个图景取决于缺的是哪些边。cams11 full 上整类删掉再进入边时移动最大；按“少见的先删”时，重选版的类别在四个水平上都没有变成“加性先验更大”。整类删边不是对均匀删边移动量的分解。
- 加虚假边（每条真边最多配 1 条，通过拓扑的候选对只多约两成）时，四格移动量的均值都不到 0.010；cams11 full 的 Δ 类别在 0.5 和 1.0 由“门控更大”变成“分不出”。
- “拓扑完整时该用门控”仍然不能写：未操纵时只有 cams11 full 一格是门控的均值更大（差别小于 0.010），另外三格相反。
- 论文如果要描述“均匀随机删边时门控的均值降得比加性先验多”，须带上“事后、仅 tune、oracle 拓扑、均匀随机删边”，说明这是描述而不是被检验的机制，并写出 cams11 full 上“少见的先删”时不是这样。写不写、怎么写由用户决定；按计划第 3 节的规则，只能进标“事后、仅 tune”的表。

### 15.6 局限

- 只有 tune，6 个留一折彼此相关，没有区间；在 test 结果读过之后做；不能在 test 上验证。
- 未操纵时 4 格里 3 格已经是“加性先验更大”，这三格只能显示差距变大；类别的变化只在 cams11 full 一格看得到。
- p 很大时方向由构造决定；有信息量的是 p = 0.2–0.4 时的大小，不是 p = 0.6 的方向。
- 被操纵的是 oracle 拓扑：留下的边的时间模型是真值学出的，虚假边的边对象是借来的。学到的拓扑里真实的错误（错的时间窗、带符号边的误判、多出来的再进入边）不在其中；没有生成虚假的再进入边。
- 均匀随机删边不是学不到边的真实方式；“少见的先删”只是另一种近似，每折只有一个拓扑、没有种子，而且两种删法在 cams11 full 给出不同的图景。full 设定下均匀删边混着三类边；按类型删边是整类全删，剂量不同。
- 每个水平上两种用法都重选了取值，带选参乐观量（11.4：0.009–0.021，cams11 full 的若干效应与它同量级）；门控的家族（140 格）比加性的（100 格）大，A01 只有 5 个阈值。未操纵、“少见的先删”和按类型删的条件在单个拓扑上选参，其余条件在 5 个种子的均值上选参，选参的噪声不同。
- 交接 F1 取在 IDF1 的选点上。真匹配通过率只数跨相机交接对，不含再进入；删再进入边时它不变。
- 一套相机网络；cams11 是 cams16 的子集，4 个格子不独立。节点划分、预测前端、ReID 特征都没有变。
- 改定后的规格没有再做第二轮独立质疑；本节修订后没有再做第二轮核查。
