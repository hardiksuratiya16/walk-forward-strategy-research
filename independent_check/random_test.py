"""Does the entry signal beat random entries with the same number of trades and the same holding times?"""
import sys, json
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import harness
import numpy as np, pandas as pd
from engine import Settings, data, get_instrument
from engine.parallel import Job, run_job

rng = np.random.default_rng(7)
inst = get_instrument("NAS100")
bars = data.resample(data.load("NDX"), 1440, "rth")
O = bars.o.to_numpy(); T = bars.tday.to_numpy().astype("datetime64[D]")
STRATS = ["a09_turn_of_month", "a03_williams_ema_vwap", "a07_mfi_reversal", "a06_rubber_band", "a01_rsi_ema_vwap",
          "a04_rsi_ema50_vwap", "a11_time_series_momentum", "a05_zscore_mean_reversion"]
rows = []
for period, (a, b) in {"2012-2021 (repo period)": ("2012-02-01", "2021-09-30"),
                       "2021-10 to 2026-12 (unseen)": ("2021-10-01", "2026-12-16")}.items():
    lo, hi = np.searchsorted(T, np.datetime64(a)), np.searchsorted(T, np.datetime64(b), "right")
    bh = 100_000 * (O[hi - 1] / O[lo] - 1)
    for s in STRATS:
        j = run_job(Job(str(harness.REPO / f"strategies/photos/{s}.py"), "NDX", 1440, inst,
                        Settings(capital=100_000, account_constrained=True), {}, start=a, end=b, warmup_days=400, session="rth"))
        t = j["trades"]
        if not len(t):
            continue
        n = t.bars.to_numpy().astype(int); gross = t.pnl_gross.sum()
        held = n.sum() / (hi - lo)
        sims = np.empty(5000)
        for k in range(5000):
            st = rng.integers(lo, hi - n)           # random entry, same holding length (in bars)
            sims[k] = (100_000 * (O[st + n] / O[st] - 1)).sum()
        rows.append({"period": period, "strategy": s, "trades": len(t), "time_in_market_pct": round(held * 100, 1),
                     "strategy_gross": round(gross), "net": round(t.pnl.sum()),
                     "random_median": round(np.median(sims)), "random_p95": round(np.percentile(sims, 95)),
                     "p_value": round(float((sims >= gross).mean()), 4), "buy_hold": round(bh)})
df = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(df.to_string(index=False))
df.to_csv("" + str(harness.REPO / "independent_check/results") + "/random_entry_test.csv", index=False)
