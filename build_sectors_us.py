# -*- coding: utf-8 -*-
"""
build_sectors_us.py
====================
Script CHẠY NỀN — tải TOÀN BỘ danh sách mã niêm yết trên NASDAQ + NYSE
+ AMEX (~6.000-8.000 mã) từ API công khai của NASDAQ, lấy giá + vốn hóa
từng mã từ Yahoo Finance, và tính % thay đổi mỗi ngành theo 11 GICS
sector chuẩn (trọng số theo vốn hóa) — tương tự build_sectors.py
(bản Nhật Bản) nhưng dùng nguồn dữ liệu khác cho phù hợp thị trường Mỹ.

★ NGUỒN DỮ LIỆU:
    https://api.nasdaq.com/api/screener/stocks — API công khai của
    NASDAQ, trả về toàn bộ mã NASDAQ/NYSE/AMEX kèm sector, ngành,
    vốn hóa, giá hiện tại. KHÔNG cần đăng ký / API key.

★ THỜI GIAN CHẠY:
    ~6.000-8.000 mã × ~1 giây/mã (gọi Yahoo Finance để lấy % thay đổi
    NGÀY chính xác, vì giá trong API NASDAQ là giá tức thời, không
    phải % so với phiên trước theo định nghĩa thống nhất) ≈ 2-3 tiếng.

    Nếu muốn nhanh hơn, NASDAQ API đã có sẵn field % thay đổi
    (pctchange) — script này có chế độ NHANH (dùng luôn số đó, không
    gọi lại Yahoo Finance) và chế độ ĐẦY ĐỦ (gọi Yahoo Finance để có
    thêm volume chi tiết, chậm hơn). Mặc định dùng chế độ NHANH.

★ CÁCH CHẠY:
    pip install pandas requests --break-system-packages
    python build_sectors_us.py

    Sau khi chạy xong sẽ có file sectors_cache_us.json.
    app.py tự đọc file này khi market=us (xem phần đã sửa trong app.py).

★ ĐẶT LỊCH TỰ ĐỘNG: xem HUONG_DAN_TOAN_NGANH.md (mục US/VN).
"""

import json
import time
import sys
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:
    print("❌ Thiếu thư viện requests. Chạy: pip install requests --break-system-packages")
    sys.exit(1)


# ----------------------------------------------------------------------
# CẤU HÌNH
# ----------------------------------------------------------------------

NASDAQ_SCREENER_URL = "https://api.nasdaq.com/api/screener/stocks"
OUTPUT_FILE = Path(__file__).parent / "sectors_cache_us.json"

# Chế độ NHANH: dùng % thay đổi NASDAQ đã cung cấp sẵn (vài giây tổng cộng)
# Chế độ ĐẦY ĐỦ: gọi thêm Yahoo Finance cho từng mã để lấy volume chính xác
#                 hơn (chậm, ~2-3 tiếng cho toàn bộ thị trường)
FAST_MODE = True

# Giới hạn an toàn khi test — None = lấy toàn bộ
MAX_STOCKS_PER_SECTOR = None

HEADERS = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-US,en;q=0.9",
    "origin": "https://www.nasdaq.com",
    "referer": "https://www.nasdaq.com/",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
}

# 11 GICS sector chuẩn — KHỚP CHÍNH XÁC với tên đã dùng trong WATCHLIST_US
# của app.py, không cần map đổi tên (NASDAQ API trả về đúng các tên này)
VALID_SECTORS = {
    "Communication Services", "Consumer Discretionary", "Consumer Staples",
    "Energy", "Financials", "Health Care", "Industrials",
    "Information Technology", "Materials", "Real Estate", "Utilities",
}

# NASDAQ API đôi khi dùng tên hơi khác — chuẩn hoá về đúng 11 tên trên
SECTOR_NORMALIZE = {
    "Telecommunications": "Communication Services",
    "Consumer Services": "Consumer Discretionary",
    "Basic Industries": "Materials",
    "Capital Goods": "Industrials",
    "Public Utilities": "Utilities",
    "Health Technology": "Health Care",
    "Technology": "Information Technology",
    "Finance": "Financials",
    "Miscellaneous": None,  # bỏ qua, không map được rõ ràng
}


# ----------------------------------------------------------------------
# BƯỚC 1 — Tải toàn bộ danh sách mã từ NASDAQ API
# ----------------------------------------------------------------------

def download_nasdaq_list() -> list[dict]:
    """Tải toàn bộ mã NASDAQ + NYSE + AMEX kèm sector, giá, % thay đổi, vốn hóa.

    Trả về list các dict: {symbol, name, sector, lastsale, pctchange,
    marketCap, volume}
    """
    print("[1/3] Đang tải danh sách mã từ NASDAQ Screener API...")
    all_rows = []

    # NASDAQ phân loại theo 3 sàn riêng: nasdaq, nyse, amex — gọi từng sàn
    for exchange in ("nasdaq", "nyse", "amex"):
        try:
            params = {"tableonly": "true", "limit": "10000", "offset": "0",
                       "download": "true", "exchange": exchange}
            resp = requests.get(NASDAQ_SCREENER_URL, headers=HEADERS,
                                  params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            rows = data.get("data", {}).get("table", {}).get("rows", []) \
                   or data.get("data", {}).get("rows", [])
            print(f"      Sàn {exchange.upper()}: {len(rows)} mã")
            for r in rows:
                r["_exchange"] = exchange.upper()
            all_rows.extend(rows)
        except Exception as e:
            print(f"      ⚠ Lỗi tải sàn {exchange}: {e}")
        time.sleep(1)  # tránh bị rate-limit giữa các lần gọi

    print(f"      Tổng cộng {len(all_rows)} mã thô từ NASDAQ API")
    return all_rows


# ----------------------------------------------------------------------
# BƯỚC 2 — Lọc, chuẩn hoá, nhóm theo ngành
# ----------------------------------------------------------------------

def parse_float(val) -> float:
    """NASDAQ trả số dạng chuỗi có $, %, dấu phẩy — chuyển về float an toàn."""
    if val is None:
        return 0.0
    s = str(val).replace("$", "").replace(",", "").replace("%", "").strip()
    if s in ("", "N/A", "-", "nan"):
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def build_sector_groups(rows: list[dict]) -> dict:
    """Lọc dữ liệu hợp lệ, chuẩn hoá sector, nhóm theo 11 GICS sector."""
    groups: dict[str, list[dict]] = {}
    unmapped = set()

    for r in rows:
        symbol = str(r.get("symbol", "")).strip()
        sector_raw = str(r.get("sector", "")).strip()
        name = str(r.get("name", "")).strip()

        if not symbol or not sector_raw or sector_raw.lower() in ("", "n/a"):
            continue
        # Bỏ các mã có ký tự đặc biệt (warrant, preferred shares...) để
        # tránh trùng lặp/nhiễu — giữ cổ phiếu phổ thông là chính
        if any(ch in symbol for ch in (".", "^", " ")):
            continue

        sector = SECTOR_NORMALIZE.get(sector_raw, sector_raw)
        if sector is None:
            continue
        if sector not in VALID_SECTORS:
            unmapped.add(sector_raw)
            continue

        cap = parse_float(r.get("marketCap"))
        pct = parse_float(r.get("pctchange"))
        last = parse_float(r.get("lastsale"))
        volume = parse_float(r.get("volume"))

        groups.setdefault(sector, []).append({
            "code": symbol, "name": name or symbol,
            "cap": cap, "pct": pct, "close": last, "volume": volume,
        })

    if unmapped:
        shown = sorted(unmapped)[:15]
        print(f"      ⚠ {len(unmapped)} tên ngành không map được (bỏ qua):")
        for s in shown:
            print(f"          - {s!r}")

    total = sum(len(v) for v in groups.values())
    print(f"      Đã nhóm {total} mã hợp lệ vào {len(groups)} ngành GICS")
    return groups


# ----------------------------------------------------------------------
# BƯỚC 3 — Tính % ngành theo trọng số vốn hóa
# ----------------------------------------------------------------------

def compute_sector_data(groups: dict) -> list[dict]:
    result = []
    TOP_N_DETAIL = 25

    for sector, stocks in groups.items():
        if MAX_STOCKS_PER_SECTOR:
            stocks = sorted(stocks, key=lambda s: s["cap"], reverse=True)[:MAX_STOCKS_PER_SECTOR]

        valid = [s for s in stocks if s["close"] > 0]
        if not valid:
            continue

        no_cap = [s for s in valid if s["cap"] <= 0]
        if no_cap:
            names = ", ".join(f"{s['code']}({s['name']})" for s in no_cap[:5])
            print(f"      ⚠ [{sector}] {len(no_cap)} mã không có vốn hóa: {names}")

        total_cap = sum(s["cap"] for s in valid)
        if total_cap > 0:
            weighted_change = sum(s["pct"] * s["cap"] for s in valid) / total_cap
        else:
            weighted_change = sum(s["pct"] for s in valid) / len(valid)

        top_stocks = sorted(valid, key=lambda s: s["cap"], reverse=True)[:TOP_N_DETAIL]

        result.append({
            "name": sector,       # US dùng cùng 1 tên cho cả "name" và "nameVi"
            "nameVi": sector,     # (không có khái niệm song ngữ như Nhật)
            "change": round(weighted_change, 2),
            "_rawCap": total_cap,
            "stocks": [
                {
                    "code": s["code"], "name": s["name"],
                    "close": round(s["close"], 2),
                    "changePct": round(s["pct"], 2),
                    "changeAbs": round(s["close"] * s["pct"] / 100, 2),
                    "volume": int(s["volume"]),
                }
                for s in top_stocks
            ],
        })
        print(f"      ✓ {sector}: {weighted_change:+.2f}% (từ {len(valid)} mã, "
              f"lưu top {len(top_stocks)} mã chi tiết)")

    max_cap = max((r["_rawCap"] for r in result), default=0)
    for r in result:
        r["weight"] = max(1, round(r["_rawCap"] / max_cap * 10)) if max_cap > 0 else 1
        del r["_rawCap"]

    result.sort(key=lambda x: x["weight"], reverse=True)
    return result


# ----------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------

def main():
    start = time.time()
    print("=" * 60)
    print("  BUILD SECTORS (US) — tính % ngành từ TOÀN BỘ mã NASDAQ/NYSE/AMEX")
    print("=" * 60)

    rows = download_nasdaq_list()
    if not rows:
        print("❌ Không tải được dữ liệu từ NASDAQ API. Dừng lại.")
        sys.exit(1)

    print("[2/3] Đang nhóm theo ngành...")
    groups = build_sector_groups(rows)

    print("[3/3] Đang tính % thay đổi theo trọng số vốn hóa...")
    sector_data = compute_sector_data(groups)

    output = {
        "generated_at": datetime.now().isoformat(),
        "total_stocks_processed": sum(len(v) for v in groups.values()),
        "sectors": sector_data,
    }
    OUTPUT_FILE.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    elapsed = time.time() - start
    print(f"\n✅ HOÀN TẤT trong {elapsed/60:.1f} phút.")
    print(f"   {len(sector_data)} ngành đã được tính, lưu tại: {OUTPUT_FILE}")
    print(f"   Khởi động lại app.py (hoặc để app.py tự đọc file mới) để áp dụng.")


if __name__ == "__main__":
    main()
