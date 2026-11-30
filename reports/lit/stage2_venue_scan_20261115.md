# Stage 2 期刊与同类工作联网扫描（2026-11-15）

来源：2026-11-15 多代理工作流的 venue 阅读代理（联网检索，AI 辅助）。每条标注了读到的层级（全文 / 摘要 / 题名）；摘要级条目引用前须作者自己复核。检索词只含通用学术主题。本文件未经第二来源核对，核查代理把它整体标为“未核验（仓库内无法复核）”。


本轮只做联网检索，没有改动仓库。先读了 D:\cnt-exp\reports\lit\stage1_bibliography.md 和 stage1_synthesis.md 以避免重复。ScienceDirect 对 WebFetch 返回 403，改用桌面端内置浏览器后可读，读了约 20 页后被 429 限流。

1. AiC Guide for Authors 已读全文（https://www.sciencedirect.com/journal/automation-in-construction/publish/guide-for-authors）。文章类型为 Original papers、Review articles、Short communications 等；全文没有写字数或页数上限；摘要不超过 150 词；关键词 1 到 7 个；highlights 必交，3 到 5 条，通用条款写每条 85 字符，期刊专属条款写 125 字符（两处不一致）；研究数据按 Option C，要存入仓库并给链接，不能共享须写说明；生成式 AI 使用须在参考文献前单列声明；单盲评审，至少两位审稿人；要求连续行号和页码。指南里没有写“工程应用价值”这类审稿标准。

2. 施工领域同类论文共核到 11 篇（AiC 8 篇、AEI 2 篇、Buildings 1 篇），其中 10 篇只到摘要级。它们全部使用自采工地数据或施工专用数据集，没有一篇只用非施工公开数据集。Khan 2026 除两套自建数据外加了公开的 CAMPUS 基准。据此判断，只在 MTMMC 上做实验在 AiC 风险很高；这是从样本得出的推断，不是期刊明文规定。JCCE 和 CACAIE 在 2023-2026 没有检到直接相关的工人跨相机跟踪论文。

3. Khan 2026 读到了摘要、引言和各节摘录，方法节仍在付费墙后。其研究目标明确写要摆脱对几何或图建模、时间先验的依赖；关联用定位、外观和运动线索；数据为受控环境和真实工地两套加 CAMPUS。是否使用相机拓扑或转移时间仍未能从方法节核实。Kim 2026 已在书目里按全文核过，没有拓扑。

4. 撞车检查：2025-2026 的 arXiv 检索没有发现“无标签推断拓扑并作软加分”的 MTMC 新工作。但有三处需要正面区分：AEI 2026 年 7 月一篇城市监控 ReID 用显式时空约束硬过滤候选；ARGOS 用带转移时间的时空拓扑图；无监督 ReID 一线早有“伪标签自举时空模式”的先例（TFusion，CVPR 2018 等）。

## key_results
- [已核验] AiC 作者指南没有规定字数或页数上限；摘要不超过 150 词；关键词 1 到 7 个  〔https://www.sciencedirect.com/journal/automation-in-construction/publish/guide-for-authors【全文】，Abstract 节 “does not exceed 150 words”，Keywords 节 “1 to 7 keywords”；全文检索不到 word limit 或 page limit 条款〕
- [已核验] Highlights 必交，3 到 5 条；每条字符上限在指南里有两个数：通用条款 85 字符，期刊专属条款 125 字符  〔同上【全文】，Highlights 节 “3 to 5 bullet points, each a maximum of 85 characters, including spaces”；Journal specific information 节 “each highlight must have 125 characters maximum, including spaces”。Khan 2026 已发表的 highlights 明显超过 85 字符〕
- [已核验] 研究数据按 Option C：须把数据（含代码、模型）存入仓库并在投稿时给链接；不能共享须写说明，说明会随文发表  〔同上【全文】，Research data deposit, citation and linking 节〕
- [已核验] 生成式 AI 使用须在首次投稿时声明，放在参考文献前的独立小节；仅做语法、拼写检查不需要声明；AI 不能列为作者；不得用 AI 生成或修改原始观测图像  〔同上【全文】，Declaration of generative AI use 节与 Generative AI and figures 节〕
- [已核验] 评审为单盲，通常至少两位审稿人；稿件须连续行号加页码；Word 单栏，LaTeX 可双栏；参考文献为方括号数字编号；共同作者建议限制在 5 到 7 位主要贡献者；学位论文不算先前发表  〔同上【全文】，Peer review、Journal specific information、File format、Reference style、Submission checklist、Submission declaration 各节〕
- [已核验] 作者指南没有写“实际工程应用价值”一类的审稿标准；Aims and scope 只说收录信息技术用于设计、工程、施工技术和设施维护管理的原创论文  〔同上【全文】，Aims and scope 与 Peer review 节。审稿人实际偏好只能从已发表论文推断〕
- [已核验] Khan et al. 2026（AiC 181, 106610，刊期 January 2026）终稿数字为 IDF1 68.30（controlled）和 85.10（outdoor），MOTA 79.7 / 79.2；另在公开 CAMPUS 基准上报告结果；自建两套数据（受控环境和真实工地）加半自动标注工具  〔https://www.sciencedirect.com/science/article/pii/S0926580525006508【摘要 + 引言 + 各节摘录，方法节未读到】。书目 stage1_bibliography.md 第 33 行记的 T09 数字 68.30 / 85.10 与终稿一致；SSRN 预印本的 64.4 / 77.0 是旧版〕
- [未核验] Khan 2026 的研究目标写明要摆脱对几何或图建模、时间先验、预定义聚类的依赖，不做相机标定；关联用定位、外观特征和运动线索，SCT 与 MCT 之间传递外观描述子和时空关系。相机数量、是否重叠视场、是否用相机邻接或转移时间，摘要页都没有写  〔同上，Research objective 摘录 “move beyond conventional approaches that rely heavily on geometric/graph modeling, temporal priors, or predefined clusters”；贡献第 3 条。CAMPUS 是否重叠视场本轮未核对〕
- [已核验] Wang et al. 2025（AiC，March 2025）做非重叠相机下的跨镜头多目标跟踪，对象是运输卡车；水电工地 3 台相机现场实验，多相机跟踪准确率 98.98%，自制卡车 ReID 数据 Rank-1 90.1%；关联只靠改进的 TransReID 外观特征和 WDA-Tracker，摘要与引言没有提转移时间或拓扑  〔https://www.sciencedirect.com/science/article/pii/S092658052500024X【摘要 + 引言】〕
- [已核验] Cheng et al. 2022（AiC，开放获取）做非重叠视场下的工人跨相机 ReID 加 PPE 分类：真实工地 4 台相机、1 小时视频端到端处理、一周录像采样标注；指标含 IDF1；全文检索不到 topology、transition time、spatio-temporal  〔https://www.sciencedirect.com/science/article/pii/S0926580522001856【全文，按关键词抽句，未逐页读】〕
- [已核验] 本轮核到的 11 篇施工领域跟踪或 ReID 论文全部使用自采工地数据或施工专用数据集，没有一篇只用非施工公开数据集。除上面三篇外：Jeon 2024（AEI，多台工地 CCTV，BEV 定位，ADE 7.138 / FDE 12.493）；Ahn 2026（AiC，多相机挖掘机，真实场景 MOTA 84.41%）；Khan 2024（AiC，16 段标注视频，HOTA 85.83%，单相机）；Liu/Lu/Wei 2026（AiC，CMOT 数据集，HOTA = 50.4%，单相机）；Hong 2026（AiC，108 段自建遮挡片段，单相机）；Liu/Dong/Wang 2026（AiC，自建 Con-ReID）；Cai 2026（AEI，CV + RFID 身份关联）；Kim 2026（Buildings，两个工地，书目已按全文核过）  〔【摘要】S1474034624005494、S0926580525006296、S0926580524005077、S092658052600395X、S0926580526003985、S0926580526004942、S1474034626000728（均为 https://www.sciencedirect.com/science/article/pii/ 加编号）；Kim 2026 见 stage1_bibliography.md 第 32 行〕
- [已核验] AEI 2026 年 7 月有一篇非施工的城市监控 ReID 论文：用显式时空约束模块（STFF）过滤时空上不可行的候选，属于硬过滤；引言批评学习式拓扑依赖密集历史数据、在新增相机时有冷启动问题；数据为自有海南监控基准加公开数据集  〔https://www.sciencedirect.com/science/article/pii/S1474034626002272【摘要 + 引言】。约束如何得到（给定还是学习）方法节未读到〕
- [未核验] ARGOS（ECCV 2026，arXiv:2604.12762）给智能体提供“时空拓扑图”，编码相机连通性和经验验证的转移时间；14 个真实场景、2,691 个任务。摘要没有写底层数据集、相机数，也没有写拓扑图怎么得到  〔https://arxiv.org/abs/2604.12762【摘要】。它是否建在 MTMMC 上仍未知〕
- [已核验] 2025-2026 的 arXiv 检索没有发现“无身份标签推断相机拓扑，并作为软先验加分”的 MTMC 新工作；最接近的仍是书目已收的 EASE-MCVT（arXiv:2511.13904，车辆，自监督 CLM）  〔arXiv API 三次检索（camera network topology / camera link model / transition time / spatio-temporal constraint，按提交日期倒序）；2025 年后的相关命中只有 2511.13904、2604.12762，以及 2605.15779（多无人机车辆交接，拓扑来自几何重叠）。只查了摘要字段，覆盖有限〕
- [已核验] “伪标签自举时空模式”在无监督行人 ReID 里早有先例：TFusion（Lv et al.，CVPR 2018，arXiv:1803.07293）把源域外观分类器迁到无标签目标域，学习时空模式，贝叶斯融合并迭代互促；另有 JVTC（arXiv:2007.10854）、MGH（arXiv:2110.05886，相机拓扑感知超边）、Teng et al.（arXiv:2205.03124，时空相似度加同相机惩罚，DukeMTMC mAP 89.9%）  〔https://arxiv.org/abs/1803.07293、https://arxiv.org/abs/2007.10854、https://arxiv.org/abs/2110.05886、https://arxiv.org/abs/2205.03124【均为摘要】。具体怎么生成伪标签、时空模式是否多峰，摘要没有写〕
- [已核验] Cho & Yoon 还有一篇基于距离的拓扑推断（Pattern Recognition Letters 2019，arXiv:1712.00158）：标定相机后估计行人速度，推断相机间距离，再按个人速度换算成各自的转移时间  〔https://arxiv.org/abs/1712.00158【摘要】。书目里没有这一条〕
- [未核验] JCCE 与 CACAIE 在 2023-2026 没有检到工人多相机或跨相机跟踪论文；CACAIE 命中的一篇（Gu et al.，April 2026）是单目多人 3D 姿态与疲劳评估，与跨相机关联无关  〔两次通用网页检索无命中；ScienceDirect 检索命中 https://www.sciencedirect.com/science/article/pii/S1093968726030422【摘要】。ASCE Library 站内检索没有做〕

## open_items
- Khan 2026 的方法节和实验节仍未读到（付费墙）：相机数量、视场是否重叠、关联里是否有相机间时间窗或邻接约束。需要用户提供 PDF 或通过机构访问自己读
- CAMPUS 基准是否为重叠视场、几台相机，本轮未核对
- ARGOS 是否建在 MTMMC 上、它的时空拓扑图如何得到，需要读全文；如果它公开了 MTMMC 场景的拓扑图，可作为 oracle 拓扑的外部参照
- AEI 2026 年 7 月 STFF 论文（S1474034626002272）的时空约束是给定还是学习、是硬过滤还是带权融合，方法节未读到
- CVIU 2026 年 5 月《Object re-identification via spatial–temporal fusion networks and causal identity matching》（S1077314226001116）只见题名，页面被 429 限流
- TFusion、JVTC、MGH、Teng 2022 只读了摘要；写相关工作前须读全文，确认它们的时空模型形式和伪标签流程
- ASCE Library（JCCE）、Wiley（CACAIE）、IEEE Xplore、Google Scholar、CNKI 都没有做站内检索
- ConstrID（ASEJ 2026，S2090447926003308）、DTR（ICCEPM 2024）、Chern et al. 2024（AiC，S0926580524003406）、Li/Deng/Deng 2025 综述（AiC，S0926580525000457）只见题名
- AiC highlights 的字符上限以 85 还是 125 为准，指南自相矛盾；投稿系统实际校验值仍未知
- 一次网页检索摘要提到 IET Computer Vision 2024 有一篇“构建多相机逻辑拓扑并用 re-ID 结果反馈修正”的论文，题名与内容对不上，未核实，不能引用

## risks
- 只在 MTMMC 上做实验投 AiC 风险高：核到的 11 篇施工领域论文全部有自采工地数据或施工专用数据集，审稿人大概率要求至少一组真实工地验证。Khan 2026 的做法是自建工地数据加一个公开基准
- “伪标签自举拓扑”不能写成新思路：无监督 ReID 里 TFusion（CVPR 2018）等已用伪标签学时空模式并迭代。可主张的差别要落在 MTMC 跟踪、同时推断邻接关系、多峰转移时间、统一着装场景上，且须读完这些论文全文后再定措辞
- “软先验加分而非硬门控”的对照对象已出现在姊妹刊：AEI 2026 年 7 月的 STFF 用显式时空约束硬过滤，并批评学习式拓扑有冷启动问题。审稿人可能据此质疑学习式拓扑在相机增减时的稳健性，这正好落在尚未开始的 M5（C3 布局变化）上
- “施工领域首个使用拓扑或转移时间先验”的主张仍以读完 Khan 2026 方法节为前提；其研究目标声明倾向于没有用，但摘要提到 spatial-temporal relations 和 localization，不能排除
- Wang 2025（AiC）已经在施工场景做了非重叠相机跨镜头跟踪（卡车，3 台相机），“施工场景首个非重叠跨相机跟踪”这类宽泛说法不成立，须限定为工人，并限定为使用推断拓扑
- 数据可用性按 Option C 执行：MTMMC 是第三方数据，自有工地 CCTV 含工人画面，两者都可能无法公开；须提前准备不能共享的说明，并考虑公开代码和不含画面的轨迹级标注
- 本轮多数条目只到摘要级，2026 年下半年的论文晚于模型知识截止时间，只能依据抓取到的页面；引用前作者应自己复核

## notes_for_planning
- ScienceDirect 对 WebFetch 一律 403，但桌面端内置浏览器可以直接读摘要页、引言和开放获取全文；连续读约 20 页后触发 429 限流，后续检索要分批、间隔进行
- AiC 没有字数上限，但摘要 150 词很紧：方法、数据、主要数字、结论要压进 150 词；highlights 先按每条不超过 85 字符写，最稳妥
- 投稿包需要：单独的 highlights 文件、利益冲突声明（Word）、CRediT 作者贡献、数据可用性链接或说明、生成式 AI 使用声明小节、连续行号和页码；图要单独成文件，表格须可编辑
- 同类论文的实验惯例可作为目标线：2 到 4 台相机的真实工地、报告 IDF1 / MOTA / HOTA、给出下游应用（安全合规、生产率）的案例小节。把自有工地 CCTV 做成哪怕小规模的现场验证，比再加 MTMMC 场景更能回应审稿预期
- Khan 2026 同时报告了公开基准 CAMPUS 的结果以说明泛化；本文可以反过来定位：MTMMC（含工厂场景）做主实验和消融，自有工地数据做现场验证
- 相关工作需要新增并区分的条目：Wang 2025（AiC，非重叠，卡车）、Cheng 2022（AiC，非重叠 4 相机，纯 ReID）、AEI 2026 STFF（硬时空过滤）、ARGOS（时空拓扑图）、TFusion / JVTC / MGH / Teng 2022（无监督 ReID 的时空伪标签）、Cho & Yoon 2019（距离式拓扑）
- M5 的 C3（布局变化、相机增减）可以直接回应 AEI 2026 STFF 论文提出的冷启动批评，建议在实验设计里加入“新增相机后需要多少无标签数据才恢复”的指标
- AiC 提供投稿时免费挂 SSRN 预印本的选项，Khan 2026 就是这样做的；如需抢时间戳可以用
- 本轮没有运行任何实验、没有改动仓库文件、没有访问 NAS、没有打开任何图片；浏览器只访问了 sciencedirect.com 的公开页面，没有登录，也没有点击 cookie 横幅
- 未做的事与须知风险：付费墙后的方法节一概没读，所有“未见拓扑先验”的结论都只到摘要或引言级；MTMMC-only 风险判断来自 11 篇样本的归纳，不是期刊规定