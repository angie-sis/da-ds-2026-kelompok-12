import pandas as pd

VALIDATION_RULES = {
    "jumlah_ternak": lambda x: x <= 0,
    "umur_ternak(bulan)": lambda x: x <= 0,
    "total_berat_kg": lambda x: x <= 0,
    "berat_rata_rata_kg": lambda x: x <= 0,
    "harga_jual_per_ekor": lambda x: x <= 0,
    "total_penjualan": lambda x: x <= 0,
    "harga_jual_per_kg": lambda x: x <= 0
}


def detect_invalid_values(df):
    df = df.copy()
    issues = []

    for column, rule in VALIDATION_RULES.items():

        if column not in df.columns:
            continue

        invalid_mask = df[column].notna() & rule(df[column])

        if invalid_mask.any():
            invalid_data = df.loc[invalid_mask, ["id_transaksi", column]]

            for _, row in invalid_data.iterrows():
                issues.append({
                    "id_transaksi": row["id_transaksi"],
                    "kolom": column,
                    "nilai": row[column],
                    "jenis_masalah": "Nilai tidak valid"
                })

    result = pd.DataFrame(issues)

    return result