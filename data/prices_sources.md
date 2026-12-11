# `prices.csv` sources and capstone data repair

Download date of underlying Meridian ETF prices: **2026-10-22**.

## Capstone repair applied
In Project 2, `prices.csv` ended with a partial-month row (`2026-10-22`) only three weeks after `2026-09-01`, causing `portfolio.py` to annualize a partial month as a full month (`× 12`). For this integrated capstone, the incomplete `2026-10-22` observation was removed.

`data/prices.csv` contains **59 complete monthly observations** from **2021-11-01 through 2026-09-01** (`58` complete monthly returns), in oldest-to-newest order.

| CSV column | Proxy | Source |
| --- | --- | --- |
| `BIL` | SPDR Bloomberg 1-3 Month T-Bill ETF | Yahoo Finance monthly adjusted-close data |
| `IEF` | iShares 7-10 Year Treasury Bond ETF | Yahoo Finance monthly adjusted-close data |
| `LQD` | iShares iBoxx $ Investment Grade Corporate Bond ETF | Yahoo Finance monthly adjusted-close data |
| `ACWI` | iShares MSCI ACWI ETF | Yahoo Finance monthly adjusted-close data |

Adjusted-close prices incorporate provider adjustments for distributions and splits. Any return calculated from these historical series is a trailing annualized estimate, not a forecast.
