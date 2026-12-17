"""QQQ regular-session bars from Yahoo: 1-minute (last 30 days, in 7-day chunks), 5-minute (last 60 days),
1-hour (all of 2026). Yahoo keeps no older 1- and 5-minute history."""
import json, time, urllib.request
from pathlib import Path
import pandas as pd
OUT = Path(__file__).resolve().parent / "data"; OUT.mkdir(exist_ok=True)

def get(q):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/QQQ?includePrePost=false&{q}"
    j = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})))["chart"]["result"][0]
    x = j["indicators"]["quote"][0]
    return pd.DataFrame({"ts": j["timestamp"], "o": x["open"], "h": x["high"], "l": x["low"], "c": x["close"], "v": x["volume"]})

now = int(time.time())
parts = [get(f"interval=1m&period1={s}&period2={min(s + 7 * 86400, now)}") for s in range(now - 29 * 86400, now, 7 * 86400)]
for name, df in (("1m", pd.concat(parts)), ("5m", get("interval=5m&range=60d")), ("60m", get("interval=60m&range=730d"))):
    df = df.dropna(subset=["o", "h", "l", "c"]).drop_duplicates("ts").sort_values("ts")
    df.to_csv(OUT / f"QQQ_{name}.csv", index=False)
    t = pd.to_datetime(df.ts, unit="s", utc=True).dt.tz_convert("America/New_York")
    print(name, len(df), t.iloc[0], "->", t.iloc[-1])
