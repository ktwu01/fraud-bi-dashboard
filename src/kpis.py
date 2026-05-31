"""Fraud operations KPI layer for synthetic fraud-events data.

This module reads the synthetic dataset produced by ``src/generate_data.py``,
aggregates count and dollar measures, derives consistent fraud KPIs, and writes
tidy CSV tables for Excel, Tableau, and dashboard builders.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
INPUT_PATH = DATA_DIR / "fraud_events.csv"

COUNT_COLUMNS = [
    "total_transactions",
    "fraud_cases",
    "fraud_caught",
    "false_positives",
    "chargebacks",
]
DOLLAR_COLUMNS = ["loss_amount_usd", "recovered_amount_usd"]
AGG_COLUMNS = COUNT_COLUMNS + DOLLAR_COLUMNS + ["mttd_weighted_hours"]
EXPORT_KPI_COLUMNS = [
    "total_transactions",
    "fraud_cases",
    "fraud_caught",
    "false_positives",
    "loss_amount_usd",
    "recovered_amount_usd",
    "net_loss_usd",
    "fraud_rate",
    "fraud_per_10k",
    "catch_rate",
    "false_positive_rate",
    "recovery_rate",
    "mttd_hours",
    "chargebacks",
    "chargeback_per_10k",
]
RATE_COLUMNS = ["fraud_rate", "catch_rate", "false_positive_rate", "recovery_rate", "chargeback_rate"]
PER_10K_COLUMNS = ["fraud_per_10k", "chargeback_per_10k"]
SUMMARY_KEYS = [
    "period_start",
    "period_end",
    *EXPORT_KPI_COLUMNS,
    "chargeback_rate",
]


def safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    """Divide two series and return 0 where the denominator is zero."""
    numerator_array = numerator.to_numpy(dtype=float)
    denominator_array = denominator.to_numpy(dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        result = np.where(denominator_array != 0, numerator_array / denominator_array, 0.0)
    return pd.Series(result, index=numerator.index)


def derive_kpis(aggregated: pd.DataFrame) -> pd.DataFrame:
    """Derive KPI columns from already aggregated counts, dollars, and MTTD weight.

    The caller must sum count and dollar measures before this helper runs.
    """
    kpis = aggregated.copy()

    # net_loss_usd = loss_amount_usd - recovered_amount_usd
    kpis["net_loss_usd"] = kpis["loss_amount_usd"] - kpis["recovered_amount_usd"]

    # fraud_rate = fraud_cases / total_transactions
    kpis["fraud_rate"] = safe_divide(kpis["fraud_cases"], kpis["total_transactions"])

    # fraud_per_10k = fraud_rate * 10,000
    kpis["fraud_per_10k"] = kpis["fraud_rate"] * 10_000

    # catch_rate = fraud_caught / fraud_cases
    kpis["catch_rate"] = safe_divide(kpis["fraud_caught"], kpis["fraud_cases"])

    # false_positive_rate = false_positives / (false_positives + fraud_caught)
    flag_denominator = kpis["false_positives"] + kpis["fraud_caught"]
    kpis["false_positive_rate"] = safe_divide(kpis["false_positives"], flag_denominator)

    # recovery_rate = recovered_amount_usd / loss_amount_usd
    kpis["recovery_rate"] = safe_divide(kpis["recovered_amount_usd"], kpis["loss_amount_usd"])

    # mttd_hours = case-weighted mean of detection_latency_hours using fraud_cases as weights
    kpis["mttd_hours"] = safe_divide(kpis["mttd_weighted_hours"], kpis["fraud_cases"])

    # chargeback_rate = chargebacks / total_transactions
    kpis["chargeback_rate"] = safe_divide(kpis["chargebacks"], kpis["total_transactions"])

    # chargeback_per_10k = chargeback_rate * 10,000
    kpis["chargeback_per_10k"] = kpis["chargeback_rate"] * 10_000

    kpis = kpis.replace([np.inf, -np.inf], 0).fillna(0)
    kpis[COUNT_COLUMNS] = kpis[COUNT_COLUMNS].round(0).astype(int)
    kpis[DOLLAR_COLUMNS + ["net_loss_usd"]] = kpis[DOLLAR_COLUMNS + ["net_loss_usd"]].round(2)
    kpis[RATE_COLUMNS] = kpis[RATE_COLUMNS].round(4)
    kpis[PER_10K_COLUMNS + ["mttd_hours"]] = kpis[PER_10K_COLUMNS + ["mttd_hours"]].round(4)
    return kpis.drop(columns=["mttd_weighted_hours"])


def aggregate_kpis(data: pd.DataFrame, group_columns: list[str] | None = None) -> pd.DataFrame:
    """Aggregate base measures by group and derive fraud KPIs."""
    group_columns = group_columns or []
    agg_map = {column: "sum" for column in AGG_COLUMNS}

    if group_columns:
        aggregated = data.groupby(group_columns, dropna=False, as_index=False).agg(agg_map)
    else:
        aggregated = pd.DataFrame([data.agg(agg_map)])

    kpis = derive_kpis(aggregated)
    return kpis[group_columns + EXPORT_KPI_COLUMNS]


def aggregate_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Aggregate the full period and derive headline KPIs for reporting."""
    agg_map = {column: "sum" for column in AGG_COLUMNS}
    summary = derive_kpis(pd.DataFrame([data.agg(agg_map)]))
    summary.insert(0, "period_start", data["date"].min())
    summary.insert(1, "period_end", data["date"].max())
    return summary


def build_summary_table(summary: pd.DataFrame, days_covered: int) -> pd.DataFrame:
    """Return a long-form key/value table of whole-period totals and rates.

    Adds a few stakeholder-friendly aliases (days_covered, gross_loss_usd) on
    top of the canonical KPI keys so the Excel and dashboard builders can read
    one consistent summary table.
    """
    row = summary.iloc[0]
    records = [{"metric": key, "value": row[key]} for key in SUMMARY_KEYS]
    # gross_loss_usd is an explicit alias of loss_amount_usd (the dollars
    # exposed by all fraud before recovery) for clearer stakeholder labeling.
    records.append({"metric": "gross_loss_usd", "value": row["loss_amount_usd"]})
    records.append({"metric": "days_covered", "value": days_covered})
    return pd.DataFrame(records)


def load_events(path: Path = INPUT_PATH) -> pd.DataFrame:
    """Load fraud events and add reusable calendar and MTTD helper columns."""
    data = pd.read_csv(path, parse_dates=["date"])
    data["date"] = data["date"].dt.date.astype(str)
    data["month"] = pd.to_datetime(data["date"]).dt.to_period("M").astype(str)
    data["mttd_weighted_hours"] = data["detection_latency_hours"] * data["fraud_cases"]
    return data


def write_outputs(data: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Build and write all KPI tables."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    daily = aggregate_kpis(data, ["date"])
    by_market = aggregate_kpis(data, ["market"]).sort_values("net_loss_usd", ascending=False)
    by_fraud_type = aggregate_kpis(data, ["fraud_type"]).sort_values("net_loss_usd", ascending=False)
    by_market_month = aggregate_kpis(data, ["market", "month"]).sort_values(["market", "month"])
    summary = aggregate_summary(data)

    outputs = {
        "kpi_daily": daily,
        "kpi_by_market": by_market,
        "kpi_by_fraud_type": by_fraud_type,
        "kpi_by_market_month": by_market_month,
        "kpi_summary": build_summary_table(summary, data["date"].nunique()),
    }

    for name, frame in outputs.items():
        frame.to_csv(DATA_DIR / f"{name}.csv", index=False)

    outputs["headline_summary"] = summary
    return outputs


def print_summary(summary: pd.DataFrame) -> None:
    """Print concise headline KPIs to stdout."""
    row = summary.iloc[0]
    print("Fraud KPI summary")
    print(f"Period: {row['period_start']} to {row['period_end']}")
    print(f"Transactions: {int(row['total_transactions']):,}")
    print(f"Fraud cases: {int(row['fraud_cases']):,} ({row['fraud_per_10k']:,.2f} per 10k)")
    print(f"Catch rate: {row['catch_rate']:.4f}")
    print(f"False positive rate: {row['false_positive_rate']:.4f}")
    print(f"Net loss: ${row['net_loss_usd']:,.2f}")
    print(f"Recovery rate: {row['recovery_rate']:.4f}")
    print(f"MTTD: {row['mttd_hours']:,.2f} hours")
    print(f"Chargebacks: {int(row['chargebacks']):,} ({row['chargeback_per_10k']:,.2f} per 10k)")


def main() -> None:
    data = load_events()
    outputs = write_outputs(data)
    print_summary(outputs["headline_summary"])


if __name__ == "__main__":
    main()
