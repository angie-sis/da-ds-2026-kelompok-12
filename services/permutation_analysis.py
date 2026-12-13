
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"
MODEL_PATH = ROOT / "models" / "experiments" / "tuning" / "random_forest_tuned.joblib"
OUTPUT_PATH = ROOT / "models" / "experiments" / "tuning" / "permutation_importance.csv"

# Load dataset
df = pd.read_csv(DATA_PATH)

# Buat fitur tanggal
df["tanggal_penjualan"] = pd.to_datetime(
    df["tanggal_penjualan"], dayfirst=True
)

df["bulan"] = df["tanggal_penjualan"].dt.month

day_of_year = df["tanggal_penjualan"].dt.dayofyear

df["hari_dalam_tahun_sin"] = np.sin(
    2 * np.pi * day_of_year / 365
)

df["hari_dalam_tahun_cos"] = np.cos(
    2 * np.pi * day_of_year / 365
)

# Pisahkan data training dan holdout Desember
train = df[df["tanggal_penjualan"] < "2026-12-01"]
test = df[df["tanggal_penjualan"] >= "2026-12-01"].copy()

target = "harga_jual_per_kg"

features = [
    "jumlah_ternak",
    "umur_ternak(bulan)",
    "berat_rata_rata_kg",
    "bulan",
    "hari_dalam_tahun_sin",
    "hari_dalam_tahun_cos",
    "kabupaten",
    "kecamatan",
    "jenis_pembeli",
    "jenis_kelamin",
    "ras_ternak",
]

X_test = test[features]
y_test = test[target]

# Load model
pipeline = joblib.load(MODEL_PATH)

# Evaluasi
predictions = pipeline.predict(X_test)
mae = mean_absolute_error(y_test, predictions)

# Permutation importance
result = permutation_importance(
    pipeline,
    X_test,
    y_test,
    scoring="neg_mean_absolute_error",
    n_repeats=30,
    random_state=42,
    n_jobs=-1
)

importance = pd.DataFrame({
    "fitur": features,
    "importance_mean": result.importances_mean,
    "importance_std": result.importances_std
})

importance = importance.sort_values(
    "importance_mean", ascending=False
).reset_index(drop=True)

importance.to_csv(OUTPUT_PATH, index=False)

print("Jumlah data holdout:", len(test))
print("MAE model:", round(mae, 2))
print("\n=== PERMUTATION IMPORTANCE ===")
print(importance.to_string(index=False))
print("\nHasil disimpan:", OUTPUT_PATH)
