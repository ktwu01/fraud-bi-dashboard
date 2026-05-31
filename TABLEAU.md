# Tableau Workbook Design

This document explains how to connect Tableau to the extract shipped in this
project and how to rebuild the intended dashboard. All data is synthetic and
seeded, created only for portfolio and educational use.

## Data source

Connect Tableau Desktop or Tableau Public to:

```
outputs/tableau_extract.csv
```

This is a single wide, denormalized table (87,600 rows, one row per
date x market x channel x fraud type). A denormalized single table is the
simplest and most reliable shape for Tableau: no joins, no blends, every
dimension and measure on one row.

If the optional `tableauhyperapi` package is installed in the environment,
`src/build_tableau_extract.py` also writes a native `outputs/tableau_extract.hyper`
extract. That package does not ship wheels for every Python build, so when it is
absent the script skips the `.hyper` step and the CSV is the deliverable. To
produce the native extract, install the package and rerun the script:

```
pip install tableauhyperapi
python src/build_tableau_extract.py
```

## Fields

Dimensions:

- `date`, `year`, `quarter`, `month`, `month_name`, `week`, `day_of_week`,
  `is_weekend` (calendar hierarchy and filters)
- `market`, `channel`, `fraud_type`

Base measures (always aggregate with SUM):

- `total_transactions`, `fraud_cases`, `fraud_caught`, `uncaught_fraud`,
  `false_positives`, `loss_amount_usd`, `recovered_amount_usd`, `net_loss_usd`,
  `chargebacks`, `analyst_actions`

Row-level helper measures (for scatter plots and tooltips only):

- `fraud_rate`, `catch_rate`, `false_positive_rate`, `detection_latency_hours`

## Calculated fields (build these in Tableau)

Aggregate KPIs must be derived from summed measures, not by averaging the
row-level rate helpers, so that they are correctly volume weighted. Create
these calculated fields:

```
Fraud Rate          = SUM([fraud_cases]) / SUM([total_transactions])
Fraud per 10k       = [Fraud Rate] * 10000
Catch Rate          = SUM([fraud_caught]) / SUM([fraud_cases])
False-Positive Rate = SUM([false_positives]) / (SUM([false_positives]) + SUM([fraud_caught]))
Net Loss USD        = SUM([loss_amount_usd]) - SUM([recovered_amount_usd])
Recovery Rate       = SUM([recovered_amount_usd]) / SUM([loss_amount_usd])
MTTD (hours)        = SUM([detection_latency_hours] * [fraud_cases]) / SUM([fraud_cases])
Chargeback per 10k  = SUM([chargebacks]) / SUM([total_transactions]) * 10000
```

These match the definitions in `src/kpis.py` exactly, so the Tableau workbook,
the Excel workbook, and the matplotlib dashboard all report the same numbers.

## Suggested workbook (4 sheets + 1 dashboard)

1. KPI Scorecard: BANs (big aggregate numbers) for Net Loss USD, Catch Rate,
   False-Positive Rate, MTTD, Recovery Rate, and Fraud per 10k.
2. Trend: dual-axis line chart of Catch Rate and False-Positive Rate by
   `month`, with a bar layer of Net Loss USD.
3. By Market: horizontal bar of Net Loss USD by `market`, sorted descending,
   color-encoded by Catch Rate.
4. By Fraud Type: treemap or bar of Net Loss USD by `fraud_type`, with Catch
   Rate on the label.

Dashboard: place the scorecard across the top, Trend below it, and the two
breakdown sheets side by side at the bottom. Add `market`, `channel`,
`fraud_type`, and a `month` range as interactive filters applied to all sheets.

## Notes

- Use `is_weekend` to demonstrate weekend transaction seasonality.
- The synthetic data includes two injected fraud spikes (a promo-abuse spike and
  an account-takeover spike) so the Trend sheet shows actionable structure.
