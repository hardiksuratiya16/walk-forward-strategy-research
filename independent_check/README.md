# Independent check: do the strategies hold up on data the author never had?

The repository's market data is licensed and not included, so these checks feed **public daily bars from Yahoo
Finance** into the repository's own engine, walk-forward and benchmark code, unchanged:

- Nasdaq-100 index (`^NDX`) prices with QQQ volume (for the VWAP rules), traded as the repo's `NAS100` instrument.
- Gold futures front month (`GC=F`), traded as the repo's `MGC` instrument.

Sizing and settings are the same as the README's: $100,000 of contract value per trade, costs included, a 36-month
in-sample and 12-month out-of-sample walk-forward, Sharpe objective, plateau selection, and a constrained account.
Daily bars only (1-minute public history isn't available that far back).

![forward test](forward_nas100.png)

## 1. Reproduction: the engine does what the README says

The same walk-forward on the repo's NAS100 period (Feb 2012 to Sep 2021) gives numbers close to the README's,
although the data source differs (an index, not the Dukascopy CFD):

| Strategy (cash session, daily) | README OOS net / PF | This check OOS net / PF |
|---|---|---|
| Turn of the month | +$60,950 / 1.82 | +$66,351 / 1.89 |
| Williams %R + EMA + VWAP | +$58,900 / 4.13 | +$51,073 / 2.96 |
| MFI reversal | +$54,614 / 1.79 | +$65,516 / 1.85 |
| Rubber Band | +$49,258 / 1.79 | +$32,101 / 1.62 |
| RSI(3) + EMA(100) + VWAP | +$33,302 / 1.90 | +$30,761 / 1.79 |
| RSI(3) + EMA(50) + VWAP | +$15,976 / 1.68 | +$22,403 / 1.92 |

The test suite also passes: 220 passed, 2 skipped, and 2 failed only because they need the private data drive.

## 2. Forward test: Nasdaq-100, Oct 2021 to Dec 2026 (after the repo's NAS100 data ends)

| Strategy | Walk-forward OOS net (Feb 2022 to Dec 2026) | PF | Profitable years | Max DD | Default params, frozen (Oct 2021 to Dec 2026) |
|---|---|---|---|---|---|
| MFI reversal | **+$48,786** | 1.62 | 4/5 | −$14,381 | +$58,114 (PF 1.67) |
| Williams %R + EMA + VWAP | **+$37,051** | 2.05 | 4/5 | −$9,146 | +$31,712 (PF 2.29) |
| Rubber Band | **+$29,336** | 1.67 | 4/5 | −$16,464 | +$35,765 (PF 1.99) |
| RSI(3) + EMA(50) + VWAP | **+$27,686** | 2.86 | 5/5 | −$11,608 | +$13,872 (PF 1.98) |
| RSI(3) + EMA(100) + VWAP | **+$10,717** | 1.42 | 4/5 | −$13,488 | +$33,962 (PF 3.07) |
| Z-score reversion | +$9,975 | 1.11 | 2/5 | −$26,805 | +$11,318 (PF 1.23) |
| Turn of the month (README's best) | **−$14,252** | 0.84 | 2/5 | −$41,694 | +$43,608 (PF 1.71) |
| Time-series momentum (3 folds) | +$46,673 | 3.47 | 3/3 | −$16,918 | +$56,279 (PF 3.20) |
| Buy and hold, same windows | **+$75,383** | | | **−$42,384** | +$78,106 |

Most strategies stayed profitable on unseen data, with a third or less of buy-and-hold's drawdown. None made more
money than simply holding the index, and each is in the market only 8% to 50% of the time.

## 3. Is the edge real, or just "long Nasdaq some of the time"?

For each strategy (default parameters), 5,000 simulations place the **same number of trades with the same holding
times at random dates**. `p` = the share of random runs that did at least as well (small = real edge).

| Strategy | Time in market | p, 2012 to 2021 | p, Oct 2021 to 2026 |
|---|---|---|---|
| RSI(3) + EMA(100) + VWAP | 12 to 15% | **0.008** | 0.061 |
| MFI reversal | 30 to 33% | **0.036** | 0.110 |
| Rubber Band | 15 to 18% | 0.149 | 0.129 |
| RSI(3) + EMA(50) + VWAP | 8 to 10% | 0.224 | 0.269 |
| Williams %R + EMA + VWAP | 27 to 29% | 0.230 | 0.299 |
| Turn of the month | 38% | 0.413 | 0.283 |
| Time-series momentum | 51 to 54% | 0.842 | 0.312 |
| Z-score reversion | 42% | 0.916 | 0.707 |

Only the short-term dip-buying rules (RSI(3), MFI, Rubber Band) beat random entries consistently, and only two do so
clearly. They were also among 14 strategies tried, so some luck is expected. Turn of the month, momentum and z-score
are indistinguishable from (or worse than) random exposure to a rising index.

## 4. Gold: the "passed on all four instruments" claim doesn't survive earlier data

Default parameters on gold futures, Jun 2010 to Dec 2015 (before the repo's gold data starts, including the 2013 crash):

| Strategy | 2010 to 2015 net / PF | 2016 to 2025 net / PF | p vs random, 2016 to 2025 |
|---|---|---|---|
| RSI(3) + EMA(100) + VWAP | **−$9,494 / 0.62** | +$37,860 / 2.62 | 0.165 |
| RSI(3) + EMA(50) + VWAP | **−$4,181 / 0.70** | +$24,731 / 2.42 | 0.205 |
| Time-series momentum | −$1,773 / 0.94 | +$39,765 / 2.23 | 0.729 |
| Rubber Band | +$4,730 / 1.12 | +$6,049 / 1.12 | 0.874 |
| Turn of the month | +$4,990 / 1.09 | +$59,669 / 1.73 | 0.456 |
| MFI reversal | +$13,386 / 1.14 | +$29,632 / 1.25 | 0.851 |

No gold strategy beats random entries in either period. Over 2016 to 2025, gold went from about $1,060 to over $4,000,
and buy-and-hold made +$309,000 on the same sizing. Gold also rose **+58%** over the README's $10,000-account window
(Jun 2024 to Nov 2026), where most of the profit came from long-only gold trades.

## Caveats

- Yahoo's index and front-month series are not the instruments the author traded: there's no bid/ask data, and `GC=F`
  roll gaps aren't back-adjusted. Gold-futures volume on Yahoo is sparse, which affects the VWAP rules there.
- These are daily-bar strategies only. The 1-hour and 4-hour results, the intraday studies and the portfolios weren't
  re-run (no long public intraday history).

## Re-running

```bash
python independent_check/fetch.py            # downloads daily bars to independent_check/data (git-ignored)
python independent_check/experiment.py NDX NAS100 2012-02-01 2021-09-30 2026-12-16 a09_turn_of_month a07_mfi_reversal
python independent_check/random_test.py
python independent_check/gold_test.py
python independent_check/chart.py
```

`harness.py` replaces `engine.data.load` with the Yahoo bars. Nothing else in the engine is changed.
