from typing import Any

import numpy as np
import pandas as pd

from .data_service import filtered


def weighted_price(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0

    prices = pd.to_numeric(df["harga_per_kg_rp"], errors="coerce")
    weights = (
        pd.to_numeric(df["berat_rata_rata_kg"], errors="coerce")
        * pd.to_numeric(df["jumlah_babi"], errors="coerce")
    )

    valid = prices.notna() & weights.notna() & (prices > 0) & (weights > 0)

    if not valid.any():
        return 0.0

    return float(np.average(prices[valid], weights=weights[valid]))


def safe_mean(series: pd.Series) -> float:
    values = pd.to_numeric(series, errors="coerce").dropna()
    if values.empty:
        return 0.0
    return float(values.mean())


def safe_int(value: Any) -> int:
    if pd.isna(value):
        return 0
    return int(round(float(value)))


def empty_region(name: str) -> dict[str, Any]:
    return {
        "kecamatan": name,
        "transaksi": 0,
        "harga_rata_rata": 0,
        "populasi": 0,
        "produksi": 0,
    }


def summary(df: pd.DataFrame, args: Any) -> dict[str, Any]:
    data = filtered(df, args)

    if data.empty:
        return {
            "total_transaksi": 0,
            "total_babi_terjual": 0,
            "rata_harga_kg": 0,
            "jumlah_kecamatan": 0,
            "rata_populasi": 0,
            "rata_produksi": 0,
            "total_pendapatan": 0,
        }

    context = data.drop_duplicates(
        [
            "kecamatan",
            "tanggal_jual",
            "populasi_babi_kecamatan_ekor",
            "produksi_babi_bulanan_kecamatan_ekor",
        ]
    )

    return {
        "total_transaksi": len(data),
        "total_babi_terjual": safe_int(data["jumlah_babi"].sum()),
        "rata_harga_kg": safe_int(weighted_price(data)),
        "jumlah_kecamatan": int(data["kecamatan"].nunique()),
        "rata_populasi": safe_int(
            safe_mean(context["populasi_babi_kecamatan_ekor"])
        ),
        "rata_produksi": safe_int(
            safe_mean(context["produksi_babi_bulanan_kecamatan_ekor"])
        ),
        "total_pendapatan": safe_int(data["total_pendapatan_rp"].sum()),
    }


def sales_channels(
    df: pd.DataFrame,
    args: Any,
) -> list[dict[str, Any]]:
    data = filtered(df, args)

    if data.empty:
        return []

    results = []

    for channel, group in data.groupby("jalur_penjualan", dropna=False):
        results.append({
            "jalur_penjualan": (
                str(channel) if pd.notna(channel)
                else "Belum tersedia"
            ),
            "transaksi": len(group),
            "jumlah_babi": safe_int(group["jumlah_babi"].sum()),
            "harga_rata_rata": safe_int(weighted_price(group)),
        })

    return results


def animal_categories(
    df: pd.DataFrame,
    args: Any,
) -> dict[str, Any]:
    data = filtered(df, args).copy()
    labels = ["Kecil", "Sedang", "Besar"]

    if data.empty:
        return {
            "labels": labels,
            "jumlah": [0, 0, 0],
            "rata_harga": [0, 0, 0],
            "pendapatan": [0, 0, 0],
            "gender": {},
        }

    data["kategori_berat"] = pd.cut(
        data["berat_rata_rata_kg"],
        [-np.inf, 30, 60, np.inf],
        labels=labels,
    )

    results = {
        "jumlah": [],
        "rata_harga": [],
        "pendapatan": [],
    }

    for category in labels:
        group = data[data["kategori_berat"] == category]
        results["jumlah"].append(safe_int(group["jumlah_babi"].sum()))
        results["rata_harga"].append(safe_int(weighted_price(group)))
        results["pendapatan"].append(
            safe_int(group["total_pendapatan_rp"].sum())
        )

    gender = (
        data.groupby(
            "jenis_kelamin_dominan",
            dropna=False,
        )["jumlah_babi"]
        .sum()
        .fillna(0)
        .astype(int)
        .to_dict()
    )

    return {
        "labels": labels,
        **results,
        "gender": gender,
    }


def regional_comparison(
    df: pd.DataFrame,
    args: Any,
) -> dict[str, Any]:
    data = filtered(df, args).copy()

    region_a = str(args.get("region_a") or "")
    region_b = str(args.get("region_b") or "")
    channel = str(args.get("sales_channel") or "")

    if channel:
        data = data[data["jalur_penjualan"].astype(str) == channel]

    categories = ["Kecil", "Sedang", "Besar"]

    def summarize(
        region: str,
        category: str | None = None,
    ) -> dict[str, Any]:
        subset = data[data["kecamatan"].astype(str) == region]

        if category == "Kecil":
            subset = subset[subset["berat_rata_rata_kg"] <= 30]
        elif category == "Sedang":
            subset = subset[
                (subset["berat_rata_rata_kg"] > 30)
                & (subset["berat_rata_rata_kg"] <= 60)
            ]
        elif category == "Besar":
            subset = subset[subset["berat_rata_rata_kg"] > 60]

        if subset.empty:
            return {
                "average": None,
                "transactions": 0,
                "values": [],
                "stats": None,
            }

        average = weighted_price(subset)
        values = (
            subset["harga_per_kg_rp"]
            .dropna()
            .astype(float)
            .tolist()
        )
        series = pd.Series(values)

        if len(series) >= 2:
            q1 = float(series.quantile(0.25))
            median = float(series.median())
            q3 = float(series.quantile(0.75))
            iqr = q3 - q1
            lower_fence = q1 - 1.5 * iqr
            upper_fence = q3 + 1.5 * iqr

            in_fence = series[
                (series >= lower_fence) & (series <= upper_fence)
            ]
            outliers = series[
                (series < lower_fence) | (series > upper_fence)
            ].tolist()

            stats = {
                "minimum": float(
                    in_fence.min() if not in_fence.empty else series.min()
                ),
                "q1": q1,
                "median": median,
                "q3": q3,
                "maximum": float(
                    in_fence.max() if not in_fence.empty else series.max()
                ),
                "outliers": outliers,
            }
        else:
            stats = None

        return {
            "average": safe_int(average),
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
        percentage = (
            difference / average_b * 100
            if average_b != 0
            else None
        )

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
            if a["average"] == b["average"]:
                category_higher = "Sama"
            else:
                category_higher = (
                    region_a if a["average"] > b["average"] else region_b
                )
        else:
            category_higher = "Data tidak tersedia"

        category_comparison[category] = {
            "A": a,
            "B": b,
            "higher": category_higher,
        }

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

    regions = sorted(
        data["kecamatan"].dropna().astype(str).unique().tolist()
    )
    channels = sorted(
        data["jalur_penjualan"].dropna().astype(str).unique().tolist()
    )

    if region_a and region_a not in regions:
        regions.append(region_a)
    if region_b and region_b not in regions:
        regions.append(region_b)

    return {
        "regions": sorted(set(regions)),
        "channels": channels,
        "region_a": region_a,
        "region_b": region_b,
        "sales_channel": channel,
        "categories": categories,
        "overall": {
            "A": region_a_overall,
            "B": region_b_overall,
            "difference": (
                safe_int(difference) if difference is not None else None
            ),
            "percentage": (
                round(percentage, 1) if percentage is not None else None
            ),
            "higher": higher_region,
        },
        "category_comparison": category_comparison,
        "heatmap": heatmap,
        "boxplot": boxplot,
    }
