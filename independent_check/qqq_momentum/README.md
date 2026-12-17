# Time-series momentum on QQQ: 1-minute vs 5-minute bars, 100 shares, 2026

**Rule (strategy 5):** buy when the return over the last `lookback` bars is above `threshold`%. Sell when the close
drops below its `exit MA`-bar simple moving average. Long only. Orders fill at the next bar's open.

**Setup:**
- 100 QQQ shares per trade, regular session (09:30–16:00 ET) only.
- $0 commission and 1¢ of slippage per share per side.
- The repo's engine and strategy file, unchanged.

**Data limit.** Yahoo keeps 1-minute bars for only the last 30 days and 5-minute bars for the last 60. Polygon or
Alpaca would need an API key, and none was given. So the like-for-like **1-minute vs 5-minute comparison runs on the
shared window, Nov 19 → Dec 16 2026**. The 5-minute run is repeated on its full 60 days. **All of 2026 is covered on
1-hour bars**, the shortest bar Yahoo keeps for a full year.

## Settings tried

The daily rule's threshold (5% over 20 bars) is scaled to each bar size by √(bar minutes ÷ 390): 0.25% for 1-minute,
0.57% for 5-minute and 1.96% for 1-hour. The search grid has **600 combinations per window**:

| Setting | Values |
|---|---|
| Lookback (bars) | 10, 20, 40, 60, 120 |
| Threshold | 1, 2, 3, 5, 8 (daily-equivalent %), scaled as above |
| Exit moving average (bars) | 10, 20, 50, 100 |
| Hard stop | none, 2 × ATR(14), 4 × ATR(14) |
| Overnight | hold overnight, or flat by 15:55 every day |

Each window gets four runs:
- **default:** the repo's rule, scaled to the bar size.
- **best (in-sample):** the highest net P&L of all 600 sets over the window, chosen after seeing the results. This is
  the "maximum result" you asked for, but it's curve-fitted.
- **check:** the best set from the window's first half, traded unchanged on its second half. This is the honest test
  of whether tuning helps.
- **default, 2nd half only:** for comparison with the check.

![1-minute vs 5-minute](equity_1m_vs_5m.png)

## Results

Settings are written lookback / threshold / exit MA / stop. Every run that appears here held overnight: flat-by-15:55
never made the top of any grid.

| Window | Run | Settings | Trades | Win % | Net P&L | PF | Max DD | Avg win / loss | Median hold | Buy & hold 100 sh |
|---|---|---|---|---|---|---|---|---|---|---|
| 1-minute, Nov 19 – Dec 16 | default | 20 / 0.2532% / 50 / none | 154 | 31% | **−$4,615** | 0.65 | −$6,280 | +$185 / −$124 | 5m | −$3,222 |
| 1-minute, Nov 19 – Dec 16 | best (in-sample) | 120 / 0.2532% / 100 / 2×ATR | 214 | 43% | **+$2,058** | 1.30 | −$2,678 | +$95 / −$56 | 1m | −$3,222 |
| 1-minute, Nov 19 – Dec 16 | check: tuned 1st half → 2nd half | 120 / 0.2532% / 100 / 2×ATR | 101 | 39% | **−$115** | 0.96 | −$1,508 | +$73 / −$48 | 1m | −$2,473 |
| 1-minute, Nov 19 – Dec 16 | default, 2nd half only | 20 / 0.2532% / 50 / none | 60 | 30% | **−$1,155** | 0.75 | −$2,440 | +$196 / −$112 | 10m | −$2,473 |
| 5-minute, Nov 19 – Dec 16 | default | 20 / 0.5661% / 50 / none | 25 | 44% | **+$1,482** | 1.39 | −$2,057 | +$482 / −$273 | 45m | −$3,222 |
| 5-minute, Nov 19 – Dec 16 | best (in-sample) | 40 / 0.9058% / 10 / none | 57 | 49% | **+$1,889** | 1.59 | −$1,330 | +$182 / −$111 | 10m | −$3,222 |
| 5-minute, Nov 19 – Dec 16 | check: tuned 1st half → 2nd half | 10 / 0.9058% / 50 / 4×ATR | 7 | 14% | **−$1,843** | 0.12 | −$2,032 | +$242 / −$347 | 1h 55m | −$2,473 |
| 5-minute, Nov 19 – Dec 16 | default, 2nd half only | 20 / 0.5661% / 50 / none | 12 | 42% | **−$310** | 0.80 | −$1,406 | +$246 / −$220 | 1h 07m | −$2,473 |
| 5-minute, Sep 24 – Dec 16 | default = best | 20 / 0.5661% / 50 / none | 64 | 38% | **+$2,371** | 1.28 | −$3,975 | +$452 / −$212 | 55m | −$9,633 |
| 5-minute, Sep 24 – Dec 16 | check: tuned 1st half → 2nd half | 120 / 0.2265% / 100 / none | 117 | 51% | **−$250** | 0.97 | −$4,414 | +$140 / −$151 | 5m | −$4,242 |
| 5-minute, Sep 24 – Dec 16 | default, 2nd half only | 20 / 0.5661% / 50 / none | 38 | 34% | **+$2,314** | 1.40 | −$3,975 | +$620 / −$230 | 40m | −$4,242 |
| 1-hour, Jan 2 – Dec 16 | default = best | 20 / 1.9612% / 50 / none | 24 | 42% | **+$14,336** | 2.82 | −$4,670 | +$2,222 / −$563 | 1d 20h | +$1,883 |
| 1-hour, Jan 2 – Dec 16 | check: tuned 1st half → 2nd half | 10 / 0.7845% / 50 / none | 53 | 36% | **−$5,736** | 0.64 | −$7,440 | +$530 / −$465 | 1h | −$9,033 |
| 1-hour, Jan 2 – Dec 16 | default, 2nd half only | 20 / 1.9612% / 50 / none | 15 | 33% | **+$248** | 1.04 | −$4,670 | +$1,342 / −$646 | 1d 18h | −$9,033 |

**Share of the 600 settings that were profitable:** 1-minute **2.7%** (16), 5-minute (60 days) **10%** (60),
1-hour **83%** (496).

Every trade, with entry and exit time, prices, holding time, P&L and running P&L, is in [TRADES.md](TRADES.md) and
`results/trades.csv`. The whole 600-set grid for each window is in `results/grid_*.csv`.

## What it shows

- **1-minute loses with the rule as written.** With the default settings it lost −$4,615 in four weeks (PF 0.65,
  31% winners), worse than simply holding QQQ while it fell 4.8%. Only 16 of 600 settings were profitable. The best
  one (+$2,058) was found after the fact and broke even on data it hadn't been tuned on (−$115).
- **5-minute does better.** The default made +$1,482 on the shared window and +$2,371 over 60 days, while QQQ fell
  (buy-and-hold −$3,222 and −$9,633). Tuned settings didn't carry forward. The default's edge is a few large winners
  (+$3,508 on one trade) on a ~38% win rate.
- **Tuning for "max results" doesn't help.** In every window, settings picked on the first half lost money on the
  second half. On the 60-day 5-minute and full-year 1-hour windows, the default settings were already the single
  best of the 600.
- **The longer the bar, the better.** The rule needs room to ride a trend. 1-hour bars made +$14,336 in 2026 on 24
  trades (PF 2.82), but most of that is one trade of +$12,768 (Apr–Jul 2026). The second half of 2026 was flat
  (+$248).
- **Holding overnight is part of the edge:** no top setting closes positions by 15:55.

## Caveats

- Four weeks of 1-minute data and twelve of 5-minute data are short samples, a single market phase (a falling one).
- QQQ fills assume 1¢ of slippage a share per side. Fast 1-minute entries can cost more in practice.

## Re-running

```bash
python independent_check/qqq_momentum/fetch.py      # the last 30 days of 1-minute bars, so later runs see later dates
python independent_check/qqq_momentum/run_qqq.py    # grid, comparisons -> results/
python independent_check/qqq_momentum/report.py     # TRADES.md, trade_stats.csv, chart
```
