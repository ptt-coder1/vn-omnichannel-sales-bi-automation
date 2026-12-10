# Báo cáo Đối chiếu Dữ liệu Mô phỏng vs Dữ liệu Thật (GitHub `shopee.vn`)

## 1. Đối chiếu Phân phối Giá, Chiết khấu & Độ khuyết dữ liệu

| Chỉ số kiểm định | Dữ liệu thật GitHub (`shopee.vn`, VND) | Dữ liệu mô phỏng (Hướng 3 - VN) | Nhận xét |
| :--- | ---: | ---: | :--- |
| **Số lượng sản phẩm (SKU)** | 66 | 450 | Đủ phong phú 6 ngành hàng VN |
| **Số dòng đơn hàng Raw (24 tháng)** | *(Không có bảng giao dịch)* | **657,800** | Quy mô lớn (24 file CSV tháng) |
| **Giá bán — P25 (VNĐ)** | 113,700 | 139,250 | Khớp phân khúc phổ thông |
| **Giá bán — Median (VNĐ)** | 191,500 | 216,500 | Sát mức trung vị thực tế |
| **Giá bán — P75 (VNĐ)** | 1,088,000 | 366,500 | Có phân khúc trung-cao |
| **Giá bán — P90 (VNĐ)** | 7,484,500 | 925,400 | Có đuôi dài hàng điện máy/công nghệ |
| **Độ lệch phải giá (Skewness)** | 6.79 | 8.72 | Không bị phân phối đều giả tạo |
| **Tỷ lệ thiếu Brand (`brand IS NULL`)** | 54.5% | 52.0% | Giống tỷ lệ hàng OEM trên sàn VN |
| **Tỷ lệ sản phẩm có chiết khấu (Shopee)** | 72.7% | 72.0% | Khớp hành vi khuyến mãi sàn |
| **Chiết khấu trung vị khi có giảm (Shopee)** | 36.0% | 20.0% | Sát thực tế biên bán lẻ |
| **Tập trung Pareto (Top 20% SKU / Doanh thu)** | *(Cột `sold` bị lỗi toàn 0)* | **92.1%** | Đạt quy luật 80/20 thực tế |

## 2. Các lỗi dữ liệu bẩn đã cài đặt (Để luyện SQL Staging & Data Validation)

| Loại lỗi dữ liệu thực tế | Tỷ lệ trong Raw Data | Cách xử lý ở tầng PostgreSQL `staging` |
| :--- | ---: | :--- |
| Dòng trùng lặp hoàn toàn (webhook/POS retry) | **1.19%** | Khử trùng bằng `ROW_NUMBER() OVER (PARTITION BY order_id, line_no)` |
| Lẫn định dạng ngày (`dd/mm/yyyy`, `yyyy/mm/dd`) | **8.04%** | Chuẩn hóa đa mẫu `TO_TIMESTAMP` / regex về `TIMESTAMP` |
| Tên tỉnh thành sai chính tả / viết tắt (`HCM`, `HN`, `Da Nang`) | **12.02%** | Map về bảng chuẩn 11 tỉnh thành & 3 miền |
| Dòng bất thường nặng (`qty <= 0`, `price = 0`, `discount > gross`) | **0.27%** | Tách sang bảng `staging.quarantine_orders` để audit, không xóa im lặng |
| Thiếu `customer_id` (khách lẻ POS) | **1.85%** | Gán `KH_WALKIN` thay vì loại bỏ đơn hợp lệ |
| Thiếu `unit_cost_vnd` trong `products.xlsx` | **1.33%** | Đánh cờ `is_cost_imputed` & nội suy theo biên lợi nhuận trung vị ngành hàng |

## 3. Kiểm tra "Câu chuyện nghiệp vụ ẩn" (Để Dashboard & AI tìm Insight thật)

| Kênh bán (Channel) | Số dòng Raw | Tỷ lệ Hủy + Hoàn hàng (%) |
| :--- | ---: | ---: |
| POS | 187,643 | 1.98% |
| Shopee | 233,068 | 7.93% |
| TikTok Shop | 148,303 | 20.36% |
| Website | 88,786 | 6.51% |
