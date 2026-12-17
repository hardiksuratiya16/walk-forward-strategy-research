"""Time-series momentum (strategy 5) on QQQ, 100 shares per trade: 1-minute vs 5-minute (and 1-hour for all of 2026).

For each bar size and window:
  default : the repo's rule with its %-threshold scaled to the bar size (sqrt of bar length / 390-minute session)
  best    : the best of the whole settings grid over the window (in-sample: chosen after seeing the results)
  check   : the best settings of the window's FIRST half, traded unchanged on its SECOND half
"""
import itertools, json, sys
from multiprocessing import get_context
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
from engine import Settings, data as D
from engine.instruments import Instrument
from engine.parallel import Job, run_job

QQQ = Instrument("QQQ", point_value=1.0, tick=0.01, commission=0.0, slippage_ticks=1, qty_step=1)
STRAT = str(REPO / "strategies/photos/a11_time_series_momentum.py")
SHARES = 100

def _frame(name):
    d = pd.read_csv(HERE / "data" / f"QQQ_{name}.csv")
    d = D._add_time_columns(d)
    d = d[(d.ny_min >= 570) & (d.ny_min < 960)].reset_index(drop=True)     # regular session only
    d["contract"], d["roll"] = "QQQ", False
    return d

FRAMES = {"Q1": _frame("1m"), "Q5": _frame("5m"), "Q60": _frame("60m")}
D.load = lambda key, start=None, end=None, rebuild=False: FRAMES[key]

def scale(tf):
    return float(np.sqrt(tf / 390))

def grid(tf):
    f = scale(tf)
    g = dict(lookback=[10, 20, 40, 60, 120], threshold_pct=[round(x * f, 4) for x in (1, 2, 3, 5, 8)],
             exit_ma=[10, 20, 50, 100], stop_atr=[None, 2, 4], flat_at=[None, 955])
    return [dict(zip(g, v)) for v in itertools.product(*g.values())]

def default(tf):
    return dict(lookback=20, threshold_pct=round(5 * scale(tf), 4), exit_ma=50, stop_atr=None, flat_at=None)

def run(args):
    key, tf, params, start, end, full = args
    r = run_job(Job(STRAT, key, tf, QQQ, Settings(capital=100_000.0), {"qty": SHARES, **params},
                    start=start, end=end, warmup_days=10, session="full", summary_only=not full))
    return r

def summ(s):
    return {k: s.get(k) for k in ("trades", "net_pnl", "win_rate_pct", "profit_factor", "max_drawdown_usd",
                                  "avg_win", "avg_loss")}

def best_of(key, tf, start, end, pool, min_trades=5):
    combos = grid(tf)
    res = pool.map(run, [(key, tf, c, start, end, False) for c in combos], chunksize=8)
    rows = [{**c, **summ(r["summary"])} for c, r in zip(combos, res)]
    df = pd.DataFrame(rows)
    ok = df[df.trades.fillna(0) >= min_trades]
    return df, (combos[int(ok.net_pnl.idxmax())] if len(ok) else None)

def buy_hold(key, tf, start, end):
    b = D.resample(D.load(key), tf, "full")
    b = b[(b.tday >= np.datetime64(start)) & (b.tday <= np.datetime64(end))]
    return round((b.c.iloc[-1] - b.o.iloc[0]) * SHARES - 2 * SHARES * 0.01, 2)

WINDOWS = [  # label, data key, bar minutes, start, end, split (first day of the second half)
    ("1-minute, Nov 19 - Dec 16 2026", "Q1", 1, "2026-11-19", "2026-12-16", "2026-12-03"),
    ("5-minute, Nov 19 - Dec 16 2026", "Q5", 5, "2026-11-19", "2026-12-16", "2026-12-03"),
    ("5-minute, Sep 24 - Dec 16 2026", "Q5", 5, "2026-09-24", "2026-12-16", "2026-11-05"),
    ("1-hour, Jan 2 - Dec 16 2026", "Q60", 60, "2026-01-02", "2026-12-16", "2026-07-01"),
]

if __name__ == "__main__":
    out = HERE / "results"; out.mkdir(exist_ok=True)
    rows, trades = [], []
    with get_context("fork").Pool() as pool:
        for label, key, tf, a, b, split in WINDOWS:
            n = len(D.resample(D.load(key), tf, "full").query("tday >= @a and tday <= @b", local_dict={"a": np.datetime64(a), "b": np.datetime64(b)}))
            assert n == len(D.load(key).query("tday >= @a and tday <= @b", local_dict={"a": np.datetime64(a), "b": np.datetime64(b)})), "bars merged"
            g, best = best_of(key, tf, a, b, pool)
            g.to_csv(out / f"grid_{key}_{a}.csv", index=False)
            _, tuned = best_of(key, tf, a, (pd.Timestamp(split) - pd.Timedelta(days=1)).strftime("%Y-%m-%d"), pool, min_trades=3)
            day_before = (pd.Timestamp(split) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
            runs = [("default", default(tf), a, b), ("best (in-sample)", best, a, b),
                    ("check: tuned on 1st half, traded on 2nd half", tuned, split, b),
                    ("default, 2nd half only", default(tf), split, b)]
            for kind, p, s, e in runs:
                if p is None:
                    continue
                r = run((key, tf, p, s, e, True))
                rows.append({"window": label, "bars": tf, "run": kind, "period": f"{s} -> {e}", **p, **summ(r["summary"]),
                             "buy_hold_100_shares": buy_hold(key, tf, s, e),
                             "grid_sets": len(g) if kind.startswith("best") else None,
                             "grid_profitable_pct": round(float((g.net_pnl > 0).mean() * 100), 1) if kind.startswith("best") else None})
                if len(r["trades"]):
                    trades.append(r["trades"].assign(window=label, run=kind))
                print(json.dumps({k: rows[-1][k] for k in ("window", "run", "trades", "net_pnl", "profit_factor", "win_rate_pct", "buy_hold_100_shares")}, default=str), flush=True)
    pd.DataFrame(rows).to_csv(out / "summary.csv", index=False)
    pd.concat(trades, ignore_index=True).to_csv(out / "trades.csv", index=False)
