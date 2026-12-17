import json, sys, urllib.parse, urllib.request, pandas as pd
out = sys.argv[1] if len(sys.argv) > 1 else str(__import__("pathlib").Path(__file__).resolve().parent / "data")
__import__("os").makedirs(out, exist_ok=True)
def get(sym, interval, extra):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval={interval}&{extra}"
    j = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})))["chart"]["result"][0]
    q = j["indicators"]["quote"][0]
    df = pd.DataFrame({"ts": j["timestamp"], "o": q["open"], "h": q["high"], "l": q["low"], "c": q["close"], "v": q["volume"]})
    return df.dropna(subset=["o", "h", "l", "c"]).drop_duplicates("ts", keep="last")
for sym in ["NQ=F", "^NDX", "GC=F", "GLD", "QQQ"]:
    n = sym.replace("^", "").replace("=", "_")
    h = get(sym, "60m", "range=730d"); h.to_csv(f"{out}/{n}_1h.csv", index=False)
    d = get(sym, "1d", "period1=1262304000&period2=1798000000"); d.to_csv(f"{out}/{n}_1d.csv", index=False)
    print(sym, len(h), len(d))
