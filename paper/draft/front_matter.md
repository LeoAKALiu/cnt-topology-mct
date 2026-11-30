## Title

Full-Candidate Additive Priors or Tuned Window Gating? A Controlled Comparison of Camera-Network Topology Priors for Cross-Camera Worker Tracklet Association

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
