"""Build the static stakeholder dashboard PNG (outputs/fraud_dashboard.png).

All data is SYNTHETIC and seeded, for portfolio and educational use only.

This is the "communicate findings to stakeholders" artifact: a single
multi-panel matplotlib/seaborn figure that a non-technical reader can scan in
under a minute. It reads the KPI tables produced by src/kpis.py so it stays
consistent with the Excel and Tableau deliverables.

Panels:
  1. KPI scorecard strip (headline numbers).
  2. Net loss by month (bar) with a 3-month rolling trend line.
  3. Catch rate vs false-positive rate by month (dual line).
  4. Net loss by market (horizontal bar, ranked).
  5. Net loss by fraud type (horizontal bar, ranked).
  6. Catch rate vs net loss by fraud type (annotated scatter).
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA_DIR = os.path.join(ROOT, "data")
OUT_DIR = os.path.join(ROOT, "outputs")
OUT_PNG = os.path.join(OUT_DIR, "fraud_dashboard.png")

NAVY = "#1F2A44"
RED = "#C0392B"
GREEN = "#27AE60"
BLUE = "#2E86C1"


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(os.path.join(DATA_DIR, name))


def _monthly(daily: pd.DataFrame) -> pd.DataFrame:
    daily["month"] = pd.to_datetime(daily["date"]).dt.strftime("%Y-%m")
    g = daily.groupby("month").agg(
        net_loss_usd=("net_loss_usd", "sum"),
        fraud_cases=("fraud_cases", "sum"),
        fraud_caught=("fraud_caught", "sum"),
        false_positives=("false_positives", "sum"),
    ).reset_index()
    g["catch_rate"] = g["fraud_caught"] / g["fraud_cases"]
    g["false_positive_rate"] = g["false_positives"] / (
        g["false_positives"] + g["fraud_caught"]
    )
    return g


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    sns.set_theme(style="whitegrid", font_scale=0.9)

    summary = _read("kpi_summary.csv")
    sm = dict(zip(summary["metric"], summary["value"]))
    daily = _read("kpi_daily.csv")
    by_market = _read("kpi_by_market.csv").sort_values("net_loss_usd")
    by_type = _read("kpi_by_fraud_type.csv")
    monthly = _monthly(daily)

    fig = plt.figure(figsize=(16, 11))
    gs = fig.add_gridspec(
        3, 3, height_ratios=[0.5, 1, 1], hspace=0.45, wspace=0.32,
        left=0.06, right=0.97, top=0.91, bottom=0.06,
    )

    fig.suptitle(
        "Fraud Operations BI Dashboard  (Synthetic Demo)",
        fontsize=20, fontweight="bold", color=NAVY, x=0.06, ha="left", y=0.97,
    )
    fig.text(
        0.06, 0.935,
        f"Period {sm.get('period_start')} to {sm.get('period_end')}   |   "
        f"{sm.get('days_covered')} days   |   data is synthetic, portfolio use only",
        fontsize=10, style="italic", color="#555",
    )

    # ---- Panel 1: KPI scorecard strip --------------------------------
    ax_cards = fig.add_subplot(gs[0, :])
    ax_cards.axis("off")
    cards = [
        ("Gross Loss", f"${float(sm['gross_loss_usd']):,.0f}", NAVY),
        ("Net Loss", f"${float(sm['net_loss_usd']):,.0f}", RED),
        ("Catch Rate", f"{float(sm['catch_rate']):.1%}", GREEN),
        ("False-Positive Rate", f"{float(sm['false_positive_rate']):.1%}", RED),
        ("MTTD (hours)", f"{float(sm['mttd_hours']):.1f}", BLUE),
        ("Recovery Rate", f"{float(sm['recovery_rate']):.1%}", GREEN),
    ]
    n = len(cards)
    for i, (label, value, color) in enumerate(cards):
        x = i / n + 0.5 / n
        ax_cards.text(x, 0.72, value, ha="center", va="center",
                      fontsize=20, fontweight="bold", color=color,
                      transform=ax_cards.transAxes)
        ax_cards.text(x, 0.28, label, ha="center", va="center",
                      fontsize=10, color="#333", transform=ax_cards.transAxes)

    # ---- Panel 2: Net loss by month + rolling trend ------------------
    ax2 = fig.add_subplot(gs[1, 0])
    ax2.bar(monthly["month"], monthly["net_loss_usd"] / 1e6, color=NAVY, alpha=0.8)
    roll = (monthly["net_loss_usd"] / 1e6).rolling(3, min_periods=1).mean()
    ax2.plot(monthly["month"], roll, color=RED, marker="o", linewidth=2,
             label="3-month avg")
    ax2.set_title("Net loss by month", fontweight="bold", color=NAVY)
    ax2.set_ylabel("Net loss (USD millions)")
    ax2.tick_params(axis="x", rotation=90, labelsize=7)
    ax2.legend(loc="upper left", fontsize=8)

    # ---- Panel 3: Catch rate vs false-positive rate ------------------
    ax3 = fig.add_subplot(gs[1, 1])
    ax3.plot(monthly["month"], monthly["catch_rate"] * 100, color=GREEN,
             marker="o", linewidth=2, label="Catch rate")
    ax3.plot(monthly["month"], monthly["false_positive_rate"] * 100, color=RED,
             marker="s", linewidth=2, label="False-positive rate")
    ax3.set_title("Detection quality by month", fontweight="bold", color=NAVY)
    ax3.set_ylabel("Percent")
    ax3.tick_params(axis="x", rotation=90, labelsize=7)
    ax3.legend(loc="center left", fontsize=8)

    # ---- Panel 4: Net loss by market ---------------------------------
    ax4 = fig.add_subplot(gs[1, 2])
    ax4.barh(by_market["market"], by_market["net_loss_usd"] / 1e6, color=RED,
             alpha=0.85)
    ax4.set_title("Net loss by market", fontweight="bold", color=NAVY)
    ax4.set_xlabel("Net loss (USD millions)")

    # ---- Panel 5: Net loss by fraud type -----------------------------
    bt = by_type.sort_values("net_loss_usd")
    ax5 = fig.add_subplot(gs[2, 0])
    ax5.barh(bt["fraud_type"], bt["net_loss_usd"] / 1e6, color=NAVY, alpha=0.85)
    ax5.set_title("Net loss by fraud type", fontweight="bold", color=NAVY)
    ax5.set_xlabel("Net loss (USD millions)")

    # ---- Panel 6: Catch rate vs net loss by fraud type ---------------
    ax6 = fig.add_subplot(gs[2, 1:])
    sizes = (by_type["fraud_cases"] / by_type["fraud_cases"].max()) * 600 + 60
    ax6.scatter(by_type["catch_rate"] * 100, by_type["net_loss_usd"] / 1e6,
                s=sizes, color=BLUE, alpha=0.6, edgecolor=NAVY)
    for _, r in by_type.iterrows():
        ax6.annotate(r["fraud_type"], (r["catch_rate"] * 100,
                     r["net_loss_usd"] / 1e6), fontsize=8,
                     xytext=(5, 4), textcoords="offset points")
    ax6.set_title("Catch rate vs net loss by fraud type (bubble = case volume)",
                  fontweight="bold", color=NAVY)
    ax6.set_xlabel("Catch rate (percent)")
    ax6.set_ylabel("Net loss (USD millions)")

    fig.savefig(OUT_PNG, dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Wrote stakeholder dashboard: {OUT_PNG}")


if __name__ == "__main__":
    main()
