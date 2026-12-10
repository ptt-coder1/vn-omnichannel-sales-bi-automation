"""
05_generate_ai_dashboard_web.py
===============================
Generates a compact, zero-scroll 16:9 Power BI App-Style Web Prototype & AI Advisor
(`web/ai_dashboard_advisor.html`) inspired by modern Bookmark + Collapsible Sidebar UX:
  - Fixed 16:9 single-screen canvas (no long vertical scrolling)
  - Left Navigation Rail + Collapsible Filter Drawer (Bookmark Show/Hide pattern)
  - All 3 Tiers visible simultaneously on Main Screen, with Bookmark Switcher tabs
    inside panels to flip cleanly between views:
      * Top: Tier 1 — 5 KPI Cards
      * Left-Top: Bookmark switcher [Xu hướng Tháng | Ngành hàng (Field Parameter)]
      * Left-Bottom: Tier 2 — 4 Kênh bán hàng (+ Report Page Tooltip on hover)
      * Right: Tier 3 — Bookmark switcher [Cửa hàng POS 🔴 | Top SKU Pareto | Mùa vụ Ngày đôi]
  - Additional Sidebar Pages: AI Insight & QA Traceability, Data Quality Funnel,
    and Power BI Bookmark/Selection Step-by-Step Guide.
"""
import json
import os

BASE_DIR = r"d:\tam\sales_vn_pipeline"
IN_JSON = os.path.join(BASE_DIR, "docs", "ai_mart_analysis.json")
OUT_DIR = os.path.join(BASE_DIR, "web")
OUT_HTML = os.path.join(OUT_DIR, "ai_dashboard_advisor.html")

os.makedirs(OUT_DIR, exist_ok=True)


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>VN Sales Command Center — Mẫu Power BI 16:9 (Sidebar + Bookmarks)</title>
<style>
  :root {
    --bg: #EEF2F7;
    --sidebar: #0F172A;
    --sidebar-hover: #1E293B;
    --card: #FFFFFF;
    --border: #E2E8F0;
    --text: #0F172A;
    --muted: #64748B;
    --navy: #1E3A8A;
    --teal: #0D9488;
    --amber: #D97706;
    --red: #DC2626;
    --sky: #0284C7;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    height: 100%;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    overflow: hidden;
  }

  /* App Shell: Left Sidebar + Main 16:9 Viewport */
  .app-shell {
    display: flex;
    height: 100vh;
    width: 100vw;
    overflow: hidden;
  }

  /* Left Sidebar Rail */
  .sidebar {
    width: 215px;
    background: var(--sidebar);
    color: #E2E8F0;
    display: flex;
    flex-direction: column;
    padding: 14px 10px;
    flex-shrink: 0;
    transition: width 0.2s ease;
    z-index: 40;
  }
  .sidebar.collapsed { width: 64px; }
  .sb-logo {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 6px 8px 14px;
    border-bottom: 1px solid rgba(255,255,255,0.1);
    margin-bottom: 12px;
  }
  .sb-logo-text { font-weight: 800; font-size: 14px; color: #fff; white-space: nowrap; overflow: hidden; }
  .sidebar.collapsed .sb-logo-text { display: none; }
  .sb-toggle {
    background: rgba(255,255,255,0.08);
    border: none;
    color: #CBD5E1;
    width: 30px;
    height: 30px;
    border-radius: 7px;
    cursor: pointer;
    font-size: 15px;
    flex-shrink: 0;
  }
  .sb-toggle:hover { background: rgba(255,255,255,0.18); color: #fff; }

  .sb-nav { display: flex; flex-direction: column; gap: 6px; flex: 1; }
  .sb-btn {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 11px;
    border-radius: 8px;
    border: none;
    background: transparent;
    color: #CBD5E1;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    text-align: left;
    transition: all 0.15s;
    white-space: nowrap;
  }
  .sb-btn:hover { background: var(--sidebar-hover); color: #fff; }
  .sb-btn.active { background: var(--navy); color: #fff; box-shadow: 0 2px 8px rgba(30,58,138,0.45); }
  .sb-icon { font-size: 16px; width: 22px; text-align: center; flex-shrink: 0; }
  .sidebar.collapsed .sb-label { display: none; }

  .sb-footer {
    border-top: 1px solid rgba(255,255,255,0.1);
    padding-top: 10px;
    font-size: 11px;
    color: #94A3B8;
    padding-left: 8px;
  }
  .sidebar.collapsed .sb-footer { display: none; }

  /* Collapsible Filter Drawer (Maz The Analyst Bookmark Show/Hide Slicer Panel!) */
  .filter-drawer {
    position: fixed;
    top: 0;
    right: -310px;
    width: 300px;
    height: 100vh;
    background: #FFFFFF;
    border-left: 1px solid var(--border);
    box-shadow: -8px 0 28px rgba(15,23,42,0.16);
    z-index: 120;
    padding: 18px;
    display: flex;
    flex-direction: column;
    gap: 14px;
    transition: right 0.22s ease;
  }
  .filter-drawer.open { right: 0; }
  .fd-head { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border); padding-bottom: 10px; }
  .fd-title { font-weight: 800; font-size: 14px; color: var(--navy); }
  .fd-close { background: #F1F5F9; border: none; width: 28px; height: 28px; border-radius: 6px; cursor: pointer; font-weight: 700; }
  .fd-close:hover { background: #E2E8F0; }
  .fd-group label { display: block; font-size: 11.5px; font-weight: 700; color: var(--muted); text-transform: uppercase; margin-bottom: 6px; }
  .fd-pills { display: flex; flex-wrap: wrap; gap: 6px; }
  .fd-tip { background: #F0FDFA; border: 1px solid #CCFBF1; border-radius: 8px; padding: 10px; font-size: 11.5px; color: #0F766E; margin-top: auto; }

  /* Main Area */
  .main-area {
    flex: 1;
    display: flex;
    flex-direction: column;
    height: 100vh;
    overflow: hidden;
    padding: 12px 16px;
    gap: 10px;
  }

  /* Compact Header Bar */
  .top-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 8px 14px;
    flex-shrink: 0;
    box-shadow: 0 1px 4px rgba(15,23,42,0.04);
  }
  .th-left { display: flex; align-items: center; gap: 10px; }
  .th-title { font-size: 15px; font-weight: 800; color: var(--navy); }
  .th-pill { font-size: 11px; font-weight: 700; background: #EFF6FF; color: var(--navy); border: 1px solid #BFDBFE; padding: 2px 8px; border-radius: 999px; }
  .th-right { display: flex; align-items: center; gap: 8px; }
  .active-filter-chip { font-size: 11.5px; font-weight: 600; color: var(--teal); background: #F0FDFA; border: 1px solid #CCFBF1; padding: 4px 9px; border-radius: 6px; }
  .filter-trigger {
    background: var(--navy);
    color: #fff;
    border: none;
    padding: 6px 12px;
    border-radius: 7px;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .filter-trigger:hover { background: #172554; }

  /* Pages */
  .page { display: none; flex: 1; min-height: 0; flex-direction: column; gap: 10px; }
  .page.active { display: flex; }

  /* ============ PAGE 1: ZERO-SCROLL 16:9 3-TIER DASHBOARD ============ */
  .kpi-row {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 10px;
    flex-shrink: 0;
  }
  .kpi-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 13px;
    box-shadow: 0 1px 4px rgba(15,23,42,0.04);
    border-top: 3px solid var(--navy);
  }
  .kpi-card.alert { border-top-color: var(--red); }
  .kpi-card.good-top { border-top-color: var(--teal); }
  .kpi-lbl { font-size: 11px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.25px; }
  .kpi-val { font-size: 21px; font-weight: 800; color: var(--text); margin: 3px 0 2px; font-variant-numeric: tabular-nums; }
  .kpi-sub { font-size: 11px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .good { color: var(--teal); }
  .warn { color: var(--amber); }
  .bad { color: var(--red); }

  /* Body 2-column grid fitting remaining viewport height */
  .dash-body {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: 1.12fr 0.88fr;
    gap: 10px;
  }
  .left-col {
    display: grid;
    grid-template-rows: 1.05fr 0.95fr;
    gap: 10px;
    min-height: 0;
  }
  .right-col {
    display: flex;
    flex-direction: column;
    min-height: 0;
  }

  .panel {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 11px 14px;
    display: flex;
    flex-direction: column;
    min-height: 0;
    box-shadow: 0 1px 4px rgba(15,23,42,0.04);
  }
  .panel-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 8px;
    flex-shrink: 0;
    flex-wrap: wrap;
  }
  .panel-title { font-size: 13px; font-weight: 800; color: var(--text); display: flex; align-items: center; gap: 6px; }
  .tier-chip { font-size: 10px; font-weight: 700; background: #E2E8F0; color: #334155; padding: 1px 6px; border-radius: 4px; }

  /* Bookmark Switcher Pill Tabs (Power BI Bookmark Navigator style!) */
  .bm-group {
    display: inline-flex;
    background: #F1F5F9;
    padding: 3px;
    border-radius: 8px;
    gap: 3px;
  }
  .bm-btn {
    border: none;
    background: transparent;
    color: #475569;
    font-size: 11.5px;
    font-weight: 700;
    padding: 4px 9px;
    border-radius: 6px;
    cursor: pointer;
    transition: all 0.14s;
  }
  .bm-btn:hover { color: var(--navy); }
  .bm-btn.active { background: #FFFFFF; color: var(--navy); box-shadow: 0 1px 3px rgba(15,23,42,0.12); }

  .pill-btn {
    padding: 5px 10px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: #F8FAFC;
    color: #334155;
    font-size: 11.5px;
    font-weight: 700;
    cursor: pointer;
  }
  .pill-btn.active { background: var(--navy); color: #fff; border-color: var(--navy); }

  .panel-content { flex: 1; min-height: 0; overflow-y: auto; position: relative; }

  /* Compact Bars & Channels */
  .hbar-row { margin-bottom: 8px; }
  .hbar-top { display: flex; justify-content: space-between; font-size: 12px; font-weight: 600; margin-bottom: 3px; }
  .hbar-track { height: 9px; background: #E2E8F0; border-radius: 999px; overflow: hidden; }
  .hbar-fill { height: 100%; border-radius: 999px; transition: width 0.3s; }

  .ch-row {
    border: 1px solid #E2E8F0;
    border-radius: 7px;
    padding: 7px 10px;
    margin-bottom: 7px;
    background: #FAFCFF;
    cursor: pointer;
    transition: all 0.14s;
  }
  .ch-row:hover { border-color: var(--navy); background: #F8FAFC; }
  .ch-top { display: flex; justify-content: space-between; align-items: center; font-size: 12px; margin-bottom: 4px; }
  .badge { padding: 1px 7px; border-radius: 999px; font-size: 10.5px; font-weight: 700; }
  .b-good { background: #CCFBF1; color: #0F766E; }
  .b-warn { background: #FEF3C7; color: #B45309; }
  .b-bad { background: #FEE2E2; color: #B91C1C; }

  /* Compact Table */
  table { width: 100%; border-collapse: collapse; font-size: 11.8px; }
  th { text-align: left; padding: 6px 7px; background: #F8FAFC; color: #334155; font-weight: 700; border-bottom: 2px solid var(--border); position: sticky; top: 0; z-index: 2; }
  td { padding: 6px 7px; border-bottom: 1px solid #F1F5F9; }
  .num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .row-alert td { background: #FEF2F2 !important; }
  .databar-cell { position: relative; min-width: 95px; }
  .databar-bg { position: absolute; left: 3px; top: 50%; transform: translateY(-50%); height: 16px; background: rgba(30,58,138,0.14); border-radius: 4px; }
  .databar-val { position: relative; z-index: 1; font-weight: 700; }

  .ai-callout {
    margin-top: 8px;
    background: #FEF2F2;
    border: 1px solid #FECACA;
    border-radius: 8px;
    padding: 8px 10px;
    font-size: 11.5px;
    color: #991B1B;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }
  .ai-callout button {
    background: #DC2626;
    color: #fff;
    border: none;
    border-radius: 6px;
    padding: 4px 9px;
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
    white-space: nowrap;
  }

  /* Tooltip */
  .floating-tooltip {
    position: fixed;
    pointer-events: none;
    background: #0F172A;
    color: #F8FAFC;
    padding: 9px 12px;
    border-radius: 8px;
    font-size: 11.5px;
    box-shadow: 0 10px 25px rgba(15,23,42,0.35);
    z-index: 250;
    display: none;
    min-width: 215px;
    border: 1px solid #334155;
  }
  .tt-title { font-weight: 700; color: #93C5FD; margin-bottom: 5px; border-bottom: 1px solid #334155; padding-bottom: 3px; }
  .tt-row { display: flex; justify-content: space-between; gap: 14px; margin: 2px 0; }

  /* Secondary Pages Scroll Container */
  .scroll-page { flex: 1; overflow-y: auto; padding: 2px 8px 24px 2px; }
  .exec-banner {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin-bottom: 14px;
  }
  @media (max-width: 980px) { .exec-banner { grid-template-columns: 1fr; } }
  .exec-box {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-top: 4px solid var(--navy);
    border-radius: 10px;
    padding: 13px 15px;
    font-size: 13px;
    line-height: 1.55;
    box-shadow: 0 2px 5px rgba(15,23,42,0.04);
  }
  .exec-box.good-b { border-top-color: var(--teal); }
  .exec-box.bad-b { border-top-color: var(--red); }
  .exec-box.warn-b { border-top-color: var(--amber); }
  .exec-box h4 { font-size: 12.5px; text-transform: uppercase; letter-spacing: 0.3px; margin-bottom: 6px; }

  .toc-bar {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 9px 14px;
    margin-bottom: 16px;
    font-size: 12.5px;
  }
  .toc-link {
    background: #F1F5F9;
    color: var(--navy);
    text-decoration: none;
    padding: 4px 10px;
    border-radius: 6px;
    font-weight: 700;
    cursor: pointer;
    border: none;
    font-size: 12px;
  }
  .toc-link:hover { background: var(--navy); color: #fff; }

  .ins-card {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-left: 5px solid var(--navy);
    border-radius: 12px;
    padding: 18px 22px;
    margin-bottom: 18px;
    box-shadow: 0 2px 8px rgba(15,23,42,0.05);
  }
  .ins-card.alert { border-left-color: var(--red); }
  .ins-card.warn { border-left-color: var(--amber); }
  .ins-head {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 10px;
  }
  .ins-title-lg { font-size: 16.5px; font-weight: 800; color: var(--text); line-height: 1.35; }
  .tldr-strip {
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    color: #1E3A8A;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 13.5px;
    line-height: 1.5;
    margin-bottom: 14px;
  }
  .ins-card.alert .tldr-strip { background: #FEF2F2; border-color: #FECACA; color: #991B1B; }
  .ins-card.warn .tldr-strip { background: #FFFBEB; border-color: #FDE68A; color: #92400E; }

  .ins-section { margin-bottom: 14px; }
  .ins-sec-title {
    font-size: 12px;
    font-weight: 800;
    color: var(--navy);
    text-transform: uppercase;
    letter-spacing: 0.35px;
    margin-bottom: 6px;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .ins-body-text { font-size: 13.3px; color: #1E293B; line-height: 1.6; }
  .ins-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px; }
  @media (max-width: 920px) { .ins-grid { grid-template-columns: 1fr; } }
  .ins-box {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 9px;
    padding: 12px 14px;
    font-size: 13px;
    line-height: 1.58;
  }
  .ins-box.ev-box { background: #F0FDFA; border-color: #99F6E4; }
  .ins-box.hy-box { background: #FFFBEB; border-color: #FDE68A; }
  .ins-box.dec-box { background: #EFF6FF; border-color: #BFDBFE; }
  .ins-box b.box-hdr { color: var(--navy); font-size: 11.5px; text-transform: uppercase; display: block; margin-bottom: 5px; letter-spacing: 0.3px; }
  .ins-mini-table { width: 100%; border-collapse: collapse; font-size: 12.5px; margin-top: 8px; background: #fff; border: 1px solid #E2E8F0; border-radius: 8px; overflow: hidden; }
  .ins-mini-table th { background: #F1F5F9; padding: 7px 10px; font-size: 12px; position: static; }
  .ins-mini-table td { padding: 7px 10px; border-bottom: 1px solid #F1F5F9; }
  .qa-strip {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    padding-top: 12px;
    margin-top: 12px;
    border-top: 1px dashed #CBD5E1;
  }
  .qa-checks { display: flex; flex-wrap: wrap; gap: 6px; font-size: 11.5px; }
  .qa-item { background: #DCFCE7; color: #166534; padding: 2px 8px; border-radius: 999px; font-weight: 700; }
  .jump-btn {
    background: var(--navy);
    color: #fff;
    border: none;
    border-radius: 7px;
    padding: 7px 13px;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    white-space: nowrap;
  }
  .jump-btn:hover { background: #172554; }
  .tag-ev { background: #0D9488; color: #fff; padding: 2px 7px; border-radius: 4px; font-size: 11px; font-weight: 700; }
  .tag-hy { background: #D97706; color: #fff; padding: 2px 7px; border-radius: 4px; font-size: 11px; font-weight: 700; }
  .tag-lvl { background: #1E3A8A; color: #fff; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 700; }
  .copy-btn { background: var(--teal); color: #fff; border: none; padding: 7px 12px; border-radius: 7px; font-size: 12px; font-weight: 700; cursor: pointer; }
  .prompt-box { background: #0F172A; color: #E2E8F0; border-radius: 8px; padding: 12px; font-family: Consolas, monospace; font-size: 11.5px; white-space: pre-wrap; max-height: 220px; overflow-y: auto; margin-top: 8px; }

  .funnel-step { display: flex; align-items: center; gap: 12px; margin-bottom: 10px; }
  .funnel-lbl { width: 220px; font-size: 12.5px; font-weight: 700; }
  .funnel-track { flex: 1; height: 28px; background: #E2E8F0; border-radius: 7px; overflow: hidden; }
  .funnel-bar { height: 100%; display: flex; align-items: center; padding-left: 10px; color: #fff; font-weight: 700; font-size: 12px; border-radius: 7px; }

  .guide-step { background: #fff; border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; margin-bottom: 10px; }
  .guide-step h4 { color: var(--navy); font-size: 13.5px; margin-bottom: 6px; }
  .guide-step li { margin-left: 18px; font-size: 12.5px; margin-bottom: 4px; color: #334155; }
</style>
</head>
<body>

<div class="floating-tooltip" id="tooltip"></div>

<!-- Collapsible Filter Drawer (Bookmark Show/Hide Slicer Pattern) -->
<div class="filter-drawer" id="filterDrawer">
  <div class="fd-head">
    <div class="fd-title">⚙️ Bộ lọc (Collapsible Slicers)</div>
    <button class="fd-close" onclick="toggleFilter(false)">✕</button>
  </div>
  <div class="fd-group">
    <label>Năm phân tích</label>
    <div class="fd-pills">
      <button class="pill-btn active" id="f-yr-2026" onclick="setYear(2026)">2026 (YTD)</button>
      <button class="pill-btn" id="f-yr-2025" onclick="setYear(2025)">2025 (Cả năm)</button>
    </div>
  </div>
  <div class="fd-group">
    <label>Kỳ đối chiếu Cửa hàng POS</label>
    <div class="fd-pills">
      <button class="pill-btn active" id="f-h2" onclick="setHalf('H2_2026')">H2 2026 (Cảnh báo)</button>
      <button class="pill-btn" id="f-h1" onclick="setHalf('H1_2026')">H1 2026 (Baseline)</button>
    </div>
  </div>
  <div class="fd-group">
    <label>Field Parameter Ngành hàng</label>
    <div class="fd-pills" id="drawerFpBtns">
      <button class="pill-btn active" onclick="setCatMetric('net_revenue_vnd')">Doanh thu</button>
      <button class="pill-btn" onclick="setCatMetric('gross_profit_vnd')">Lợi nhuận gộp</button>
      <button class="pill-btn" onclick="setCatMetric('gross_margin_pct')">Biên gộp %</button>
      <button class="pill-btn" onclick="setCatMetric('aov_vnd')">AOV</button>
    </div>
  </div>
  <div class="fd-tip">
    💡 <b>Kỹ thuật Power BI (Maz The Analyst):</b> Ngăn lọc trượt này được tạo bằng <b>Selection Pane + Bookmarks</b> (<code>Show_Filter</code> / <code>Hide_Filter</code>) và <b>bỏ tick mục Data</b> để đóng/mở mà không làm reset bộ lọc đang chọn!
  </div>
</div>

<div class="app-shell">
  <!-- LEFT SIDEBAR RAIL -->
  <aside class="sidebar" id="sidebar">
    <div class="sb-logo">
      <span class="sb-logo-text">VN Sales BI</span>
      <button class="sb-toggle" onclick="toggleSidebar()" title="Thu gọn / Mở rộng Sidebar">☰</button>
    </div>
    <nav class="sb-nav">
      <button class="sb-btn active" id="nav-dash" onclick="switchPage('dash', this)">
        <span class="sb-icon">📊</span><span class="sb-label">Dashboard 3 Tầng</span>
      </button>
      <button class="sb-btn" id="nav-insights" onclick="switchPage('insights', this)">
        <span class="sb-icon">🤖</span><span class="sb-label">AI Insight &amp; QA</span>
      </button>
      <button class="sb-btn" id="nav-dq" onclick="switchPage('dq', this)">
        <span class="sb-icon">🛡️</span><span class="sb-label">Chất lượng Dữ liệu</span>
      </button>
      <button class="sb-btn" id="nav-guide" onclick="switchPage('guide', this)">
        <span class="sb-icon">🛠️</span><span class="sb-label">Cách làm Bookmarks</span>
      </button>
    </nav>
    <div class="sb-footer" id="sbFooter">PostgreSQL 18<br/>sales_vn_dwh.mart</div>
  </aside>

  <!-- MAIN 16:9 VIEWPORT -->
  <main class="main-area">
    <header class="top-header">
      <div class="th-left">
        <span class="th-title" id="headerTitle">VN Omnichannel Sales Command Center</span>
        <span class="th-pill">16:9 Không cuộn · Bookmarks UI</span>
      </div>
      <div class="th-right">
        <span class="active-filter-chip" id="filterStatus">Năm: 2026 YTD · POS: H2 2026</span>
        <button class="filter-trigger" onclick="toggleFilter(true)">⚙️ Bộ lọc</button>
      </div>
    </header>

    <!-- ========== PAGE 1: COMPACT 16:9 3-TIER DASHBOARD ========== -->
    <section id="page-dash" class="page active">
      <!-- TIER 1: 5 KPI CARDS -->
      <div class="kpi-row" id="kpiRow"></div>

      <!-- TIER 1/2 (LEFT) + TIER 3 (RIGHT) -->
      <div class="dash-body">
        <div class="left-col">
          <!-- LEFT TOP: BOOKMARK SWITCHER [Xu hướng Tháng | Ngành hàng] -->
          <div class="panel">
            <div class="panel-head">
              <div class="panel-title">
                <span class="tier-chip" id="ltTierChip">TẦNG 1</span>
                <span id="ltTitle">Xu hướng Doanh thu vs Mục tiêu &amp; Biên đóng góp %</span>
              </div>
              <div class="bm-group">
                <button class="bm-btn active" id="bm-trend" onclick="setLeftTopView('trend')">📈 Xu hướng Tháng</button>
                <button class="bm-btn" id="bm-cat" onclick="setLeftTopView('cat')">🏷️ Ngành hàng (Field Param)</button>
              </div>
            </div>
            <div class="panel-content" id="leftTopContent"></div>
          </div>

          <!-- LEFT BOTTOM: TIER 2 — 4 CHANNELS WITH REPORT PAGE TOOLTIP -->
          <div class="panel">
            <div class="panel-head">
              <div class="panel-title">
                <span class="tier-chip">TẦNG 2</span>
                <span>Hiệu suất 4 Kênh bán hàng (Rê chuột xem Report Page Tooltip)</span>
              </div>
              <span style="font-size:11px;color:var(--red);font-weight:700;">⚠️ TikTok Shop biên 0,69%</span>
            </div>
            <div class="panel-content" id="channelContent"></div>
          </div>
        </div>

        <!-- RIGHT COLUMN: TIER 3 — BOOKMARK SWITCHER [Cửa hàng POS | Top SKU | Mùa vụ] -->
        <div class="right-col">
          <div class="panel" style="flex:1;">
            <div class="panel-head">
              <div class="panel-title">
                <span class="tier-chip">TẦNG 3</span>
                <span id="rtTitle">Cảnh báo Cửa hàng POS</span>
              </div>
              <div class="bm-group">
                <button class="bm-btn active" id="bm-store" onclick="setRightView('store')">🏪 Cửa hàng POS 🔴</button>
                <button class="bm-btn" id="bm-sku" onclick="setRightView('sku')">📦 Top SKU</button>
                <button class="bm-btn" id="bm-season" onclick="setRightView('season')">📅 Ngày đôi</button>
              </div>
            </div>
            <div class="panel-content" id="rightContent"></div>
            <div class="ai-callout">
              <span><b>🤖 AI Phát hiện (INS-003):</b> ST04 Đà Nẵng (-10,8%) &amp; ST07 Cần Thơ (-10,8%) lỗ gộp -532 Tr trong H2/2026 do chiết khấu 35%.</span>
              <button onclick="switchPage('insights', document.getElementById('nav-insights'))">Xem QA &amp; Action →</button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ========== PAGE 2: AI INSIGHTS & QA ========== -->
    <section id="page-insights" class="page">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-shrink:0;">
        <span style="font-size:13px;font-weight:700;color:#334155;">4 Insight đã qua Data Validation, Materiality &amp; QA Checklist (từ <code>ai_mart_analysis.json</code>)</span>
        <button class="copy-btn" onclick="copyAIPrompt()">📋 Copy Prompt + JSON gửi AI</button>
      </div>
      <div class="scroll-page" id="insightsScroll"></div>
    </section>

    <!-- ========== PAGE 3: DATA QUALITY FUNNEL ========== -->
    <section id="page-dq" class="page">
      <div class="scroll-page" id="dqScroll"></div>
    </section>

    <!-- ========== PAGE 4: HOW TO BUILD BOOKMARKS IN POWER BI ========== -->
    <section id="page-guide" class="page">
      <div class="scroll-page">
        <div class="guide-step">
          <h4>1. Thiết lập khung 16:9 chuẩn (Không cuộn trang)</h4>
          <ul>
            <li>Giữ mặc định Power BI Canvas <b>16:9 (1280×720)</b> hoặc chỉnh <b>1600×900</b> trong <b>Format page → Canvas settings</b>.</li>
            <li>Import file màu [vn_sales_theme.json] qua <b>View → Themes → Browse for themes</b>.</li>
            <li>Đặt 1 thanh hình chữ nhật tối màu (`#0F172A`) bên trái rộng ~65px–180px làm <b>Sidebar điều hướng</b> chứa nút chuyển trang (Page Navigator) và nút <b>⚙️ Bộ lọc</b>.</li>
          </ul>
        </div>
        <div class="guide-step">
          <h4>2. Tạo nút Bookmark chuyển góc nhìn trong cùng 1 khung (như cột phải Tầng 3)</h4>
          <ul>
            <li>Đặt chồng 3 bảng/visual vào cùng 1 vị trí ở cột phải: <code>Tbl_CuaHang_POS</code>, <code>Tbl_Top_SKU</code>, <code>Chart_MuaVu</code>.</li>
            <li>Mở <b>View → Selection</b> và <b>View → Bookmarks</b>.</li>
            <li>Ẩn 2 visual, chỉ hiện <code>Tbl_CuaHang_POS</code> → bấm <b>Add Bookmark</b> tên <code>BM_CuaHang</code> → chuột phải vào Bookmark chọn <b>BỎ TICK "Data"</b> (rất quan trọng để không làm mất bộ lọc Năm/Kênh đang chọn!).</li>
            <li>Lặp lại cho <code>BM_TopSKU</code> và <code>BM_MuaVu</code> → chọn 3 Bookmark này chuột phải <b>Group</b> thành <code>Grp_Tang3</code>.</li>
            <li>Vào <b>Insert → Buttons → Navigator → Bookmark navigator</b> → chọn Bookmarks = <code>Grp_Tang3</code> → Power BI tự tạo đúng thanh nút bấm chuyển qua lại mượt như trang web này!</li>
          </ul>
        </div>
        <div class="guide-step">
          <h4>3. Tạo Ngăn Bộ lọc trượt (Collapsible Filter Sidebar)</h4>
          <ul>
            <li>Vẽ 1 khung chữ nhật trắng bên phải chứa các Slicer (Năm, Tháng, Kênh, Khu vực) + 1 nút đóng `✕` → gom tất cả thành 1 Group tên <code>Filter_Drawer</code> trong Selection Pane.</li>
            <li>Tạo 2 Bookmark: <code>Show_Filter</code> (hiện group) và <code>Hide_Filter</code> (ẩn group) — nhớ <b>BỎ TICK "Data"</b> ở cả 2 Bookmark!</li>
            <li>Gắn Action → Bookmark cho nút <b>⚙️ Bộ lọc</b> (`Show_Filter`) và nút <b>✕</b> (`Hide_Filter`).</li>
          </ul>
        </div>
      </div>
    </section>
  </main>
</div>

<script>
const DATA = __DATA_PAYLOAD__;

let currentYear = 2026;
let currentHalf = 'H2_2026';
let currentCatMetric = 'net_revenue_vnd';
let leftTopView = 'trend';
let rightView = 'store';

const fmtTy = (v) => (Number(v) / 1e9).toLocaleString('vi-VN', { minimumFractionDigits: 1, maximumFractionDigits: 2 }) + ' Tỷ';
const fmtTr = (v) => (Number(v) / 1e6).toLocaleString('vi-VN', { minimumFractionDigits: 0, maximumFractionDigits: 1 }) + ' Tr';
const fmtVnd = (v) => Number(v).toLocaleString('vi-VN') + ' ₫';
const fmtInt = (v) => Number(v).toLocaleString('vi-VN');
const fmtPct = (v) => Number(v).toLocaleString('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + '%';

function toggleSidebar() {
  document.getElementById('sidebar').classList.toggle('collapsed');
}
function toggleFilter(open) {
  document.getElementById('filterDrawer').classList.toggle('open', open);
}
function switchPage(id, btn) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.sb-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('page-' + id).classList.add('active');
  if (btn) btn.classList.add('active');
  const titles = {
    dash: 'VN Omnichannel Sales Command Center',
    insights: 'AI Tư vấn Insight & QA Traceability',
    dq: 'Sức khỏe Dữ liệu (Raw → Staging → Mart)',
    guide: 'Hướng dẫn dựng Sidebar & Bookmarks trên Power BI Desktop'
  };
  document.getElementById('headerTitle').textContent = titles[id];
}

function updateFilterChip() {
  document.getElementById('filterStatus').textContent =
    `Năm: ${currentYear === 2026 ? '2026 YTD' : '2025'} · POS: ${currentHalf.replace('_', ' ')}`;
}
function setYear(yr) {
  currentYear = yr;
  document.getElementById('f-yr-2026').classList.toggle('active', yr === 2026);
  document.getElementById('f-yr-2025').classList.toggle('active', yr === 2025);
  updateFilterChip();
  renderKPIs();
  renderLeftTop();
  renderChannels();
}
function setHalf(half) {
  currentHalf = half;
  document.getElementById('f-h2').classList.toggle('active', half === 'H2_2026');
  document.getElementById('f-h1').classList.toggle('active', half === 'H1_2026');
  updateFilterChip();
  if (rightView === 'store') renderRight();
}
function setCatMetric(m) {
  currentCatMetric = m;
  document.querySelectorAll('#drawerFpBtns .pill-btn').forEach(b => {
    b.classList.toggle('active', b.getAttribute('onclick').includes(m));
  });
  if (leftTopView === 'cat') renderLeftTop();
}
function setLeftTopView(v) {
  leftTopView = v;
  document.getElementById('bm-trend').classList.toggle('active', v === 'trend');
  document.getElementById('bm-cat').classList.toggle('active', v === 'cat');
  document.getElementById('ltTierChip').textContent = v === 'trend' ? 'TẦNG 1' : 'TẦNG 2';
  document.getElementById('ltTitle').textContent = v === 'trend'
    ? 'Xu hướng Doanh thu vs Mục tiêu & Biên đóng góp %'
    : 'Ngành hàng (Field Parameters — Bấm đổi chỉ số)';
  renderLeftTop();
}
function setRightView(v) {
  rightView = v;
  ['store', 'sku', 'season'].forEach(k => document.getElementById('bm-' + k).classList.toggle('active', k === v));
  const titles = {
    store: `Cửa hàng POS (${currentHalf.replace('_',' ')}) — Cảnh báo Lỗ gộp`,
    sku: 'Top 12 SKU Chủ lực 2026 (Pareto 92,1%)',
    season: 'Hiệu ứng Mùa vụ 2026 (Ngày đôi vs Ngày thường)'
  };
  document.getElementById('rtTitle').textContent = titles[v];
  renderRight();
}

function showTooltip(evt, html) {
  const tt = document.getElementById('tooltip');
  tt.innerHTML = html;
  tt.style.display = 'block';
  tt.style.left = Math.min(evt.clientX + 12, window.innerWidth - 250) + 'px';
  tt.style.top = Math.min(evt.clientY + 12, window.innerHeight - 150) + 'px';
}
function hideTooltip() { document.getElementById('tooltip').style.display = 'none'; }

function renderKPIs() {
  const y = DATA.yearly_summary.find(r => r.year === currentYear);
  const y25 = DATA.yearly_summary.find(r => r.year === 2025);
  const tgtPct = y.net_revenue_vnd / y.target_revenue_vnd * 100;
  const cmPct = y.contribution_profit_vnd / y.net_revenue_vnd * 100;
  const cm25 = y25.contribution_profit_vnd / y25.net_revenue_vnd * 100;
  const cancelPct = y.cancel_return_orders / y.total_orders * 100;
  const cancel25 = y25.cancel_return_orders / y25.total_orders * 100;

  const cards = [
    { lbl: 'Doanh thu thuần', val: fmtTy(y.net_revenue_vnd), sub: `GMV: ${fmtTy(y.gmv_vnd)} · ${fmtInt(y.completed_orders)} đơn`, cls: 'good', top: 'good-top' },
    { lbl: 'Đạt Mục tiêu', val: fmtPct(tgtPct), sub: `Target: ${fmtTy(y.target_revenue_vnd)}` + (currentYear===2026?' (thiếu T12)':''), cls: tgtPct>=85?'good':'warn', top: '' },
    { lbl: 'Lợi nhuận đóng góp', val: fmtTy(y.contribution_profit_vnd), sub: currentYear===2026 ? `▼ ${((y.contribution_profit_vnd-y25.contribution_profit_vnd)/y25.contribution_profit_vnd*100).toFixed(1)}% vs 2025` : `LN Gộp: ${fmtTy(y.gross_profit_vnd)}`, cls: currentYear===2026?'bad':'good', top: currentYear===2026?'alert':'good-top' },
    { lbl: 'Biên đóng góp %', val: fmtPct(cmPct), sub: currentYear===2026 ? `▼ ${(cmPct-cm25).toFixed(2)} đ% vs 2025 (${fmtPct(cm25)})` : `Baseline năm 2025`, cls: cmPct<14?'bad':'good', top: cmPct<14?'alert':'good-top' },
    { lbl: 'Tỷ lệ Hủy & Hoàn', val: fmtPct(cancelPct), sub: currentYear===2026 ? `▲ +${(cancelPct-cancel25).toFixed(2)} đ% (${fmtInt(y.cancel_return_orders)} đơn)` : `${fmtInt(y.cancel_return_orders)} đơn hủy/hoàn`, cls: cancelPct>=9?'bad':'warn', top: cancelPct>=9?'alert':'' }
  ];
  document.getElementById('kpiRow').innerHTML = cards.map(c => `
    <div class="kpi-card ${c.top}">
      <div class="kpi-lbl">${c.lbl}</div>
      <div class="kpi-val">${c.val}</div>
      <div class="kpi-sub ${c.cls}">${c.sub}</div>
    </div>
  `).join('');
}

function renderLeftTop() {
  const el = document.getElementById('leftTopContent');
  if (leftTopView === 'trend') {
    const rows = DATA.monthly_trend.filter(r => r.year === currentYear && r.year_month !== '2026-12');
    const W = 680, H = 205, padL = 42, padR = 38, padT = 16, padB = 26;
    const plotW = W - padL - padR, plotH = H - padT - padB;
    const maxRev = Math.max(...rows.map(r => Math.max(r.net_revenue_vnd, r.target_revenue_vnd || 0))) * 1.12;
    const maxMargin = 24;
    const stepX = plotW / rows.length, barW = Math.min(34, stepX * 0.56);
    let bars = '', tgtPts = [], mPts = [], dots = '', xLbls = '', grid = '';
    for (let i = 0; i <= 3; i++) {
      const y = padT + plotH * (1 - i / 3);
      grid += `<line x1="${padL}" y1="${y}" x2="${W-padR}" y2="${y}" stroke="#E2E8F0"/>`;
      grid += `<text x="${padL-6}" y="${y+3}" text-anchor="end" font-size="10" fill="#64748B">${(maxRev*i/3/1e9).toFixed(0)}T</text>`;
      grid += `<text x="${W-padR+5}" y="${y+3}" font-size="10" fill="#0D9488">${(maxMargin*i/3).toFixed(0)}%</text>`;
    }
    rows.forEach((r, i) => {
      const cx = padL + stepX * i + stepX / 2;
      const h = (r.net_revenue_vnd / maxRev) * plotH;
      const y = padT + plotH - h;
      const ty = padT + plotH - ((r.target_revenue_vnd || 0) / maxRev) * plotH;
      const my = padT + plotH - (Math.max(0, r.contribution_margin_pct) / maxMargin) * plotH;
      tgtPts.push(`${cx},${ty}`); mPts.push(`${cx},${my}`);
      const tt = `<div class='tt-title'>Tháng ${r.year_month}</div>
        <div class='tt-row'><span>Doanh thu:</span><b>${fmtTy(r.net_revenue_vnd)}</b></div>
        <div class='tt-row'><span>Mục tiêu:</span><b>${fmtTy(r.target_revenue_vnd)}</b></div>
        <div class='tt-row'><span>Biên ĐG:</span><b style='color:#5EEAD4'>${fmtPct(r.contribution_margin_pct)}</b></div>`.replace(/"/g,'&quot;');
      const low = r.contribution_margin_pct < 12.5;
      bars += `<rect x="${cx-barW/2}" y="${y}" width="${barW}" height="${h}" rx="3" fill="${low?'#3B82F6':'#1E3A8A'}" style="cursor:pointer" onmousemove="showTooltip(event, \`${tt}\`)" onmouseleave="hideTooltip()"/>`;
      dots += `<circle cx="${cx}" cy="${my}" r="4" fill="${low?'#DC2626':'#0D9488'}" stroke="#fff" stroke-width="1.5" style="cursor:pointer" onmousemove="showTooltip(event, \`${tt}\`)" onmouseleave="hideTooltip()"/>`;
      xLbls += `<text x="${cx}" y="${H-8}" text-anchor="middle" font-size="10" fill="#475569" font-weight="600">T${r.year_month.slice(5)}</text>`;
    });
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:100%;max-height:225px;">
      ${grid}${bars}
      <polyline points="${tgtPts.join(' ')}" fill="none" stroke="#64748B" stroke-width="1.8" stroke-dasharray="5,3"/>
      <polyline points="${mPts.join(' ')}" fill="none" stroke="#0D9488" stroke-width="2.2"/>
      ${dots}${xLbls}
    </svg>`;
  } else {
    const rows = DATA.category_by_year.filter(r => r.year === currentYear).slice().sort((a,b) => b[currentCatMetric] - a[currentCatMetric]);
    const maxV = Math.max(...rows.map(r => r[currentCatMetric]));
    const fVal = (v) => (currentCatMetric==='net_revenue_vnd'||currentCatMetric==='gross_profit_vnd') ? fmtTy(v) : (currentCatMetric==='gross_margin_pct'?fmtPct(v):fmtVnd(v));
    const colors = ['#1E3A8A','#0D9488','#0284C7','#6366F1','#D97706','#64748B'];
    const fpBar = `<div style="display:flex;gap:5px;margin-bottom:9px;flex-wrap:wrap;">
      ${[['net_revenue_vnd','Doanh thu'],['gross_profit_vnd','LN gộp'],['gross_margin_pct','Biên gộp %'],['aov_vnd','AOV']].map(([k,l]) =>
        `<button class="pill-btn ${currentCatMetric===k?'active':''}" onclick="setCatMetric('${k}')">${l}</button>`
      ).join('')}
    </div>`;
    el.innerHTML = fpBar + rows.map((r, i) => `
      <div class="hbar-row">
        <div class="hbar-top"><span>${r.category}</span><span>${fVal(r[currentCatMetric])}</span></div>
        <div class="hbar-track"><div class="hbar-fill" style="width:${(r[currentCatMetric]/maxV*100).toFixed(1)}%;background:${colors[i%colors.length]};"></div></div>
      </div>
    `).join('');
  }
}

function renderChannels() {
  const rows = DATA.channel_by_year.filter(r => r.year === currentYear).sort((a,b) => b.net_revenue_vnd - a.net_revenue_vnd);
  const maxR = Math.max(...rows.map(r => r.net_revenue_vnd));
  document.getElementById('channelContent').innerHTML = rows.map(r => {
    const w = (r.net_revenue_vnd / maxR * 100).toFixed(1);
    const mCls = r.contribution_margin_pct < 5 ? 'b-bad' : (r.contribution_margin_pct < 15 ? 'b-warn' : 'b-good');
    const cCls = r.cancel_return_rate_pct >= 15 ? 'b-bad' : (r.cancel_return_rate_pct >= 8 ? 'b-warn' : 'b-good');
    const col = r.channel === 'TikTok Shop' ? '#DC2626' : (r.channel === 'Shopee' ? '#F59E0B' : '#1E3A8A');
    const tt = `<div class='tt-title'>Report Page Tooltip — ${r.channel}</div>
      <div class='tt-row'><span>Doanh thu thuần:</span><b>${fmtTy(r.net_revenue_vnd)}</b></div>
      <div class='tt-row'><span>LN đóng góp:</span><b>${fmtTy(r.contribution_profit_vnd)} (${fmtPct(r.contribution_margin_pct)})</b></div>
      <div class='tt-row'><span>Hủy &amp; Hoàn:</span><b style='color:${r.cancel_return_rate_pct>=15?'#FCA5A5':'#86EFAC'}'>${fmtPct(r.cancel_return_rate_pct)}</b></div>
      <div class='tt-row'><span>Chiết khấu / Phí sàn:</span><b>${fmtPct(r.discount_rate_pct)} / ${fmtPct(r.platform_fee_pct)}</b></div>
      <div class='tt-row'><span>AOV:</span><b>${fmtVnd(r.aov_vnd)}</b></div>`.replace(/"/g,'&quot;');
    return `
      <div class="ch-row" onmousemove="showTooltip(event, \`${tt}\`)" onmouseleave="hideTooltip()">
        <div class="ch-top">
          <b>${r.channel} <span style="font-weight:400;color:#64748B;">(${fmtInt(r.total_orders)} đơn)</span></b>
          <div style="display:flex;gap:6px;align-items:center;">
            <b>${fmtTy(r.net_revenue_vnd)}</b>
            <span class="badge ${mCls}">Biên: ${fmtPct(r.contribution_margin_pct)}</span>
            <span class="badge ${cCls}">Hoàn: ${fmtPct(r.cancel_return_rate_pct)}</span>
          </div>
        </div>
        <div class="hbar-track"><div class="hbar-fill" style="width:${w}%;background:${col};"></div></div>
      </div>
    `;
  }).join('');
}

function renderRight() {
  const el = document.getElementById('rightContent');
  if (rightView === 'store') {
    const rows = DATA.pos_store_h1_vs_h2_2026.filter(r => r.half_year === currentHalf).sort((a,b) => a.gross_margin_pct - b.gross_margin_pct);
    const toggleHtml = `<div style="display:flex;gap:6px;margin-bottom:8px;">
      <button class="pill-btn ${currentHalf==='H2_2026'?'active':''}" onclick="setHalf('H2_2026')">H2 2026 (Cảnh báo 🔴)</button>
      <button class="pill-btn ${currentHalf==='H1_2026'?'active':''}" onclick="setHalf('H1_2026')">H1 2026 (Baseline)</button>
    </div>`;
    el.innerHTML = toggleHtml + `<table>
      <thead><tr><th>Cửa hàng</th><th>Tỉnh</th><th class="num">Doanh thu</th><th class="num">Chiết khấu</th><th class="num">Biên gộp</th></tr></thead>
      <tbody>${rows.map(r => {
        const alert = r.gross_margin_pct < 10 || r.discount_rate_pct > 10;
        return `<tr class="${alert?'row-alert':''}">
          <td><b>${alert?'🔴 ':''}${r.store_id}</b> ${r.store_name.replace('Cửa hàng ','CH ')}</td>
          <td>${r.province}</td>
          <td class="num"><b>${fmtTy(r.net_revenue_vnd)}</b></td>
          <td class="num"><span class="badge ${r.discount_rate_pct>10?'b-bad':'b-good'}">${fmtPct(r.discount_rate_pct)}</span></td>
          <td class="num"><span class="badge ${r.gross_margin_pct<0?'b-bad':'b-good'}">${fmtPct(r.gross_margin_pct)}</span></td>
        </tr>`;
      }).join('')}</tbody>
    </table>`;
  } else if (rightView === 'sku') {
    const rows = DATA.top_skus_2026;
    const maxR = Math.max(...rows.map(r => r.net_revenue_vnd));
    el.innerHTML = `<table>
      <thead><tr><th>#</th><th>SKU / Sản phẩm</th><th class="num">Doanh thu 2026</th><th class="num">Biên gộp</th></tr></thead>
      <tbody>${rows.map((r,i) => `<tr>
        <td><b>${i+1}</b></td>
        <td><b>${r.sku_id}</b> · ${r.product_name}${r.is_cost_imputed?' <span class="badge b-warn">Nội suy</span>':''}<div style="font-size:10.5px;color:#64748B;">${r.category}</div></td>
        <td class="num databar-cell"><div class="databar-bg" style="width:${(r.net_revenue_vnd/maxR*90).toFixed(0)}%;"></div><span class="databar-val">${fmtTy(r.net_revenue_vnd)}</span></td>
        <td class="num"><span class="badge ${r.gross_margin_pct<15?'b-warn':'b-good'}">${fmtPct(r.gross_margin_pct)}</span></td>
      </tr>`).join('')}</tbody>
    </table>`;
  } else {
    const rows = DATA.seasonality_2026;
    const maxR = Math.max(...rows.map(r => r.avg_daily_rev_trieu_vnd));
    const q1 = DATA.pareto_quintiles.find(q => q.rev_quintile === 1);
    el.innerHTML = `<div style="font-size:12px;color:#475569;margin-bottom:10px;">Doanh thu thuần trung bình mỗi ngày trong năm 2026 (01/01–30/11):</div>` +
      rows.map((r,i) => `
        <div class="hbar-row" style="margin-bottom:14px;">
          <div class="hbar-top">
            <span><b>${r.day_type}</b> (${r.num_days} ngày)</span>
            <span><b>${r.avg_daily_rev_trieu_vnd} Tr/ngày</b> (${r.avg_daily_orders} đơn/ngày)</span>
          </div>
          <div class="hbar-track" style="height:14px;"><div class="hbar-fill" style="width:${(r.avg_daily_rev_trieu_vnd/maxR*100).toFixed(1)}%;background:${i===0?'#DC2626':(i===1?'#1E3A8A':'#64748B')};"></div></div>
        </div>
      `).join('') +
      `<div style="margin-top:16px;padding:12px;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:8px;font-size:12px;">
        <b>📌 Tóm tắt Pareto SKU (INS-004):</b><br/>
        • Top 20% SKU (<b>${q1.sku_count}/450 SKU</b>) chiếm <b>${fmtPct(q1.rev_share_pct)}</b> doanh thu thuần &amp; <b>${fmtPct(q1.gp_share_pct)}</b> lợi nhuận gộp.<br/>
        • Ngày đôi tăng <b>+71,5%</b> tải đơn so với ngày thường → cần chốt tồn kho Top 90 SKU trước 12/12 &amp; Tết!
      </div>`;
  }
}

function jumpToDashboard(ltView, rtView, halfOpt) {
  switchPage('dash', document.getElementById('nav-dash'));
  setYear(2026);
  if (ltView) setLeftTopView(ltView);
  if (halfOpt) setHalf(halfOpt);
  if (rtView) setRightView(rtView);
}

function scrollToInsight(id) {
  const el = document.getElementById(id);
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function renderInsightsPage() {
  const y25 = DATA.yearly_summary.find(r => r.year === 2025);
  const y26 = DATA.yearly_summary.find(r => r.year === 2026);
  const ch26 = DATA.channel_by_year.filter(r => r.year === 2026).slice().sort((a,b) => b.net_revenue_vnd - a.net_revenue_vnd);
  const tt26 = ch26.find(r => r.channel === 'TikTok Shop');
  const pos26 = ch26.find(r => r.channel === 'POS');
  const web26 = ch26.find(r => r.channel === 'Website');
  const shp26 = ch26.find(r => r.channel === 'Shopee');

  const st04H1 = DATA.pos_store_h1_vs_h2_2026.find(r => r.store_id === 'ST04' && r.half_year === 'H1_2026');
  const st04H2 = DATA.pos_store_h1_vs_h2_2026.find(r => r.store_id === 'ST04' && r.half_year === 'H2_2026');
  const st07H1 = DATA.pos_store_h1_vs_h2_2026.find(r => r.store_id === 'ST07' && r.half_year === 'H1_2026');
  const st07H2 = DATA.pos_store_h1_vs_h2_2026.find(r => r.store_id === 'ST07' && r.half_year === 'H2_2026');
  const otherH2 = DATA.pos_store_h1_vs_h2_2026.filter(r => r.half_year === 'H2_2026' && r.store_id !== 'ST04' && r.store_id !== 'ST07');
  const otherAvgDisc = otherH2.reduce((s,r) => s + r.discount_rate_pct, 0) / otherH2.length;
  const otherAvgGM = otherH2.reduce((s,r) => s + r.gross_margin_pct, 0) / otherH2.length;

  const q1 = DATA.pareto_quintiles.find(r => r.rev_quintile === 1);
  const q45RevShare = DATA.pareto_quintiles.filter(r => r.rev_quintile >= 4).reduce((s,r) => s + r.rev_share_pct, 0);
  const dd = DATA.seasonality_2026.find(r => r.day_type.includes('Ngày đôi'));
  const we = DATA.seasonality_2026.find(r => r.day_type.includes('Cuối tuần'));
  const wd = DATA.seasonality_2026.find(r => r.day_type.includes('Ngày thường'));

  const cm25 = y25.contribution_profit_vnd / y25.net_revenue_vnd * 100;
  const cm26 = y26.contribution_profit_vnd / y26.net_revenue_vnd * 100;
  const cmGap = cm26 - cm25;
  const lostProfitApproxTy = Math.abs(cmGap) / 100 * y26.net_revenue_vnd / 1e9;
  const loss2StoresTr = (st04H2.gross_profit_vnd + st07H2.gross_profit_vnd) / 1e6;
  const maxDateStr = DATA.data_quality.max_order_date.slice(0, 10);

  const qaBadges = [
    '✓ Có Baseline', '✓ Có Cỡ mẫu (n)', '✓ Đúng Grain', '✓ Tách Evidence/Hypothesis',
    '✓ Đạt Materiality', '✓ Nêu Limitation', '✓ Action đúng mức bằng chứng', '✓ Có Decision Owner'
  ].map(t => `<span class="qa-item">${t}</span>`).join('');

  const execBanner = `
    <div class="exec-banner">
      <div class="exec-box good-b">
        <h4 style="color:var(--teal);">1. Tăng trưởng quy mô</h4>
        <b>GMV 2026 YTD (${fmtTy(y26.gmv_vnd)})</b> vượt cả năm 2025 (${fmtTy(y25.gmv_vnd)}). 5/7 cửa hàng POS &amp; Website giữ biên đóng góp rất khỏe (<b>${fmtPct(web26.contribution_margin_pct)} – ${fmtPct(otherAvgGM)}</b>).
      </div>
      <div class="exec-box bad-b">
        <h4 style="color:var(--red);">2. Hai điểm nóng cần xử lý ngay</h4>
        • <b>ST04 Đà Nẵng &amp; ST07 Cần Thơ:</b> chiết khấu ~35% (H2) gây <b>lỗ gộp ${loss2StoresTr.toFixed(1)}M</b>.<br/>
        • <b>TikTok Shop:</b> bán <b>${fmtTy(tt26.net_revenue_vnd)}</b> nhưng biên ĐG chỉ <b>${fmtPct(tt26.contribution_margin_pct)}</b> (${fmtTr(tt26.contribution_profit_vnd)}).
      </div>
      <div class="exec-box warn-b">
        <h4 style="color:var(--amber);">3. Lưu ý kiểm định cho Ban Giám đốc</h4>
        2026 mới đến <b>${maxDateStr}</b> (thiếu T12); chưa có <b>Chi phí Ads/KOL</b> &amp; <b>Tồn kho</b> → toàn bộ quyết định giữ thận trọng ở <b>Level 1–2</b>.
      </div>
    </div>
    <div class="toc-bar">
      <b style="color:var(--muted);">Báo cáo Ban Giám đốc (Executive Brief):</b>
      <button class="toc-link" onclick="scrollToInsight('card-INS-001')">INS-001 · Biên LN (-2.4 đ%)</button>
      <button class="toc-link" onclick="scrollToInsight('card-INS-002')">INS-002 · TikTok (0.7%)</button>
      <button class="toc-link" onclick="scrollToInsight('card-INS-003')">INS-003 · Lỗ POS (-532M)</button>
      <button class="toc-link" onclick="scrollToInsight('card-INS-004')">INS-004 · Pareto 92%</button>
      <button class="toc-link" onclick="scrollToInsight('card-ACTION-MATRIX')">🎯 Quyết định &amp; Owner</button>
    </div>
  `;

  const insCards = [
    {
      id: 'INS-001', rq: 'RQ1 · Tổng quan P&L', cls: 'warn',
      title: 'Bẫy tăng trưởng GMV: Bán nhiều hơn nhưng mất ~6,4 Tỷ biên lợi nhuận',
      tldr: `<b>Kết luận nhanh:</b> GMV 2026 YTD (<b>${fmtTy(y26.gmv_vnd)}</b>) vượt cả năm 2025, nhưng <b>Biên đóng góp giảm ${cmGap.toFixed(1)} đ%</b> (${fmtPct(cm25)} → ${fmtPct(cm26)}), tương đương thất thoát ~<b>${lostProfitApproxTy.toFixed(1)} Tỷ</b> lợi nhuận.`,
      analysis: 'Đối chiếu P&L 2025 (n=' + fmtInt(y25.total_orders) + ') vs 2026 YTD (n=' + fmtInt(y26.total_orders) + ' đơn).',
      dataHtml: `
        <table class="ins-mini-table">
          <thead><tr><th>Chỉ số chính</th><th class="num">2025 (Baseline)</th><th class="num">2026 (YTD)</th><th class="num">Biến động</th></tr></thead>
          <tbody>
            <tr><td>Tổng GMV</td><td class="num">${fmtTy(y25.gmv_vnd)}</td><td class="num"><b>${fmtTy(y26.gmv_vnd)}</b></td><td class="num good">▲ +${((y26.gmv_vnd/y25.gmv_vnd-1)*100).toFixed(1)}%</td></tr>
            <tr><td>Tổng Chiết khấu</td><td class="num">${fmtTy(y25.discount_vnd)}</td><td class="num bad"><b>${fmtTy(y26.discount_vnd)}</b></td><td class="num bad">▲ +${((y26.discount_vnd/y25.discount_vnd-1)*100).toFixed(1)}%</td></tr>
            <tr><td>Lợi nhuận đóng góp</td><td class="num">${fmtTy(y25.contribution_profit_vnd)}</td><td class="num bad"><b>${fmtTy(y26.contribution_profit_vnd)}</b></td><td class="num bad">▼ ${((y26.contribution_profit_vnd/y25.contribution_profit_vnd-1)*100).toFixed(1)}%</td></tr>
            <tr class="row-alert"><td><b>Biên lợi nhuận đóng góp %</b></td><td class="num"><b>${fmtPct(cm25)}</b></td><td class="num bad"><b>${fmtPct(cm26)}</b></td><td class="num bad"><b>▼ ${cmGap.toFixed(1)} đ%</b></td></tr>
          </tbody>
        </table>`,
      ev: `Tỷ trọng TikTok Shop tăng mạnh + 2 cửa hàng POS chiết khấu 35% ở H2/2026.`,
      hy: `Áp lực chỉ tiêu GMV cuối năm làm nới lỏng trần khuyến mãi *(cần rà soát KPI Sales)*.`,
      limMat: `<b>Giới hạn:</b> 2026 thiếu 29 ngày cuối T12; 6/450 SKU nội suy giá vốn.<br/><b>Tác động:</b> Mất ~<b>${lostProfitApproxTy.toFixed(1)} Tỷ</b> lợi nhuận (rất đáng hành động).`,
      dec: `<span class="tag-lvl">Level 2</span> Đổi KPI họp tuần sang song song <b>Net Revenue + Biên ĐG %</b>; xử lý ngay INS-002 &amp; INS-003.<br/><i>👤 Owner: Sales Director &amp; Finance Manager.</i>`,
      jump: `jumpToDashboard('trend', 'store', 'H2_2026')`,
      jumpLbl: '🔍 Xem trên Dashboard →'
    },
    {
      id: 'INS-002', rq: 'RQ3 · Kênh bán hàng', cls: 'alert',
      title: 'Bẫy biên TikTok Shop: Doanh thu 59,4 Tỷ nhưng lãi đóng góp chỉ 0,7%',
      tldr: `<b>Kết luận nhanh:</b> TikTok Shop chiếm <b>${(tt26.net_revenue_vnd/y26.net_revenue_vnd*100).toFixed(1)}%</b> doanh thu công ty nhưng chỉ góp <b>1,2%</b> tổng lợi nhuận đóng góp (<b>${fmtTr(tt26.contribution_profit_vnd)}</b>) — thấp hơn <b>35 lần</b> POS.`,
      analysis: 'Đối chiếu 4 kênh năm 2026 (n=' + fmtInt(y26.total_orders) + ' đơn, đúng Grain DISTINCTCOUNT).',
      dataHtml: `
        <table class="ins-mini-table">
          <thead><tr><th>Kênh bán (2026)</th><th class="num">Đơn (n)</th><th class="num">Doanh thu</th><th class="num">Hủy/Hoàn</th><th class="num">Chiết khấu</th><th class="num">Biên ĐG %</th></tr></thead>
          <tbody>
            ${ch26.map(r => `<tr class="${r.channel==='TikTok Shop'?'row-alert':''}">
              <td><b>${r.channel==='TikTok Shop'?'🔴 ':''}${r.channel}</b></td>
              <td class="num">${fmtInt(r.total_orders)}</td>
              <td class="num">${fmtTy(r.net_revenue_vnd)}</td>
              <td class="num"><span class="badge ${r.cancel_return_rate_pct>=15?'b-bad':(r.cancel_return_rate_pct>=7?'b-warn':'b-good')}">${fmtPct(r.cancel_return_rate_pct)}</span></td>
              <td class="num">${fmtPct(r.discount_rate_pct)}</td>
              <td class="num"><span class="badge ${r.contribution_margin_pct<5?'b-bad':(r.contribution_margin_pct<15?'b-warn':'b-good')}">${fmtPct(r.contribution_margin_pct)}</span></td>
            </tr>`).join('')}
          </tbody>
        </table>`,
      ev: `Hủy/Hoàn <b>${fmtPct(tt26.cancel_return_rate_pct)}</b> + Chiết khấu <b>${fmtPct(tt26.discount_rate_pct)}</b> + Phí sàn <b>${fmtPct(tt26.platform_fee_pct)}</b> (lặp lại cả 2 năm 2025–2026).`,
      hy: `Đặt hàng bốc đồng livestream/COD gây bom hàng *(cần check COD &amp; lý do hoàn đơn)*.`,
      limMat: `<b>Giới hạn:</b> Chưa tính chi phí Ads/KOL (cộng vào có thể lỗ ròng); chưa đo hiệu ứng kéo khách mới.<br/><b>Tác động:</b> Rò rỉ biên trên quy mô <b>${fmtTy(tt26.net_revenue_vnd)}</b>.`,
      dec: `<span class="tag-lvl">Level 1–2</span> Drill-down hoàn hàng theo COD/SKU; A/B test siết trần chiết khấu SKU biên thấp <i>(chưa ngừng kênh)</i>.<br/><i>👤 Owner: E-commerce Manager &amp; Ops Lead.</i>`,
      jump: `jumpToDashboard('trend', 'store', 'H2_2026')`,
      jumpLbl: '🔍 Xem 4 Kênh →'
    },
    {
      id: 'INS-003', rq: 'RQ4 · Cửa hàng POS', cls: 'alert',
      title: 'Lỗ gộp khẩn cấp -532 Tr tại ST04 (Đà Nẵng) & ST07 (Cần Thơ) trong H2/2026',
      tldr: `<b>Kết luận nhanh:</b> Từ tháng 7/2026, 2 cửa hàng giảm giá vọt lên <b>~35%</b> (gấp 28× bình thường), khiến biên gộp sụp từ <b>+26,5%</b> xuống <b>-10,8%</b> — lỗ trực tiếp <b>${loss2StoresTr.toFixed(1)} Tr</b> (~106 Tr/tháng).`,
      analysis: 'So sánh H1 vs H2/2026 trên 7 cửa hàng POS.',
      dataHtml: `
        <table class="ins-mini-table">
          <thead><tr><th>Cửa hàng POS</th><th class="num">Đơn H2</th><th class="num">Chiết khấu H1 → H2</th><th class="num">Biên gộp H1 → H2</th><th class="num">Lãi/Lỗ gộp H2</th></tr></thead>
          <tbody>
            <tr class="row-alert"><td><b>🔴 ST04 — Hải Châu (Đà Nẵng)</b></td><td class="num">${fmtInt(st04H2.completed_orders)}</td><td class="num">${fmtPct(st04H1.discount_rate_pct)} → <b class="bad">${fmtPct(st04H2.discount_rate_pct)}</b></td><td class="num">${fmtPct(st04H1.gross_margin_pct)} → <b class="bad">${fmtPct(st04H2.gross_margin_pct)}</b></td><td class="num bad"><b>${fmtTr(st04H2.gross_profit_vnd)}</b></td></tr>
            <tr class="row-alert"><td><b>🔴 ST07 — Ninh Kiều (Cần Thơ)</b></td><td class="num">${fmtInt(st07H2.completed_orders)}</td><td class="num">${fmtPct(st07H1.discount_rate_pct)} → <b class="bad">${fmtPct(st07H2.discount_rate_pct)}</b></td><td class="num">${fmtPct(st07H1.gross_margin_pct)} → <b class="bad">${fmtPct(st07H2.gross_margin_pct)}</b></td><td class="num bad"><b>${fmtTr(st07H2.gross_profit_vnd)}</b></td></tr>
            <tr><td><b>✅ TB 5 cửa hàng POS còn lại</b></td><td class="num">${fmtInt(otherH2.reduce((s,r)=>s+r.completed_orders,0))}</td><td class="num good">Ổn định ~${fmtPct(otherAvgDisc)}</td><td class="num good">Ổn định ~${fmtPct(otherAvgGM)}</td><td class="num good"><b>+${fmtTy(otherH2.reduce((s,r)=>s+r.gross_profit_vnd,0))}</b></td></tr>
          </tbody>
        </table>`,
      ev: `Xảy ra liên tục trên gần <b>4.000 đơn H2/2026</b>, giá thực thu thấp hơn giá vốn.`,
      hy: `Lỗi chồng mã POS, xả hàng chưa duyệt, hoặc sai phạm thu ngân *(cần POS Audit Log)*.`,
      limMat: `<b>Giới hạn:</b> Chưa có mã thu ngân (<code>cashier_id</code>) &amp; mã KM (<code>promo_code</code>).<br/><b>Tác động:</b> Lỗ trực tiếp <b>${loss2StoresTr.toFixed(1)} Tr</b>, kéo biên POS toàn hệ thống giảm -2,2 đ%.`,
      dec: `<span class="tag-lvl">Level 2 — Khẩn</span> Audit hóa đơn &amp; cấu hình POS tại ST04/ST07 ngay tuần này; khóa trần chiết khấu POS &gt; 15%.<br/><i>👤 Owner: Regional Retail Manager &amp; Internal Audit.</i>`,
      jump: `jumpToDashboard('trend', 'store', 'H2_2026')`,
      jumpLbl: '🔍 Xem POS H1 vs H2 →'
    },
    {
      id: 'INS-004', rq: 'RQ2 · Danh mục & Mùa vụ', cls: '',
      title: 'Top 20% SKU gánh 92,1% doanh thu — Ngày đôi tăng vọt +71,5% tải đơn',
      tldr: `<b>Kết luận nhanh:</b> Chỉ cần bảo vệ nguồn hàng đúng <b>90 SKU chủ lực</b> (trên 450 SKU) là giữ được <b>92,1% doanh thu</b>, đặc biệt trước cao điểm 12/12 &amp; Tết (+71,5% tải đơn).`,
      analysis: 'Phân tầng Pareto NTILE(5) (450 SKU) & So sánh doanh thu bình quân ngày 2026.',
      dataHtml: `
        <div class="ins-grid" style="margin-bottom:0;">
          <table class="ins-mini-table">
            <thead><tr><th>Nhóm SKU</th><th class="num">Số SKU</th><th class="num">% DT</th><th class="num">% Lãi gộp</th></tr></thead>
            <tbody>
              ${DATA.pareto_quintiles.map(q => `<tr style="${q.rev_quintile===1?'background:#F0FDFA;font-weight:700;':''}">
                <td>Nhóm ${q.rev_quintile} ${q.rev_quintile===1?'(Top 20%)':(q.rev_quintile===5?'(Bottom 20%)':'')}</td>
                <td class="num">${q.sku_count}</td><td class="num">${fmtPct(q.rev_share_pct)}</td><td class="num">${fmtPct(q.gp_share_pct)}</td>
              </tr>`).join('')}
            </tbody>
          </table>
          <table class="ins-mini-table">
            <thead><tr><th>Loại ngày (2026)</th><th class="num">Số ngày</th><th class="num">DT TB / ngày</th></tr></thead>
            <tbody>
              ${DATA.seasonality_2026.map((s,idx) => `<tr style="${idx===0?'background:#FEF2F2;font-weight:700;':''}">
                <td>${s.day_type}</td><td class="num">${s.num_days}</td><td class="num">${s.avg_daily_rev_trieu_vnd} Tr</td>
              </tr>`).join('')}
            </tbody>
          </table>
        </div>`,
      ev: `Top 90 SKU tạo <b>${fmtPct(q1.rev_share_pct)} doanh thu</b>; Ngày đôi (+71,5%) và Cuối tuần (+20,8%) cao hơn rõ rệt ngày thường.`,
      hy: `180 SKU nhóm cuối (${q45RevShare.toFixed(1)}% DT) có thể gây đọng vốn kho *(cần thêm bảng Tồn kho)*.`,
      limMat: `<b>Giới hạn:</b> Ngày đôi chỉ có <code>n=9</code> ngày; chưa có dữ liệu Tồn kho để xét ngừng mã.<br/><b>Tác động:</b> Đứt hàng Top 90 SKU đe dọa trực tiếp <b>&gt;92% doanh thu</b>.`,
      dec: `<span class="tag-lvl">Level 2</span> Khóa Safety Stock ưu tiên cho <b>Top 90 SKU</b> trước 12/12 &amp; Tết; bổ sung bảng Tồn kho trước khi xét Level 3.<br/><i>👤 Owner: Supply Chain Manager.</i>`,
      jump: `jumpToDashboard('cat', 'sku', 'H2_2026')`,
      jumpLbl: '🔍 Xem Top SKU →'
    }
  ];

  const actionMatrix = `
    <div class="ins-card" id="card-ACTION-MATRIX" style="border-left-color:var(--teal);">
      <div class="ins-head">
        <div class="ins-title-lg">🎯 Ma trận Ưu tiên Hành động (Action Priority Matrix)</div>
        <span class="badge b-good">Gom từ 4 Insight đã kiểm định</span>
      </div>
      <table class="ins-mini-table">
        <thead>
          <tr><th>Độ ưu tiên</th><th>Insight</th><th>Hành động cụ thể</th><th>Mức độ</th><th>Người phụ trách (Owner)</th><th>Tác động tài chính</th></tr>
        </thead>
        <tbody>
          <tr class="row-alert"><td><b>🔴 Khẩn (Tuần này)</b></td><td><b>INS-003</b></td><td>Audit POS &amp; khóa trần chiết khấu &gt;15% tại ST04 Đà Nẵng &amp; ST07 Cần Thơ</td><td>Level 2</td><td>Regional Retail Manager &amp; Audit</td><td class="bad"><b>Chặn lỗ ~106 Tr/tháng</b></td></tr>
          <tr><td><b>🟠 Cao (Tháng này)</b></td><td><b>INS-002</b></td><td>Drill-down hoàn hàng TikTok theo COD/SKU + A/B test siết chiết khấu SKU biên thấp</td><td>Level 1–2</td><td>E-commerce Manager &amp; Ops</td><td><b>Cải thiện biên trên 59,4 Tỷ DT</b></td></tr>
          <tr><td><b>🟠 Cao (Trước 12/12)</b></td><td><b>INS-004</b></td><td>Khóa tồn kho an toàn (Safety Stock) cho đúng <b>Top 90 SKU</b> trước ngày đôi 12/12 &amp; Tết</td><td>Level 2</td><td>Supply Chain Manager</td><td><b>Bảo vệ 92,1% doanh thu</b></td></tr>
          <tr><td><b>🔵 Thường xuyên</b></td><td><b>INS-001</b></td><td>Theo dõi song song Net Revenue + Contribution Margin % trong họp tuần thay vì chỉ GMV</td><td>Level 2</td><td>Sales Director &amp; Finance</td><td><b>Kiểm soát ~${lostProfitApproxTy.toFixed(1)} Tỷ biên lợi nhuận</b></td></tr>
          <tr><td><b>⚪ Bước tiếp theo</b></td><td><b>INS-002/04</b></td><td>Bổ sung 3 bảng vào DWH: <i>Chi phí Ads/KOL</i>, <i>Tồn kho</i>, <i>POS Audit Log</i> để đủ bằng chứng xét Level 3</td><td>Data Prep</td><td>Data / BI Team</td><td><b>Mở khóa quyết định Policy</b></td></tr>
        </tbody>
      </table>
    </div>
  `;

  const promptText = `Bạn là Senior BI Analyst & Power BI Architect. Dựa trên JSON từ sales_vn_dwh.mart (cập nhật ${maxDateStr}), hãy đề xuất 3 Insight kiểm định (đủ Data + cỡ mẫu n, Baseline, tách rõ [Evidence-backed] vs [Hypothesis], Limitation, Materiality quy ra VNĐ, Decision Level 1/2/3 & Owner) và gợi ý tối ưu layout Power BI 16:9 dùng Bookmarks:\n\n` +
    JSON.stringify({ data_quality: DATA.data_quality, yearly_summary: DATA.yearly_summary, channel_by_year: DATA.channel_by_year, pos_store_h1_vs_h2_2026: DATA.pos_store_h1_vs_h2_2026, pareto_quintiles: DATA.pareto_quintiles }, null, 2);

  document.getElementById('insightsScroll').innerHTML =
    execBanner +
    insCards.map(ins => `
      <div class="ins-card ${ins.cls}" id="card-${ins.id}">
        <div class="ins-head">
          <div>
            <span class="badge" style="background:#1E3A8A;color:#fff;margin-right:8px;font-size:12px;">${ins.id}</span>
            <span class="ins-title-lg">${ins.title}</span>
          </div>
          <span class="tier-chip" style="font-size:11.5px;padding:3px 9px;">${ins.rq}</span>
        </div>

        <div class="tldr-strip">${ins.tldr}</div>

        <div class="ins-section">
          <div class="ins-sec-title">1. Số liệu thực tế (Data · Cỡ mẫu n) &amp; So sánh chuẩn đối chiếu (Comparison)</div>
          <div style="font-size:12px;color:var(--muted);margin-bottom:6px;"><i>Phương pháp phân tích: ${ins.analysis}</i></div>
          ${ins.dataHtml}
        </div>

        <div class="ins-sec-title">2. Vì sao xảy ra? (Tách bạch Bằng chứng thật vs Giả thuyết)</div>
        <div class="ins-grid">
          <div class="ins-box ev-box"><b class="box-hdr"><span class="tag-ev">Evidence-backed</span> Đã chứng minh từ dữ liệu</b>${ins.ev}</div>
          <div class="ins-box hy-box"><b class="box-hdr"><span class="tag-hy">Hypothesis</span> Giả thuyết cần kiểm chứng thêm</b>${ins.hy}</div>
        </div>

        <div class="ins-sec-title">3. Đánh giá Độ tin cậy, Tác động tài chính &amp; Quyết định hành động</div>
        <div class="ins-grid">
          <div class="ins-box"><b class="box-hdr">Giới hạn (Limitation) &amp; Ý nghĩa kinh doanh (Materiality)</b>${ins.limMat}</div>
          <div class="ins-box dec-box"><b class="box-hdr">Hành động đề xuất (Decision Level) &amp; Người phụ trách</b>${ins.dec}</div>
        </div>

        <div class="qa-strip">
          <div class="qa-checks">${qaBadges}</div>
          <button class="jump-btn" onclick="${ins.jump}">${ins.jumpLbl}</button>
        </div>
      </div>
    `).join('') +
    actionMatrix +
    `<div class="ins-card" id="card-AI-PROMPT">
      <div class="ins-head" style="margin-bottom:4px;">
        <b style="font-size:14px;color:var(--navy);">📋 Prompt + JSON mới nhất (Copy 1-click gửi Gemini / ChatGPT / Claude)</b>
        <button class="copy-btn" onclick="copyAIPrompt()">📋 Copy toàn bộ</button>
      </div>
      <div class="prompt-box" id="promptBox">${promptText}</div>
    </div>`;
}

function copyAIPrompt() {
  navigator.clipboard.writeText(document.getElementById('promptBox').textContent).then(() => {
    alert('Đã copy trọn bộ Prompt + JSON! Dán (Ctrl+V) vào Gemini / ChatGPT để hỏi thêm biến thể Dashboard.');
  });
}

function renderDQPage() {
  const dq = DATA.data_quality;
  const steps = [
    { lbl:'1. Dòng thô (raw.orders_raw)', v:dq.total_raw_rows, col:'#1E3A8A', note:'' },
    { lbl:'2. Sau khử trùng (staging)', v:dq.rows_after_dedup, col:'#0284C7', note:`-${fmtInt(dq.duplicate_rows_removed)} dòng trùng` },
    { lbl:'3. Dòng sạch vào BI (mart)', v:dq.clean_mart_rows, col:'#0D9488', note:`-${fmtInt(dq.quarantine_rows)} lỗi cách ly` },
    { lbl:'4. Cách ly lỗi (quarantine)', v:dq.quarantine_rows, col:'#DC2626', note:`${(dq.quarantine_rows/dq.total_raw_rows*100).toFixed(2)}% raw` }
  ];
  const desc = {
    NON_POSITIVE_QTY:'Số lượng <= 0 (lỗi đồng bộ POS)',
    NON_POSITIVE_PRICE:'Đơn giá niêm yết = 0',
    DISCOUNT_EXCEEDS_GROSS:'Chiết khấu vượt tổng tiền hàng'
  };
  document.getElementById('dqScroll').innerHTML = `
    <div class="ins-card">
      <b style="font-size:14px;color:var(--navy);display:block;margin-bottom:12px;">Phễu kiểm định chất lượng dữ liệu (${dq.min_order_date.slice(0,10)} → ${dq.max_order_date.slice(0,10)})</b>
      ${steps.map(s => `<div class="funnel-step">
        <div class="funnel-lbl">${s.lbl}</div>
        <div class="funnel-track"><div class="funnel-bar" style="width:${Math.max(18,s.v/dq.total_raw_rows*100).toFixed(1)}%;background:${s.col};">${fmtInt(s.v)} dòng ${s.note?'('+s.note+')':''}</div></div>
      </div>`).join('')}
      <div style="font-size:12px;color:#475569;margin-top:8px;">• Sản phẩm thiếu giá vốn đã nội suy &amp; gắn cờ: <b>${dq.products_with_imputed_cost} / 450 SKU</b></div>
    </div>
    <div class="ins-card alert">
      <b style="font-size:14px;color:var(--red);display:block;margin-bottom:10px;">Chi tiết dòng lỗi bị cách ly (staging.quarantine_orders)</b>
      <table>
        <thead><tr><th>Lý do cách ly</th><th class="num">Số dòng</th><th>Mô tả</th></tr></thead>
        <tbody>${DATA.quarantine_breakdown.map(q => `<tr><td><code>${q.quarantine_reason}</code></td><td class="num"><span class="badge b-bad">${fmtInt(q.row_count)}</span></td><td>${desc[q.quarantine_reason]||''}</td></tr>`).join('')}</tbody>
      </table>
    </div>
  `;
}

// Init
document.getElementById('sbFooter').innerHTML = `PostgreSQL 18 · Port 5433<br/>Cập nhật: <b>${DATA.data_quality.max_order_date.slice(0,10)}</b><br/>${fmtInt(DATA.data_quality.clean_mart_rows)} dòng sạch`;
renderKPIs();
renderLeftTop();
renderChannels();
renderRight();
renderInsightsPage();
renderDQPage();
</script>
</body>
</html>
"""


def coerce_numbers(obj):
    if isinstance(obj, list):
        return [coerce_numbers(x) for x in obj]
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if isinstance(v, str) and k not in ("sku_id", "store_id", "year_month", "min_order_date", "max_order_date", "checked_at"):
                try:
                    out[k] = float(v) if "." in v else int(v)
                except ValueError:
                    out[k] = v
            else:
                out[k] = coerce_numbers(v)
        return out
    return obj


def main():
    if not os.path.exists(IN_JSON):
        raise FileNotFoundError(f"Missing {IN_JSON}. Run scripts/04_ai_insight_analyzer.py first.")
    with open(IN_JSON, encoding="utf-8") as f:
        data = coerce_numbers(json.load(f))

    html = HTML_TEMPLATE.replace("__DATA_PAYLOAD__", json.dumps(data, ensure_ascii=False))
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[WEB] Regenerated compact 16:9 Sidebar+Bookmarks AI Dashboard ({os.path.getsize(OUT_HTML)/1024:.1f} KB) -> {OUT_HTML}")


if __name__ == "__main__":
    main()
