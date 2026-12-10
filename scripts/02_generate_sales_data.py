"""
Calibrated Vietnamese Omnichannel Sales Data Generator (Vietnamese Raw Headers)
===============================================================================
Benchmarked against real shopee.vn (VND) product & discount distributions
from reference_github/shopee-products.csv.
ALL exported raw CSV & Excel files use realistic Vietnamese column headers
(mirroring real exports from KiotViet / Sapo / Haravan / Shopee Seller Center).

Usage:
  python 02_generate_sales_data.py --mode backfill --rows 650000
  python 02_generate_sales_data.py --mode daily --date 2026-12-02
"""
import argparse
import os
from datetime import datetime
import numpy as np
import pandas as pd

BASE_DIR = r"d:\tam\sales_vn_pipeline"
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
BACKFILL_DIR = os.path.join(RAW_DIR, "backfill")
DAILY_DIR = os.path.join(RAW_DIR, "daily")
MASTER_DIR = os.path.join(RAW_DIR, "master")

for d in (BACKFILL_DIR, DAILY_DIR, MASTER_DIR):
    os.makedirs(d, exist_ok=True)

# Vietnamese header mappings (internal -> exported raw file column name)
ORDER_VN_COLS = {
    "order_id": "Mã đơn hàng",
    "line_no": "STT dòng",
    "order_timestamp": "Thời gian đặt hàng",
    "sku_id": "Mã sản phẩm (SKU)",
    "customer_id": "Mã khách hàng",
    "store_id": "Mã cửa hàng",
    "channel": "Kênh bán",
    "shipping_province": "Tỉnh/TP giao hàng",
    "payment_method": "Phương thức thanh toán",
    "order_status": "Trạng thái đơn",
    "quantity": "Số lượng",
    "unit_list_price_vnd": "Đơn giá niêm yết (VNĐ)",
    "discount_amount_vnd": "Tiền chiết khấu (VNĐ)",
    "platform_fee_vnd": "Phí sàn (VNĐ)",
    "shipping_fee_vnd": "Phí vận chuyển (VNĐ)",
    "is_flash_sale": "Flash Sale",
}

PRODUCT_VN_COLS = {
    "sku_id": "Mã sản phẩm (SKU)",
    "product_name": "Tên sản phẩm",
    "category": "Ngành hàng",
    "sub_category": "Nhóm hàng con",
    "brand": "Thương hiệu",
    "list_price_vnd": "Giá niêm yết (VNĐ)",
    "unit_cost_vnd": "Giá vốn (VNĐ)",
    "is_active": "Đang kinh doanh",
}

CUSTOMER_VN_COLS = {
    "customer_id": "Mã khách hàng",
    "customer_name": "Tên khách hàng",
    "customer_segment": "Hạng khách hàng",
    "province": "Tỉnh/Thành phố",
    "region": "Khu vực",
    "signup_date": "Ngày đăng ký",
}

STORE_VN_COLS = {
    "store_id": "Mã cửa hàng",
    "store_name": "Tên cửa hàng",
    "province": "Tỉnh/Thành phố",
    "region": "Khu vực",
    "store_type": "Loại hình",
}

TARGET_VN_COLS = {
    "target_month": "Tháng mục tiêu",
    "channel": "Kênh bán",
    "region": "Khu vực",
    "target_net_revenue_vnd": "Mục tiêu doanh thu thuần (VNĐ)",
    "target_gross_margin_pct": "Mục tiêu biên lợi nhuận gộp",
}

CATEGORIES = [
    ("BEAUTY", "Sắc Đẹp", ["Son tint & Trang điểm", "Chăm sóc da mặt", "Kem chống nắng", "Nước hoa mini"], 12.10, 0.55, 35_000, 1_800_000, (0.42, 0.58), 0.22),
    ("FASHION", "Thời Trang & Giày Dép", ["Áo thun & Babytee", "Quần Jeans & Kaki", "Giày Sneaker", "Túi xách & Phụ kiện"], 12.40, 0.60, 49_000, 3_500_000, (0.45, 0.62), 0.25),
    ("FMCG", "Thực Phẩm & Mẹ Bé", ["Sữa bột & Dinh dưỡng", "Tã bỉm trẻ em", "Đồ uống & Cà phê", "Đồ ăn vặt nội địa"], 11.95, 0.55, 22_000, 1_200_000, (0.65, 0.78), 0.23),
    ("SPORT", "Thể Thao & Gia Dụng Nhỏ", ["Dụng cụ tập tại nhà", "Bình giữ nhiệt", "Đồ bếp thông minh", "Phụ kiện dã ngoại"], 12.35, 0.65, 39_000, 3_200_000, (0.50, 0.66), 0.14),
    ("AUDIO", "Công Nghệ & Âm Thanh", ["Tai nghe Bluetooth", "Loa Soundbar & Mini", "Phụ kiện Laptop", "Thiết bị thông minh"], 13.85, 0.90, 120_000, 28_000_000, (0.68, 0.80), 0.09),
    ("APPLIANCE", "Thiết Bị Điện Gia Dụng", ["Nồi chiên & Máy ép", "Máy lọc không khí", "Máy giặt & Máy sấy", "Robot hút bụi"], 15.05, 0.85, 450_000, 35_000_000, (0.72, 0.83), 0.07),
]

BRANDS_BY_CAT = {
    "BEAUTY": ["Rom&nd", "Cocoon", "L'Oreal", "La Roche-Posay", "Merzy", "Innisfree"],
    "FASHION": ["Coolmate", "Yody", "Routine", "Biti's Hunter", "Juno", "Asics"],
    "FMCG": ["Vinamilk", "Bobby", "Huggies", "Trung Nguyên", "TH True Milk", "Nutifood"],
    "SPORT": ["Lock&Lock", "Elmich", "Decathlon", "Sunhouse", "Kangaroo"],
    "AUDIO": ["Sony", "JBL", "LG", "Anker", "Baseus", "Logitech"],
    "APPLIANCE": ["Panasonic", "Philips", "Sharp", "Toshiba", "Xiaomi", "Electrolux"],
}

PROMO_PREFIXES = [
    "[Flash Sale] ",
    "[Nhập mã giảm 12%] ",
    "(Freeship HN) ",
    "[Nóng Bán] ",
    "[Chính Hãng 100%] ",
    "HOT - ",
]

STORES = [
    ("ST01", "Flagship Quận 1", "Hồ Chí Minh", "Miền Nam", "POS"),
    ("ST02", "Showroom Cầu Giấy", "Hà Nội", "Miền Bắc", "POS"),
    ("ST03", "Cửa hàng Bình Thạnh", "Hồ Chí Minh", "Miền Nam", "POS"),
    ("ST04", "Cửa hàng Hải Châu", "Đà Nẵng", "Miền Trung", "POS"),
    ("ST05", "Showroom Hoàn Kiếm", "Hà Nội", "Miền Bắc", "POS"),
    ("ST06", "Cửa hàng Ngô Quyền", "Hải Phòng", "Miền Bắc", "POS"),
    ("ST07", "Cửa hàng Ninh Kiều", "Cần Thơ", "Miền Nam", "POS"),
    ("ST08", "Kho Online Miền Nam", "Hồ Chí Minh", "Miền Nam", "ONLINE_HUB"),
    ("ST09", "Kho Online Miền Bắc", "Hà Nội", "Miền Bắc", "ONLINE_HUB"),
]

PROVINCES = [
    ("Hồ Chí Minh", "Miền Nam", 0.31, ["Hồ Chí Minh", "TP.HCM", "HCM", "Ho Chi Minh", "  TP. HCM "]),
    ("Hà Nội", "Miền Bắc", 0.24, ["Hà Nội", "Ha Noi", "HN", "TP Hà Nội", "Hà nội "]),
    ("Đà Nẵng", "Miền Trung", 0.08, ["Đà Nẵng", "Da Nang", "DN", "TP. Đà Nẵng"]),
    ("Bình Dương", "Miền Nam", 0.07, ["Bình Dương", "Binh Duong", "BD"]),
    ("Đồng Nai", "Miền Nam", 0.06, ["Đồng Nai", "Dong Nai"]),
    ("Hải Phòng", "Miền Bắc", 0.06, ["Hải Phòng", "Hai Phong", "HP"]),
    ("Cần Thơ", "Miền Nam", 0.05, ["Cần Thơ", "Can Tho", "CT"]),
    ("Bắc Ninh", "Miền Bắc", 0.04, ["Bắc Ninh", "Bac Ninh"]),
    ("Khánh Hòa", "Miền Trung", 0.04, ["Khánh Hòa", "Khanh Hoa", "Nha Trang"]),
    ("Nghệ An", "Miền Trung", 0.03, ["Nghệ An", "Nghe An"]),
    ("Thừa Thiên Huế", "Miền Trung", 0.02, ["Thừa Thiên Huế", "Huế", "Thua Thien Hue"]),
]

VN_LAST_NAMES = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương"]
VN_MID_NAMES = ["Văn", "Thị", "Minh", "Hoàng", "Ngọc", "Thanh", "Quốc", "Anh", "Thu", "Đức", "Gia", "Khánh"]
VN_FIRST_NAMES = ["An", "Bình", "Châu", "Dũng", "Hà", "Hải", "Huy", "Khoa", "Lan", "Linh", "Long", "Mai", "Nam", "Ngân", "Nhi", "Phong", "Phúc", "Quân", "Tâm", "Thảo", "Trang", "Trung", "Tú", "Vy"]


def round_vnd(arr: np.ndarray) -> np.ndarray:
    return np.where(arr < 50_000, np.round(arr / 500) * 500, np.round(arr / 1_000) * 1_000).astype(np.int64)


def build_master_tables(rng: np.random.Generator, n_products: int = 450, n_customers: int = 65_000):
    df_stores = pd.DataFrame(STORES, columns=["store_id", "store_name", "province", "region", "store_type"])

    cat_weights = np.array([c[8] for c in CATEGORIES], dtype=float)
    cat_weights /= cat_weights.sum()
    cat_indices = rng.choice(len(CATEGORIES), size=n_products, p=cat_weights)

    products = []
    for i, cidx in enumerate(cat_indices, start=1):
        code, cat_name, subs, mu, sigma, min_p, max_p, cogs_rng, _ = CATEGORIES[cidx]
        sub = subs[rng.integers(0, len(subs))]
        list_price = float(np.clip(rng.lognormal(mu, sigma), min_p, max_p))
        list_price = int(round_vnd(np.array([list_price]))[0])
        cogs_ratio = rng.uniform(cogs_rng[0], cogs_rng[1])
        unit_cost = int(round_vnd(np.array([list_price * cogs_ratio]))[0])

        is_unbranded = rng.random() < 0.54
        brand = np.nan if is_unbranded else BRANDS_BY_CAT[code][rng.integers(0, len(BRANDS_BY_CAT[code]))]

        base_title = f"{sub} {'' if pd.isna(brand) else brand + ' '}Mẫu {code}-{i:03d}".strip()
        if rng.random() < 0.16:
            base_title = PROMO_PREFIXES[rng.integers(0, len(PROMO_PREFIXES))] + base_title
        if rng.random() < 0.05:
            base_title = "  " + base_title + "  "

        raw_cost = np.nan if rng.random() < 0.015 else unit_cost
        pop_weight = float(rng.pareto(1.25) + 0.15)

        products.append({
            "sku_id": f"SKU{i:04d}",
            "product_name": base_title,
            "category": cat_name,
            "sub_category": sub,
            "brand": brand,
            "list_price_vnd": list_price,
            "unit_cost_vnd": raw_cost,
            "true_cost_vnd": unit_cost,
            "pop_weight": pop_weight,
            "is_active": True if rng.random() < 0.94 else False,
        })

    df_products_full = pd.DataFrame(products)
    df_products_export = df_products_full.drop(columns=["true_cost_vnd", "pop_weight"]).rename(columns=PRODUCT_VN_COLS)

    prov_weights = np.array([p[2] for p in PROVINCES], dtype=float)
    prov_weights /= prov_weights.sum()
    p_idx = rng.choice(len(PROVINCES), size=n_customers, p=prov_weights)
    cust_ids = [f"KH{i:06d}" for i in range(1, n_customers + 1)]
    last_n = rng.choice(VN_LAST_NAMES, size=n_customers)
    mid_n = rng.choice(VN_MID_NAMES, size=n_customers)
    first_n = rng.choice(VN_FIRST_NAMES, size=n_customers)
    full_names = [f"{a} {b} {c}" for a, b, c in zip(last_n, mid_n, first_n)]
    segments = rng.choice(["Phổ thông", "Bạc", "Vàng", "VIP"], size=n_customers, p=[0.62, 0.23, 0.11, 0.04])
    signup_days = rng.integers(0, 900, size=n_customers)
    base_signup = pd.Timestamp("2024-06-01")
    signup_dates = [(base_signup + pd.Timedelta(days=int(d))).strftime("%Y-%m-%d") for d in signup_days]

    df_customers = pd.DataFrame({
        "customer_id": cust_ids,
        "customer_name": full_names,
        "customer_segment": segments,
        "province": [PROVINCES[i][0] for i in p_idx],
        "region": [PROVINCES[i][1] for i in p_idx],
        "signup_date": signup_dates,
    })

    target_rows = []
    channels = ["Shopee", "TikTok Shop", "POS", "Website"]
    ch_base = {"Shopee": 8.5e9, "TikTok Shop": 5.5e9, "POS": 7.0e9, "Website": 3.0e9}
    reg_share = {"Miền Nam": 0.49, "Miền Bắc": 0.35, "Miền Trung": 0.16}
    months = pd.date_range("2025-01-01", "2026-12-01", freq="MS")
    for m in months:
        yoy_growth = 1.18 if m.year == 2026 else 1.00
        season = 1.35 if m.month in (1, 11, 12) else (0.88 if m.month in (2, 7) else 1.0)
        for ch in channels:
            ch_yoy = 1.40 if (ch == "TikTok Shop" and m.year == 2026) else yoy_growth
            for reg, rs in reg_share.items():
                tgt = round(ch_base[ch] * rs * ch_yoy * season / 1_000_000) * 1_000_000
                target_rows.append({
                    "target_month": m.strftime("%Y-%m-01"),
                    "channel": ch,
                    "region": reg,
                    "target_net_revenue_vnd": int(tgt),
                    "target_gross_margin_pct": 0.24 if ch in ("POS", "Website") else (0.18 if ch == "Shopee" else 0.16),
                })
    df_targets = pd.DataFrame(target_rows)

    # Export with Vietnamese column names!
    df_products_export.to_excel(os.path.join(MASTER_DIR, "products.xlsx"), index=False)
    df_targets.rename(columns=TARGET_VN_COLS).to_excel(os.path.join(MASTER_DIR, "sales_target.xlsx"), index=False)
    df_customers.rename(columns=CUSTOMER_VN_COLS).to_csv(os.path.join(MASTER_DIR, "customers.csv"), index=False, encoding="utf-8-sig")
    df_stores.rename(columns=STORE_VN_COLS).to_csv(os.path.join(MASTER_DIR, "stores.csv"), index=False, encoding="utf-8-sig")
    df_products_full.to_pickle(os.path.join(MASTER_DIR, "_products_internal.pkl"))
    print(f"[MASTER-VN] Saved {len(df_products_export)} products, {len(df_customers)} customers, {len(df_stores)} stores, {len(df_targets)} target rows (Vietnamese headers).")
    return df_products_full, df_customers, df_stores


def day_seasonality_factor(dt: pd.Timestamp) -> float:
    f = 1.0
    if dt.month == 1:
        f *= 1.38
    elif dt.month == 2:
        f *= 0.80
    elif dt.month == 11:
        f *= 1.32
    elif dt.month == 12:
        f *= 1.35
    elif dt.month in (7, 8):
        f *= 0.92
    if dt.dayofweek in (5, 6):
        f *= 1.22
    if dt.month == dt.day and dt.month >= 3:
        f *= 2.15 if dt.month in (11, 12) else 1.55
    if dt.day in (25, 26, 27):
        f *= 1.12
    if dt.year >= 2026:
        f *= 1.15
    return f


def generate_orders_for_dates(
    rng: np.random.Generator,
    dates: list[pd.Timestamp],
    n_rows: int,
    df_products: pd.DataFrame,
    n_customers: int,
    order_seq_start: int = 1,
) -> pd.DataFrame:
    weights = np.array([day_seasonality_factor(d) for d in dates], dtype=float)
    weights /= weights.sum()
    day_choices = rng.choice(len(dates), size=n_rows, p=weights)
    chosen_dates = np.array(dates, dtype="datetime64[D]")[day_choices]

    n_orders = max(1, int(n_rows / 1.55))
    order_ids_idx = rng.integers(0, n_orders, size=n_rows)
    sort_idx = np.argsort(day_choices)
    chosen_dates = chosen_dates[sort_idx]
    order_ids_idx = np.sort(order_ids_idx)

    first_pos = np.clip(np.searchsorted(order_ids_idx, np.arange(n_orders)), 0, n_rows - 1)
    order_dates = chosen_dates[first_pos]
    is_2026 = pd.DatetimeIndex(order_dates).year >= 2026

    ch_rand = rng.random(n_orders)
    order_channel = np.where(
        is_2026,
        np.where(ch_rand < 0.34, "Shopee", np.where(ch_rand < 0.61, "TikTok Shop", np.where(ch_rand < 0.87, "POS", "Website"))),
        np.where(ch_rand < 0.37, "Shopee", np.where(ch_rand < 0.55, "TikTok Shop", np.where(ch_rand < 0.86, "POS", "Website"))),
    )

    pos_stores = np.array(["ST01", "ST02", "ST03", "ST04", "ST05", "ST06", "ST07"])
    pos_probs = np.array([0.24, 0.20, 0.16, 0.12, 0.12, 0.08, 0.08])
    online_stores = np.array(["ST08", "ST09"])
    order_store = np.where(
        order_channel == "POS",
        rng.choice(pos_stores, size=n_orders, p=pos_probs),
        rng.choice(online_stores, size=n_orders, p=[0.60, 0.40]),
    )

    cust_raw = np.clip((rng.pareto(1.8, size=n_orders) * 1800).astype(np.int64) + 1, 1, n_customers)
    order_cust = np.array([f"KH{c:06d}" for c in cust_raw], dtype=object)
    walkin_mask = (order_channel == "POS") & (rng.random(n_orders) < 0.065)
    order_cust[walkin_mask] = np.nan

    prov_weights = np.array([p[2] for p in PROVINCES], dtype=float)
    prov_weights /= prov_weights.sum()
    prov_idx = rng.choice(len(PROVINCES), size=n_orders, p=prov_weights)
    order_prov = np.empty(n_orders, dtype=object)
    dirty_prov_flag = rng.random(n_orders) < 0.12
    for i in range(len(PROVINCES)):
        mask = prov_idx == i
        cnt = int(mask.sum())
        if cnt == 0:
            continue
        variants = PROVINCES[i][3]
        arr = np.full(cnt, variants[0], dtype=object)
        if len(variants) > 1:
            d_sub = dirty_prov_flag[mask]
            arr[d_sub] = rng.choice(variants[1:], size=int(d_sub.sum()))
        order_prov[mask] = arr

    # Status in Vietnamese!
    st_rand = rng.random(n_orders)
    order_status = np.full(n_orders, "Hoàn thành", dtype=object)
    m_pos = order_channel == "POS"
    order_status[m_pos & (st_rand < 0.012)] = "Đã hủy"
    order_status[m_pos & (st_rand >= 0.012) & (st_rand < 0.020)] = "Hoàn hàng"
    m_web = order_channel == "Website"
    order_status[m_web & (st_rand < 0.040)] = "Đã hủy"
    order_status[m_web & (st_rand >= 0.040) & (st_rand < 0.065)] = "Hoàn hàng"
    m_shp = order_channel == "Shopee"
    order_status[m_shp & (st_rand < 0.045)] = "Đã hủy"
    order_status[m_shp & (st_rand >= 0.045) & (st_rand < 0.080)] = "Hoàn hàng"
    m_tt = order_channel == "TikTok Shop"
    order_status[m_tt & (st_rand < 0.090)] = "Đã hủy"
    order_status[m_tt & (st_rand >= 0.090) & (st_rand < 0.205)] = "Hoàn hàng"

    pay_rand = rng.random(n_orders)
    order_pay = np.where(
        order_channel == "POS",
        np.where(pay_rand < 0.42, "Tiền mặt", np.where(pay_rand < 0.78, "Chuyển khoản QR", "Thẻ tín dụng")),
        np.where(pay_rand < 0.56, "COD", np.where(pay_rand < 0.84, "Ví điện tử (MoMo/ShopeePay)", "Chuyển khoản QR")),
    )

    hours = rng.choice(np.arange(8, 23), size=n_orders, p=[0.03, 0.05, 0.07, 0.08, 0.08, 0.06, 0.06, 0.07, 0.08, 0.08, 0.09, 0.09, 0.08, 0.05, 0.03])
    mins = rng.integers(0, 60, size=n_orders)
    secs = rng.integers(0, 60, size=n_orders)

    dt_str_compact = pd.DatetimeIndex(order_dates).strftime("%Y%m%d").to_numpy()
    order_id_codes = np.array([f"ORD-{dt_str_compact[i]}-{order_seq_start + i:07d}" for i in range(n_orders)], dtype=object)

    line_order_id = order_id_codes[order_ids_idx]
    line_dates = order_dates[order_ids_idx]
    line_hours = hours[order_ids_idx]
    line_mins = mins[order_ids_idx]
    line_secs = secs[order_ids_idx]
    line_channel = order_channel[order_ids_idx]
    line_store = order_store[order_ids_idx]
    line_cust = order_cust[order_ids_idx]
    line_prov = order_prov[order_ids_idx]
    line_status = order_status[order_ids_idx]
    line_pay = order_pay[order_ids_idx]

    p_weights = df_products["pop_weight"].to_numpy(dtype=float, copy=True)
    p_weights /= p_weights.sum()
    sku_idx = rng.choice(len(df_products), size=n_rows, p=p_weights)
    line_sku = df_products["sku_id"].to_numpy()[sku_idx]
    line_list_price = df_products["list_price_vnd"].to_numpy(dtype=np.int64)[sku_idx]

    qty_base = rng.choice([1, 2, 3, 4, 5], size=n_rows, p=[0.64, 0.21, 0.09, 0.04, 0.02])
    line_qty = np.where(line_list_price >= 2_500_000, 1, qty_base).astype(np.int64)

    disc_roll = rng.random(n_rows)
    disc_rate = np.zeros(n_rows, dtype=float)

    m_l_shp = line_channel == "Shopee"
    has_d_shp = m_l_shp & (disc_roll < 0.72)
    disc_rate[has_d_shp] = rng.choice([0.08, 0.12, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40], size=int(has_d_shp.sum()), p=[0.08, 0.12, 0.18, 0.22, 0.16, 0.12, 0.07, 0.05])

    m_l_tt = line_channel == "TikTok Shop"
    has_d_tt = m_l_tt & (disc_roll < 0.76)
    disc_rate[has_d_tt] = rng.choice([0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.42], size=int(has_d_tt.sum()), p=[0.07, 0.13, 0.22, 0.23, 0.17, 0.11, 0.07])

    m_l_web = line_channel == "Website"
    has_d_web = m_l_web & (disc_roll < 0.32)
    disc_rate[has_d_web] = rng.choice([0.05, 0.10, 0.15, 0.20], size=int(has_d_web.sum()), p=[0.35, 0.38, 0.20, 0.07])

    m_l_pos = line_channel == "POS"
    has_d_pos = m_l_pos & (disc_roll < 0.18)
    disc_rate[has_d_pos] = rng.choice([0.05, 0.08, 0.10, 0.15], size=int(has_d_pos.sum()), p=[0.40, 0.30, 0.20, 0.10])

    line_dt_idx = pd.DatetimeIndex(line_dates)
    over_disc_mask = np.isin(line_store, ["ST04", "ST07"]) & (line_dt_idx.year == 2026) & (line_dt_idx.month >= 7)
    disc_rate[over_disc_mask] = rng.uniform(0.28, 0.42, size=int(over_disc_mask.sum()))

    is_flash_sale = np.isin(line_channel, ["Shopee", "TikTok Shop"]) & (disc_rate >= 0.25) & (rng.random(n_rows) < 0.45)

    gross_amount = line_list_price * line_qty
    discount_amount = round_vnd(gross_amount * disc_rate)
    fee_rate = np.where(line_channel == "Shopee", 0.08, np.where(line_channel == "TikTok Shop", 0.095, np.where(line_channel == "Website", 0.015, 0.0)))
    platform_fee = round_vnd((gross_amount - discount_amount) * fee_rate)
    shipping_fee = np.where(line_channel == "POS", 0, rng.choice([16_500, 22_000, 28_000, 32_000, 0], size=n_rows, p=[0.25, 0.28, 0.18, 0.12, 0.17]))

    dt_base = pd.to_datetime(line_dates) + pd.to_timedelta(line_hours, unit="h") + pd.to_timedelta(line_mins, unit="m") + pd.to_timedelta(line_secs, unit="s")
    ts_iso = dt_base.strftime("%Y-%m-%d %H:%M:%S").to_numpy(dtype=object)
    dirty_dt_roll = rng.random(n_rows)
    m_dmy = dirty_dt_roll < 0.055
    m_ymd_slash = (dirty_dt_roll >= 0.055) & (dirty_dt_roll < 0.080)
    ts_iso[m_dmy] = dt_base[m_dmy].strftime("%d/%m/%Y %H:%M:%S").to_numpy()
    ts_iso[m_ymd_slash] = dt_base[m_ymd_slash].strftime("%Y/%m/%d").to_numpy()

    line_sku_raw = line_sku.astype(object).copy()
    m_sku_dirty = rng.random(n_rows) < 0.03
    line_sku_raw[m_sku_dirty] = np.char.lower(line_sku_raw[m_sku_dirty].astype(str))

    df = pd.DataFrame({
        "order_id": line_order_id,
        "line_no": np.arange(1, n_rows + 1),
        "order_timestamp": ts_iso,
        "sku_id": line_sku_raw,
        "customer_id": line_cust,
        "store_id": line_store,
        "channel": line_channel,
        "shipping_province": line_prov,
        "payment_method": line_pay,
        "order_status": line_status,
        "quantity": line_qty,
        "unit_list_price_vnd": line_list_price,
        "discount_amount_vnd": discount_amount,
        "platform_fee_vnd": platform_fee,
        "shipping_fee_vnd": shipping_fee,
        "is_flash_sale": is_flash_sale,
        "_clean_month": dt_base.strftime("%Y_%m"),
    })
    df["line_no"] = df.groupby("order_id").cumcount() + 1

    anom_idx = rng.choice(n_rows, size=max(1, int(n_rows * 0.003)), replace=False)
    n1 = len(anom_idx) // 3
    df.loc[anom_idx[:n1], "quantity"] = -1
    df.loc[anom_idx[n1:2 * n1], "unit_list_price_vnd"] = 0
    df.loc[anom_idx[2 * n1:], "discount_amount_vnd"] = df.loc[anom_idx[2 * n1:], "unit_list_price_vnd"] * 2

    n_dup = max(1, int(n_rows * 0.012))
    dup_rows = df.sample(n=n_dup, random_state=int(rng.integers(1, 1_000_000)))
    df = pd.concat([df, dup_rows], ignore_index=True)

    return df


def run_backfill(total_rows: int = 650_000, seed: int = 42):
    rng = np.random.default_rng(seed)
    df_products, df_customers, _ = build_master_tables(rng)

    dates = list(pd.date_range("2025-01-01", "2026-12-01", freq="D"))
    print(f"[BACKFILL-VN] Generating ~{total_rows:,} rows across {len(dates)} days...")
    df_all = generate_orders_for_dates(rng, dates, total_rows, df_products, len(df_customers), order_seq_start=1)

    months = sorted(df_all["_clean_month"].unique())
    for m in months:
        sub = df_all[df_all["_clean_month"] == m].drop(columns=["_clean_month"]).rename(columns=ORDER_VN_COLS)
        out_path = os.path.join(BACKFILL_DIR, f"orders_{m}.csv")
        sub.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"[DONE] Exported {len(months)} monthly raw CSVs with Vietnamese headers -> {BACKFILL_DIR} ({len(df_all):,} rows)")


def run_daily(date_str: str):
    dt = pd.Timestamp(date_str)
    seed = int(dt.strftime("%Y%m%d"))
    rng = np.random.default_rng(seed)

    pkl_path = os.path.join(MASTER_DIR, "_products_internal.pkl")
    cust_path = os.path.join(MASTER_DIR, "customers.csv")
    if not os.path.exists(pkl_path):
        raise FileNotFoundError("Master tables not found. Run --mode backfill first!")

    df_products = pd.read_pickle(pkl_path)
    n_customers = sum(1 for _ in open(cust_path, encoding="utf-8-sig")) - 1

    base_daily_rows = 950
    n_rows = int(base_daily_rows * day_seasonality_factor(dt) * rng.uniform(0.90, 1.12))
    seq_start = int(dt.strftime("%y%m%d")) * 100
    df_day = generate_orders_for_dates(rng, [dt], n_rows, df_products, n_customers, order_seq_start=seq_start)
    df_day = df_day.drop(columns=["_clean_month"]).rename(columns=ORDER_VN_COLS)

    out_path = os.path.join(DAILY_DIR, f"orders_{dt.strftime('%Y_%m_%d')}.csv")
    df_day.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"[DAILY-VN] Generated {len(df_day):,} raw rows (Vietnamese headers) -> {out_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["backfill", "daily"], default="backfill")
    parser.add_argument("--rows", type=int, default=650_000)
    parser.add_argument("--date", type=str, default=datetime.today().strftime("%Y-%m-%d"))
    args = parser.parse_args()

    if args.mode == "backfill":
        run_backfill(total_rows=args.rows)
    else:
        run_daily(args.date)


if __name__ == "__main__":
    main()
