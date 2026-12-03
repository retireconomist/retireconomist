#!/usr/bin/env python3
"""Fetch stock data from Yahoo Finance and save to data.json."""
import json, time, datetime, urllib.request, urllib.parse, sys, http.cookiejar

STOCKS = [
    {"sym": "^KS11",     "name": "KOSPI 지수"},
    {"sym": "005930.KS", "name": "삼성전자"},
    {"sym": "000660.KS", "name": "SK하이닉스"},
    {"sym": "^GSPC",     "name": "S&P 500"},
    {"sym": "NVDA",      "name": "NVIDIA"},
    {"sym": "AAPL",      "name": "Apple"},
    {"sym": "TSLA",      "name": "Tesla"},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json,*/*",
}

# Use a cookie jar so Yahoo crumb handshake works
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
for k, v in HEADERS.items():
    opener.addheaders = [(k, v)]

crumb = None

def get_crumb():
    global crumb
    if crumb:
        return crumb
    opener.open("https://finance.yahoo.com/")
    req = urllib.request.Request("https://query2.finance.yahoo.com/v1/test/getcrumb", headers=HEADERS)
    crumb = opener.open(req).read().decode()
    print(f"Crumb: {crumb}")
    return crumb

def fetch_stock(sym):
    c = get_crumb()
    url = (f"https://query2.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(sym)}?interval=1d&range=3mo&crumb={urllib.parse.quote(c)}")
    req = urllib.request.Request(url, headers=HEADERS)
    with opener.open(req, timeout=15) as r:
        j = json.loads(r.read())
    res = j["chart"]["result"][0]
    closes = res["indicators"]["quote"][0]["close"]
    timestamps = res["timestamp"]
    pts = [{"x": int(t) * 1000, "y": c}
           for t, c in zip(timestamps, closes) if c is not None]
    meta = res["meta"]
    return {"pts": pts, "price": meta["regularMarketPrice"], "prev": meta["chartPreviousClose"]}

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
            crumb = None  # reset crumb on error
            if attempt < 2:
                time.sleep(3)
    time.sleep(0.3)

with open("data.json", "w", encoding="utf-8") as f:
    json.dump({"updated": datetime.datetime.utcnow().isoformat() + "Z", "stocks": result}, f, ensure_ascii=False)

print(f"data.json updated with {len(result)}/{len(STOCKS)} stocks")
if len(result) < len(STOCKS):
    sys.exit(1)
