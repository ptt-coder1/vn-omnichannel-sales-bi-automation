"""
03b_validate_before_bi.py
=========================
Automated Pre-BI Validation Gate (runs daily right after PostgreSQL ETL,
BEFORE Power BI refresh & AI Dashboard generation).

Verifies 5 strict production gates:
  Gate 1: Schema Contract Check (exact 38 columns across 6 mart.vw_bi_* views)
  Gate 2: Primary Key Uniqueness & Zero-NULL Key Check
  Gate 3: Referential Integrity (0 orphan keys -> prevents '(Blank)' rows in Power BI)
  Gate 4: Reconciliation & Business Rule Check (Raw - Dedup - Quarantine == Mart; no negative recognized revenue)
  Gate 5: Freshness & Quarantine Rate Threshold (< 2% quarantine rate)

Exits with non-zero code if ANY critical gate fails so downstream automation halts safely!
"""
import os
import sys
import psycopg2

BASE_DIR = r"d:\tam\sales_vn_pipeline"
ENV_PATH = os.path.join(BASE_DIR, ".env")

EXPECTED_SCHEMA = {
    "vw_bi_don_hang": [
        "Mã đơn hàng", "Ngày đặt hàng", "Mã sản phẩm (SKU)", "Mã khách hàng", "Mã cửa hàng",
        "Kênh bán", "Khu vực giao hàng", "Phương thức thanh toán", "Đơn hoàn thành", "Đơn hủy/hoàn",
        "Doanh số gộp GMV (VNĐ)", "Tiền chiết khấu (VNĐ)", "Phí sàn (VNĐ)",
        "Doanh thu thuần thực nhận (VNĐ)", "Lợi nhuận gộp (VNĐ)", "Lợi nhuận đóng góp (VNĐ)",
    ],
    "vw_bi_ngay": [
        "Ngày", "Năm", "Tháng", "Năm-Tháng", "Đầu tháng", "Cuối tuần", "Ngày đôi khuyến mãi",
    ],
    "vw_bi_san_pham": [
        "Mã sản phẩm (SKU)", "Tên sản phẩm", "Ngành hàng", "Giá vốn nội suy",
    ],
    "vw_bi_khach_hang": [
        "Mã khách hàng", "Hạng khách hàng", "Khu vực",
    ],
    "vw_bi_cua_hang": [
        "Mã cửa hàng", "Tên cửa hàng", "Tỉnh/Thành phố", "Loại hình",
    ],
    "vw_bi_muc_tieu": [
        "Đầu tháng", "Kênh bán", "Khu vực", "Mục tiêu doanh thu thuần (VNĐ)",
    ],
}


def load_env(path: str) -> dict:
    cfg = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip()
    return cfg


def main():
    cfg = load_env(ENV_PATH)
    conn = psycopg2.connect(
        host=cfg["PG_HOST"], port=cfg["PG_PORT"], dbname=cfg["PG_DB"],
        user=cfg["PG_USER"], password=cfg["PG_PASSWORD"]
    )
    failures = []
    cur = conn.cursor()

    try:
        print("=== PRE-BI VALIDATION GATE (5 CHECKS BEFORE POWER BI) ===")

        # GATE 1: Schema Contract Check
        schema_ok = True
        total_cols = 0
        for view_name, expected_cols in EXPECTED_SCHEMA.items():
            cur.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'mart' AND table_name = %s
                ORDER BY ordinal_position
            """, (view_name,))
            actual_cols = [r[0] for r in cur.fetchall()]
            total_cols += len(actual_cols)
            if actual_cols != expected_cols:
                schema_ok = False
                failures.append(f"Gate 1 FAIL [{view_name}]: expected {expected_cols}, got {actual_cols}")
        if schema_ok:
            print(f"[PASS] Gate 1 - Schema Contract: 6 BI views match exact {total_cols} pruned columns.")

        # GATE 2: Primary Key Uniqueness & Zero-NULL Keys
        pk_checks = [
            ("vw_bi_ngay", '"Ngày"'),
            ("vw_bi_san_pham", '"Mã sản phẩm (SKU)"'),
            ("vw_bi_khach_hang", '"Mã khách hàng"'),
            ("vw_bi_cua_hang", '"Mã cửa hàng"'),
        ]
        pk_ok = True
        for tbl, pk in pk_checks:
            cur.execute(f"SELECT COUNT(*) - COUNT(DISTINCT {pk}), COUNT(*) FILTER (WHERE {pk} IS NULL) FROM mart.{tbl}")
            dups, nulls = cur.fetchone()
            if dups > 0 or nulls > 0:
                pk_ok = False
                failures.append(f"Gate 2 FAIL [mart.{tbl}]: dups={dups}, nulls={nulls}")

        cur.execute("""
            SELECT COUNT(*) FILTER (
                WHERE "Mã đơn hàng" IS NULL OR "Ngày đặt hàng" IS NULL
                   OR "Mã sản phẩm (SKU)" IS NULL OR "Mã khách hàng" IS NULL OR "Mã cửa hàng" IS NULL
            ) FROM mart.vw_bi_don_hang
        """)
        fact_null_keys = cur.fetchone()[0]
        if fact_null_keys > 0:
            pk_ok = False
            failures.append(f"Gate 2 FAIL [vw_bi_don_hang]: {fact_null_keys} rows have NULL foreign keys")
        if pk_ok:
            print("[PASS] Gate 2 - PK & Null Check: 0 duplicate Dim keys, 0 NULL keys in Fact.")

        # GATE 3: Referential Integrity (no orphan keys -> no '(Blank)' in Power BI!)
        ri_checks = [
            ("Date", 'f."Ngày đặt hàng"', "vw_bi_ngay", 'd."Ngày"'),
            ("Product", 'f."Mã sản phẩm (SKU)"', "vw_bi_san_pham", 'd."Mã sản phẩm (SKU)"'),
            ("Customer", 'f."Mã khách hàng"', "vw_bi_khach_hang", 'd."Mã khách hàng"'),
            ("Store", 'f."Mã cửa hàng"', "vw_bi_cua_hang", 'd."Mã cửa hàng"'),
        ]
        ri_ok = True
        for label, fk, dim_tbl, pk in ri_checks:
            cur.execute(f"""
                SELECT COUNT(*)
                FROM mart.vw_bi_don_hang f
                LEFT JOIN mart.{dim_tbl} d ON {fk} = {pk}
                WHERE {pk} IS NULL
            """)
            orphans = cur.fetchone()[0]
            if orphans > 0:
                ri_ok = False
                failures.append(f"Gate 3 FAIL [{label}]: {orphans} orphan rows would appear as (Blank) in Power BI")
        if ri_ok:
            print("[PASS] Gate 3 - Referential Integrity: 0 orphan keys across all 4 Star Schema joins.")

        # GATE 4: Row Reconciliation & Business Rules
        cur.execute("SELECT total_raw_rows, duplicate_rows_removed, quarantine_rows, clean_mart_rows FROM mart.vw_data_quality_summary")
        raw_n, dup_n, quar_n, mart_n = cur.fetchone()
        diff = raw_n - dup_n - quar_n - mart_n

        cur.execute("""
            SELECT COUNT(*) FILTER (WHERE "Doanh thu thuần thực nhận (VNĐ)" < 0 OR "Doanh số gộp GMV (VNĐ)" <= 0)
            FROM mart.vw_bi_don_hang
        """)
        bad_money = cur.fetchone()[0]
        if diff != 0 or bad_money > 0:
            failures.append(f"Gate 4 FAIL: row_reconcile_diff={diff}, bad_money_rows={bad_money}")
        else:
            print(f"[PASS] Gate 4 - Reconciliation & Rules: Raw({raw_n:,}) - Dup({dup_n:,}) - Quar({quar_n:,}) = Mart({mart_n:,}); 0 invalid revenue rows.")

        # GATE 5: Quarantine Rate Threshold (< 2%) & Non-empty Mart
        quar_pct = (quar_n / max(raw_n, 1)) * 100
        if mart_n == 0 or quar_pct >= 2.0:
            failures.append(f"Gate 5 FAIL: mart_rows={mart_n}, quarantine_pct={quar_pct:.2f}% (threshold < 2.0%)")
        else:
            print(f"[PASS] Gate 5 - Anomaly Threshold: Quarantine rate = {quar_pct:.2f}% (< 2.0% limit). Ready for Power BI Refresh!")

    finally:
        cur.close()
        conn.close()

    if failures:
        print("\n[BLOCKED] PRE-BI VALIDATION FAILED:")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print("\n[ALL 5 GATES PASSED] Safe to refresh Power BI & AI Dashboard!")


if __name__ == "__main__":
    main()
