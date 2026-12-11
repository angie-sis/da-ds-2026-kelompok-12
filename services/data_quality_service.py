import pandas as pd

def quality(df: pd.DataFrame) -> dict:
    total_rows = len(df)

    if total_rows == 0:
        return {
            "total_baris": 0,
            "total_masalah": 0,
            "checks": [],
            "channel_available": 0,
            "region_count": 0,
        }

    prices = pd.to_numeric(df["harga_per_kg_rp"], errors="coerce")
    weights = pd.to_numeric(df["berat_rata_rata_kg"], errors="coerce")
    quantities = pd.to_numeric(df["jumlah_babi"], errors="coerce")

    outlier_limit = prices.quantile(0.99)
    outliers = (
        int((prices > outlier_limit).sum())
        if pd.notna(outlier_limit)
        else 0
    )

    checks = [
        ("Data kosong", int(df.isna().sum().sum())),
        ("Duplikasi transaksi", int(df["id_transaksi"].duplicated().sum())),
        ("Berat tidak valid", int((weights.isna() | (weights <= 0)).sum())),
        ("Jumlah babi tidak valid", int((quantities.isna() | (quantities <= 0)).sum())),
        ("Harga tidak valid", int((prices.isna() | (prices <= 0)).sum())),
        ("Outlier harga (P99)", outliers),
    ]

    return {
        "total_baris": total_rows,
        "total_masalah": sum(count for _, count in checks),
        "checks": [
            {
                "nama": name,
                "jumlah": count,
                "status": "Valid" if count == 0 else "Perlu pemeriksaan",
            }
            for name, count in checks
        ],
        "channel_available": int(df["jalur_penjualan"].notna().sum()),
        "region_count": int(df["kecamatan"].nunique()),
    }
