"""Generate dashboard charts using a non-interactive Matplotlib backend."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from analyzer import CATEGORY_COLUMNS


WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def generate_charts(
    data: pd.DataFrame,
    output_dir: Path,
    daily_limit: float = 540,
) -> None:
    """Write the trend, category-share, and weekly-average dashboard charts."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="deep")

    dates = pd.to_datetime(data["Date"])
    totals = data["Total_Liters"].astype(float)
    excess = totals > daily_limit

    fig, axis = plt.subplots(figsize=(11, 5.5), constrained_layout=True)
    axis.plot(dates, totals, color="#2878b5", linewidth=2, marker="o", markersize=4)
    axis.axhline(
        daily_limit,
        color="#dc3545",
        linestyle="--",
        linewidth=1.8,
        label=f"Daily limit ({daily_limit:g} L)",
    )
    if excess.any():
        axis.scatter(
            dates[excess],
            totals[excess],
            color="#dc3545",
            edgecolor="white",
            linewidth=0.8,
            s=75,
            zorder=3,
            label="Above limit",
        )
    axis.set(title="Daily Water Consumption", xlabel="Date", ylabel="Liters")
    axis.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    axis.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, len(data) // 10)))
    axis.tick_params(axis="x", rotation=35)
    axis.legend(frameon=False)
    fig.savefig(output_dir / "trend_chart.png", dpi=180)
    plt.close(fig)

    category_totals = pd.Series(
        {
            category: float(data[column].sum())
            for category, column in CATEGORY_COLUMNS.items()
        }
    )
    fig, axis = plt.subplots(figsize=(8, 6), constrained_layout=True)
    colors = sns.color_palette("deep", len(category_totals))
    axis.pie(
        category_totals,
        labels=category_totals.index,
        autopct="%1.1f%%",
        startangle=90,
        counterclock=False,
        colors=colors,
        wedgeprops={"width": 0.42, "edgecolor": "white"},
        pctdistance=0.78,
    )
    axis.set_title("Consumption by Category")
    axis.axis("equal")
    fig.savefig(output_dir / "category_chart.png", dpi=180)
    plt.close(fig)

    weekdays = data.assign(
        Day_of_Week=pd.Categorical(data["Day_of_Week"], categories=WEEKDAYS, ordered=True)
    )
    weekly_average = (
        weekdays.groupby("Day_of_Week", observed=False)["Total_Liters"]
        .mean()
        .reindex(WEEKDAYS)
    )
    fig, axis = plt.subplots(figsize=(10, 5), constrained_layout=True)
    sns.barplot(
        x=weekly_average.index,
        y=weekly_average.values,
        color="#46a77b",
        ax=axis,
    )
    axis.set(title="Average Consumption by Day of Week", xlabel="", ylabel="Average liters")
    axis.tick_params(axis="x", rotation=25)
    fig.savefig(output_dir / "weekly_chart.png", dpi=180)
    plt.close(fig)
