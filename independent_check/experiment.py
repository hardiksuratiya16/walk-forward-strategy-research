import sys, json, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import harness  # noqa: F401  (patches data.load)
from pathlib import Path
import numpy as np, pandas as pd
from engine import Settings, data, get_instrument, walkforward, metrics
from engine.loader import load_strategy
from engine.parallel import Job, run_job
from photo_study import benchmark

REPO = harness.REPO
OUT = harness.REPO / "independent_check/results"; OUT.mkdir(exist_ok=True)
CAP = 100_000.0
FWD = "2021-10-01"     # first day after the repo's NAS100 data ends

def pf(tr):
    if not len(tr): return None
    col = "net_pnl" if "net_pnl" in tr else "pnl"
    g, l = tr[col][tr[col] > 0].sum(), -tr[col][tr[col] < 0].sum()
    return round(g / l, 2) if l > 0 else float("inf")

def wf(strat, key, sym, start, end, session="rth"):
    cls = load_strategy(str(REPO / "strategies/photos" / f"{strat}.py"))
    inst = get_instrument(sym)
    bars = data.resample(data.load(key, start, end), 1440, session)
    base = Job(str(REPO / "strategies/photos" / f"{strat}.py"), key, 1440, inst,
               Settings(capital=CAP, account_constrained=True), {}, start=start, end=end, warmup_days=400, session=session)
    r = walkforward.run(base, cls.GRID, bars.tday.to_numpy(), is_months=36, oos_months=12, objective="sharpe",
                        min_trades=15, select="plateau", workers=1)
    return r, bars, inst, cls

def run(strat, key, sym, repo_start, repo_end, full_end):
    t0 = time.time(); row = {"strategy": strat, "market": sym}
    # 1. reproduction on the repo's own period
    r, bars, inst, cls = wf(strat, key, sym, repo_start, repo_end)
    s = metrics.summarize(r["oos_result"])
    sc = [(f["oos_start"], f["oos_end"]) for f in r["folds"] if f.get("chosen") is not None and "oos_net_pnl" in f]
    row.update(repro_oos_net=s.get("net_pnl"), repro_oos_pf=s.get("profit_factor"), repro_oos_trades=s.get("trades"),
               repro_bh_net=benchmark(bars, inst, sc)["net"] if sc else None)
    # 2. same walk-forward on the extended history; score only folds AFTER the repo's data ended
    r2, bars2, _, _ = wf(strat, key, sym, repo_start, full_end)
    fw = [f for f in r2["folds"] if f["oos_start"] >= FWD and f.get("chosen") is not None and "oos_net_pnl" in f]
    tr = r2["oos_result"]["trades"]
    ftr = tr[tr.fold.isin([f["fold"] for f in fw])] if len(tr) else tr
    win = [(f["oos_start"], f["oos_end"]) for f in fw]
    bh = benchmark(bars2, inst, win) if win else {"net": None, "max_dd": None}
    eq = r2["oos_result"]["equity"]
    eq = eq[eq.tday >= np.datetime64(fw[0]["oos_start"])] if fw else eq.iloc[0:0]
    dd = float((eq.equity_low - np.maximum.accumulate(eq.equity)).min()) if len(eq) else None
    row.update(fwd_period=f"{win[0][0]} -> {win[-1][1]}" if win else None, fwd_folds=len(fw),
               fwd_net=round(sum(f["oos_net_pnl"] for f in fw), 0), fwd_trades=len(ftr), fwd_pf=pf(ftr),
               fwd_win_pct=round(float((ftr[("net_pnl" if "net_pnl" in ftr else "pnl")] > 0).mean() * 100), 1) if len(ftr) else None,
               fwd_max_dd=round(dd, 0) if dd is not None else None,
               fwd_folds_profitable=f"{sum(f['oos_net_pnl'] > 0 for f in fw)}/{len(fw)}",
               fwd_bh_net=bh["net"], fwd_bh_max_dd=bh["max_dd"],
               fwd_params=[f["chosen"] for f in fw])
    # 3. the photo's default parameters, frozen, traded only after the repo's data ended
    j = run_job(Job(str(REPO / "strategies/photos" / f"{strat}.py"), key, 1440, inst,
                    Settings(capital=CAP, account_constrained=True), {}, start=FWD, end=full_end, warmup_days=400, session="rth"))
    s3 = j["summary"]
    row.update(fixed_net=s3.get("net_pnl"), fixed_pf=s3.get("profit_factor"), fixed_trades=s3.get("trades"),
               fixed_bh_net=benchmark(bars2, inst, [(FWD, full_end)])["net"], seconds=round(time.time() - t0))
    eqd = metrics.daily_equity(r2["oos_result"])
    pd.DataFrame({"tday": eqd.index, "equity": eqd.values}).to_csv(OUT / f"{strat}_{sym}_wf_equity.csv", index=False)
    return row

if __name__ == "__main__":
    key, sym, a, b, c = sys.argv[1:6]
    for st in sys.argv[6:]:
        row = run(st, key, sym, a, b, c)
        print(json.dumps(row, default=str), flush=True)
        with open(OUT / f"rows_{sym}.jsonl", "a") as fh:
            fh.write(json.dumps(row, default=str) + "\n")
