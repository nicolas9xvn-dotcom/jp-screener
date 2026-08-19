# Hướng dẫn: % ngành theo TOÀN BỘ thị trường TSE (~3.900 mã)

## Vấn đề được giải quyết

Trước đây, % thay đổi mỗi ngành trên Heatmap được tính từ watchlist
~120 mã có sẵn trong `app.py` — không khớp với Moomoo vì Moomoo tính
trên toàn bộ thị trường thật.

`build_sectors.py` giải quyết việc này: tải **toàn bộ danh sách mã
niêm yết trên TSE** từ file chính thức của JPX (Japan Exchange Group),
lấy giá + vốn hóa từng mã, rồi tính % mỗi ngành theo trọng số vốn hóa
— sát với cách Moomoo/Bloomberg tính nhất có thể với dữ liệu miễn phí.

## Cách chạy (1 lần để test)

```bash
cd stockscreener
pip install pandas openpyxl xlrd yfinance requests --break-system-packages
python build_sectors.py
```

Script sẽ in tiến trình ra màn hình, ví dụ:

```
[1/4] Đang tải danh sách mã từ JPX: ...
      Đã tải xong (450 KB)
      Đã parse 3897 mã từ file JPX
[2/4] Tổng cộng 3897 mã trong 33 ngành sẽ được xử lý
      Ước tính thời gian chạy: ~75 phút

[3/4] Ngành 1/33: Điện - Điện tử (245 mã)
        ... 20/245 mã đã xử lý
        ... 40/245 mã đã xử lý
        ...
        ✓ Điện - Điện tử: +1.85% (từ 240/245 mã)
...
[4/4] Đang lưu kết quả vào sectors_cache.json

✅ HOÀN TẤT trong 78.3 phút.
```

Khi chạy xong, file **`sectors_cache.json`** sẽ xuất hiện trong thư mục
— `app.py` tự động phát hiện và dùng file này (không cần sửa gì thêm).
Mở lại tab Heatmap trong trình duyệt để thấy số liệu mới.

## Đặt lịch tự động chạy mỗi ngày

Vì chạy mất 1-2 tiếng, **không nên chạy lúc đang dùng app** — nên đặt
lịch chạy vào ban đêm hoặc sáng sớm trước giờ mở cửa.

### Windows — Task Scheduler

1. Mở **Task Scheduler** (gõ "Task Scheduler" vào ô Tìm kiếm Windows)
2. Bấm **Create Basic Task** (góc phải)
3. Đặt tên: `Cap nhat heatmap nganh TSE`
4. Trigger: chọn **Daily**, giờ chạy ví dụ `06:00 AM`
5. Action: chọn **Start a program**
   - Program/script: `python`
   - Add arguments: `build_sectors.py`
   - Start in: đường dẫn đầy đủ tới thư mục `stockscreener`
     (ví dụ `C:\Users\Admin\Downloads\stockscreener`)
6. Bấm **Finish**

### Mac/Linux — cron

```bash
crontab -e
```

Thêm dòng (chạy 6:00 sáng mỗi ngày):

```
0 6 * * * cd /đường/dẫn/tới/stockscreener && python3 build_sectors.py >> build_sectors.log 2>&1
```

## Lưu ý quan trọng

- **Lần chạy đầu** mất 1-2 tiếng vì phải gọi Yahoo Finance cho ~3.900 mã.
  Đây là giới hạn của việc dùng dữ liệu miễn phí — không có cách rút ngắn
  đáng kể nếu không trả phí cho nhà cung cấp dữ liệu khác.
- Nếu thấy quá lâu, có thể giảm độ chính xác đổi lấy tốc độ: mở
  `build_sectors.py`, sửa dòng `MAX_STOCKS_PER_SECTOR = None` thành
  `MAX_STOCKS_PER_SECTOR = 50` (chỉ lấy 50 mã vốn hóa lớn nhất/ngành,
  nhanh hơn nhiều, vẫn khá sát vì mã lớn quyết định phần lớn % ngành).
- Nếu chưa chạy `build_sectors.py` lần nào, `app.py` tự động dùng cách
  tính cũ (watchlist ~120 mã) — không lỗi, chỉ kém chính xác hơn.
- File JPX gốc cập nhật **hàng tháng** (đầu tháng), nên không cần chạy
  `build_sectors.py` quá thường xuyên để lấy danh sách mã mới — nhưng
  vẫn nên chạy **mỗi ngày** để cập nhật % thay đổi giá (giá đổi mỗi ngày,
  danh sách mã/ngành thì gần như cố định).

---

# Mỹ (NASDAQ/NYSE/AMEX) — build_sectors_us.py

## Cách chạy

```bash
cd stockscreener
pip install pandas requests --break-system-packages
python build_sectors_us.py
```

Dùng API công khai của NASDAQ (`api.nasdaq.com/api/screener/stocks`),
tải toàn bộ mã 3 sàn (NASDAQ + NYSE + AMEX, khoảng 6.000-8.000 mã),
nhóm theo **11 GICS sector chuẩn**. Vì NASDAQ API đã có sẵn % thay đổi
trong ngày (không cần gọi lại Yahoo Finance từng mã), script chạy
**nhanh hơn nhiều** so với bản Nhật — thường chỉ vài phút.

Kết quả lưu vào `sectors_cache_us.json`. `app.py` tự đọc file này khi
`market=us` (không cần sửa gì thêm).

## Lưu ý

- 11 GICS sector khớp đúng tên đã dùng sẵn trong watchlist cũ của
  `app.py`, không cần map đổi tên.
- Một số mã có ký tự đặc biệt (`.`, `^`, khoảng trắng — thường là
  warrant, preferred shares) bị lọc bỏ để tránh nhiễu dữ liệu.

---

# Việt Nam (HOSE/HNX/UPCOM) — build_sectors_vn.py

## Cách chạy

```bash
cd stockscreener
pip install vnstock pandas --break-system-packages
python build_sectors_vn.py
```

Dùng thư viện mã nguồn mở `vnstock` (lấy dữ liệu từ API các công ty
chứng khoán lớn như SSI/TCBS/VCI), tải toàn bộ ~1.700+ mã trên cả 3
sàn HOSE/HNX/UPCOM kèm ngành theo chuẩn ICB. Vì vnstock lấy dữ liệu
hàng loạt (không cần gọi từng mã một như yfinance), script này chạy
**nhanh nhất trong 3 sàn** — thường chỉ 5-15 phút.

Kết quả lưu vào `sectors_cache_vn.json`. `app.py` tự đọc file này khi
`market=vn`.

## Lưu ý

- vnstock dùng 18 ngành ICB chi tiết (Ngân hàng, Dịch vụ tài chính,
  Bảo hiểm, Bất động sản...) — script tự gộp lại thành 12 nhóm ngành
  app đang hiển thị (xem bảng `INDUSTRY_TO_APP_SECTOR` trong code nếu
  muốn điều chỉnh cách gộp).
- Nếu lần đầu chạy báo lỗi thiếu cột (`symbol`/`industry`), vnstock có
  thể đã đổi tên cột giữa các phiên bản — báo lại danh sách cột mà
  script in ra để được hỗ trợ cập nhật.

---

# Đặt lịch tự động cho cả 3 sàn

Có thể đặt 3 task riêng (Windows Task Scheduler) chạy nối tiếp nhau,
ví dụ lúc 5:00, 5:30, 5:45 sáng — hoặc gộp vào 1 file `.bat`:

```bat
@echo off
cd /d C:\duong-dan-toi\stockscreener
python build_sectors.py
python build_sectors_us.py
python build_sectors_vn.py
```

Rồi đặt Task Scheduler chạy file `.bat` này 1 lần/ngày. Tổng thời gian
chạy cả 3 sàn ước tính khoảng 1.5-2.5 tiếng (chủ yếu do bản Nhật).

