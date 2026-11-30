# Stage 1 注释书目（2026-11-10）

只收本轮确认存在的条目。分级：`【全文】` 读了相关章节；`【摘要】` 只读了摘要页；`【题名】` 只确认题名和出处。**方法细节只能从 `【全文】` 条目引用。** 没能确认的条目列在最后，不能进参考文献。检索记录见 `stage1_search_log.csv`。

## A. 最接近的竞品（学习拓扑）

| 条目 | 分级 | 要点 |
|---|---|---|
| Cho, Y.-J., Kim, S.-A., Park, J.-H., Lee, K., & Yoon, K.-J. (2019). Joint person re-identification and camera network topology inference in multiple cameras. *Computer Vision and Image Understanding*. doi:10.1016/j.cviu.2019.01.003；arXiv:1710.00983 | 【全文】（arXiv 版；CVIU 终稿未比对） | 无标签联合 re-ID 与拓扑推断。LOMO + 随机森林；Δt 直方图拟合**单高斯**；θ_sim = 0.7，conf = e^(−σ)(1−ℰ) > 0.4，初始窗 T = 600，95% 区间收窄；区域级和相机级拓扑都有；在线更新在 L1 变化 > 0.1 时重拟合。数据 SLP、NLPR MCT。完整参数表见 `stage1_gemini_factcheck_20261110.md` 第 2 节 |
| Lin, Y., Lockyer, S., & Zhang, N. (2024). City-scale multi-camera vehicle tracking system with improved self-supervised camera link model. arXiv:2405.11345（v3 为 Springer Nature 录用稿，刊名页面未列） | 【全文】（v3） | 车辆；MeanShift 出入口区域，区域对打分，高斯核 KDE 转移时间。**相机邻接关系给定**。CityFlow V2 IDF1 0.6107；CLM 净增益 +0.1257（空间 +0.088，时间 +0.037）。参数表见同上第 3 节 |
| Lin, Y., et al. (2025/2026). Edge assisted multi-camera vehicle tracking framework for real-time and scalable deployment (EASE-MCVT). arXiv:2511.13904 | 【全文】（前 10 万字符） | 同一组的后续系统论文；自监督 CLM 的三步与 2405.11345 相同，KDE 带宽 5.0。不是 M4 的重实现对象 |
| Hsu, H.-M., Cai, J., Wang, Y., Hwang, J.-N., & Kim, K.-J. (2021). Multi-target multi-camera tracking of vehicles using metadata-aided re-ID and trajectory-based camera link model. *IEEE Transactions on Image Processing*. doi:10.1109/TIP.2021.3078124；arXiv:2105.01213 | 【摘要】 | TCLM “automatically constructed”；CityFlow IDF1 76.77%。是否用 GT 学得，摘要没有说明 |
| Wang, G., Lai, J., Huang, P., & Xie, X. (2019). Spatial-temporal person re-identification. *AAAI 2019*. arXiv:1812.03282 | 【摘要】 | Histogram-Parzen 时空分布 + Logistic Smoothing 融合；Market-1501 rank-1 98.1%。时空分布是否来自有标签训练对，摘要没有说明 |

## B. MTMMC 及在其上报告结果的工作

| 条目 | 分级 | 要点 |
|---|---|---|
| Woo, S., Park, K., Shin, I., Kim, M., & Kweon, I. S. (2024). MTMMC: A large-scale real-world multi-modal camera tracking benchmark. *CVPR 2024*. arXiv:2403.20225 | 【全文】（前 10 万字符） | 划分 train 14 / val 5 / test 6（工厂 7 / 3 / 2）。MTMC 基线 QDTrack + BoT，1 FPS。Table 7：TrackTA 32.8 / 76.9，H. Cluster 41.6 / 80.9，RGBT-I 42.2 / 81.1，RGBT-F 43.5 / 81.7（IDF1 / MOTA）。正文说实验在 train 和 val 上做，Table 7 题注却写 “testing scenarios”；没有点名评测工具，也没写跨相机 IDF1 的聚合方式。项目页（2026-02-01 修订）没有评测代码、服务器或排行榜链接 |
| Wu, H., Han, S., Li, C., Chen, S., Xie, Z., & Wang, S. (2026). ReWorld-Track: A recursive event world model for language-guided multi-camera tracking. arXiv:2609.36677（预印本） | 【全文】（分两段读，按要点提问） | **在 MTMMC 上报告了多相机跟踪结果**：HOTA 45.36、IDF1 58.12（RGB，10 Hz，自定划分：按场景 ID 排序，最后一个场景测试、倒数第二个验证）。基线为作者自行改写的 TrackTA†、QDTrack + BoT + HC†、CRTracker† 等。方法用固定的安装邻接图，以**身份标签监督**学习下一相机分布和到达时间（三分量对数正态混合）；另有 “Camera-link” 基线（由训练身份统计转移频率和逐边行程时间）。附录 Q.6 报告“已见拓扑 / 未见相机 / 未见拓扑”下的稳健性（HA 85.1 / 80.6 / 74.6），没有变点检测或拓扑自适应；门控阈值由验证集网格选取，没有覆盖率保证 |
| Zhang, R., Xiao, J., Shang, Y., Zhang, Y., Li, M., & Feroskhan, M. (2026). OmniGlimpse: Asymmetric identity memory for online multi-view tracking. arXiv:2610.36785 | 【全文】（前 10 万字符） | 只在相关工作里引用 MTMMC；实验用 M3Track 和 MvMHAT。**没有 MTMMC 结果** |
| Kim, M., Park, K., Kim, J., & Kweon, I. S. (2026). ARGOS: Who, where, and when in agentic multi-camera person search. *ECCV 2026*. arXiv:2604.12762 | 【摘要】 | 人员搜索基准，不是 MTMC 跟踪 |
| Tran, D. N.-N., et al. (2026). Syn2RealTrack. arXiv:2608.24130 | 【摘要】 | AI City 2026 Track 1，3D HOTA；摘要未提 MTMMC |
| Multi-target, multi-camera tracking by hierarchical clustering: Recent progress on DukeMTMC project. arXiv:1712.09531（作者本轮没有核对） | 【题名】 | T09 认为它对应 Table 7 的 H. Cluster；MTMMC 原文是否这样对应未核对 |

Semantic Scholar 记录的 MTMMC 被引共 13 篇（2026-11-10）。除上面几篇外，还有 *Language Supervised Multi-Camera Multi-Object Tracking*（IEEE TIP 2026）、SpotOn（JCSSE 2026）、*Physical AI Smart Spaces*（arXiv:2610.02580）、GTR-Bench（ICLR，arXiv:2510.07791）等；这几篇是否在 MTMMC 上报告跟踪结果**没有核对**。

## C. 施工领域

| 条目 | 分级 | 要点 |
|---|---|---|
| Kim, D., Lee, J., & Lee, D. (2026). Dual-stage graph-based association framework for cross-view person re-identification in construction worker monitoring. *Buildings, 16*(4), 843. doi:10.3390/buildings16040843 | 【全文】 | TransReID + BPBReID 融合，两阶段图关联。文中的 “camera topology” 只指同相机与跨相机用不同阈值（Eq. 4：τ_same 较严，τ_cross 较松）；没有相机邻接、出入口区域或转移时间。图库用 EMA 更新，TTL 60 s。明确不做现场标定。HOTA 39.85%，IDF1 63.58%（两个工地） |
| Khan, N., …, Lee, D. (2026). Message-passing framework for multi-camera worker tracking in construction. *Automation in Construction, 181*, 106610 | 【题名】 | 部件式 ReID + 消息传递（来自检索摘要）。**方法部分没有读到**（ScienceDirect 和 SSRN 都拒绝访问）。SSRN 预印本题为 *Mp-Mcwt*（abstract 5122800），IDF1 64.4 / 77.0，与 T09 记录的终稿数字 68.30 / 85.10 不同 |

## D. 统计模块的相邻工作

| 条目 | 分级 | 要点 |
|---|---|---|
| Li, S., Park, S., Ji, X., Lee, I., & Bastani, O. (2022). Towards PAC multi-object detection and tracking. arXiv:2204.07482 | 【摘要】 | 基于共形预测，给检测框的预测集和**帧间转移边的预测集**提供 PAC 保证；COCO、MOT-17。单相机；没有跨相机关联或候选剪枝 |
| Collaborative multi-object tracking with conformal uncertainty propagation (MOT-CUP). arXiv:2303.14346 | 【摘要】（检索摘要） | 共形不确定性传播进 Kalman 滤波和关联；作者和正式出处本轮没有核对 |
| Nanivadekar, M., Khanijoan, J., Kothekar, S., & Khan, M. A. (2026). IDCR: Information-directed conformal retrieval. *UAI 2026*, PMLR 337 | 【题名】 | 共形检索；与跟踪无关 |
| CONFLARE（arXiv:2404.04287）、Conformal Ranked Retrieval（arXiv:2404.17769）、Intrator et al., Streamlining conformal information retrieval via score refinement（arXiv:2410.02914） | 【题名】 | 共形检索一线，属于方法先例；作者信息未核对 |

## E. 本轮没能确认，暂不能引用

| 条目 | 状态 |
|---|---|
| TRACTA = He et al., IEEE TIP 2020（T09 的对应关系） | MTMMC 原文表里写作 “TrackTA”，没有明确对应到哪篇文献；Semantic Scholar 查询被限流 |
| Gilbert & Bowden（ECCV 2006 / CVIU 2008）增量链接学习 | 未核对 |
| *Adaptive learning for target tracking and true linking discovering across multiple non-overlapping cameras* | 只在检索结果里见到题名和一句摘要（通过增量更新转移时间分布来增删链接）；作者、出处未核对 |
| Javed et al. 2008、Loy et al. 2010、Makris 2004、Tieu 2005、Chu & Hwang ICIP 2017 | 未核对；Gemini 给 Loy 2010 标的 “IEEE TPAMI” 存疑 |
| “DAWSON (2024)” | Gemini 提到，查不到 |
| ConstrID（ASEJ 2026）、Fan et al. CVPR 2025（M3Track） | 只见题名，未读 |
