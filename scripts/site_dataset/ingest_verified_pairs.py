"""Step 5 (Post-Author Visual Review): Ingest verified worker-matching JSON and induce empirical camera adjacency graph.

Usage:
  PYTHONPATH=src python -P scripts/site_dataset/ingest_verified_pairs.py --selftest
  PYTHONPATH=src python -P scripts/site_dataset/ingest_verified_pairs.py <verified_transitions_SITE.json> [--out DIR]
"""
import csv
import json
import os
import statistics
import sys

from site_dataset import REPORTS_V1_DIR


def _effective_span(tid, raw_t0, raw_t1, tracklet_edits):
    """Adjust tracklet temporal span or drop it using user tracklet_edits when present."""
    ed = tracklet_edits.get(tid)
    if not ed:
        return float(raw_t0), float(raw_t1)
    if ed.get('dropped') or ed.get('kept_count') == 0:
        return None
    c0 = ed.get('cleaned_t0')
    c1 = ed.get('cleaned_t1')
    if c0 is not None and c1 is not None and str(c0).strip() != '' and str(c1).strip() != '':
        return float(c0), float(c1)
    return float(raw_t0), float(raw_t1)


def induce_empirical_graph(data):
    """Build empirical worker-transition graph and clock-offset summary from human-verified pairs."""
    site = data['site']
    excluded = set(data.get('excluded_cameras') or [])
    pairs = data.get('pairs') or []
    tracklet_edits = data.get('tracklet_edits') or {}

    undirected = {}
    directed = {}
    clock_obs = {}
    summary_counts = {'total': len(pairs), 'same': 0, 'diff': 0, 'unsure': 0, 'unreviewed': 0, 'skipped_dropped_tracklet': 0}

    for p in pairs:
        v = (p.get('verdict') or '').strip().lower()
        if v == 'same':
            summary_counts['same'] += 1
        elif v == 'diff':
            summary_counts['diff'] += 1
        elif v == 'unsure':
            summary_counts['unsure'] += 1
        else:
            summary_counts['unreviewed'] += 1

        ca, cb = p['cam_a'], p['cam_b']
        if ca in excluded or cb in excluded:
            continue
        key = tuple(sorted((ca, cb)))
        st = undirected.setdefault(key, {
            'cam_u': key[0],
            'cam_v': key[1],
            'n_same': 0,
            'n_diff': 0,
            'n_unsure': 0,
            'dts_s': [],
            'windows': set(),
            'pair_ids_same': [],
        })
        st['windows'].add(p.get('window_id', ''))
        if v == 'same':
            sp_a = _effective_span(p.get('tracklet_a', ''), p['t0_a'], p['t1_a'], tracklet_edits)
            sp_b = _effective_span(p.get('tracklet_b', ''), p['t0_b'], p['t1_b'], tracklet_edits)
            if sp_a is None or sp_b is None:
                summary_counts['skipped_dropped_tracklet'] += 1
                continue
            st['n_same'] += 1
            st['pair_ids_same'].append(p.get('pair_id', ''))
            # Determine transition order: compare tracklet end/start
            t0a, t1a = sp_a
            t0b, t1b = sp_b
            mid_a, mid_b = 0.5 * (t0a + t1a), 0.5 * (t0b + t1b)
            if mid_a <= mid_b:
                src, dst, dt_signed = ca, cb, t0b - t1a
            else:
                src, dst, dt_signed = cb, ca, t0a - t1b
            st['dts_s'].append(round(dt_signed, 3))
            drec = directed.setdefault((src, dst), {'src': src, 'dst': dst, 'n_same': 0, 'dts_s': [], 'windows': set()})
            drec['n_same'] += 1
            drec['dts_s'].append(round(dt_signed, 3))
            drec['windows'].add(p.get('window_id', ''))

            off_note = p.get('clock_offset_note_s')
            if off_note is not None and str(off_note).strip() != '':
                clock_obs.setdefault((ca, cb), []).append(float(off_note))
        elif v == 'diff':
            st['n_diff'] += 1
        elif v == 'unsure':
            st['n_unsure'] += 1

    undirected_edges = []
    for key in sorted(undirected):
        st = undirected[key]
        if st['n_same'] <= 0:
            continue
        dts = sorted(st['dts_s'])
        overlap_obs = any(d <= 0.0 for d in dts)
        undirected_edges.append({
            'cam_u': st['cam_u'],
            'cam_v': st['cam_v'],
            'n_same': st['n_same'],
            'n_diff': st['n_diff'],
            'n_unsure': st['n_unsure'],
            'edge_type': 'overlap_or_adjacent' if overlap_obs else 'non_overlapping_transit',
            'dt_min_s': round(dts[0], 2),
            'dt_median_s': round(statistics.median(dts), 2),
            'dt_max_s': round(dts[-1], 2),
            'windows': sorted(w for w in st['windows'] if w),
            'pair_ids_same': st['pair_ids_same'],
        })

    directed_edges = []
    for (src, dst), drec in sorted(directed.items()):
        dts = sorted(drec['dts_s'])
        directed_edges.append({
            'src': src,
            'dst': dst,
            'n_same': drec['n_same'],
            'edge_type': 'overlap' if any(d <= 0.0 for d in dts) else 'transit',
            'dt_min_s': round(dts[0], 2),
            'dt_median_s': round(statistics.median(dts), 2),
            'dt_max_s': round(dts[-1], 2),
            'windows': sorted(w for w in drec['windows'] if w),
        })

    pair_stats = []
    for key in sorted(undirected):
        st = undirected[key]
        pair_stats.append({
            'cam_u': st['cam_u'],
            'cam_v': st['cam_v'],
            'n_same': st['n_same'],
            'n_diff': st['n_diff'],
            'n_unsure': st['n_unsure'],
            'adjacent_empirical': st['n_same'] >= 1,
            'dt_median_s': round(statistics.median(st['dts_s']), 2) if st['dts_s'] else '',
            'windows': '|'.join(sorted(w for w in st['windows'] if w)),
        })

    clock_summary = [
        {'cam_a': ca, 'cam_b': cb, 'n_obs': len(vals), 'median_offset_s': round(statistics.median(vals), 3)}
        for (ca, cb), vals in sorted(clock_obs.items())
    ]

    cleaning_summary = {
        'n_edited_tracklets': len(tracklet_edits),
        'n_deleted_crops': sum(len(ed.get('deleted_crops') or []) for ed in tracklet_edits.values()),
        'n_split_tracklets': sum(1 for ed in tracklet_edits.values() if (ed.get('split_before') or [])),
        'n_dropped_tracklets': sum(1 for ed in tracklet_edits.values() if ed.get('dropped') or ed.get('kept_count') == 0),
    }

    return {
        'site': site,
        'graph_semantics': 'empirical_worker_transition_graph_from_human_visual_matching',
        'excluded_cameras': sorted(excluded),
        'review_counts': summary_counts,
        'tracklet_cleaning_summary': cleaning_summary,
        'n_adjacent_undirected_edges': len(undirected_edges),
        'n_directed_edges': len(directed_edges),
        'undirected_edges': undirected_edges,
        'directed_edges': directed_edges,
        'all_reviewed_camera_pairs': pair_stats,
        'clock_offset_observations': clock_summary,
    }


def main(json_path, out_dir=REPORTS_V1_DIR):
    data = json.load(open(json_path, encoding='utf-8'))
    res = induce_empirical_graph(data)
    site = res['site']
    os.makedirs(out_dir, exist_ok=True)
    out_json = os.path.join(out_dir, f'camera_adjacency_empirical_{site}.json')
    out_csv = os.path.join(out_dir, f'camera_adjacency_empirical_{site}.csv')
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    if res['all_reviewed_camera_pairs']:
        with open(out_csv, 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, list(res['all_reviewed_camera_pairs'][0].keys()))
            wr.writeheader()
            wr.writerows(res['all_reviewed_camera_pairs'])
    print(f"{site}: reviewed={res['review_counts']} -> {res['n_adjacent_undirected_edges']} undirected edges, "
          f"{res['n_directed_edges']} directed edges")
    for e in res['undirected_edges']:
        print(f"  {e['cam_u']} <-> {e['cam_v']} | n_same={e['n_same']} | dt_med={e['dt_median_s']}s | {e['edge_type']}")
    print(f'wrote {out_json}, {out_csv}')


def selftest():
    mock = {
        'site': 'mock_site',
        'excluded_cameras': ['c99'],
        'pairs': [
            {'pair_id': 'p1', 'window_id': 'w1', 'cam_a': 'c01', 'cam_b': 'c02',
             't0_a': 10.0, 't1_a': 20.0, 't0_b': 25.0, 't1_b': 35.0, 'verdict': 'same'},
            {'pair_id': 'p2', 'window_id': 'w1', 'cam_a': 'c01', 'cam_b': 'c02',
             't0_a': 50.0, 't1_a': 60.0, 't0_b': 63.0, 't1_b': 70.0, 'verdict': 'same'},
            {'pair_id': 'p3', 'window_id': 'w1', 'cam_a': 'c01', 'cam_b': 'c03',
             't0_a': 100.0, 't1_a': 120.0, 't0_b': 115.0, 't1_b': 130.0, 'verdict': 'same', 'clock_offset_note_s': -1.5},
            {'pair_id': 'p4', 'window_id': 'w1', 'cam_a': 'c02', 'cam_b': 'c03',
             't0_a': 40.0, 't1_a': 45.0, 't0_b': 60.0, 't1_b': 65.0, 'verdict': 'diff'},
            {'pair_id': 'p5', 'window_id': 'w1', 'cam_a': 'c01', 'cam_b': 'c99',
             't0_a': 10.0, 't1_a': 20.0, 't0_b': 22.0, 't1_b': 30.0, 'verdict': 'same'},
        ],
    }
    res = induce_empirical_graph(mock)
    assert res['n_adjacent_undirected_edges'] == 2, res
    assert res['n_directed_edges'] == 2
    assert res['review_counts'] == {'total': 5, 'same': 4, 'diff': 1, 'unsure': 0, 'unreviewed': 0, 'skipped_dropped_tracklet': 0}
    e12 = next(e for e in res['undirected_edges'] if e['cam_u'] == 'c01' and e['cam_v'] == 'c02')
    assert e12['n_same'] == 2 and e12['dt_median_s'] == 4.0 and e12['edge_type'] == 'non_overlapping_transit'
    e13 = next(e for e in res['undirected_edges'] if e['cam_u'] == 'c01' and e['cam_v'] == 'c03')
    assert e13['edge_type'] == 'overlap_or_adjacent' and e13['dt_min_s'] == -5.0
    assert res['clock_offset_observations'][0]['median_offset_s'] == -1.5

    # Test tracklet_edits: cleaned_t0/t1 shrinks span, dropped tracklet suppresses edge
    mock_cleaned = {
        'site': 'mock_site',
        'tracklet_edits': {
            'ta': {'deleted_crops': [4], 'cleaned_t0': 10.0, 'cleaned_t1': 16.0},
            'tb': {'deleted_crops': [], 'dropped': True},
        },
        'pairs': [
            {'pair_id': 'p1', 'window_id': 'w1', 'cam_a': 'c01', 'cam_b': 'c02',
             'tracklet_a': 'ta', 'tracklet_b': 'tc', 't0_a': 10.0, 't1_a': 20.0, 't0_b': 22.0, 't1_b': 30.0, 'verdict': 'same'},
            {'pair_id': 'p2', 'window_id': 'w1', 'cam_a': 'c01', 'cam_b': 'c03',
             'tracklet_a': 'ta', 'tracklet_b': 'tb', 't0_a': 10.0, 't1_a': 20.0, 't0_b': 25.0, 't1_b': 30.0, 'verdict': 'same'},
        ],
    }
    res2 = induce_empirical_graph(mock_cleaned)
    assert res2['n_adjacent_undirected_edges'] == 1
    assert res2['undirected_edges'][0]['dt_median_s'] == 6.0  # 22.0 - 16.0
    assert res2['review_counts']['skipped_dropped_tracklet'] == 1
    assert res2['tracklet_cleaning_summary']['n_dropped_tracklets'] == 1
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--selftest']:
        selftest()
    else:
        main(a[0], a[2] if len(a) > 2 and a[1] == '--out' else REPORTS_V1_DIR)
