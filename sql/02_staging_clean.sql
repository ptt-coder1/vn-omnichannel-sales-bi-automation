-- ============================================================================
-- 02_staging_clean.sql
-- Transform raw -> staging:
--   1) Standardize messy Vietnamese province names & regions
--   2) Parse mixed timestamp formats (YYYY-MM-DD HH:MI:SS, DD/MM/YYYY, YYYY/MM/DD)
--   3) Deduplicate exact/retry order lines by (order_id, line_no)
--   4) Clean product titles (strip promo brackets) & impute missing unit_cost with flag
--   5) Quarantine anomalous lines (qty <= 0, price <= 0, discount > gross) for QA audit
-- ============================================================================

-- Province lookup standardization table
DROP TABLE IF EXISTS staging.province_mapping CASCADE;
CREATE TABLE staging.province_mapping (
    raw_name_norm   TEXT PRIMARY KEY,
    clean_province  TEXT NOT NULL,
    clean_region    TEXT NOT NULL
);

INSERT INTO staging.province_mapping (raw_name_norm, clean_province, clean_region) VALUES
('hồ chí minh', 'Hồ Chí Minh', 'Miền Nam'),
('tp.hcm', 'Hồ Chí Minh', 'Miền Nam'),
('tp. hcm', 'Hồ Chí Minh', 'Miền Nam'),
('hcm', 'Hồ Chí Minh', 'Miền Nam'),
('ho chi minh', 'Hồ Chí Minh', 'Miền Nam'),
('hà nội', 'Hà Nội', 'Miền Bắc'),
('ha noi', 'Hà Nội', 'Miền Bắc'),
('hn', 'Hà Nội', 'Miền Bắc'),
('tp hà nội', 'Hà Nội', 'Miền Bắc'),
('đà nẵng', 'Đà Nẵng', 'Miền Trung'),
('da nang', 'Đà Nẵng', 'Miền Trung'),
('dn', 'Đà Nẵng', 'Miền Trung'),
('tp. đà nẵng', 'Đà Nẵng', 'Miền Trung'),
('bình dương', 'Bình Dương', 'Miền Nam'),
('binh duong', 'Bình Dương', 'Miền Nam'),
('bd', 'Bình Dương', 'Miền Nam'),
('đồng nai', 'Đồng Nai', 'Miền Nam'),
('dong nai', 'Đồng Nai', 'Miền Nam'),
('hải phòng', 'Hải Phòng', 'Miền Bắc'),
('hai phong', 'Hải Phòng', 'Miền Bắc'),
('hp', 'Hải Phòng', 'Miền Bắc'),
('cần thơ', 'Cần Thơ', 'Miền Nam'),
('can tho', 'Cần Thơ', 'Miền Nam'),
('ct', 'Cần Thơ', 'Miền Nam'),
('bắc ninh', 'Bắc Ninh', 'Miền Bắc'),
('bac ninh', 'Bắc Ninh', 'Miền Bắc'),
('khánh hòa', 'Khánh Hòa', 'Miền Trung'),
('khanh hoa', 'Khánh Hòa', 'Miền Trung'),
('nha trang', 'Khánh Hòa', 'Miền Trung'),
('nghệ an', 'Nghệ An', 'Miền Trung'),
('nghe an', 'Nghệ An', 'Miền Trung'),
('thừa thiên huế', 'Thừa Thiên Huế', 'Miền Trung'),
('thua thien hue', 'Thừa Thiên Huế', 'Miền Trung'),
('huế', 'Thừa Thiên Huế', 'Miền Trung');

-- 1. Clean Products (strip [Promo] tags, standardize NULL brand, impute missing cost with flag)
DROP TABLE IF EXISTS staging.stg_products CASCADE;
CREATE TABLE staging.stg_products AS
WITH cat_median_ratio AS (
    SELECT
        category,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY unit_cost_vnd / NULLIF(list_price_vnd, 0)) AS median_cogs_ratio
    FROM raw.products_raw
    WHERE unit_cost_vnd IS NOT NULL AND list_price_vnd > 0
    GROUP BY category
)
SELECT
    UPPER(TRIM(p.sku_id)) AS sku_id,
    TRIM(REGEXP_REPLACE(REGEXP_REPLACE(p.product_name, '^(\[[^\]]+\]|\([^\)]+\)|HOT\s*-\s*)\s*', '', 'gi'), '\s+', ' ', 'g')) AS product_name_clean,
    TRIM(p.product_name) AS product_name_raw,
    TRIM(p.category) AS category,
    TRIM(p.sub_category) AS sub_category,
    COALESCE(NULLIF(TRIM(p.brand), ''), 'Không thương hiệu (OEM)') AS brand,
    (NULLIF(TRIM(p.brand), '') IS NULL) AS is_unbranded,
    p.list_price_vnd::BIGINT AS list_price_vnd,
    CASE
        WHEN p.unit_cost_vnd IS NOT NULL THEN p.unit_cost_vnd::BIGINT
        ELSE ROUND((p.list_price_vnd * cm.median_cogs_ratio) / 1000.0)::BIGINT * 1000
    END AS unit_cost_vnd,
    (p.unit_cost_vnd IS NULL) AS is_cost_imputed,
    COALESCE(p.is_active, TRUE) AS is_active
FROM raw.products_raw p
LEFT JOIN cat_median_ratio cm ON p.category = cm.category;

-- 2. Parse, Deduplicate & Validate Raw Orders
DROP TABLE IF EXISTS staging.stg_orders_parsed CASCADE;
CREATE TABLE staging.stg_orders_parsed AS
WITH parsed AS (
    SELECT
        TRIM(o.order_id) AS order_id,
        NULLIF(TRIM(o.line_no), '')::INTEGER AS line_no,
        CASE
            WHEN o.order_timestamp ~ '^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$'
                THEN TO_TIMESTAMP(o.order_timestamp, 'YYYY-MM-DD HH24:MI:SS')
            WHEN o.order_timestamp ~ '^\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}$'
                THEN TO_TIMESTAMP(o.order_timestamp, 'DD/MM/YYYY HH24:MI:SS')
            WHEN o.order_timestamp ~ '^\d{4}/\d{2}/\d{2}$'
                THEN TO_TIMESTAMP(o.order_timestamp, 'YYYY/MM/DD')
            ELSE NULL
        END AS order_ts,
        UPPER(TRIM(o.sku_id)) AS sku_id,
        COALESCE(NULLIF(TRIM(o.customer_id), ''), 'KH_WALKIN') AS customer_id,
        UPPER(TRIM(o.store_id)) AS store_id,
        TRIM(o.channel) AS channel,
        COALESCE(pm.clean_province, TRIM(o.shipping_province)) AS shipping_province,
        COALESCE(pm.clean_region, 'Khác') AS shipping_region,
        TRIM(o.payment_method) AS payment_method,
        TRIM(o.order_status) AS order_status,
        NULLIF(TRIM(o.quantity), '')::INTEGER AS quantity,
        NULLIF(TRIM(o.unit_list_price_vnd), '')::BIGINT AS unit_list_price_vnd,
        COALESCE(NULLIF(TRIM(o.discount_amount_vnd), '')::BIGINT, 0) AS discount_amount_vnd,
        COALESCE(NULLIF(TRIM(o.platform_fee_vnd), '')::BIGINT, 0) AS platform_fee_vnd,
        COALESCE(NULLIF(TRIM(o.shipping_fee_vnd), '')::BIGINT, 0) AS shipping_fee_vnd,
        (LOWER(TRIM(o.is_flash_sale)) IN ('true', 't', '1', 'yes')) AS is_flash_sale,
        o.source_file,
        o.ingested_at,
        ROW_NUMBER() OVER (
            PARTITION BY TRIM(o.order_id), NULLIF(TRIM(o.line_no), '')::INTEGER
            ORDER BY o.ingested_at DESC
        ) AS rn
    FROM raw.orders_raw o
    LEFT JOIN staging.province_mapping pm
        ON LOWER(TRIM(o.shipping_province)) = pm.raw_name_norm
)
SELECT * FROM parsed WHERE rn = 1;

-- 3. Quarantine anomalous rows (NEVER silently drop without logging!)
DROP TABLE IF EXISTS staging.quarantine_orders CASCADE;
CREATE TABLE staging.quarantine_orders AS
SELECT
    *,
    CASE
        WHEN order_ts IS NULL THEN 'INVALID_TIMESTAMP'
        WHEN quantity IS NULL OR quantity <= 0 THEN 'NON_POSITIVE_QTY'
        WHEN unit_list_price_vnd IS NULL OR unit_list_price_vnd <= 0 THEN 'NON_POSITIVE_PRICE'
        WHEN discount_amount_vnd < 0 OR discount_amount_vnd > (unit_list_price_vnd * quantity) THEN 'DISCOUNT_EXCEEDS_GROSS'
        ELSE 'OTHER'
    END AS quarantine_reason
FROM staging.stg_orders_parsed
WHERE order_ts IS NULL
   OR quantity IS NULL OR quantity <= 0
   OR unit_list_price_vnd IS NULL OR unit_list_price_vnd <= 0
   OR discount_amount_vnd < 0
   OR discount_amount_vnd > (unit_list_price_vnd * quantity);

-- 4. Clean Valid Staging Orders (ready for Mart)
DROP TABLE IF EXISTS staging.stg_orders_clean CASCADE;
CREATE TABLE staging.stg_orders_clean AS
SELECT
    order_id,
    line_no,
    order_ts,
    order_ts::DATE AS order_date,
    sku_id,
    customer_id,
    store_id,
    channel,
    shipping_province,
    shipping_region,
    payment_method,
    order_status,
    quantity,
    unit_list_price_vnd,
    (unit_list_price_vnd * quantity) AS gross_revenue_vnd,
    discount_amount_vnd,
    (unit_list_price_vnd * quantity - discount_amount_vnd) AS net_revenue_vnd,
    platform_fee_vnd,
    shipping_fee_vnd,
    is_flash_sale,
    source_file
FROM staging.stg_orders_parsed
WHERE order_ts IS NOT NULL
  AND quantity > 0
  AND unit_list_price_vnd > 0
  AND discount_amount_vnd >= 0
  AND discount_amount_vnd <= (unit_list_price_vnd * quantity);

CREATE INDEX IF NOT EXISTS idx_stg_orders_date ON staging.stg_orders_clean (order_date);
CREATE INDEX IF NOT EXISTS idx_stg_orders_sku ON staging.stg_orders_clean (sku_id);
