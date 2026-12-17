import json, sys, urllib.parse, urllib.request, pandas as pd
out = sys.argv[1] if len(sys.argv) > 1 else str(__import__("pathlib").Path(__file__).resolve().parent / "data")
__import__("os").makedirs(out, exist_ok=True)
for sym in ["^NDX", "QQQ", "GC=F", "MNQ=F", "NQ=F"]:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?period1=1104537600&period2=1798000000&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    j = json.load(urllib.request.urlopen(req))["chart"]["result"][0]
    q = j["indicators"]["quote"][0]
    df = pd.DataFrame({"date": pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date,
                       "o": q["open"], "h": q["high"], "l": q["low"], "c": q["close"], "v": q["volume"]}).dropna(subset=["o","h","l","c"])
    df = df.drop_duplicates("date", keep="last")
    name = sym.replace("^", "").replace("=", "_")
    df.to_csv(f"{out}/{name}.csv", index=False)
    print(sym, len(df), df.date.iloc[0], df.date.iloc[-1])
