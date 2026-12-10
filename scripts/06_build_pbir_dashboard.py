"""
06_build_pbir_dashboard.py
==========================
Programmatically generates a 3-page, 1920x1080 Full HD Power BI Dashboard
directly into `powerbi/sales.Report/definition/` using Microsoft's official
PBIR v2.0.0 JSON format (`visualContainer/2.11.0`, `page/2.1.0`).

Features built automatically:
  - Left Dark Navigation Sidebar (#0F172A) with vertical Page Navigator + Slicers
    (Year slicer auto-filtered to hide empty 2027, Channel, Region, Last Refresh)
  - Page 1 (`1. Tổng quan 3 Tầng`): All 3 Tiers on 1 Full HD 16:9 canvas:
      * Tier 1: 5 KPI Cards + Monthly Revenue vs Contribution Margin Combo Chart
      * Tier 2: 4 Sales Channels Combo Chart (exposes TikTok Shop 0.69% margin)
      * Tier 3: POS Stores H2 Alert Table (ST04/ST07 sorted to top) + Top 12 SKUs Table
  - Page 2 (`2. Kênh & Ngành hàng`): Field Parameter (`Chon_Chi_So`) Category Chart,
      Payment Method (COD) Cancel Rate Drill-down, and Full Channel P&L Table
  - Page 3 (`3. Cửa hàng & Mùa vụ`): H1 vs H2 POS Store Comparison + Double-Day
      & Weekend Seasonality Charts

Creates a backup of the original `sales.Report` at `sales.Report_backup` first.
"""
import json
import os
import shutil

BASE_DIR = r"d:\tam\sales_vn_pipeline\powerbi"
REPORT_DIR = os.path.join(BASE_DIR, "sales.Report")
BACKUP_DIR = os.path.join(BASE_DIR, "sales.Report_backup")
DEF_DIR = os.path.join(REPORT_DIR, "definition")
PAGES_DIR = os.path.join(DEF_DIR, "pages")

SCHEMA_PAGES = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json"
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.11.0/schema.json"


def lit(val: str) -> dict:
    return {"expr": {"Literal": {"Value": val}}}


def solid_color(hex_color: str) -> dict:
    return {"solid": {"color": lit(f"'{hex_color}'")}}


def col_field(entity: str, prop: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas_field(entity: str, prop: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def proj_col(entity: str, prop: str, active: bool = False) -> dict:
    p = {"field": col_field(entity, prop), "queryRef": f"{entity}.{prop}", "nativeQueryRef": prop}
    if active:
        p["active"] = True
    return p


def proj_meas(entity: str, prop: str) -> dict:
    return {"field": meas_field(entity, prop), "queryRef": f"{entity}.{prop}", "nativeQueryRef": prop}


def make_container_objects(title_text: str | None = None, show_bg: bool = True, bg_color: str | None = None, show_border: bool = True, title_font_size: int = 15) -> dict:
    vco = {}
    if title_text is not None:
        vco["title"] = [{
            "properties": {
                "show": lit("true"),
                "text": lit(f"'{title_text}'"),
                "fontSize": lit(f"{title_font_size}D"),
                "bold": lit("true"),
                "fontColor": solid_color("#172554"),
            }
        }]
    else:
        vco["title"] = [{"properties": {"show": lit("false")}}]
    if not show_bg:
        vco["background"] = [{"properties": {"show": lit("false")}}]
    elif bg_color:
        vco["background"] = [{
            "properties": {
                "show": lit("true"),
                "color": solid_color(bg_color),
                "transparency": lit("0D"),
            }
        }]
    if not show_border:
        vco["border"] = [{"properties": {"show": lit("false")}}]
        vco["dropShadow"] = [{"properties": {"show": lit("false")}}]
    return vco


def make_textbox(name: str, x: float, y: float, w: float, h: float, z: int,
                 lines: list[tuple[str, str, str, bool]], bg_color: str = "#FFFFFF",
                 show_border: bool = True, align: str = "left") -> dict:
    paragraphs = []
    for txt, color, size_px, is_bold in lines:
        style = {"fontFamily": "Segoe UI Semibold" if is_bold else "Segoe UI", "fontSize": size_px, "color": color}
        if is_bold:
            style["fontWeight"] = "bold"
        paragraphs.append({
            "textRuns": [{"value": txt, "textStyle": style}],
            "horizontalTextAlignment": align,
        })
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]},
            "visualContainerObjects": make_container_objects(None, show_bg=True, bg_color=bg_color, show_border=show_border),
            "drillFilterOtherVisuals": True,
        },
    }


def make_page_navigator(name: str, x: float, y: float, w: float, h: float, z: int) -> dict:
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "pageNavigator",
            "objects": {
                "layout": [{"properties": {"orientation": lit("1D")}}],
            },
            "visualContainerObjects": make_container_objects(None, show_bg=False, show_border=False),
            "drillFilterOtherVisuals": True,
        },
        "howCreated": "InsertVisualButton",
    }


def make_slicer(name: str, x: float, y: float, w: float, h: float, z: int,
                entity: str, prop: str, horizontal: bool = False,
                filter_not_blank_rev: bool = False, title_text: str | None = None) -> dict:
    objs = {
        "data": [{"properties": {"mode": lit("'Basic'")}}],
        "header": [{"properties": {"show": lit("true")}}],
    }
    if horizontal:
        objs["general"] = [{"properties": {"orientation": lit("1D")}}]
    v = {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [proj_col(entity, prop, active=True)]}}},
            "objects": objs,
            "visualContainerObjects": make_container_objects(title_text, show_bg=True, bg_color="#FFFFFF", show_border=True),
            "drillFilterOtherVisuals": True,
        },
    }
    if filter_not_blank_rev:
        v["filterConfig"] = {
            "filters": [
                {
                    "name": f"flt_{name}_notblank",
                    "field": meas_field("_Measures", "Doanh thu thuần (VNĐ)"),
                    "type": "Advanced",
                    "filter": {
                        "Version": 2,
                        "From": [{"Name": "_", "Entity": "_Measures", "Type": 0}],
                        "Where": [{
                            "Condition": {
                                "Not": {
                                    "Expression": {
                                        "Comparison": {
                                            "ComparisonKind": 0,
                                            "Left": {"Measure": {"Expression": {"SourceRef": {"Source": "_"}}, "Property": "Doanh thu thuần (VNĐ)"}},
                                            "Right": {"Literal": {"Value": "null"}},
                                        }
                                    }
                                }
                            }
                        }],
                    },
                    "howCreated": "User",
                }
            ]
        }
    return v


def make_card(name: str, x: float, y: float, w: float, h: float, z: int,
              measure_name: str, title_text: str | None = None,
              display_units: str | None = "1D", precision: int | None = None,
              font_size: float | None = None, show_cat_label: bool = True,
              color_measure: str | None = None, show_bg: bool = True,
              bg_color: str = "#FFFFFF", show_border: bool = True,
              bold_label: bool = False, title_font_size: int = 13) -> dict:
    """Flexible PBIR Card supporting main KPIs and crisp non-overlapping green/red dynamic Delta cards."""
    lbl_props = {}
    if display_units:
        lbl_props["labelDisplayUnits"] = lit(display_units)
    if precision is not None:
        lbl_props["labelPrecision"] = lit(f"{precision}L")
    if font_size is not None:
        lbl_props["fontSize"] = lit(f"{font_size}D")
    if bold_label:
        lbl_props["bold"] = lit("true")
    if color_measure:
        lbl_props["color"] = {"solid": {"color": {"expr": meas_field("_Measures", color_measure)}}}
    objs = {}
    if lbl_props:
        objs["labels"] = [{"properties": lbl_props}]
    if not show_cat_label:
        objs["categoryLabels"] = [{"properties": {"show": lit("false")}}]
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [proj_meas("_Measures", measure_name)]}}},
            "objects": objs,
            "visualContainerObjects": make_container_objects(
                title_text,
                show_bg=show_bg,
                bg_color=bg_color if show_bg else None,
                show_border=show_border,
                title_font_size=title_font_size,
            ),
            "drillFilterOtherVisuals": True,
        },
    }


def make_combo_chart(name: str, x: float, y: float, w: float, h: float, z: int,
                     title_text: str, cat_entity: str, cat_prop: str,
                     col_measures: list[str], line_measures: list[str],
                     sort_by_cat_asc: bool = False, sort_by_meas_desc: str | None = None,
                     filters: list[dict] | None = None, show_y2_axis: bool = True) -> dict:
    """Native Power BI Auto units (0D) + 1 decimal precision on labels; dedicated Secondary Y-axis (1D) for % line."""
    query = {
        "queryState": {
            "Category": {"projections": [proj_col(cat_entity, cat_prop, active=True)]},
            "Y": {"projections": [proj_meas("_Measures", m) for m in col_measures]},
            "Y2": {"projections": [proj_meas("_Measures", m) for m in line_measures]},
        }
    }
    if sort_by_cat_asc:
        query["sortDefinition"] = {"sort": [{"field": col_field(cat_entity, cat_prop), "direction": "Ascending"}]}
    elif sort_by_meas_desc:
        query["sortDefinition"] = {"sort": [{"field": meas_field("_Measures", sort_by_meas_desc), "direction": "Descending"}]}
    objs = {
        "labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1D")}}],
        "valueAxis": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1D")}}],
    }
    if show_y2_axis:
        objs["y2Axis"] = [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1D")}}]
    v = {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "lineClusteredColumnComboChart",
            "query": query,
            "objects": objs,
            "visualContainerObjects": make_container_objects(title_text, show_bg=True, bg_color="#FFFFFF", show_border=True),
            "drillFilterOtherVisuals": True,
        },
    }
    if filters:
        v["filterConfig"] = {"filters": filters}
    return v


def make_bar_chart(name: str, x: float, y: float, w: float, h: float, z: int,
                   title_text: str, cat_entity: str, cat_prop: str,
                   y_projections: list[dict], sort_field: dict | None = None,
                   sort_dir: str = "Descending", display_units_none: bool = True) -> dict:
    query = {
        "queryState": {
            "Category": {"projections": [proj_col(cat_entity, cat_prop, active=True)]},
            "Y": {"projections": y_projections},
        }
    }
    if sort_field:
        query["sortDefinition"] = {"sort": [{"field": sort_field, "direction": sort_dir}]}
    objs = {
        "labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1D")}}],
        "valueAxis": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1D")}}],
    }
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "clusteredBarChart",
            "query": query,
            "objects": objs,
            "visualContainerObjects": make_container_objects(title_text, show_bg=True, bg_color="#FFFFFF", show_border=True),
            "drillFilterOtherVisuals": True,
        },
    }


def make_donut_chart(name: str, x: float, y: float, w: float, h: float, z: int,
                     title_text: str, cat_entity: str, cat_prop: str,
                     measure_name: str) -> dict:
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "donutChart",
            "query": {
                "queryState": {
                    "Category": {"projections": [proj_col(cat_entity, cat_prop, active=True)]},
                    "Y": {"projections": [proj_meas("_Measures", measure_name)]},
                }
            },
            "objects": {
                "labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1D")}}],
                "legend": [{"properties": {"show": lit("true")}}],
            },
            "visualContainerObjects": make_container_objects(title_text, show_bg=True, bg_color="#FFFFFF", show_border=True),
            "drillFilterOtherVisuals": True,
        },
    }


def make_table(name: str, x: float, y: float, w: float, h: float, z: int,
               title_text: str, projections: list[dict],
               sort_field: dict | None = None, sort_dir: str = "Descending",
               filters: list[dict] | None = None) -> dict:
    query = {"queryState": {"Values": {"projections": projections}}}
    if sort_field:
        query["sortDefinition"] = {"sort": [{"field": sort_field, "direction": sort_dir}]}
    v = {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "tableEx",
            "query": query,
            "objects": {},
            "visualContainerObjects": make_container_objects(title_text, show_bg=True, bg_color="#FFFFFF", show_border=True),
            "drillFilterOtherVisuals": True,
        },
    }
    if filters:
        v["filterConfig"] = {"filters": filters}
    return v


# Reusable filter helpers (matching official PBIR Filter v2 schema)
def filter_col_eq(fname: str, entity: str, prop: str, literal_val: str) -> dict:
    return {
        "name": fname,
        "field": col_field(entity, prop),
        "type": "Categorical",
        "filter": {
            "Version": 2,
            "From": [{"Name": "t", "Entity": entity, "Type": 0}],
            "Where": [{
                "Condition": {
                    "In": {
                        "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}],
                        "Values": [[{"Literal": {"Value": literal_val}}]],
                    }
                }
            }],
        },
        "howCreated": "User",
    }


def filter_col_neq(fname: str, entity: str, prop: str, literal_val: str) -> dict:
    return {
        "name": fname,
        "field": col_field(entity, prop),
        "type": "Advanced",
        "filter": {
            "Version": 2,
            "From": [{"Name": "t", "Entity": entity, "Type": 0}],
            "Where": [{
                "Condition": {
                    "Not": {
                        "Expression": {
                            "Comparison": {
                                "ComparisonKind": 0,
                                "Left": {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}},
                                "Right": {"Literal": {"Value": literal_val}},
                            }
                        }
                    }
                }
            }],
        },
        "howCreated": "User",
    }


def filter_num_cmp(fname: str, entity: str, prop: str, cmp_kind: int, literal_val: str) -> dict:
    # ComparisonKind: 0 = Eq, 1 = Gt, 2 = Gte, 3 = Lt, 4 = Lte
    return {
        "name": fname,
        "field": col_field(entity, prop),
        "type": "Advanced",
        "filter": {
            "Version": 2,
            "From": [{"Name": "t", "Entity": entity, "Type": 0}],
            "Where": [{
                "Condition": {
                    "Comparison": {
                        "ComparisonKind": cmp_kind,
                        "Left": {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}},
                        "Right": {"Literal": {"Value": literal_val}},
                    }
                }
            }],
        },
        "howCreated": "User",
    }


def filter_top_n_by_rank(fname: str, max_rank: int) -> dict:
    """Use pre-built [_Measures].[Xếp hạng doanh thu SKU] <= max_rank (100% standard PBIR filter)."""
    return {
        "name": fname,
        "field": meas_field("_Measures", "Xếp hạng doanh thu SKU"),
        "type": "Advanced",
        "filter": {
            "Version": 2,
            "From": [{"Name": "m", "Entity": "_Measures", "Type": 0}],
            "Where": [{
                "Condition": {
                    "Comparison": {
                        "ComparisonKind": 4,
                        "Left": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": "Xếp hạng doanh thu SKU"}},
                        "Right": {"Literal": {"Value": f"{max_rank}L"}},
                    }
                }
            }],
        },
        "howCreated": "User",
    }


def build_sidebar(prefix: str) -> list[dict]:
    """Consistent Left Dark Navigation Sidebar across all 3 pages (x: 0..248, y: 0..1080)."""
    return [
        make_textbox(
            f"{prefix}_sidebar_bg", 0, 0, 248, 1080, 100,
            [
                ("VN SALES BI", "#FFFFFF", "22px", True),
                ("Bán hàng Đa kênh", "#94A3B8", "12px", False),
            ],
            bg_color="#0F172A", show_border=False, align="left",
        ),
        make_page_navigator(f"{prefix}_nav", 12, 82, 224, 175, 200),
        make_slicer(
            f"{prefix}_slc_nam", 12, 274, 224, 118, 300,
            "Danh mục Ngày", "Năm", horizontal=True, filter_not_blank_rev=True,
        ),
        make_slicer(
            f"{prefix}_slc_kenh", 12, 406, 224, 215, 400,
            "Đơn hàng chi tiết", "Kênh bán", horizontal=False,
        ),
        make_slicer(
            f"{prefix}_slc_khuvuc", 12, 635, 224, 185, 500,
            "Đơn hàng chi tiết", "Khu vực giao hàng", horizontal=False,
        ),
        make_card(
            f"{prefix}_card_upd", 12, 955, 224, 105, 600,
            "Nhãn cập nhật dữ liệu", title_text="CẬP NHẬT ĐẾN", display_units=None, precision=None,
            font_size=22, show_cat_label=False, bg_color="#FFFFFF", bold_label=True, title_font_size=11,
        ),
    ]


def build_page_1() -> list[dict]:
    """Page 1: 1. Tổng quan 3 Tầng — Full-width airy Tier 1 Trend + 3 balanced bottom panels (Tier 2 & Tier 3)."""
    visuals = build_sidebar("p1")

    # Header bar (y=12..82) — Big 34px Bold centered on soft blue banner (#DBEAFE) with deep navy text (#172554)
    visuals.append(make_textbox(
        "p1_header", 268, 12, 1632, 70, 700,
        [
            ("TỔNG QUAN BÁN HÀNG ĐA KÊNH", "#172554", "34px", True),
        ],
        bg_color="#DBEAFE", show_border=True, align="center",
    ))

    # Tier 1: 5 KPI Cards (y=92..188) + Non-overlapping Green/Red Delta Cards cleanly underneath (y=188..236)
    kpis = [
        ("p1_kpi1", "DOANH THU THUẦN", "Doanh thu thuần (VNĐ)", "KPI1_Delta_Text", "KPI1_Delta_Color"),
        ("p1_kpi2", "TỶ LỆ ĐẠT MỤC TIÊU", "Tỷ lệ đạt mục tiêu %", "KPI2_Delta_Text", "KPI2_Delta_Color"),
        ("p1_kpi3", "LỢI NHUẬN ĐÓNG GÓP", "Lợi nhuận đóng góp (VNĐ)", "KPI3_Delta_Text", "KPI3_Delta_Color"),
        ("p1_kpi4", "BIÊN LỢI NHUẬN ĐÓNG GÓP", "Biên lợi nhuận đóng góp %", "KPI4_Delta_Text", "KPI4_Delta_Color"),
        ("p1_kpi5", "TỶ LỆ HỦY & HOÀN HÀNG", "Tỷ lệ hủy & hoàn hàng %", "KPI5_Delta_Text", "KPI5_Delta_Color"),
    ]
    for idx, (vid, ktitle, mname, delta_m, color_m) in enumerate(kpis):
        x = 268 + idx * 329.5
        # Main white KPI Card (y=92..188, height=96) — zero overlap with delta card below!
        visuals.append(make_card(
            vid, x, 92, 314, 96, 800 + idx, mname,
            title_text=ktitle, display_units="1D", precision=None,
            font_size=25, show_cat_label=False, bold_label=True, title_font_size=12,
        ))
        # Dedicated Green/Red Dynamic Delta Card right underneath (y=188..236, height=48) — never clipped or covered!
        visuals.append(make_card(
            f"{vid}_delta", x, 188, 314, 48, 900 + idx, delta_m,
            title_text=None, display_units=None, precision=None,
            font_size=12, show_cat_label=False, color_measure=color_m,
            show_bg=True, bg_color="#F8FAFC", show_border=True, bold_label=True,
        ))

    # Tier 1 Trend (FULL WIDTH 1632px! y=246..566)
    visuals.append(make_combo_chart(
        "p1_trend_thang", 268, 246, 1632, 320, 1000,
        "Doanh thu vs Mục tiêu & Biên đóng góp theo Tháng",
        "Danh mục Ngày", "Năm-Tháng",
        col_measures=["Doanh thu thuần (VNĐ)", "Mục tiêu doanh thu (VNĐ)"],
        line_measures=["Biên lợi nhuận đóng góp %"],
        sort_by_cat_asc=True,
        filters=[filter_col_neq("flt_no_dec26", "Danh mục Ngày", "Năm-Tháng", "'2026-12'")],
    ))

    # Bottom Row (y=576..1066, height=490) — 3 spacious panels side-by-side:
    visuals.append(make_combo_chart(
        "p1_kenh_ban", 268, 576, 500, 490, 1100,
        "Hiệu suất 4 Kênh bán hàng",
        "Đơn hàng chi tiết", "Kênh bán",
        col_measures=["Doanh thu thuần (VNĐ)"],
        line_measures=["Biên lợi nhuận đóng góp %"],
        sort_by_meas_desc="Doanh thu thuần (VNĐ)",
    ))

    visuals.append(make_donut_chart(
        "p1_donut_vung", 784, 576, 530, 490, 1200,
        "Tỷ trọng Doanh thu theo Vùng miền",
        "Đơn hàng chi tiết", "Khu vực giao hàng",
        "Doanh thu thuần (VNĐ)",
    ))

    visuals.append(make_table(
        "p1_tbl_top_sku", 1330, 576, 570, 490, 1300,
        "Top 10 SKU Chủ lực (Pareto)",
        projections=[
            proj_col("Sản phẩm", "Mã sản phẩm (SKU)"),
            proj_col("Sản phẩm", "Tên sản phẩm"),
            proj_meas("_Measures", "Doanh thu thuần (VNĐ)"),
            proj_meas("_Measures", "Biên lợi nhuận gộp %"),
        ],
        sort_field=meas_field("_Measures", "Doanh thu thuần (VNĐ)"),
        sort_dir="Descending",
        filters=[filter_top_n_by_rank("flt_top12_sku", 10)],
    ))

    return visuals


def build_page_2() -> list[dict]:
    """Page 2: 2. Kênh & Ngành hàng."""
    visuals = build_sidebar("p2")

    visuals.append(make_textbox(
        "p2_header", 268, 12, 1632, 74, 700,
        [
            ("PHÂN TÍCH KÊNH BÁN & NGÀNH HÀNG", "#172554", "34px", True),
        ],
        bg_color="#DBEAFE", show_border=True, align="center",
    ))

    visuals.append(make_slicer(
        "p2_fp_slicer", 268, 98, 780, 110, 800,
        "Chon_Chi_So", "Chon_Chi_So", horizontal=True,
        title_text="Chọn chỉ số Ngành hàng",
    ))

    visuals.append(make_bar_chart(
        "p2_cat_bar", 268, 222, 780, 844, 900,
        "Hiệu suất theo Ngành hàng",
        "Sản phẩm", "Ngành hàng",
        y_projections=[proj_meas("_Measures", "Chỉ số ngành hàng đã chọn")],
        sort_field=meas_field("_Measures", "Chỉ số ngành hàng đã chọn"),
        sort_dir="Descending",
        display_units_none=False,
    ))

    visuals.append(make_bar_chart(
        "p2_cod_cancel", 1064, 98, 836, 464, 1000,
        "Tỷ lệ Hủy/Hoàn theo Phương thức thanh toán",
        "Đơn hàng chi tiết", "Phương thức thanh toán",
        y_projections=[proj_meas("_Measures", "Tỷ lệ hủy & hoàn hàng %")],
        sort_field=meas_field("_Measures", "Tỷ lệ hủy & hoàn hàng %"),
        sort_dir="Descending",
    ))

    visuals.append(make_table(
        "p2_tbl_kenh_pl", 1064, 578, 836, 488, 1100,
        "Bảng P&L chi tiết 4 Kênh",
        projections=[
            proj_col("Đơn hàng chi tiết", "Kênh bán"),
            proj_meas("_Measures", "Tổng số đơn phát sinh"),
            proj_meas("_Measures", "Doanh thu thuần (VNĐ)"),
            proj_meas("_Measures", "Tỷ lệ chiết khấu %"),
            proj_meas("_Measures", "Tỷ lệ phí sàn %"),
            proj_meas("_Measures", "Tỷ lệ hủy & hoàn hàng %"),
            proj_meas("_Measures", "Biên lợi nhuận đóng góp %"),
            proj_meas("_Measures", "Giá trị đơn trung bình AOV (VNĐ)"),
        ],
        sort_field=meas_field("_Measures", "Doanh thu thuần (VNĐ)"),
        sort_dir="Descending",
    ))

    return visuals


def build_page_3() -> list[dict]:
    """Page 3: 3. Cửa hàng & Mùa vụ."""
    visuals = build_sidebar("p3")

    visuals.append(make_textbox(
        "p3_header", 268, 12, 1632, 74, 700,
        [
            ("HIỆU SUẤT CỬA HÀNG & MÙA VỤ", "#172554", "34px", True),
        ],
        bg_color="#DBEAFE", show_border=True, align="center",
    ))

    visuals.append(make_table(
        "p3_pos_h1", 268, 98, 860, 464, 800,
        "Cửa hàng POS — Nửa đầu năm (H1)",
        projections=[
            proj_col("Cửa hàng", "Mã cửa hàng"),
            proj_col("Cửa hàng", "Tên cửa hàng"),
            proj_col("Cửa hàng", "Tỉnh/Thành phố"),
            proj_meas("_Measures", "Số đơn hoàn thành"),
            proj_meas("_Measures", "Doanh thu thuần (VNĐ)"),
            proj_meas("_Measures", "Tỷ lệ chiết khấu %"),
            proj_meas("_Measures", "Biên lợi nhuận gộp %"),
        ],
        sort_field=meas_field("_Measures", "Biên lợi nhuận gộp %"),
        sort_dir="Ascending",
        filters=[
            filter_col_eq("flt_p3_pos1", "Cửa hàng", "Loại hình", "'POS'"),
            filter_num_cmp("flt_p3_h1", "Danh mục Ngày", "Tháng", 4, "6L"),
        ],
    ))

    visuals.append(make_table(
        "p3_pos_h2", 268, 578, 860, 488, 900,
        "Cửa hàng POS — Nửa cuối năm (H2)",
        projections=[
            proj_col("Cửa hàng", "Mã cửa hàng"),
            proj_col("Cửa hàng", "Tên cửa hàng"),
            proj_col("Cửa hàng", "Tỉnh/Thành phố"),
            proj_meas("_Measures", "Số đơn hoàn thành"),
            proj_meas("_Measures", "Doanh thu thuần (VNĐ)"),
            proj_meas("_Measures", "Tỷ lệ chiết khấu %"),
            proj_meas("_Measures", "Biên lợi nhuận gộp %"),
        ],
        sort_field=meas_field("_Measures", "Biên lợi nhuận gộp %"),
        sort_dir="Ascending",
        filters=[
            filter_col_eq("flt_p3_pos2", "Cửa hàng", "Loại hình", "'POS'"),
            filter_num_cmp("flt_p3_h2", "Danh mục Ngày", "Tháng", 2, "7L"),
        ],
    ))

    visuals.append(make_donut_chart(
        "p3_donut_loaingay", 1144, 98, 756, 464, 1000,
        "Tỷ trọng Doanh thu theo Loại ngày",
        "Danh mục Ngày", "Phân loại ngày",
        "Doanh thu thuần (VNĐ)",
    ))

    visuals.append(make_donut_chart(
        "p3_donut_khachhang", 1144, 578, 756, 488, 1100,
        "Tỷ trọng Doanh thu theo Hạng khách hàng",
        "Khách hàng", "Hạng khách hàng",
        "Doanh thu thuần (VNĐ)",
    ))

    return visuals


def write_json(path: str, obj: dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def main():
    if not os.path.exists(REPORT_DIR):
        raise FileNotFoundError(f"Missing {REPORT_DIR}. Save sales.pbip from Power BI Desktop first!")

    # 1. Safe backup of original sales.Report (only if backup doesn't exist yet)
    if not os.path.exists(BACKUP_DIR):
        shutil.copytree(REPORT_DIR, BACKUP_DIR)
        print(f"[BACKUP] Saved original sales.Report -> {BACKUP_DIR}")

    # 2. Rebuild pages directory cleanly
    if os.path.exists(PAGES_DIR):
        shutil.rmtree(PAGES_DIR)
    os.makedirs(PAGES_DIR, exist_ok=True)

    pages_spec = [
        ("2083add889a073f78ad3", "1. Tổng quan 3 Tầng", build_page_1()),
        ("p2_kenh_nganh_hang", "2. Kênh & Ngành hàng", build_page_2()),
        ("p3_cuahang_muavu", "3. Cửa hàng & Mùa vụ", build_page_3()),
    ]

    write_json(os.path.join(PAGES_DIR, "pages.json"), {
        "$schema": SCHEMA_PAGES,
        "pageOrder": [p[0] for p in pages_spec],
        "activePageName": pages_spec[0][0],
    })

    total_visuals = 0
    for pid, display_name, visuals in pages_spec:
        pdir = os.path.join(PAGES_DIR, pid)
        write_json(os.path.join(pdir, "page.json"), {
            "$schema": SCHEMA_PAGE,
            "name": pid,
            "displayName": display_name,
            "displayOption": "FitToPage",
            "height": 1080,
            "width": 1920,
        })
        for v in visuals:
            vpath = os.path.join(pdir, "visuals", v["name"], "visual.json")
            write_json(vpath, v)
            total_visuals += 1
        print(f"[PAGE] Built '{display_name}' ({pid}) -> {len(visuals)} visuals")

    print(f"\n[DONE] Generated 3 Full HD 16:9 pages ({total_visuals} visuals total) into {REPORT_DIR}")


if __name__ == "__main__":
    main()
