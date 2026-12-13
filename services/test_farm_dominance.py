
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"

df = pd.read_csv(DATA_PATH)

df["tanggal_penjualan"] = pd.to_datetime(
    df["tanggal_penjualan"],
    dayfirst=True,
    errors="coerce"
)

df["harga_jual_per_kg"] = pd.to_numeric(
    df["harga_jual_per_kg"],
    errors="coerce"
)

print("=" * 70)
print("UJI SENSITIVITAS DOMINASI PETERNAKAN")
print("=" * 70)

datasets = {
    "Dataset lengkap": df,
    "Tanpa transaksi ASF": df[
        df["faktor_perubahan_harga"]
        != "Gangguan pasokan akibat wabah ASF"
    ],
    "Tanpa PTN014": df[
        df["id_peternakan"] != "PTN014"
    ]
}

for nama, data in datasets.items():
    print(f"\n{nama}")
    print("-" * 50)

    print(f"Jumlah transaksi : {len(data)}")
    print(
        f"Rata-rata harga  : "
        f"Rp{data['harga_jual_per_kg'].mean():,.2f}"
    )
    print(
        f"Median harga     : "
        f"Rp{data['harga_jual_per_kg'].median():,.2f}"
    )
    print(
        f"Standar deviasi  : "
        f"Rp{data['harga_jual_per_kg'].std():,.2f}"
    )

    print("\nJumlah transaksi per kecamatan:")
    print(data["kecamatan"].value_counts().to_string())
