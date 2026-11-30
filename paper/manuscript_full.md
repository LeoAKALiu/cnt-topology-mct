# Full-Candidate Additive Priors or Tuned Window Gating? A Controlled Comparison of Camera-Network Topology Priors for Cross-Camera Worker Tracklet Association



**Authors:** Bo Liu^{a,b}, Wei Wei^{b,d}, Yujie Lu^{b,c,*}  

**Emails:** liubo@sdjzu.edu.cn; weilucky@ust.hk; lu6@tongji.edu.cn (corresponding author)  

**Affiliations:** (a) School of Management Engineering, Shandong Jianzhu University, Jinan 250101, China; (b) College of Civil Engineering, Tongji University, Shanghai 200092, China; (c) Shanghai Research Institute for Intelligent Autonomous Systems, Tongji University, Shanghai 201210, China; (d) School of Human Settlements and Civil Engineering, Xi'an Jiaotong University, Xi'an 710049, China



## Abstract

Topology priors aid cross-camera worker association under protective gear; window gating is prevailing practice, yet examined studies never compare it with a full-candidate additive prior on identical topologies. In a pre-specified 16-camera MTMMC factory study using ground-truth tracklets and same-network labelled tuning, we crossed usage with learned, re-implemented, and oracle topologies, 11- and 16-camera sets, and full or plain protocols. On learned and oracle topologies, the additive prior achieved higher identity F1 (IDF1) than tuned window gating across both 16-camera cells and 11-camera plain, whereas in 11-camera full it was not distinguishable on learned and lower on oracle topologies. Post-hoc orthogonal ablations attribute this advantage to retaining out-of-window candidates rather than score form, and learned additive scoring remained larger than gating across all four predicted-tracklet cells. In an exploratory three-site construction study without target-site identity labels, additive scoring made 12 fewer false links than gating across 51 audited disagreements.



## Keywords

Cross-camera association; Camera-network topology; Multi-camera tracking; Spatio-temporal prior; Pre-specified comparison; Construction-site monitoring



## Highlights

- Full-candidate additive prior has higher worker IDF1 than gate in 3/4 MTMMC GT cells
- In 11-camera full, gating IDF1 is higher on oracle, not distinguishable on learned
- Orthogonal ablations show keeping out-of-window worker pairs drives additive gains
- On 16 factory cameras, learned additive IDF1 is not worse than Cho or Lin at 0.010
- On 3 construction sites, additive made 12 fewer audited false worker links than gate



## 1 Introduction

### 1.1 The problem

On construction sites and industrial plants, workers move repeatedly between disjoint camera views while safety vests and hard hats blur visual identity cues. Cross-camera association therefore supplements appearance similarity with camera-network topology priors encoding likely camera/zone transitions and transit-time distributions. Such priors can be hand-specified or inferred without target-site identity labels across camera pairs [1–3] or jointly with spatial entry/exit zones [4]. Yet how an inferred topology should enter the association objective—as conventional window gating or a full-candidate additive prior—remains unresolved.

Within construction computer vision, multi-camera matching has relied primarily on appearance features with fixed time windows [5,6], geometric epipolar constraints [7–9], multi-cue heuristics [10], or hand-specified binary adjacency filters without learned transit times inside buildings [11]. Recent journal studies explore message passing, transport modelling, or unified construction ReID under paywalled access [12–15], while leaving untested how additive priors compare against tuned window gates on identical topologies.

### 1.2 Two usages and the open question

When integrating a fitted transition model into association, prevailing pipelines gate out candidates outside expected transit windows, whereas an alternative is a full-candidate additive prior that adds a bounded spatio-temporal term directly to appearance similarity across all feasible tracklet pairs. In our method-read synthesis of non-retracted tracking studies (Section 2.3), re-identification pipelines commonly apply multiplicative or Bayesian fusion [1,2,16–18] or hard filtering [19,20], whereas vehicle benchmarks rely on hard temporal windows or multi-stage heuristics [3,21,22] alongside ratio-based re-ranking [23] (Table 1).

No method-read study isolates pure usage choice—holding topology, features, front-end tracklets, and Hungarian matching fixed while comparing an additive score prior against a tuned window gate. Closest partial comparisons vary additional ingredients alongside usage: nesting a soft curve inside a hard 0–30 min gate [24], comparing alternative soft smoothing functions [16], widening hard cutoffs [25], or jointly swapping prior estimation and association pipelines [3,23]. Moreover, practical hard gates often retain an inside-window appearance/prior weight $\alpha \in [0.80, 0.95]$ rather than pure binary rejection ($\alpha = 1.0$), making candidate-set restriction and scoring weight separable questions that both require empirical control.

### 1.3 This study

We conduct a two-part investigation. First, on the 16-camera MTMMC factory worker benchmark [26] (Fig. 1), we run a pre-specified controlled comparison crossing prior usage (full-candidate additive prior on the full appearance candidate set versus tuned window gating drawing candidates exclusively inside transit windows with internal score $\alpha\, s_{ab} + (1-\alpha)\, A_{ab}$) against topology source (unlabelled pseudo-label EM, re-implemented Cho [4] and Lin [3], and ground-truth oracle), camera-network scope (cams11 vs cams16), and association protocol (full, admitting same-camera re-entries and zero-gap overlaps, vs plain, disjoint cross-camera pairs only) (Table 2). All MTMMC confirmatory rows use ground-truth (GT) tracklets (1.64–1.87 tracklets per camera-worker on tune plus dev) and tune scalar hyperparameters via IDF1 on six labelled same-network scenes before single-shot evaluation on three held-out test scenes. Six evidence tiers (C, D, P, T, R, L; Table 3) strictly separate pre-specified confirmatory tests (C) from co-reported descriptors (D), pre-test mechanisms (P), predicted-front-end diagnostics (T, via YOLO11l [27] + ByteTrack [28]), post-hoc orthogonal robustness controls including candidate-vs-scoring decomposition and 10-scene nested leave-one-scene-out evaluation (R), and external construction-site transfer (L).

Second, we evaluate unlabelled transfer in an exploratory study (Tier L; Section 7) across 25 active cameras on three working construction sites (site-SH, site-JN, and negative control site-XA; 3,296 cleaned worker tracklets), using empirical Stage-2 transition graphs and a Stage-3 blinded pairwise disagreement census rather than exhaustive site-wide identity ground truth.

*Fig. 1. Overview of controlled MTMMC study design and per-cell confirmatory IDF1 verdicts across camera sets (cams11, cams16), protocols (full, plain), and claims (1a–3b) (GT tracklet front end; values tuned on six same-network labelled scenes; Lin gt uses GT adjacency; Cho evaluated with 1.0 s and 3 s bins).*

### 1.4 Findings and contributions

This study makes four contributions:

1. Controlled MTMMC isolation (confirmatory Tier C; Fig. 1): On GT tracklets under both learned and oracle topologies, the full-candidate additive prior yields higher test IDF1 than tuned window gating across cams11 plain, cams16 full, and cams16 plain, whereas in cams11 full the two usages are not distinguishable on the learned topology and tuned window gating yields higher IDF1 on the oracle topology (Claim 1c and oracle reference, under unequal tuning budgets; Section 4.2).
2. Self-supervised baseline and oracle benchmarking: Relative to appearance only (A01), learned topology + additive prior is not worse (margin 0.010; Claim 1a) in three of four cells (robust higher, borderline in cams11 full; undetermined in cams11 plain), whereas the non-blind tuned gate (Claim 1b) is higher in cams11 full, lower in cams11 plain, and not distinguishable in cams16. Under the same additive score, learned EM matches Cho (1.0 s and 3 s; unstated original bin width), Lin all, and Lin gt (GT adjacency) within 0.010 in cams16 while remaining undetermined in cams11 (Claims 2/2w).
3. Mechanism separation and multi-scene generalization (Tier T and Tier R; Sections 6.7–6.8): Switching to an untuned YOLO11l + ByteTrack front end shifts 22 of 36 frozen contrast categories (larger -> smaller in 8 cases, 7 below 0.010; 13 sign flips) and concentrates predicted links within cameras, bounding GT-front-end generality. Post-hoc orthogonal controls (Section 6.8) confirm that candidate-set restriction outside transit windows ($\mathcal{C}_{\mathrm{all}}$ vs $\mathcal{C}_{\mathrm{win}}$), rather than the convex-vs-additive scoring formula on fixed candidates, drives the +0.0254 to +0.0450 cams16 gap; moreover, on nested 10-scene LOSO-10, learned additive outperforms A01 in 9/10 to 10/10 scenes on three cells and outperforms equal-budget and window-tuned gates in 7/10 to 10/10 scenes.
4. Exploratory three-site transfer insights (Tier L; Section 7): Same-camera negative-pair calibration suppresses frozen-transfer false topology edges (lin_all null FPs 21/38 to 1/38 on site-JN) and improves site-SH learned F1 (0.429 to 0.625), while exposing self-edge dilution on sparse yards (site-JN 52/57 self-edges dropping full recall to 0/7 vs plain recurrent recovery 1/1). Across the Stage-3 186-pair blinded audit (known-only pooled), additive priors recover the same +17 true hand-off gain over A01 as tuned gating while reducing false links (0 / −12 direct TP/FP difference; McNemar $p_{\mathrm{FP}} = 0.0227$).


## 2 Related work



### 2.1 Where camera-network topology comes from

Early multi-camera tracking formulated cross-camera appearance and transit-time likelihoods in Bayesian or joint scoring frameworks [29–31], and unsupervised methods inferred transition links without identity labels [32–34]. Subsequent approaches learn camera/zone topology jointly with re-identification from unlabelled tracklets [4,35], infer logical graphs [36], or estimate self-supervised camera link models from pseudo-labels [3,37] ([21] uses ground-truth IDs), alongside unsupervised spatio-temporal ReID priors [1,2,18]. Inferring topology or transit priors without identity supervision is thus well established; here, pseudo-label EM serves purely as one level of the topology-source factor (Section 3.2).

### 2.2 Same network and benchmark people tracking

On MTMMC [26], ARGOS extracts a topology graph from ground-truth trajectories for hard candidate filtering [38]; recent end-to-end or language-guided MTMMC trackers, including recursive event world models (ReWorld-Track, abstract scope) [39] and language-supervised MTMC formulations (closed-access metadata scope) [40], operate under distinct detector or language-supervision assumptions and do not isolate topology usage on fixed tracklets. In AI City people-tracking benchmarks [41,42], calibrated cameras exhibit substantial spatial overlap so spatio-temporal rules mostly reflect 3D ground-plane geometry [43,44] or manual adjacency masks [45], leaving disjoint non-overlapping site transitions comparatively under-examined.

### 2.3 How the prior is used

*Table 1, panel (a). Spatio-temporal priors in 54 non-retracted method-read corpus entries by prior source, fusion rule, and presence of a hard-versus-soft comparison (archival verification and search bounds in Supplementary S1).*

| Prior category and source | Entries | Hard gate / window | Soft mult. / Bayesian | Mixed | Learned fusion | Pure additive (no gate) | No prior | Unstated | Hard vs soft compared |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Topology / transit time: given or hand-set | 8 | 5 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| Topology / transit time: learned from labelled IDs | 10 | 3 | 3 | 3 | 1 | 0 | 0 | 0 | 1 |
| Topology / transit time: learned without ID labels | 20 | 3 | 6 | 11 | 0 | 0 | 0 | 0 | 1 |
| Calibrated geometry, overlap or fixed TTL only | 13 | 8 | 0 | 2 | 0 | 2 | 0 | 1 | 1 |
| No spatio-temporal or geometric prior | 3 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 |
| **Total (method read, non-retracted)** | **54** | **19** | **9** | **19** | **1** | **2** | **3** | **1** | **3** |

Panel (a) classifies the 54 non-retracted studies examined at method-level depth: 19 use hard gating, 9 use multiplicative/Bayesian fusion, 19 use mixed rules, and 3 report explicit hard-versus-soft comparisons within the coded taxonomy [21,24,25]. Pure additive topology priors without candidate elimination do not appear alone in topology-based entries; instead, additive scoring terms appear only inside mixed systems [3,37,46] (plus two pure-additive geometry works [47,48]). Panel (b) lists the five closest partial comparisons—three method-coded hard-vs-soft/threshold comparisons alongside two adjacent soft/prose comparisons—showing that each changes prior source, candidate set, or functional form alongside usage.

*Table 1, panel (b). Closest partial comparisons; each varies at least one extra design factor alongside usage.*

| Study | What is compared | Extra confound |
|---|---|---|
| [24] | soft temporal prior vs hard window | soft prior applied inside a hard 0–30 min gate |
| [16] | raw product vs logistic smoothing | both arms use soft multiplicative scoring |
| [25] | strict vs relaxed time threshold | widens hard cutoff without additive rescoring |
| [23] | time/distance ratio re-ranking vs gated matching | prior source and transition model change; no tuning budget; vehicles |
| [3] | learned prior vs hand-annotated hard windows | prose only; prior source changes with usage; no split stated |

Additional works test topology against no prior [4,36,37], sweep hard range parameters [36], pair gating with query expansion [20], or adjust penalties inside fixed hard adjacency on synthetic crowds [46]. Our tuned gate belongs in the mixed category: it filters candidates strictly inside topology windows while weighting appearance and prior score via $\alpha$ (Section 3.5).

### 2.4 Construction multi-camera work

Among construction tracking studies read at method depth, cross-camera links rely on visual appearance with a fixed 60 s time limit [5,6], geometric epipolar lines on sites or factories [7,8], multi-cue heuristics [10], or manual building-floor adjacency without transit times [11]. Recent construction articles retrieved through targeted 2018–2026 database searches—including ASCE 3D worker triangulation via ReID [9], multi-camera excavator/site tracking [14,49,50], message passing [12,13], unified ReID [15], multi-camera SORT [51], and spatiotemporal fusion [52]—remain outside Panel (a)'s full-text count under paywalled abstract/title search bounds (Supplementary S1), with none reporting a controlled test isolating additive versus gated topology usage.

### 2.5 Evaluation practice

Optimizing tuning choices on evaluation sets inflates performance [53,54], motivating pre-specified primary comparisons, explicit non-inferiority margins [55], and budget parity accounting [56]. Section 3 isolates prior usage under fixed features, tracklets, and back-end matching while documenting tuning-budget differences (Section 4.2) and verifying budget-matched and window-tuned controls in Section 6.8.


## 3 Problem setting and the two ways of using a topology prior

The compared arms share identical entry/exit zones, fitted transition topology, tracklet features, and Hungarian solver, differing only in candidate-set admission and how the topology prior scores each candidate pair (Fig. 2). Unequal tuning budgets are documented in Section 4.2 and balanced in post-hoc orthogonal controls (Section 6.8).

*Fig. 2. Algorithmic pipeline: (a) unsupervised BIC zone estimation and transition-time topology fitting across the six tune scenes; (b) additive prior over the full A01 candidate set vs tuned window gate restricting candidates to fitted windows, feeding a shared Hungarian assignment solver; (c) candidate admission schematic for a single exiting worker tracklet.*

### 3.1 Task, front end, and evaluation metric

Each input tracklet $a$ on camera $c_a$ spanning frames $f^s_a$ to $f^e_a$ is extracted from cleaned ground-truth (GT) bounding boxes on MTMMC (zero detection or fragmentation error, still splitting trajectories into 1.64–1.87 tracklets per camera-identity across tune and dev s01). Appearance is represented by L2-normalised OSNet-AIN embeddings $\mathbf{x}_a$ trained on MSMT17 [57,58], giving pairwise cosine similarity $s_{ab} = \mathbf{x}_a^{\top}\mathbf{x}_b$. Primary claims in Section 5 cover this GT front end (with predicted-tracklet diagnostics in Section 6.7).

Performance is measured by global cross-camera IDF1 [59], pooling every frame across all cameras before solving global one-to-one maximum-IDTP bipartite matching (rather than per-camera TrackEval [60]). Under the full protocol (Section 3.6), within-camera re-entry links comprise 59% and 37% of A01's predicted links and 67% and 31% of learned-additive links in cams11 and cams16 respectively (six-scene tune means, post hoc); the plain protocol isolates strictly cross-camera hand-offs.

### 3.2 Topology learning and baseline sources

For held-out dev and test scenes, topologies are estimated once on the six labelled tune scenes (and inside leave-one-scene-out folds during hyperparameter selection). Pooled start and end bounding-box centres per camera define spatial zones via BIC-selected Gaussian mixtures ($K \in \{2,\dots,10\}$), assigning each tracklet its maximum-likelihood entry zone $z^{\mathrm{in}}_a$ and exit zone $z^{\mathrm{out}}_a$. A directed edge $e=(u,v)$ belongs to topology $\mathcal{T}$ if observed transitions satisfy count $\geq 3$ and outgoing normalized transition share $p_e \geq 0.05$. Each edge fits a KDE density $\tau_e(\Delta t)$ normalized by its peak ($\tau_e = 0$ outside window $W_e = [\mu_e - 2\sigma_e,\, \mu_e + 2\sigma_e]$), with lower bound clipped at 0 unless over 25% of transitions overlap (and count $\geq 10$ under cams16 full).

Four topology sources enter the factor design:

- Learned topology (pseudo-label EM): Uses zero GT identities during graph construction. Iteration E0 links history scenes via appearance baseline A01 ($s_0$); M fits zones and $\mathcal{T}$; E re-associates history scenes using additive scoring ($s_0, \lambda$) for $n_{\mathrm{iter}} \in \{0,1,2\}$ steps. Fitting flags, $s_0$, $n_{\mathrm{iter}}$, $\lambda$, and $\theta$ are selected via tune IDF1 (pre-test nested selection on preliminary grids yielded 0.6430 vs 0.6490 across two grid versions).
- Oracle topology: Fits the exact same M step directly on GT worker identities (supervised upper reference).
- Cho (2019) re-implementation [4]: Alternates iterative per-camera-pair Gaussian transit windows over high-confidence matches, substituting $\exp(-\lVert\mathbf{x}_a-\mathbf{x}_b\rVert_2)$ inside windows instead of random forests and omitting online adaptation. Unspecified discrete settings in [4] use 1.0 s bins (main comparisons) and 3 s bins (pre-specified sensitivity); additive variants set $g_{ab}$ to the binary window indicator.
- Lin (2024/2025) re-implementation [3]: Pre-matches tracklets by cosine appearance, retains one dominant zone pair per ordered camera pair, and weights KDE transit density alongside cosine appearance using shared zones and Hungarian linking. Because MTMMC has no declared adjacency graph, we evaluate both Lin all (all ordered camera pairs) and Lin gt (camera-level M-step GT adjacency including overlaps with count $\geq 3$ and $p_e \geq 0.05$); additive variants set $g_{ab}$ to peak-normalized KDE density.

### 3.3 Appearance baseline A01 and candidate admission

Ordered tracklet pairs $(a,b)$ form the baseline candidate set $\mathcal{C}$ (Fig. 2b): under plain, $\mathcal{C}_{\mathrm{plain}}$ permits cross-camera strictly non-overlapping pairs ($c_a \neq c_b$, $f^s_b > f^e_a$); under full, $\mathcal{C}_{\mathrm{full}}$ adds same-camera re-entries ($c_a = c_b$, $f^s_b > f^e_a$) and overlapping cross-camera hand-offs ($c_a \neq c_b$, $f^s_b > f^s_a$). Strict inequality $f^s_b > f^s_a$ excludes simultaneous frame-0 ties (3–37 same-worker pairs per scene in cams16 tune, 0 in cams11). Appearance baseline A01 assigns $S^{\mathrm{A01}}_{ab} = s_{ab}$ on $\mathcal{C}$, discards pairs below threshold $\theta$, solves global one-to-one Hungarian assignment over the candidate graph, and extracts connected chains as identities.

### 3.4 Full-candidate additive prior formulation

Using inter-frame gap $\Delta t_{ab} = (f^s_b - f^e_a)/23\ \mathrm{s}$, zone edge $e=(z^{\mathrm{out}}_a, z^{\mathrm{in}}_b)$, and equal carried weights $w_p = w_t = 0.5$ (varied across 0.00–1.00 in Section 6.8), the normalized prior score is:

$$A_{ab} = \begin{cases} w_p\, p_e + w_t\, \tau_e(\Delta t_{ab}) & \text{if } e \in \mathcal{T},\ f^s_b > f^s_a,\ \tau_e(\Delta t_{ab}) > 0,\\ 0 & \text{otherwise.}\end{cases}$$

For topology source term $g_{ab} \in [0, 1]$ ($g_{ab} = A_{ab}$ for learned/oracle), the full-candidate additive prior (hereafter additive prior or additive scoring) scores every pair in $\mathcal{C}$ as:

$$S^{\mathrm{add}}_{ab} = \begin{cases} s_{ab} + \lambda\, g_{ab} & \text{if } (a, b) \in \mathcal{C},\\ 0 & \text{otherwise,}\end{cases}$$

keeping all out-of-window A01 candidates intact and applying threshold $\theta$ before Hungarian assignment (analogous in additive score form to [61] rather than log-likelihood products [29,30]).

### 3.5 Tuned window gate and algebraic separation from candidate restriction

The gated arm restricts candidates to $\mathcal{C}_{\mathrm{win}} = \{(a,b) \in \mathcal{C} : A_{ab} > 0\}$ and scores them as (Fig. 2c):

$$S^{\mathrm{gate}}_{ab} = \begin{cases} \max\{\alpha\, s_{ab} + (1 - \alpha)\, A_{ab},\ 10^{-9}\} & \text{if } A_{ab} > 0,\\ 0 & \text{otherwise.}\end{cases}$$

Grid selection over $\alpha \in \{0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0\}$ and 20 thresholds $\theta$ picks $\alpha = 0.90$ (full) and $0.95$ (plain) on the learned topology and $\alpha = 0.80$ (cams16 full) or $0.95$ (other oracle cells) on the oracle topology. Crucially, whenever the candidate set $\mathcal{C}$ is held fixed and $\alpha \in (0, 1)$, rescaling $\alpha\, s_{ab} + (1-\alpha)\, A_{ab} = \alpha\,(s_{ab} + \lambda'\, A_{ab})$ with $\lambda' = (1-\alpha)/\alpha$ preserves exact pairwise score ordering and threshold equivalence ($\theta' = \theta / \alpha$). Consequently, any genuine performance divergence between tuned window gating ($\alpha \in [0.80, 0.95]$) and additive scoring on the same grid stems primarily from discarding out-of-window candidates ($\mathcal{C}_{\mathrm{win}}$ vs $\mathcal{C}_{\mathrm{all}}$) and secondarily from the grid mismatch between $\lambda'=(1-\alpha)/\alpha$ and searched $\lambda$ values—a structural separation tested directly via our $2 \times 2$ decomposition in Section 6.8. Fixed $\alpha = 0.60$ controls and historical A05 runs appear in Supplementary S7 and S5, respectively, alongside pure filtering ($\alpha = 1.0$) in Section 6.8.

### 3.6 Experimental protocols and subsets

We evaluate every method across two nested camera networks (cams11, keeping 11 non-redundant views of cams16; Section 4.1) and two protocols: full (primary, matching practical multi-camera tracking with re-entries and overlaps) and plain (secondary, matching Cho and Lin disjoint-view assumptions; Cho native windows remain unclipped at 0).


## 4 Pre-specified experimental design

### 4.1 Data, splits, and factor design

MTMMC factory worker scenes are recorded at 23 fps across 16 cameras [26]. Topologies are fitted on six labelled tune scenes (s10, s11, s13, s16, s18, s20; nested leave-one-scene-out during parameter tuning) and evaluated once frozen on three disjoint test scenes (s14, s17, s19; roughly 320 s each). Development scene s01 served pipeline verification and diagnostic visualizations (Sections 6.1, 6.7; grey transitions in Fig. 3). Removing five heavily overlapping cameras leaves subset cams11 (11 views); because cams11 is a strict subset of cams16, the two camera sets are statistically dependent.

*Fig. 3. MTMMC abstract camera graph: filled circles mark cams11 (11 cameras); open circles mark the 5 additional cameras in cams16; dashed edges show 6 overlapping camera pairs; grey edges denote all 33 directed camera transitions observed in GT on dev s01.*

**Table 2.** Factor design across 27 pre-specified association rows per camera set (cams11, cams16); Lin gt uses GT camera adjacency.

| Row group | Topology source | Score rule | Protocol | Rows |
|---|---|---|---|---:|
| Zero association (a00) | none | within-camera only | — | 1 |
| Appearance baseline (A01) | none | cosine similarity only | full, plain | 2 |
| Prior usage × topology | learned (EM), oracle (GT) | additive, tuned window gate, fixed gate (α = 0.60) | full, plain | 12 |
| Opponents, native scoring | Cho (1.0 s), Lin all, Lin gt | native scoring | plain | 3 |
| Opponents, additive scoring | Cho (1.0 s), Lin all, Lin gt | additive on opponent topology | full, plain | 6 |
| Cho wide-bin sensitivity | Cho (3 s) | native (plain); additive (full, plain) | plain / full | 3 |

### 4.2 Tuning grids and selection budgets

All tunable arms maximize six-scene leave-one-scene-out mean IDF1 on tune. Search grid sizes are explicitly asymmetric: on a fixed topology, tuned gates search 140 (α, threshold) grid cells (7 × 20) vs 100 (λ, threshold) cells for oracle additive, whereas learned additive searches 1,056 cells (full) and 297 cells (plain) jointly across EM fitting flags, (λ, threshold), and candidate overlap switches, with the learned tuned gate inheriting those selected EM fitting options. Cho and Lin parameters use native plain tuning (110 cells for additive re-tuning; 35 for Cho 3 s). Pre-specified tune-selection optimism (standard minus nested leave-one-scene-out IDF1) ranges from 0.009 to 0.021 under full (learned additive − A01 standard / nested: +0.0257 / +0.0048 cams11 full, +0.0026 / −0.0053 cams11 plain, +0.0516 / +0.0427 cams16 full, +0.0213 / +0.0213 cams16 plain). Core code and configurations froze at git commit 4a3f458. Post-hoc budget-equalized (140-cell) and joint window-tuned controls appear in Section 6.8.

### 4.3 Evidence tiers and confirmatory verdict rules

To keep pre-specified inference cleanly isolated from exploratory and post-hoc robustness diagnostics, every result throughout this manuscript carries one of six evidence-tier labels defined in Table 3.

**Table 3.** Six-tier evidence taxonomy separating confirmatory verdicts from descriptive, predicted-front-end, post-hoc robustness, and external construction-site analyses.

| Tier | Evidence category | Scope and inferential status | Where reported |
|---|---|---|---|
| C | Confirmatory pre-specified test | Single frozen MTMMC GT-tracklet run (s14/s17/s19), 30 s block BCa ($B = 1{,}000$), mechanical verdict script; non-blindness disclosed in Section 4.4. | Section 5 |
| D | Pre-specified secondary / co-reported | Co-reported test hand-off F1, α = 0.60 gates, history curves, and system-level contrasts; decides zero confirmatory claims. | Section 5, Supplementary S7 |
| P | Pre-test & exploratory tune/dev | Pre-test placebo, tune sensitivity grid, topology deletion, and synthetic clock offsets on MTMMC tune scenes (m4-sym-v1, m4-clock-v1). | Sections 6.1–6.6, Supplementary S2, S4 |
| T | Post-hoc predicted front end & test compilations | Untuned YOLO11l + ByteTrack evaluation on tune + dev (subject to duplicate GT credit and within-camera link majority) and test-run compilations. | Section 6.7, Appendix A, Supplementary S3, S6 |
| R | Post-hoc robustness and orthogonal test controls | Pure gate ($\alpha = 1.0$), symmetric topology selection, 140-cell budget match, candidate-vs-scoring $2 \times 2$, $w_p$ sweep, IDTP/OOW decomposition, 10-scene LOSO-10, Holm/BH-FDR multiplicity ($B = 10{,}000$), s17 counterfactual. | Section 6.8, Appendix A, Supplementary S6, S8 |
| L | External exploratory construction-site study | Three unlabelled working sites (25 active cameras), Stage-2 empirical transition graphs and Stage-3 100% blinded pairwise census; no site-wide GT IDs or IDF1. | Section 7, Appendix B, Supplementary S8 |

For Tier C verdicts, global pooled test IDF1 differences are paired across 30 s temporal blocks within scenes using BCa 95% confidence intervals ($B = 1{,}000$, seed 0; holding per-scene ID matching fixed per row, falling back to basic bootstrap if BCa quantiles fail; re-matched IDF1 sensitivity reported post hoc in Supplementary S6) [62,63]. A contrast is judged robustly higher if its 95% interval excludes 0 cleanly above zero and all three test scenes are positive (lower mirrored; not distinguishable if one half fails, noting "interval excludes 0, scenes inconsistent" when 95% CI excludes 0 but scenes disagree in sign). Non-inferiority [55] ($\delta = 0.010$) assigns not worse than when the lower 95% bound exceeds $-\delta$, rejected if robustly lower, and undetermined otherwise; any interval within 0.002 of zero or $-\delta$ is flagged borderline. All 36 confirmatory comparisons $\times 2$ metrics are reported unadjusted in Section 5, with $B = 10{,}000$ Holm/Benjamini–Hochberg multiplicity controls audited in Section 6.8 (Supplementary S6). Three scenes provide no cluster/scene-level Wald inference (two-sided 3-scene sign $p = 0.25$, one-sided $p = 0.125$) [64].

### 4.4 Blindness and protocol disclosures

Association rules were committed locally before test execution (commit b8ebe1d), with post-run public archival at github.com/LeoAKALiu/cnt-topology-mct (release v1.0.0, SHA-256 provenance digests anchoring commits 4a3f458 and b8ebe1d; companion dataset archive DOI 10.5281/zenodo.24678082; see Declarations). Test evaluation was not strictly blind: eight historical M3 test configurations (A00–A07, Supplementary S5), two intermediate 2×2 ablations, and five self-check runs had previously inspected test scenes, exposing the direction of Claim 1b via earlier variants A05–A07; additionally, s17 GT overlap deduplication, cams11 exclusion choices, and evaluator bounds consulted test metadata prior to association. A post-hoc s17 counterfactual across four GT-cleaning variants (Section 6.8, Supplementary S6) shows max $|\Delta\mathrm{IDF1}| = 0.000437$ and zero verdict changes. Hand-off F1—defined over consecutive cross-camera tracklets of the same GT identity—is pre-specified purely as Tier D co-reported context. Finally, Claim 1 wording is presented per cell without the informal phrase "when the topology is incomplete" after Claim 1c turned out not distinguishable and oracle favored gating in cams11 full (Section 5); no numerical verdict changes.


## 5 Confirmatory results

All primary confirmatory results (Tier C) derive from a single frozen test run over scenes s14, s17, and s19 (ground-truth tracklet front end; hyperparameters tuned on the six labelled scenes of the same network; 95% 30 s within-scene block bootstrap BCa intervals without multiplicity adjustment; Section 4.3). Every fixed-match IDF1 comparison yielded reliable BCa quantiles.

### 5.1 Main test table

Fig. 4 plots pooled test IDF1 across all arms and cells, and **Table 4** reports pooled IDF1 alongside co-reported hand-off precision, recall, and F1 over 1,128 GT cross-camera hand-off pairs in cams11 and 2,948 in cams16. Because $n_{\mathrm{gt}} = n_{\mathrm{pred}}$ identically on GT tracklets, $\mathrm{IDP} = \mathrm{IDR} = \mathrm{IDF1}$.

*Fig. 4. Pooled MTMMC test IDF1 across all 27 rows and four cells (a00 omitted: 0.5922 in cams11, 0.3783 in cams16; dashed reference line marks A01; Cho and Lin native scoring run in plain only; Lin gt uses GT adjacency; GT tracklets, same-network tuned values).*

**Table 4.** Pooled test IDF1 and co-reported hand-off precision, recall, and F1 across full (primary) and plain (secondary) protocols on cams11 and cams16 (GT tracklet front end, same-network tuned values; Tier C/D). Lin gt uses GT camera adjacency; zero association (a00) predicts no hand-off links, leaving hand-off precision undefined (—).

| Row | cams11 IDF1 | cams11 hand-off P / R / F1 | cams16 IDF1 | cams16 hand-off P / R / F1 |
|---|---|---|---|---|
| Zero association (a00) | 0.5922 | — / 0.0000 / 0.0000 | 0.3783 | — / 0.0000 / 0.0000 |
| A01, full | 0.6760 | 0.2883 / 0.1871 / 0.2269 | 0.5173 | 0.3837 / 0.2741 / 0.3198 |
| A01, plain | 0.6555 | 0.1975 / 0.2881 / 0.2344 | 0.4477 | 0.1985 / 0.2225 / 0.2098 |
| Learned + additive, full | 0.7022 | 0.7121 / 0.3245 / 0.4458 | 0.5445 | 0.5236 / 0.4240 / 0.4686 |
| Learned + additive, plain | 0.6516 | 0.3211 / 0.3413 / 0.3309 | 0.4672 | 0.2633 / 0.2534 / 0.2583 |
| Learned + tuned gate, full | 0.7069 | 0.7176 / 0.3351 / 0.4569 | 0.4946 | 0.6045 / 0.3786 / 0.4656 |
| Learned + tuned gate, plain | 0.6276 | 0.4124 / 0.4184 / 0.4154 | 0.4385 | 0.3483 / 0.2737 / 0.3066 |
| Learned + gate α = 0.6, full | 0.6837 | 0.6317 / 0.3528 / 0.4528 | 0.4764 | 0.5593 / 0.3881 / 0.4582 |
| Learned + gate α = 0.6, plain | 0.6169 | 0.3702 / 0.3768 / 0.3735 | 0.4260 | 0.3023 / 0.2629 / 0.2812 |
| Oracle + additive, full | 0.7595 | 0.7704 / 0.5957 / 0.6719 | 0.5764 | 0.5985 / 0.5132 / 0.5526 |
| Oracle + additive, plain | 0.6740 | 0.4885 / 0.5860 / 0.5328 | 0.4671 | 0.3350 / 0.3202 / 0.3274 |
| Oracle + tuned gate, full | 0.7904 | 0.7745 / 0.6392 / 0.7004 | 0.5483 | 0.6500 / 0.5305 / 0.5842 |
| Oracle + tuned gate, plain | 0.6548 | 0.6588 / 0.6480 / 0.6534 | 0.4212 | 0.6221 / 0.3416 / 0.4410 |
| Oracle + gate α = 0.6, full | 0.7579 | 0.6770 / 0.6002 / 0.6363 | 0.5197 | 0.5968 / 0.5214 / 0.5565 |
| Oracle + gate α = 0.6, plain | 0.6480 | 0.5946 / 0.5833 / 0.5889 | 0.4176 | 0.5994 / 0.3324 / 0.4277 |
| Cho (1.0 s) + additive, full | 0.6968 | 0.4403 / 0.3200 / 0.3707 | 0.5307 | 0.4901 / 0.3860 / 0.4319 |
| Cho (1.0 s) + additive, plain | 0.6517 | 0.2553 / 0.3777 / 0.3047 | 0.4524 | 0.2386 / 0.2670 / 0.2520 |
| Cho (3 s) + additive, full | 0.6875 | 0.4732 / 0.3768 / 0.4195 | 0.5373 | 0.4935 / 0.4013 / 0.4426 |
| Cho (3 s) + additive, plain | 0.6552 | 0.2261 / 0.3307 / 0.2686 | 0.4660 | 0.2621 / 0.2439 / 0.2527 |
| Lin all + additive, full | 0.6870 | 0.3359 / 0.2367 / 0.2777 | 0.5198 | 0.3710 / 0.2785 / 0.3182 |
| Lin all + additive, plain | 0.6517 | 0.2247 / 0.3271 / 0.2664 | 0.4469 | 0.1985 / 0.2232 / 0.2101 |
| Lin gt + additive, full | 0.6924 | 0.3974 / 0.3005 / 0.3422 | 0.5190 | 0.3964 / 0.3114 / 0.3488 |
| Lin gt + additive, plain | 0.6558 | 0.2334 / 0.3404 / 0.2770 | 0.4475 | 0.2070 / 0.2320 / 0.2188 |
| Cho (1.0 s), native, plain | 0.6048 | 0.6429 / 0.2323 / 0.3412 | 0.3977 | 0.7683 / 0.2605 / 0.3891 |
| Cho (3 s), native, plain | 0.6123 | 0.7047 / 0.3174 / 0.4377 | 0.4110 | 0.6843 / 0.2941 / 0.4114 |
| Lin all, native, plain | 0.6112 | 0.2860 / 0.1427 / 0.1904 | 0.3957 | 0.2543 / 0.0899 / 0.1328 |
| Lin gt, native, plain | 0.6071 | 0.4189 / 0.1968 / 0.2678 | 0.3932 | 0.2866 / 0.1075 / 0.1564 |

### 5.2 Per-cell confirmatory verdicts

Fig. 5 plots 30 s block BCa confidence intervals against the −0.010 non-inferiority margin [55], and **Table 5** lists all pre-specified verdicts. Exactly four rows hit the 0.002 boundary flag across the entire test suite: Claim 1a (cams11 full robust lower bound +0.0003), learned + additive minus Cho (1.0 s) + additive (cams16 full lower bound +0.0001; cams11 plain non-inferiority lower bound −0.0099 against −0.010, leaving Claim 2 undetermined via Lin all/Lin gt), plus the Tier D co-reported comparison learned + additive minus fixed α = 0.60 gate in cams11 full (+0.0185, [+0.0020, +0.0341], lower bound +0.00198 < 0.002).

*Fig. 5. Forest plot of (a) fixed-match IDF1 and (b) co-reported hand-off F1 differences across 30 s block BCa 95% confidence intervals against the −0.010 non-inferiority margin [55] (GT tracklets, same-network tuned values).*

**Table 5.** Per-cell confirmatory verdicts on fixed-match IDF1 (30 s block BCa, non-inferiority margin 0.010, GT tracklet front end, same-network tuned values; Tier C). Note: "interval excludes 0, scenes inconsistent" indicates that the 95% CI excludes zero while test scenes disagree in sign, yielding not distinguishable under the pre-specified robust rule.

| Claim | cams11 full | cams11 plain | cams16 full | cams16 plain |
|---|---|---|---|---|
| 1a Learned + additive − A01 (non-inf.) | not worse than (robust: higher, borderline) | undetermined (not distinguishable) | not worse than (robust: higher) | not worse than (robust: higher) |
| 1b Learned + tuned gate − A01 (non-blind) | higher | lower | not distinguishable (interval excludes 0, scenes inconsistent) | not distinguishable |
| 1c Learned + additive − learned + tuned gate | not distinguishable | higher | higher | higher |
| Reference: Oracle + additive − oracle + tuned gate | lower | higher | higher | higher |
| 2 vs Cho (1.0 s) / Lin all / Lin gt (worst of three; Lin gt uses GT adjacency) | undetermined | undetermined | not worse than | not worse than |
| 2w Adding Cho wide bins (3 s) | undetermined | undetermined | not worse than | not worse than |
| 3a Oracle + additive − A01 | higher | higher | higher | higher |
| 3b Learned + additive − oracle + additive | lower | lower | lower | not distinguishable |

### 5.3 Additive prior and tuned gate vs appearance baseline (1a, 1b)

On Claim 1a, learned + additive prior is not worse than A01 (margin 0.010) in cams11 full (+0.0261 [+0.0003, +0.0498], 3/3 scenes; robust higher, borderline), cams16 full (+0.0272 [+0.0176, +0.0372], 3/3), and cams16 plain (+0.0195 [+0.0084, +0.0302], 3/3), and undetermined in cams11 plain (−0.0040 [−0.0153, +0.0071], 1/3). On non-blind Claim 1b, learned + tuned gate is higher than A01 in cams11 full (+0.0309 [+0.0056, +0.0506], 3/3), lower in cams11 plain (−0.0279 [−0.0425, −0.0153], 0/3), and not distinguishable in cams16 full (−0.0227 [−0.0359, −0.0099], 1/3 positive: interval excludes 0, scenes inconsistent) and cams16 plain (−0.0092 [−0.0232, +0.0031], 1/3). Against pre-specified directional expectations, 1a held non-inferior in cams11 full, whereas cams16 full realized roughly half to 60% of the tune-split gaps (+0.0272 test vs +0.0516 / +0.0427 standard/nested tune).

### 5.4 Additive prior vs tuned window gate (1c and oracle reference)

Under the learned topology, additive scoring yields higher test IDF1 than the tuned window gate in cams11 plain (+0.0239 [+0.0108, +0.0389], 3/3), cams16 full (+0.0499 [+0.0355, +0.0640], 3/3), and cams16 plain (+0.0287 [+0.0139, +0.0457], 3/3), and is not distinguishable in cams11 full (−0.0048 [−0.0202, +0.0099], 1/3). On the GT oracle topology, additive scoring shows higher IDF1 in cams11 plain (+0.0191 [+0.0086, +0.0303], 3/3), cams16 full (+0.0281 [+0.0116, +0.0443], 3/3), and cams16 plain (+0.0459 [+0.0337, +0.0581], 3/3), whereas tuned gating achieves higher IDF1 in cams11 full (−0.0309 [−0.0491, −0.0127], 0/3). These Tier C contrasts reflect both search-budget differences (Section 4.2) and candidate restriction (Section 3.5), decomposed further under equal budgets and fixed candidate sets in Section 6.8.

### 5.5 Self-supervised topology baselines (Claims 2 and 2w)

Under shared additive scoring, learned EM is not worse than Cho (1.0 s and 3 s; unstated bin width in source), Lin all, and Lin gt (GT adjacency) within 0.010 in both cams16 cells (+0.0072 to +0.0255 in full; +0.0012 to +0.0203 in plain), while staying undetermined in both cams11 cells (point diffs +0.0054 to +0.0151 with lower bounds −0.0240 to −0.0141 in full; −0.0042 to −0.0001 with lower bounds −0.0162 to −0.0099 in plain). Robust pairwise tags in cams16 are higher against Lin all and Lin gt (+0.0197 to +0.0255) and Cho 1.0 s (+0.0138 [+0.0001, +0.0278] borderline in full; +0.0148 [+0.0037, +0.0252] in plain), yet not distinguishable against Cho 3 s (+0.0072 [−0.0051, +0.0193] full; +0.0012 [−0.0071, +0.0090] plain).

### 5.6 Supervised oracle benchmark (Claims 3a and 3b)

Oracle + additive yields higher IDF1 than A01 in all four cells (3/3 scenes each): +0.0835 [+0.0618, +0.1032] (cams11 full), +0.0184 [+0.0074, +0.0320] (cams11 plain), +0.0591 [+0.0466, +0.0740] (cams16 full), and +0.0194 [+0.0108, +0.0289] (cams16 plain). Learned EM sits reliably below this supervised oracle upper bound in cams11 full (−0.0574 [−0.0764, −0.0376], 0/3), cams11 plain (−0.0224 [−0.0369, −0.0109], 0/3), and cams16 full (−0.0319 [−0.0460, −0.0190], 0/3), and is not distinguishable in cams16 plain (+0.0001 [−0.0099, +0.0099], 1/3).

### 5.7 Hand-off F1 and metric divergence vs IDF1 (Tier D)

Co-reported hand-off F1 decides zero claims (Fig. 5b). Learned + additive exceeds A01 on hand-off F1 across all four cells (0.4458 vs 0.2269, 0.3309 vs 0.2344, 0.4686 vs 0.3198, 0.2583 vs 0.2098). Conversely, relative to tuned gating, additive hand-off F1 is not distinguishable in cams11 full (−0.0111), cams16 full (+0.0030), and oracle cams11 full (−0.0285, scenes inconsistent), and is lower across the remaining five comparisons (including −0.0845 and −0.0483 under learned plain, and −0.1206 and −0.1136 under oracle plain). In five of the six cells where additive outperforms gating on IDF1, gating achieves higher pairwise hand-off F1 by filtering out non-window false links at higher precision (0.7176 vs 0.7121 in cams11 full; 0.6045 vs 0.5236 in cams16 full), whereas unconstrained additive links accumulate higher global IDTP continuity across missed edges (decomposed in worker-hours in Section 6.8). In cams11 plain, Cho 3 s hand-off F1 is disregarded by rule (λ = 0.02).

### 5.8 Descriptive history-length curves (Tier D)

Holding hyperparameters frozen over $k \in \{1, 2, 4, 6\}$ tune-scene history subsets (Fig. 6, job means unweighted across scenes), cams16 full IDF1 differences over A01 fall from +0.0281 ($k = 6$) to +0.0108 ($k = 1$) for learned + additive and drop much more sharply from −0.0196 ($k = 6$) to −0.0870 ($k = 1$) for learned + tuned gate, while per-scene camera-edge F1 falls from 0.788 to 0.559. History length captures combined sample-size and parameter-mismatch effects rather than pure topology sparsity; pre-test threshold-matching checks (0.90 vs 0.85 full, 0.85 vs 0.80 plain) and all secondary test tables (27 rows, system-level plain comparisons vs Cho/Lin native scoring, interval mismatches, and job counts) appear in Supplementary S6–S7.

*Fig. 6. Descriptive history-length curves over $k \in \{1, 2, 4, 6\}$ tune-scene subsets with frozen full-history thresholds (18/45/45/3 jobs; Tier D): (a) mean test IDF1 differences relative to A01; (b) learned camera-link precision, recall, and F1 measured against per-scene test GT transitions (edges with $\geq 3$ transitions).*


## 6 Exploratory analyses, predicted-front-end diagnostics, and post-hoc controls

All results in Sections 6.1–6.6 operate on the MTMMC GT tracklet front end (Tier P, tune or dev s01 without inferential claims); in Sections 6.5–6.6, "larger" denotes a positive six-fold tune mean with at most one negative fold ("smaller" mirrored; "not separated" otherwise; magnitudes under 0.010 noted). Section 6.7 (Tier T) presents predicted-front-end diagnostics, and Section 6.8 (Tier R) reports post-hoc orthogonal test controls with 10-scene LOSO-10 cross-validation (B = 10,000). None alters Section 5 verdicts.

### 6.1 Single-scene mechanism on dev s01 (Tier P)

Re-running frozen configurations on dev s01 reproduced committed outputs identically. In cams16 full, 42 of 53 learned camera edges match the 48 history GT edges ($\geq 3$ transitions, $p_e \geq 0.05$, excluding self-edges), vs 25/44 for Cho (1.0 s), 24/59 for Lin all, 42/42 for Lin gt (restricted to GT edges), and 48/51 for oracle (Fig. 7a). Across 117 shared zone transitions between learned and oracle graphs, fitted windows cluster near the diagonal and widen for overlapping pairs extending below 0 s (Fig. 7b).

*Fig. 7. Learned versus reference topologies on dev s01 (cams16 full, frozen parameters): (a) directed camera edges compared against history GT transitions (green shared, crimson extra, grey missed); (b) fitted transit-window centres and extents over 117 shared cross-camera zone edges (amber marks oracle overlap windows extending below 0 s).*

Candidate-set restriction explains how scores diverge (Fig. 8). Whereas additive arms score all 961,688 A01 pairs on cams16 full (retaining 0.9938 of 1,132 GT hand-offs; 451/451 = 1.0000 on cams11), tuned gating admits only 12,330 learned and 10,979 oracle in-window pairs, cutting GT hand-off recall before matching to 0.6087 (learned) and 0.7429 (oracle; 0.5831 and 0.7849 on cams11; Fig. 8a). Within score distributions around each frozen $\theta$ (0.85 additive, 0.75 gate), non-matching pairs outnumber true matches overall while $\lambda\, g_{ab}$ lifts valid cross-camera matches across the threshold without discarding un-windowed links (Fig. 8b–d). Across the four workers changing cameras most often (workers 29, 19, 27, and 69; 81 ordered consecutive pairs = 75 cross-camera transitions + 6 re-entries; Fig. 9), A01, learned + additive, and learned + gate recover 26, 38, and 36 true links alongside 31, 23, and 20 wrong-worker next links (with worker 29's predicted cluster sequence illustrated in Fig. 10).

*Fig. 8. Candidate admission and score histograms on dev s01 (full protocol, frozen thresholds): (a) GT hand-off candidate recall prior to Hungarian matching (native plain Cho 1.0 s and Lin all included for reference); (b–d) score distributions for same-worker versus different-worker pairs in cams16 (log scale; dashed vertical lines mark tuned acceptance thresholds).*

*Fig. 9. Cross-camera association timelines for the four most mobile workers on dev s01 (workers 29, 19, 27, 69 under cams16 full, frozen values; green lines mark recovered hand-offs, dotted lines mark misses, and crosses indicate wrong-identity merges).*

*Fig. 10. Largest bounding-box crops across the first eight GT tracklets of worker 29 on dev s01 with head regions blurred, annotated with predicted cluster identities under A01, learned + additive, and learned + tuned gate [26].*

### 6.2 Placebo topology test (Tier P)

Re-tuning against degree-preserving shuffled topologies across tune scenes placed learned + additive above shuffled graphs in cams16 and cams11 full (near-zero difference in cams11 plain), confirming that genuine transition structure rather than generic score inflation drives gains (tune-only check).

### 6.3 Threshold and weight sensitivity grids (Tier P)

Moving tuned parameters by one grid step shows additive scoring less sensitive in 2 of 8 topology-by-cell panels under the pre-specified [0.75, 0.95] evaluation band (Table 6, Panel a), vs 0 of 8 for gating (shifting to 1 of 8 under an unconstrained ±2-step window where oracle cams11 full favors gating). Worst-neighbour drops are numerically larger for additive grids because optimal picks sit near distinct step scales (λ vs α). Dropping threshold filtering ($\theta = 0$) lowers gate IDF1 below tuned A01 across all four learned cells (−0.002 to −0.030). Under equalized common thresholds (0.75–0.95, Panel b), learned + additive stays positive across all thresholds on cams16 except two near-zero Cho 3 s points, whereas cams11 cells change sign across thresholds.

**Table 6.** Post-hoc parameter perturbation and common-threshold controls on the six MTMMC tune scenes (GT tracklets; Tier P).

(a) One-step parameter perturbation drop from selected grid maximum and no-threshold gate comparison (α fixed, θ = 0; positive folds of 6 in parentheses).

| Topology | Cell | Drop, additive | Drop, tuned gate | Gate without threshold − A01 | Pre-specified band summary |
|---|---|---|---|---|---|
| Learned | cams11 full | 0.039 | 0.026 | −0.002 (2/6) | not separated |
| Learned | cams11 plain | 0.041 | 0.012 | −0.030 (0/6) | not separated |
| Learned | cams16 full | 0.062 | 0.020 | −0.012 (1/6) | additive less sensitive |
| Learned | cams16 plain | 0.047 | 0.012 | −0.013 (0/6) | not separated |
| Oracle | cams11 full | 0.030 | 0.009 | +0.116 (6/6) | not separated (±2 step favors gate) |
| Oracle | cams11 plain | 0.020 | 0.004 | +0.021 (5/6) | not separated |
| Oracle | cams16 full | 0.058 | 0.017 | +0.031 (4/6) | not separated |
| Oracle | oracle plain (cams16) | 0.030 | 0.001 | −0.024 (0/6) | additive less sensitive |

(b) Equalized common-threshold control (λ frozen per arm, single shared threshold applied across 0.75–0.95; tune mean IDF1 diffs, positive folds of 6; Lin gt uses GT adjacency).

| Cell | Comparison (own frozen θ_A / θ_B) | Own frozen θ | 0.75 | 0.80 | 0.85 | 0.90 | 0.95 |
|---|---|---|---|---|---|---|---|
| cams11 full | Learned + add − A01 (0.90 / 0.85) | +0.026 (5/6) | +0.039 (6/6) | +0.002 (3/6) | +0.013 (5/6) | +0.047 (6/6) | +0.069 (6/6) |
| cams11 full | Learned + add − Cho 1.0 s + add | +0.007 (4/6) | +0.042 (6/6) | −0.008 (2/6) | −0.006 (1/6) | +0.034 (6/6) | +0.065 (6/6) |
| cams11 full | Learned + add − Lin gt + add | +0.011 (3/6) | +0.029 (6/6) | −0.001 (3/6) | −0.002 (2/6) | +0.031 (6/6) | +0.065 (6/6) |
| cams11 plain | Learned + add − A01 (0.85 / 0.80) | +0.003 (5/6) | −0.010 (1/6) | −0.005 (3/6) | +0.019 (6/6) | +0.018 (6/6) | +0.002 (5/6) |
| cams16 full | Learned + add − A01 (0.85 / 0.85) | +0.052 (6/6) | +0.033 (6/6) | +0.027 (6/6) | +0.052 (6/6) | +0.052 (6/6) | +0.026 (6/6) |
| cams16 full | Learned + add − Cho 1.0 s + add | +0.024 (6/6) | +0.021 (5/6) | +0.008 (5/6) | +0.024 (6/6) | +0.029 (6/6) | +0.015 (6/6) |
| cams16 full | Learned + add − Cho 3 s + add | +0.014 (6/6) | +0.004 (3/6) | −0.003 (3/6) | +0.014 (6/6) | +0.008 (4/6) | +0.005 (5/6) |
| cams16 plain | Learned + add − A01 (0.85 / 0.80) | +0.021 (6/6) | +0.010 (6/6) | +0.008 (4/6) | +0.028 (6/6) | +0.025 (6/6) | +0.008 (6/6) |

### 6.4 Symmetric topology selection and edge deletion (Tier P)

Symmetric topology selection ($V_{\mathrm{add}}$ vs $V_{\mathrm{gate}}$ under nested leave-one-scene-out on tune; Supplementary S2) shifts gaps only moderately relative to fixed topology selection (−0.0172 to +0.0349). When oracle edges are progressively removed (Fig. 11), uniform edge deletion shifts additive − tuned gate positively across all cells (≥ +0.010 by 20% deletion in cams16 full and cams11 plain, and across all four cells by 60% deletion), whereas rare-first deletion in cams11 full preserves gating until steep fragmentation; spurious added edges change tune means by under 0.010.

*Fig. 11. Oracle edge-completeness perturbation ($\Delta = \mathrm{additive} - \mathrm{tuned\ gate}$ IDF1 under nested leave-one-scene-out over tune scenes relative to full-oracle baselines above each panel; uniform random deletion across 5 seeds vs rare-first deletion; adding false edges shifts means by under 0.010).*

### 6.5 Synthetic camera-clock offsets (Tier P)

Synthetic inter-camera clock shifts within ±2 s (MTMMC hardware clock drift unmeasured; Supplementary S4) leave every additive − tuned gate contrast and every cams16 baseline contrast intact (magnitudes within 0.019; 6 small sign flips in cams11 plain within ±0.003). Across larger post-hoc offsets (6 seeds/condition, Fig. 12), those eight cams16 comparisons retain larger across 6/6 seeds at ±5 s and persistent ±10 s and in 0/6–4/6 seeds at ±25 s, whereas additive − tuned gate maintains larger in 30/30 patterns across cams16 and cams11 plain and turns larger in 6/6 cams11 full patterns at ±25 s where missing the shifted true window causes severe hard-gate rejection (Table S4.3 separates full 0.9805 from plain 0.5631 at baseline).

*Fig. 12. Synthetic camera-clock perturbation across tune scenes (frozen values; six random clock patterns per condition spanning ±5 s, ±10 s, ±25 s, ±10 s linear drift, and persistent ±10 s offsets; ±2 s pre-test tables in Supplementary S4).*

### 6.6 One-at-a-time sensitivity of Lin implementation choices (Tier P)

Varying open configuration parameters of [3] one at a time across 16 additive variants (excluding eps, which enters only Lin's native score; Supplementary S4), learned + additive remains larger than both Lin all and Lin gt across 16/16 variants in cams16 full and cams16 plain, whereas cams11 cells start not separated and fluctuate across variants.

### 6.7 Predicted tracklet front-end diagnostics (YOLO11l + ByteTrack; Tier T)

Replacing GT tracklets with untuned YOLO11l [27] + ByteTrack [28] detections across the six tune scenes plus dev s01 exposes an essential scope boundary (Fig. 13, Appendix A Table A.2). Under frozen GT parameters (F), 22 of 36 primary contrast categories shift across the four cells and 13 flip sign (8 switching from larger to smaller, 7 of those 8 below 0.010); across rules F, R1 (nested threshold reselection), and R2 (joint threshold/weight reselection), learned + additive − A01 stays larger in only 2 of 12 evaluations (+0.0161 frozen and +0.00998 under R1, both in cams16 full; 1 of 12 reaching $\ge 0.010$), whereas learned + tuned gate − A01 is smaller in 12 of 12 and learned + additive − gate stays larger in 12 of 12 (oracle reference larger in 10 of 12). Note that duplicate-box GT crediting under full merges adds an upper bound of 0.010–0.031 per scene and most predicted full links stay within single cameras; swapping GT-built history topologies alone does not restore GT-front-end gaps (Supplementary S3).

Three coupled error channels explain why untuned predicted tracklets attenuate additive gains (Appendix A Table A.3): (i) impure fragmentation elevates negative cosine 98th percentiles (0.880–0.882 vs 0.890–0.893 on GT) while lowering pure positive cosine means (0.7734 vs 0.8298 on cams16); (ii) noisy short fragments below 46 frames account for 21.2%–22.2% of predicted tracklets and remain unmapped to any GT worker in 52.7%–58.0% of cases (vs 19%–27% for tracklets of at least 46 frames), so filtering out short tracklets raises absolute IDF1 (0.2907 to 0.2993 for learned + additive in cams16 full) while shifting the gain over A01 only modestly (+0.0161 to +0.0175); and (iii) zero-gap same-camera splits raise apparent overlap rates without closing GT-front-end identity gaps (Supplementary S3 Table S3.4).

*Fig. 13. Predicted-tracklet front-end shift across the six MTMMC tune scenes: GT tracklets (filled circles) vs untuned YOLO11l + ByteTrack predictions (open circles) under frozen rule F (Tier T; full-panel differences remain exploratory because of duplicate GT credit up to 0.010–0.031 and within-camera link majority).*

### 6.8 Post-hoc orthogonal MTMMC controls (Delta-1–Delta-4 and multiplicity; Tier R)

To resolve whether uneven tuning budgets, inside-window $\alpha$ dilution ($\alpha = 0.90/0.95$), fixed EM window heuristics, candidate expansion, or limited 3-scene test power explain Section 5 patterns, we executed post-hoc orthogonal robustness controls on the frozen MTMMC GT front end (Table 7, B = 10,000 block bootstrap and 10-scene nested leave-one-scene-out LOSO-10; full breakdowns in Appendix A and Supplementary S8).

**Table 7.** Summary of post-hoc orthogonal MTMMC controls on GT tracklets (B = 10,000 30 s block BCa on test and 10-scene LOSO-10; Tier R).

| Control family | Cell | Comparison | Pooled diff (95% CI) | Consistent scenes | Control verdict |
|---|---|---|---|---:|---|
| Pure gate ($\alpha = 1.0$) | cams11 full | Learned additive − pure gate | +0.0022 [−0.0160, +0.0223] | 2/3 | interval contains 0 |
| Pure gate ($\alpha = 1.0$) | cams16 full | Learned additive − pure gate | +0.0490 [+0.0372, +0.0622] | 3/3 | higher |
| Equal 140-cell budget | cams16 full | Learned additive (140) − A01 | +0.0225 [+0.0103, +0.0356] | 3/3 | higher |
| Symmetric topology $V$ | cams16 full | Additive ($V_{\mathrm{add}}$) − gate ($V_{\mathrm{gate}}$) | +0.0418 [+0.0231, +0.0620] | 3/3 | higher |
| Delta-1 tuned window | cams11 full | Learned additive − tuned-win gate | −0.0096 [−0.0229, +0.0037] | 1/3 | interval contains 0 |
| Delta-1 tuned window | cams16 full | Learned additive − tuned-win gate | +0.0236 [+0.0086, +0.0384] | 3/3 | higher |
| Delta-2 $2\times 2$ candidate | cams16 full | Main effect $\mathcal{C}_{\mathrm{all}} - \mathcal{C}_{\mathrm{win}}$ | +0.0402 [+0.0317, +0.0494] | 3/3 | higher |
| Delta-2 $2\times 2$ form | cams16 full | Main effect additive − convex (fixed $\mathcal{C}$) | +0.0096 [+0.0010, +0.0177] | 3/3 | higher (near zero on oracle/plain) |
| Delta-4 LOSO-10 | cams11 full | Additive (140) − A01 (10 scenes) | +0.0124 [+0.0054, +0.0199] | 9/10 | Wilcoxon $p = 0.0059$ |
| Delta-4 LOSO-10 | cams16 full | Additive (140) − A01 (10 scenes) | +0.0464 [+0.0334, +0.0604] | 10/10 | Wilcoxon $p = 0.0020$ |
| Delta-4 LOSO-10 | cams16 full | Additive (140) − win-tuned gate | +0.0278 [+0.0128, +0.0402] | 9/10 | Wilcoxon $p = 0.0098$ |
| Delta-4 LOSO-10 | cams11 plain | Additive (140) − win-tuned gate | +0.0190 [+0.0143, +0.0247] | 10/10 | Wilcoxon $p = 0.0020$ |

Five control findings emerge (Table 7; Supplementary S6, S8): (1) pure binary gating (α = 1.0) closely tracks Section 5 tuned gating (cams16 full +0.0490, cams11 full +0.0022); (2) joint window-parameter selection across up to 2,520 gate configurations (Delta-1) narrows only part of the learned cams16 full gap (+0.0499 to +0.0236, still robustly higher, 3/3) while cams11 full stays interval contains 0 (−0.0096); (3) factorial 2 × 2 separation (Delta-2) verifies Section 3.5 directly—candidate retention outside fitted windows drives +0.0254 to +0.0450 on cams16, while additive vs convex weighting on a fixed candidate set stays near zero on oracle and plain rows (−0.0046 to +0.0192 overall); (4) Delta-3 transition decomposition shows additive scoring achieves out-of-window exact/connected recall of 0.193 / 0.197 (vs 0.000 / 0.002 for tuned gating on cams16 full) and gains +72,862 to +138,301 cross-camera IDTP boxes (+1.75 to +3.32 w-min/wh across window-tuned and fixed gates), explaining why IDF1 rises even where gated hand-off F1 is higher, while prior weight splits w_p from 0.00 to 1.00 shift IDF1 marginally; and (5) pooling all 10 MTMMC labelled scenes in LOSO-10 (Delta-4, equal 140-cell budgets) shows learned additive exceeding A01 on 9/10 to 10/10 scenes in cams11 full, cams16 full, and cams16 plain (Wilcoxon p <= 0.0059) and exceeding both 140-cell and window-tuned gates across 7/10 to 10/10 scenes (Wilcoxon p <= 0.0195 outside cams11 full vs window-tuned gate 7/10, p = 0.1055). Finally, B = 10,000 multiplicity controls (36 confirmatory pairs: BH-FDR <= 0.05 holds for 24/36 IDF1 and 32/36 hand-off F1 comparisons; Holm holds for 11/36 and 31/36), 60 s studentized-vs-BCa comparisons (4 flips), re-matched IDF1 (3/40 cams11 shifts), and the four-variant s17 GT cleaning counterfactual (max |ΔIDF1| = 0.000437, zero verdict flips) leave all Section 5 qualitative patterns intact (Supplementary S6).


## 7 Exploratory three-site construction-site study

Sections 3–6 analyze the labelled MTMMC factory network primarily on GT tracklets. To probe transfer outside that benchmark without target-site worker identity supervision (Tier L; exploratory, not confirmatory), we conducted an external three-site study across 25 active cameras using real automated detector/tracker tracklets, Stage-2 empirical transition graphs, and Stage-3 100%-census blinded pairwise judgments.

### 7.1 Sites, de-identified tracklet curation, and unlabelled calibration

The evaluation spans three active construction sites (Appendix B Table B.1): site-SH (Shanghai; 29.83 min across 8 ground gate/haul cameras, excluding 1 perimeter wall stream L32858634 and 7 elevated tower-crane/hook cameras), site-JN (Jinan; 60.00 min across 10 yard and gate cameras after excluding 2 indoor office cameras ch26 and ch27 recording administrative staff without hard hats), and site-XA (Xi'an; 29.83 min across 7 workface cameras comprising 5 isolated views plus 1 adjacent pair AF5939247–J72304719 at −0.6 s median transition lag, yielding 20 of 21 camera pairs with zero empirical transitions as a sparse negative control).

Wall-clock OCR grid alignment covered 99.77%–100.0% of frames on site-SH (median grid error 6.7–23.5 ms), 45.19%–93.74% on site-JN (17.5–59.5 ms), and 36.51%–100.0% on site-XA (7.1–23.0 ms; full 25-camera slot gaps in Supplementary S8 Table S8.6). Automated Stage-1 detection and tracking produced 6,309 raw tracklets (at least 5 detections), reduced to 3,362 keep tracklets (511, 2,389, and 462 before Stage-2 pruning) and finalized after a Stage-2 visual curation pass of at most 8 h (editing 148 tracklets: 82 cropped, 66 dropped, 188 bad crops removed) at 3,296 cleaned tracklets (505, 2,330, and 461; 37,278 crops). Stage-2 pairwise review of 438 candidate cross-camera transitions yielded 19 undirected (25 directed) empirical corridor edges (11 on site-SH, 7 on site-JN, 1 overlapping pair on site-XA; 53 rated unsure).

To deposit visual audit records safely under Restricted Academic Access (Declarations), all 7,168 visualization crops and context strips (511, 2,611, and 462 per-site pairs) were processed using an ensemble three-model face-redaction pipeline (precise_face_ensemble_v4 combining YOLOv8m-face, YOLO11m-pose, and YuNet [65] with side-profile pose rescue, rear-pose veto, shoulder/torso false-positive veto, irreversible pixelation/Gaussian blur, Blake2b dithering, and OSD strip scrubbing; Fig. 14a). Replacing raw crops with face-redacted visualizations preserves OSNet-AIN appearance self-similarity (mean cosine 0.9968–0.9991 across all three sites; Appendix B Table B.2). Across 120 stratified audit crops (40 per site), blinded visual audit recorded 0/120 identifiable face leaks (0.00%, Wilson 95% CI [0.00%, 3.10%]; 21 fully masked, 9 minor non-identifiable edge exposure, 90 rear or overhead views without visible faces left cleanly unblurred, and 0/120 misplaced non-face blurs).

*Fig. 14. De-identified construction-site visualizations (three-model face ensemble redaction): (a) representative entry and exit camera scenes across site-SH, site-JN, and site-XA; (b) site-SH Stage-3 blinded hand-off example (L32858653 to L32859255, true transition vs same-PPE distractor); (c) site-JN Stage-2 and learned-plain corridor (ch11 to ch16, missed by full learned topology under self-edge dilution) vs ch14 to ch12 different-worker distractor.*

Both deployment regimes operate with zero target-site worker IDs (equations in Appendix B.1). Regime F freezes MTMMC cams11 parameters unchanged. Regime S (pre-specified for deployment) sets an outdoor 180 s E0 horizon (no same-camera overlap in E0, signed share 0.25, minimum 3 signed transitions, maximum out-degree 3 per camera, minimum sample 8) and maps each MTMMC cosine threshold via quantile matching over unlabelled same-camera overlapping tracklet pairs (615, 5,498, and 467 pairs; necessarily different workers) anchored to N = 155,563 MTMMC predicted-front-end tune negative pairs (yielding site thresholds 0.9098, 0.8867, and 0.9093 at MTMMC 0.85; finite-cluster bootstrap CIs in Appendix B Table B.1). Both regimes still originate from values tuned on MTMMC labelled tune scenes.

### 7.2 Topology recovery under frozen and site-calibrated regimes

**Table 8.** Complete 30-row construction-site topology recovery against Stage-2 empirical transition graphs (3 sites × 2 regimes × 5 methods, zero target-site worker IDs; Tier L).

| Site | Regime | Method | Undir P / R / F1 (TP/Ref) | rec >= 2 recall | Null spec (FP/Null) | Self-edges |
|---|---|---|---|---:|---|---:|
| site-SH | F | Cho (1.0 s) | 0.333 / 0.091 / 0.143 (1/11) | 1/8 | 0.882 (2/17) | 0 |
| site-SH | F | Cho (3 s) | 0.500 / 0.364 / 0.421 (4/11) | 4/8 | 0.765 (4/17) | 0 |
| site-SH | F | Lin all | 0.833 / 0.455 / 0.588 (5/11) | 5/8 | 0.941 (1/17) | 0 |
| site-SH | F | Learned full | 1.000 / 0.273 / 0.429 (3/11) | 3/8 | 1.000 (0/17) | 25 |
| site-SH | F | Learned plain | 1.000 / 0.273 / 0.429 (3/11) | 3/8 | 1.000 (0/17) | 0 |
| site-SH | S | Cho (1.0 s) | 1.000 / 0.091 / 0.167 (1/11) | 1/8 | 1.000 (0/17) | 0 |
| site-SH | S | Cho (3 s) | 1.000 / 0.182 / 0.308 (2/11) | 1/8 | 1.000 (0/17) | 0 |
| site-SH | S | Lin all | 1.000 / 0.455 / 0.625 (5/11) | 5/8 | 1.000 (0/17) | 0 |
| site-SH | S | Learned full | 1.000 / 0.455 / 0.625 (5/11) | 5/8 | 1.000 (0/17) | 24 |
| site-SH | S | Learned plain | 0.857 / 0.545 / 0.667 (6/11) | 6/8 | 0.941 (1/17) | 0 |
| site-JN | F | Cho (1.0 s) | 0.143 / 0.143 / 0.143 (1/7) | 0/1 | 0.842 (6/38) | 0 |
| site-JN | F | Cho (3 s) | 0.214 / 0.429 / 0.286 (3/7) | 0/1 | 0.711 (11/38) | 0 |
| site-JN | F | Lin all | 0.160 / 0.571 / 0.250 (4/7) | 1/1 | 0.447 (21/38) | 0 |
| site-JN | F | Learned full | 0.333 / 0.143 / 0.200 (1/7) | 0/1 | 0.947 (2/38) | 98 |
| site-JN | F | Learned plain | 0.143 / 0.286 / 0.190 (2/7) | 0/1 | 0.684 (12/38) | 0 |
| site-JN | S | Cho (1.0 s) | 0.000 / 0.000 / 0.000 (0/7) | 0/1 | 1.000 (0/38) | 0 |
| site-JN | S | Cho (3 s) | 0.000 / 0.000 / 0.000 (0/7) | 0/1 | 0.921 (3/38) | 0 |
| site-JN | S | Lin all | 0.000 / 0.000 / 0.000 (0/7) | 0/1 | 0.974 (1/38) | 0 |
| site-JN | S | Learned full | 0.000 / 0.000 / 0.000 (0/7) | 0/1 | 0.895 (4/38) | 52 |
| site-JN | S | Learned plain | 0.143 / 0.286 / 0.190 (2/7) | 1/1 | 0.684 (12/38) | 0 |
| site-XA | F | Cho (1.0 s) | 0.000 / 0.000 / 0.000 (0/1) | 0/0 | 0.950 (1/20) | 0 |
| site-XA | F | Cho (3 s) | 0.000 / 0.000 / 0.000 (0/1) | 0/0 | 0.800 (4/20) | 0 |
| site-XA | F | Lin all | 0.000 / 0.000 / 0.000 (0/1) | 0/0 | 0.850 (3/20) | 0 |
| site-XA | F | Learned full | 0.000 / 0.000 / 0.000 (0/1) | 0/0 | 1.000 (0/20) | 35 |
| site-XA | F | Learned plain | 0.000 / 0.000 / 0.000 (0/1) | 0/0 | 0.900 (2/20) | 0 |
| site-XA | S | Cho (1.0 s) | 0.000 / 0.000 / 0.000 (0/1) | 0/0 | 0.950 (1/20) | 0 |
| site-XA | S | Cho (3 s) | 0.000 / 0.000 / 0.000 (0/1) | 0/0 | 0.900 (2/20) | 0 |
| site-XA | S | Lin all | 0.000 / 0.000 / 0.000 (0/1) | 0/0 | 0.950 (1/20) | 0 |
| site-XA | S | Learned full | 0.000 / 0.000 / 0.000 (0/1) | 0/0 | 1.000 (0/20) | 21 |
| site-XA | S | Learned plain | 0.200 / 1.000 / 0.333 (1/1) | 0/0 | 0.800 (4/20) | 0 |

Table 8 and Fig. 15 compare frozen MTMMC transfer (Regime F) against unlabelled Regime S calibration across all 30 evaluations. Under Regime F, MTMMC thresholds generate severe over-linking on sparse yards (Lin all commits 21/38 null false positives on site-JN, specificity 0.447). Regime S curbs spurious edges across every site (Lin all null FPs drop from 21/38 to 1/38, spec 0.974; site-SH learned full F1 rises from 0.429 to 0.625 with 5/8 recurrent corridors and 0/17 null FPs, and learned plain reaches 0.667 with 6/8 recurrent; site-XA learned full holds 0/20 null FPs under both regimes). Two mechanisms explain site-JN: first, 52 of 57 zone edges in learned full (98 of 101 under F) are within-camera self-edges, diluting cross-camera shares below 0.05 (0/7 TP); second, our self-edge isolation control (Appendix B Table B.3, normalizing outgoing shares strictly across cross-camera edges) still recovers 0/7 cross-camera edges on site-JN, establishing that sparse cross-camera volume plus E0 exclusion—rather than self-edge normalization alone—limits full recall on that site. Meanwhile, shifting from F to S under learned plain on site-JN preserves exact F1 = 0.190 (2/7 TP) while swapping the weakly supported ch13–ch22 pair for the recurrent ch11–ch16 corridor (1/1 recurrent edge; 2/2 directed window hits). Stage-1 raw tracklets yield site-SH learned full F1 = 0.533, confirming curation robustness (Appendix B Table B.2).

*Fig. 15. Construction-site topology recovery under Regime S: (a) undirected adjacency matrices compared against Stage-2 empirical reference graphs (site-SH, site-JN, site-XA); (b) precision, recall, F1, and null specificity across methods and regimes; (c) fitted transit-window intervals of the learned, Cho and Lin topologies versus empirical human-timed medians.*

### 7.3 Blinded pairwise census, post-hoc controls, and open supplementary checks

Because construction sites lack global worker ID ground truth, IDF1 is undefined. Under Regime S (whole-window protocol W), we ran a 100%-census blinded visual pairwise audit over every symmetric-difference hand-off link across the three primary arms (A01, learned + additive, learned + tuned gate, predicting 82, 95, and 112 pooled cross-camera links across sites; 186-pair disagreement union = 21 resolved in Stage 2 + 165 unseen disagreements, 0 skipped; Table 9). Across the 165 unseen pairs, blinded judgments yielded 71 same, 72 different, and 22 unsure verdicts (69/47/3 on site-SH; 2/24/19 on site-JN; 0/1/0 on site-XA). A blinded 30-pair intra-rater repeat slice interleaved in the supplementary deck achieved 96.7% exact agreement (29/30; Cohen's $\kappa = 0.933$), and auditing the remaining 3 unanimous triad links yielded 2 same and 1 different (10/11 same across Stage-2 unanimous links).

**Table 9.** Construction-site association triad under Regime S (W protocol): 100% blinded disagreement census (known-only and unsure bounds), exact discordant 2×2 McNemar tests, 5-min cluster bootstrap 95% CIs, camera-pair jackknife SEs, K-matched controls, and post-pruning resolution (Tier L).

| Scope / Treatment | Add − A01 (ΔTP / ΔFP; 95% CI) | Gate − A01 (ΔTP / ΔFP; 95% CI) | Add − Gate (ΔTP / ΔFP; 95% CI; McNemar p) |
|---|---|---|---|
| site-SH (known-only; 81/88 Add/Gate vs 56 A01 links) | +20 / +5 ([+5, +35] / [−13, +23]) | +20 / +12 ([+8, +33] / [−9, +32]) | 0 / −7 ([−5, +6] / [−14, −2]; jack SE 3.79/4.66; p_FP = 0.1185) |
| site-JN (known-only; 14/24 Add/Gate vs 25 A01 links) | −3 / −10 ([−7, 0] / [−24, 0]) | −3 / −5 ([−7, 0] / [−17, +5]) | 0 / −5 ([0, 0] / [−12, +1]; jack SE 0.00/1.89; p_FP = 0.1797) |
| site-XA (known-only; 0/0 Add/Gate vs 1 A01 link) | 0 / −1 ([0, 0] / [−3, 0]) | 0 / −1 ([0, 0] / [−3, 0]) | 0 / 0 (p_FP = 1.0000) |
| **Pooled (known-only)** | **+17 / −6** ([+1, +32] / [−28, +15]; p_TP = 0.0604) | **+17 / +6** ([+4, +30] / [−19, +30]; p_TP = 0.0712) | **0 / −12** ([−5, +6] / [−22, −3]; jack SE 4.00/5.33; p_TP = 1.0000, **p_FP = 0.0227**) |
| Pooled (strict unsure-as-diff) | +17 / −4 | +17 / +13 | 0 / −17 |
| Pooled (lenient unsure-as-same) | +19 / −6 | +24 / +6 | −5 / −12 |
| Pooled K-matched Add_K(Gate) − Gate (K = 112; 0 unseen) | — | — | +1 / 0 ([−2, +4] / [−5, +5]; jack SE 4.12/1.90; p = 1.0000 / 1.0000) |
| Pooled K-matched Add − Gate_K(Add) (K = 95; 0 unseen) | — | — | +3 / −4 ([−2, +8] / [−17, +6]; jack SE 3.48/4.77; p = 0.5811 / 0.5235) |
| Post-pruning pooled (29 tr, 0 unseen; strict Add−Gate −7/−18) | +21 / −8 ([+6, +37] / [−33, +19]; p_TP = 0.0170) | +28 / +4 ([+11, +45] / [−19, +26]; p_TP = 0.0018) | −7 / −12 ([−10, −4] / [−21, −2]; jack SE 3.47/2.67; p_FP = 0.0576) |

Across all three sites under Regime S prior-transfer operating points (Table 9), learned + additive matches learned + tuned gate on known true hand-offs (+17 TP over A01 pooled known-only) while generating fewer false positives relative to both A01 (−6 FP) and tuned gating (0 / −12 ΔTP/ΔFP across the 51-pair symmetric difference; 5-min cluster CI [−22, −3], exact McNemar $p_{\mathrm{FP}} = 0.0227$; Fig. 14b–c). The false-positive reduction holds consistently on site-SH (0 / −7), site-JN (0 / −5), and under strict unsure handling (0 / −17, $p_{\mathrm{FP}} = 0.0060$; adversarial bound over unsure pairs $p_{\mathrm{FP}} \in [0.0005, 0.1221]$). Once all 23 and 12 previously unseen disagreements in the K-matched controls are resolved (0 unseen), matching total cross-camera link volume K makes additive and gated precision/recall not distinguishable (+1 / 0 at K = 112; +3 / −4 at K = 95; $p \ge 0.5235$), whereas matching the raw cosine cutoff without matching K (152 vs 112 links) raises both hits and false links (+11 / +17, 5 unseen; Appendix B Table B.4). Thus the Regime S advantage over tuned gating reflects selecting a more conservative operating volume (95 vs 112 links) without losing known true hand-offs. Representative association chains in Fig. 16 illustrate recovered vs false/unverified transitions across site-SH (L32859255–L32858653–L32859191/K98467919) and site-JN (A01 ch22–ch13–ch04–ch11 and ch14–ch12 vs learned ch16–ch12 and ch14–ch16–ch12 chains). On site-XA, both learned arms emit zero false cross-camera links (vs 1 FP for A01). Under lenient unsure-as-same, gating credits +5 additional unsure links on site-JN (ΔTP/ΔFP = −5 / −12).

During blinded review, 29 impure tracklets (77 contaminated crops: 24/72 on site-SH, 5/5 on site-JN, 0/0 on site-XA) were identified and removed post hoc with keep counts unchanged (Appendix B Table B.3). Re-running Regime S leaves learned full topology F1 identical (0.625 / 0.000 / 0.000; null spec 1.000 / 0.895 / 1.000), drops site-SH learned plain F1 from 0.667 to 0.600, and with all 35, 41, and 34 newly induced disagreements resolved (0 unseen) yields pooled known-only differences of +21 / −8 (Add − A01, $p_{\mathrm{TP}} = 0.0170$), +28 / +4 (Gate − A01, $p_{\mathrm{TP}} = 0.0018$), and −7 / −12 (Add − Gate, 5-min CI [−10, −4] / [−21, −2], $p_{\mathrm{FP}} = 0.0576$; strict −7 / −18, $p_{\mathrm{FP}} = 0.0096$; Table 9, Appendix B Table B.4, CF2 split counts in Supplementary S8). Across N = 7,261 unlinked cross-camera candidate pairs above the lower calibrated threshold ($\tau_{\mathrm{site}}(0.75) \le \cos < \tau_{\mathrm{site}}(0.85)$, gap $\le 180$ s), a stratified 30-pair sample yielded 1 same, 19 different, and 10 unsure verdicts (Horvitz–Thompson estimate 205.8 same pairs, 2.83%, SE 205.3). External inference remains bounded by single-network upstream tuning, incomplete Stage-2 reference graphs, sparse traffic on site-JN, and residual mutual misses below the lower threshold.

*Fig. 16. Representative top-3 predicted cross-camera worker chains across site-SH and site-JN under Appearance only (A01), Learned + additive, and Learned + tuned gate (color/line style marks Stage-2/Stage-3 blinded verdicts: green confirmed same worker, crimson confirmed different worker, amber unsure, slate-blue unverified unanimous link).*


## 8 Discussion

### 8.1 Why per-cell MTMMC verdicts split between gating and additive scoring

Across MTMMC GT tracklets under same-network tuning, both learned and oracle topologies give higher test IDF1 to the full-candidate additive prior than to tuned window gating across cams11 plain, cams16 full, and cams16 plain (Fig. 5), whereas in cams11 full the two usages are not distinguishable on the learned topology (−0.0048 [−0.0202, +0.0099]) and tuned window gating achieves higher IDF1 on the supervised oracle topology (−0.0309 [−0.0491, −0.0127]). Thus Claim 1 holds on cams16 and on non-overlapping cams11 plain without its informal incomplete-topology wording (Section 4.4), subject to search-budget differences (Section 4.2) resolved post hoc in Section 6.8.

Our mechanism checks explain both parts of this split. First, Section 3.5 established algebraically that on any fixed candidate set $\mathcal{C}$, weighted in-window scoring $\alpha s + (1-\alpha)A$ preserves the exact pairwise score order of additive scoring $s + \lambda' A$ ($\lambda' = (1-\alpha)/\alpha$). Confirming that derivation empirically, our factorial $2 \times 2$ test control (Section 6.8, Delta-2) isolates candidate retention ($\mathcal{C}_{\mathrm{all}}$ vs $\mathcal{C}_{\mathrm{win}}$) as the main driver on cams16 (+0.0402 full, +0.0254 plain for candidate expansion vs +0.0096 and +0.0033 for score formula on fixed candidates). Retaining out-of-window candidates recovers 0.193–0.197 of true un-windowed hand-offs vs 0.000–0.002 for window gates (Delta-3b) and prevents hard misses under missed edges (Section 6.4) or clock shifts (Section 6.5), lifting global IDTP by +72,862 to +138,301 boxes even when pairwise hand-off F1 favors gating (Fig. 5b, five of eight comparisons lower for additive). Under oracle cams11 full, however, accurately localized overlapping windows retain higher hand-off precision without heavy out-of-window misses, permitting tuned gating to excel (Table 5, LOSO-10).

### 8.2 Operational and safety implications for construction-site monitoring

Accessible non-retracted construction vision literature largely relies on appearance cues, fixed cutoffs, epipolar geometry, or manual building adjacency (Section 2.4), rarely testing unlabelled transition priors across disjoint outdoor yards. Integrating MTMMC benchmark controls with our exploratory three-site study highlights four domain-specific deployment implications for Automation in Construction practitioners:

- Matching error costs to construction applications (productivity vs safety): In multi-camera tracking, additive scoring and tuned gating trade precision against cross-camera recall in ways that map differently onto site tasks. Under Regime S, additive scoring matched gating's true hand-off recovery (+17 TP over A01 across sites) while cutting false cross-camera links (0 / −12 ΔTP/ΔFP; McNemar $p_{\mathrm{FP}} = 0.0227$)—and across MTMMC (Delta-3b), additive gains +1.75 to +3.32 worker-minutes of correctly tracked multi-camera identity per worker-hour. For productivity and crew cycle-time analytics, reducing identity fragmentation and false identity merges preserves cleaner crew trajectories; conversely, safety proximity alerts require high link precision at hazardous bottlenecks (excavators, hoist gates), where tuned gating can suppress spurious un-windowed links if transition corridors are densely covered (cams11 full) and unlinked false alarms carry high alert fatigue.
- Avoiding catastrophic false-link explosions via unlabelled site calibration: Freezing MTMMC thresholds unchanged (Regime F) generated 21/38 zero-transition false topology edges on site-JN (Lin all spec 0.447), because site appearance distributions differ markedly from indoor factory cameras. Same-camera negative-pair quantile matching (Regime S) curbed null false edges across all three sites without target-site worker IDs (21/38 to 1/38 on site-JN; site-SH learned full F1 0.429 to 0.625).
- Managing sparse-yard self-edge dilution and tracklet front-end quality: When outdoor camera traffic across disjoint zones is sparse (site-JN: 7 empirical edges over 60 min), permitting self-edges in EM full produced 52/57 within-camera zone edges and zero cross-camera recall; isolating self-edges (em_full_iso) alone still failed under sparse traffic and E0 exclusions (0/7), whereas plain excluding self-edges retained the ch11–ch16 corridor (F1 = 0.190). Practically, site pipelines must audit detector/tracker quality (Section 6.7, where untuned fragment noise attenuated MTMMC gains; 148 Stage-2 and 29 Stage-3 impure tracklets needed pruning), guard self-edge share ($\ge 0.25$), and verify camera clock sync (36.51%–100.0%).
- Worker privacy governance and responsible site deployment: Multi-camera worker re-identification across job sites implicates worker privacy, consent, and labor oversight norms (Declarations). Automating face-level redaction (precise_face_ensemble_v4) before archiving or reviewing site strips preserves downstream OSNet-AIN cosine stability (mean 0.9968–0.9991 across sites) while removing direct facial biometrics (0/120 identifiable face leaks, Wilson 95% CI [0.00%, 3.10%], and 0/120 misplaced blurs in blinded human visual audit), supporting non-punitive aggregate workflow analytics under explicit notice and Restricted Academic Access governance.

### 8.3 Relation to prior work

Previous arguments against hard spatio-temporal constraints [46] lacked controlled empirical isolation across topologies and protocols. Our MTMMC matrix confirms that hard gating is not universally inferior: on oracle cams11 full, tuned gating achieves higher IDF1 (+0.0309 over additive). Conversely, additive advantages on cams16 and site false-positive suppression cannot be attributed trivially to soft score smoothing [16,17]: MTMMC enforces $\mathrm{IDP}=\mathrm{IDR}$ via fixed tracklet counts, gating outperformed additive scoring in pairwise hand-off F1 across five of six cells where additive had higher IDF1, and candidate retention ($\mathcal{C}_{\mathrm{all}}$ vs $\mathcal{C}_{\mathrm{win}}$) proved far more decisive than smooth rescoring on fixed candidates (Section 6.8).

### 8.4 Limitations

Four structured limitations bound interpretation across evidence tiers:

1. Dependency on ground-truth tracklets on MTMMC (Tier T): Primary confirmatory MTMMC verdicts rely on GT tracklets (1.64–1.87 tracklets per camera-identity). Switching to untuned YOLO11l + ByteTrack tracklets shifted 22 of 36 frozen contrast categories (13 sign flips; Section 6.7, Fig. 13, Appendix A Table A.2), left only 2/12 learned additive contrasts larger than A01 (1/12 reaching 0.010), kept duplicate-box GT crediting bounds of 0.010–0.031 under full splits, and concentrated links within cameras, bounding benchmark extrapolation to raw end-to-end detectors without short-fragment filtering or tracker tuning.
2. Single-network tuning, search-budget asymmetry, and statistical power (Tier C/R): Baseline MTMMC grid sizes favored additive EM exploration (1,056/297 vs 140) while gates lacked multi-parameter window sweeps; post-hoc equal-budget 140-cell, window-tuned (Delta-1), and 10-scene LOSO-10 controls (Section 6.8) address these asymmetries inside MTMMC, yet every run still inherits single-factory network structure (cams11 ⊂ cams16 dependence, 3 test scenes precluding cluster Wald tests [64], and non-blinding disclosures in Section 4.4).
3. Exploratory three-site evaluation without ground-truth identities (Tier L): Construction sites lacked exhaustive worker IDs, precluding site IDF1 computation; Stage-2 empirical graphs contain 53 unsure edges, Stage-3 blinded auditing resolved 165 primary plus 285 supplementary disagreement/audit pairs (22 primary unsure; 0 unseen remaining in K-matched and post-pruning contrasts; 30-pair intra-rater $\kappa = 0.933$), and a 30-pair Horvitz–Thompson sample across 7,261 unlinked candidates above the lower cosine cutoff estimated 205.8 residual missed same-worker pairs (2.83%), while pairs below that cutoff remain unmeasured.
4. Clock synchronization and privacy-governance scope: Hardware MTMMC clock drift was unmeasured (motivating Section 6.5 perturbations); site OCR coverage varied down to 36.51% on one site-XA camera; and retrospective evaluation of routine construction CCTV remains bounded by de-identified Restricted Academic Access governance without individual worker identity ground truth (Declarations).


## 9 Conclusion

Across our pre-specified controlled benchmark on the 16-camera MTMMC factory network (GT tracklet front end, hyperparameters selected on six same-network labelled scenes, frozen test evaluation on three held-out scenes; Tier C), a full-candidate additive prior yields higher test IDF1 than tuned window gating under both pseudo-label EM and ground-truth oracle topologies in cams11 plain (+0.0239 / +0.0191), cams16 full (+0.0499 / +0.0281), and cams16 plain (+0.0287 / +0.0459), whereas in cams11 full the two usages are not distinguishable on learned EM (−0.0048) and tuned window gating achieves higher IDF1 on the supervised oracle (−0.0309). Relative to appearance-only baseline A01, learned + additive prior is non-inferior (0.010 margin) across three cells (robust higher, borderline in cams11 full; undetermined in cams11 plain) and non-inferior to Cho (1.0 s and 3 s; original bin width unstated), Lin all, and Lin gt (GT adjacency) across both cams16 cells (undetermined in cams11). Untuned predicted tracklets attenuate gains over A01 while learned additive scoring remains larger than gating across all four cells (Tier T, Section 6.7), and post-hoc orthogonal MTMMC controls (Tier R, Section 6.8) verify that candidate retention outside transit windows ($\mathcal{C}_{\mathrm{all}}$ vs $\mathcal{C}_{\mathrm{win}}$) drives +0.0254 to +0.0450 on cams16 and that equal-budget additive priors outperform A01 (9/10–10/10 scenes) and equal/window-tuned gates (7/10–10/10 scenes) on 10-scene nested LOSO-10.

Across three working construction sites (25 active cameras, 3,296 cleaned tracklets, zero target-site worker IDs; Tier L, exploratory), unlabelled same-camera negative-pair calibration (Regime S) eliminates excessive frozen-transfer false topology edges (Lin all null false positives falling from 21/38 to 1/38 on site-JN) and improves dense-site learned topology F1 (0.429 to 0.625 on site-SH), while revealing self-edge dilution on sparse corridors (52/57 self-edges on site-JN dropping full recall to 0/7 even after self-edge denominator isolation vs plain corridor recovery at 0.190). Across the Stage-3 186-pair blinded audit (known-only pooled), learned + additive matches learned + tuned gate on true hand-off recovery (+17 TP over A01) with fewer false links (0 / −12 pooled ΔTP/ΔFP; McNemar $p_{\mathrm{FP}} = 0.0227$). Practical site worker-tracking deployments must pair unlabelled threshold transfer with self-edge guards, front-end tracklet curation, wall-clock checks, and facial-redaction governance.


## Declarations

### CRediT authorship contribution statement

Bo Liu: Conceptualization, Methodology, Software, Formal analysis, Investigation, Data curation, Visualization, Writing – original draft, Writing – review & editing. Wei Wei: Data curation, Visualization, Writing – original draft, Writing – review & editing. Yujie Lu: Funding acquisition, Writing – review & editing.

### Declaration of competing interest

The authors declare no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.

### Funding

This work was supported by the National Key R&D Program of China (Grant No. 2024YFC3811100), the National Natural Science Foundation of China (Grant No. 52578373), and the Fundamental Research Funds for the Central Universities (Grant Nos. 2024-1-ZD-02 and 22120250350). This work was also sponsored by The Explorers Program of Shanghai (Basic Research Funding) under Grant 25TS1404700.

### Ethics statement

The external three-site construction dataset (`site-SH`, `site-JN`, and `site-XA`; 25 active cameras) records routine industrial operations under site-owner authorization. Automated three-model facial-organ ensemble redaction (`precise_face_ensemble_v4`, combining YOLOv8m-face, YOLO11m-pose, and YuNet with side-profile pose rescue, rear-pose veto, shoulder/torso veto, irreversible pixelation, Gaussian blur, cryptographic dithering, and OSD timestamp scrubbing) was applied across all 7,168 visual audit images/crops prior to human verification and archival packaging under Restricted Academic Access. Blinded human visual verification across 120 stratified crops confirmed `0/120` identifiable face leaks (`0.00%`, Wilson `95%` CI `[0.00%, 3.10%]`) and `0/120` misplaced non-face blurs. The recordings consist exclusively of retrospective, non-interventional observations from existing fixed safety-monitoring CCTV cameras deployed under routine site-operator notice for construction safety management; no experimental interventions, biometric databases, worker identifiers, payroll/HR linkages, or individual performance assessments were performed, and all raw video streams remain stored offline while archived audit derivatives were irreversibly face-redacted and date/project-scrubbed. Under institutional and journal guidelines governing retrospective non-interventional analysis of de-identified engineering operations footage, dedicated human-subjects institutional review board (IRB) approval and individual written informed consent were not required. Head-blurred illustrative crops from MTMMC scene `s01` (`Fig. 10`; eight bounding-box thumbnails) are reproduced strictly for non-commercial academic reporting within the publication allowance of Section 1(c) of the signed MTMMC Benchmark Use Agreement (executed 17 December 2024; [26]) and remain excluded from open-license or commercial reuse.

### Declaration of generative AI and AI-assisted technologies in the writing process

During the preparation of this work the authors used large language model assistants (OpenAI, Anthropic, Google Gemini) for literature screening assistance, experimental scripting checks, language editing, and LaTeX formatting under continuous author supervision. All experimental designs, data curations, statistical computations, numerical tables, and manuscript claims were independently verified and edited by the authors, who take full responsibility for the content of the publication.

### Data and code availability

The MTMMC factory benchmark [26] is available from its authors under a non-commercial academic license. Frozen pipeline code, configuration files (commit `4a3f458`), pre-specified rules (commit `b8ebe1d`, archived verbatim in `docs/analysis_spec_b8ebe1d.md` with SHA-256 provenance digests in `docs/FROZEN_PROVENANCE_SHA256.json`), and reproduction scripts are publicly archived at `https://github.com/LeoAKALiu/cnt-topology-mct` (release `v1.0.0`). For the three-site construction dataset (`site-study-v1`), derived trajectory embeddings, wall-clock alignment grids, cleaned tracklet geometry, Stage-2 empirical transition graphs, and Stage-3 blinded pairwise verification records are deposited alongside `precise_face_ensemble_v4` visual audit assets under Zenodo Restricted Academic Access (non-commercial + non-re-identification covenant; raw un-redacted facial images remain withheld locally) at `https://doi.org/10.5281/zenodo.24678082`.


## References

[1] Lv, J., Chen, W., Li, Q., Yang, C. (2018). Unsupervised Cross-Dataset Person Re-identification by Transfer Learning of Spatial-Temporal Patterns. CVPR 2018. https://doi.org/10.1109/cvpr.2018.00829.

[2] Li, J., Zhang, S. (2020). Joint Visual and Temporal Consistency for Unsupervised Domain Adaptive Person Re-identification. ECCV 2020 (LNCS). https://doi.org/10.1007/978-3-030-58586-0_29.

[3] Lin, Y.; Lockyer, S.; Evans, A.; Zarbock, M.; Zhang, N. (2025). City-scale multi-camera vehicle tracking system with improved self-supervised camera link model. Pattern Analysis and Machine Intelligence (ICPAMI 2024), Communications in Computer and Information Science (CCIS), Vol. 2323, Springer, pp. 67-76. https://doi.org/10.1007/978-981-96-3349-4_9.

[4] Cho, Y.-J., Kim, S.-A., Park, J.-H., Lee, K., Yoon, K.-J. (2019). Joint person re-identification and camera network topology inference in multiple cameras. Computer Vision and Image Understanding 180, 34-46. https://doi.org/10.1016/j.cviu.2019.01.003.

[5] Cheng, J.C.P.; Wong, P.K.-Y.; Luo, H.; Wang, M.; Leung, P.H. (2022). Vision-based monitoring of site safety compliance based on worker re-identification and personal protective equipment classification. Automation in Construction 139, 104312. https://doi.org/10.1016/j.autcon.2022.104312.

[6] Kim, D.; Lee, J.; Lee, D. (2026). Dual-Stage Graph-Based Association Framework for Cross-View Person Re-Identification in Construction Worker Monitoring. Buildings 16(4), 843. https://doi.org/10.3390/buildings16040843.

[7] Konstantinou, E., & Brilakis, I. (2018). Matching Construction Workers across Views for Automated 3D Vision Tracking On-Site. Journal of Construction Engineering and Management 144(7):04018061. https://doi.org/10.1061/(ASCE)CO.1943-7862.0001508.

[8] Zhang, B., Zhu, Z., Hammad, A., & Aly, W. (2018). Multi-View Matching for Onsite Construction Resources with Combinatorial Optimization. Proc. 35th ISARC, Berlin, pp. 1066-1072. https://doi.org/10.22260/ISARC2018/0148.

[9] Zhang, Q.; Wang, Z.; Yang, B.; Lei, K.; Zhang, B.; Liu, B. (2021). Reidentification-Based Automated Matching for 3D Localization of Workers in Construction Sites. Journal of Computing in Civil Engineering 35(6):04021019. https://doi.org/10.1061/(ASCE)CP.1943-5487.0000975.

[10] Li, R.-J.; Tsai, M.-H.; Tsai, L.-T.; Chen, Y.; Liang, C.-J. (2026). A Multi-Camera Human Tracking Framework for Safe Human-Robot Collaboration in Construction-Site Robotic Arm Operations. Proceedings of the 43rd ISARC.

[11] Ryu, Y.; Jeong, I.; Lim, S.; Kim, J.; Chi, S. (2025). Developing a Multi-Camera Analysis Methodology for People Counting in Buildings. 2025 European Conference on Computing in Construction (EC3) / CIB W78, Porto. https://doi.org/10.35490/EC3.2025.190.

[12] Khan, N.; Kim, D.; Kim, M.; Kim, D.; Lee, D. (2026). Message-passing framework for multi-camera worker tracking in construction. Automation in Construction 181, 106610. https://doi.org/10.1016/j.autcon.2025.106610.

[13] Wang, X.; Li, D.; Wang, J.; Tong, D.; Zhao, R.; Ma, Z.; Li, J.; Song, B. (2025). Continuous multi-target tracking across disjoint camera views for field transport productivity analysis. Automation in Construction 171, 105984. https://doi.org/10.1016/j.autcon.2025.105984.

[14] Ahn, S.; Seo, S.; Shin, Y.; Koo, C. (2026). Automated reliability-based multi-camera strategy for excavator tracking under dynamic occlusion using deep learning with instance segmentation. Automation in Construction 181, 106589. https://doi.org/10.1016/j.autcon.2025.106589.

[15] Liu, H.; Dong, P.; Guo, X.; Li, J.; Zhou, Y.; Wang, B. (2026). Unified framework for robust Person Re-Identification in complex construction environments. Automation in Construction 192, 107253. https://doi.org/10.1016/j.autcon.2026.107253.

[16] Wang, G., Lai, J., Huang, P., Xie, X. (2019). Spatial-Temporal Person Re-identification. Proceedings of the Thirty-Third AAAI Conference on Artificial Intelligence (AAAI-19), Vol. 33(01), pp. 8933-8940. https://doi.org/10.1609/aaai.v33i01.33018933.

[17] Ren, M., He, L., Liao, X., Liu, W., Wang, Y., Tan, T. (2021). Learning Instance-level Spatial-Temporal Patterns for Person Re-identification. ICCV 2021. https://doi.org/10.1109/iccv48922.2021.01466.

[18] Wu, Y., Wu, X., Li, X., Tian, J. (2021). MGH: Metadata Guided Hypergraph Modeling for Unsupervised Person Re-identification. ACM MM 2021. https://doi.org/10.1145/3474085.3475296.

[19] Zhang, Y., Lv, J., Liu, C., Cai, H. (2023). Graph based Spatial-temporal Fusion for Multi-modal Person Re-identification. ACM MM 2023, pp. 3736-3744. https://doi.org/10.1145/3581783.3613757.

[20] Kim, H.-G., Moon, Y.-H., Cho, Y.-J. (2026). Object re-identification via spatial-temporal fusion networks and causal identity matching. Computer Vision and Image Understanding 268, 104744. https://doi.org/10.1016/j.cviu.2026.104744.

[21] Hsu, H.-M., Cai, J., Wang, Y., Hwang, J.-N., Kim, K.-J. (2021). Multi-target multi-camera tracking of vehicles using metadata-aided re-ID and trajectory-based camera link model. IEEE Transactions on Image Processing 30, 5198-5210. https://doi.org/10.1109/TIP.2021.3078124.

[22] Liu, C., Zhang, Y., Luo, H., Tang, J., Chen, W., Xu, X., Wang, F., Li, H., Shen, Y.-D. (2021). City-scale multi-camera vehicle tracking guided by crossroad zones. CVPR Workshops 2021 (AI City Challenge), pp. 4124-4132. https://doi.org/10.1109/CVPRW53098.2021.00466.

[23] Tang, Z., Naphade, M., Liu, M.-Y., Yang, X., Birchfield, S., Wang, S., Kumar, R., Anastasiu, D., Hwang, J.-N. (2019). CityFlow: A city-scale benchmark for multi-target multi-camera vehicle tracking and re-identification. CVPR 2019. https://doi.org/10.1109/CVPR.2019.00900.

[24] Dietlmeier, J., Hu, F., Ryan, F., O'Connor, N. E., McGuinness, K. (2022). Improving Person Re-Identification with Temporal Constraints. IEEE/CVF WACV Workshops, pp. 540-549. https://doi.org/10.1109/WACVW54805.2022.00060.

[25] Li, P., Li, G., Yan, Z., Li, Y., Lu, M., Xu, P., Gu, Y., Bai, B., Zhang, Y. (2019). Spatio-temporal Consistency and Hierarchical Matching for Multi-Target Multi-Camera Vehicle Tracking. CVPR 2019 Workshops (AI City Challenge).

[26] Sanghyun Woo; Kwanyong Park; Inkyu Shin; Myungchul Kim; In So Kweon (2024). MTMMC: A Large-Scale Real-World Multi-Modal Camera Tracking Benchmark. Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 22335-22346. https://doi.org/10.1109/CVPR52733.2024.02108.

[27] Jocher, G.; Qiu, J. (2024). Ultralytics YOLO11. Software, version 11.0.0 (AGPL-3.0), GitHub (ultralytics/ultralytics).

[28] Yifu Zhang; Peize Sun; Yi Jiang; Dongdong Yu; Fucheng Weng; Zehuan Yuan; Ping Luo; Wenyu Liu; Xinggang Wang (2022). ByteTrack: Multi-object Tracking by Associating Every Detection Box. Computer Vision - ECCV 2022, LNCS, pp. 1-21. https://doi.org/10.1007/978-3-031-20047-2_1.

[29] Timothy Huang; Stuart Russell (1997). Object identification in a Bayesian context. Proceedings of IJCAI-97 (International Joint Conference on Artificial Intelligence), pp. 1276-1282.

[30] Vera Kettnaker; Ramin Zabih (1999). Bayesian multi-camera surveillance. Proceedings 1999 IEEE Computer Society Conference on Computer Vision and Pattern Recognition (CVPR), vol. 2, pp. 253-259. https://doi.org/10.1109/CVPR.1999.784638.

[31] Javed, O., Rasheed, Z., Shafique, K., Shah, M. (2003). Tracking across multiple cameras with disjoint views. ICCV 2003, pp. 952-957. https://doi.org/10.1109/ICCV.2003.1238451.

[32] Tieu, K., Dalley, G., Grimson, W. E. L. (2005). Inference of non-overlapping camera network topology by measuring statistical dependence. ICCV 2005, pp. 1842-1849. https://doi.org/10.1109/ICCV.2005.122.

[33] Andrew Gilbert; Richard Bowden (2008). Incremental, scalable tracking of objects inter camera. Computer Vision and Image Understanding 111(1):43-58. https://doi.org/10.1016/j.cviu.2007.06.005.

[34] Loy, C. C., Xiang, T., Gong, S. (2010). Time-delayed correlation analysis for multi-camera activity understanding. International Journal of Computer Vision 90(1):106-129. https://doi.org/10.1007/s11263-010-0347-5.

[35] Cho, Y.-J., Yoon, K.-J. (2019). Distance-based camera network topology inference for person re-identification. Pattern Recognition Letters 125, 220-227. https://doi.org/10.1016/j.patrec.2019.04.009.

[36] Cheng, K.; Liu, Q.; Tahir, R.; Wang, L.; Li, M. (2023). Logical Topology Inference via CPGCN Joint Optimizing With Pedestrian Re-Id. IEEE Transactions on Neural Networks and Learning Systems 34(8):5099-5111. https://doi.org/10.1109/TNNLS.2021.3125368.

[37] Lin, Y., Lockyer, S., Zhang, S., Stanek, F., Zarbock, M., Evans, A., Li, W., Wang, Y., Zhang, N. (2025). Edge assisted multi-camera vehicle tracking framework for real-time and scalable deployment (EASE-MCVT). arXiv:2511.13904 (v1 Nov 2025; v2 May 2026). arXiv:2511.13904.

[38] Kim, M., Park, K., Kim, J., Kweon, I. S. (2026). ARGOS: Who, Where, and When in Agentic Multi-Camera Person Search. ECCV 2026; arXiv:2604.12762.

[39] Wu, H.; Han, S.; Li, C.; Chen, S.; Xie, Z.; Wang, S. (2026). ReWorld-Track: A Recursive Event World Model for Language-Guided Multi-Camera Tracking. arXiv:2609.36677. arXiv:2609.36677.

[40] Mao, K.; Hong, X.; Fan, X.; Zuo, W. (2026). Language Supervised Multi-Camera Multi-Object Tracking. IEEE Transactions on Image Processing 35:6123-6138. https://doi.org/10.1109/TIP.2026.3699088.

[41] Wang, S.; Anastasiu, D. C.; Tang, Z.; Chang, M.-C.; Yao, Y.; Zheng, L.; et al. (2024). The 8th AI City Challenge. CVPR Workshops 2024.

[42] Tang, Z.; Wang, S.; Anastasiu, D. C.; Chang, M.-C.; Sharma, A.; Kong, Q.; Kobori, N.; et al. (2025). The 9th AI City Challenge. ICCV Workshops 2025. https://doi.org/10.1109/ICCVW69036.2025.00579.

[43] Kim, J.; Shin, W.; Park, H.; Choi, D. (2024). Cluster Self-Refinement for Enhanced Online Multi-Camera People Tracking. CVPR Workshops 2024 (8th AI City Challenge, Track 1).

[44] Xie, Z.; Ni, Z.; Yang, W.; Zhang, Y.; Chen, Y.; Zhang, Y.; Ma, X. (2024). A Robust Online Multi-Camera People Tracking System With Geometric Consistency and State-aware Re-ID Correction. CVPR Workshops 2024 (8th AI City Challenge, Track 1).

[45] Cherdchusakulchai, R.; Phimsiri, S.; Trairattanapa, V.; Tungjitnob, S.; Kudisthalert, W.; Kiawjak, P.; Thamwiwatthana, E.; Borisuitsawat, P.; et al. (2024). Online Multi-camera People Tracking with Spatial-temporal Mechanism and Anchor-feature Hierarchical Clustering. CVPR Workshops 2024 (8th AI City Challenge, Track 1).

[46] Specker, A.; Beyerer, J. (2022). Toward Accurate Online Multi-target Multi-camera Tracking in Real-time. EUSIPCO 2022 (European Signal Processing Conference). https://doi.org/10.23919/EUSIPCO55093.2022.9909670.

[47] Yoshida, R.; Okubo, J.; Fujii, J.; Amakata, M.; Yamashita, T. (2024). Overlap Suppression Clustering for Offline Multi-Camera People Tracking. CVPR Workshops 2024 (8th AI City Challenge, Track 1 winner).

[48] Yang, C.-Y.; Huang, H.-W.; Kim, P.-K.; Jiang, Z.; Kim, K.-J.; Huang, C.-I.; Du, H.; Hwang, J.-N. (2024). An Online Approach and Evaluation Method for Tracking People Across Cameras in Extremely Long Video Sequence. CVPR Workshops 2024 (8th AI City Challenge, Track 1).

[49] Kim, J.; Chi, S. (2020). Multi-camera vision-based productivity monitoring of earthmoving operations. Automation in Construction 112, 103121. https://doi.org/10.1016/j.autcon.2020.103121.

[50] Zhang, H.; Wu, Y. (2026). Worker Identity-Aware Tracking across Multiple Cameras Using Multimodal Data Fusion Techniques. Journal of Construction Engineering and Management 152(11). https://doi.org/10.1061/JCEMD4.COENG-18863.

[51] Jeon, Y.; Tran, D.Q.; Kulinan, A.S.; Kim, T.; Park, M.; Park, S. (2024). Vision-based motion prediction for construction workers safety in real-time multi-camera system. Advanced Engineering Informatics 62, 102898. https://doi.org/10.1016/j.aei.2024.102898.

[52] Zhao, W., Liu, Y., Wen, L., Huang, B. (2026). Domain adaptive person re-identification with spatiotemporal fusion towards real-world sparse surveillance. Advanced Engineering Informatics 73, 104535. https://doi.org/10.1016/j.aei.2026.104535.

[53] Gavin C. Cawley; Nicola L. C. Talbot (2010). On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation. Journal of Machine Learning Research 11, 2079-2107.

[54] Kevin Musgrave; Serge Belongie; Ser-Nam Lim (2020). A metric learning reality check. Computer Vision - ECCV 2020, Lecture Notes in Computer Science, pp. 681-699. https://doi.org/10.1007/978-3-030-58595-2_41.

[55] Gilda Piaggio; Diana R. Elbourne; Stuart J. Pocock; Stephen J. W. Evans; Douglas G. Altman; CONSORT Group (2012). Reporting of Noninferiority and Equivalence Randomized Trials: Extension of the CONSORT 2010 Statement. JAMA 308(24), 2594-2604. https://doi.org/10.1001/jama.2012.87802.

[56] Jesse Dodge; Suchin Gururangan; Dallas Card; Roy Schwartz; Noah A. Smith (2019). Show your work: Improved reporting of experimental results. Proceedings of EMNLP-IJCNLP 2019, pp. 2185-2194. https://doi.org/10.18653/v1/D19-1224.

[57] Kaiyang Zhou; Yongxin Yang; Andrea Cavallaro; Tao Xiang (2022). Learning Generalisable Omni-Scale Representations for Person Re-Identification. IEEE Transactions on Pattern Analysis and Machine Intelligence 44(9):5056-5069. https://doi.org/10.1109/TPAMI.2021.3069237.

[58] Longhui Wei; Shiliang Zhang; Wen Gao; Qi Tian (2018). Person Transfer GAN to Bridge Domain Gap for Person Re-identification. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 79-88. https://doi.org/10.1109/CVPR.2018.00016.

[59] Ergys Ristani; Francesco Solera; Roger S. Zou; Rita Cucchiara; Carlo Tomasi (2016). Performance Measures and a Data Set for Multi-target, Multi-camera Tracking. Computer Vision - ECCV 2016 Workshops (Benchmarking Multi-Target Tracking), LNCS, pp. 17-35. https://doi.org/10.1007/978-3-319-48881-3_2.

[60] Jonathon Luiten; Arne Hoffhues (2020). TrackEval (software). TrackEval (software), GitHub repository (JonathonLuiten/TrackEval).

[61] Josef Kittler; Mohamad Hatef; Robert P. W. Duin; Jiri Matas (1998). On combining classifiers. IEEE Transactions on Pattern Analysis and Machine Intelligence 20(3):226-239. https://doi.org/10.1109/34.667881.

[62] Hans R. Künsch (1989). The Jackknife and the Bootstrap for General Stationary Observations. The Annals of Statistics 17(3), 1217-1241. https://doi.org/10.1214/aos/1176347265.

[63] Bradley Efron (1987). Better Bootstrap Confidence Intervals. Journal of the American Statistical Association 82(397), 171-185. https://doi.org/10.1080/01621459.1987.10478410.

[64] A. Colin Cameron; Jonah B. Gelbach; Douglas L. Miller (2008). Bootstrap-based improvements for inference with clustered errors. Review of Economics and Statistics 90(3):414-427. https://doi.org/10.1162/rest.90.3.414.

[65] Wu, W.; Peng, H.; Yu, S. (2023). YuNet: A Tiny Millisecond-level Face Detector. Machine Intelligence Research 20(5):656-665. https://doi.org/10.1007/s11633-023-1423-y.

# Appendices

These in-text appendices summarize terminology mappings (`Appendix A`), predicted-front-end diagnostics (`Tier T`), post-hoc robustness test controls (`Tier R`), and external construction-site transfer equations, diagnostics, and unblinded checks (`Appendix B`, `Tier L`). Detailed archival tables appear in `Supplementary Material S1–S8`.

## Appendix A. Terminology Crosswalk, Predicted-Front-End Diagnostics, and Post-Hoc Robustness Controls

> **Evidence levels**: Tables A.1 provides archive code mapping; Tables A.2–A.3 report Tier T predicted-front-end diagnostics (`YOLO11l + ByteTrack`, six MTMMC tune scenes); Table A.4 summarizes Tier R post-hoc robustness test controls (evaluated on the frozen MTMMC GT front end). None modifies the Tier C verdicts in Section 5.

### Table A.1. Manuscript-to-archive method and protocol crosswalk

| Manuscript label | Archive row / comparison code | Definition and role |
|---|---|---|
| Zero association | `a00` | Within-camera tracklets kept distinct; zero cross-camera links (`IDF1` floor). |
| Appearance-only baseline (A01) | `a01_full`, `a01_plain` | Cosine appearance similarity only (`λ = 0`, no topology or time prior). |
| Learned + additive prior | `em_full`, `em_plain`, `em_bonus` | EM-inferred topology + soft additive KDE/histogram prior (`s + λ π`, full $\mathcal{C}_{\mathrm{all}}$). |
| Learned + tuned window gate | `em_gatea_full`, `em_gatea_plain` | EM topology with hard window gate and α-weighted prior inside window (`α = 0.90` full, `0.95` plain). |
| Learned + fixed gate (α = 0.6) | `em_gate_full`, `em_gate_plain` | Pre-specified α = 0.60 window gate (`Tier D` co-reported rows). |
| Learned + pure gate (α = 1.0) | `em_puregate_full`, `em_puregate_plain` | Window-only candidate restriction without inside-window prior bonus (`Tier R` control). |
| Window-tuned gate (Delta-1) | `em_gatea_tunedwin_*`, `em_gatea_bmatch_*` | Jointly selected window `(K_w, min_tr, min_pct, w_p, w_t)` and 140-cell budget match (`Tier R`). |
| Opponents (`Cho 1.0 s / 3 s`, `Lin all / GT`) | `cho`, `chow`, `lin_all`, `lin_gt` (`_bonus` for additive) | Unlabelled topology baselines under native scoring or additive scoring on their fitted topology. |
| Oracle topology | `oracle_bonus_*`, `oracle_gatea_*` | Ground-truth-fitted transition topology (`Claims 3a–3b` reference). |
| Protocols (`full` / `plain`) | `_full`, `_plain` | `full` retains same-camera re-entry and zero-gap overlap pairs; `plain` excludes both. |

### Table A.2. Primary contrasts on the predicted tracklet front end (`YOLO11l + ByteTrack`, six tune scenes; Tier T)

| Cell | Contrast | GT front end (`F`) | Predicted, frozen (`F`) | Predicted, reselected `τ` (`R1`) | Predicted, joint reselection (`R2`) |
|---|---|---|---|---|---|
| cams11 full | Learned + additive − A01 | +0.0257 (larger) | −0.0147 (smaller [switch]) | −0.0008 (not separated) | +0.0050 (not separated) |
| cams11 full | Learned + tuned gate − A01 | +0.0220 (not separated) | −0.0247 (smaller) | −0.0280 (smaller) | −0.0268 (smaller) |
| cams11 full | Learned + additive − learned + tuned gate | +0.0038 (not separated) | +0.0100 (larger) | +0.0271 (larger) | +0.0318 (larger) |
| cams11 full | Oracle + additive − oracle + tuned gate | −0.0159 (smaller) | +0.0035 (not separated) | +0.0088 (not separated) | +0.0270 (larger) |
| cams11 full | Learned + additive − Cho (1.0 s) + additive | +0.0066 (not separated) | −0.0193 (smaller) | −0.0022 (not separated) | — |
| cams11 full | Learned + additive − Lin all + additive | +0.0146 (not separated) | −0.0178 (smaller) | +0.0029 (larger, below 0.010) | — |
| cams11 full | Learned + additive − Lin GT-masked + additive | +0.0109 (not separated) | −0.0184 (smaller) | +0.0039 (not separated) | — |
| cams11 full | Oracle + additive − A01 | +0.1034 (larger) | +0.0048 (not separated) | +0.0042 (not separated) | +0.0189 (larger) |
| cams11 full | Learned + additive − oracle + additive | −0.0776 (smaller) | −0.0195 (smaller) | −0.0050 (not separated) | −0.0139 (smaller) |
| cams11 plain | Learned + additive − A01 | +0.0026 (larger, below 0.010) | −0.0061 (smaller, below 0.010 [switch]) | +0.0006 (not separated) | +0.0001 (not separated) |
| cams11 plain | Learned + tuned gate − A01 | −0.0211 (smaller) | −0.0260 (smaller) | −0.0260 (smaller) | −0.0275 (smaller) |
| cams11 plain | Learned + additive − learned + tuned gate | +0.0236 (larger) | +0.0199 (larger) | +0.0266 (larger) | +0.0276 (larger) |
| cams11 plain | Oracle + additive − oracle + tuned gate | +0.0095 (larger, below 0.010) | +0.0163 (larger) | +0.0168 (larger) | +0.0256 (larger) |
| cams11 plain | Learned + additive − Cho (1.0 s) + additive | −0.0014 (not separated) | −0.0051 (smaller, below 0.010) | +0.0016 (not separated) | — |
| cams11 plain | Learned + additive − Lin all + additive | −0.0018 (not separated) | −0.0091 (smaller, below 0.010) | −0.0024 (not separated) | — |
| cams11 plain | Learned + additive − Lin GT-masked + additive | −0.0019 (not separated) | −0.0103 (smaller) | −0.0036 (smaller, below 0.010) | — |
| cams11 plain | Oracle + additive − A01 | +0.0307 (larger) | −0.0053 (smaller, below 0.010 [switch]) | −0.0024 (smaller, below 0.010) | +0.0044 (larger, below 0.010) |
| cams11 plain | Learned + additive − oracle + additive | −0.0281 (smaller) | −0.0008 (not separated) | +0.0030 (larger, below 0.010) | −0.0043 (smaller, below 0.010) |
| cams16 full | Learned + additive − A01 | +0.0516 (larger) | +0.0161 (larger) | +0.00998 (larger, below 0.010) | +0.0061 (not separated) |
| cams16 full | Learned + tuned gate − A01 | −0.0078 (not separated) | −0.0332 (smaller) | −0.0483 (smaller) | −0.0467 (smaller) |
| cams16 full | Learned + additive − learned + tuned gate | +0.0594 (larger) | +0.0494 (larger) | +0.0583 (larger) | +0.0528 (larger) |
| cams16 full | Oracle + additive − oracle + tuned gate | +0.0273 (larger) | +0.0429 (larger) | +0.0602 (larger) | +0.0537 (larger) |
| cams16 full | Learned + additive − Cho (1.0 s) + additive | +0.0237 (larger) | +0.0121 (larger) | +0.0103 (larger) | — |
| cams16 full | Learned + additive − Lin all + additive | +0.0413 (larger) | +0.0134 (larger) | +0.0122 (larger) | — |
| cams16 full | Learned + additive − Lin GT-masked + additive | +0.0437 (larger) | +0.0126 (larger) | +0.0112 (larger) | — |
| cams16 full | Oracle + additive − A01 | +0.0654 (larger) | +0.0255 (larger) | +0.0226 (larger) | +0.0226 (larger) |
| cams16 full | Learned + additive − oracle + additive | −0.0138 (smaller) | −0.0094 (smaller, below 0.010) | −0.0126 (smaller) | −0.0165 (smaller) |
| cams16 plain | Learned + additive − A01 | +0.0213 (larger) | −0.0082 (smaller, below 0.010 [switch]) | −0.0009 (not separated) | +0.0002 (not separated) |
| cams16 plain | Learned + tuned gate − A01 | −0.0061 (not separated) | −0.0333 (smaller) | −0.0363 (smaller) | −0.0329 (smaller) |
| cams16 plain | Learned + additive − learned + tuned gate | +0.0274 (larger) | +0.0251 (larger) | +0.0354 (larger) | +0.0331 (larger) |
| cams16 plain | Oracle + additive − oracle + tuned gate | +0.0466 (larger) | +0.0300 (larger) | +0.0287 (larger) | +0.0369 (larger) |
| cams16 plain | Learned + additive − Cho (1.0 s) + additive | +0.0152 (larger) | −0.0072 (smaller, below 0.010 [switch]) | +0.0002 (not separated) | — |
| cams16 plain | Learned + additive − Lin all + additive | +0.0214 (larger) | −0.0078 (smaller, below 0.010 [switch]) | −0.0005 (not separated) | — |
| cams16 plain | Learned + additive − Lin GT-masked + additive | +0.0209 (larger) | −0.0097 (smaller, below 0.010 [switch]) | −0.0024 (not separated) | — |
| cams16 plain | Oracle + additive − A01 | +0.0222 (larger) | −0.0023 (smaller, below 0.010 [switch]) | −0.0023 (smaller, below 0.010) | +0.0051 (larger, below 0.010) |
| cams16 plain | Learned + additive − oracle + additive | −0.0009 (not separated) | −0.0059 (smaller, below 0.010) | +0.0014 (larger, below 0.010) | −0.0049 (smaller, below 0.010) |

*Note:* `[switch]` marks the eight frozen contrasts (`F`) that switched from `larger` on GT tracklets to `smaller` on predicted tracklets (seven of eight have magnitude below `0.010`). `R1` reselects the acceptance threshold via nested leave-one-scene-out; `R2` jointly reselects threshold and prior weight (`—`: not run for opponent rows; `1a` under `R2` uses the `R1` threshold of `A01`). Differences under `full` include same-camera re-entry links and carry duplicate GT credit upper bounds of `0.010–0.031` across tune scenes.

### Table A.3. Predicted-front-end error channels and short-tracklet filtering bridge (six tune scenes; Tier T)

| Camera set | Front end / split | Negative `p98` | Pos. cosine mean (pure / mixed) | Purity: pure / mixed / unmapped | Adjacent neg.-`Δt` share | Short `<46` f share (`unmapped` rate) | Filtered `1a` (`Filter_len46`, `full` / `plain`) |
|---|---|---:|---|---|---|---|---|
| cams16 | GT tracklets (tune mean) | 0.8904 | 0.8298 / — | 1.000 / 0.000 / 0.000 | 0.437 | — | Baseline reference |
| cams16 | Predicted tracklets (tune mean) | 0.8797 | 0.7734 / 0.8006 | 0.178 / 0.534 / 0.289 | 0.398 (pure) / 0.471 (mixed) | 0.212 (0.527) | +0.0175 / −0.0066 |
| cams11 | GT tracklets (tune mean) | 0.8928 | 0.8097 / — | 1.000 / 0.000 / 0.000 | 0.012 | — | Baseline reference |
| cams11 | Predicted tracklets (tune mean) | 0.8822 | 0.7527 / 0.7780 | 0.155 / 0.512 / 0.334 | 0.009 (pure) / 0.033 (mixed) | 0.222 (0.580) | −0.0128 / −0.0133 |

### Table A.4. Summary of post-hoc robustness test controls on MTMMC (GT tracklets; Tier R)

| Control family | Cell | Comparison | Point diff (`30 s` `95%` BCa CI) | Scenes pos (`B = 10,000` / `LOSO-10`) | Reading |
|---|---|---|---:|---:|---|
| Pure gate (`α = 1.0`) | cams11 | Learned additive − pure gate (full) | +0.0022 ([−0.0160, +0.0223]) | 2/3 | interval contains 0 |
| Pure gate (`α = 1.0`) | cams11 | Learned additive − pure gate (plain) | +0.0250 ([+0.0081, +0.0435]) | 3/3 | higher |
| Pure gate (`α = 1.0`) | cams16 | Learned additive − pure gate (full) | +0.0490 ([+0.0372, +0.0622]) | 3/3 | higher |
| Pure gate (`α = 1.0`) | cams16 | Learned additive − pure gate (plain) | +0.0291 ([+0.0135, +0.0452]) | 3/3 | higher |
| Symmetric `V` (`Add−Gate`) | cams11 | Additive(`V_add`) − tuned gate(`V_gate`, full) | −0.0048 ([−0.0205, +0.0102]) | 1/3 | interval contains 0 |
| Symmetric `V` (`Add−Gate`) | cams16 | Additive(`V_add`) − tuned gate(`V_gate`, full) | +0.0418 ([+0.0231, +0.0620]) | 3/3 | higher |
| Equal budget (`140` cells) | cams11 | Learned additive (140-cell) − A01 (full) | +0.0025 ([−0.0154, +0.0222]) | 2/3 | interval contains 0 |
| Equal budget (`140` cells) | cams16 | Learned additive (140-cell) − A01 (full) | +0.0225 ([+0.0103, +0.0356]) | 3/3 | higher |
| `Delta-1` window-tuned gate | cams11 | Learned additive − tuned-window gate (full) | −0.0096 ([−0.0229, +0.0037]) | 1/3 | mixed scenes, interval contains 0 |
| `Delta-1` window-tuned gate | cams16 | Learned additive − tuned-window gate (full) | +0.0236 ([+0.0086, +0.0384]) | 3/3 | higher |
| `Delta-2` `2×2` main effects | cams16 | Candidate expansion (`C_all − C_win`, full) | +0.0402 ([+0.0317, +0.0494]) | 3/3 | higher |
| `Delta-2` `2×2` main effects | cams16 | Score form (`additive − convex`, fixed `C`, full) | +0.0096 ([+0.0010, +0.0177]) | 3/3 | higher |
| `Delta-4` `LOSO-10` (10 scenes) | cams11 | LOSO-10: Learned additive (140) − A01 (full) | +0.0124 ([+0.0054, +0.0199]) | 9/10 | Wilcoxon p = 0.0059 |
| `Delta-4` `LOSO-10` (10 scenes) | cams16 | LOSO-10: Learned additive (140) − A01 (full) | +0.0464 ([+0.0334, +0.0604]) | 10/10 | Wilcoxon p = 0.0020 |
| `Delta-4` `LOSO-10` (10 scenes) | cams11 | LOSO-10: Learned additive (140) − window-tuned gate (full) | +0.0140 ([−0.0021, +0.0304]) | 7/10 | Wilcoxon p = 0.1055 |
| `Delta-4` `LOSO-10` (10 scenes) | cams16 | LOSO-10: Learned additive (140) − window-tuned gate (full) | +0.0278 ([+0.0128, +0.0402]) | 9/10 | Wilcoxon p = 0.0098 |
| `Delta-4` `LOSO-10` (10 scenes) | cams11 | LOSO-10: Learned additive (140) − window-tuned gate (plain) | +0.0190 ([+0.0143, +0.0247]) | 10/10 | Wilcoxon p = 0.0020 |
| `Delta-4` `LOSO-10` (10 scenes) | cams16 | LOSO-10: Learned additive (140) − window-tuned gate (plain) | +0.0108 ([+0.0048, +0.0161]) | 9/10 | Wilcoxon p = 0.0195 |

## Appendix B. Construction-Site Exploratory Study: Transfer Equations, Diagnostics, and Unblinded Checks

> **Evidence level**: Tier L (external exploratory construction-site study across 3 sites and 25 active cameras; no target-site identity labels used in topology learning, calibration, or association; not confirmatory). Both regimes start from MTMMC tune values selected on labelled scenes of that single network (`N = 155,563` MTMMC predicted-front-end negative pairs used as false-positive anchor).

### B.1 Unlabelled transfer equations (`Regime S`) and self-edge isolation (`Section 7`)

1. **Unlabelled quantile transfer (`Regime S`)**: Let $\mathcal{N}_d$ be the empirical cosine distribution of temporally overlapping ($\ge 2\text{ s}$) same-camera tracklet pairs on site $d$ (necessarily distinct workers; $615 / 5{,}498 / 467$ pairs on `site-SH / site-JN / site-XA`), and let $q_{\mathrm{MTMMC}}(\tau)$ be the tail exceedance rate of $\tau$ on the $N = 155{,}563$ MTMMC negative pairs. The calibrated site threshold is $\tau_{\mathrm{site}, d}(\tau) = \mathrm{clip}\!(Q_{\mathcal{N}_d}(1 - q_{\mathrm{MTMMC}}(\tau)),\; \tau,\; 0.95)$, giving shift $\Delta\tau_d = \tau_{\mathrm{site}, d}(0.85) - 0.85$ (`full`) or $\tau_{\mathrm{site}, d}(0.80) - 0.80$ (`plain`). `A01` adopts $\tau_{\mathrm{site}, d}$ directly; additive-prior arms and `Lin all` shift their MTMMC acceptance threshold by $+\Delta\tau_d$ (capped at `0.98`); `α`-gate arms shift by $+\alpha\,\Delta\tau_d$ (capped at `0.95`); and `Cho` thresholds map through Cho’s score transform.
2. **Outdoor horizon and EM guard**: Under `Regime S`, the E0 outdoor horizon is set to `180 s`, per-camera outgoing degree is capped at $K_{\max}(\mathrm{cam}) = 3$, minimum signed transitions per edge at `3`, minimum directional sample at $n_{\min} = 8$, and EM restarts when `self_edge_share >= 0.25`. For the self-edge isolation control (`em_full_iso`), self-edges are zeroed inside the column-stochastic normalization denominator so only cross-camera edges compete during association prior scoring.
3. **Protocol contrast (`W` vs `CF2`)**: The whole-window protocol (`W`) learns topology and performs association over the full site recording; the two-fold temporal cross-fit (`CF2`) splits the recording chronologically into halves, fits topology on one half, and evaluates association on the held-out half.

### Table B.1. Active 25-camera clock alignment, same-camera negative pairs, and `Regime S` cluster bootstrap CIs (`B = 5,000` over cameras)

| Site | Active cams ($G$) | Cleaned `keep` tracklets | Duration (min) | Wall-clock coverage min–max (`%`) | Median grid error min–max (ms) | Same-cam neg pairs (95% cluster CI) | Observed `tau_site (0.75 / 0.80 / 0.85)` | `95%` cluster CI on `tau_site(0.85)` |
|---|---:|---:|---:|---|---|---|---|---|
| `site-SH` | 8 | 505 | 29.83 | 99.77–100.00 | 9.7–59.5 | 615 ([835, 1,291]) | 0.8433 / 0.8813 / 0.9098 | [0.9034, 0.9255] |
| `site-JN` | 10 | 2,330 | 60.00 | 45.19–93.74 | 9.8–20.0 | 5,498 ([9,052, 10,491]) | 0.7837 / 0.8376 / 0.8867 | [0.8907, 0.9071] |
| `site-XA` | 7 | 461 | 29.83 | 36.51–100.00 | 6.7–14.2 | 467 ([559, 840]) | 0.7999 / 0.8631 / 0.9093 | [0.9152, 0.9500] |

*Note:* Cluster bootstrap resamples the $G \in \{8, 10, 7\}$ cameras with replacement (`B = 5,000`); when an observed site percentile falls slightly below the bootstrap `95%` lower percentile (`site-JN` and `site-XA`), this reflects finite-$G$ resampling with replacement over duplicated camera self-pairs rather than bias in calibration.

### Table B.2. Stage-1 raw vs Stage-2 cleaned baseline, `precise_face_ensemble_v4` ReID invariance, and `60–300 s` horizon sweep (`Regime S / W`)

| Site | Check / Variant | Tracklets (`keep`) | `em_full` undir F1 / spec | `A01` / `Add` / `Gate` links | Extra metric (`self_cos` / `Jaccard` vs raw / known TP:FP) |
|---|---|---:|---|---|---|
| `site-SH` | Stage-1 raw tracklets (unedited) | 511 | 0.533 / 1.000 | 43 / 76 / 85 | neg pairs = 640, self edges = 21 |
| `site-SH` | Stage-2 cleaned tracklets | 505 | 0.625 / 1.000 | 56 / 81 / 88 | neg pairs = 615, self edges = 24 |
| `site-SH` | De-ID shift (`5pt_yunet` vs raw) | 505 | 0.625 / 1.000 | 56 / 79 / 90 | self cos = 0.9979; Jaccard (Add/Gate) = 0.756/0.636 |
| `site-SH` | De-ID shift (`precise_face_ensemble_v4` vs raw) | 505 | 0.625 / 1.000 | 61 / 77 / 84 | self cos = 0.9968; Jaccard (Add/Gate) = 0.625/0.673 |
| `site-SH` | Physical horizon $T = 60\text{ s}$ | — | 0.625 / 1.000 | 56 / 57 / 64 | recall = 0.455 |
| `site-SH` | Physical horizon $T = 120\text{ s}$ | — | 0.625 / 1.000 | 56 / 75 / 82 | recall = 0.455 |
| `site-SH` | Physical horizon $T = 240\text{ s}$ | — | 0.625 / 1.000 | 56 / 87 / 93 | recall = 0.455 |
| `site-SH` | Physical horizon $T = 300\text{ s}$ | — | 0.625 / 1.000 | 56 / 90 / 97 | recall = 0.455 |
| `site-JN` | Stage-1 raw tracklets (unedited) | 2,389 | 0.000 / 0.921 | 27 / 14 / 24 | neg pairs = 5,710, self edges = 51 |
| `site-JN` | Stage-2 cleaned tracklets | 2,330 | 0.000 / 0.895 | 25 / 14 / 24 | neg pairs = 5,498, self edges = 52 |
| `site-JN` | De-ID shift (`5pt_yunet` vs raw) | 2,330 | 0.000 / 0.921 | 22 / 7 / 15 | self cos = 0.9935; Jaccard (Add/Gate) = 0.167/0.308 |
| `site-JN` | De-ID shift (`precise_face_ensemble_v4` vs raw) | 2,330 | 0.000 / 0.895 | 24 / 12 / 25 | self cos = 0.9978; Jaccard (Add/Gate) = 0.357/0.517 |
| `site-JN` | Physical horizon $T = 60\text{ s}$ | — | 0.000 / 0.947 | 25 / 8 / 12 | recall = 0.000 |
| `site-JN` | Physical horizon $T = 120\text{ s}$ | — | 0.000 / 0.921 | 25 / 11 / 24 | recall = 0.000 |
| `site-JN` | Physical horizon $T = 240\text{ s}$ | — | 0.000 / 0.921 | 25 / 12 / 22 | recall = 0.000 |
| `site-JN` | Physical horizon $T = 300\text{ s}$ | — | 0.000 / 0.921 | 25 / 10 / 10 | recall = 0.000 |
| `site-XA` | Stage-1 raw tracklets (unedited) | 462 | 0.000 / 1.000 | 1 / 0 / 0 | neg pairs = 473, self edges = 20 |
| `site-XA` | Stage-2 cleaned tracklets | 461 | 0.000 / 1.000 | 1 / 0 / 0 | neg pairs = 467, self edges = 21 |
| `site-XA` | De-ID shift (`5pt_yunet` vs raw) | 461 | 0.000 / 1.000 | 0 / 0 / 0 | self cos = 0.9966; Jaccard (Add/Gate) = 1.000/1.000 |
| `site-XA` | De-ID shift (`precise_face_ensemble_v4` vs raw) | 461 | 0.000 / 1.000 | 0 / 0 / 0 | self cos = 0.9991; Jaccard (Add/Gate) = 1.000/1.000 |
| `site-XA` | Physical horizon $T = 60\text{ s}$ | — | 0.000 / 0.950 | 1 / 3 / 3 | recall = 0.000 |
| `site-XA` | Physical horizon $T = 120\text{ s}$ | — | 0.000 / 0.950 | 1 / 2 / 1 | recall = 0.000 |
| `site-XA` | Physical horizon $T = 240\text{ s}$ | — | 0.000 / 1.000 | 1 / 0 / 0 | recall = 0.000 |
| `site-XA` | Physical horizon $T = 300\text{ s}$ | — | 0.000 / 0.950 | 1 / 1 / 2 | recall = 0.000 |

### Table B.3. Additional site sensitivity controls: self-edge isolation (`em_full_iso`), pure gate (`α = 1.0`), `a01_win180`, threshold-matched additive, `CF2` cross-fit, and post-hoc crop pruning (`29` tracklets)

| Site | Control / Protocol | Arm | Undir F1 / Spec (topo) | Cross-cam links | Resolved known TP / FP (unsure; unseen) |
|---|---|---|---:|---:|---|
| `site-SH` | `Regime S / W` | A01 (180 s horizon, full) | 0.625 / 1.000 | 34 | 28 / 4 (0 unsure; 2 unseen) |
| `site-SH` | `Regime S / W` | Learned + pure gate (α = 1.00, full) | 0.625 / 1.000 | 25 | 23 / 2 (0 unsure; 0 unseen) |
| `site-SH` | `Regime S / W` | Learned + threshold-matched additive (full) | 0.625 / 1.000 | 105 | 68 / 30 (4 unsure; 3 unseen) |
| `site-SH` | `Regime S / W` | em_bonus_full_iso | 0.625 / 1.000 | 85 | 59 / 25 (1 unsure; 0 unseen) |
| `site-SH` | `Regime S / W` | em_gatea_full_iso | 0.625 / 1.000 | 94 | 61 / 29 (1 unsure; 3 unseen) |
| `site-SH` | `Regime S / CF2` (2-fold split) | A01 (full) | — | 41 | see `Supplementary S8` |
| `site-SH` | `Regime S / CF2` (2-fold split) | Learned + additive (full) | — | 54 | see `Supplementary S8` |
| `site-SH` | `Regime S / CF2` (2-fold split) | Learned + tuned gate (α = 0.90, full) | — | 66 | see `Supplementary S8` |
| `site-SH` | Post-hoc crop pruning (`24` tr, `72` crops) | Learned `full` / `plain` (`after`) | 0.625 / 1.000 (`plain`: 0.600 / 0.824) | `A01/Add/Gate` = 57/87/101 | pooled `known_only` ΔTP/ΔFP = `+21 / −8` (`Add−A01`), `+28 / +4` (`Gate−A01`), `−7 / −12` (`Add−Gate`; `0` unseen) |
| `site-JN` | `Regime S / W` | A01 (180 s horizon, full) | 0.000 / 0.895 | 5 | 1 / 2 (2 unsure; 0 unseen) |
| `site-JN` | `Regime S / W` | Learned + pure gate (α = 1.00, full) | 0.000 / 0.895 | 0 | 0 / 0 (0 unsure; 0 unseen) |
| `site-JN` | `Regime S / W` | Learned + threshold-matched additive (full) | 0.000 / 0.895 | 45 | 1 / 25 (17 unsure; 2 unseen) |
| `site-JN` | `Regime S / W` | em_bonus_full_iso | 0.000 / 0.868 | 59 | 0 / 25 (29 unsure; 5 unseen) |
| `site-JN` | `Regime S / W` | em_gatea_full_iso | 0.000 / 0.868 | 74 | 1 / 32 (32 unsure; 9 unseen) |
| `site-JN` | `Regime S / CF2` (2-fold split) | A01 (full) | — | 14 | see `Supplementary S8` |
| `site-JN` | `Regime S / CF2` (2-fold split) | Learned + additive (full) | — | 3 | see `Supplementary S8` |
| `site-JN` | `Regime S / CF2` (2-fold split) | Learned + tuned gate (α = 0.90, full) | — | 5 | see `Supplementary S8` |
| `site-JN` | Post-hoc crop pruning (`5` tr, `5` crops) | Learned `full` / `plain` (`after`) | 0.000 / 0.895 (`plain`: 0.190 / 0.684) | `A01/Add/Gate` = 25/13/24 | pooled `known_only` ΔTP/ΔFP = `+21 / −8` (`Add−A01`), `+28 / +4` (`Gate−A01`), `−7 / −12` (`Add−Gate`; `0` unseen) |
| `site-XA` | `Regime S / W` | A01 (180 s horizon, full) | 0.000 / 1.000 | 1 | 0 / 1 (0 unsure; 0 unseen) |
| `site-XA` | `Regime S / W` | Learned + pure gate (α = 1.00, full) | 0.000 / 1.000 | 0 | 0 / 0 (0 unsure; 0 unseen) |
| `site-XA` | `Regime S / W` | Learned + threshold-matched additive (full) | 0.000 / 1.000 | 2 | 0 / 2 (0 unsure; 0 unseen) |
| `site-XA` | `Regime S / W` | em_bonus_full_iso | 0.000 / 1.000 | 0 | 0 / 0 (0 unsure; 0 unseen) |
| `site-XA` | `Regime S / W` | em_gatea_full_iso | 0.000 / 1.000 | 0 | 0 / 0 (0 unsure; 0 unseen) |
| `site-XA` | `Regime S / CF2` (2-fold split) | A01 (full) | — | 1 | see `Supplementary S8` |
| `site-XA` | `Regime S / CF2` (2-fold split) | Learned + additive (full) | — | 0 | see `Supplementary S8` |
| `site-XA` | `Regime S / CF2` (2-fold split) | Learned + tuned gate (α = 0.90, full) | — | 0 | see `Supplementary S8` |
| `site-XA` | Post-hoc crop pruning (`0` tr, `0` crops) | Learned `full` / `plain` (`after`) | 0.000 / 1.000 (`plain`: 0.333 / 0.800) | `A01/Add/Gate` = 1/0/0 | pooled `known_only` ΔTP/ΔFP = `+21 / −8` (`Add−A01`), `+28 / +4` (`Gate−A01`), `−7 / −12` (`Add−Gate`; `0` unseen) |

*Note (post-hoc crop pruning)*: Re-running after deleting `77` background-contaminated crops from `29` tracklets spotted during blinded review changes `site-SH` learned `plain` undirected F1 from `0.667` to `0.600`. With all `35`, `41`, and `34` newly induced disagreements resolved in the supplementary blinded audit (`0` unseen), pooled `known_only` differences stand at `+21 / −8` (`Add−A01`, `p_TP = 0.0170`), `+28 / +4` (`Gate−A01`, `p_TP = 0.0018`), and `−7 / −12` (`Add−Gate`, `p_FP = 0.0576`; strict `−7 / −18`, `p_FP = 0.0096`; Table B.4).

### Table B.4. Stage-3 `2×2` discordant McNemar tests, `K`-matched / threshold-matched controls, and post-pruning blinded resolutions

| Scope | Contrast / Stage | Treatment / Matching | Discordant (`only A` / `only B`, unseen) | `ΔTP` (`95%` 5-min CI; jack SE) | `ΔFP` (`95%` 5-min CI; jack SE) | Exact McNemar `p_TP` / `p_FP` |
|---|---|---|---:|---|---|---|
| Pooled: Learned + add − tuned gate | `em_bonus_full` − `em_gatea_full` | Stage-2 (`known_only`, `95 vs 112`) | 17 / 34 (0) | +0 ([−5.0, +6.0]; SE 4.00) | −12 ([−22.0, −3.0]; SE 5.33) | 1.0000 / 0.0227 |
| Pooled: Learned + add − A01 | `em_bonus_full` − `a01_full` | Stage-2 (`known_only`, `95 vs 82`) | 81 / 68 (0) | +17 ([+1.0, +32.0]; SE 24.40) | −6 ([−28.0, +15.0]; SE 9.85) | 0.0604 / 0.5190 |
| Pooled: Learned + gate − A01 | `em_gatea_full` − `a01_full` | Stage-2 (`known_only`, `112 vs 82`) | 101 / 71 (0) | +17 ([+4.0, +30.0]; SE 22.21) | +6 ([−19.0, +30.0]; SE 15.03) | 0.0712 / 0.5560 |
| `site-SH`: Learned + add − tuned gate | `em_bonus_full` − `em_gatea_full` | Stage-2 (`known_only`, `81 vs 88`) | 13 / 20 (0) | +0 ([−5.0, +6.0]; SE 3.79) | −7 ([−14.0, −2.0]; SE 4.66) | 1.0000 / 0.1185 |
| `site-JN`: Learned + add − tuned gate | `em_bonus_full` − `em_gatea_full` | Stage-2 (`known_only`, `14 vs 24`) | 4 / 14 (0) | +0 ([+0.0, +0.0]; SE 0.00) | −5 ([−12.0, +1.0]; SE 1.89) | 1.0000 / 0.1797 |
| Pooled: `Add_K(Gate) − Gate` | `em_bonus_k_gate_full` − `em_gatea_full` | Stage-2 `K`-matched (`112 vs 112`) | 25 / 25 (0) | +1 ([−2.0, +4.0]; SE 4.12) | +0 ([−5.0, +5.0]; SE 1.90) | 1.0000 / 1.0000 |
| Pooled: `Add − Gate_K(Add)` | `em_bonus_full` − `em_gatea_k_add_full` | Stage-2 `K`-matched (`95 vs 95`) | 21 / 21 (0) | +3 ([−2.0, +8.0]; SE 3.48) | −4 ([−17.0, +6.0]; SE 4.77) | 0.5811 / 0.5235 |
| `site-SH`: `Add_K(Gate) − Gate` | `em_bonus_k_gate_full` − `em_gatea_full` | Stage-2 `K`-matched (`88 vs 88`) | 14 / 14 (0) | +1 ([−2.0, +4.0]; SE 3.88) | −1 ([−4.0, +2.0]; SE 0.80) | 1.0000 / 1.0000 |
| `site-JN`: `Add_K(Gate) − Gate` | `em_bonus_k_gate_full` − `em_gatea_full` | Stage-2 `K`-matched (`24 vs 24`) | 11 / 11 (0) | +0 ([+0.0, +0.0]; SE 0.00) | +1 ([−2.0, +4.0]; SE 1.50) | 1.0000 / 1.0000 |
| Pooled: `Add_matched − Gate` | `em_bonus_matched_full` − `em_gatea_full` | Stage-2 threshold-matched (`152 vs 112`) | 80 / 40 (5) | +11 ([+5.0, +17.0]; SE 5.42) | +17 ([+6.0, +27.0]; SE 4.83) | 0.0347 / 0.0430 |
| Pooled: `Add_iso − Gate_iso` | `em_bonus_full_iso` − `em_gatea_full_iso` | Stage-2 self-isolated (`144 vs 168`) | 36 / 60 (17) | −3 ([−10.0, +5.0]; SE 4.04) | −11 ([−27.0, +2.0]; SE 4.34) | 0.5078 / 0.1608 |
| Pooled: `Add_iso,K − Gate_iso` | `em_bonus_iso_k_gateiso_full` − `em_gatea_full_iso` | Stage-2 `K`-matched isolated (`169 vs 168`) | 60 / 59 (12) | −2 ([−7.0, +5.0]; SE 1.85) | +11 ([−3.0, +23.0]; SE 6.49) | 0.7744 / 0.2215 |
| `site-SH`: `Add_iso,K − Gate_iso` | `em_bonus_iso_k_gateiso_full` − `em_gatea_full_iso` | Stage-2 `K`-matched isolated (`94 vs 94`) | 20 / 20 (3) | −2 ([−8.0, +4.0]; SE 1.60) | +2 ([−4.0, +7.0]; SE 0.98) | 0.7744 / 0.8238 |
| Pooled: Post-pruning `Add − A01` | `em_bonus_full` − `a01_full` | Stage-3 post-pruning (`known_only`) | 83 / 66 (0) | +21 ([+6.0, +37.0]; SE 26.15) | −8 ([−33.0, +19.0]; SE 8.08) | 0.0170 / 0.3742 |
| Pooled: Post-pruning `Gate − A01` | `em_gatea_full` − `a01_full` | Stage-3 post-pruning (`known_only`) | 107 / 65 (0) | +28 ([+11.0, +45.0]; SE 30.01) | +4 ([−19.0, +26.0]; SE 11.00) | 0.0018 / 0.7275 |
| Pooled: Post-pruning `Add − Gate` | `em_bonus_full` − `em_gatea_full` | Stage-3 post-pruning (`known_only`) | 18 / 43 (0) | −7 ([−10.0, −4.0]; SE 3.47) | −12 ([−21.0, −2.0]; SE 2.67) | 0.1435 / 0.0576 |
| Pooled: Post-pruning `Add − Gate` | `em_bonus_full` − `em_gatea_full` | Stage-3 post-pruning (`strict`) | 18 / 43 (0) | −7 ([−10.0, −4.0]; SE 3.47) | −18 ([−31.0, −5.0]; SE 4.42) | 0.1435 / 0.0096 |
| Pooled: Post-pruning `Add_K(Gate) − Gate` | `em_bonus_k_gate_full` − `em_gatea_full` | Stage-3 `K`-matched (`125 vs 125`) | 32 / 32 (0) | +0 ([−4.0, +4.0]; SE 1.35) | +4 ([−3.0, +12.0]; SE 3.10) | 1.0000 / 0.6076 |

- **Blinded supplementary verification summary (`285` new pairs + `30` re-test)**: Resolved `55/55` `postclean_triad_disc` (`17` same, `35` different, `3` unsure), `85/85` `kmatched_disc` (`6` same, `52` different, `27` unsure; yielding `0` unseen in both `K`-matched pooled contrasts), `112` `new_arm_disc` (`12` same, `76` different, `24` unsure), `3/3` remaining `agreed_triad` (`2` same, `1` different; total unanimous triad precision `10/11` Stage-2 and `15/16` post-pruning), and `30` stratified `unlinked_high_cos` candidates out of $N = 7,261$ (`1` same, `19` different, `10` unsure; Horvitz–Thompson $\widehat{N}_{\mathrm{same}} = 205.8$, `2.83%`, SE `205.3`, 95% CI `[0.0, 608.2]`).
- **Intra-rater repeatability audit**: Across `30` blinded re-sampled pairs (`15` prior-same, `15` prior-different), exact agreement was `96.7%` (`29/30`; Cohen’s $\kappa = 0.933$; `15/15` prior-same and `14/15` prior-different reproduced).
- **Face-redaction 120-crop human visual audit (`precise_face_ensemble_v4`)**: Across `120` stratified crops (`40` per site), identifiable face leaks were `0/120` (`0.00%`, Wilson `95%` CI `[0.00%, 3.10%]`; `0/30` visible-face leaks = `[0.00%, 11.35%]`), misplaced non-face blurs were `0/120` (`0.00%`, CI `[0.00%, 3.10%]`), with `21` fully masked (`12 / 4 / 5` on `site-SH / site-JN / site-XA`), `9` minor non-identifiable edge exposure (`5 / 3 / 1`), and `90` rear/no-visible-face crops left unblurred (`23 / 33 / 34`).


