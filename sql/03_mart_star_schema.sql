-- ============================================================================
-- 03_mart_star_schema.sql
-- Build BI-ready Star Schema in schema `mart` + Vietnamese BI Views (`vw_bi_*`)
-- Grain of fact_order_items: 1 row = 1 SKU line item inside 1 order
-- ============================================================================

-- 1. Dim Date (2025-01-01 to 2027-12-31)
DROP TABLE IF EXISTS mart.dim_date CASCADE;
CREATE TABLE mart.dim_date AS
SELECT
    d::DATE AS date_key,
    EXTRACT(YEAR FROM d)::INTEGER AS year,
    EXTRACT(QUARTER FROM d)::INTEGER AS quarter,
    'Q' || EXTRACT(QUARTER FROM d)::TEXT || '-' || EXTRACT(YEAR FROM d)::TEXT AS year_quarter,
    EXTRACT(MONTH FROM d)::INTEGER AS month_no,
    TO_CHAR(d, 'YYYY-MM') AS year_month,
    DATE_TRUNC('month', d)::DATE AS month_start_date,
    EXTRACT(DAY FROM d)::INTEGER AS day_of_month,
    EXTRACT(ISODOW FROM d)::INTEGER AS day_of_week,
    CASE EXTRACT(ISODOW FROM d)
        WHEN 1 THEN 'Thứ 2' WHEN 2 THEN 'Thứ 3' WHEN 3 THEN 'Thứ 4'
        WHEN 4 THEN 'Thứ 5' WHEN 5 THEN 'Thứ 6' WHEN 6 THEN 'Thứ 7'
        ELSE 'Chủ Nhật'
    END AS day_name_vn,
    (EXTRACT(ISODOW FROM d) IN (6, 7)) AS is_weekend,
    (EXTRACT(MONTH FROM d) = EXTRACT(DAY FROM d) AND EXTRACT(MONTH FROM d) >= 3) AS is_double_day_campaign
FROM GENERATE_SERIES('2025-01-01'::DATE, '2027-12-31'::DATE, '1 day'::INTERVAL) d;

ALTER TABLE mart.dim_date ADD PRIMARY KEY (date_key);

-- 2. Dim Product
DROP TABLE IF EXISTS mart.dim_product CASCADE;
CREATE TABLE mart.dim_product AS
SELECT
    sku_id,
    product_name_clean AS product_name,
    category,
    sub_category,
    brand,
    is_unbranded,
    list_price_vnd,
    unit_cost_vnd,
    is_cost_imputed,
    is_active
FROM staging.stg_products;

ALTER TABLE mart.dim_product ADD PRIMARY KEY (sku_id);

-- 3. Dim Customer
DROP TABLE IF EXISTS mart.dim_customer CASCADE;
CREATE TABLE mart.dim_customer AS
SELECT
    TRIM(customer_id) AS customer_id,
    TRIM(customer_name) AS customer_name,
    TRIM(customer_segment) AS customer_segment,
    TRIM(province) AS province,
    TRIM(region) AS region,
    signup_date::DATE AS signup_date
FROM raw.customers_raw
UNION ALL
SELECT
    'KH_WALKIN', 'Khách lẻ tại cửa hàng', 'Khách vãng lai', 'Không xác định', 'Không xác định', NULL::DATE;

ALTER TABLE mart.dim_customer ADD PRIMARY KEY (customer_id);

-- 4. Dim Store
DROP TABLE IF EXISTS mart.dim_store CASCADE;
CREATE TABLE mart.dim_store AS
SELECT
    UPPER(TRIM(store_id)) AS store_id,
    TRIM(store_name) AS store_name,
    TRIM(province) AS province,
    TRIM(region) AS region,
    TRIM(store_type) AS store_type
FROM raw.stores_raw;

ALTER TABLE mart.dim_store ADD PRIMARY KEY (store_id);

-- 5. Fact Sales Target
DROP TABLE IF EXISTS mart.fact_sales_target CASCADE;
CREATE TABLE mart.fact_sales_target AS
SELECT
    target_month::DATE AS month_start_date,
    TRIM(channel) AS channel,
    TRIM(region) AS region,
    target_net_revenue_vnd,
    target_gross_margin_pct
FROM raw.sales_target_raw;

-- 6. Fact Order Items (handles both English & Vietnamese order_status seamlessly)
DROP TABLE IF EXISTS mart.fact_order_items CASCADE;
CREATE TABLE mart.fact_order_items AS
SELECT
    o.order_id,
    o.line_no,
    o.order_date AS date_key,
    DATE_TRUNC('month', o.order_date)::DATE AS month_start_date,
    o.order_ts,
    o.sku_id,
    o.customer_id,
    o.store_id,
    o.channel,
    o.shipping_province,
    o.shipping_region,
    o.payment_method,
    o.order_status,
    (o.order_status IN ('Completed', 'Hoàn thành')) AS is_completed,
    (o.order_status IN ('Cancelled', 'Returned', 'Đã hủy', 'Hoàn hàng')) AS is_cancelled_or_returned,
    o.is_flash_sale,
    o.quantity,
    o.unit_list_price_vnd,
    p.unit_cost_vnd,
    o.gross_revenue_vnd,
    o.discount_amount_vnd,
    o.net_revenue_vnd,
    (p.unit_cost_vnd * o.quantity) AS cogs_vnd,
    o.platform_fee_vnd,
    o.shipping_fee_vnd,
    CASE WHEN o.order_status IN ('Completed', 'Hoàn thành') THEN o.net_revenue_vnd ELSE 0 END AS recognized_net_revenue_vnd,
    CASE WHEN o.order_status IN ('Completed', 'Hoàn thành') THEN (p.unit_cost_vnd * o.quantity) ELSE 0 END AS recognized_cogs_vnd,
    CASE WHEN o.order_status IN ('Completed', 'Hoàn thành')
         THEN (o.net_revenue_vnd - p.unit_cost_vnd * o.quantity)
         ELSE 0
    END AS gross_profit_vnd,
    CASE WHEN o.order_status IN ('Completed', 'Hoàn thành')
         THEN (o.net_revenue_vnd - p.unit_cost_vnd * o.quantity - o.platform_fee_vnd)
         ELSE -o.shipping_fee_vnd
    END AS contribution_profit_vnd
FROM staging.stg_orders_clean o
LEFT JOIN mart.dim_product p ON o.sku_id = p.sku_id;

ALTER TABLE mart.fact_order_items ADD PRIMARY KEY (order_id, line_no);
CREATE INDEX idx_fact_date ON mart.fact_order_items (date_key);
CREATE INDEX idx_fact_sku ON mart.fact_order_items (sku_id);
CREATE INDEX idx_fact_channel ON mart.fact_order_items (channel);
CREATE INDEX idx_fact_store ON mart.fact_order_items (store_id);

-- 7. Data Quality QA Summary View (English + Vietnamese BI alias)
CREATE OR REPLACE VIEW mart.vw_data_quality_summary AS
SELECT
    (SELECT COUNT(*) FROM raw.orders_raw) AS total_raw_rows,
    (SELECT COUNT(*) FROM staging.stg_orders_parsed) AS rows_after_dedup,
    (SELECT COUNT(*) FROM raw.orders_raw) - (SELECT COUNT(*) FROM staging.stg_orders_parsed) AS duplicate_rows_removed,
    (SELECT COUNT(*) FROM staging.quarantine_orders) AS quarantine_rows,
    (SELECT COUNT(*) FROM mart.fact_order_items) AS clean_mart_rows,
    (SELECT COUNT(*) FROM mart.dim_product WHERE is_cost_imputed) AS products_with_imputed_cost,
    (SELECT MIN(date_key) FROM mart.fact_order_items) AS min_order_date,
    (SELECT MAX(date_key) FROM mart.fact_order_items) AS max_order_date,
    NOW() AS checked_at;

-- ============================================================================
-- 8. VIETNAMESE BI SEMANTIC VIEWS (SCHEMA CONTRACT SIÊU GỌN: 38 CỘT CỐT LÕI)
-- Loại bỏ toàn bộ cột không tham gia Star Schema, DAX hay Visual 3 tầng
-- (Bảng vật lý mart.fact_* / mart.dim_* vẫn giữ nguyên đầy đủ làm kho gốc)
-- ============================================================================

DROP VIEW IF EXISTS mart.vw_bi_don_hang;
CREATE VIEW mart.vw_bi_don_hang AS
SELECT
    order_id                    AS "Mã đơn hàng",
    date_key                    AS "Ngày đặt hàng",
    sku_id                      AS "Mã sản phẩm (SKU)",
    customer_id                 AS "Mã khách hàng",
    store_id                    AS "Mã cửa hàng",
    channel                     AS "Kênh bán",
    shipping_region             AS "Khu vực giao hàng",
    payment_method              AS "Phương thức thanh toán",
    is_completed                AS "Đơn hoàn thành",
    is_cancelled_or_returned    AS "Đơn hủy/hoàn",
    gross_revenue_vnd           AS "Doanh số gộp GMV (VNĐ)",
    discount_amount_vnd         AS "Tiền chiết khấu (VNĐ)",
    platform_fee_vnd            AS "Phí sàn (VNĐ)",
    recognized_net_revenue_vnd  AS "Doanh thu thuần thực nhận (VNĐ)",
    gross_profit_vnd            AS "Lợi nhuận gộp (VNĐ)",
    contribution_profit_vnd     AS "Lợi nhuận đóng góp (VNĐ)"
FROM mart.fact_order_items;

DROP VIEW IF EXISTS mart.vw_bi_ngay;
CREATE VIEW mart.vw_bi_ngay AS
SELECT
    date_key                AS "Ngày",
    year                    AS "Năm",
    month_no                AS "Tháng",
    year_month              AS "Năm-Tháng",
    month_start_date        AS "Đầu tháng",
    is_weekend              AS "Cuối tuần",
    is_double_day_campaign  AS "Ngày đôi khuyến mãi"
FROM mart.dim_date;

DROP VIEW IF EXISTS mart.vw_bi_san_pham;
CREATE VIEW mart.vw_bi_san_pham AS
SELECT
    sku_id          AS "Mã sản phẩm (SKU)",
    product_name    AS "Tên sản phẩm",
    category        AS "Ngành hàng",
    is_cost_imputed AS "Giá vốn nội suy"
FROM mart.dim_product;

DROP VIEW IF EXISTS mart.vw_bi_khach_hang;
CREATE VIEW mart.vw_bi_khach_hang AS
SELECT
    customer_id      AS "Mã khách hàng",
    customer_segment AS "Hạng khách hàng",
    region           AS "Khu vực"
FROM mart.dim_customer;

DROP VIEW IF EXISTS mart.vw_bi_cua_hang;
CREATE VIEW mart.vw_bi_cua_hang AS
SELECT
    store_id    AS "Mã cửa hàng",
    store_name  AS "Tên cửa hàng",
    province    AS "Tỉnh/Thành phố",
    store_type  AS "Loại hình"
FROM mart.dim_store;

DROP VIEW IF EXISTS mart.vw_bi_muc_tieu;
CREATE VIEW mart.vw_bi_muc_tieu AS
SELECT
    month_start_date        AS "Đầu tháng",
    channel                 AS "Kênh bán",
    region                  AS "Khu vực",
    target_net_revenue_vnd  AS "Mục tiêu doanh thu thuần (VNĐ)"
FROM mart.fact_sales_target;

DROP VIEW IF EXISTS mart.vw_bi_chat_luong_du_lieu;
CREATE VIEW mart.vw_bi_chat_luong_du_lieu AS
SELECT
    total_raw_rows             AS "Tổng dòng thô (Raw)",
    rows_after_dedup           AS "Dòng sau khử trùng",
    duplicate_rows_removed     AS "Dòng trùng đã loại",
    quarantine_rows            AS "Dòng lỗi bị cách ly",
    clean_mart_rows            AS "Dòng sạch vào BI (Mart)",
    products_with_imputed_cost AS "SKU nội suy giá vốn",
    min_order_date             AS "Từ ngày",
    max_order_date             AS "Đến ngày",
    checked_at                 AS "Thời điểm kiểm tra"
FROM mart.vw_data_quality_summary;
