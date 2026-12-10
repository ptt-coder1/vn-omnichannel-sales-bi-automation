"""
Profile real Vietnamese e-commerce datasets downloaded from GitHub
to extract realistic statistical benchmarks (price skewness, discount rates,
Pareto concentration, missing rates, text noise, shop locations).
Outputs a JSON benchmark summary and prints a detailed diagnostic report.
"""
import os
import re
import json
import numpy as np
import pandas as pd

REF_DIR = r"d:\tam\sales_vn_pipeline\reference_github"
OUT_JSON = r"d:\tam\sales_vn_pipeline\docs\real_data_benchmarks.json"


def parse_vnd(series: pd.Series) -> pd.Series:
    """Parse messy VND price strings like '150.000₫', '120,000', '150000' to numeric."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    s = series.astype(str).str.strip()
    # Extract first price if range like '100.000 - 200.000'
    s = s.str.split(r"\s*-\s*").str[0]
    cleaned = s.str.replace(r"[^\d]", "", regex=True)
    return pd.to_numeric(cleaned, errors="coerce")


def parse_sold(series: pd.Series) -> pd.Series:
    """Parse Vietnamese sold strings like 'Đã bán 1,2k', '450', '2.5k' to numeric."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")

    def _conv(val):
        if pd.isna(val):
            return np.nan
        txt = str(val).lower().strip()
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*(k|tr|m)?", txt)
        if not m:
            return np.nan
        num = float(m.group(1).replace(",", "."))
        unit = m.group(2)
        if unit == "k":
            num *= 1_000
        elif unit in ("tr", "m"):
            num *= 1_000_000
        return num

    return series.apply(_conv)


def inspect_file(path: str) -> dict:
    name = os.path.basename(path)
    df = pd.read_csv(path, low_memory=False)
    print("=" * 80)
    print(f"FILE: {name} | Shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    null_pct = (df.isna().mean() * 100).round(2).to_dict()
    dup_rows = int(df.duplicated().sum())
    print(f"Exact duplicate rows: {dup_rows} ({dup_rows / max(len(df), 1) * 100:.2f}%)")
    print(f"Null % per column: {null_pct}")
    print("Sample 2 rows:")
    print(df.head(2).to_string())

    info = {
        "file": name,
        "rows": int(len(df)),
        "cols": list(df.columns),
        "duplicate_rows": dup_rows,
        "duplicate_pct": round(dup_rows / max(len(df), 1) * 100, 2),
        "null_pct": null_pct,
    }

    # Try detecting price / original_price / sold / location / name columns
    col_map = {c.lower(): c for c in df.columns}
    price_col = next((col_map[k] for k in col_map if k in ("price", "final_price", "current_price", "gia")), None)
    orig_col = next((col_map[k] for k in col_map if k in ("original_price", "initial_price", "list_price", "price_before_discount")), None)
    sold_col = next((col_map[k] for k in col_map if any(x in k for x in ("sold", "quantity_sold", "historical_sold"))), None)
    name_col = next((col_map[k] for k in col_map if any(x in k for x in ("name", "title"))), None)
    loc_col = next((col_map[k] for k in col_map if any(x in k for x in ("location", "place", "province", "city", "shop_location"))), None)

    if price_col:
        p = parse_vnd(df[price_col])
        # Filter positive prices (for shopee-products.csv, check currency if present)
        if "currency" in col_map:
            cur_vc = df[col_map["currency"]].value_counts().head(5).to_dict()
            info["currency_top5"] = {str(k): int(v) for k, v in cur_vc.items()}
            vnd_mask = df[col_map["currency"]].astype(str).str.upper().str.contains("VND", na=False)
            if vnd_mask.sum() > 20:
                p = p[vnd_mask]
        p_valid = p[(p > 0) & (p < 500_000_000)].dropna()
        if len(p_valid) > 10:
            info["price_stats"] = {
                "count": int(len(p_valid)),
                "min": float(p_valid.min()),
                "p10": float(p_valid.quantile(0.10)),
                "p25": float(p_valid.quantile(0.25)),
                "median": float(p_valid.median()),
                "mean": float(p_valid.mean()),
                "p75": float(p_valid.quantile(0.75)),
                "p90": float(p_valid.quantile(0.90)),
                "p99": float(p_valid.quantile(0.99)),
                "max": float(p_valid.max()),
                "skewness": float(p_valid.skew()),
            }
            print("Price stats:", json.dumps(info["price_stats"], indent=2))

    if price_col and orig_col:
        p = parse_vnd(df[price_col])
        op = parse_vnd(df[orig_col])
        valid = (p > 0) & (op > 0)
        if valid.sum() > 10:
            disc = (op[valid] - p[valid]) / op[valid]
            has_disc = (disc > 0.005).mean()
            neg_disc = (disc < -0.005).mean()
            pos_disc = disc[disc > 0.005]
            info["discount_stats"] = {
                "pct_discounted": round(float(has_disc * 100), 2),
                "pct_negative_discount_anomaly": round(float(neg_disc * 100), 2),
                "median_discount_when_pos": round(float(pos_disc.median() * 100), 2) if len(pos_disc) else 0.0,
                "mean_discount_when_pos": round(float(pos_disc.mean() * 100), 2) if len(pos_disc) else 0.0,
                "p90_discount_when_pos": round(float(pos_disc.quantile(0.90) * 100), 2) if len(pos_disc) else 0.0,
            }
            print("Discount stats:", json.dumps(info["discount_stats"], indent=2))

    if sold_col:
        s = parse_sold(df[sold_col]).dropna()
        s = s[s >= 0]
        if len(s) > 10 and s.sum() > 0:
            s_sorted = s.sort_values(ascending=False).reset_index(drop=True)
            top20_n = max(1, int(len(s_sorted) * 0.20))
            pareto_20_share = float(s_sorted.iloc[:top20_n].sum() / s_sorted.sum() * 100)
            zero_sold_pct = float((s == 0).mean() * 100)
            info["sold_stats"] = {
                "count": int(len(s)),
                "zero_sold_pct": round(zero_sold_pct, 2),
                "median": float(s.median()),
                "mean": float(s.mean()),
                "p90": float(s.quantile(0.90)),
                "top20_sku_share_pct": round(pareto_20_share, 2),
            }
            print("Sold / Pareto stats:", json.dumps(info["sold_stats"], indent=2))

    if name_col:
        names = df[name_col].dropna().astype(str)
        has_bracket = names.str.contains(r"\[.*\]", regex=True).mean() * 100
        has_allcaps_prefix = names.str.contains(r"^[A-ZÀ-Ỹ\s]{5,}", regex=True).mean() * 100
        avg_len = names.str.len().mean()
        info["text_noise"] = {
            "avg_title_len": round(float(avg_len), 1),
            "pct_with_promo_brackets": round(float(has_bracket), 2),
            "pct_allcaps_prefix": round(float(has_allcaps_prefix), 2),
            "sample_titles": names.head(5).tolist(),
        }

    if loc_col:
        top_loc = df[loc_col].dropna().astype(str).value_counts().head(10).to_dict()
        info["top_locations"] = {str(k): int(v) for k, v in top_loc.items()}
        print("Top locations:", top_loc)

    return info


def main():
    results = []
    for fname in sorted(os.listdir(REF_DIR)):
        if fname.lower().endswith(".csv"):
            results.append(inspect_file(os.path.join(REF_DIR, fname)))
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n[SAVED] Benchmark JSON written to {OUT_JSON}")


if __name__ == "__main__":
    main()
