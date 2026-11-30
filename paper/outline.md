# Paper outline with evidence map (approved by the author 2026-11-20; decisions Q1–Q5 below)

Mode: outline-only (`paper/paper_configuration_record.md`). The author approved this outline on 2026-11-20 (Q1); drafting may
start.
Literature keys refer to `paper/lit/annotated_bibliography.md`; the reading behind each framing sentence is in
`paper/lit/literature_synthesis.md`. Report sections refer to `reports/M4_progress_20261112.md`; the verdict rules are
`PREREG_m4_test.md`; positioning, contributions and the banned list are `PLAN_next_20261116.md` sections 2, 2.1, 2.2 and 5.1.

## Working title

*How should a camera-network topology prior be used for cross-camera worker tracklet association? A controlled comparison of
additive priors and tuned hard gating on a 16-camera factory network* (plan 2: "factory" in the title, "pre-specified" not in the
title but in Section 4 with the disclosures; the title does not claim a winner).

## Evidence levels used below

- **C** confirmatory: the single pre-specified test run, verdicts produced mechanically by `reports/m4_test_verdicts_m4-v5.py` (section 12).
- **D** pre-specified, not deciding claims: 12.4 hand-off F1 (co-reported, not co-primary; robust verdicts on 30 s block BCa
  intervals, written per opponent, does not decide claims 1–3); 12.6 history curves: per-row means and link P/R/F1 (descriptive, not tested; the paired scene / job counts are T, 12.1); appendix tables 3
  (interval-type × block-length sensitivity) and 4 (boundary flags) (12.5); appendix tables 1 (per-scene × 27 rows) and 2
  (point values) (12.2, 12.5); system-level comparisons, own plain − Cho / Lin native
  scoring (12.5, co-reported only, not evidence for claim 2).
- **P** exploratory, not confirmatory, scope stated per table: pre-test tune-side controls (section 11, done before the test run
  as m4-v5 preparation, cited in PREREG 7), post hoc tune only (sections 13, 14, 15, 21) or post hoc tune + dev (sections 16–18,
  20). Each table is labelled with its own scope ("pre-test, tune only", "post hoc, tune only" or "post hoc, tune + dev"), never
  mixed with C in one table or sentence.
- **T** post hoc compilation of committed test output (section 19; the post hoc interval-type × block-length sensitivity labels, re-matched IDF1 and per-cell projection of 12.4, 12.5 and 12.7), labelled as
  such, never in a C table.
- **L** literature: a statement about prior work, bounded by the searches recorded in synthesis 0.

## Structure and word allocation (planning figure 8,000 words of main text, abstract excluded)

| # | Section | Words | Main evidence |
|---|---|---|---|
| — | Abstract (AiC limit 150 words), 1–7 keywords, 3–5 highlights | 150 | C |
| 1 | Introduction | 900 | L, C |
| 2 | Related work | 1,100 | L |
| 3 | Problem setting and the two ways of using a topology prior | 1,300 | method (sections 1, 6, 7, 10; PREREG 1) |
| 4 | Pre-specified experimental design | 1,000 | PREREG 1–7; 11.4, 11.11 |
| 5 | Confirmatory results | 1,400 | C, D |
| 6 | Exploratory analyses (pre-test tune controls; post hoc tune / tune + dev) | 800 | P |
| 7 | Construction-site study (tier 甲; placeholder until the author's steps are done) | 600 | site precheck; plan 3.3 |
| 8 | Discussion (practical reading, construction relevance, limitations) | 1,000 | C, P, L |
| 9 | Conclusion | 250 | C |
| — | Declarations: data availability, generative-AI use, CRediT (single author), funding (none), competing interests (none) | — | — |
| — | Appendices A–G | — | P (A–D); E: earlier M3 test run with dirty flag, motivation only; F: T; G: D (pre-specified appendix tables) |

Total main text 8,350 (abstract excluded), 350 over the 8,000-word planning figure in the configuration record; the overrun is cut
in drafting, first from Sections 3 and 5. The 150-word abstract limit is a known pressure point: PREREG 2 (accepted item (j)) asks
the abstract to list each claim's verdict in all four cells, with 2 and 2w side by side, and the abstract states the scope (GT
tracklet front end, values tuned on labelled scenes of the same network). Decided (Q3): the abstract lists, for every claim, the verdict in all four cells, with 2 and 2w side by side (PREREG 2, no
deviation); drafted as one compact sentence per claim naming the cells. If the 150-word limit cannot hold this, the conflict goes
back to the author before any shortening.

## 1 Introduction (900)

Purpose: say what decision a practitioner faces, what prior work leaves open, and what this study can and cannot settle.

1. **Problem (150).** Cross-camera worker association on sites and plants with many non-overlapping or partly overlapping cameras.
   A camera-network topology (which camera pairs connect, after how long) is side information that can be hand-drawn or partly
   learned from video without identity labels: the transition times for each camera pair [Lv2018TFusion] [Li2020JVTC]
   [Lin2024SelfSupCLM] (the last with camera adjacency given), or adjacency and transition times jointly [Cho2019CVIU]; in this study its use relies
   on values tuned on labelled scenes of the same network (scope sentence, item 6). Among the
   non-retracted construction-community cross-camera papers whose methods we read, one uses a topology: a building (not construction-site) study
   that applies a hand-specified binary adjacency, without transit times, as a hard candidate filter [Ryu2025EC3CameraNetwork]. The
   others use appearance only [Cheng2022WorkerReIDPPE], appearance with camera-aware thresholds and a fixed 60 s gallery
   time-to-live but no topology [Kim2026DualStageGraph], epipolar geometry as a hard filter for overlapping views
   [KonstantinouBrilakis2018MatchingAcrossViews] [Zhang2018MultiViewMatchingISARC], or fuse pose, geometry, IoU and appearance
   cues from two cameras with an unstated rule [Li2026_ISARC_HRC]; one further paper we read is single-camera only
   [Khan2024DTR]. (L; bounded: the hard-filter usage rests on one paper read in
   full; the method sections of [Ryu2026SSRNWorkerCounting], [Khan2026MessagePassing], [KimChi2020MultiCameraEarthmoving],
   [Wang2025DisjointTransport], [ZhangWu2026IdentityAwareJCEM] and [Liu2026UnifiedConstructionReID] are unread, as are those of other construction-venue
   multi-camera papers read only at abstract or title level, e.g. [Wong2022_CACAIE_ReID] [Jeon2024MPSORT]
   [Ahn2026ExcavatorMultiCamera], and further closed papers in these venues were not reachable, so the absence is conditional;
   synthesis 5 and the bibliography's construction search gaps.)
2. **Two usages (200).** Among the re-identification papers whose method we read, five fuse a learned spatio-temporal prior
   softly, as a product or Bayesian posterior [Lv2018TFusion] [Wang2019stReID] [Li2020JVTC] [Ren2021InSTD] [Wu2021MGH]; others use
   the learned prior also, or only, as a binary edge admission or gallery restriction [Zhang2023GFusion] [Kim2026CIM], or pair a soft
   learned prior with a separate hard constraint [Teng2022AuxInfo] (counts from Table 1). The AI City-era vehicle MTMC systems we read (2019-2025; sampled, not surveyed) apply a transit prior as a gate, mask or time window, alone or together with a soft term; the prior is learned
   from labelled identities [Hsu2021TCLM], set by hand, as zones with a direction and time-order conflict mask [Liu2021CrossroadZones] or as zones
   with per-direction time windows [Huang2023TransformerCLM],
   derived from road geometry and speed limits [Li2022AICity], or learned from pseudo-labelled tracklet matches
   [Lin2024SelfSupCLM] [Lin2025EASE_usage]; one benchmark baseline instead re-ranks visual matches by transit time
   [Tang2019CityFlow]; the Cho line of camera-network re-ID learns its prior
   without identity labels and also uses it as a time window [Cho2017ICCVW] [Cho2019CVIU] [ChoYoon2019PRL]. The earliest Bayesian work we read, itself on vehicles at two freeway cameras in Huang and Russell's case, treats
   transit time as a soft likelihood factor: Huang and Russell (1997) multiply a Gaussian arrival-time likelihood into the identity probability and
   assign on its negative log (read in full) [HuangRussell1997], and Pasula et al. (1999) keep it as one factor in a full posterior
   [Pasula1999IJCAI], though the sections we read do not define the 'plausible' restriction on their MCMC swap proposals. In the
   same year, Kettnaker and Zabih also multiply transition-time densities into a Bayesian score and derive a per-location time
   window from that score, which prunes only links that cannot win [KettnakerZabih1999]. Some later camera-network work we read combines a transition factor with a separately chosen window: a learned
   reappearance prior multiplied inside a fixed window [Gilbert2008CVIU], or a learned activity correlation multiplied inside a
   window scaled by the learned delay [Loy2010IJCV]; Javed et al. instead keep a Bayesian product and add a window only in their
   online version [Javed2003Disjoint]. Several recent
   systems also combine both [Lin2024SelfSupCLM] [Yao2022ZoneGateTimeDecay] [Ye2021RobustMTMC]. One paper argues, without an experiment, that
   hard spatio-temporal constraints are infeasible for people [Specker2022EUSIPCO]. (L; per-form counts from Table 1 / synthesis
   2, bounded by synthesis 0; no "usually" or "mostly" without a Table 1 count.)
3. **Gap, bounded (200).** Among the sources whose methods we could read (search bounds in synthesis 0), we found no study that
   holds the topology fixed and compares a tuned hard gate with an additive (or probabilistic) score on the same data and candidate
   sets; for found papers whose methods we could not read, or read only in a preprint version (e.g. [Lin2025ICMV_MCVT]
   [Sakaguchi2024Access] [Kokura2015PartialRelax] at abstract or title level; the published CVIU version of [Kim2026CIM]), and
   for the unresolved items listed with the search log, this is unknown. The closest comparisons each change something else at the
   same time: the soft prior sits inside the window [Dietlmeier2022TemporalConstraints]; both arms are soft [Wang2019stReID];
   a threshold is relaxed rather than a score added [Li2019DiDiSoftTime]; prior source and usage change together
   [Lin2024SelfSupCLM]; on a vehicle benchmark, re-ranking is set against gate-then-ReID baselines whose transition model and prior source also differ [Tang2019CityFlow]. Other work compares topology use with no topology [Cho2017ICCVW] [Cheng2023TNNLS_CPGCN]
   [Lin2025EASE_usage], or adds a hard gallery gate together with query merging on its own vehicle data [Kim2026CIM], or sets its learned
   topology against other or perturbed topologies over search-range (gate-width) settings [Cheng2023TNNLS_CPGCN], or compares a soft time term with none while the adjacency requirement stays hard, on synthetic persons
   only [Specker2022EUSIPCO]; none of these sets a soft arm against a hard gate on the same cue. Wording from synthesis 3 ("we found
   no same-topology comparison of a tuned gate with an additive prior", with the search bounds). Never "first", "never compared" or
   "fills a gap". (L)
4. **What we do (200).** A pre-specified controlled comparison: usage (additive prior vs tuned hard gate) × topology source
   (a learned pseudo-label topology, Cho 2019, Lin 2024 in two variants, an oracle) × camera set (cams11, cams16) × protocol (full,
   plain); the usage factor is crossed only with the learned and oracle topologies: Cho and Lin enter with additive scoring (full
   and plain) and their native scoring (plain only; Cho's native scoring is itself a hard time window), with no tuned-gate rows
   (12.2; PREREG 1). On MTMMC factory scenes [Woo2024MTMMC], GT tracklet front end, values tuned on labelled scenes of the same
   network, one frozen test run with verdict rules fixed before the run. "Pre-specified" with the third-party deposit, its date and
   the fact that it was made after the test run disclosed (deposit pending, author action, plan 5.1 items 5 and 11).
5. **Findings stated per cell (150).** The additive prior is not uniformly better than the tuned gate: per-cell verdicts including
   the counter-example cell (oracle topology, cams11, full), the not-distinguishable cell (learned topology, cams11, full) and the
   undetermined non-inferiority cells (1a cams11 plain; 2 and 2w in both cams11 cells) (C, 12.3). Contributions listed as in plan
   2.1 items 1–6 with their evidence level; item 4 stated from the 12.4 / 12.5 pre-specified co-reported verdicts only (the
   short-history hand-off numbers, k = 1 / 2 / 6, go to Appendix F labelled "post hoc compilation of committed test output"); item
   7 labelled descriptive (pre-specified, 12.6, not tested); item 8 labelled pre-test, tune only, an interpretation not a test
   (11.3, no test placebo row).
6. **Scope sentence.** All claims: GT tracklet front end, values tuned on labelled scenes of the same network, one 16-camera network.

Banned here (plan 2.2): "additive is better than gating" without cells; "gating falls below appearance" without cells; "outperforms
Cho / the competitors"; "label-free" without the tuning qualifier; "first".

## 2 Related work (1,100)

2.1 **Camera-network topology: where it comes from (300).** Bayesian lineage of appearance + transit time [HuangRussell1997]
[Pasula1999IJCAI] [KettnakerZabih1999] [Javed2003Disjoint]; correspondence-free link learning [Makris2004Bridging] (abstract)
[Tieu2005StatDep] [Gilbert2006ECCV] [Loy2010IJCV]; joint re-ID and topology inference [Cho2017ICCVW] [Cho2019CVIU]
[ChoYoon2019PRL]; learned logical topology [Cheng2023TNNLS_CPGCN]; self-supervised camera link models [Lin2024SelfSupCLM]
[Lin2025EASE_usage], while [Hsu2021TCLM] uses labelled training identities. Point: several of the papers we read learn a
transition prior without identity labels [Lv2018TFusion] [Li2020JVTC] [Cho2019CVIU] [Lin2024SelfSupCLM], so the learned topology
is a factor level here, not a contribution ("inferring adjacency" is not new either; synthesis 8 item 2).

2.2a **Same network and AI City (100).** On MTMMC: GT-derived topology graph with hard candidate elimination [Kim2026ARGOS]
(same-data use of a GT-derived topology; must be cited; whether it is the closest is open: ReWorld-Track and the 2026 TIP
language-supervised MTMC paper are unread, and the other MTMMC citers (of 17 in the OpenAlex list; GTR-Bench, Syn2RealTrack and SpotOn were read
further) were screened by title only, synthesis 0, 4 and 10); [Xie2026GTRBench] uses MTMMC identities and timestamps for vision-language
reasoning about topology; [Setdhavanich2026SpotOn] (abstract only) reports multi-camera tracking on MTMMC campus and factory with a
different front end, so its numbers are not comparable with GT-tracklet association results; [Tran2026Syn2RealTrack] uses MTMMC as
detector training data. In the AI City people-tracking papers read (2024-2026), cameras are calibrated and largely overlapping, and
"spatio-temporal constraints" mostly means world-coordinate geometry and overlap rules [Wang2024AIC8] [Tang2025AIC9]
[Tang2026AIC10]; of the team papers read, one uses a manually defined camera neighbour table as a hard merge constraint
[Cherdchusakulchai2024CVPRW_AIC]; bounded to the team papers read (synthesis 4). ReWorld-Track and the 2026 TIP paper are read before any same-data claim (synthesis 4, 10).

2.2 **How the prior is used (400).** Taxonomy table (Table 1, from the literature matrix, topology-prior entries counted
separately from geometry gates): hard gate / time window / mask; soft multiplicative or Bayesian; mixed (soft inside a gate);
learned fusion; additive. In the entries whose methods we read (synthesis 0 and 2), an additive topology or transit-time term on a similarity, distance or raw density scale (not a sum of
log-likelihoods), inside an appearance candidate set, appears only as one part of mixed systems, e.g. [Lin2024SelfSupCLM] [Lin2025EASE_usage]
[Specker2022EUSIPCO] (Specker adds a transit-time penalty to the appearance distance inside a hard adjacency set; Assari 2016 is
kept out of this list until its Eq. 12 is checked to enter the energy as a summed cost, synthesis 2; the Bayesian lineage
[HuangRussell1997] [Javed2003Disjoint] also sums a transit-time log-likelihood with appearance, with weight 1, and falls in the soft multiplicative or Bayesian class of Table 1 (Huang & Russell labelled soft multiplicative, Javed
Bayesian), not in the additive class; see 3.3); at abstract level,
[Chen2020JImagingFusion] fuses appearance with a Kalman motion tracker by linear weighting (a motion cue, not a topology prior), and
[Liu2023IoTJ_IMPMCT] fuses a GIS-derived entrance-topology weight matrix with appearance in an unstated form; neither method was
read. In the AI City people-tracking papers read, additive fusion concerns geometry, not topology [Kim2024CVPRW_CSR]
[Xie2024CVPRW_AIC]. Partial comparisons and their confounds (paragraph 3 of the introduction, expanded, as a small table);
strict-vs-relaxed constraints [Kokura2015PartialRelax] (abstract) [Kawanishi2017CVPRW_TrajEnsemble] (abstract); an untested "gate
to avoid tuning" rationale for an appearance gate [Lee2025ICCVW_AIC]. Among the early works we read, at least two kinds of gate: lossless score-derived pruning [KettnakerZabih1999] vs a
window with a prior inside it, fixed [Gilbert2008CVIU] or scaled by a learned delay [Loy2010IJCV]; our tuned gate is the
second kind (a topology window with a transit-time prior inside it, α·cos + (1−α)·Aff_st), so in Table 1 our own gate arm falls in
the mixed class and the comparison is a tuned window with a time term inside it versus an additive prior. Classical analogue: hard (single best hypothesis) vs soft (MMSE-weighted) association decisions [BarShalom2009PDAF];
MHT, which its abstract describes as the generally accepted preferred data-association method over the single-hypothesis
approach [Blackman2004MHT] (both abstract only). Mapping our tuned α gate
to a hard decision and the additive λ prior to soft weighting is our own reading; no validation-gate statement is cited unless a
body is read. Sum vs product rule [Kittler1998Combining]: background only, hedged (synthesis 6).

2.3 **Construction multi-camera work (200).** Appearance-only worker association [Cheng2022WorkerReIDPPE]; appearance with a
fixed gallery time-to-live and same/cross-camera thresholds, no topology [Kim2026DualStageGraph]; hand-specified binary adjacency
used as a hard filter in a people-counting study of a building (not a construction site) published at a construction-computing
venue [Ryu2025EC3CameraNetwork]; overlapping-view epipolar matching as a hard filter
[KonstantinouBrilakis2018MatchingAcrossViews] [Zhang2018MultiViewMatchingISARC]; two-camera cue fusion with an unstated rule
(overlap inferred, not stated) [Li2026_ISARC_HRC]; inter-camera connectivity modelling on sites, which among the non-retracted texts we found and could access
(synthesis 0 bounds) is named only in an abstract [Ryu2026SSRNWorkerCounting]; disjoint-camera equipment papers [KimChi2020MultiCameraEarthmoving] [Wang2025DisjointTransport] and a
multi-camera worker paper whose camera overlap is unknown [Khan2026MessagePassing], all with unread methods. Safe wording from
synthesis 5. [Hwang2025FSCEMultiVisionRetracted] is retracted and is not cited as evidence. The construction studies whose evaluation
data we read mostly use recordings their authors made; [Cheng2022WorkerReIDPPE] and [Kim2026DualStageGraph] also report public
re-ID sets (RAID, AG-ReID.v2), and [Li2026_ISARC_HRC] uses only simulated (Unity) video (synthesis 5); Section 7 adds a study on
our own site (plan 5.1 item 1).

2.4 **Evaluation practice (100).** Tuning-selection bias [Varma2006NestedCV] [Cawley2010SelectionBias]; variance-aware comparison
[Bouthillier2021Variance] [Dror2018Significance]; pre-registration in ML [Bertinetto2021PreregPreface] [Hofman2023PreregPredictive];
non-inferiority reporting [Piaggio2012CONSORTNI]; practical equivalence [Benavoli2017TimeForChange]; tuning-budget comparability (our budgets are unequal; disclosed in 4.2)
[Melis2018State] [Lucic2018GANs] [Dodge2019ShowYourWork] and test-feedback inflation [Musgrave2020RealityCheck] (worded as in
synthesis 7, not "rankings flip").

## 3 Problem setting and the two usages (1,300)

3.1 Task and front end (200): GT tracklets per camera (no detection error; the PREREG 7 limitation wording kept; a person has 1.64–1.87 GT segments per camera on average on the tune scenes (s01 within the range; post hoc,
report 16.2)). Association into global identities: under plain, cross-camera pairs
only; under full (main protocol), also same-camera re-entry pairs (on the GT front end 59% / 37% of links for A01 and 67% / 31% for ours, cams11 / cams16; post hoc, tune means, report 16.3).
IDF1 by one global one-to-one match [Ristani2016IDF1]; Ristani's Eq. 12 decomposition is not used to read IDF1 differences as pure
cross-camera effects (under full, differences include within-camera relinking; synthesis 7); all cameras of a scene pooled into one identity space before the match,
computed by `src/cnt/evaluate.py`, stated as our definition (TrackEval matches within each sequence [TrackEval2020]).
3.2 Appearance baseline A01 and its candidate set (250): OSNet-AIN features trained on MSMT17 [Zhou2022OSNetAIN] [Wei2018MSMT17];
candidate rule (b starts after a ends; full protocol also admits b starting after a starts); min_score threshold; disclose the
first-frame truncation effect (PREREG 7).
3.3 Additive prior (250): s + λ·prior inside the A01 candidate set; operational definition, including the scale of the prior term
(log or raw): an additive log-scale term is related to the product of probabilities used in the Bayesian lineage, which sums
log-probabilities with weight 1 [HuangRussell1997] [KettnakerZabih1999]; it equals a (tempered, for λ ≠ 1) product only if the
appearance term is a log-likelihood, which a cosine similarity is not (our observation); an additive raw-scale term is not a product; it resembles the sum rule of [Kittler1998Combining]
only in form, since that rule combines posterior probabilities over the same classes, which an appearance similarity and a
topology prior are not (our observation, not a claim of the cited papers; background only, as in 2.2); relation to the product family (2.2).
3.4 Tuned hard gate (200): remove pairs outside the topology's windows; inside them score α·cos + (1−α)·Aff_st
(`src/cnt/assoc.py` scores); α and min_score tuned jointly (11.2; selected α 0.8–0.95, grid includes α = 1, appearance only inside
the window); describe the arm as a hard window with a small time term inside it, not as a pure filter; untuned α = 0.6 gate
as the thesis instance (A05, cited with the dirty-flag disclosure, plan 5.1 item 6), motivation phrased as "gating is sensitive to
topology and tuning values" (plan 5.1 item 8).
3.5 Topology sources (300): learned pseudo-label EM topology (sections 7, 10); Cho 2019 re-implemented (section 1; values the paper
does not give were tuned, 2; bin width not given, 1.0 s and 3 s rows, 11.9–11.10); Lin 2024 self-supervised CLM (section 6; `all`
and `gt` adjacency, the latter uses GT adjacency); oracle from GT identities. Usage is crossed only with the learned and oracle
topologies (see 1 item 4). Cho's native scoring is itself a time window [Cho2019CVIU]; described as limiting the gallery search
range by later work from Cho's group [Kim2026CIM] and as a time threshold by independent work (which Cho paper it cites is not
recorded; check before use) [Ren2021InSTD].
3.6 Protocols full / plain (100).

## 4 Pre-specified experimental design (1,000)

4.1 Data and splits (200): MTMMC factory, 16 cameras, 23 fps [Woo2024MTMMC]; tune s10 s11 s13 s16 s18 s20, dev s01, test s14 s17 s19;
cams11 is a subset of cams16. Licence statement pending (plan 5.1 item 11). Factor design as in 1 item 4 (usage crossed only with
learned and oracle topologies).
4.2 Tuning (250): all values on labelled tune scenes by IDF1; selection families and their asymmetry (ours: 1056 cells full / 297
plain; opponents' bonus rows: 110 cells, Cho wide-bin rows 35 cells; PREREG 7); gate versus additive on the same topology: tuned gate α × min_score 140 cells
(11.2), additive λ × min_score 100 cells (11.4), so the gate has the larger family on the oracle topology (including the
counter-example cell) and the additive row the larger family on the learned topology; all budgets reported; measured selection optimism of ours (standard − nested, tune IDF1): 0.021 / 0.009 in the full cells (cams11 /
cams16), 0.008 / 0.000 in the plain cells (11.4);
frozen config 4a3f458.
4.3 Verdict rules (300): robust and non-inferiority verdicts, δ = 0.010 and where it comes from; 30 s within-scene block bootstrap,
BCa, B = 1000; per-cell claims; 2 and 2w side by side; no multiplicity correction (stated; per-comparison intervals). Sources:
[Piaggio2012CONSORTNI], block bootstrap [Kunsch1989BlockBootstrap], BCa [Efron1987BCa]; few-cluster caveat
[CameronGelbachMiller2008] [MacKinnonWebb2017Wildly]: three test scenes, so no scene-level inference is claimed; multiplicity
sources for the "no correction" statement [Holm1979] [BenjaminiHochberg1995].
4.4 Disclosures (250): "pre-specified" + third-party deposit of confirmation commit b8ebe1d and the PREREG sha256, made after the
test run (deposit pending, author action, plan 5.1 items 5 and 11; deposit date to be filled in); test not fully blind (PREREG 7: five rows known; 1b direction seen via A05–A07; full protocol switches (same-camera re-entry, overlap hand-off)
added in M3 after the M3 v5 test tables; the bonus scoring idea arose after those results; earlier uses of test scenes, all
before any association method ran: one GT cleaning v3 rule from an s17 annotation error, the cams11 camera choice from s01/s14
overlap statistics (checked on all 10 scenes), M2 evaluator bounds run on the three test scenes); hand-off F1 definition and why
it is co-reported; one disclosed deviation from the PREREG writing rules: claim 1 is stated as per-cell verdicts only, without the
pre-specified qualifier 'when the topology is incomplete' (PREREG 4; PREREG 5 says to keep it when 1c is not 'higher' in some
cell or the tuned gate beats the additive prior, both of which happened in cams11 full, 12.3); it is dropped because it was never
tested (history length is not topology completeness; the section 15 dose-response is post hoc and tune only; plan 2.2, 5.1 item
7); this removes a generalisation and adds none, and every cell verdict is unchanged. (The abstract follows PREREG 2, Q3.)

## 5 Confirmatory results (1,400) — evidence C unless marked; scope of every claim: GT tracklet front end, values tuned on labelled scenes of the same network

| Claim (plan 2.1) | Source | Table / figure |
|---|---|---|
| Main table: IDF1, IDP, IDR, hand-off P/R/F1, all rows | 12.2 | Table 3 |
| Item 2: learned topology + additive vs A01 (1a non-inferiority, robust); tuned gate vs A01 (1b) side by side | 12.3 | Table 4, Fig. 3 |
| Item 3: additive vs tuned gate per cell, learned and oracle topology; the counter-example cell in text and abstract | 12.3 | Table 4, Fig. 3 |
| Item 5: topology source, 2 and 2w side by side, Lin gt flagged; "undetermined" never "on par" | 12.3 | Table 4 |
| Item 6: oracle + additive as upper bound in the three cells where 3b is "lower" | 12.3 | Table 4 |
| Item 4 (D): hand-off F1 trade-off (co-reported, does not decide claims; 30 s block BCa verdicts only, the 12.4 interval sensitivity is post hoc, App. F) | 12.4, 12.5 | Table 3, Fig. 3 panel b |
| Item 7 (D): per-row IDF1 means per k (k = 1, 2, 4, 6) and link P/R/F1 per k, all four cells (pre-specified, PREREG 6); the plotted differences (tuned gate − A01, ours − A01, ours − tuned gate) are differences of those per-row means; the positive-scene / positive-job counts come from the paired log of m4_history_pairs.py, run after the raw-output commit and not in the PREREG 8 command list (12.1), and are T (caption marked post hoc or Appendix F); values frozen at the full-history choice, not reselected per k, so how much of the difference comes from the values is not separated; descriptive, not tested; history length ≠ topology completeness | 12.6 | Fig. 4 |
| Interval-type × block-length sensitivity of each comparison a claim uses, under that claim's verdict type (appendix table 3), and boundary flags (appendix table 4), both pre-specified (D); the per-cell projection of claim labels is post hoc (App. F, T) | 12.5 | App. G (appendix tables 3, 4) |
| Appendix tables 1 (per-scene × 27 rows: IDF1, IDP, IDR, hand-off P/R/F1, true hand-off pairs) and 2 (opponent + bonus − A01 incl. Cho wide bins, α = 0.6 gate − A01; point values only), pre-specified (D) | 12.2, 12.5 | App. G |
| System-level comparisons (own plain vs Cho/Lin native scoring; pre-specified, not evidence for claim 2, PREREG 3–4) (D) in the secondary table only, hand-off reversal beside it | 12.5 | App. G |

Post hoc material referred to from Section 5 by a one-line pointer only, never in a C table: the post hoc sensitivity labels
(interval-type × block-length sensitivity of the robust verdicts of the non-inferiority comparisons and of hand-off F1,
re-matched IDF1, per-cell projection; 12.4, 12.5, 12.7; the 30 s block BCa robust verdicts themselves are C and stay in Table 4) and the job-level and
hand-off F1-by-k curves (19.3), all in Appendix F (T).

Fig. 3 is a CONSORT-style forest plot of the confirmatory differences with the −0.010 margin drawn [Piaggio2012CONSORTNI].

## 6 Exploratory analyses (pre-test tune controls; post hoc tune / tune + dev) (800) — evidence P, separate tables; scope of every claim: GT tracklet front end, reference values tuned on labelled tune
scenes of the same network

| Analysis | Source | Scope | Placement (plan 5.1, or the author's 2026-11-20 decisions Q1–Q2) |
|---|---|---|---|
| Placebo (shuffled topology) | 11.3 | pre-test, tune | text, one sentence (no test placebo row) (approved, Q1) |
| Sensitivity to mis-set values, same-threshold control | 13 | post hoc, tune | text + Table 5 (approved, Q1) |
| Symmetric selection 2 × 2 | 14 | post hoc, tune | Appendix A; motivation "gating is sensitive to topology and tuning" |
| Completeness manipulation (dose–response on the oracle topology) | 15 | post hoc, tune | Fig. 5; text says only that the gap moves toward the additive prior under uniform random edge deletion, with the cams11 full "rare edges first" exception; no "incomplete topology" qualifier |
| Clock offsets ±2 s | 11.8 | pre-test, tune | text paragraph + Appendix C (decided, Q2) |
| Clock offsets ±5 to ±25 s, drift, persistent offsets | 21 | post hoc, tune | with 11.8 in the same paragraph + Appendix C (decided, Q2) |
| Lin open-value sensitivity | 20 | post hoc, tune + dev | text sentence + Appendix D (decided, Q2) |

Section 19 (per-scene and leave-one-scene-out compilation of the committed test output) is not in Section 6: it goes to Appendix
F, labelled "post hoc compilation of committed test output".

## 7 Construction-site study (600) — tier 甲, placeholder (decided, Q4: kept as a placeholder and written last)

Planned content (plan 3.3, 5.1 item 1): timestamp audit of the NVR channels; topology inference that reads no identity labels on 7
cameras, with values set by an identity-free rule fixed before scoring (plan 3.3 step 3; no such rule exists yet, plan 2.2), scored
against the author's hand-drawn adjacency (edge P / R / F1); the minimal identity evidence (pairs where the prior and
appearance-only associations disagree, judged by the author). Blocked on: the author's adjacency sketch and clock offsets (plan 3.3
step 2; the author will supply them, Q4). Permissions (Q5): the owner has granted full usage permission; raw video is released
only after face de-identification. The precheck counts (`reports/construction_videos/video_inventory_20261108.md` section 9) are
low, so this section may shrink; how much of the benchmark is merged is still to be decided.

## 8 Discussion (1,000)

8.1 Practical reading (300): only the half-rule in plan 2.1 with both qualifiers (labelled tuning on the same network, same front
end): "where the topology is learned and IDF1 is the target, the additive prior is the default with more evidence on this network";
under the main setting only cams16 is confirmatory; in cams11 full the two usages are not distinguishable (1c, −0.005 [−0.020,
+0.010], 1/3; 12.3); one counter-example cell, which is a boundary observation, not a rule ("use gating when the topology is
complete" is banned).
8.2 Construction relevance (250): [Ryu2025EC3CameraNetwork] (a building study in a construction-computing venue) uses a
hand-specified binary camera adjacency as a hard candidate filter. Like our gate arm, it removes candidate pairs outside the
topology. Unlike it, it has no transit times, no topology score inside the filter (our gate scores α·cos + (1−α)·Aff_st inside the
window, tuned α 0.8–0.95; report 11.2) and its adjacency is hand-designed (binary, 0/1) rather than a tuned window (it matches with a cosine-similarity
threshold whose selection our reading does not record), and its topology comes from a floor plan rather than being learned or
taken from an oracle; whether site deployments use the same design is not established. Say what the per-cell results (GT tracklet front end, values tuned on labelled scenes of the same network) do and do not
imply for such deployments, given these differences and that a site has neither labelled tuning scenes nor a GT front end (plan
5.1 items 2-3; limitation in 8.4); the site section's role.
8.3 Relation to prior partial comparisons (150; scope: GT tracklet front end, values tuned on labelled scenes of the same network): the counter-example cell qualifies the argument that hard constraints are
infeasible for people [Specker2022EUSIPCO], an argument made without an experiment. The cells where the additive prior has the
higher IDF1 than the tuned gate (1c in three cells, oracle reference row in three; 12.3) are reported next to, not as support for,
the argument that unsmoothed suppression of rare transitions lowers recall [Wang2019stReID] (an unsmoothed vs smoothed product, not
a gate) and bounded soft priors that keep a floor [Ren2021InSTD]: our front end cannot separate recall from precision (IDP = IDR;
12.2), and in five of these six cells the hand-off F1 favours the tuned gate (one not distinguishable; 12.4), so these cells are
not evidence for that mechanism. The learned-topology cams11 full cell does not distinguish the two usages. No causal reading.
Fusion theory [Kittler1998Combining] only as hedged background.
8.4 Limitations (300), each with its source: GT tracklet front end (16 as limitation: side-by-side table and the 8-contrast switch list, post hoc; 17, 18 at most one appendix row; Appendix B);
values tuned on labelled scenes, no value rule that reads no identities (13; plan 5.1 item 3); one network, three test scenes,
cams11 ⊂ cams16; test not fully blind (4.4; PREREG 7); tuning-family asymmetry (PREREG 7; item 6 of plan 3.2 if done); no multiplicity
correction; few scenes for a scene-level bootstrap; clock synchronisation not measured (11.8, 21); MTMMC licence; small absolute
margins (12.2).

## 9 Conclusion (250)

Per-cell restatement of items 2, 3, 5, 6 with the scope sentence, 2 and 2w side by side (PREREG 2); no general rule; what a site
needs before adopting either usage.

## Declarations

Data availability (Elsevier Option C): MTMMC under its own licence; code and frozen configs in the repository; site data
(decided, Q5): the raw site video is released after face de-identification, together with the annotations; the owner has granted
full usage permission (author, 2026-11-20). ReID features computed from the raw (not de-identified) video stay local and are not
released. Worker consent / ethics-approval wording is still to be confirmed with the author (Q5 follow-up). Generative-AI declaration (AiC requires the section before
the references). CRediT: single author. Funding: none. Competing interests: none.

## Figures and tables

| ID | Content | Evidence | Source |
|---|---|---|---|
| Fig. 1 | Pipeline: front end → A01 candidate set → usage arm (additive / gate) × topology source | method | sections 1, 6, 7 |
| Fig. 2 | Camera sets cams11 / cams16 as an abstract graph (no video frames) | method | MTMMC metadata |
| Table 1 | Related work: prior source × usage × compared hard vs soft (topology-prior rows counted separately; retracted entry removed) | L | literature matrix |
| Table 2 | Factor design and the 27 rows per camera set; usage crossed with topology only for learned and oracle (Cho / Lin: additive full + plain, native plain only, no gate rows) | method | PREREG 1 |
| Table 3 | Main table (GT tracklet front end, values tuned on labelled scenes of the same network) | C | 12.2 |
| Table 4 | Per-cell verdicts, 2 and 2w side by side (GT tracklet front end, values tuned on labelled scenes of the same network) | C | 12.3 |
| Fig. 3 | Forest plot with the non-inferiority margin (GT tracklet front end, values tuned on labelled scenes of the same network) | C (panel b: D) | 12.3, 12.4 |
| Fig. 4 | History-length curves: tuned gate − A01, ours − A01 and ours − tuned gate per k (GT tracklet front end, values tuned on labelled scenes of the same network) | D | 12.6 |
| Table 5 | Post hoc, tune only: sensitivity to mis-set values, same-threshold control (GT tracklet front end; reference points tuned on labelled tune scenes of the same network) | P | 13 |
| Fig. 5 | Completeness dose–response (post hoc, tune only; GT tracklet front end; reference values tuned on labelled tune scenes of the same network) | P | 15 |
| App. A | Symmetric selection 2 × 2 (post hoc, tune only; GT tracklet front end; reference values tuned on labelled tune scenes of the same network) | P | 14 |
| App. B | Predicted front end: YOLO11l + ByteTrack, detector and tracker untuned (post hoc, tune + dev; rule F keeps the reference values tuned on labelled tune scenes of the same network with the GT tracklet front end; R1 reselects only the threshold and R2 jointly (λ or α, threshold) on four rows (EM and oracle topologies), both on the labelled tune scenes with the predicted front end, nested leave-one-out; side by side with the GT tracklet front end, together with the list of the 8 frozen-value (rule F) contrasts that changed from 'greater' to 'smaller' (post hoc; all 8 among the 15 contrasts where the additive row's frozen threshold is one step higher; after threshold reselection (R1) the 6 for our row become 'not distinguishable', the 2 oracle-additive − A01 plain ones stay 'smaller'; not read as the prior being harmful; report 16.4–16.5); reported as a limitation; 17 and 18 at most one row each) | P | 16–18 |
| App. C | Clock perturbation (pre-test ±2 s, 11.8; post hoc extension, 21; tune only; GT tracklet front end; reference values tuned on labelled tune scenes of the same network) | P | 11.8, 21 |
| App. D | Lin open-value sensitivity (post hoc, tune + dev; GT tracklet front end; reference values tuned on labelled tune scenes of the same network) | P | 20 |
| App. E | A05 with dirty flag (earlier M3 test run on s14/s17/s19, motivation only, not C or P; GT tracklet front end; another inferred topology with untuned α = 0.6, so the tuning qualifier of the other rows does not apply; its 1b direction was seen before the pre-specified test, PREREG 7) | — | M3 |
| App. F | Post hoc compilation of committed test output: per-scene and leave-one-scene-out; job-level and hand-off F1-by-k curves; post hoc sensitivity labels (GT tracklet front end, values tuned on labelled scenes of the same network; separate from appendix table 1 in App. G) | T | 19, 12.4, 12.5, 12.7 |
| App. G | Pre-specified appendix tables (PREREG 2 (1)–(4)) and the system-level comparisons (own plain − Cho/Lin native scoring, co-reported only, not evidence for claim 2) with the hand-off reversal beside them (GT tracklet front end, values tuned on labelled scenes of the same network) | D | 12.2, 12.5 |

## Author decisions at this checkpoint (2026-11-20)

- Q1 Structure and word allocation: approved.
- Q2 Clock material (pre-test 11.8 and post hoc 21) in one text paragraph in Section 6 with Appendix C; section 20 as one sentence
  with Appendix D: approved as proposed.
- Q3 Abstract: every claim with its verdict in all four cells (2 and 2w side by side), as PREREG 2 requires.
- Q4 Site section: kept as a placeholder and written last; the author will draw the 7-camera adjacency sketch and supply the clock
  offsets (plan 3.3 step 2).
- Q5 Site data: released. Raw video after face de-identification, plus the annotations; the owner has granted full usage
  permission. Follow-up for the author: worker consent / ethics-approval status for the declaration.
- Still open, for information: the construction framing rests on one non-retracted paper read in full, a building study; PDFs of
  [Khan2026MessagePassing], [Ryu2026SSRNWorkerCounting], [KimChi2020MultiCameraEarthmoving], [ZhangWu2026IdentityAwareJCEM],
  [Wang2025DisjointTransport] and [Liu2026UnifiedConstructionReID] would let Section 2.3 say more (synthesis 10). The third-party
  deposit (b8ebe1d hash + PREREG sha256, e.g. OSF / Zenodo) is still to be done by the author; Sections 1 item 4 and 4.4 cite its
  date and that it post-dates the test run.
