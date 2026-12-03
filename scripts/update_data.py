#!/usr/bin/env python3
"""Fetch stock data: Naver Finance (Korean) + Stooq CSV (US)."""
import json, datetime, sys, time, ssl, urllib.request, urllib.parse
from xml.etree import ElementTree as ET

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
ctx = ssl.create_default_context()

STOCKS = [
    {"sym": "^KS11",     "name": "KOSPI 지수",  "src": "naver_idx", "code": "KOSPI"},
    {"sym": "005930.KS", "name": "삼성전자",     "src": "naver",     "code": "005930"},
    {"sym": "000660.KS", "name": "SK하이닉스",   "src": "naver",     "code": "000660"},
    {"sym": "^GSPC",     "name": "S&P 500",      "src": "stooq",     "code": "^spx"},
    {"sym": "NVDA",      "name": "NVIDIA",        "src": "stooq",     "code": "nvda.us"},
    {"sym": "AAPL",      "name": "Apple",         "src": "stooq",     "code": "aapl.us"},
    {"sym": "TSLA",      "name": "Tesla",         "src": "stooq",     "code": "tsla.us"},
]

def req(url):
    r = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(r, timeout=15, context=ctx) as resp:
        return resp.read().decode("utf-8", errors="replace")

def fetch_naver(code, is_index=False):
    """Naver Finance chart API — returns Korean stock history."""
    sym = code if is_index else code
    url = f"https://fchart.stock.naver.com/sise.nhn?symbol={sym}&timeframe=day&count=90&requestType=0"
    xml = req(url)
    root = ET.fromstring(xml)
    pts = []
    for item in root.findall(".//item"):
        parts = item.get("data", "").split("|")
        if len(parts) >= 5 and parts[4] not in ("", "0"):
            ts = int(datetime.datetime.strptime(parts[0], "%Y%m%d").timestamp()) * 1000
            pts.append({"x": ts, "y": float(parts[4])})
    if not pts:
        raise ValueError("Naver returned no data")
    pts.sort(key=lambda p: p["x"])
    return {"pts": pts, "price": pts[-1]["y"], "prev": pts[-2]["y"] if len(pts) >= 2 else pts[-1]["y"]}

def fetch_stooq(code):
    """Stooq CSV API — no auth required."""
    end   = datetime.date.today()
    start = end - datetime.timedelta(days=95)
    url = (f"https://stooq.com/q/d/l/?s={urllib.parse.quote(code)}&i=d"
           f"&d1={start.strftime('%Y%m%d')}&d2={end.strftime('%Y%m%d')}")
    csv = req(url)
    lines = [l for l in csv.strip().splitlines() if l and "No data" not in l]
    if len(lines) < 2:
        raise ValueError(f"Stooq returned no data for {code}")
    pts = []
    for line in lines[1:]:
        parts = line.split(",")
        if len(parts) >= 5 and parts[4] not in ("null", ""):
            ts = int(datetime.datetime.strptime(parts[0], "%Y-%m-%d").timestamp()) * 1000
            pts.append({"x": ts, "y": float(parts[4])})
    if not pts:
        raise ValueError("Stooq CSV had no valid rows")
    pts.sort(key=lambda p: p["x"])
    return {"pts": pts, "price": pts[-1]["y"], "prev": pts[-2]["y"] if len(pts) >= 2 else pts[-1]["y"]}

result = {}
for stock in STOCKS:
    sym = stock["sym"]
    for attempt in range(3):
        try:
            if stock["src"] == "naver_idx":
                d = fetch_naver(stock["code"], is_index=True)
            elif stock["src"] == "naver":
                d = fetch_naver(stock["code"])
            else:
                d = fetch_stooq(stock["code"])
            result[sym] = {**d, "name": stock["name"]}
            print(f"OK  {sym}: {d['price']}")
            break
        except Exception as e:
            print(f"ERR {sym} (try {attempt+1}): {e}", file=sys.stderr)
            if attempt < 2:
                time.sleep(5)
    time.sleep(1)

with open("data.json", "w", encoding="utf-8") as f:
    json.dump({"updated": datetime.datetime.now(datetime.timezone.utc).isoformat(), "stocks": result}, f, ensure_ascii=False)

n = len(result)
print(f"data.json updated with {n}/{len(STOCKS)} stocks")
if n < len(STOCKS):
    sys.exit(1)
