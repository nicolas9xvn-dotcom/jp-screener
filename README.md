# JP Screener — Bộ lọc cổ phiếu Nhật

Trang web bộ lọc cổ phiếu với 6 phương pháp phân tích kỹ thuật + heatmap
ngành, lấy cảm hứng từ hệ thống "Chứng Khoán Japan" trong video bạn gửi.

---

## ⚡ Cách 1 — Mở ngay, không cần cài gì (dữ liệu mẫu)

Đây là cách nhanh nhất để **xem giao diện hoạt động** (số liệu giả lập,
chưa phải giá thật):

1. Giải nén file zip.
2. Bấm đúp vào file **`index_standalone.html`**.
3. Trang sẽ mở trong trình duyệt mặc định, chạy ngay với dữ liệu mẫu.

> Cần có kết nối internet (để tải thư viện vẽ biểu đồ Chart.js). Nếu trang
> hiện nhưng biểu đồ không vẽ được, vẫn dùng được phần bảng/heatmap bình
> thường — sẽ có dòng chữ thông báo nhỏ giải thích lý do.
>
> Nếu trang **vẫn trắng hoàn toàn**: chuột phải vào trang → "Inspect" /
> "Kiểm tra" → tab "Console" → chụp ảnh lỗi màu đỏ hiện ra, gửi cho người
> hỗ trợ bạn.

---

## 🚀 Cách 2 — Dữ liệu thật từ Yahoo Finance (cần làm theo các bước dưới)

Cách này cần dùng **Terminal** (Mac) hoặc **Command Prompt** (Windows) —
là một cửa sổ để gõ lệnh, nghe có vẻ đáng sợ nhưng chỉ cần làm đúng theo
từng bước bên dưới là được. Tổng thời gian khoảng 10-15 phút (lần đầu).

### Bước 0: Mở Terminal / Command Prompt

- **Windows**: bấm nút Start (biểu tượng Windows ở góc dưới trái màn hình),
  gõ chữ `cmd`, rồi bấm vào ứng dụng "Command Prompt" hiện ra.
- **Mac**: bấm `Cmd + Space` để mở Spotlight, gõ `Terminal`, bấm Enter.

Một cửa sổ đen/trắng có chữ sẽ hiện ra — đây là Terminal.

### Bước 1: Kiểm tra máy đã có Python chưa

Trong Terminal vừa mở, gõ (rồi nhấn Enter):

```bash
python --version
```

- Nếu hiện ra dòng kiểu `Python 3.11.x` → đã có Python, qua Bước 2.
- Nếu hiện lỗi (`'python' is not recognized...` hoặc tương tự) → cần cài
  Python: vào https://www.python.org/downloads/ , tải bản mới nhất, chạy
  file cài đặt. **Trên Windows, ở màn hình đầu tiên của trình cài đặt, nhớ
  tick vào ô "Add Python to PATH"** trước khi bấm Install. Cài xong, đóng
  Terminal cũ, mở Terminal mới, thử lại lệnh trên.

### Bước 2: Di chuyển vào thư mục đã giải nén

Giả sử bạn giải nén ra Desktop, thư mục tên `stockscreener`. Gõ:

```bash
cd Desktop/stockscreener
```

(Nếu giải nén ở chỗ khác, thay đường dẫn cho đúng. Mẹo: gõ `cd ` rồi kéo
thả thư mục `stockscreener` từ cửa sổ Explorer/Finder vào Terminal, đường
dẫn sẽ tự điền vào.)

### Bước 3: Cài thư viện cần thiết (chỉ làm 1 lần duy nhất)

```bash
pip install flask yfinance pandas
```

Đợi vài chục giây tới vài phút để tải xong. Nếu báo lỗi "không tìm thấy
lệnh pip", thử:

```bash
python -m pip install flask yfinance pandas
```

### Bước 4: Chạy chương trình

```bash
python app.py
```

Nếu thành công, sẽ thấy dòng chữ tương tự:
```
Dang khoi dong... mo trinh duyet va vao: http://localhost:5000
 * Running on http://127.0.0.1:5000
```

**Để cửa sổ Terminal này mở** — đóng nó sẽ tắt luôn trang web.

### Bước 5: Mở trang web

Mở trình duyệt (Chrome, Edge...), gõ vào thanh địa chỉ:

```
http://localhost:5000
```

Trang sẽ hiện đầy đủ, góc trên bên phải hiện "Yahoo Finance (live)".

> Lần đầu bấm "Quét cổ phiếu" có thể mất vài giây vì máy phải tải dữ liệu
> từ Yahoo Finance cho từng mã.

### Lần sau muốn dùng lại

Chỉ cần lặp lại Bước 0, 2, 4, 5 (không cần cài lại thư viện ở Bước 3).

---

## 🌐 Cách 3 — Deploy thành website thật (có link, ai cũng vào được)

Dùng **Render.com** (miễn phí, không cần thẻ tín dụng).

### Bước 1: Đưa code lên GitHub
1. Vào https://github.com/new, tạo repo mới (Private hoặc Public đều được).
2. Trong Terminal, tại thư mục `stockscreener` đã giải nén:
   ```bash
   git init
   git add .
   git commit -m "JP Screener"
   git branch -M main
   git remote add origin https://github.com/<tên-bạn>/<tên-repo>.git
   git push -u origin main
   ```

### Bước 2: Kết nối Render
1. Vào https://render.com, đăng ký (dùng tài khoản GitHub cho nhanh).
2. Bấm **New +** → **Web Service** → chọn repo vừa tạo.
3. Render tự đọc file `render.yaml` đã có sẵn — chỉ cần bấm **Apply/Create**.
4. Đợi vài phút build xong, nhận được link dạng `https://jp-screener-xxxx.onrender.com`.

> Free tier Render: server "ngủ" sau ~15 phút không ai truy cập, lần vào lại
> đầu tiên sẽ chậm khoảng 30-50 giây để "thức dậy" — không phải lỗi.

---



## 2. Trang web có gì

Trang web có **2 tab** ở trên cùng:

### Tab "Bộ lọc cổ phiếu"

- **Trên cùng bên trái**: chọn **sàn/thị trường** — Nhật Bản (TSE), Mỹ
  (NYSE/NASDAQ), hoặc Việt Nam (HOSE). Đổi sàn sẽ tải lại danh sách mã và
  dữ liệu giá tương ứng từ Yahoo Finance.
- **Bên trái**: chọn 1 trong 6 "phương pháp lọc" (kính lọc) và chọn ngành.
- **Giữa**: bảng danh sách các mã cổ phiếu thoả điều kiện của phương pháp đã chọn.
- **Phải**: biểu đồ giá của mã đang chọn, kèm các mức giá quan trọng
  (vùng mua, hỗ trợ...) và lịch sử các lần quét.

> Đơn vị tiền tệ hiển thị tự đổi theo sàn: ¥ (Nhật), $ (Mỹ), ₫ (Việt Nam).
> Lưu ý: phần "Diễn giải" chi tiết theo từng công thức lọc hiện vẫn hiển thị
> ký hiệu ¥ mặc định — không ảnh hưởng đến tính đúng của tín hiệu lọc.

### Tab "Heatmap ngành"

Bản đồ nhiệt 33 ngành theo phân loại TSE, giống ứng dụng chứng khoán Nhật:

- Mỗi ô là một ngành, kích thước ô lớn/nhỏ theo mức ảnh hưởng (vốn hóa).
- **Quy ước màu kiểu Nhật**: màu **đỏ = tăng giá**, màu **xanh lá = giảm giá**
  (ngược với quy ước phương Tây). Màu càng đậm thì % thay đổi càng lớn.
- Hiện đang dùng **dữ liệu mẫu** (file `sectors-data.js`) — để có số liệu
  thật, cần tính % thay đổi trung bình theo vốn hóa của các mã trong từng
  ngành từ dữ liệu Yahoo Finance.


### 6 phương pháp lọc

| Phương pháp | Độ chính xác | Ý nghĩa ngắn gọn |
|---|---|---|
| MA10 / MA150 | Chính xác | Giá đang ở vùng hỗ trợ giữa 2 đường trung bình động |
| Lý thuyết Dow | Chính xác | Xu hướng tăng: đỉnh và đáy đều cao dần |
| Ichimoku | Chính xác | Giá trên mây Kumo + tín hiệu mua từ Tenkan/Kijun |
| Wyckoff (Tích lũy/Spring) | **Gần đúng** | Phát hiện vùng đi ngang + dấu hiệu "gom hàng" |
| SMC (Break of Structure) | **Gần đúng** | Phát hiện điểm phá vỡ cấu trúc giá, gợi ý đảo chiều |
| Mô hình Hai đáy | **Gần đúng** | Nhận diện hình dạng "hai đáy" kinh điển |

> **Lưu ý quan trọng**: 3 phương pháp đánh dấu "Gần đúng" (Wyckoff, SMC,
> Mô hình giá) là do AI/máy tự động diễn giải theo một bộ quy tắc đơn giản,
> **không phải** phân tích chuyên sâu của con người. Wyckoff và SMC vốn không
> có công thức chuẩn — mỗi trường phái/người dạy định nghĩa hơi khác nhau.
> Hãy coi kết quả này là **gợi ý để xem xét thêm**, không phải tín hiệu mua/bán
> chắc chắn.

## 4. Tuỳ chỉnh danh sách mã cổ phiếu theo dõi

Mở file `app.py`, tìm các phần `WATCHLIST_JP`, `WATCHLIST_US`, `WATCHLIST_VN`
— mỗi danh sách tương ứng với 1 sàn trong nút chọn sàn. Thêm/bớt theo định
dạng có sẵn:
- Sàn Nhật (TSE): mã Yahoo Finance dạng `<số>.T`, ví dụ `7203.T` cho Toyota.
- Sàn Mỹ: dùng mã trực tiếp, ví dụ `AAPL`, `MSFT`.
- Sàn Việt Nam: mã Yahoo Finance dạng `<mã>.VN`, ví dụ `VNM.VN`. Lưu ý độ
  phủ dữ liệu Yahoo Finance cho HOSE/HNX có thể không đầy đủ như nguồn
  trong nước.

Sau khi sửa, dừng server (Ctrl+C trong cửa sổ Terminal) rồi chạy lại `python app.py`.

## 5. Các bước tiếp theo có thể làm thêm

- **Lưu lịch sử lọc lâu dài**: hiện tại lịch sử chỉ lưu trong phiên (mất khi
  tắt trình duyệt). Cần thêm cơ sở dữ liệu (ví dụ SQLite/Supabase) nếu muốn
  lưu vĩnh viễn.
- **Đăng nhập nhiều người dùng**: như trong video gốc (có tên "Tuan",
  nút Đăng xuất...), cần thêm hệ thống tài khoản.
- **Đa ngôn ngữ (VI/JP)**: cần thêm bộ dịch cho giao diện.
- **Cảnh báo tự động** (gửi email/Telegram khi có mã mới khớp tín hiệu): cần
  thêm tác vụ chạy định kỳ (cron job) trên backend.
- **Nhà cung cấp dữ liệu trả phí**: nếu cần độ tin cậy cao hơn (Yahoo Finance
  không có API chính thức, có thể bị giới hạn), cân nhắc TradingView,
  Refinitiv, hoặc J-Quants (API chính thức miễn phí của Sở GDCK Tokyo).

## Phân tích AI (Claude)

Khi đã chọn một mã cổ phiếu, kéo xuống panel bên phải sẽ thấy khu vực
**"Phân tích AI"**:

1. Chọn 1 trong 6 phương pháp: Ichimoku, Lý thuyết Dow, Sóng Elliott, SMC,
   Wyckoff, hoặc Mô hình giá kinh điển.
2. Lần đầu dùng: dán **Claude API key** vào ô nhập rồi bấm "Lưu". Lấy API
   key tại https://console.anthropic.com/settings/keys (cần tạo tài khoản
   Anthropic và nạp credit nếu muốn dùng nhiều).
3. Bấm **"Phân tích AI"** — AI sẽ viết một bài phân tích chi tiết theo đúng
   cấu trúc của phương pháp đã chọn, dựa trên 60 phiên giá/khối lượng gần
   nhất của mã đang xem (dữ liệu thật từ Yahoo Finance nếu đang ở chế độ live).

### Về API key và chi phí

- API key chỉ được lưu trong **sessionStorage của trình duyệt** (mất khi
  đóng tab) và được gọi **trực tiếp từ trình duyệt đến api.anthropic.com**
  — không đi qua server `app.py` hay bất kỳ máy chủ thứ ba nào.
- Mỗi lần bấm "Phân tích AI" sẽ tốn một lượng nhỏ credit trong tài khoản
  Anthropic của bạn (model dùng: `claude-sonnet-4-6`, khoảng 1500-2500
  token mỗi lần — chi phí thường dưới $0.01/lần, nhưng phụ thuộc giá hiện
  tại của Anthropic).
- Nếu thấy lỗi "401" hoặc "authentication_error", kiểm tra lại API key đã
  dán đúng và còn hiệu lực chưa.

### Lưu ý về độ chính xác

Phân tích do AI tạo ra dựa trên dữ liệu giá/khối lượng được cung cấp, theo
cấu trúc lý thuyết của từng phương pháp. Đây là **công cụ hỗ trợ tham
khảo**, không phải lời khuyên đầu tư:
- Với Ichimoku/Dow: các đường MA dùng để ước lượng Tenkan/Kijun/Kumo có thể
  khác với công thức Ichimoku chuẩn (Tenkan=9, Kijun=26, Senkou B=52).
- Với Elliott/SMC/Wyckoff/Mô hình giá: việc "đếm sóng", xác định Order
  Block, hay nhận diện mô hình giá đều mang tính chủ quan — AI có thể đưa
  ra một cách diễn giải hợp lý, nhưng không phải cách diễn giải duy nhất
  hoặc chắc chắn đúng.

## Vùng Mua (vàng) / Vùng Thoát (tím) trên biểu đồ

Biểu đồ nến trong trang web (phía trên nút "Mở biểu đồ trên TradingView") đã
tự động tô:
- **Vùng vàng**: từ đường MA dài hạn (MA150) tới MA150 + 5% — vùng được coi
  là "gần hỗ trợ, có thể xem xét mua".
- **Vùng tím**: từ MA150 - 5% tới MA150 — vùng "đã gãy xu hướng, nên xem xét
  thoát/tránh mua".

Đây là **công thức ước lượng đơn giản**, không phải khuyến nghị đầu tư —
bạn nên coi là điểm khởi đầu để tự điều chỉnh theo kinh nghiệm.

### Dùng Pine Script trên TradingView (tùy chọn)

Nếu muốn xem vùng màu tương tự ngay trên TradingView.com (với đầy đủ công
cụ vẽ, chỉ báo khác...):

1. Mở `pinescript/vung-mua-vung-thoat.pine` bằng Notepad, copy toàn bộ nội dung.
2. Vào TradingView.com, mở biểu đồ mã cần xem (ví dụ tìm "TSE:5019").
3. Ở thanh dưới chart, bấm **"Pine Editor"**.
4. Xoá nội dung mặc định, dán nội dung file vào, bấm **"Add to chart"**.
5. Vùng vàng/tím + bảng thông tin sẽ hiện trên chart. Có thể chỉnh các
   thông số (MA ngắn/dài, % vùng mua/thoát) ngay trong giao diện TradingView.

## Cấu trúc file

```
stockscreener/
├── app.py             # ⭐ CHẠY FILE NÀY — vừa là web vừa lấy dữ liệu Yahoo Finance
├── index_standalone.html  # Bản gộp HTML (xem offline, dữ liệu mẫu)
├── index.html         # Trang web (bản tách file, dùng khi chỉnh sửa)
├── app.js             # Logic chính: render bảng, biểu đồ nến, vùng màu, lịch sử, gọi AI
├── ai-prompts.js      # Prompt mẫu cho 6 phương pháp phân tích AI
├── methods.js         # Công thức của 6 phương pháp lọc
├── data.js            # Dữ liệu mẫu cổ phiếu + cấu hình kết nối API
├── sectors-data.js    # Dữ liệu mẫu cho Heatmap ngành (33 ngành TSE)
├── heatmap.js         # Logic vẽ Heatmap + chuyển tab
├── pinescript/
│   └── vung-mua-vung-thoat.pine  # Indicator vẽ vùng mua/thoát trên TradingView
└── backend/
    └── server.py       # (Tham khảo) backend tách riêng — app.py đã gộp sẵn
```

> Khi chỉnh sửa `index.html`/`app.js`/`methods.js`/`data.js`/`sectors-data.js`/`heatmap.js`,
> cần ghép lại vào `app.py` để thay đổi có hiệu lực khi chạy `python app.py`
> (cần người biết lập trình hỗ trợ bước ghép này).

---

## 🔧 Nhật ký cập nhật engine (accuracy improvements)

So với bản gốc, 6 phương pháp lọc trong `methods.js` (và bản nhúng sẵn trong
`app.py`, `index_standalone.html`) đã được nâng cấp:

- **Pivot đảo chiều theo ATR** (`atrZigzagPivots`) thay cho cửa sổ N-phiên cố
  định — thích ứng theo biến động riêng từng mã, dùng chung cho Dow/SMC/2 đáy.
- **Xác nhận volume cho mọi breakout** (`confirmVolumeBreakout`,
  `volumeNotDeclining`) — tránh tín hiệu breakout giả.
- **Wyckoff**: viết lại đúng chuỗi Selling Climax → Automatic Rally → Spring
  → Sign of Strength (thay vì chỉ "đi ngang + volume tăng").
- **SMC**: viết lại thành Liquidity Sweep → Break of Structure, có cơ chế
  huỷ tín hiệu (invalidation) nếu giá thủng sâu trước khi breakout; quét 3
  đáy gần nhất, chọn ứng viên hợp lệ tốt nhất.
- **Double Bottom**: thêm điều kiện volume dry-up ở đáy 2 + breakout neckline
  phải có volume xác nhận + tính mục tiêu giá (measured move).
- **Ichimoku**: sửa dùng High/Low thay vì chỉ Close khi tính Tenkan/Kijun/
  Senkou Span (đúng công thức chuẩn hơn).
- Sửa 2 lỗi giao diện: "Canvas is already in use" (chart bị trùng ID khi
  chuyển mã liên tục) và "Cannot read properties of null (reading 'x')"
  (lệch chỉ số ngày khi vẽ đường MA/Kijun/Tenkan trên biểu đồ).

Đã test: chạy toàn bộ 6 phương pháp trên 307 mã trong watchlist (122 JP + 99
US + 86 VN) bằng dữ liệu giả lập — 1842 lượt kiểm tra, 0 lỗi.
