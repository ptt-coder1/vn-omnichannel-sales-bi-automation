"""
04_ai_insight_analyzer.py
=========================
Automated Analytics & AI-Context Extractor querying PostgreSQL 18 (`mart.*`).
Computes exact, audited metrics (with sample sizes, baselines, monthly trends,
top Pareto SKUs, and quarantine breakdown) into `docs/ai_mart_analysis.json`.
"""
import json
import os
import psycopg2
import pandas as pd

BASE_DIR = r"d:\tam\sales_vn_pipeline"
ENV_PATH = os.path.join(BASE_DIR, ".env")
OUT_JSON = os.path.join(BASE_DIR, "docs", "ai_mart_analysis.json")


def load_env(path: str) -> dict:
    cfg = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip()
    return cfg


def query_df(conn, sql: str) -> pd.DataFrame:
    with conn.cursor() as cur:
        cur.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
    return pd.DataFrame(rows, columns=cols)


def main():
    cfg = load_env(ENV_PATH)
    conn = psycopg2.connect(
        host=cfg["PG_HOST"], port=cfg["PG_PORT"], dbname=cfg["PG_DB"],
        user=cfg["PG_USER"], password=cfg["PG_PASSWORD"]
    )
    try:
        # 1. Yearly summary
        df_year = query_df(conn, """
            WITH rev AS (
                SELECT
                    d.year,
                    COUNT(*) AS line_items,
                    COUNT(DISTINCT f.order_id) AS total_orders,
                    COUNT(DISTINCT f.order_id) FILTER (WHERE f.is_completed) AS completed_orders,
                    COUNT(DISTINCT f.order_id) FILTER (WHERE f.is_cancelled_or_returned) AS cancel_return_orders,
                    SUM(f.gross_revenue_vnd) AS gmv_vnd,
                    SUM(f.recognized_net_revenue_vnd) AS net_revenue_vnd,
                    SUM(f.gross_profit_vnd) AS gross_profit_vnd,
                    SUM(f.contribution_profit_vnd) AS contribution_profit_vnd,
                    SUM(f.discount_amount_vnd) AS discount_vnd
                FROM mart.fact_order_items f
                JOIN mart.dim_date d ON f.date_key = d.date_key
                GROUP BY d.year
            ),
            tgt AS (
                SELECT EXTRACT(YEAR FROM month_start_date)::INT AS year,
                       SUM(target_net_revenue_vnd) AS target_revenue_vnd
                FROM mart.fact_sales_target
                GROUP BY 1
            )
            SELECT r.*, t.target_revenue_vnd
            FROM rev r LEFT JOIN tgt t ON r.year = t.year
            ORDER BY r.year;
        """)

        # 2. Monthly trend (Net Revenue vs Target vs Contribution Margin %)
        df_monthly = query_df(conn, """
            WITH m_rev AS (
                SELECT
                    d.year,
                    d.year_month,
                    d.month_start_date,
                    COUNT(DISTINCT f.order_id) FILTER (WHERE f.is_completed) AS completed_orders,
                    SUM(f.recognized_net_revenue_vnd) AS net_revenue_vnd,
                    SUM(f.gross_profit_vnd) AS gross_profit_vnd,
                    SUM(f.contribution_profit_vnd) AS contribution_profit_vnd,
                    ROUND(100.0 * SUM(f.contribution_profit_vnd) / NULLIF(SUM(f.recognized_net_revenue_vnd), 0), 2) AS contribution_margin_pct
                FROM mart.fact_order_items f
                JOIN mart.dim_date d ON f.date_key = d.date_key
                GROUP BY d.year, d.year_month, d.month_start_date
            ),
            m_tgt AS (
                SELECT month_start_date, SUM(target_net_revenue_vnd) AS target_revenue_vnd
                FROM mart.fact_sales_target
                GROUP BY month_start_date
            )
            SELECT r.year, r.year_month, r.completed_orders, r.net_revenue_vnd,
                   t.target_revenue_vnd, r.gross_profit_vnd, r.contribution_profit_vnd,
                   r.contribution_margin_pct
            FROM m_rev r
            LEFT JOIN m_tgt t ON r.month_start_date = t.month_start_date
            ORDER BY r.year_month;
        """)

        # 3. Channel Performance by Year
        df_channel = query_df(conn, """
            SELECT
                d.year,
                f.channel,
                COUNT(DISTINCT f.order_id) AS total_orders,
                COUNT(DISTINCT f.order_id) FILTER (WHERE f.is_completed) AS completed_orders,
                COUNT(DISTINCT f.order_id) FILTER (WHERE f.is_cancelled_or_returned) AS cancel_return_orders,
                ROUND(100.0 * COUNT(DISTINCT f.order_id) FILTER (WHERE f.is_cancelled_or_returned) / NULLIF(COUNT(DISTINCT f.order_id), 0), 2) AS cancel_return_rate_pct,
                SUM(f.gross_revenue_vnd) AS gmv_vnd,
                SUM(f.recognized_net_revenue_vnd) AS net_revenue_vnd,
                SUM(f.gross_profit_vnd) AS gross_profit_vnd,
                SUM(f.contribution_profit_vnd) AS contribution_profit_vnd,
                ROUND(100.0 * SUM(f.discount_amount_vnd) / NULLIF(SUM(f.gross_revenue_vnd), 0), 2) AS discount_rate_pct,
                ROUND(100.0 * SUM(f.platform_fee_vnd) / NULLIF(SUM(f.recognized_net_revenue_vnd), 0), 2) AS platform_fee_pct,
                ROUND(100.0 * SUM(f.gross_profit_vnd) / NULLIF(SUM(f.recognized_net_revenue_vnd), 0), 2) AS gross_margin_pct,
                ROUND(100.0 * SUM(f.contribution_profit_vnd) / NULLIF(SUM(f.recognized_net_revenue_vnd), 0), 2) AS contribution_margin_pct,
                ROUND(SUM(f.recognized_net_revenue_vnd) / NULLIF(COUNT(DISTINCT f.order_id) FILTER (WHERE f.is_completed), 0), 0) AS aov_vnd
            FROM mart.fact_order_items f
            JOIN mart.dim_date d ON f.date_key = d.date_key
            GROUP BY d.year, f.channel
            ORDER BY d.year, net_revenue_vnd DESC;
        """)

        # 4. POS Store H1 vs H2 2026
        df_store_h = query_df(conn, """
            SELECT
                s.store_id,
                s.store_name,
                s.province,
                CASE WHEN d.month_no <= 6 THEN 'H1_2026' ELSE 'H2_2026' END AS half_year,
                COUNT(DISTINCT f.order_id) FILTER (WHERE f.is_completed) AS completed_orders,
                SUM(f.recognized_net_revenue_vnd) AS net_revenue_vnd,
                SUM(f.gross_profit_vnd) AS gross_profit_vnd,
                ROUND(100.0 * SUM(f.discount_amount_vnd) / NULLIF(SUM(f.gross_revenue_vnd), 0), 2) AS discount_rate_pct,
                ROUND(100.0 * SUM(f.gross_profit_vnd) / NULLIF(SUM(f.recognized_net_revenue_vnd), 0), 2) AS gross_margin_pct
            FROM mart.fact_order_items f
            JOIN mart.dim_date d ON f.date_key = d.date_key
            JOIN mart.dim_store s ON f.store_id = s.store_id
            WHERE d.year = 2026 AND s.store_type = 'POS'
            GROUP BY s.store_id, s.store_name, s.province, 4
            ORDER BY s.store_id, 4;
        """)

        # 5. Category Summary by Year (for Field Parameter switcher!)
        df_cat = query_df(conn, """
            SELECT
                d.year,
                p.category,
                COUNT(DISTINCT p.sku_id) AS active_skus,
                COUNT(*) FILTER (WHERE f.is_completed) AS completed_lines,
                COUNT(DISTINCT f.order_id) FILTER (WHERE f.is_completed) AS completed_orders,
                SUM(f.recognized_net_revenue_vnd) AS net_revenue_vnd,
                SUM(f.gross_profit_vnd) AS gross_profit_vnd,
                ROUND(100.0 * SUM(f.gross_profit_vnd) / NULLIF(SUM(f.recognized_net_revenue_vnd), 0), 2) AS gross_margin_pct,
                ROUND(SUM(f.recognized_net_revenue_vnd) / NULLIF(COUNT(DISTINCT f.order_id) FILTER (WHERE f.is_completed), 0), 0) AS aov_vnd
            FROM mart.fact_order_items f
            JOIN mart.dim_date d ON f.date_key = d.date_key
            JOIN mart.dim_product p ON f.sku_id = p.sku_id
            GROUP BY d.year, p.category
            ORDER BY d.year, net_revenue_vnd DESC;
        """)

        # 6. Top 12 Pareto SKUs (2026)
        df_top_skus = query_df(conn, """
            SELECT
                p.sku_id,
                p.product_name,
                p.category,
                p.brand,
                p.is_cost_imputed,
                COUNT(*) FILTER (WHERE f.is_completed) AS completed_lines,
                SUM(f.recognized_net_revenue_vnd) AS net_revenue_vnd,
                SUM(f.gross_profit_vnd) AS gross_profit_vnd,
                ROUND(100.0 * SUM(f.gross_profit_vnd) / NULLIF(SUM(f.recognized_net_revenue_vnd), 0), 2) AS gross_margin_pct
            FROM mart.fact_order_items f
            JOIN mart.dim_date d ON f.date_key = d.date_key
            JOIN mart.dim_product p ON f.sku_id = p.sku_id
            WHERE d.year = 2026
            GROUP BY p.sku_id, p.product_name, p.category, p.brand, p.is_cost_imputed
            ORDER BY net_revenue_vnd DESC
            LIMIT 12;
        """)

        # 7. Pareto Quintiles
        df_pareto = query_df(conn, """
            WITH sku_agg AS (
                SELECT f.sku_id, SUM(f.recognized_net_revenue_vnd) AS rev, SUM(f.gross_profit_vnd) AS gp
                FROM mart.fact_order_items f WHERE f.is_completed GROUP BY f.sku_id
            ),
            ranked AS (
                SELECT sku_id, rev, gp, NTILE(5) OVER (ORDER BY rev DESC) AS rev_quintile FROM sku_agg
            )
            SELECT rev_quintile, COUNT(*) AS sku_count, SUM(rev) AS rev_vnd,
                   ROUND(100.0 * SUM(rev) / SUM(SUM(rev)) OVER (), 2) AS rev_share_pct,
                   SUM(gp) AS gp_vnd,
                   ROUND(100.0 * SUM(gp) / SUM(SUM(gp)) OVER (), 2) AS gp_share_pct
            FROM ranked GROUP BY rev_quintile ORDER BY rev_quintile;
        """)

        # 8. Seasonality 2026
        df_season = query_df(conn, """
            WITH daily AS (
                SELECT d.date_key, d.is_weekend, d.is_double_day_campaign,
                       COUNT(DISTINCT f.order_id) FILTER (WHERE f.is_completed) AS completed_orders,
                       SUM(f.recognized_net_revenue_vnd) AS net_rev_vnd
                FROM mart.fact_order_items f
                JOIN mart.dim_date d ON f.date_key = d.date_key
                WHERE d.year = 2026 AND d.date_key <= '2026-11-30'
                GROUP BY d.date_key, d.is_weekend, d.is_double_day_campaign
            )
            SELECT
                CASE WHEN is_double_day_campaign THEN 'Ngày đôi (3/3..11/11)'
                     WHEN is_weekend THEN 'Cuối tuần (T7-CN)'
                     ELSE 'Ngày thường (T2-T6)' END AS day_type,
                COUNT(*) AS num_days,
                ROUND(AVG(completed_orders), 1) AS avg_daily_orders,
                ROUND(AVG(net_rev_vnd) / 1e6, 1) AS avg_daily_rev_trieu_vnd
            FROM daily GROUP BY 1 ORDER BY avg_daily_rev_trieu_vnd DESC;
        """)

        # 9. Quarantine reasons breakdown + Data Quality QA Summary
        df_qa = query_df(conn, "SELECT * FROM mart.vw_data_quality_summary;")
        df_quarantine = query_df(conn, """
            SELECT quarantine_reason, COUNT(*) AS row_count
            FROM staging.quarantine_orders
            GROUP BY quarantine_reason
            ORDER BY row_count DESC;
        """)

        payload = {
            "data_quality": json.loads(df_qa.to_json(orient="records", date_format="iso"))[0],
            "quarantine_breakdown": json.loads(df_quarantine.to_json(orient="records")),
            "yearly_summary": json.loads(df_year.to_json(orient="records")),
            "monthly_trend": json.loads(df_monthly.to_json(orient="records")),
            "channel_by_year": json.loads(df_channel.to_json(orient="records")),
            "pos_store_h1_vs_h2_2026": json.loads(df_store_h.to_json(orient="records")),
            "category_by_year": json.loads(df_cat.to_json(orient="records")),
            "top_skus_2026": json.loads(df_top_skus.to_json(orient="records")),
            "pareto_quintiles": json.loads(df_pareto.to_json(orient="records")),
            "seasonality_2026": json.loads(df_season.to_json(orient="records")),
        }

        with open(OUT_JSON, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

        print(f"[OK] Updated {OUT_JSON} ({len(df_monthly)} months, {len(df_top_skus)} top SKUs, {len(df_quarantine)} quarantine buckets)")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
