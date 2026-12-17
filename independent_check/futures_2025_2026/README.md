# Strategies 1–12 on E-mini Nasdaq (NQ) and gold (GC) futures, Jan 2025 – Dec 2026

- **Period scored:** 2 Jan 2025 → 17 Dec 2026 (the latest data). Indicators are warmed up on earlier data.
- **Size:** 1 contract per signal: E-mini NQ ($20 a point) and full-size GC ($100 a point). Micro contracts (MNQ, MGC)
  are 1/10 of every dollar figure.
- **Costs:** the repo's defaults: $2.25 commission per side, 1 tick of slippage per side, and the same again at every
  roll while a position is held.
- **Engine:** the repo's own engine and strategy files, unchanged. The only exception is strategy 8, which gets a
  1-contract wrapper (`squeeze_1lot.py`): its fixed $500 risk rounds to zero full-size contracts.
- **Bars:** daily for strategies 1–7 and 9–12. Strategy 8 is natively 15-minute, but public 15-minute history only
  covers 60 days, so it runs on 1-hour and 4-hour bars.

## Data

The data is Yahoo Finance's rolled front-month series `NQ=F` and `GC=F` (daily, and hourly from Jul 2024). Yahoo
switches contracts without flagging it, so every roll leaves a false ~1% jump. `futures_data.py` finds each roll from
the futures' spread over its underlying (the Nasdaq-100 index for NQ, the GLD gold ETF for GC). It compares the two
once a day at 16:00 ET, the one moment both print, then back-adjusts the series and flags the roll for the engine.
After the adjustment, a roll day moves the spread by 0.07% on average, the same as an ordinary day (0.05%). Every roll
found is in `results/rolls.csv`.

## Results

**Buy and hold, 1 contract:**

| | Price, Jan 2025 → Dec 2026 | Net (after roll costs and carry) | Max drawdown |
|---|---|---|---|
| NQ | 21,269 → 26,972 (peak ~31,300, Oct 2026) | **+$74,159** | −$130,135 |
| GC | 2,641 → 3,694 (peak ~5,000, Apr 2026) | **+$68,626** | −$204,549 |

### E-mini Nasdaq (NQ)

| # | Strategy | Bars | Trades | Win % | Net P&L | PF | Max DD | Time in market | Grid sets profitable | Grid best / worst |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | RSI(3)+EMA(50)+VWAP | daily | 10 | 80 | **+$17,849** | 1.41 | −$51,237 | 10% | 16/18 | +$78,882 / −$10,934 |
| 2 | RSI(3)+EMA(100)+VWAP pullback | daily | 18 | 72 | **+$58,515** | 2.16 | −$51,470 | 15% | 27/27 | +$87,013 / +$17,580 |
| 3 | Williams %R+EMA+VWAP | daily | 13 | 85 | **+$118,115** | 4.61 | −$66,440 | 32% | 18/18 | +$118,115 / +$16,162 |
| 4 | MFI reversal | daily | 51 | 75 | **+$161,701** | 2.22 | −$57,713 | 37% | 9/9 | +$161,701 / +$90,356 |
| 5 | Time-series momentum | daily | 4 | 50 | **+$121,219** | 5.72 | −$68,660 | 44% | 10/12 | +$137,413 / −$32,381 |
| 6 | Rubber Band | daily | 16 | 88 | **+$152,683** | 4.92 | −$73,906 | 12% | 12/12 | +$202,527 / +$105,639 |
| 7 | Turn of the month | daily | 23 | 70 | **+$138,046** | 2.60 | −$60,586 | 37% | 7/9 | +$138,046 / −$58,638 |
| 8 | Volatility squeeze breakout | 1-hour | 124 | 44 | **−$26,127** | 0.92 | −$107,874 | 25% | 2/9 | +$72,254 / −$26,127 |
| 8 | Volatility squeeze breakout | 4-hour | 33 | 55 | **+$82,406** | 1.55 | −$82,637 | 25% | 5/9 | +$87,033 / −$52,088 |
| 9 | Z-score mean reversion | daily | 18 | 56 | **−$14,240** | 0.87 | −$115,412 | 46% | 7/18 | +$91,459 / −$105,496 |
| 10 | Stochastic+KAMA+VWAP | daily | 0 | — | **$0** | — | — | 0% | 0/18 | $0 / −$940 |
| 11 | Weekly RSI | daily | 5 | 40 | **−$44,287** | 0.52 | −$100,610 | 28% | 2/12 | +$20,341 / −$96,473 |
| 12 | Faber 10-month | daily | 3 | 33 | **−$29,340** | 0.53 | −$130,670 | 80% | 2/4 | +$56,454 / −$29,340 |

### Gold (GC)

| # | Strategy | Bars | Trades | Win % | Net P&L | PF | Max DD | Time in market | Grid sets profitable | Grid best / worst |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | RSI(3)+EMA(50)+VWAP | daily | 8 | 88 | **+$13,264** | 1.39 | −$91,245 | 8% | 14/18 | +$93,139 / −$11,806 |
| 2 | RSI(3)+EMA(100)+VWAP pullback | daily | 11 | 91 | **+$30,305** | 1.88 | −$91,245 | 10% | 21/27 | +$76,248 / −$8,273 |
| 3 | Williams %R+EMA+VWAP | daily | 13 | 77 | **+$43,551** | 1.54 | −$114,210 | 31% | 18/18 | +$107,623 / +$1,358 |
| 4 | MFI reversal | daily | 45 | 62 | **+$20,962** | 1.10 | −$140,357 | 41% | 5/9 | +$24,309 / −$19,957 |
| 5 | Time-series momentum | daily | 6 | 67 | **+$173,177** | 19.89 | −$99,250 | 56% | 12/12 | +$173,177 / +$58,665 |
| 6 | Rubber Band | daily | 17 | 88 | **+$111,738** | 3.95 | −$55,414 | 14% | 11/12 | +$169,706 / −$16,470 |
| 7 | Turn of the month | daily | 23 | 61 | **+$47,567** | 1.55 | −$99,250 | 37% | 7/9 | +$94,970 / −$33,373 |
| 8 | Volatility squeeze breakout | 1-hour | 124 | 44 | **+$28,916** | 1.10 | −$67,842 | 24% | 9/9 | +$125,964 / +$11,060 |
| 8 | Volatility squeeze breakout | 4-hour | 32 | 44 | **+$27,012** | 1.20 | −$48,612 | 26% | 6/9 | +$129,485 / −$61,887 |
| 9 | Z-score mean reversion | daily | 19 | 53 | **−$50,014** | 0.65 | −$140,852 | 43% | 1/18 | +$52,700 / −$187,793 |
| 10 | Stochastic+KAMA+VWAP | daily | 1 | 0 | **−$30,145** | 0.00 | −$43,092 | 5% | 0/18 | $0 / −$30,145 |
| 11 | Weekly RSI | daily | 3 | 33 | **−$33,295** | 0.50 | −$100,181 | 24% | 3/12 | +$34,631 / −$68,326 |
| 12 | Faber 10-month | daily | 1 | 100 | **+$93,748** | ∞ | −$152,385 | 72% | 4/4 | +$148,768 / +$93,748 |

The net P&L, PF and max-drawdown columns use each strategy's **default parameters** (the rules as written). "Grid"
runs every parameter set in the strategy's grid over the **same** period. That shows how sensitive the result is to
the settings, but it's in-sample: picking the best set after the fact would be curve-fitting.

Max DD is the worst peak-to-trough loss measured inside bars. For the rarely-trading strategies it is usually one
trade's worst open loss. For example, gold fell 912 points during strategy 1's March 2026 trade, which is $91,200 on
one full-size contract.

## Not run

- **13 · Order-flow imbalance:** needs every minute's buyer- and seller-initiated volume (tick data). No public source
  has it.
- **14 · Gold futures vs spot pair:** needs hourly spot gold (XAUUSD). Yahoo doesn't carry it, and Stooq blocks
  automated downloads. A key for a market-data API (e.g. Polygon or Alpaca) would make it possible.

## How to read this

- **Few trades:** most daily strategies took 3 to 23 trades in two years, so one or two trades decide the result.
  Several big numbers are one trend held: strategy 5 on gold made +$128k on a single trade, and strategy 12 has one
  trade on gold.
- **Two strong bull markets:** both went up a lot and then fell hard late in the period. Long-only dip-buying (1–4, 6)
  did well and beat buy-and-hold on Nasdaq with about half its drawdown. These strategies have the most stable grids
  (every parameter set profitable for 2, 3, 4 and 6 on NQ).
- **Weak or losing:** 9 (z-score), 10 (Stochastic+KAMA+VWAP: almost never triggers), 11 (weekly RSI) and 12 (Faber)
  on Nasdaq. Strategy 8 depends heavily on the bar size and settings.
- **No walk-forward:** two years is too short for the repo's 36-month optimisation window, so this is a plain
  backtest, not the repo's full robustness pipeline.

## Re-running

```bash
python independent_check/futures_2025_2026/fetch.py independent_check/futures_2025_2026/data
python independent_check/futures_2025_2026/futures_data.py      # prints the rolls and the roll-adjustment check
python independent_check/futures_2025_2026/run_all.py           # writes results/summary.csv and results/trades.csv
```
