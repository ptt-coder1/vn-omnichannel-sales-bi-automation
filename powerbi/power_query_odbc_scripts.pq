/*
===============================================================================
POWER QUERY (M) — KẾT NỐI POSTGRESQL 18 QUA ODBC (`dsn=sales_vn_dwh`)
SCHEMA CONTRACT SIÊU GỌN: CHỈ GIỮ 38 CỘT ĐÓNG GÓP VÀO DAX / STAR SCHEMA / VISUAL
===============================================================================
Mọi bảng đều khóa cố định cột bằng `Table.SelectColumns` + chuẩn hóa kiểu dữ liệu
(giữ nguyên Query Folding về PostgreSQL 18 để tự động Refresh hằng ngày siêu nhẹ).
===============================================================================
*/

// 1. Tên Query: Đơn hàng chi tiết (16 cột cốt lõi — đã loại 13 cột dư thừa)
let
    Source = Odbc.DataSource("dsn=sales_vn_dwh", [HierarchicalNavigation=true]),
    sales_vn_dwh_Database = Source{[Name="sales_vn_dwh", Kind="Database"]}[Data],
    mart_Schema = sales_vn_dwh_Database{[Name="mart", Kind="Schema"]}[Data],
    BangGoc = mart_Schema{[Name="vw_bi_don_hang", Kind="View"]}[Data],
    ChonCot = Table.SelectColumns(BangGoc, {
        "Mã đơn hàng", "Ngày đặt hàng", "Mã sản phẩm (SKU)", "Mã khách hàng", "Mã cửa hàng",
        "Kênh bán", "Khu vực giao hàng", "Phương thức thanh toán", "Đơn hoàn thành", "Đơn hủy/hoàn",
        "Doanh số gộp GMV (VNĐ)", "Tiền chiết khấu (VNĐ)", "Phí sàn (VNĐ)",
        "Doanh thu thuần thực nhận (VNĐ)", "Lợi nhuận gộp (VNĐ)", "Lợi nhuận đóng góp (VNĐ)"
    }),
    ChuanHoaKieu = Table.TransformColumnTypes(ChonCot, {
        {"Mã đơn hàng", type text},
        {"Ngày đặt hàng", type date},
        {"Mã sản phẩm (SKU)", type text},
        {"Mã khách hàng", type text},
        {"Mã cửa hàng", type text},
        {"Kênh bán", type text},
        {"Khu vực giao hàng", type text},
        {"Phương thức thanh toán", type text},
        {"Đơn hoàn thành", type logical},
        {"Đơn hủy/hoàn", type logical},
        {"Doanh số gộp GMV (VNĐ)", Currency.Type},
        {"Tiền chiết khấu (VNĐ)", Currency.Type},
        {"Phí sàn (VNĐ)", Currency.Type},
        {"Doanh thu thuần thực nhận (VNĐ)", Currency.Type},
        {"Lợi nhuận gộp (VNĐ)", Currency.Type},
        {"Lợi nhuận đóng góp (VNĐ)", Currency.Type}
    })
in
    ChuanHoaKieu

// 2. Tên Query: Danh mục Ngày (7 cột — Mark as date table -> cột "Ngày")
let
    Source = Odbc.DataSource("dsn=sales_vn_dwh", [HierarchicalNavigation=true]),
    sales_vn_dwh_Database = Source{[Name="sales_vn_dwh", Kind="Database"]}[Data],
    mart_Schema = sales_vn_dwh_Database{[Name="mart", Kind="Schema"]}[Data],
    BangGoc = mart_Schema{[Name="vw_bi_ngay", Kind="View"]}[Data],
    ChonCot = Table.SelectColumns(BangGoc, {
        "Ngày", "Năm", "Tháng", "Năm-Tháng", "Đầu tháng", "Cuối tuần", "Ngày đôi khuyến mãi"
    }),
    ChuanHoaKieu = Table.TransformColumnTypes(ChonCot, {
        {"Ngày", type date},
        {"Năm", Int64.Type},
        {"Tháng", Int64.Type},
        {"Năm-Tháng", type text},
        {"Đầu tháng", type date},
        {"Cuối tuần", type logical},
        {"Ngày đôi khuyến mãi", type logical}
    })
in
    ChuanHoaKieu

// 3. Tên Query: Sản phẩm (4 cột)
let
    Source = Odbc.DataSource("dsn=sales_vn_dwh", [HierarchicalNavigation=true]),
    sales_vn_dwh_Database = Source{[Name="sales_vn_dwh", Kind="Database"]}[Data],
    mart_Schema = sales_vn_dwh_Database{[Name="mart", Kind="Schema"]}[Data],
    BangGoc = mart_Schema{[Name="vw_bi_san_pham", Kind="View"]}[Data],
    ChonCot = Table.SelectColumns(BangGoc, {
        "Mã sản phẩm (SKU)", "Tên sản phẩm", "Ngành hàng", "Giá vốn nội suy"
    }),
    ChuanHoaKieu = Table.TransformColumnTypes(ChonCot, {
        {"Mã sản phẩm (SKU)", type text},
        {"Tên sản phẩm", type text},
        {"Ngành hàng", type text},
        {"Giá vốn nội suy", type logical}
    })
in
    ChuanHoaKieu

// 4. Tên Query: Khách hàng (3 cột — đã bỏ Tên khách hàng 65K dòng để tiết kiệm RAM & bảo mật PII)
let
    Source = Odbc.DataSource("dsn=sales_vn_dwh", [HierarchicalNavigation=true]),
    sales_vn_dwh_Database = Source{[Name="sales_vn_dwh", Kind="Database"]}[Data],
    mart_Schema = sales_vn_dwh_Database{[Name="mart", Kind="Schema"]}[Data],
    BangGoc = mart_Schema{[Name="vw_bi_khach_hang", Kind="View"]}[Data],
    ChonCot = Table.SelectColumns(BangGoc, {
        "Mã khách hàng", "Hạng khách hàng", "Khu vực"
    }),
    ChuanHoaKieu = Table.TransformColumnTypes(ChonCot, {
        {"Mã khách hàng", type text},
        {"Hạng khách hàng", type text},
        {"Khu vực", type text}
    })
in
    ChuanHoaKieu

// 5. Tên Query: Cửa hàng (4 cột)
let
    Source = Odbc.DataSource("dsn=sales_vn_dwh", [HierarchicalNavigation=true]),
    sales_vn_dwh_Database = Source{[Name="sales_vn_dwh", Kind="Database"]}[Data],
    mart_Schema = sales_vn_dwh_Database{[Name="mart", Kind="Schema"]}[Data],
    BangGoc = mart_Schema{[Name="vw_bi_cua_hang", Kind="View"]}[Data],
    ChonCot = Table.SelectColumns(BangGoc, {
        "Mã cửa hàng", "Tên cửa hàng", "Tỉnh/Thành phố", "Loại hình"
    }),
    ChuanHoaKieu = Table.TransformColumnTypes(ChonCot, {
        {"Mã cửa hàng", type text},
        {"Tên cửa hàng", type text},
        {"Tỉnh/Thành phố", type text},
        {"Loại hình", type text}
    })
in
    ChuanHoaKieu

// 6. Tên Query: Mục tiêu doanh thu (4 cột)
let
    Source = Odbc.DataSource("dsn=sales_vn_dwh", [HierarchicalNavigation=true]),
    sales_vn_dwh_Database = Source{[Name="sales_vn_dwh", Kind="Database"]}[Data],
    mart_Schema = sales_vn_dwh_Database{[Name="mart", Kind="Schema"]}[Data],
    BangGoc = mart_Schema{[Name="vw_bi_muc_tieu", Kind="View"]}[Data],
    ChonCot = Table.SelectColumns(BangGoc, {
        "Đầu tháng", "Kênh bán", "Khu vực", "Mục tiêu doanh thu thuần (VNĐ)"
    }),
    ChuanHoaKieu = Table.TransformColumnTypes(ChonCot, {
        {"Đầu tháng", type date},
        {"Kênh bán", type text},
        {"Khu vực", type text},
        {"Mục tiêu doanh thu thuần (VNĐ)", Currency.Type}
    })
in
    ChuanHoaKieu
