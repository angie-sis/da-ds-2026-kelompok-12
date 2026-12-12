import pandas as pd

def detect_duplicate_data(df):
    issues = []

    duplicate_rows = df.duplicated(keep=False)

    for index in df.index[duplicate_rows]:
        issues.append({
            "nomor_baris": index + 2,
            "id_transaksi": (
                df.loc[index, "id_transaksi"]
                if "id_transaksi" in df.columns
                else None
            ),
            "jenis_masalah": "Duplikasi seluruh baris"
        })

    if "id_transaksi" in df.columns:
        valid_id = df["id_transaksi"].notna()
        duplicate_ids = (
            valid_id
            & df["id_transaksi"].duplicated(keep=False)
        )

        for index in df.index[duplicate_ids]:
            issues.append({
                "nomor_baris": index + 2,
                "id_transaksi": df.loc[index, "id_transaksi"],
                "jenis_masalah": "ID transaksi duplikat"
            })

    return pd.DataFrame(
        issues,
        columns=["nomor_baris", "id_transaksi", "jenis_masalah"]
    )