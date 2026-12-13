from typing import Any

import pandas as pd

from .analytics_service import safe_int, weighted_price
from .data_service import filtered



# Di bawah angka ini, rata-rata suatu kecamatan kurang kuat
# untuk dibandingkan secara langsung.
MIN_TRANSACTIONS = 30
MIN_FARMS = 2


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


def share(
    group: pd.DataFrame,
    column: str,
    weight: str | None = None,
) -> dict[str, float]:
    """Komposisi (%) sebuah kolom kategorikal di dalam satu wilayah."""

    if group.empty:
        return {}

    values = group[column].astype("string").fillna("Tidak diketahui")

    if weight:
        counts = group.groupby(values)[weight].sum()
    else:
        counts = values.value_counts()

    total = counts.sum()

    if not total:
        return {}

    return {
        str(name): round(float(count) / float(total) * 100, 1)
        for name, count in counts.items()
    }


def summarize_region(
    region: str,
    subset: pd.DataFrame,
) -> dict[str, Any]:

    if subset.empty:
        return {
            "kecamatan": region,
            "kabupaten": None,
            "peternakan": 0,
            "transaksi": 0,
            "jumlah_ternak": 0,
            "ternak_per_transaksi": 0,
            "harga_rata_rata": 0,
            "harga_median": 0,
            "harga_min": 0,
            "harga_maks": 0,
            "berat_rata_rata": 0,
            "umur_rata_rata": 0,
            "total_pendapatan": 0,
            "transaksi_asf": 0,
            "pembeli": {},
            "ras": {},
        }

    ternak = float(subset["jumlah_ternak"].sum())
    kabupaten = subset["kabupaten"].dropna().astype(str)

    umur = pd.to_numeric(
        subset["umur_ternak(bulan)"],
        errors="coerce",
    )
    umur_valid = umur.notna()

    asf = subset["faktor_perubahan_harga"].astype(str).str.contains(
        "ASF", case=False, na=False
    )

    return {
        "kecamatan": region,
        "kabupaten": (
            kabupaten.mode().iloc[0] if not kabupaten.empty else None
        ),
        "peternakan": int(subset["id_peternakan"].nunique()),
        "transaksi": int(len(subset)),
        "jumlah_ternak": safe_int(ternak),
        "ternak_per_transaksi": round(ternak / len(subset), 2),
        "harga_rata_rata": safe_int(weighted_price(subset)),
        "harga_median": safe_int(subset["harga_jual_per_kg"].median()),
        "harga_min": safe_int(subset["harga_jual_per_kg"].min()),
        "harga_maks": safe_int(subset["harga_jual_per_kg"].max()),
        # Berat rata-rata per ekor (total berat / total ekor)
        "berat_rata_rata": round(
            float(subset["total_berat_kg"].sum()) / ternak, 1
        ) if ternak else 0,
        # Umur rata-rata per ekor (dibobot jumlah ekor)
        "umur_rata_rata": round(
            float(
                (umur[umur_valid]
                 * subset.loc[umur_valid, "jumlah_ternak"]).sum()
                / subset.loc[umur_valid, "jumlah_ternak"].sum()
            ), 1
        ) if umur_valid.any() else 0,
        "total_pendapatan": safe_int(subset["total_penjualan"].sum()),
        "transaksi_asf": int(asf.sum()),
        "pembeli": share(subset, "jenis_pembeli"),
        "ras": share(subset, "ras_ternak", weight="jumlah_ternak"),
    }


def monthly_price(
    data: pd.DataFrame,
    regions: list[str],
) -> dict[str, Any]:
    """Harga rata-rata/kg per bulan (tertimbang berat) untuk tiap wilayah."""

    rows = data[data["kecamatan"].astype(str).isin(regions)].copy()

    if rows.empty:
        return {
            "months": [],
            "series": {r: [] for r in regions},
            "transaksi": {r: [] for r in regions},
        }

    rows["bulan"] = rows["tanggal_penjualan"].dt.to_period("M")

    months = pd.period_range(
        rows["bulan"].min(),
        rows["bulan"].max(),
        freq="M",
    )

    series: dict[str, list[Any]] = {}
    counts: dict[str, list[int]] = {}

    for region in regions:
        subset = rows[rows["kecamatan"].astype(str) == region]
        prices, sizes = [], []

        for month in months:
            part = subset[subset["bulan"] == month]
            sizes.append(int(len(part)))
            prices.append(
                safe_int(weighted_price(part)) if not part.empty
                else None
            )

        series[region] = prices
        counts[region] = sizes

    return {
        "months": [str(month) for month in months],
        "series": series,
        "transaksi": counts,
    }


def build_notes(results: list[dict[str, Any]]) -> list[str]:
    """Catatan agar hasil perbandingan tidak disalahartikan."""

    notes = []

    for item in results:
        name = item["kecamatan"]

        if item["transaksi"] == 0:
            notes.append(
                f"{name}: tidak ada transaksi pada filter yang dipilih."
            )
            continue

        if item["transaksi"] < MIN_TRANSACTIONS:
            notes.append(
                f"{name}: hanya {item['transaksi']} transaksi, "
                "sehingga rata-rata harganya kurang stabil."
            )

        if item["peternakan"] < MIN_FARMS:
            notes.append(
                f"{name}: data berasal dari {item['peternakan']} "
                "peternakan, jadi harga mencerminkan satu peternak "
                "dan belum tentu mewakili kecamatan."
            )

        if item["transaksi_asf"]:
            notes.append(
                f"{name}: {item['transaksi_asf']} transaksi terjadi "
                "saat gangguan pasokan akibat wabah ASF, yang dapat "
                "ikut memengaruhi rata-rata harga."
            )

    return notes


def regional_area_comparison(
    df: pd.DataFrame,
    args: Any,
) -> dict[str, Any]:

    filters = {
        "start": args.get("start"),
        "end": args.get("end"),
        "jenis_pembeli": (
            args.get("jenis_pembeli") or args.get("jalur_penjualan")
        ),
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

    regions = [str(region_1), str(region_2)]

    results = [
        summarize_region(
            region,
            data[data["kecamatan"].astype(str) == region],
        )
        for region in regions
    ]

    first, second = results

    comparison = None

    if first["harga_rata_rata"] and second["harga_rata_rata"]:
        gap = first["harga_rata_rata"] - second["harga_rata_rata"]
        lower = min(
            first["harga_rata_rata"],
            second["harga_rata_rata"],
        )

        comparison = {
            "selisih": abs(gap),
            "persen": round(abs(gap) / lower * 100, 1),
            "lebih_tinggi": (
                "Sama" if gap == 0
                else regions[0] if gap > 0
                else regions[1]
            ),
        }

    return {
        "data": results,
        "comparison": comparison,
        "monthly": monthly_price(data, regions),
        "notes": build_notes(results),
        "filtered_buyer": bool(filters["jenis_pembeli"]),
    }

def regional_drilldown(
    df: pd.DataFrame,
    args: Any,
) -> dict[str, Any]:
    """
    Rincian satu kecamatan per peternakan.
    Jika 'bulan' (YYYY-MM) diisi, rincian dibatasi pada bulan tersebut.
    """

    region = args.get("kecamatan")

    if not region:
        return {"data": [], "error": "Kecamatan wajib dipilih."}

    filters = {
        "start": args.get("start"),
        "end": args.get("end"),
        "jenis_pembeli": (
            args.get("jenis_pembeli") or args.get("jalur_penjualan")
        ),
    }

    data = filtered(df, filters)
    data = data[data["kecamatan"].astype(str) == str(region)]

    month = args.get("bulan")

    if month:
        data = data[
            data["tanggal_penjualan"].dt.strftime("%Y-%m") == str(month)
        ]

    rows = []

    for farm, group in data.groupby("id_peternakan"):
        ternak = float(group["jumlah_ternak"].sum())

        rows.append({
            "id_peternakan": str(farm),
            "transaksi": int(len(group)),
            "jumlah_ternak": safe_int(ternak),
            "harga_rata_rata": safe_int(weighted_price(group)),
            "harga_min": safe_int(group["harga_jual_per_kg"].min()),
            "harga_maks": safe_int(group["harga_jual_per_kg"].max()),
            "berat_rata_rata": round(
                float(group["total_berat_kg"].sum()) / ternak, 1
            ) if ternak else 0,
            "total_pendapatan": safe_int(group["total_penjualan"].sum()),
        })

    rows.sort(key=lambda row: row["transaksi"], reverse=True)

    return {
        "kecamatan": str(region),
        "bulan": month or None,
        "data": rows,
    }