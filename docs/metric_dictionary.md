# Metric Dictionary — Hệ thống Bán hàng Đa kênh VN (`sales_vn_dwh`)

> Tuân thủ nguyên tắc **Grain & Metric Dictionary** trước khi dựng Power Query / DAX để đảm bảo mọi tầng Dashboard đều thống nhất một định nghĩa duy nhất.

| Metric | Định nghĩa nghiệp vụ | Tử số (Numerator) | Mẫu số (Denominator) | Grain tính toán | Mốc thời gian | Metric Owner |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **GMV (Gross Merchandise Value)** | Tổng giá trị đơn hàng phát sinh trước giảm giá (kể cả đơn hủy/hoàn) | `SUM(gross_revenue_vnd)` | — | Order Line (`order_id, line_no`) | `date_key` (Ngày đặt) | E-commerce / Sales Ops |
| **Recognized Net Revenue** | Doanh thu thuần thực nhận (chỉ tính đơn `Completed`, đã trừ chiết khấu) | `SUM(recognized_net_revenue_vnd)` | — | Order Line | `date_key` | Finance / Sales Manager |
| **Target Achievement %** | Tỷ lệ hoàn thành mục tiêu doanh thu thuần | `SUM(recognized_net_revenue_vnd)` | `SUM(target_net_revenue_vnd)` | Month × Channel × Region | `month_start_date` | Sales Director |
| **Gross Profit & Gross Margin %** | Lợi nhuận gộp và biên lợi nhuận gộp trên đơn hoàn thành | `SUM(gross_profit_vnd)` | `SUM(recognized_net_revenue_vnd)` | Order Line | `date_key` | Finance |
| **Contribution Profit & Margin %** | Lợi nhuận đóng góp sau khi trừ thêm phí sàn (`platform_fee`) & chi phí vận chuyển đơn hoàn | `SUM(contribution_profit_vnd)` | `SUM(recognized_net_revenue_vnd)` | Order Line | `date_key` | Finance / Head of Retail |
| **Order Count (Completed)** | Số đơn hàng hoàn thành (PHẢI dùng `DISTINCTCOUNT`, không dùng `COUNT` dòng!) | `DISTINCTCOUNT(order_id)` *(where Completed)* | — | Order (`order_id`) | `date_key` | Sales Ops |
| **AOV (Average Order Value)** | Giá trị trung bình mỗi đơn hàng hoàn thành | `SUM(recognized_net_revenue_vnd)` | `DISTINCTCOUNT(order_id)` *(where Completed)* | Order (`order_id`) | `date_key` | Marketing / Sales |
| **Cancel & Return Rate %** | Tỷ lệ đơn hàng bị hủy hoặc hoàn trả trên tổng đơn phát sinh | `DISTINCTCOUNT(order_id)` *(Cancelled/Returned)* | `DISTINCTCOUNT(order_id)` *(All valid)* | Order (`order_id`) | `date_key` | Operations / Fulfillment |
| **Discount Rate %** | Tỷ lệ chiết khấu bình quân trên giá niêm yết | `SUM(discount_amount_vnd)` | `SUM(gross_revenue_vnd)` | Order Line | `date_key` | Pricing / Trade Marketing |
| **Active Customers** | Số khách hàng định danh có mua hàng thành công (loại trừ `KH_WALKIN` nếu đo retention) | `DISTINCTCOUNT(customer_id)` | — | Customer (`customer_id`) | `date_key` | CRM / Marketing |
