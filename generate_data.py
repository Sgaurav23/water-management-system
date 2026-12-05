"""Generate a realistic 30-day household water-consumption dataset."""

from pathlib import Path

import numpy as np
import pandas as pd


OUTPUT_FILE = Path(__file__).resolve().parent / "water_consumption.csv"


def generate_dataset(output_file: Path = OUTPUT_FILE, seed: int = 42) -> pd.DataFrame:
    """Create and save 30 days of consumption data for a four-person household."""
    rng = np.random.default_rng(seed)
    last_completed_day = pd.Timestamp.today().normalize() - pd.Timedelta(days=1)
    dates = pd.date_range(end=last_completed_day, periods=30, freq="D")

    kitchen = rng.normal(190, 18, len(dates))
    bathroom = rng.normal(205, 24, len(dates))
    laundry = rng.normal(72, 16, len(dates))
    gardening = rng.normal(34, 13, len(dates))

    # A running toilet, an unattended hose, and two other plausible high-use days.
    bathroom[[5, 20]] += [250, 220]
    gardening[12] += 260
    laundry[25] += 110

    frame = pd.DataFrame(
        {
            "Date": dates.strftime("%Y-%m-%d"),
            "Day_of_Week": dates.strftime("%A"),
            "Kitchen_Liters": np.round(np.clip(kitchen, 0, None), 1),
            "Bathroom_Liters": np.round(np.clip(bathroom, 0, None), 1),
            "Laundry_Liters": np.round(np.clip(laundry, 0, None), 1),
            "Gardening_Liters": np.round(np.clip(gardening, 0, None), 1),
        }
    )
    category_columns = [
        "Kitchen_Liters",
        "Bathroom_Liters",
        "Laundry_Liters",
        "Gardening_Liters",
    ]
    frame["Total_Liters"] = frame[category_columns].sum(axis=1).round(1)

    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output_file, index=False)
    return frame


if __name__ == "__main__":
    generated = generate_dataset()
    print(f"Generated {len(generated)} daily records in {OUTPUT_FILE}")
