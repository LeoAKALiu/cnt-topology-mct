# 需要原文的文献（2026-11-21 生成）

从 `paper/lit/annotated_bibliography.md` 和 `paper/draft/s*.md` 生成。“阅读范围”是代理实际读到的部分：title_only 只读了题目，abstract_only 只读了摘要；正文引用的地方说的是方法细节时，需要原文核实。

PDF 请放到 `paper/lit/pdf/`（该目录已加入 .gitignore，不会进仓库），文件名用表里的 Key，例如 `Khan2026MessagePassing.pdf`。

## 甲：建筑领域（最优先）

第 1.1、2.3 节的“建筑领域没人比较过门控与加法先验”这句话靠这些文献；目前只有 Ryu 2025 一篇是全文读过的。拿到原文后，2.3 节可以写得更具体，也可能需要改口。

| # | Key | 阅读范围 | 正文引用位置 | 文献 |
|---|---|---|---|---|
| 1 | Khan2026MessagePassing | title_only | s1,s2 | Khan, N.; Kim, D.; Kim, M.; Kim, D.; Lee, D. (2026). Message-passing framework for multi-camera worker tracking in construction. *Automation in Construction 181, 106610*. doi:10.1016/j.autcon.2025.106610. |
| 2 | Ryu2026SSRNWorkerCounting | abstract_only | s1,s2 | Ryu, Y.; Kim, J.; Lim, S. P.; Jeong, I.; Chi, S. (2026). Vision-Based Region-Level Worker Counting on Construction Sites via Multi-Camera Network Re-Identification. *SSRN preprint (Elsevier SSRN)*. doi:10.2139/ssrn.7669068. |
| 3 | KimChi2020MultiCameraEarthmoving | abstract_only | s2 | Kim, J.; Chi, S. (2020). Multi-camera vision-based productivity monitoring of earthmoving operations. *Automation in Construction 112 (2020)*. doi:10.1016/j.autcon.2020.103121. |
| 4 | ZhangWu2026IdentityAwareJCEM | abstract_only | s2 | Zhang, H.; Wu, Y. (2026). Worker Identity-Aware Tracking across Multiple Cameras Using Multimodal Data Fusion Techniques. *Journal of Construction Engineering and Management (ASCE)*. doi:10.1061/JCEMD4.COENG-18863. |
| 5 | Wang2025DisjointTransport | title_only | s2 | Wang, X.; Li, D.; Wang, J.; Tong, D.; Zhao, R.; Ma, Z.; Li, J.; Song, B. (2025). Continuous multi-target tracking across disjoint camera views for field transport productivity analysis. *Automation in Construction 171, 105984*. doi:10.1016/j.autcon.2025.105984. |
| 6 | Liu2026UnifiedConstructionReID | title_only | s2 | Liu, H.; Dong, P.; Guo, X.; Li, J.; Zhou, Y.; Wang, B. (2026). Unified framework for robust Person Re-Identification in complex construction environments. *Automation in Construction 192, 107253 (2026)*. doi:10.1016/j.autcon.2026.107253. |
| 7 | Ahn2026ExcavatorMultiCamera | title_only | s2 | Ahn, S.; Seo, S.; Shin, Y.; Koo, C. (2026). Automated reliability-based multi-camera strategy for excavator tracking under dynamic occlusion using deep learning with instance segmentation. *Automation in Construction 181, 106589 (2026; online 2025)*. doi:10.1016/j.autcon.2025.106589. |
| 8 | Jeon2024MPSORT | abstract_only | s2 | Jeon, Y.; Tran, D.Q.; Kulinan, A.S.; Kim, T.; Park, M.; Park, S. (2024). Vision-based motion prediction for construction workers safety in real-time multi-camera system. *Advanced Engineering Informatics 62, 102898*. doi:10.1016/j.aei.2024.102898. |
| 9 | Wong2022_CACAIE_ReID | abstract_only | s2 | Wong, P. K.-Y., Luo, H., Wang, M., & Cheng, J. C. P. (2022). Enriched and discriminative convolutional neural network features for pedestrian re-identification and trajectory modeling. *Computer-Aided Civil and Infrastructure Engineering 37(5):573-592 (2022; online 2021)*. |

## 乙：拓扑/时空约束、跟踪方法

2.2 节的分类表（Table 1）按方法里先验怎么用来归类；这些只读了题目或摘要，归类标着 unknown 或依据二手描述。

| # | Key | 阅读范围 | 正文引用位置 | 文献 |
|---|---|---|---|---|
| 1 | Kokura2015PartialRelax | abstract_only | s2 | Kokura, T., Kawanishi, Y., Mukunoki, M., Minoh, M. (2015). Tracking Pedestrians Across Multiple Cameras via Partial Relaxation of Spatio-Temporal Constraint and Utilization of Route Cue. *Computer Vision - ACCV 2014 Workshops, LNCS (published 2015); doi:10.1007/978-3-319-16634-6_43*. |
| 2 | Kawanishi2017CVPRW_TrajEnsemble | abstract_only | s2 | Kawanishi, Y.; Deguchi, D.; Ide, I.; Murase, H. (2017). Trajectory Ensemble: Multiple Persons Consensus Tracking Across Non-overlapping Multiple Cameras over Randomly Dropped Camera Networks. *CVPR Workshops 2017, doi 10.1109/CVPRW.2017.190*. |
| 3 | Makris2004Bridging | abstract_only | s2 | Makris, D., Ellis, T., Black, J. (2004). Bridging the gaps between cameras. *CVPR 2004, pp. 205-210*. doi:10.1109/CVPR.2004.1315165 (Crossref); mlanthology lists 10.1109/CVPR.2004.53. |
| 4 | Liu2023IoTJ_IMPMCT | abstract_only | s2 | Liu, W.; Guo, W. J.; Wang, Y.; Wu, R. (2023). Indoor Multipedestrian Multicamera Tracking Based on Fine Spatiotemporal Constraints. *IEEE Internet of Things Journal (2023), doi 10.1109/JIOT.2023.3235148*. |
| 5 | Sakaguchi2024Access | abstract_only | s2 | Sakaguchi, S.; Amagasaki, M.; Kiyama, M.; Okamoto, T. (2024). Multi-Camera People Tracking With Spatio-Temporal and Group Considerations. *IEEE Access 12 (2024), doi 10.1109/ACCESS.2024.3371860*. |
| 6 | Setdhavanich2026SpotOn | abstract_only | s2 | Setdhavanich, K.; Jeraja, Y.; Erjongmanee, S.; Suwanagood, E.; Klumpol, C. (2026). SpotOn: A Geometry-Aware Multi-Camera Person Tracking System for Real-Time Situational Awareness. *International Joint Conference on Computer Science and Software Engineering (JCSSE) 2026, doi 10.1109/JCSSE68839.2026.11597011*. |
| 7 | Chen2020JImagingFusion | abstract_only | s2 | Chen, A. T.-Y., Biglari-Abhari, M., Wang, K. I.-K. (2020). Fusing Appearance and Spatio-Temporal Models for Person Re-Identification and Tracking. *Journal of Imaging 6(5), 27*. doi:10.3390/jimaging6050027. |
| 8 | Lin2025ICMV_MCVT | abstract_only | s2 | Lin, Y.; Lockyer, S.; Evans, A.; Zarbock, M.; Zhang, N. (2025). Ablation study for multicamera vehicle tracking using CityFlow dataset. *International Conference on Machine Vision (SPIE), doi 10.1117/12.3055212*. |
| 9 | BarShalom2009PDAF | abstract_only | s2 | Yaakov Bar-Shalom; Fred E. Daum; Jim Huang (2009). The probabilistic data association filter. *IEEE Control Systems Magazine 29(6):82-100 (Dec 2009)*. doi:10.1109/MCS.2009.934469. |
| 10 | Blackman2004MHT | abstract_only | s2 | Samuel S. Blackman (2004). Multiple hypothesis tracking for multiple target tracking. *IEEE Aerospace and Electronic Systems Magazine 19(1):5-18*. doi:10.1109/MAES.2004.1263228. |
| 11 | Zhao2026AEI | title_only | 未引用 | Zhao, W., Liu, Y., Wen, L., Huang, B. (2026). Domain adaptive person re-identification with spatiotemporal fusion towards real-world sparse surveillance. *Advanced Engineering Informatics 73 (July 2026), article 104535*. doi:10.1016/j.aei.2026.104535. |
| 12 | Amosa2023MCMOTReview | abstract_only | 未引用 | Amosa, T. I.; Sebastian, P.; Izhar, L. I.; Ibrahim, O.; Ayinla, S. L.; Bahashwan, A. A.; Bala, A.; Samaila, Y. A. (2023). Multi-camera multi-object tracking: A review of current trends and future advances. *Neurocomputing 552 (2023) 126558, doi 10.1016/j.neucom.2023.126558 (CC BY)*. |

## 丙：统计方法（低优先）

第 4 节只引用这些方法的定义，摘要和公开资料已够用；有原文更稳妥，但不阻塞。

| # | Key | 阅读范围 | 正文引用位置 | 文献 |
|---|---|---|---|---|
| 1 | Holm1979 | abstract_only | s4 | Sture Holm (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics 6(2):65-70*. doi:10.2307/4615733 (as listed by OpenAlex; did not resolve at doi.org on 2026-11-20, HTTP 404; JSTOR stable 4615733). |
| 2 | Efron1987BCa | abstract_only | s4 | Bradley Efron (1987). Better Bootstrap Confidence Intervals. *Journal of the American Statistical Association 82(397), 171-185*. doi:10.1080/01621459.1987.10478410. |
| 3 | Kunsch1989BlockBootstrap | abstract_only | s4 | Hans R. Künsch (1989). The Jackknife and the Bootstrap for General Stationary Observations. *The Annals of Statistics 17(3), 1217-1241*. doi:10.1214/aos/1176347265. |
| 4 | BenjaminiHochberg1995 | abstract_only | s4 | Yoav Benjamini; Yosef Hochberg (1995). Controlling the false discovery rate: a practical and powerful approach to multiple testing. *Journal of the Royal Statistical Society Series B 57(1):289-300*. doi:10.1111/j.2517-6161.1995.tb02031.x. |
| 5 | Hofman2023PreregPredictive | abstract_only | s2 | Jake M. Hofman; Angelos Chatzimparmpas; Amit Sharma; Duncan J. Watts; Jessica Hullman (2023). Pre-registration for Predictive Modeling. *arXiv preprint*. doi:10.48550/arXiv.2311.18807. arXiv:2311.18807. |

## 丁：还没进文献库、需要先找到的

| # | 文献 | 为什么要 |
|---|---|---|
| 1 | ReWorld-Track（多相机跟踪，可能用了 MTMMC） | 若在同一数据上报告过结果，第 2.4 节要提；目前没读，不能下“同数据无人做过”的结论 |
| 2 | 2026 年 IEEE TIP 上一篇用语言监督做 MTMC 的论文（题目待查） | 同上，可能涉及 MTMMC |
| 3 | SPOT（Pattern Recognition 2027，只见到题目） | 第 2.2 节的“没找到同拓扑下比较”的边界说明 |
| 4 | 引用 st-ReID（Wang 2019）和 TFusion（Lv 2018）、但不在 arXiv 上的论文 | 同上；目前只读了 arXiv 上的引用者 |

## 说明

- 核实器标过“书目信息不符”的条目（如 Hsu 2021、Kim 2026 CIM、Lin 2024）已经按核实结果更正，不需要再下载。
- PDF 属第三方版权材料，只放本地，不提交进仓库。
