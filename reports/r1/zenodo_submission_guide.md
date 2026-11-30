# Zenodo Restricted Academic Access Upload & DOI Reservation Guide (`site-study-v1`)

> Follow these exact metadata fields on `https://zenodo.org/uploads/new` so the reserved DOI plugs straight into `[WP4_SLOT: zenodo_doi]` via `reports/r1/wp5_backfill_wp4.py --apply --meta-json <meta.json>`.

## 1. Upload Type & Title
- **Resource type**: `Dataset`
- **Title**:
  `site-study-v1: De-Identified Three-Site Construction Camera Network Audit Dataset (Derived Tracklets, Empirical Transition Graphs, Blinded Pairwise Verdicts, and Face-Redacted Verification Assets)`

## 2. Creators / Authors
1. **Liu, Bo** — *School of Management Engineering, Shandong Jianzhu University; College of Civil Engineering, Tongji University* (`liubo@sdjzu.edu.cn`)
2. **Wei, Wei** — *College of Civil Engineering, Tongji University; School of Human Settlements and Civil Engineering, Xi'an Jiaotong University* (`weilucky@ust.hk`)
3. **Lu, Yujie** — *College of Civil Engineering, Tongji University; Shanghai Research Institute for Intelligent Autonomous Systems, Tongji University* (`lu6@tongji.edu.cn`)

## 3. Description (Copy & Paste)
```text
External exploratory three-site construction camera-network dataset (`site-study-v1`) accompanying the manuscript "Full-Candidate Additive Priors or Tuned Window Gating? A Controlled Comparison of Camera-Network Topology Priors for Cross-Camera Worker Tracklet Association" (submitted to Automation in Construction).

The dataset spans 25 active outdoor cameras across three active construction sites (`site-SH`: 8 cameras, 29.83 min; `site-JN`: 10 cameras, 60.00 min; `site-XA`: 7 cameras, 29.83 min) and includes:
1. Per-camera 200 ms wall-clock OCR alignment grids (`clock/grid_5fps_*.csv`).
2. Cleaned anonymized worker tracklet geometry and metadata (`tracklets/*.csv`, 3,296 cleaned tracklets across sites; raw RGB videos and raw facial crops remain withheld locally).
3. Stage-2 empirical cross-camera transition graphs (`camera_adjacency_empirical_*.json`, 438 reviewed candidate pairs, 19 undirected corridor edges).
4. Stage-3 100%-census blinded pairwise verification verdicts (`verified_stage3_disagreements.json`) and Round-1 supplementary verification outputs (`verified_r1_supplement.json`, deck_hash `99925e0a89e3`, 315 pair verdicts with 96.7% / kappa = 0.933 intra-rater repeatability and 120-crop de-identification audit with 0/120 identifiable leaks).
5. Face-redacted visualization crops and OSD-scrubbed context strips processed by `precise_face_ensemble_v4` (7,168 images in `site_dataset_v1_open_deid/`), verified for downstream OSNet-AIN ReID invariance (mean self-cosine 0.9968-0.9991).
```

## 4. Keywords
- `multi-camera worker tracking`
- `camera network topology`
- `construction site monitoring`
- `person re-identification`
- `privacy-preserving de-identification`
- `visual verification dataset`

## 5. Access Right & Restricted Access Conditions (CRITICAL)
- **Access right**: **`Restricted`** (Restricted Academic Access; do NOT set Open Access for visual crops)
- **Access Conditions (Copy & Paste verbatim)**:
  ```text
  Restricted Academic Access: Assets are made available solely to bona fide academic researchers for non-commercial scholarly verification and method benchmarking. Requesters must state their institutional affiliation, academic email address, and verification purpose, and must agree in writing: (1) to use the data solely for non-commercial research; (2) not to attempt person re-identification, linkage to external identities, or reverse reconstruction of face-redacted regions; and (3) not to redistribute, repost, or train commercial surveillance models on the visual assets. Derived numerical tables, transition graphs, and code are openly available in the companion GitHub repository.
  ```

## 6. Files Checklist to Package & Upload (`site-study-v1_restricted.zip`)
Package the following clean directories/files from `D:\cnt-exp\` (NEVER upload raw un-redacted frames, raw videos, or original 5-point unvetoed backups):
- `data/site_dataset_v1_open_deid/` (`7,168` `precise_face_ensemble_v4` face-redacted `seq`/`ctx` images + `deid_audit_summary.json`, strictly excluding `_5pt_backup`!)
- `data/site_dataset_v1/` (`suhexi_20231216/`, `jinan_20231031/`, `xian_20231218/` clock & tracklets, `verified_transitions_*.stage2_backup.json`, `verified_stage3_disagreements.json`, `verified_r1_supplement.json`, excluding raw crops or HTML decks)
- `reports/construction_videos/dataset_v1/` (sanitized empirical graphs & Stage-3 summaries)
- `reports/r1/r1_deid_audit.json`, `reports/r1/r1_deid_reid_shift.csv`, `reports/r1/r1_wp4_unblind_summary.json`, `reports/r1/r1_wp4_resolved_contrasts.csv`

## 7. Related Identifiers (Optional Cross-Link)
- Link companion GitHub repository (`isSupplementTo` / `isDocumentedBy`): `https://github.com/LeoAKALiu/cnt-topology-mct`

## 8. Reserve DOI Before Final Upload
1. Click **"Reserve DOI"** (`Reserve a DOI before publishing`) on the Zenodo draft form to obtain your reserved `10.5281/zenodo.XXXXXXX` identifier immediately.
2. You can wait until final file upload (just before manuscript submission/acceptance) to click **Publish**, OR save the draft now with the reserved DOI and paste that DOI back to fill `[WP4_SLOT: zenodo_doi]`.
