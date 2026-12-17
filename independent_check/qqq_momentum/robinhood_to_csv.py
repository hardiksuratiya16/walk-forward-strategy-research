"""Convert saved Robinhood get_equity_historicals results (QQQ, 5minute, regular hours) into data/QQQ_5m_robinhood.csv.
Gap-fill bars (interpolated: true) are dropped."""
import json, sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
rows = []
for f in sys.argv[1:]:
    for res in json.loads(Path(f).read_text())["data"]["results"]:
        for b in res["bars"]:
            rows.append({"begins_at": b["begins_at"], "o": float(b["open_price"]), "h": float(b["high_price"]),
                         "l": float(b["low_price"]), "c": float(b["close_price"]), "v": b["volume"],
                         "interpolated": bool(b.get("interpolated", False))})
df = pd.DataFrame(rows).drop_duplicates("begins_at").sort_values("begins_at")
t = pd.to_datetime(df.begins_at, utc=True)
df["ts"] = (t - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)
ny = t.dt.tz_convert("America/New_York")
cov = df.assign(month=ny.dt.strftime("%Y-%m")).groupby("month").agg(bars=("ts", "size"), real=("interpolated", lambda s: int((~s).sum())))
print(cov.to_string())
real = df[~df.interpolated]
print("first real bar:", pd.to_datetime(real.begins_at.iloc[0], utc=True).tz_convert("America/New_York"),
      " last:", pd.to_datetime(real.begins_at.iloc[-1], utc=True).tz_convert("America/New_York"), " real bars:", len(real))
real[["ts", "o", "h", "l", "c", "v"]].to_csv(HERE / "data/QQQ_5m_robinhood.csv", index=False)
