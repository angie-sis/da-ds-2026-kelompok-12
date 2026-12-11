from typing import Any

import pandas as pd

from .analytics_service import (
    empty_region,
    safe_int,
    safe_mean,
    weighted_price,
)
from .data_service import filtered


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
            "harga_rata_rata": safe_int(weighted_price(group)),
            "populasi": safe_int(
                safe_mean(
                    group["populasi_babi_kecamatan_ekor"].drop_duplicates()
                )
            ),
            "produksi": safe_int(
                safe_mean(
                    group["produksi_babi_bulanan_kecamatan_ekor"].drop_duplicates()
                )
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
        "jalur_penjualan": args.get("jalur_penjualan"),
    }

    data = filtered(df, filters)
    region_1 = args.get("wilayah1")
    region_2 = args.get("wilayah2")

    if not region_1 or not region_2:
        return {"data": [], "error": "Pilih dua kecamatan untuk dibandingkan."}

    if region_1 == region_2:
        return {"data": [], "error": "Pilih dua kecamatan yang berbeda."}

    results = []

    for region in [region_1, region_2]:
        subset = data[data["kecamatan"].astype(str) == str(region)]

        if subset.empty:
            results.append(empty_region(str(region)))
            continue

        results.append({
            "kecamatan": str(region),
            "transaksi": len(subset),
            "harga_rata_rata": safe_int(weighted_price(subset)),
            "populasi": safe_int(
                safe_mean(
                    subset["populasi_babi_kecamatan_ekor"].drop_duplicates()
                )
            ),
            "produksi": safe_int(
                safe_mean(
                    subset["produksi_babi_bulanan_kecamatan_ekor"].drop_duplicates()
                )
            ),
        })

    return {"data": results}

