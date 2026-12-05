"""Analysis helpers for household water-consumption records."""

from __future__ import annotations

import pandas as pd


CATEGORY_COLUMNS = {
    "Kitchen": "Kitchen_Liters",
    "Bathroom": "Bathroom_Liters",
    "Laundry": "Laundry_Liters",
    "Gardening": "Gardening_Liters",
}

LIKELY_CAUSES = {
    "Kitchen": "Possible prolonged tap use or an inefficient appliance.",
    "Bathroom": "Possible running toilet, long showers, or a leaking fixture.",
    "Laundry": "Possible extra loads or an inefficient washing machine.",
    "Gardening": "Possible unattended hose or excessive irrigation.",
}


def calculate_summary(data: pd.DataFrame) -> dict:
    """Return headline metrics for the supplied records."""
    if data.empty:
        return {
            "total_consumption": 0.0,
            "daily_average": 0.0,
            "peak_usage_day": "—",
            "peak_usage_liters": 0.0,
            "top_category": "—",
        }

    total = float(data["Total_Liters"].sum())
    peak_index = data["Total_Liters"].idxmax()
    category_totals = {
        category: float(data[column].sum())
        for category, column in CATEGORY_COLUMNS.items()
    }

    return {
        "total_consumption": total,
        "daily_average": total / len(data),
        "peak_usage_day": pd.to_datetime(data.loc[peak_index, "Date"]).strftime(
            "%b %d, %Y"
        ),
        "peak_usage_liters": float(data.loc[peak_index, "Total_Liters"]),
        "top_category": max(category_totals, key=category_totals.get),
    }


def detect_excess_usage(
    data: pd.DataFrame,
    daily_limit: float = 540,
    category_threshold: float = 0.30,
) -> list[dict]:
    """Flag days above the daily limit and categories above their period baseline."""
    if data.empty:
        return []

    dates = pd.to_datetime(data["Date"])
    window_start = dates.max().normalize() - pd.Timedelta(days=29)
    baseline_data = data.loc[dates >= window_start]
    baselines = {
        column: float(baseline_data[column].mean())
        for column in CATEGORY_COLUMNS.values()
    }
    alerts = []

    for _, row in data.iterrows():
        day = pd.to_datetime(row["Date"]).strftime("%Y-%m-%d")
        total = float(row["Total_Liters"])
        if total > daily_limit:
            alerts.append(
                {
                    "date": day,
                    "category": "Daily total",
                    "amount_liters": round(total, 1),
                    "excess_liters": round(total - daily_limit, 1),
                    "threshold_liters": round(float(daily_limit), 1),
                    "likely_cause": "Daily household use exceeded the configured limit.",
                    "severity": "high",
                }
            )

        for category, column in CATEGORY_COLUMNS.items():
            amount = float(row[column])
            threshold = baselines[column] * (1 + category_threshold)
            if amount > threshold:
                alerts.append(
                    {
                        "date": day,
                        "category": category,
                        "amount_liters": round(amount, 1),
                        "excess_liters": round(amount - threshold, 1),
                        "threshold_liters": round(threshold, 1),
                        "likely_cause": LIKELY_CAUSES[category],
                        "severity": "medium",
                    }
                )

    return alerts
