"""Chart, month table and trade list for the Robinhood 5-minute run (run_robinhood_5m.py)."""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent
t = pd.read_csv(HERE / "results/robinhood_5m_trades.csv", parse_dates=["entry_time", "exit_time"])
s = pd.read_csv(HERE / "results/robinhood_5m_summary.csv")
folds = pd.read_csv(HERE / "results/robinhood_5m_walkforward_folds.csv")
bars = pd.read_csv(HERE / "data/QQQ_5m_robinhood.csv"); bars["t"] = pd.to_datetime(bars.ts, unit="s", utc=True).dt.tz_convert("America/New_York")
t["entry_ny"] = t.entry_time.dt.tz_convert("America/New_York"); t["exit_ny"] = t.exit_time.dt.tz_convert("America/New_York")
money = lambda v: f"+${v:,.2f}" if v >= 0 else f"−${-v:,.2f}"

def held(d):
    m = int(d.total_seconds() // 60)
    return f"{m // 1440}d {m % 1440 // 60}h {m % 60:02d}m" if m >= 1440 else (f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m")

# chart
fig, ax = plt.subplots(figsize=(10, 5.2), dpi=200)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
for sp in ("left", "bottom"): ax.spines[sp].set_color("#cccccc")
ax.grid(axis="y", color="#eeeeee"); ax.axhline(0, color="#999999", lw=.8)
b = bars[bars.t >= pd.Timestamp("2026-03-02 09:30", tz="America/New_York")]
bh = (b.c.to_numpy() - b.o.iloc[0]) * 100
ax.plot(b.t.dt.tz_localize(None), bh, color="#8a8a8a", lw=1.4, ls="--")
ends = [("Buy & hold 100 shares", b.t.iloc[-1].tz_localize(None), bh[-1])]
for run, col, name in (("default", "#257de0", "Default settings"), ("best (in-sample)", "#f47230", "Best of 600 (in-sample)"),
                       ("monthly retune (walk-forward)", "#00b894", "Re-tuned monthly (from May)")):
    x = t[t.run == run].sort_values("exit_ny")
    start = pd.Timestamp("2026-03-02 09:30" if not run.startswith("monthly") else "2026-05-01 09:30", tz="America/New_York")
    xs = pd.concat([pd.Series([start]), x.exit_ny]).dt.tz_localize(None); ys = np.r_[0, x.pnl.cumsum().to_numpy()]
    ax.step(xs, ys, where="post", color=col, lw=2); ends.append((name, xs.iloc[-1], ys[-1]))
ends.sort(key=lambda e: e[2]); last = -1e9
for name, xv, yv in ends:
    yl = max(yv, last + 900); last = yl
    ax.annotate(f"{name}  {('+' if yv >= 0 else '−')}${abs(yv):,.0f}", (xv, yl), xytext=(8, 0), textcoords="offset points", va="center", fontsize=9, color="#191919")
ax.set_xlim(pd.Timestamp("2026-03-01"), pd.Timestamp("2027-02-25"))
ax.set_xticks(pd.date_range("2026-03-01", "2026-12-01", freq="MS"), [d.strftime("%b") for d in pd.date_range("2026-03-01", "2026-12-01", freq="MS")])
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
ax.tick_params(colors="#666666", labelsize=9)
ax.set_title("QQQ time-series momentum on 5-minute bars (Robinhood data), Mar 2 – Dec 16 2026\n"
             "100 shares per trade, cumulative P&L after slippage", loc="left", fontsize=11, color="#191919")
fig.tight_layout(); fig.savefig(HERE / "equity_5m_robinhood_2026.png")

# trade list
lines = ["# Trade details: QQQ 5-minute bars from Robinhood, Mar 2 – Dec 16 2026, 100 shares per trade", "",
         "Times are New York. P&L is after slippage (1 cent a share per side, $0 commission).", "",
         "## Monthly re-tune: settings used each month", "",
         "| Month | Tuned on | Lookback | Threshold | Exit MA | Stop | Trades | Net |", "|---|---|---|---|---|---|---|---|"]
for _, f in folds.iterrows():
    lines.append(f"| {f.month} | {f.tuned_on} | {int(f.lookback)} | {f.threshold_pct}% | {int(f.exit_ma)} | "
                 f"{'none' if pd.isna(f.stop_atr) else f'{f.stop_atr:g}×ATR'} | {int(f.trades)} | {money(f.net_pnl)} |")
lines.append("")
for run in ("default", "best (in-sample)", "monthly retune (walk-forward)"):
    x = t[t.run == run].sort_values("entry_ny"); r = s[s.run == run].iloc[0]
    sett = "re-tuned every month (table above)" if run.startswith("monthly") else \
        f"lookback {int(r.lookback)} bars, threshold {r.threshold_pct}%, exit MA {int(r.exit_ma)}, stop {'none' if pd.isna(r.stop_atr) else f'{r.stop_atr:g}×ATR'}"
    lines += [f"## {run}", "", f"Settings: {sett}. **{len(x)} trades, net {money(x.pnl.sum())}**.", "",
              "| # | Entry | Entry price | Exit | Exit price | Held | P&L | Running P&L | Exit reason |", "|---|---|---|---|---|---|---|---|---|"]
    run_p = 0.0
    for k, (_, e) in enumerate(x.iterrows(), 1):
        run_p += e.pnl
        lines.append(f"| {k} | {e.entry_ny:%b %d %H:%M} | {e.entry_px:.2f} | {e.exit_ny:%b %d %H:%M} | {e.exit_px:.2f} | "
                     f"{held(e.exit_ny - e.entry_ny)} | {money(e.pnl)} | {money(run_p)} | {e.exit_reason} |")
    lines.append("")
(HERE / "TRADES_ROBINHOOD_5M.md").write_text("\n".join(lines))
d = t[t.run == "default"]
print("default: largest wins"); print(d.nlargest(5, "pnl")[["entry_ny", "entry_px", "exit_ny", "exit_px", "pnl"]].to_string(index=False))
print("largest losses"); print(d.nsmallest(5, "pnl")[["entry_ny", "entry_px", "exit_ny", "exit_px", "pnl"]].to_string(index=False))
print("median hold", held((d.exit_ny - d.entry_ny).median()), " overnight %", round((d.entry_ny.dt.date != d.exit_ny.dt.date).mean() * 100, 1),
      " avg win", round(d.pnl[d.pnl > 0].mean()), " avg loss", round(d.pnl[d.pnl <= 0].mean()))
