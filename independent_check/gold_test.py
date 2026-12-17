import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import harness
import numpy as np, pandas as pd
from engine import Settings, data, get_instrument
from engine.parallel import Job, run_job
bars = data.resample(data.load("GCY"), 1440, "rth"); O = bars.o.to_numpy(); C = bars.c.to_numpy(); T = bars.tday.to_numpy().astype("datetime64[D]")
def px(d): return C[np.searchsorted(T, np.datetime64(d)) - 1]
print(f"gold close 2024-06-03: {px('2024-06-04'):.0f}  2026-11-18: {px('2026-11-19'):.0f}  -> {px('2026-11-19')/px('2024-06-04')*100-100:+.0f}%")
nb = data.resample(data.load("NDX"), 1440, "rth"); NC = nb.c.to_numpy(); NT = nb.tday.to_numpy().astype("datetime64[D]")
q = lambda d: NC[np.searchsorted(NT, np.datetime64(d)) - 1]
print(f"NDX   2024-06-03 -> 2026-11-18: {q('2026-11-19')/q('2024-06-04')*100-100:+.0f}%")
rng = np.random.default_rng(3); inst = get_instrument("MGC"); rows = []
for per, (a, b) in {"2010-2015 (before repo's gold data)": ("2010-06-01", "2015-12-31"),
                    "2016-2025 (repo period)": ("2016-01-01", "2025-12-31")}.items():
    lo, hi = np.searchsorted(T, np.datetime64(a)), np.searchsorted(T, np.datetime64(b), "right")
    for s in ["a01_rsi_ema_vwap", "a04_rsi_ema50_vwap", "a06_rubber_band", "a11_time_series_momentum", "a09_turn_of_month", "a07_mfi_reversal"]:
        t = run_job(Job(str(harness.REPO / f"strategies/photos/{s}.py"), "GCY", 1440, inst, Settings(capital=100_000, account_constrained=True),
                        {}, start=a, end=b, warmup_days=400, session="rth"))["trades"]
        if not len(t): continue
        n = t.bars.to_numpy().astype(int); g = t.pnl.sum()
        sims = np.array([(100_000 * (O[(st := rng.integers(lo, hi - n)) + n] / O[st] - 1)).sum() for _ in range(3000)])
        l = -t.pnl[t.pnl < 0].sum()
        rows.append({"period": per, "strategy": s, "trades": len(t), "net": round(g), "pf": round(t.pnl[t.pnl > 0].sum() / l, 2) if l else None,
                     "random_median": round(np.median(sims)), "p_value": round(float((sims >= g).mean()), 3),
                     "buy_hold": round(100_000 * (O[hi - 1] / O[lo] - 1))})
pd.set_option("display.width", 250); df = pd.DataFrame(rows); print(df.to_string(index=False))
df.to_csv("" + str(harness.REPO / "independent_check/results") + "/gold_test.csv", index=False)
