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
    # Filter kecamatan dan jalur penjualan.
    base_data = filtered(df, {
        "kecamatan": args.get("kecamatan"),
        "jalur_penjualan": args.get("jalur_penjualan"),
    }).copy()

    # Filter khusus grafik mingguan berdasarkan bulan.
    weekly_data = base_data.copy()
    weekly_month = args.get("weekly_month")

    if weekly_month:
        try:
            selected_month = pd.Period(weekly_month, freq="M")
            weekly_data = weekly_data[
                weekly_data["tanggal_jual"].dt.to_period("M") == selected_month
            ]
        except (ValueError, TypeError):
            weekly_data = weekly_data.iloc[0:0]

    # Menghitung statistik harga setiap periode.
    def aggregate(data: pd.DataFrame, period: str) -> pd.DataFrame:
        if data.empty:
            return pd.DataFrame(
                columns=[period, "rata_rata", "tertinggi", "terendah"]
            )

        result = data.groupby(period).apply(
            lambda x: pd.Series({
                "rata_rata": weighted_price(x),
                "tertinggi": x["harga_per_kg_rp"].max(),
                "terendah": x["harga_per_kg_rp"].min(),
            }),
            include_groups=False
        ).reset_index()

        return result.sort_values(period)

    # Mengelompokkan transaksi berdasarkan minggu (Senin-Minggu).
    weekly_data["periode_minggu"] = (
        weekly_data["tanggal_jual"].dt.to_period("W-SUN")
    )

    weekly = aggregate(weekly_data, "periode_minggu")

    # Menampilkan rentang tanggal setiap minggu.
    weekly_labels = [
        f"{period.start_time.strftime('%d %b')}–"
        f"{period.end_time.strftime('%d %b')}"
        for period in weekly["periode_minggu"]
    ]

    # Data bulanan tetap menggunakan seluruh data hasil filter umum.
    monthly_data = base_data.copy()
    monthly_data["periode_bulan"] = (
        monthly_data["tanggal_jual"].dt.to_period("M")
    )

    monthly = aggregate(monthly_data, "periode_bulan")

    monthly_labels = [
        period.strftime("%b")
        for period in monthly["periode_bulan"]
    ]

    return {
        "weekly": {
            "labels": weekly_labels,
            "average": weekly["rata_rata"].round().astype(int).tolist(),
            "highest": weekly["tertinggi"].round().astype(int).tolist(),
            "lowest": weekly["terendah"].round().astype(int).tolist(),
        },
        "monthly": {
            "labels": monthly_labels,
            "average": monthly["rata_rata"].round().astype(int).tolist(),
            "highest": monthly["tertinggi"].round().astype(int).tolist(),
            "lowest": monthly["terendah"].round().astype(int).tolist(),
        },
        "rows": records(
    weekly_data.drop(columns=["periode_minggu"], errors="ignore")
    .sort_values("tanggal_jual")
),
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


def regional_area_comparison(df: pd.DataFrame, args: Any) -> dict[str, Any]:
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


def regional_comparison(df: pd.DataFrame, args: Any) -> dict[str, Any]:
    data = filtered(df, args).copy()
    region_a = str(args.get("region_a") or "")
    region_b = str(args.get("region_b") or "")
    channel = str(args.get("sales_channel") or "")

    if channel:
        data = data[data["jalur_penjualan"].astype(str) == channel]

    categories = ["Kecil", "Sedang", "Besar"]

    def summarize(region: str, category: str | None = None) -> dict[str, Any]:
        subset = data[data["kecamatan"].astype(str) == region]
        if category:
            if category == "Kecil":
                subset = subset[subset["berat_rata_rata_kg"] <= 30]
            elif category == "Sedang":
                subset = subset[(subset["berat_rata_rata_kg"] > 30) & (subset["berat_rata_rata_kg"] <= 60)]
            else:
                subset = subset[subset["berat_rata_rata_kg"] > 60]
        if subset.empty:
            return {"average": None, "transactions": 0, "values": [], "stats": None}

        values = subset["harga_per_kg_rp"].astype(float).tolist()
        series = pd.Series(values)
        average = float(series.mean())
        q1 = float(series.quantile(.25))
        median = float(series.median())
        q3 = float(series.quantile(.75))
        iqr = q3 - q1
        lower_fence = q1 - 1.5 * iqr
        upper_fence = q3 + 1.5 * iqr
        in_fence = series[(series >= lower_fence) & (series <= upper_fence)]
        outliers = series[(series < lower_fence) | (series > upper_fence)].tolist()

        stats = {
            "minimum": float(in_fence.min()) if not in_fence.empty else float(series.min()),
            "q1": q1,
            "median": median,
            "q3": q3,
            "maximum": float(in_fence.max()) if not in_fence.empty else float(series.max()),
            "outliers": outliers,
        } if len(values) >= 2 else None
        return {
            "average": round(average),
            "transactions": len(subset),
            "values": values,
            "stats": stats,
        }

    region_a_overall = summarize(region_a)
    region_b_overall = summarize(region_b)
    average_a = region_a_overall["average"]
    average_b = region_b_overall["average"]
    if average_a is not None and average_b is not None:
        difference = abs(average_a - average_b)
        baseline = average_b if average_b else 1
        percentage = (difference / baseline) * 100
        if difference == 0:
            higher_region = "Sama"
        else:
            higher_region = region_a if average_a > average_b else region_b
    else:
        difference = None
        percentage = None
        higher_region = "Data tidak tersedia"

    category_comparison = {}
    heatmap = []
    boxplot = []
    for category in categories:
        a = summarize(region_a, category)
        b = summarize(region_b, category)
        if a["average"] is not None and b["average"] is not None:
            category_difference = abs(a["average"] - b["average"])
            if category_difference == 0:
                category_higher = "Sama"
            else:
                category_higher = region_a if a["average"] > b["average"] else region_b
        else:
            category_higher = "Data tidak tersedia"
        category_comparison[category] = {"A": a, "B": b, "higher": category_higher}
        heatmap.append({
            "category": category,
            "A": a["average"],
            "B": b["average"],
        })
        boxplot.append({
            "category": category,
            "A": a["stats"],
            "B": b["stats"],
            "A_values": a["values"],
            "B_values": b["values"],
        })

    regions = sorted(data["kecamatan"].dropna().astype(str).unique().tolist())
    channels = sorted(data["jalur_penjualan"].dropna().astype(str).unique().tolist())
    if region_a and region_a not in regions:
        regions.append(region_a)
    if region_b and region_b not in regions:
        regions.append(region_b)

    return {
        "regions": sorted(set(regions)),
        "channels": sorted(set(channels)),
        "region_a": region_a,
        "region_b": region_b,
        "sales_channel": channel,
        "categories": categories,
        "overall": {
            "A": region_a_overall,
            "B": region_b_overall,
            "difference": round(difference) if difference is not None else None,
            "percentage": round(percentage, 1) if percentage is not None else None,
            "higher": higher_region,
        },
        "category_comparison": category_comparison,
        "heatmap": heatmap,
        "boxplot": boxplot,
    }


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
