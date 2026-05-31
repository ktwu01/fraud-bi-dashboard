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
| Gross loss | $20,008,395 |
| Recovered | $14,513,748 |
| Net loss | $5,494,647 |
| Fraud per 10k transactions | 17.86 |
| Catch rate | 74.45% |
| False-positive rate | 27.49% |
| Recovery rate | 72.54% |
| Mean time to detect | 12.66 hours |
| Chargebacks per 10k transactions | 2.10 |

## Net loss by market (ranked)

| Market | Fraud cases | Net loss USD | Catch rate | False-positive rate |
| --- | --- | --- | --- | --- |
| United States | 115,853 | $1,219,523 | 74.56% | 27.29% |
| Indonesia | 90,804 | $820,317 | 74.46% | 23.31% |
| Brazil | 73,598 | $655,623 | 74.42% | 24.36% |
| United Kingdom | 67,648 | $550,234 | 74.32% | 32.96% |
| India | 87,420 | $544,717 | 74.32% | 26.03% |
| Japan | 58,282 | $533,245 | 74.39% | 40.01% |
| Germany | 49,775 | $490,673 | 74.78% | 34.76% |
| Mexico | 72,307 | $450,208 | 74.58% | 24.75% |

## Net loss by fraud type (ranked)

| Fraud type | Fraud cases | Net loss USD | Catch rate | MTTD (h) |
| --- | --- | --- | --- | --- |
| Account Takeover | 123,844 | $1,233,521 | 74.43% | 10.1 |
| Payment Fraud | 93,474 | $919,779 | 78.51% | 6.4 |
| Promo Abuse | 156,646 | $830,043 | 72.59% | 14.8 |
| Fake Engagement | 153,157 | $763,776 | 82.34% | 16.7 |
| Money Laundering | 61,329 | $635,896 | 59.21% | 32.4 |
| Chargeback Fraud | 102,339 | $575,711 | 79.01% | 14.5 |

## Stakeholder read

- Account Takeover and Payment Fraud drive the largest net loss and together
  account for roughly 39 percent of total exposure.
- Money Laundering is the weakest detection area: lowest catch rate (59.2%),
  highest false-positive rate (69.9%), and by far the longest mean time to
  detect (32.4 hours). It is the clearest target for investment in detection
  coverage.
- The blended false-positive rate sits near 27 percent, with Japan (40.0%),
  Germany (34.8%), and the United Kingdom (33.0%) running notably higher. That
  points to review-threshold tuning in those markets to cut analyst load
  without losing catch rate.
- The synthetic series includes two injected spikes (a July promo-abuse spike
  and an October account-takeover spike) so the monthly trend panels show
  actionable structure.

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
