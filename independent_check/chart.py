import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import harness
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from engine import Settings, data, get_instrument
from engine.parallel import Job, run_job
A, B = "2021-10-01", "2026-12-16"
inst = get_instrument("NAS100")
bars = data.resample(data.load("NDX", A, B), 1440, "rth")
bh = pd.Series(100_000 * (bars.c.to_numpy() / bars.o.iloc[0] - 1), index=pd.to_datetime(bars.tday))
series = [("MFI reversal", "a07_mfi_reversal", "#257de0"), ("RSI(3)+EMA(100)+VWAP", "a01_rsi_ema_vwap", "#f47230"),
          ("Turn of the month", "a09_turn_of_month", "#00b894")]
fig, ax = plt.subplots(figsize=(10, 5.2), dpi=200)
for side in ("top", "right"): ax.spines[side].set_visible(False)
for side in ("left", "bottom"): ax.spines[side].set_color("#cccccc")
ax.grid(axis="y", color="#eeeeee", lw=0.8); ax.set_axisbelow(True)
ax.axhline(0, color="#999999", lw=0.8)
ax.plot(bh.index, bh.values, color="#8a8a8a", lw=2, ls="--")
ends = [("Buy & hold NDX", bh.index[-1], bh.values[-1], "#8a8a8a")]
for name, s, col in series:
    d = run_job(Job(str(harness.REPO / f"strategies/photos/{s}.py"), "NDX", 1440, inst, Settings(capital=100_000, account_constrained=True),
                    {}, start=A, end=B, warmup_days=400, session="rth"))["daily"]
    e = pd.Series(d.equity.to_numpy() - 100_000, index=pd.to_datetime(d.tday))
    ax.plot(e.index, e.values, color=col, lw=2)
    ends.append((name, e.index[-1], e.values[-1], col))
ends.sort(key=lambda t: t[2]); last = -1e9
for name, x, y, col in ends:
    yl = max(y, last + 6500); last = yl
    ax.plot([x], [y], "o", ms=5, color=col)
    ax.annotate(f"{name}  {y/1000:+.0f}k", (x, yl), xytext=(8, 0), textcoords="offset points", va="center", fontsize=9, color="#191919")
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v/1000:+.0f}k" if v else "$0"))
ax.tick_params(colors="#666666", labelsize=9)
ax.set_xlim(bh.index[0], bh.index[-1] + pd.Timedelta(days=420)); ax.set_xticks(pd.to_datetime([f"{y}-01-01" for y in range(2022, 2028)]), [str(y) for y in range(2022, 2028)])
ax.set_title("Nasdaq-100, Oct 2021 – Dec 2026: data after the repo's NAS100 history ends\n"
             "$100k of contract value per trade, the strategies' default parameters, costs included", loc="left", fontsize=11, color="#191919")
fig.tight_layout(); fig.savefig(str(harness.REPO / "independent_check/forward_nas100.png"))
