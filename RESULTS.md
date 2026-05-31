# Results: Fraud Operations BI Dashboard

All numbers below come from the seeded synthetic dataset produced by this
project. The data is synthetic and for portfolio and educational use only. It
does not contain real user, transaction, platform, or enforcement data. Because
the generator is seeded (`np.random.default_rng(42)`), rerunning `./run.sh`
reproduces these exact figures.

## Coverage

- Period: 2025-01-01 to 2025-12-31 (365 days)
- Grain: one row per date x market x channel x fraud type (87,600 event rows)
- Dimensions: 8 markets, 5 channels, 6 fraud types

## KPIs defined and computed

Every KPI is derived from summed counts and dollars (volume weighted), not by
averaging row-level rates. Definitions live in `src/kpis.py` and are mirrored in
`TABLEAU.md` so the Excel, Tableau, and matplotlib artifacts agree.

- fraud_rate = fraud_cases / total_transactions (also fraud_per_10k)
- catch_rate (detection rate) = fraud_caught / fraud_cases
- false_positive_rate = false_positives / (false_positives + fraud_caught)
- net_loss_usd = loss_amount_usd - recovered_amount_usd
- recovery_rate = recovered_amount_usd / loss_amount_usd
- mttd_hours (mean time to detect) = case-weighted mean of detection latency
- chargeback_rate = chargebacks / total_transactions (also chargeback_per_10k)

## Headline numbers (whole period)

| Metric | Value |
| --- | --- |
| Total transactions | 344,669,986 |
| Total fraud cases | 615,687 |
| Fraud caught | 458,386 |
| False positives | 173,766 |
| Gross loss | $40,222,937 |
| Recovered | $16,358,546 |
| Net loss | $23,864,391 |
| Fraud per 10k transactions | 17.86 |
| Catch rate | 74.45% |
| False-positive rate | 27.49% |
| Recovery rate | 40.67% |
| Mean time to detect | 12.66 hours |
| Chargebacks per 10k transactions | 2.10 |

## Net loss by market (ranked)

| Market | Fraud cases | Net loss USD | Catch rate | False-positive rate |
| --- | --- | --- | --- | --- |
| United States | 136,266 | $5,278,165 | 74.56% | 27.29% |
| India | 130,659 | $5,074,132 | 74.32% | 26.03% |
| Indonesia | 109,674 | $4,221,103 | 74.46% | 23.31% |
| Brazil | 81,779 | $3,166,570 | 74.42% | 24.36% |
| Mexico | 48,677 | $1,879,700 | 74.46% | 24.75% |
| United Kingdom | 40,462 | $1,577,282 | 74.32% | 32.96% |
| Germany | 35,452 | $1,384,792 | 74.78% | 34.76% |
| Japan | 32,718 | $1,282,648 | 74.39% | 40.01% |

## Net loss by fraud type (ranked)

| Fraud type | Fraud cases | Net loss USD | Catch rate | Recovery rate | MTTD (h) |
| --- | --- | --- | --- | --- | --- |
| Fake Engagement | 153,157 | $7,417,295 | 82.34% | 45.71% | 13.6 |
| Promo Abuse | 156,646 | $5,147,653 | 70.31% | 37.13% | 11.1 |
| Account Takeover | 123,844 | $4,572,345 | 74.43% | 39.95% | 7.7 |
| Payment Fraud | 93,474 | $3,011,487 | 78.51% | 42.83% | 6.4 |
| Chargeback Fraud | 64,622 | $2,232,493 | 65.60% | 33.85% | 25.6 |
| Money Laundering | 23,944 | $1,483,118 | 59.21% | 29.96% | 32.4 |

## Stakeholder read

- Fake Engagement carries the largest net loss ($7,417,295), followed by the next ranked fraud types in the table above.
- Money Laundering is the weakest detection area: lowest catch rate (59.21%). Money Laundering has the longest mean time to detect (32.4 hours). These are the clearest targets for investment in detection coverage.
- The blended false-positive rate is 27.49%, with Japan (40.01%), Germany (34.76%), United Kingdom (32.96%) running notably higher. That points to review-threshold tuning in those markets to cut analyst load without losing catch rate.
- The synthetic series includes two injected spikes (a July promo-abuse spike and an October account-takeover spike) so the monthly trend panels show actionable structure.

## Artifacts produced

| Artifact | Path | Notes |
| --- | --- | --- |
| Excel BI workbook | `outputs/fraud_bi_dashboard.xlsx` | 4 sheets (Exec Summary, KPI Trend, By Market, By Fraud Type); native line, column, bar, and pie charts; conditional formatting (3-color scales and data bars) |
| Stakeholder dashboard | `outputs/fraud_dashboard.png` | 6-panel matplotlib/seaborn figure |
| Tableau extract (CSV) | `outputs/tableau_extract.csv` | 87,600 rows, 25 columns, denormalized; see `TABLEAU.md` |
| Tableau extract (Hyper) | `outputs/tableau_extract.hyper` | native extract, written when `tableauhyperapi` is installed |
| KPI tables | `data/kpi_*.csv` | daily, by market, by fraud type, by market-month, summary |
| Event table | `data/fraud_events.csv` | seeded synthetic source data |

To reproduce: `PYTHON=/path/to/python ./run.sh` (defaults to `python3`).
