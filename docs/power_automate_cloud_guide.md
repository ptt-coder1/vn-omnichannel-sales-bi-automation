# Hướng dẫn Triển khai Tự động hóa Toàn trình: Windows Task Scheduler + Power BI Service + Power Automate Cloud

> **Kiến trúc chuẩn doanh nghiệp (End-to-End Automation):**
> `08:00 AM Task Scheduler` → `run_daily_job.bat (Python + PostgreSQL 18 + 5 QA Gates)` → `Webhook / Gateway` → `Power BI Service Refresh` → `Power Automate Cloud gửi Email/Teams cảnh báo Ban Giám đốc`.

---

## Bước 1: Đặt lịch chạy tự động trên Windows Task Scheduler (`08:00 AM` mỗi ngày)

Mở **PowerShell** và chạy đúng 1 đoạn lệnh sau để đăng ký lịch `VN_Sales_Daily_Automation`:

```powershell
$action   = New-ScheduledTaskAction -Execute "d:\tam\sales_vn_pipeline\run_daily_job.bat" -WorkingDirectory "d:\tam\sales_vn_pipeline"
$trigger  = New-ScheduledTaskTrigger -Daily -At 8:00AM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfOnBatteries
Register-ScheduledTask -TaskName "VN_Sales_Daily_Automation" -Action $action -Trigger $trigger -Settings $settings -Description "Daily Vietnamese Sales ETL + PostgreSQL 18 + 5 QA Gates + Power Automate Notifier" -Force
```

*Kiểm tra nhanh:* Mở **Task Scheduler** → `Task Scheduler Library` → chuột phải vào `VN_Sales_Daily_Automation` → **Run** → xem log tại `d:\tam\sales_vn_pipeline\logs\last_run.log`.

---

## Bước 2: Đẩy báo cáo lên Power BI Service

1. Mở `d:\tam\sales_vn_pipeline\powerbi\sales.pbip` bằng **Power BI Desktop**.
2. Đăng nhập tài khoản Microsoft 365 công ty/trường học (góc phải trên).
3. Bấm **Home → Publish** → chọn Workspace (ví dụ `My workspace` hoặc `Sales Analytics`).
4. Sau khi Publish xong, mở trình duyệt vào `https://app.powerbi.com` để thấy **Report `sales`** và **Semantic Model `sales`**.

---

## Bước 3: Cài On-premises Data Gateway (cầu nối Cloud ↔ PostgreSQL 18 trên máy bạn)

Vì PostgreSQL 18 đang chạy cục bộ (`localhost:5433`), Power BI Service trên Cloud **không thể tự xuyên vào máy bạn** nếu không có Gateway:

1. Tải & cài **On-premises data gateway (Standard mode)** hoặc **Personal mode** từ `https://powerbi.microsoft.com/gateway/` → đăng nhập cùng tài khoản Power BI Service.
2. Vào `https://app.powerbi.com` → tìm Semantic Model **`sales`** → bấm dấu `...` → **Settings**.
3. Mở mục **Gateway and cloud connections**:
   * Map kết nối ODBC **`dsn=sales_vn_dwh`** tới Gateway vừa cài (chọn **Add to gateway**, nhập `Connection string: dsn=sales_vn_dwh`, Authentication: `Basic` → `postgres` / mật khẩu DB).
   * Bấm **Apply**.
4. Test thử 1 lần: Quay ra Workspace → bấm nút **Refresh now** trên Semantic Model `sales`. Nếu báo **Completed** không lỗi là cầu nối Gateway đã thông 100%!

---

## Bước 4: Tạo Flow trên Microsoft Power Automate Cloud (`https://make.powerautomate.com`)

Chọn **1 trong 2 kiểu Trigger** tùy gói bản quyền Microsoft 365 bạn đang dùng:

### Cách A (Khuyên dùng — Event-Driven tức thì, cần Power Automate Premium / Trial)
*Chạy ngay khi 5 cổng QA PASS; nếu QA FAIL thì **chặn không Refresh Power BI** và gửi cảnh báo đỏ!*

1. Vào **Create → Instant cloud flow → Skip** → thêm Trigger **`When an HTTP request is received`**.
   * Bấm **`Use sample payload to generate schema`** → dán toàn bộ nội dung file `d:\tam\sales_vn_pipeline\docs\power_automate_payload_sample.json` → **Done**.
   * Lưu Flow (Save) → copy **HTTP POST URL** vừa sinh ra → dán vào dòng `POWER_AUTOMATE_WEBHOOK_URL=...` trong file `d:\tam\sales_vn_pipeline\.env`.
2. Thêm khối **`Condition` (Kiểm tra QA Gate):**
   * `should_refresh_powerbi` **is equal to** `true`
3. Trong nhánh **`If yes` (QA PASS):**
   * **Action 1:** Power BI → **`Refresh a dataset`** → chọn Workspace + Semantic Model `sales`.
   * **Action 2:** Outlook (`Send an email (V2)`) hoặc Teams (`Post message in a chat or channel`):
     * **Subject:** `[Báo cáo Bán hàng] Cập nhật @{triggerBody()?['max_order_date']} — DT @{triggerBody()?['net_revenue_2026_b']}B | Biên ĐG @{triggerBody()?['contribution_margin_2026_pct']}%`
     * **Body:**
       * Dữ liệu sạch: `@{triggerBody()?['clean_mart_rows']}` dòng (`5/5 QA Gates PASS`)
       * Doanh thu thuần 2026: **`@{triggerBody()?['net_revenue_2026_b']}B`** | LN Đóng góp: **`@{triggerBody()?['contribution_profit_2026_b']}B`** (`@{triggerBody()?['contribution_margin_2026_pct']}%`)
       * **Cảnh báo điểm nóng:** `@{triggerBody()?['alert_summary']}`
       * Link xem Dashboard tương tác: *(dán link Power BI Service Report của bạn)*
4. Trong nhánh **`If no` (QA FAIL):**
   * **Action:** Gửi Email/Teams **KHẨN CẤP (`[QA FAIL] Đã chặn Refresh Power BI`)** kèm nội dung `@{triggerBody()?['alert_summary']}` cho Data Engineer kiểm tra `logs\last_run.log`.

---

### Cách B (Dùng miễn phí với gói Microsoft 365 Standard — không cần Premium HTTP Trigger)
1. Vào **Create → Scheduled cloud flow**:
   * Đặt chạy **Every 1 Day lúc `08:15 AM`** *(sau Task Scheduler `08:00 AM` 15 phút)*.
2. **Action 1:** Power BI → **`Refresh a dataset`** → chọn Workspace + Semantic Model `sales`.
3. **Action 2:** **`Delay`** `3 minutes` *(đợi Power BI Service nạp xong 650K dòng)*.
4. **Action 3:** Power BI → **`Run a query against a dataset`** → chọn Workspace + `sales`, dán câu DAX sau:

```dax
EVALUATE
ROW(
    "NgayCapNhat", [Nhãn cập nhật dữ liệu],
    "DoanhThuThuan_B", ROUND([Doanh thu thuần (VNĐ)] / 1000000000, 1),
    "BienDongGop_Pct", ROUND([Biên lợi nhuận đóng góp %] * 100, 1),
    "TyLeHuyHoan_Pct", ROUND([Tỷ lệ hủy & hoàn hàng %] * 100, 1)
)
```

5. **Action 4:** **`Send an email (V2)`** (Outlook) hoặc **`Post message in a chat or channel`** (Teams) dùng giá trị trả về từ `First table rows` của Action 3 để gửi bản tóm tắt mỗi sáng lúc `08:18 AM`!

---

## Bước 5: Test khép kín End-to-End (1 lệnh duy nhất)

Sau khi dán `POWER_AUTOMATE_WEBHOOK_URL` vào `.env`, mở PowerShell chạy test:

```powershell
python d:\tam\sales_vn_pipeline\scripts\07_notify_power_automate.py --status PASS
```

* Nếu terminal báo **`[PA-CLOUD] Triggered Power Automate Cloud Flow OK (HTTP 202)!`** → kiểm tra mục **Run history** trên Power Automate Cloud + hộp thư Outlook/Teams của bạn là thấy báo cáo nhảy về ngay lập tức!
