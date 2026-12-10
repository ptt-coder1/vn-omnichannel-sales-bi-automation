-- ============================================================================
-- 01_init_schemas.sql
-- Initialize Data Warehouse schemas & RAW landing tables in PostgreSQL 18
-- Database: sales_vn_dwh
-- Architecture: raw (unmodified landing) -> staging (cleaned) -> mart (Star Schema)
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS mart;

-- 1. Pipeline Audit Log (tracks every file loaded to guarantee idempotency)
CREATE TABLE IF NOT EXISTS raw.etl_file_log (
    file_name       TEXT PRIMARY KEY,
    file_type       TEXT NOT NULL,
    rows_loaded     INTEGER NOT NULL,
    loaded_at       TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 2. Raw Order Line Items (all TEXT/flexible types so dirty raw files NEVER break load)
CREATE TABLE IF NOT EXISTS raw.orders_raw (
    order_id            TEXT,
    line_no             TEXT,
    order_timestamp     TEXT,
    sku_id              TEXT,
    customer_id         TEXT,
    store_id            TEXT,
    channel             TEXT,
    shipping_province   TEXT,
    payment_method      TEXT,
    order_status        TEXT,
    quantity            TEXT,
    unit_list_price_vnd TEXT,
    discount_amount_vnd TEXT,
    platform_fee_vnd    TEXT,
    shipping_fee_vnd    TEXT,
    is_flash_sale       TEXT,
    source_file         TEXT NOT NULL,
    ingested_at         TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 3. Raw Master Tables
CREATE TABLE IF NOT EXISTS raw.products_raw (
    sku_id          TEXT,
    product_name    TEXT,
    category        TEXT,
    sub_category    TEXT,
    brand           TEXT,
    list_price_vnd  NUMERIC,
    unit_cost_vnd   NUMERIC,
    is_active       BOOLEAN,
    ingested_at     TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.customers_raw (
    customer_id      TEXT,
    customer_name    TEXT,
    customer_segment TEXT,
    province         TEXT,
    region           TEXT,
    signup_date      TEXT,
    ingested_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.stores_raw (
    store_id    TEXT,
    store_name  TEXT,
    province    TEXT,
    region      TEXT,
    store_type  TEXT,
    ingested_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.sales_target_raw (
    target_month            TEXT,
    channel                 TEXT,
    region                  TEXT,
    target_net_revenue_vnd  BIGINT,
    target_gross_margin_pct NUMERIC(6,4),
    ingested_at             TIMESTAMP NOT NULL DEFAULT NOW()
);
