/*
 * ai-prompts.js
 * -------------
 * Prompt template cho từng phương pháp phân tích kỹ thuật, dùng để gọi
 * Claude API phân tích mã cổ phiếu đang chọn.
 *
 * Mỗi prompt được thiết kế dựa theo cấu trúc các infographic gốc:
 *   - Ichimoku: cấu trúc đa khung + Mây Kumo, Giao cắt Vàng/Bạc, Chikou
 *   - Dow: 3 xu hướng, 3 giai đoạn, khối lượng xác nhận
 *   - Elliott: 8 sóng, 3 quy tắc bất biến, giai đoạn tâm lý
 *   - SMC: cấu trúc thị trường, BOS/CHoCH, Order Block, Liquidity
 *   - Wyckoff: 3 quy luật, chu kỳ thị trường 4 pha, 5 bước tiếp cận
 *   - Mô hình giá: cấu trúc phá vỡ/xác nhận, các mô hình kinh điển
 *
 * Mỗi prompt đều yêu cầu AI bám sát SỐ LIỆU THỰC TẾ được cung cấp (giá,
 * MA, đỉnh/đáy gần đây, khối lượng...), không bịa số liệu, và kết thúc
 * bằng phần "Quản trị rủi ro" + lưu ý đây là phân tích tham khảo.
 */

const AI_METHOD_INFO = {
  ichimoku: { name: "Tuyệt Kỹ Ichimoku (Ichimoku Kinko Hyo)" },
  dow:      { name: "Lý thuyết Dow (Dow Theory)" },
  elliott:  { name: "Hệ thống Sóng Elliott (Elliott Wave Theory)" },
  smc:      { name: "Hệ thống SMC (Smart Money Concepts)" },
  wyckoff:  { name: "Quy tắc Wyckoff (Wyckoff Method)" },
  pattern:  { name: "Mô hình giá kinh điển (Classic Chart Patterns)" },
};

/* Phần khung chung: vai trò + dữ liệu + quy tắc bám sát số liệu */
function aiCommonHeader(stock, marketLabelText, currencySym) {
  const h = stock.history;
  const last = h[h.length - 1];
  const recent = h.slice(-60); // 60 phiên gần nhất cho AI tham khảo

  const dataLines = recent.map((d) =>
    `${d.date}: O=${d.open ?? d.close} H=${d.high ?? d.close} L=${d.low ?? d.close} C=${d.close} Vol=${d.volume ?? "—"}`
  ).join(String.fromCharCode(10));

  return `Bạn là một chuyên gia phân tích kỹ thuật chứng khoán, viết bằng tiếng Việt,
trình bày rõ ràng, có cấu trúc (dùng heading ##, danh sách gạch đầu dòng).

THÔNG TIN MÃ CỔ PHIẾU:
- Mã: ${stock.code} (${stock.name})
- Ngành: ${stock.sector}
- Thị trường: ${marketLabelText}
- Giá đóng cửa gần nhất (${last.date}): ${currencySym}${last.close}

DỮ LIỆU GIÁ 60 PHIÊN GẦN NHẤT (định dạng: Ngày: O=mở H=cao L=thấp C=đóng Vol=khối lượng):
${dataLines}

QUY TẮC BẮT BUỘC:
- CHỈ phân tích dựa trên dữ liệu giá/khối lượng được cung cấp ở trên. Không bịa thêm số liệu,
  không tự suy đoán tin tức/sự kiện cơ bản nào về công ty.
- Nếu dữ liệu không đủ để xác định một yếu tố nào đó (ví dụ chưa đủ phiên để tính mây Kumo,
  hoặc không thấy mô hình rõ ràng), hãy nói rõ "không đủ dữ liệu / không quan sát thấy rõ"
  thay vì bịa ra.
- Đưa ra các MỨC GIÁ CỤ THỂ (hỗ trợ, kháng cự, vùng vào lệnh, dừng lỗ, mục tiêu) dựa trên
  đỉnh/đáy thực tế trong dữ liệu.
- Kết thúc bài viết bằng mục "## Quản trị rủi ro" và một dòng lưu ý:
  "Đây là phân tích tự động mang tính tham khảo, không phải lời khuyên đầu tư."
`;
}

/* ---------------- 1. Ichimoku ---------------- */
function buildIchimokuPrompt(stock, marketLabelText, currencySym) {
  return aiCommonHeader(stock, marketLabelText, currencySym) + `
NHIỆM VỤ: Phân tích mã này theo phương pháp ICHIMOKU KINKO HYO, theo đúng cấu trúc:

## 1. Cấu trúc đa khung & Mây Kumo (Hỗ trợ/Kháng cự động)
- Ước tính vị trí giá hiện tại so với Mây Kumo (trên/trong/dưới mây) dựa trên xu hướng MA
  ngắn/dài có thể quan sát từ dữ liệu (Senkou Span A/B thường gần MA26/MA52).
- Nhận định "Thân Mây = vùng bảo vệ": nếu giá đang gần vùng tích lũy/đi ngang, đó có thể
  là vùng mây hỗ trợ.
- Xác nhận xu hướng lớn: giá đang trong xu hướng tăng, giảm, hay tích lũy?

## 2. Tín hiệu Giao cắt Vàng/Bạc (Tenkan/Kijun)
- Giao cắt Vàng (Tenkan cắt lên Kijun, trên Mây) = tín hiệu mua MẠNH.
- Giao cắt Bạc (Tenkan cắt xuống Kijun) = tín hiệu bán YẾU.
- Dựa vào đường MA10 (gần Tenkan) và MA26-30 (gần Kijun) tính được từ dữ liệu giá để
  nhận định xem hiện tại đang nghiêng về tín hiệu nào.

## 3. Chikou Span Mastership (Xác nhận/Đảo chiều)
- Chikou Span = giá đóng cửa hiện tại dịch lùi 26 phiên. So sánh giá hiện tại với giá
  26 phiên trước để ước lượng Chikou đang ở trên hay dưới đường giá quá khứ — xác nhận
  hay phản đối xu hướng.

## 4. Tìm điểm Entry khung nhỏ
- Gợi ý vùng giá có thể xem xét vào lệnh (entry), dựa trên hỗ trợ gần Kumo/Kijun.

## 5. Quản trị rủi ro
- Gợi ý mức dừng lỗ (dưới Mây Kumo hoặc dưới đáy gần nhất) và mục tiêu chốt lời
  (dựa trên đỉnh gần nhất hoặc biên độ dao động).
`;
}

/* ---------------- 2. Dow Theory ---------------- */
function buildDowPrompt(stock, marketLabelText, currencySym) {
  return aiCommonHeader(stock, marketLabelText, currencySym) + `
NHIỆM VỤ: Phân tích mã này theo LÝ THUYẾT DOW, theo đúng cấu trúc:

## 1. Triết lý cốt lõi
- Nhận định ngắn: thị trường/giá đã phản ánh điều gì qua diễn biến gần đây (xu hướng,
  biến động mạnh hay đi ngang)?

## 2. Ba xu hướng chính
- Xác định Xu hướng Chính (dài hạn, dựa trên toàn bộ 60 phiên): tăng, giảm, hay đi ngang?
- Xu hướng Phụ (trong vài tuần gần nhất): có đang điều chỉnh ngược xu hướng chính không?
- Xu hướng Nhỏ (vài phiên gần nhất): biến động ngắn hạn ra sao?

## 3. Giai đoạn của xu hướng chính (Tích lũy / Bùng nổ / Phân phối)
- Dựa trên hình dạng giá + khối lượng 60 phiên, mã này đang ở giai đoạn nào:
  Tích lũy (đi ngang, volume thấp), Phát triển/Bùng nổ (tăng mạnh, volume tăng dần),
  hay Quá độ/Phân phối (đi ngang/giảm sau khi tăng, volume cao)?

## 4. Khối lượng xác nhận xu hướng
- Xu hướng tăng cần Giá Tăng + Volume Tăng. Cảnh báo nếu Giá Tăng nhưng Volume Giảm
  (phân kỳ). Nhận định dữ liệu khối lượng có đang xác nhận xu hướng giá không.

## 5. Quản trị rủi ro
- Gợi ý mức hỗ trợ/kháng cự then chốt (dựa trên đáy/đỉnh của xu hướng phụ gần nhất)
  để đặt dừng lỗ và xác nhận đảo chiều.
`;
}

/* ---------------- 3. Elliott Wave ---------------- */
function buildElliottPrompt(stock, marketLabelText, currencySym) {
  return aiCommonHeader(stock, marketLabelText, currencySym) + `
NHIỆM VỤ: Phân tích mã này theo HỆ THỐNG SÓNG ELLIOTT, theo đúng cấu trúc:

## 1. Đếm sóng (cấu trúc 8 sóng: 5 sóng đẩy + 3 sóng điều chỉnh)
- Dựa trên các đỉnh/đáy quan sát được trong 60 phiên, thử đề xuất MỘT cách đếm sóng
  khả dĩ (ví dụ: đang ở sóng 3, hoặc đang trong sóng điều chỉnh A-B-C...).
- Nêu rõ đây là một diễn giải MANG TÍNH CHỦ QUAN — sóng Elliott vốn không có cách đếm
  duy nhất, có thể có cách đếm khác hợp lý hơn.

## 2. Kiểm tra 3 quy tắc bất biến
- Sóng 2 có giảm quá điểm bắt đầu sóng 1 không (nếu xác định được)?
- Sóng 3 có phải sóng dài nhất trong 5 sóng đẩy không?
- Sóng 4 có đi vào vùng giá của sóng 1 không?
- Nếu cách đếm đề xuất vi phạm quy tắc nào, hãy nói rõ và đề xuất cách đếm khác.

## 3. Giai đoạn tâm lý hiện tại
- Dựa vào vị trí sóng đề xuất, mô tả giai đoạn tâm lý tương ứng (Sóng 1: Nghi ngờ,
  Sóng 3: Bùng nổ — volume cao nhất, Sóng 5: Hưng phấn — có thể phân kỳ).
- Nhận định khối lượng hiện tại có khớp với giai đoạn tâm lý đề xuất không.

## 4. Mục tiêu giá (Fibonacci tham khảo)
- Nếu xác định được sóng đẩy gần nhất, ước tính vùng mục tiêu bằng các tỷ lệ Fibonacci
  phổ biến (61.8%, 100%, 161.8% của sóng trước) — chỉ tính toán nếu có đủ điểm tham chiếu rõ.

## 5. Quản trị rủi ro
- Gợi ý điểm dừng lỗ: nếu giá đi ngược lại và phá vỡ quy tắc sóng 2/sóng 4 nêu trên,
  cách đếm bị vô hiệu — đó là điểm cắt lỗ hợp lý.
`;
}

/* ---------------- 4. SMC ---------------- */
function buildSmcPrompt(stock, marketLabelText, currencySym) {
  return aiCommonHeader(stock, marketLabelText, currencySym) + `
NHIỆM VỤ: Phân tích mã này theo HỆ THỐNG SMC (SMART MONEY CONCEPTS), theo đúng cấu trúc:

## 1. Cấu trúc thị trường & dòng tiền (Market Structure & Order Flow)
- Xác định pha hiện tại: Tích lũy (đi ngang, volume cạn dần — "Cạn cung"/"Kiệt Vol"),
  Đẩy giá (Markup — giá tăng kèm volume mua lớn), hay Phân phối?
- Tìm các điểm BOS (Break of Structure): giá có phá vỡ đỉnh/đáy quan trọng gần đây không?

## 2. Các điểm chốt và tác động "cá mập"
- CHoCH (Change of Character): có dấu hiệu đáy sau cao hơn đáy trước (hoặc ngược lại)
  báo hiệu đảo chiều cấu trúc không?
- Order Block: xác định vùng giá (dựa trên nến/volume bất thường gần đây) có thể là
  vùng "cá mập" gom hàng/xả hàng.
- Liquidity: vùng giá có nhiều đỉnh/đáy bằng nhau gần đây (dễ bị "quét thanh khoản")?

## 3. Nhận định dòng tiền hiện tại
- Dựa trên khối lượng 60 phiên, dòng tiền đang nghiêng về mua hay bán?

## 4. Vùng quan tâm (Order Block / vùng entry)
- Đề xuất vùng giá cụ thể được coi là Order Block gần nhất, có thể dùng làm vùng entry
  nếu giá quay lại retest.

## 5. Quản trị rủi ro
- Gợi ý dừng lỗ: đặt dưới/trên Order Block hoặc vùng Liquidity vừa xác định.
- Chỉ vào lệnh sau khi có xác nhận BOS/CHoCH từ khung lớn hơn — nhắc người dùng đây
  là nguyên tắc đa khung thời gian quan trọng.
`;
}

/* ---------------- 5. Wyckoff ---------------- */
function buildWyckoffPrompt(stock, marketLabelText, currencySym) {
  return aiCommonHeader(stock, marketLabelText, currencySym) + `
NHIỆM VỤ: Phân tích mã này theo PHƯƠNG PHÁP WYCKOFF, theo đúng cấu trúc:

## 1. Quy luật Cung - Cầu
- Dựa trên diễn biến giá + khối lượng, Cầu đang > Cung (giá tăng, volume tăng),
  Cung > Cầu (giá giảm, volume tăng), hay Cung = Cầu (đi ngang, volume thấp — tích lũy/phân phối)?

## 2. Quy luật Nguyên nhân - Kết quả
- Có quan sát thấy một "nền tích lũy" (vùng đi ngang kéo dài, biên độ hẹp) trong dữ liệu
  không? Nền tích lũy dài có thể là "Nguyên nhân" cho một xu hướng tăng mạnh ("Kết quả") sau đó.

## 3. Quy luật Nỗ lực - Kết quả (Hội tụ / Phân kỳ)
- Hội tụ (hợp lý): Volume tăng + thân nến tăng tương ứng → xu hướng mạnh, đáng tin.
- Phân kỳ (cảnh báo): Volume tăng nhưng thân nến nhỏ → giá có thể chuẩn bị đảo chiều.
- Nhận định tình trạng hiện tại thuộc loại nào.

## 4. Xác định Pha trong Chu kỳ Wyckoff (4 pha)
- Phase 1 Tích lũy (Cá mập gom hàng, đi ngang, "Spring"/"Can Cung" = thủng đáy giả rồi bật lại)
- Phase 2 Đẩy giá / Mark-up (xu hướng tăng mạnh)
- Phase 3 Phân phối (Cá mập xả hàng, đi ngang sau tăng, "Phân Phối Lại")
- Phase 4 Đè giá / Mark-down (xu hướng giảm mạnh, "Tháo Chạy")
- Dựa vào dữ liệu, mã đang ở pha nào, có dấu hiệu Spring hoặc Upthrust nào không?

## 5. 5 bước tiếp cận thị trường
- Bước 1: Xu hướng tổng quan hiện tại là gì?
- Bước 2: Mã này có "khỏe" hơn xu hướng chung không (dựa trên dữ liệu đã có, nêu giả định
  nếu không đủ thông tin so sánh)?
- Bước 3-5: Nguyên nhân/tiềm năng, điểm sẵn sàng (Spring...), và quản trị khi vào lệnh.

## 6. Quản trị rủi ro
- Gợi ý dừng lỗ: dưới đáy của nền tích lũy ("gãy nền"). Nhấn mạnh nguyên tắc KHÔNG FOMO —
  chỉ mua tại vùng hỗ trợ/gần nền, không mua đuổi.
`;
}

/* ---------------- 6. Classic Chart Patterns ---------------- */
function buildPatternPrompt(stock, marketLabelText, currencySym) {
  return aiCommonHeader(stock, marketLabelText, currencySym) + `
NHIỆM VỤ: Phân tích mã này theo MÔ HÌNH GIÁ KINH ĐIỂN, theo đúng cấu trúc:

## 1. Cấu trúc phá vỡ & xác nhận
- Quan sát dữ liệu 60 phiên, có hình dạng nào gợi nhớ tới mô hình giá kinh điển không:
  Vai-Đầu-Vai (3 đỉnh, đỉnh giữa cao nhất), Hai đỉnh/Hai đáy, Cái nêm, Lá cờ, Tam giác?
- Nếu có, xác định đường viền cổ (neckline) hoặc đường xu hướng của mô hình — mức giá
  cụ thể nào đóng vai trò xác nhận phá vỡ?
- Nếu KHÔNG quan sát thấy mô hình rõ ràng nào, hãy nói thẳng "chưa hình thành mô hình
  kinh điển rõ ràng trong giai đoạn này" — không gượng ép.

## 2. Mô hình Mastership (nếu có)
- Hai đỉnh/Hai đáy: nếu có, đánh giá độ tin cậy — "MẠNH" nếu breakout kèm volume tăng,
  "YẾU" nếu giá không phá được đường viền cổ.
- Cái nêm / Lá cờ: nếu giá đang trong một kênh hẹp dốc lên/xuống, đó có thể là nêm/cờ —
  nêu khả năng tiếp diễn hoặc đảo chiều.

## 3. Xác nhận phá vỡ (Breakout Confirmation)
- Nguyên tắc: phải đợi NẾN ĐÓNG CỬA vượt qua Neckline/đường mô hình mới coi là xác nhận,
  tránh "phá vỡ giả" (false breakout). Dữ liệu hiện tại đã có nến đóng cửa xác nhận chưa?

## 4. Quản trị rủi ro
- Gợi ý dừng lỗ nghiêm ngặt: dưới Neckline (với mô hình đảo chiều tăng) hoặc dưới đáy
  gần nhất của mô hình.
- Mục tiêu giá tham khảo: thường bằng chiều cao của mô hình (từ đáy tới đỉnh mô hình)
  chiếu từ điểm breakout — chỉ tính nếu xác định được mô hình rõ ràng.
`;
}

const AI_PROMPT_BUILDERS = {
  ichimoku: buildIchimokuPrompt,
  dow: buildDowPrompt,
  elliott: buildElliottPrompt,
  smc: buildSmcPrompt,
  wyckoff: buildWyckoffPrompt,
  pattern: buildPatternPrompt,
};

function buildAiPrompt(methodKey, stock, marketLabelText, currencySym) {
  const builder = AI_PROMPT_BUILDERS[methodKey] || buildIchimokuPrompt;
  return builder(stock, marketLabelText, currencySym);
}

/* ================================================================
 * PROMPT VĨ MÔ — 4 chủ đề
 * ================================================================ */

const MACRO_FOCUS_LABELS = {
  global: "Toàn cầu",
  jp:     "Nhật Bản (TSE)",
  us:     "Mỹ (NYSE/NASDAQ)",
  vn:     "Việt Nam (HOSE/HNX)",
};

const MACRO_DATE = new Date().toLocaleDateString("vi-VN", { year:"numeric", month:"long", day:"numeric" });

const MACRO_SYSTEM = `Bạn là chuyên gia phân tích kinh tế vĩ mô, viết tiếng Việt rõ ràng, súc tích.
Ngày phân tích: ${MACRO_DATE}.
Sử dụng kiến thức đào tạo của bạn về các xu hướng vĩ mô gần đây nhất có thể.
Trình bày bằng bullet points ngắn gọn, mỗi điểm 1-2 câu.
Không thêm disclaimer dài dòng — chỉ cần 1 dòng lưu ý ngắn cuối bài.
Định dạng: dùng ## cho tiêu đề, - cho bullet. Mỗi mục tối đa 250 từ.`;

function buildMacroPrompt(topic, focus) {
  const focusLabel = MACRO_FOCUS_LABELS[focus] || "Toàn cầu";

  const topicPrompts = {
    monetary: `## Nhiệm vụ: Phân tích Chính sách Tiền tệ
Tiêu điểm: ${focusLabel}

Phân tích các yếu tố chính sách tiền tệ hiện tại ảnh hưởng đến thị trường chứng khoán:

## Lãi suất & Ngân hàng Trung ương
- Tình trạng lãi suất hiện tại của Fed (Mỹ), BOJ (Nhật Bản)${focus==="vn"?", NHNN (Việt Nam)":""} — đang tăng, giữ nguyên hay giảm?
- Định hướng chính sách sắp tới (hawkish/dovish)

## Lạm phát
- Xu hướng lạm phát ở ${focusLabel} — có đang kiểm soát không?
- Tác động lên thu nhập doanh nghiệp và P/E ratio

## Tỷ giá
- Diễn biến USD/JPY${focus==="vn"?" và USD/VND":""} — ảnh hưởng đến xuất nhập khẩu, lợi nhuận doanh nghiệp

## Tác động đến cổ phiếu ${focusLabel}
- Nhóm ngành nào được hưởng lợi / bị ảnh hưởng trong môi trường lãi suất hiện tại?

*Lưu ý: phân tích dựa trên kiến thức tổng hợp, không phải real-time data.*`,

    geopolitics: `## Nhiệm vụ: Phân tích Địa chính trị & Thương mại
Tiêu điểm: ${focusLabel}

## Căng thẳng Địa chính trị chính
- Các điểm nóng địa chính trị hiện tại ảnh hưởng đến thị trường ${focusLabel}
- Mức độ rủi ro: cao / trung bình / thấp

## Chính sách Thương mại & Thuế quan
- Tình trạng quan hệ thương mại Mỹ-Trung ảnh hưởng thế nào đến ${focusLabel}?
- Các hiệp định thương mại quan trọng đang diễn ra hoặc vừa có thay đổi
- Chuỗi cung ứng: xu hướng "nearshoring" / "friendshoring" tác động đến các nước

## Cơ hội & Rủi ro
- Ngành nào được lợi từ xu hướng địa chính trị hiện tại (ví dụ: quốc phòng, bán dẫn, năng lượng tái tạo)?
- Ngành nào đang chịu rủi ro?

## Lịch sự kiện cần theo dõi
- Các sự kiện chính trị / thương mại sắp tới có thể tạo biến động

*Lưu ý: phân tích dựa trên kiến thức tổng hợp, không phải real-time data.*`,

    commodity: `## Nhiệm vụ: Phân tích Hàng hóa & Năng lượng
Tiêu điểm: ${focusLabel}

## Dầu mỏ & Năng lượng
- Xu hướng giá dầu hiện tại và triển vọng — ảnh hưởng gì đến ${focusLabel}?
- Quyết định sản lượng OPEC+ gần đây
- Chuyển dịch năng lượng (renewable energy) — cơ hội đầu tư

## Vàng & Kim loại quý
- Xu hướng giá vàng — tín hiệu rủi ro hay safe-haven
- Kim loại công nghiệp (đồng, nhôm, lithium) — liên quan đến EV và bán dẫn

## Nông sản
- Các xu hướng nông sản ảnh hưởng đến ${focus==="vn"?"Việt Nam (xuất khẩu gạo, cà phê, tôm...)":"thị trường"} và lạm phát thực phẩm toàn cầu

## Tác động đến Cổ phiếu ${focusLabel}
- Ngành nào hưởng lợi khi giá hàng hóa tăng / giảm?
- Doanh nghiệp nào nhạy cảm nhất với biến động hàng hóa?

*Lưu ý: phân tích dựa trên kiến thức tổng hợp, không phải real-time data.*`,

    "sector-impact": `## Nhiệm vụ: Tổng hợp Tác động Vĩ mô đến Ngành Cổ phiếu
Tiêu điểm: ${focusLabel}

Dựa trên bối cảnh vĩ mô hiện tại (chính sách tiền tệ, địa chính trị, hàng hóa), phân tích tác động đến từng nhóm ngành tại ${focusLabel}:

## Ngành được hưởng lợi (Overweight)
Liệt kê 3-5 ngành tiềm năng với lý do ngắn gọn dựa trên bối cảnh vĩ mô.

## Ngành trung lập (Neutral)
Liệt kê 2-3 ngành ít bị ảnh hưởng bởi yếu tố vĩ mô hiện tại.

## Ngành đang chịu áp lực (Underweight)
Liệt kê 2-3 ngành cần thận trọng với lý do cụ thể.

## Chủ đề đầu tư Vĩ mô nổi bật
- Liệt kê 3 "mega-trend" vĩ mô đang định hình thị trường ${focusLabel} (ví dụ: AI, già hóa dân số, năng lượng sạch...)

## Lịch Kinh tế & Sự kiện cần theo dõi
- Các công bố kinh tế / sự kiện quan trọng sắp tới có thể tạo biến động lớn

*Đây là phân tích tổng hợp vĩ mô mang tính tham khảo, không phải lời khuyên đầu tư cụ thể.*`,
  };

  return {
    system: MACRO_SYSTEM,
    user: topicPrompts[topic] || topicPrompts["sector-impact"],
  };
}
