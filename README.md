# Fraud Operations BI Dashboard (Synthetic Demo)

This project is a Python data and business-intelligence portfolio demo for fraud-operations reporting. It builds a seeded synthetic fraud-operations dataset, a fraud-KPI metrics layer, an Excel (.xlsx) BI deliverable with native charts and conditional formatting, a Tableau-ready CSV extract, and a matplotlib/seaborn stakeholder dashboard PNG.

All data in this project is synthetic and created only for portfolio and educational use. It does not contain real user, transaction, platform, or enforcement data.

## JD mapping

This project maps directly to the following job-description responsibilities:

- "Developing graphical and visual representations of data using business intelligence tool Excel or Tableau"
- "Define key performance metrics and build detailed reporting models for effective tracking, reporting, and feedback"
- "Communicate findings and complex results to key stakeholders"

## Quickstart

```bash
./run.sh
```

## Project structure

```text
fraud-bi-dashboard/
├── README.md
├── LICENSE
├── requirements.txt
├── run.sh
├── .gitignore
├── src/
│   ├── generate_data.py
│   ├── kpis.py
│   ├── build_excel.py
│   ├── build_tableau_extract.py
│   └── build_dashboard.py
├── data/
│   └── .gitkeep
└── outputs/
    └── .gitkeep
```

The `src/` scripts are the pipeline entry points, run in order by `run.sh`. They generate the seeded synthetic source data, calculate fraud KPIs, and publish the BI artifacts into `outputs/`:

- `generate_data.py` writes `data/fraud_events.csv` (87,600 synthetic event rows).
- `kpis.py` builds the volume-weighted KPI tables under `data/kpi_*.csv`.
- `build_excel.py` writes `outputs/fraud_bi_dashboard.xlsx` (4 sheets, native line/column/bar/pie charts, conditional formatting).
- `build_tableau_extract.py` writes `outputs/tableau_extract.csv` and, when `tableauhyperapi` is installed, `outputs/tableau_extract.hyper`.
- `build_dashboard.py` writes the stakeholder summary `outputs/fraud_dashboard.png`.

See `RESULTS.md` for the headline KPIs and `TABLEAU.md` for the Tableau workbook design. All KPIs are computed from synthetic data and are not benchmark results.
