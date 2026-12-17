"""Back-adjusted NQ and GC futures tables (daily and hourly) from Yahoo's rolled front-month series.

Yahoo's NQ=F / GC=F switch contracts without saying so, and expired contracts aren't served. Each switch shows up
as a jump in the futures' basis over its underlying (NQ vs the Nasdaq-100 index, GC vs the GLD gold ETF):
  - from Jul 2024 (hourly futures data): basis measured once a day at 16:00 ET, where the futures' hourly bar
    ending 16:00 and the underlying's official close are the same instant (day-to-day noise about 0.03%);
  - before that (indicator warm-up only): daily closes (noise about 0.06% for NQ, 0.2% for GC).
A roll is the largest basis jump inside each expected roll window. Its spread (new - old contract, in points)
= F_t - F_{t-1} x U_t / U_{t-1}. Prices are then back-adjusted with the engine's own _back_adjust, and every roll
is flagged so the engine charges the roll cost when a position is held through it.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
DATA = HERE / "data"
sys.path.insert(0, str(REPO))
from engine import data as D

def _read(name, freq):
    d = pd.read_csv(DATA / f"{name}_{freq}.csv")
    d["t"] = pd.to_datetime(d.ts, unit="s", utc=True).dt.tz_convert("America/New_York")
    return d

def _basis_points(fut, und):
    """Per trading day: futures and underlying prices at (nearly) the same instant, and the measuring method."""
    fd, ud = _read(fut, "1d"), _read(und, "1d")
    fd["date"], ud["date"] = fd.t.dt.date, ud.t.dt.date
    daily = fd[["date", "c"]].merge(ud[["date", "c"]], on="date", suffixes=("_f", "_u")).assign(src="daily_close")
    fh = _read(fut, "1h"); fh = fh[(fh.t.dt.hour == 15) & (fh.t.dt.minute == 0)]; fh["date"] = fh.t.dt.date
    hourly = fh[["date", "c"]].merge(ud[["date", "c"]], on="date", suffixes=("_f", "_u")).assign(src="16:00_ET")
    b = pd.concat([daily[daily.date < hourly.date.min()], hourly]).sort_values("date").reset_index(drop=True)
    b["jump"] = np.log(b.c_f / b.c_u).diff()
    b["spread"] = b.c_f - b.c_f.shift() * b.c_u / b.c_u.shift()
    return b

# expected roll windows (calendar month, first day, last day)
WINDOWS = {"NQ": [(m, 5, 25) for m in (3, 6, 9, 12)],
           "GC": [(m, 20, 31) for m in (1, 3, 5, 7, 11)]}

def find_rolls(sym):
    fut, und = {"NQ": ("NQ_F", "NDX"), "GC": ("GC_F", "GLD")}[sym]
    b = _basis_points(fut, und)
    dt = pd.to_datetime(b.date)
    rolls = []
    for y in sorted(dt.dt.year.unique()):
        for m, d0, d1 in WINDOWS[sym]:
            w = b[(dt.dt.year == y) & (dt.dt.month == m) & (dt.dt.day >= d0) & (dt.dt.day <= d1)].dropna(subset=["jump"])
            if len(w):
                k = w.jump.idxmax()
                rolls.append({"date": pd.Timestamp(b.date[k]), "jump_pct": round(b.jump[k] * 100, 3),
                              "spread_pts": round(b.spread[k], 2), "method": b.src[k]})
    return pd.DataFrame(rolls)

def _table(rows, rolls, contract):
    """rows: ts (bar start, unix s), o h l c v. Returns the engine's standard table, back-adjusted."""
    df = rows[["ts", "o", "h", "l", "c", "v"]].copy().sort_values("ts").reset_index(drop=True)
    df["h"] = df[["o", "h", "c"]].max(axis=1); df["l"] = df[["o", "l", "c"]].min(axis=1)
    df["v"] = df.v.fillna(0).astype(float)
    df = D._add_time_columns(df)
    tday = df.tday.to_numpy().astype("datetime64[D]")
    rd = rolls.date.to_numpy().astype("datetime64[D]")
    rd = rd[(rd > tday[0]) & (rd <= tday[-1])]
    ri = np.searchsorted(tday, rd, "left")                      # first bar of each roll's trading day
    spreads = rolls.set_index(rolls.date.to_numpy().astype("datetime64[D]")).loc[rd, "spread_pts"].to_numpy()
    seg = np.zeros(len(df), dtype=int)
    for i in ri:
        seg[i:] += 1
    df["contract"] = [f"{contract}#{k}" for k in seg]
    df["roll"] = False; df.loc[ri, "roll"] = True
    return D._back_adjust(df, spreads, ri)

def daily(sym, rolls):
    d = _read({"NQ": "NQ_F", "GC": "GC_F"}[sym], "1d")
    d = d[d.t >= "2015-01-01"]
    days = pd.DatetimeIndex(d.t.dt.date.astype(str))
    d = d.assign(ts=((days + pd.Timedelta(hours=9, minutes=30)).tz_localize("America/New_York")
                     .tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1))
    return _table(d, rolls, sym)

def hourly(sym, rolls):
    return _table(_read({"NQ": "NQ_F", "GC": "GC_F"}[sym], "1h"), rolls, sym)

ROLLS = {s: find_rolls(s) for s in ("NQ", "GC")}
FRAMES = {"NQD": daily("NQ", ROLLS["NQ"]), "GCD": daily("GC", ROLLS["GC"]),
          "NQH": hourly("NQ", ROLLS["NQ"]), "GCH": hourly("GC", ROLLS["GC"])}

def load(key, start=None, end=None, rebuild=False):
    df = FRAMES[key.upper()]
    if start: df = df[df.tday >= np.datetime64(start)]
    if end: df = df[df.tday <= np.datetime64(end)]
    return df.reset_index(drop=True)

D.load = load

if __name__ == "__main__":
    for s, r in ROLLS.items():
        print(s); print(r[r.date >= "2024-06-01"].to_string(index=False))
    # check: after back-adjustment the basis over the underlying should no longer jump at rolls
    for s, und in (("NQ", "NDX"), ("GC", "GLD")):
        f = FRAMES[s + "D"]; u = _read(und, "1d"); u["tday"] = pd.to_datetime(u.t.dt.date).values.astype("datetime64[D]")
        j = pd.DataFrame({"tday": f.tday.values.astype("datetime64[D]"), "adj": f.c.values, "raw": f.raw_c.values}).merge(u[["tday", "c"]], on="tday")
        j = j[j.tday >= np.datetime64("2024-08-01")]
        print(s, "largest daily basis jump, raw vs back-adjusted (%):",
              round(np.log(j.raw / j.c).diff().abs().max() * 100, 2), round(np.log(j.adj / j.c).diff().abs().max() * 100, 2))
