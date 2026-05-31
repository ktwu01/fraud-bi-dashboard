#!/usr/bin/env bash
set -euo pipefail

PYTHON="${PYTHON:-python3}"

echo "Generating synthetic fraud-operations data..."
"$PYTHON" src/generate_data.py

echo "Building fraud KPI metrics layer..."
"$PYTHON" src/kpis.py

echo "Building Excel BI deliverable..."
"$PYTHON" src/build_excel.py

echo "Building Tableau-ready CSV extract..."
"$PYTHON" src/build_tableau_extract.py

echo "Building stakeholder dashboard PNG..."
"$PYTHON" src/build_dashboard.py
