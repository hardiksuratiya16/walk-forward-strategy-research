"""Feed public Yahoo daily bars into the repo's engine (monkeypatches engine.data.load)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
REPO = Path(__file__).resolve().parent.parent
DATA = Path(__file__).resolve().parent / "data"
sys.path.insert(0, str(REPO))
from engine import data as D

def _daily(price_csv, vol_csv=None, contract="NAS100"):
    p = pd.read_csv(DATA / price_csv, parse_dates=["date"])
    if vol_csv:
        v = pd.read_csv(DATA / vol_csv, parse_dates=["date"])[["date", "v"]]
        p = p.drop(columns="v").merge(v, on="date", how="inner")
    p = p[p.date >= "2010-01-01"].reset_index(drop=True)
    # one bar per trading day, stamped 09:30 New York (bar start)
    ts = (pd.DatetimeIndex(p.date) + pd.Timedelta(hours=9, minutes=30)).tz_localize("America/New_York").tz_convert("UTC")
    df = pd.DataFrame({"ts": ((ts - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).astype("int64"), "o": p.o, "h": p.h, "l": p.l, "c": p.c, "v": p.v.fillna(0).astype(float)})
    df["h"] = df[["o", "h", "c"]].max(axis=1); df["l"] = df[["o", "l", "c"]].min(axis=1)
    df["contract"] = contract; df["roll"] = False
    return D._add_time_columns(df)

FRAMES = {"NDX": _daily("NDX.csv", "QQQ.csv", "NAS100"), "GCY": _daily("GC_F.csv", None, "MGC")}

def load(key, start=None, end=None, rebuild=False):
    df = FRAMES[key.upper()]
    if start: df = df[df.tday >= np.datetime64(start)]
    if end: df = df[df.tday <= np.datetime64(end)]
    return df.reset_index(drop=True)

D.load = load
