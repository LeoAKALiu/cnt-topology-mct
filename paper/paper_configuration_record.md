# Paper Configuration Record (2026-11-20, confirmed by the author: "Confirm, start")

| Parameter | Value |
|-----------|-------|
| **Topic** | How a camera-network topology prior should be used for cross-camera worker tracklet association: a pre-specified controlled comparison of an additive prior and tuned hard gating, crossed with topology source, camera set and protocol, on the 16-camera MTMMC factory network |
| **Research Question** | On one multi-camera factory network, with values tuned on labelled scenes of the same network and a GT-tracklet front end, does adding a learned camera-topology prior to appearance scores (additive) or using it as a hard gate give better cross-camera identity association (IDF1, hand-off F1), and in which cells does the answer reverse? |
| **Paper Type** | IMRaD (empirical) |
| **Discipline** | Construction automation / computer vision: multi-camera multi-target tracking of workers |
| **Target Journal** | Automation in Construction (Elsevier), full-length article; site-evidence tier 甲 (`PLAN_next_20261116.md` 2.3, 5.1 item 1) |
| **Venue Profile** | absent (no venue limits declared yet; the AiC Guide for Authors is checked at formatting) |
| **Citation Format** | IEEE-style numbered references (engineering default; to be matched to the AiC Guide for Authors at formatting) |
| **Output Format** | LaTeX (.tex + .bib, Elsevier `elsarticle`); Markdown working drafts |
| **Body Language** | EN |
| **Abstract** | EN-only (plus AiC highlights) |
| **Word Count Target** | 8,000 words (planning figure, main text without references and appendix) |
| **Existing Materials** | Pre-specified verdict rules (`PREREG_m4_test.md`); confirmatory test result (report section 12); post-test tune-only analyses (sections 13-21); positioning, contributions with evidence levels, banned phrasings and all author decisions (`PLAN_next_20261116.md` sections 2, 4, 5.1); site precheck (`reports/construction_videos/video_inventory_20261108.md` section 9); literature only at abstract level (plan 3.4) |
| **Co-Authors** | single-author |
| **Funding** | no funding; no conflicts of interest |
| **Style Profile** | null |
| **Domain Evidence Profile** | cs_ml |
| **Citation Verification** | advisory (mark only, default) |
| **Retraction Policy** | advisory (mark only, default) |
| **Operational Mode** | outline-only (literature phase, then outline with evidence map; prose only after the outline is approved) |

### Notes

- Binding writing rules (from the plan and the report, not negotiable in drafting):
  - Claims are stated per cell, never in general.
  - Every claim is scoped to the GT tracklet front end and to values tuned on labelled scenes of the same network.
  - "pre-specified", not "pre-registered", together with the third-party deposit the author makes and the disclosure that the deposit postdates the test run.
  - Post-test analyses (sections 13-21) are labelled "post hoc, tune only" and kept in tables separate from the confirmatory verdicts.
  - The list in plan section 2.2 is never written.
  - Results phrases follow section 12's verdict wording ("not worse than" with margin 0.010; "undetermined" never written as "on par").
- Placement already decided (plan 5.1):
  - The predicted front end (section 16) is a limitation, with appendix tables.
  - Section 15 becomes a figure without the "incomplete topology" qualifier.
  - Section 14 goes to an appendix, with the motivation "gating is sensitive to topology and tuning".
  - A05 is cited with the dirty-flag disclosure.  - Sections 20 (Lin sensitivity) and 21 (clock perturbation) are post-hoc robustness material; placement decided 2026-11-20
    (outline Q2): one paragraph in Section 6 (with the pre-test 11.8) + Appendices C and D.
- Outline approved by the author 2026-11-20 (outline Q1–Q5): the abstract lists every claim in all four cells (PREREG 2); the
  site section stays a placeholder until the author supplies the adjacency sketch and clock offsets.
- Open items that block parts of the paper:
  - The construction-site section (tier 甲) needs the author's adjacency sketch and clock offsets (plan 3.3 step 2). It stays a placeholder.
  - How much of the benchmark to merge is still to be decided.
  - The introduction's framing waits on full-text reading of the plan 3.4 papers. Khan 2026 needs a PDF from the author.
- Data availability: MTMMC under its own licence (whether the protocol covers a journal paper is still to be asked). Site data (changed by the author 2026-11-20, outline Q5): the raw video is released after face de-identification, together
  with the annotations; the owner has granted full usage permission. ReID features from the raw video stay local and are never
  uploaded. Worker consent / ethics-approval wording still to be confirmed.
