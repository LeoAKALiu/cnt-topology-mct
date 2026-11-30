r"""Step 4: Build stratified cross-camera candidate worker pairs and 100% offline visual matching HTML tools.

Usage:
  PYTHONPATH=src python -P scripts/site_dataset/build_visual_matcher.py --selftest
  PYTHONPATH=src python -P scripts/site_dataset/build_visual_matcher.py

Privacy & Safety:
  - Zero external HTTP/HTTPS requests in generated HTML (strictly offline self-contained JS/CSS).
  - Never opens, views, or sends worker crop images to external services or agent turns.
"""
import csv
import datetime as dt
import hashlib
import json
import os
import sys
import tempfile

import numpy as np
import pandas as pd

from site_dataset import (
    DATASET_V1_DIR,
    FEATURES_V1_DIR,
    FMT,
    REPORTS_V1_DIR,
    WINDOWS,
)

SITE_CAP = {'suhexi': 150, 'xian': 48, 'jinan_ch': 240}
SITE_TITLES = {
    'suhexi': '招商site-SH项目 (suhexi · 8路地面网 · 已定稿入库)',
    'xian': '西安项目 (xian_20231218 · 7路高处作业面 · 方案B负对照 · 已定稿入库)',
    'jinan_ch': 'site-JN项目 (jinan_ch · 10路工地现场 · 已定稿入库)',
}


def same_cam_negatives(tr, F, overlap_s=2.0):
    """Compute same-camera temporally overlapping pair cosines (>= overlap_s) as negative-control reference."""
    sims = []
    t0 = tr['t0'].to_numpy(dtype=float)
    t1 = tr['t1'].to_numpy(dtype=float)
    for cam, grp in tr.groupby('cam', sort=False):
        ix = grp.index.to_numpy()
        if len(ix) < 2:
            continue
        ov = np.minimum.outer(t1[ix], t1[ix]) - np.maximum.outer(t0[ix], t0[ix])
        a, b = np.nonzero(np.triu(ov >= overlap_s, 1))
        if len(a):
            s = np.einsum('ij,ij->i', F[ix[a]], F[ix[b]])
            sims.append(s)
    if not sims:
        return {'n_neg_pairs': 0, 'neg_p98': '', 'neg_p99': '', 'neg_max': ''}
    all_s = np.concatenate(sims)
    return {
        'n_neg_pairs': int(len(all_s)),
        'neg_p98': round(float(np.quantile(all_s, 0.98)), 4),
        'neg_p99': round(float(np.quantile(all_s, 0.99)), 4),
        'neg_max': round(float(np.max(all_s)), 4),
    }


def _mnn_indices(S_mat):
    """Mutual argmax pairs (i, j) where S_mat[i, j] is finite."""
    if not np.isfinite(S_mat).any():
        return set()
    ab = S_mat.argmax(axis=1)
    ba = S_mat.argmax(axis=0)
    out = set()
    for ia, jb in enumerate(ab):
        if np.isfinite(S_mat[ia, jb]) and ba[jb] == ia:
            out.add((int(ia), int(jb)))
    return out


def select_candidates_for_window(wid, tr, F, max_s1=6):
    """Stratified candidate selection across EVERY unordered camera pair (ca < cb) in one window."""
    cams = sorted(tr['cam'].unique())
    idx_by_cam = {c: np.flatnonzero(tr['cam'].to_numpy() == c) for c in cams}
    t0 = tr['t0'].to_numpy(dtype=float)
    t1 = tr['t1'].to_numpy(dtype=float)
    tb_s = tr['touch_border_start'].to_numpy(dtype=bool)
    tb_e = tr['touch_border_end'].to_numpy(dtype=bool)

    chosen_all = []
    for ci, ca in enumerate(cams):
        for cb in cams[ci + 1:]:
            A, B = idx_by_cam[ca], idx_by_cam[cb]
            if len(A) == 0 or len(B) == 0:
                continue
            S = F[A] @ F[B].T
            gap = np.maximum.outer(t0[A], t0[B]) - np.minimum.outer(t1[A], t1[B])

            mnn_60 = _mnn_indices(np.where(gap <= 60.0, S, -np.inf))
            mnn_180 = _mnn_indices(np.where(gap <= 180.0, S, -np.inf))
            mnn_tight = _mnn_indices(np.where((gap >= -15.0) & (gap <= 15.0), S, -np.inf))

            pair_picked = {}  # (ia, jb) -> stratum_rank, priority, stratum_name
            bin_counts = {}

            # Stratum 1: Mutual nearest neighbors within 60s / 180s (cos >= 0.52), bin-deduped <=2/60s-bin
            s1_cands = []
            for (ia, jb) in (mnn_60 | mnn_180):
                sim = float(S[ia, jb])
                g = float(gap[ia, jb])
                if sim >= 0.52 and g <= 180.0:
                    bonus = 0.05 if (ia, jb) in mnn_60 else 0.0
                    s1_cands.append((sim + bonus, ia, jb))
            s1_cands.sort(key=lambda x: -x[0])
            for prio, ia, jb in s1_cands:
                gi, gj = int(A[ia]), int(B[jb])
                bkey = int(max(t0[gi], t0[gj]) // 60)
                if bin_counts.get(bkey, 0) >= 2:
                    continue
                bin_counts[bkey] = bin_counts.get(bkey, 0) + 1
                pair_picked[(ia, jb)] = (1, float(S[ia, jb]), 'mnn_top')
                if sum(1 for v in pair_picked.values() if v[2] == 'mnn_top') >= max_s1:
                    break

            # Stratum 2: Tight overlap / near-simultaneous pairs (-15s <= gap <= +15s) for clock offset & overlap checks
            s2_cands = []
            ii, jj = np.nonzero((gap >= -15.0) & (gap <= 15.0) & (S >= 0.50))
            for ia, jb in zip(ii.tolist(), jj.tolist()):
                if (ia, jb) in pair_picked:
                    continue
                is_m = 1.0 if (ia, jb) in mnn_tight else 0.0
                s2_cands.append((is_m + float(S[ia, jb]), ia, jb))
            s2_cands.sort(key=lambda x: -x[0])
            s2_added = 0
            for prio, ia, jb in s2_cands:
                pair_picked[(ia, jb)] = (2, prio, 'sync_overlap_or_tight')
                s2_added += 1
                if s2_added >= 2:
                    break

            # Stratum 3: Border exit/entry exploration when < 3 candidates exist so moderate similarities are still probed
            if len(pair_picked) < 3:
                s3_cands = []
                ii, jj = np.nonzero((gap >= 2.0) & (gap <= 120.0) & (S >= 0.46) & (S < 0.68))
                for ia, jb in zip(ii.tolist(), jj.tolist()):
                    if (ia, jb) in pair_picked:
                        continue
                    gi, gj = int(A[ia]), int(B[jb])
                    ab_border = (t0[gi] <= t0[gj] and tb_e[gi] and tb_s[gj]) or (t0[gj] < t0[gi] and tb_e[gj] and tb_s[gi])
                    if ab_border:
                        s3_cands.append((float(S[ia, jb]), ia, jb))
                s3_cands.sort(key=lambda x: -x[0])
                for prio, ia, jb in s3_cands[:2]:
                    pair_picked[(ia, jb)] = (3, prio, 'border_explore')

            # Assign per-camera-pair rank (0, 1, 2...) for balanced round-robin site budgeting
            ordered = sorted(pair_picked.items(), key=lambda kv: (kv[1][0], -kv[1][1]))
            for rr_rank, ((ia, jb), (s_rank, prio, s_name)) in enumerate(ordered):
                gi, gj = int(A[ia]), int(B[jb])
                chosen_all.append({
                    'window_id': wid,
                    'cam_a': ca,
                    'cam_b': cb,
                    'idx_a': gi,
                    'idx_b': gj,
                    'tracklet_a': tr.iloc[gi]['tracklet_id'],
                    'tracklet_b': tr.iloc[gj]['tracklet_id'],
                    't0_a': round(float(t0[gi]), 2),
                    't1_a': round(float(t1[gi]), 2),
                    't0_b': round(float(t0[gj]), 2),
                    't1_b': round(float(t1[gj]), 2),
                    'screen_start_a': str(tr.iloc[gi]['screen_start']),
                    'screen_end_a': str(tr.iloc[gi]['screen_end']),
                    'screen_start_b': str(tr.iloc[gj]['screen_start']),
                    'screen_end_b': str(tr.iloc[gj]['screen_end']),
                    'gap_s': round(float(gap[ia, jb]), 2),
                    'cos_sim': round(float(S[ia, jb]), 4),
                    'stratum': s_name,
                    'stratum_rank': s_rank,
                    'rr_rank': rr_rank,
                    'is_mnn_60': (ia, jb) in mnn_60,
                    'is_mnn_180': (ia, jb) in mnn_180,
                })
    return chosen_all


def balance_site_budget(cands, cap):
    """Cap candidates per site while guaranteeing rr_rank==0 coverage AND all cos_sim >= 0.85 pairs."""
    if len(cands) <= cap:
        # Order by rr_rank then highest cosine across pairs so high-yield pairs surface early
        return sorted(cands, key=lambda c: (c['rr_rank'], c['stratum_rank'], -c['cos_sim'], c.get('window_id', ''), c['cam_a'], c['cam_b']))

    def tier(c):
        if c['rr_rank'] == 0:
            return 0
        if c['cos_sim'] >= 0.85:
            return 1
        if c['rr_rank'] == 1:
            return 2
        return 3

    picked = sorted(
        cands,
        key=lambda c: (tier(c), c['rr_rank'], c['stratum_rank'], -c['cos_sim'], c.get('window_id', ''), c['cam_a'], c['cam_b']),
    )[:cap]
    return sorted(picked, key=lambda c: (c['rr_rank'], c['stratum_rank'], -c['cos_sim'], c.get('window_id', ''), c['cam_a'], c['cam_b']))


HTML_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>工地跨镜头工人目测匹配与序列清洗器 — __SITE_TITLE__</title>
<style>
  :root { --bg:#0f141b; --card:#171e29; --line:#293548; --text:#e6edf5; --muted:#93a4b8;
           --green:#2ea043; --red:#da3633; --amber:#d29922; --blue:#388bfd; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif;
         background:var(--bg); color:var(--text); font-size:13px; }
  header { display:flex; align-items:center; justify-content:space-between; gap:12px; padding:10px 16px;
           background:#111722; border-bottom:1px solid var(--line); position:sticky; top:0; z-index:20; flex-wrap:wrap; }
  .title { font-size:15px; font-weight:700; }
  .stats { color:var(--muted); display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
  .badge { padding:2px 8px; border-radius:10px; background:#212b3a; color:var(--text); font-weight:600; font-size:12px; }
  .b-same { background:rgba(46,160,67,0.25); color:#7ee787; }
  .b-diff { background:rgba(218,54,51,0.22); color:#ffa198; }
  .b-unsure { background:rgba(210,153,34,0.22); color:#f2cc60; }
  .b-clean { background:rgba(56,139,253,0.22); color:#a5d6ff; }
  button, select, input { background:#212b3a; color:var(--text); border:1px solid #35455c; border-radius:6px;
                           padding:5px 10px; font-size:12px; cursor:pointer; }
  button:hover { border-color:var(--blue); }
  button.primary { background:#1f6feb; border-color:#388bfd; color:#fff; font-weight:600; }
  button.tab-btn { padding:6px 12px; font-weight:600; }
  button.tab-btn.active { background:#1f6feb; border-color:#58a6ff; color:#fff; }
  button.btn-same { background:#194b28; border-color:#2ea043; }
  button.btn-diff { background:#4b1b1d; border-color:#da3633; }
  button.btn-unsure { background:#4a3512; border-color:#d29922; }
  button.active-v { outline:2px solid #fff; font-weight:700; }
  .toolbar { display:flex; gap:8px; align-items:center; padding:8px 16px; background:var(--card);
              border-bottom:1px solid var(--line); flex-wrap:wrap; }
  .special-check { padding:6px 16px; background:#1c2536; border-bottom:1px solid var(--line); display:flex; gap:14px; align-items:center; flex-wrap:wrap; }
  .main { display:grid; grid-template-columns:1fr 380px; gap:14px; padding:14px 16px; align-items:start; }
  .main-seq { padding:14px 16px; max-width:1380px; margin:0 auto; }
  @media (max-width: 1200px) { .main { grid-template-columns:1fr; } }
  .panel { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px; }
  .pair-head { display:flex; justify-content:space-between; align-items:center; gap:10px; margin-bottom:10px; flex-wrap:wrap; }
  .gap-pill { font-size:14px; font-weight:700; padding:4px 12px; border-radius:14px; background:#1f2c3f; border:1px solid #3c5475; }
  .cards { display:grid; grid-template-columns:1fr 1fr; gap:12px; }
  @media (max-width: 900px) { .cards { grid-template-columns:1fr; } }
  .cam-card { background:#111722; border:1px solid var(--line); border-radius:8px; padding:10px; }
  .cam-card.card-dropped { border-color:var(--red); opacity:0.86; }
  .cam-title { font-size:14px; font-weight:700; display:flex; justify-content:space-between; align-items:center; margin-bottom:4px; gap:6px; flex-wrap:wrap; }
  .cam-meta { color:var(--muted); margin-bottom:8px; font-size:12px; }
  .ctx-img { width:100%; height:auto; border-radius:6px; border:1px solid #303e52; cursor:zoom-in; display:block; background:#0b0e14; margin-top:8px; }
  .seq-box { border:1px solid #283447; background:#0d121a; border-radius:8px; padding:8px; }
  .seq-bar { display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:wrap; margin-bottom:6px; font-size:11px; }
  .seq-bar button { padding:2px 7px; font-size:11px; }
  .pill-warn { background:rgba(218,54,51,0.22); color:#ffa198; border:1px solid rgba(218,54,51,0.5); border-radius:6px; padding:2px 6px; font-weight:600; }
  .pill-ok { background:rgba(46,160,67,0.18); color:#7ee787; border:1px solid rgba(46,160,67,0.4); border-radius:6px; padding:2px 6px; }
  .pill-edit { background:rgba(56,139,253,0.22); color:#a5d6ff; border:1px solid rgba(56,139,253,0.45); border-radius:6px; padding:2px 6px; font-weight:600; }
  .seq-grid { display:grid; grid-template-columns:repeat(6, minmax(0, 1fr)); gap:6px; }
  .seq-grid.wide { grid-template-columns:repeat(auto-fill, minmax(100px, 1fr)); gap:8px; }
  .crop-card { background:#141b25; border:1px solid #2b394e; border-radius:6px; padding:3px; display:flex; flex-direction:column; gap:3px; position:relative; }
  .crop-card.is-outlier { border-color:#d29922; box-shadow:inset 0 0 0 1px rgba(210,153,34,0.4); }
  .crop-card.is-deleted { border-color:#da3633; opacity:0.42; }
  .crop-card.is-split { border-left:3px solid #58a6ff; }
  .crop-card.is-split-hint { border-left:2px dashed #d29922; }
  .crop-top { display:flex; justify-content:space-between; font-size:10px; color:var(--muted); padding:0 2px; }
  .crop-top .out-tag { color:#f2cc60; font-weight:700; }
  .seq-sprite { width:100%; aspect-ratio:1/2; background-repeat:no-repeat; border-radius:4px; position:relative; cursor:pointer; background-color:#22262e; }
  .del-badge { position:absolute; inset:0; background:rgba(160,24,24,0.55); display:flex; align-items:center; justify-content:center;
               color:#fff; font-weight:700; font-size:11px; border-radius:4px; text-shadow:0 1px 2px #000; }
  .split-tag { position:absolute; top:2px; left:2px; background:#1f6feb; color:#fff; font-size:9px; padding:1px 4px; border-radius:4px; font-weight:700; }
  .split-hint-tag { position:absolute; top:2px; left:2px; background:rgba(210,153,34,0.85); color:#111; font-size:9px; padding:1px 4px; border-radius:4px; font-weight:700; }
  .crop-acts { display:flex; gap:2px; justify-content:space-between; }
  .crop-acts button { flex:1; padding:1px 2px; font-size:10px; border-radius:4px; text-align:center; }
  .crop-acts button.act-on { background:#1f6feb; border-color:#58a6ff; color:#fff; font-weight:700; }
  .verdict-bar { display:flex; gap:10px; align-items:center; justify-content:center; margin-top:14px; flex-wrap:wrap; }
  .verdict-bar button { padding:9px 18px; font-size:14px; font-weight:700; }
  .aux-row { margin-top:10px; display:flex; gap:12px; align-items:center; justify-content:space-between; flex-wrap:wrap; color:var(--muted); }
  table.adj { border-collapse:collapse; width:100%; font-size:11px; margin-top:8px; }
  table.adj th, table.adj td { border:1px solid var(--line); padding:3px 4px; text-align:center; min-width:26px; }
  table.adj th { background:#111722; font-weight:600; white-space:nowrap; }
  table.adj td.cell-btn { cursor:pointer; }
  table.adj td.c-same { background:rgba(46,160,67,0.35); color:#aff5b4; font-weight:700; }
  table.adj td.c-unsure { background:rgba(210,153,34,0.28); color:#f8e3a1; }
  table.adj td.c-pend { background:rgba(56,139,253,0.16); color:#a5d6ff; }
  table.adj td.c-diff { background:#141a22; color:#697689; }
  table.adj td.diag { background:#0d1117; color:#424c5c; }
  .cam-list { margin-top:10px; max-height:240px; overflow:auto; font-size:11px; color:var(--muted); border-top:1px solid var(--line); padding-top:8px; }
  .lightbox { position:fixed; inset:0; background:rgba(0,0,0,0.88); display:none; align-items:center; justify-content:center; z-index:99; padding:20px; }
  .lightbox img, .lightbox canvas { max-width:95vw; max-height:92vh; border:2px solid #445; border-radius:8px; }
  .hidden { display:none !important; }
  .kbd { padding:1px 5px; border:1px solid #4a5a70; border-radius:4px; background:#0d1117; font-size:11px; color:#c9d6e4; }
</style>
</head>
<body>
<header>
  <div>
    <div class="title">__SITE_TITLE__</div>
    <div style="font-size:11px;color:var(--muted);">
      配对页: <span class="kbd">1</span> 同人 <span class="kbd">2</span> 不同 <span class="kbd">3</span> 不确定 <span class="kbd">N</span> 下一对相机 |
      清洗页: <span class="kbd">1..9/0/-/=</span> 删/恢复第1-12帧 <span class="kbd">A</span> 一键删标红 <span class="kbd">X</span> 整条作废 <span class="kbd">Space</span> 确认下一条 |
      点击序列单帧图可直接标记“不属于同一工人”剔除
    </div>
  </div>
  <div class="stats" id="top-stats"></div>
  <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
    <button class="primary" id="btn-export">导出标注 JSON</button>
    <button id="btn-import">导入 JSON</button>
    <input type="file" id="file-import" accept=".json" class="hidden">
    <button id="btn-reset" title="清空当前浏览器缓存">重置</button>
  </div>
</header>
__XIAN_BANNER__
<div class="toolbar">
  <button class="tab-btn active" id="tab-pairs"></button>
  <button class="tab-btn" id="tab-seq"></button>
  <span style="border-left:1px solid var(--line);height:20px;margin:0 4px;"></span>
  <div id="bar-pairs" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
    <label>状态:
      <select id="flt-status">
        <option value="all">全部候选对</option>
        <option value="unreviewed" selected>仅待判 (Unreviewed)</option>
        <option value="same">已判同一工人 (Same)</option>
        <option value="diff">已判不同工人 (Diff)</option>
        <option value="unsure">不确定 (Unsure)</option>
      </select>
    </label>
    <label>窗口: <select id="flt-win"><option value="all">全部窗口</option></select></label>
    <label>相机对: <select id="flt-cp"><option value="all">全部相机对</option></select></label>
    <button id="btn-next-cp" title="跳到尚未产生同一工人确认的下一组相机对">下一待确认相机对 [N]</button>
    <label><input type="checkbox" id="chk-aux"> 显示辅助分数</label>
  </div>
  <div id="bar-seq" class="hidden" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
    <label>清洗范围:
      <select id="seq-flt-scope"></select>
    </label>
    <label>机位:
      <select id="seq-flt-cam"><option value="all">全部机位</option></select>
    </label>
  </div>
  <label style="margin-left:auto;"><input type="checkbox" id="chk-hide-del"> 隐藏已剔除图片</label>
</div>

<div class="main" id="pane-pairs">
  <div class="panel" id="viewer-panel">
    <div id="empty-state" class="hidden" style="text-align:center;padding:40px;color:var(--muted);">
      当前筛选条件下无更多候选对。可切换上方“全部候选对”，或点击右上角“导出标注 JSON”。
    </div>
    <div id="pair-view">
      <div class="pair-head">
        <div id="pair-idx-info" style="font-weight:700;"></div>
        <div class="gap-pill" id="pair-gap-pill"></div>
        <div id="pair-aux-pill" class="badge hidden"></div>
      </div>
      <div class="cards">
        <div class="cam-card" id="card-a">
          <div class="cam-title"><span id="ca-title"></span><label style="font-size:11px;font-weight:400;"><input type="checkbox" id="ex-a"> 标记该机位异常</label></div>
          <div class="cam-meta" id="ca-meta"></div>
          <div id="ca-seq-widget"></div>
          <img id="ca-ctx" class="ctx-img" alt="context A">
        </div>
        <div class="cam-card" id="card-b">
          <div class="cam-title"><span id="cb-title"></span><label style="font-size:11px;font-weight:400;"><input type="checkbox" id="ex-b"> 标记该机位异常</label></div>
          <div class="cam-meta" id="cb-meta"></div>
          <div id="cb-seq-widget"></div>
          <img id="cb-ctx" class="ctx-img" alt="context B">
        </div>
      </div>
      <div class="verdict-bar">
        <button id="btn-prev">← 上一对</button>
        <button id="v-same" class="btn-same">1 · 同一工人 (Same)</button>
        <button id="v-diff" class="btn-diff">2 · 不同工人 (Diff)</button>
        <button id="v-unsure" class="btn-unsure">3 · 看不清/不确定</button>
        <button id="btn-next">下一对 →</button>
      </div>
      <div class="aux-row">
        <label>同视野重叠时的实测时钟差 δ (s, 选填): <input type="number" step="0.1" id="inp-clk" style="width:90px;"></label>
        <label style="flex:1;">备注 (例如工装特征/通行方向): <input type="text" id="inp-note" style="width:72%;"></label>
      </div>
    </div>
  </div>

  <div class="panel">
    <div style="font-weight:700;margin-bottom:4px;">实时反推：经验相机转移邻接矩阵</div>
    <div style="font-size:11px;color:var(--muted);">绿格 = 已目测确认 ≥1 名跨镜工人（数字为人数 / 中位转移耗时）；点击任意单元格可直达该相机对样本。</div>
    <div style="overflow:auto;max-width:100%;">
      <table class="adj" id="adj-table"></table>
    </div>
    <div class="cam-list" id="cam-legend"></div>
  </div>
</div>

<div class="main-seq hidden" id="pane-seq">
  <div class="panel">
    <div id="seq-empty" class="hidden" style="text-align:center;padding:40px;color:var(--muted);">
      当前筛选条件下无待清洗序列。可切换“清洗范围”查看全部序列或已清洗结果。
    </div>
    <div id="seq-view">
      <div class="pair-head">
        <div id="seq-idx-info" style="font-weight:700;"></div>
        <div id="seq-time-pill" class="gap-pill"></div>
      </div>
      <div id="seq-main-widget"></div>
      <div style="display:grid;grid-template-columns:1fr 360px;gap:14px;align-items:start;margin-top:12px;">
        <img id="seq-ctx-img" class="ctx-img" alt="sequence context" style="margin-top:0;">
        <div class="panel" style="background:#111722;padding:12px;">
          <div style="font-weight:700;margin-bottom:8px;">当前序列操作与备注</div>
          <div style="font-size:12px;color:var(--muted);margin-bottom:8px;" id="seq-detail-info"></div>
          <label style="display:block;margin-bottom:10px;color:var(--muted);">序列备注:
            <input type="text" id="seq-note" style="width:100%;margin-top:4px;" placeholder="例：第6张混入旁人已删 / 在第5张处切分串号">
          </label>
          <div style="display:flex;flex-direction:column;gap:8px;">
            <button id="seq-confirm-next" class="primary" style="padding:8px;">✓ 确认已干净 / 完成并下一条 [Space]</button>
            <div style="display:flex;gap:8px;">
              <button id="seq-prev" style="flex:1;">← 上一条</button>
              <button id="seq-next" style="flex:1;">下一条 →</button>
            </div>
            <button id="seq-drop-next" class="btn-diff" style="padding:7px;">🚫 整条非同一人/作废并下一条 [X]</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<div class="lightbox" id="lightbox">
  <img id="lb-img" alt="zoom" class="hidden">
  <canvas id="lb-cvs" class="hidden"></canvas>
</div>

<script id="site-data" type="application/json">__DATA_JSON__</script>
<script>
(() => {
  const RAW = JSON.parse(document.getElementById('site-data').textContent);
  const KEY = 'site_dataset_v2_' + RAW.site + '_' + (RAW.deck_hash || 'v2');
  let state = { verdicts: {}, notes: {}, clockNotes: {}, excludedCams: [], special: {}, trackletEdits: {} };
  try {
    const saved = localStorage.getItem(KEY);
    if (saved) {
      const parsed = JSON.parse(saved);
      state = Object.assign(state, parsed);
      if (!state.trackletEdits || typeof state.trackletEdits !== 'object') state.trackletEdits = {};
    } else if (RAW.preload) {
      state = Object.assign(state, RAW.preload);
      if (!state.trackletEdits || typeof state.trackletEdits !== 'object') state.trackletEdits = {};
    }
  } catch (e) {}

  const saveState = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} };
  const camInfo = Object.fromEntries(RAW.cameras.map(c => [c.camera, c]));
  const camIds = RAW.cameras.map(c => c.camera);
  const tracklets = RAW.tracklets || {};
  Object.entries(tracklets).forEach(([tid, obj]) => { obj._tid = tid; });
  const trackletList = Object.values(tracklets).sort((a, b) => (a.in_deck === b.in_deck ? (a.impure === b.impure ? a.t0 - b.t0 : (a.impure ? -1 : 1)) : (a.in_deck ? -1 : 1)));

  let activeTab = 'pairs';
  let curPairId = null;
  let curSeqTid = null;

  function normArr(arr, maxN) {
    return [...new Set((arr || []).map(Number).filter(i => Number.isInteger(i) && i >= 0 && i < maxN))].sort((a, b) => a - b);
  }
  function getEdit(tid) {
    const tr = tracklets[tid];
    const k = tr ? tr.k : 99;
    const raw = state.trackletEdits[tid] || {};
    return {
      deleted_crops: normArr(raw.deleted_crops, k),
      split_before: normArr(raw.split_before, k).filter(i => i >= 1),
      dropped: !!raw.dropped,
      reviewed_clean: !!raw.reviewed_clean,
      note: raw.note || '',
    };
  }
  function hasMeaningfulEdit(ed) {
    return ed.deleted_crops.length > 0 || ed.split_before.length > 0 || ed.dropped || ed.reviewed_clean || !!ed.note;
  }
  function updateEdit(tid, mutator) {
    const ed = getEdit(tid);
    mutator(ed);
    const tr = tracklets[tid];
    const k = tr ? tr.k : 99;
    ed.deleted_crops = normArr(ed.deleted_crops, k);
    ed.split_before = normArr(ed.split_before, k).filter(i => i >= 1);
    if (!hasMeaningfulEdit(ed)) {
      delete state.trackletEdits[tid];
    } else {
      state.trackletEdits[tid] = ed;
    }
    saveState();
    renderAll();
  }
  function effectiveSpan(tid, rawT0, rawT1) {
    const tr = tracklets[tid];
    const ed = getEdit(tid);
    if (!tr || ed.dropped) return { dropped: ed.dropped, t0: null, t1: null, edited: hasMeaningfulEdit(ed) };
    const delSet = new Set(ed.deleted_crops);
    const kept = [];
    for (let i = 0; i < tr.k; i++) if (!delSet.has(i)) kept.push(i);
    if (!kept.length) return { dropped: true, t0: null, t1: null, edited: true };
    if (!ed.deleted_crops.length && !ed.split_before.length) {
      return { dropped: false, t0: Number(rawT0), t1: Number(rawT1), edited: hasMeaningfulEdit(ed), kept };
    }
    // Primary retained group (up to first split_before boundary containing kept frames)
    let grp = kept;
    if (ed.split_before.length) {
      const cuts = [0, ...ed.split_before, tr.k];
      for (let m = 0; m < cuts.length - 1; m++) {
        const sub = kept.filter(i => i >= cuts[m] && i < cuts[m + 1]);
        if (sub.length) { grp = sub; break; }
      }
    }
    const g0 = tr.glo[grp[0]];
    const g1 = tr.ghi[grp[grp.length - 1]];
    return {
      dropped: false,
      t0: Number((g0 * 0.2).toFixed(2)),
      t1: Number((g1 * 0.2).toFixed(2)),
      edited: true,
      kept,
    };
  }
  function serializeTrackletEdits() {
    const out = {};
    Object.keys(state.trackletEdits).sort().forEach(tid => {
      const ed = getEdit(tid);
      if (!hasMeaningfulEdit(ed)) return;
      const tr = tracklets[tid];
      if (!tr) return;
      const delSet = new Set(ed.deleted_crops);
      const kept = [];
      for (let i = 0; i < tr.k; i++) if (!delSet.has(i)) kept.push(i);
      const sp = effectiveSpan(tid, tr.t0, tr.t1);
      const delRanges = [];
      ed.deleted_crops.forEach(i => {
        const lo = tr.glo[i], hi = tr.ghi[i];
        if (delRanges.length && delRanges[delRanges.length - 1][1] + 1 >= lo) {
          delRanges[delRanges.length - 1][1] = Math.max(delRanges[delRanges.length - 1][1], hi);
        } else {
          delRanges.push([lo, hi]);
        }
      });
      out[tid] = {
        window_id: tr.wid,
        cam: tr.cam,
        k: tr.k,
        deleted_crops: ed.deleted_crops,
        kept_crops: kept,
        kept_count: ed.dropped ? 0 : kept.length,
        split_before: ed.split_before,
        dropped: ed.dropped,
        reviewed_clean: ed.reviewed_clean,
        note: ed.note,
        deleted_grid_ranges: delRanges,
        cleaned_t0: sp.t0,
        cleaned_t1: sp.t1,
      };
    });
    return out;
  }

  // Dropdown setup
  const fltWin = document.getElementById('flt-win');
  [...new Set(RAW.pairs.map(p => p.window_id))].forEach(w => {
    const o = document.createElement('option'); o.value = w; o.textContent = w; fltWin.appendChild(o);
  });
  const fltCp = document.getElementById('flt-cp');
  [...new Set(RAW.pairs.map(p => p.cam_a + '::' + p.cam_b))].sort().forEach(cp => {
    const [a, b] = cp.split('::');
    const o = document.createElement('option'); o.value = cp;
    o.textContent = a + ' ↔ ' + b + ' (' + RAW.pairs.filter(p => p.cam_a === a && p.cam_b === b).length + ')';
    fltCp.appendChild(o);
  });

  const seqScopeEl = document.getElementById('seq-flt-scope');
  const nSuspDeck = trackletList.filter(t => t.in_deck && t.impure).length;
  const nSuspAll = trackletList.filter(t => t.impure).length;
  const nDeckAll = trackletList.filter(t => t.in_deck).length;
  [
    ['suspected_deck', `候选对中的疑似混人序列 (${nSuspDeck})`],
    ['suspected_all', `全库疑似混入异人序列 (${nSuspAll})`],
    ['in_deck', `跨镜候选对涉及全部序列 (${nDeckAll})`],
    ['edited', '已修改/已确认清洗序列'],
    ['all', `全库全部保留序列 (${trackletList.length})`],
  ].forEach(([val, label]) => {
    const o = document.createElement('option'); o.value = val; o.textContent = label; seqScopeEl.appendChild(o);
  });
  seqScopeEl.value = nSuspDeck > 0 ? 'suspected_deck' : (nSuspAll > 0 ? 'suspected_all' : 'all');

  const seqCamEl = document.getElementById('seq-flt-cam');
  camIds.forEach(c => {
    const cnt = trackletList.filter(t => t.cam === c).length;
    const o = document.createElement('option'); o.value = c;
    o.textContent = `${c} (${cnt})`;
    seqCamEl.appendChild(o);
  });

  if (RAW.site === 'xian') {
    document.querySelectorAll('input[name="ad336_check"]').forEach(r => {
      r.checked = state.special.ad336_check === r.value;
      r.addEventListener('change', () => { state.special.ad336_check = r.value; saveState(); });
    });
  }

  function filteredPairs() {
    const st = document.getElementById('flt-status').value;
    const wn = fltWin.value;
    const cp = fltCp.value;
    return RAW.pairs.filter(p => {
      const v = state.verdicts[p.pair_id] || '';
      if (st === 'unreviewed' && v !== '') return false;
      if (st === 'same' && v !== 'same') return false;
      if (st === 'diff' && v !== 'diff') return false;
      if (st === 'unsure' && v !== 'unsure') return false;
      if (wn !== 'all' && p.window_id !== wn) return false;
      if (cp !== 'all' && (p.cam_a + '::' + p.cam_b) !== cp) return false;
      return true;
    });
  }

  function filteredSeqs() {
    const sc = seqScopeEl.value;
    const cam = seqCamEl.value;
    return trackletList.filter(t => {
      if (cam !== 'all' && t.cam !== cam) return false;
      const e = getEdit(t._tid);
      if (sc === 'suspected_deck' && !(t.in_deck && t.impure)) return false;
      if (sc === 'suspected_all' && !t.impure) return false;
      if (sc === 'in_deck' && !t.in_deck) return false;
      if (sc === 'edited' && !hasMeaningfulEdit(e)) return false;
      return true;
    });
  }

  function renderStatsAndMatrix() {
    const tot = RAW.pairs.length;
    let nS = 0, nD = 0, nU = 0;
    RAW.pairs.forEach(p => {
      const v = state.verdicts[p.pair_id];
      if (v === 'same') nS++; else if (v === 'diff') nD++; else if (v === 'unsure') nU++;
    });
    const nEdge = new Set(RAW.pairs.filter(p => state.verdicts[p.pair_id] === 'same' &&
      !state.excludedCams.includes(p.cam_a) && !state.excludedCams.includes(p.cam_b))
      .map(p => [p.cam_a, p.cam_b].sort().join('::'))).size;

    const editEntries = Object.values(state.trackletEdits).map((r, _, __) => r);
    const nEdited = Object.keys(state.trackletEdits).length;
    const nDelFrames = editEntries.reduce((s, r) => s + ((r.deleted_crops || []).length), 0);
    const nSplits = editEntries.reduce((s, r) => s + ((r.split_before || []).length), 0);
    const nDrops = editEntries.filter(r => r.dropped).length;

    document.getElementById('top-stats').innerHTML =
      `<span class="badge">总候选: ${tot}</span>` +
      `<span class="badge b-same">同一人: ${nS} (${nEdge}边)</span>` +
      `<span class="badge b-diff">不同: ${nD}</span>` +
      `<span class="badge b-unsure">待定: ${nU}</span>` +
      `<span class="badge b-clean">序列清洗: ${nEdited}条 (删${nDelFrames}帧 · 切${nSplits}处 · 废${nDrops}条)</span>`;

    document.getElementById('tab-pairs').textContent = `🔗 跨镜头工人配对 (${tot} 对)`;
    document.getElementById('tab-seq').textContent = `🧹 同镜序列纯度清洗 (疑似异人 ${nSuspAll} / 共 ${trackletList.length} 条)`;

    const tbl = document.getElementById('adj-table');
    let html = '<tr><th></th>' + camIds.map((c, idx) => `<th title="${camInfo[c].cam_label_cn}">C${idx + 1}<br>${c.slice(0, 5)}</th>`).join('') + '</tr>';
    camIds.forEach((ca, i) => {
      html += `<tr><th title="${camInfo[ca].cam_label_cn}" style="text-align:left;">C${i + 1} ${ca}</th>`;
      camIds.forEach((cb, j) => {
        if (i === j) { html += '<td class="diag">-</td>'; return; }
        const [u, v] = ca < cb ? [ca, cb] : [cb, ca];
        const sub = RAW.pairs.filter(p => p.cam_a === u && p.cam_b === v);
        if (!sub.length) { html += '<td class="diag">·</td>'; return; }
        const sames = sub.filter(p => state.verdicts[p.pair_id] === 'same');
        const uns = sub.filter(p => state.verdicts[p.pair_id] === 'unsure');
        const pend = sub.filter(p => !state.verdicts[p.pair_id]);
        let cls = 'c-diff', txt = '0/' + sub.length;
        if (sames.length) {
          const dts = sames.map(x => Math.max(0, x.gap_s)).sort((a, b) => a - b);
          const med = dts[Math.floor(dts.length / 2)].toFixed(0);
          cls = 'c-same'; txt = `${sames.length}✓<br>${med}s`;
        } else if (uns.length) {
          cls = 'c-unsure'; txt = `?${uns.length}`;
        } else if (pend.length) {
          cls = 'c-pend'; txt = `${pend.length}`;
        }
        html += `<td class="cell-btn ${cls}" data-cp="${u}::${v}" title="${u} ↔ ${v} (点击过滤)">${txt}</td>`;
      });
      html += '</tr>';
    });
    tbl.innerHTML = html;
    tbl.querySelectorAll('td.cell-btn').forEach(td => {
      td.addEventListener('click', () => {
        setTab('pairs');
        fltCp.value = td.dataset.cp;
        document.getElementById('flt-status').value = 'all';
        curPairId = null;
        renderAll();
      });
    });

    document.getElementById('cam-legend').innerHTML = camIds.map((c, i) => {
      const ex = state.excludedCams.includes(c) ? ' <strong style="color:#ffa198;">[已标异常]</strong>' : '';
      return `<div><strong>C${i + 1} ${c}</strong>: ${camInfo[c].cam_label_cn}${ex}</div>`;
    }).join('');
  }

  function zoomCrop(seqImgUrl, k, cropIdx) {
    const img = new Image();
    img.onload = () => {
      const lb = document.getElementById('lightbox');
      const lbImg = document.getElementById('lb-img');
      const cvs = document.getElementById('lb-cvs');
      const cellW = Math.round(img.naturalWidth / Math.max(1, k));
      const cellH = img.naturalHeight;
      cvs.width = cellW * 3;
      cvs.height = cellH * 3;
      const ctx = cvs.getContext('2d');
      ctx.imageSmoothingEnabled = true;
      ctx.drawImage(img, cropIdx * cellW, 0, cellW, cellH, 0, 0, cvs.width, cvs.height);
      lbImg.classList.add('hidden');
      cvs.classList.remove('hidden');
      lb.style.display = 'flex';
    };
    img.src = seqImgUrl;
  }

  function renderSeqWidget(el, tid, wide) {
    const tr = tracklets[tid];
    if (!tr) {
      el.innerHTML = '<div style="color:var(--muted);padding:12px;">暂无逐帧序列切片元数据</div>';
      return;
    }
    const ed = getEdit(tid);
    const k = tr.k;
    const delSet = new Set(ed.deleted_crops);
    const splitSet = new Set(ed.split_before);
    const outlierIdxs = [];
    for (let i = 0; i < k; i++) if ((tr.cm[i] ?? 1.0) < 0.56) outlierIdxs.push(i);
    const hideDel = document.getElementById('chk-hide-del').checked;

    const statusPills = [];
    if (tr.impure) {
      let msg = `⚠ 疑似混入异人 (${outlierIdxs.length}张低一致性 · min cos=${Number(tr.min_m).toFixed(2)})`;
      if (tr.split_s >= 1) msg += ` · ✂疑似#${tr.split_s + 1}串号`;
      statusPills.push(`<span class="pill-warn">${msg}</span>`);
    } else {
      statusPills.push(`<span class="pill-ok">算法一致 min cos=${Number(tr.min_m).toFixed(2)}</span>`);
    }
    if (ed.dropped) statusPills.push('<span class="pill-warn">🚫 已标记整条作废</span>');
    else {
      if (ed.deleted_crops.length) statusPills.push(`<span class="pill-edit">已剔除 ${ed.deleted_crops.length}/${k} 帧</span>`);
      if (ed.split_before.length) statusPills.push(`<span class="pill-edit">已设 ${ed.split_before.length} 处切分</span>`);
      if (ed.reviewed_clean && !ed.deleted_crops.length && !ed.split_before.length) statusPills.push('<span class="pill-ok">✓ 已复核干净</span>');
    }
    if (hideDel && ed.deleted_crops.length) statusPills.push(`<span style="color:var(--muted);">已隐藏 ${ed.deleted_crops.length} 帧</span>`);

    const btnAuto = outlierIdxs.length ? `<button data-act="auto-del" title="自动将标红异常图片加入剔除列表">⚡ 删标红异人(${outlierIdxs.length})</button>` : '';
    const btnRestore = hasMeaningfulEdit(ed) ? '<button data-act="restore" title="恢复该序列全部原始帧与切分">↺ 恢复</button>' : '';
    const btnDrop = `<button data-act="drop" class="${ed.dropped ? 'active-v btn-diff' : ''}" title="整条为非同一人重度混合/非工人，清洗时整条作废">🚫 整条作废</button>`;

    let gridHtml = '';
    for (let i = 0; i < k; i++) {
      const isDel = delSet.has(i);
      if (hideDel && isDel) continue;
      const isOut = (tr.cm[i] ?? 1.0) < 0.56;
      const isSplit = splitSet.has(i);
      const isSplitHint = !isSplit && tr.split_s === i;
      const bgPos = k > 1 ? ((i * 100) / (k - 1)).toFixed(4) : '0';
      const cls = ['crop-card', isOut ? 'is-outlier' : '', isDel ? 'is-deleted' : '', isSplit ? 'is-split' : (isSplitHint ? 'is-split-hint' : '')].filter(Boolean).join(' ');
      gridHtml += `
        <div class="${cls}" data-cidx="${i}">
          <div class="crop-top">
            <span>#${i + 1} +${Number(tr.dt[i]).toFixed(1)}s</span>
            ${isOut ? `<span class="out-tag" title="序列内一致性相似度">⚠${Number(tr.cm[i]).toFixed(2)}</span>` : `<span>${Number(tr.cm[i]).toFixed(2)}</span>`}
          </div>
          <div class="seq-sprite" data-act="toggle" data-cidx="${i}"
               style="background-image:url('${tr.seq_img}');background-size:${k * 100}% 100%;background-position:${bgPos}% 0%;"
               title="点击：标记/取消该张图片【不属于同一工人】（剔除对应帧区间）">
            ${isSplit ? '<span class="split-tag">✂ 切分</span>' : (isSplitHint ? '<span class="split-hint-tag">疑串号</span>' : '')}
            ${isDel ? '<div class="del-badge">✕ 已剔除</div>' : ''}
          </div>
          <div class="crop-acts">
            <button data-act="keep-pre" data-cidx="${i}" title="仅保留 #1..#${i + 1}，删除后面的图片">≤</button>
            <button data-act="keep-post" data-cidx="${i}" title="仅保留 #${i + 1}..末张，删除前面的图片">≥</button>
            ${i >= 1 ? `<button data-act="split" data-cidx="${i}" class="${isSplit ? 'act-on' : ''}" title="在 #${i + 1} 前切分：前后拆成两个独立工人轨迹">✂</button>` : ''}
            <button data-act="zoom" data-cidx="${i}" title="放大看单帧特写">🔍</button>
          </div>
        </div>`;
    }

    el.innerHTML = `
      <div class="seq-box">
        <div class="seq-bar">
          <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">${statusPills.join('')}</div>
          <div style="display:flex;gap:4px;align-items:center;flex-wrap:wrap;">${btnAuto}${btnRestore}${btnDrop}</div>
        </div>
        <div class="seq-grid ${wide ? 'wide' : ''}">${gridHtml}</div>
      </div>`;

    el.querySelectorAll('[data-act]').forEach(btn => {
      btn.addEventListener('click', ev => {
        ev.stopPropagation();
        const act = btn.dataset.act;
        const cidx = Number(btn.dataset.cidx);
        if (act === 'zoom') { zoomCrop(tr.seq_img, k, cidx); return; }
        if (act === 'auto-del') {
          updateEdit(tid, e => { e.deleted_crops = [...new Set([...e.deleted_crops, ...outlierIdxs])]; });
        } else if (act === 'restore') {
          updateEdit(tid, e => { e.deleted_crops = []; e.split_before = []; e.dropped = false; e.reviewed_clean = false; });
        } else if (act === 'drop') {
          updateEdit(tid, e => { e.dropped = !e.dropped; });
        } else if (act === 'toggle') {
          updateEdit(tid, e => {
            const p = e.deleted_crops.indexOf(cidx);
            if (p >= 0) e.deleted_crops.splice(p, 1); else e.deleted_crops.push(cidx);
          });
        } else if (act === 'keep-pre') {
          updateEdit(tid, e => {
            const d = []; for (let j = cidx + 1; j < k; j++) d.push(j);
            e.deleted_crops = d;
          });
        } else if (act === 'keep-post') {
          updateEdit(tid, e => {
            const d = []; for (let j = 0; j < cidx; j++) d.push(j);
            e.deleted_crops = d;
          });
        } else if (act === 'split') {
          updateEdit(tid, e => {
            const p = e.split_before.indexOf(cidx);
            if (p >= 0) e.split_before.splice(p, 1); else e.split_before.push(cidx);
          });
        }
      });
    });
  }

  function renderPairsTab() {
    const list = filteredPairs();
    const view = document.getElementById('pair-view');
    const empty = document.getElementById('empty-state');
    if (!list.length) {
      view.classList.add('hidden');
      empty.classList.remove('hidden');
      curPairId = null;
      const remGlobal = RAW.pairs.filter(p => !state.verdicts[p.pair_id]).length;
      if (remGlobal > 0) {
        empty.innerHTML =
          `当前筛选条件下无匹配项，但全库仍有 <strong style="color:#f2cc60;">${remGlobal}</strong> 对候选待标注！` +
          `<div style="margin-top:12px;"><button class="primary" id="btn-reset-flt">显示全部剩余待判候选对 (${remGlobal} 对)</button></div>`;
        document.getElementById('btn-reset-flt').onclick = () => {
          fltCp.value = 'all';
          fltWin.value = 'all';
          document.getElementById('flt-status').value = 'unreviewed';
          curPairId = null;
          renderAll();
        };
      } else {
        empty.innerHTML = `🎉 全部 ${RAW.pairs.length} 对跨镜候选已标注完成！请点击右上角“导出标注 JSON”保存结果。`;
      }
      return;
    }
    view.classList.remove('hidden');
    empty.classList.add('hidden');
    let idx = list.findIndex(p => p.pair_id === curPairId);
    if (idx < 0) idx = 0;
    const p = list[idx];
    curPairId = p.pair_id;

    document.getElementById('pair-idx-info').textContent = `[${idx + 1} / ${list.length}] · ${p.window_id} · ${p.pair_id}`;
    const spA = effectiveSpan(p.tracklet_a, p.t0_a, p.t1_a);
    const spB = effectiveSpan(p.tracklet_b, p.t0_b, p.t1_b);
    let gTxt = '';
    if (spA.dropped || spB.dropped) {
      gTxt = '⚠ 某侧序列已整条作废';
    } else {
      const gapNow = Math.max(spA.t0, spB.t0) - Math.min(spA.t1, spB.t1);
      const tag = (spA.edited || spB.edited) ? ' [清洗后]' : '';
      gTxt = gapNow <= 0 ? `时间重叠 ${Math.abs(gapNow).toFixed(1)}s${tag}`
        : (spA.t0 <= spB.t0 ? `${p.cam_a} 离开后 +${gapNow.toFixed(1)}s → ${p.cam_b} 出现${tag}`
                            : `${p.cam_b} 离开后 +${gapNow.toFixed(1)}s → ${p.cam_a} 出现${tag}`);
    }
    document.getElementById('pair-gap-pill').textContent = gTxt;

    const auxPill = document.getElementById('pair-aux-pill');
    auxPill.textContent = `OSNet cos=${p.cos_sim.toFixed(3)} · ${p.stratum}`;
    auxPill.classList.toggle('hidden', !document.getElementById('chk-aux').checked);

    document.getElementById('ca-title').textContent = `${p.cam_a} — ${(camInfo[p.cam_a] || {}).cam_label_cn || p.cam_a}`;
    document.getElementById('cb-title').textContent = `${p.cam_b} — ${(camInfo[p.cam_b] || {}).cam_label_cn || p.cam_b}`;
    document.getElementById('ca-meta').textContent = `${p.tracklet_a} · ${p.screen_start_a} → ${p.screen_end_a.slice(-12)}`;
    document.getElementById('cb-meta').textContent = `${p.tracklet_b} · ${p.screen_start_b} → ${p.screen_end_b.slice(-12)}`;
    document.getElementById('card-a').classList.toggle('card-dropped', spA.dropped);
    document.getElementById('card-b').classList.toggle('card-dropped', spB.dropped);

    renderSeqWidget(document.getElementById('ca-seq-widget'), p.tracklet_a, false);
    renderSeqWidget(document.getElementById('cb-seq-widget'), p.tracklet_b, false);
    document.getElementById('ca-ctx').src = p.ctx_a;
    document.getElementById('cb-ctx').src = p.ctx_b;

    document.getElementById('ex-a').checked = state.excludedCams.includes(p.cam_a);
    document.getElementById('ex-b').checked = state.excludedCams.includes(p.cam_b);

    const v = state.verdicts[p.pair_id] || '';
    document.getElementById('v-same').classList.toggle('active-v', v === 'same');
    document.getElementById('v-diff').classList.toggle('active-v', v === 'diff');
    document.getElementById('v-unsure').classList.toggle('active-v', v === 'unsure');
    document.getElementById('inp-note').value = state.notes[p.pair_id] || '';
    document.getElementById('inp-clk').value = state.clockNotes[p.pair_id] ?? '';
  }

  function renderSeqTab() {
    const list = filteredSeqs();
    const view = document.getElementById('seq-view');
    const empty = document.getElementById('seq-empty');
    if (!list.length) {
      view.classList.add('hidden');
      empty.classList.remove('hidden');
      curSeqTid = null;
      return;
    }
    view.classList.remove('hidden');
    empty.classList.add('hidden');
    let idx = list.findIndex(t => t._tid === curSeqTid);
    if (idx < 0) idx = 0;
    const tr = list[idx];
    const tid = tr._tid;
    curSeqTid = tid;
    const ed = getEdit(tid);
    const sp = effectiveSpan(tid, tr.t0, tr.t1);

    document.getElementById('seq-idx-info').textContent = `[${idx + 1} / ${list.length}] · ${tid} · ${(camInfo[tr.cam] || {}).cam_label_cn || tr.cam}`;
    document.getElementById('seq-time-pill').textContent = sp.dropped
      ? '🚫 已标记整条作废'
      : `${tr.scr0} → ${tr.scr1.slice(-12)} · ${tr.n_boxes}框 · ${tr.k}张切片 (当前区间 ${sp.t0}s–${sp.t1}s)`;
    document.getElementById('seq-detail-info').textContent =
      `入/出候选对: ${tr.in_deck ? '是' : '否'} | 算法一致性: min_medoid=${tr.min_m}, min_half=${tr.min_h}`;
    document.getElementById('seq-note').value = ed.note || '';
    document.getElementById('seq-ctx-img').src = tr.ctx_img;
    renderSeqWidget(document.getElementById('seq-main-widget'), tid, true);
  }

  function renderAll() {
    renderStatsAndMatrix();
    if (activeTab === 'pairs') renderPairsTab();
    else renderSeqTab();
  }

  function setTab(t) {
    activeTab = t;
    document.getElementById('tab-pairs').classList.toggle('active', t === 'pairs');
    document.getElementById('tab-seq').classList.toggle('active', t === 'seq');
    document.getElementById('bar-pairs').classList.toggle('hidden', t !== 'pairs');
    document.getElementById('bar-seq').classList.toggle('hidden', t !== 'seq');
    document.getElementById('pane-pairs').classList.toggle('hidden', t !== 'pairs');
    document.getElementById('pane-seq').classList.toggle('hidden', t !== 'seq');
    renderAll();
  }

  function findNextUnconfirmedCand() {
    const confirmedCp = new Set(RAW.pairs.filter(p => state.verdicts[p.pair_id] === 'same').map(p => p.cam_a + '::' + p.cam_b));
    return RAW.pairs.find(p => !confirmedCp.has(p.cam_a + '::' + p.cam_b) && !state.verdicts[p.pair_id]) || null;
  }

  function setVerdict(val) {
    if (!curPairId) return;
    const listBefore = filteredPairs();
    const curIdx = listBefore.findIndex(p => p.pair_id === curPairId);
    const st = document.getElementById('flt-status').value;
    state.verdicts[curPairId] = val;
    saveState();
    const remInFilter = filteredPairs();
    if (remInFilter.length > 0) {
      if (st === 'unreviewed') {
        const safeIdx = Math.max(0, Math.min(curIdx, remInFilter.length - 1));
        curPairId = remInFilter[safeIdx].pair_id;
      } else {
        const nextPair = listBefore[curIdx + 1] || listBefore[curIdx - 1] || remInFilter[0];
        curPairId = nextPair.pair_id;
      }
    } else if (fltCp.value !== 'all' && st === 'unreviewed') {
      const nextUnconf = findNextUnconfirmedCand();
      const anyUnrev = RAW.pairs.find(p => !state.verdicts[p.pair_id]);
      if (nextUnconf) {
        fltCp.value = nextUnconf.cam_a + '::' + nextUnconf.cam_b;
        curPairId = nextUnconf.pair_id;
      } else if (anyUnrev) {
        fltCp.value = 'all';
        curPairId = anyUnrev.pair_id;
      } else {
        fltCp.value = 'all';
        curPairId = null;
      }
    } else {
      curPairId = null;
    }
    renderAll();
  }

  function stepNav(delta) {
    const list = filteredPairs();
    if (!list.length) return;
    const i = Math.max(0, Math.min(list.length - 1, list.findIndex(p => p.pair_id === curPairId) + delta));
    curPairId = list[i].pair_id;
    renderAll();
  }

  function stepSeqNav(delta, markClean) {
    const list = filteredSeqs();
    if (!list.length || !curSeqTid) return;
    const idx = list.findIndex(t => t._tid === curSeqTid);
    const nextT = list[Math.max(0, Math.min(list.length - 1, idx + delta))];
    if (markClean) {
      const tidNow = curSeqTid;
      if (nextT) curSeqTid = nextT._tid;
      updateEdit(tidNow, e => { e.reviewed_clean = true; });
    } else if (nextT) {
      curSeqTid = nextT._tid;
      renderAll();
    }
  }

  function jumpNextUnconfirmedPair() {
    const cand = findNextUnconfirmedCand();
    if (cand) {
      fltCp.value = cand.cam_a + '::' + cand.cam_b;
      document.getElementById('flt-status').value = 'unreviewed';
      curPairId = cand.pair_id;
      renderAll();
    } else {
      const anyUnrev = RAW.pairs.find(p => !state.verdicts[p.pair_id]);
      if (anyUnrev) {
        fltCp.value = 'all';
        document.getElementById('flt-status').value = 'unreviewed';
        curPairId = anyUnrev.pair_id;
        renderAll();
      } else {
        alert('全部待判候选已处理完成！');
      }
    }
  }

  function toggleCamExclude(cam, checked) {
    const s = new Set(state.excludedCams);
    if (checked) s.add(cam); else s.delete(cam);
    state.excludedCams = [...s];
    saveState();
    renderStatsAndMatrix();
  }

  document.getElementById('tab-pairs').onclick = () => setTab('pairs');
  document.getElementById('tab-seq').onclick = () => setTab('seq');
  document.getElementById('v-same').onclick = () => setVerdict('same');
  document.getElementById('v-diff').onclick = () => setVerdict('diff');
  document.getElementById('v-unsure').onclick = () => setVerdict('unsure');
  document.getElementById('btn-prev').onclick = () => stepNav(-1);
  document.getElementById('btn-next').onclick = () => stepNav(1);
  document.getElementById('btn-next-cp').onclick = jumpNextUnconfirmedPair;
  document.getElementById('flt-status').onchange = () => { curPairId = null; renderAll(); };
  fltWin.onchange = () => { curPairId = null; renderAll(); };
  fltCp.onchange = () => { curPairId = null; renderAll(); };
  seqScopeEl.onchange = () => { curSeqTid = null; renderAll(); };
  seqCamEl.onchange = () => { curSeqTid = null; renderAll(); };
  document.getElementById('chk-aux').onchange = renderAll;
  document.getElementById('chk-hide-del').onchange = renderAll;

  document.getElementById('seq-confirm-next').onclick = () => stepSeqNav(1, true);
  document.getElementById('seq-prev').onclick = () => stepSeqNav(-1, false);
  document.getElementById('seq-next').onclick = () => stepSeqNav(1, false);
  document.getElementById('seq-drop-next').onclick = () => {
    if (!curSeqTid) return;
    const list = filteredSeqs();
    const idx = list.findIndex(t => t._tid === curSeqTid);
    const tidNow = curSeqTid;
    if (idx + 1 < list.length) curSeqTid = list[idx + 1]._tid;
    updateEdit(tidNow, e => { e.dropped = true; e.reviewed_clean = true; });
  };
  document.getElementById('seq-note').oninput = e => {
    if (curSeqTid) {
      const val = e.target.value;
      const raw = state.trackletEdits[curSeqTid] || getEdit(curSeqTid);
      raw.note = val;
      state.trackletEdits[curSeqTid] = raw;
      saveState();
    }
  };

  document.getElementById('inp-note').oninput = e => {
    if (curPairId) { state.notes[curPairId] = e.target.value; saveState(); }
  };
  document.getElementById('inp-clk').oninput = e => {
    if (curPairId) { state.clockNotes[curPairId] = e.target.value; saveState(); }
  };
  document.getElementById('ex-a').onchange = e => {
    const p = RAW.pairs.find(x => x.pair_id === curPairId);
    if (p) toggleCamExclude(p.cam_a, e.target.checked);
  };
  document.getElementById('ex-b').onchange = e => {
    const p = RAW.pairs.find(x => x.pair_id === curPairId);
    if (p) toggleCamExclude(p.cam_b, e.target.checked);
  };

  const lb = document.getElementById('lightbox');
  const lbImg = document.getElementById('lb-img');
  const lbCvs = document.getElementById('lb-cvs');
  ['ca-ctx', 'cb-ctx', 'seq-ctx-img'].forEach(id => {
    document.getElementById(id).onclick = e => {
      lbCvs.classList.add('hidden');
      lbImg.classList.remove('hidden');
      lbImg.src = e.target.src;
      lb.style.display = 'flex';
    };
  });
  lb.onclick = () => { lb.style.display = 'none'; };

  document.getElementById('btn-export').onclick = () => {
    const out = {
      site: RAW.site,
      exported_at: new Date().toISOString(),
      excluded_cameras: state.excludedCams,
      special: state.special,
      tracklet_edits: serializeTrackletEdits(),
      pairs: RAW.pairs.map(p => ({
        pair_id: p.pair_id, window_id: p.window_id, cam_a: p.cam_a, cam_b: p.cam_b,
        tracklet_a: p.tracklet_a, tracklet_b: p.tracklet_b,
        t0_a: p.t0_a, t1_a: p.t1_a, t0_b: p.t0_b, t1_b: p.t1_b, gap_s: p.gap_s,
        stratum: p.stratum,
        verdict: state.verdicts[p.pair_id] || '',
        note: state.notes[p.pair_id] || '',
        clock_offset_note_s: state.clockNotes[p.pair_id] || ''
      }))
    };
    const blob = new Blob([JSON.stringify(out, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `verified_transitions_${RAW.site}.json`;
    a.click();
  };

  document.getElementById('btn-import').onclick = () => document.getElementById('file-import').click();
  document.getElementById('file-import').onchange = e => {
    const f = e.target.files[0];
    if (!f) return;
    const reader = new FileReader();
    reader.onload = ev => {
      const imp = JSON.parse(ev.target.result);
      state.excludedCams = imp.excluded_cameras || [];
      state.special = imp.special || {};
      state.trackletEdits = imp.tracklet_edits || {};
      (imp.pairs || []).forEach(x => {
        if (x.verdict) state.verdicts[x.pair_id] = x.verdict;
        if (x.note) state.notes[x.pair_id] = x.note;
        if (x.clock_offset_note_s !== '' && x.clock_offset_note_s !== undefined) state.clockNotes[x.pair_id] = x.clock_offset_note_s;
      });
      saveState();
      renderAll();
    };
    reader.readAsText(f);
  };

  document.getElementById('btn-reset').onclick = () => {
    if (confirm('确认清空当前工地的所有本地标注与序列清洗缓存？')) {
      state = { verdicts: {}, notes: {}, clockNotes: {}, excludedCams: [], special: {}, trackletEdits: {} };
      saveState();
      renderAll();
    }
  };

  const seqKeys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '='];
  document.addEventListener('keydown', e => {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT') return;
    if (e.key === 'Escape') { lb.style.display = 'none'; return; }
    if (activeTab === 'pairs') {
      if (e.key === '1') setVerdict('same');
      else if (e.key === '2') setVerdict('diff');
      else if (e.key === '3') setVerdict('unsure');
      else if (e.key === 'ArrowLeft') stepNav(-1);
      else if (e.key === 'ArrowRight') stepNav(1);
      else if (e.key === 'n' || e.key === 'N') jumpNextUnconfirmedPair();
    } else if (curSeqTid) {
      const kIdx = seqKeys.indexOf(e.key);
      const tr = tracklets[curSeqTid];
      if (kIdx >= 0 && tr && kIdx < tr.k) {
        updateEdit(curSeqTid, ed => {
          const p = ed.deleted_crops.indexOf(kIdx);
          if (p >= 0) ed.deleted_crops.splice(p, 1); else ed.deleted_crops.push(kIdx);
        });
      } else if ((e.key === 'a' || e.key === 'A') && tr) {
        const out = []; for (let i = 0; i < tr.k; i++) if ((tr.cm[i] ?? 1.0) < 0.56) out.push(i);
        if (out.length) updateEdit(curSeqTid, ed => { ed.deleted_crops = [...new Set([...ed.deleted_crops, ...out])]; });
      } else if (e.key === 'x' || e.key === 'X') {
        document.getElementById('seq-drop-next').click();
      } else if (e.key === ' ' || e.key === 'Enter' || e.key === 'ArrowRight') {
        e.preventDefault();
        stepSeqNav(1, e.key !== 'ArrowRight');
      } else if (e.key === 'ArrowLeft') {
        stepSeqNav(-1, false);
      }
    }
  });

  renderAll();
})();
</script>
</body>
</html>
"""


def build_site_html(site, cams_meta, pairs_payload, neg_stats_list, tracklets_meta=None, preload_state=None):
    """Return complete 100%-offline HTML string for visual worker matching and intra-sequence cleaning."""
    title = SITE_TITLES.get(site, site)
    xian_banner = ''
    if site == 'xian':
        xian_banner = """
      <div class="special-check">
        <strong>[方案 B · 高处作业面负对照]</strong> 仅保留 <code>xian_20231218</code>（7 路时间轴全干净机位，共 48 对覆盖全部 21 组相机对及所有 cos ≥ 0.85 高分候选）：用于检验无监督拓扑推断对“同装束但物理不互通作业面”的伪边抑制能力（Specificity）。
      </div>"""

    deck_hash = hashlib.sha1(
        '\n'.join(f"{p['tracklet_a']}|{p['tracklet_b']}" for p in pairs_payload).encode('utf-8')
    ).hexdigest()[:10]

    data_json = json.dumps({
        'site': site,
        'title': title,
        'deck_hash': deck_hash,
        'generated_at': dt.datetime.now().strftime(FMT),
        'cameras': cams_meta,
        'neg_stats': neg_stats_list,
        'pairs': pairs_payload,
        'tracklets': tracklets_meta or {},
        'preload': preload_state,
    }, ensure_ascii=False).replace('</', '<\\/')

    return (
        HTML_TEMPLATE
        .replace('__SITE_TITLE__', title)
        .replace('__XIAN_BANNER__', xian_banner)
        .replace('__DATA_JSON__', data_json)
    )


def main(data_root=DATASET_V1_DIR, feat_root=FEATURES_V1_DIR, reports_dir=REPORTS_V1_DIR):
    roster_csv = os.path.join(reports_dir, 'roster_v2_confirmed.csv')
    roster = [r for r in csv.DictReader(open(roster_csv, encoding='utf-8-sig')) if r['status'] == 'active']

    by_site = {}
    neg_summary = []
    cand_rows_csv = []
    raw_seq_by_site = {'suhexi': {}, 'xian': {}, 'jinan_ch': {}}

    for w in WINDOWS:
        wid, site = w['window_id'], w['site']
        w_roster = [r for r in roster if r['window_id'] == wid]
        tr_parts, F_parts = [], []
        for r in w_roster:
            cam = r['camera']
            tr_p = os.path.join(data_root, wid, 'tracklets', f'tracklets_{cam}.csv')
            npy_p = os.path.join(feat_root, wid, f'osnet_ain_x1_0_msmt17_{cam}.npy')
            ids_p = os.path.join(feat_root, wid, f'osnet_ain_x1_0_msmt17_{cam}_ids.txt')
            seq_p = os.path.join(data_root, wid, 'tracklets', f'seq_meta_{cam}.json')
            assert os.path.isfile(tr_p) and os.path.isfile(npy_p) and os.path.isfile(ids_p), (wid, cam)
            if os.path.isfile(seq_p):
                raw_seq_by_site[site].update(json.load(open(seq_p, encoding='utf-8')))

            tr_c = pd.read_csv(tr_p)
            F_c = np.load(npy_p)
            ids_c = open(ids_p, encoding='utf-8').read().split()
            ge5_ids = tr_c.loc[tr_c['n_boxes'] >= 5, 'tracklet_id'].tolist()
            assert F_c.shape == (len(ge5_ids), 512) and F_c.dtype == np.float32, (wid, cam, F_c.shape, len(ge5_ids))
            assert ids_c == ge5_ids, (wid, cam)
            f_map = {tid: F_c[k] for k, tid in enumerate(ids_c)}

            kept = tr_c[tr_c['keep'].astype(bool)].copy()
            if len(kept) == 0:
                continue
            F_k = np.stack([f_map[tid] for tid in kept['tracklet_id']]).astype(np.float32)
            ok = np.isfinite(F_k[:, 0])
            if not ok.any():
                continue
            F_k = F_k[ok]
            assert np.isfinite(F_k).all() and np.allclose(np.linalg.norm(F_k, axis=1), 1.0, atol=1e-4)
            tr_parts.append(kept[ok].reset_index(drop=True))
            F_parts.append(F_k)

        if not tr_parts:
            neg_summary.append({'window_id': wid, 'site': site, 'n_keep_tracks': 0, 'n_neg_pairs': 0, 'neg_p98': '', 'neg_p99': '', 'neg_max': '', 'n_candidates': 0})
            continue
        tr_w = pd.concat(tr_parts, ignore_index=True)
        F_w = np.vstack(F_parts)
        ns = same_cam_negatives(tr_w, F_w)
        max_s1 = 4 if site == 'xian' else 6
        cands_w = select_candidates_for_window(wid, tr_w, F_w, max_s1=max_s1)
        by_site.setdefault(site, []).extend(cands_w)
        neg_summary.append({
            'window_id': wid, 'site': site, 'n_keep_tracks': len(tr_w),
            **ns, 'n_candidates': len(cands_w),
        })

    # Write per-site offline HTML + summary CSVs
    for site in ('suhexi', 'xian', 'jinan_ch'):
        cands = balance_site_budget(by_site.get(site, []), SITE_CAP[site])
        # Build camera legend (merging duplicate cameras across xian windows nicely)
        cam_label_acc = {}
        for r in roster:
            if r['site'] != site:
                continue
            c = r['camera']
            lbl = r['cam_label_cn']
            if c not in cam_label_acc:
                cam_label_acc[c] = lbl
            elif lbl not in cam_label_acc[c]:
                cam_label_acc[c] = cam_label_acc[c] + ' / ' + lbl
        cams_meta = [{'camera': c, 'cam_label_cn': cam_label_acc[c]} for c in sorted(cam_label_acc)]

        pairs_payload = []
        for idx, c in enumerate(cands, 1):
            wid = c['window_id']
            sa = os.path.join(wid, 'viz', 'strips', f"{c['tracklet_a']}.jpg").replace(os.sep, '/')
            sb = os.path.join(wid, 'viz', 'strips', f"{c['tracklet_b']}.jpg").replace(os.sep, '/')
            ca = os.path.join(wid, 'viz', 'ctx', f"{c['tracklet_a']}.jpg").replace(os.sep, '/')
            cb = os.path.join(wid, 'viz', 'ctx', f"{c['tracklet_b']}.jpg").replace(os.sep, '/')
            for rel_img in (sa, sb, ca, cb):
                full_img = os.path.join(data_root, rel_img)
                assert os.path.isfile(full_img) and os.path.getsize(full_img) > 0, f'missing/empty viz image: {full_img}'

            pid = f"{site}__{wid}__{idx:04d}"
            row = {
                'pair_id': pid,
                'window_id': wid,
                'cam_a': c['cam_a'],
                'cam_b': c['cam_b'],
                'tracklet_a': c['tracklet_a'],
                'tracklet_b': c['tracklet_b'],
                't0_a': c['t0_a'],
                't1_a': c['t1_a'],
                't0_b': c['t0_b'],
                't1_b': c['t1_b'],
                'screen_start_a': c['screen_start_a'],
                'screen_end_a': c['screen_end_a'],
                'screen_start_b': c['screen_start_b'],
                'screen_end_b': c['screen_end_b'],
                'gap_s': c['gap_s'],
                'cos_sim': c['cos_sim'],
                'stratum': c['stratum'],
                'strip_a': sa,
                'strip_b': sb,
                'ctx_a': ca,
                'ctx_b': cb,
            }
            pairs_payload.append(row)
            cand_rows_csv.append({
                'site': site, 'pair_id': pid, 'window_id': wid,
                'cam_a': c['cam_a'], 'cam_b': c['cam_b'],
                'tracklet_a': c['tracklet_a'], 'tracklet_b': c['tracklet_b'],
                'gap_s': c['gap_s'], 'cos_sim': c['cos_sim'], 'stratum': c['stratum'],
                'is_mnn_60': c['is_mnn_60'], 'is_mnn_180': c['is_mnn_180'],
            })

        deck_tids = {p['tracklet_a'] for p in pairs_payload} | {p['tracklet_b'] for p in pairs_payload}
        tracklets_meta = {}
        for tid_s, sm in raw_seq_by_site.get(site, {}).items():
            for rel_key in ('seq_img', 'ctx_img'):
                full_im = os.path.join(data_root, sm[rel_key])
                assert os.path.isfile(full_im) and os.path.getsize(full_im) > 0, f'missing/empty {rel_key}: {full_im}'
            tracklets_meta[tid_s] = {
                'cam': sm['cam'],
                'wid': sm['window_id'],
                'n_boxes': int(sm['n_boxes']),
                'k': int(sm['k']),
                't0': float(sm['t0']),
                't1': float(sm['t1']),
                'scr0': sm['screen_start'],
                'scr1': sm['screen_end'],
                'seq_img': sm['seq_img'],
                'ctx_img': sm['ctx_img'],
                'dt': sm['dts_s'],
                'g': sm['grid_idxs'],
                'glo': sm['g_los'],
                'ghi': sm['g_his'],
                'cm': [round(float(x), 2) for x in sm['cos_medoid']],
                'ca': [round(float(x), 2) for x in sm['adj_cos']],
                'min_m': round(float(sm['min_medoid_cos']), 3),
                'min_h': round(float(sm['min_half_cos']), 3),
                'split_s': int(sm['suspected_split_idx']),
                'impure': bool(sm['impure_suspect']),
                'in_deck': tid_s in deck_tids,
            }

        preload_state = None
        ver_p = os.path.join(data_root, f'verified_transitions_{site}.json')
        if os.path.isfile(ver_p):
            vdata = json.load(open(ver_p, encoding='utf-8'))
            by_tpair = {}
            for vp in vdata.get('pairs') or []:
                tkey = tuple(sorted((vp.get('tracklet_a', ''), vp.get('tracklet_b', ''))))
                by_tpair[tkey] = vp
            verdicts, notes, clock_notes = {}, {}, {}
            for row in pairs_payload:
                vp = by_tpair.get(tuple(sorted((row['tracklet_a'], row['tracklet_b']))))
                if vp:
                    if vp.get('verdict'):
                        verdicts[row['pair_id']] = vp['verdict']
                    if vp.get('note'):
                        notes[row['pair_id']] = vp['note']
                    if vp.get('clock_offset_note_s') not in (None, ''):
                        clock_notes[row['pair_id']] = vp['clock_offset_note_s']
            preload_state = {
                'verdicts': verdicts,
                'notes': notes,
                'clockNotes': clock_notes,
                'excludedCams': vdata.get('excluded_cameras') or [],
            }

        html_out = os.path.join(data_root, f'review_{site}.html')
        html_str = build_site_html(
            site, cams_meta, pairs_payload, [n for n in neg_summary if n['site'] == site],
            tracklets_meta=tracklets_meta, preload_state=preload_state,
        )
        assert 'http://' not in html_str and 'https://' not in html_str, f'{html_out} contains external URL'
        with open(html_out, 'w', encoding='utf-8') as f:
            f.write(html_str)
        n_cp = len({(p['cam_a'], p['cam_b']) for p in pairs_payload})
        print(f"wrote {html_out}: {len(pairs_payload)} pairs across {n_cp} camera pairs", flush=True)

    with open(os.path.join(reports_dir, 'candidate_pairs_summary_v1.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.DictWriter(f, list(neg_summary[0].keys()))
        wr.writeheader()
        wr.writerows(neg_summary)
    if cand_rows_csv:
        with open(os.path.join(reports_dir, 'candidate_pairs_deck_v1.csv'), 'w', newline='', encoding='utf-8-sig') as f:
            wr = csv.DictWriter(f, list(cand_rows_csv[0].keys()))
            wr.writeheader()
            wr.writerows(cand_rows_csv)
    print(f'wrote candidate_pairs_summary_v1.csv and candidate_pairs_deck_v1.csv')


def selftest():
    # Build synthetic tracklets + normalized ReID vectors across 3 cameras (covering all 3 strata)
    tr = pd.DataFrame([
        {'tracklet_id': 'w1__c01__t00001', 'cam': 'c01', 't0': 10.0, 't1': 20.0, 'screen_start': '08:00:10', 'screen_end': '08:00:20', 'touch_border_start': True, 'touch_border_end': True},
        {'tracklet_id': 'w1__c01__t00002', 'cam': 'c01', 't0': 11.0, 't1': 21.0, 'screen_start': '08:00:11', 'screen_end': '08:00:21', 'touch_border_start': False, 'touch_border_end': True},
        {'tracklet_id': 'w1__c02__t00001', 'cam': 'c02', 't0': 25.0, 't1': 35.0, 'screen_start': '08:00:25', 'screen_end': '08:00:35', 'touch_border_start': True, 'touch_border_end': False},
        {'tracklet_id': 'w1__c03__t00001', 'cam': 'c03', 't0': 14.0, 't1': 24.0, 'screen_start': '08:00:14', 'screen_end': '08:00:24', 'touch_border_start': True, 'touch_border_end': True},
    ])
    v0 = np.array([1.0, 0.0, 0.0, 0.0], np.float32)
    v1 = np.array([0.0, 1.0, 0.0, 0.0], np.float32)
    v2 = np.array([0.55, 0.835, 0.0, 0.0], np.float32); v2 /= np.linalg.norm(v2)
    F = np.stack([v0, v1, v0, v2])
    ns = same_cam_negatives(tr, F)
    assert ns['n_neg_pairs'] == 1 and abs(ns['neg_max']) < 1e-6, ns
    cands = select_candidates_for_window('w1', tr, F)
    strata = {c['stratum'] for c in cands}
    assert 'mnn_top' in strata, cands
    assert len(balance_site_budget(cands * 5, 3)) == 3

    html = build_site_html('xian', [{'camera': 'c01', 'cam_label_cn': '门禁'}, {'camera': 'c02', 'cam_label_cn': '通道'}],
                           [{
                               'pair_id': 'p1', 'window_id': 'w1', 'cam_a': 'c01', 'cam_b': 'c02',
                               'tracklet_a': 'w1__c01__t00001', 'tracklet_b': 'w1__c02__t00001',
                               't0_a': 10.0, 't1_a': 20.0, 't0_b': 25.0, 't1_b': 35.0,
                               'screen_start_a': '08:00:10', 'screen_end_a': '08:00:20',
                               'screen_start_b': '08:00:25', 'screen_end_b': '08:00:35',
                               'gap_s': 5.0, 'cos_sim': 0.99, 'stratum': 'mnn_top',
                               'strip_a': 'a.jpg', 'strip_b': 'b.jpg', 'ctx_a': 'ca.jpg', 'ctx_b': 'cb.jpg',
                           }], [ns], tracklets_meta={
                               'w1__c01__t00001': {
                                   'cam': 'c01', 'wid': 'w1', 'n_boxes': 10, 'k': 2, 't0': 10.0, 't1': 20.0,
                                   'scr0': '08:00:10', 'scr1': '08:00:20', 'seq_img': 'sa.jpg', 'ctx_img': 'ca.jpg',
                                   'dt': [0.0, 5.0], 'g': [50, 75], 'glo': [50, 63], 'ghi': [62, 100],
                                   'cm': [0.99, 0.31], 'ca': [0.31], 'min_m': 0.31, 'min_h': 0.31,
                                   'split_s': -1, 'impure': True, 'in_deck': True,
                               }
                           })
    assert 'http://' not in html and 'https://' not in html
    assert 'xian_20231218' in html and 'trackletEdits' in html and 'serializeTrackletEdits' in html
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--selftest']:
        selftest()
    else:
        main()
