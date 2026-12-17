"""Trade tables (TRADES.md), per-run statistics and the 1-minute vs 5-minute equity chart."""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent
t = pd.read_csv(HERE / "results/trades.csv", parse_dates=["entry_time", "exit_time"])
s = pd.read_csv(HERE / "results/summary.csv")
ny = lambda x: x.dt.tz_convert("America/New_York")
t["entry_ny"], t["exit_ny"] = ny(t.entry_time), ny(t.exit_time)
t["held"] = (t.exit_ny - t.entry_ny)
t["overnight"] = t.entry_ny.dt.date != t.exit_ny.dt.date

def fmt_td(d):
    m = int(d.total_seconds() // 60)
    return f"{m // 1440}d {m % 1440 // 60}h {m % 60:02d}m" if m >= 1440 else (f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m")

def money(v): return f"+${v:,.2f}" if v >= 0 else f"−${-v:,.2f}"

stats = []
for (w, r), x in t.groupby(["window", "run"], sort=False):
    win, loss = x.pnl[x.pnl > 0], x.pnl[x.pnl <= 0]
    days = x.entry_ny.dt.date.nunique()
    stats.append({"window": w, "run": r, "trades": len(x), "net": round(x.pnl.sum(), 2), "win_pct": round(len(win) / len(x) * 100, 1),
                  "avg_win": round(win.mean(), 2) if len(win) else 0, "avg_loss": round(loss.mean(), 2) if len(loss) else 0,
                  "largest_win": round(x.pnl.max(), 2), "largest_loss": round(x.pnl.min(), 2),
                  "median_hold": fmt_td(x.held.median()), "held_overnight_pct": round(x.overnight.mean() * 100, 1),
                  "slippage_paid": round(x.slippage_usd.sum(), 2), "exits": x.exit_reason.value_counts().to_dict()})
pd.DataFrame(stats).to_csv(HERE / "results/trade_stats.csv", index=False)

lines = ["# Trade details: time-series momentum on QQQ, 100 shares per trade", "",
         "Times are New York. P&L is after slippage (1 cent a share per side, $0 commission).", ""]
for (w, r), x in t.groupby(["window", "run"], sort=False):
    row = s[(s.window == w) & (s.run == r)].iloc[0]
    p = f"lookback {int(row.lookback)} bars, threshold {row.threshold_pct}%, exit MA {int(row.exit_ma)}, " \
        f"stop {'none' if pd.isna(row.stop_atr) else f'{row.stop_atr:g}×ATR'}, {'hold overnight' if pd.isna(row.flat_at) else 'flat by 15:55'}"
    lines += [f"## {w} · {r}", "", f"Settings: {p}. Period {row.period}. **{len(x)} trades, net {money(x.pnl.sum())}**.", "",
              "| # | Entry | Entry price | Exit | Exit price | Held | P&L | Running P&L | Exit reason |", "|---|---|---|---|---|---|---|---|---|"]
    run = 0.0
    for k, (_, e) in enumerate(x.iterrows(), 1):
        run += e.pnl
        lines.append(f"| {k} | {e.entry_ny:%b %d %H:%M} | {e.entry_px:.2f} | {e.exit_ny:%b %d %H:%M} | {e.exit_px:.2f} | {fmt_td(e.held)} | "
                     f"{money(e.pnl)} | {money(run)} | {e.exit_reason} |")
    lines.append("")
(HERE / "TRADES.md").write_text("\n".join(lines))

# equity chart: 1-minute vs 5-minute on the shared window, default and best settings
fig, ax = plt.subplots(figsize=(10, 5), dpi=200)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
for sp in ("left", "bottom"): ax.spines[sp].set_color("#cccccc")
ax.grid(axis="y", color="#eeeeee"); ax.axhline(0, color="#999999", lw=.8)
series = [("1-minute, Nov 19 - Dec 16 2026", "best (in-sample)", "#257de0", "-", "1-min, best settings"),
          ("1-minute, Nov 19 - Dec 16 2026", "default", "#257de0", "--", "1-min, default"),
          ("5-minute, Nov 19 - Dec 16 2026", "best (in-sample)", "#f47230", "-", "5-min, best settings"),
          ("5-minute, Nov 19 - Dec 16 2026", "default", "#f47230", "--", "5-min, default")]
ends = []
for w, r, col, ls, name in series:
    x = t[(t.window == w) & (t.run == r)].sort_values("exit_ny")
    xs = pd.concat([pd.Series([pd.Timestamp("2026-11-19 09:30", tz="America/New_York")]), x.exit_ny])
    ys = np.r_[0, x.pnl.cumsum().to_numpy()]
    ax.step(xs.dt.tz_localize(None), ys, where="post", color=col, ls=ls, lw=2)
    ends.append((name, xs.iloc[-1].tz_localize(None), ys[-1]))
ends.sort(key=lambda e: e[2]); last = -1e9
for name, xv, yv in ends:
    yl = max(yv, last + 420); last = yl
    ax.annotate(f"{name}  {money(yv).replace('.00', '')}", (xv, yl), xytext=(8, 0), textcoords="offset points", va="center", fontsize=9, color="#191919")
ax.set_xlim(pd.Timestamp("2026-11-19"), pd.Timestamp("2026-12-24"))
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
ax.tick_params(colors="#666666", labelsize=9)
ax.set_title("QQQ time-series momentum, 100 shares: 1-minute vs 5-minute bars, Nov 19 – Dec 16 2026\n"
             "Cumulative P&L after slippage; QQQ itself fell 4.8%, $671 → $639 (buy and hold 100 shares: −$3,222)", loc="left", fontsize=11, color="#191919")
fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(HERE / "equity_1m_vs_5m.png")
pd.set_option("display.width", 250); print(pd.DataFrame(stats).drop(columns="exits").to_string(index=False))
