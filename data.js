/*
 * data.js
 * -------
 * DỮ LIỆU MẪU (MOCK DATA) — không phải dữ liệu thật.
 *
 * Mỗi mã cổ phiếu có:
 *   - code, name, sector: thông tin cơ bản
 *   - history: mảng 200 phiên giá đóng cửa gần nhất (gần giả lập, có nhiễu ngẫu nhiên)
 *
 * ĐỂ DÙNG DỮ LIỆU THẬT TỪ YAHOO FINANCE:
 *   Thay thế hàm `loadStockData()` ở cuối file này bằng một lệnh gọi
 *   tới backend của bạn (ví dụ: fetch('/api/stocks')) trả về cùng cấu trúc
 *   { code, name, sector, history: [{date, close, volume}, ...] }
 *   Xem file backend/stock_screener.py để biết cách lấy dữ liệu bằng yfinance.
 */

const STOCK_LIST = [
  { code: "7261", name: "Mazda Motor Corporation", sector: "Hàng tiêu dùng không thiết yếu", basePrice: 1114 },
  { code: "8593", name: "Mitsubishi HC Capital Inc.", sector: "Tài chính", basePrice: 1325.5 },
  { code: "5019", name: "Idemitsu Kosan Co., Ltd.", sector: "Năng lượng", basePrice: 1332 },
  { code: "8604", name: "Nomura Holdings, Inc.", sector: "Tài chính", basePrice: 1387 },
  { code: "7267", name: "Honda Motor Co., Ltd.", sector: "Hàng tiêu dùng không thiết yếu", basePrice: 1437.5 },
  { code: "8801", name: "Mitsui Fudosan Co., Ltd.", sector: "Bất động sản", basePrice: 1546.5 },
  { code: "8750", name: "Daiichi Life Group, Inc.", sector: "Tài chính", basePrice: 1732 },
  { code: "7733", name: "Olympus Corporation", sector: "Chăm sóc sức khỏe", basePrice: 1803 },
  { code: "6902", name: "DENSO Corporation", sector: "Hàng tiêu dùng không thiết yếu", basePrice: 1882.5 },
  { code: "3382", name: "Seven & i Holdings Co., Ltd.", sector: "Hàng tiêu dùng thiết yếu", basePrice: 1941 },
  { code: "4503", name: "Astellas Pharma Inc.", sector: "Chăm sóc sức khỏe", basePrice: 2140.5 },
  { code: "7270", name: "Subaru Corporation", sector: "Hàng tiêu dùng không thiết yếu", basePrice: 2535.5 },
  { code: "5108", name: "Bridgestone Corporation", sector: "Công nghiệp", basePrice: 3417 },
  { code: "1605", name: "Inpex Corporation", sector: "Năng lượng", basePrice: 3483 },
  { code: "4661", name: "Oriental Land Co., Ltd.", sector: "Công nghệ", basePrice: 2292.5 },
  { code: "9983", name: "Fast Retailing Co., Ltd.", sector: "Công nghệ", basePrice: 79130 },
  { code: "6902-2", name: "Nidec Corporation", sector: "Công nghiệp", basePrice: 6210 },
  { code: "4543", name: "Terumo Corporation", sector: "Chăm sóc sức khỏe", basePrice: 2890 },
  { code: "8316", name: "Sumitomo Mitsui Financial Group", sector: "Tài chính", basePrice: 3320 },
  { code: "9432", name: "Nippon Telegraph and Telephone", sector: "Dịch vụ truyền thông", basePrice: 168 },
];

/*
 * ================================================================
 * CHUYỂN SANG DỮ LIỆU THẬT (Yahoo Finance qua backend)
 * ================================================================
 * Bước 1: Chạy backend (xem thư mục backend/server.py):
 *           pip install flask flask-cors yfinance pandas
 *           python backend/server.py
 *         -> backend chạy ở http://localhost:5000
 *
 * Bước 2: Đổi USE_LIVE_DATA = true bên dưới.
 *
 * Vậy là xong — loadStockData() sẽ tự động gọi API thật thay vì
 * dùng dữ liệu mẫu.
 * ================================================================
 */
const USE_LIVE_DATA = true;
const API_BASE_URL = ""; // để trống = gọi cùng địa chỉ server đang chạy trang web


function seededRandom(seed) {
  let s = seed;
  return function () {
    s = (s * 9301 + 49297) % 233280;
    return s / 233280;
  };
}

/*
 * Tạo chuỗi giá lịch sử giả lập với:
 *  - một xu hướng dài hạn (trend)
 *  - dao động chu kỳ (cycle) để tạo các đợt tăng/giảm
 *  - nhiễu ngẫu nhiên (noise)
 *  - khối lượng giao dịch giả lập, tăng đột biến ở một số điểm (mô phỏng SMC/Wyckoff)
 */
function generateHistory(basePrice, seed, days = 220) {
  const rand = seededRandom(seed);
  const history = [];
  let price = basePrice * (0.85 + rand() * 0.3); // điểm bắt đầu lệch khỏi giá hiện tại
  let prevClose = price;

  // chọn ngẫu nhiên xu hướng tổng thể: tăng nhẹ, đi ngang, hoặc giảm rồi hồi phục
  const trendType = Math.floor(rand() * 3);

  for (let i = 0; i < days; i++) {
    let trendStep;
    if (trendType === 0) trendStep = 0.0008;          // tăng dần
    else if (trendType === 1) trendStep = 0.0001;     // gần như đi ngang
    else trendStep = i < days * 0.6 ? -0.0006 : 0.0015; // giảm rồi hồi phục mạnh (Wyckoff-ish)

    const cycle = Math.sin(i / 14) * 0.012 + Math.sin(i / 45) * 0.02;
    const noise = (rand() - 0.5) * 0.02;

    price = price * (1 + trendStep + cycle * 0.05 + noise);
    if (price < basePrice * 0.5) price = basePrice * 0.5;

    // khối lượng: nền cơ bản + đột biến ngẫu nhiên (giả lập tích lũy/phân phối)
    let volume = 500000 + rand() * 300000;
    if (rand() < 0.06) volume *= 2 + rand() * 2; // ~6% số phiên có volume đột biến

    const date = new Date();
    date.setDate(date.getDate() - (days - i));

    // Tạo OHLC: open gần giá đóng phiên trước, high/low dao động quanh open-close
    const open = prevClose * (1 + (rand() - 0.5) * 0.012);
    const close = price;
    const bodyHigh = Math.max(open, close);
    const bodyLow = Math.min(open, close);
    const wickUp = bodyHigh * (1 + rand() * 0.012);
    const wickDown = bodyLow * (1 - rand() * 0.012);

    history.push({
      date: date.toISOString().slice(0, 10),
      open: Math.round(open * 100) / 100,
      high: Math.round(wickUp * 100) / 100,
      low: Math.round(wickDown * 100) / 100,
      close: Math.round(close * 100) / 100,
      volume: Math.round(volume),
    });

    prevClose = close;
  }

  // ép giá phiên cuối gần với basePrice để bảng hiển thị đẹp hơn
  const last = history[history.length - 1];
  const adjust = basePrice / last.close;
  history.forEach((h) => {
    h.open = Math.round(h.open * adjust * 100) / 100;
    h.high = Math.round(h.high * adjust * 100) / 100;
    h.low = Math.round(h.low * adjust * 100) / 100;
    h.close = Math.round(h.close * adjust * 100) / 100;
  });

  return history;
}

/*
 * generateWyckoffSample()
 * Tạo một chuỗi giá được "thiết kế" có vùng tích lũy + spring rõ ràng,
 * và đồng thời thoả điều kiện Break of Structure (SMC) — chỉ để minh hoạ
 * giao diện khi chọn các phương pháp Wyckoff/SMC trong bản demo.
 */
function generateWyckoffSample(basePrice, days = 220) {
  const history = [];
  let price = basePrice * 0.85;
  let prevClose = price;

  for (let i = 0; i < days; i++) {
    const date = new Date();
    date.setDate(date.getDate() - (days - i));
    let close = price;
    let volume = 500000;

    if (i < days - 30) {
      // xu hướng giảm trước đó, dao động nhẹ
      price = price * (1 - 0.0015 + Math.sin(i / 10) * 0.004);
      close = price;
      volume = 450000 + Math.random() * 100000;
    } else if (i < days - 8) {
      // vùng tích lũy: đi ngang, biên độ hẹp
      const mid = price;
      close = mid * (1 + Math.sin(i) * 0.02);
      volume = 400000 + Math.random() * 100000;
    } else if (i === days - 8) {
      // "spring": thủng đáy vùng tích lũy kèm volume tăng đột biến
      close = price * 0.965;
      volume = 1_400_000;
    } else {
      // bật lại mạnh -> break of structure
      price = price * 1.012;
      close = price;
      volume = 700000 + Math.random() * 150000;
    }

    const open = prevClose * (1 + (Math.random() - 0.5) * 0.01);
    const bodyHigh = Math.max(open, close);
    const bodyLow = Math.min(open, close);
    const high = bodyHigh * (1 + Math.random() * 0.01);
    const low = bodyLow * (1 - Math.random() * 0.01);

    history.push({
      date: date.toISOString().slice(0, 10),
      open: Math.round(open * 100) / 100,
      high: Math.round(high * 100) / 100,
      low: Math.round(low * 100) / 100,
      close: Math.round(close * 100) / 100,
      volume: Math.round(volume),
    });
    price = close;
    prevClose = close;
  }
  return history;
}


/*
 * loadStockData()
 * ---------------
 * Trả về danh sách cổ phiếu kèm dữ liệu lịch sử.
 *
 * >>> THAY THẾ HÀM NÀY ĐỂ DÙNG DỮ LIỆU THẬT <<<
 * Ví dụ:
 *   async function loadStockData() {
 *     const res = await fetch('https://your-backend.com/api/stocks');
 *     return await res.json();
 *   }
 */
async function loadStockData(market = "jp") {
  if (USE_LIVE_DATA) {
    try {
      const res = await fetch(`${API_BASE_URL}/api/stocks?market=${encodeURIComponent(market)}`);
      if (!res.ok) throw new Error("API trả về lỗi: " + res.status);
      const data = await res.json();
      if (Array.isArray(data) && data.length > 0) return data;
      throw new Error("API trả về dữ liệu rỗng");
    } catch (err) {
      console.error("Không lấy được dữ liệu thật, dùng dữ liệu mẫu thay thế:", err);
      // rơi về dữ liệu mẫu nếu backend chưa chạy / lỗi mạng
    }
  }

  // Dữ liệu mẫu chỉ có sẵn cho sàn Nhật (JP); sàn US/VN ở chế độ mẫu
  // sẽ tái dùng cùng danh sách với giá/tên khác để minh hoạ giao diện.
  // Hai mã đầu tiên dùng dữ liệu "thiết kế sẵn" để minh hoạ rõ
  // tín hiệu Wyckoff (Spring) và SMC (Break of Structure) trong demo.
  const wyckoffShowcaseCodes = ["5019", "8593"];

  return STOCK_LIST.map((s, idx) => ({
    code: s.code,
    name: s.name,
    sector: s.sector,
    history: wyckoffShowcaseCodes.includes(s.code)
      ? generateWyckoffSample(s.basePrice)
      : generateHistory(s.basePrice, idx * 137 + 7),
  }));
}
