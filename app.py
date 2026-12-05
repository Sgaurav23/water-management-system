"""Flask application for the household water-management dashboard."""

from __future__ import annotations

import math
import time
from datetime import date, datetime
from pathlib import Path

import pandas as pd
from flask import Flask, flash, redirect, render_template, request, url_for

from analyzer import CATEGORY_COLUMNS, calculate_summary, detect_excess_usage
from generate_data import generate_dataset
from visualizer import generate_charts


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "water_consumption.csv"
IMAGE_DIR = BASE_DIR / "static" / "images"
DAILY_LIMIT = 540
CSV_COLUMNS = [
    "Date",
    "Day_of_Week",
    "Kitchen_Liters",
    "Bathroom_Liters",
    "Laundry_Liters",
    "Gardening_Liters",
    "Total_Liters",
]

app = Flask(__name__)
app.config.update(
    SECRET_KEY="local-water-dashboard",
    DATA_FILE=DATA_FILE,
    IMAGE_DIR=IMAGE_DIR,
)


def read_records() -> pd.DataFrame:
    """Read the CSV, generating the initial sample dataset when needed."""
    data_file = Path(app.config["DATA_FILE"])
    if not data_file.exists():
        generate_dataset(data_file)
    data = pd.read_csv(data_file)
    missing_columns = set(CSV_COLUMNS) - set(data.columns)
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {', '.join(sorted(missing_columns))}")
    return data[CSV_COLUMNS]


def dashboard_context() -> dict:
    data = read_records()
    generate_charts(data, app.config["IMAGE_DIR"], daily_limit=DAILY_LIMIT)
    cache_buster = time.time_ns()
    return {
        "summary": calculate_summary(data),
        "alerts": detect_excess_usage(data, daily_limit=DAILY_LIMIT),
        "records": data.tail(15).iloc[::-1].to_dict(orient="records"),
        "chart_version": cache_buster,
        "today": date.today().isoformat(),
    }


@app.get("/")
def index():
    return render_template("index.html", **dashboard_context())


@app.post("/records")
def add_record():
    date_value = request.form.get("date", "").strip()
    try:
        record_date = datetime.strptime(date_value, "%Y-%m-%d").date()
    except ValueError:
        flash("Enter a valid date.", "danger")
        return redirect(url_for("index"))

    if record_date > date.today():
        flash("The record date cannot be in the future.", "danger")
        return redirect(url_for("index"))

    values = {}
    for category, column in CATEGORY_COLUMNS.items():
        raw_value = request.form.get(category.lower(), "").strip()
        if not raw_value:
            flash(f"{category} usage is required.", "danger")
            return redirect(url_for("index"))
        try:
            amount = float(raw_value)
        except ValueError:
            flash(f"{category} usage must be a number.", "danger")
            return redirect(url_for("index"))
        if not math.isfinite(amount) or amount < 0:
            flash(f"{category} usage must be a non-negative number.", "danger")
            return redirect(url_for("index"))
        values[column] = round(amount, 1)

    data_file = Path(app.config["DATA_FILE"])
    data = read_records()
    normalized_date = record_date.isoformat()
    if data["Date"].astype(str).eq(normalized_date).any():
        flash("A record for this date already exists.", "warning")
        return redirect(url_for("index"))

    new_record = {
        "Date": normalized_date,
        "Day_of_Week": record_date.strftime("%A"),
        **values,
    }
    new_record["Total_Liters"] = round(sum(values.values()), 1)
    pd.DataFrame([new_record], columns=CSV_COLUMNS).to_csv(
        data_file,
        mode="a",
        header=not data_file.exists() or data_file.stat().st_size == 0,
        index=False,
    )
    flash("Daily water record saved. Dashboard analytics have been refreshed.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
