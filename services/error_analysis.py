
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"
VALIDATION_PATH = ROOT / "models" / "experiments" / "evaluation" / "validation_predictions.csv"
HOLDOUT_PATH = ROOT / "models" / "experiments" / "tuning" / "holdout_predictions.csv"

OUTPUT_DIR = ROOT / "models" / "experiments" / "error_analysis"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

data = pd.read_csv(DATA_PATH)
data["tanggal_penjualan"] = pd.to_datetime(
    data["tanggal_penjualan"], dayfirst=True, errors="coerce"
)

validation = pd.read_csv(VALIDATION_PATH)
validation["periode"] = "Validation"

holdout = pd.read_csv(HOLDOUT_PATH)

holdout = holdout.rename(columns={
    "harga_aktual": "aktual",
    "harga_prediksi": "prediksi"
})
holdout["periode"] = "December Holdout"
holdout = holdout.drop(columns=["tanggal_penjualan"], errors="ignore")

predictions = pd.concat(
    [validation, holdout],
    ignore_index=True,
    sort=False
)

metadata = data[
    ["id_transaksi", "id_peternakan", "kecamatan", "tanggal_penjualan"]
].drop_duplicates("id_transaksi")

predictions = predictions.merge(
    metadata,
    on="id_transaksi",
    how="left"
)

predictions = predictions[
    predictions["model"].isin([
        "Mean Baseline",
        "Random Forest Tuned"
    ])
].copy()

predictions["error"] = predictions["prediksi"] - predictions["aktual"]
predictions["absolute_error"] = predictions["error"].abs()
predictions["bulan"] = pd.to_datetime(
    predictions["tanggal_penjualan"], errors="coerce"
).dt.month

summary = predictions.groupby(
    ["periode", "model"]
).agg(
    jumlah_data=("aktual", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("error", lambda x: np.sqrt(np.mean(x ** 2))),
    rata_rata_error=("error", "mean")
).reset_index()

monthly = predictions.groupby(
    ["periode", "model", "bulan"]
).agg(
    jumlah_data=("aktual", "count"),
    MAE=("absolute_error", "mean"),
    rata_rata_error=("error", "mean")
).reset_index()

farm = predictions.groupby(
    ["periode", "model", "id_peternakan"]
).agg(
    jumlah_data=("aktual", "count"),
    MAE=("absolute_error", "mean"),
    rata_rata_error=("error", "mean")
).reset_index()

district = predictions.groupby(
    ["periode", "model", "kecamatan"]
).agg(
    jumlah_data=("aktual", "count"),
    MAE=("absolute_error", "mean"),
    rata_rata_error=("error", "mean")
).reset_index()

worst_errors = predictions.sort_values(
    "absolute_error", ascending=False
).head(15)

summary.to_csv(OUTPUT_DIR / "overall_error.csv", index=False)
monthly.to_csv(OUTPUT_DIR / "monthly_error.csv", index=False)
farm.to_csv(OUTPUT_DIR / "farm_error.csv", index=False)
district.to_csv(OUTPUT_DIR / "district_error.csv", index=False)
worst_errors.to_csv(OUTPUT_DIR / "worst_predictions.csv", index=False)

print("\nOverall Error")
print(summary.round(2).to_string(index=False))

print("\nMonthly Error")
print(monthly.round(2).to_string(index=False))

print("\n15 Error Terbesar")
print(
    worst_errors[
        ["periode", "model", "id_transaksi", "id_peternakan",
         "kecamatan", "aktual", "prediksi", "error"]
    ].round(2).to_string(index=False)
)

print(f"\nHasil tersimpan di: {OUTPUT_DIR}")
