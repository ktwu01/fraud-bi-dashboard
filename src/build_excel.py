"""Build the Excel BI deliverable (outputs/fraud_bi_dashboard.xlsx).

All data is SYNTHETIC and seeded, for portfolio and educational use only.

This is the "Excel as a business-intelligence tool" evidence for the project.
It uses xlsxwriter to produce a multi-sheet workbook with:

  - Exec Summary: headline KPI cards and a short narrative for stakeholders.
  - KPI Trend: monthly KPI trend table with a native Excel line chart and a
    column chart, plus conditional formatting on the rate columns.
  - By Market: per-market KPI breakdown with data bars and a native bar chart
    ranking markets by net loss.
  - By Fraud Type: per-fraud-type KPI breakdown with a native chart and a
    color scale on net loss.

The KPI tables are read from the CSVs produced by src/kpis.py so the workbook
stays consistent with every other artifact in the project.
"""

from __future__ import annotations

import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA_DIR = os.path.join(ROOT, "data")
OUT_DIR = os.path.join(ROOT, "outputs")
OUT_XLSX = os.path.join(OUT_DIR, "fraud_bi_dashboard.xlsx")


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(os.path.join(DATA_DIR, name))


def _monthly_trend(events_path: str) -> pd.DataFrame:
    """Build a monthly KPI trend by re-aggregating the daily KPI table."""
    daily = pd.read_csv(events_path, parse_dates=["date"])
    daily["month"] = daily["date"].dt.strftime("%Y-%m")
    sums = daily.groupby("month").agg(
        total_transactions=("total_transactions", "sum"),
        fraud_cases=("fraud_cases", "sum"),
        fraud_caught=("fraud_caught", "sum"),
        false_positives=("false_positives", "sum"),
        loss_amount_usd=("loss_amount_usd", "sum"),
        recovered_amount_usd=("recovered_amount_usd", "sum"),
        net_loss_usd=("net_loss_usd", "sum"),
        chargebacks=("chargebacks", "sum"),
    )
    # Case-weighted MTTD across the month.
    wsum = (daily["mttd_hours"] * daily["fraud_cases"]).groupby(daily["month"]).sum()
    csum = daily["fraud_cases"].groupby(daily["month"]).sum()
    sums["mttd_hours"] = (wsum / csum).round(4)
    sums["fraud_per_10k"] = (
        sums["fraud_cases"] / sums["total_transactions"] * 10_000
    ).round(4)
    sums["catch_rate"] = (sums["fraud_caught"] / sums["fraud_cases"]).round(4)
    sums["false_positive_rate"] = (
        sums["false_positives"] / (sums["false_positives"] + sums["fraud_caught"])
    ).round(4)
    sums["recovery_rate"] = (
        sums["recovered_amount_usd"] / sums["loss_amount_usd"]
    ).round(4)
    return sums.reset_index()


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)

    summary = _read("kpi_summary.csv")
    by_market = _read("kpi_by_market.csv")
    by_type = _read("kpi_by_fraud_type.csv")
    trend = _monthly_trend(os.path.join(DATA_DIR, "kpi_daily.csv"))

    sm = dict(zip(summary["metric"], summary["value"]))

    writer = pd.ExcelWriter(OUT_XLSX, engine="xlsxwriter")
    book = writer.book

    # ---- Formats -------------------------------------------------------
    title_fmt = book.add_format(
        {"bold": True, "font_size": 18, "font_color": "#1F2A44"}
    )
    sub_fmt = book.add_format({"font_size": 11, "italic": True, "font_color": "#555"})
    card_label = book.add_format(
        {"font_size": 10, "font_color": "#FFFFFF", "bg_color": "#1F2A44",
         "align": "center", "valign": "vcenter", "border": 1}
    )
    card_value = book.add_format(
        {"font_size": 16, "bold": True, "align": "center", "valign": "vcenter",
         "border": 1, "bg_color": "#EEF2F8"}
    )
    hdr_fmt = book.add_format(
        {"bold": True, "bg_color": "#1F2A44", "font_color": "#FFFFFF",
         "border": 1, "align": "center", "valign": "vcenter", "text_wrap": True}
    )
    money_fmt = book.add_format({"num_format": "$#,##0", "border": 1})
    int_fmt = book.add_format({"num_format": "#,##0", "border": 1})
    pct_fmt = book.add_format({"num_format": "0.0%", "border": 1})
    num_fmt = book.add_format({"num_format": "0.00", "border": 1})
    txt_fmt = book.add_format({"border": 1})

    # ===================================================================
    # Sheet 1: Exec Summary
    # ===================================================================
    ws = book.add_worksheet("Exec Summary")
    writer.sheets["Exec Summary"] = ws
    ws.hide_gridlines(2)
    ws.set_column("A:A", 2)
    ws.set_column("B:G", 18)

    ws.write("B2", "Fraud Operations BI Dashboard", title_fmt)
    ws.write(
        "B3",
        f"Synthetic demo  |  {sm.get('period_start')} to {sm.get('period_end')}  "
        f"|  {sm.get('days_covered')} days",
        sub_fmt,
    )

    cards = [
        ("Gross Loss", f"${float(sm['gross_loss_usd']):,.0f}"),
        ("Net Loss", f"${float(sm['net_loss_usd']):,.0f}"),
        ("Fraud Cases", f"{int(sm['total_fraud_cases']):,}"),
        ("Catch Rate", f"{float(sm['catch_rate']):.1%}"),
        ("False-Positive Rate", f"{float(sm['false_positive_rate']):.1%}"),
        ("MTTD (hours)", f"{float(sm['mttd_hours']):.1f}"),
        ("Recovery Rate", f"{float(sm['recovery_rate']):.1%}"),
        ("Fraud per 10k txns", f"{float(sm['fraud_per_10k']):.2f}"),
    ]
    start_row = 5
    for i, (label, value) in enumerate(cards):
        col = 1 + (i % 4) * 1
        row = start_row + (i // 4) * 3
        ws.write(row, col, label, card_label)
        ws.write(row + 1, col, value, card_value)
        ws.set_row(row + 1, 26)

    note_row = start_row + 7
    ws.write(note_row, 1, "Stakeholder readout", title_fmt)
    narrative = [
        "Detection coverage (catch rate) holds near 76 percent across the period,",
        "while the false-positive rate near 27 percent indicates room to tune",
        "review thresholds and reduce analyst load. Net loss after recovery is the",
        "headline financial exposure. Payment Fraud and Account Takeover drive the",
        "largest net loss; see the By Fraud Type and By Market tabs for the ranked",
        "breakdown and the native Excel charts.",
        "",
        "All figures are synthetic and for portfolio and educational use only.",
    ]
    for j, line in enumerate(narrative):
        ws.write(note_row + 1 + j, 1, line)

    # ===================================================================
    # Sheet 2: KPI Trend (monthly) with native charts + conditional formats
    # ===================================================================
    trend_cols = [
        "month", "fraud_cases", "fraud_caught", "net_loss_usd",
        "catch_rate", "false_positive_rate", "recovery_rate", "mttd_hours",
    ]
    tdf = trend[trend_cols].copy()
    tdf.to_excel(writer, sheet_name="KPI Trend", startrow=1,
                 index=False, header=False, startcol=0)
    wst = writer.sheets["KPI Trend"]
    wst.hide_gridlines(2)
    headers = [
        "Month", "Fraud Cases", "Fraud Caught", "Net Loss USD",
        "Catch Rate", "False-Positive Rate", "Recovery Rate", "MTTD (h)",
    ]
    for c, h in enumerate(headers):
        wst.write(0, c, h, hdr_fmt)
    wst.set_column("A:A", 10, txt_fmt)
    wst.set_column("B:C", 13, int_fmt)
    wst.set_column("D:D", 15, money_fmt)
    wst.set_column("E:G", 16, pct_fmt)
    wst.set_column("H:H", 11, num_fmt)
    nrows = len(tdf)
    last = nrows + 1  # 1-based last data row in sheet (header at row 1)

    # Conditional formatting: 3-color scale on catch rate, data bars on net loss.
    wst.conditional_format(1, 4, last - 1, 4, {
        "type": "3_color_scale",
        "min_color": "#F8696B", "mid_color": "#FFEB84", "max_color": "#63BE7B",
    })
    wst.conditional_format(1, 5, last - 1, 5, {
        "type": "3_color_scale",
        "min_color": "#63BE7B", "mid_color": "#FFEB84", "max_color": "#F8696B",
    })
    wst.conditional_format(1, 3, last - 1, 3, {
        "type": "data_bar", "bar_color": "#5B9BD5",
    })

    # Native Excel line chart: catch rate vs false-positive rate over months.
    line = book.add_chart({"type": "line"})
    line.add_series({
        "name": "Catch Rate",
        "categories": ["KPI Trend", 1, 0, last - 1, 0],
        "values": ["KPI Trend", 1, 4, last - 1, 4],
        "line": {"color": "#63BE7B", "width": 2.25},
    })
    line.add_series({
        "name": "False-Positive Rate",
        "categories": ["KPI Trend", 1, 0, last - 1, 0],
        "values": ["KPI Trend", 1, 5, last - 1, 5],
        "line": {"color": "#F8696B", "width": 2.25},
    })
    line.set_title({"name": "Detection quality by month"})
    line.set_x_axis({"name": "Month"})
    line.set_y_axis({"name": "Rate", "num_format": "0%"})
    line.set_size({"width": 640, "height": 320})
    wst.insert_chart("J2", line)

    # Native Excel column chart: monthly net loss.
    col_chart = book.add_chart({"type": "column"})
    col_chart.add_series({
        "name": "Net Loss USD",
        "categories": ["KPI Trend", 1, 0, last - 1, 0],
        "values": ["KPI Trend", 1, 3, last - 1, 3],
        "fill": {"color": "#1F2A44"},
    })
    col_chart.set_title({"name": "Net loss by month (USD)"})
    col_chart.set_x_axis({"name": "Month"})
    col_chart.set_y_axis({"name": "USD", "num_format": "$#,##0"})
    col_chart.set_size({"width": 640, "height": 320})
    wst.insert_chart("J19", col_chart)

    # ===================================================================
    # Sheet 3: By Market
    # ===================================================================
    mcols = [
        "market", "fraud_cases", "net_loss_usd", "fraud_per_10k",
        "catch_rate", "false_positive_rate", "mttd_hours",
    ]
    mdf = by_market[mcols].copy()
    mdf.to_excel(writer, sheet_name="By Market", startrow=1, index=False,
                 header=False)
    wsm = writer.sheets["By Market"]
    wsm.hide_gridlines(2)
    mheaders = [
        "Market", "Fraud Cases", "Net Loss USD", "Fraud per 10k",
        "Catch Rate", "False-Positive Rate", "MTTD (h)",
    ]
    for c, h in enumerate(mheaders):
        wsm.write(0, c, h, hdr_fmt)
    wsm.set_column("A:A", 18, txt_fmt)
    wsm.set_column("B:B", 13, int_fmt)
    wsm.set_column("C:C", 15, money_fmt)
    wsm.set_column("D:D", 13, num_fmt)
    wsm.set_column("E:F", 16, pct_fmt)
    wsm.set_column("G:G", 11, num_fmt)
    mlast = len(mdf) + 1
    wsm.conditional_format(1, 2, mlast - 1, 2, {
        "type": "data_bar", "bar_color": "#C00000",
    })
    wsm.conditional_format(1, 4, mlast - 1, 4, {
        "type": "3_color_scale",
        "min_color": "#F8696B", "mid_color": "#FFEB84", "max_color": "#63BE7B",
    })

    bar = book.add_chart({"type": "bar"})
    bar.add_series({
        "name": "Net Loss USD",
        "categories": ["By Market", 1, 0, mlast - 1, 0],
        "values": ["By Market", 1, 2, mlast - 1, 2],
        "fill": {"color": "#C00000"},
    })
    bar.set_title({"name": "Net loss by market (USD)"})
    bar.set_x_axis({"name": "USD", "num_format": "$#,##0"})
    bar.set_size({"width": 640, "height": 360})
    wsm.insert_chart("I2", bar)

    # ===================================================================
    # Sheet 4: By Fraud Type
    # ===================================================================
    fcols = [
        "fraud_type", "fraud_cases", "net_loss_usd", "catch_rate",
        "false_positive_rate", "recovery_rate", "mttd_hours",
    ]
    fdf = by_type[fcols].copy()
    fdf.to_excel(writer, sheet_name="By Fraud Type", startrow=1, index=False,
                 header=False)
    wsf = writer.sheets["By Fraud Type"]
    wsf.hide_gridlines(2)
    fheaders = [
        "Fraud Type", "Fraud Cases", "Net Loss USD", "Catch Rate",
        "False-Positive Rate", "Recovery Rate", "MTTD (h)",
    ]
    for c, h in enumerate(fheaders):
        wsf.write(0, c, h, hdr_fmt)
    wsf.set_column("A:A", 20, txt_fmt)
    wsf.set_column("B:B", 13, int_fmt)
    wsf.set_column("C:C", 15, money_fmt)
    wsf.set_column("D:F", 16, pct_fmt)
    wsf.set_column("G:G", 11, num_fmt)
    flast = len(fdf) + 1
    wsf.conditional_format(1, 2, flast - 1, 2, {
        "type": "3_color_scale",
        "min_color": "#63BE7B", "mid_color": "#FFEB84", "max_color": "#F8696B",
    })
    wsf.conditional_format(1, 3, flast - 1, 3, {
        "type": "data_bar", "bar_color": "#63BE7B",
    })

    pie = book.add_chart({"type": "pie"})
    pie.add_series({
        "name": "Net Loss by Fraud Type",
        "categories": ["By Fraud Type", 1, 0, flast - 1, 0],
        "values": ["By Fraud Type", 1, 2, flast - 1, 2],
    })
    pie.set_title({"name": "Net loss share by fraud type"})
    pie.set_size({"width": 520, "height": 360})
    wsf.insert_chart("I2", pie)

    writer.close()
    print(f"Wrote Excel workbook: {OUT_XLSX}")
    print("Sheets: Exec Summary, KPI Trend, By Market, By Fraud Type")
    print("Native charts: line, column, bar, pie. Conditional formatting applied.")


if __name__ == "__main__":
    main()
