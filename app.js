/*
 * app.js
 * ------
 * Logic chính: render menu phương pháp, chạy lọc, hiển thị bảng kết quả,
 * vẽ biểu đồ, và lưu lịch sử quét (lưu trong bộ nhớ trình duyệt phiên hiện tại).
 */

/* Banner đỏ tự hiện khi có lỗi JS bất kỳ — để debug trên điện thoại không
 * cần mở DevTools, chỉ cần chụp màn hình. */
window.addEventListener("error", (e) => {
  showJsErrorBanner(`${e.message} (${e.filename}:${e.lineno})`);
});
window.addEventListener("unhandledrejection", (e) => {
  showJsErrorBanner(`Promise lỗi: ${e.reason && e.reason.message ? e.reason.message : e.reason}`);
});
function showJsErrorBanner(msg) {
  let banner = document.getElementById("__jsErrorBanner");
  if (!banner) {
    banner = document.createElement("div");
    banner.id = "__jsErrorBanner";
    banner.style.cssText =
      "position:fixed;top:0;left:0;right:0;z-index:99999;background:#5a1a18;" +
      "color:#ffb4b0;padding:10px 14px;font-size:12px;font-family:monospace;" +
      "white-space:pre-wrap;border-bottom:2px solid #e0615b;max-height:40vh;overflow:auto;";
    document.body.prepend(banner);
  }
  const line = document.createElement("div");
  line.style.marginBottom = "4px";
  line.textContent = "⚠️ LỖI JS: " + msg;
  banner.appendChild(line);
}

let allStocks = [];          // dữ liệu cổ phiếu đã tải
let activeMethodId = "ma";   // phương pháp đang chọn
let activeSector = "Tất cả ngành";
let activeMarket = "jp";     // sàn đang chọn: jp | us | vn
let lastResults = [];        // kết quả lần quét gần nhất
let scanHistory = [];        // lịch sử các lần quét (trong phiên)
let selectedStock = null;

/* ---------------- Khởi tạo ---------------- */
async function init() {
  try {
    allStocks = await loadStockData(activeMarket);
    updateDataStatusIndicator();
    renderMethodList();
    renderSectorOptions();
    document.getElementById("runBtn").addEventListener("click", runScan);
    document.getElementById("marketSelect").addEventListener("change", onMarketChange);
  } catch (err) {
    showFatalError(err);
  }
}

/* Đổi sàn: tải lại dữ liệu, làm mới danh sách ngành, xoá kết quả/biểu đồ cũ */
async function onMarketChange(e) {
  activeMarket = e.target.value;
  const btn = document.getElementById("runBtn");
  btn.disabled = true;
  btn.innerHTML = `<span class="spin"></span> Đang tải dữ liệu...`;

  try {
    allStocks = await loadStockData(activeMarket);
    updateDataStatusIndicator();
    renderSectorOptions();
    lastResults = [];
    selectedStock = null;
    clearChart();

    const method = FILTER_METHODS.find((m) => m.id === activeMethodId);
    document.getElementById("methodTitle").textContent = method.name;
    document.getElementById("summaryText").textContent =
      `Đã chuyển sang ${marketLabel(activeMarket)} — nhấn "Quét cổ phiếu" để bắt đầu.`;
    document.getElementById("tableWrap").innerHTML = `
      <div class="empty-state">
        <div class="big">📊</div>
        <div>Chưa có kết quả.</div>
        <div>Nhấn "Quét cổ phiếu" để quét ${marketLabel(activeMarket)}.</div>
      </div>`;
  } catch (err) {
    showFatalError(err);
  } finally {
    btn.disabled = false;
    btn.textContent = "Quét cổ phiếu";
  }
}

function marketLabel(market) {
  return { jp: "Nhật Bản (TSE)", us: "Mỹ (NYSE/NASDAQ)", vn: "Việt Nam (HOSE)" }[market] || market;
}

/* Ký hiệu tiền tệ hiển thị theo sàn đang chọn */
function currencySymbol() {
  return { jp: "¥", us: "$", vn: "₫" }[activeMarket] || "¥";
}

/* Định dạng giá theo đơn vị tiền tệ của sàn (VND không có phần thập phân) */
function fmtPrice(value) {
  const decimals = activeMarket === "vn" ? 0 : 2;
  return currencySymbol() + value.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

/* Hiển thị lỗi rõ ràng thay vì để trang trắng im lặng */
function showFatalError(err) {
  console.error("Lỗi khởi tạo:", err);
  document.body.innerHTML = `
    <div style="max-width:600px; margin:60px auto; padding:24px; font-family:sans-serif; color:#e6e9ef; background:#161b22; border:1px solid #2a313c; border-radius:10px;">
      <h2 style="margin-top:0;">⚠️ Đã xảy ra lỗi khi tải trang</h2>
      <p>Chi tiết lỗi (gửi ảnh chụp dòng này nếu cần hỗ trợ):</p>
      <pre style="background:#1c222b; padding:12px; border-radius:6px; overflow:auto; white-space:pre-wrap; font-size:12px;">${(err && err.message) || err}</pre>
      <p style="font-size:13px; color:#8b97a8;">
        Mẹo: nếu lỗi liên quan đến "Chart", có thể do máy không có kết nối internet
        (cần internet để tải thư viện vẽ biểu đồ).
      </p>
    </div>
  `;
}

function updateDataStatusIndicator() {
  const el = document.getElementById("dataStatus");
  if (typeof USE_LIVE_DATA !== "undefined" && USE_LIVE_DATA) {
    el.innerHTML = `<span class="status-dot status-live"></span>Yahoo Finance (live)`;
  } else {
    el.innerHTML = `<span class="status-dot status-mock"></span>Dữ liệu mẫu`;
  }
}

/* ---------------- Menu phương pháp ---------------- */
function renderMethodList() {
  const container = document.getElementById("methodList");
  container.innerHTML = "";

  FILTER_METHODS.forEach((method) => {
    const card = document.createElement("div");
    card.className = "method-card" + (method.id === activeMethodId ? " active" : "");
    card.setAttribute("role", "button");
    card.setAttribute("tabindex", "0");
    card.setAttribute("aria-pressed", method.id === activeMethodId ? "true" : "false");

    const tagLabel = method.tagType === "precise" ? "Chính xác" : "Gần đúng";
    const tagClass = method.tagType === "precise" ? "tag-precise" : "tag-approx";

    card.innerHTML = `
      <div class="name">
        <span>${method.name}</span>
        <span class="tag ${tagClass}">${tagLabel}</span>
      </div>
      <div class="desc">${method.description}</div>
    `;

    const select = () => {
      activeMethodId = method.id;
      renderMethodList();
    };
    card.addEventListener("click", select);
    card.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(); }
    });

    container.appendChild(card);
  });
}

/* ---------------- Dropdown ngành ---------------- */
function renderSectorOptions() {
  const sectors = ["Tất cả ngành", ...new Set(allStocks.map((s) => s.sector))];
  const sel = document.getElementById("sectorSelect");
  sel.innerHTML = "";
  sectors.forEach((s) => {
    const opt = document.createElement("option");
    opt.value = s;
    opt.textContent = s;
    sel.appendChild(opt);
  });
  sel.addEventListener("change", (e) => { activeSector = e.target.value; });
}

/* ---------------- Chạy quét ---------------- */
async function runScan() {
  const btn = document.getElementById("runBtn");
  btn.disabled = true;
  btn.innerHTML = `<span class="spin"></span> Đang quét...`;

  // giả lập độ trễ như đang gọi API thật
  await new Promise((r) => setTimeout(r, 500));

  const method = FILTER_METHODS.find((m) => m.id === activeMethodId);
  const candidates = allStocks.filter(
    (s) => activeSector === "Tất cả ngành" || s.sector === activeSector
  );

  const results = [];
  candidates.forEach((stock) => {
    const analysis = method.analyze(stock.history);
    if (analysis.signal) {
      results.push({ ...stock, analysis });
    }
  });

  // sắp xếp theo giá tăng dần
  results.sort((a, b) => a.history[a.history.length - 1].close - b.history[b.history.length - 1].close);

  lastResults = results;
  const now = new Date();
  scanHistory.unshift({
    time: now,
    methodName: method.name,
    sector: activeSector,
    count: results.length,
  });
  if (scanHistory.length > 8) scanHistory.pop();

  renderResultsTable(method);
  renderHistory();

  document.getElementById("lastUpdated").textContent =
    "Quét lúc " + now.toLocaleTimeString("vi-VN");

  btn.disabled = false;
  btn.textContent = "Quét cổ phiếu";

  // tự động chọn mã đầu tiên để hiển thị biểu đồ
  if (results.length > 0) {
    selectStock(results[0], method);
  } else {
    selectedStock = null;
    clearChart();
  }
}

/* ---------------- Bảng kết quả ---------------- */
function renderResultsTable(method) {
  document.getElementById("methodTitle").textContent = method.name;
  const tagLabel = method.tagType === "precise" ? "Công thức chính xác" : "Ước lượng gần đúng";
  document.getElementById("methodTagLabel").textContent = tagLabel;

  const wrap = document.getElementById("tableWrap");
  const sectorLabel = activeSector === "Tất cả ngành" ? "tất cả ngành" : `ngành "${activeSector}"`;

  if (lastResults.length === 0) {
    document.getElementById("summaryText").innerHTML =
      `Không có mã nào khớp tín hiệu <b style="color:var(--text-dim)">${method.name}</b> trong ${sectorLabel}.`;
    wrap.innerHTML = `
      <div class="empty-state">
        <div class="big">🔍</div>
        <div>Không tìm thấy mã phù hợp.</div>
        <div>Thử chọn ngành khác hoặc phương pháp lọc khác.</div>
      </div>`;
    return;
  }

  document.getElementById("summaryText").innerHTML =
    `<b>${lastResults.length}</b> mã khớp tín hiệu trong ${sectorLabel}`;

  const table = document.createElement("table");
  table.innerHTML = `
    <thead>
      <tr>
        <th>#</th>
        <th>Mã</th>
        <th>Tên</th>
        <th class="num">Giá</th>
        <th>Tín hiệu</th>
        <th>Lý do lọc</th>
      </tr>
    </thead>
    <tbody></tbody>
  `;
  const tbody = table.querySelector("tbody");

  lastResults.forEach((stock, idx) => {
    const close = stock.history[stock.history.length - 1].close;
    const summary = (stock.analysis && stock.analysis.summary) ? stock.analysis.summary : "";
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${idx + 1}</td>
      <td class="code">${stock.code}</td>
      <td class="name">${stock.name}</td>
      <td class="num">${fmtPrice(close)}</td>
      <td><span class="signal-badge">● ${method.tagType === "precise" ? "Tín hiệu" : "Tham khảo"}</span></td>
      <td class="reason-cell">${summary ? `<span class="reason-text">${summary}</span>` : "—"}</td>
    `;
    tr.addEventListener("click", () => selectStock(stock, method, tr));
    tbody.appendChild(tr);
  });

  wrap.innerHTML = "";
  wrap.appendChild(table);
}

/* ---------------- Chọn mã -> hiển thị biểu đồ ---------------- */
function selectStock(stock, method, rowEl) {
  selectedStock = stock;

  // highlight dòng được chọn
  document.querySelectorAll("#tableWrap tbody tr").forEach((r) => r.classList.remove("selected"));
  if (rowEl) rowEl.classList.add("selected");
  else {
    // tìm dòng tương ứng (trường hợp auto-select sau khi quét)
    const rows = document.querySelectorAll("#tableWrap tbody tr");
    const idx = lastResults.findIndex((r) => r.code === stock.code);
    if (rows[idx]) rows[idx].classList.add("selected");
  }

  document.getElementById("chartName").textContent = stock.name;
  document.getElementById("chartCode").textContent = `${toTradingViewSymbol(stock.code)} — ${stock.sector}`;

  drawChart(stock, method);
  renderZoneInfo(stock, method);
  initAiSection(stock);
}

/* ---------------- Biểu đồ ---------------- */

let chartInstance = null;
let volumeChartInstance = null;

/* Map mã sàn Tokyo (ví dụ "5019") sang ký hiệu TradingView "TSE:5019" */
/* Map mã cổ phiếu sang ký hiệu TradingView, theo sàn đang chọn:
   - Nhật (TSE): "TSE:5019"
   - Mỹ: TradingView nhận trực tiếp mã không cần prefix (ví dụ "AAPL"),
     nhưng URL chart có thể chỉ định sàn cụ thể nếu cần (NASDAQ/NYSE).
   - Việt Nam: "HOSE:VNM" */
function toTradingViewSymbol(code) {
  if (activeMarket === "jp") return "TSE:" + code;
  if (activeMarket === "vn") return "HOSE:" + code;
  return code; // US: dùng mã trực tiếp, TradingView tự nhận diện sàn
}

/* Điều phối: vẽ biểu đồ nến + khối lượng (Chart.js), và card mở TradingView */
function drawChart(stock, method) {
  drawCandleChart(stock, method);
  drawTvOpenCard(stock);
}

/* ---- Biểu đồ nến + vùng mua (vàng) / vùng thoát (tím) ---- */
function drawCandleChart(stock, method) {
  const chartArea = document.querySelector(".chart-area");
  if (typeof Chart === "undefined" || typeof Chart.registry === "undefined" || !Chart.registry.getController("candlestick")) {
    let notice = document.getElementById("chartUnavailableNotice");
    if (!notice) {
      notice = document.createElement("div");
      notice.id = "chartUnavailableNotice";
      notice.style.cssText = "padding:12px; color:var(--text-dim); font-size:12px;";
      notice.textContent = "Không tải được thư viện vẽ biểu đồ nến (cần kết nối internet để tải Chart.js + plugin từ CDN).";
      chartArea.prepend(notice);
    }
    document.getElementById("priceChart").style.display = "none";
    document.getElementById("volumeChart").style.display = "none";
    return;
  }
  try {
    drawCandleChartInner(stock, method);
  } catch (err) {
    console.error("Lỗi vẽ biểu đồ:", err);
    let notice = document.getElementById("chartUnavailableNotice");
    if (!notice) {
      notice = document.createElement("div");
      notice.id = "chartUnavailableNotice";
      notice.style.cssText = "padding:12px; color:var(--sell); font-size:12px;";
      chartArea.prepend(notice);
    }
    notice.textContent = "Lỗi khi vẽ biểu đồ: " + err.message;
  }
}

/*
 * Tính vùng Mua (vàng) / vùng Thoát (tím) dựa trên MA dài hạn (MA150 hoặc
 * tương đương). Cách tính (xem giải thích trong pinescript/vung-mua-vung-thoat.pine):
 *   - Vùng Vàng (mua): từ MA dài tới MA dài * (1 + buyBufferPct%)
 *   - Vùng Tím (thoát): từ MA dài * (1 - sellBufferPct%) tới MA dài
 * Đây là ước lượng tham khảo, không phải khuyến nghị đầu tư.
 */
function computeZoneSeries(maLongSeries, buyBufferPct = 5, sellBufferPct = 5) {
  const buyTop = [];
  const buyBottom = [];
  const sellTop = [];
  const sellBottom = [];
  maLongSeries.forEach((v) => {
    if (v == null) {
      buyTop.push(null); buyBottom.push(null);
      sellTop.push(null); sellBottom.push(null);
      return;
    }
    buyTop.push(v * (1 + buyBufferPct / 100));
    buyBottom.push(v);
    sellTop.push(v);
    sellBottom.push(v * (1 - sellBufferPct / 100));
  });
  return { buyTop, buyBottom, sellTop, sellBottom };
}

function drawCandleChartInner(stock, method) {
  const recent = stock.history.slice(-90);
  const dateValues = recent.map((h) => new Date(h.date).getTime());

  const candleData = recent.map((h) => ({
    x: new Date(h.date).getTime(),
    o: h.open != null ? h.open : h.close,
    h: h.high != null ? h.high : h.close,
    l: h.low != null ? h.low : h.close,
    c: h.close,
  }));

  const datasets = [
    {
      label: "Giá",
      type: "candlestick",
      data: candleData,
      color: { up: "#3ecf8e", down: "#e0615b", unchanged: "#8b97a8" },
      borderColor: { up: "#3ecf8e", down: "#e0615b", unchanged: "#8b97a8" },
      order: 1,
    },
  ];

  const lineSeries = (arr, color, label, extra = {}) => {
    // Căn đúng theo VỊ TRÍ CUỐI CÙNG (không giả định arr cùng độ dài với dateValues) —
    // tránh lệch ngày nếu arr có độ dài khác recent. Đồng thời LỌC BỎ điểm null
    // thay vì chèn null vào mảng data: Chart.js (kết hợp time-scale + candlestick)
    // có thể lỗi "Cannot read properties of null (reading 'x')" khi gặp toàn bộ
    // hoặc phần lớn điểm null ở đầu dataset.
    const arrRecent = arr.slice(-dateValues.length);
    const offset = dateValues.length - arrRecent.length;
    const points = [];
    arrRecent.forEach((v, i) => {
      if (v == null) return;
      points.push({ x: dateValues[offset + i], y: v });
    });
    return {
      label,
      type: "line",
      data: points,
      borderColor: color,
      borderWidth: 1.5,
      pointRadius: 0,
      tension: 0.15,
      spanGaps: true,
      order: 2,
      ...extra,
    };
  };

  const series = stock.analysis.series || {};

  // Đường MA dài hạn dùng để tính vùng màu: ưu tiên MA150, fallback Kijun-sen,
  // nếu cả hai không có thì tự tính MA150 từ dữ liệu giá (luôn đảm bảo có vùng màu).
  let maLong = series.ma150 || series.kijun || null;
  if (!maLong) {
    const closes = stock.history.map((h) => h.close);
    maLong = sma(closes, 150);
  }
  const maLongRecent = maLong.slice(-90);

  if (maLongRecent.some((v) => v != null)) {
    const zones = computeZoneSeries(maLongRecent);
    // Vẽ vùng Vàng (mua): fill giữa buyTop và buyBottom (= MA dài)
    datasets.push(lineSeries(zones.buyTop, "rgba(0,0,0,0)", "Trần vùng mua", { order: 0, fill: false, pointRadius: 0 }));
    datasets.push(lineSeries(zones.buyBottom, "rgba(0,0,0,0)", "Sàn vùng mua (MA dài)", {
      order: 0, fill: "-1", backgroundColor: "rgba(212,167,58,0.30)", pointRadius: 0,
    }));
    // Vẽ vùng Tím (thoát): fill giữa sellTop (= MA dài) và sellBottom
    datasets.push(lineSeries(zones.sellTop, "rgba(0,0,0,0)", "Trần vùng thoát (MA dài)", { order: 0, fill: false, pointRadius: 0 }));
    datasets.push(lineSeries(zones.sellBottom, "rgba(0,0,0,0)", "Sàn vùng thoát", {
      order: 0, fill: "-1", backgroundColor: "rgba(176,122,223,0.30)", pointRadius: 0,
    }));
  }

  if (series.ma10) datasets.push(lineSeries(series.ma10, "#4f8ff7", "MA10"));
  if (series.ma150) datasets.push(lineSeries(series.ma150, "#e0a85b", "MA150 (xu hướng)"));
  if (series.tenkan) datasets.push(lineSeries(series.tenkan, "#4f8ff7", "Tenkan-sen"));
  if (series.kijun) datasets.push(lineSeries(series.kijun, "#e0a85b", "Kijun-sen"));

  const _existingPriceChart = Chart.getChart("priceChart");
  if (_existingPriceChart) _existingPriceChart.destroy();
  // Đảm bảo plugin Filler được đăng ký để fill vùng màu vàng/tím hoạt động
  if (Chart.registry.plugins && !Chart.registry.plugins.get("filler") && Chart.Filler) {
    Chart.register(Chart.Filler);
  }
  document.getElementById("priceChart").style.display = "block";
  const ctx = document.getElementById("priceChart");
  chartInstance = new Chart(ctx, {
    type: "candlestick",
    data: { datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "#1c222b",
          borderColor: "#2a313c",
          borderWidth: 1,
          titleColor: "#e6e9ef",
          bodyColor: "#e6e9ef",
          filter: (item) => !item.dataset.label.startsWith("Trần") && !item.dataset.label.startsWith("Sàn"),
        },
      },
      scales: {
        x: { type: "time", time: { unit: "week" }, display: false, grid: { display: false } },
        y: {
          ticks: { color: "#8b97a8", callback: (v) => currencySymbol() + v },
          grid: { color: "#2a313c" },
        },
      },
    },
  });

  drawVolumeChart(recent, dateValues);
}

/* Biểu đồ khối lượng giao dịch — cột màu theo nến tăng/giảm */
function drawVolumeChart(recent, dateValues) {
  const volumeData = recent.map((h, i) => ({ x: dateValues[i], y: h.volume || 0 }));
  const volumeColors = recent.map((h) => {
    const open = h.open != null ? h.open : h.close;
    return h.close >= open ? "rgba(62,207,142,0.55)" : "rgba(224,97,91,0.55)";
  });

  const _existingVolChart = Chart.getChart("volumeChart");
  if (_existingVolChart) _existingVolChart.destroy();
  document.getElementById("volumeChart").style.display = "block";
  const ctx = document.getElementById("volumeChart");
  volumeChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      datasets: [{
        label: "Khối lượng",
        data: volumeData,
        backgroundColor: volumeColors,
        barPercentage: 0.8,
        categoryPercentage: 0.9,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "#1c222b", borderColor: "#2a313c", borderWidth: 1,
          titleColor: "#e6e9ef", bodyColor: "#e6e9ef",
          callbacks: { label: (ctx) => "KL: " + ctx.parsed.y.toLocaleString("ja-JP") },
        },
      },
      scales: {
        x: { type: "time", time: { unit: "week" }, display: false, grid: { display: false } },
        y: {
          ticks: {
            color: "#8b97a8", maxTicksLimit: 3,
            callback: (v) => (v >= 1e6 ? (v / 1e6).toFixed(1) + "M" : (v / 1e3).toFixed(0) + "K"),
          },
          grid: { color: "#2a313c" },
        },
      },
    },
  });
}

/* ---- Card mở biểu đồ TradingView (tab mới) ---- */
function drawTvOpenCard(stock) {
  const container = document.getElementById("tvChartContainer");
  container.classList.remove("tv-empty");

  const symbol = toTradingViewSymbol(stock.code);
  const tvUrl = `https://www.tradingview.com/chart/?symbol=${encodeURIComponent(symbol)}`;

  const close = stock.history[stock.history.length - 1].close;
  const prev = stock.history.length > 1 ? stock.history[stock.history.length - 2].close : close;
  const changePct = ((close - prev) / prev) * 100;
  const changeClass = changePct >= 0 ? "v-pos" : "v-neg";
  const changeSign = changePct >= 0 ? "+" : "";

  container.innerHTML = `
    <div class="tv-open-card">
      <div class="tv-open-price">
        ${fmtPrice(close)}
        <span class="${changeClass}" style="font-size:14px; margin-left:8px;">${changeSign}${changePct.toFixed(2)}%</span>
      </div>
      <div class="tv-open-sub">${symbol} · phiên gần nhất ${stock.history[stock.history.length - 1].date}</div>
      <a href="${tvUrl}" target="_blank" rel="noopener noreferrer" class="tv-open-btn">
        Mở biểu đồ đầy đủ trên TradingView ↗
      </a>
      <div class="tv-open-note">
        Biểu đồ nến + vùng mua/thoát phía trên là tự vẽ trong trang (ước lượng tham khảo).
        Để có công cụ vẽ/chỉ báo chuyên sâu, mở trên TradingView.com — bạn cũng có thể dùng
        file Pine Script đi kèm (pinescript/vung-mua-vung-thoat.pine) để vẽ vùng tương tự
        trực tiếp trên TradingView.
      </div>
    </div>`;
}

function clearChart() {
  const _existingPriceChart = Chart.getChart("priceChart");
  if (_existingPriceChart) _existingPriceChart.destroy();
  const _existingVolChart = Chart.getChart("volumeChart");
  if (_existingVolChart) _existingVolChart.destroy();

  const container = document.getElementById("tvChartContainer");
  container.innerHTML = `
    <div>
      <div style="font-size:32px; margin-bottom:8px;">📈</div>
      <div>Nhấp vào một mã trong bảng để xem thông tin và mở biểu đồ TradingView</div>
    </div>`;
  container.classList.add("tv-empty");
  document.getElementById("chartName").textContent = "Chưa chọn mã";
  document.getElementById("chartCode").textContent = "Nhấp vào một dòng trong bảng để xem biểu đồ";
  document.getElementById("zoneInfo").style.display = "none";
  document.getElementById("aiSection").style.display = "none";
}

/* ---------------- Thông tin vùng mua / mức giá ---------------- */
function renderZoneInfo(stock, method) {
  const analysis = stock.analysis;
  const zoneEl = document.getElementById("zoneInfo");

  if (!analysis.levels) {
    zoneEl.style.display = "none";
    return;
  }

  const close = stock.history[stock.history.length - 1].close;
  const buyZone = analysis.buyZone;

  zoneEl.style.display = "block";
  let html = "";

  // ---- Khối thông tin chính: Vùng mua / Lãi tạm tính / Mục tiêu / Hỗ trợ ----
  if (buyZone) {
    const mid = (buyZone.low + buyZone.high) / 2;
    const pnlPct = ((close - mid) / mid) * 100;
    const pnlClass = pnlPct >= 0 ? "v-pos" : "v-neg";
    const pnlSign = pnlPct >= 0 ? "+" : "";

    // Giá mục tiêu: ước lượng theo biên độ vùng mua, chiếu lên phía trên vùng mua
    // (khoảng cách high-low của vùng mua, cộng thêm vào high) — chỉ là ước lượng tham khảo
    const zoneRange = buyZone.high - buyZone.low;
    const targetPrice = buyZone.high + zoneRange;

    const today = new Date().toLocaleDateString("vi-VN");

    html += `
      <div class="zone-grid">
        <div class="zone-box">
          <div class="zone-box-label">Vùng mua</div>
          <div class="zone-box-value">${fmtPrice(buyZone.low)} – ${fmtPrice(buyZone.high)}</div>
        </div>
        <div class="zone-box">
          <div class="zone-box-label">Ngày tham chiếu</div>
          <div class="zone-box-value">${today}</div>
        </div>
        <div class="zone-box">
          <div class="zone-box-label">Lãi tạm tính (so với giữa vùng mua)</div>
          <div class="zone-box-value ${pnlClass}">${pnlSign}${pnlPct.toFixed(2)}%</div>
        </div>
        <div class="zone-box">
          <div class="zone-box-label">Giá mục tiêu (tham khảo)</div>
          <div class="zone-box-value">${fmtPrice(targetPrice)}</div>
        </div>
        <div class="zone-box zone-box-wide">
          <div class="zone-box-label">Đường hỗ trợ</div>
          <div class="zone-box-value v-buy">${fmtPrice(buyZone.low)}</div>
        </div>
      </div>`;
  }

  // ---- Khối chi tiết: các mức giá theo công thức của phương pháp ----
  html += `<div class="zone-details">`;
  Object.entries(analysis.levels).forEach(([label, value]) => {
    html += `<div class="item"><div class="l">${label}</div><div class="v">${value}</div></div>`;
  });
  html += `</div>`;

  if (analysis.summary) {
    html += `<div class="zone-note"><b>Diễn giải:</b> ${analysis.summary}</div>`;
  }
  if (method.tagType === "approx") {
    html += `<div class="zone-note zone-note-warn">Đây là ước lượng tự động, mang tính tham khảo — không thay thế phân tích chuyên sâu. "Giá mục tiêu" và "Lãi tạm tính" được tính từ vùng mua ước lượng, không phải khuyến nghị đầu tư.</div>`;
  }

  zoneEl.innerHTML = html;
}

/* ---------------- Lịch sử quét ---------------- */
function renderHistory() {
  const list = document.getElementById("historyList");
  if (scanHistory.length === 0) {
    list.innerHTML = `<div style="font-size:12px; color:var(--text-dim);">Chưa có lịch sử quét.</div>`;
    return;
  }
  list.innerHTML = "";
  scanHistory.forEach((h) => {
    const item = document.createElement("div");
    item.className = "history-item";
    const timeStr = h.time.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    item.innerHTML = `<span>${timeStr} · ${h.methodName}</span><span>${h.count} mã</span>`;
    list.appendChild(item);
  });
}

/* ================================================================
 * Phân tích AI (Claude API)
 * ================================================================
 * - API key lưu trong localStorage, gọi trực tiếp tới
 *   api.anthropic.com từ trình duyệt — không qua server riêng.
 * - Prompt được soạn theo phương pháp đang chọn (ai-prompts.js).
 */

const AI_API_KEY_STORAGE = "jpscreener_claude_api_key";
const AI_GEMINI_KEY_STORAGE = "jpscreener_gemini_api_key";
const AI_MODEL_CLAUDE = "claude-sonnet-5";
const AI_MODEL_GEMINI = "gemini-3.6-flash";

let aiCurrentStock = null;
let aiProvider = "gemini"; // "gemini" | "claude"

function initAiSection(stock) {
  aiCurrentStock = stock;
  const section = document.getElementById("aiSection");
  section.style.display = "block";

  // Gắn listener TRƯỚC TIÊN (chỉ 1 lần) — đảm bảo nút bấm luôn hoạt động
  // ngay cả khi phần cập nhật UI bên dưới gặp lỗi (vd localStorage bị chặn
  // ở 1 số trình duyệt/chế độ ẩn danh).
  const runBtn = document.getElementById("aiRunBtn");
  if (!runBtn.dataset.bound) {
    runBtn.addEventListener("click", onAiRunClick);
    runBtn.dataset.bound = "true";
  }
  const saveBtn = document.getElementById("aiSaveKeyBtn");
  if (!saveBtn.dataset.bound) {
    saveBtn.addEventListener("click", onAiSaveKeyClick);
    saveBtn.dataset.bound = "true";
  }
  document.querySelectorAll(".ai-provider-btn").forEach((btn) => {
    if (!btn.dataset.bound) {
      btn.addEventListener("click", () => {
        aiProvider = btn.dataset.provider;
        document.querySelectorAll(".ai-provider-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        try { refreshAiKeyUI(); } catch (e) { console.error("refreshAiKeyUI lỗi:", e); }
      });
      btn.dataset.bound = "true";
    }
  });

  // Khôi phục API key đã lưu — bọc try/catch để không làm crash phần gắn listener ở trên
  try {
    refreshAiKeyUI();
  } catch (e) {
    console.error("refreshAiKeyUI lỗi:", e);
    // Fallback an toàn: luôn hiện ô nhập key nếu không đọc được localStorage
    const apiKeyRow = document.getElementById("aiApiKeyRow");
    if (apiKeyRow) apiKeyRow.style.display = "flex";
  }

  // reset kết quả cũ khi đổi mã
  document.getElementById("aiResult").innerHTML = "";
}

/* Cập nhật UI theo provider đang chọn */
function refreshAiKeyUI() {
  const isGemini = aiProvider === "gemini";
  const storageKey = isGemini ? AI_GEMINI_KEY_STORAGE : AI_API_KEY_STORAGE;
  const savedKey = localStorage.getItem(storageKey);
  const apiKeyRow = document.getElementById("aiApiKeyRow");
  const apiKeyInput = document.getElementById("aiApiKey");
  const note = document.getElementById("aiApiKeyNote");
  const link = document.getElementById("aiKeyLink");

  if (savedKey) {
    apiKeyInput.value = savedKey;
    apiKeyRow.style.display = "none";
  } else {
    apiKeyInput.value = "";
    apiKeyRow.style.display = "flex";
  }

  if (isGemini) {
    apiKeyInput.placeholder = "Dán Gemini API key (AIza...)";
    note.innerHTML = `Gemini <b>miễn phí</b> — lấy key tại <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener noreferrer">aistudio.google.com</a>. Key chỉ lưu trong trình duyệt, không gửi qua server nào khác.`;
  } else {
    apiKeyInput.placeholder = "Dán Claude API key (sk-ant-...)";
    note.innerHTML = `Claude (trả phí) — lấy key tại <a href="https://console.anthropic.com/settings/keys" target="_blank" rel="noopener noreferrer">console.anthropic.com</a>. Key chỉ lưu trong trình duyệt.`;
  }
}

function onAiSaveKeyClick() {
  const input = document.getElementById("aiApiKey");
  const key = input.value.trim();
  if (!key) return;
  const storageKey = aiProvider === "gemini" ? AI_GEMINI_KEY_STORAGE : AI_API_KEY_STORAGE;
  localStorage.setItem(storageKey, key);
  document.getElementById("aiApiKeyRow").style.display = "none";
}

async function onAiRunClick() {
  const resultEl = document.getElementById("aiResult");
  try {
    await onAiRunClickInner(resultEl);
  } catch (err) {
    console.error("Lỗi không mong đợi khi bấm Phân tích:", err);
    if (resultEl) resultEl.innerHTML = `<div class="ai-result-error">Lỗi không mong đợi: ${err.message}</div>`;
  }
}

async function onAiRunClickInner(resultEl) {
  const apiKeyInput = document.getElementById("aiApiKey");

  const storageKey = aiProvider === "gemini" ? AI_GEMINI_KEY_STORAGE : AI_API_KEY_STORAGE;
  let apiKey = localStorage.getItem(storageKey);
  if (!apiKey) {
    apiKey = apiKeyInput.value.trim();
    if (!apiKey) {
      const providerName = aiProvider === "gemini" ? "Gemini" : "Claude";
      resultEl.innerHTML = `<div class="ai-result-error">Vui lòng nhập ${providerName} API key trước (xem hướng dẫn lấy key ở trên).</div>`;
      return;
    }
    localStorage.setItem(storageKey, apiKey);
    document.getElementById("aiApiKeyRow").style.display = "none";
  }

  if (!aiCurrentStock) {
    resultEl.innerHTML = `<div class="ai-result-error">Chưa chọn mã cổ phiếu nào — hãy nhấp vào 1 dòng trong bảng kết quả trước khi bấm Phân tích.</div>`;
    return;
  }

  const methodKey = document.getElementById("aiMethodSelect").value;
  const methodInfo = AI_METHOD_INFO[methodKey] || { name: methodKey };
  const providerLabel = aiProvider === "gemini" ? "Gemini" : "Claude";

  const runBtn = document.getElementById("aiRunBtn");
  runBtn.disabled = true;
  runBtn.innerHTML = `<span class="spin"></span> Đang phân tích...`;
  resultEl.innerHTML = `<div class="ai-result-loading"><span class="spin"></span> ${providerLabel} đang phân tích theo ${methodInfo.name}...</div>`;

  try {
    const prompt = buildAiPrompt(methodKey, aiCurrentStock, marketLabel(activeMarket), currencySymbol());
    let text;

    if (aiProvider === "gemini") {
      text = await callGeminiApi(apiKey, prompt);
    } else {
      text = await callClaudeApi(apiKey, prompt);
    }

    resultEl.innerHTML = `<div class="ai-result-content">${renderMarkdownLite(text)}</div>`;
  } catch (err) {
    console.error("Lỗi gọi AI:", err);
    resultEl.innerHTML = `<div class="ai-result-error">Lỗi khi gọi AI (${providerLabel}): ${err.message}</div>`;
  } finally {
    runBtn.disabled = false;
    runBtn.textContent = "▶ Phân tích";
  }
}

/* Gọi Google Gemini API */
async function callGeminiApi(apiKey, prompt) {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${AI_MODEL_GEMINI}:generateContent?key=${apiKey}`;
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      contents: [{ parts: [{ text: prompt }] }],
      tools: [{ google_search: {} }],
      generationConfig: { maxOutputTokens: 4096, temperature: 0.3, thinkingConfig: { thinkingLevel: "low" } },
    }),
  });
  if (!res.ok) {
    const errBody = await res.text();
    throw new Error(`Gemini API lỗi ${res.status}: ${errBody.slice(0, 300)}`);
  }
  const data = await res.json();
  const text = data.candidates?.[0]?.content?.parts?.[0]?.text;
  if (!text) throw new Error("Gemini không trả về nội dung — kiểm tra lại API key.");
  return text;
}

/* Gọi Anthropic Claude API */
async function callClaudeApi(apiKey, prompt) {
  const res = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "x-api-key": apiKey,
      "anthropic-version": "2023-06-01",
      "anthropic-dangerous-direct-browser-access": "true",
    },
    body: JSON.stringify({
      model: AI_MODEL_CLAUDE,
      max_tokens: 2000,
      messages: [{ role: "user", content: prompt }],
    }),
  });
  if (!res.ok) {
    const errBody = await res.text();
    throw new Error(`Claude API lỗi ${res.status}: ${errBody.slice(0, 300)}`);
  }
  const data = await res.json();
  const text = (data.content || [])
    .map((b) => (b.type === "text" ? b.text : ""))
    .filter(Boolean)
    .join(String.fromCharCode(10));
  if (!text) throw new Error("Claude không trả về nội dung — kiểm tra lại API key.");
  return text;
}

/* Render markdown đơn giản (heading ##, danh sách -, **bold**) sang HTML. */
function renderMarkdownLite(md) {
  const escapeHtml = (s) =>
    s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

  const lines = md.split(String.fromCharCode(10));
  let html = "";
  let inList = false;

  const closeList = () => { if (inList) { html += "</ul>"; inList = false; } };
  const inlineFormat = (s) =>
    escapeHtml(s)
      .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
      .replace(/\*(.+?)\*/g, "<i>$1</i>");

  lines.forEach((line) => {
    const trimmed = line.trim();
    if (trimmed.startsWith("### ")) {
      closeList();
      html += `<h3>${inlineFormat(trimmed.slice(4))}</h3>`;
    } else if (trimmed.startsWith("## ")) {
      closeList();
      html += `<h2>${inlineFormat(trimmed.slice(3))}</h2>`;
    } else if (trimmed.startsWith("# ")) {
      closeList();
      html += `<h1>${inlineFormat(trimmed.slice(2))}</h1>`;
    } else if (/^[-*]\s+/.test(trimmed)) {
      if (!inList) { html += "<ul>"; inList = true; }
      html += `<li>${inlineFormat(trimmed.replace(/^[-*]\s+/, ""))}</li>`;
    } else if (trimmed === "") {
      closeList();
    } else {
      closeList();
      html += `<p>${inlineFormat(trimmed)}</p>`;
    }
  });
  closeList();
  return html;
}

/* ================================================================
 * Tab Vĩ mô
 * ================================================================ */

let macroProvider = "gemini";
let macroFocus = "global";

function initMacroTab() {
  // Focus buttons
  document.querySelectorAll(".macro-focus-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".macro-focus-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      macroFocus = btn.dataset.focus;
    });
  });

  // Provider buttons
  document.querySelectorAll("[data-macro-provider]").forEach((btn) => {
    btn.addEventListener("click", () => {
      macroProvider = btn.dataset.macroProvider;
      document.querySelectorAll("[data-macro-provider]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      refreshMacroKeyUI();
    });
  });

  // Save key
  const saveBtn = document.getElementById("macroSaveKeyBtn");
  if (saveBtn && !saveBtn.dataset.bound) {
    saveBtn.addEventListener("click", () => {
      const key = document.getElementById("macroApiKey").value.trim();
      if (!key) return;
      const sk = macroProvider === "gemini" ? AI_GEMINI_KEY_STORAGE : AI_API_KEY_STORAGE;
      localStorage.setItem(sk, key);
      document.getElementById("macroApiKeyRow").style.display = "none";
    });
    saveBtn.dataset.bound = "true";
  }

  // Run button
  const runBtn = document.getElementById("macroRunBtn");
  if (runBtn && !runBtn.dataset.bound) {
    runBtn.addEventListener("click", onMacroRunClick);
    runBtn.dataset.bound = "true";
  }

  refreshMacroKeyUI();
}

function refreshMacroKeyUI() {
  const isGemini = macroProvider === "gemini";
  const sk = isGemini ? AI_GEMINI_KEY_STORAGE : AI_API_KEY_STORAGE;
  const saved = localStorage.getItem(sk);
  const row = document.getElementById("macroApiKeyRow");
  const input = document.getElementById("macroApiKey");
  const note = document.getElementById("macroApiKeyNote");
  if (!row) return;

  if (saved) {
    input.value = saved;
    row.style.display = "none";
  } else {
    input.value = "";
    row.style.display = "flex";
  }

  if (isGemini) {
    input.placeholder = "Dán Gemini API key (AIza...)";
    note.innerHTML = `Gemini <b>miễn phí</b> — lấy key tại <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener noreferrer">aistudio.google.com</a>`;
  } else {
    input.placeholder = "Dán Claude API key (sk-ant-...)";
    note.innerHTML = `Claude (trả phí) — lấy key tại <a href="https://console.anthropic.com/settings/keys" target="_blank" rel="noopener noreferrer">console.anthropic.com</a>`;
  }
}

async function onMacroRunClick() {
  const sk = macroProvider === "gemini" ? AI_GEMINI_KEY_STORAGE : AI_API_KEY_STORAGE;
  let apiKey = localStorage.getItem(sk);
  if (!apiKey) {
    apiKey = document.getElementById("macroApiKey").value.trim();
    if (!apiKey) {
      alert("Vui lòng nhập API key trước!");
      return;
    }
    localStorage.setItem(sk, apiKey);
    document.getElementById("macroApiKeyRow").style.display = "none";
  }

  const runBtn = document.getElementById("macroRunBtn");
  runBtn.disabled = true;
  runBtn.innerHTML = `<span class="spin"></span> Đang phân tích...`;

  const topics = ["monetary", "geopolitics", "commodity", "sector-impact"];

  // Hiện loading cho tất cả card
  topics.forEach((t) => {
    const el = document.getElementById("macroResult-" + t);
    if (el) el.innerHTML = `<div class="macro-loading"><span class="spin"></span> Đang phân tích...</div>`;
  });

  // Gọi AI song song cho 4 chủ đề
  const calls = topics.map(async (topic) => {
    const el = document.getElementById("macroResult-" + topic);
    if (!el) return;
    try {
      const { system, user } = buildMacroPrompt(topic, macroFocus);
      let text;
      if (macroProvider === "gemini") {
        text = await callGeminiApiWithSystem(apiKey, system, user);
      } else {
        text = await callClaudeApiWithSystem(apiKey, system, user);
      }
      el.innerHTML = renderMarkdownLite(text);
    } catch (err) {
      el.innerHTML = `<div class="macro-error">Lỗi: ${err.message}</div>`;
    }
  });

  await Promise.all(calls);

  runBtn.disabled = false;
  runBtn.textContent = "🔍 Phân tích ngay";
}

/* Gọi Gemini có system prompt */
async function callGeminiApiWithSystem(apiKey, systemText, userText) {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${AI_MODEL_GEMINI}:generateContent?key=${apiKey}`;
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      system_instruction: { parts: [{ text: systemText }] },
      contents: [{ parts: [{ text: userText }] }],
      tools: [{ google_search: {} }],
      generationConfig: { maxOutputTokens: 3000, temperature: 0.4, thinkingConfig: { thinkingLevel: "low" } },
    }),
  });
  if (!res.ok) {
    const e = await res.text();
    throw new Error(`Gemini API lỗi ${res.status}: ${e.slice(0, 200)}`);
  }
  const data = await res.json();
  const text = data.candidates?.[0]?.content?.parts?.[0]?.text;
  if (!text) throw new Error("Gemini không trả về nội dung.");
  return text;
}

/* Gọi Claude có system prompt */
async function callClaudeApiWithSystem(apiKey, systemText, userText) {
  const res = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "x-api-key": apiKey,
      "anthropic-version": "2023-06-01",
      "anthropic-dangerous-direct-browser-access": "true",
    },
    body: JSON.stringify({
      model: AI_MODEL_CLAUDE,
      max_tokens: 1200,
      system: systemText,
      messages: [{ role: "user", content: userText }],
    }),
  });
  if (!res.ok) {
    const e = await res.text();
    throw new Error(`Claude API lỗi ${res.status}: ${e.slice(0, 200)}`);
  }
  const data = await res.json();
  const text = (data.content || []).map((b) => b.type === "text" ? b.text : "").filter(Boolean).join(String.fromCharCode(10));
  if (!text) throw new Error("Claude không trả về nội dung.");
  return text;
}

init();
