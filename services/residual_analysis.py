from pathlib import Path

import pandas as pd
import numpy as np
import joblib
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"
MODEL_PATH = ROOT / "models" / "experiments" / "tuning" / "random_forest_tuned.joblib"
OUTPUT_DIR = ROOT / "models" / "experiments" / "tuning"

# Load dataset
df = pd.read_csv(DATA_PATH)
df["tanggal_penjualan"] = pd.to_datetime(
    df["tanggal_penjualan"], dayfirst=True
)

# Buat fitur waktu
df["bulan"] = df["tanggal_penjualan"].dt.month
day = df["tanggal_penjualan"].dt.dayofyear

df["hari_dalam_tahun_sin"] = np.sin(2 * np.pi * day / 365)
df["hari_dalam_tahun_cos"] = np.cos(2 * np.pi * day / 365)

# Holdout Desember
test = df[df["tanggal_penjualan"] >= "2026-12-01"].copy()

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

target = "harga_jual_per_kg"

# Prediksi
model = joblib.load(MODEL_PATH)
test["prediksi"] = model.predict(test[features])
test["residual"] = test[target] - test["prediksi"]
test["absolute_error"] = test["residual"].abs()

# Simpan hasil residual
columns = [
    "tanggal_penjualan",
    "id_peternakan",
    "kecamatan",
    target,
    "prediksi",
    "residual",
    "absolute_error",
]

test[columns].to_csv(
    OUTPUT_DIR / "residual_analysis.csv",
    index=False
)

# Ringkasan
print("\n=== RINGKASAN RESIDUAL ===")
print(test["residual"].describe())

print("\n=== 10 KESALAHAN TERBESAR ===")
print(
    test.nlargest(10, "absolute_error")[columns].to_string(index=False)
)

plt.figure(figsize=(9, 5))
plt.scatter(test["prediksi"], test["residual"])
plt.axhline(0, linestyle="--")
plt.title("Residual vs Predicted Price")
plt.xlabel("Harga Prediksi (Rp/kg)")
plt.ylabel("Residual (Rp/kg)")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "residual_plot.png")
plt.show()

print("\nHasil disimpan di:", OUTPUT_DIR)
