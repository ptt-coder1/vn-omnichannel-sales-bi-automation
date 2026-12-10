# Automated Vietnamese Omnichannel Sales BI Pipeline & Event-Driven Power Automate Alerting

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-336791?logo=postgresql&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%7C%20TMDL%20%7C%20PBIR-F2C811?logo=powerbi&logoColor=black)
![Power Automate](https://img.shields.io/badge/Microsoft%20Power%20Automate-Cloud%20Webhook-0066FF?logo=powerautomate&logoColor=white)
![Windows Task Scheduler](https://img.shields.io/badge/Orchestration-Task%20Scheduler%20%2B%205%20QA%20Gates-0F172A)

Hệ thống **Data & BI Automation toàn trình (End-to-End)** cho bài toán bán lẻ đa kênh tại Việt Nam *(POS, Shopee, TikTok Shop, Website)* — tự động hóa khép kín từ **Raw CSV/Excel (650K+ dòng)** → **PostgreSQL 18 Data Warehouse (`raw → staging → mart`)** → **5 Cổng kiểm định QA tự động** → **Power BI Service (On-premises Data Gateway + PBIP/TMDL)** → **Microsoft Power Automate Cloud Webhook** kích hoạt làm mới báo cáo & gửi cảnh báo điều hành tức thì.

---

## 1. Kiến trúc Tự động hóa Toàn trình (Event-Driven Architecture)

```mermaid
flowchart LR
    A["08:00 AM\nWindows Task Scheduler\n(run_daily_job.bat)"] --> B["Step 1: Python Generator\nSinh đơn ngày mới\n(Calibrated to Shopee.vn)"]
    B --> C["Step 2: PostgreSQL 18\nIncremental Load (etl_file_log)\nraw -> staging -> mart\n(38-col Semantic Contract)"]
    C --> D{"Step 3: 5 Pre-BI\nQA Validation Gates"}
    D -- "FAIL (Chặn dữ liệu lỗi)" --> E["Step 6: Webhook FAIL\nPower Automate Cloud\nGửi Email báo động ĐỎ\n(KHÔNG Refresh BI)"]
    D -- "5/5 PASS" --> F["Step 4-5: AI Analyzer\n& 16:9 Web Advisor\n(JSON + Interactive HTML)"]
    F --> G["Step 6: Webhook PASS\nPower Automate Cloud\nHTTP Trigger"]
    G --> H["Power BI Service\nRefresh Dataset via\nOn-premises Data Gateway\n(64-bit System ODBC DSN)"]
    G --> I["Outlook / Teams\nGửi tóm tắt KPI sáng &\nCảnh báo điểm nóng"]
```

---

## 2. Điểm nhấn Kỹ thuật & Tư duy Engineering

* **Dữ liệu thực tế, không "quá hoàn hảo":** Hiệu chỉnh phân bố giá lệch phải, tỷ lệ hàng OEM (~52%) và chiết khấu Shopee (~72%) từ dữ liệu thực tế trên GitHub (`shopee.vn`), đồng thời tái tạo lỗi thực địa *(1.2% trùng lặp, 8% sai định dạng ngày, 12% tên tỉnh/thành bẩn, 0.3% dòng bất thường, thiếu giá vốn)* để kiểm chứng độ bền của tầng SQL `staging`.
* **Nạp tăng trưởng chống trùng lặp (*Idempotent Incremental ETL*):** Theo dõi lịch sử file qua `raw.etl_file_log` — chạy lặp lại nhiều lần trong ngày không bao giờ làm nhân đôi bản ghi (`Loaded 0 new CSV files`).
* **Kiến trúc Kho 3 lớp + Schema Contract 38 cột:** Tách biệt rõ `raw` (bản gốc), `staging` (khử trùng, chuẩn hóa 63 tỉnh thành, cách ly dòng lỗi vào `quarantine_orders`), và `mart` (Star Schema vật lý + 6 View Tiếng Việt tinh gọn đúng **38 cột cốt lõi** phục vụ Power BI).
* **5 Cổng Kiểm định Tự động trước BI (`03b_validate_before_bi.py`):**
  1. *Schema Contract:* Khớp chính xác 38 cột trên 6 BI Views.
  2. *PK & Null Check:* 0 khóa trùng ở Dim, 0 khóa NULL ở Fact.
  3. *Referential Integrity:* 0 khóa mồ côi trên cả 4 quan hệ Star Schema.
  4. *Row Reconciliation:* `Raw (660.615) − Trùng (7.832) − Cách ly (1.741) = Mart (651.042)` (lệch `= 0`).
  5. *Anomaly Threshold:* Tỷ lệ cách ly `0.26% < 2.0%`.
* **Event-Driven Power Automate Cloud Webhook (`07_notify_power_automate.py`):** Thay vì hẹn giờ mù trên Power BI Service, Python bắn JSON kèm cờ `qa_status` (`PASS`/`FAIL`) lên Power Automate Cloud: **QA PASS** → tự Refresh Power BI Service qua Gateway + gửi tóm tắt KPI; **QA FAIL** → **ngắt Refresh** để bảo vệ báo cáo Ban Giám đốc.
* **Power BI chuẩn Git Version Control (`.pbip` — TMDL + PBIR JSON):** Toàn bộ 34 DAX Measures ([`_Measures.tmdl`](powerbi/sales.SemanticModel/definition/tables/_Measures.tmdl)), Star Schema ([`relationships.tmdl`](powerbi/sales.SemanticModel/definition/relationships.tmdl)), Field Parameters, và 43 visual Full HD 16:9 đều ở dạng mã nguồn text thuần, review diff trực tiếp trên GitHub.

---

## 3. Tóm tắt 4 Insight Điều hành (Executive Brief)

| ID | Phát hiện cốt lõi (`n = 651.042` dòng sạch) | Tác động tài chính | Quyết định & Owner |
| :--- | :--- | :--- | :--- |
| **`INS-001`** | **Bẫy tăng trưởng GMV:** GMV 2026 YTD (`337.1B`) vượt cả năm 2025 (`327.0B`), nhưng **Biên đóng góp giảm `-2.4 đ%`** (`15.5% → 13.1%`). | `~6.4B` lợi nhuận bị bào mòn | Chuyển KPI họp tuần sang *Net Rev + Biên ĐG %* (`Sales Director`) |
| **`INS-002`** | **Bẫy biên TikTok Shop:** Doanh thu `59.7B` nhưng **Biên ĐG chỉ còn `0.7%`** do Hủy/Hoàn `20.5%` + Chiết khấu `18.8%` + Phí sàn. | `22.2%` DT nhưng chỉ góp `1.1%` LN ĐG | Drill-down COD/SKU + A/B test trần chiết khấu (`E-commerce Manager`) |
| **`INS-003`** | **Lỗ gộp POS H2/2026:** `ST04` (Đà Nẵng) & `ST07` (Cần Thơ) sụp Biên gộp từ `+26.5%` xuống **`-10.8%`** do chiết khấu tăng 28× lên `~35%`. | **Lỗ gộp `-538.7M`** (`~107M/tháng`) | Audit máy POS + khóa trần chiết khấu `>15%` (`Regional Retail & Audit`) |
| **`INS-004`** | **Pareto & Ngày đôi:** Top 20% SKU (`90/450`) gánh **`92.1%` DT**; Ngày đôi tăng **`+71.5%`** tải đơn/ngày. | Đứt hàng Top 90 SKU đe dọa `>92%` DT | Khóa tồn kho an toàn Top 90 SKU trước Mega Sale (`Supply Chain Manager`) |

*(Chi tiết phương pháp phân tích, kiểm soát giới hạn & QA Checklist xem tại [`docs/ai_dashboard_blueprint.md`](docs/ai_dashboard_blueprint.md) và [`docs/metric_dictionary.md`](docs/metric_dictionary.md)).*

---

## 4. Giao diện Dashboard & Minh chứng Automation

### Power BI 3 Trang (Full HD 16:9 — Không cuộn dọc, Điều hướng Sidebar)

1. **Trang 1 — Tổng quan Bán hàng Đa kênh:** 5 KPI Cards kèm dòng tăng/giảm Xanh–Đỏ động + Xu hướng 24 tháng + 4 Kênh + Donut Tỷ trọng Vùng miền + Top 10 SKU + Nhãn cập nhật tự động (`10/12/2026`).
   ![Trang 1 Tổng quan Bán hàng Đa kênh](docs/screenshots/pbi_page1_overview.png)

2. **Trang 2 — Phân tích Kênh bán & Ngành hàng:** Field Parameter chọn chỉ số động (`B` / `%` / `M`) + Tỷ lệ Hủy/Hoàn COD + Bảng P&L 4 Kênh.
   ![Trang 2 Kênh bán & Ngành hàng](docs/screenshots/pbi_page2_channel_category.png)

3. **Trang 3 — Hiệu suất Cửa hàng & Mùa vụ:** Đối chiếu POS H1 vs H2 + 2 Biểu đồ tròn Donut tương tác theo Loại ngày & Hạng khách hàng.
   ![Trang 3 Cửa hàng & Mùa vụ](docs/screenshots/pbi_page3_pos_seasonality.png)

### Microsoft Power Automate Cloud Flow (`VN_Sales_Daily_Report_Alert` — 6/6 Bước Xanh)
*Tự động kích hoạt Refresh Power BI Service qua On-premises Data Gateway → Chờ nạp dữ liệu → Chạy truy vấn DAX lấy KPI mới nhất → Tạo bảng HTML → Gửi Email báo cáo hàng ngày (hỗ trợ cả Trigger HTTP Webhook Event-Driven tại [`scripts/07_notify_power_automate.py`](scripts/07_notify_power_automate.py)).*

![Power Automate Cloud Run History 6/6 Green](docs/screenshots/power_automate_run.png)

---

## 5. Cấu trúc Dự án

```text
sales_vn_pipeline/
├── run_daily_job.bat               # Master script 6 bước chạy tự động bởi Windows Task Scheduler
├── .env.example                    # Mẫu cấu hình kết nối PostgreSQL & Power Automate Webhook
├── requirements.txt                # Thư viện Python
├── scripts/
│   ├── 00_fetch_github_reference.py   # Tải dữ liệu TMĐT VN thực tế từ GitHub để hiệu chỉnh
│   ├── 01_profile_real_data.py        # Trích xuất benchmark giá, chiết khấu, thương hiệu
│   ├── 02_generate_sales_data.py      # Sinh 650K+ dòng lịch sử + chế độ --mode daily mỗi ngày
│   ├── 02b_compare_with_real.py       # Đối chiếu phân bố dữ liệu sinh với dữ liệu thật
│   ├── 03_run_pipeline_to_postgres.py # Nạp Incremental vào PostgreSQL 18 + chạy SQL 3 tầng
│   ├── 03b_validate_before_bi.py      # 5 Cổng kiểm định QA tự động (chặn downstream nếu FAIL)
│   ├── 04_ai_insight_analyzer.py      # Tổng hợp JSON phân tích điều hành từ tầng Mart
│   ├── 05_generate_ai_dashboard_web.py# Sinh trang Web AI Advisor 16:9 tương tác (standalone HTML)
│   ├── 06_build_pbir_dashboard.py     # Trình sinh mã nguồn Power BI PBIR 3 trang (43 visuals)
│   └── 07_notify_power_automate.py    # Bắn HTTP Webhook lên Microsoft Power Automate Cloud
├── sql/
│   ├── 01_init_schemas.sql            # Khởi tạo schemas raw / staging / mart & bảng etl_file_log
│   ├── 02_staging_clean.sql           # Khử trùng, chuẩn hóa ngày/tỉnh, nội suy giá vốn, quarantine
│   └── 03_mart_star_schema.sql        # Star Schema vật lý + 6 View Tiếng Việt 38 cột cốt lõi
├── powerbi/
│   ├── sales.pbip                     # Power BI Project (Git-friendly)
│   ├── sales.SemanticModel/           # TMDL: 34 DAX Measures, Star Schema, Field Parameters
│   ├── sales.Report/                  # PBIR JSON: 3 trang Full HD 16:9, Sidebar Navigation
│   └── vn_sales_theme.json            # Custom Power BI Theme
├── web/
│   └── ai_dashboard_advisor.html      # Web AI Advisor 16:9 + Executive Insights & QA Checklist
└── docs/
    ├── ai_dashboard_blueprint.md      # Báo cáo Ban Giám đốc & Kiến trúc Dashboard
    ├── metric_dictionary.md           # Từ điển chỉ số & công thức DAX chuẩn
    ├── power_automate_cloud_guide.md  # Hướng dẫn triển khai Gateway + Power Automate Cloud
    └── power_automate_payload_sample.json # JSON mẫu sinh Schema cho HTTP Webhook Trigger
```

---

## 6. Hướng dẫn Chạy lại Cục bộ (Quick Start)

```powershell
# 1. Cài thư viện Python & tạo file cấu hình từ mẫu
pip install -r requirements.txt
Copy-Item .env.example .env
# -> Mở .env điền PG_PASSWORD (và POWER_AUTOMATE_WEBHOOK_URL nếu nối Cloud)

# 2. Sinh dữ liệu lịch sử (650K+ dòng) & nạp PostgreSQL 18 + kiểm định 5 cổng QA
python scripts/02_generate_sales_data.py --mode backfill --rows 650000
python scripts/03_run_pipeline_to_postgres.py --reset-raw
python scripts/03b_validate_before_bi.py

# 3. Chạy thử toàn bộ chuỗi tự động hàng ngày (6 bước)
cmd /c run_daily_job.bat

# 4. Mở Dashboard Power BI (cần tạo 64-bit ODBC DSN tên sales_vn_dwh)
# -> Mở powerbi/sales.pbip bằng Power BI Desktop và bấm Refresh
```

Chi tiết thiết lập **Windows Task Scheduler**, **On-premises Data Gateway (System DSN)** và **Power Automate Cloud Webhook** xem tại [`docs/power_automate_cloud_guide.md`](docs/power_automate_cloud_guide.md).
