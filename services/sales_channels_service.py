
from typing import Any

import pandas as pd

from .analytics_service import safe_int, weighted_price
from .data_service import load_data


def sales_channel_summary(
    args: Any,
) -> list[dict[str, Any]]:

    source = load_data()

    # Filter tanggal
    start = pd.to_datetime(
        args.get("start"), errors="coerce"
    )
    end = pd.to_datetime(
        args.get("end"), errors="coerce"
    )

    if pd.notna(start):
        source = source[
            source["tanggal_penjualan"] >= start
        ]

    if pd.notna(end):
        source = source[
            source["tanggal_penjualan"] <= end
        ]

    # Filter kecamatan
    region = str(args.get("kecamatan") or "").strip()

    if region:
        source = source[
            source["kecamatan"] == region
        ]

    # Filter jenis pembeli
    buyer_type = str(
        args.get("jenis_pembeli") or ""
    ).strip()

    if buyer_type:
        source = source[
            source["jenis_pembeli"] == buyer_type
        ]

    result = []

    for channel, subset in source.groupby(
        "jenis_pembeli",
        dropna=False,
    ):

        if subset.empty:
            continue

        result.append({
            "jalur_penjualan": (
                str(channel)
                if pd.notna(channel)
                else "Belum tersedia"
            ),
            "transaksi": int(len(subset)),
            "jumlah_babi": safe_int(
                subset["jumlah_ternak"].sum()
            ),
            "harga_rata_rata": safe_int(
                weighted_price(subset)
            ),
            "total_pendapatan": safe_int(
                subset["total_penjualan"].sum()
            ),
        })

    return result
