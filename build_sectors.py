# -*- coding: utf-8 -*-
"""
build_sectors.py
=================
Script CHẠY NỀN (không phải web server) — tải TOÀN BỘ danh sách mã
niêm yết trên Tokyo Stock Exchange (~3.900 mã, Prime + Standard + Growth)
từ file chính thức của JPX, sau đó lấy giá + vốn hóa từng mã từ Yahoo
Finance, và tính % thay đổi mỗi ngành 33-ngành-chuẩn TSE theo trọng số
vốn hóa thị trường — gần giống cách Moomoo / Bloomberg tính chỉ số ngành.

★ VÌ SAO CẦN FILE NÀY (đọc trước khi chạy):
    yfinance không có API "liệt kê toàn bộ mã theo ngành", nên không thể
    tính real-time mỗi khi mở trang web — phải tải trước 1 lần, lưu kết
    quả ra file JSON, rồi app.py chỉ đọc file đó (nhanh tức thì).

★ THỜI GIAN CHẠY:
    ~3.900 mã × ~1 giây/mã (gọi Yahoo Finance) ≈ 1-2 tiếng.
    Có thể chạy qua đêm, hoặc đặt lịch tự động (xem cuối file).

★ CÁCH CHẠY THỦ CÔNG (1 lần để test):
    pip install pandas openpyxl xlrd yfinance requests --break-system-packages
    python build_sectors.py

    Sau khi chạy xong sẽ có file sectors_cache.json trong cùng thư mục.
    app.py sẽ tự đọc file này khi có (xem phần đã sửa trong app.py).

★ CÁCH ĐẶT LỊCH TỰ ĐỘNG (chạy mỗi ngày, ví dụ 6:00 sáng):

    Windows (Task Scheduler):
      1. Mở "Task Scheduler" → "Create Basic Task"
      2. Trigger: Daily, 6:00 AM
      3. Action: Start a program
         Program: python
         Arguments: build_sectors.py
         Start in: (đường dẫn tới thư mục stockscreener)

    Mac/Linux (cron):
      crontab -e
      0 6 * * * cd /path/to/stockscreener && python3 build_sectors.py
"""

import json
import time
import sys
from datetime import datetime
from pathlib import Path

try:
    import pandas as pd
except ImportError:
    print("❌ Thiếu thư viện pandas. Chạy: pip install pandas --break-system-packages")
    sys.exit(1)

try:
    import requests
except ImportError:
    print("❌ Thiếu thư viện requests. Chạy: pip install requests --break-system-packages")
    sys.exit(1)

try:
    import yfinance as yf
except ImportError:
    print("❌ Thiếu thư viện yfinance. Chạy: pip install yfinance --break-system-packages")
    sys.exit(1)


# ----------------------------------------------------------------------
# CẤU HÌNH
# ----------------------------------------------------------------------

# File danh sách mã chính thức của JPX, cập nhật hàng tháng (~9h sáng,
# ngày làm việc thứ 3 mỗi tháng). Nếu URL này hỏng trong tương lai, vào
# https://www.jpx.co.jp/english/markets/statistics-equities/misc/01.html
# để lấy link mới (tìm "List of TSE-listed Issues").
JPX_LIST_URL = "https://www.jpx.co.jp/english/markets/statistics-equities/misc/tvdivq0000001vg2-att/data_e.xls"

OUTPUT_FILE = Path(__file__).parent / "sectors_cache.json"

# Giới hạn an toàn: nếu set MAX_STOCKS, chỉ lấy N mã vốn hóa lớn nhất mỗi
# ngành (để test nhanh thay vì chờ 1-2 tiếng). Để None = lấy TẤT CẢ.
MAX_STOCKS_PER_SECTOR = None   # ví dụ: 50 để test nhanh, None = full

# Tạm dừng giữa các lần gọi Yahoo Finance để tránh bị chặn (giây)
REQUEST_DELAY = 0.15

# Map tên ngành tiếng Anh (trong file JPX) -> tên tiếng Việt dùng trong app
# (phải khớp CHÍNH XÁC với tên trong sectors-data.js / app.py để heatmap
# hiển thị đúng nhãn ngành đã có sẵn trên giao diện)
SECTOR_EN_TO_VI = {
    # JPX dùng "and" viết đầy đủ trong file thật (đã xác nhận từ log chạy
    # thực tế), nhưng giữ cả biến thể "&" để phòng tháng khác JPX đổi lại.
    "Fishery, Agriculture and Forestry": "Nông - Lâm nghiệp",
    "Fishery, Agriculture & Forestry": "Nông - Lâm nghiệp",
    "Mining": "Khai khoáng",
    "Construction": "Xây dựng",
    "Foods": "Thực phẩm",
    "Textiles and Apparels": "Dệt may",
    "Textiles & Apparels": "Dệt may",
    "Pulp and Paper": "Bột giấy - Giấy",
    "Pulp & Paper": "Bột giấy - Giấy",
    "Chemicals": "Hóa chất",
    "Pharmaceutical": "Dược phẩm",
    "Oil and Coal Products": "Năng lượng",
    "Oil & Coal Products": "Năng lượng",
    "Rubber Products": "Cao su",
    "Glass and Ceramics Products": "Thủy tinh - Vật liệu xây dựng",
    "Glass & Ceramics Products": "Thủy tinh - Vật liệu xây dựng",
    "Iron and Steel": "Thép",
    "Iron & Steel": "Thép",
    "Nonferrous Metals": "Kim loại màu",
    "Metal Products": "Sản phẩm kim loại",
    "Machinery": "Máy móc",
    "Electric Appliances": "Điện - Điện tử",
    "Transportation Equipment": "Thiết bị vận tải",
    "Precision Instruments": "Thiết bị chính xác",
    "Other Products": "Sản phẩm khác",
    "Electric Power and Gas": "Điện - Gas",
    "Electric Power & Gas": "Điện - Gas",
    "Land Transportation": "Vận tải đường bộ",
    "Marine Transportation": "Vận tải biển",
    "Air Transportation": "Vận tải hàng không",
    "Warehousing and Harbor Transportation Service": "Kho bãi - Vận tải liên quan",
    "Warehousing & Harbor Transportation Services": "Kho bãi - Vận tải liên quan",
    "Information and Communication": "CNTT - Viễn thông",
    "Information & Communication": "CNTT - Viễn thông",
    "Wholesale Trade": "Bán buôn",
    "Retail Trade": "Bán lẻ",
    "Banks": "Ngân hàng",
    "Securities and Commodities Futures": "Chứng khoán",
    "Insurance": "Bảo hiểm",
    "Other Financing Business": "Tài chính khác",
    "Real Estate": "Bất động sản",
    "Services": "Dịch vụ",
}

# Tên tiếng Nhật tương ứng (để hiển thị giống Moomoo/TSE gốc)
SECTOR_VI_TO_JP = {
    "Nông - Lâm nghiệp": "農林業", "Khai khoáng": "鉱業",
    "Xây dựng": "建設業", "Thực phẩm": "食料品",
    "Dệt may": "繊維製品", "Bột giấy - Giấy": "パルプ・紙",
    "Hóa chất": "化学", "Dược phẩm": "医薬品",
    "Năng lượng": "石油・石炭製品", "Cao su": "ゴム製品",
    "Thủy tinh - Vật liệu xây dựng": "ガラス・土石製品",
    "Thép": "鉄鋼", "Kim loại màu": "非鉄金属",
    "Sản phẩm kim loại": "金属製品", "Máy móc": "機械",
    "Điện - Điện tử": "電気機器", "Thiết bị vận tải": "輸送用機器",
    "Thiết bị chính xác": "精密機器", "Sản phẩm khác": "その他製品",
    "Điện - Gas": "電気・ガス業", "Vận tải đường bộ": "陸運業",
    "Vận tải biển": "海運業", "Vận tải hàng không": "空運業",
    "Kho bãi - Vận tải liên quan": "倉庫・運輸関連業",
    "CNTT - Viễn thông": "情報・通信業", "Bán buôn": "卸売業",
    "Bán lẻ": "小売業", "Ngân hàng": "銀行業",
    "Chứng khoán": "証券業", "Bảo hiểm": "保険業",
    "Tài chính khác": "その他金融業", "Bất động sản": "不動産業",
    "Dịch vụ": "サービス業",
}


# ----------------------------------------------------------------------
# BƯỚC 1 — Tải danh sách mã từ JPX
# ----------------------------------------------------------------------

def download_jpx_list() -> pd.DataFrame:
    """Tải file Excel chính thức của JPX và parse ra DataFrame.

    Trả về DataFrame với các cột chuẩn hoá: code, name, sector_en
    """
    print(f"[1/4] Đang tải danh sách mã từ JPX: {JPX_LIST_URL}")
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    resp = requests.get(JPX_LIST_URL, headers=headers, timeout=60)
    resp.raise_for_status()

    tmp_path = Path(__file__).parent / "_jpx_raw.xls"
    tmp_path.write_bytes(resp.content)
    print(f"      Đã tải xong ({len(resp.content) / 1024:.0f} KB)")

    df = None
    for engine in ("xlrd", "openpyxl"):
        try:
            df = pd.read_excel(tmp_path, engine=engine)
            break
        except Exception as e:
            print(f"      Thử engine {engine} thất bại: {e}")
    if df is None:
        raise RuntimeError("Không đọc được file JPX bằng cả xlrd lẫn openpyxl.")

    tmp_path.unlink(missing_ok=True)

    # In rõ tên cột thật để dễ debug nếu JPX đổi cấu trúc trong tương lai
    print(f"      Cột thật trong file: {list(df.columns)}")

    # Chuẩn hoá tên cột về chữ thường, loại khoảng trắng để so khớp an toàn
    df.columns = [str(c).strip() for c in df.columns]
    col_lower = {c: c.lower() for c in df.columns}

    def find_col(*, must_have: list[str], must_not_have: list[str] = None) -> str | None:
        """Tìm CHÍNH XÁC 1 cột chứa tất cả từ khoá trong must_have và
        không chứa từ khoá nào trong must_not_have. Trả về None nếu
        tìm thấy 0 hoặc nhiều hơn 1 cột khớp (tránh nhầm lẫn im lặng)."""
        must_not_have = must_not_have or []
        matches = [
            c for c, low in col_lower.items()
            if all(kw in low for kw in must_have)
            and not any(kw in low for kw in must_not_have)
        ]
        return matches[0] if len(matches) == 1 else None

    code_col   = (find_col(must_have=["local", "code"])
                  or find_col(must_have=["code"], must_not_have=["sector", "scale", "size", "market"])
                  or find_col(must_have=["code"]))
    name_col   = (find_col(must_have=["name", "english"])
                  or find_col(must_have=["company", "name"])
                  or find_col(must_have=["name"], must_not_have=["sector", "market", "scale"]))
    # Cột tên NGÀNH dạng CHỮ (vd "Banks", "Foods") — phải loại trừ cột
    # chứa "code" để không nhầm với cột MÃ SỐ ngành (vd "Banks" vs "7050")
    sector_col = (find_col(must_have=["33", "sector"], must_not_have=["code"])
                  or find_col(must_have=["sector"], must_not_have=["code"]))

    print(f"      Đã xác định: code_col={code_col!r}, name_col={name_col!r}, sector_col={sector_col!r}")

    missing_cols = [n for n, v in [("code", code_col), ("name", name_col), ("sector_en", sector_col)] if v is None]
    if missing_cols:
        print(f"      ⚠ Không tự xác định được cột: {missing_cols}")
        print(f"      Toàn bộ cột có trong file: {list(df.columns)}")
        print("      Vui lòng báo lại danh sách cột trên cho người hỗ trợ để sửa code.")
        raise RuntimeError(f"File JPX thiếu cột bắt buộc (không tự nhận diện được): {missing_cols}")

    out = pd.DataFrame({
        "code": df[code_col],
        "name": df[name_col],
        "sector_en": df[sector_col],
    })

    out = out.dropna(subset=["code", "sector_en"])
    out["code"] = out["code"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    out["sector_en"] = out["sector_en"].astype(str).str.strip()
    out = out[out["code"].str.match(r"^\d{4}$")]  # chỉ giữ mã 4 chữ số hợp lệ

    # Loại các dòng mà sector_en trông như mã số (lỗi map nhầm cột code-ngành)
    out = out[~out["sector_en"].str.match(r"^\d+$")]

    print(f"      Đã parse {len(out)} mã hợp lệ từ file JPX")
    if len(out) > 0:
        sample_sectors = out["sector_en"].unique()[:5]
        print(f"      Ví dụ tên ngành đọc được: {list(sample_sectors)}")

    return out


# ----------------------------------------------------------------------
# BƯỚC 2 — Map sang ticker Yahoo Finance + nhóm theo ngành VI
# ----------------------------------------------------------------------

def build_ticker_groups(df: pd.DataFrame) -> dict:
    """Trả về dict: sector_vi -> list of {code, ticker, name}"""
    groups: dict[str, list[dict]] = {}
    unmapped_sectors = set()

    for _, row in df.iterrows():
        sector_en = str(row["sector_en"]).strip()
        sector_vi = SECTOR_EN_TO_VI.get(sector_en)
        if sector_vi is None:
            unmapped_sectors.add(sector_en)
            continue

        code = row["code"]
        ticker = f"{code}.T"
        name = str(row["name"]).strip()

        groups.setdefault(sector_vi, []).append({
            "code": code, "ticker": ticker, "name": name,
        })

    if unmapped_sectors:
        shown = sorted(unmapped_sectors)[:15]
        print(f"      ⚠ {len(unmapped_sectors)} tên ngành không map được (bỏ qua các mã thuộc ngành này):")
        for s in shown:
            print(f"          - {s!r}")
        if len(unmapped_sectors) > 15:
            print(f"          ... và {len(unmapped_sectors) - 15} tên khác")
        print("      (Nếu danh sách trên có tên ngành quen thuộc bị viết khác đi,")
        print("       báo lại để cập nhật bảng SECTOR_EN_TO_VI trong code.)")

    total_mapped = sum(len(v) for v in groups.values())
    print(f"      Đã nhóm {total_mapped} mã vào {len(groups)} ngành hợp lệ")

    return groups


# ----------------------------------------------------------------------
# BƯỚC 3 — Lấy giá + vốn hóa từng mã, tính % thay đổi theo trọng số
# ----------------------------------------------------------------------

def fetch_change_and_cap(ticker: str) -> dict | None:
    """Trả về dict {pct, cap, close, prev_close, volume} hoặc None nếu lỗi.

    LƯU Ý QUAN TRỌNG: t.fast_info["market_cap"] của yfinance có thể trả
    về 0 hoặc sai cho các mã MỚI NIÊM YẾT (IPO gần đây) vì dữ liệu shares
    outstanding chưa được Yahoo cập nhật đầy đủ. Với các mã này, ta tự
    tính cap = giá đóng cửa × số cổ phiếu lưu hành (lấy từ t.info, chậm
    hơn fast_info nhưng đáng tin hơn cho trường hợp này).
    """
    try:
        t = yf.Ticker(ticker)
        hist = t.history(period="5d")
        if len(hist) < 2:
            return None
        close_today = float(hist["Close"].iloc[-1])
        close_prev = float(hist["Close"].iloc[-2])
        volume = float(hist["Volume"].iloc[-1]) if "Volume" in hist else 0
        if close_prev == 0:
            return None
        pct = (close_today - close_prev) / close_prev * 100

        cap = 0.0
        try:
            cap = float(t.fast_info.get("market_cap") or 0)
        except Exception:
            pass

        # Fallback: fast_info không có cap (thường do mới IPO) — tự tính
        # từ shares outstanding trong t.info (chậm hơn nhưng đáng tin hơn)
        if cap <= 0:
            try:
                shares = t.info.get("sharesOutstanding") or 0
                if shares > 0:
                    cap = close_today * shares
            except Exception:
                pass

        return {
            "pct": pct, "cap": cap,
            "close": close_today, "prev_close": close_prev,
            "volume": volume,
        }
    except Exception:
        return None


def compute_sector_data(groups: dict) -> list[dict]:
    """Lấy giá cho từng mã trong từng ngành, tính % trung bình theo vốn hóa.

    Cũng giữ lại chi tiết TOP 25 mã vốn hóa lớn nhất mỗi ngành (để bảng
    "click vào ngành → danh sách cổ phiếu" trên web hiển thị đúng những
    mã đã thực sự đóng góp vào % ngành, thay vì watchlist riêng biệt
    không khớp với con số tổng).
    """
    result = []
    total_sectors = len(groups)
    TOP_N_DETAIL = 25  # số mã chi tiết lưu lại mỗi ngành (vốn hóa lớn nhất)

    for i, (sector_vi, stocks) in enumerate(groups.items(), 1):
        print(f"[3/4] Ngành {i}/{total_sectors}: {sector_vi} ({len(stocks)} mã)")

        rows = []  # list of dict {code, name, pct, cap, close, prev_close, volume}
        for j, stock in enumerate(stocks, 1):
            r = fetch_change_and_cap(stock["ticker"])
            if r is not None:
                rows.append({
                    "code": stock["code"],
                    "name": stock["name"],
                    **r,
                })
            if j % 20 == 0:
                print(f"        ... {j}/{len(stocks)} mã đã xử lý")
            time.sleep(REQUEST_DELAY)

        if not rows:
            print(f"        ⚠ Không lấy được dữ liệu nào cho ngành {sector_vi}, bỏ qua")
            continue

        # Cảnh báo nếu có mã không lấy được vốn hóa (sẽ bị tính trọng số
        # = 0, nghĩa là KHÔNG ảnh hưởng % ngành dù giá biến động mạnh —
        # đây là nguồn sai số dễ bị bỏ sót nhất, nên luôn in ra để biết)
        no_cap_stocks = [r for r in rows if r["cap"] <= 0]
        if no_cap_stocks:
            names = ", ".join(f"{r['code']}({r['name']})" for r in no_cap_stocks[:5])
            print(f"        ⚠ {len(no_cap_stocks)} mã KHÔNG có vốn hóa "
                  f"(bị loại khỏi tính trọng số dù giá có biến động): {names}")

        total_cap = sum(r["cap"] for r in rows)
        if total_cap > 0:
            weighted_change = sum(r["pct"] * r["cap"] for r in rows) / total_cap
        else:
            weighted_change = sum(r["pct"] for r in rows) / len(rows)

        # Top N mã theo vốn hóa (mã không có cap bị xếp cuối) — đây là
        # những mã thực sự "đóng góp" nhiều nhất vào % ngành, nên cũng
        # là những mã hợp lý nhất để hiển thị trong bảng chi tiết.
        top_stocks = sorted(rows, key=lambda r: r["cap"], reverse=True)[:TOP_N_DETAIL]

        result.append({
            "name": SECTOR_VI_TO_JP.get(sector_vi, sector_vi),
            "nameVi": sector_vi,
            "change": round(weighted_change, 2),
            "_rawCap": total_cap,
            "_stockCount": len(rows),
            "stocks": [
                {
                    "code": r["code"],
                    "name": r["name"],
                    "close": round(r["close"], 2),
                    "changePct": round(r["pct"], 2),
                    "changeAbs": round(r["close"] - r["prev_close"], 2),
                    "volume": int(r["volume"]),
                }
                for r in top_stocks
            ],
        })

        print(f"        ✓ {sector_vi}: {weighted_change:+.2f}% (từ {len(rows)}/{len(stocks)} mã, "
              f"lưu top {len(top_stocks)} mã chi tiết)")

    # Chuẩn hoá weight (kích thước ô heatmap) về thang 1-10
    max_cap = max((r["_rawCap"] for r in result), default=0)
    for r in result:
        if max_cap > 0 and r["_rawCap"] > 0:
            r["weight"] = max(1, round(r["_rawCap"] / max_cap * 10))
        else:
            r["weight"] = max(1, min(10, r["_stockCount"]))
        del r["_rawCap"]
        del r["_stockCount"]

    result.sort(key=lambda x: x["weight"], reverse=True)
    return result


# ----------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------

def main():
    start = time.time()
    print("=" * 60)
    print("  BUILD SECTORS — tính % ngành TSE từ TOÀN BỘ mã niêm yết")
    print("=" * 60)

    df = download_jpx_list()
    groups = build_ticker_groups(df)

    if MAX_STOCKS_PER_SECTOR:
        print(f"      (chế độ test: giới hạn {MAX_STOCKS_PER_SECTOR} mã/ngành)")
        for sector_vi in groups:
            groups[sector_vi] = groups[sector_vi][:MAX_STOCKS_PER_SECTOR]

    total_stocks = sum(len(v) for v in groups.values())
    print(f"[2/4] Tổng cộng {total_stocks} mã trong {len(groups)} ngành sẽ được xử lý")
    est_minutes = total_stocks * (REQUEST_DELAY + 0.5) / 60
    print(f"      Ước tính thời gian chạy: ~{est_minutes:.0f} phút\n")

    sector_data = compute_sector_data(groups)

    print(f"\n[4/4] Đang lưu kết quả vào {OUTPUT_FILE}")
    output = {
        "generated_at": datetime.now().isoformat(),
        "total_stocks_processed": total_stocks,
        "sectors": sector_data,
    }
    OUTPUT_FILE.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    elapsed = time.time() - start
    print(f"\n✅ HOÀN TẤT trong {elapsed/60:.1f} phút.")
    print(f"   {len(sector_data)} ngành đã được tính, lưu tại: {OUTPUT_FILE}")
    print(f"   Khởi động lại app.py (hoặc để app.py tự đọc file mới) để áp dụng.")


if __name__ == "__main__":
    main()
