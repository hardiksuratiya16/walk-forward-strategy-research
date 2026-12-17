"""Backtest strategies 1-12 on E-mini Nasdaq (NQ) and gold (GC) futures, Jan 2025 - Dec 2026, 1 contract per signal."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import futures_data as F          # patches engine.data.load with the back-adjusted Yahoo futures
import numpy as np, pandas as pd
from engine import Settings, data, get_instrument, sweep
from engine.parallel import Job, run_job

START, END = "2025-01-01", "2026-12-31"
P = F.REPO / "strategies/photos"
STRATS = [  # (number, name, file, bar sizes to run)
    (1, "RSI(3)+EMA(50)+VWAP", P / "a04_rsi_ema50_vwap.py", [1440]),
    (2, "RSI(3)+EMA(100)+VWAP pullback", P / "a01_rsi_ema_vwap.py", [1440]),
    (3, "Williams %R+EMA+VWAP", P / "a03_williams_ema_vwap.py", [1440]),
    (4, "MFI reversal", P / "a07_mfi_reversal.py", [1440]),
    (5, "Time-series momentum", P / "a11_time_series_momentum.py", [1440]),
    (6, "Rubber Band", P / "a06_rubber_band.py", [1440]),
    (7, "Turn of the month", P / "a09_turn_of_month.py", [1440]),
    (8, "Volatility squeeze breakout", HERE / "squeeze_1lot.py", [60, 240]),
    (9, "Z-score mean reversion", P / "a05_zscore_mean_reversion.py", [1440]),
    (10, "Stochastic+KAMA+VWAP", P / "a02_stoch_kama_vwap.py", [1440]),
    (11, "Weekly RSI", P / "a08_weekly_rsi.py", [1440]),
    (12, "Faber 10-month", P / "a10_faber_10_month.py", [1440]),
]
MARKETS = {"NQ": ("NQD", "NQH"), "GC": ("GCD", "GCH")}
SET = Settings(capital=100_000.0)


def job(path, key, tf, inst, params, summary_only=False):
    return Job(str(path), key, tf, inst, SET, {"qty": 1, **params}, start=START, end=END, warmup_days=1100,
               session="full", summary_only=summary_only)


def buy_hold(key, tf, inst):
    """1 contract bought at the first scored bar's open, sold at the last close; commission + 1 tick a side,
    and the same per-side cost again at every roll (close old, open new)."""
    b = data.resample(data.load(key), tf, "full")
    b = b[(b.tday >= np.datetime64(START)) & (b.tday <= np.datetime64(END))]
    side = inst.commission + inst.slippage_ticks * inst.tick * inst.point_value
    rolls = int(b.roll.iloc[1:].sum() + b.roll_inside.sum())
    return (b.c.iloc[-1] - b.o.iloc[0]) * inst.point_value - side * (2 + 2 * rolls), b


rows, trades_out = [], []
for sym, (dkey, hkey) in MARKETS.items():
    inst = get_instrument(sym)
    bh, bars_d = buy_hold(dkey, 1440, inst)
    for num, name, path, tfs in STRATS:
        for tf in tfs:
            key = dkey if tf == 1440 else hkey
            r = run_job(job(path, key, tf, inst, {}))
            s, t = r["summary"], r["trades"]
            nbars = len(r["bars"]) if r.get("bars") is not None else 0
            cls = r["job"]
            grid = getattr(__import__("engine.loader", fromlist=["x"]).load_strategy(str(path)), "GRID", {})
            combos = sweep.expand_grid(grid)
            g = [run_job(job(path, key, tf, inst, c, summary_only=True))["summary"].get("net_pnl", 0.0) or 0.0 for c in combos]
            rows.append({"#": num, "strategy": name, "market": sym, "bars": {60: "1-hour", 240: "4-hour", 1440: "daily"}[tf],
                         "trades": s.get("trades", 0), "win_pct": s.get("win_rate_pct"), "net_pnl": s.get("net_pnl", 0.0),
                         "profit_factor": s.get("profit_factor"), "max_dd": s.get("max_drawdown_usd"),
                         "avg_trade": s.get("expectancy_per_trade"), "long_trades": int((t.side == "long").sum()) if len(t) else 0,
                         "short_trades": int((t.side == "short").sum()) if len(t) else 0,
                         "time_in_market_pct": round(t.bars.sum() / nbars * 100, 1) if len(t) and nbars else 0.0,
                         "grid_sets": len(g), "grid_profitable": sum(x > 0 for x in g),
                         "grid_best": round(max(g)), "grid_median": round(float(np.median(g))), "grid_worst": round(min(g)),
                         "buy_hold_1_contract": round(bh)})
            if len(t):
                trades_out.append(t.assign(strategy=name, market=sym, bars_size=tf))
            print(f"{num:>2} {name:32s} {sym} {tf:>5}m  trades {rows[-1]['trades']:>3}  net {rows[-1]['net_pnl']:>12,.0f}  "
                  f"PF {rows[-1]['profit_factor']}  grid {rows[-1]['grid_profitable']}/{rows[-1]['grid_sets']} profitable", flush=True)

out = HERE / "results"; out.mkdir(exist_ok=True)
pd.DataFrame(rows).to_csv(out / "summary.csv", index=False)
pd.concat(trades_out, ignore_index=True).to_csv(out / "trades.csv", index=False)
pd.concat([F.ROLLS["NQ"].assign(market="NQ"), F.ROLLS["GC"].assign(market="GC")]).query("date >= '2024-06-01'").to_csv(out / "rolls.csv", index=False)
