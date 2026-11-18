from typing import Any

import numpy as np
import pandas as pd

from .data_service import filtered, records


def weighted_price(df: pd.DataFrame) -> float:
    if df.empty:
        return 0
    return float(np.average(df["harga_per_kg_rp"], weights=df["berat_rata_rata_kg"] * df["jumlah_babi"]))


def summary(df: pd.DataFrame, args: Any) -> dict[str, Any]:
    data = filtered(df, args)
    context = data.drop_duplicates(["kecamatan", "tanggal_jual", "populasi_babi_kecamatan_ekor", "produksi_babi_bulanan_kecamatan_ekor"])
    return {
        "total_transaksi": len(data), "total_babi_terjual": int(data["jumlah_babi"].sum()),
        "rata_harga_kg": round(weighted_price(data)), "jumlah_kecamatan": int(data["kecamatan"].nunique()),
        "rata_populasi": round(context["populasi_babi_kecamatan_ekor"].mean()),
        "rata_produksi": round(context["produksi_babi_bulanan_kecamatan_ekor"].mean()),
        "total_pendapatan": int(data["total_pendapatan_rp"].sum()),
    }


def price_trends(df: pd.DataFrame, args: Any) -> dict[str, Any]:
    data = filtered(df, args).copy()
    data["minggu"] = data["tanggal_jual"].dt.to_period("W").astype(str)
    data["bulan"] = data["tanggal_jual"].dt.to_period("M").astype(str)
    def aggregate(period: str) -> pd.DataFrame:
        result = data.groupby(period).apply(lambda x: pd.Series({
            "rata_rata": weighted_price(x), "tertinggi": x["harga_per_kg_rp"].max(),
            "terendah": x["harga_per_kg_rp"].min()}), include_groups=False).reset_index()
        return result.sort_values(period)
    weekly, monthly = aggregate("minggu"), aggregate("bulan")
    return {
        "weekly": {"labels": weekly["minggu"].tolist(), "average": weekly["rata_rata"].round().astype(int).tolist(),
                   "highest": weekly["tertinggi"].round().astype(int).tolist(), "lowest": weekly["terendah"].round().astype(int).tolist()},
        "monthly": {"labels": monthly["bulan"].tolist(), "average": monthly["rata_rata"].round().astype(int).tolist(),
                    "highest": monthly["tertinggi"].round().astype(int).tolist(), "lowest": monthly["terendah"].round().astype(int).tolist()},
        "rows": records(data.sort_values("tanggal_jual")),
    }


def regional(df: pd.DataFrame, args: Any) -> list[dict[str, Any]]:
    data = filtered(df, args)
    grouped = data.groupby("kecamatan", dropna=False).apply(lambda x: pd.Series({
        "transaksi": len(x), "harga_rata_rata": weighted_price(x),
        "populasi": x["populasi_babi_kecamatan_ekor"].drop_duplicates().mean(),
        "produksi": x["produksi_babi_bulanan_kecamatan_ekor"].drop_duplicates().mean(),
    }), include_groups=False).reset_index()
    for column in ("harga_rata_rata", "populasi", "produksi"):
        grouped[column] = grouped[column].round().astype("Int64")
    return grouped.fillna({"kecamatan": "Belum tersedia"}).to_dict(orient="records")


def regional_comparison(df: pd.DataFrame, args: Any) -> dict[str, Any]:
    # Filter tanggal dan jalur penjualan tetap digunakan.
    # Filter kecamatan global sengaja tidak digunakan di sini.
    filters = {
        "start": args.get("start"),
        "end": args.get("end"),
        "jalur_penjualan": args.get("jalur_penjualan"),
    }

    data = filtered(df, filters)

    wilayah_1 = args.get("wilayah1")
    wilayah_2 = args.get("wilayah2")

    if not wilayah_1 or not wilayah_2:
        return {"data": [], "error": "Pilih dua kecamatan untuk dibandingkan."}

    if wilayah_1 == wilayah_2:
        return {"data": [], "error": "Pilih dua kecamatan yang berbeda."}

    hasil = []

    for nama_wilayah in [wilayah_1, wilayah_2]:
        wilayah_data = data[
            data["kecamatan"].astype(str) == str(nama_wilayah)
        ]

        if wilayah_data.empty:
            hasil.append({
                "kecamatan": nama_wilayah,
                "transaksi": 0,
                "harga_rata_rata": 0,
                "populasi": 0,
                "produksi": 0,
            })
            continue

        hasil.append({
            "kecamatan": nama_wilayah,
            "transaksi": len(wilayah_data),
            "harga_rata_rata": round(weighted_price(wilayah_data)),
            "populasi": round(
                wilayah_data["populasi_babi_kecamatan_ekor"]
                .drop_duplicates().mean()
            ),
            "produksi": round(
                wilayah_data["produksi_babi_bulanan_kecamatan_ekor"]
                .drop_duplicates().mean()
            ),
        })

    return {"data": hasil}


def sales_channels(df: pd.DataFrame, args: Any) -> list[dict[str, Any]]:
    data = filtered(df, args)
    grouped = data.groupby("jalur_penjualan", dropna=False).apply(lambda x: pd.Series({
        "transaksi": len(x), "jumlah_babi": x["jumlah_babi"].sum(), "harga_rata_rata": weighted_price(x),
    }), include_groups=False).reset_index()
    grouped["jalur_penjualan"] = grouped["jalur_penjualan"].fillna("Belum tersedia")
    grouped["harga_rata_rata"] = grouped["harga_rata_rata"].round().astype(int)
    grouped["jumlah_babi"] = grouped["jumlah_babi"].astype(int)
    return grouped.to_dict(orient="records")


def animal_categories(df: pd.DataFrame, args: Any) -> dict[str, Any]:
    data = filtered(df, args).copy()
    data["kategori_berat"] = pd.cut(data["berat_rata_rata_kg"], [-np.inf, 30, 60, np.inf], labels=["Kecil", "Sedang", "Besar"])
    grouped = data.groupby("kategori_berat", observed=False).apply(lambda x: pd.Series({
        "jumlah": x["jumlah_babi"].sum(), "rata_harga": weighted_price(x), "pendapatan": x["total_pendapatan_rp"].sum(),
    }), include_groups=False).reset_index()
    return {"labels": grouped["kategori_berat"].astype(str).tolist(), "jumlah": grouped["jumlah"].astype(int).tolist(),
            "rata_harga": grouped["rata_harga"].round().astype(int).tolist(),
            "pendapatan": grouped["pendapatan"].round().astype(int).tolist(),
            "gender": data.groupby("jenis_kelamin_dominan", dropna=False)["jumlah_babi"].sum().fillna(0).astype(int).to_dict()}


def quality(df: pd.DataFrame) -> dict[str, Any]:
    outliers = int((df["harga_per_kg_rp"] > df["harga_per_kg_rp"].quantile(.99)).sum())
    checks = [
        ("Data kosong", int(df.isna().sum().sum())),
        ("Duplikasi transaksi", int(df["id_transaksi"].duplicated().sum())),
        ("Berat tidak valid", int((df["berat_rata_rata_kg"] <= 0).sum())),
        ("Harga tidak valid", int((df["harga_per_kg_rp"] <= 0).sum())),
        ("Outlier harga (P99)", outliers),
    ]
    return {"total_baris": len(df), "total_masalah": sum(x[1] for x in checks),
            "checks": [{"nama": name, "jumlah": count, "status": "Valid" if count == 0 else "Perlu pemeriksaan"} for name, count in checks],
            "channel_available": int(df["jalur_penjualan"].notna().sum()), "region_count": int(df["kecamatan"].nunique())}
