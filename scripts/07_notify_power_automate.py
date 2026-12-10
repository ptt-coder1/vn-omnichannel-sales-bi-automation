"""
07_notify_power_automate.py
Event-driven notifier from local Python/PostgreSQL pipeline -> Microsoft Power Automate Cloud.

How it works:
1. Reads latest KPIs & anomaly flags from docs/ai_mart_analysis.json.
2. Always saves docs/power_automate_payload_sample.json so you can paste it into
   Power Automate Cloud -> "When an HTTP request is received" -> "Use sample payload to generate schema".
3. Reads POWER_AUTOMATE_WEBHOOK_URL from .env:
   - If set, sends an HTTPS POST with the JSON payload to trigger Power BI Service refresh + Teams/Email alerts.
   - If empty, safely skips the HTTP call (exit 0) so local runs never break.
"""
import argparse
import json
import os
import sys
from datetime import datetime

import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(BASE_DIR, ".env")
ANALYSIS_JSON = os.path.join(BASE_DIR, "docs", "ai_mart_analysis.json")
SAMPLE_PAYLOAD_PATH = os.path.join(BASE_DIR, "docs", "power_automate_payload_sample.json")


def load_env(path: str) -> dict:
    cfg = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip().strip('"').strip("'")
    return cfg


def build_payload(status: str, message: str = "") -> dict:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = {
        "pipeline_name": "VN_Sales_Daily_Automation",
        "run_timestamp": now_str,
        "qa_status": status,
        "should_refresh_powerbi": status == "PASS",
        "max_order_date": "",
        "clean_mart_rows": 0,
        "quarantine_rows": 0,
        "net_revenue_2026_b": 0.0,
        "contribution_profit_2026_b": 0.0,
        "contribution_margin_2026_pct": 0.0,
        "tiktok_cancel_rate_pct": 0.0,
        "pos_loss_store_count": 0,
        "has_alert": status != "PASS",
        "alert_summary": message or "Khong co canh bao bat thuong.",
    }

    if not os.path.exists(ANALYSIS_JSON):
        return payload

    with open(ANALYSIS_JSON, encoding="utf-8") as f:
        data = json.load(f)

    dq = data.get("data_quality", {})
    max_dt = str(dq.get("max_order_date", ""))[:10]
    payload["max_order_date"] = max_dt
    payload["clean_mart_rows"] = int(dq.get("clean_mart_rows", 0))
    payload["quarantine_rows"] = int(dq.get("quarantine_rows", 0))

    y26 = next((r for r in data.get("yearly_summary", []) if int(r.get("year", 0)) == 2026), None)
    if y26:
        net_rev = float(y26.get("net_revenue_vnd", 0))
        contrib = float(y26.get("contribution_profit_vnd", 0))
        payload["net_revenue_2026_b"] = round(net_rev / 1e9, 1)
        payload["contribution_profit_2026_b"] = round(contrib / 1e9, 1)
        payload["contribution_margin_2026_pct"] = round((contrib / net_rev) * 100, 1) if net_rev else 0.0

    tt = next(
        (r for r in data.get("channel_by_year", []) if int(r.get("year", 0)) == 2026 and r.get("channel") == "TikTok Shop"),
        None,
    )
    if tt:
        payload["tiktok_cancel_rate_pct"] = round(float(tt.get("cancel_return_rate_pct", 0)), 1)

    loss_stores = [
        r for r in data.get("pos_store_h1_vs_h2_2026", [])
        if r.get("half_year") == "H2_2026" and float(r.get("gross_margin_pct", 0)) < 0
    ]
    payload["pos_loss_store_count"] = len(loss_stores)

    alerts = []
    if status != "PASS":
        alerts.append(message or "QA Gate FAILED - Da chan refresh Power BI!")
    if loss_stores:
        names = ", ".join(f"{s['store_id']} ({s['province']}: {float(s['gross_margin_pct']):.1f}%)" for s in loss_stores)
        alerts.append(f"POS H2/2026 lo gop: {names}")
    if payload["tiktok_cancel_rate_pct"] >= 15.0:
        alerts.append(f"TikTok Shop huy/hoan cao: {payload['tiktok_cancel_rate_pct']:.1f}%")

    if alerts:
        payload["has_alert"] = True
        payload["alert_summary"] = " | ".join(alerts)
    else:
        payload["has_alert"] = False
        payload["alert_summary"] = f"Du lieu sach den {max_dt} ({payload['clean_mart_rows']:,} dong), 5/5 QA Gates PASS."

    return payload


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--status", choices=["PASS", "FAIL"], default="PASS")
    parser.add_argument("--message", type=str, default="")
    args = parser.parse_args()

    payload = build_payload(args.status, args.message)

    with open(SAMPLE_PAYLOAD_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"[PA-CLOUD] Saved payload snapshot -> {SAMPLE_PAYLOAD_PATH}")

    cfg = load_env(ENV_PATH)
    webhook_url = cfg.get("POWER_AUTOMATE_WEBHOOK_URL", "").strip()
    if not webhook_url:
        print("[PA-CLOUD] SKIP: POWER_AUTOMATE_WEBHOOK_URL chua dien trong .env (chi tao file JSON mau).")
        return

    try:
        resp = requests.post(webhook_url, json=payload, timeout=20)
        if 200 <= resp.status_code < 300:
            print(f"[PA-CLOUD] Triggered Power Automate Cloud Flow OK (HTTP {resp.status_code})!")
        else:
            print(f"[PA-CLOUD] WARNING: Webhook returned HTTP {resp.status_code}: {resp.text[:200]}")
    except Exception as exc:
        print(f"[PA-CLOUD] WARNING: Could not reach Power Automate webhook: {exc}")


if __name__ == "__main__":
    main()
