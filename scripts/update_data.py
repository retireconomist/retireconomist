#!/usr/bin/env python3
"""Fetch stock data via Naver Finance (Korean + overseas)."""
import json, datetime, sys, time, ssl, urllib.request
from xml.etree import ElementTree as ET

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
ctx = ssl.create_default_context()

STOCKS = [
    {"sym": "^KS11",     "name": "KOSPI 지수",   "code": "KOSPI"},
    {"sym": "005930.KS", "name": "삼성전자",      "code": "005930"},
    {"sym": "000660.KS", "name": "SK하이닉스",    "code": "000660"},
    {"sym": "SPY",       "name": "S&P 500 (SPY)", "code": "NAS:SPY"},
    {"sym": "NVDA",      "name": "NVIDIA",         "code": "NAS:NVDA"},
    {"sym": "AAPL",      "name": "Apple",           "code": "NAS:AAPL"},
    {"sym": "TSLA",      "name": "Tesla",           "code": "NAS:TSLA"},
]

def req(url):
    r = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(r, timeout=15, context=ctx) as resp:
        return resp.read().decode("utf-8", errors="replace")

def fetch_naver(code):
    url = f"https://fchart.stock.naver.com/sise.nhn?symbol={code}&timeframe=day&count=90&requestType=0"
    xml = req(url)
    root = ET.fromstring(xml)
    pts = []
    for item in root.findall(".//item"):
        parts = item.get("data", "").split("|")
        if len(parts) >= 5 and parts[4] not in ("", "0"):
            ts = int(datetime.datetime.strptime(parts[0], "%Y%m%d").timestamp()) * 1000
            pts.append({"x": ts, "y": float(parts[4])})
    if not pts:
        raise ValueError(f"Naver returned no data for {code}")
    pts.sort(key=lambda p: p["x"])
    return {"pts": pts, "price": pts[-1]["y"], "prev": pts[-2]["y"] if len(pts) >= 2 else pts[-1]["y"]}

# Load existing data.json to preserve stocks that succeed later but fail now
try:
    with open("data.json", encoding="utf-8") as f:
        existing = json.load(f).get("stocks", {})
except Exception:
    existing = {}

result = dict(existing)  # start from previous data
ok, fail = 0, 0

for stock in STOCKS:
    sym = stock["sym"]
    for attempt in range(3):
        try:
            d = fetch_naver(stock["code"])
            result[sym] = {**d, "name": stock["name"]}
            print(f"OK  {sym}: {d['price']}")
            ok += 1
            break
        except Exception as e:
            print(f"ERR {sym} (try {attempt+1}): {e}", file=sys.stderr)
            if attempt < 2:
                time.sleep(5)
    else:
        fail += 1
    time.sleep(1)

with open("data.json", "w", encoding="utf-8") as f:
    json.dump({"updated": datetime.datetime.now(datetime.timezone.utc).isoformat(), "stocks": result}, f, ensure_ascii=False)

print(f"data.json updated: {ok} OK, {fail} failed (total {len(result)} stocks in file)")
if ok == 0:
    sys.exit(1)  # exit 1 only if ALL stocks failed
