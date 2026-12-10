"""
Automated End-to-End Pipeline Runner (Vietnamese Raw CSV/Excel -> PostgreSQL 18 raw -> staging -> mart)
========================================================================================================
Automatically maps Vietnamese raw headers (from KiotViet/Sapo-style exports) into clean
PostgreSQL `raw` tables, executes `staging` cleaning & `mart` Star Schema + Vietnamese BI Views.

Usage:
  python scripts/03_run_pipeline_to_postgres.py              # Incremental load (new daily files only)
  python scripts/03_run_pipeline_to_postgres.py --reset-raw  # Truncate raw & reload all files from scratch
"""
import argparse
import glob
import io
import os
import time
import pandas as pd
import psycopg2

BASE_DIR = r"d:\tam\sales_vn_pipeline"
ENV_PATH = os.path.join(BASE_DIR, ".env")
SQL_DIR = os.path.join(BASE_DIR, "sql")
RAW_MASTER = os.path.join(BASE_DIR, "data", "raw", "master")
RAW_BACKFILL = os.path.join(BASE_DIR, "data", "raw", "backfill")
RAW_DAILY = os.path.join(BASE_DIR, "data", "raw", "daily")

# Reverse mapping: Vietnamese raw headers -> PostgreSQL raw table columns
VN_TO_SQL_ORDER = {
    "Mã đơn hàng": "order_id",
    "STT dòng": "line_no",
    "Thời gian đặt hàng": "order_timestamp",
    "Mã sản phẩm (SKU)": "sku_id",
    "Mã khách hàng": "customer_id",
    "Mã cửa hàng": "store_id",
    "Kênh bán": "channel",
    "Tỉnh/TP giao hàng": "shipping_province",
    "Phương thức thanh toán": "payment_method",
    "Trạng thái đơn": "order_status",
    "Số lượng": "quantity",
    "Đơn giá niêm yết (VNĐ)": "unit_list_price_vnd",
    "Tiền chiết khấu (VNĐ)": "discount_amount_vnd",
    "Phí sàn (VNĐ)": "platform_fee_vnd",
    "Phí vận chuyển (VNĐ)": "shipping_fee_vnd",
    "Flash Sale": "is_flash_sale",
}

VN_TO_SQL_PRODUCT = {
    "Mã sản phẩm (SKU)": "sku_id",
    "Tên sản phẩm": "product_name",
    "Ngành hàng": "category",
    "Nhóm hàng con": "sub_category",
    "Thương hiệu": "brand",
    "Giá niêm yết (VNĐ)": "list_price_vnd",
    "Giá vốn (VNĐ)": "unit_cost_vnd",
    "Đang kinh doanh": "is_active",
}

VN_TO_SQL_CUSTOMER = {
    "Mã khách hàng": "customer_id",
    "Tên khách hàng": "customer_name",
    "Hạng khách hàng": "customer_segment",
    "Tỉnh/Thành phố": "province",
    "Khu vực": "region",
    "Ngày đăng ký": "signup_date",
}

VN_TO_SQL_STORE = {
    "Mã cửa hàng": "store_id",
    "Tên cửa hàng": "store_name",
    "Tỉnh/Thành phố": "province",
    "Khu vực": "region",
    "Loại hình": "store_type",
}

VN_TO_SQL_TARGET = {
    "Tháng mục tiêu": "target_month",
    "Kênh bán": "channel",
    "Khu vực": "region",
    "Mục tiêu doanh thu thuần (VNĐ)": "target_net_revenue_vnd",
    "Mục tiêu biên lợi nhuận gộp": "target_gross_margin_pct",
}


def load_env(path: str) -> dict:
    cfg = {"PG_HOST": "localhost", "PG_PORT": "5433", "PG_DB": "sales_vn_dwh", "PG_USER": "postgres", "PG_PASSWORD": ""}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip()
    return cfg


def ensure_database(cfg: dict):
    conn = psycopg2.connect(
        host=cfg["PG_HOST"], port=cfg["PG_PORT"], dbname="postgres",
        user=cfg["PG_USER"], password=cfg["PG_PASSWORD"]
    )
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (cfg["PG_DB"],))
    if not cur.fetchone():
        cur.execute(f'CREATE DATABASE "{cfg["PG_DB"]}"')
        print(f"[DB] Created database {cfg['PG_DB']}")
    cur.close()
    conn.close()


def run_sql_file(conn, sql_path: str):
    t0 = time.time()
    with open(sql_path, encoding="utf-8") as f:
        sql = f.read()
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()
    print(f"[SQL] Executed {os.path.basename(sql_path)} in {time.time() - t0:.2f}s")


def copy_df_to_table(conn, df: pd.DataFrame, table_name: str, columns: list[str]):
    buf = io.StringIO()
    df[columns].to_csv(buf, index=False, header=False, na_rep="\\N")
    buf.seek(0)
    cols_sql = ", ".join(columns)
    with conn.cursor() as cur:
        cur.copy_expert(f"COPY {table_name} ({cols_sql}) FROM STDIN WITH (FORMAT csv, NULL '\\N')", buf)
    conn.commit()


def load_master_tables(conn):
    with conn.cursor() as cur:
        cur.execute("TRUNCATE raw.products_raw, raw.customers_raw, raw.stores_raw, raw.sales_target_raw;")
    conn.commit()

    df_prod = pd.read_excel(os.path.join(RAW_MASTER, "products.xlsx")).rename(columns=VN_TO_SQL_PRODUCT)
    copy_df_to_table(conn, df_prod, "raw.products_raw",
                     ["sku_id", "product_name", "category", "sub_category", "brand", "list_price_vnd", "unit_cost_vnd", "is_active"])

    df_cust = pd.read_csv(os.path.join(RAW_MASTER, "customers.csv"), encoding="utf-8-sig").rename(columns=VN_TO_SQL_CUSTOMER)
    copy_df_to_table(conn, df_cust, "raw.customers_raw",
                     ["customer_id", "customer_name", "customer_segment", "province", "region", "signup_date"])

    df_store = pd.read_csv(os.path.join(RAW_MASTER, "stores.csv"), encoding="utf-8-sig").rename(columns=VN_TO_SQL_STORE)
    copy_df_to_table(conn, df_store, "raw.stores_raw",
                     ["store_id", "store_name", "province", "region", "store_type"])

    df_tgt = pd.read_excel(os.path.join(RAW_MASTER, "sales_target.xlsx")).rename(columns=VN_TO_SQL_TARGET)
    copy_df_to_table(conn, df_tgt, "raw.sales_target_raw",
                     ["target_month", "channel", "region", "target_net_revenue_vnd", "target_gross_margin_pct"])

    print(f"[MASTER] Loaded products ({len(df_prod)}), customers ({len(df_cust)}), stores ({len(df_store)}), targets ({len(df_tgt)})")


def load_new_order_files(conn, reset_raw: bool = False):
    if reset_raw:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE raw.orders_raw, raw.etl_file_log;")
        conn.commit()
        print("[RESET] Cleared raw.orders_raw and raw.etl_file_log for full reload.")

    with conn.cursor() as cur:
        cur.execute("SELECT file_name FROM raw.etl_file_log")
        loaded = {r[0] for r in cur.fetchall()}

    order_files = sorted(glob.glob(os.path.join(RAW_BACKFILL, "orders_*.csv"))) + \
                  sorted(glob.glob(os.path.join(RAW_DAILY, "orders_*.csv")))

    cols = [
        "order_id", "line_no", "order_timestamp", "sku_id", "customer_id",
        "store_id", "channel", "shipping_province", "payment_method",
        "order_status", "quantity", "unit_list_price_vnd", "discount_amount_vnd",
        "platform_fee_vnd", "shipping_fee_vnd", "is_flash_sale", "source_file"
    ]

    new_files_count = 0
    total_new_rows = 0
    t0 = time.time()
    for path in order_files:
        fname = os.path.basename(path)
        if fname in loaded:
            continue
        df = pd.read_csv(path, dtype=str, keep_default_na=True, encoding="utf-8-sig").rename(columns=VN_TO_SQL_ORDER)
        df["source_file"] = fname
        copy_df_to_table(conn, df, "raw.orders_raw", cols)
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO raw.etl_file_log (file_name, file_type, rows_loaded) VALUES (%s, %s, %s)",
                (fname, "orders", len(df)),
            )
        conn.commit()
        new_files_count += 1
        total_new_rows += len(df)

    print(f"[INGEST] Loaded {new_files_count} new CSV files ({total_new_rows:,} rows) in {time.time() - t0:.2f}s")


def print_qa_summary(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM mart.vw_data_quality_summary;")
        cols = [d[0] for d in cur.description]
        row = cur.fetchone()
    print("\n=== DATA QUALITY QA SUMMARY (mart.vw_data_quality_summary) ===")
    for k, v in zip(cols, row):
        print(f"  {k:30s}: {v}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--create-db", action="store_true")
    parser.add_argument("--reset-raw", action="store_true")
    args = parser.parse_args()

    cfg = load_env(ENV_PATH)
    if not cfg["PG_PASSWORD"]:
        raise RuntimeError(f"Please configure {ENV_PATH}")

    if args.create_db:
        ensure_database(cfg)

    conn = psycopg2.connect(
        host=cfg["PG_HOST"], port=cfg["PG_PORT"], dbname=cfg["PG_DB"],
        user=cfg["PG_USER"], password=cfg["PG_PASSWORD"]
    )
    try:
        run_sql_file(conn, os.path.join(SQL_DIR, "01_init_schemas.sql"))
        load_master_tables(conn)
        load_new_order_files(conn, reset_raw=args.reset_raw)
        run_sql_file(conn, os.path.join(SQL_DIR, "02_staging_clean.sql"))
        run_sql_file(conn, os.path.join(SQL_DIR, "03_mart_star_schema.sql"))
        print_qa_summary(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
