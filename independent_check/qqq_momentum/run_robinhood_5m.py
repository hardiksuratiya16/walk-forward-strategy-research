"""Time-series momentum on QQQ 5-minute bars from Robinhood, Mar 2 - Dec 16 2026 (real bars start Feb 23; the first
week warms the indicators up). 100 shares a trade, same costs and settings grid as run_qqq.py.

  default        : the repo's rule scaled to 5-minute bars
  best           : best of the 600 settings over the whole period (in-sample, chosen after the fact)
  monthly retune : every month trades the settings that made the most over the previous two months (walk-forward)
"""
import json
from multiprocessing import get_context
import numpy as np, pandas as pd
import run_qqq as Q

d = pd.read_csv(Q.HERE / "data/QQQ_5m_robinhood.csv")
d = Q.D._add_time_columns(d)
d = d[(d.ny_min >= 570) & (d.ny_min < 960)].reset_index(drop=True)
d["contract"], d["roll"] = "QQQ", False
Q.FRAMES["R5"] = d
KEY, TF, START, END = "R5", 5, "2026-03-02", "2026-12-16"
MONTHS = pd.date_range("2026-03-01", "2026-12-01", freq="MS")

def month_end(m):
    return min((m + pd.offsets.MonthEnd(0)), pd.Timestamp(END)).strftime("%Y-%m-%d")

def monthly(trades, label):
    t = trades.copy()
    t["month"] = pd.to_datetime(t.exit_time, utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m")
    return t.groupby("month").pnl.agg(["count", "sum"]).rename(columns={"count": f"{label}_trades", "sum": f"{label}_net"})

if __name__ == "__main__":
    out = Q.HERE / "results"
    rows, trades, folds = [], [], []
    with get_context("fork").Pool() as pool:
        grid, best = Q.best_of(KEY, TF, START, END, pool)
        grid.to_csv(out / "grid_R5_robinhood.csv", index=False)
        for kind, p in (("default", Q.default(TF)), ("best (in-sample)", best)):
            r = Q.run((KEY, TF, p, START, END, True))
            rows.append({"run": kind, "period": f"{START} -> {END}", **p, **Q.summ(r["summary"]),
                         "buy_hold_100_shares": Q.buy_hold(KEY, TF, START, END)})
            trades.append(r["trades"].assign(window="5-minute Robinhood, Mar 2 - Dec 16 2026", run=kind))
        # walk-forward: tune on the previous two months, trade the next month unchanged
        wf = []
        for m in MONTHS[2:]:
            tune_a, tune_b = (m - pd.DateOffset(months=2)).strftime("%Y-%m-%d"), (m - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
            if tune_a < START:
                tune_a = START
            _, p = Q.best_of(KEY, TF, tune_a, tune_b, pool, min_trades=5)
            r = Q.run((KEY, TF, p, m.strftime("%Y-%m-%d"), month_end(m), True))
            folds.append({"month": m.strftime("%Y-%m"), "tuned_on": f"{tune_a} -> {tune_b}", **p, **Q.summ(r["summary"])})
            if len(r["trades"]):
                wf.append(r["trades"])
            print(json.dumps({k: folds[-1][k] for k in ("month", "lookback", "threshold_pct", "exit_ma", "stop_atr", "trades", "net_pnl")}, default=str), flush=True)
        wft = pd.concat(wf, ignore_index=True)
        trades.append(wft.assign(window="5-minute Robinhood, May 1 - Dec 16 2026", run="monthly retune (walk-forward)"))
        wins, losses = wft.pnl[wft.pnl > 0], -wft.pnl[wft.pnl < 0]
        rows.append({"run": "monthly retune (walk-forward)", "period": f"2026-05-01 -> {END}", "trades": len(wft),
                     "net_pnl": round(wft.pnl.sum(), 2), "win_rate_pct": round(len(wins) / len(wft) * 100, 2),
                     "profit_factor": round(wins.sum() / losses.sum(), 3), "buy_hold_100_shares": Q.buy_hold(KEY, TF, "2026-05-01", END)})
    pd.DataFrame(rows).to_csv(out / "robinhood_5m_summary.csv", index=False)
    pd.DataFrame(folds).to_csv(out / "robinhood_5m_walkforward_folds.csv", index=False)
    allt = pd.concat(trades, ignore_index=True); allt.to_csv(out / "robinhood_5m_trades.csv", index=False)
    # month by month: default, best, walk-forward, buy and hold
    mm = monthly(allt[allt.run == "default"], "default").join(monthly(allt[allt.run == "best (in-sample)"], "best"), how="outer") \
        .join(monthly(allt[allt.run.str.startswith("monthly")], "retune"), how="outer")
    bh = []
    for m in MONTHS:
        a = max(m.strftime("%Y-%m-%d"), START)
        bh.append({"month": m.strftime("%Y-%m"), "buy_hold_net": Q.buy_hold(KEY, TF, a, month_end(m))})
    mm = mm.join(pd.DataFrame(bh).set_index("month"), how="outer").fillna(0)
    mm.to_csv(out / "robinhood_5m_monthly.csv")
    pd.set_option("display.width", 250)
    print(pd.DataFrame(rows).to_string(index=False)); print(mm.round(0).to_string())
