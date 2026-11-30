r"""Step 5: End-to-end programmatic verification of Stage-2 outputs and generation of stage2_worker_matching_guide.md.

Usage:
  PYTHONPATH=src;scripts python -P scripts/site_dataset/verify_stage2.py --selftest
  PYTHONPATH=src;scripts python -P scripts/site_dataset/verify_stage2.py

Strictly never reads, opens, or decodes any worker crop/thumbnail/contact-sheet image pixels.
"""
import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np

from site_dataset import (
    DATASET_V1_DIR,
    FEATURES_V1_DIR,
    FMT,
    REPO_ROOT,
    REPORTS_V1_DIR,
)


def parse_html_data(html_path):
    txt = open(html_path, encoding='utf-8').read()
    assert 'http://' not in txt and 'https://' not in txt, f'external HTTP URL found in {html_path}'
    m = re.search(r'<script id="site-data" type="application/json">(.*?)</script>', txt, flags=re.DOTALL)
    assert m, f'missing site-data JSON script block in {html_path}'
    raw = m.group(1).replace('<\\/', '</')
    return json.loads(raw)


def verify_all(data_dir=DATASET_V1_DIR, feat_dir=FEATURES_V1_DIR, reports_dir=REPORTS_V1_DIR, check_git=True):
    roster = [r for r in csv.DictReader(open(os.path.join(reports_dir, 'roster_v2_confirmed.csv'), encoding='utf-8-sig')) if r['status'] == 'active']
    active_keys = {(r['window_id'], r['camera']) for r in roster}
    assert len(active_keys) == 25, f'expected 25 active streams, got {len(active_keys)}'

    clock_rows = list(csv.DictReader(open(os.path.join(reports_dir, 'clock_grid_summary_v2.csv'), encoding='utf-8-sig')))
    assert {(r['window_id'], r['camera']) for r in clock_rows} == active_keys, 'clock_grid_summary_v2 missing keys'
    for r in clock_rows:
        assert int(r['n_grid_ok']) > 0, r
    jinan_low_osd = [r['camera'] for r in clock_rows if r['site'] == 'jinan_ch' and float(r['grid_osd_pct']) < 20.0]
    assert len(jinan_low_osd) <= 3, f'too many jinan_ch cameras <20% OSD coverage: {jinan_low_osd}'

    tr_rows = list(csv.DictReader(open(os.path.join(reports_dir, 'worker_tracklets_summary_v1.csv'), encoding='utf-8-sig')))
    assert {(r['window_id'], r['camera']) for r in tr_rows} == active_keys, 'worker_tracklets_summary_v1 missing keys'

    pur_csv = os.path.join(reports_dir, 'seq_purity_summary_v1.csv')
    pur_rows = list(csv.DictReader(open(pur_csv, encoding='utf-8-sig')))
    assert {(r['window_id'], r['camera']) for r in pur_rows} == active_keys, 'seq_purity_summary_v1 missing keys'

    # Check every ReID .npy + _ids.txt + per-crop osnet_crops .npz + seq_meta
    n_reid_total = 0
    n_crop_emb_total = 0
    for wid, cam in sorted(active_keys):
        npy_p = os.path.join(feat_dir, wid, f'osnet_ain_x1_0_msmt17_{cam}.npy')
        ids_p = os.path.join(feat_dir, wid, f'osnet_ain_x1_0_msmt17_{cam}_ids.txt')
        npz_p = os.path.join(feat_dir, wid, f'osnet_crops_{cam}.npz')
        seq_p = os.path.join(data_dir, wid, 'tracklets', f'seq_meta_{cam}.json')
        raw_seq_p = os.path.join(data_dir, wid, 'tracklets', 'raw_backup', f'seq_meta_{cam}.json')
        assert os.path.isfile(npy_p) and os.path.isfile(ids_p), (npy_p, ids_p)
        assert os.path.isfile(npz_p) and os.path.isfile(seq_p), (npz_p, seq_p)

        F = np.load(npy_p)
        ids = open(ids_p, encoding='utf-8').read().split()
        assert F.dtype == np.float32 and F.ndim == 2 and F.shape == (len(ids), 512), (wid, cam, F.shape, len(ids))
        if len(F):
            ok = np.isfinite(F[:, 0])
            if ok.any():
                assert np.isfinite(F[ok]).all()
                assert np.allclose(np.linalg.norm(F[ok], axis=1), 1.0, atol=1e-4), (wid, cam)
            n_reid_total += int(ok.sum())

        npz = np.load(npz_p)
        E = npz['embeddings']
        assert E.dtype == np.float32 and E.ndim == 2 and E.shape[1] == 512, (wid, cam, E.shape)
        ref_meta = json.load(open(raw_seq_p if os.path.isfile(raw_seq_p) else seq_p, encoding='utf-8'))
        expected_crops = sum(int(v['k']) for v in ref_meta.values())
        assert E.shape[0] == expected_crops, (wid, cam, E.shape[0], expected_crops)
        if len(E):
            ok_e = np.isfinite(E[:, 0])
            if ok_e.any():
                assert np.isfinite(E[ok_e]).all()
                assert np.allclose(np.linalg.norm(E[ok_e], axis=1), 1.0, atol=1e-4), (wid, cam)
            n_crop_emb_total += int(ok_e.sum())

    # Check HTMLs + zero external URLs + image paths exist on disk with size > 0
    site_stats = {}
    for site in ('suhexi', 'xian', 'jinan_ch'):
        hp = os.path.join(data_dir, f'review_{site}.html')
        assert os.path.isfile(hp), hp
        data = parse_html_data(hp)
        pairs = data['pairs']
        tracklets_map = data.get('tracklets') or {}
        expected_keep = sum(int(r['n_tracks_keep']) for r in tr_rows if r['site'] == site)
        assert len(tracklets_map) == expected_keep, (site, len(tracklets_map), expected_keep)

        checked_imgs = set()
        for p in pairs:
            for key in ('strip_a', 'strip_b', 'ctx_a', 'ctx_b'):
                rel = p[key]
                if rel not in checked_imgs:
                    fp = os.path.join(data_dir, rel)
                    assert os.path.isfile(fp) and os.path.getsize(fp) > 0, f'missing/empty {fp}'
                    checked_imgs.add(rel)
        for tm in tracklets_map.values():
            for key in ('seq_img', 'ctx_img'):
                rel = tm[key]
                if rel not in checked_imgs:
                    fp = os.path.join(data_dir, rel)
                    assert os.path.isfile(fp) and os.path.getsize(fp) > 0, f'missing/empty {fp}'
                    checked_imgs.add(rel)

        site_stats[site] = {
            'html_path': hp,
            'n_pairs': len(pairs),
            'n_camera_pairs': len({tuple(sorted((p['cam_a'], p['cam_b']))) for p in pairs}),
            'n_tracklets': len(tracklets_map),
            'n_impure_suspect': sum(1 for tm in tracklets_map.values() if tm.get('impure')),
            'n_unique_imgs': len(checked_imgs),
            'strata': {st: sum(1 for p in pairs if p['stratum'] == st) for st in sorted({p['stratum'] for p in pairs})},
        }

    free_gb = shutil.disk_usage(data_dir).free / (1024 ** 3)
    assert free_gb >= 100.0, f'free space < 100 GB: {free_gb:.1f}'

    if check_git:
        r_diff = subprocess.run(['git', '-C', REPO_ROOT, 'diff', '--quiet', '4a3f458', '--', 'src', 'scripts', 'configs'])
        assert r_diff.returncode == 0, 'tracked src/scripts/configs modified relative to 4a3f458'
        for p in (os.path.join(REPO_ROOT, 'data', 'site_dataset_v1'), os.path.join(REPO_ROOT, 'data', 'features', 'site_dataset_v1')):
            r_ign = subprocess.run(['git', '-C', REPO_ROOT, 'check-ignore', p], capture_output=True, text=True)
            assert r_ign.returncode == 0, f'{p} is not gitignored'

    return {
        'clock_rows': clock_rows,
        'tr_rows': tr_rows,
        'pur_rows': pur_rows,
        'site_stats': site_stats,
        'n_reid_total': n_reid_total,
        'n_crop_emb_total': n_crop_emb_total,
        'free_gb': round(free_gb, 2),
        'jinan_low_osd': jinan_low_osd,
    }


def write_guide(res, reports_dir=REPORTS_V1_DIR):
    tower_rows = list(csv.DictReader(open(os.path.join(reports_dir, 'suhexi_tower_audit_v1.csv'), encoding='utf-8-sig')))
    cand_sum = list(csv.DictReader(open(os.path.join(reports_dir, 'candidate_pairs_summary_v1.csv'), encoding='utf-8-sig')))
    clock_by_key = {(r['window_id'], r['camera']): r for r in res['clock_rows']}
    tr_by_key = {(r['window_id'], r['camera']): r for r in res['tr_rows']}
    pur_rows = res.get('pur_rows') or []

    lines = [
        '# 三工地工人轨迹筛选与跨镜头目测匹配指南（Stage 2 · `site_dataset_v1`）',
        '',
        f'> **生成时间**：{dt.datetime.now().strftime(FMT)} · 所有数据来自只读 NAS 解码与本机离线计算（`F:\\` 零写入，AI 未查看任何人员图像，所有 `.jpg` 与 `.npy` 严格留存本机 `.gitignore` 目录）。',
        '',
        '---',
        '',
        '## 1. 一键打开三个工地的离线目测匹配器（请用浏览器直接打开）',
        '',
        '| 工地 | 保留机位 / 窗口 | 筛出有效轨迹数 | 抽样候选对数 (覆盖相机对) | 离线网页入口（本地打开即可，零联网） |',
        '|---|---|---:|---:|---|',
    ]
    site_tr_tot = {}
    for r in res['tr_rows']:
        site_tr_tot[r['site']] = site_tr_tot.get(r['site'], 0) + int(r['n_tracks_keep'])
    site_desc = {
        'suhexi': '招商site-SH (8 路地面，已定稿入库：11 条无向边 / 16 条有向边)',
        'xian': '西安 12-18 负对照 (7 路高处作业面，已定稿入库：1 条重叠边 + 20 对零转移负对照)',
        'jinan_ch': 'site-JN (10 路工地现场，已定稿入库：7 条无向边 / 8 条有向边)',
    }
    for s in ('suhexi', 'xian', 'jinan_ch'):
        st = res['site_stats'][s]
        hp = st['html_path'].replace('\\', '/')
        lines.append(
            f"| **{site_desc[s]}** | `{s}` | **{site_tr_tot.get(s, 0)}** | **{st['n_pairs']}**（覆盖 `{st['n_camera_pairs']}` 个相机对） | "
            f"[review_{s}.html](file:///{hp}) |"
        )

    lines += [
        '',
        '### 目测匹配与序列纯度清洗操作要点',
        '1. **跨镜配对（默认标签页）快捷键**：`1` = **同一工人**、`2` = **不同工人**、`3` = **不确定**；`←/→` 翻页，`N` 跳至下一待确认相机对；默认隐藏跨镜相似度防偏差。',
        '2. **单机位同序列内剔除异人图片（配对页左右卡片 & 顶部 `🧹 同镜序列纯度清洗` 独立标签页同步支持）**：',
        '   - **自动标红预警**：基于同序列至多 `12` 张按时间均匀采样的 `OSNet-AIN` 单帧向量，算法已自动标出疑似混入异人帧（⚠ 橙红框）与疑似轨迹串号点（`疑串号`）。',
        '   - **局部删图**：直接点击某张缩略图即标记/取消 `✕ 已剔除`；点下方 `≤`（仅留前段）或 `≥`（仅留后段）一键截断前后杂质；点 **`⚡ 删标红异人`** 一键删除当前序列异常帧；勾选右上角 **`隐藏已剔除图片`** 可立即隐藏脏帧对齐视图。',
        '   - **串号切分 / 整条作废**：若一条轨迹前半与后半分别属于两名工人，点击某图下方的 **`✂`** 在该帧前切分为两段独立轨迹；若整条混杂严重或为非工人误检，点 **`🚫 整条作废`**。',
        '   - **独立清洗页快捷键**：`1..9/0/-/=` 删/恢复第 `1–12` 帧，`A` 一键删标红，`X` 整条作废，`Space`/`Enter` 确认干净并跳下一条。',
        '3. **异常机位/跨日核查**：site-SH可勾选“标记该机位异常”；西安 `AD3361863` 顶部有跨日视角核查单选框。',
        '4. **导出标注 JSON 并落盘回写清洗数据 + 诱导邻接图**：点击右上角 **`导出标注 JSON`** 保存为 `verified_transitions_<site>.json`（建议至 `D:\\cnt-exp\\data\\site_dataset_v1\\`），然后运行：',
        '   ```powershell',
        '   $env:PYTHONPATH="src;scripts"',
        '   python -P scripts/site_dataset/apply_tracklet_edits.py D:\\cnt-exp\\data\\site_dataset_v1\\verified_transitions_suhexi.json --rebuild-matcher',
        '   python -P scripts/site_dataset/ingest_verified_pairs.py D:\\cnt-exp\\data\\site_dataset_v1\\verified_transitions_suhexi.json',
        '   ```',
        '',
        '### 各工地同序列纯度预检统计（`seq_purity_summary_v1.csv`）',
        '',
        '| 工地 | 保留有效序列数 | 采样单帧图总量 | 疑似混入异人序列 (`impure_suspect`) | 疑似串号切分点 (`id_switch`) | 异常单帧总数 |',
        '|---|---:|---:|---:|---:|---:|',
    ]
    for s in ('suhexi', 'xian', 'jinan_ch'):
        sub_p = [r for r in pur_rows if r['site'] == s]
        n_tk = sum(int(r['n_keep_tracks']) for r in sub_p)
        n_cr = sum(int(r['n_crops_total']) for r in sub_p)
        n_imp = sum(int(r['n_impure_suspect']) for r in sub_p)
        n_sw = sum(int(r['n_id_switch_suspect']) for r in sub_p)
        n_out = sum(int(r['n_outlier_crops_total']) for r in sub_p)
        lines.append(f"| `{s}` | **{n_tk}** | {n_cr} | **{n_imp}** | {n_sw} | {n_out} |")

    lines += [
        '',
        '---',
        '',
        '## 2. site-SH 7 路塔吊全时段扫描与剔除依据（`suhexi_tower_audit_v1.csv`）',
        '',
        '7 路完整塔吊/吊钩视频（含 `12-16` 7 个 + `12-19` 3 个共 10 文件，每文件 30 帧 `YOLO11l imgsz=1280` 扫描）中 **5 路全程 0 人**，仅 `K61674150`（均值 0.10）和 `L28997179`（均值 0.03）偶现单人，且球机转动/吊钩晃动，故全部剔除（塔吊总览图已盲生成至 [`v1_suhexi_tower7_2023-12-16.jpg`](file:///D:/cnt-exp/reports/construction_videos/contact_sheets/v1_suhexi_tower7_2023-12-16.jpg) 留备核验）。',
        '',
        '| 序列号 | 名称 | 日期 | `conf≥0.3` 均值 (峰值 / 有人的分钟) | 帧差 L1 中位 | 处置 |',
        '|---|---|---|---:|---:|---|',
    ]
    for r in tower_rows:
        lines.append(
            f"| `{r['camera']}` | {r['cam_name']} | {r['date']} | {r['mean_p03']} (max {r['max_p03']} / {r['nz_p03']}/{r['n_samples']}) | "
            f"{r['med_diff_l1']} | `{r['disposition']}` |"
        )

    lines += [
        '',
        '---',
        '',
        '## 3. 各窗口阴性对照阈值与抽样统计（`candidate_pairs_summary_v1.csv`）',
        '',
        '| 窗口 ID | 保留有效轨迹 (`keep`) | 同镜重叠负对照对数 | 同镜 `P98` (`~2% FPR`) | 同镜 `P99` | 同镜最大值 | 候选抽样池大小 |',
        '|---|---:|---:|---:|---:|---:|---:|',
    ]
    for r in cand_sum:
        lines.append(
            f"| `{r['window_id']}` | {r['n_keep_tracks']} | {r['n_neg_pairs']} | {r['neg_p98']} | {r['neg_p99']} | {r['neg_max']} | {r['n_candidates']} |"
        )

    lines += [
        '',
        '---',
        '',
        '## 4. 逐路 5.0 FPS 对时网格与工人轨迹提取明细（25 路）',
        '',
        '| 窗口 ID | 机位 | 中文点位 | 5 FPS 覆盖率 (实抽/网格) | OSD 校验比例 | 重播去重 | 有效轨迹 (`keep` / `ge5` / 总) | 特征向量数 |',
        '|---|---|---|---:|---:|---:|---|---:|',
    ]
    for wid, cam in sorted(clock_by_key.keys()):
        cr = clock_by_key[(wid, cam)]
        tr = tr_by_key[(wid, cam)]
        lines.append(
            f"| `{wid}` | `{cam}` | {cr['cam_label_cn']} | {cr['grid_coverage_pct']}% (`{cr['n_grid_ok']}/{cr['n_grid_slots']}`) | "
            f"{cr['grid_osd_pct']}% | {cr['n_replay_slots_dedup']} | "
            f"**{tr['n_tracks_keep']}** / {tr['n_tracks_ge5']} / {tr['n_tracks_total']} | {tr['n_reid_finite']} |"
        )

    lines += [
        '',
        '---',
        '',
        f'*核验摘要*：全量 25 路流完整；轨迹 ReID 特征矩阵共 `{res["n_reid_total"]}` 个、单帧采样 `OSNet-AIN` 向量共 `{res.get("n_crop_emb_total", 0)}` 个（均满足有限值与单位模长校验）；D 盘当前剩余空间 `{res["free_gb"]} GB`。',
    ]
    out_md = os.path.join(reports_dir, 'stage2_worker_matching_guide.md')
    with open(out_md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'wrote {out_md}')
    return out_md


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, 't.html')
        open(p, 'w', encoding='utf-8').write(
            '<html><script id="site-data" type="application/json">{"pairs":[{"strip_a":"a.jpg","strip_b":"b.jpg","ctx_a":"c.jpg","ctx_b":"d.jpg"}]}</script></html>'
        )
        d = parse_html_data(p)
        assert len(d['pairs']) == 1
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
    else:
        res = verify_all()
        md = write_guide(res)
        print('ALL STAGE-2 VERIFICATION CHECKS PASSED |', {k: v['n_pairs'] for k, v in res['site_stats'].items()}, 'reid=', res['n_reid_total'])
