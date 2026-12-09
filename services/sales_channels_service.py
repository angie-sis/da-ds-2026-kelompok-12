from typing import Any

import pandas as pd

from .characteristics_service import (
    CHARACTERISTICS_DATA_PATH,
    CHANNELS,
    normalize_characteristics_channel,
    parse_characteristics_number,
)


def sales_channel_summary(args: Any) -> list[dict[str, Any]]:
    source = pd.read_csv(CHARACTERISTICS_DATA_PATH)
    source["tanggal_jual"] = pd.to_datetime(
        source["tanggal_penjualan"], dayfirst=True, errors="coerce"
    )
    source["kecamatan"] = source["kecamatan"].fillna("").astype(str).str.strip()
    source["channel"] = source["pembeli"].fillna("").map(normalize_characteristics_channel)
    source["jumlah_babi"] = source["jumlah_babi"].map(parse_characteristics_number)
    source["price_per_kg"] = source["harga_jual_per_kg"].map(parse_characteristics_number)

    start = pd.to_datetime(args.get("start"), errors="coerce")
    end = pd.to_datetime(args.get("end"), errors="coerce")
    if pd.notna(start):
        source = source[source["tanggal_jual"] >= start]
    if pd.notna(end):
        source = source[source["tanggal_jual"] <= end]

    region = str(args.get("kecamatan") or "").strip()
    if region:
        source = source[source["kecamatan"] == region]

    result = []
    for channel in CHANNELS:
        subset = source[source["channel"] == channel]
        if subset.empty:
            continue
        prices = subset.loc[subset["price_per_kg"].gt(0), "price_per_kg"]
        pigs_sold = subset["jumlah_babi"].sum(min_count=1)
        result.append({
            "jalur_penjualan": channel,
            "transaksi": int(len(subset)),
            "jumlah_babi": int(pigs_sold) if pd.notna(pigs_sold) else None,
            "harga_rata_rata": round(float(prices.mean())) if not prices.empty else None,
        })
    return result
