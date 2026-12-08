import warnings
from pathlib import Path
import pandas as pd

warnings.filterwarnings("ignore")

root = Path(r"D:\NHA-5-105\datasets")
out = Path(r"D:\NHA-5-105\datasets\merged datasets\employment_agg.parquet")

dims = [
    "agency", "age_bracket", "education_level_bracket",
    "occupational_category", "supervisory_status",
    "work_schedule", "veteran_indicator", "duty_station_state",
]
pay, los = "annualized_adjusted_basic_pay", "length_of_service_years"

parts = []
for f in sorted(root.glob("*/Employment/*.parquet")):
    df = pd.read_parquet(f, columns=dims + ["count", pay, los])
    df["period"] = pd.to_datetime(f.stem.split("_")[1] + "01", format="%Y%m%d")
    df["pay_total"] = df[pay] * df["count"]
    df["pay_count"] = df["count"].where(df[pay].notna(), 0)
    df["los_total"] = df[los] * df["count"]
    g = (df.groupby(dims + ["period"], dropna=False, observed=True)
           [["count", "pay_total", "pay_count", "los_total"]].sum()
           .reset_index())
    parts.append(g)
    print(f.name, len(df), "->", len(g), flush=True)

pd.concat(parts, ignore_index=True).to_parquet(out, index=False)
print("done")