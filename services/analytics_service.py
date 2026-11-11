from typing import Any
import numpy as np
import pandas as pd
from .data_service import filtered, records

def weighted_price(df: pd.DataFrame) -> float:
    if df.empty:
        return 0
    return float(np.average(df["harga_per_kg_rp"], weights=df["berat_kg"]))

def summary(df: pd.DataFrame, args: Any) -> dict[str, Any]:
    data = filtered(df, args)
    context = df.drop_duplicates(["tanggal_jual", "populasi_babi_kecamatan_ekor", "produksi_babi_bulanan_ekor"])
    return {"total_transaksi": len(data), "total_babi_terjual": int(data["jumlah_babi"].sum()),
            "rata_harga_kg": round(weighted_price(data)), "total_pendapatan": int(data["total_pendapatan_rp"].sum()),
            "populasi_terakhir": int(context.sort_values("tanggal_jual").iloc[-1]["populasi_babi_kecamatan_ekor"]),
            "total_produksi": int(context["produksi_babi_bulanan_ekor"].sum()),
            "data_kosong": int(df.isna().sum().sum()), "duplikat": int(df["id_transaksi"].duplicated().sum())}

def price_trends(df: pd.DataFrame, args: Any) -> dict[str, Any]:
    data = filtered(df, args).copy()
    data["periode"] = data["tanggal_jual"].dt.to_period("M").astype(str)
    grouped = data.groupby("periode").apply(lambda x: pd.Series({
        "rata_rata": weighted_price(x), "tertinggi": x["harga_per_kg_rp"].max(),
        "terendah": x["harga_per_kg_rp"].min()}), include_groups=False).reset_index()
    grouped = grouped.sort_values("periode")
    grouped["perubahan"] = grouped["rata_rata"].pct_change().mul(100).fillna(0)
    return {"labels": grouped["periode"].tolist(), "rata_rata": grouped["rata_rata"].round().astype(int).tolist(),
            "tertinggi": grouped["tertinggi"].round().astype(int).tolist(),
            "terendah": grouped["terendah"].round().astype(int).tolist(),
            "perubahan": grouped["perubahan"].round(2).tolist(), "rows": records(data.sort_values("tanggal_jual"))}

def population_production(df: pd.DataFrame) -> dict[str, Any]:
    data = df.copy()
    data["periode"] = data["tanggal_jual"].dt.to_period("M").astype(str)
    grouped = data.groupby("periode", as_index=False).agg(populasi=("populasi_babi_kecamatan_ekor", "first"),
                                                           produksi=("produksi_babi_bulanan_ekor", "first"))
    return {"labels": grouped["periode"].tolist(), "populasi": grouped["populasi"].astype(int).tolist(),
            "produksi": grouped["produksi"].astype(int).tolist(), "rows": records(grouped)}

def animal_categories(df: pd.DataFrame, args: Any) -> dict[str, Any]:
    data = filtered(df, args)
    grouped = data.groupby("kategori_berat", as_index=False).agg(jumlah=("jumlah_babi", "sum"),
        rata_berat=("berat_kg", "mean"), rata_harga=("harga_per_kg_rp", "mean"),
        pendapatan=("total_pendapatan_rp", "sum"))
    genders = data.groupby("jenis_kelamin")["jumlah_babi"].sum()
    return {"labels": grouped["kategori_berat"].tolist(), "jumlah": grouped["jumlah"].astype(int).tolist(),
            "rata_berat": grouped["rata_berat"].round(2).tolist(), "rata_harga": grouped["rata_harga"].round().astype(int).tolist(),
            "pendapatan": grouped["pendapatan"].round().astype(int).tolist(), "gender": genders.astype(int).to_dict()}

def market(df: pd.DataFrame, args: Any) -> list[dict[str, Any]]:
    data = filtered(df, args)
    grouped = data.groupby("id_toke", as_index=False).agg(jumlah_transaksi=("id_transaksi", "count"),
        rata_harga=("harga_per_kg_rp", "mean"), tertinggi=("harga_per_kg_rp", "max"), terendah=("harga_per_kg_rp", "min"))
    for column in ("rata_harga", "tertinggi", "terendah"):
        grouped[column] = grouped[column].round().astype(int)
    return grouped.to_dict(orient="records")

def quality(df: pd.DataFrame) -> dict[str, Any]:
    category_bad = (((df["berat_kg"] <= 30) & (df["kategori_berat"] != "Kecil")) |
                    (df["berat_kg"].between(30, 60, inclusive="neither") & (df["kategori_berat"] != "Sedang")) |
                    ((df["berat_kg"] > 60) & (df["kategori_berat"] != "Besar"))).sum()
    checks = [
        ("Missing values", int(df.isna().sum().sum())),
        ("Duplikasi ID transaksi", int(df["id_transaksi"].duplicated().sum())),
        ("Berat nol/negatif", int((df["berat_kg"] <= 0).sum())),
        ("Harga nol/negatif", int((df["harga_per_kg_rp"] <= 0).sum())),
        ("Kategori tidak konsisten", int(category_bad)),
        ("Harga per ekor tidak sesuai", int((abs(df["harga_jual_per_ekor_rp"] - df["berat_kg"] * df["harga_per_kg_rp"]) > 20000).sum())),
    ]
    return {"total_baris": len(df), "total_masalah": sum(x[1] for x in checks),
            "checks": [{"nama": n, "jumlah": c, "status": "Valid" if c == 0 else "Perlu pemeriksaan"} for n, c in checks]}
