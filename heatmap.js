/*
 * heatmap.js — phiên bản mới
 * - Chuyển sàn JP/US/VN
 * - Click ô ngành → bảng cổ phiếu
 * - Click mã trong bảng → biểu đồ nến (dùng lại Chart.js từ app.js)
 */

let hmMarket = "jp";
let hmChartInstance = null;
let hmVolumeChartInstance = null;

/* ---- Màu sắc theo % thay đổi ---- */
function colorForChange(c) {
  const t = Math.min(Math.abs(c) / 3, 1);
  if (c > 0) return mixColor([42,45,51],[209,45,40],t);
  if (c < 0) return mixColor([42,45,51],[31,138,95],t);
  return "rgb(42,45,51)";
}
function mixColor(a, b, t) {
  return `rgb(${Math.round(a[0]+(b[0]-a[0])*t)},${Math.round(a[1]+(b[1]-a[1])*t)},${Math.round(a[2]+(b[2]-a[2])*t)})`;
}
function sizeForWeight(w) {
  if (w>=9) return {col:6,row:3};
  if (w>=7) return {col:6,row:2};
  if (w>=5) return {col:4,row:2};
  if (w>=3) return {col:3,row:2};
  if (w>=2) return {col:2,row:2};
  return {col:2,row:1};
}

/* ---- Hiển thị heatmap ---- */
async function initHeatmap() {
  bindHeatmapMarketBtns();
  await renderHeatmap(hmMarket);

  document.getElementById("sectorDetailClose").addEventListener("click", () => {
    document.getElementById("sectorDetailPanel").style.display = "none";
    document.getElementById("heatmapChartPanel").style.display = "none";
    document.querySelectorAll(".heatmap-cell").forEach(c => c.classList.remove("selected"));
  });
  document.getElementById("hmChartClose").addEventListener("click", () => {
    document.getElementById("heatmapChartPanel").style.display = "none";
    const _existingHmPriceChart = Chart.getChart("hmPriceChart");
  if (_existingHmPriceChart) _existingHmPriceChart.destroy();
    const _existingHmVolChart = Chart.getChart("hmVolumeChart");
  if (_existingHmVolChart) _existingHmVolChart.destroy();
  });
}

function bindHeatmapMarketBtns() {
  document.querySelectorAll(".heatmap-market-btn").forEach(btn => {
    btn.addEventListener("click", async () => {
      document.querySelectorAll(".heatmap-market-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      hmMarket = btn.dataset.hmarket;
      document.getElementById("sectorDetailPanel").style.display = "none";
      document.getElementById("heatmapChartPanel").style.display = "none";
      await renderHeatmap(hmMarket);
    });
  });
}

async function renderHeatmap(market) {
  const titles = { jp: "Heatmap ngành — Nhật Bản (TSE)", us: "Heatmap ngành — Mỹ (S&P 500)", vn: "Heatmap ngành — Việt Nam (VN-Index)" };
  document.getElementById("heatmapTitle").textContent = titles[market] || "Heatmap";

  const sectors = await loadSectorDataByMarket(market);
  const grid = document.getElementById("heatmapGrid");
  grid.innerHTML = "";

  const sorted = [...sectors].sort((a,b) => b.weight - a.weight);
  sorted.forEach(sector => {
    const {col,row} = sizeForWeight(sector.weight);
    const cell = document.createElement("div");
    cell.className = "heatmap-cell";
    cell.style.gridColumn = `span ${col}`;
    cell.style.gridRow = `span ${row}`;
    cell.style.background = colorForChange(sector.change);
    const sign = sector.change >= 0 ? "+" : "";
    cell.innerHTML = `
      <div>
        <div class="sector-name">${sector.name}</div>
        <div class="sector-name-vi">${sector.nameVi}</div>
      </div>
      <div class="sector-change">${sign}${sector.change.toFixed(2)}%</div>`;
    cell.title = `${sector.name}: ${sign}${sector.change.toFixed(2)}%`;
    cell.addEventListener("click", () => {
      document.querySelectorAll(".heatmap-cell").forEach(c => c.classList.remove("selected"));
      cell.classList.add("selected");
      showSectorDetail(sector, market);
    });
    grid.appendChild(cell);
  });

  document.getElementById("heatmapTime").textContent =
    "Cập nhật " + new Date().toLocaleTimeString("vi-VN") + " · dữ liệu mẫu";
}

/* ---- Bảng cổ phiếu trong ngành ---- */
async function showSectorDetail(sector, market) {
  const panel = document.getElementById("sectorDetailPanel");
  const body  = document.getElementById("sectorDetailBody");
  const sign  = sector.change >= 0 ? "+" : "";
  const col   = sector.change >= 0 ? "var(--buy)" : "var(--sell)";

  document.getElementById("sectorDetailName").textContent = `${sector.name}  ${sector.nameVi}`;
  document.getElementById("sectorDetailSub").innerHTML =
    `Thay đổi ngành: <span style="color:${col};font-weight:700;">${sign}${sector.change.toFixed(2)}%</span>`;

  body.innerHTML = `<tr><td colspan="6" style="text-align:center;padding:20px;color:var(--text-dim);">
    <span class="spin"></span> Đang tải...</td></tr>`;
  panel.style.display = "block";

  const stocks = await getStocksForSector(sector.nameVi, sector.name, market);

  if (!stocks || stocks.length === 0) {
    body.innerHTML = `<tr><td colspan="6" style="text-align:center;padding:20px;color:var(--text-dim);">
      Không có dữ liệu cho ngành này trong watchlist.<br>
      <small>Thêm mã vào WATCHLIST trong app.py</small></td></tr>`;
    return;
  }

  body.innerHTML = "";
  stocks.forEach(s => {
    const h    = s.history;
    const last = h[h.length-1];
    const prev = h.length > 1 ? h[h.length-2] : last;
    const close    = last.close;
    const changePct = ((close-prev.close)/prev.close)*100;
    const changeAbs = close - prev.close;
    const up  = changePct >= 0;
    const cls = up ? "sd-up" : "sd-down";
    const sym = up ? "+" : "";
    const cur = typeof currencySymbol === "function" ? currencySymbol() :
                market==="us" ? "$" : market==="vn" ? "₫" : "¥";

    const fmtVol = last.volume >= 1e6
      ? (last.volume/1e6).toFixed(2)+"M"
      : (last.volume/1e3).toFixed(0)+"K";

    const tr = document.createElement("tr");
    tr.style.cursor = "pointer";
    tr.innerHTML = `
      <td class="sd-code">${s.code}</td>
      <td>${s.name}</td>
      <td class="num">${cur}${close.toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2})}</td>
      <td class="num ${cls}">${sym}${changePct.toFixed(2)}%</td>
      <td class="num ${cls}">${sym}${changeAbs.toFixed(2)}</td>
      <td class="num">${fmtVol}</td>`;
    tr.addEventListener("click", () => showHeatmapChart(s, market));
    body.appendChild(tr);
  });
}

/* ---- Biểu đồ nến cho mã được click ---- */
function showHeatmapChart(stock, market) {
  const panel = document.getElementById("heatmapChartPanel");
  panel.style.display = "flex";

  const cur = market==="us" ? "$" : market==="vn" ? "₫" : "¥";
  const symbol = market==="jp" ? "TSE:"+stock.code :
                 market==="vn" ? "HOSE:"+stock.code : stock.code;

  document.getElementById("hmChartName").textContent = stock.name;
  document.getElementById("hmChartCode").textContent = symbol + " · " + stock.sector;

  const last = stock.history[stock.history.length-1];
  const prev = stock.history.length>1 ? stock.history[stock.history.length-2] : last;
  const pct  = ((last.close-prev.close)/prev.close*100);
  const sign = pct>=0?"+":"";
  const col  = pct>=0?"var(--buy)":"var(--sell)";

  document.getElementById("hmPrice").innerHTML =
    `${cur}${last.close.toLocaleString("en-US",{minimumFractionDigits:2})} <span style="font-size:13px;color:${col}">${sign}${pct.toFixed(2)}%</span>`;
  document.getElementById("hmPriceSub").textContent = `${symbol} · ${last.date}`;
  document.getElementById("hmTvLink").href =
    `https://www.tradingview.com/chart/?symbol=${encodeURIComponent(symbol)}`;

  // Vẽ biểu đồ nến
  drawHeatmapCandleChart(stock, market);
  drawHeatmapZoneInfo(stock);
  panel.scrollIntoView({ behavior:"smooth", block:"nearest" });
}

function sma(values, period) {
  const out = new Array(values.length).fill(null);
  for (let i = period-1; i < values.length; i++) {
    let s = 0;
    for (let j = i-period+1; j<=i; j++) s += values[j];
    out[i] = s/period;
  }
  return out;
}

function drawHeatmapCandleChart(stock, market) {
  const recent  = stock.history.slice(-90);
  const dates   = recent.map(h => new Date(h.date).getTime());
  const closes  = stock.history.map(h => h.close);
  const ma10arr = sma(closes, 10).slice(-90);
  const ma150arr= sma(closes, 150).slice(-90);
  const cur     = market==="us" ? "$" : market==="vn" ? "₫" : "¥";

  const candleData = recent.map(h => ({
    x: new Date(h.date).getTime(),
    o: h.open??h.close, h: h.high??h.close,
    l: h.low??h.close,  c: h.close,
  }));

  // Vùng màu vàng/tím (MA150 ± 5%)
  const zonesTop    = ma150arr.map(v => v ? v*1.05  : null);
  const zonesBtm    = ma150arr.map(v => v ? v       : null);
  const sellTop     = ma150arr.map(v => v ? v       : null);
  const sellBtm     = ma150arr.map(v => v ? v*0.95  : null);

  const line = (arr, color, label, extra={}) => ({
    label, type:"line",
    data: arr.map((v,i) => v==null?null:{x:dates[i],y:v}),
    borderColor: color, borderWidth:1.5,
    pointRadius:0, tension:0.15, spanGaps:true, ...extra,
  });

  const datasets = [
    { label:"Giá", type:"candlestick", data:candleData,
      color:{up:"#3ecf8e",down:"#e0615b",unchanged:"#8b97a8"},
      borderColor:{up:"#3ecf8e",down:"#e0615b",unchanged:"#8b97a8"}, order:1 },
    line(zonesTop,  "rgba(0,0,0,0)", "Trần vùng mua",  {order:0,fill:false}),
    line(zonesBtm,  "rgba(0,0,0,0)", "Sàn vùng mua",   {order:0,fill:"-1",backgroundColor:"rgba(212,167,58,0.28)"}),
    line(sellTop,   "rgba(0,0,0,0)", "Trần vùng thoát",{order:0,fill:false}),
    line(sellBtm,   "rgba(0,0,0,0)", "Sàn vùng thoát", {order:0,fill:"-1",backgroundColor:"rgba(176,122,223,0.28)"}),
    line(ma10arr,  "#4f8ff7", "MA10",  {order:2}),
    line(ma150arr, "#e0a85b", "MA150", {order:2}),
  ];

  const _existingHmPriceChart = Chart.getChart("hmPriceChart");
  if (_existingHmPriceChart) _existingHmPriceChart.destroy();
  if (Chart.registry.plugins && Chart.Filler && !Chart.registry.plugins.get("filler")) {
    Chart.register(Chart.Filler);
  }
  const ctx = document.getElementById("hmPriceChart");
  hmChartInstance = new Chart(ctx, {
    type:"candlestick", data:{datasets},
    options:{
      responsive:true, maintainAspectRatio:false,
      plugins:{legend:{display:false},tooltip:{
        backgroundColor:"#1c222b",borderColor:"#2a313c",borderWidth:1,
        titleColor:"#e6e9ef",bodyColor:"#e6e9ef",
        filter: item => !item.dataset.label.startsWith("Trần") && !item.dataset.label.startsWith("Sàn"),
      }},
      scales:{
        x:{type:"time",time:{unit:"week"},display:false},
        y:{ticks:{color:"#8b97a8",callback:v=>cur+v},grid:{color:"#2a313c"}},
      },
    },
  });

  // Volume chart
  const volData   = recent.map((h,i) => ({x:dates[i], y:h.volume||0}));
  const volColors = recent.map(h => (h.close>=(h.open??h.close)) ? "rgba(62,207,142,.55)" : "rgba(224,97,91,.55)");
  const _existingHmVolChart = Chart.getChart("hmVolumeChart");
  if (_existingHmVolChart) _existingHmVolChart.destroy();
  const vctx = document.getElementById("hmVolumeChart");
  hmVolumeChartInstance = new Chart(vctx, {
    type:"bar", data:{datasets:[{label:"KL",data:volData,backgroundColor:volColors,barPercentage:.8,categoryPercentage:.9}]},
    options:{
      responsive:true, maintainAspectRatio:false,
      plugins:{legend:{display:false},tooltip:{
        backgroundColor:"#1c222b",borderColor:"#2a313c",borderWidth:1,
        titleColor:"#e6e9ef",bodyColor:"#e6e9ef",
        callbacks:{label:c=>"KL: "+c.parsed.y.toLocaleString()},
      }},
      scales:{
        x:{type:"time",time:{unit:"week"},display:false},
        y:{ticks:{color:"#8b97a8",maxTicksLimit:3,callback:v=>v>=1e6?(v/1e6).toFixed(1)+"M":(v/1e3).toFixed(0)+"K"},grid:{color:"#2a313c"}},
      },
    },
  });
}

function drawHeatmapZoneInfo(stock) {
  const closes = stock.history.map(h=>h.close);
  const ma150  = sma(closes,150);
  const last150 = ma150[ma150.length-1];
  const close   = closes[closes.length-1];
  const zoneEl  = document.getElementById("hmZoneInfo");
  if (!last150) { zoneEl.style.display="none"; return; }

  const buyLow  = last150;
  const buyHigh = last150*1.05;
  const pnl     = ((close-((buyLow+buyHigh)/2))/((buyLow+buyHigh)/2)*100);
  const pnlCls  = pnl>=0?"v-pos":"v-neg";
  const pnlSign = pnl>=0?"+":"";
  const cur     = typeof currencySymbol==="function" ? currencySymbol() : "¥";

  zoneEl.style.display = "block";
  zoneEl.innerHTML = `
    <div class="zone-grid">
      <div class="zone-box">
        <div class="zone-box-label">Vùng mua (MA150±5%)</div>
        <div class="zone-box-value">${cur}${buyLow.toFixed(2)} – ${cur}${buyHigh.toFixed(2)}</div>
      </div>
      <div class="zone-box">
        <div class="zone-box-label">Lãi tạm tính</div>
        <div class="zone-box-value ${pnlCls}">${pnlSign}${pnl.toFixed(2)}%</div>
      </div>
      <div class="zone-box zone-box-wide">
        <div class="zone-box-label">Đường hỗ trợ (MA150)</div>
        <div class="zone-box-value v-buy">${cur}${last150.toFixed(2)}</div>
      </div>
    </div>`;
}

async function getStocksForSector(sectorVi, sectorJp, market) {
  try {
    const stocks = await loadStockData(market);
    return stocks.filter(s => s.sector===sectorVi || s.sector===sectorJp);
  } catch(e) {
    console.error("Lỗi lấy dữ liệu ngành:", e);
    return [];
  }
}

/* ---- Tab switching ---- */
function initTabs() {
  const buttons = document.querySelectorAll(".tab-btn");
  buttons.forEach(btn => {
    btn.addEventListener("click", () => {
      buttons.forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".tab-page").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      const target = document.getElementById("page-"+btn.dataset.tab);
      target.classList.add("active");
      if (btn.dataset.tab==="heatmap" && !target.dataset.loaded) {
        initHeatmap();
        target.dataset.loaded = "true";
      }
      if (btn.dataset.tab==="macro" && !target.dataset.loaded) {
        initMacroTab();
        target.dataset.loaded = "true";
      }
    });
  });
}

initTabs();
