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
| Total transactions | 4,783,616,636 |
| Total fraud cases | 615,687 |
| Fraud caught | 467,711 |
| False positives | 169,390 |
| Gross loss | $67,082,314 |
| Recovered | $50,048,077 |
| Net loss | $17,034,237 |
| Fraud per 10k transactions | 1.29 |
| Catch rate | 75.97% |
| False-positive rate | 26.59% |
| Recovery rate | 74.61% |
| Mean time to detect | 16.34 hours |
| Chargebacks per 10k transactions | 6.59 |

## Net loss by market (ranked)

| Market | Fraud cases | Net loss USD | Catch rate | False-positive rate |
| --- | --- | --- | --- | --- |
| United States | 154,189 | $4,260,262 | 75.92% | 26.58% |
| Indonesia | 90,804 | $2,519,718 | 75.88% | 26.58% |
| Brazil | 73,598 | $2,042,147 | 75.93% | 26.41% |
| United Kingdom | 67,648 | $1,869,715 | 76.01% | 26.60% |
| Japan | 49,544 | $1,379,107 | 76.14% | 26.58% |
| Germany | 49,775 | $1,364,301 | 76.14% | 26.58% |
| India | 57,842 | $1,326,078 | 76.00% | 26.58% |
| Mexico | 72,287 | $1,272,908 | 75.92% | 26.43% |

## Net loss by fraud type (ranked)

| Fraud type | Fraud cases | Net loss USD | Catch rate | MTTD (h) |
| --- | --- | --- | --- | --- |
| Payment Fraud | 136,306 | $4,990,033 | 79.97% | 11.5 |
| Account Takeover | 123,250 | $4,144,795 | 75.99% | 10.3 |
| Money Laundering | 61,329 | $2,939,465 | 64.94% | 36.0 |
| Chargeback Fraud | 102,339 | $2,615,635 | 79.01% | 8.0 |
| Promo Abuse | 121,582 | $1,495,189 | 81.97% | 19.2 |
| Fake Engagement | 70,881 | $849,120 | 80.01% | 22.7 |

## Stakeholder read

- Payment Fraud and Account Takeover drive the largest net loss and together
  account for over half of total exposure.
- Money Laundering is the weakest detection area: lowest catch rate (64.9%) and
  by far the longest mean time to detect (36 hours). It is the clearest target
  for investment in detection coverage.
- The false-positive rate sits near 27% across every market and fraud type,
  which points to review-threshold tuning to cut analyst load without losing
  catch rate.
- The synthetic series includes two injected spikes (a promo-abuse spike and an
  account-takeover spike) so the monthly trend panels show actionable structure.

## Artifacts produced

| Artifact | Path | Notes |
| --- | --- | --- |
| Excel BI workbook | `outputs/fraud_bi_dashboard.xlsx` | 4 sheets, native line/column/bar/pie charts, conditional formatting (color scales and data bars) |
| Stakeholder dashboard | `outputs/fraud_dashboard.png` | 6-panel matplotlib/seaborn figure |
| Tableau extract | `outputs/tableau_extract.csv` | 87,600 rows, 25 columns, denormalized; see `TABLEAU.md` |
| KPI tables | `data/kpi_*.csv` | daily, by market, by fraud type, by market-month, summary |
| Event table | `data/fraud_events.csv` | seeded synthetic source data |

To reproduce: `PYTHON=/path/to/python ./run.sh` (defaults to `python3`).
