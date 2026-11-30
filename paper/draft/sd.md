## Declarations

### CRediT authorship contribution statement

Bo Liu: Conceptualization, Methodology, Software, Formal analysis, Investigation, Data curation, Visualization, Writing – original draft, Writing – review & editing. Yujie Lu: Funding acquisition, Writing – review & editing.

### Declaration of competing interest

The authors declare no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.

### Funding

This work was supported by the National Key R&D Program of China (Grant No. 2024YFC3811100), the National Natural Science Foundation of China (Grant No. 52578373), and the Fundamental Research Funds for the Central Universities (Grant Nos. 2024-1-ZD-02 and 22120250350). This work was also sponsored by The Explorers Program of Shanghai (Basic Research Funding) under Grant 25TS1404700.

### Ethics statement

The external three-site construction dataset (`site-SH`, `site-JN`, and `site-XA`; 25 active cameras) records routine industrial operations under site-owner authorization. Automated three-model facial-organ ensemble redaction (`precise_face_ensemble_v4`, combining YOLOv8m-face, YOLO11m-pose, and YuNet with side-profile pose rescue, rear-pose veto, shoulder/torso veto, irreversible pixelation, Gaussian blur, cryptographic dithering, and OSD timestamp scrubbing) was applied across all 7,168 visual audit images/crops prior to human verification and archival packaging under Restricted Academic Access. Blinded human visual verification across 120 stratified crops confirmed `0/120` identifiable face leaks (`0.00%`, Wilson `95%` CI `[0.00%, 3.10%]`) and `0/120` misplaced non-face blurs. The recordings consist exclusively of retrospective, non-interventional observations from existing fixed safety-monitoring CCTV cameras deployed under routine site-operator notice for construction safety management; no experimental interventions, biometric databases, worker identifiers, payroll/HR linkages, or individual performance assessments were performed, and all raw video streams remain stored offline while archived audit derivatives were irreversibly face-redacted and date/project-scrubbed. Under institutional and journal guidelines governing retrospective non-interventional analysis of de-identified engineering operations footage, dedicated human-subjects institutional review board (IRB) approval and individual written informed consent were not required. Head-blurred illustrative crops from MTMMC scene `s01` (`Fig. 10`; eight bounding-box thumbnails) are reproduced strictly for non-commercial academic reporting within the publication allowance of Section 1(c) of the signed MTMMC Benchmark Use Agreement (executed 17 December 2024; [Woo2024MTMMC]) and remain excluded from open-license or commercial reuse.

### Declaration of generative AI and AI-assisted technologies in the writing process

During the preparation of this work the authors used large language model assistants (OpenAI, Anthropic, Google Gemini) for literature screening assistance, experimental scripting checks, language editing, and LaTeX formatting under continuous author supervision. All experimental designs, data curations, statistical computations, numerical tables, and manuscript claims were independently verified and edited by the authors, who take full responsibility for the content of the publication.

### Data and code availability

The MTMMC factory benchmark [Woo2024MTMMC] is available from its authors under a non-commercial academic license. Frozen pipeline code, configuration files (commit `4a3f458`), pre-specified rules (commit `b8ebe1d`, archived verbatim in `docs/analysis_spec_b8ebe1d.md` with SHA-256 provenance digests in `docs/FROZEN_PROVENANCE_SHA256.json`), and reproduction scripts are publicly archived at `https://github.com/LeoAKALiu/cnt-topology-mct` (release `v1.0.0`: `https://github.com/LeoAKALiu/cnt-topology-mct/releases/tag/v1.0.0`). For the three-site construction dataset (`site-study-v1`), derived trajectory embeddings, wall-clock alignment grids, cleaned tracklet geometry, Stage-2 empirical transition graphs, and Stage-3 blinded pairwise verification records are deposited alongside `precise_face_ensemble_v4` visual audit assets under Zenodo Restricted Academic Access (non-commercial + non-re-identification covenant; raw un-redacted facial images remain withheld locally) at `https://doi.org/10.5281/zenodo.24678082` (DOI: `10.5281/zenodo.24678082`).
