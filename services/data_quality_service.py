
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

    prices = pd.to_numeric(
        df["harga_jual_per_kg"], errors="coerce"
    )

    weights = pd.to_numeric(
        df["berat_rata_rata_kg"], errors="coerce"
    )

    quantities = pd.to_numeric(
        df["jumlah_ternak"], errors="coerce"
    )

    total_weights = pd.to_numeric(
        df["total_berat_kg"], errors="coerce"
    )

    checks = [
        (
            "Data kosong",
            int(df.isna().sum().sum())
        ),
        (
            "Duplikasi transaksi",
            int(df["id_transaksi"].duplicated().sum())
        ),
        (
            "Berat rata-rata tidak valid",
            int((weights.isna() | (weights <= 0)).sum())
        ),
        (
            "Total berat tidak valid",
            int((total_weights.isna() | (total_weights <= 0)).sum())
        ),
        (
            "Jumlah ternak tidak valid",
            int((quantities.isna() | (quantities <= 0)).sum())
        ),
        (
            "Harga jual per kg tidak valid",
            int((prices.isna() | (prices <= 0)).sum())
        ),
    ]

    outlier_limit = prices.quantile(0.99)

    outliers = (
        int((prices > outlier_limit).sum())
        if pd.notna(outlier_limit)
        else 0
    )

    return {
        "total_baris": total_rows,
        "total_masalah": sum(
            count for _, count in checks
        ),

        "checks": [
            {
                "nama": name,
                "jumlah": count,
                "status": (
                    "Valid"
                    if count == 0
                    else "Perlu pemeriksaan"
                ),
            }
            for name, count in checks
        ],

        "channel_available": int(
            df["jenis_pembeli"].nunique()
        ),

        "region_count": int(
            df["kecamatan"].nunique()
        ),

        "outlier_info": {
            "metode": "Persentil 99 (P99)",
            "jumlah": outliers,
            "keterangan": (
                "Informasi nilai ekstrem, bukan otomatis "
                "kesalahan data."
            ),
        },
    }
