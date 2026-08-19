/*
 * methods.js
 * ----------
 * Định nghĩa các "phương pháp lọc" (trường phái phân tích kỹ thuật).
 *
 * Mỗi phương pháp là một object có:
 *   - id, name, tagType ("precise" | "approx"), description
 *   - analyze(history) -> trả về:
 *       { signal: bool, summary: string, levels: {...}, series: {...} }
 *     Nếu signal = true, mã này sẽ xuất hiện trong kết quả lọc.
 *
 * GHI CHÚ ĐỘ CHÍNH XÁC:
 *   - "precise" (chính xác): công thức toán học rõ ràng (MA, Ichimoku...).
 *   - "approx" (gần đúng): dựa trên heuristic (quy tắc kinh nghiệm), mang tính
 *     tham khảo. Wyckoff/SMC/Elliott không có công thức chuẩn tuyệt đối,
 *     nên các hàm dưới đây chỉ là MỘT cách diễn giải khả thi để tự động hoá,
 *     không thay thế phân tích của chuyên gia.
 */

/* ---------- Hàm tiện ích dùng chung ---------- */

function sma(values, period) {
  const out = new Array(values.length).fill(null);
  for (let i = period - 1; i < values.length; i++) {
    let sum = 0;
    for (let j = i - period + 1; j <= i; j++) sum += values[j];
    out[i] = sum / period;
  }
  return out;
}

function highestLow(history, lookback, key) {
  // trả về { high, low } trong N phiên gần nhất
  const slice = history.slice(-lookback);
  let high = -Infinity, low = Infinity;
  slice.forEach((h) => {
    if (h[key] > high) high = h[key];
    if (h[key] < low) low = h[key];
  });
  return { high, low };
}

function findSwingPoints(history, window = 5) {
  // tìm các đỉnh/đáy cục bộ (local swing high/low) — dùng cho Dow / Elliott / SMC
  const closes = history.map((h) => h.close);
  const swings = [];
  for (let i = window; i < closes.length - window; i++) {
    const left = closes.slice(i - window, i);
    const right = closes.slice(i + 1, i + 1 + window);
    const cur = closes[i];
    if (cur > Math.max(...left) && cur > Math.max(...right)) {
      swings.push({ index: i, type: "high", price: cur, date: history[i].date });
    } else if (cur < Math.min(...left) && cur < Math.min(...right)) {
      swings.push({ index: i, type: "low", price: cur, date: history[i].date });
    }
  }
  return swings;
}

/* ---------- ATR + ZigZag pivot theo biến động thật (thay cho swing cửa sổ cố định) ---------- */

function atrSeries(history, period = 14) {
  const n = history.length;
  const tr = new Array(n).fill(null);
  for (let i = 0; i < n; i++) {
    if (i === 0) {
      tr[i] = history[i].high - history[i].low;
    } else {
      const pc = history[i - 1].close;
      tr[i] = Math.max(history[i].high - history[i].low, Math.abs(history[i].high - pc), Math.abs(history[i].low - pc));
    }
  }
  const out = new Array(n).fill(null);
  if (n < period) return out;
  let seed = tr.slice(0, period).reduce((a, b) => a + b, 0) / period;
  out[period - 1] = seed;
  let prev = seed;
  for (let i = period; i < n; i++) {
    prev = (prev * (period - 1) + tr[i]) / period;
    out[i] = prev;
  }
  return out;
}

/*
 * atrZigzagPivots: pivot đảo chiều chỉ được xác nhận khi giá đảo tối thiểu
 * atrMult * ATR(tại thời điểm đó) so với đỉnh/đáy trước — thích ứng theo
 * biến động riêng từng mã, thay vì cửa sổ N-phiên cố định (dễ nhiễu ở mã
 * biến động thấp, hoặc bỏ sót ở mã biến động cao).
 */
function atrZigzagPivots(history, atrMult = 2.0, atrPeriod = 14) {
  const n = history.length;
  if (n < atrPeriod + 5) return [];
  const atrVals = atrSeries(history, atrPeriod);
  const h = history.map((x) => x.high);
  const l = history.map((x) => x.low);
  const c = history.map((x) => x.close);

  const pivots = [];
  let start = atrVals.findIndex((v) => v !== null);
  if (start === -1) return [];

  let direction = null;
  let lastIdx = start, lastPrice = c[start];

  for (let i = start + 1; i < n; i++) {
    const a = atrVals[i] || atrVals[lastIdx] || 0;
    if (a === 0) continue;
    const threshold = a * atrMult;

    if (direction === null) {
      if (h[i] - lastPrice >= threshold) { direction = "up"; lastIdx = i; lastPrice = h[i]; }
      else if (lastPrice - l[i] >= threshold) { direction = "down"; lastIdx = i; lastPrice = l[i]; }
      continue;
    }
    if (direction === "up") {
      if (h[i] > lastPrice) { lastIdx = i; lastPrice = h[i]; }
      else if (lastPrice - l[i] >= threshold) {
        pivots.push({ index: lastIdx, type: "high", price: lastPrice, date: history[lastIdx].date });
        direction = "down"; lastIdx = i; lastPrice = l[i];
      }
    } else {
      if (l[i] < lastPrice) { lastIdx = i; lastPrice = l[i]; }
      else if (h[i] - lastPrice >= threshold) {
        pivots.push({ index: lastIdx, type: "low", price: lastPrice, date: history[lastIdx].date });
        direction = "up"; lastIdx = i; lastPrice = h[i];
      }
    }
  }
  return pivots;
}

function confirmVolumeBreakout(history, idx, lookback = 20, mult = 1.3) {
  if (idx < lookback) return false;
  const vols = history.map((h) => h.volume);
  const avgVol = vols.slice(idx - lookback, idx).reduce((a, b) => a + b, 0) / lookback;
  if (avgVol <= 0) return false;
  return history[idx].volume >= avgVol * mult;
}

function volumeNotDeclining(history, idx, lookback = 5) {
  if (idx < lookback) return true;
  const vols = history.map((h) => h.volume);
  const recent = vols.slice(idx - lookback + 1, idx + 1);
  const half = Math.floor(lookback / 2);
  const firstHalf = recent.slice(0, half).reduce((a, b) => a + b, 0) / Math.max(1, half);
  const secondHalf = recent.slice(half).reduce((a, b) => a + b, 0) / Math.max(1, lookback - half);
  return secondHalf >= firstHalf * 0.85;
}

/* ================================================================
 * 1. MA10 / MA150 — Đường trung bình động (giống công thức gốc)
 * ================================================================ */
const methodMA = {
  id: "ma",
  name: "MA10 / MA150 (Vùng hỗ trợ)",
  tagType: "precise",
  description: "Giá trên MA150 (xu hướng dài hạn tăng) nhưng đang điều chỉnh về gần MA10 — vùng mua kỹ thuật cơ bản.",
  analyze(history) {
    const closes = history.map((h) => h.close);
    const ma10 = sma(closes, 10);
    const ma150 = sma(closes, 150);
    const i = closes.length - 1;
    const close = closes[i];
    const m10 = ma10[i], m150 = ma150[i];

    if (m10 == null || m150 == null) return { signal: false };

    const aboveLongTerm = close > m150;
    const pctBelowMA10 = ((m10 - close) / m10) * 100;
    const signal = aboveLongTerm && pctBelowMA10 >= 0 && pctBelowMA10 <= 5;

    const pctAboveMA150 = ((close - m150) / m150) * 100;

    return {
      signal,
      summary: signal
        ? `✅ Đủ 2 điều kiện MA:\n` +
          `① Giá (${close.toFixed(2)}) > MA150 (${m150.toFixed(2)}) — khoảng cách +${pctAboveMA150.toFixed(1)}%, xác nhận xu hướng tăng dài hạn còn nguyên vẹn.\n` +
          `② Giá đang điều chỉnh về gần MA10 (${m10.toFixed(2)}), chỉ còn cách ${pctBelowMA10.toFixed(1)}% (ngưỡng ≤5%) — đây là vùng hỗ trợ kỹ thuật ngắn hạn, thường là điểm tích lũy trước khi tăng tiếp.`
        : "",
      levels: {
        "Giá hiện tại": `¥${close.toFixed(2)}`,
        "MA10": `¥${m10.toFixed(2)}`,
        "MA150 (Hỗ trợ)": `¥${m150.toFixed(2)}`,
        "Cách MA10": `${pctBelowMA10.toFixed(2)}%`,
      },
      buyZone: signal ? { low: m150, high: m10 } : null,
      series: { ma10, ma150 },
    };
  },
};

/* ================================================================
 * 2. Lý thuyết Dow — Xu hướng tăng dựa trên đỉnh/đáy cao dần
 * ================================================================ */
const methodDow = {
  id: "dow",
  name: "Lý thuyết Dow",
  tagType: "precise",
  description: "Xác định xu hướng tăng dựa trên chuỗi đỉnh sau cao hơn đỉnh trước và đáy sau cao hơn đáy trước (Higher Highs / Higher Lows), dùng pivot theo ATR để thích ứng biến động từng mã.",
  analyze(history) {
    const swings = atrZigzagPivots(history);
    const highs = swings.filter((s) => s.type === "high").slice(-2);
    const lows = swings.filter((s) => s.type === "low").slice(-2);

    if (highs.length < 2 || lows.length < 2) return { signal: false };

    const higherHigh = highs[1].price > highs[0].price;
    const higherLow = lows[1].price > lows[0].price;
    const signal = higherHigh && higherLow;

    const closes = history.map((h) => h.close);
    const close = closes[closes.length - 1];
    const lastLow = lows[lows.length - 1].price;

    return {
      signal,
      summary: signal
        ? `✅ Đủ 2 điều kiện Lý thuyết Dow:\n` +
          `① Higher High (HH): đỉnh gần nhất (${highs[1].price.toFixed(2)}) cao hơn đỉnh trước (${highs[0].price.toFixed(2)}) — chênh lệch +${((highs[1].price - highs[0].price)/highs[0].price*100).toFixed(1)}%, xác nhận lực mua đang mạnh hơn.\n` +
          `② Higher Low (HL): đáy gần nhất (${lows[1].price.toFixed(2)}) cao hơn đáy trước (${lows[0].price.toFixed(2)}) — chênh lệch +${((lows[1].price - lows[0].price)/lows[0].price*100).toFixed(1)}%, xác nhận người bán không còn đẩy giá xuống thấp hơn. Xu hướng tăng cơ bản (primary uptrend) đang được duy trì.\n` +
          `(Pivot xác định theo ATR — chỉ tính đảo chiều khi giá vượt tối thiểu 2×ATR so với đỉnh/đáy trước, giúp lọc nhiễu ở mã ít biến động và không bỏ sót ở mã biến động mạnh.)`
        : "",
      levels: {
        "Giá hiện tại": `¥${close.toFixed(2)}`,
        "Đỉnh gần nhất": `¥${highs[1].price.toFixed(2)}`,
        "Đỉnh trước đó": `¥${highs[0].price.toFixed(2)}`,
        "Đáy gần nhất (hỗ trợ)": `¥${lastLow.toFixed(2)}`,
      },
      buyZone: signal ? { low: lastLow, high: highs[1].price } : null,
      series: { swings },
    };
  },
};

/* ================================================================
 * 3. Ichimoku Kinko Hyo (Tenkan, Kijun, Kumo cloud)
 * ================================================================ */
const methodIchimoku = {
  id: "ichimoku",
  name: "Ichimoku (Mây Kumo)",
  tagType: "precise",
  description: "Giá nằm trên mây Kumo (xu hướng tăng) và Tenkan-sen cắt lên trên Kijun-sen (tín hiệu mua) — công thức Ichimoku tiêu chuẩn.",
  analyze(history) {
    const n = history.length;
    if (n < 78) return { signal: false }; // cần đủ dữ liệu cho Senkou Span B (52 + dịch 26)

    const period = (p) => {
      const out = new Array(n).fill(null);
      for (let i = p - 1; i < n; i++) {
        const seg = history.slice(i - p + 1, i + 1);
        const high = Math.max(...seg.map((h) => h.high));
        const low = Math.min(...seg.map((h) => h.low));
        out[i] = (high + low) / 2;
      }
      return out;
    };

    const tenkan = period(9);   // Conversion line
    const kijun = period(26);   // Base line
    const spanB = period(52);   // Senkou Span B

    const i = n - 1;
    const close = history[i].close;
    const senkouA = (tenkan[i - 26] + kijun[i - 26]) / 2; // dịch lùi 26 để so sánh với hiện tại
    const senkouB = spanB[i - 26];

    if (senkouA == null || senkouB == null || tenkan[i] == null || kijun[i] == null)
      return { signal: false };

    const cloudTop = Math.max(senkouA, senkouB);
    const cloudBottom = Math.min(senkouA, senkouB);
    const aboveCloud = close > cloudTop;
    const tenkanAboveKijun = tenkan[i] > kijun[i];
    const signal = aboveCloud && tenkanAboveKijun;

    return {
      signal,
      summary: signal
        ? `✅ Đủ 2 điều kiện Ichimoku:\n` +
          `① Giá (${close.toFixed(2)}) trên đỉnh Mây Kumo (${cloudTop.toFixed(2)}) — khoảng cách +${((close - cloudTop)/cloudTop*100).toFixed(1)}%. Mây Kumo đóng vai trò vùng hỗ trợ động mạnh: giá ở trên mây là tín hiệu xu hướng tăng trung/dài hạn.\n` +
          `② Tenkan-sen (${tenkan[i].toFixed(2)}) > Kijun-sen (${kijun[i].toFixed(2)}) — "Giao cắt Vàng": đường chuyển đổi 9 phiên đang ở trên đường cơ sở 26 phiên, xác nhận đà tăng ngắn hạn. Đáy Mây Kumo (${cloudBottom.toFixed(2)}) là vùng hỗ trợ dự phòng quan trọng.`
        : "",
      levels: {
        "Giá hiện tại": `¥${close.toFixed(2)}`,
        "Tenkan-sen": `¥${tenkan[i].toFixed(2)}`,
        "Kijun-sen": `¥${kijun[i].toFixed(2)}`,
        "Đỉnh mây Kumo": `¥${cloudTop.toFixed(2)}`,
        "Đáy mây Kumo (hỗ trợ)": `¥${cloudBottom.toFixed(2)}`,
      },
      buyZone: signal ? { low: cloudBottom, high: kijun[i] } : null,
      series: { tenkan, kijun },
    };
  },
};

/* ================================================================
 * 4. Wyckoff (gần đúng) — Phát hiện giai đoạn Tích lũy / Spring
 * ================================================================
 * Heuristic: tìm vùng đi ngang (biên độ hẹp) trong N phiên gần đây,
 * sau đó kiểm tra có một cú "phá đáy giả" (spring: giá thủng đáy
 * vùng tích lũy rồi bật lại lên trên) kèm khối lượng tăng — dấu hiệu
 * Smart Money gom hàng theo Wyckoff.
 */
const methodWyckoff = {
  id: "wyckoff",
  name: "Wyckoff (Tích lũy / Spring)",
  tagType: "approx",
  description: "Xác định đúng chuỗi 4 giai đoạn Wyckoff: Selling Climax (bán tháo cực đoan) → Automatic Rally (hồi phục) → Spring (test lại đáy, volume thấp hơn) → Sign of Strength (breakout có volume xác nhận). Chặt chẽ hơn heuristic 'đi ngang + volume tăng' đơn thuần, nhưng vẫn là một cách diễn giải, không thay thế phân tích Wyckoff đầy đủ.",
  analyze(history) {
    const n = history.length;
    if (n < 60) return { signal: false };

    const windowSize = 60;
    const seg = history.slice(-windowSize);
    const segL = seg.map((h) => h.low);
    const segV = seg.map((h) => h.volume);
    const segC = seg.map((h) => h.close);
    const avgVol = segV.reduce((a, b) => a + b, 0) / windowSize;

    // 1) Selling Climax: phiên giảm mạnh + volume đột biến (>=2x TB), tạo đáy thấp nhất tính đến đó
    let scIdx = null;
    for (let i = 5; i < windowSize - 15; i++) {
      const minSoFar = Math.min(...segL.slice(0, i + 1));
      if (segL[i] === minSoFar && segV[i] >= avgVol * 2.0 && segC[i] < seg[i].open) scIdx = i;
    }
    if (scIdx === null) {
      return { signal: false, summary: "", levels: {}, series: {} };
    }

    // 2) Automatic Rally: hồi phục rõ rệt (>=3%) trong 15 phiên sau SC
    const postSc = segC.slice(scIdx, scIdx + 15);
    if (postSc.length < 5) return { signal: false };
    const arPrice = Math.max(...postSc);
    const arIdx = scIdx + postSc.indexOf(arPrice);
    if (arPrice < segL[scIdx] * 1.03) return { signal: false };

    // 3) Spring: test lại đáy SC (có thể xuyên nhẹ ≤2%) nhưng đóng cửa trên đáy SC*0.98, volume THẤP hơn SC
    let springIdx = null;
    for (let i = arIdx + 1; i < windowSize; i++) {
      if (segL[i] <= segL[scIdx] * 1.02 && segC[i] > segL[scIdx] * 0.98 && segV[i] < segV[scIdx]) {
        springIdx = i;
        break;
      }
    }
    if (springIdx === null) return { signal: false };

    // 4) Sign of Strength: breakout khỏi đỉnh AR, có volume xác nhận VÀ volume không suy yếu dần
    const globalBase = n - windowSize;
    let sosIdx = null;
    for (let i = springIdx + 1; i < windowSize; i++) {
      const gi = globalBase + i;
      if (segC[i] > arPrice && confirmVolumeBreakout(history, gi) && volumeNotDeclining(history, gi)) {
        sosIdx = i;
        break;
      }
    }
    const signal = sosIdx !== null;

    const close = segC[segC.length - 1];
    const scLow = segL[scIdx];

    return {
      signal,
      summary: signal
        ? `✅ Đủ chuỗi 4 giai đoạn Wyckoff:\n` +
          `① Selling Climax: bán tháo cực đoan tại ${scLow.toFixed(2)}, volume đột biến ≥200% trung bình — cao trào bán ra, thường là dấu hiệu "cá mập" bắt đầu gom hàng từ nhà đầu tư hoảng loạn.\n` +
          `② Automatic Rally: hồi phục lên ${arPrice.toFixed(2)} (+${((arPrice/scLow-1)*100).toFixed(1)}%) ngay sau đó — xác nhận lực bán đã cạn.\n` +
          `③ Spring: giá quay lại test vùng đáy cũ với volume THẤP hơn hẳn lần Selling Climax — không còn lực bán mới, chỉ là "rũ hàng" trước khi tăng.\n` +
          `④ Sign of Strength: breakout khỏi đỉnh Automatic Rally kèm volume xác nhận (≥130% TB 20 phiên) và volume không suy yếu — xác nhận giai đoạn Markup (tăng giá) đã bắt đầu.`
        : "",
      levels: {
        "Giá hiện tại": `¥${close.toFixed(2)}`,
        "Đáy Selling Climax": `¥${scLow.toFixed(2)}`,
        "Đỉnh Automatic Rally": `¥${arPrice.toFixed(2)}`,
      },
      buyZone: signal ? { low: scLow, high: arPrice } : null,
      series: {},
    };
  },
};

/* ================================================================
 * 5. SMC - Smart Money Concept (gần đúng) — Break of Structure
 * ================================================================
 * Heuristic: phát hiện "Break of Structure" tăng (giá phá vỡ đỉnh
 * gần nhất) sau một chuỗi đáy thấp dần (giả định trước đó là xu
 * hướng giảm) — coi như tín hiệu đảo chiều / vùng "order block" gần đáy cũ.
 */
const methodSMC = {
  id: "smc",
  name: "SMC (Break of Structure)",
  tagType: "approx",
  description: "Tìm chuỗi Liquidity Sweep (quét thanh khoản dưới đáy cũ rồi bật lại) → Break of Structure (phá đỉnh gần nhất), có cơ chế huỷ tín hiệu (invalidation) nếu giá đóng cửa thủng sâu dưới đáy trước khi có BOS. Quét 3 đáy gần nhất, chọn ứng viên hợp lệ tốt nhất. Cách diễn giải đơn giản hoá của SMC, không thay thế phân tích chuyên sâu.",
  analyze(history) {
    const n = history.length;
    if (n < 40) return { signal: false };

    const swings = atrZigzagPivots(history);
    const c = history.map((h) => h.close);
    const l = history.map((h) => h.low);
    const h = history.map((h) => h.high);

    const swingLows = swings.filter((s) => s.type === "low").slice(-3).reverse(); // mới nhất trước

    for (const swing of swingLows) {
      // Liquidity Sweep: nến xuyên xuống dưới đáy rồi đóng cửa lại trên đáy đó
      let sweepIdx = null;
      for (let i = swing.index + 1; i < n; i++) {
        if (l[i] < swing.price && c[i] > swing.price) { sweepIdx = i; break; }
      }
      if (sweepIdx === null) continue;

      // Invalidation: nếu giá đóng cửa thủng sâu (<97% đáy) trước khi có BOS -> huỷ, thử đáy tiếp theo
      let invalidated = false, bosIdx = null;
      const recentHigh = Math.max(...h.slice(swing.index, sweepIdx + 1));
      for (let i = sweepIdx + 1; i < n; i++) {
        if (c[i] < swing.price * 0.97) { invalidated = true; break; }
        if (c[i] > recentHigh) { bosIdx = i; break; }
      }
      if (invalidated || bosIdx === null) continue;

      // Order Block: nến giảm cuối cùng trước leg tăng dẫn tới BOS
      let obIdx = null;
      for (let i = bosIdx - 1; i >= sweepIdx; i--) {
        if (c[i] < history[i].open) { obIdx = i; break; }
      }

      const close = c[c.length - 1];
      const orderBlock = obIdx !== null ? c[obIdx] : swing.price;

      return {
        signal: true,
        summary:
          `✅ Phát hiện chuỗi SMC hợp lệ:\n` +
          `① Liquidity Sweep: giá xuyên xuống dưới đáy cũ (${swing.price.toFixed(2)}) rồi đóng cửa bật lại trên đó — quét thanh khoản/stop-loss của các lệnh bán trước khi đảo chiều.\n` +
          `② Break of Structure: giá vượt đỉnh gần nhất (${recentHigh.toFixed(2)}) mà không bị huỷ tín hiệu (không đóng cửa thủng sâu <97% đáy trước khi breakout) — xác nhận cấu trúc đã chuyển từ giảm sang tăng.\n` +
          (obIdx !== null ? `③ Order Block tham chiếu tại ${orderBlock.toFixed(2)} — nến giảm cuối cùng trước nhịp tăng dẫn tới BOS, vùng này nếu giá pullback về sẽ là hỗ trợ mạnh.` : ""),
        levels: {
          "Giá hiện tại": `¥${close.toFixed(2)}`,
          "Đáy bị quét (Sweep)": `¥${swing.price.toFixed(2)}`,
          "Đỉnh bị phá (BOS)": `¥${recentHigh.toFixed(2)}`,
          "Order block (vùng quan tâm)": `¥${orderBlock.toFixed(2)}`,
        },
        buyZone: { low: orderBlock, high: orderBlock * 1.04 },
        series: { swings },
      };
    }

    return { signal: false };
  },
};

/* ================================================================
 * 6. Mô hình giá kinh điển (gần đúng) — Hai đáy (Double Bottom)
 * ================================================================
 * Heuristic: tìm hai đáy có giá gần bằng nhau, cách nhau một đỉnh
 * ở giữa, và giá hiện tại đã vượt lên trên đỉnh giữa đó (xác nhận
 * mô hình hai đáy hoàn thành).
 */
const methodChartPattern = {
  id: "pattern",
  name: "Mô hình giá: Hai đáy (Double Bottom)",
  tagType: "approx",
  description: "Tìm mô hình hai đáy gần bằng nhau, đáy 2 có khối lượng THẤP hơn đáy 1 (volume dry-up — dấu hiệu bán tháo cạn kiệt), với một đỉnh ở giữa (neckline), và giá đã breakout neckline kèm volume xác nhận. Nhận diện hình dạng mang tính tương đối.",
  analyze(history) {
    const swings = atrZigzagPivots(history);
    const lowsP = swings.filter((s) => s.type === "low");
    const highsP = swings.filter((s) => s.type === "high");
    if (lowsP.length < 2 || highsP.length < 1) return { signal: false };

    const low1 = lowsP[lowsP.length - 2], low2 = lowsP[lowsP.length - 1];
    const closes = history.map((h) => h.close);
    const vols = history.map((h) => h.volume);
    const close = closes[closes.length - 1];

    // hai đáy gần bằng nhau (chênh lệch < 3%)
    const similarLows = Math.abs(low1.price - low2.price) / low1.price < 0.03;
    if (!similarLows) return { signal: false };

    // Volume dry-up: đáy 2 phải có volume THẤP hơn đáy 1 (bán tháo cạn kiệt, không phải xu hướng giảm mới)
    const dryUp = vols[low2.index] < vols[low1.index];
    if (!dryUp) return { signal: false };

    // tìm đỉnh giữa hai đáy (neckline)
    const neckline = highsP.find((h) => h.index > low1.index && h.index < low2.index);
    if (!neckline) return { signal: false };

    // Breakout neckline PHẢI có volume xác nhận (không chỉ đóng cửa trên neckline)
    let breakoutIdx = null;
    for (let i = low2.index + 1; i < history.length; i++) {
      if (closes[i] > neckline.price && confirmVolumeBreakout(history, i)) { breakoutIdx = i; break; }
    }
    const signal = breakoutIdx !== null;
    const target = neckline.price + (neckline.price - Math.min(low1.price, low2.price));

    return {
      signal,
      summary: signal
        ? `✅ Mô hình Hai đáy (Double Bottom) hoàn chỉnh + volume xác nhận:\n` +
          `① Hai đáy gần bằng nhau: Đáy 1 (${low1.price.toFixed(2)}) và Đáy 2 (${low2.price.toFixed(2)}) — chênh lệch chỉ ${(Math.abs(low1.price - low2.price)/low1.price*100).toFixed(1)}% (ngưỡng <3%).\n` +
          `② Volume Dry-up: khối lượng tại đáy 2 THẤP hơn đáy 1 — dấu hiệu bán tháo đã cạn kiệt (khác với xu hướng giảm mới, vốn thường có volume tăng dần khi giá giảm tiếp).\n` +
          `③ Breakout Neckline có volume xác nhận: giá (${close.toFixed(2)}) đã đóng cửa trên đường viền cổ (${neckline.price.toFixed(2)}) kèm khối lượng ≥130% trung bình 20 phiên — xác nhận mô hình hoàn thành thật sự, không phải false breakout. Mục tiêu giá tham chiếu (measured move) = ${target.toFixed(2)}.`
        : "",
      levels: {
        "Giá hiện tại": `¥${close.toFixed(2)}`,
        "Đáy 1": `¥${low1.price.toFixed(2)}`,
        "Đáy 2": `¥${low2.price.toFixed(2)}`,
        "Đường viền cổ (Neckline)": `¥${neckline.price.toFixed(2)}`,
        "Mục tiêu (Measured Move)": `¥${target.toFixed(2)}`,
      },
      buyZone: signal ? { low: neckline.price, high: neckline.price * 1.04 } : null,
      series: { swings },
    };
  },
};

/* ================================================================
 * Danh sách tổng hợp — hiển thị trong menu chọn phương pháp
 * ================================================================ */
const FILTER_METHODS = [
  methodMA,
  methodDow,
  methodIchimoku,
  methodWyckoff,
  methodSMC,
  methodChartPattern,
];
