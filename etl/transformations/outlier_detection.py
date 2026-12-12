import pandas as pd

IQR_COLUMNS = [
    "berat_rata_rata_kg",
    "umur_ternak(bulan)",
    "harga_jual_per_ekor",
    "harga_jual_per_kg"
]


def detect_outliers(df):
    issues = []

    for column in IQR_COLUMNS:
        if column not in df.columns:
            continue

        data = pd.to_numeric(
            df[column],
            errors="coerce"
        ).dropna()

        if len(data) < 4:
            continue

        q1 = data.quantile(0.25)
        q3 = data.quantile(0.75)
        iqr = q3 - q1

        lower_bound = q1 - (1.5 * iqr)
        upper_bound = q3 + (1.5 * iqr)

        values = pd.to_numeric(
            df[column],
            errors="coerce"
        )

        outlier_mask = (
            (values < lower_bound) |
            (values > upper_bound)
        )

        for _, row in df.loc[outlier_mask].iterrows():
            issues.append({
                "id_transaksi": row.get("id_transaksi"),
                "kolom": column,
                "nilai": row[column],
                "batas_bawah": round(lower_bound, 2),
                "batas_atas": round(upper_bound, 2),
                "faktor_perubahan_harga": row.get(
                    "faktor_perubahan_harga"
                ),
                "jenis_masalah": "Perlu pemeriksaan outlier IQR"
            })

    return pd.DataFrame(
        issues,
        columns=[
            "id_transaksi",
            "kolom",
            "nilai",
            "batas_bawah",
            "batas_atas",
            "faktor_perubahan_harga",
            "jenis_masalah"
        ]
    )