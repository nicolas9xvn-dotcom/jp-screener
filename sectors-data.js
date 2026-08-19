/*
 * sectors-data.js
 * ----------------
 * Dữ liệu cho trang Heatmap theo ngành (33 ngành phân loại TSE).
 *
 * Mỗi ngành có:
 *   - name: tên tiếng Nhật (giống ảnh gốc)
 *   - nameVi: tên tiếng Việt
 *   - change: % thay đổi trong ngày (số dương = tăng, số âm = giảm)
 *   - weight: trọng số hiển thị (ô lớn/nhỏ trong heatmap), tương đối theo
 *             vốn hóa thị trường của ngành đó
 *
 * MÀU SẮC: theo quy ước Nhật Bản — ĐỎ = TĂNG GIÁ, XANH LÁ = GIẢM GIÁ
 * (ngược với quy ước phương Tây).
 *
 * >>> THAY DỮ LIỆU THẬT <<<
 * Để dùng số liệu thật, thay nội dung mảng SECTOR_DATA bằng dữ liệu lấy
 * từ API (ví dụ tính % thay đổi trung bình theo vốn hóa của các mã trong
 * từng ngành, dựa trên dữ liệu Yahoo Finance ở backend/server.py).
 */

const SECTOR_DATA = [
  { name: "電気機器", nameVi: "Điện - Điện tử", change: 0.90, weight: 10 },
  { name: "銀行業", nameVi: "Ngân hàng", change: -1.34, weight: 9 },
  { name: "情報・通信業", nameVi: "CNTT - Viễn thông", change: -0.45, weight: 8 },
  { name: "卸売業", nameVi: "Bán buôn", change: -0.69, weight: 6 },
  { name: "輸送用機器", nameVi: "Thiết bị vận tải", change: -1.91, weight: 8 },
  { name: "機械", nameVi: "Máy móc", change: -1.02, weight: 6 },
  { name: "サービス業", nameVi: "Dịch vụ", change: -0.61, weight: 5 },
  { name: "医薬品", nameVi: "Dược phẩm", change: -0.87, weight: 5 },
  { name: "食料品", nameVi: "Thực phẩm", change: 1.62, weight: 5 },
  { name: "小売業", nameVi: "Bán lẻ", change: -0.50, weight: 5 },
  { name: "保険業", nameVi: "Bảo hiểm", change: -0.35, weight: 4 },
  { name: "陸運業", nameVi: "Vận tải đường bộ", change: -0.44, weight: 3 },
  { name: "不動産業", nameVi: "Bất động sản", change: -0.95, weight: 3 },
  { name: "建設業", nameVi: "Xây dựng", change: -1.50, weight: 3 },
  { name: "化学", nameVi: "Hóa chất", change: 1.09, weight: 5 },
  { name: "非鉄金属", nameVi: "Kim loại màu", change: -1.76, weight: 2 },
  { name: "その他製品", nameVi: "Sản phẩm khác", change: 0.73, weight: 2 },
  { name: "精密機器", nameVi: "Thiết bị chính xác", change: -0.39, weight: 2 },
  { name: "電気・ガス業", nameVi: "Điện - Gas", change: 0.43, weight: 2 },
  { name: "証券業", nameVi: "Chứng khoán", change: -0.20, weight: 2 },
  { name: "ゴム製品", nameVi: "Sản phẩm cao su", change: -0.30, weight: 1 },
  { name: "金属製品", nameVi: "Sản phẩm kim loại", change: -0.55, weight: 1 },
  { name: "海運業", nameVi: "Vận tải biển", change: 1.20, weight: 1 },
  { name: "ガラス・土石製品", nameVi: "Thủy tinh - Vật liệu xây dựng", change: -0.62, weight: 1 },
  { name: "鉄鋼", nameVi: "Thép", change: -0.85, weight: 1 },
  { name: "その他金融業", nameVi: "Tài chính khác", change: -0.10, weight: 1 },
  { name: "石油・石炭製品", nameVi: "Dầu mỏ - Than đá", change: -0.78, weight: 1 },
  { name: "倉庫・運輸関連業", nameVi: "Kho bãi - Vận tải liên quan", change: -0.25, weight: 1 },
  { name: "繊維製品", nameVi: "Dệt may", change: -0.40, weight: 1 },
  { name: "パルプ・紙", nameVi: "Bột giấy - Giấy", change: -0.33, weight: 1 },
  { name: "鉱業", nameVi: "Khai khoáng", change: 0.55, weight: 1 },
  { name: "農林業", nameVi: "Nông - Lâm nghiệp", change: -0.15, weight: 1 },
  { name: "空運業", nameVi: "Vận tải hàng không", change: -1.05, weight: 1 },
];

/*
 * loadSectorData()
 * ----------------
 * Trả về dữ liệu ngành. Hiện đang trả về dữ liệu mẫu ở trên.
 * Khi nối API thật, có thể đổi hàm này thành gọi fetch(...) tương tự
 * như loadStockData() trong data.js.
 */
async function loadSectorData() {
  return SECTOR_DATA;
}

/* ================================================================
 * Dữ liệu ngành Mỹ (S&P 500 sectors — 11 ngành GICS)
 * ================================================================ */
const SECTOR_DATA_US = [
  { name: "Information Technology", nameVi: "Công nghệ thông tin", change: 1.82, weight: 10 },
  { name: "Health Care", nameVi: "Chăm sóc sức khỏe", change: 0.45, weight: 8 },
  { name: "Financials", nameVi: "Tài chính", change: 0.93, weight: 8 },
  { name: "Consumer Discretionary", nameVi: "Tiêu dùng tùy ý", change: -0.31, weight: 7 },
  { name: "Communication Services", nameVi: "Dịch vụ truyền thông", change: 1.15, weight: 7 },
  { name: "Industrials", nameVi: "Công nghiệp", change: 0.27, weight: 6 },
  { name: "Consumer Staples", nameVi: "Tiêu dùng thiết yếu", change: -0.18, weight: 5 },
  { name: "Energy", nameVi: "Năng lượng", change: -1.24, weight: 4 },
  { name: "Utilities", nameVi: "Tiện ích công cộng", change: 0.62, weight: 3 },
  { name: "Real Estate", nameVi: "Bất động sản", change: -0.55, weight: 3 },
  { name: "Materials", nameVi: "Vật liệu", change: 0.38, weight: 3 },
];

/* ================================================================
 * Dữ liệu ngành Việt Nam (theo phân loại VN-Index)
 * ================================================================ */
const SECTOR_DATA_VN = [
  { name: "Ngân hàng", nameVi: "Banking", change: 0.85, weight: 10 },
  { name: "Bất động sản", nameVi: "Real Estate", change: -0.42, weight: 8 },
  { name: "Thực phẩm & Đồ uống", nameVi: "Food & Beverage", change: 0.31, weight: 6 },
  { name: "Thép & Vật liệu", nameVi: "Steel & Materials", change: 1.24, weight: 5 },
  { name: "Công nghệ", nameVi: "Technology", change: 0.67, weight: 4 },
  { name: "Dầu khí", nameVi: "Oil & Gas", change: -0.55, weight: 4 },
  { name: "Điện & Năng lượng", nameVi: "Power & Energy", change: 0.43, weight: 3 },
  { name: "Bán lẻ", nameVi: "Retail", change: -0.28, weight: 3 },
  { name: "Chứng khoán", nameVi: "Securities", change: 1.05, weight: 3 },
  { name: "Vận tải & Logistics", nameVi: "Transport & Logistics", change: 0.18, weight: 2 },
  { name: "Dệt may & Xuất khẩu", nameVi: "Textile & Export", change: -0.62, weight: 2 },
  { name: "Bảo hiểm", nameVi: "Insurance", change: 0.22, weight: 2 },
];

/* Trả về dữ liệu ngành theo thị trường */
async function loadSectorDataByMarket(market) {
  if (market === "us") return SECTOR_DATA_US;
  if (market === "vn") return SECTOR_DATA_VN;
  return SECTOR_DATA; // JP (mặc định)
}
