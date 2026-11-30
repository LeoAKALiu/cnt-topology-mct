r"""Generate consolidated 3-site empirical adjacency & post-cleaning benchmark summary.

Usage:
  PYTHONPATH=src;scripts python -P scripts/site_dataset/summarize_empirical_benchmark.py --selftest
  PYTHONPATH=src;scripts python -P scripts/site_dataset/summarize_empirical_benchmark.py
"""
import csv
import datetime as dt
import json
import os
import sys
import tempfile

from site_dataset import DATASET_V1_DIR, FMT, REPORTS_V1_DIR

SITES_ORDER = ('suhexi', 'jinan_ch', 'xian')
SITE_NAMES_CN = {
    'suhexi': '招商site-SH (suhexi · 8路地面通道网)',
    'jinan_ch': 'site-JN (jinan_ch · 10路现场/门禁/料场)',
    'xian': '西安项目 (xian_20231218 · 7路高处作业面方案B负对照)',
}


def _count_keep_tracks(csv_path):
    if not os.path.isfile(csv_path):
        return 0
    with open(csv_path, encoding='utf-8-sig') as f:
        return sum(1 for r in csv.DictReader(f) if str(r.get('keep', '')).strip().lower() in ('true', '1'))


def summarize_benchmark(data_root=DATASET_V1_DIR, reports_dir=REPORTS_V1_DIR):
    """Aggregate 3-site finalized empirical graphs, cleaning actions, and ReID totals."""
    roster_rows = [
        r for r in csv.DictReader(open(os.path.join(reports_dir, 'roster_v2_confirmed.csv'), encoding='utf-8-sig'))
        if r['status'] == 'active'
    ]
    wt_rows = list(csv.DictReader(open(os.path.join(reports_dir, 'worker_tracklets_summary_v1.csv'), encoding='utf-8-sig')))
    pur_rows = list(csv.DictReader(open(os.path.join(reports_dir, 'seq_purity_summary_v1.csv'), encoding='utf-8-sig')))

    wt_by_key = {(r['window_id'], r['camera']): r for r in wt_rows}
    pur_by_key = {(r['window_id'], r['camera']): r for r in pur_rows}

    site_summaries = []
    totals = {
        'n_sites': 0,
        'n_active_streams': len(roster_rows),
        'pairs_total': 0,
        'same': 0,
        'diff': 0,
        'unsure': 0,
        'unreviewed': 0,
        'skipped_dropped_tracklet': 0,
        'undirected_edges': 0,
        'directed_edges': 0,
        'raw_keep_tracks': 0,
        'cleaned_keep_tracks': 0,
        'edited_tracklets': 0,
        'cropped_tracklets': 0,
        'split_tracklets': 0,
        'dropped_tracklets': 0,
        'deleted_crops': 0,
        'cleaned_reid_finite': 0,
        'cleaned_crops_total': 0,
        'remaining_impure_suspect': 0,
        'remaining_id_switch_suspect': 0,
        'remaining_outlier_crops_total': 0,
    }

    for site in SITES_ORDER:
        s_roster = [r for r in roster_rows if r['site'] == site]
        if not s_roster:
            continue
        totals['n_sites'] += 1
        cams = sorted({r['camera'] for r in s_roster})
        cam_labels = {r['camera']: r['cam_label_cn'] for r in s_roster}
        windows = sorted({r['window_id'] for r in s_roster})

        raw_keep = 0
        for r in s_roster:
            wid, cam = r['window_id'], r['camera']
            raw_p = os.path.join(data_root, wid, 'tracklets', 'raw_backup', f'tracklets_{cam}.csv')
            cur_p = os.path.join(data_root, wid, 'tracklets', f'tracklets_{cam}.csv')
            raw_keep += _count_keep_tracks(raw_p if os.path.isfile(raw_p) else cur_p)

        cleaned_keep = sum(int(wt_by_key[(r['window_id'], r['camera'])]['n_tracks_keep']) for r in s_roster)
        reid_fin = sum(int(wt_by_key[(r['window_id'], r['camera'])]['n_reid_finite']) for r in s_roster)
        crops_tot = sum(int(pur_by_key[(r['window_id'], r['camera'])]['n_crops_total']) for r in s_roster)
        impure_rem = sum(int(pur_by_key[(r['window_id'], r['camera'])]['n_impure_suspect']) for r in s_roster)
        sw_rem = sum(int(pur_by_key[(r['window_id'], r['camera'])]['n_id_switch_suspect']) for r in s_roster)
        out_rem = sum(int(pur_by_key[(r['window_id'], r['camera'])]['n_outlier_crops_total']) for r in s_roster)

        adj = json.load(open(os.path.join(reports_dir, f'camera_adjacency_empirical_{site}.json'), encoding='utf-8'))
        cln_p = os.path.join(reports_dir, f'tracklet_cleaning_report_{site}.json')
        cln = json.load(open(cln_p, encoding='utf-8')) if os.path.isfile(cln_p) else {}
        ver_p = os.path.join(data_root, f'verified_transitions_{site}.json')
        ver = json.load(open(ver_p, encoding='utf-8')) if os.path.isfile(ver_p) else {}
        t_edits = ver.get('tracklet_edits') or {}

        n_deleted_crops = sum(len(ed.get('deleted_crops') or []) for ed in t_edits.values())
        rc = adj['review_counts']
        connected = sorted({e['cam_u'] for e in adj['undirected_edges']} | {e['cam_v'] for e in adj['undirected_edges']})
        isolated = sorted(set(cams) - set(connected))
        pair_stats = adj.get('all_reviewed_camera_pairs') or []
        zero_same_pairs = sum(1 for cp in pair_stats if int(cp['n_same']) == 0)

        edges_labeled = [
            {
                'cam_u': e['cam_u'],
                'label_u': cam_labels.get(e['cam_u'], e['cam_u']),
                'cam_v': e['cam_v'],
                'label_v': cam_labels.get(e['cam_v'], e['cam_v']),
                'n_same': e['n_same'],
                'n_diff': e['n_diff'],
                'n_unsure': e['n_unsure'],
                'edge_type': e['edge_type'],
                'dt_median_s': e['dt_median_s'],
                'dt_min_s': e['dt_min_s'],
                'dt_max_s': e['dt_max_s'],
            }
            for e in adj['undirected_edges']
        ]

        s_obj = {
            'site': site,
            'site_title': SITE_NAMES_CN.get(site, site),
            'windows': windows,
            'n_cameras': len(cams),
            'cameras': cams,
            'cam_labels': cam_labels,
            'raw_keep_tracks': raw_keep,
            'cleaned_keep_tracks': cleaned_keep,
            'pairs_reviewed': rc['total'],
            'same': rc['same'],
            'diff': rc['diff'],
            'unsure': rc['unsure'],
            'unreviewed': rc['unreviewed'],
            'skipped_dropped_tracklet': rc['skipped_dropped_tracklet'],
            'edited_tracklets': int(cln.get('n_records', len(t_edits))),
            'cropped_tracklets': int(cln.get('n_cropped', 0)),
            'split_tracklets': int(cln.get('n_split', 0)),
            'dropped_tracklets': int(cln.get('n_dropped', 0)),
            'deleted_crops': n_deleted_crops,
            'undirected_edges_count': adj['n_adjacent_undirected_edges'],
            'directed_edges_count': adj['n_directed_edges'],
            'connected_cameras': connected,
            'isolated_cameras': isolated,
            'zero_same_camera_pairs': zero_same_pairs,
            'total_camera_pairs': len(pair_stats),
            'cleaned_reid_finite': reid_fin,
            'cleaned_crops_total': crops_tot,
            'remaining_impure_suspect': impure_rem,
            'remaining_id_switch_suspect': sw_rem,
            'remaining_outlier_crops_total': out_rem,
            'undirected_edges': edges_labeled,
        }
        site_summaries.append(s_obj)

        totals['pairs_total'] += rc['total']
        totals['same'] += rc['same']
        totals['diff'] += rc['diff']
        totals['unsure'] += rc['unsure']
        totals['unreviewed'] += rc['unreviewed']
        totals['skipped_dropped_tracklet'] += rc['skipped_dropped_tracklet']
        totals['undirected_edges'] += adj['n_adjacent_undirected_edges']
        totals['directed_edges'] += adj['n_directed_edges']
        totals['raw_keep_tracks'] += raw_keep
        totals['cleaned_keep_tracks'] += cleaned_keep
        totals['edited_tracklets'] += s_obj['edited_tracklets']
        totals['cropped_tracklets'] += s_obj['cropped_tracklets']
        totals['split_tracklets'] += s_obj['split_tracklets']
        totals['dropped_tracklets'] += s_obj['dropped_tracklets']
        totals['deleted_crops'] += n_deleted_crops
        totals['cleaned_reid_finite'] += reid_fin
        totals['cleaned_crops_total'] += crops_tot
        totals['remaining_impure_suspect'] += impure_rem
        totals['remaining_id_switch_suspect'] += sw_rem
        totals['remaining_outlier_crops_total'] += out_rem

    return {
        'generated_at': dt.datetime.now().strftime(FMT),
        'sites': site_summaries,
        'totals': totals,
    }


def write_summary(res, reports_dir=REPORTS_V1_DIR):
    os.makedirs(reports_dir, exist_ok=True)
    out_json = os.path.join(reports_dir, 'empirical_graphs_summary_v1.json')
    out_md = os.path.join(reports_dir, 'empirical_graphs_summary_v1.md')
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=2)

    t = res['totals']
    lines = [
        '# 三工地实证跨镜头工人基准汇总（`empirical_graphs_summary_v1`）',
        '',
        f'> **生成时间**：{res["generated_at"]} · 共 **{t["n_sites"]}** 座工地、**{t["n_active_streams"]}** 路活跃机位，全部完成人工跨镜核验（`{t["pairs_total"]}` 对，`unreviewed = {t["unreviewed"]}`）与同镜序列清洗。',
        '',
        '## 1. 分工地总览',
        '',
        '| 工地 | 窗口 | 机位数 | 有效轨迹 (清洗前 → 后) | 核验配对 (`same / diff / unsure`) | 序列清洗 (裁剪 / 作废 / 删帧) | 无向边 / 有向边 | 连通机位 / 孤立机位 | 零转移相机对 |',
        '|---|---|---:|---:|---|---:|---:|---|---:|',
    ]
    for s in res['sites']:
        iso = ', '.join(f'`{c}`' for c in s['isolated_cameras']) if s['isolated_cameras'] else '无'
        lines.append(
            f"| **{s['site_title']}** | `{'+'.join(s['windows'])}` | {s['n_cameras']} | "
            f"{s['raw_keep_tracks']} → **{s['cleaned_keep_tracks']}** | "
            f"{s['pairs_reviewed']} (`{s['same']} / {s['diff']} / {s['unsure']}`) | "
            f"{s['edited_tracklets']} ({s['cropped_tracklets']} / {s['dropped_tracklets']} / {s['deleted_crops']}) | "
            f"**{s['undirected_edges_count']} / {s['directed_edges_count']}** | "
            f"{len(s['connected_cameras'])}/{s['n_cameras']} · 孤立: {iso} | "
            f"{s['zero_same_camera_pairs']}/{s['total_camera_pairs']} |"
        )
    lines.append(
        f"| **合计** | 3 窗口 | **{t['n_active_streams']}** | "
        f"{t['raw_keep_tracks']} → **{t['cleaned_keep_tracks']}** | "
        f"**{t['pairs_total']}** (`{t['same']} / {t['diff']} / {t['unsure']}`) | "
        f"**{t['edited_tracklets']}** ({t['cropped_tracklets']} / {t['dropped_tracklets']} / {t['deleted_crops']}) | "
        f"**{t['undirected_edges']} / {t['directed_edges']}** | — | — |"
    )

    lines += [
        '',
        '## 2. 清洗后特征矩阵与序列纯度总计（25 路活跃流）',
        '',
        f'- **有效轨迹 ReID 特征 (`>=5 框`, `512-D OSNet-AIN`)**：`{t["cleaned_reid_finite"]}` 条',
        f'- **单帧采样序列图与 `OSNet-AIN` 向量总量**：`{t["cleaned_crops_total"]}` 张',
        f'- **清洗后残留预警**：疑似混入异人序列 `{t["remaining_impure_suspect"]}` 条、疑似串号切分点 `{t["remaining_id_switch_suspect"]}` 处、异常单帧 `{t["remaining_outlier_crops_total"]}` 张',
        '',
        '## 3. 分工地完整实证边表',
        '',
    ]
    for s in res['sites']:
        lines += [
            f"### {s['site_title']}（{s['undirected_edges_count']} 条无向边 / {s['directed_edges_count']} 条有向边）",
            '',
            '| 相机 U | 点位 U | 相机 V | 点位 V | `same` / `diff` / `unsure` | 边类型 | 中位时延 `dt_med` [min, max] |',
            '|---|---|---|---|---:|---|---|',
        ]
        for e in s['undirected_edges']:
            lu = str(e['label_u']).replace('|', '·')
            lv = str(e['label_v']).replace('|', '·')
            lines.append(
                f"| `{e['cam_u']}` | {lu} | `{e['cam_v']}` | {lv} | "
                f"`{e['n_same']} / {e['n_diff']} / {e['n_unsure']}` | `{e['edge_type']}` | "
                f"**{e['dt_median_s']}s** [`{e['dt_min_s']}`, `{e['dt_max_s']}`] |"
            )
        lines.append('')

    with open(out_md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print(f'wrote {out_json}, {out_md}')
    return out_json, out_md


def selftest():
    with tempfile.TemporaryDirectory() as td:
        droot = os.path.join(td, 'data')
        rdir = os.path.join(td, 'reports')
        for p in (os.path.join(droot, 'w1', 'tracklets', 'raw_backup'), rdir):
            os.makedirs(p, exist_ok=True)
        with open(os.path.join(rdir, 'roster_v2_confirmed.csv'), 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, ['window_id', 'site', 'camera', 'status', 'cam_label_cn'])
            wr.writeheader()
            wr.writerow({'window_id': 'w1', 'site': 'suhexi', 'camera': 'c01', 'status': 'active', 'cam_label_cn': '门1'})
            wr.writerow({'window_id': 'w1', 'site': 'suhexi', 'camera': 'c02', 'status': 'active', 'cam_label_cn': '门2'})
        for cname, raw_n, clean_n in (('c01', 4, 3), ('c02', 5, 5)):
            with open(os.path.join(droot, 'w1', 'tracklets', 'raw_backup', f'tracklets_{cname}.csv'), 'w', newline='', encoding='utf-8-sig') as f:
                wr = csv.DictWriter(f, ['tracklet_id', 'keep'])
                wr.writeheader()
                for i in range(raw_n):
                    wr.writerow({'tracklet_id': f'{cname}_{i}', 'keep': True})
            with open(os.path.join(droot, 'w1', 'tracklets', f'tracklets_{cname}.csv'), 'w', newline='', encoding='utf-8-sig') as f:
                wr = csv.DictWriter(f, ['tracklet_id', 'keep'])
                wr.writeheader()
                for i in range(clean_n):
                    wr.writerow({'tracklet_id': f'{cname}_{i}', 'keep': True})
        with open(os.path.join(rdir, 'worker_tracklets_summary_v1.csv'), 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, ['window_id', 'camera', 'n_tracks_keep', 'n_reid_finite'])
            wr.writeheader()
            wr.writerow({'window_id': 'w1', 'camera': 'c01', 'n_tracks_keep': 3, 'n_reid_finite': 4})
            wr.writerow({'window_id': 'w1', 'camera': 'c02', 'n_tracks_keep': 5, 'n_reid_finite': 5})
        with open(os.path.join(rdir, 'seq_purity_summary_v1.csv'), 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, ['window_id', 'camera', 'n_crops_total', 'n_impure_suspect', 'n_id_switch_suspect', 'n_outlier_crops_total'])
            wr.writeheader()
            wr.writerow({'window_id': 'w1', 'camera': 'c01', 'n_crops_total': 20, 'n_impure_suspect': 1, 'n_id_switch_suspect': 0, 'n_outlier_crops_total': 1})
            wr.writerow({'window_id': 'w1', 'camera': 'c02', 'n_crops_total': 30, 'n_impure_suspect': 0, 'n_id_switch_suspect': 0, 'n_outlier_crops_total': 0})
        json.dump({
            'site': 'suhexi',
            'review_counts': {'total': 10, 'same': 2, 'diff': 8, 'unsure': 0, 'unreviewed': 0, 'skipped_dropped_tracklet': 0},
            'n_adjacent_undirected_edges': 1,
            'n_directed_edges': 1,
            'undirected_edges': [{'cam_u': 'c01', 'cam_v': 'c02', 'n_same': 2, 'n_diff': 8, 'n_unsure': 0, 'edge_type': 'non_overlapping_transit', 'dt_median_s': 12.0, 'dt_min_s': 10.0, 'dt_max_s': 14.0}],
            'all_reviewed_camera_pairs': [{'cam_u': 'c01', 'cam_v': 'c02', 'n_same': 2}],
        }, open(os.path.join(rdir, 'camera_adjacency_empirical_suhexi.json'), 'w', encoding='utf-8'))
        json.dump({'site': 'suhexi', 'n_records': 1, 'n_cropped': 0, 'n_split': 0, 'n_dropped': 1}, open(os.path.join(rdir, 'tracklet_cleaning_report_suhexi.json'), 'w', encoding='utf-8'))
        json.dump({'site': 'suhexi', 'tracklet_edits': {'t1': {'deleted_crops': [1, 2], 'dropped': True}}}, open(os.path.join(droot, 'verified_transitions_suhexi.json'), 'w', encoding='utf-8'))

        res = summarize_benchmark(data_root=droot, reports_dir=rdir)
        assert res['totals']['raw_keep_tracks'] == 9 and res['totals']['cleaned_keep_tracks'] == 8
        assert res['totals']['deleted_crops'] == 2 and res['totals']['undirected_edges'] == 1
        j, m = write_summary(res, reports_dir=rdir)
        assert os.path.isfile(j) and os.path.isfile(m)
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
    else:
        res = summarize_benchmark()
        write_summary(res)
