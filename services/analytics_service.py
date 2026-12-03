
from typing import Any

import numpy as np
import pandas as pd

from .data_service import filtered, records


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def weighted_price(df: pd.DataFrame) -> float:
    """Menghitung rata-rata harga berdasarkan total berat ternak."""
    if df.empty:
        return 0.0

    prices = pd.to_numeric(
        df["harga_per_kg_rp"], errors="coerce"
    )

    weights = (
        pd.to_numeric(df["berat_rata_rata_kg"], errors="coerce")
        * pd.to_numeric(df["jumlah_babi"], errors="coerce")
    )

    valid = (
        prices.notna()
        & weights.notna()
        & (prices > 0)
        & (weights > 0)
    )

    if not valid.any():
        return 0.0

    return float(np.average(prices[valid], weights=weights[valid]))


def safe_mean(series: pd.Series) -> float:
    """Menghitung rata-rata tanpa menghasilkan NaN."""
    values = pd.to_numeric(series, errors="coerce").dropna()

    if values.empty:
        return 0.0

    return float(values.mean())


def safe_int(value: Any) -> int:
    """Mengubah nilai menjadi integer dengan aman."""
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


# ============================================================
# SUMMARY
# ============================================================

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
        "total_pendapatan": safe_int(
            data["total_pendapatan_rp"].sum()
        ),
    }


# ============================================================
# PRICE TRENDS
# ============================================================

def price_trends(df: pd.DataFrame, args: Any) -> dict[str, Any]:
<<<<<<< Updated upstream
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
=======
    base_data = filtered(
        df,
        {
            "kecamatan": args.get("kecamatan"),
            "jalur_penjualan": args.get("jalur_penjualan"),
        },
    ).copy()

    weekly_data = base_data.copy()
    weekly_month = args.get("weekly_month")

    if weekly_month:
        try:
            selected_month = pd.Period(weekly_month, freq="M")

            weekly_data = weekly_data[
                weekly_data["tanggal_jual"].dt.to_period("M")
                == selected_month
            ]
        except (ValueError, TypeError):
            weekly_data = weekly_data.iloc[0:0]

    def aggregate(
        data: pd.DataFrame,
        period: str,
    ) -> pd.DataFrame:

        columns = [
            period,
            "rata_rata",
            "tertinggi",
            "terendah",
        ]

        if data.empty:
            return pd.DataFrame(columns=columns)

        rows = []

        for period_value, group in data.groupby(period):
            rows.append({
                period: period_value,
                "rata_rata": weighted_price(group),
                "tertinggi": group["harga_per_kg_rp"].max(),
                "terendah": group["harga_per_kg_rp"].min(),
            })

        return pd.DataFrame(rows).sort_values(period)

    # Agregasi mingguan
    weekly_data["periode_minggu"] = (
        weekly_data["tanggal_jual"].dt.to_period("W-SUN")
    )

    weekly = aggregate(weekly_data, "periode_minggu")

    weekly_labels = [
        f"{period.start_time.strftime('%d %b')}–"
        f"{period.end_time.strftime('%d %b %Y')}"
        for period in weekly["periode_minggu"]
    ]

    # Agregasi bulanan
    monthly_data = base_data.copy()

    monthly_data["periode_bulan"] = (
        monthly_data["tanggal_jual"].dt.to_period("M")
    )

    monthly = aggregate(monthly_data, "periode_bulan")

    monthly_labels = [
        period.strftime("%b %Y")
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
            weekly_data.drop(
                columns=["periode_minggu"],
                errors="ignore",
            ).sort_values("tanggal_jual")
        ),
    }


# ============================================================
# REGIONAL ANALYSIS
# ============================================================

def regional(
    df: pd.DataFrame,
    args: Any,
) -> list[dict[str, Any]]:

>>>>>>> Stashed changes
    data = filtered(df, args)

    if data.empty:
        return []

    results = []

    for region, group in data.groupby("kecamatan", dropna=False):
        results.append({
            "kecamatan": (
                str(region) if pd.notna(region)
                else "Belum tersedia"
            ),
            "transaksi": len(group),
            "harga_rata_rata": safe_int(weighted_price(group)),
            "populasi": safe_int(
                safe_mean(
                    group["populasi_babi_kecamatan_ekor"].drop_duplicates()
                )
            ),
            "produksi": safe_int(
                safe_mean(
                    group["produksi_babi_bulanan_kecamatan_ekor"]
                    .drop_duplicates()
                )
            ),
        })

    return results


<<<<<<< Updated upstream
def regional_comparison(df: pd.DataFrame, args: Any) -> dict[str, Any]:
    # Filter tanggal dan jalur penjualan tetap digunakan.
    # Filter kecamatan global sengaja tidak digunakan di sini.
=======
# ============================================================
# REGIONAL AREA COMPARISON
# Digunakan oleh endpoint /api/area-comparison
# ============================================================

def regional_area_comparison(
    df: pd.DataFrame,
    args: Any,
) -> dict[str, Any]:

>>>>>>> Stashed changes
    filters = {
        "start": args.get("start"),
        "end": args.get("end"),
        "jalur_penjualan": args.get("jalur_penjualan"),
    }

    data = filtered(df, filters)

    region_1 = args.get("wilayah1")
    region_2 = args.get("wilayah2")

    if not region_1 or not region_2:
        return {
            "data": [],
            "error": "Pilih dua kecamatan untuk dibandingkan.",
        }

    if region_1 == region_2:
        return {
            "data": [],
            "error": "Pilih dua kecamatan yang berbeda.",
        }

    results = []

    for region in [region_1, region_2]:
        subset = data[
            data["kecamatan"].astype(str) == str(region)
        ]

        if subset.empty:
            results.append(empty_region(str(region)))
            continue

        results.append({
            "kecamatan": str(region),
            "transaksi": len(subset),
            "harga_rata_rata": safe_int(weighted_price(subset)),
            "populasi": safe_int(
                safe_mean(
                    subset["populasi_babi_kecamatan_ekor"]
                    .drop_duplicates()
                )
            ),
            "produksi": safe_int(
                safe_mean(
                    subset["produksi_babi_bulanan_kecamatan_ekor"]
                    .drop_duplicates()
                )
            ),
        })

    return {"data": results}


# ============================================================
# SALES CHANNELS
# ============================================================

def sales_channels(
    df: pd.DataFrame,
    args: Any,
) -> list[dict[str, Any]]:

    data = filtered(df, args)

    if data.empty:
        return []

    results = []

    for channel, group in data.groupby(
        "jalur_penjualan",
        dropna=False,
    ):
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


# ============================================================
# ANIMAL CATEGORIES
# ============================================================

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

        results["jumlah"].append(
            safe_int(group["jumlah_babi"].sum())
        )

        results["rata_harga"].append(
            safe_int(weighted_price(group))
        )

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


<<<<<<< Updated upstream
=======
# ============================================================
# REGIONAL COMPARISON
# Digunakan oleh endpoint /api/regional-comparison
# ============================================================

def regional_comparison(
    df: pd.DataFrame,
    args: Any,
) -> dict[str, Any]:

    data = filtered(df, args).copy()

    region_a = str(args.get("region_a") or "")
    region_b = str(args.get("region_b") or "")
    channel = str(args.get("sales_channel") or "")

    if channel:
        data = data[
            data["jalur_penjualan"].astype(str) == channel
        ]

    categories = ["Kecil", "Sedang", "Besar"]

    def summarize(
        region: str,
        category: str | None = None,
    ) -> dict[str, Any]:

        subset = data[
            data["kecamatan"].astype(str) == region
        ]

        if category == "Kecil":
            subset = subset[
                subset["berat_rata_rata_kg"] <= 30
            ]

        elif category == "Sedang":
            subset = subset[
                (subset["berat_rata_rata_kg"] > 30)
                & (subset["berat_rata_rata_kg"] <= 60)
            ]

        elif category == "Besar":
            subset = subset[
                subset["berat_rata_rata_kg"] > 60
            ]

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
                (series >= lower_fence)
                & (series <= upper_fence)
            ]

            outliers = series[
                (series < lower_fence)
                | (series > upper_fence)
            ].tolist()

            stats = {
                "minimum": float(
                    in_fence.min() if not in_fence.empty
                    else series.min()
                ),
                "q1": q1,
                "median": median,
                "q3": q3,
                "maximum": float(
                    in_fence.max() if not in_fence.empty
                    else series.max()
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

    # Perbandingan keseluruhan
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
            higher_region = (
                region_a if average_a > average_b
                else region_b
            )

    else:
        difference = None
        percentage = None
        higher_region = "Data tidak tersedia"

    # Perbandingan kategori ternak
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
                    region_a if a["average"] > b["average"]
                    else region_b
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
        data["kecamatan"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    channels = sorted(
        data["jalur_penjualan"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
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
                safe_int(difference)
                if difference is not None else None
            ),
            "percentage": (
                round(percentage, 1)
                if percentage is not None else None
            ),
            "higher": higher_region,
        },
        "category_comparison": category_comparison,
        "heatmap": heatmap,
        "boxplot": boxplot,
    }


# ============================================================
# DATA QUALITY
# ============================================================

>>>>>>> Stashed changes
def quality(df: pd.DataFrame) -> dict[str, Any]:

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
        df["harga_per_kg_rp"],
        errors="coerce",
    )

    weights = pd.to_numeric(
        df["berat_rata_rata_kg"],
        errors="coerce",
    )

    quantities = pd.to_numeric(
        df["jumlah_babi"],
        errors="coerce",
    )

    outlier_limit = prices.quantile(0.99)

    outliers = int(
        (prices > outlier_limit).sum()
    ) if pd.notna(outlier_limit) else 0

    checks = [
        (
            "Data kosong",
            int(df.isna().sum().sum()),
        ),
        (
            "Duplikasi transaksi",
            int(df["id_transaksi"].duplicated().sum()),
        ),
        (
            "Berat tidak valid",
            int((weights.isna() | (weights <= 0)).sum()),
        ),
        (
            "Jumlah babi tidak valid",
            int((quantities.isna() | (quantities <= 0)).sum()),
        ),
        (
            "Harga tidak valid",
            int((prices.isna() | (prices <= 0)).sum()),
        ),
        (
            "Outlier harga (P99)",
            outliers,
        ),
    ]

    return {
        "total_baris": total_rows,
        "total_masalah": sum(count for _, count in checks),
        "checks": [
            {
                "nama": name,
                "jumlah": count,
                "status": (
                    "Valid" if count == 0
                    else "Perlu pemeriksaan"
                ),
            }
            for name, count in checks
        ],
        "channel_available": int(
            df["jalur_penjualan"].notna().sum()
        ),
        "region_count": int(
            df["kecamatan"].nunique()
        ),
    }
