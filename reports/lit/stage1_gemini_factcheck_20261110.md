# Gemini Deep Research 结果核对（2026-11-10）

对象：用户粘贴的 Gemini Deep Research 输出（三个问题：先例核查、Cho/Lin 方法细节、MTMMC 协议）。做法：逐条回到原文核对。**结论：这份输出不能直接当来源用。** 论文大多存在，但方法细节和 MTMMC 部分有多处张冠李戴或没有依据；它的“未找到”结论与 T09 一致，但没有提供新的独立证据。

核实分级：`【全文】` 读了相关章节；`【摘要】` 只读摘要页；`【题名】` 只确认存在；`未核验` 本轮没能确认。

## 1. 引用是否存在

| Gemini 的引用 | 核对结果 | 分级 |
|---|---|---|
| Cho et al., CVIU 2019 / arXiv 1710.00983 | 存在。题名 *Joint Person Re-identification and Camera Network Topology Inference in Multiple Cameras*，作者 Cho、Kim、Park、Lee、Yoon | 【全文】（arXiv 版） |
| Lin et al., arXiv 2405.11345 | 存在。题名 *City-Scale Multi-Camera Vehicle Tracking System with Improved Self-Supervised Camera Link Model*，作者 Lin、Lockyer、Zhang；v3 是 Springer Nature 的录用稿 | 【全文】（v3） |
| arXiv 2511.13904 | 存在，但是**另一篇论文**：*Edge Assisted Multi-Camera Vehicle Tracking Framework for Real-Time and Scalable Deployment*（EASE-MCVT，Lin 等 9 人）。Gemini 把它和 2405.11345 混成了一篇 | 【全文】（v2） |
| OmniGlimpse, arXiv 2610.36785 | 存在（Zhang 等，2026-10-27）。**但没有在 MTMMC 上做实验**，见第 4 节 | 【全文】（前 10 万字符） |
| “M3Track (Fan et al., 2025)” | M3Track 是**数据集**，不是方法：Fan et al., *All-day multi-camera multi-target tracking*, CVPR 2025（按 OmniGlimpse 的参考文献） | 【题名】 |
| “DAWSON (2024)” | Gemini 没给任何可查的标识，未能确认 | 未核验，不采用 |
| Retrieval-Corrected Conformal Prediction, arXiv 2608.10553 | 存在（CIKM '26），做的是时间序列预测区间，与跟踪无关 | 【摘要】 |
| Information-Directed Conformal Retrieval | 存在，但出处是 UAI 2026（PMLR 337），不是 Gemini 写的 “OpenReview 2024” | 【题名】 |
| Khan et al. 2026, AiC 181:106610 | 存在，题名 *Message-passing framework for multi-camera worker tracking in construction*。ScienceDirect 返回 403，方法部分没读到 | 【题名】 |
| Kim, Lee & Lee 2026, Buildings 16(4):843 | 存在，题名 *Dual-Stage Graph-Based Association Framework for Cross-View Person Re-Identification in Construction Worker Monitoring*（doi 10.3390/buildings16040843）。MDPI 返回 403 | 【题名】 |
| Loy et al. 2010 “IEEE TPAMI”、Javed et al. 2008、Gilbert & Bowden 2006/2008 | 本轮没有核对出处和内容 | 未核验 |

## 2. Cho 2019：Gemini 的描述大部分是错的

Gemini 写的是“Histogram-Parzen 非参数估计 + Logistic Smoothing，联合概率 = 外观 × 时空，实验含 DukeMTMC-reID 和 Market-1501”。原文（arXiv 1710.00983，ar5iv 渲染）里**没有** Histogram-Parzen 和 Logistic Smoothing 这两个词；这两样是 st-ReID（AAAI 2019）的做法，T09 里也是这样记的。DukeMTMC4ReID 和 Market-1501 只出现在相关工作和 Table I，没有用于实验。

原文的实际做法（与 T09 的记录一致）：

| 项 | 原文取值 | 出处 |
|---|---|---|
| 外观特征 | LOMO（128×48，6 条水平带，HSV 直方图 + SILTP，26,960 维） | Sec. V-A |
| 匹配器 | 随机森林输出类别概率；相似度 S = exp(−min‖v−v‖₂) ∈ [0,1] | Sec. III-A，Eq. 2–5 |
| Δt 模型 | 可靠对应的时间差直方图归一化后**拟合单高斯** N(μ, σ²)，用 R² 衡量拟合误差 ℰ | Sec. III-B1 |
| 初始时间窗 | T = 600（另试过 300、450；原文没写单位） | Sec. V-C |
| 相似度阈值 | θ_sim = 0.7（在 3DPeS、PRID 上选定） | Sec. V-C |
| 链接置信度 | conf = e^(−σ)·(1−ℰ)，θ_conf = 0.4 | Eq. 6，Sec. V-C |
| 拓扑粒度 | 相机级 G_cam（Eq. 7）和区域级 G_zone（Eq. 8，出口→入口区域对）**两者都有** | Sec. III-B2 |
| 时间窗收窄 | 取 95% 区间（R = 95） | Eq. 9–10 |
| 在线更新 | 高于 θ_sim 的匹配加入 p(Δt)；Σ|p−p′| > 0.1 时才重拟合高斯 | Sec. III-C，Algorithm 2 |
| 实验数据 | SLP（自建 9 相机）、NLPR MCT DATA1/DATA2 | Sec. IV、VI |

Gemini 表里的其他取值（随机森林 T = 100、bin 宽 5 s/10 s、λ = 1.0、CVIU 页码）在 arXiv 版里找不到依据，不采用。它说“arXiv 版只有相机级拓扑，CVIU 终稿才加区域级”，与 arXiv 版原文不符。

**对论文的影响**：Gemini 说 Cho 2019 已经用非参数多峰分布建模 Δt，这是错的。Cho 用的是单高斯，这正是 T09 里 C1 的增量所在（多峰 Δt）。

仍未做：CVIU 终稿（doi 10.1016/j.cviu.2019.01.003）与 arXiv 版逐项比对；随机森林的树数等原文未给出的值。

## 3. Lin 2024：Gemini 的参数表属于另一篇论文，且多数取值不对

Gemini 的超参数表标的是 arXiv 2511.13904（EASE-MCVT），不是 M4 要重实现的 2405.11345。即便对着 2511.13904 核对，14 个取值里也只有 5 个对得上（检测置信度 0.35、NMS 0.40、F_th 0.2、KDE 带宽 5.0、贪心阈值 0.4）；分辨率（原文 1120×672）、重融合时间（3 s / 45 帧）、空间阈值（0.2 倍图宽）、关联周期（α = 2500 帧）、权重（δ = 1, ε = 1）等都与原文不同，“300 s 缓冲窗”“K = 5”“队列阈值 10”原文没有。

2405.11345（v3，录用稿）的实际内容：

| 步骤 | 做法 | 原文取值 | 出处 |
|---|---|---|---|
| 出入口区域 | tracklet 起止点先按行进方向预聚类，再用 MeanShift 聚类；点数超过 N_thres 的簇按进入/离开密度分类，密度高于 ρ 的簇取外接矩形为区域 | N_thres = 5；ρ_e = ρ_x = 0.8 | Sec. 3.4.1，4.3 |
| 区域配对 | 对**相邻相机**，用高置信 tracklet（超过距离和时长阈值）做不带时空约束的预匹配；打分 Score = −α·平均余弦距离 + β·配对数 − γ·转移时间方差，取最高分的区域对 | α = 0.7，β = 0.3，γ = 0.1 | Sec. 3.4.2，Eq. 4 |
| 转移时间 | T_tran = T_exit − T_entry，去掉负值，拟合高斯核 KDE；概率过低的直接剔除，其余进入代价 | KDE 过滤阈值 ρ = 0.001 | Sec. 3.4.3，4.3 |
| 关联 | Cost = δ·余弦距离 − ε·KDE(T_tran)，乘时空掩码后贪心匹配 | δ = 1，ε = −0.5（原文如此，符号与 Eq. 7 的写法是否一致需再看） | Sec. 3.5，Eq. 7–9，4.3 |
| 前端 | YOLOv9e（置信度 0.2，NMS-IoU 0.45）；DeepSORT（最小置信度 0.2，最小 IoU 0.5）；ResNet50/101-IBN-a、ResNeXt101-IBN-a，2048 维 | — | Sec. 4.3 |

**原文未给出**：KDE 带宽；MeanShift 带宽；高置信 tracklet 的距离和时长阈值；匹配距离阈值 SychThresh。这些在 M4 重实现时列为“本实现取值”，在 tune 上选。

两点对 M4 和论文定位很重要：
- **相机邻接关系是给定的**。原文写“each camera connects with one adjacent camera”，按 [c041,c042] … [c045,c046] 的顺序逐对处理。Lin 2024 学的是区域对和转移时间，**没有推断哪些相机相连**。
- **T09 对消融的读法要改**。Table 3 的基线 0.4125 到 0.5733 之间还隔着参数调优、YOLOv9e、余弦相似度、时间注意力（到 0.4850）。空间约束的净增益是 0.4850 → 0.5733（+0.088），时间约束是 0.5733 → 0.6107（+0.037），CLM 合计 +0.1257（原文数字）。T09 写的“空间链接约束贡献 +0.16”偏大。“KDE 比人工硬时间窗高 0.01”原文有（Sec. 4.5）。

## 4. MTMMC：协议仍有歧义，外部结果仍未见

| Gemini 的说法 | 原文（arXiv 2403.20225） | 判断 |
|---|---|---|
| Table 7 是 1 FPS | Table 7 题注：“temporally sub-sampled the videos in 1FPS” | 对 |
| Table 7 在 val 上评测 | Sec. 4 写“experiments are conducted on the train and validation sets”；但 Table 7 题注写的是对“all the testing scenarios”取平均 | **原文自相矛盾**，不能断言是 val |
| 用 “PyMOTMax / TrackEval” 做全局匹配，一次算全网 IDF1 | 原文没有点名任何评测工具，也没有说明跨相机 IDF1 怎么聚合；只说用 CLEAR MOT 和 IDF1，按场景取平均 | 没有依据 |
| test 标注由官方服务器封存；评测脚本已在 GitHub 开源 | 摘要只说数据、模型和 test server “will be made publicly available”；本轮没搜到仓库或在线服务器 | 没有依据 |
| OmniGlimpse 在 MTMMC val 上比基线高 9.1 IDF1 | OmniGlimpse 的实验只用 M3Track 和 MvMHAT；+9.1 IDF1 是在 M3Track 上。MTMMC 只在相关工作里提了一句 | **错** |
| M3Track、DAWSON 在 MTMMC 上报告了结果 | M3Track 是数据集；DAWSON 查不到 | 错 / 未核验 |

原文确认的其他事实：划分为 train 14（工厂 7、校园 7）、val 5（工厂 3、校园 2）、test 6（工厂 2、校园 4），与本项目的盘点一致；MTMC 基线前端是 QDTrack + BoT；Table 7 为 TrackTA 32.8 / 76.9、H. Cluster 41.6 / 80.9、RGBT-I 42.2 / 81.1、RGBT-F 43.5 / 81.7（IDF1 / MOTA）。

结论不变：检索范围内没有发现其他论文在 MTMMC 上报告 MTMC 结果；本项目的 test（val 的 3 个工厂场景）仍然不能和 Table 7 放在同一列。注意另有一个同名不同物的 DHU-MTMMC（移动相机数据集），检索时容易混。

仍未做：MTMMC 项目页（sites.google.com/view/mtmmc）现在是否有评测代码或服务器；Semantic Scholar 被引追踪。

## 5. 先例核查（Gemini 问题 1）

| 项 | Gemini 的结论 | 核对后 |
|---|---|---|
| a) 施工领域用推断拓扑 / 转移时间 | 未找到；说 Khan 2026、Kim 2026“依赖预定义的相机空间邻接 / 静态连通图”，并称读了全文 | “未找到”与 T09 一致。但“依赖预定义拓扑”的说法**不能用**：两篇的方法部分本轮都没读到，且 T09 读过 Kim 2026，记录的是唯一的相机先验为“是否同一相机”，与 Gemini 的描述不符。稳妥的表述是“没有使用推断的拓扑或转移时间先验”。Khan 2026 有一份 SSRN 预印本（Mp-Mcwt，abstract 5122800），也许能读到方法；其 IDF1（64.4 / 77.0）与 T09 记录的终稿数字（68.30 / 85.10）不同 |
| b) 共形预测用于关联 / re-ID 剪枝 | 未找到 | 本轮独立检索也没找到直接先例。最接近的是 MOT-CUP（arXiv 2303.14346，共形不确定性进入单相机 MOT 关联，没有剪枝的风险保证）和 *Towards PAC Multi-Object Detection and Tracking*（arXiv 2204.07482，**未读，写主张前必须读**）。共形检索一线有 CONFLARE（2404.04287）、Conformal Ranked Retrieval（2404.17769）、Intrator et al.（2410.02914）等，属于方法先例，都只到【题名】 |
| c) 拓扑漂移 / 变点检测 | 未找到；只有平滑在线更新 | Cho 的在线更新规则已核实（L1 变化 > 0.1 才重拟合）。“没有变点检测先例”只有 Gemini 的关键词列表作证，本轮没有独立检索 |
| d) 转移时间的删失 / 生存模型 | 未找到 | 同上，没有独立检索 |
| e) 无标签拓扑学习中的非参数 / 多峰 Δt | 有先例：Cho 2019（HP）、Lin 2024（KDE）、Loy 2010（GMM + Parzen） | **Cho 2019 不算**（单高斯）。Lin 2024 算（高斯核 KDE，车辆，相机邻接给定）。Loy 2010 和 Javed 2008 未核验；Javed 2008 的 Parzen 窗据既有知识是用有标签对应训练的，引用前要读原文 |

## 6. 可以直接用的，和还缺的

可以用于 M4 参数登记：第 2 节（Cho，arXiv 版）和第 3 节（Lin 2405.11345 v3）的表。

还缺（第 1 阶段剩余工作）：
1. Khan 2026 和 Kim 2026 的方法部分（需要 PDF；Khan 可先试 SSRN 预印本）。
2. *Towards PAC Multi-Object Detection and Tracking* 全文；共形检索几篇的摘要级核对。
3. c)、d) 两项的独立检索（变点 / 漂移、删失 / 生存）。
4. Cho 的 CVIU 终稿比对；MTMMC 项目页与被引追踪。
5. T09 第 89 行的待复核引用（TRACTA / H-Cluster 的文献对应、st-ReID 是否用标签、Hsu TCLM 等）。

## 来源

- Cho et al.: https://arxiv.org/abs/1710.00983 ，https://ar5iv.labs.arxiv.org/html/1710.00983
- Lin et al. 2024: https://arxiv.org/abs/2405.11345 （PDF v3 全文）
- EASE-MCVT: https://arxiv.org/abs/2511.13904 ，https://arxiv.org/html/2511.13904v2
- MTMMC: https://arxiv.org/abs/2403.20225 ，https://arxiv.org/html/2403.20225
- OmniGlimpse: https://arxiv.org/abs/2610.36785 ，https://arxiv.org/html/2610.36785
- RCCP: https://arxiv.org/abs/2608.10553
- IDCR: https://proceedings.mlr.press/v337/nanivadekar26a.html
- Khan et al. 2026: https://sciencedirect.com/science/article/pii/S0926580525006508 ；SSRN 预印本 https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5122800
- Kim, Lee & Lee 2026: https://doi.org/10.3390/buildings16040843
- MOT-CUP: https://arxiv.org/abs/2303.14346
