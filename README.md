# Tự động hóa Pipeline Dữ liệu Bán hàng Đa kênh (Python • PostgreSQL • Power BI • Power Automate)

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-336791?logo=postgresql&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%7C%20TMDL%20%7C%20PBIR-F2C811?logo=powerbi&logoColor=black)
![Power Automate](https://img.shields.io/badge/Microsoft%20Power%20Automate-Cloud-0066FF?logo=powerautomate&logoColor=white)

Dự án xây dựng quy trình tự động hóa dữ liệu bán hàng đa kênh *(POS, Shopee, TikTok Shop, Website)* từ dữ liệu thô CSV/Excel (`650K+` dòng) → làm sạch và mô hình hóa trong **PostgreSQL 18** (`raw → staging → mart`) → kiểm định chất lượng dữ liệu (5 cổng QA) → cập nhật báo cáo **Power BI Service** qua **On-premises Data Gateway** → gửi báo cáo tự động qua **Microsoft Power Automate**.

---

## 1. Kiến trúc Tự động hóa

```mermaid
flowchart LR
    A["08:00 AM\nWindows Task Scheduler\n(run_daily_job.bat)"] --> B["Python ETL\nSinh & đọc CSV đơn hàng\nhàng ngày"]
    B --> C["PostgreSQL 18\nNạp tăng trưởng (etl_file_log)\nraw -> staging -> mart"]
    C --> D{"5 Cổng kiểm định QA\n(Schema, PK/Null, Join,\nĐối khớp dòng, Ngưỡng lỗi)"}
    D -- "FAIL" --> E["Dừng pipeline\nGửi cảnh báo lỗi QA"]
    D -- "PASS" --> F["Power BI Service\nLàm mới qua On-premises\nData Gateway (System DSN)"]
    F --> G["Power Automate Cloud\nChạy truy vấn DAX lấy KPI\n& Gửi Email báo cáo"]
```

---

## 2. Phương pháp Phân tích (Xác suất Thống kê, SQL & DAX)

### A. Xác suất Thống kê (Hiệu chỉnh dữ liệu & Kiểm định)
* **Phân bố lệch phải (Log-Normal / Right-Skewed):** Giá bán và doanh số SKU được mô phỏng theo phân bố lệch phải khớp với dữ liệu thực tế trên sàn TMĐT Việt Nam (`shopee.vn`), phản ánh quy luật tập trung **Pareto (~20% SKU tạo ~92% doanh thu)**.
* **Phân tầng xác suất theo kênh bán & thời điểm:** Xác suất hủy/hoàn hàng, tỷ lệ chiết khấu và hệ số mùa vụ (*Ngày đôi `3/3..12/12`*, *Cuối tuần*, *Ngày thường*) được tách riêng theo từng kênh (`POS`, `Shopee`, `TikTok Shop`, `Website`) và phương thức thanh toán (`COD` vs thanh toán trước).
* **Kiểm soát nhiễu & tỷ lệ cách ly:** Đưa tỷ lệ lỗi thực tế có kiểm soát (~`1.2%` trùng dòng, ~`8%` sai định dạng ngày, ~`12%` tên tỉnh/thành không đồng nhất, ~`0.3%` giá trị âm/bất thường) và đặt ngưỡng kiểm soát tỷ lệ cách ly `< 2%` trước khi nạp vào BI.

### B. Các kỹ thuật SQL xử lý trong PostgreSQL 18 (`sql/`)
* **Khử trùng lặp (`ROW_NUMBER`):**
  ```sql
  ROW_NUMBER() OVER (PARTITION BY order_id, line_no ORDER BY loaded_at ASC) = 1
  ```
* **Chuẩn hóa định dạng ngày hỗn hợp (`Regex` + `TO_DATE`):** Nhận diện các chuỗi `dd/MM/yyyy`, `yyyy-MM-dd`, `dd-MM-yyyy` bằng biểu thức chính quy `~` trước khi ép kiểu `DATE`.
* **Nội suy giá vốn thiếu (`Window AVG`):** Dùng `COALESCE(unit_cost_vnd, AVG(unit_cost_vnd) OVER (PARTITION BY category))` kèm cột cờ `is_cost_imputed` để không làm mất đơn hàng nhưng vẫn theo dõi được các SKU nội suy.
* **Cách ly dữ liệu lỗi (`Quarantine`) & Đối khớp dòng:** Tách riêng các dòng có `quantity <= 0`, `unit_price <= 0`, `discount > gross_revenue` vào `staging.quarantine_orders`, sau đó kiểm tra tự động đẳng thức:
  `Raw − Dòng trùng − Dòng cách ly = Mart (chênh lệch = 0)`.
* **Phân tích Pareto & So sánh kỳ trong SQL:**
  * Dùng `SUM(net_revenue) OVER (ORDER BY net_revenue DESC) / SUM(net_revenue) OVER ()` và `NTILE(5)` để đo mức độ tập trung doanh thu theo từng nhóm 20% SKU.
  * Tách bán niên `H1` (T1–T6) và `H2` (T7–T12) để phát hiện độ lệch biên lợi nhuận giữa các cửa hàng POS.
* **Tối ưu lớp phục vụ BI (Semantic View Contract):** Tinh gọn 6 View `mart.vw_bi_*` còn đúng **38 cột** tham gia trực tiếp vào Star Schema, DAX và biểu đồ; giữ nguyên bảng vật lý làm kho lưu trữ gốc.

### C. Mô hình dữ liệu & DAX trong Power BI (`powerbi/`)
* **Star Schema:** 4 quan hệ `1 → *` từ `Danh mục Ngày`, `Sản phẩm`, `Khách hàng`, `Cửa hàng` vào bảng Fact `Đơn hàng chi tiết`.
* **Kết nối bảng Mục tiêu không cùng mức độ hạt (`TREATAS`):** Bảng `Mục tiêu doanh thu` ở mức `Tháng × Kênh × Khu vực` được nối ảo qua `TREATAS(VALUES(...), ...)` để tránh quan hệ nhiều–nhiều (many-to-many).
* **Time Intelligence & Phân tích động:** Dùng `SAMEPERIODLASTYEAR` tính tăng trưởng `YoY %`, `DATEADD` tính `MoM %`, `RANKX` lọc Top 10 SKU, và `SWITCH` kết hợp Field Parameter (`Chon_Chi_So`) + `formatStringDefinition` để đổi chỉ số và đơn vị (`B` / `%` / `M`) tự động.

---

## 3. Các chỉ số (Metrics) cốt lõi

| Chỉ số (Metric) | Công thức / Định nghĩa | Ý nghĩa theo dõi |
| :--- | :--- | :--- |
| **GMV (Doanh số gộp)** | `SUM(Số lượng × Đơn giá niêm yết)` | Quy mô bán hàng trước chiết khấu & hủy/hoàn |
| **Doanh thu thuần thực nhận** | `SUM(GMV − Chiết khấu)` trên các **đơn hoàn thành** | Doanh thu thực tế ghi nhận được |
| **Tỷ lệ đạt mục tiêu %** | `Doanh thu thuần / Mục tiêu doanh thu` | Tiến độ hoàn thành kế hoạch theo tháng/kênh/vùng |
| **Lợi nhuận gộp & Biên gộp %** | `Doanh thu thuần − Giá vốn` ; `LN gộp / Doanh thu thuần` | Hiệu quả giá bán sau chiết khấu và giá vốn hàng bán |
| **Lợi nhuận đóng góp & Biên đóng góp %** | `LN gộp − Phí sàn − Phí vận chuyển hỗ trợ` ; `LN ĐG / Doanh thu thuần` | Hiệu quả thực còn lại theo từng kênh sau chi phí biến đổi |
| **Tỷ lệ chiết khấu %** | `Tổng tiền chiết khấu / Tổng GMV` | Kiểm soát mức độ khuyến mãi và rò rỉ biên lợi nhuận |
| **Tỷ lệ phí sàn %** | `Tổng phí sàn / Doanh thu thuần` | Theo dõi áp lực chi phí trên các sàn TMĐT |
| **Tỷ lệ hủy & hoàn hàng %** | `Số đơn hủy hoặc hoàn / Tổng số đơn phát sinh` | Đánh giá rủi ro vận hành và tỷ lệ hoàn đơn COD |
| **Giá trị đơn trung bình (AOV)** | `Doanh thu thuần / Số đơn hoàn thành` | Quy mô giỏ hàng trung bình trên mỗi đơn thành công |
| **Tăng trưởng YoY %** | `(DT kỳ này − DT cùng kỳ năm trước) / DT cùng kỳ năm trước` | Tốc độ tăng trưởng so với cùng kỳ năm trước |

*(Danh mục đầy đủ công thức SQL & DAX xem tại [`docs/metric_dictionary.md`](docs/metric_dictionary.md)).*

---

## 4. Giao diện Dashboard & Automation

### Power BI 3 Trang

1. **Trang 1 — Tổng quan Bán hàng Đa kênh:** 5 KPI Cards kèm biến động YoY, xu hướng Doanh thu vs Mục tiêu & Biên đóng góp theo tháng, hiệu suất 4 kênh, tỷ trọng doanh thu theo vùng miền và Top 10 SKU.
   ![Trang 1 Tổng quan Bán hàng Đa kênh](docs/screenshots/pbi_page1_overview.png)

2. **Trang 2 — Phân tích Kênh bán & Ngành hàng:** Field Parameter chọn chỉ số động (`Doanh thu thuần`, `Lợi nhuận gộp`, `Biên gộp %`, `AOV`), tỷ lệ hủy/hoàn theo phương thức thanh toán và bảng P&L 4 kênh.
   ![Trang 2 Kênh bán & Ngành hàng](docs/screenshots/pbi_page2_channel_category.png)

3. **Trang 3 — Hiệu suất Cửa hàng & Mùa vụ:** So sánh hiệu suất cửa hàng POS nửa đầu năm (H1) vs nửa cuối năm (H2) và 2 biểu đồ tròn tỷ trọng doanh thu theo loại ngày & hạng khách hàng.
   ![Trang 3 Cửa hàng & Mùa vụ](docs/screenshots/pbi_page3_pos_seasonality.png)

### Automation
Luồng **Microsoft Power Automate Cloud (`VN_Sales_Daily_Report_Alert`)** tự động làm mới Semantic Model trên Power BI Service qua On-premises Data Gateway, chạy truy vấn DAX lấy các chỉ số mới nhất, tạo bảng HTML và gửi email báo cáo hàng ngày *(hỗ trợ thêm trigger HTTP Webhook tại [`scripts/07_notify_power_automate.py`](scripts/07_notify_power_automate.py))*.

![Power Automate Cloud Run History](docs/screenshots/power_automate_run.png)

---

## 5. Cấu trúc Dự án

```text
sales_vn_pipeline/
├── run_daily_job.bat               # Script tổng hợp chạy tự động qua Windows Task Scheduler
├── .env.example                    # Mẫu cấu hình kết nối PostgreSQL & Power Automate Webhook
├── requirements.txt                # Thư viện Python
├── scripts/
│   ├── 00_fetch_github_reference.py   # Tải dữ liệu TMĐT VN tham chiếu từ GitHub
│   ├── 01_profile_real_data.py        # Thống kê tham số phân bố giá, chiết khấu, thương hiệu
│   ├── 02_generate_sales_data.py      # Sinh 650K+ dòng lịch sử và dữ liệu hàng ngày (--mode daily)
│   ├── 02b_compare_with_real.py       # So sánh thống kê dữ liệu sinh với dữ liệu tham chiếu
│   ├── 03_run_pipeline_to_postgres.py # Nạp tăng trưởng vào PostgreSQL 18 và chạy chuỗi SQL
│   ├── 03b_validate_before_bi.py      # 5 cổng kiểm định chất lượng dữ liệu trước khi vào BI
│   ├── 04_ai_insight_analyzer.py      # Tổng hợp bảng số liệu JSON từ tầng Mart
│   ├── 05_generate_ai_dashboard_web.py# Xuất trang báo cáo HTML tổng hợp
│   ├── 06_build_pbir_dashboard.py     # Sinh cấu hình bố cục 3 trang Power BI PBIR
│   └── 07_notify_power_automate.py    # Gửi HTTP POST kích hoạt Power Automate Webhook
├── sql/
│   ├── 01_init_schemas.sql            # Khởi tạo schema raw, staging, mart và bảng etl_file_log
│   ├── 02_staging_clean.sql           # Khử trùng, chuẩn hóa ngày/tỉnh, nội suy giá vốn, quarantine
│   └── 03_mart_star_schema.sql        # Star Schema vật lý và 6 View BI (38 cột)
├── powerbi/
│   ├── sales.pbip                     # Power BI Project (TMDL + PBIR)
│   ├── sales.SemanticModel/           # 34 DAX Measures, Star Schema, Field Parameters
│   ├── sales.Report/                  # Định nghĩa 3 trang báo cáo (43 visuals)
│   └── vn_sales_theme.json            # Theme màu Power BI
└── docs/
    ├── metric_dictionary.md           # Từ điển chỉ số và công thức DAX/SQL
    ├── power_automate_cloud_guide.md  # Hướng dẫn cài Gateway & Power Automate Cloud
    └── power_automate_payload_sample.json # JSON mẫu cho HTTP Webhook Trigger
```

---

## 6. Hướng dẫn Chạy Cục bộ

```powershell
# 1. Cài thư viện Python & tạo file .env từ mẫu
pip install -r requirements.txt
Copy-Item .env.example .env

# 2. Sinh dữ liệu lịch sử (650K+ dòng), nạp PostgreSQL 18 & kiểm định 5 cổng QA
python scripts/02_generate_sales_data.py --mode backfill --rows 650000
python scripts/03_run_pipeline_to_postgres.py --reset-raw
python scripts/03b_validate_before_bi.py

# 3. Chạy thử pipeline hàng ngày
cmd /c run_daily_job.bat

# 4. Mở báo cáo Power BI (cần tạo 64-bit ODBC DSN tên sales_vn_dwh)
# -> Mở powerbi/sales.pbip bằng Power BI Desktop và bấm Refresh
```
