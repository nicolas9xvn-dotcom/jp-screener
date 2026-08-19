"""
app.py
------
File DUY NHẤT cần chạy. Vừa là máy chủ web (phục vụ giao diện), vừa là
backend lấy dữ liệu thật từ Yahoo Finance (qua thư viện yfinance).

CÀI ĐẶT (chạy 1 lần):
    pip install flask yfinance pandas

CHẠY:
    python app.py

Sau đó mở trình duyệt vào địa chỉ:
    http://localhost:5000

Đóng cửa sổ Terminal/Command Prompt sẽ tắt server.

LƯU Ý:
    - Yahoo Finance không có API chính thức công khai; yfinance dùng API
      "không chính thức", có thể bị giới hạn (rate limit) hoặc thay đổi
      mà không báo trước. Cho mục đích lâu dài/production, cân nhắc nhà
      cung cấp dữ liệu trả phí (TradingView, Refinitiv, J-Quants...).
    - Lần đầu gọi /api/stocks có thể mất vài giây vì phải tải dữ liệu
      cho từng mã trong WATCHLIST.
"""

from flask import Flask, jsonify, Response
import yfinance as yf
import pandas as pd
import json
import shutil
from pathlib import Path

app = Flask(__name__)


def _auto_copy_cache():
    """Tự động tìm và copy file cache từ thư mục cũ sang thư mục hiện tại.
    Chạy 1 lần khi app khởi động — người dùng không cần làm gì thêm."""
    app_dir = Path(__file__).parent
    cache_files = ["sectors_cache.json", "sectors_cache_us.json", "sectors_cache_vn.json"]

    try:
        downloads = Path.home() / "Downloads"
        # Tìm tất cả thư mục stockscreener_* sắp xếp theo thời gian mới nhất
        candidates = sorted(
            downloads.glob("stockscreener_*/stockscreener"),
            key=lambda p: p.stat().st_mtime, reverse=True
        )
        for cache_file in cache_files:
            target = app_dir / cache_file
            if target.exists():
                continue  # đã có, không cần copy
            for folder in candidates:
                src = folder / cache_file
                if src.exists() and src != target:
                    shutil.copy2(src, target)
                    print(f"[startup] Đã copy {cache_file} từ {folder.parent.name}")
                    break
    except Exception as e:
        print(f"[startup] Không copy được cache: {e}")

_auto_copy_cache()


# ----------------------------------------------------------------------
# Danh sách mã cổ phiếu theo dõi — sửa/thêm tuỳ ý.
# Định dạng Yahoo Finance cho sàn Tokyo: "<mã>.T"
# ----------------------------------------------------------------------
WATCHLIST_JP = [
    # Điện - Điện tử (電気機器)
    {"code": "6758", "ticker": "6758.T", "name": "Sony Group Corporation", "sector": "Điện - Điện tử"},
    {"code": "6861", "ticker": "6861.T", "name": "Keyence Corporation", "sector": "Điện - Điện tử"},
    {"code": "6501", "ticker": "6501.T", "name": "Hitachi, Ltd.", "sector": "Điện - Điện tử"},
    {"code": "6503", "ticker": "6503.T", "name": "Mitsubishi Electric Corporation", "sector": "Điện - Điện tử"},
    {"code": "6752", "ticker": "6752.T", "name": "Panasonic Holdings Corporation", "sector": "Điện - Điện tử"},
    {"code": "6981", "ticker": "6981.T", "name": "Murata Manufacturing Co., Ltd.", "sector": "Điện - Điện tử"},
    # Ngân hàng (銀行業)
    {"code": "8306", "ticker": "8306.T", "name": "Mitsubishi UFJ Financial Group", "sector": "Ngân hàng"},
    {"code": "8316", "ticker": "8316.T", "name": "Sumitomo Mitsui Financial Group", "sector": "Ngân hàng"},
    {"code": "8411", "ticker": "8411.T", "name": "Mizuho Financial Group", "sector": "Ngân hàng"},
    {"code": "8331", "ticker": "8331.T", "name": "Chiba Bank, Ltd.", "sector": "Ngân hàng"},
    {"code": "8354", "ticker": "8354.T", "name": "Fukuoka Financial Group", "sector": "Ngân hàng"},
    # CNTT - Viễn thông (情報・通信業)
    {"code": "9432", "ticker": "9432.T", "name": "Nippon Telegraph and Telephone", "sector": "CNTT - Viễn thông"},
    {"code": "9984", "ticker": "9984.T", "name": "SoftBank Group Corp.", "sector": "CNTT - Viễn thông"},
    {"code": "4689", "ticker": "4689.T", "name": "LY Corporation (Yahoo Japan)", "sector": "CNTT - Viễn thông"},
    {"code": "9433", "ticker": "9433.T", "name": "KDDI Corporation", "sector": "CNTT - Viễn thông"},
    {"code": "4751", "ticker": "4751.T", "name": "CyberAgent, Inc.", "sector": "CNTT - Viễn thông"},
    # Thiết bị vận tải (輸送用機器)
    {"code": "7203", "ticker": "7203.T", "name": "Toyota Motor Corporation", "sector": "Thiết bị vận tải"},
    {"code": "7267", "ticker": "7267.T", "name": "Honda Motor Co., Ltd.", "sector": "Thiết bị vận tải"},
    {"code": "7261", "ticker": "7261.T", "name": "Mazda Motor Corporation", "sector": "Thiết bị vận tải"},
    {"code": "7270", "ticker": "7270.T", "name": "Subaru Corporation", "sector": "Thiết bị vận tải"},
    {"code": "7201", "ticker": "7201.T", "name": "Nissan Motor Co., Ltd.", "sector": "Thiết bị vận tải"},
    {"code": "7269", "ticker": "7269.T", "name": "Suzuki Motor Corporation", "sector": "Thiết bị vận tải"},
    # Máy móc (機械)
    {"code": "6367", "ticker": "6367.T", "name": "Daikin Industries, Ltd.", "sector": "Máy móc"},
    {"code": "6273", "ticker": "6273.T", "name": "SMC Corporation", "sector": "Máy móc"},
    {"code": "6301", "ticker": "6301.T", "name": "Komatsu Ltd.", "sector": "Máy móc"},
    {"code": "6326", "ticker": "6326.T", "name": "Kubota Corporation", "sector": "Máy móc"},
    # Bán buôn (卸売業)
    {"code": "8001", "ticker": "8001.T", "name": "ITOCHU Corporation", "sector": "Bán buôn"},
    {"code": "8058", "ticker": "8058.T", "name": "Mitsubishi Corporation", "sector": "Bán buôn"},
    {"code": "8031", "ticker": "8031.T", "name": "Mitsui & Co., Ltd.", "sector": "Bán buôn"},
    {"code": "8053", "ticker": "8053.T", "name": "Sumitomo Corporation", "sector": "Bán buôn"},
    # Dịch vụ (サービス業)
    {"code": "4694", "ticker": "4694.T", "name": "BML Inc.", "sector": "Dịch vụ"},
    {"code": "2413", "ticker": "2413.T", "name": "M3, Inc.", "sector": "Dịch vụ"},
    {"code": "9735", "ticker": "9735.T", "name": "Secom Co., Ltd.", "sector": "Dịch vụ"},
    {"code": "6098", "ticker": "6098.T", "name": "Recruit Holdings Co., Ltd.", "sector": "Dịch vụ"},
    # Dược phẩm (医薬品)
    {"code": "4568", "ticker": "4568.T", "name": "Daiichi Sankyo Co., Ltd.", "sector": "Dược phẩm"},
    {"code": "4503", "ticker": "4503.T", "name": "Astellas Pharma Inc.", "sector": "Dược phẩm"},
    {"code": "4502", "ticker": "4502.T", "name": "Takeda Pharmaceutical Co.", "sector": "Dược phẩm"},
    {"code": "4523", "ticker": "4523.T", "name": "Eisai Co., Ltd.", "sector": "Dược phẩm"},
    # Thực phẩm (食料品)
    {"code": "2914", "ticker": "2914.T", "name": "Japan Tobacco Inc.", "sector": "Thực phẩm"},
    {"code": "2502", "ticker": "2502.T", "name": "Asahi Group Holdings", "sector": "Thực phẩm"},
    {"code": "2801", "ticker": "2801.T", "name": "Kikkoman Corporation", "sector": "Thực phẩm"},
    {"code": "2503", "ticker": "2503.T", "name": "Kirin Holdings Company", "sector": "Thực phẩm"},
    # Bán lẻ (小売業)
    {"code": "3382", "ticker": "3382.T", "name": "Seven & i Holdings Co., Ltd.", "sector": "Bán lẻ"},
    {"code": "9983", "ticker": "9983.T", "name": "Fast Retailing Co., Ltd.", "sector": "Bán lẻ"},
    {"code": "3092", "ticker": "3092.T", "name": "ZOZO, Inc.", "sector": "Bán lẻ"},
    {"code": "8267", "ticker": "8267.T", "name": "Aeon Co., Ltd.", "sector": "Bán lẻ"},
    # Bảo hiểm (保険業)
    {"code": "8750", "ticker": "8750.T", "name": "Daiichi Life Group, Inc.", "sector": "Bảo hiểm"},
    {"code": "8766", "ticker": "8766.T", "name": "Tokio Marine Holdings", "sector": "Bảo hiểm"},
    {"code": "8725", "ticker": "8725.T", "name": "MS&AD Insurance Group", "sector": "Bảo hiểm"},
    # Bất động sản (不動産業)
    {"code": "8801", "ticker": "8801.T", "name": "Mitsui Fudosan Co., Ltd.", "sector": "Bất động sản"},
    {"code": "8802", "ticker": "8802.T", "name": "Mitsubishi Estate Co., Ltd.", "sector": "Bất động sản"},
    {"code": "8830", "ticker": "8830.T", "name": "Sumitomo Realty & Development", "sector": "Bất động sản"},
    # Xây dựng (建設業)
    {"code": "1801", "ticker": "1801.T", "name": "Taisei Corporation", "sector": "Xây dựng"},
    {"code": "1803", "ticker": "1803.T", "name": "Shimizu Corporation", "sector": "Xây dựng"},
    {"code": "1802", "ticker": "1802.T", "name": "Obayashi Corporation", "sector": "Xây dựng"},
    # Hóa chất (化学)
    {"code": "4063", "ticker": "4063.T", "name": "Shin-Etsu Chemical Co., Ltd.", "sector": "Hóa chất"},
    {"code": "4188", "ticker": "4188.T", "name": "Mitsubishi Chemical Group", "sector": "Hóa chất"},
    {"code": "4452", "ticker": "4452.T", "name": "Kao Corporation", "sector": "Hóa chất"},
    # Thiết bị chính xác (精密機器)
    {"code": "7733", "ticker": "7733.T", "name": "Olympus Corporation", "sector": "Thiết bị chính xác"},
    {"code": "4543", "ticker": "4543.T", "name": "Terumo Corporation", "sector": "Thiết bị chính xác"},
    {"code": "7741", "ticker": "7741.T", "name": "Hoya Corporation", "sector": "Thiết bị chính xác"},
    {"code": "7762", "ticker": "7762.T", "name": "Citizen Watch Co., Ltd.", "sector": "Thiết bị chính xác"},
    # Điện - Gas (電気・ガス業)
    {"code": "9501", "ticker": "9501.T", "name": "Tokyo Electric Power", "sector": "Điện - Gas"},
    {"code": "9503", "ticker": "9503.T", "name": "Kansai Electric Power", "sector": "Điện - Gas"},
    {"code": "9531", "ticker": "9531.T", "name": "Tokyo Gas Co., Ltd.", "sector": "Điện - Gas"},
    {"code": "9508", "ticker": "9508.T", "name": "Kyushu Electric Power Co.", "sector": "Điện - Gas"},
    # Vận tải biển (海運業)
    {"code": "9101", "ticker": "9101.T", "name": "Nippon Yusen Kabushiki Kaisha", "sector": "Vận tải biển"},
    {"code": "9104", "ticker": "9104.T", "name": "Mitsui O.S.K. Lines", "sector": "Vận tải biển"},
    {"code": "9107", "ticker": "9107.T", "name": "Kawasaki Kisen Kaisha", "sector": "Vận tải biển"},
    # Năng lượng / Dầu mỏ - Than đá (石油・石炭製品)
    {"code": "5019", "ticker": "5019.T", "name": "Idemitsu Kosan Co., Ltd.", "sector": "Năng lượng"},
    {"code": "1605", "ticker": "1605.T", "name": "Inpex Corporation", "sector": "Năng lượng"},
    {"code": "5020", "ticker": "5020.T", "name": "ENEOS Holdings, Inc.", "sector": "Năng lượng"},
    {"code": "5021", "ticker": "5021.T", "name": "Cosmo Energy Holdings Co.", "sector": "Năng lượng"},
    # Vận tải đường bộ (陸運業)
    {"code": "9020", "ticker": "9020.T", "name": "East Japan Railway Company", "sector": "Vận tải đường bộ"},
    {"code": "9022", "ticker": "9022.T", "name": "Central Japan Railway Company", "sector": "Vận tải đường bộ"},
    {"code": "9021", "ticker": "9021.T", "name": "West Japan Railway Company", "sector": "Vận tải đường bộ"},
    {"code": "9064", "ticker": "9064.T", "name": "Yamato Holdings Co., Ltd.", "sector": "Vận tải đường bộ"},
    # Kim loại màu (非鉄金属)
    {"code": "5713", "ticker": "5713.T", "name": "Sumitomo Metal Mining Co.", "sector": "Kim loại màu"},
    {"code": "5711", "ticker": "5711.T", "name": "Mitsubishi Materials Corporation", "sector": "Kim loại màu"},
    {"code": "5706", "ticker": "5706.T", "name": "Mitsui Mining & Smelting Co.", "sector": "Kim loại màu"},
    {"code": "5631", "ticker": "5631.T", "name": "The Japan Steel Works, Ltd.", "sector": "Kim loại màu"},
    {"code": "5801", "ticker": "5801.T", "name": "Furukawa Electric Co., Ltd.", "sector": "Kim loại màu"},
    # Sản phẩm khác (その他製品)
    {"code": "7974", "ticker": "7974.T", "name": "Nintendo Co., Ltd.", "sector": "Sản phẩm khác"},
    {"code": "7832", "ticker": "7832.T", "name": "Bandai Namco Holdings", "sector": "Sản phẩm khác"},
    {"code": "7951", "ticker": "7951.T", "name": "Yamaha Corporation", "sector": "Sản phẩm khác"},
    {"code": "7984", "ticker": "7984.T", "name": "Kokuyo Co., Ltd.", "sector": "Sản phẩm khác"},
    # Chứng khoán (証券業)
    {"code": "8604", "ticker": "8604.T", "name": "Nomura Holdings, Inc.", "sector": "Chứng khoán"},
    {"code": "8591", "ticker": "8591.T", "name": "Orix Corporation", "sector": "Chứng khoán"},
    {"code": "8601", "ticker": "8601.T", "name": "Daiwa Securities Group Inc.", "sector": "Chứng khoán"},
    {"code": "8616", "ticker": "8616.T", "name": "Tokai Tokyo Financial Holdings", "sector": "Chứng khoán"},
    # Thép (鉄鋼)
    {"code": "5401", "ticker": "5401.T", "name": "Nippon Steel Corporation", "sector": "Thép"},
    {"code": "5411", "ticker": "5411.T", "name": "JFE Holdings, Inc.", "sector": "Thép"},
    {"code": "5406", "ticker": "5406.T", "name": "Kobe Steel, Ltd.", "sector": "Thép"},
    {"code": "5440", "ticker": "5440.T", "name": "Kyoei Steel Ltd.", "sector": "Thép"},
    # Vận tải hàng không (空運業)
    {"code": "9201", "ticker": "9201.T", "name": "Japan Airlines Co., Ltd.", "sector": "Vận tải hàng không"},
    {"code": "9202", "ticker": "9202.T", "name": "ANA Holdings Inc.", "sector": "Vận tải hàng không"},
    # (Chỉ có 2 hãng hàng không lớn niêm yết tại Nhật — đây là số tối đa thực tế)
    # Khai khoáng (鉱業)
    {"code": "1662", "ticker": "1662.T", "name": "Japan Petroleum Exploration", "sector": "Khai khoáng"},
    {"code": "1518", "ticker": "1518.T", "name": "Mitsui Matsushima Holdings", "sector": "Khai khoáng"},
    # (Ngành khai khoáng TSE rất nhỏ — chỉ vài mã niêm yết, đây gần như đủ)
    # Cao su (ゴム製品)
    {"code": "5108", "ticker": "5108.T", "name": "Bridgestone Corporation", "sector": "Cao su"},
    {"code": "5110", "ticker": "5110.T", "name": "Sumitomo Rubber Industries", "sector": "Cao su"},
    {"code": "5101", "ticker": "5101.T", "name": "Yokohama Rubber Co., Ltd.", "sector": "Cao su"},
    # Tài chính khác (その他金融業)
    {"code": "8473", "ticker": "8473.T", "name": "SBI Holdings, Inc.", "sector": "Tài chính khác"},
    {"code": "8439", "ticker": "8439.T", "name": "Tokyo Century Corporation", "sector": "Tài chính khác"},
    {"code": "8425", "ticker": "8425.T", "name": "Mizuho Leasing Company", "sector": "Tài chính khác"},
    # Kho bãi - Vận tải liên quan (倉庫・運輸関連業)
    {"code": "9301", "ticker": "9301.T", "name": "Mitsubishi Logistics Corporation", "sector": "Kho bãi - Vận tải liên quan"},
    {"code": "9302", "ticker": "9302.T", "name": "Mitsui-Soko Holdings Co.", "sector": "Kho bãi - Vận tải liên quan"},
    {"code": "9364", "ticker": "9364.T", "name": "Kamigumi Co., Ltd.", "sector": "Kho bãi - Vận tải liên quan"},
    # Dệt may (繊維製品)
    {"code": "3401", "ticker": "3401.T", "name": "Teijin Limited", "sector": "Dệt may"},
    {"code": "3402", "ticker": "3402.T", "name": "Toray Industries, Inc.", "sector": "Dệt may"},
    {"code": "8113", "ticker": "8113.T", "name": "Unicharm Corporation", "sector": "Dệt may"},
    # Bột giấy - Giấy (パルプ・紙)
    {"code": "3861", "ticker": "3861.T", "name": "Oji Holdings Corporation", "sector": "Bột giấy - Giấy"},
    {"code": "3863", "ticker": "3863.T", "name": "Nippon Paper Industries Co.", "sector": "Bột giấy - Giấy"},
    # Nông - Lâm nghiệp (農林業)
    {"code": "1379", "ticker": "1379.T", "name": "HOKUTO Corporation", "sector": "Nông - Lâm nghiệp"},
    {"code": "1377", "ticker": "1377.T", "name": "Sakata Seed Corporation", "sector": "Nông - Lâm nghiệp"},
    # Sản phẩm kim loại (金属製品)
    {"code": "5947", "ticker": "5947.T", "name": "Rinnai Corporation", "sector": "Sản phẩm kim loại"},
    {"code": "5938", "ticker": "5938.T", "name": "LIXIL Corporation", "sector": "Sản phẩm kim loại"},
    {"code": "5985", "ticker": "5985.T", "name": "Suncall Corporation", "sector": "Sản phẩm kim loại"},
    # Thủy tinh - Vật liệu xây dựng (ガラス・土石製品)
    {"code": "5201", "ticker": "5201.T", "name": "AGC Inc.", "sector": "Thủy tinh - Vật liệu xây dựng"},
    {"code": "5233", "ticker": "5233.T", "name": "Taiheiyo Cement Corporation", "sector": "Thủy tinh - Vật liệu xây dựng"},
    {"code": "5214", "ticker": "5214.T", "name": "Nippon Electric Glass Co.", "sector": "Thủy tinh - Vật liệu xây dựng"},
    # Hàng tiêu dùng không thiết yếu (gộp vào Thiết bị vận tải / phân loại GICS, giữ lại 1 mã đại diện)
    {"code": "6902", "ticker": "6902.T", "name": "DENSO Corporation", "sector": "Hàng tiêu dùng không thiết yếu"},
    # Tài chính (nhóm GICS rộng, để Mitsubishi HC Capital đại diện công ty cho thuê tài chính)
    {"code": "8593", "ticker": "8593.T", "name": "Mitsubishi HC Capital Inc.", "sector": "Tài chính"},
]

# ----------------------------------------------------------------------
# Sàn Mỹ (US) — mã Yahoo Finance là mã gốc, không cần hậu tố
# ----------------------------------------------------------------------
WATCHLIST_US = [
    # Information Technology
    {"code": "AAPL",  "ticker": "AAPL",  "name": "Apple Inc.", "sector": "Information Technology"},
    {"code": "MSFT",  "ticker": "MSFT",  "name": "Microsoft Corporation", "sector": "Information Technology"},
    {"code": "NVDA",  "ticker": "NVDA",  "name": "NVIDIA Corporation", "sector": "Information Technology"},
    {"code": "AVGO",  "ticker": "AVGO",  "name": "Broadcom Inc.", "sector": "Information Technology"},
    {"code": "ORCL",  "ticker": "ORCL",  "name": "Oracle Corporation", "sector": "Information Technology"},
    {"code": "ADBE",  "ticker": "ADBE",  "name": "Adobe Inc.", "sector": "Information Technology"},
    {"code": "CRM",   "ticker": "CRM",   "name": "Salesforce Inc.", "sector": "Information Technology"},
    {"code": "AMD",   "ticker": "AMD",   "name": "Advanced Micro Devices", "sector": "Information Technology"},
    {"code": "INTC",  "ticker": "INTC",  "name": "Intel Corporation", "sector": "Information Technology"},
    {"code": "QCOM",  "ticker": "QCOM",  "name": "Qualcomm Inc.", "sector": "Information Technology"},
    {"code": "TXN",   "ticker": "TXN",   "name": "Texas Instruments", "sector": "Information Technology"},
    {"code": "IBM",   "ticker": "IBM",   "name": "IBM Corporation", "sector": "Information Technology"},
    {"code": "NOW",   "ticker": "NOW",   "name": "ServiceNow Inc.", "sector": "Information Technology"},
    {"code": "AMAT",  "ticker": "AMAT",  "name": "Applied Materials", "sector": "Information Technology"},
    {"code": "MU",    "ticker": "MU",    "name": "Micron Technology", "sector": "Information Technology"},
    # Health Care
    {"code": "JNJ",   "ticker": "JNJ",   "name": "Johnson & Johnson", "sector": "Health Care"},
    {"code": "LLY",   "ticker": "LLY",   "name": "Eli Lilly and Company", "sector": "Health Care"},
    {"code": "UNH",   "ticker": "UNH",   "name": "UnitedHealth Group", "sector": "Health Care"},
    {"code": "PFE",   "ticker": "PFE",   "name": "Pfizer Inc.", "sector": "Health Care"},
    {"code": "ABBV",  "ticker": "ABBV",  "name": "AbbVie Inc.", "sector": "Health Care"},
    {"code": "MRK",   "ticker": "MRK",   "name": "Merck & Co.", "sector": "Health Care"},
    {"code": "TMO",   "ticker": "TMO",   "name": "Thermo Fisher Scientific", "sector": "Health Care"},
    {"code": "ABT",   "ticker": "ABT",   "name": "Abbott Laboratories", "sector": "Health Care"},
    {"code": "MDT",   "ticker": "MDT",   "name": "Medtronic plc", "sector": "Health Care"},
    {"code": "AMGN",  "ticker": "AMGN",  "name": "Amgen Inc.", "sector": "Health Care"},
    # Financials
    {"code": "JPM",   "ticker": "JPM",   "name": "JPMorgan Chase & Co.", "sector": "Financials"},
    {"code": "BAC",   "ticker": "BAC",   "name": "Bank of America", "sector": "Financials"},
    {"code": "GS",    "ticker": "GS",    "name": "Goldman Sachs Group", "sector": "Financials"},
    {"code": "WFC",   "ticker": "WFC",   "name": "Wells Fargo & Company", "sector": "Financials"},
    {"code": "BRK-B", "ticker": "BRK-B", "name": "Berkshire Hathaway", "sector": "Financials"},
    {"code": "MS",    "ticker": "MS",    "name": "Morgan Stanley", "sector": "Financials"},
    {"code": "C",     "ticker": "C",     "name": "Citigroup Inc.", "sector": "Financials"},
    {"code": "AXP",   "ticker": "AXP",   "name": "American Express", "sector": "Financials"},
    {"code": "BLK",   "ticker": "BLK",   "name": "BlackRock Inc.", "sector": "Financials"},
    {"code": "SCHW",  "ticker": "SCHW",  "name": "Charles Schwab", "sector": "Financials"},
    {"code": "CB",    "ticker": "CB",    "name": "Chubb Limited", "sector": "Financials"},
    {"code": "PGR",   "ticker": "PGR",   "name": "Progressive Corporation", "sector": "Financials"},
    # Consumer Discretionary
    {"code": "AMZN",  "ticker": "AMZN",  "name": "Amazon.com, Inc.", "sector": "Consumer Discretionary"},
    {"code": "TSLA",  "ticker": "TSLA",  "name": "Tesla, Inc.", "sector": "Consumer Discretionary"},
    {"code": "HD",    "ticker": "HD",    "name": "Home Depot, Inc.", "sector": "Consumer Discretionary"},
    {"code": "NKE",   "ticker": "NKE",   "name": "Nike, Inc.", "sector": "Consumer Discretionary"},
    {"code": "MCD",   "ticker": "MCD",   "name": "McDonald's Corporation", "sector": "Consumer Discretionary"},
    {"code": "SBUX",  "ticker": "SBUX",  "name": "Starbucks Corporation", "sector": "Consumer Discretionary"},
    {"code": "LOW",   "ticker": "LOW",   "name": "Lowe's Companies", "sector": "Consumer Discretionary"},
    {"code": "TJX",   "ticker": "TJX",   "name": "TJX Companies", "sector": "Consumer Discretionary"},
    {"code": "BKNG",  "ticker": "BKNG",  "name": "Booking Holdings", "sector": "Consumer Discretionary"},
    {"code": "CMG",   "ticker": "CMG",   "name": "Chipotle Mexican Grill", "sector": "Consumer Discretionary"},
    # Communication Services
    {"code": "GOOGL", "ticker": "GOOGL", "name": "Alphabet Inc.", "sector": "Communication Services"},
    {"code": "META",  "ticker": "META",  "name": "Meta Platforms, Inc.", "sector": "Communication Services"},
    {"code": "NFLX",  "ticker": "NFLX",  "name": "Netflix, Inc.", "sector": "Communication Services"},
    {"code": "DIS",   "ticker": "DIS",   "name": "The Walt Disney Company", "sector": "Communication Services"},
    {"code": "T",     "ticker": "T",     "name": "AT&T Inc.", "sector": "Communication Services"},
    {"code": "VZ",    "ticker": "VZ",    "name": "Verizon Communications", "sector": "Communication Services"},
    {"code": "TMUS",  "ticker": "TMUS",  "name": "T-Mobile US Inc.", "sector": "Communication Services"},
    {"code": "CMCSA", "ticker": "CMCSA", "name": "Comcast Corporation", "sector": "Communication Services"},
    # Industrials
    {"code": "BA",    "ticker": "BA",    "name": "The Boeing Company", "sector": "Industrials"},
    {"code": "CAT",   "ticker": "CAT",   "name": "Caterpillar Inc.", "sector": "Industrials"},
    {"code": "UPS",   "ticker": "UPS",   "name": "United Parcel Service", "sector": "Industrials"},
    {"code": "RTX",   "ticker": "RTX",   "name": "RTX Corporation", "sector": "Industrials"},
    {"code": "HON",   "ticker": "HON",   "name": "Honeywell International", "sector": "Industrials"},
    {"code": "GE",    "ticker": "GE",    "name": "GE Aerospace", "sector": "Industrials"},
    {"code": "LMT",   "ticker": "LMT",   "name": "Lockheed Martin", "sector": "Industrials"},
    {"code": "DE",    "ticker": "DE",    "name": "Deere & Company", "sector": "Industrials"},
    {"code": "FDX",   "ticker": "FDX",   "name": "FedEx Corporation", "sector": "Industrials"},
    {"code": "UNP",   "ticker": "UNP",   "name": "Union Pacific Corporation", "sector": "Industrials"},
    # Consumer Staples
    {"code": "PG",    "ticker": "PG",    "name": "Procter & Gamble Co.", "sector": "Consumer Staples"},
    {"code": "WMT",   "ticker": "WMT",   "name": "Walmart Inc.", "sector": "Consumer Staples"},
    {"code": "KO",    "ticker": "KO",    "name": "Coca-Cola Company", "sector": "Consumer Staples"},
    {"code": "COST",  "ticker": "COST",  "name": "Costco Wholesale", "sector": "Consumer Staples"},
    {"code": "PEP",   "ticker": "PEP",   "name": "PepsiCo Inc.", "sector": "Consumer Staples"},
    {"code": "PM",    "ticker": "PM",    "name": "Philip Morris International", "sector": "Consumer Staples"},
    {"code": "MDLZ",  "ticker": "MDLZ",  "name": "Mondelez International", "sector": "Consumer Staples"},
    {"code": "CL",    "ticker": "CL",    "name": "Colgate-Palmolive", "sector": "Consumer Staples"},
    # Energy
    {"code": "XOM",   "ticker": "XOM",   "name": "Exxon Mobil Corporation", "sector": "Energy"},
    {"code": "CVX",   "ticker": "CVX",   "name": "Chevron Corporation", "sector": "Energy"},
    {"code": "COP",   "ticker": "COP",   "name": "ConocoPhillips", "sector": "Energy"},
    {"code": "SLB",   "ticker": "SLB",   "name": "Schlumberger Limited", "sector": "Energy"},
    {"code": "EOG",   "ticker": "EOG",   "name": "EOG Resources", "sector": "Energy"},
    {"code": "MPC",   "ticker": "MPC",   "name": "Marathon Petroleum", "sector": "Energy"},
    {"code": "PSX",   "ticker": "PSX",   "name": "Phillips 66", "sector": "Energy"},
    {"code": "VLO",   "ticker": "VLO",   "name": "Valero Energy", "sector": "Energy"},
    # Utilities
    {"code": "NEE",   "ticker": "NEE",   "name": "NextEra Energy, Inc.", "sector": "Utilities"},
    {"code": "DUK",   "ticker": "DUK",   "name": "Duke Energy Corporation", "sector": "Utilities"},
    {"code": "SO",    "ticker": "SO",    "name": "Southern Company", "sector": "Utilities"},
    {"code": "D",     "ticker": "D",     "name": "Dominion Energy", "sector": "Utilities"},
    {"code": "AEP",   "ticker": "AEP",   "name": "American Electric Power", "sector": "Utilities"},
    {"code": "EXC",   "ticker": "EXC",   "name": "Exelon Corporation", "sector": "Utilities"},
    # Real Estate
    {"code": "AMT",   "ticker": "AMT",   "name": "American Tower Corporation", "sector": "Real Estate"},
    {"code": "PLD",   "ticker": "PLD",   "name": "Prologis, Inc.", "sector": "Real Estate"},
    {"code": "CCI",   "ticker": "CCI",   "name": "Crown Castle Inc.", "sector": "Real Estate"},
    {"code": "EQIX",  "ticker": "EQIX",  "name": "Equinix Inc.", "sector": "Real Estate"},
    {"code": "SPG",   "ticker": "SPG",   "name": "Simon Property Group", "sector": "Real Estate"},
    {"code": "O",     "ticker": "O",     "name": "Realty Income Corporation", "sector": "Real Estate"},
    # Materials
    {"code": "LIN",   "ticker": "LIN",   "name": "Linde plc", "sector": "Materials"},
    {"code": "APD",   "ticker": "APD",   "name": "Air Products & Chemicals", "sector": "Materials"},
    {"code": "SHW",   "ticker": "SHW",   "name": "Sherwin-Williams", "sector": "Materials"},
    {"code": "FCX",   "ticker": "FCX",   "name": "Freeport-McMoRan", "sector": "Materials"},
    {"code": "NEM",   "ticker": "NEM",   "name": "Newmont Corporation", "sector": "Materials"},
    {"code": "NUE",   "ticker": "NUE",   "name": "Nucor Corporation", "sector": "Materials"},
]

# ----------------------------------------------------------------------
# Sàn Việt Nam (VN) — mã Yahoo Finance có hậu tố ".VN"
# Lưu ý: độ phủ dữ liệu của Yahoo Finance cho sàn Việt Nam có thể hạn chế
# hoặc thiếu một số phiên so với HOSE/HNX chính thức.
# ----------------------------------------------------------------------
WATCHLIST_VN = [
    # Ngân hàng
    {"code": "VCB",  "ticker": "VCB.VN",  "name": "Vietcombank", "sector": "Ngân hàng"},
    {"code": "BID",  "ticker": "BID.VN",  "name": "BIDV", "sector": "Ngân hàng"},
    {"code": "CTG",  "ticker": "CTG.VN",  "name": "VietinBank", "sector": "Ngân hàng"},
    {"code": "VPB",  "ticker": "VPB.VN",  "name": "VPBank", "sector": "Ngân hàng"},
    {"code": "TCB",  "ticker": "TCB.VN",  "name": "Techcombank", "sector": "Ngân hàng"},
    {"code": "MBB",  "ticker": "MBB.VN",  "name": "MB Bank", "sector": "Ngân hàng"},
    {"code": "ACB",  "ticker": "ACB.VN",  "name": "Asia Commercial Bank", "sector": "Ngân hàng"},
    {"code": "HDB",  "ticker": "HDB.VN",  "name": "HDBank", "sector": "Ngân hàng"},
    {"code": "STB",  "ticker": "STB.VN",  "name": "Sacombank", "sector": "Ngân hàng"},
    {"code": "LPB",  "ticker": "LPB.VN",  "name": "LPBank", "sector": "Ngân hàng"},
    {"code": "SHB",  "ticker": "SHB.VN",  "name": "SHBank", "sector": "Ngân hàng"},
    {"code": "VIB",  "ticker": "VIB.VN",  "name": "VIB", "sector": "Ngân hàng"},
    {"code": "TPB",  "ticker": "TPB.VN",  "name": "TPBank", "sector": "Ngân hàng"},
    {"code": "MSB",  "ticker": "MSB.VN",  "name": "MSB", "sector": "Ngân hàng"},
    {"code": "EIB",  "ticker": "EIB.VN",  "name": "Eximbank", "sector": "Ngân hàng"},
    {"code": "OCB",  "ticker": "OCB.VN",  "name": "OCB", "sector": "Ngân hàng"},
    # Chứng khoán
    {"code": "SSI",  "ticker": "SSI.VN",  "name": "SSI Securities", "sector": "Chứng khoán"},
    {"code": "VCI",  "ticker": "VCI.VN",  "name": "Viet Capital Securities", "sector": "Chứng khoán"},
    {"code": "HCM",  "ticker": "HCM.VN",  "name": "HSC Securities", "sector": "Chứng khoán"},
    {"code": "VND",  "ticker": "VND.VN",  "name": "VNDIRECT", "sector": "Chứng khoán"},
    {"code": "VIX",  "ticker": "VIX.VN",  "name": "VIX Securities", "sector": "Chứng khoán"},
    {"code": "FTS",  "ticker": "FTS.VN",  "name": "FPT Securities", "sector": "Chứng khoán"},
    # Bảo hiểm
    {"code": "BVH",  "ticker": "BVH.VN",  "name": "Bao Viet Holdings", "sector": "Bảo hiểm"},
    {"code": "PVI",  "ticker": "PVI.VN",  "name": "PVI Holdings", "sector": "Bảo hiểm"},
    {"code": "BMI",  "ticker": "BMI.VN",  "name": "Bao Minh Insurance", "sector": "Bảo hiểm"},
    {"code": "MIG",  "ticker": "MIG.VN",  "name": "Military Insurance", "sector": "Bảo hiểm"},
    # Bất động sản
    {"code": "VIC",  "ticker": "VIC.VN",  "name": "Vingroup", "sector": "Bất động sản"},
    {"code": "VHM",  "ticker": "VHM.VN",  "name": "Vinhomes", "sector": "Bất động sản"},
    {"code": "VRE",  "ticker": "VRE.VN",  "name": "Vincom Retail", "sector": "Bất động sản"},
    {"code": "NVL",  "ticker": "NVL.VN",  "name": "Novaland", "sector": "Bất động sản"},
    {"code": "KDH",  "ticker": "KDH.VN",  "name": "Khang Dien House", "sector": "Bất động sản"},
    {"code": "DXG",  "ticker": "DXG.VN",  "name": "Dat Xanh Group", "sector": "Bất động sản"},
    {"code": "PDR",  "ticker": "PDR.VN",  "name": "Phat Dat Real Estate", "sector": "Bất động sản"},
    {"code": "BCM",  "ticker": "BCM.VN",  "name": "Becamex IDC", "sector": "Bất động sản"},
    {"code": "NLG",  "ticker": "NLG.VN",  "name": "Nam Long Group", "sector": "Bất động sản"},
    {"code": "KBC",  "ticker": "KBC.VN",  "name": "KinhBac City Dev", "sector": "Bất động sản"},
    # Bán lẻ
    {"code": "MWG",  "ticker": "MWG.VN",  "name": "Mobile World Group", "sector": "Bán lẻ"},
    {"code": "DGW",  "ticker": "DGW.VN",  "name": "Digiworld Corporation", "sector": "Bán lẻ"},
    {"code": "PNJ",  "ticker": "PNJ.VN",  "name": "Phu Nhuan Jewelry", "sector": "Bán lẻ"},
    {"code": "FRT",  "ticker": "FRT.VN",  "name": "FPT Retail", "sector": "Bán lẻ"},
    {"code": "VNM",  "ticker": "VNM.VN",  "name": "Vinamilk", "sector": "Bán lẻ"},
    # Công nghệ
    {"code": "FPT",  "ticker": "FPT.VN",  "name": "FPT Corporation", "sector": "Công nghệ"},
    {"code": "CMG",  "ticker": "CMG.VN",  "name": "CMC Technology Group", "sector": "Công nghệ"},
    {"code": "ELC",  "ticker": "ELC.VN",  "name": "ELCOM", "sector": "Công nghệ"},
    # Dầu khí
    {"code": "GAS",  "ticker": "GAS.VN",  "name": "PetroVietnam Gas", "sector": "Dầu khí"},
    {"code": "PLX",  "ticker": "PLX.VN",  "name": "Petrolimex", "sector": "Dầu khí"},
    {"code": "BSR",  "ticker": "BSR.VN",  "name": "Binh Son Refinery", "sector": "Dầu khí"},
    {"code": "PVD",  "ticker": "PVD.VN",  "name": "PV Drilling", "sector": "Dầu khí"},
    {"code": "DPM",  "ticker": "DPM.VN",  "name": "PVFCCo", "sector": "Dầu khí"},
    {"code": "DCM",  "ticker": "DCM.VN",  "name": "Ca Mau Fertilizer", "sector": "Dầu khí"},
    {"code": "PVT",  "ticker": "PVT.VN",  "name": "PV Trans", "sector": "Dầu khí"},
    # Thép & Vật liệu
    {"code": "HPG",  "ticker": "HPG.VN",  "name": "Hoa Phat Group", "sector": "Thép & Vật liệu"},
    {"code": "HSG",  "ticker": "HSG.VN",  "name": "Hoa Sen Group", "sector": "Thép & Vật liệu"},
    {"code": "NKG",  "ticker": "NKG.VN",  "name": "Nam Kim Steel", "sector": "Thép & Vật liệu"},
    {"code": "VGC",  "ticker": "VGC.VN",  "name": "Viglacera", "sector": "Thép & Vật liệu"},
    {"code": "DGC",  "ticker": "DGC.VN",  "name": "Duc Giang Chemicals", "sector": "Thép & Vật liệu"},
    {"code": "GEX",  "ticker": "GEX.VN",  "name": "GELEX Group", "sector": "Thép & Vật liệu"},
    {"code": "BMP",  "ticker": "BMP.VN",  "name": "Binh Minh Plastics", "sector": "Thép & Vật liệu"},
    # Thực phẩm & Đồ uống
    {"code": "SAB",  "ticker": "SAB.VN",  "name": "Sabeco", "sector": "Thực phẩm & Đồ uống"},
    {"code": "MSN",  "ticker": "MSN.VN",  "name": "Masan Group", "sector": "Thực phẩm & Đồ uống"},
    {"code": "VHC",  "ticker": "VHC.VN",  "name": "Vinh Hoan", "sector": "Thực phẩm & Đồ uống"},
    {"code": "KDC",  "ticker": "KDC.VN",  "name": "KIDO Group", "sector": "Thực phẩm & Đồ uống"},
    {"code": "SBT",  "ticker": "SBT.VN",  "name": "TTC Sugar", "sector": "Thực phẩm & Đồ uống"},
    {"code": "ANV",  "ticker": "ANV.VN",  "name": "Nam Viet Corp", "sector": "Thực phẩm & Đồ uống"},
    {"code": "MCH",  "ticker": "MCH.VN",  "name": "Masan Consumer", "sector": "Thực phẩm & Đồ uống"},
    # Vận tải & Logistics
    {"code": "GMD",  "ticker": "GMD.VN",  "name": "Gemadept Corporation", "sector": "Vận tải & Logistics"},
    {"code": "ACV",  "ticker": "ACV.VN",  "name": "Airports Corp of Vietnam", "sector": "Vận tải & Logistics"},
    {"code": "VJC",  "ticker": "VJC.VN",  "name": "VietJet Air", "sector": "Vận tải & Logistics"},
    {"code": "HVN",  "ticker": "HVN.VN",  "name": "Vietnam Airlines", "sector": "Vận tải & Logistics"},
    {"code": "HAH",  "ticker": "HAH.VN",  "name": "Hai An Transport", "sector": "Vận tải & Logistics"},
    {"code": "VTP",  "ticker": "VTP.VN",  "name": "Viettel Post", "sector": "Vận tải & Logistics"},
    {"code": "STG",  "ticker": "STG.VN",  "name": "South Logistics", "sector": "Vận tải & Logistics"},
    # Điện & Năng lượng
    {"code": "POW",  "ticker": "POW.VN",  "name": "PV Power", "sector": "Điện & Năng lượng"},
    {"code": "REE",  "ticker": "REE.VN",  "name": "REE Corporation", "sector": "Điện & Năng lượng"},
    {"code": "PC1",  "ticker": "PC1.VN",  "name": "PC1 Group", "sector": "Điện & Năng lượng"},
    {"code": "VSH",  "ticker": "VSH.VN",  "name": "Vinh Son Hydropower", "sector": "Điện & Năng lượng"},
    {"code": "BWE",  "ticker": "BWE.VN",  "name": "Binh Duong Water", "sector": "Điện & Năng lượng"},
    {"code": "NT2",  "ticker": "NT2.VN",  "name": "PV Nhon Trach 2", "sector": "Điện & Năng lượng"},
    {"code": "GEG",  "ticker": "GEG.VN",  "name": "Gia Lai Electricity", "sector": "Điện & Năng lượng"},
    # Dệt may & Xuất khẩu
    {"code": "TCM",  "ticker": "TCM.VN",  "name": "Thanh Cong Textile", "sector": "Dệt may & Xuất khẩu"},
    {"code": "STK",  "ticker": "STK.VN",  "name": "Superior Industries", "sector": "Dệt may & Xuất khẩu"},
    {"code": "MSH",  "ticker": "MSH.VN",  "name": "Song Hong Garment", "sector": "Dệt may & Xuất khẩu"},
    {"code": "GIL",  "ticker": "GIL.VN",  "name": "Binh Thanh Garment", "sector": "Dệt may & Xuất khẩu"},
    {"code": "TNG",  "ticker": "TNG.VN",  "name": "TNG Investment", "sector": "Dệt may & Xuất khẩu"},
    {"code": "GVR",  "ticker": "GVR.VN",  "name": "Vietnam Rubber Group", "sector": "Dệt may & Xuất khẩu"},
    {"code": "PHR",  "ticker": "PHR.VN",  "name": "Phuoc Hoa Rubber", "sector": "Dệt may & Xuất khẩu"},
]

# Tra cứu watchlist theo mã sàn ("jp", "us", "vn")
WATCHLISTS = {
    "jp": WATCHLIST_JP,
    "us": WATCHLIST_US,
    "vn": WATCHLIST_VN,
}

# Giữ tên cũ để tương thích (mặc định = Nhật)
WATCHLIST = WATCHLIST_JP


def fetch_history(ticker: str, period: str = "1y"):
    """Lấy lịch sử giá đóng cửa + khối lượng, trả về danh sách dict.

    Dùng yf.Ticker(...).history(...) thay vì yf.download() vì cách này
    luôn trả về cột đơn giản (không bị MultiIndex columns) ngay cả với
    các phiên bản yfinance mới.
    """
    t = yf.Ticker(ticker)
    df = t.history(period=period, interval="1d")
    if df.empty:
        return []

    df = df.reset_index()

    # Cột ngày có thể tên là "Date" hoặc "Datetime" tuỳ phiên bản
    date_col = "Date" if "Date" in df.columns else "Datetime"

    records = []
    for _, row in df.iterrows():
        date_val = row[date_col]
        # đảm bảo có .strftime (Timestamp), nếu không thì convert qua pandas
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


# Cache market cap trong RAM (vốn hóa ít thay đổi trong ngày, không cần gọi lại liên tục)
_MARKET_CAP_CACHE: dict[str, float] = {}
_MARKET_CAP_CACHE_TIME: dict[str, float] = {}
_CACHE_TTL_SECONDS = 3600  # 1 giờ

def fetch_market_cap(ticker: str) -> float:
    """Lấy vốn hóa thị trường (marketCap) của 1 mã, có cache để giảm gọi API.

    Trả về 0 nếu không lấy được (sẽ fallback về trọng số = 1 mã = 1 trọng số).
    """
    import time
    now = time.time()
    if ticker in _MARKET_CAP_CACHE and (now - _MARKET_CAP_CACHE_TIME.get(ticker, 0)) < _CACHE_TTL_SECONDS:
        return _MARKET_CAP_CACHE[ticker]
    try:
        info = yf.Ticker(ticker).fast_info
        cap = float(info.get("market_cap") or 0)
    except Exception:
        cap = 0
    _MARKET_CAP_CACHE[ticker] = cap
    _MARKET_CAP_CACHE_TIME[ticker] = now
    return cap

@app.route("/api/stocks")
def get_stocks():
    """Trả về watchlist kèm dữ liệu lịch sử — định dạng cho data.js.

    Query param: ?market=jp|us|vn (mặc định: jp)
    """
    from flask import request
    market = request.args.get("market", "jp").lower()
    watchlist = WATCHLISTS.get(market, WATCHLIST_JP)

    result = []
    for stock in watchlist:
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


@app.route("/api/sectors")
def get_sectors():
    """Tính % thay đổi ngày theo từng ngành.

    ƯU TIÊN 1: Nếu có file sectors_cache.json (do build_sectors.py tạo ra,
    chứa dữ liệu TOÀN BỘ ~3.900 mã TSE thật, chạy nền 1 lần/ngày), dùng
    luôn file đó — chính xác nhất, gần khớp Moomoo/Bloomberg nhất.

    ƯU TIÊN 2 (fallback): Nếu chưa chạy build_sectors.py, tính nhanh từ
    watchlist ~120 mã có sẵn trong app.py (chậm hơn, kém chính xác hơn
    nhưng không cần job nền, chạy ngay được).

    Query param: ?market=jp|us|vn (mặc định: jp)
    """
    from flask import request
    market = request.args.get("market", "jp").lower()

    # ƯU TIÊN 1: đọc cache file nếu có — mỗi sàn có file riêng:
    #   jp -> sectors_cache.json      (build_sectors.py)
    #   us -> sectors_cache_us.json   (build_sectors_us.py)
    #   vn -> sectors_cache_vn.json   (build_sectors_vn.py)
    CACHE_FILENAMES = {
        "jp": "sectors_cache.json",
        "us": "sectors_cache_us.json",
        "vn": "sectors_cache_vn.json",
    }
    cache_filename = CACHE_FILENAMES.get(market)
    if cache_filename:
        # Tìm file cache ở nhiều vị trí — mỗi lần giải nén zip mới,
        # file cache vẫn nằm ở thư mục cũ, không cần copy lại thủ công.
        # Thứ tự tìm: cùng thư mục app.py → thư mục cha → tất cả
        # stockscreener_* trong Downloads (lấy mới nhất theo thời gian)
        app_dir = Path(__file__).parent
        search_paths = [
            app_dir / cache_filename,
            app_dir.parent / cache_filename,
        ]
        try:
            downloads = Path.home() / "Downloads"
            siblings = sorted(
                downloads.glob("stockscreener_*/stockscreener"),
                key=lambda p: p.stat().st_mtime, reverse=True
            )
            for folder in siblings:
                search_paths.append(folder / cache_filename)
            search_paths.append(downloads / "stockscreener" / cache_filename)
        except Exception:
            pass

        for cache_path in search_paths:
            if cache_path.exists():
                try:
                    cached = json.loads(cache_path.read_text(encoding="utf-8"))
                    sectors = cached.get("sectors", [])
                    if sectors:
                        generated_at = cached.get("generated_at", "")
                        total = cached.get("total_stocks_processed", 0)
                        print(f"[/api/sectors?market={market}] Dùng cache từ {cache_path}: "
                              f"{len(sectors)} ngành, {total} mã, tạo lúc {generated_at}")
                        return jsonify(sectors)
                except Exception as e:
                    print(f"[/api/sectors] Lỗi đọc {cache_path}: {e}")

    # ƯU TIÊN 2: fallback tính nhanh từ watchlist trong app.py
    watchlist = WATCHLISTS.get(market, WATCHLIST_JP)

    # sector -> list of (pct_change, cap_weight)
    sector_data: dict[str, list[tuple[float, float]]] = {}

    for stock in watchlist:
        sector = stock.get("sector", "Khác")
        try:
            hist = fetch_history(stock["ticker"], period="5d")
            if len(hist) < 2:
                continue
            close_today = hist[-1]["close"]
            close_prev  = hist[-2]["close"]
            if close_prev == 0:
                continue
            pct = (close_today - close_prev) / close_prev * 100

            cap = fetch_market_cap(stock["ticker"])
            cap_weight = cap if cap > 0 else 0  # 0 = chưa biết, xử lý fallback bên dưới

            sector_data.setdefault(sector, []).append((pct, cap_weight))
        except Exception as e:
            print(f"Bỏ qua {stock['ticker']} khi tính sector: {e}")

    # Map tên JP tương ứng (để hiển thị trên heatmap)
    JP_NAMES = {
        "Điện - Điện tử": "電気機器", "Ngân hàng": "銀行業",
        "CNTT - Viễn thông": "情報・通信業", "Thiết bị vận tải": "輸送用機器",
        "Bán buôn": "卸売業", "Máy móc": "機械",
        "Dịch vụ": "サービス業", "Dược phẩm": "医薬品",
        "Thực phẩm": "食料品", "Bán lẻ": "小売業",
        "Bảo hiểm": "保険業", "Bất động sản": "不動産業",
        "Xây dựng": "建設業", "Hóa chất": "化学",
        "Kim loại màu": "非鉄金属", "Sản phẩm khác": "その他製品",
        "Thiết bị chính xác": "精密機器", "Điện - Gas": "電気・ガス業",
        "Chứng khoán": "証券業", "Vận tải biển": "海運業",
        "Thép": "鉄鋼", "Năng lượng": "石油・石炭製品",
        "Khai khoáng": "鉱業", "Vận tải hàng không": "空運業",
        "Vận tải đường bộ": "陸運業", "Cao su": "ゴム製品",
        "Hàng tiêu dùng không thiết yếu": "その他製品",
        "Tài chính": "その他金融業", "Tài chính khác": "その他金融業",
        "Kho bãi - Vận tải liên quan": "倉庫・運輸関連業",
        "Dệt may": "繊維製品", "Bột giấy - Giấy": "パルプ・紙",
        "Nông - Lâm nghiệp": "農林業", "Sản phẩm kim loại": "金属製品",
        "Thủy tinh - Vật liệu xây dựng": "ガラス・土石製品",
    }
    US_NAMES = {
        "Technology": "Tech", "Financials": "Finance",
        "Health Care": "Health", "Consumer Discretionary": "Cons. Disc.",
        "Industrials": "Industrials", "Energy": "Energy",
        "Materials": "Materials", "Utilities": "Utilities",
        "Real Estate": "Real Estate", "Communication": "Comm.",
        "Consumer Staples": "Cons. Staples",
    }

    result = []
    for sector_vi, rows in sector_data.items():
        total_cap = sum(cap for _, cap in rows)

        if total_cap > 0:
            # Trung bình có trọng số theo vốn hóa thực tế
            weighted_change = sum(pct * cap for pct, cap in rows) / total_cap
        else:
            # Không có mã nào lấy được vốn hóa -> fallback trung bình đơn giản
            weighted_change = sum(pct for pct, _ in rows) / len(rows)

        # Trọng số hiển thị (kích thước ô heatmap): theo tổng vốn hóa thật,
        # quy đổi về thang 1-10 để vẽ đẹp; nếu không có cap thì dùng số mã.
        result.append({
            "name":      JP_NAMES.get(sector_vi) or US_NAMES.get(sector_vi) or sector_vi,
            "nameVi":    sector_vi,
            "change":    round(weighted_change, 2),
            "_rawCap":   total_cap,
            "_stockCount": len(rows),
        })

    if not result:
        return jsonify([])

    # Chuẩn hoá weight về thang 1-10 dựa trên tổng vốn hóa (ngành lớn nhất = 10)
    max_cap = max((r["_rawCap"] for r in result), default=0)
    for r in result:
        if max_cap > 0 and r["_rawCap"] > 0:
            r["weight"] = max(1, round(r["_rawCap"] / max_cap * 10))
        else:
            r["weight"] = max(1, min(10, r["_stockCount"]))
        del r["_rawCap"]
        del r["_stockCount"]

    result.sort(key=lambda x: x["weight"], reverse=True)
    return jsonify(result)


@app.route("/api/sector_stocks")
def get_sector_stocks():
    """Trả về danh sách cổ phiếu chi tiết (top vốn hóa) của 1 ngành,
    LẤY TỪ CÙNG NGUỒN với % ngành ở /api/sectors, để bảng "click vào
    ngành" khớp với con số tổng hợp đã hiển thị trên ô heatmap —
    tránh tình trạng 2 nơi hiện 2 số khác nhau.

    Query param:
      ?nameVi=<tên ngành, ví dụ "Kim loại màu">
      ?market=jp|us|vn (mặc định: jp)

    Trả về mảng rỗng nếu chưa chạy script build_sectors* tương ứng
    hoặc không tìm thấy ngành — frontend sẽ tự fallback về watchlist cũ.
    """
    from flask import request
    name_vi = request.args.get("nameVi", "")
    market = request.args.get("market", "jp").lower()

    CACHE_FILENAMES = {
        "jp": "sectors_cache.json",
        "us": "sectors_cache_us.json",
        "vn": "sectors_cache_vn.json",
    }
    cache_filename = CACHE_FILENAMES.get(market, "sectors_cache.json")

    # Tìm file ở nhiều vị trí (cùng logic với /api/sectors)
    app_dir = Path(__file__).parent
    search_paths = [app_dir / cache_filename, app_dir.parent / cache_filename]
    try:
        downloads = Path.home() / "Downloads"
        for folder in sorted(downloads.glob("stockscreener_*/stockscreener"),
                              key=lambda p: p.stat().st_mtime, reverse=True):
            search_paths.append(folder / cache_filename)
        search_paths.append(downloads / "stockscreener" / cache_filename)
    except Exception:
        pass

    cache_path = next((p for p in search_paths if p.exists()), None)
    if not cache_path:
        return jsonify({
            "stocks": [], "source": "no_cache",
            "looked_for_path": str(app_dir / cache_filename),
            "app_py_folder": str(app_dir.resolve()),
        })

    try:
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        for sector in cached.get("sectors", []):
            if sector.get("nameVi") == name_vi:
                return jsonify({
                    "stocks": sector.get("stocks", []),
                    "source": "cache",
                    "sectorChange": sector.get("change"),
                })
        return jsonify({"stocks": [], "source": "sector_not_found"})
    except Exception as e:
        print(f"[/api/sector_stocks] Lỗi đọc cache: {e}")
        return jsonify({"stocks": [], "source": "error"})


@app.route("/")
def index():
    """Phục vụ trang web (HTML/CSS/JS đã gộp sẵn)."""
    return Response(PAGE_HTML, mimetype="text/html")


# ----------------------------------------------------------------------
# Toàn bộ giao diện (HTML + CSS + JS) được nhúng sẵn ở đây.
# Không cần file riêng — chỉ cần chạy app.py này.
# ----------------------------------------------------------------------
PAGE_HTML = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>JP Screener — Bộ lọc cổ phiếu Nhật</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js"></script>
<script>
  if (typeof Chart === "undefined") {
    document.write('<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"><\/script>');
  }
</script>
<script src="https://cdn.jsdelivr.net/npm/chartjs-chart-financial@0.2.1/dist/chartjs-chart-financial.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chartjs-adapter-date-fns@3/dist/chartjs-adapter-date-fns.bundle.min.js"></script>
<style>
:root {
  --bg: #0e1116;
  --panel: #161b22;
  --panel-2: #1c222b;
  --border: #2a313c;
  --text: #e6e9ef;
  --text-dim: #8b97a8;
  --accent: #d4a73a;       /* vàng - hành động chính */
  --accent-2: #4f8ff7;     /* xanh dương - MA10 / thông tin */
  --buy: #3ecf8e;          /* xanh lá - vùng mua / tín hiệu tích cực */
  --sell: #e0615b;         /* đỏ - tín hiệu tiêu cực */
  --ma150: #e0a85b;
  --radius: 10px;
  --mono: 'JetBrains Mono', 'SF Mono', Consolas, monospace;
  --sans: 'Inter', -apple-system, 'Segoe UI', sans-serif;
}

* { box-sizing: border-box; margin: 0; padding: 0; }

body {
  background: var(--bg);
  color: var(--text);
  font-family: var(--sans);
  font-size: 14px;
  line-height: 1.5;
}

/* ===== Header ===== */
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 24px;
  border-bottom: 1px solid var(--border);
  background: var(--panel);
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 700;
  font-size: 16px;
  letter-spacing: 0.02em;
}
.brand .dot {
  width: 10px; height: 10px;
  border-radius: 50%;
  background: var(--buy);
  box-shadow: 0 0 8px var(--buy);
}
.brand .sub {
  color: var(--text-dim);
  font-weight: 400;
  font-size: 12px;
}
header .meta {
  display: flex;
  align-items: center;
  gap: 16px;
  color: var(--text-dim);
  font-size: 12px;
  font-family: var(--mono);
}
.status-dot {
  width: 8px; height: 8px;
  border-radius: 50%;
  display: inline-block;
  margin-right: 6px;
}
.status-live { background: var(--buy); box-shadow: 0 0 6px var(--buy); }
.status-mock { background: var(--text-dim); }

/* ===== Layout ===== */
.layout {
  display: grid;
  grid-template-columns: 320px 1fr 380px;
  gap: 16px;
  padding: 16px;
  height: calc(100vh - 57px);
}
@media (max-width: 1100px) {
  .layout { grid-template-columns: 1fr; height: auto; }
}

.panel {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.panel-header {
  padding: 14px 16px;
  border-bottom: 1px solid var(--border);
  font-weight: 600;
  font-size: 13px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.panel-header .label {
  color: var(--text-dim);
  font-weight: 400;
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

/* ===== Method selector (left panel) ===== */
.method-list {
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  overflow-y: auto;
}
.method-card {
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 12px;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
  background: var(--panel-2);
}
.method-card:hover {
  border-color: var(--accent-2);
}
.method-card.active {
  border-color: var(--accent);
  background: linear-gradient(135deg, rgba(212,167,58,0.12), transparent);
}
.method-card .name {
  font-weight: 600;
  font-size: 13px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.method-card .tag {
  font-size: 10px;
  font-family: var(--mono);
  padding: 2px 6px;
  border-radius: 4px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}
.tag-precise { background: rgba(62,207,142,0.15); color: var(--buy); }
.tag-approx { background: rgba(224,168,91,0.15); color: var(--ma150); }
.method-card .desc {
  color: var(--text-dim);
  font-size: 12px;
  margin-top: 6px;
}

.sector-section {
  padding: 12px 16px;
  border-top: 1px solid var(--border);
}
.sector-section label {
  display: block;
  font-size: 11px;
  color: var(--text-dim);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 8px;
}
select, button {
  font-family: var(--sans);
  font-size: 13px;
}
select {
  width: 100%;
  background: var(--panel-2);
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 8px 10px;
  cursor: pointer;
}
select:focus, button:focus-visible {
  outline: 2px solid var(--accent-2);
  outline-offset: 1px;
}

.run-btn {
  margin: 12px 16px 16px;
  background: var(--accent);
  color: #1a1505;
  border: none;
  border-radius: 6px;
  padding: 10px 16px;
  font-weight: 700;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: filter 0.15s;
}
.run-btn:hover { filter: brightness(1.1); }
.run-btn:active { filter: brightness(0.95); }
.run-btn:disabled { opacity: 0.6; cursor: progress; }

/* ===== Center: results table ===== */
.center-panel { min-width: 0; }
.summary-bar {
  padding: 10px 16px;
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
  color: var(--text-dim);
  font-family: var(--mono);
}
.summary-bar b { color: var(--buy); }

.table-wrap { flex: 1; overflow-y: auto; }
table { width: 100%; border-collapse: collapse; }
thead th {
  position: sticky; top: 0;
  background: var(--panel-2);
  text-align: left;
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-dim);
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
  font-weight: 600;
  z-index: 1;
}
th.num, td.num { text-align: right; }
tbody tr {
  cursor: pointer;
  border-bottom: 1px solid var(--border);
  transition: background 0.1s;
}
tbody tr:hover { background: var(--panel-2); }
tbody tr.selected { background: rgba(212,167,58,0.10); border-left: 2px solid var(--accent); }
td { padding: 10px 12px; font-size: 13px; }
td.code { font-family: var(--mono); font-weight: 600; }
td.name { color: var(--text); max-width: 180px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
td.reason-cell { max-width: 280px; }
.reason-text {
  font-size: 11px;
  color: var(--text-dim);
  line-height: 1.4;
  display: block;
}
.signal-badge {
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 11px; font-family: var(--mono);
  padding: 2px 8px; border-radius: 999px;
  background: rgba(62,207,142,0.15); color: var(--buy);
  white-space: nowrap;
}

.empty-state {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  height: 100%; color: var(--text-dim); text-align: center; padding: 40px; gap: 8px;
}
.empty-state .big { font-size: 32px; }

/* ===== Right: chart panel ===== */
.chart-panel { display: flex; flex-direction: column; overflow-y: auto; }
.chart-meta { padding: 14px 16px; border-bottom: 1px solid var(--border); flex-shrink: 0; }
.chart-meta .ticker-name { font-weight: 700; font-size: 15px; }
.chart-meta .ticker-code { font-family: var(--mono); color: var(--text-dim); font-size: 12px; margin-top: 2px; }
.legend { display: flex; gap: 14px; padding: 10px 16px; font-size: 11px; color: var(--text-dim); flex-wrap: wrap; }
.legend span { display: flex; align-items: center; gap: 5px; }
.legend i { width: 10px; height: 10px; border-radius: 2px; display: inline-block; }
.chart-area { padding: 0 16px 4px; height: 240px; position: relative; flex-shrink: 0; }
.volume-area { padding: 0 16px 8px; height: 70px; position: relative; flex-shrink: 0; }
.tradingview-area {
  min-height: 140px;
  padding: 0 16px 12px;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}
.tradingview-area > div:not(.tv-empty) {
  border-radius: 8px;
  overflow: hidden;
}
.tv-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  color: var(--text-dim);
  font-size: 13px;
  border: 1px dashed var(--border);
  border-radius: 8px;
  background: var(--panel-2);
  padding: 20px;
}

.tv-open-card {
  background: var(--panel-2);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 16px;
  text-align: center;
}
.tv-open-price {
  font-family: var(--mono);
  font-size: 24px;
  font-weight: 700;
}
.tv-open-sub {
  font-size: 11px; color: var(--text-dim); margin-top: 4px; font-family: var(--mono);
}
.tv-open-btn {
  display: inline-block;
  margin-top: 12px;
  padding: 10px 18px;
  background: var(--accent);
  color: #1a1505;
  font-weight: 700;
  font-size: 13px;
  border-radius: 6px;
  text-decoration: none;
  transition: filter 0.15s;
}
.tv-open-btn:hover { filter: brightness(1.1); }
.tv-open-note {
  margin-top: 12px; font-size: 11px; color: var(--text-dim); line-height: 1.5;
}
.zone-info {
  margin: 0 16px 16px; padding: 12px;
  background: var(--panel-2); border: 1px solid var(--border); border-radius: 8px;
  font-size: 12px;
  flex-shrink: 0;
}

/* Khối lưới chính: vùng mua / lãi tạm tính / mục tiêu / hỗ trợ */
.zone-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-bottom: 12px;
}
.zone-box {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 8px 10px;
}
.zone-box-wide { grid-column: 1 / -1; }
.zone-box-label {
  color: var(--text-dim); font-size: 10px;
  text-transform: uppercase; letter-spacing: 0.06em;
}
.zone-box-value {
  font-family: var(--mono); font-weight: 700; font-size: 14px; margin-top: 4px;
}
.v-pos { color: var(--buy); }
.v-neg { color: var(--sell); }
.v-buy { color: var(--buy); }

/* Khối chi tiết các mức giá theo công thức */
.zone-details {
  display: grid; grid-template-columns: 1fr 1fr; gap: 8px 16px;
  padding-top: 10px; border-top: 1px solid var(--border);
}
.zone-details .item .l { color: var(--text-dim); font-size: 10px; text-transform: uppercase; letter-spacing: 0.06em; }
.zone-details .item .v { font-family: var(--mono); font-weight: 600; margin-top: 2px; }

.zone-note {
  margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border);
  font-size: 12px; color: var(--text-dim); line-height: 1.5;
}
.zone-note b { color: var(--text); }
.zone-note-warn { color: var(--ma150); }

/* ===== AI Analysis section ===== */
.ai-section {
  margin: 0 16px 16px; padding: 12px;
  background: var(--panel-2); border: 1px solid var(--border); border-radius: 8px;
  font-size: 12px;
  flex-shrink: 0;
}
.ai-controls {
  display: flex; gap: 8px; margin-bottom: 8px;
}
.ai-controls select {
  flex: 1;
}
.ai-run-btn {
  background: var(--accent); color: #1a1505; border: none;
  border-radius: 6px; padding: 8px 14px; font-weight: 700; font-size: 13px;
  cursor: pointer; white-space: nowrap; transition: filter 0.15s;
}
.ai-run-btn:hover { filter: brightness(1.1); }
.ai-run-btn:disabled { opacity: 0.6; cursor: progress; }

.ai-provider-row { margin-bottom: 8px; }
.ai-provider-btn {
  flex: 1; background: var(--panel); color: var(--text-dim);
  border: 1px solid var(--border); border-radius: 6px; padding: 7px 10px;
  font-size: 11px; font-weight: 600; cursor: pointer; transition: all 0.15s;
}
.ai-provider-btn:hover { border-color: var(--accent-2); color: var(--text); }
.ai-provider-btn.active {
  background: rgba(79,143,247,0.15); border-color: var(--accent-2); color: var(--text);
}

.ai-apikey-row {
  display: flex; gap: 8px; margin-bottom: 6px;
}
.ai-apikey-row input {
  flex: 1; background: var(--panel); color: var(--text); border: 1px solid var(--border);
  border-radius: 6px; padding: 8px 10px; font-size: 12px; font-family: var(--mono);
}
.ai-save-key-btn {
  background: var(--panel); color: var(--text); border: 1px solid var(--border);
  border-radius: 6px; padding: 8px 14px; font-size: 12px; cursor: pointer;
}
.ai-save-key-btn:hover { border-color: var(--accent-2); }

.ai-apikey-note {
  font-size: 11px; color: var(--text-dim); line-height: 1.5; margin-bottom: 4px;
}
.ai-apikey-note a { color: var(--accent-2); }

.ai-result {
  margin-top: 10px;
}
.ai-result:empty { display: none; }
.ai-result-content {
  padding-top: 10px; border-top: 1px solid var(--border);
  font-size: 13px; line-height: 1.7; color: var(--text);
  white-space: pre-wrap;
}
.ai-result-content h1, .ai-result-content h2, .ai-result-content h3 {
  font-size: 13px; font-weight: 700; margin: 12px 0 4px; color: var(--accent);
}
.ai-result-content ul, .ai-result-content ol { padding-left: 20px; margin: 4px 0; }
.ai-result-error {
  color: var(--sell); padding-top: 10px; border-top: 1px solid var(--border);
}
.ai-result-loading {
  display: flex; align-items: center; gap: 8px; color: var(--text-dim);
  padding-top: 10px; border-top: 1px solid var(--border);
}
  border-top: 1px solid var(--border);
  padding: 12px 16px;
  max-height: 160px;
  overflow-y: auto;
  flex-shrink: 0;
}
.history-item {
  font-size: 11px; font-family: var(--mono); color: var(--text-dim);
  padding: 6px 8px; border-radius: 4px; cursor: pointer;
  display: flex; justify-content: space-between; align-items: center;
}
.history-item:hover { background: var(--panel-2); color: var(--text); }

footer {
  text-align: center; padding: 10px; font-size: 11px; color: var(--text-dim);
  border-top: 1px solid var(--border);
}

/* ===== Tabs ===== */
.tabs {
  display: flex;
  gap: 4px;
  padding: 0 16px;
  border-bottom: 1px solid var(--border);
  background: var(--panel);
}
.tab-btn {
  background: none;
  border: none;
  color: var(--text-dim);
  padding: 12px 18px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  transition: color 0.15s, border-color 0.15s;
}
.tab-btn:hover { color: var(--text); }
.tab-btn.active {
  color: var(--text);
  border-bottom-color: var(--accent);
}
.tab-page { display: none; }
.tab-page.active { display: block; }
/* ===== Tab page padding ===== */
#page-heatmap.active { padding: 16px; }
#page-macro.active { padding: 16px; }

/* ===== Macro page ===== */
.macro-page { max-width: 1200px; }
.macro-header {
  display: flex; align-items: flex-start; justify-content: space-between;
  gap: 16px; margin-bottom: 16px; flex-wrap: wrap;
}
.macro-header h2 { margin: 0; font-size: 18px; }
.macro-focus-row {
  display: flex; align-items: center; gap: 10px; margin-bottom: 10px; flex-wrap: wrap;
}
.macro-focus-label { font-size: 12px; color: var(--text-dim); white-space: nowrap; }
.macro-focus-btns { display: flex; gap: 6px; flex-wrap: wrap; }
.macro-focus-btn {
  background: var(--panel); color: var(--text-dim); border: 1px solid var(--border);
  border-radius: 6px; padding: 6px 14px; font-size: 12px; cursor: pointer;
  transition: all .15s;
}
.macro-focus-btn:hover { color: var(--text); border-color: var(--accent-2); }
.macro-focus-btn.active {
  background: rgba(79,143,247,0.15); border-color: var(--accent-2); color: var(--text); font-weight: 600;
}
.macro-provider-row {
  display: flex; align-items: center; gap: 8px; margin-bottom: 10px; flex-wrap: wrap;
}
.macro-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 8px;
}
@media (max-width: 900px) { .macro-grid { grid-template-columns: 1fr; } }
.macro-card {
  background: var(--panel); border: 1px solid var(--border); border-radius: var(--radius);
  padding: 16px; transition: border-color .15s;
}
.macro-card:hover { border-color: var(--accent-2); }
.macro-card-icon { font-size: 24px; margin-bottom: 8px; }
.macro-card-title { font-size: 14px; font-weight: 700; margin-bottom: 4px; }
.macro-card-desc { font-size: 12px; color: var(--text-dim); line-height: 1.5; margin-bottom: 10px; }
.macro-card-result { font-size: 13px; line-height: 1.7; }
.macro-card-result:empty { display: none; }
.macro-card-result h2, .macro-card-result h3 {
  font-size: 13px; font-weight: 700; color: var(--accent); margin: 10px 0 4px;
}
.macro-card-result p { margin: 4px 0; }
.macro-card-result ul { padding-left: 18px; margin: 4px 0; }
.macro-card-result li { margin: 3px 0; }
.macro-card-result b { color: var(--text); }
.macro-loading {
  display: flex; align-items: center; gap: 6px; color: var(--text-dim);
  font-size: 12px; padding: 8px 0;
}
.macro-error { color: var(--sell); font-size: 12px; padding: 8px 0; }
.macro-divider {
  margin: 8px 0; border: none; border-top: 1px solid var(--border);
}

/* ===== Heatmap ===== */
.heatmap-page {
  padding: 0;
}
.heatmap-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
  flex-wrap: wrap;
  gap: 10px;
}
.heatmap-header h2 {
  font-size: 16px;
  font-weight: 700;
}
.heatmap-legend {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 11px;
  color: var(--text-dim);
  font-family: var(--mono);
}
.heatmap-legend .scale {
  display: flex;
  height: 10px;
  width: 160px;
  border-radius: 4px;
  overflow: hidden;
}
.heatmap-legend .scale span { flex: 1; }

.heatmap-grid {
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  grid-auto-rows: 90px;
  gap: 3px;
}
.heatmap-cell {
  border-radius: 4px;
  display: flex;
  flex-direction: column;
  cursor: pointer;
  transition: outline 0.1s, filter 0.1s;
  overflow: hidden;
  min-height: 80px;
  position: relative;
}
.heatmap-cell:hover {
  outline: 2px solid rgba(255,255,255,0.5);
  outline-offset: -2px;
  filter: brightness(1.12);
}
.heatmap-cell .sector-name {
  font-size: 12px;
  font-weight: 600;
  color: rgba(255,255,255,0.95);
  line-height: 1.3;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.heatmap-cell .sector-name-vi {
  font-size: 10px;
  color: rgba(255,255,255,0.65);
  margin-top: 2px;
}
.heatmap-cell .sector-change {
  font-size: 14px;
  font-weight: 700;
  font-family: var(--mono);
  color: rgba(255,255,255,0.98);
  margin-top: 4px;
}

@media (max-width: 900px) {
  .heatmap-grid { grid-template-columns: repeat(6, 1fr); }
  .heatmap-cell { grid-column: span 2 !important; grid-row: span 1 !important; }
}

.heatmap-cell.selected {
  outline: 2px solid rgba(255,255,255,0.8) !important;
  outline-offset: -2px;
}

/* Nút chọn sàn heatmap */
.heatmap-market-btns { display: flex; gap: 6px; }
.heatmap-market-btn {
  background: var(--panel); color: var(--text-dim);
  border: 1px solid var(--border); border-radius: 6px;
  padding: 6px 12px; font-size: 12px; cursor: pointer; transition: all .15s;
}
.heatmap-market-btn:hover { color: var(--text); border-color: var(--accent-2); }
.heatmap-market-btn.active {
  background: rgba(79,143,247,0.15); border-color: var(--accent-2);
  color: var(--text); font-weight: 600;
}

/* Layout 2 cột heatmap */
.heatmap-layout {
  display: grid;
  grid-template-columns: 1fr 360px;
  gap: 16px;
  align-items: start;
}
@media (max-width: 1100px) {
  .heatmap-layout { grid-template-columns: 1fr; }
}
.heatmap-left { min-width: 0; }

/* Panel biểu đồ bên phải heatmap */
.heatmap-chart-panel {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  display: flex; flex-direction: column;
  overflow-y: auto;
  max-height: calc(100vh - 160px);
  position: sticky; top: 16px;
}
.heatmap-chart-header {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between;
  flex-shrink: 0;
}

/* Sector detail panel (giống Moomoo) */
.sector-detail-panel {
  margin-top: 16px;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
}
.sector-detail-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 14px 16px; border-bottom: 1px solid var(--border);
}
.sector-detail-name {
  font-size: 15px; font-weight: 700;
}
.sector-detail-sub {
  font-size: 12px; color: var(--text-dim); margin-top: 3px; font-family: var(--mono);
}
.sector-detail-close {
  background: none; border: 1px solid var(--border); color: var(--text-dim);
  border-radius: 6px; padding: 6px 12px; cursor: pointer; font-size: 12px;
}
.sector-detail-close:hover { color: var(--text); border-color: var(--text-dim); }
.sector-detail-table-wrap {
  overflow-x: auto; max-height: 400px; overflow-y: auto;
}
.sector-detail-table {
  width: 100%; border-collapse: collapse; font-size: 13px;
}
.sector-detail-table thead th {
  position: sticky; top: 0; background: var(--panel-2);
  text-align: left; padding: 10px 12px; font-size: 11px;
  text-transform: uppercase; letter-spacing: .06em; color: var(--text-dim);
  border-bottom: 1px solid var(--border); white-space: nowrap;
}
.sector-detail-table th.num,
.sector-detail-table td.num { text-align: right; }
.sector-detail-table tbody tr {
  border-bottom: 1px solid var(--border); transition: background .1s;
}
.sector-detail-table tbody tr:hover { background: var(--panel-2); }
.sector-detail-table td { padding: 10px 12px; }
.sd-code { font-family: var(--mono); font-weight: 600; }
.sd-up { color: var(--buy); font-weight: 600; }
.sd-down { color: var(--sell); font-weight: 600; }


::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 4px; }

.spin {
  display: inline-block; width: 12px; height: 12px;
  border: 2px solid rgba(255,255,255,0.3); border-top-color: #1a1505;
  border-radius: 50%; animation: spin 0.7s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
</style>
</head>
<body>

<header>
  <div class="brand">
    <span class="dot"></span>
    JP Screener
    <span class="sub">Bộ lọc cổ phiếu Nhật — đa phương pháp</span>
  </div>
  <div class="meta">
    <span id="dataStatus"><span class="status-dot status-mock"></span>Dữ liệu mẫu</span>
    <span id="lastUpdated">Chưa quét</span>
  </div>
</header>

<div class="tabs">
  <button class="tab-btn active" data-tab="screener">Bộ lọc cổ phiếu</button>
  <button class="tab-btn" data-tab="heatmap">Heatmap ngành</button>
  <button class="tab-btn" data-tab="macro">🌐 Vĩ mô</button>
</div>

<div class="tab-page active" id="page-screener">
<div class="layout">

  <!-- LEFT: phương pháp lọc -->
  <div class="panel">
    <div class="panel-header">
      <span>Phương pháp lọc</span>
      <span class="label">Chọn 1</span>
    </div>

    <div class="sector-section" style="border-top:none; border-bottom: 1px solid var(--border);">
      <label for="marketSelect">Sàn / Thị trường</label>
      <select id="marketSelect">
        <option value="jp">🇯🇵 Nhật Bản (TSE)</option>
        <option value="us">🇺🇸 Mỹ (NYSE/NASDAQ)</option>
        <option value="vn">🇻🇳 Việt Nam (HOSE)</option>
      </select>
    </div>

    <div class="method-list" id="methodList"></div>

    <div class="sector-section">
      <label for="sectorSelect">Ngành</label>
      <select id="sectorSelect"></select>
    </div>

    <button class="run-btn" id="runBtn">Quét cổ phiếu</button>
  </div>

  <!-- CENTER: bảng kết quả -->
  <div class="panel center-panel">
    <div class="panel-header">
      <span id="methodTitle">Kết quả lọc</span>
      <span class="label" id="methodTagLabel"></span>
    </div>
    <div class="summary-bar">
      <span id="summaryText">Chưa quét — chọn phương pháp và nhấn "Quét cổ phiếu"</span>
      <span id="summaryTime"></span>
    </div>
    <div class="table-wrap" id="tableWrap">
      <div class="empty-state">
        <div class="big">📊</div>
        <div>Chưa có kết quả.</div>
        <div>Chọn phương pháp lọc bên trái rồi nhấn "Quét cổ phiếu".</div>
      </div>
    </div>
  </div>

  <!-- RIGHT: biểu đồ -->
  <div class="panel chart-panel">
    <div class="chart-meta">
      <div class="ticker-name" id="chartName">Chưa chọn mã</div>
      <div class="ticker-code" id="chartCode">Nhấp vào một dòng trong bảng để xem biểu đồ</div>
    </div>
    <div class="legend">
      <span><i style="background: var(--buy)"></i>Tăng</span>
      <span><i style="background: var(--sell)"></i>Giảm</span>
      <span><i style="background: var(--accent-2)"></i>MA10</span>
      <span><i style="background: var(--ma150)"></i>MA150 (xu hướng)</span>
      <span><i style="background: #d4a73a"></i>Vùng mua</span>
      <span><i style="background: #b07adf"></i>Vùng thoát</span>
    </div>
    <div class="chart-area">
      <canvas id="priceChart" role="img" aria-label="Biểu đồ nến giá cổ phiếu với vùng mua (vàng) và vùng thoát (tím)"></canvas>
    </div>
    <div class="volume-area">
      <canvas id="volumeChart" role="img" aria-label="Biểu đồ khối lượng giao dịch"></canvas>
    </div>
    <div class="tradingview-area">
      <div id="tvChartContainer" class="tv-empty">
        <div>
          <div style="font-size:32px; margin-bottom:8px;">📈</div>
          <div>Nhấp vào một mã trong bảng để xem biểu đồ TradingView</div>
        </div>
      </div>
    </div>
    <div class="zone-info" id="zoneInfo" style="display:none;"></div>

    <div class="ai-section" id="aiSection" style="display:none;">
      <div class="panel-header" style="border:none; padding: 0 0 8px;">
        <span class="label" style="font-size:11px;">Phân tích AI</span>
      </div>

      <div class="ai-controls">
        <select id="aiMethodSelect">
          <option value="ichimoku">Tuyệt Kỹ Ichimoku</option>
          <option value="dow">Lý thuyết Dow</option>
          <option value="elliott">Sóng Elliott</option>
          <option value="smc">SMC (Smart Money)</option>
          <option value="wyckoff">Wyckoff Method</option>
          <option value="pattern">Mô hình giá kinh điển</option>
        </select>
        <button class="ai-run-btn" id="aiRunBtn">▶ Phân tích</button>
      </div>

      <div class="ai-provider-row">
        <label style="font-size:10px; text-transform:uppercase; letter-spacing:.06em; color:var(--text-dim); display:block; margin-bottom:6px;">AI Provider</label>
        <div style="display:flex; gap:6px;">
          <button class="ai-provider-btn active" data-provider="gemini" id="providerGemini">
            🆓 Gemini (miễn phí)
          </button>
          <button class="ai-provider-btn" data-provider="claude" id="providerClaude">
            💎 Claude (trả phí)
          </button>
        </div>
      </div>

      <div class="ai-apikey-row" id="aiApiKeyRow">
        <input type="password" id="aiApiKey" placeholder="Dán Gemini API key..." autocomplete="off" />
        <button class="ai-save-key-btn" id="aiSaveKeyBtn">Lưu</button>
      </div>
      <div class="ai-apikey-note" id="aiApiKeyNote">
        Gemini miễn phí — lấy key tại
        <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener noreferrer" id="aiKeyLink">aistudio.google.com</a>.
        API key chỉ lưu trong trình duyệt (localStorage), không gửi qua server nào khác.
      </div>

      <div class="ai-result" id="aiResult"></div>
    </div>

    <div class="history-section">
      <div class="panel-header" style="border:none; padding: 0 0 8px;">
        <span class="label" style="font-size:11px;">Lịch sử quét</span>
      </div>
      <div id="historyList"></div>
    </div>
  </div>

</div>
</div><!-- /page-screener -->

<div class="tab-page" id="page-heatmap">
  <div class="heatmap-page">

    <!-- Header: tiêu đề + chọn sàn + legend -->
    <div class="heatmap-header">
      <div>
        <h2 id="heatmapTitle">Heatmap ngành — Nhật Bản (TSE)</h2>
        <p style="font-size:12px; color:var(--text-dim); margin-top:2px;" id="heatmapTime">Chưa có dữ liệu</p>
      </div>
      <div style="display:flex; flex-direction:column; align-items:flex-end; gap:8px;">
        <!-- Chọn sàn -->
        <div class="heatmap-market-btns">
          <button class="heatmap-market-btn active" data-hmarket="jp">🇯🇵 Nhật</button>
          <button class="heatmap-market-btn" data-hmarket="us">🇺🇸 Mỹ</button>
          <button class="heatmap-market-btn" data-hmarket="vn">🇻🇳 Việt Nam</button>
        </div>
        <div class="heatmap-legend">
          <span>Giảm</span>
          <span class="scale">
            <span style="background:#0f4d3a;"></span>
            <span style="background:#1a6b4f;"></span>
            <span style="background:#2a2d33;"></span>
            <span style="background:#5c2a28;"></span>
            <span style="background:#7a2522;"></span>
            <span style="background:#9c1f1c;"></span>
          </span>
          <span>Tăng</span>
        </div>
      </div>
    </div>

    <!-- Layout 2 cột: heatmap + chart panel -->
    <div class="heatmap-layout">

      <!-- Cột trái: heatmap + danh sách ngành -->
      <div class="heatmap-left">
        <div class="heatmap-grid" id="heatmapGrid"></div>
        <p style="font-size:11px; color:var(--text-dim); margin-top:8px;">
          Quy ước: <span style="color:var(--buy)">đỏ = tăng</span>,
          <span style="color:var(--sell)">xanh = giảm</span>.
          Nhấp vào ô ngành để xem danh sách cổ phiếu và biểu đồ.
        </p>

        <!-- Bảng cổ phiếu trong ngành -->
        <div class="sector-detail-panel" id="sectorDetailPanel" style="display:none;">
          <div class="sector-detail-header">
            <div>
              <div class="sector-detail-name" id="sectorDetailName"></div>
              <div class="sector-detail-sub" id="sectorDetailSub"></div>
            </div>
            <button class="sector-detail-close" id="sectorDetailClose">✕ Đóng</button>
          </div>
          <div class="sector-detail-table-wrap">
            <table class="sector-detail-table">
              <thead>
                <tr>
                  <th>Mã</th>
                  <th>Tên</th>
                  <th class="num">Giá</th>
                  <th class="num">%</th>
                  <th class="num">±</th>
                  <th class="num">Khối lượng</th>
                </tr>
              </thead>
              <tbody id="sectorDetailBody"></tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- Cột phải: biểu đồ mã đang chọn -->
      <div class="heatmap-chart-panel" id="heatmapChartPanel" style="display:none;">
        <div class="heatmap-chart-header">
          <div>
            <div class="ticker-name" id="hmChartName">—</div>
            <div class="ticker-code" id="hmChartCode" style="font-size:12px; color:var(--text-dim); font-family:var(--mono);"></div>
          </div>
          <button class="sector-detail-close" id="hmChartClose">✕</button>
        </div>
        <div class="legend">
          <span><i style="background:var(--buy)"></i>Tăng</span>
          <span><i style="background:var(--sell)"></i>Giảm</span>
          <span><i style="background:var(--accent-2)"></i>MA10</span>
          <span><i style="background:var(--ma150)"></i>MA150</span>
          <span><i style="background:#d4a73a"></i>Vùng mua</span>
        </div>
        <div style="padding: 0 12px 4px; height: 260px; position:relative; flex-shrink:0;">
          <canvas id="hmPriceChart"></canvas>
        </div>
        <div style="padding: 0 12px 8px; height: 70px; position:relative; flex-shrink:0;">
          <canvas id="hmVolumeChart"></canvas>
        </div>
        <div class="tv-open-card" id="hmTvCard" style="margin:0 12px 12px; padding:10px 14px;">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;">
            <div>
              <div class="tv-open-price" id="hmPrice" style="font-size:18px;"></div>
              <div class="tv-open-sub" id="hmPriceSub"></div>
            </div>
            <a id="hmTvLink" href="#" target="_blank" rel="noopener noreferrer" class="tv-open-btn" style="font-size:12px; padding:7px 12px;">
              TradingView ↗
            </a>
          </div>
        </div>
        <div class="zone-info" id="hmZoneInfo" style="display:none; margin:0 12px 12px;"></div>
      </div>

    </div><!-- /heatmap-layout -->
  </div>
</div><!-- /page-heatmap -->

<div class="tab-page" id="page-macro">
  <div class="macro-page">

    <div class="macro-header">
      <div>
        <h2>🌐 Phân tích Vĩ mô</h2>
        <p style="font-size:12px; color:var(--text-dim); margin-top:4px;">
          AI phân tích các yếu tố kinh tế - chính trị toàn cầu ảnh hưởng đến xu hướng cổ phiếu
        </p>
      </div>
      <button class="ai-run-btn" id="macroRunBtn" style="min-width:140px;">🔍 Phân tích ngay</button>
    </div>

    <!-- Chọn góc phân tích -->
    <div class="macro-focus-row">
      <div class="macro-focus-label">Tiêu điểm phân tích:</div>
      <div class="macro-focus-btns">
        <button class="macro-focus-btn active" data-focus="global">🌍 Toàn cầu</button>
        <button class="macro-focus-btn" data-focus="jp">🇯🇵 Nhật Bản</button>
        <button class="macro-focus-btn" data-focus="us">🇺🇸 Mỹ</button>
        <button class="macro-focus-btn" data-focus="vn">🇻🇳 Việt Nam</button>
      </div>
    </div>

    <!-- Chọn AI provider -->
    <div class="macro-provider-row">
      <span style="font-size:11px; color:var(--text-dim); text-transform:uppercase; letter-spacing:.06em;">AI Provider:</span>
      <button class="ai-provider-btn active" data-macro-provider="gemini" id="macroProviderGemini">🆓 Gemini</button>
      <button class="ai-provider-btn" data-macro-provider="claude" id="macroProviderClaude">💎 Claude</button>
    </div>

    <!-- API key (ẩn nếu đã lưu) -->
    <div class="ai-apikey-row" id="macroApiKeyRow" style="display:flex; margin-bottom:8px;">
      <input type="password" id="macroApiKey" placeholder="Dán Gemini API key (AIza...)..." autocomplete="off" />
      <button class="ai-save-key-btn" id="macroSaveKeyBtn">Lưu</button>
    </div>
    <div class="ai-apikey-note" id="macroApiKeyNote" style="margin-bottom:12px;">
      Gemini <b>miễn phí</b> — lấy key tại
      <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener noreferrer">aistudio.google.com</a>.
    </div>

    <!-- Lưới 4 chủ đề vĩ mô -->
    <div class="macro-grid" id="macroGrid">
      <div class="macro-card" data-topic="monetary">
        <div class="macro-card-icon">🏦</div>
        <div class="macro-card-title">Chính sách tiền tệ</div>
        <div class="macro-card-desc">Lãi suất Fed, BOJ, NHNN · Lạm phát · Tỷ giá USD/JPY/VND</div>
        <div class="macro-card-result" id="macroResult-monetary"></div>
      </div>
      <div class="macro-card" data-topic="geopolitics">
        <div class="macro-card-icon">⚔️</div>
        <div class="macro-card-title">Địa chính trị & Thương mại</div>
        <div class="macro-card-desc">Căng thẳng Mỹ-Trung · Thuế quan · Chuỗi cung ứng · Xung đột</div>
        <div class="macro-card-result" id="macroResult-geopolitics"></div>
      </div>
      <div class="macro-card" data-topic="commodity">
        <div class="macro-card-icon">🛢️</div>
        <div class="macro-card-title">Hàng hóa & Năng lượng</div>
        <div class="macro-card-desc">Giá dầu · Vàng · Kim loại · Nông sản · OPEC</div>
        <div class="macro-card-result" id="macroResult-commodity"></div>
      </div>
      <div class="macro-card" data-topic="sector-impact">
        <div class="macro-card-icon">📊</div>
        <div class="macro-card-title">Tác động đến ngành cổ phiếu</div>
        <div class="macro-card-desc">Ngành nào được hưởng lợi · Ngành nào bị áp lực · Khuyến nghị theo dõi</div>
        <div class="macro-card-result" id="macroResult-sector-impact"></div>
      </div>
    </div>

  </div>
</div><!-- /page-macro -->

<footer id="appFooter">
  JP Screener v2 — Dữ liệu từ Yahoo Finance, có độ trễ 15-20 phút so với sàn thật. Không phải khuyến nghị đầu tư.
</footer>

<script>


/* ===================== data.js ===================== */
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
  console.log(`[loadStockData] called with market="${market}"`);
  if (USE_LIVE_DATA) {
    try {
      const url = `${API_BASE_URL}/api/stocks?market=${encodeURIComponent(market)}`;
      console.log(`[loadStockData] fetching: ${url}`);
      const res = await fetch(url);
      if (!res.ok) throw new Error("API trả về lỗi: " + res.status);
      const data = await res.json();
      if (Array.isArray(data) && data.length > 0) {
        console.log(`[loadStockData] got ${data.length} stocks, first: ${data[0]?.code}`);
        return data;
      }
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


/* ===================== sectors-data.js ===================== */
/*
 * sectors-data.js
 * ----------------
 * Dữ liệu cho trang Heatmap theo ngành (33 ngành phân loại TSE).
 *
 * Mỗi ngành có:
 *   - name: tên tiếng Nhật (giống ảnh gốc)
 *   - nameVi: tên tiếng Việt
 *   - change: % thay đổi trong ngày (số dương = tăng, số âm = giảm)
 *   - weight: trọng số hiển thị (ô lớn/nhỏ trong heatmap), tương đối theo
 *             vốn hóa thị trường của ngành đó
 *
 * MÀU SẮC: theo quy ước Nhật Bản — ĐỎ = TĂNG GIÁ, XANH LÁ = GIẢM GIÁ
 * (ngược với quy ước phương Tây).
 *
 * >>> THAY DỮ LIỆU THẬT <<<
 * Để dùng số liệu thật, thay nội dung mảng SECTOR_DATA bằng dữ liệu lấy
 * từ API (ví dụ tính % thay đổi trung bình theo vốn hóa của các mã trong
 * từng ngành, dựa trên dữ liệu Yahoo Finance ở backend/server.py).
 */

const SECTOR_DATA = [
  { name: "電気機器", nameVi: "Điện - Điện tử", change: 0.90, weight: 10 },
  { name: "銀行業", nameVi: "Ngân hàng", change: -1.34, weight: 9 },
  { name: "情報・通信業", nameVi: "CNTT - Viễn thông", change: -0.45, weight: 8 },
  { name: "卸売業", nameVi: "Bán buôn", change: -0.69, weight: 6 },
  { name: "輸送用機器", nameVi: "Thiết bị vận tải", change: -1.91, weight: 8 },
  { name: "機械", nameVi: "Máy móc", change: -1.02, weight: 6 },
  { name: "サービス業", nameVi: "Dịch vụ", change: -0.61, weight: 5 },
  { name: "医薬品", nameVi: "Dược phẩm", change: -0.87, weight: 5 },
  { name: "食料品", nameVi: "Thực phẩm", change: 1.62, weight: 5 },
  { name: "小売業", nameVi: "Bán lẻ", change: -0.50, weight: 5 },
  { name: "保険業", nameVi: "Bảo hiểm", change: -0.35, weight: 4 },
  { name: "陸運業", nameVi: "Vận tải đường bộ", change: -0.44, weight: 3 },
  { name: "不動産業", nameVi: "Bất động sản", change: -0.95, weight: 3 },
  { name: "建設業", nameVi: "Xây dựng", change: -1.50, weight: 3 },
  { name: "化学", nameVi: "Hóa chất", change: 1.09, weight: 5 },
  { name: "非鉄金属", nameVi: "Kim loại màu", change: -1.76, weight: 2 },
  { name: "その他製品", nameVi: "Sản phẩm khác", change: 0.73, weight: 2 },
  { name: "精密機器", nameVi: "Thiết bị chính xác", change: -0.39, weight: 2 },
  { name: "電気・ガス業", nameVi: "Điện - Gas", change: 0.43, weight: 2 },
  { name: "証券業", nameVi: "Chứng khoán", change: -0.20, weight: 2 },
  { name: "ゴム製品", nameVi: "Sản phẩm cao su", change: -0.30, weight: 1 },
  { name: "金属製品", nameVi: "Sản phẩm kim loại", change: -0.55, weight: 1 },
  { name: "海運業", nameVi: "Vận tải biển", change: 1.20, weight: 1 },
  { name: "ガラス・土石製品", nameVi: "Thủy tinh - Vật liệu xây dựng", change: -0.62, weight: 1 },
  { name: "鉄鋼", nameVi: "Thép", change: -0.85, weight: 1 },
  { name: "その他金融業", nameVi: "Tài chính khác", change: -0.10, weight: 1 },
  { name: "石油・石炭製品", nameVi: "Dầu mỏ - Than đá", change: -0.78, weight: 1 },
  { name: "倉庫・運輸関連業", nameVi: "Kho bãi - Vận tải liên quan", change: -0.25, weight: 1 },
  { name: "繊維製品", nameVi: "Dệt may", change: -0.40, weight: 1 },
  { name: "パルプ・紙", nameVi: "Bột giấy - Giấy", change: -0.33, weight: 1 },
  { name: "鉱業", nameVi: "Khai khoáng", change: 0.55, weight: 1 },
  { name: "農林業", nameVi: "Nông - Lâm nghiệp", change: -0.15, weight: 1 },
  { name: "空運業", nameVi: "Vận tải hàng không", change: -1.05, weight: 1 },
];

/*
 * loadSectorData()
 * ----------------
 * Trả về dữ liệu ngành. Hiện đang trả về dữ liệu mẫu ở trên.
 * Khi nối API thật, có thể đổi hàm này thành gọi fetch(...) tương tự
 * như loadStockData() trong data.js.
 */
async function loadSectorData() {
  return SECTOR_DATA;
}

/* ================================================================
 * Dữ liệu ngành Mỹ (S&P 500 sectors — 11 ngành GICS)
 * ================================================================ */
const SECTOR_DATA_US = [
  { name: "Information Technology", nameVi: "Công nghệ thông tin", change: 1.82, weight: 10 },
  { name: "Health Care", nameVi: "Chăm sóc sức khỏe", change: 0.45, weight: 8 },
  { name: "Financials", nameVi: "Tài chính", change: 0.93, weight: 8 },
  { name: "Consumer Discretionary", nameVi: "Tiêu dùng tùy ý", change: -0.31, weight: 7 },
  { name: "Communication Services", nameVi: "Dịch vụ truyền thông", change: 1.15, weight: 7 },
  { name: "Industrials", nameVi: "Công nghiệp", change: 0.27, weight: 6 },
  { name: "Consumer Staples", nameVi: "Tiêu dùng thiết yếu", change: -0.18, weight: 5 },
  { name: "Energy", nameVi: "Năng lượng", change: -1.24, weight: 4 },
  { name: "Utilities", nameVi: "Tiện ích công cộng", change: 0.62, weight: 3 },
  { name: "Real Estate", nameVi: "Bất động sản", change: -0.55, weight: 3 },
  { name: "Materials", nameVi: "Vật liệu", change: 0.38, weight: 3 },
];

/* ================================================================
 * Dữ liệu ngành Việt Nam (theo phân loại VN-Index)
 * ================================================================ */
const SECTOR_DATA_VN = [
  { name: "Ngân hàng", nameVi: "Banking", change: 0.85, weight: 10 },
  { name: "Bất động sản", nameVi: "Real Estate", change: -0.42, weight: 8 },
  { name: "Thực phẩm & Đồ uống", nameVi: "Food & Beverage", change: 0.31, weight: 6 },
  { name: "Thép & Vật liệu", nameVi: "Steel & Materials", change: 1.24, weight: 5 },
  { name: "Công nghệ", nameVi: "Technology", change: 0.67, weight: 4 },
  { name: "Dầu khí", nameVi: "Oil & Gas", change: -0.55, weight: 4 },
  { name: "Điện & Năng lượng", nameVi: "Power & Energy", change: 0.43, weight: 3 },
  { name: "Bán lẻ", nameVi: "Retail", change: -0.28, weight: 3 },
  { name: "Chứng khoán", nameVi: "Securities", change: 1.05, weight: 3 },
  { name: "Vận tải & Logistics", nameVi: "Transport & Logistics", change: 0.18, weight: 2 },
  { name: "Dệt may & Xuất khẩu", nameVi: "Textile & Export", change: -0.62, weight: 2 },
  { name: "Bảo hiểm", nameVi: "Insurance", change: 0.22, weight: 2 },
];

/* Trả về dữ liệu ngành theo thị trường */
async function loadSectorDataByMarket(market) {
  // Luôn gọi API thật — không dùng mock data cứng nữa
  try {
    const resp = await fetch(`/api/sectors?market=${market}`);
    if (resp.ok) {
      const data = await resp.json();
      if (Array.isArray(data) && data.length > 0) {
        return data;
      }
    }
  } catch (e) {
    console.warn("Không gọi được /api/sectors, dùng dữ liệu mẫu:", e);
  }
  // Fallback về mock nếu backend lỗi
  if (market === "us") return SECTOR_DATA_US;
  if (market === "vn") return SECTOR_DATA_VN;
  return SECTOR_DATA;
}


/* ===================== methods.js ===================== */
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

/* ===================== ai-prompts.js ===================== */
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


/* ===================== app.js ===================== */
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

/* ===================== heatmap.js ===================== */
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

</script>
</body>
</html>

"""


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    print(f"Dang khoi dong... mo trinh duyet va vao: http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=debug)
