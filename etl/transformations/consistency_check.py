import pandas as pd

def check_weight_consistency(df, tolerance=5.1):
    df = df.copy()
    issues = []

    required_columns = [
        "id_transaksi",
        "jumlah_ternak",
        "total_berat_kg",
        "berat_rata_rata_kg"
    ]

    if not all(column in df.columns for column in required_columns):
        raise ValueError("Kolom yang dibutuhkan tidak lengkap.")

    df["berat_rata_rata_hasil_hitung"] = (
        df["total_berat_kg"] / df["jumlah_ternak"]
    )

    difference = (
        df["berat_rata_rata_kg"]
        - df["berat_rata_rata_hasil_hitung"]
    ).abs()

    inconsistent_mask = (
        df["jumlah_ternak"].notna()
        & df["total_berat_kg"].notna()
        & df["berat_rata_rata_kg"].notna()
        & (df["jumlah_ternak"] > 0)
        & (difference > tolerance)
    )

    for _, row in df.loc[inconsistent_mask].iterrows():
        issues.append({
            "id_transaksi": row["id_transaksi"],
            "jumlah_ternak": row["jumlah_ternak"],
            "total_berat_kg": row["total_berat_kg"],
            "berat_rata_rata_tercatat": row["berat_rata_rata_kg"],
            "berat_rata_rata_hasil_hitung": round(
                row["berat_rata_rata_hasil_hitung"], 2
            ),
            "selisih_kg": round(
                abs(
                    row["berat_rata_rata_kg"]
                    - row["berat_rata_rata_hasil_hitung"]
                ), 2
            ),
            "jenis_masalah": "Ketidaksesuaian berat"
        })

    return pd.DataFrame(
        issues,
        columns=[
            "id_transaksi",
            "jumlah_ternak",
            "total_berat_kg",
            "berat_rata_rata_tercatat",
            "berat_rata_rata_hasil_hitung",
            "selisih_kg",
            "jenis_masalah"
        ]
    )