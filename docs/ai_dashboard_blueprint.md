# Báo cáo Điều hành Ban Giám đốc & Thiết kế Dashboard 3 Trang (`sales_vn_dwh`)

> **Phạm vi dữ liệu:** `649.712` dòng sạch (`01/01/2025` → `02/12/2026`, PostgreSQL 18 `sales_vn_dwh.mart`).
> **Lưu ý kiểm định:** Năm 2026 mới đến `02/12` *(thiếu 29 ngày cuối T12)*; chưa có chi phí Ads/KOL & Tồn kho → mọi quyết định dưới đây đều được kiểm soát thận trọng ở **Level 1–2**.

---

## 1. Tóm tắt 30 giây cho Ban Giám đốc

* **Tăng trưởng quy mô tốt nhưng đang chảy máu biên lợi nhuận:** GMV 2026 YTD (`335.7B`) đã vượt cả năm 2025 (`327.0B`), nhưng **Biên lợi nhuận đóng góp giảm `-2.4 đ%`** (`15.5% → 13.2%`), tương đương **~`6.4B` lợi nhuận bị bào mòn**.
* **Hai điểm nóng cần can thiệp ngay:**
  1. **POS Đà Nẵng (`ST04`) & Cần Thơ (`ST07`)** giảm giá tới `~35%` trong H2/2026 gây **lỗ gộp `-532.1M`**.
  2. **TikTok Shop** bán `59.4B` nhưng **biên đóng góp chỉ còn `0.7%`** (`409M`) do tỷ lệ hủy/hoàn `20.5%` + chiết khấu `18.8%` + phí sàn `9.5%`.
* **Điểm tập trung cần bảo vệ:** **Top 20% SKU (`90/450`) gánh `92.1%` doanh thu**; Ngày đôi tăng **`+71.5%`** tải đơn/ngày.

---

## 2. Bốn Insight cốt lõi (Chuẩn QA Ban Giám đốc)

| ID | Phát hiện & So sánh (Data + n + Baseline) | Nguyên nhân (`[Evidence-backed]` vs `[Hypothesis]`) | Tác động & Giới hạn | Quyết định & Owner |
| :--- | :--- | :--- | :--- | :--- |
| **`INS-001`** *(RQ1)* | **Bẫy tăng trưởng GMV:** 2026 YTD (`n=168.171` đơn) GMV `335.7B` vượt 2025 (`327.0B`), nhưng LN đóng góp giảm `42.4B → 35.3B`, **Biên ĐG giảm `15.5% → 13.2%` (-2.4 đ%)**. | 🟢 `[Evidence-backed]` Tỷ trọng TikTok Shop tăng + 2 CH POS chiết khấu 35% H2.<br>🟡 `[Hypothesis]` Áp lực chỉ tiêu GMV cuối năm *(cần check KPI Sales)*. | **~6.4B** biên bị bào mòn. *Giới hạn:* 2026 thiếu 29 ngày T12; 6 SKU nội suy giá vốn. | **[Level 2]** Chuyển họp tuần sang *Net Rev + Biên ĐG %*.<br>👤 *Sales Director & Finance* |
| **`INS-002`** *(RQ3)* | **Bẫy biên TikTok Shop:** Doanh thu `59.4B` (`n=45.438` đơn), nhưng **Biên ĐG chỉ `0.7%`** (thấp hơn **35×** POS `24.4%` và **9×** Shopee `6.4%`). | 🟢 `[Evidence-backed]` Hủy/Hoàn `20.5%` + Chiết khấu `18.8%` + Phí sàn `9.5%` (lặp lại cả 2 năm).<br>🟡 `[Hypothesis]` Bom hàng COD livestream *(cần check lý do hoàn)*. | Chiếm `22.2%` DT nhưng chỉ góp `1.2%` LN ĐG. *Giới hạn:* Chưa cộng chi phí Ads/KOL. | **[Level 1–2]** Drill-down COD/SKU + A/B test trần chiết khấu *(chưa ngừng kênh)*.<br>👤 *E-commerce Manager* |
| **`INS-003`** *(RQ4)* | **Lỗ gộp POS H2/2026:** `ST04` (`n=2.370`) & `ST07` (`n=1.604`) sụp Biên gộp từ `+26.5%` (H1) xuống **`-10.8%`** (H2), trong khi 5 CH POS khác giữ ổn định `+26.5%`. | 🟢 `[Evidence-backed]` Chiết khấu tăng đột biến 28× lên `~35%` từ T7/2026.<br>🟡 `[Hypothesis]` Lỗi chồng mã POS hoặc sai phạm thu ngân *(cần POS Audit Log)*. | **Lỗ gộp `-532.1M`** (~`106M/tháng`). *Giới hạn:* Thiếu `cashier_id` & `promo_code`. | **[Level 2 — Khẩn]** Audit máy POS 2 CH + khóa trần chiết khấu `>15%`.<br>👤 *Regional Retail & Audit* |
| **`INS-004`** *(RQ2)* | **Pareto & Ngày đôi:** Top 20% SKU (`90/450`) tạo **`92.1%` DT**. Ngày đôi (`n=9`) đạt `1.27B/ngày` (**+71.5%** vs ngày thường `0.74B/ngày`). | 🟢 `[Evidence-backed]` Phân bố bán hàng lệch phải mạnh khớp đặc trưng TMĐT VN.<br>🟡 `[Hypothesis]` 180 SKU cuối (`1.3%` DT) có thể đọng vốn kho *(cần bảng Tồn kho)*. | Đứt hàng Top 90 SKU đe dọa **>92% DT**. *Giới hạn:* Chưa có bảng Tồn kho để xét ngừng mã. | **[Level 2]** Khóa tồn kho an toàn cho Top 90 SKU trước 12/12 & Tết.<br>👤 *Supply Chain Manager* |

---

## 3. Kiến trúc Power BI 3 Trang (Full HD 16:9 — `sales.pbip`)

1. **Trang 1 — `TỔNG QUAN BÁN HÀNG ĐA KÊNH` (Góc nhìn Ban Giám đốc đa chiều):**
   * **Hàng 1 (Tầng 1):** 5 KPI Cards (`B` / `%`) kèm dòng tăng/giảm **Xanh – Đỏ động (`▲ / ▼`)** so với năm trước.
   * **Hàng 2 (Tầng 1 — Full Width `1632px`):** Biểu đồ **Doanh thu vs Mục tiêu & Biên đóng góp theo Tháng**.
   * **Hàng 3 (Tầng 2 & 3 — 3 khung cân đối):** **4 Kênh bán hàng** | **Biểu đồ tròn Tỷ trọng Doanh thu theo Vùng miền** *(bấm lọc chéo toàn trang & cả Mục tiêu)* | **Top 10 SKU chủ lực**.
2. **Trang 2 — `PHÂN TÍCH KÊNH BÁN & NGÀNH HÀNG`:**
   * Nút chọn động **Field Parameter (`Chon_Chi_So`)** tự đổi đơn vị `B` / `%` / `M` cho biểu đồ Ngành hàng.
   * Drill-down **Tỷ lệ Hủy/Hoàn theo Phương thức thanh toán (COD)** + **Bảng P&L 4 Kênh**.
3. **Trang 3 — `HIỆU SUẤT CỬA HÀNG & MÙA VỤ`:**
   * Trái: So sánh trực diện **POS H1 (Baseline `+26.5%`)** vs **POS H2 (Cảnh báo `ST04`/`ST07` `-10.8%`)**.
   * Phải: **2 Biểu đồ tròn Donut tương tác** — **Tỷ trọng Doanh thu theo Loại ngày** *(Ngày thường / Cuối tuần / Ngày đôi — rõ chữ Tiếng Việt, hết `0/1`)* & **Tỷ trọng Doanh thu theo Hạng khách hàng** *(bấm lọc chéo theo từng Cửa hàng / Kênh / Năm)*.
