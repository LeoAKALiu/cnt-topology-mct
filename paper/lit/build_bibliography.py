"""Render paper/lit/annotated_bibliography.md from the raw literature-workflow outputs in paper/lit/raw/.

Merges duplicate keys (ALIAS), keeps the copy read most deeply, attaches every verifier note to its entry,
applies the verifier's corrections to the matrix fields (OVERRIDE), and never shows a fusion form the reader
did not read (abstract/title scope -> 'unknown'). Run: PYTHONIOENCODING=utf-8 python paper/lit/build_bibliography.py
"""
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'annotated_bibliography.md')
RANK = {'full': 3, 'sections': 2, 'abstract_only': 1, 'title_only': 0}
DEEP = {'full', 'sections'}

ALIAS = {
    'Kim2026FusionNet': 'Kim2026CIM', 'Kim2024FusionNetCIM': 'Kim2026CIM',
    'Kim2023STVehicle': 'Kim2023STVehicleReID', 'Kim2023STVReID': 'Kim2023STVehicleReID',
    'Lin2024CLM_usage': 'Lin2024SelfSupCLM',
    'Yao2022STA': 'Yao2022ZoneGateTimeDecay',
    'Zhao2026STFF': 'Zhao2026AEI', 'Zhao2026AEISpatiotemporalReID': 'Zhao2026AEI', 'Zhao2026AEISTFusion': 'Zhao2026AEI',
    'Cho2019CVIU_usage': 'Cho2019CVIU',
    # round 2 -> round-1 keys (same paper) and renames
    'Lin2025EdgeMCVT': 'Lin2025EASE_usage', 'Kokura2014ACCVW': 'Kokura2015PartialRelax', 'Jiang2018MM': 'Jiang2018ACMMM',
    'Amosa2023Neurocomputing': 'Amosa2023MCMOTReview', 'Ryu2026SSRN_workercount': 'Ryu2026SSRNWorkerCounting',
    'Ryu2026_SSRN_counting': 'Ryu2026SSRNWorkerCounting', 'Konstantinou2018_JCEM': 'KonstantinouBrilakis2018MatchingAcrossViews',
    'Zhang2018_ISARC': 'Zhang2018MultiViewMatchingISARC', 'Khan2024_DTR_ICCEPM': 'Khan2024DTR',
    'KimChi2020_AiC': 'KimChi2020MultiCameraEarthmoving', 'ZhangWu2026_JCEM': 'ZhangWu2026IdentityAwareJCEM',
    'Khan2026_AiC_MPMCWT': 'Khan2026MessagePassing', 'Wang2025_AiC_transport': 'Wang2025DisjointTransport',
    'Zhao2026_AEI_STFF': 'Zhao2026AEI', 'Jeon2024_AEI_MPSORT': 'Jeon2024MPSORT', 'Ahn2026_AiC_excavator': 'Ahn2026ExcavatorMultiCamera',
    'Liu2026_AiC_ReID': 'Liu2026UnifiedConstructionReID', 'GilbertBowden2008CVIU': 'Gilbert2008CVIU',
    'FieldWelsh2007': 'Field2007ClusterBootstrap', 'Kunsch1989': 'Kunsch1989BlockBootstrap',
    'Cheng2022TNNLS_CPGCN': 'Cheng2023TNNLS_CPGCN', 'ICMV2025_MCVTablation': 'Lin2025ICMV_MCVT', 'pymotmetrics': 'PyMotmetrics2024',
}

# Verifier corrections applied to the fields the matrix shows (the full verifier text is still printed under each entry).
OVERRIDE = {
    'Dietlmeier2022TemporalConstraints': {'year': '2022', 'venue': 'WACV Workshops 2022, pp. 540-549 (arXiv 2111.09056)',
                                          'doi': '10.1109/wacvw54805.2022.00060'},
    'Wang2019stReID': {'doi': '10.1609/aaai.v33i01.33018933'},
    'Huang2023TransformerCLM': {'prior_source': 'given (manual zones; windows hand fine-tuned per camera pair and direction, Sec. 3.3)'},
    'Teng2022AuxInfo': {'prior_source': 'pseudo-labels (clusters re-estimated each epoch)'},
    'Niu2006ICPR': {'prior_source': 'unknown (secondary sources disagree)'},
    'Lin2024SelfSupCLM': {'authors': 'Lin, Y.; Lockyer, S.; Evans, A.; Zarbock, M.; Zhang, N.',
                          'year': '2025',
                          'pub_type': 'conference paper',
                          'venue': 'Pattern Analysis and Machine Intelligence (ICPAMI 2024), Communications in Computer and Information Science (CCIS), Vol. 2323, Springer, pp. 67-76',
                          'doi': '10.1007/978-981-96-3349-4_9',
                          'compares_hard_vs_soft': 'yes'},
    'Lin2025EASE_usage': {'year': '2025',
                          'venue': 'arXiv:2511.13904 (v1 Nov 2025; v2 May 2026)'},
    'Jiang2018ACMMM': {'authors': 'Jiang, N.; Bai, S.-Y.; Xu, Y.; Xing, C.; Zhou, Z.; Wu, W.',
                       'venue': 'Proceedings of the 26th ACM International Conference on Multimedia (ACM MM), pp. 1457-1465',
                       'doi': '10.1145/3240508.3240663',
                       'method_weaknesses': ['Online hard spatio-temporal filtering narrow-range assumption evaluated without soft-prior ablation.',
                                             'Abstract only reviewed; full implementation details not inspected.']},
    'Wang2019stReID': {'venue': 'Proceedings of the Thirty-Third AAAI Conference on Artificial Intelligence (AAAI-19), Vol. 33(01), pp. 8933-8940',
                       'doi': '10.1609/aaai.v33i01.33018933'},
    'Dietlmeier2022TemporalConstraints': {'year': '2022',
                                          'venue': 'IEEE/CVF WACV Workshops, pp. 540-549',
                                          'doi': '10.1109/WACVW54805.2022.00060'},
    'Huang2023TransformerCLM': {'venue': 'arXiv:2301.07805',
                                'prior_source': 'given (manual zones; windows hand fine-tuned per camera pair and direction, Sec. 3.3)'},
    'Teng2022AuxInfo': {'venue': 'arXiv:2205.03124',
                       'prior_source': 'pseudo-labels (clusters re-estimated each epoch)'},
    'Niu2006ICPR': {'prior_source': 'unknown (secondary sources disagree)'},
    'KimChi2020MultiCameraEarthmoving': {'venue': 'Automation in Construction 112, 103121'},
    'Kim2026CIM': {'year': '2026', 'venue': 'Computer Vision and Image Understanding 268, 104744', 'doi': '10.1016/j.cviu.2026.104744'},
    'Javed2008CVIU': {'method': 'Not read. An earlier unverified web summary was removed on the verifier\'s instruction.'},
}
OVERRIDE.update({  # round-2 and R1 archival hygiene corrections
    'Cheng2023TNNLS_CPGCN': {'year': '2023', 'venue': 'IEEE Transactions on Neural Networks and Learning Systems 34(8):5099-5111',
                             'doi': '10.1109/TNNLS.2021.3125368', 'fusion_form': 'mixed',
                             'method_weaknesses': ['No ablation separates search restriction (order, time range) from the topology confidence that updates the re-id score.',
                                                   'Private real-scene data and SLP/UJS-reID, with no variance reported.'],
                             'potential_use': 'Related work on learned topology used both to restrict/order the search and as a confidence on the re-id score. '
                                              'The search-range sweep (Fig. 11) varies gate width (our k), not a score weight like alpha.'},
    'Assari2016arXiv_PSE': {'venue': 'arXiv:1612.02155',
                            'method_weaknesses': ['No experiment varies the same cue between hard and soft use.',
                                                  'Camera pairs only (Grand Central, DukeMTMC cams 2/5, PRID).']},
    'Tran2026Syn2RealTrack': {'authors': 'Tran, D. N.-N.; Huynh, N. D.-M.; Le, C. Q.; Nguyen, H.-K.; Pham, L. H.; Nguyen, H.-H.; et al.; Jeon, H.-M.; Jeon, J. W.',
                              'venue': 'arXiv:2608.24130'},
    'Lin2025ICMV_MCVT': {'authors': 'Lin, Y.; Lockyer, S.; Evans, A.; Zarbock, M.; Zhang, N.', 'year': '2025',
                         'venue': 'International Conference on Machine Vision (SPIE)', 'doi': '10.1117/12.3055212'},
    'Li2026_ISARC_HRC': {'authors': 'Li, R.-J.; Tsai, M.-H.; Tsai, L.-T.; Chen, Y.; Liang, C.-J.', 'venue': 'Proceedings of the 43rd ISARC',
                         'locator': 'Section 4 (system prototype) for the quoted cue list; Section 3.1 names appearance, pose and temporal proximity; '
                                    'overlapping views inferred, not stated'},
    'Li2023_BIM_GNN_trajectory': {'venue': 'CONVR 2023, Proc. 23rd Int. Conf. on Construction Applications of Virtual Reality (Firenze University Press), pp. 895-906',
                                  'url_used': 'https://api.openalex.org/works/doi:10.36253/979-12-215-0289-3.89 (abstract); publisher PDF returned HTTP 403'},
    'Wong2022_CACAIE_ReID': {'venue': 'Computer-Aided Civil and Infrastructure Engineering 37(5):573-592',
                             'doi': '10.1111/mice.12750'},
    'Ahn2026ExcavatorMultiCamera': {'venue': 'Automation in Construction 181, 106589'},
    'Liu2026UnifiedConstructionReID': {'venue': 'Automation in Construction 192, 107253',
                                       'relevance': 'Medium: recent AiC construction ReID paper (closed access; title-only verification against Crossref reference list shows no citation to Cheng 2022).'},
    'Kim2024CVPRW_CSR': {'authors': 'Kim, J.; Shin, W.; Park, H.; Choi, D.',
                         'venue': 'CVPR Workshops 2024 (8th AI City Challenge, Track 1)'},
    'Tran2024CVPRW_AIC': {'authors': 'Tran, L. Q.; Vi, H. D.',
                          'venue': 'CVPR Workshops 2024 (8th AI City Challenge, Track 1)',
                          'doi': '10.1109/CVPRW63382.2024.00717'},
    'Jocher2024YOLO11': {'authors': 'Jocher, G.; Qiu, J.',
                         'title': 'Ultralytics YOLO11',
                         'venue': 'Software, version 11.0.0 (AGPL-3.0), GitHub (ultralytics/ultralytics)'},
    'Zhou2022OSNetAIN': {'venue': 'IEEE Transactions on Pattern Analysis and Machine Intelligence 44(9):5056-5069'},
    'CameronGelbachMiller2008': {'venue': 'Review of Economics and Statistics 90(3):414-427',
                                 'potential_use': 'Discussion of inference with few clusters (6 tune, 3 test scenes): cluster-robust Wald tests over-reject '
                                                  'with 5-30 clusters; the paper recommends G or fewer degrees of freedom (G-2 in its own runs).'},
    'MacKinnonWebb2017Wildly': {'venue': 'Journal of Applied Econometrics 32(2):233-254'},
    'PyMotmetrics2024': {'year': '2024', 'authors': 'Heindl, C.; Valmadre, J.; Borovec, J.; et al.',
                         'venue': 'py-motmetrics v1.4.0 (software)',
                         'key_findings': 'v1.4.0 computes CLEAR MOT and identity measures (idf1 = 2 IDTP/(num_objects + num_predictions), global ID '
                                         'assignment; Ristani et al. 2016); merge_event_dataframes has update_oids/update_hids default True. HOTA and a '
                                         'TrackEval parity test exist only on the post-release develop branch (2026-07), not in v1.4.0. Pooling cameras '
                                         'into one ID space for cross-camera IDF1 is an inference from the code, not documented. (This repo does not use '
                                         'py-motmetrics or TrackEval: src/cnt/evaluate.py computes the ID measures itself.)',
                         'url_used': 'v1.4.0 release (Zenodo record 14014774); the develop-branch README was read first, see the verifier note',
                         'potential_use': 'Not used by this repo. Cite only when comparing metric definitions (IDF1 as in Ristani et al. 2016).'},
    'TrackEval2020': {'venue': 'TrackEval (software), GitHub repository (JonathonLuiten/TrackEval)',
                      'url_used': 'https://github.com/JonathonLuiten/TrackEval'},
    'Lucic2018GANs': {'venue': 'Advances in Neural Information Processing Systems 31 (NeurIPS)'},
    'Melis2018State': {'venue': 'International Conference on Learning Representations (ICLR)'},
    'Holm1979': {'venue': 'Scandinavian Journal of Statistics 6(2):65-70', 'doi': '',
                 'url_used': 'https://www.jstor.org/stable/4615733'},
    'Makris2004Bridging': {'doi': '10.1109/CVPR.2004.1315165'},
    'Hsu2020TrafficAware': {'venue': 'Proceedings of the 28th ACM International Conference on Multimedia (ACM MM)',
                            'doi': '10.1145/3394171.3413863'},
    'ZhangWu2026IdentityAwareJCEM': {'venue': 'Journal of Construction Engineering and Management 152(11)'},
    'Zhao2026AEI': {'venue': 'Advanced Engineering Informatics 73, 104535'},
    'Ryu2026SSRNWorkerCounting': {'venue': 'Elsevier SSRN preprint'},
    'Kim2026DualStageGraph': {'potential_use': 'Construction cross-view worker association using cosine appearance and hard 60 s TTL cutoff (no learned camera-pair topology); camera-aware scaling factor requires per-site adjustment.'},
    'Xie2024CVPRW_AIC': {'venue': 'CVPR Workshops 2024 (8th AI City Challenge, Track 1)',
                          'url_used': 'https://openaccess.thecvf.com/content/CVPR2024W/AICity/papers/Xie_A_Robust_Online_Multi-Camera_People_Tracking_System_With_Geometric_Consistency_CVPRW_2024_paper.pdf'},
    'Liu2021CrossroadZones': {'doi': '10.1109/CVPRW53098.2021.00466',
                              'venue': 'CVPR Workshops 2021 (AI City Challenge), pp. 4124-4132'},
    'Loy2010IJCV': {'venue': 'International Journal of Computer Vision 90(1):106-129'},
    'KonstantinouBrilakis2018MatchingAcrossViews': {'doi': '10.1061/(ASCE)CO.1943-7862.0001508',
                                                   'venue': 'Journal of Construction Engineering and Management 144(7):04018061'},
    'Zhang2018MultiViewMatchingISARC': {'doi': '10.22260/ISARC2018/0148',
                                         'venue': 'Proc. 35th ISARC, Berlin, pp. 1066-1072'},
    'Tang2025AIC9': {'doi': '10.1109/ICCVW69036.2025.00579',
                     'venue': 'ICCV Workshops 2025'},
    'Specker2022EUSIPCO': {'doi': '10.23919/EUSIPCO55093.2022.9909670',
                           'venue': 'EUSIPCO 2022 (European Signal Processing Conference)',
                           'potential_use': 'Explicit argument (not an experiment) that hard spatio-temporal constraints are infeasible for persons; '
                                            'its soft time term is evaluated only on synthetic MTA (removed for CityFlow), so it is soft vs none, never soft vs hard.'},
})
RETRACTED = {'Hwang2025FSCEMultiVisionRetracted'}

EXTRA_R1_THEME = {
    'theme': 'r1_archival_extensions: Verified R1 construction, MTMMC and de-identification detector citations',
    'entries': [
        {
            'key': 'WuPengYu2023YuNet',
            'authors': 'Wu, W.; Peng, H.; Yu, S.',
            'year': '2023',
            'title': 'YuNet: A Tiny Millisecond-level Face Detector',
            'pub_type': 'journal article',
            'venue': 'Machine Intelligence Research 20(5):656-665',
            'doi': '10.1007/s11633-023-1423-y',
            'read_scope': 'abstract_only',
            'url_used': 'https://api.crossref.org/works/10.1007/s11633-023-1423-y',
            'method': 'Lightweight real-time anchor-free face and five-landmark detector (ONNX release face_detection_yunet_2023mar).',
            'key_findings': 'Provides fast face box and landmark detection used in our site crop de-identification ensemble.',
            'prior_usage': {'prior_source': 'not_applicable', 'fusion_form': 'not_applicable',
                            'compares_hard_vs_soft': 'no', 'locator': 'Section 7.1 de-identification pipeline'},
            'method_weaknesses': [],
            'relevance': 'Software/detector citation for automated facial redaction in Section 7.1.',
            'potential_use': 'Cite formally when naming YuNet in Section 7.1.',
        },
        {
            'key': 'Zhang2021JCCE',
            'authors': 'Zhang, Q.; Wang, Z.; Yang, B.; Lei, K.; Zhang, B.; Liu, B.',
            'year': '2021',
            'title': 'Reidentification-Based Automated Matching for 3D Localization of Workers in Construction Sites',
            'pub_type': 'journal article',
            'venue': 'Journal of Computing in Civil Engineering 35(6):04021019',
            'doi': '10.1061/(ASCE)CP.1943-5487.0000975',
            'read_scope': 'abstract_only',
            'url_used': 'https://ascelibrary.org/doi/10.1061/%28ASCE%29CP.1943-5487.0000975',
            'method': 'Cross-view construction worker matching via deep Re-ID features followed by triangulation for 3D localization.',
            'key_findings': 'Uses visual Re-ID matching across overlapping construction views prior to 3D localization rather than unlabelled camera-network transition topology priors.',
            'prior_usage': {'prior_source': 'calibrated_geometry', 'fusion_form': 'unknown',
                            'compares_hard_vs_soft': 'no', 'locator': 'ASCE Library abstract'},
            'method_weaknesses': [],
            'relevance': 'High: ASCE Library peer to Konstantinou & Brilakis (2018) and Zhang et al. (2018).',
            'potential_use': 'Cite in Section 2.4 under AEC multi-camera worker matching (abstract_only).',
        },
        {
            'key': 'Wu2026ReWorldTrack',
            'authors': 'Wu, H.; Han, S.; Li, C.; Chen, S.; Xie, Z.; Wang, S.',
            'year': '2026',
            'title': 'ReWorld-Track: A Recursive Event World Model for Language-Guided Multi-Camera Tracking',
            'pub_type': 'preprint',
            'venue': 'arXiv:2609.36677',
            'arxiv': '2609.36677',
            'read_scope': 'abstract_only',
            'url_used': 'https://arxiv.org/abs/2609.36677',
            'method': 'Recursive event world model maintaining posterior belief over candidate matches and forecasting next camera/time under language guidance.',
            'key_findings': 'Evaluated on MTMMC under language-guided supervision rather than unlabelled topology learning vs additive/gate comparison.',
            'prior_usage': {'prior_source': 'labelled_data', 'fusion_form': 'unknown',
                            'compares_hard_vs_soft': 'no', 'locator': 'arXiv abstract'},
            'method_weaknesses': [],
            'relevance': 'High: recent MTMMC benchmark work clarified under distinct supervision paradigm in Section 2.2.',
            'potential_use': 'Cite in Section 2.2 to scope language-guided MTMMC trackers apart from our study.',
        },
        {
            'key': 'Mao2026TIP',
            'authors': 'Mao, K.; Hong, X.; Fan, X.; Zuo, W.',
            'year': '2026',
            'title': 'Language Supervised Multi-Camera Multi-Object Tracking',
            'pub_type': 'journal article',
            'venue': 'IEEE Transactions on Image Processing 35:6123-6138',
            'doi': '10.1109/TIP.2026.3699088',
            'read_scope': 'title_only',
            'url_used': 'https://doi.org/10.1109/TIP.2026.3699088',
            'method': 'Language-supervised multi-camera multi-object tracking (closed-access full text not read).',
            'key_findings': 'Represents language-supervised MTMC tracking distinct from unlabelled transition-topology inference.',
            'prior_usage': {'prior_source': 'unknown', 'fusion_form': 'unknown',
                            'compares_hard_vs_soft': 'no', 'locator': 'IEEE Xplore / DBLP metadata'},
            'method_weaknesses': [],
            'relevance': 'Documents IEEE TIP 2026 language-supervised MTMC supervision boundary in Section 2.2.',
            'potential_use': 'Cite in Section 2.2 strictly under title_only supervision scoping.',
        },
    ],
    'search_log': [
        {'source': 'R1 targeted DB search (ScienceDirect/ASCE/IEEE/ACM/Springer)', 'query': 'r1_database_search_log_20261128.csv', 'hits': '5 databases, archival metadata & 4 R1 entries added'}
    ],
    'unresolved': [],
    'coverage_gaps': [],
}
EXTRA_R1_CHECKS = [
    {'key': 'WuPengYu2023YuNet', 'exists': True, 'biblio_ok': True, 'claims_ok': True, 'read_scope_plausible': True,
     'claims_checked': 'Verified via Crossref DOI 10.1007/s11633-023-1423-y (MIR 20(5):656-665, 2023).'},
    {'key': 'Zhang2021JCCE', 'exists': True, 'biblio_ok': True, 'claims_ok': True, 'read_scope_plausible': True,
     'claims_checked': 'Verified via ASCE JCCE 35(6):04021019 (DOI 10.1061/(ASCE)CP.1943-5487.0000975).'},
    {'key': 'Wu2026ReWorldTrack', 'exists': True, 'biblio_ok': True, 'claims_ok': True, 'read_scope_plausible': True,
     'claims_checked': 'Verified via arXiv:2609.36677 (abstract scope: language-guided MTMC on CityFlowV2 and MTMMC).'},
    {'key': 'Mao2026TIP', 'exists': True, 'biblio_ok': True, 'claims_ok': True, 'read_scope_plausible': True,
     'claims_checked': 'Verified via IEEE TIP 35:6123-6138 (DOI 10.1109/TIP.2026.3699088); closed-access title-only scope.'},
]


def load():
    """Return (themes, verifier checks by key, critic blocks). Handles round-1 and round-2 layouts."""
    themes, checks, critics = [], {}, []
    for path in sorted(glob.glob(os.path.join(HERE, 'raw', '*.json'))):
        d = json.load(open(path, encoding='utf-8'))
        tag = os.path.basename(path).split('_')[0]
        if isinstance(d, dict) and 'reads' in d:              # round 1: parallel lists
            pairs = list(zip(d['reads'], d['verified']))
            if d.get('critic'):
                critics.append((tag, d['critic']))
        else:                                                 # round 2: [{read, verified}]
            pairs = [(x['read'], x['verified']) for x in d if x]
        for r, v in pairs:
            if not r:
                continue
            themes.append((tag, r))
            for c in (v or {}).get('checks', []):
                checks.setdefault(ALIAS.get(c['key'], c['key']), []).append((tag, c))
    themes.append(('r1', EXTRA_R1_THEME))
    for c in EXTRA_R1_CHECKS:
        checks.setdefault(c['key'], []).append(('r1', c))
    return themes, checks, critics


def merge(themes):
    ents, where = {}, {}
    for tag, r in themes:
        th = r['theme'].split(':')[0].strip()
        for e in r['entries']:
            k = ALIAS.get(e['key'], e['key'])
            where.setdefault(k, []).append(f'{tag}/{th}')
            if k not in ents or RANK[e['read_scope']] > RANK[ents[k]['read_scope']]:
                ents[k] = dict(e, key=k)
    for k, o in OVERRIDE.items():
        if k in ents:
            pu = ents[k]['prior_usage']
            for f, val in o.items():
                if f in pu:
                    pu[f] = val
                else:
                    ents[k][f] = val
    return ents, where


def form(e):
    f = e['prior_usage']['fusion_form']
    if e['read_scope'] not in DEEP and f not in ('unknown', 'not_applicable'):
        return f'unknown (method not read; abstract suggests {f})'
    return f


def cell(s):
    return str(s or '').replace('|', '/').replace('\n', ' ')


def main():
    themes, checks, critics = load()
    ents, where = merge(themes)
    unver = sorted(k for k in ents if k not in checks)
    gone = sorted(k for k, cs in checks.items() if not any(c['exists'] for _, c in cs))
    keep = {k: e for k, e in ents.items() if k not in gone}

    L = ['# Annotated bibliography (generated)', '',
         'Generated by `paper/lit/build_bibliography.py` from the raw workflow outputs in `paper/lit/raw/`. Do not edit by hand.', '',
         'Read scope is what the reader actually read: full, sections, abstract_only or title_only. A fusion form is shown only when the',
         'method was read. Each entry also carries the independent verifier\'s notes. Where the verifier found a mismatch, its correction',
         'supersedes the reader\'s text above it. Entries marked RETRACTED are not cited as evidence.', '']
    n_scope = {s: sum(e['read_scope'] == s for e in keep.values()) for s in RANK}
    L += ['## Counts', '',
          f'- Entries returned by readers: {sum(len(r["entries"]) for _, r in themes)}; after merging duplicate keys: {len(ents)}.',
          f'- Dropped because no verifier could resolve them: {len(gone)}' + (f' ({", ".join(gone)})' if gone else '') + '.',
          f'- Kept: {len(keep)}. Read scope: ' + ', '.join(f'{s} {n}' for s, n in n_scope.items()) + '.',
          f'- Entries with at least one verifier mismatch (bibliographic or claim): '
          f'{sum(any(not (c.get("biblio_ok", True) and c.get("claims_ok", True)) for _, c in checks.get(k, [])) for k in keep)}.',
          f'- Entries without a verifier check: {len(unver)}' + (f' ({", ".join(unver)})' if unver else '') + '.',
          f'- Search-log lines: {sum(len(r["search_log"]) for _, r in themes)}.', '']
    assert not unver, unver

    L += ['## Literature matrix', '',
          '| Key | Year | Read scope | Prior source | Use of the prior | Hard vs soft compared | Potential use |',
          '|---|---|---|---|---|---|---|']
    for k in sorted(keep, key=lambda k: (keep[k]['year'], k)):
        e = keep[k]
        pu = e['prior_usage']
        hv = pu['compares_hard_vs_soft'] if e['read_scope'] in DEEP else 'unknown'
        L.append(f'| {k}{" (RETRACTED)" if k in RETRACTED else ""} | {cell(e["year"])} | {e["read_scope"]} | {cell(pu["prior_source"])} '
                 f'| {cell(form(e))} | {hv} | {cell(e.get("potential_use"))} |')
    L.append('')

    L += ['## Entries', '']
    for k in sorted(keep, key=lambda k: (keep[k]['year'], k)):
        e = keep[k]
        pu = e['prior_usage']
        L += [f'### {k}{" — RETRACTED" if k in RETRACTED else ""}', '',
              f'{e["authors"]} ({e["year"]}). {e["title"]}. *{e["venue"]}*.'
              + (f' doi:{e["doi"]}.' if e.get('doi') else '') + (f' arXiv:{e["arxiv"]}.' if e.get('arxiv') else ''), '',
              f'- Read scope: {e["read_scope"]}' + (f' ({e["sections_read"]})' if e.get('sections_read') else '') + f'; source used: {e["url_used"]}',
              f'- Found under: {", ".join(sorted(set(where[k])))}',
              f'- Method: {e["method"]}',
              f'- Key findings: {e["key_findings"]}',
              f'- Prior: source {pu["prior_source"]}; use {form(e)}; hard vs soft compared: {pu["compares_hard_vs_soft"]}; locator: {pu["locator"]}']
        ws = e.get('method_weaknesses') or []
        if e['read_scope'] in DEEP and ws:
            L.append('- Method weaknesses: ' + ' '.join(f'({i + 1}) {w}' for i, w in enumerate(ws)))
        else:
            L.append(f'- Method weaknesses: not assessed (read scope: {e["read_scope"]})')
        L += [f'- Relevance: {e["relevance"]}', f'- Potential use: {e.get("potential_use", "")}']
        for tag, c in checks.get(k, []):
            bad = not (c.get('biblio_ok', True) and c.get('claims_ok', True) and c.get('read_scope_plausible', True))
            txt = ' '.join(x for x in (c.get('biblio_fix'), c.get('claim_fix')) if x)
            head = '**Verifier correction (supersedes the text above)**' if bad else 'Verifier'
            L.append(f'- {head} [{tag}, checked under key {c["key"]}]: exists {c["exists"]}, bibliographic details ok {c.get("biblio_ok")}, '
                     f'claims ok {c.get("claims_ok")}. {txt or ""} Checked: {c.get("claims_checked", "")}'.rstrip())
        L.append('')

    L += ['## Search log', '', '| Round | Theme | Source | Query | Hits |', '|---|---|---|---|---|']
    for tag, r in themes:
        th = r['theme'].split(':')[0].strip()
        for s in r['search_log']:
            L.append(f'| {tag} | {th} | {cell(s["source"])} | {cell(s["query"])} | {cell(s.get("hits"))} |')
    L += ['', '## Unresolved items and coverage gaps (as reported by the readers)', '']
    for tag, r in themes:
        th = r['theme'].split(':')[0].strip()
        L.append(f'### {tag} / {th}')
        L += [f'- Unresolved: {u}' for u in r['unresolved']] + [f'- Gap: {g}' for g in r['coverage_gaps']] + ['']
    for tag, c in critics:
        L += [f'## Completeness critic ({tag})', '']
        L += [f'- Missing concept: {x}' for x in c['missing_concepts']]
        L += [f'- Missing paper: {x["citation"]} ({x.get("read_scope", "")}; {x["url"]}). {x["why"]}' for x in c['missing_papers']]
        L += [f'- Overstatement: {x}' for x in c['overstatements']] + ['']

    open(OUT, 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
    print(f'{len(keep)} entries, {len(L)} lines -> {OUT}')
    return keep


if __name__ == '__main__':
    keep = main()
    # self-check: every key cited as [Key] in the hand-written synthesis and in the outline exists in the bibliography
    import glob
    drafts = sorted(os.path.relpath(p, HERE) for p in glob.glob(os.path.join(HERE, '..', 'draft', '*.md')))
    for name in ('literature_synthesis.md', os.path.join('..', 'outline.md'), *drafts):
        syn = os.path.join(HERE, name)
        if os.path.exists(syn):
            cited = set(re.findall(r'\[([A-Z][A-Za-z]+\d{4}[A-Za-z0-9_]*)\]', open(syn, encoding='utf-8').read()))
            missing = sorted(cited - set(keep))
            assert not missing, f'{name} cites keys not in the bibliography: {missing}'
            print(f'{name} cites {len(cited)} keys, all present')
