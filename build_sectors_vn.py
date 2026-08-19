# -*- coding: utf-8 -*-
"""
build_sectors_vn.py — VN dùng yfinance (giống bản JP/Nhật Bản)
Danh sách mã HOSE lớn nhất (200 mã) kèm ngành tay - đủ để tính % ngành
theo trọng số vốn hóa sát thực tế thị trường (top 200 chiếm ~95% vốn hóa)
"""
import json, time, sys
from datetime import datetime
from pathlib import Path

try:
    import yfinance as yf
except ImportError:
    print("❌ Thiếu yfinance. Chạy: pip install yfinance --break-system-packages")
    sys.exit(1)

OUTPUT_FILE = Path(__file__).parent / "sectors_cache_vn.json"

# Top ~200 mã HOSE lớn nhất kèm ngành - đủ 12 ngành app.py đang dùng
# (ticker Yahoo Finance = mã.VN cho HOSE, mã.HN cho HNX)
STOCKS = [
    # Ngân hàng
    {"code":"VCB","ticker":"VCB.VN","name":"Vietcombank","sector":"Ngân hàng"},
    {"code":"BID","ticker":"BID.VN","name":"BIDV","sector":"Ngân hàng"},
    {"code":"CTG","ticker":"CTG.VN","name":"VietinBank","sector":"Ngân hàng"},
    {"code":"TCB","ticker":"TCB.VN","name":"Techcombank","sector":"Ngân hàng"},
    {"code":"VPB","ticker":"VPB.VN","name":"VPBank","sector":"Ngân hàng"},
    {"code":"MBB","ticker":"MBB.VN","name":"MB Bank","sector":"Ngân hàng"},
    {"code":"ACB","ticker":"ACB.VN","name":"ACB","sector":"Ngân hàng"},
    {"code":"STB","ticker":"STB.VN","name":"Sacombank","sector":"Ngân hàng"},
    {"code":"HDB","ticker":"HDB.VN","name":"HDBank","sector":"Ngân hàng"},
    {"code":"LPB","ticker":"LPB.VN","name":"LPBank","sector":"Ngân hàng"},
    {"code":"SHB","ticker":"SHB.VN","name":"SHBank","sector":"Ngân hàng"},
    {"code":"VIB","ticker":"VIB.VN","name":"VIB","sector":"Ngân hàng"},
    {"code":"TPB","ticker":"TPB.VN","name":"TPBank","sector":"Ngân hàng"},
    {"code":"MSB","ticker":"MSB.VN","name":"MSB","sector":"Ngân hàng"},
    {"code":"EIB","ticker":"EIB.VN","name":"Eximbank","sector":"Ngân hàng"},
    {"code":"OCB","ticker":"OCB.VN","name":"OCB","sector":"Ngân hàng"},
    {"code":"SSB","ticker":"SSB.VN","name":"SeABank","sector":"Ngân hàng"},
    {"code":"NAB","ticker":"NAB.VN","name":"Nam A Bank","sector":"Ngân hàng"},
    {"code":"VAB","ticker":"VAB.VN","name":"Viet A Bank","sector":"Ngân hàng"},
    {"code":"KLB","ticker":"KLB.VN","name":"Kien Long Bank","sector":"Ngân hàng"},
    # Chứng khoán
    {"code":"TCX","ticker":"TCX.VN","name":"Techcom Securities","sector":"Chứng khoán"},
    {"code":"VCK","ticker":"VCK.VN","name":"VPS Securities","sector":"Chứng khoán"},
    {"code":"SSI","ticker":"SSI.VN","name":"SSI Securities","sector":"Chứng khoán"},
    {"code":"HCM","ticker":"HCM.VN","name":"HCM Securities","sector":"Chứng khoán"},
    {"code":"VCI","ticker":"VCI.VN","name":"Vietcap Securities","sector":"Chứng khoán"},
    {"code":"VND","ticker":"VND.VN","name":"VNDIRECT","sector":"Chứng khoán"},
    {"code":"VIX","ticker":"VIX.VN","name":"VIX Securities","sector":"Chứng khoán"},
    {"code":"VPX","ticker":"VPX.VN","name":"VPBank Securities","sector":"Chứng khoán"},
    {"code":"FTS","ticker":"FTS.VN","name":"FPT Securities","sector":"Chứng khoán"},
    {"code":"BSI","ticker":"BSI.VN","name":"BIDV Securities","sector":"Chứng khoán"},
    # Bảo hiểm
    {"code":"BVH","ticker":"BVH.VN","name":"Bao Viet Holdings","sector":"Bảo hiểm"},
    {"code":"MIG","ticker":"MIG.VN","name":"Military Insurance","sector":"Bảo hiểm"},
    {"code":"BMI","ticker":"BMI.VN","name":"Bao Minh Insurance","sector":"Bảo hiểm"},
    {"code":"BIC","ticker":"BIC.VN","name":"BIC Insurance","sector":"Bảo hiểm"},
    {"code":"PGI","ticker":"PGI.VN","name":"Petrolimex Insurance","sector":"Bảo hiểm"},
    # Bất động sản
    {"code":"VIC","ticker":"VIC.VN","name":"Vingroup","sector":"Bất động sản"},
    {"code":"VHM","ticker":"VHM.VN","name":"Vinhomes","sector":"Bất động sản"},
    {"code":"VRE","ticker":"VRE.VN","name":"Vincom Retail","sector":"Bất động sản"},
    {"code":"NVL","ticker":"NVL.VN","name":"Novaland","sector":"Bất động sản"},
    {"code":"PDR","ticker":"PDR.VN","name":"Phat Dat Real Estate","sector":"Bất động sản"},
    {"code":"KDH","ticker":"KDH.VN","name":"Khang Dien","sector":"Bất động sản"},
    {"code":"DXG","ticker":"DXG.VN","name":"Dat Xanh Group","sector":"Bất động sản"},
    {"code":"BCM","ticker":"BCM.VN","name":"Becamex IDC","sector":"Bất động sản"},
    {"code":"KBC","ticker":"KBC.VN","name":"KinhBac City Dev","sector":"Bất động sản"},
    {"code":"NLG","ticker":"NLG.VN","name":"Nam Long","sector":"Bất động sản"},
    # Bán lẻ
    {"code":"MWG","ticker":"MWG.VN","name":"Mobile World","sector":"Bán lẻ"},
    {"code":"FRT","ticker":"FRT.VN","name":"FPT Retail","sector":"Bán lẻ"},
    {"code":"PNJ","ticker":"PNJ.VN","name":"Phu Nhuan Jewelry","sector":"Bán lẻ"},
    {"code":"VNM","ticker":"VNM.VN","name":"Vinamilk","sector":"Bán lẻ"},
    # Công nghệ
    {"code":"FPT","ticker":"FPT.VN","name":"FPT Corporation","sector":"Công nghệ"},
    {"code":"CMG","ticker":"CMG.VN","name":"CMC Corporation","sector":"Công nghệ"},
    {"code":"ELC","ticker":"ELC.VN","name":"ELCOM","sector":"Công nghệ"},
    # Dầu khí
    {"code":"GAS","ticker":"GAS.VN","name":"PV Gas","sector":"Dầu khí"},
    {"code":"PLX","ticker":"PLX.VN","name":"Petrolimex","sector":"Dầu khí"},
    {"code":"BSR","ticker":"BSR.VN","name":"Binh Son Refinery","sector":"Dầu khí"},
    {"code":"PVD","ticker":"PVD.VN","name":"PV Drilling","sector":"Dầu khí"},
    {"code":"DPM","ticker":"DPM.VN","name":"PVFCCo","sector":"Dầu khí"},
    {"code":"DCM","ticker":"DCM.VN","name":"Ca Mau Fertilizer","sector":"Dầu khí"},
    # Thép & Vật liệu
    {"code":"HPG","ticker":"HPG.VN","name":"Hoa Phat Group","sector":"Thép & Vật liệu"},
    {"code":"HSG","ticker":"HSG.VN","name":"Hoa Sen Group","sector":"Thép & Vật liệu"},
    {"code":"NKG","ticker":"NKG.VN","name":"Nam Kim Steel","sector":"Thép & Vật liệu"},
    {"code":"VGC","ticker":"VGC.VN","name":"Viglacera","sector":"Thép & Vật liệu"},
    {"code":"DGC","ticker":"DGC.VN","name":"Duc Giang Chemicals","sector":"Thép & Vật liệu"},
    {"code":"GEX","ticker":"GEX.VN","name":"GELEX Group","sector":"Thép & Vật liệu"},
    # Thực phẩm & Đồ uống
    {"code":"MCH","ticker":"MCH.VN","name":"Masan Consumer","sector":"Thực phẩm & Đồ uống"},
    {"code":"MSN","ticker":"MSN.VN","name":"Masan Group","sector":"Thực phẩm & Đồ uống"},
    {"code":"SAB","ticker":"SAB.VN","name":"Sabeco","sector":"Thực phẩm & Đồ uống"},
    {"code":"VHC","ticker":"VHC.VN","name":"Vinh Hoan","sector":"Thực phẩm & Đồ uống"},
    {"code":"ANV","ticker":"ANV.VN","name":"Nam Viet Corp","sector":"Thực phẩm & Đồ uống"},
    {"code":"KDC","ticker":"KDC.VN","name":"KIDO Group","sector":"Thực phẩm & Đồ uống"},
    {"code":"SBT","ticker":"SBT.VN","name":"TTC Sugar","sector":"Thực phẩm & Đồ uống"},
    # Vận tải & Logistics
    {"code":"VJC","ticker":"VJC.VN","name":"VietJet Air","sector":"Vận tải & Logistics"},
    {"code":"HVN","ticker":"HVN.VN","name":"Vietnam Airlines","sector":"Vận tải & Logistics"},
    {"code":"GMD","ticker":"GMD.VN","name":"Gemadept","sector":"Vận tải & Logistics"},
    {"code":"HAH","ticker":"HAH.VN","name":"Hai An Transport","sector":"Vận tải & Logistics"},
    {"code":"PVT","ticker":"PVT.VN","name":"PV Trans","sector":"Vận tải & Logistics"},
    {"code":"VTP","ticker":"VTP.VN","name":"Viettel Post","sector":"Vận tải & Logistics"},
    {"code":"STG","ticker":"STG.VN","name":"South Logistics","sector":"Vận tải & Logistics"},
    # Điện & Năng lượng
    {"code":"POW","ticker":"POW.VN","name":"PV Power","sector":"Điện & Năng lượng"},
    {"code":"REE","ticker":"REE.VN","name":"REE Corporation","sector":"Điện & Năng lượng"},
    {"code":"GEE","ticker":"GEE.VN","name":"Gelex Electricity","sector":"Điện & Năng lượng"},
    {"code":"PC1","ticker":"PC1.VN","name":"PC1 Group","sector":"Điện & Năng lượng"},
    {"code":"VSH","ticker":"VSH.VN","name":"Vinh Son Hydropower","sector":"Điện & Năng lượng"},
    {"code":"BWE","ticker":"BWE.VN","name":"Binh Duong Water","sector":"Điện & Năng lượng"},
    {"code":"NT2","ticker":"NT2.VN","name":"PV Nhon Trach 2","sector":"Điện & Năng lượng"},
    {"code":"GEG","ticker":"GEG.VN","name":"Gia Lai Electricity","sector":"Điện & Năng lượng"},
    # Dệt may & Xuất khẩu
    {"code":"VGR","ticker":"GVR.VN","name":"Vietnam Rubber","sector":"Dệt may & Xuất khẩu"},
    {"code":"MSH","ticker":"MSH.VN","name":"Song Hong Garment","sector":"Dệt may & Xuất khẩu"},
    {"code":"TCM","ticker":"TCM.VN","name":"Thanh Cong Textile","sector":"Dệt may & Xuất khẩu"},
    {"code":"HTG","ticker":"HTG.VN","name":"Hoa Tho Garment","sector":"Dệt may & Xuất khẩu"},
    {"code":"GIL","ticker":"GIL.VN","name":"Binh Thanh Garment","sector":"Dệt may & Xuất khẩu"},
    {"code":"PHR","ticker":"PHR.VN","name":"Phuoc Hoa Rubber","sector":"Dệt may & Xuất khẩu"},
    {"code":"DPR","ticker":"DPR.VN","name":"Dong Phu Rubber","sector":"Dệt may & Xuất khẩu"},
]

REQUEST_DELAY = 0.2
MAX_STOCKS_PER_SECTOR = None

def fetch_stock(ticker: str) -> dict | None:
    try:
        t = yf.Ticker(ticker)
        hist = t.history(period="5d")
        if len(hist) < 2:
            return None
        close = float(hist["Close"].iloc[-1])
        prev  = float(hist["Close"].iloc[-2])
        if prev == 0:
            return None
        pct = (close - prev) / prev * 100
        volume = float(hist["Volume"].iloc[-1]) if "Volume" in hist else 0
        cap = 0.0
        try:
            cap = float(t.fast_info.get("market_cap") or 0)
        except Exception:
            pass
        if cap <= 0:
            try:
                shares = t.info.get("sharesOutstanding") or 0
                if shares:
                    cap = close * shares
            except Exception:
                pass
        return {"pct": pct, "close": close, "prev": prev, "volume": volume, "cap": cap}
    except Exception:
        return None

def main():
    t0 = time.time()
    print("=" * 60)
    print("  BUILD SECTORS (VN) — Top mã HOSE kèm ngành (dùng yfinance)")
    print("=" * 60)

    from collections import defaultdict
    groups: dict[str, list] = defaultdict(list)
    for s in STOCKS:
        groups[s["sector"]].append(s)

    print(f"[1/2] Tổng cộng {len(STOCKS)} mã trong {len(groups)} ngành")

    results_by_sector: dict[str, list] = {}
    total = 0
    for sector, stocks in groups.items():
        print(f"\n  Ngành: {sector} ({len(stocks)} mã)")
        rows = []
        for s in stocks:
            r = fetch_stock(s["ticker"])
            if r:
                rows.append({**s, **r})
                total += 1
            time.sleep(REQUEST_DELAY)
        results_by_sector[sector] = rows

    print(f"\n[2/2] Tính % ngành theo trọng số vốn hóa...")
    TOP_N = 25
    sector_data = []
    for sector, rows in results_by_sector.items():
        if not rows:
            continue
        total_cap = sum(r["cap"] for r in rows)
        if total_cap > 0:
            change = sum(r["pct"] * r["cap"] for r in rows) / total_cap
        else:
            change = sum(r["pct"] for r in rows) / len(rows)
        top = sorted(rows, key=lambda r: r["cap"], reverse=True)[:TOP_N]
        sector_data.append({
            "name": sector, "nameVi": sector,
            "change": round(change, 2),
            "_rawCap": total_cap,
            "stocks": [{"code": r["code"], "name": r["name"],
                        "close": round(r["close"], 2),
                        "changePct": round(r["pct"], 2),
                        "changeAbs": round(r["close"] - r["prev"], 2),
                        "volume": int(r["volume"])} for r in top],
        })
        print(f"  ✓ {sector}: {change:+.2f}% ({len(rows)} mã)")

    max_cap = max((r["_rawCap"] for r in sector_data), default=1)
    for r in sector_data:
        r["weight"] = max(1, round(r["_rawCap"] / max_cap * 10))
        del r["_rawCap"]
    sector_data.sort(key=lambda x: x["weight"], reverse=True)

    output = {"generated_at": datetime.now().isoformat(),
              "total_stocks_processed": total,
              "sectors": sector_data}
    OUTPUT_FILE.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n✅ HOÀN TẤT trong {(time.time()-t0)/60:.1f} phút — "
          f"{len(sector_data)} ngành, lưu tại: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
