"""Generate seeded synthetic fraud operations data for portfolio use.

The records produced by this module are entirely synthetic. They are created
with a fixed random seed and fixed date range for a portfolio BI demo, and do
not represent real platform, user, transaction, enforcement, or financial data.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


OUTPUT_PATH = Path("data/fraud_events.csv")
SEED = 42
END_DATE = "2025-12-31"
DAYS = 365

MARKETS = ["United States", "Indonesia", "Brazil", "United Kingdom", "Germany", "Japan", "Mexico", "India"]
CHANNELS = ["In-App Purchase", "Ads", "Creator Payout", "Gift/Coin", "Marketplace"]
FRAUD_TYPES = [
    "Account Takeover", "Payment Fraud", "Promo Abuse", "Chargeback Fraud", "Fake Engagement", "Money Laundering"
]

MARKET_DAILY_VOLUME = {
    "United States": 185_000,
    "India": 165_000,
    "Indonesia": 120_000,
    "Brazil": 95_000,
    "Japan": 78_000,
    "United Kingdom": 72_000,
    "Germany": 68_000,
    "Mexico": 58_000,
}

MARKET_RISK_MULTIPLIER = {
    "United States": 1.00,
    "Indonesia": 1.25,
    "Brazil": 1.18,
    "United Kingdom": 0.78,
    "Germany": 0.72,
    "Japan": 0.58,
    "Mexico": 1.14,
    "India": 1.08,
}

CHANNEL_SHARE = {
    "In-App Purchase": 0.34,
    "Ads": 0.22,
    "Creator Payout": 0.08,
    "Gift/Coin": 0.20,
    "Marketplace": 0.16,
}

CHANNEL_TICKET_USD = {
    "In-App Purchase": 18.0,
    "Ads": 120.0,
    "Creator Payout": 260.0,
    "Gift/Coin": 36.0,
    "Marketplace": 68.0,
}

FRAUD_BASE_RATE = {
    "Account Takeover": 0.0019, "Payment Fraud": 0.0014, "Promo Abuse": 0.0024,
    "Chargeback Fraud": 0.0011, "Fake Engagement": 0.0028, "Money Laundering": 0.00045,
}

DETECTION_EFFECTIVENESS = {
    "Account Takeover": 0.68, "Payment Fraud": 0.72, "Promo Abuse": 0.64,
    "Chargeback Fraud": 0.59, "Fake Engagement": 0.76, "Money Laundering": 0.53,
}

LATENCY_HOURS = {
    "Account Takeover": 9.0, "Payment Fraud": 7.5, "Promo Abuse": 13.0,
    "Chargeback Fraud": 30.0, "Fake Engagement": 16.0, "Money Laundering": 38.0,
}

CHANNEL_FRAUD_MULTIPLIER = {
    "In-App Purchase": {
        "Account Takeover": 1.25, "Payment Fraud": 1.40, "Promo Abuse": 1.20,
        "Chargeback Fraud": 1.25, "Fake Engagement": 0.65, "Money Laundering": 0.55,
    },
    "Ads": {
        "Account Takeover": 0.75, "Payment Fraud": 0.80, "Promo Abuse": 0.65,
        "Chargeback Fraud": 0.50, "Fake Engagement": 1.75, "Money Laundering": 0.65,
    },
    "Creator Payout": {
        "Account Takeover": 1.10, "Payment Fraud": 0.70, "Promo Abuse": 0.60,
        "Chargeback Fraud": 0.45, "Fake Engagement": 1.30, "Money Laundering": 2.25,
    },
    "Gift/Coin": {
        "Account Takeover": 1.35, "Payment Fraud": 1.15, "Promo Abuse": 1.50,
        "Chargeback Fraud": 0.95, "Fake Engagement": 0.85, "Money Laundering": 1.25,
    },
    "Marketplace": {
        "Account Takeover": 1.00, "Payment Fraud": 1.35, "Promo Abuse": 0.95,
        "Chargeback Fraud": 1.55, "Fake Engagement": 0.55, "Money Laundering": 1.15,
    },
}


def weekend_multiplier(channel: str, day_of_week: int) -> float:
    if day_of_week not in {5, 6}:
        return 1.0

    multipliers = {
        "In-App Purchase": 1.16,
        "Ads": 0.92,
        "Creator Payout": 0.70,
        "Gift/Coin": 1.22,
        "Marketplace": 1.10,
    }
    return multipliers[channel]


def monthly_multiplier(month: int) -> float:
    multipliers = {
        1: 0.96,
        2: 0.98,
        3: 1.00,
        4: 1.02,
        5: 1.03,
        6: 1.05,
        7: 1.06,
        8: 1.04,
        9: 1.03,
        10: 1.07,
        11: 1.18,
        12: 1.25,
    }
    return multipliers[month]


def spike_multiplier(date: pd.Timestamp, market: str, channel: str, fraud_type: str) -> float:
    promo_spike = (
        date.month == 7
        and fraud_type == "Promo Abuse"
        and channel in {"Gift/Coin", "In-App Purchase", "Marketplace"}
        and market in {"United States", "Brazil", "Indonesia", "Mexico", "India"}
    )
    if promo_spike:
        center = pd.Timestamp("2025-07-16")
        distance = abs((date - center).days)
        return 1.0 + 1.75 * max(0.0, 1.0 - distance / 22.0)

    ato_spike = (
        pd.Timestamp("2025-10-04") <= date <= pd.Timestamp("2025-10-24")
        and fraud_type == "Account Takeover"
        and channel in {"In-App Purchase", "Gift/Coin", "Creator Payout"}
        and market in {"United States", "United Kingdom", "Germany", "Japan"}
    )
    if ato_spike:
        center = pd.Timestamp("2025-10-14")
        distance = abs((date - center).days)
        return 1.0 + 1.45 * max(0.0, 1.0 - distance / 13.0)

    return 1.0


def clamp(value: float, minimum: float, maximum: float) -> float:
    return min(max(value, minimum), maximum)


def safe_share(part: float, whole: float) -> float:
    """Return part / whole, or 0.0 when whole is 0, clamped to [0, 1]."""
    if whole <= 0:
        return 0.0
    return clamp(part / whole, 0.0, 1.0)


def build_records() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    dates = pd.date_range(end=END_DATE, periods=DAYS, freq="D")
    rows: list[dict[str, object]] = []

    for date in dates:
        progress = (date.dayofyear - 1) / (DAYS - 1)
        model_maturity_lift = 0.12 * progress
        volume_trend = 1.0 + 0.08 * progress

        for market in MARKETS:
            market_volume = MARKET_DAILY_VOLUME[market]
            market_risk = MARKET_RISK_MULTIPLIER[market]

            for channel in CHANNELS:
                base_channel_volume = market_volume * CHANNEL_SHARE[channel]
                seasonal_volume = (
                    base_channel_volume
                    * volume_trend
                    * weekend_multiplier(channel, date.dayofweek)
                    * monthly_multiplier(date.month)
                )

                for fraud_type in FRAUD_TYPES:
                    expected_transactions = seasonal_volume / len(FRAUD_TYPES)
                    volume_noise = clamp(rng.normal(1.0, 0.055), 0.78, 1.25)
                    total_transactions = int(max(0, round(expected_transactions * volume_noise)))

                    raw_rate = (
                        FRAUD_BASE_RATE[fraud_type]
                        * market_risk
                        * CHANNEL_FRAUD_MULTIPLIER[channel][fraud_type]
                        * spike_multiplier(date, market, channel, fraud_type)
                    )
                    rate_noise = clamp(rng.normal(1.0, 0.10), 0.70, 1.35)
                    fraud_rate = clamp(raw_rate * rate_noise, 0.00005, 0.035)
                    fraud_cases = int(rng.binomial(total_transactions, fraud_rate))

                    base_detection = DETECTION_EFFECTIVENESS[fraud_type]
                    detection_noise = rng.normal(0.0, 0.025)
                    detection_rate = clamp(base_detection + model_maturity_lift + detection_noise, 0.20, 0.96)
                    fraud_caught = int(rng.binomial(fraud_cases, detection_rate))

                    uncaught_fraud = max(0, fraud_cases - fraud_caught)
                    ticket_noise = clamp(rng.normal(1.0, 0.18), 0.45, 1.80)
                    avg_ticket = CHANNEL_TICKET_USD[channel] * ticket_noise

                    # Gross loss is the dollar value exposed by all fraud cases
                    # (caught and uncaught) at the channel average ticket.
                    loss_amount = fraud_cases * avg_ticket * clamp(rng.normal(1.0, 0.08), 0.75, 1.30)
                    loss_amount = max(0.0, loss_amount)

                    # Recovery is a fraction of gross loss: caught fraud recovers
                    # at recovery_rate, uncaught fraud recovers a small residual.
                    # Recovered is bounded by gross loss so net loss stays
                    # non-negative and recovery_rate stays at or below 1.
                    recovery_rate = clamp(0.28 + 0.32 * detection_rate + rng.normal(0.0, 0.05), 0.05, 0.85)
                    caught_share = safe_share(fraud_caught, fraud_cases)
                    effective_recovery = recovery_rate * caught_share + 0.05 * (1.0 - caught_share)
                    effective_recovery = clamp(effective_recovery, 0.0, 0.97)
                    recovered_amount = max(0.0, min(loss_amount * effective_recovery, loss_amount))

                    legitimate_transactions = max(0, total_transactions - fraud_cases)
                    fp_rate = clamp(0.00035 + (1.0 - detection_rate) * 0.00055 + rng.normal(0.0, 0.00008), 0.00002, 0.0025)
                    false_positives = int(rng.binomial(legitimate_transactions, fp_rate))

                    latency_base = LATENCY_HOURS[fraud_type]
                    latency = latency_base * (1.0 - 0.28 * progress) * clamp(rng.normal(1.0, 0.14), 0.55, 1.65)
                    detection_latency_hours = max(0.25, latency)

                    chargeback_rate = 0.0
                    if fraud_type == "Chargeback Fraud":
                        chargeback_rate = 0.72
                    elif fraud_type == "Payment Fraud":
                        chargeback_rate = 0.18
                    elif fraud_type == "Account Takeover":
                        chargeback_rate = 0.07
                    chargebacks = int(rng.binomial(fraud_cases, chargeback_rate)) if fraud_cases > 0 else 0

                    analyst_base = fraud_caught * 0.38 + false_positives * 0.62 + chargebacks * 0.55
                    analyst_actions = int(max(0, round(analyst_base * clamp(rng.normal(1.0, 0.12), 0.70, 1.45))))

                    rows.append(
                        {
                            "date": date.date().isoformat(),
                            "market": market,
                            "channel": channel,
                            "fraud_type": fraud_type,
                            "total_transactions": total_transactions,
                            "fraud_cases": fraud_cases,
                            "fraud_caught": fraud_caught,
                            "false_positives": false_positives,
                            "loss_amount_usd": round(loss_amount, 2),
                            "recovered_amount_usd": round(recovered_amount, 2),
                            "detection_latency_hours": round(detection_latency_hours, 2),
                            "chargebacks": chargebacks,
                            "analyst_actions": analyst_actions,
                        }
                    )

    return pd.DataFrame(rows)


def main() -> None:
    data = build_records()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(OUTPUT_PATH, index=False)

    print(f"Rows: {len(data):,}")
    print(f"Date range: {data['date'].min()} to {data['date'].max()}")
    print(f"Total fraud cases: {int(data['fraud_cases'].sum()):,}")
    print(f"Total loss: ${data['loss_amount_usd'].sum():,.2f}")


if __name__ == "__main__":
    main()
