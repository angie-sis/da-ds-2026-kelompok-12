
from typing import Any

import numpy as np
import pandas as pd

from .data_service import filtered


def weighted_price(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0

    prices = pd.to_numeric(
        df["harga_jual_per_kg"],
        errors="coerce",
    )

    weights = pd.to_numeric(
        df["total_berat_kg"],
        errors="coerce",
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
        np.average(
            prices[valid],
            weights=weights[valid],
        )
    )


def weighted_price_or_none(df: pd.DataFrame) -> float | None:
    if df.empty:
        return None

    prices = pd.to_numeric(
        df["harga_jual_per_kg"],
        errors="coerce",
    )

    weights = pd.to_numeric(
        df["total_berat_kg"],
        errors="coerce",
    )

    valid = (
        prices.notna()
        & weights.notna()
        & (prices > 0)
        & (weights > 0)
    )

    if not valid.any():
        return None

    return float(
        np.average(
            prices[valid],
            weights=weights[valid],
        )
    )


def safe_int(value: Any) -> int:
    if pd.isna(value):
        return 0

    return int(round(float(value)))


def safe_mean(series: pd.Series) -> float:
    values = pd.to_numeric(
        series,
        errors="coerce",
    ).dropna()

    return (
        float(values.mean())
        if not values.empty
        else 0.0
    )


def baseline_index(
    values: list[float | None],
    months: list[str],
    preferred_month: str = "2026-01",
) -> tuple[list[float | None], list[float | None], str | None]:
    valid_positions = [
        index
        for index, value in enumerate(values)
        if value is not None
        and pd.notna(value)
        and value > 0
    ]

    if not valid_positions:
        return (
            [None] * len(values),
            [None] * len(values),
            None,
        )

    baseline_position = next(
        (
            index
            for index in valid_positions
            if months[index] == preferred_month
        ),
        valid_positions[0],
    )

    baseline_value = values[baseline_position]
    baseline_month = months[baseline_position]

    indices = []
    changes = []

    for value in values:
        if value is None or pd.isna(value):
            indices.append(None)
            changes.append(None)
            continue

        index_value = round(
            value / baseline_value * 100,
            2,
        )

        indices.append(index_value)
        changes.append(round(index_value - 100, 2))

    return indices, changes, baseline_month


def summary(
    df: pd.DataFrame,
    args: Any,
) -> dict[str, Any]:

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
        "rata_harga_kg": safe_int(
            weighted_price(data)
        ),
        "jumlah_kecamatan": int(
            data["kecamatan"].nunique()
        ),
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
        "jenis_pembeli",
        dropna=False,
    ):
        price = weighted_price_or_none(group)

        results.append({
            "jenis_pembeli": (
                str(buyer)
                if pd.notna(buyer)
                else "Belum tersedia"
            ),
            "transaksi": len(group),
            "jumlah_babi": safe_int(
                group["jumlah_ternak"].sum()
            ),
            "harga_rata_rata": (
                round(price)
                if price is not None
                else None
            ),
        })

    return results


def sales_channel_trends(
    df: pd.DataFrame,
    args: Any,
) -> list[dict[str, Any]]:

    data = filtered(df, args).copy()

    if data.empty:
        return []

    data["tanggal_penjualan"] = pd.to_datetime(
        data["tanggal_penjualan"],
        errors="coerce",
    )

    data = data.dropna(
        subset=["tanggal_penjualan"]
    )

    if data.empty:
        return []

    data["bulan"] = (
        data["tanggal_penjualan"]
        .dt.to_period("M")
        .astype(str)
    )

    buyers = []

    for buyer, group in data.groupby(
        "jenis_pembeli",
        dropna=False,
        sort=True,
    ):
        buyer_name = (
            str(buyer)
            if pd.notna(buyer)
            else "Belum tersedia"
        )

        buyers.append((buyer_name, group))

    months = pd.period_range(
        start=data["tanggal_penjualan"].min().to_period("M"),
        end=data["tanggal_penjualan"].max().to_period("M"),
        freq="M",
    ).astype(str).tolist()

    results = []

    for buyer_name, group in buyers:
        monthly = []

        for month in months:
            subset = group[
                group["bulan"] == month
            ]

            transactions = len(subset)

            animals = safe_int(
                pd.to_numeric(
                    subset["jumlah_ternak"],
                    errors="coerce",
                ).sum()
            )

            price = weighted_price_or_none(subset)

            monthly.append({
                "bulan": month,
                "transaksi": transactions,
                "jumlah_ternak": animals,
                "harga_rata_rata": (
                    round(price, 2)
                    if price is not None
                    else None
                ),
            })

        month_labels = [
            row["bulan"]
            for row in monthly
        ]

        indicators = [
            (
                "transaksi",
                "indeks_transaksi",
                "perubahan_transaksi",
                "baseline_transaksi",
            ),
            (
                "jumlah_ternak",
                "indeks_ternak",
                "perubahan_ternak",
                "baseline_ternak",
            ),
            (
                "harga_rata_rata",
                "indeks_harga",
                "perubahan_harga",
                "baseline_harga",
            ),
        ]

        baseline_months = {}

        for (
            original_key,
            index_key,
            change_key,
            baseline_key,
        ) in indicators:

            values = [
                row[original_key]
                for row in monthly
            ]

            indices, changes, baseline_month = baseline_index(
                values,
                month_labels,
            )

            baseline_months[baseline_key] = baseline_month

            for index, row in enumerate(monthly):
                row[index_key] = indices[index]
                row[change_key] = changes[index]

        results.append({
            "jenis_pembeli": buyer_name,
            "total_transaksi": len(group),
            "baseline_bulan": baseline_months.get(
                "baseline_transaksi"
            ),
            "baseline_indikator": baseline_months,
            "data": monthly,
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
            data["kategori_berat"].astype(str)
            == category
        ]

        results["jumlah"].append(
            safe_int(
                group["jumlah_ternak"].sum()
            )
        )

        results["rata_harga"].append(
            safe_int(
                weighted_price(group)
            )
        )

        results["pendapatan"].append(
            safe_int(
                group["total_penjualan"].sum()
            )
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

    region_a = str(
        args.get("region_a") or ""
    )

    region_b = str(
        args.get("region_b") or ""
    )

    buyer_type = str(
        args.get("jenis_pembeli") or ""
    )

    if buyer_type:
        data = data[
            data["jenis_pembeli"].astype(str)
            == buyer_type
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
            data["kecamatan"].astype(str)
            == region
        ]

        if category:
            subset = subset[
                subset["kategori_berat"].astype(str)
                == category
            ]

        if subset.empty:
            return {
                "average": None,
                "transactions": 0,
                "values": [],
                "stats": None,
            }

        values = (
            pd.to_numeric(
                subset["harga_jual_per_kg"],
                errors="coerce",
            )
            .dropna()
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

        average = weighted_price_or_none(subset)

        return {
            "average": (
                safe_int(average)
                if average is not None
                else None
            ),
            "transactions": len(subset),
            "values": values,
            "stats": stats,
        }

    a = summarize(region_a)
    b = summarize(region_b)

    average_a = a["average"]
    average_b = b["average"]

    if average_a is not None and average_b is not None:
        difference = abs(
            average_a - average_b
        )

        percentage = (
            difference / average_b * 100
            if average_b
            else None
        )

        higher = (
            "Sama"
            if difference == 0
            else region_a
            if average_a > average_b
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
                "Sama"
                if ca["average"] == cb["average"]
                else region_a
                if ca["average"] > cb["average"]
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
        data["kecamatan"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    for region in [region_a, region_b]:
        if region and region not in regions:
            regions.append(region)

    buyers = sorted(
        data["jenis_pembeli"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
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
                if difference is not None
                else None
            ),
            "percentage": (
                round(percentage, 1)
                if percentage is not None
                else None
            ),
            "higher": higher,
        },
        "category_comparison": comparisons,
        "heatmap": heatmap,
        "boxplot": boxplot,
    }
