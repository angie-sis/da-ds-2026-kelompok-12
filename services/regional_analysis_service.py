
from typing import Any

import pandas as pd

from .analytics_service import safe_int, weighted_price
from .data_service import filtered


def empty_region(region: str) -> dict[str, Any]:
    return {
        "kecamatan": region,
        "transaksi": 0,
        "jumlah_ternak": 0,
        "harga_rata_rata": 0,
        "total_pendapatan": 0,
    }


def regional(
    df: pd.DataFrame,
    args: Any,
) -> list[dict[str, Any]]:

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
            "jumlah_ternak": safe_int(
                group["jumlah_ternak"].sum()
            ),
            "harga_rata_rata": safe_int(
                weighted_price(group)
            ),
            "total_pendapatan": safe_int(
                group["total_penjualan"].sum()
            ),
        })

    return results


def regional_area_comparison(
    df: pd.DataFrame,
    args: Any,
) -> dict[str, Any]:

    filters = {
        "start": args.get("start"),
        "end": args.get("end"),
        "jenis_pembeli": args.get("jenis_pembeli"),
        "id_peternakan": args.get("id_peternakan"),
    }

    data = filtered(df, filters)

    region_1 = args.get("wilayah1")
    region_2 = args.get("wilayah2")

    if not region_1 or not region_2:
        return {
            "data": [],
            "error": "Pilih dua kecamatan untuk dibandingkan."
        }

    if region_1 == region_2:
        return {
            "data": [],
            "error": "Pilih dua kecamatan yang berbeda."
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
            "jumlah_ternak": safe_int(
                subset["jumlah_ternak"].sum()
            ),
            "harga_rata_rata": safe_int(
                weighted_price(subset)
            ),
            "total_pendapatan": safe_int(
                subset["total_penjualan"].sum()
            ),
        })

    return {"data": results}
