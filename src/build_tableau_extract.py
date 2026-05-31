"""Build a Tableau-ready denormalized extract.

All data is SYNTHETIC and seeded, for portfolio and educational use only.

Tableau connects most cleanly to a single wide, denormalized table where every
dimension and every measure (plus a few pre-computed row-level helper measures)
sits on one row. This script reads the event-level table from
src/generate_data.py and writes outputs/tableau_extract.csv with calendar
fields and row-level KPI helpers added.

If the optional tableauhyperapi package is installed it ALSO writes a native
.hyper extract (outputs/tableau_extract.hyper). When that package is not
available (for example on Python builds it does not ship wheels for) the script
skips the .hyper step gracefully and the CSV plus TABLEAU.md are the deliverable.
"""

from __future__ import annotations

import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA_DIR = os.path.join(ROOT, "data")
OUT_DIR = os.path.join(ROOT, "outputs")
EVENTS_CSV = os.path.join(DATA_DIR, "fraud_events.csv")
OUT_CSV = os.path.join(OUT_DIR, "tableau_extract.csv")
OUT_HYPER = os.path.join(OUT_DIR, "tableau_extract.hyper")


def _safe_div(num: pd.Series, den: pd.Series) -> pd.Series:
    out = np.where(den != 0, num / den.replace(0, np.nan), 0.0)
    return pd.Series(out, index=num.index).replace([np.inf, -np.inf], 0.0).fillna(0.0)


def build_frame() -> pd.DataFrame:
    df = pd.read_csv(EVENTS_CSV, parse_dates=["date"])

    # Calendar fields for Tableau date hierarchies and filters.
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.strftime("%Y-%m")
    df["month_name"] = df["date"].dt.strftime("%b")
    df["quarter"] = "Q" + df["date"].dt.quarter.astype(str)
    df["week"] = df["date"].dt.isocalendar().week.astype(int)
    df["day_of_week"] = df["date"].dt.day_name()
    df["is_weekend"] = df["date"].dt.dayofweek.isin([5, 6])

    # Row-level KPI helpers. Aggregate KPIs in Tableau should be built as
    # calculated fields over SUM(...) measures, but these row helpers are handy
    # for quick scatter plots and tooltips.
    df["net_loss_usd"] = (df["loss_amount_usd"] - df["recovered_amount_usd"]).round(2)
    df["uncaught_fraud"] = (df["fraud_cases"] - df["fraud_caught"]).clip(lower=0)
    df["fraud_rate"] = _safe_div(df["fraud_cases"], df["total_transactions"]).round(6)
    df["catch_rate"] = _safe_div(df["fraud_caught"], df["fraud_cases"]).round(4)
    df["false_positive_rate"] = _safe_div(
        df["false_positives"], df["false_positives"] + df["fraud_caught"]
    ).round(4)

    cols = [
        "date", "year", "quarter", "month", "month_name", "week",
        "day_of_week", "is_weekend",
        "market", "channel", "fraud_type",
        "total_transactions", "fraud_cases", "fraud_caught", "uncaught_fraud",
        "false_positives", "loss_amount_usd", "recovered_amount_usd",
        "net_loss_usd", "detection_latency_hours", "chargebacks",
        "analyst_actions", "fraud_rate", "catch_rate", "false_positive_rate",
    ]
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df[cols]


def try_write_hyper(df: pd.DataFrame) -> bool:
    """Write a native .hyper extract if tableauhyperapi is importable."""
    try:
        from tableauhyperapi import (  # type: ignore
            Connection, CreateMode, HyperProcess, SqlType, TableDefinition,
            TableName, Telemetry, Inserter,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"tableauhyperapi not available, skipping .hyper extract ({exc}).")
        return False

    def sql_type(series: pd.Series):
        if pd.api.types.is_integer_dtype(series):
            return SqlType.big_int()
        if pd.api.types.is_float_dtype(series):
            return SqlType.double()
        if pd.api.types.is_bool_dtype(series):
            return SqlType.bool()
        return SqlType.text()

    table = TableName("Extract", "fraud_events")
    columns = [
        TableDefinition.Column(c, sql_type(df[c])) for c in df.columns
    ]
    if os.path.exists(OUT_HYPER):
        os.remove(OUT_HYPER)
    with HyperProcess(telemetry=Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp:
        with Connection(hp.endpoint, OUT_HYPER, CreateMode.CREATE_AND_REPLACE) as conn:
            conn.catalog.create_schema("Extract")
            conn.catalog.create_table(TableDefinition(table, columns))
            with Inserter(conn, TableName("Extract", "fraud_events")) as ins:
                ins.add_rows(df.itertuples(index=False, name=None))
                ins.execute()
    print(f"Wrote native Tableau extract: {OUT_HYPER}")
    return True


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    df = build_frame()
    df.to_csv(OUT_CSV, index=False)
    print(f"Wrote Tableau-ready CSV extract: {OUT_CSV}")
    print(f"Rows: {len(df):,}  Columns: {len(df.columns)}")
    try_write_hyper(df)


if __name__ == "__main__":
    main()
