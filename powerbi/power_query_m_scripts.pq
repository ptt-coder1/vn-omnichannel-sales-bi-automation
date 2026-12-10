/*
===============================================================================
POWER QUERY (M) — KẾT NỐI POSTGRESQL 18 VỚI 100% TÊN BẢNG & CỘT TIẾNG VIỆT
===============================================================================
Hướng dẫn dùng trong Power BI Desktop:
1. Vào Home -> Transform data (mở Power Query Editor).
2. Tạo 2 Parameter (Home -> Manage Parameters -> New Parameter):
   - Tên: pServer   | Type: Text | Current Value: localhost:5433
   - Tên: pDatabase | Type: Text | Current Value: sales_vn_dwh
3. Với mỗi bảng bên dưới: Home -> New Source -> Blank Query -> mở Advanced Editor
   -> dán đoạn M-code tương ứng -> đặt tên Query đúng theo tiêu đề Tiếng Việt.
   (Tất cả đều nối thẳng vào các View `mart.vw_bi_*` nên giữ nguyên Query Folding!)
===============================================================================
*/

// ----------------------------------------------------------------------------
// 1. Tên Query: Đơn hàng chi tiết  (Grain: 1 dòng = 1 SKU trong 1 đơn hàng)
// ----------------------------------------------------------------------------
let
    Source = PostgreSQL.Database(pServer, pDatabase),
    BangGoc = Source{[Schema="mart", Item="vw_bi_don_hang"]}[Data],
    ChuanHoaKieu = Table.TransformColumnTypes(BangGoc, {
        {"Mã đơn hàng", type text},
        {"STT dòng", Int64.Type},
        {"Ngày đặt hàng", type date},
        {"Đầu tháng", type date},
        {"Thời gian đặt hàng", type datetime},
        {"Mã sản phẩm (SKU)", type text},
        {"Mã khách hàng", type text},
        {"Mã cửa hàng", type text},
        {"Kênh bán", type text},
        {"Tỉnh/TP giao hàng", type text},
        {"Khu vực giao hàng", type text},
        {"Phương thức thanh toán", type text},
        {"Trạng thái đơn", type text},
        {"Đơn hoàn thành", type logical},
        {"Đơn hủy/hoàn", type logical},
        {"Flash Sale", type logical},
        {"Số lượng", Int64.Type},
        {"Đơn giá niêm yết (VNĐ)", Currency.Type},
        {"Đơn giá vốn (VNĐ)", Currency.Type},
        {"Doanh số gộp GMV (VNĐ)", Currency.Type},
        {"Tiền chiết khấu (VNĐ)", Currency.Type},
        {"Doanh thu sau chiết khấu (VNĐ)", Currency.Type},
        {"Tổng giá vốn (VNĐ)", Currency.Type},
        {"Phí sàn (VNĐ)", Currency.Type},
        {"Phí vận chuyển (VNĐ)", Currency.Type},
        {"Doanh thu thuần thực nhận (VNĐ)", Currency.Type},
        {"Giá vốn thực nhận (VNĐ)", Currency.Type},
        {"Lợi nhuận gộp (VNĐ)", Currency.Type},
        {"Lợi nhuận đóng góp (VNĐ)", Currency.Type}
    })
in
    ChuanHoaKieu

// ----------------------------------------------------------------------------
// 2. Tên Query: Danh mục Ngày  (Sau khi nạp -> Mark as date table -> chọn cột "Ngày")
// ----------------------------------------------------------------------------
let
    Source = PostgreSQL.Database(pServer, pDatabase),
    BangGoc = Source{[Schema="mart", Item="vw_bi_ngay"]}[Data],
    ChuanHoaKieu = Table.TransformColumnTypes(BangGoc, {
        {"Ngày", type date},
        {"Năm", Int64.Type},
        {"Quý", Int64.Type},
        {"Quý-Năm", type text},
        {"Tháng", Int64.Type},
        {"Năm-Tháng", type text},
        {"Đầu tháng", type date},
        {"Ngày trong tháng", Int64.Type},
        {"Thứ (số)", Int64.Type},
        {"Thứ trong tuần", type text},
        {"Cuối tuần", type logical},
        {"Ngày đôi khuyến mãi", type logical}
    })
in
    ChuanHoaKieu

// ----------------------------------------------------------------------------
// 3. Tên Query: Sản phẩm
// ----------------------------------------------------------------------------
let
    Source = PostgreSQL.Database(pServer, pDatabase),
    BangGoc = Source{[Schema="mart", Item="vw_bi_san_pham"]}[Data],
    ChuanHoaKieu = Table.TransformColumnTypes(BangGoc, {
        {"Mã sản phẩm (SKU)", type text},
        {"Tên sản phẩm", type text},
        {"Ngành hàng", type text},
        {"Nhóm hàng con", type text},
        {"Thương hiệu", type text},
        {"Hàng không thương hiệu (OEM)", type logical},
        {"Giá niêm yết (VNĐ)", Currency.Type},
        {"Giá vốn (VNĐ)", Currency.Type},
        {"Giá vốn nội suy", type logical},
        {"Đang kinh doanh", type logical}
    })
in
    ChuanHoaKieu

// ----------------------------------------------------------------------------
// 4. Tên Query: Khách hàng
// ----------------------------------------------------------------------------
let
    Source = PostgreSQL.Database(pServer, pDatabase),
    BangGoc = Source{[Schema="mart", Item="vw_bi_khach_hang"]}[Data],
    ChuanHoaKieu = Table.TransformColumnTypes(BangGoc, {
        {"Mã khách hàng", type text},
        {"Tên khách hàng", type text},
        {"Hạng khách hàng", type text},
        {"Tỉnh/Thành phố", type text},
        {"Khu vực", type text},
        {"Ngày đăng ký", type date}
    })
in
    ChuanHoaKieu

// ----------------------------------------------------------------------------
// 5. Tên Query: Cửa hàng
// ----------------------------------------------------------------------------
let
    Source = PostgreSQL.Database(pServer, pDatabase),
    BangGoc = Source{[Schema="mart", Item="vw_bi_cua_hang"]}[Data],
    ChuanHoaKieu = Table.TransformColumnTypes(BangGoc, {
        {"Mã cửa hàng", type text},
        {"Tên cửa hàng", type text},
        {"Tỉnh/Thành phố", type text},
        {"Khu vực", type text},
        {"Loại hình", type text}
    })
in
    ChuanHoaKieu

// ----------------------------------------------------------------------------
// 6. Tên Query: Mục tiêu doanh thu
// ----------------------------------------------------------------------------
let
    Source = PostgreSQL.Database(pServer, pDatabase),
    BangGoc = Source{[Schema="mart", Item="vw_bi_muc_tieu"]}[Data],
    ChuanHoaKieu = Table.TransformColumnTypes(BangGoc, {
        {"Đầu tháng", type date},
        {"Kênh bán", type text},
        {"Khu vực", type text},
        {"Mục tiêu doanh thu thuần (VNĐ)", Currency.Type},
        {"Mục tiêu biên lợi nhuận gộp", Percentage.Type}
    })
in
    ChuanHoaKieu

// ----------------------------------------------------------------------------
// 7. Tên Query: Chất lượng dữ liệu
// ----------------------------------------------------------------------------
let
    Source = PostgreSQL.Database(pServer, pDatabase),
    BangGoc = Source{[Schema="mart", Item="vw_bi_chat_luong_du_lieu"]}[Data]
in
    BangGoc
