# Camera-Network Topology Priors for Cross-Camera Worker Tracklet Association

Code and reproducibility package accompanying the manuscript:

> **Full-Candidate Additive Priors or Tuned Window Gating? A Controlled Comparison of Camera-Network Topology Priors for Cross-Camera Worker Tracklet Association**  
> Bo Liu, Wei Wei, Yujie Lu  
> Target journal: *Automation in Construction*

## Overview

This repository contains the frozen core tracking/topology pipeline (`src/cnt/`, `configs/`, `scripts/`), Round-1 peer-review sensitivity controls and unblinding analysis (`reports/r1/`), de-identification ensemble pipeline (`scripts/site_dataset/deidentify_fullhead.py`), figure generation scripts (`paper/figures/`), and manuscript/appendix assembly scripts (`paper/`).

To preserve dataset licensing compliance (MTMMC non-commercial EULA) and worker privacy under institutional/site-owner governance, raw video streams, frame crops, ReID embeddings (`.npy`), model checkpoints (`.pt`/`.onnx`), and human-frame visual montages are excluded from this repository. Derived de-identified metadata, 200 ms clock grids, cleaned tracklet geometry, derived 512-D OSNet-AIN embeddings, blinded verification records, and `precise_face_ensemble_v4` face-redacted visual audit assets for the exploratory three-site construction study (`site-study-v1`) are archived separately under Zenodo Restricted Academic Access at [`https://doi.org/10.5281/zenodo.24678082`](https://doi.org/10.5281/zenodo.24678082) (DOI: `10.5281/zenodo.24678082`).

## Repository Structure

```
cnt-topology-mct/
├── src/cnt/                  # Core frozen library (GT cleaning, EM/KDE/Cho/Lin topology, Hungarian matching, evaluator)
├── configs/                  # Frozen dataset splits & method hyperparameters (m4.yaml, m3.yaml, splits.yaml, gt_clean.yaml)
├── docs/
│   ├── analysis_spec_b8ebe1d.md       # Verbatim pre-test analysis specification from commit b8ebe1d
│   └── FROZEN_PROVENANCE_SHA256.json  # Byte-level SHA-256 digests anchoring core code (4a3f458) & spec (b8ebe1d)
├── scripts/
│   ├── m1_*.py .. m4_*.py    # MTMMC benchmark pipeline, controls (sym, comp, pred, clock, linsens), and evaluation
│   └── site_dataset/         # Exploratory three-site calibration, topology inference, blinded audit deck & face redaction
├── reports/
│   ├── *.csv                 # MTMMC benchmark summary tables (Tier C/D/P/T)
│   ├── r1/                   # Round-1 controls (Delta-1..4, LOSO-10, multiplicity, WP4 unblinding & backfill)
│   ├── lit/                  # 5-database literature search ledger
│   └── construction_videos/dataset_v1/  # Aggregated empirical graphs & site study summaries (Tier L)
└── paper/
    ├── figures/              # Unified restrained palette (`palette.py`) & matplotlib generators (Fig. 1-16 scripts)
    ├── draft/                # Modular manuscript sections (`s1.md`..`s9.md`, `sd.md`, `appendices.md`)
    ├── lit/                  # Annotated bibliography builder (`build_bibliography.py`)
    ├── build_appendices.py   # Reproducible Appendix A-B & Supplementary S1-S8 generator
    └── build_manuscript.py   # Pure-ASCII Elsevier `elsarticle` LaTeX + DOCX assembler
```

## Quick Verification & Environment

Requires Python >= 3.10. Install dependencies:

```bash
pip install -r requirements.txt
```

Verify core evaluation primitives, unified figure palette, and manuscript numerical integrity:

```bash
PYTHONPATH=src python -P -m cnt.evaluate --selftest
python -P paper/figures/palette.py --selftest
python -P paper/figures/make_schematics.py
python -P paper/figures/make_figures.py
python -P paper/figures/make_effect_figures.py
python -P paper/figures/make_site_charts.py
python -P paper/build_appendices.py --check
```

## Frozen Provenance Note

Core library modules (`src/cnt/*.py`) and hyperparameters (`configs/*.yaml`) in this release are byte-identical to local development commit `4a3f458`, and `docs/analysis_spec_b8ebe1d.md` is byte-identical to pre-test commit `b8ebe1d`. In legacy data-ingestion scripts (`scripts/copy_scenes.py`, `scripts/cows_register.py`, `scripts/m1_build_gt.py`) and construction-site metadata labels, local storage paths and facility names were sanitized to neutral placeholders (`<MTMMC_RAW_ROOT>`, `site-SH`, `site-JN`, `site-XA`); exact SHA-256 checksums of all frozen core files are recorded in `docs/FROZEN_PROVENANCE_SHA256.json`.

## License

Authored source code and figure/manuscript build scripts in this repository are released under the MIT License (`LICENSE`). MTMMC-derived benchmark configurations, parameter tables, and evaluation summaries remain restricted strictly to non-commercial academic research under Section 2 of the signed MTMMC Benchmark Use Agreement (`Woo2024MTMMC`); site-study visual assets and derived trajectory archives are governed by Zenodo Restricted Academic Access (`https://doi.org/10.5281/zenodo.24678082`).
