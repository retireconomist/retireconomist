#!/usr/bin/env python3
"""Fetch stock data via yfinance and save to data.json."""
import json, datetime, sys, time

STOCKS = [
    {"sym": "^KS11",     "name": "KOSPI 지수"},
    {"sym": "005930.KS", "name": "삼성전자"},
    {"sym": "000660.KS", "name": "SK하이닉스"},
    {"sym": "^GSPC",     "name": "S&P 500"},
    {"sym": "NVDA",      "name": "NVIDIA"},
    {"sym": "AAPL",      "name": "Apple"},
    {"sym": "TSLA",      "name": "Tesla"},
]

import yfinance as yf

def fetch_stock(sym):
    ticker = yf.Ticker(sym)
    hist = ticker.history(period="3mo", interval="1d")
    if hist.empty:
        raise ValueError("Empty history")

    pts = []
    for ts, row in hist.iterrows():
        c = row.get("Close")
        if c is not None and c == c:  # not NaN
            pts.append({"x": int(ts.timestamp()) * 1000, "y": float(c)})

    if not pts:
        raise ValueError("No valid data points")

    info = ticker.fast_info
    price = float(info.last_price) if getattr(info, "last_price", None) else pts[-1]["y"]
    prev  = float(info.previous_close) if getattr(info, "previous_close", None) else (pts[-2]["y"] if len(pts) >= 2 else price)
    return {"pts": pts, "price": price, "prev": prev}

result = {}
for stock in STOCKS:
    sym = stock["sym"]
    for attempt in range(3):
        try:
            d = fetch_stock(sym)
            result[sym] = {**d, "name": stock["name"]}
            print(f"OK  {sym}: {d['price']}")
            break
        except Exception as e:
            print(f"ERR {sym} (try {attempt+1}): {e}", file=sys.stderr)
            if attempt < 2:
                time.sleep(5)
    time.sleep(1)

with open("data.json", "w", encoding="utf-8") as f:
    json.dump({"updated": datetime.datetime.utcnow().isoformat() + "Z", "stocks": result}, f, ensure_ascii=False)

print(f"data.json updated with {len(result)}/{len(STOCKS)} stocks")
if len(result) < len(STOCKS):
    sys.exit(1)
