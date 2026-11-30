# Literature synthesis for the AiC paper (hand-written, 2026-11-20)

Every `[Key]` below is an entry of `paper/lit/annotated_bibliography.md` (generated; the generator's self-check fails if a key cited
here is missing). Read scope matters: a statement about a paper's method rests only on entries read at `full` or `sections`
scope; abstract- or title-level entries are cited only for what their abstract or record says, and are marked "(abstract)" or
"(title)". Verifier corrections in the bibliography take precedence over the reader text they correct.

## 0 Search strategy and its bounds

Two passes, each with independent readers and one verifier per reader (all entries checked; none dropped).

- Pass 1 (five themes): spatio-temporal re-ID fusion, camera-topology learning, construction multi-camera tracking, evaluation
  methods, and an explicit search for hard-vs-soft comparisons, plus a completeness critic.
- Pass 2 (three themes, closing the critic's gaps): AI City Challenge 2024-2026 multi-camera people tracking; forward citation
  chaining on OpenAlex from Cho 2019 (63 citers, all screened by title), Lin 2024 (8), Hsu 2021 TCLM (first 79 of 80) and MTMMC
  (17), with a second hop from Kokura 2014, Jiang 2018, Cho 2017 and Specker 2022; construction re-reads; method background
  (classical gating, classifier combination, tuning parity, few-cluster inference, multiplicity, metric tooling).
- Not covered or blocked: DBLP keyword search (bot check); Semantic Scholar search-endpoint queries mostly blocked by HTTP 429 (2 of about 17
  planned queries ran: 2 of 9 in the hard-vs-soft theme, while the st_reid theme's 4 keyword searches and the topology theme's
  4 title searches all returned 429; the top results of the two that ran were scanned by title); arXiv API keyword search was
  partial (the st_reid theme's queries and one id_list batch returned HTTP 429, while about 27 abstract-field queries in the
  topology and hard-vs-soft themes ran, as did pass-2 title lookups); no Google Scholar, IEEE Xplore, ACM DL, Springer or ScienceDirect search, and no ASCE Library or Wiley site search;
  main-conference proceedings (CVPR, ICCV, ECCV, AAAI, ACM MM) not searched directly, so 2023-2026 coverage outside AI City rests
  on Crossref and web keyword search, those arXiv abstract-field queries, the two Semantic Scholar keyword queries that ran, the pass-1 Semantic Scholar citer lists of st-ReID and
  TFusion (title-filtered) and the pass-2 OpenAlex citation chains; method-level papers read in their arXiv versions (e.g. Kim
  2026 CIM, Cho & Yoon 2019 PRL, Lin 2024) were not compared with their published versions; MTMC, multi-camera surveillance and spatio-temporal re-ID surveys found but not read (an IJCA 2021 review, an Algorithms
  2026 systematic review, arXiv 2510.09731, the spatio-temporal re-ID survey arXiv 2102.09744, and Wang 2013 PRL 34(1), seen
  by title only); AI City 2019-2023 workshop papers selected by title
  (multi-camera / MTMC / spatio-temporal) before scanning;
  closed Elsevier, ASCE, IEEE, SPIE, Springer, ACM, MDPI and T&F method sections (ScienceDirect not reachable from this session),
  so those papers are characterised from abstracts or titles; AI City 2019-2023 papers read by keyword-guided extraction of method
  and ablation passages, so a hard-vs-soft row phrased in unusual terms could be missed; of AI City 2024-2025 Track 1 papers, OCMCTrack (2024) and four
  2025 papers (MCBLT, VGCRTrack, Vu-Minh 2025, DepthTrack) were keyword-scanned only, and the four 2025 papers are not entries; citers of st-ReID and TFusion read only
  when on arXiv; person-domain MTMC trackers with topology or transition priors from the DukeMTMC era (2016-2019) onward, beyond the pass-2
  citation chains from Cho 2017/2019 and Jiang 2018 (e.g. Bayes-filter integration, arXiv 1705.04608, seen in search results only), pre-2015 camera-network work beyond the pass-2 method background, and
  2008-2016 strict-vs-relaxed constraint work not searched systematically; AI City 2026 Track 1 papers other than one; citers
  screened by title only; non-English construction venues except one Korean proceedings search; construction conference
  proceedings (ISARC, EC3, ICCEPM, ASCE CRC/i3CE) not searched systematically, only reached through other searches; forward citation chaining from construction papers only once, in pass 1 on Semantic Scholar, from Cheng 2022, Khan
  2026, Wang 2025, Kim 2026 and ConstrID (citers filtered by title keywords, 40 citing titles); later calls were rate-limited, so
  there was no chaining from Ryu 2025 EC3 or Kim & Chi 2020 and no second hop; factory or warehouse worker MTMC outside AEC venues
  reached only through generic OpenAlex queries; Hsu et al.'s self-supervised CLM (Lin 2024 ref [18]) not located, and STCP, RASTF
  and TCUL not resolved.

Any absence claim in the paper ("we found no ...") must carry these bounds, in a footnote or in Section 2.

## 1 Where camera-network topology comes from

- In the earliest camera-network work we read, appearance and transit time were already combined probabilistically: a product of independent models minimised as a
  negative log in an assignment [HuangRussell1997], Bayesian camera-network surveillance with time windows derived from the same
  product [KettnakerZabih1999], and probabilistic identity reasoning across sensors [Pasula1999IJCAI]; disjoint-camera tracking
  learned the inter-camera space-time density from correspondences [Javed2003Disjoint].
- Correspondence-free link learning followed [Makris2004Bridging] (abstract) [Tieu2005StatDep] [Gilbert2006ECCV] [Loy2010IJCV].
- Joint re-ID and topology inference without identity labels [Cho2017ICCVW] [Cho2019CVIU] [ChoYoon2019PRL]; learned logical
  topology with a graph network [Cheng2023TNNLS_CPGCN]; self-supervised camera link models for vehicles [Lin2024SelfSupCLM]
  [Lin2025EASE_usage], while [Hsu2021TCLM] trains its link model with labelled identities.
- Transition-time priors learned from pseudo-labels recur in the spatio-temporal unsupervised re-ID papers we read (2018-2022)
  [Lv2018TFusion] [Li2020JVTC] [Wu2021MGH] [Teng2022AuxInfo]; all four fuse the prior softly; [Teng2022AuxInfo] additionally applies a separate hard time-overlap
  (cannot-link) rule, which is a different cue. Not "routine" or "standard": how common this is was not searched (plan 3.4).
- On the same data, ARGOS builds a spatio-temporal topology graph of the MTMMC factory network from tracking ground truth with
  human verification and uses it to eliminate candidates [Kim2026ARGOS].

Consequence for the paper: learning a topology without identity labels is not new, and neither is inferring adjacency. The
learned topology is one factor level of the design, not a contribution.

## 2 How the prior is used: taxonomy

Among the 55 bibliography entries whose method was read (full or sections) and whose use is classifiable (fusion form not
not_applicable), the reader-assigned forms are 20 hard gate, 19 mixed, 6 soft multiplicative, 3 Bayesian or probabilistic, 2 soft
additive, 1 learned fusion, 3 none and 1 unknown (counts from the generated matrix after verifier corrections). These forms
classify how any spatio-temporal or geometric cue is used, not only a topology prior: "hard gate" includes gates on calibrated or
world-coordinate geometry and a gallery time-to-live (e.g. [KonstantinouBrilakis2018MatchingAcrossViews] [Yang2024CVPRW_AIC]
[Lee2025ICCVW_AIC] [Kim2026DualStageGraph]), and "none" covers entries with no prior. One retracted entry is included in "hard
gate". Table 1 removes it and counts topology-prior entries separately. The classes:

- **Hard gate, mask or time window.** Vehicle MTMC [Hsu2020TrafficAware] [Hsu2021TCLM] [Liu2021CrossroadZones]
  [Huang2023TransformerCLM] (windows hand fine-tuned per camera pair); camera-network re-ID [Cho2017ICCVW] [Cho2019CVIU]
  [ChoYoon2019PRL]; same-data candidate elimination [Kim2026ARGOS]; a construction-computing venue, building people counting (not a
  construction site) [Ryu2025EC3CameraNetwork].
- **Soft multiplicative or Bayesian.** [HuangRussell1997] [Lv2018TFusion] [Wang2019stReID] [Li2020JVTC] [Ren2021InSTD]
  [Wu2021MGH] [Xie2021TASTR].
- **Mixed (a soft term inside a gate, or both side by side).** [KettnakerZabih1999] [Gilbert2006ECCV] [Gilbert2008CVIU]
  [Loy2010IJCV] [Assari2016arXiv_PSE] [Ye2021RobustMTMC] [Yao2022ZoneGateTimeDecay] [Specker2022EUSIPCO]
  [Lin2024SelfSupCLM] [Lin2025EASE_usage] [Cheng2023TNNLS_CPGCN] [Tran2024CVPRW_AIC] [Kim2026CIM].
- **Additive.** In the read entries, additive fusion of a spatial cue appears in AI City people tracking, but the cue is geometry,
  not a topology prior [Kim2024CVPRW_CSR] [Xie2024CVPRW_AIC]. An additive topology term on a similarity, distance or raw density scale (not a weight-1 sum of log-likelihoods, which is counted in the soft multiplicative or Bayesian class) inside an appearance candidate set was found only as one part of mixed systems, e.g. [Lin2024SelfSupCLM] [Lin2025EASE_usage] [Specker2022EUSIPCO]. Specker is for
  persons: it adds a transit-time penalty to the appearance distance among hard-adjacency predecessors, evaluated only on
  synthetic MTA and removed for CityFlow. Assari et al. [Assari2016arXiv_PSE] also put a learned gate-to-gate travel-time cost
  beside appearance in a two-camera energy (listed with the linear terms), but hypotheses are pruned by time limits and the paper
  itself calls travel times hard constraints; until Eq. 12 is checked to enter as a summed cost, it is kept out of the additive
  examples (as in outline 2.2). Separately, one abstract-level linear-weighted fusion of appearance with a Kalman-filter motion
  tracker (a motion cue, not a camera-transition prior) [Chen2020JImagingFusion] (abstract). Also at abstract level only,
  [Liu2023IoTJ_IMPMCT] fuses a GIS-derived entrance-topology "spatiotemporal constraint weight matrix" with appearance; the form
  of the fusion is not stated (abstract), so it is a candidate soft-use example to verify, not an additive one.
- Cho's native scoring is itself a time window [Cho2019CVIU]. Later work with Y.-J. Cho (first author of Cho 2019) as senior
  author says Cho et al. used the topology only to limit the gallery search range [Kim2026CIM]; independent work calls Cho et al.'s temporal
  constraint a time threshold (which Cho paper it cites is not recorded; check before use) [Ren2021InSTD]; st-ReID's related work calls Cho et al.'s topology use a constraint that eliminates irrelevant
  gallery images (per a verifier note; check which Cho paper it cites before use) [Wang2019stReID]. [Ren2021InSTD] and
  [Wang2019stReID] are independent of Cho's group; [Kim2026CIM] is not.

Note on the score form: an additive term λ·log p corresponds to a product of probabilities only when the appearance term is
also a log-likelihood, and with λ ≠ 1 it is a tempered product (p^λ). The Bayesian lineage [HuangRussell1997] [KettnakerZabih1999]
sums log-probabilities with weight 1. With our cosine appearance score, an additive log-scale prior is related to that product form
but not identical to it (our observation); an additive term on a raw density or similarity scale is not a product in any sense.
The paper must say which scale its prior uses (section 3.3 of the outline). Note also that our gate arm keeps only the pairs inside the topology window and scores them α·cos + (1−α)·Aff_st, with α tuned (selected 0.8–0.95, report 11.2; `src/cnt/assoc.py`), so the
gate arm is itself a window with a prior inside it; the comparison is a tuned window with a time term inside it versus an additive
prior inside the appearance candidate set.

## 3 Hard vs soft: what has been compared

Among the sources whose methods we could read (section 0 bounds), none holds the topology fixed and compares a tuned hard gate
with an additive or probabilistic score of the same prior on the same data and candidate sets; for found items whose methods we
could not read, or read only in a preprint version, this is unknown. That set includes those listed below, the other abstract- or title-level entries in the
bibliography matrix (e.g. [Li2024CameraTopologyGraphVReID] [Raj2022STARDAC] [Lee2018TCSVT] [Cheng2021ICME_CPGCN]) and the items
in the bibliography's "Unresolved items and coverage gaps" section, among them generic-title citers screened by title only. The closest comparisons each change something
else:

| Study | What is compared | Confound |
|---|---|---|
| [Dietlmeier2022TemporalConstraints] | soft temporal prior vs hard window | the soft prior sits inside the hard 0-30 min window |
| [Wang2019stReID] | raw product vs logistic smoothing | both arms are soft (86.9 vs 94.0 rank-1) |
| [Li2019DiDiSoftTime] | strict vs relaxed time threshold | threshold relaxation, not an added score (+1.39 IDF1) |
| [Tang2019CityFlow] Sec. 4.3, 5.3, Table 9 | re-ranking by time/distance ratios (PROVID, soft) vs transition model first, then ReID only on confident pairs (2WGMMF, FVS; gate-like), same BA ReID and TC tracker | prior source and transition model change with usage; no per-method tuning is described in the sections we read (Sec. 4.3, 5.3; our reading); vehicles (40.6 vs 44.1 / 46.3 IDF1) |
| [Lin2024SelfSupCLM] Sec. 4.5 | learned KDE prior vs human-annotated hard windows | prose only (+0.01 IDF1); prior source and usage change together; values chosen for best IDF1 with no tuning split described (IDF1 reported on the test set) |

Further near-misses (pass 2, plus [Kim2026CIM] from pass 1). Of those read at method level, none is a same-cue hard-vs-soft experiment; for the abstract-level
and closed items in the last two bullets this is unknown:

- [Specker2022EUSIPCO] argues in its related work that hard spatio-temporal constraints are infeasible for persons and sweeps a
  soft time penalty from λ = 0, a soft-vs-none comparison; the soft term is evaluated only on synthetic persons (MTA) and is removed
  for CityFlow. Its spatial adjacency requirement stays hard in every configuration. This is the published argument our
  counter-example cell qualifies; it is an argument, not an experiment.
- [Cho2017ICCVW] and [Cheng2023TNNLS_CPGCN] compare topology use against exhaustive search (no topology), not against a soft arm;
  [Cheng2023TNNLS_CPGCN] sweeps the search range, i.e. the gate width; our gate tuning instead varies α (the appearance
  weight against the topology score inside the topology's window) and min_score, so it is a different knob, not an analogue.
- [Kim2026CIM] Table V adds a hard gallery gate (adjacent cameras and p_1j(t) > 0 on the same learned transit density used
  in its soft fusion) together with progressive query merging (mAP/F1 93.52/94.14 to 94.95/95.19); the gate's own effect is not
  separated, its threshold is not varied, the prior comes from labelled identities, and the data are the authors' own vehicle
  set (arXiv v2 read). It is a gate-plus-merging ablation, not a soft arm set against a hard gate.
- [Lin2025EASE_usage] ablates its camera link model on and off (hard zone filter and additive KDE term together), with the weights fixed at 1; on CityFlow, IDF1 rises from 43.66 to 54.51 on precision alone (IDP +34.68) while
  recall falls (IDR -4.38).
- [Lee2025ICCVW_AIC] chooses a strict gate over a weighted cost to avoid tuning, as an untested rationale, and the gated cue is
  appearance, not topology.
- Strict versus relaxed constraints for pedestrians: [Kokura2015PartialRelax] (abstract) reports that a strict spatio-temporal
  constraint rejects correct matches and relaxes it selectively; [Kawanishi2017CVPRW_TrajEnsemble] (abstract) adds that relaxing
  the cues enlarges the candidate set and causes failures. Neither abstract shows a soft arm. Their tables were not read, so they stay in the "not read" bound.
- Examples of papers whose method or ablations could not be read: [Lin2025ICMV_MCVT] (abstract; same group as Lin 2024),
  [Sakaguchi2024Access] (abstract), [Liu2023IoTJ_IMPMCT] (abstract), [Amosa2023MCMOTReview] (abstract); [Zhao2026AEI] (title;
  person re-ID for sparse surveillance; a search snippet, unverified, says it filters infeasible candidates; whether it compares
  hard and soft use is unknown); SPOT, map-grounded camera handoff for unsupervised multi-camera vehicle tracking (Pattern
  Recognition 2027, title only, not in the bibliography); citers of st-ReID and TFusion not on arXiv, e.g. [Shao2021JVCIR_IESC]
  (abstract) and [Jiang2018ACMMM] (abstract).

Safe wording for the paper: "Within the sources we could read (Section 2 and the search log), the closest comparisons each change
something besides the gate-versus-score choice: the prior's source, its placement inside a hard window, whether both arms are
soft, or a relaxed threshold on a temporal-overlap cue in place of an added score. We found no same-topology comparison of a tuned
gate with an additive prior." Never "first", never "has never been compared", never "fills a clear gap".

## 4 AI City 2024-2026 and same-data works

- In the AI City people-tracking papers read (2024-2026; bounds below), cameras are synchronised, calibrated and largely
  overlapping (synthetic, then sim-to-real), and "spatio-temporal constraints" mostly means world-coordinate geometry and overlap
  rules [Wang2024AIC8] [Tang2025AIC9] [Tang2026AIC10] [Yoshida2024CVPRW_OSC] [Yang2024CVPRW_AIC] [Cherdchusakulchai2024CVPRW_AIC]
  [Lee2025ICCVW_AIC]. Of the
  team papers read, only [Cherdchusakulchai2024CVPRW_AIC] uses a camera neighbour table, as a hard merge constraint. This rests on
  six 2024 papers and one 2025 paper read at sections scope, one 2026 paper and the three overviews (OCMCTrack 2024 and four
  further 2025 Track 1 papers keyword-scanned only), not on every team; most 2026 Track 1 papers were not accessible.
- MTMMC [Woo2024MTMMC] same-data use: [Kim2026ARGOS] (GT-derived topology, hard elimination, agentic person search);
  [Xie2026GTRBench] (MTMMC identities and timestamps reused for vision-language reasoning about topology);
  [Setdhavanich2026SpotOn] (abstract; tracking results on MTMMC campus and factory with a different front end);
  [Tran2026Syn2RealTrack] (MTMMC used only as extra detector training data). One citer (a 2026 TIP paper on language-supervised
  MTMC) may evaluate on MTMMC and was not checked. The other MTMMC citers were screened by title only (section 0). ReWorld-Track (seen and unseen topology, identity-supervised) appears in the
  arXiv search log and project notes but was not read in either pass; read it before citing.

## 5 Construction: what can be said

- Read at method level: appearance-based cross-camera worker association [Cheng2022WorkerReIDPPE] [Kim2026DualStageGraph], the latter with
  camera-aware (same vs cross camera) thresholds and a fixed 60 s gallery time-to-live set from validation data, a hard time cutoff
  but not a topology or transition-time prior;
  a hand-specified binary camera adjacency from the floor plan, without transit times, used as a hard filter, in a building
  people-counting study at a construction-computing venue (EC3), not on a construction site [Ryu2025EC3CameraNetwork]; overlapping-view
  matching with epipolar geometry as a hard candidate filter [KonstantinouBrilakis2018MatchingAcrossViews]
  [Zhang2018MultiViewMatchingISARC]; two cameras around a robotic-arm workspace (overlap inferred, not stated) whose
  prototype (Section 4) fuses pose, geometry, IoU and appearance cues by an unstated rule, while its Section 3.1 names
  appearance, pose and temporal proximity [Li2026_ISARC_HRC]; single-camera tracking [Khan2024DTR].
- Not read beyond abstract or title; their method sections could still hold a construction topology or transit-time prior:
  worker counting with inter-camera connectivity modelling and a time-retention rule [Ryu2026SSRNWorkerCounting] (abstract; the
  form of use is not stated, and the time-retention rule may concern counting, not gating); disjoint-camera earthmoving equipment
  [KimChi2020MultiCameraEarthmoving] (abstract); person re-ID in complex construction environments
  [Liu2026UnifiedConstructionReID] (title; metadata only). Also unread beyond abstract or title, and less likely to bear on cross-camera association: multi-CCTV worker trajectory prediction mapped to a site bird's-eye view, cross-camera identity association not
  stated [Jeon2024MPSORT] (abstract); multi-camera excavator tracking, which a press release describes as choosing the most reliable camera
  [Ahn2026ExcavatorMultiCamera] (title). Unread beyond the abstract, and about association but not on a construction site:
  multi-camera pedestrian re-ID and trajectory modelling in an AEC venue, framed in urban or wide areas, no prior stated in the
  abstract, method unread [Wong2022_CACAIE_ReID] (abstract).
- Read only in part, and the parts read show no such prior: field transport across disjoint views [Wang2025DisjointTransport]
  (title; an earlier abstract/introduction reading found no transition time or topology); multi-camera workers, camera overlap unknown
  [Khan2026MessagePassing] (title; an earlier abstract/introduction reading records an objective of moving away from temporal
  priors); an access-control identity prior [ZhangWu2026IdentityAwareJCEM] (abstract; no topology or time prior mentioned).
- [Zhao2026AEI] is titled as person re-ID for real-world sparse surveillance; the title does not mention construction, and its
  data and method are unread (title; listed under section 3).
- Topology sourcing ideas: a BIM-derived spatial graph for operating buildings [Li2023_BIM_GNN_trajectory] (abstract); BIM-based
  camera placement that minimises overlap [Tran2024_Buildings_BIMcam] (abstract).
- [Hwang2025FSCEMultiVisionRetracted] is retracted and is not cited as evidence.

Safe wording: "In the non-retracted construction-computing studies whose methods we could read, cross-camera matching relies
on appearance (in one site study with a fixed gallery time-to-live [Kim2026DualStageGraph]); on a hand-specified binary camera
adjacency used as a hard filter, in a building study from that community [Ryu2025EC3CameraNetwork]; or, for overlapping views, on
epipolar constraints used as hard filters (one site study [Zhang2018MultiViewMatchingISARC] and one study evaluated in an offsite
manufacturing facility [KonstantinouBrilakis2018MatchingAcrossViews]); one short paper fuses pose, geometric, overlap and appearance cues without
stating how they are combined [Li2026_ISARC_HRC]. Beyond that binary adjacency, the only non-retracted text we found and could access (within the section 0 bounds) that names
inter-camera connectivity modelling on construction sites is an abstract [Ryu2026SSRNWorkerCounting], which does not say whether
the connectivity is given or learned, timed or binary, or used as a filter or a score; an earlier abstract and introduction reading of [Khan2026MessagePassing] records an
objective of moving away from geometric/graph modelling and temporal priors, without saying whether these are
camera-connectivity priors. Among the construction studies whose methods
we could read, we found none that compares gating with additive use of such a prior; the method sections of
[Khan2026MessagePassing], [ZhangWu2026IdentityAwareJCEM], [Ryu2026SSRNWorkerCounting], [KimChi2020MultiCameraEarthmoving], [Wang2025DisjointTransport], [Liu2026UnifiedConstructionReID] and other construction or
AEC-venue multi-camera papers (e.g. [Jeon2024MPSORT], [Ahn2026ExcavatorMultiCamera], [Wong2022_CACAIE_ReID]) were not available to
us (abstract, introduction or title only), and further closed papers in these venues were not reachable, so this absence is
conditional." Any
statement that construction work uses hand-set hard gates rests on one paper read in full, which studies a three-storey building
rather than a construction site and uses binary adjacency with no transit times [Ryu2025EC3CameraNetwork], plus two
overlapping-view papers that use epipolar filters and one appearance-based site study whose only hard temporal rule is a fixed
60 s gallery time-to-live [Kim2026DualStageGraph]; say that. A retracted site study [Hwang2025FSCEMultiVisionRetracted] used
hand-set inter-zone windows as a hard gate and is set aside.

Evaluation data: most of the cross-camera construction studies whose data we read evaluate on recordings their authors made
(sites [Cheng2022WorkerReIDPPE] [Kim2026DualStageGraph], an offsite facility [KonstantinouBrilakis2018MatchingAcrossViews], a
building [Ryu2025EC3CameraNetwork]); two also report public re-ID sets ([Cheng2022WorkerReIDPPE] on RAID, [Kim2026DualStageGraph]
on AG-ReID.v2), and [Li2026_ISARC_HRC] evaluates only on simulated (Unity) video. The single-camera [Khan2024DTR] uses four videos
from Konstantinou et al.'s data.

## 6 Fusion theory and classical gating (for Sections 2.2, 3.3 and 8)

- [Kittler1998Combining]: the product rule is "severe" (one near-zero factor vetoes a class); the sum rule damps estimation errors
  where the product amplifies them, and gave the best results in their experiments. Kittler compares sum and product, not a gate
  and a prior. Reading a hard gate as the limiting case of the product rule, and predicting that the additive score is more robust
  to a noisy topology, are our extrapolations; and the prediction does not transfer directly: a log-scale prior makes our additive
  score related to a product, but it is a (tempered) product only if the appearance term is also a log-likelihood, which a cosine
  similarity is not (section 2); a raw-scale prior resembles the sum rule only in form (outline 3.3). Use only as background, hedged.
- Among the early works we read, gating takes at least two forms: a lossless pruning derived from the score itself [KettnakerZabih1999] (a link is
  dropped only if even the best appearance match cannot beat "new object"), and a fixed window with a multiplicative prior inside
  it [Gilbert2008CVIU] (T = 40 s; the authors assert, without a test, that T could be increased with no effect provided the maximum
  reappearance peak exceeds the noise floor). Variants of the second scale the window by a learned delay [Loy2010IJCV] or, in an online version, set it where the
  reappearance probability falls below a threshold [Javed2003Disjoint]. Our tuned gate is of the second kind: a topology window with a transit-time prior inside it, mixed as α·cos + (1−α)·Aff_st
  rather than multiplied, with α and min_score tuned rather than asserted.
  None of the early works we read compares the two.
- Classical data association distinguishes hard decisions (a single best hypothesis) from soft decisions (MMSE weighting over
  hypotheses) [BarShalom2009PDAF] (abstract), and multiple-hypothesis tracking is described as the generally accepted
  preferred method over single-hypothesis association [Blackman2004MHT] (abstract). Validation-gate definitions were not read; read a full source before citing them. Mapping our
  tuned α gate to a hard decision and the additive λ prior to soft weighting is our own reading.

## 7 Evaluation methods (for Sections 4 and 8.4)

- Tuning parity: properly tuned baselines change rankings [Melis2018State] [Lucic2018GANs] [Dodge2019ShowYourWork]; test-set
  feedback and confounders inflate reported gains [Musgrave2020RealityCheck] (not "rankings flip"). These sources argue for comparable tuning budgets and for reporting grid bounds and trial counts.
  Our budgets are not equal: the tuned gate selects α × min_score from 140 cells (7 × 20, report 11.2); the additive prior on a
  fixed topology selects λ × min_score from 100 cells (11.4); the learned-topology additive row also selects fit options (1056 /
  297 cells, 11.4). So the gate has the larger family on the oracle topology, including the counter-example cell (oracle,
  cams11, full), and the additive row has the larger family on the learned topology. The paper reports all budgets and reads the
  counter-example cell as conditional on them. Selection bias from tuning: [Varma2006NestedCV] [Cawley2010SelectionBias].
- Few clusters: cluster-robust Wald tests over-reject with few clusters [CameronGelbachMiller2008]; with unbalanced clusters
  CRVE t-tests over-reject and the restricted wild cluster bootstrap can under-reject severely with few treated clusters
  [MacKinnonWebb2017Wildly]. Resampling whole clusters [Field2007ClusterBootstrap] (abstract) and time blocks
  [Kunsch1989BlockBootstrap] (abstract); bias-corrected, second-order-correct bootstrap intervals [Efron1987BCa] (abstract; the name "BCa" is standard usage and does not
  appear in the abstract). Our verdicts use a 30 s within-scene block bootstrap with
  three test scenes; the paper states this limitation rather than claiming scene-level inference.
- Practical equivalence: a region of practical equivalence with a domain-specific width [Benavoli2017TimeForChange]; our δ = 0.010
  margin plays that role and must be justified on its own terms. Non-inferiority reporting [Piaggio2012CONSORTNI].
- Multiplicity: family-wise [Holm1979] (abstract) and false-discovery-rate control [BenjaminiHochberg1995] (abstract); the paper
  states that no correction was pre-specified and that per-comparison intervals are reported.
- Variance-aware comparison and significance in ML [Bouthillier2021Variance] [Dror2018Significance]; pre-registration in ML
  [Bertinetto2021PreregPreface] [Hofman2023PreregPredictive] (abstract).
- Metrics: IDF1 by one global one-to-one identity match [Ristani2016IDF1]; its Eq. 12 decomposes cross-camera error as EM - ES
  (multi-camera minus summed single-camera errors); Eq. 12 isolates cross-camera error only when single-camera error (ES) is the same
  across the compared variants. On our GT-tracklet front end each tracklet is identity-pure, but a person has 1.64-1.87 GT
  tracklets per camera on average (report 16.2, tune), and the full protocol links same-camera re-entries (on the GT front end at
  the frozen values 59% / 37% of A01's links and 67% / 31% of ours, cams11 / cams16, tune means; post hoc, report 16.3). So IDF1 differences
  in the full cells include within-camera relinking and are not read as pure cross-camera effects. The plain protocol makes no
  same-camera links, but a chain of cross-camera links can still put two fragments of one person in one camera under one id, so
  the paper does not claim ES is held fixed there either; plain differences are only the closest to cross-camera effects. TrackEval solves the ID assignment within each sequence and sums counts
  [TrackEval2020]; py-motmetrics v1.4.0 computes the same identity measures [PyMotmetrics2024]. This repository uses neither
  (`src/cnt/evaluate.py` computes the ID measures itself); pooling all cameras of a scene into one identity space before the match
  is our definition and is stated as such.

## 8 Critic overstatements applied

1. Two sources independent of Cho's group describe Cho et al.'s topology use as a hard restriction: [Ren2021InSTD] (a time
   threshold; Cho reference not recorded) and [Wang2019stReID] (a constraint that eliminates irrelevant gallery images, per a verifier note). [Kim2026CIM] has
   Y.-J. Cho as senior author and describes a limited gallery search range.
2. "Inferring adjacency" is not new (section 1).
3. Vehicle topology-vs-none gains do not bear on gate-vs-additive.
4. Fusion forms of entries read only at abstract or title level show as unknown (generator rule).
5. Bootstrap and multiplicity sources read at abstract level are cited only for their abstract claims.
6. Ristani's Eq. 12 condition (ES fixed across variants) is stated and is not claimed to hold: it fails under full, and is not
   guaranteed under plain (section 7).
7. Every absence claim carries its search bounds (section 0).
8. "Fills a clear gap", "the other citers only cite MTMMC", "no AI City team tests transition-time priors" and the Kittler
   robustness prediction are not used as written (sections 3, 4, 6).
9. "No gate threshold tuned on held-out data with a reported protocol" is not claimed: [Huang2023TransformerCLM] hand fine-tunes
   windows, [ChoYoon2019PRL] sweeps window width, [Cheng2023TNNLS_CPGCN] sweeps the search range, and ReWorld-Track is unread.

## 9 Recommended sources by paper section

- 1 Introduction: [Ryu2025EC3CameraNetwork] [Cheng2022WorkerReIDPPE] [Kim2026DualStageGraph]; [Lv2018TFusion] [Wang2019stReID]
  [Ren2021InSTD]; [Hsu2021TCLM] [Liu2021CrossroadZones] [Cho2019CVIU]; [Lin2024SelfSupCLM] [Specker2022EUSIPCO]; the five partial
  comparisons (section 3 table); [Woo2024MTMMC] [Kim2026ARGOS].
- 2.1 Topology sources: section 1 keys.
- 2.2 Usage: section 2 and 6 keys; Table 1 from the matrix (drop the retracted entry; mark abstract-level rows).
- 2.3 Construction: section 5 keys with the safe wording.
- 2.4 Evaluation practice and 4.3 Verdict rules: section 7 keys.
- 3.1 Metric: [Ristani2016IDF1]; 3.2 Features: [Zhou2022OSNetAIN] [Wei2018MSMT17].
- 8.3 Relation to prior work: [Specker2022EUSIPCO] [Wang2019stReID] [Ren2021InSTD] [Kittler1998Combining] (hedged).

## 10 Gaps and items that need the author

- PDFs or institutional access for method sections: [Khan2026MessagePassing], [Ryu2026SSRNWorkerCounting],
  [ZhangWu2026IdentityAwareJCEM], [Zhao2026AEI], [KimChi2020MultiCameraEarthmoving] (hybrid open access, blocked here),
  [Wang2025DisjointTransport], [Amosa2023MCMOTReview], [Kokura2015PartialRelax].
- ReWorld-Track and the 2026 TIP language-supervised MTMC paper: read before citing or before any same-data claim.
- SPOT (Pattern Recognition 2027, title only) and the citers of st-ReID and TFusion that are not on arXiv: read before the
  absence claim of section 3 is narrowed further.
- A full-text source for validation gating if the method section defines the gate formally ([BarShalom2009PDAF] body unread).
- Citers of Cho, Lin, Hsu and MTMMC were screened by title only; generic titles may hide relevant ablations.
