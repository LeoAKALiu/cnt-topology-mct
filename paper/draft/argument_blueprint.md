# Argument Blueprint: topology-prior usage for cross-camera worker tracklet association (AiC, ARS Phase 3)

Sources: outline = `paper/outline.md` (approved 2026-11-20, Q1–Q5). Report = `reports/M4_progress_20261112.md`, cited by section. PREREG = `PREREG_m4_test.md`. Plan = `PLAN_next_20261116.md`. Synth = `paper/lit/literature_synthesis.md`. Keys are from `paper/lit/annotated_bibliography.md`. Evidence levels: C, D, P, T and L, as defined in outline lines 15–29. In tables, the Source column names the source of each row, and a cell that contains a number or a verdict also carries an inline `<!--src-->`.

---

## 1 Central thesis

On one 16-camera factory network (MTMMC), with a GT tracklet front end and values tuned on labelled scenes of the same network, neither way of using a camera-network topology prior is better in every cell. The additive prior has the higher IDF1 than the tuned hard gate in three of four camera-set × protocol cells. The fourth cell differs by topology. With the learned topology the two usages are not distinguishable in cams11 full. With the oracle topology the tuned gate is higher in cams11 full. <!--src: report 12.3--> Relative to appearance only and to re-implemented opponent topologies, the learned topology with the additive prior is supported only per cell. It is not worse in cams16 and undetermined in cams11. Hand-off F1 points the other way relative to the tuned gate in most comparisons. <!--src: report 12.3, 12.4-->

The thesis states no general winner. It is not a deployment rule. Its scope is the GT tracklet front end, labelled tuning on the same network, and one network.

---

## 2 Sub-arguments

### SA1. Neither usage gives the higher IDF1 in every cell (plan 2.1 item 3; C)

- **Claim.** With the learned topology, the additive prior has the higher IDF1 than the tuned gate on the same topology in cams11 plain, cams16 full and cams16 plain. In cams11 full the two are not distinguishable (1c, −0.005 [−0.020, +0.010], 1/3). <!--src: report 12.3--> With the oracle topology, the additive prior is higher in the same three cells. In cams11 full it is lower (−0.031 [−0.049, −0.013], 0/3). <!--src: report 12.3-->
- **Evidence.** Report 12.3 (rows 1c and oracle reference). PREREG 3 (robust verdict rule). PREREG 4 (the negative sign in the oracle cams11 full cell was expected from tune, −0.016, 0/6). <!--src: PREREG 4--> Literature for the arm definition: Table 1 classes; our gate falls in the mixed class (synth 2, 6; [KettnakerZabih1999] [Gilbert2008CVIU] [Loy2010IJCV]).
- **Reasoning.**
  - Both arms use the same topology, the same front end, the same appearance features and the same candidate rule as A01.
  - The gate arm keeps only pairs inside the topology window and scores them α·cos + (1−α)·Aff_st, with α tuned to 0.8–0.95. <!--src: report 11.2; src/cnt/assoc.py-->
  - The additive arm keeps every A01 candidate pair and adds λ·Aff_st on the topology's edges, a raw-scale term (`scripts/m4_em.py` `scores`; `scripts/m4_run.py` header).
  - The contrast is therefore a tuned window with a time term inside it versus an additive prior inside the appearance candidate set.
  - Per-cell verdicts are mechanical outputs of a script fixed before the run (PREREG 1, 3).
- **Strongest counter-argument.** The single cell where the gate wins could come from tuning-budget asymmetry or noise. On the oracle topology the gate has the larger family (140 cells against 100). <!--src: report 11.2, 11.4; outline 4.2-->
- **Rebuttal: concede and limit.**
  - Disclose all budgets (Section 4.2).
  - Read the counter-example cell as conditional on those budgets (synth 7).
  - State that it is one cell. The interval excludes 0 and all three scenes are negative. <!--src: report 12.3-->
  - Frame it as a boundary observation, not a rule. "Use gating when the topology is complete" is banned (plan 2.2). In the post hoc, tune-only completeness manipulation, the unmanipulated oracle shows the gate ahead in only one cell (report 15.5). That result goes in Section 6, never in the same sentence as this claim.
- **Second counter-argument.** "Your gate is not a pure gate."
- **Rebuttal: refute by definition.** This is a design fact, stated in Section 3.4 and placed in the mixed class of Table 1. The paper never calls the arm a pure filter.

### SA2. Relative to appearance only, the additive prior is not worse in three cells, and the tuned gate's verdict depends on the cell (plan 2.1 item 2; C, with D as context)

- **Claim.**
  - Learned topology + additive − A01 (1a) is not worse than A01 (non-inferiority margin 0.010) in cams11 full, cams16 full and cams16 plain. It is undetermined in cams11 plain. <!--src: report 12.3-->
  - The robust verdicts on 1a are higher in cams16 full and cams16 plain, higher (borderline) in cams11 full, and not distinguishable in cams11 plain. <!--src: report 12.3; reports/m4_test_verdicts_m4-v5_cells.csv-->
  - Tuned gate − A01 (1b), on the same topology, is higher in cams11 full, lower in cams11 plain, and not distinguishable in both cams16 cells. <!--src: report 12.3-->
- **Evidence.**
  - Report 12.3.
  - PREREG 3: margin δ = 0.010, taken from the lower end of the tune selection optimism 0.009–0.021. <!--src: PREREG 3-->
  - Appendix table 2 (D, point values only): untuned α = 0.6 gate − A01 is +0.008 / −0.039 / −0.041 / −0.022 (cams11 full, cams11 plain, cams16 full, cams16 plain). <!--src: report 12.5-->
  - App. E (A05, dirty flag, motivation only).
- **Reasoning.**
  - The 1a and 1b results sit side by side under the same robust rule, which is pre-specified.
  - The 1b pattern (one higher, one lower, two not distinguishable) supports only the motivation that "gating is sensitive to topology and tuning values" (plan 5.1 item 8). It does not support "gating falls below appearance".
- **Strongest counter-argument.** The effects are small, and the margin sits inside the selection optimism, so "not worse" could mean nothing.
  - For example, cams16 full: ours 0.5445 against A01 0.5173, with the oracle at 0.5764. <!--src: report 12.2-->
  - The 1a effect in cams16 full (+0.027) is about half to 60% of its tune values (+0.052 / +0.043). <!--src: report 12.3-->
- **Rebuttal: concede and limit.**
  - "Not worse" is reported as exactly that, never as "effective".
  - PREREG 3 states that near-zero cells were expected to be undetermined, which is not equivalence.
  - The absolute margins are reported as a limitation (outline 8.4).
  - Tune effect sizes are never used as expected gains (plan 2.2).
- **Second counter-argument.** The 1b test was not blind. Its direction had been seen through A05–A07. <!--src: PREREG 7-->
- **Rebuttal: acknowledge as a limitation** (Section 4.4, PREREG 7 wording).

### SA3. Topology source matters only per cell: not worse in cams16, undetermined in cams11 (plan 2.1 item 5; C)

- **Claim.**
  - Under the same additive scoring, the learned topology is not worse than Cho (1.0 s bins), Lin all and Lin gt in both cams16 cells (claim 2). The same holds with the Cho 3 s bins added (2w). Lin gt uses GT adjacency, and the Cho paper does not give a bin width. <!--src: report 12.3-->
  - Claims 2 and 2w are undetermined in both cams11 cells. <!--src: report 12.3-->
  - Robust "higher" holds per opponent only: against Lin all and Lin gt in both cams16 cells. Against the Cho 3 s bins it is not distinguishable in both cams16 cells. <!--src: report 12.3-->
- **Evidence.** Report 12.3. PREREG 2 (2 and 2w side by side; positive statements about Cho only when they hold for both bins).
- **Reasoning.** The opponents are re-implemented and scored with the same additive arm. This isolates topology source from usage. Cho and Lin have no tuned-gate rows (PREREG 1). The usage factor is complete only for the learned and oracle topologies.
- **Strongest counter-argument.** Our selection families are larger: 1056 / 297 cells against 110 cells for the opponents' bonus rows and 35 for the Cho 3 s rows. <!--src: PREREG 7--> In addition, the open values of the re-implementations were set by us.
- **Rebuttal: acknowledge as a limitation, and concede and limit.**
  - Report all budgets.
  - Write no "higher than Cho".
  - Point to the post hoc, tune + dev Lin open-value sensitivity in one Section 6 sentence and App. D (report 20). Never merge it with the C verdicts.
- **Third counter-argument.** The system-level comparison (own plain against the opponents' native scoring) is higher in IDF1.
- **Rebuttal: refute that use.**
  - The comparison is pre-specified as co-reported only. Topology and scoring differ at the same time, so it is not evidence for claim 2 (PREREG 3–4).
  - Its gains are of the same order as the opponents' own gain from switching to additive scoring. <!--src: report 12.5-->
  - In hand-off F1 Cho's native scoring is higher than own plain (for example cams16 −0.131). <!--src: report 12.5-->
  - The comparison goes to App. G with the hand-off reversal beside it.

### SA4. Oracle bound and metric trade-off: the choice depends on the target metric (plan 2.1 items 6 and 4; C and D)

- **Claim (C).**
  - Oracle + additive − A01 (3a) is higher in all four cells. <!--src: report 12.3-->
  - Ours − oracle + additive (3b) is lower in cams11 full (−0.057), cams11 plain (−0.022) and cams16 full (−0.032). In those three cells the oracle is an upper bound. <!--src: report 12.3-->
  - In cams16 plain, ours and the oracle topology are not distinguishable (+0.0001). <!--src: report 12.3-->
- **Claim (D, co-reported, does not decide claims 1–3).**
  - Hand-off F1 relative to the tuned gate: the additive prior is lower in 5 of 8 comparisons and not distinguishable in 3. Both learned-topology full cells are not distinguishable (cams11 −0.011, cams16 +0.003). <!--src: report 12.4-->
  - Ours − A01 hand-off F1 is higher in all four cells (+0.219, +0.097, +0.149, +0.048). <!--src: report 12.4-->
- **Reasoning.** IDF1 is the pre-specified primary metric (PREREG 2). Hand-off F1 is co-reported, and its robust verdicts use 30 s block BCa intervals. Writing both shows that the preferred usage depends on whether identity consistency or hand-off detection is the target.
- **Strongest counter-argument.** With two metrics disagreeing, the paper cannot recommend anything.
- **Rebuttal: concede and limit.**
  - The practical reading is only the half-rule in plan 2.1, with both qualifiers: "where the topology is learned and IDF1 is the target, the additive prior is the default with more evidence on this network".
  - Under the main setting it is confirmatory only for cams16.
  - The short-history hand-off exception (k = 1 / 2 / 6) goes to App. F as T, never into this argument.

### SA5. What the factory results can and cannot tell construction sites (Sections 2.3, 7, 8.2, 8.4; L, P, scope)

- **Claim.**
  - The one non-retracted construction-community paper read in full that uses a topology applies a hand-specified binary adjacency as a hard candidate filter, with no transit times [Ryu2025EC3CameraNetwork]. It is a building study, not a construction site.
  - The per-cell results show that this design choice is not neutral: on this network the hard gate and the additive prior give different per-cell verdicts. They do not show which design a site should use. A site has neither labelled tuning scenes nor a GT front end.
- **Evidence.** Synth 5 safe wording. Report 13 (post hoc, tune only: sensitivity to mis-set values). Report 16 (post hoc, tune + dev: predicted front end, App. B). Plan 5.1 items 2–3. The site section is a placeholder (Q4).
- **Reasoning.**
  - Our gate differs from Ryu's in three ways: a transit-time score inside the window, a tuned α, and a learned or oracle topology.
  - The paper therefore states what a site would need before adopting either usage: labelled tuning or a value rule that reads no identities, a front-end check, and a clock audit.
- **Strongest counter-argument.** The construction relevance rests on one building study. All quantitative results come from a factory.
- **Rebuttal: acknowledge as a limitation.**
  - State the bound in the synth 5 wording, listing the unread method sections.
  - Keep Section 7 a placeholder until the author's adjacency sketch and clock offsets arrive. Make no site result claim before then.
- **Second counter-argument.** The GT front end is unrealistic.
- **Rebuttal: acknowledge as a limitation.**
  - App. B (post hoc, tune + dev) shows that 22 of 36 main contrasts change category under frozen values, 8 of them from "greater" to "smaller". <!--src: plan 2.1 addendum on report 16-->
  - All 8 are among the 15 contrasts where the additive row's frozen threshold is one step higher. <!--src: report 16.4-->
  - The paper never says "holds on the predicted front end" and never says "harmful".

---

## 3 Claim–evidence–reasoning tables per section

### Abstract (150 words; C only, PREREG 2 item (j), Q3)

| Claim the abstract may make | Source | Notes |
|---|---|---|
| Scope sentence: GT tracklet front end, values tuned on labelled scenes of the same network, one 16-camera factory network, three test scenes | PREREG 7; plan 5.1 item 3 | Mandatory |
| 1a per cell: not worse than A01 (margin 0.010) in cams11 full, cams16 full, cams16 plain; undetermined in cams11 plain <!--src: report 12.3--> | 12.3 | Name every cell |
| 1b per cell: tuned gate higher than A01 in cams11 full, lower in cams11 plain, not distinguishable in both cams16 cells <!--src: report 12.3--> | 12.3 | — |
| 1c and oracle reference: additive higher than tuned gate in three cells; cams11 full not distinguishable (learned) and tuned gate higher (oracle) <!--src: report 12.3--> | 12.3 | The counter-example cell must appear |
| 2 and 2w side by side: not worse than Cho (both bins), Lin all, Lin gt in both cams16 cells; undetermined in both cams11 cells <!--src: report 12.3--> | 12.3; PREREG 2 | "Cho bin width not given" if space allows; otherwise in the body |
| 3a higher in all four cells; 3b lower in three, not distinguishable in cams16 plain <!--src: report 12.3--> | 12.3 | — |

If the claims do not fit in 150 words, return the conflict to the author before shortening (outline, structure note). Highlights (3–5): per-cell statements only, no winner.

### Section 1 Introduction (900; L, C)

| Claim | Evidence | Reasoning / wording constraint |
|---|---|---|
| Practitioners must decide how to use topology side information for cross-camera worker association | [Lv2018TFusion] [Li2020JVTC] [Lin2024SelfSupCLM] [Cho2019CVIU] | The topology can be learned without identity labels. In this study its use relies on values tuned on labelled scenes (scope) |
| In the non-retracted construction papers whose methods we read, one uses a topology, as a hard binary filter in a building study; the others use appearance, epipolar filters or unstated fusion | [Ryu2025EC3CameraNetwork] [Cheng2022WorkerReIDPPE] [Kim2026DualStageGraph] [KonstantinouBrilakis2018MatchingAcrossViews] [Zhang2018MultiViewMatchingISARC] [Li2026_ISARC_HRC] [Khan2024DTR]; unread list per outline 1 item 1 | Absence is conditional; point to the synth 0 and synth 5 bounds |
| Two usage families exist: soft (product or Bayesian) and hard (gate, window, mask), plus mixed | Outline 1 item 2 keys; Table 1 | Counts only from Table 1, no "usually" or "mostly" |
| One paper argues, without an experiment, that hard constraints are infeasible for persons | [Specker2022EUSIPCO] | Set up the qualification in Section 8.3 |
| Bounded gap: "we found no same-topology comparison of a tuned gate with an additive prior", with the search bounds | Synth 3; [Dietlmeier2022TemporalConstraints] [Wang2019stReID] [Li2019DiDiSoftTime] [Lin2024SelfSupCLM] [Tang2019CityFlow] | Never "first" or "fills a gap" |
| What this study does: usage × topology source × camera set × protocol, with usage crossed only with learned and oracle topologies; one frozen test run | PREREG 1; report 12.2; [Woo2024MTMMC] | "Pre-specified", with the deposit disclosure (made after the test run, pending) |
| Findings stated per cell, including the counter-example cell (oracle, cams11, full), the not-distinguishable cell (learned, cams11, full) and the undetermined cells (1a cams11 plain; 2 and 2w in both cams11 cells) <!--src: report 12.3--> | 12.3 | — |
| Contributions with their evidence levels: items 1–3, 5, 6 C; item 4 D (12.4, 12.5 only); item 7 D (descriptive, 12.6, not tested); item 8 pre-test tune only, an interpretation (11.3) | Plan 2.1 | Label each level in the text |

### Section 2 Related work (1,100; L)

| Claim | Evidence | Constraint |
|---|---|---|
| 2.1 Several papers learn transition priors without identity labels, so the learned topology is a factor level, not a contribution | [Lv2018TFusion] [Li2020JVTC] [Cho2019CVIU] [Lin2024SelfSupCLM]; lineage keys in outline 2.1; [Hsu2021TCLM] (labelled) | "Inferring adjacency" is not new (synth 8 item 2) |
| 2.2a Same data: [Kim2026ARGOS] uses a GT-derived topology for hard elimination; [Xie2026GTRBench] reuses MTMMC identities and timestamps; [Setdhavanich2026SpotOn] (abstract) uses a different front end, so its numbers are not comparable; [Tran2026Syn2RealTrack] uses MTMMC as detector data | Synth 4 | "Whether ARGOS is the closest is open": ReWorld-Track and the 2026 TIP paper are unread |
| AI City people tracking: "spatio-temporal" mostly means geometry; one team uses a neighbour table as a hard merge | [Wang2024AIC8] [Tang2025AIC9] [Tang2026AIC10] [Cherdchusakulchai2024CVPRW_AIC] | Bounded to the team papers read |
| 2.2 Taxonomy (Table 1). An additive topology term on a raw or similarity scale appears only inside mixed systems | [Lin2024SelfSupCLM] [Lin2025EASE_usage] [Specker2022EUSIPCO]; Bayesian weight-1 log sums are counted as soft [HuangRussell1997] [Javed2003Disjoint] | Keep [Assari2016arXiv_PSE] out of the additive list |
| Partial comparisons and what each changes besides usage (small table) | Synth 3 table | Use the synth 3 wording |
| Our gate is the "window with a prior inside it" kind, in the mixed class | [KettnakerZabih1999] [Gilbert2008CVIU] [Loy2010IJCV] | — |
| Classical hard and soft decisions are background only; the mapping is our own reading | [BarShalom2009PDAF] [Blackman2004MHT] (abstract) [Kittler1998Combining] (hedged) | No validation-gate definition cited |
| 2.3 Construction, in the safe wording of synth 5 | Synth 5 keys; [Hwang2025FSCEMultiVisionRetracted] not cited as evidence | State that the hard-gate statement rests on one building paper |
| 2.4 Evaluation practice: tuning bias, variance, pre-registration, non-inferiority, practical equivalence, budget parity, test feedback | [Varma2006NestedCV] [Cawley2010SelectionBias] [Bouthillier2021Variance] [Dror2018Significance] [Bertinetto2021PreregPreface] [Hofman2023PreregPredictive] [Piaggio2012CONSORTNI] [Benavoli2017TimeForChange] [Melis2018State] [Lucic2018GANs] [Dodge2019ShowYourWork] [Musgrave2020RealityCheck] | Not "rankings flip" |

### Section 3 Problem setting and the two usages (1,300; method)

| Claim | Evidence | Constraint |
|---|---|---|
| GT tracklet front end: no detection error; a person has 1.64–1.87 GT segments per camera (post hoc, tune) <!--src: report 16.2--> | 16.2; PREREG 7 | Label the figure post hoc |
| Full protocol also links same-camera re-entries: 59% / 37% of links for A01 and 67% / 31% for ours, cams11 / cams16 (post hoc, tune means) <!--src: report 16.3--> | 16.3 | IDF1 differences under full include within-camera relinking ([Ristani2016IDF1] Eq. 12 not used, synth 7) |
| IDF1 is one global one-to-one match with all cameras pooled; this is our definition | `src/cnt/evaluate.py`; [Ristani2016IDF1] [TrackEval2020] | State as our definition |
| A01: OSNet-AIN trained on MSMT17; candidate rule; min_score; first-frame truncation | [Zhou2022OSNetAIN] [Wei2018MSMT17]; PREREG 7 | Disclose the truncation |
| Additive prior: s + λ·Aff_st inside the A01 candidate set, raw scale (w_p·p + w_t·time score), so a missing edge costs nothing | `scripts/m4_em.py` `scores`; `src/cnt/assoc.py` `gate` | Raw scale, so it is not a product. It resembles [Kittler1998Combining]'s sum rule only in form (our observation) |
| Tuned gate: window plus α·cos + (1−α)·Aff_st, α and min_score tuned jointly; selected α 0.8–0.95; the grid includes α = 1 <!--src: report 11.2--> | 11.2; assoc.py | Not a pure filter. Thesis instance α = 0.6 (A05) as motivation, with the dirty flag |
| Topology sources: learned pseudo-label EM; Cho 2019 re-implemented (bin width not given; 1.0 s and 3 s); Lin 2024 `all` and `gt` (`gt` uses GT adjacency); oracle from GT identities | Report 1, 2, 6, 7, 10, 11.9–11.10; [Cho2019CVIU] [Lin2024SelfSupCLM] | Cho native = a time window; [Kim2026CIM] (Cho's group); [Ren2021InSTD] (check which Cho paper it cites before use) |
| Protocols: full = same-camera re-entry + overlap hand-off; plain = neither (Cho / Lin protocol) | PREREG 1 | — |

### Section 4 Pre-specified experimental design (1,000; PREREG 1–7)

| Claim | Evidence | Constraint |
|---|---|---|
| MTMMC factory, 16 cameras, 23 fps; tune s10 s11 s13 s16 s18 s20; dev s01; test s14 s17 s19; about 320 s per test scene; cams11 ⊂ cams16 <!--src: PREREG 1, 7--> | PREREG 1, 7; [Woo2024MTMMC] | Licence statement pending |
| 27 rows per camera set (24 + 3 Cho wide-bin rows); Table 2 <!--src: PREREG 1--> | PREREG 1 | Usage crossed only with learned and oracle topologies |
| Tuning budgets: tuned gate α × min_score 140 cells; additive λ × min_score 100 cells; learned-topology additive 1056 / 297 cells; opponents' bonus rows 110 cells; Cho wide-bin rows 35 cells <!--src: report 11.2, 11.4; PREREG 7--> | 11.2, 11.4; PREREG 7 | On the oracle topology (including the counter-example cell) the gate has the larger family; on the learned topology the additive row does |
| Selection optimism measured on tune: 0.009–0.021 <!--src: PREREG 3, 7--> | PREREG 3; 11.4 | Per-cell values (0.021 / 0.009 full; 0.008 / 0.000 plain) are in outline 4.2 as standard − nested differences of 11.4 values; check against 11.4 or use the PREREG range |
| Frozen config 4a3f458; verdict scripts hashed before confirmation <!--src: PREREG 1--> | PREREG 1, 8 | — |
| Verdict rules: robust verdict (interval excludes 0 and all three scenes share its sign); non-inferiority (rejected → holds if lower bound > −δ → undetermined); δ = 0.010 from the lower end of measured optimism; 30 s within-scene block bootstrap, BCa, B = 1000, seed 0 <!--src: PREREG 1, 3--> | PREREG 3; [Piaggio2012CONSORTNI] [Kunsch1989BlockBootstrap] [Efron1987BCa] | Cite Kunsch only for block resampling (verifier correction) |
| No multiplicity correction; per-comparison intervals; 36 pairs × 2 camera sets × 3 metrics reported <!--src: PREREG 3--> | PREREG 3; [Holm1979] [BenjaminiHochberg1995] | — |
| Three scenes: a 3/3 sign test has one-sided p = 0.125, descriptive only; no scene-level inference <!--src: PREREG 3--> | PREREG 3; [CameronGelbachMiller2008] [MacKinnonWebb2017Wildly] | — |
| Disclosures: "pre-specified" with deposit of b8ebe1d and the PREREG sha256, made after the test run (pending; date to be filled in); test not fully blind (five rows known; 1b direction seen via A05–A07; full-protocol switches and the bonus idea came after M3 v5 test tables; earlier test-scene uses before any association method ran) | PREREG 7; plan 5.1 items 5, 11 | — |
| One disclosed deviation: claim 1 is stated per cell only, without "when the topology is incomplete". The qualifier was never tested. Dropping it removes a generalisation and changes no verdict | PREREG 4, 5; plan 5.1 item 7; outline 4.4 | Write as a deviation |

### Section 5 Confirmatory results (1,400; C unless marked)

Opening scope sentence (mandatory): GT tracklet front end, values tuned on labelled scenes of the same network.

| Claim | Evidence | Constraint |
|---|---|---|
| Table 3 main table: IDF1 (= IDP = IDR, since n_gt = n_pred on the GT front end) and hand-off F1 for all rows; hand-off truth pairs cams11 1128, cams16 2948 <!--src: report 12.2--> | 12.2 | Hand-off P and R use different hit definitions; say so |
| SA2 claims (1a, 1b) | 12.3 | Side by side |
| SA1 claims (1c, oracle reference), with the counter-example cell in the text | 12.3 | Per cell |
| SA3 claims (2, 2w, per opponent) | 12.3 | Lin gt flagged; Cho bin width not given |
| SA4 claims (3a, 3b) | 12.3 | Call the oracle an upper bound only in the three "lower" cells |
| Boundary flags in three cells: cams11 full 1a (lower bound +0.0003, affects only the robust "higher"); cams16 full ours − Cho 1.0 s (+0.0001); cams11 plain ours − Cho 1.0 s (−0.0099 against −δ) <!--src: report 12.3--> | 12.3; PREREG 2 (4) | Write "borderline" |
| Comparison with PREREG 4 expectations: 1a in cams11 full was expected undetermined and is not worse than A01 (borderline robust higher); cams16 full 1a is about half to 60% of tune <!--src: report 12.3--> | 12.3; PREREG 4 | Not as expected gains |
| D: hand-off F1 per opponent (Fig. 3 panel b) <!--src: report 12.4--> | 12.4 | 30 s block BCa verdicts only; does not decide claims |
| D: history curves (Fig. 4). Tuned gate − A01, cams16 full, goes from −0.020 (k = 6) to −0.087 (k = 1); ours − A01 goes from +0.028 to +0.011 <!--src: report 12.6--> | 12.6; PREREG 6 | Descriptive, not tested; values frozen at the full-history choice; history length ≠ topology completeness; scene and job counts are T |
| D: App. G tables 1–4 and the system-level comparisons with the hand-off reversal <!--src: report 12.5--> | 12.5 | Not evidence for claim 2 |
| One-line pointer to App. F (T): post hoc interval-type × block-length labels, re-matched IDF1, per-cell projection, job-level curves | 12.4, 12.5, 12.7, 19 | Never in a C table or sentence |

**Draft Table 4: per-cell confirmatory verdicts.** Fixed-match IDF1, 30 s block BCa, margin 0.010; GT tracklet front end; values tuned on labelled scenes of the same network. <!--src: report 12.3-->

| Claim | cams11 full | cams11 plain | cams16 full | cams16 plain |
|---|---|---|---|---|
| 1a ours − A01 (non-inferiority) | not worse than A01 (robust higher, borderline) | undetermined | not worse than A01 | not worse than A01 |
| 1b learned topology + tuned gate − A01 | higher | lower | not distinguishable | not distinguishable |
| 1c ours − learned topology + tuned gate | not distinguishable | higher | higher | higher |
| Reference: oracle + additive − oracle + tuned gate | lower | higher | higher | higher |
| 2 vs Cho (1.0 s) / Lin all / Lin gt (worst of three; Lin gt uses GT adjacency) | undetermined | undetermined | not worse than | not worse than |
| 2w adding Cho wide bins (3 s) | undetermined | undetermined | not worse than | not worse than |
| 3a oracle + additive − A01 | higher | higher | higher | higher |
| 3b ours − oracle + additive | lower | lower | lower | not distinguishable |

Values: pooled difference [95% 30 s block BCa interval], scenes positive / 3, verdict. <!--src: report 12.3-->

| Comparison | cams11 full | cams11 plain | cams16 full | cams16 plain |
|---|---|---|---|---|
| 1a ours − A01 | +0.026 [+0.0003, +0.050] 3/3; not worse, robust higher (borderline) | −0.004 [−0.015, +0.007] 1/3; undetermined (interval includes 0) | +0.027 [+0.018, +0.037] 3/3; not worse, higher | +0.020 [+0.008, +0.030] 3/3; not worse, higher |
| 1b tuned gate − A01 | +0.031 [+0.006, +0.051] 3/3; higher | −0.028 [−0.042, −0.015] 0/3; lower | −0.023 [−0.036, −0.010] 1/3; not distinguishable (interval excludes 0 but scenes inconsistent) | −0.009 [−0.023, +0.003] 1/3; not distinguishable |
| 1c ours − tuned gate | −0.005 [−0.020, +0.010] 1/3; not distinguishable | +0.024 [+0.011, +0.039] 3/3; higher | +0.050 [+0.035, +0.064] 3/3; higher | +0.029 [+0.014, +0.046] 3/3; higher |
| Ref. oracle additive − oracle tuned gate | −0.031 [−0.049, −0.013] 0/3; lower | +0.019 [+0.009, +0.030] 3/3; higher | +0.028 [+0.012, +0.044] 3/3; higher | +0.046 [+0.034, +0.058] 3/3; higher |
| 2 ours − Cho (1.0 s) + additive | +0.005 [−0.024, +0.030] 2/3; undetermined | −0.0001 [−0.0099, +0.0100] 2/3; not worse, not distinguishable (borderline: lower bound −0.0099 against −δ) | +0.014 [+0.0001, +0.028] 3/3; not worse, higher (borderline) | +0.015 [+0.004, +0.025] 3/3; not worse, higher |
| 2 ours − Lin all + additive | +0.015 [−0.014, +0.039] 3/3; undetermined (scenes consistent but interval includes 0) | −0.0002 [−0.016, +0.015] 2/3; undetermined | +0.025 [+0.015, +0.035] 3/3; not worse, higher | +0.020 [+0.009, +0.031] 3/3; not worse, higher |
| 2 ours − Lin gt + additive | +0.010 [−0.018, +0.036] 3/3; undetermined (scenes consistent but interval includes 0) | −0.004 [−0.016, +0.007] 1/3; undetermined | +0.025 [+0.014, +0.035] 3/3; not worse, higher | +0.020 [+0.008, +0.030] 3/3; not worse, higher |
| 2w ours − Cho wide bins + additive | +0.015 [−0.017, +0.042] 3/3; undetermined (scenes consistent but interval includes 0) | −0.004 [−0.015, +0.006] 1/3; undetermined | +0.007 [−0.005, +0.019] 2/3; not worse, not distinguishable | +0.001 [−0.007, +0.009] 2/3; not worse, not distinguishable |
| 3a oracle additive − A01 | +0.084 [+0.062, +0.103] 3/3; higher | +0.018 [+0.007, +0.032] 3/3; higher | +0.059 [+0.047, +0.074] 3/3; higher | +0.019 [+0.011, +0.029] 3/3; higher |
| 3b ours − oracle additive | −0.057 [−0.076, −0.038] 0/3; lower | −0.022 [−0.037, −0.011] 0/3; lower | −0.032 [−0.046, −0.019] 0/3; lower | +0.0001 [−0.010, +0.010] 1/3; not distinguishable |

All "undetermined" cells have intervals that include 0. <!--src: report 12.3-->

### Section 6 Exploratory analyses (800; P, a separate table per analysis; every sentence carries its scope label)

| Claim | Scope label | Source | Placement |
|---|---|---|---|
| Placebo: with the topology shuffled, ours is above the shuffled rows in both cams16 cells and in cams11 full. In cams11 plain the IDF1 contribution is near zero. This is an interpretation, not a test, and there is no test placebo row <!--src: report 11.3; plan 2.1 item 8--> | pre-test, tune | 11.3 | One sentence (Q1) |
| Mis-set values. Under the pre-specified reading, 6 of 8 cases show no clear difference between usages. In all 8 the additive prior loses more at the worst neighbour. The gate without a threshold is 0.000–0.024 below its selected point, but has no cell with a positive mean against tuned A01 on our topology <!--src: report 13.3; plan 2.1 addendum--> | post hoc, tune only | 13 | Text + Table 5 |
| Symmetric selection: when the gate selects its own topology, the nested means of additive − tuned gate are +0.031 (cams16 full, 6/6), +0.035 (cams16 plain, 6/6), +0.012 (cams11 plain, 5/6) and −0.017 (cams11 full, 2/6). The original 11.2 comparison favours the additive prior by about 0.02 in cams16 full <!--src: report 14.5--> | post hoc, tune only | 14 | App. A; motivation "gating is sensitive to topology and tuning" |
| Completeness dose–response, oracle topology, uniform random edge deletion. At deletion 0.2 the gap moves toward the additive prior in cams16 full (+0.038) and cams11 plain (+0.014). It is not distinguishable in cams11 full (+0.014, 4/6) and below 0.010 in cams16 plain. At 0.6 all four cells move, a direction fixed by construction. Exception: cams11 full with "rare edges first". Spurious edges move each cell by less than 0.010 <!--src: report 15.3, 15.5--> | post hoc, tune only | 15 | Fig. 5; no "incomplete topology" qualifier |
| Clock offsets, part 1 (pre-test, tune): offsets within ±2 s, 2 independent patterns. The signs of cams16 ours − A01, of ours − opponents, and of additive − tuned gate in every cell are unchanged. Magnitudes change by up to about 0.017. Some cams11 plain signs flip <!--src: report 11.8; PREREG 7--> | pre-test, tune | 11.8 | One paragraph + App. C (Q2) |
| Clock offsets, part 2 (post hoc, tune): ±5 to ±25 s, drift and persistent offsets. For the cams16 contrasts, all 6 patterns keep their category under c5 and p10. Some become not distinguishable under c10 and d10, most under c25. Ours − tuned gate keeps its category in all 30 patterns in three cells. Cams11 plain ours − A01 keeps it in none of 30 <!--src: report 21.2; plan 3.2 item 7--> | post hoc, tune only | 21 | Same paragraph; never "robust to clock error" |
| Lin open values: in cams16, ours − Lin(all) and ours − Lin(gt) + additive keep "greater" across all 16 one-at-a-time variants. In cams11 the frozen values give "not distinguishable", and some variants change category <!--src: report 20.2; plan 3.2 item 8--> | post hoc, tune + dev | 20 | One sentence + App. D |

### Section 7 Construction-site study (600; placeholder, Q4)

| What may be written now | Source | Constraint |
|---|---|---|
| Planned design only: NVR timestamp audit; identity-free topology inference on 7 cameras with a rule fixed before scoring; edge P/R/F1 against the author's hand-drawn adjacency; minimal identity evidence on disagreeing pairs | Plan 3.3, 5.1 item 1; outline 7 | No result claims |
| Permissions: the owner granted full usage permission; raw video released after face de-identification; ReID features stay local | Outline Q5 | Worker consent and ethics wording still open |

The precheck counts are low (video_inventory section 9; plan 5.1 item 1). Do not print them until the author's steps are done and the section is written.

### Section 8 Discussion (1,000; C, P, L, kept in separate sentences)

| Claim | Evidence | Constraint |
|---|---|---|
| 8.1 Half-rule with both qualifiers. Confirmatory only in cams16 under full; in cams11 full the usages are not distinguishable (1c, −0.005 [−0.020, +0.010], 1/3) <!--src: report 12.3--> | Plan 2.1; 12.3 | The counter-example cell is a boundary observation |
| 8.2 [Ryu2025EC3CameraNetwork] uses a hard binary filter: no transit times, no score inside, hand-designed. Ours is a window with α·cos + (1−α)·Aff_st, tuned α 0.8–0.95 <!--src: report 11.2--> | Synth 5; 11.2 | Whether site deployments use the same design is not established |
| 8.3 The counter-example cell qualifies the argument in [Specker2022EUSIPCO]. The cells where the additive prior has the higher IDF1 (1c in three cells, oracle reference in three) sit next to, not in support of, [Wang2019stReID] and [Ren2021InSTD]. IDP = IDR, and in five of those six cells hand-off F1 favours the gate (one not distinguishable) <!--src: report 12.2, 12.3, 12.4--> | 12.2–12.4 | No mechanism and no causal reading; [Kittler1998Combining] hedged only |
| 8.4 Limitations, each with its source | See Section 5 of this blueprint | — |

### Section 9 Conclusion (250; C)

| Claim | Source | Constraint |
|---|---|---|
| Per-cell restatement of items 2, 3, 5 and 6, with 2 and 2w side by side, plus the scope sentence | 12.3; PREREG 2 | No general rule |
| What a site needs before adopting either usage: labelled tuning or a value rule that reads no identities, a front-end check, a clock audit | Plan 5.1 items 2–3; 13; 16; 21 | Phrase as requirements, not findings |

---

## 4 Logical flow and required transitions

1. **Introduction → Related work.** Transition: the decision is real, and the literature uses both forms without a same-topology comparison within our search bounds. Section 2 must show the form taxonomy and the confounds.
2. **Related work → Problem setting.** Transition: the comparisons we found change the prior source, the placement or the threshold together with usage. Section 3 defines two arms that differ only in usage on a fixed topology and candidate set. It also states that our gate is a mixed-class window.
3. **Problem setting → Design.** Transition: the arms and topology sources are defined. Section 4 fixes how they are tuned (with unequal budgets disclosed), how verdicts are produced before the run, and what was not blind.
4. **Design → Confirmatory results.** Transition: the verdict rules were fixed and run once. Section 5 reports their output cell by cell, in the order 1a/1b, 1c/reference, 2/2w, 3a/3b, then D material.
5. **Confirmatory → Exploratory.** Transition: the confirmatory verdicts leave open how sensitive the usages are to values, topology choice, completeness, clocks and opponent values. Section 6 reports tune-side evidence that answers none of these confirmatorily. Every result there carries its scope label.
6. **Exploratory → Site study.** Transition: all of the above assumes labelled tuning and a GT front end, so Section 7 states what a site can supply (placeholder).
7. **Site study → Discussion.** Transition: the Discussion reads the per-cell results for practice (half-rule), for construction (Ryu contrast), and against prior arguments (Specker, Wang, Ren), then lists the limitations.
8. **Discussion → Conclusion.** Transition: restate the per-cell verdicts and the requirements for a site, with no general rule.

---

## 5 Argument-strength table

| Element | Strength | Why | Weak points to state |
|---|---|---|---|
| SA1 usage not uniformly ordered (1c + reference) | Moderate | Pre-specified, mechanical verdicts. The counter-example cell has an interval excluding 0 and 0/3 scenes positive <!--src: report 12.3--> | One counter-example cell. Cells are not independent (cams11 ⊂ cams16). Unequal budgets: the gate is larger on the oracle topology, the additive arm larger on the learned topology. Only one gate implementation and one additive form (plan 4). The gate is mixed-class, not pure |
| SA2 1a not worse than A01 in three cells | Moderate in cams16, weak in cams11 | cams16: 3/3 scenes, interval above −δ <!--src: report 12.3--> | Small absolute effects (cams16 full 0.5445 against 0.5173) <!--src: report 12.2-->. The margin sits at the low end of the optimism range. cams11 full robust "higher" is borderline. cams11 plain undetermined |
| SA2 1b gate vs A01 | Weak as a test | One higher, one lower, two not distinguishable | Not blind (PREREG 7). Supports only "sensitive to topology and tuning" |
| SA3 topology source | Moderate in cams16, absent in cams11 | 2 and 2w both hold in cams16 <!--src: report 12.3--> | Re-implementations. Cho bin width not given. Lin gt uses GT adjacency. Selection families 1056 / 297 against 110 / 35. Positive "higher" only against Lin |
| SA4 oracle bound (3a, 3b) | Strong for 3a, moderate for 3b | 3a higher in four cells <!--src: report 12.3--> | 3b not distinguishable in cams16 plain |
| SA4 metric trade-off (hand-off F1) | Moderate, descriptive role only | Pre-specified co-report | Does not decide claims. Short-history exception (T). Hand-off P and R use different hit definitions |
| SA5 construction relevance | Weak | Clear contrast with one building study | Rests on one paper read in full. Many construction method sections unread. Factory data only. Site section is a placeholder |
| Scope: GT tracklet front end | Weak, a binding limitation | — | App. B (post hoc, tune + dev): 22 of 36 contrasts change category under frozen values <!--src: plan 2.1 addendum on report 16--> |
| Scope: labelled tuning | Weak, a binding limitation | — | No value rule that reads no identities. Additive prior and A01 are threshold-sensitive (report 13) |
| Statistical design | Moderate | Pre-specified, block bootstrap, sha256-checked scripts | Three test scenes, about 320 s each. No multiplicity correction. Deposit made after the test run and still pending. Few-cluster caveat |
| Positioning (bounded absence) | Moderate | Two literature passes with documented bounds | Major databases not searched. Several closed papers unread. ReWorld-Track unread |

---

## 6 Notes for draft writers

### Terms to define once and use consistently

- **A01.** The appearance-only baseline: OSNet-AIN cosine on the A01 candidate set, with a tuned min_score. Never "the baseline method" without the label.
- **Additive prior.** Score = cos + λ·Aff_st on the topology's edges inside the A01 candidate set, on a raw scale. "Ours" means the learned topology + additive prior. Say "additive prior" consistently; "bonus" is internal jargon, so do not use it.
- **Tuned gate.** A hard topology window with α·cos + (1−α)·Aff_st inside it, with α and min_score tuned jointly (selected α 0.8–0.95). The **untuned gate** is α = 0.6 (thesis instance, A05 / App. E).
- **Topology sources.** Learned (pseudo-label EM), Cho 2019 (1.0 s and 3 s bins; "Cho wide bins" = 3 s), Lin all, Lin gt (uses GT adjacency), and oracle (GT identities of the history scenes).
- **cams11 / cams16.** The 11-camera subset of the 16-camera factory network. They are not independent. Never attribute cams16 vs cams11 differences to overlap or candidate counts.
- **full / plain.** full = same-camera re-entry + overlap hand-off (main protocol). plain = cross-camera, non-overlapping pairs only (Cho / Lin protocol; secondary).
- **Verdict vocabulary.**
  - 成立 → "not worse than <comparator> (non-inferiority margin 0.010)".
  - 未定 → "undetermined", with "(interval includes 0)" where applicable.
  - 被否定 → "rejected" (did not occur).
  - 高于 / 低于 → "higher" / "lower".
  - 未能区分 → "not distinguishable". Add "(interval excludes 0 but scenes inconsistent)" or "(scenes consistent but interval includes 0)" as the report notes.
  - 边界 → "borderline".
  - Hand-off F1 更高 / 更低 / 未能区分 → "higher" / "lower" / "not distinguishable".
  - Use "robust verdict" only as the name of the rule, never as a description of a result.
- **Claim labels.** 1a, 1b, 1c, the oracle reference row, 2, 2w, 3a and 3b, as in PREREG 3. Define them once in Section 4.3.
- **Evidence-level labels.** "pre-test, tune"; "post hoc, tune only"; "post hoc, tune + dev"; "post hoc compilation of committed test output".

### Phrasings to avoid

- "Additive is better / higher than gating" or "gating falls below appearance" without naming the cells.
- "Outperforms", "higher than Cho", "higher than the opponents / competitors". Hand-off F1 "higher than the opponents" in general.
- Winning, tying, "on par", "comparable", "equivalent" or "similar" for any cams11 cell or any undetermined result.
- "Use gating when the topology is complete". The "when the topology is incomplete" qualifier on claim 1 (it is dropped and disclosed in 4.4).
- History curves or job counts written as tests or guarantees.
- "Label-free" without the tuning qualifier.
- Tune effect sizes as expected gains.
- Post hoc numbers in the same sentence or table as confirmatory verdicts.
- "First", "novel", "never compared", "fills a gap", "pre-registered".
- "Because", "due to", "explains" or "leads to" applied to results (allowed only for design facts, for example "n_gt = n_pred on the GT front end, so IDP = IDR").
- "Robust/robustly", "validate", "prove" or "confirm" as result claims.
- "Holds on the predicted front end" and "harmful".

### Number handling

- Copy printed values exactly. Never round a 4-decimal value. Never compute new differences.
- Append `<!--src: ...-->` after each result sentence.
- Use the 0.009–0.021 optimism range from PREREG 3. The per-cell optimism values in outline 4.2 are standard − nested differences of 11.4 values; check them against 11.4 before use.

### Citation cautions

- [Kunsch1989BlockBootstrap]: block resampling only. The consistency result belongs to the jackknife (verifier correction).
- [Kim2026CIM]: the arXiv version was read; the published CVIU 2026 version was not compared.
- [Ren2021InSTD] and [Wang2019stReID] on Cho: check which Cho paper each cites before use.
- Abstract-level keys are cited only for their abstract: [Makris2004Bridging] [BarShalom2009PDAF] [Blackman2004MHT] [Holm1979] [BenjaminiHochberg1995] [Efron1987BCa] [Setdhavanich2026SpotOn] [Ryu2026SSRNWorkerCounting], among others.

---

I read the report sections that carry claims (12, 11.2–11.4, 11.8, and the summary subsections of 13–16, 17, 18, 19, 20 and 21), PREREG in full, the plan sections, the outline, the synthesis, and the verifier-correction lines of the bibliography. I did not read every bibliography entry body, the site precheck report, or the App. tables' csv files.

**Risks.**
- The per-cell selection-optimism values (outline 4.2) are differences of 11.4 values, not printed figures.
- The 150-word abstract may not hold all per-cell claims. That conflict goes back to the author.
