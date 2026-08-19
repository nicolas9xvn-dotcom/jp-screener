"""
backend/server.py
------------------
Backend nhỏ (Flask) lấy dữ liệu thật từ Yahoo Finance qua thư viện yfinance,
và trả về cho trang web (index.html) ở định dạng mà data.js đang mong đợi:

    [
      {
        "code": "5019",
        "name": "Idemitsu Kosan Co., Ltd.",
        "sector": "Năng lượng",
        "history": [
          {"date": "2026-01-02", "close": 1310.5, "volume": 512300},
          ...
        ]
      },
      ...
    ]

CÀI ĐẶT:
    pip install flask flask-cors yfinance pandas

CHẠY:
    python server.py
    -> server chạy ở http://localhost:5000

NỐI VỚI FRONTEND:
    Trong file data.js, thay hàm loadStockData() bằng:

        async function loadStockData() {
          const res = await fetch('http://localhost:5000/api/stocks');
          return await res.json();
        }

LƯU Ý:
    - Yahoo Finance không có API chính thức công khai; yfinance dùng API
      "không chính thức" có thể đôi khi bị giới hạn (rate limit) hoặc
      thay đổi mà không báo trước. Với hệ thống dùng lâu dài/production,
      nên cân nhắc nhà cung cấp dữ liệu trả phí có hợp đồng rõ ràng
      (ví dụ: TradingView, Refinitiv, hoặc J-Quants của JPX cho thị trường Nhật).
    - Mỗi lần gọi /api/stocks sẽ tải lại toàn bộ danh sách — với danh sách
      lớn, nên thêm cơ chế cache (ví dụ lưu kết quả vào file/DB và refresh
      định kỳ, thay vì gọi Yahoo Finance mỗi lần người dùng bấm nút).
"""

from flask import Flask, jsonify
from flask_cors import CORS
import yfinance as yf
import pandas as pd

app = Flask(__name__)
CORS(app)  # cho phép trang web (chạy ở domain/port khác) gọi được API này


# ----------------------------------------------------------------------
# Danh sách mã cổ phiếu theo dõi — sửa/thêm tuỳ ý
# Định dạng Yahoo Finance cho sàn Tokyo: "<mã>.T"
# ----------------------------------------------------------------------
WATCHLIST = [
    {"code": "7261", "ticker": "7261.T", "name": "Mazda Motor Corporation", "sector": "Hàng tiêu dùng không thiết yếu"},
    {"code": "8593", "ticker": "8593.T", "name": "Mitsubishi HC Capital Inc.", "sector": "Tài chính"},
    {"code": "5019", "ticker": "5019.T", "name": "Idemitsu Kosan Co., Ltd.", "sector": "Năng lượng"},
    {"code": "8604", "ticker": "8604.T", "name": "Nomura Holdings, Inc.", "sector": "Tài chính"},
    {"code": "7267", "ticker": "7267.T", "name": "Honda Motor Co., Ltd.", "sector": "Hàng tiêu dùng không thiết yếu"},
    {"code": "8801", "ticker": "8801.T", "name": "Mitsui Fudosan Co., Ltd.", "sector": "Bất động sản"},
    {"code": "8750", "ticker": "8750.T", "name": "Daiichi Life Group, Inc.", "sector": "Tài chính"},
    {"code": "7733", "ticker": "7733.T", "name": "Olympus Corporation", "sector": "Chăm sóc sức khỏe"},
    {"code": "6902", "ticker": "6902.T", "name": "DENSO Corporation", "sector": "Hàng tiêu dùng không thiết yếu"},
    {"code": "3382", "ticker": "3382.T", "name": "Seven & i Holdings Co., Ltd.", "sector": "Hàng tiêu dùng thiết yếu"},
    {"code": "4503", "ticker": "4503.T", "name": "Astellas Pharma Inc.", "sector": "Chăm sóc sức khỏe"},
    {"code": "7270", "ticker": "7270.T", "name": "Subaru Corporation", "sector": "Hàng tiêu dùng không thiết yếu"},
    {"code": "5108", "ticker": "5108.T", "name": "Bridgestone Corporation", "sector": "Công nghiệp"},
    {"code": "1605", "ticker": "1605.T", "name": "Inpex Corporation", "sector": "Năng lượng"},
    {"code": "9983", "ticker": "9983.T", "name": "Fast Retailing Co., Ltd.", "sector": "Công nghệ"},
]


def fetch_history(ticker: str, period: str = "1y"):
    """Lấy lịch sử giá OHLC + khối lượng, trả về danh sách dict.

    Dùng yf.Ticker(...).history(...) để tránh vấn đề MultiIndex columns
    của yf.download() trên các phiên bản yfinance mới.
    """
    t = yf.Ticker(ticker)
    df = t.history(period=period, interval="1d")
    if df.empty:
        return []

    df = df.reset_index()
    date_col = "Date" if "Date" in df.columns else "Datetime"

    records = []
    for _, row in df.iterrows():
        date_val = row[date_col]
        if not hasattr(date_val, "strftime"):
            date_val = pd.Timestamp(date_val)

        records.append({
            "date": date_val.strftime("%Y-%m-%d"),
            "open": round(float(row["Open"]), 2),
            "high": round(float(row["High"]), 2),
            "low": round(float(row["Low"]), 2),
            "close": round(float(row["Close"]), 2),
            "volume": int(row["Volume"]),
        })
    return records


@app.route("/api/stocks")
def get_stocks():
    """Trả về toàn bộ watchlist kèm dữ liệu lịch sử — định dạng cho data.js"""
    result = []
    for stock in WATCHLIST:
        try:
            history = fetch_history(stock["ticker"])
            if not history:
                continue
            result.append({
                "code": stock["code"],
                "name": stock["name"],
                "sector": stock["sector"],
                "history": history,
            })
        except Exception as e:
            print(f"Bỏ qua {stock['ticker']}: {e}")

    return jsonify(result)


@app.route("/api/stocks/<ticker_code>")
def get_single_stock(ticker_code: str):
    """Trả về dữ liệu chi tiết cho 1 mã, ví dụ /api/stocks/5019"""
    stock = next((s for s in WATCHLIST if s["code"] == ticker_code), None)
    if not stock:
        return jsonify({"error": "Không tìm thấy mã"}), 404

    history = fetch_history(stock["ticker"])
    return jsonify({
        "code": stock["code"],
        "name": stock["name"],
        "sector": stock["sector"],
        "history": history,
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)
