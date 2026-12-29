# Orchestra Reserves

**Live dashboard:** https://reby0318.github.io/orchestra-reserves/

**If no new money came in, how long could a US orchestra keep paying its bills?**

| | |
|---|---|
| **Why** | An orchestra can look wealthy and still run short, because much of its money is tied up in buildings or gifts with conditions. |
| **What** | Months of spendable money for 366 US orchestras, with a focus on the 310 that spend under $5 million a year. |
| **How** | I used eight years of public IRS tax data, tested other ways to measure it, and simulated a fall in gifts. |
| **Purpose** | To give boards and funders one number to watch. |
| **Insight** | The typical cushion went from 2.5 months in 2019 to 6.8 in 2022, then fell to 4.8 in 2024. In 2024, 57% lost money. |
| **Takeaway** | Track spendable months, not total assets, and set a floor before the money runs low. |

## Open it
Double-click `Start.command` to rebuild, check and open everything, or open a file:
- **[Dashboard](outputs/DASHBOARD.html): start here.** Charts, a calculator for your own orchestra and a lookup
- [Report](outputs/ORCHESTRA_RESERVES_REPORT.md): findings, actions and limits
- [Workbook](outputs/orchestra_reserves.xlsx): live formulas, every orchestra, stress test, checks and sources

## How it works
| Step | File |
|---|---|
| Download the IRS files and keep the orchestras (about 800 MB, only needed to refresh) | `collect.py` |
| Calculate months, trend, stress test and checks | `score.py` |
| Build the workbook, report and dashboard | `workbook.py`, `report.py`, `dashboard.py` |
| Recalculate everything with separate code | `audit.py` |

## Limits
- It measures a cushion. It doesn't predict which orchestra will close.
- Orchestras that already closed are partly missing, and very small groups aren't included.
- 58 orchestras couldn't be measured, because their filings don't separate restricted money.
- Money kept in a separate foundation isn't counted.
- Which groups count as orchestras was judged from their names.

## Data and credit
Public data from the [IRS](https://www.irs.gov/statistics/soi-tax-stats-annual-extract-of-tax-exempt-organization-financial-data). The code was written with Claude.
