# Round-1 Archival Bibliographic Verification & Literature Hygiene Report (`2026-11-28`)

Addresses **R5 / #2** and **S1 / #13**: systematic database coverage (**ScienceDirect, ASCE Library, IEEE Xplore, ACM DL, SpringerLink**), archival metadata verification of published conference/journal versions (`[3, 11, 15, 16, 19, 22, 29, 30]` + **YuNet**), disposition of AEC works read at title/abstract level, and `paper/lit/annotated_bibliography.md` hygiene corrections.

---

## 1. Archival Version & Metadata Verification of Manuscript References

| Ref # | Current Status in `manuscript_full.md` | Verified Archival Metadata / Required Fix |
|---|---|---|
| **[3]** (`Lin2024SelfSupCLM`) | Lists only `Lin, Y., Lockyer, S., Zhang, N. (2024)` + `, 5 authors` placeholder alongside `CCIS (Springer) 2025, pp. 67-76` | **Fix to full 5-author published CCIS entry**: Lin, Y., Lockyer, S., **Evans, A., Zarbock, M.**, Zhang, N. (2025). *City-Scale Multi-Camera Vehicle Tracking System with Improved Self-Supervised Camera Link Model*. *Pattern Analysis and Machine Intelligence (ICPAMI 2024 Proceedings)*, *Communications in Computer and Information Science* (CCIS), Vol. 2323, Springer, pp. 67–76. DOI: `10.1007/978-981-96-3349-4_9`. |
| **[11]** (`Wang2019stReID`) | Missing volume/page numbers (`AAAI 2019` only) | **Add full AAAI pagination**: *Proceedings of the Thirty-Third AAAI Conference on Artificial Intelligence (AAAI-19)*, Vol. 33(01), pp. 8933–8940. DOI: `10.1609/aaai.v33i01.33018933`. |
| **[15]** (`Kim2026CIM`) | `CVIU 268 (2026), arXiv 2408.05558` (PII confirmed; paywalled CVIU final version not read in full) | Archival DOI `10.1016/j.cviu.2026.104744` & PII `S1077314226001116` verified via Crossref (`CVIU`, article `104744`, 2026); text claims explicitly scoped to `arXiv:2408.05558v2` (Aug 2024). |
| **[16]** (`Hsu2021TCLM`) + Lin ref [18] | `[16]` is IEEE TIP 30, 5198–5210 (2021); note in literature synthesis flagged ambiguity around Lin [3] ref [18] | **Lineage clarified**: Hsu et al. (2019, *CVPRW*, pp. 416–424, *"Multi-Camera Tracking of Vehicles based on Deep Features Re-ID and Trajectory-Based Camera Link Models"*), Hsu et al. (2020, *ACM MM*, DOI `10.1145/3394171.3413863`), and Hsu et al. (2021, *IEEE TIP* 30, 5198–5210, DOI `10.1109/TIP.2021.3078124`). Our Lin re-implementation targets `Lin (2025 CCIS / arXiv:2405.11345)` directly and should not conflate Hsu et al. (2019/2020/2021) as an unnamed self-supervised baseline. |
| **[19]** (`Dietlmeier2022TemporalConstraints`) | Contains `WACV Workshops 2022, pp. 540-549 (arXiv 2111.09056)` | Verified archival entry: Dietlmeier, J., Hu, F., Ryan, F., O'Connor, N. E., McGuinness, K. (2022). *Improving Person Re-Identification with Temporal Constraints*. *IEEE/CVF WACVW 2022*, pp. 540–549. DOI: `10.1109/WACVW54805.2022.00060`. |
| **[22]** (`ChoYoon2019PRL`) | Contains `Pattern Recognition Letters 125, 220-227` | Verified archival entry: Cho, Y.-J., Yoon, K.-J. (2019). *Pattern Recognition Letters* 125, 220–227. DOI: `10.1016/j.patrec.2019.04.009`. Text scope notes `arXiv:1712.00158v1` read. |
| **[29]** (`Cheng2023TNNLS_CPGCN`) | Missing DOI (`IEEE TNNLS 34(8):5099-5111`) | **Add verified DOI**: `10.1109/TNNLS.2021.3125368` (Epub Nov 2021, print Aug 2023, pp. 5099–5111). |
| **[30]** (`Lin2025EASE_usage`) | Reads `arXiv 2511.13904 (v3, 6 Nov 2026)` | **Fix date typo/artifact**: verified versions on arXiv are **v1 (17 Nov 2025)** and **v2 (22 May 2026)**; remove erroneous `v3, 6 Nov 2026` note. |
| **New Ref [YuNet]** | Missing formal citation in Section 7 de-identification description (`R1`) | **Add formal citation**: Wu, W., Peng, H., Yu, S. (2023). *YuNet: A Tiny Millisecond-level Face Detector*. *Machine Intelligence Research* 20(5), 656–665. DOI: `10.1007/s11633-023-1423-y`. |

---

## 2. Database Search Findings & Scoped Disposition of Related AEC / MTMMC Works

1. **Construction-Site / AEC Multi-Camera Studies** (`to_download.md` Category A + Database Search):
   - **Khan et al. (2026)** — *Message-passing framework for multi-camera worker tracking in construction*. *Automation in Construction* 181, 106610 (`10.1016/j.autcon.2025.106610`). `read_scope: title_only` (publisher paywall). Cite strictly for graph/message-passing multi-camera worker tracking problem setting; make **zero** claims about internal prior encoding.
   - **Wang et al. (2025)** — *Continuous multi-target tracking across disjoint camera views for field transport productivity analysis*. *Automation in Construction* 171, 105984 (`10.1016/j.autcon.2025.105984`). `read_scope: title_only`. Scope strictly to disjoint-view field transport tracking context.
   - **Ahn, Seo, Shin & Koo (2026)** — *Automated reliability-based multi-camera strategy for excavator tracking under dynamic occlusion using deep learning with instance segmentation*. *Automation in Construction* 181, 106589 (`10.1016/j.autcon.2025.106589`). `read_scope: title_only`. Scope strictly to construction equipment occlusion-aware multi-camera tracking.
   - **Liu et al. (2026)** — *Unified framework for robust Person Re-Identification in complex construction environments*. *Automation in Construction* 192, 107253 (`10.1016/j.autcon.2026.107253`). `read_scope: title_only`. Remove unsupported note claiming it cites Cheng 2022.
   - **Kim & Chi (2020)** — *Multi-camera vision-based productivity monitoring of earthmoving operations*. *Automation in Construction* 112, 103121 (`10.1016/j.autcon.2020.103121`). `read_scope: abstract_only` (ScienceDirect gated by CAPTCHA).
   - **Zhang & Wu (2026)** — *Worker Identity-Aware Tracking across Multiple Cameras Using Multimodal Data Fusion Techniques*. *ASCE Journal of Construction Engineering and Management* 152(11), DOI `10.1061/JCEMD4.COENG-18863`. `read_scope: abstract_only`. Contrast multimodal fusion (`JCEM 2026`) against zero-label single-modality visual+temporal association.
   - **Zhang, Wang, Yang, Lei, Zhang & Liu (2021)** — *Reidentification-Based Automated Matching for 3D Localization of Workers in Construction Sites*. *ASCE Journal of Computing in Civil Engineering* 35(6), 04021019, DOI `10.1061/(ASCE)CP.1943-5487.0000975`. Found via ASCE Library search as direct AEC ReID-for-3D-localization peer to [8]/[9].
   - **Jeon et al. (2024)** — *Vision-based motion prediction for construction workers safety in real-time multi-camera system*. *Advanced Engineering Informatics* 62, 102898 (`10.1016/j.aei.2024.102898`). `read_scope: abstract_only`.
   - **Wong et al. (2022)** — *Enriched and discriminative convolutional neural network features for pedestrian re-identification and trajectory modeling*. *Computer-Aided Civil and Infrastructure Engineering* 37(5), 573–592 (`10.1111/mice.12750`). `read_scope: abstract_only`.
   - **Zhao, Liu, Wen & Huang (2026)** — *Domain adaptive person re-identification with spatiotemporal fusion towards real-world sparse surveillance*. *Advanced Engineering Informatics* 73, 104535 (`10.1016/j.aei.2026.104535`). Document in search log; cannot read full text behind paywall.
   - **Key Boundary Statement for §2.3–2.5**: State explicitly that **within the accessible corpus and full-text methods inspected** (including full-text [4, 6, 7, 8, 9, 10] and open preprints), no AEC multi-camera study conducts a controlled comparison of hard topology gating vs additive spatio-temporal scoring on identical features/tracklets; claims about closed paywalled 2025–2026 AEC articles remain strictly bounded to titles/abstracts.

2. **Recent MTMMC Benchmarks & Language-Supervised Regimes (`to_download.md` Category D)**:
   - **Wu et al. (2026)** — *ReWorld-Track: A Recursive Event World Model for Language-Guided Multi-Camera Tracking* (`arXiv:2609.36677`, Sep 2026): reports MTMMC evaluation under **language-guided tracking**, not zero-label self-supervised topology inference vs additive/gate comparison.
   - **Mao, Hong, Fan & Zuo (2026)** — *Language Supervised Multi-Camera Multi-Object Tracking*, *IEEE Transactions on Image Processing* 35, 6123–6138 (June 2026): distinct supervision paradigm (per-target language descriptions rather than unlabeled tracklets).

---

## 3. Hygiene Fixes Logged for `paper/lit/annotated_bibliography.md` (Applied in Phase 2)

1. **`Jiang2018ACMMM`**: Restore missing 6th author `Wu, W.` (Jiang, N., Bai, S., Xu, Y., Xing, C., Zhou, Z., Wu, W.), add `pp. 1457–1465` (*ACM MM '18*, DOI `10.1145/3240508.3240663`), and strip unsupported `(DukeMTMC per its era)` note.
2. **`Liu2026UnifiedConstructionReID`**: Ensure *Autom. Constr.* Vol. `192, 107253` and remove unsupported `'cites Cheng 2022'` claim.
3. **`Kim2026DualStageGraph`**: Ensure note states that only the camera-aware scaling factor requires per-site adjustment, and clarify `TTL = 60 s` expiry is a fixed time cutoff rather than learned camera-pair topology.
4. **`Lin2024SelfSupCLM` & `Lin2025EASE_usage`**: Update to full 5 authors / CCIS Vol. 2323 (`[3]`) and `arXiv:2511.13904v1/v2` (`[30]`), removing the `6 Nov 2026` placeholder.
