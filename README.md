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

The `src/` scripts are the planned pipeline entry points. They will generate synthetic source data, calculate fraud KPIs, and publish BI artifacts into `outputs/`.
