
from typing import Any

import numpy as np
import pandas as pd

from .data_service import filtered


def weighted_price(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0

    prices = pd.to_numeric(
        df["harga_jual_per_kg"], errors="coerce"
    )

    weights = pd.to_numeric(
        df["total_berat_kg"], errors="coerce"
    )

    valid = (
        prices.notna()
        & weights.notna()
        & (prices > 0)
        & (weights > 0)
    )

    if not valid.any():
        return 0.0

    return float(
        np.average(prices[valid], weights=weights[valid])
    )


def safe_int(value: Any) -> int:
    if pd.isna(value):
        return 0
    return int(round(float(value)))


def safe_mean(series: pd.Series) -> float:
    values = pd.to_numeric(series, errors="coerce").dropna()
    return float(values.mean()) if not values.empty else 0.0


def summary(df: pd.DataFrame, args: Any) -> dict[str, Any]:
    data = filtered(df, args)

    if data.empty:
        return {
            "total_transaksi": 0,
            "total_babi_terjual": 0,
            "rata_harga_kg": 0,
            "jumlah_kecamatan": 0,
            "total_pendapatan": 0,
        }

    return {
        "total_transaksi": len(data),
        "total_babi_terjual": safe_int(
            data["jumlah_ternak"].sum()
        ),
        "rata_harga_kg": safe_int(weighted_price(data)),
        "jumlah_kecamatan": int(data["kecamatan"].nunique()),
        "total_pendapatan": safe_int(
            data["total_penjualan"].sum()
        ),
    }


def sales_channels(
    df: pd.DataFrame,
    args: Any,
) -> list[dict[str, Any]]:
    data = filtered(df, args)

    if data.empty:
        return []

    results = []

    for buyer, group in data.groupby(
        "jenis_pembeli", dropna=False
    ):
        results.append({
            "jenis_pembeli": (
                str(buyer) if pd.notna(buyer)
                else "Belum tersedia"
            ),
            "transaksi": len(group),
            "jumlah_babi": safe_int(
                group["jumlah_ternak"].sum()
            ),
            "harga_rata_rata": safe_int(
                weighted_price(group)
            ),
        })

    return results


def animal_categories(
    df: pd.DataFrame,
    args: Any,
) -> dict[str, Any]:
    data = filtered(df, args).copy()

    labels = [
        "Prestarter",
        "Starter",
        "Grower",
        "Finisher",
    ]

    if data.empty:
        return {
            "labels": labels,
            "jumlah": [0] * 4,
            "rata_harga": [0] * 4,
            "pendapatan": [0] * 4,
            "gender": {},
        }

    results = {
        "jumlah": [],
        "rata_harga": [],
        "pendapatan": [],
    }

    for category in labels:
        group = data[
            data["kategori_berat"].astype(str) == category
        ]

        results["jumlah"].append(
            safe_int(group["jumlah_ternak"].sum())
        )

        results["rata_harga"].append(
            safe_int(weighted_price(group))
        )

        results["pendapatan"].append(
            safe_int(group["total_penjualan"].sum())
        )

    gender = (
        data.groupby(
            "jenis_kelamin",
            dropna=False,
        )["jumlah_ternak"]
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
    buyer_type = str(args.get("jenis_pembeli") or "")

    if buyer_type:
        data = data[
            data["jenis_pembeli"].astype(str) == buyer_type
        ]

    categories = [
        "Prestarter",
        "Starter",
        "Grower",
        "Finisher",
    ]

    def summarize(
        region: str,
        category: str | None = None,
    ) -> dict[str, Any]:
        subset = data[
            data["kecamatan"].astype(str) == region
        ]

        if category:
            subset = subset[
                subset["kategori_berat"].astype(str) == category
            ]

        if subset.empty:
            return {
                "average": None,
                "transactions": 0,
                "values": [],
                "stats": None,
            }

        values = (
            subset["harga_jual_per_kg"]
            .dropna()
            .astype(float)
            .tolist()
        )

        series = pd.Series(values)

        stats = None

        if len(series) >= 2:
            q1 = float(series.quantile(0.25))
            median = float(series.median())
            q3 = float(series.quantile(0.75))
            iqr = q3 - q1

            stats = {
                "minimum": float(series.min()),
                "q1": q1,
                "median": median,
                "q3": q3,
                "maximum": float(series.max()),
                "outliers": (
                    series[
                        (series < q1 - 1.5 * iqr)
                        | (series > q3 + 1.5 * iqr)
                    ].tolist()
                ),
            }

        return {
            "average": safe_int(weighted_price(subset)),
            "transactions": len(subset),
            "values": values,
            "stats": stats,
        }

    a = summarize(region_a)
    b = summarize(region_b)

    average_a = a["average"]
    average_b = b["average"]

    if average_a is not None and average_b is not None:
        difference = abs(average_a - average_b)
        percentage = (
            difference / average_b * 100
            if average_b else None
        )
        higher = (
            "Sama" if difference == 0
            else region_a if average_a > average_b
            else region_b
        )
    else:
        difference = None
        percentage = None
        higher = "Data tidak tersedia"

    comparisons = {}
    heatmap = []
    boxplot = []

    for category in categories:
        ca = summarize(region_a, category)
        cb = summarize(region_b, category)

        if ca["average"] is not None and cb["average"] is not None:
            category_higher = (
                "Sama" if ca["average"] == cb["average"]
                else region_a if ca["average"] > cb["average"]
                else region_b
            )
        else:
            category_higher = "Data tidak tersedia"

        comparisons[category] = {
            "A": ca,
            "B": cb,
            "higher": category_higher,
        }

        heatmap.append({
            "category": category,
            "A": ca["average"],
            "B": cb["average"],
        })

        boxplot.append({
            "category": category,
            "A": ca["stats"],
            "B": cb["stats"],
            "A_values": ca["values"],
            "B_values": cb["values"],
        })

    regions = sorted(
        data["kecamatan"].dropna().astype(str).unique().tolist()
    )

    for region in [region_a, region_b]:
        if region and region not in regions:
            regions.append(region)

    buyers = sorted(
        data["jenis_pembeli"].dropna().astype(str).unique().tolist()
    )

    return {
        "regions": sorted(set(regions)),
        "channels": buyers,
        "region_a": region_a,
        "region_b": region_b,
        "sales_channel": buyer_type,
        "categories": categories,
        "overall": {
            "A": a,
            "B": b,
            "difference": (
                safe_int(difference)
                if difference is not None else None
            ),
            "percentage": (
                round(percentage, 1)
                if percentage is not None else None
            ),
            "higher": higher,
        },
        "category_comparison": comparisons,
        "heatmap": heatmap,
        "boxplot": boxplot,
    }
