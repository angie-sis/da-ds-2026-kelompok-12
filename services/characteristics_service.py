from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CHARACTERISTICS_DATA_PATH = ROOT / "data" / "characteristics_transactions.csv"
CATEGORIES = ["Kecil", "Sedang", "Besar"]
CHANNELS = ["Toke", "Pedagang", "Konsumen Langsung"]


def parse_characteristics_number(value: Any) -> float | None:
    if pd.isna(value):
        return None
    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip().replace("Rp", "").replace(" ", "")
    if not text:
        return None
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    else:
        parts = text.split(".")
        if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3):
            text = "".join(parts)
    try:
        return float(text)
    except ValueError:
        return None


def normalize_characteristics_channel(value: Any) -> str:
    label = str(value).strip().casefold()
    if label in ("konsumen", "konsumen langsung"):
        return "Konsumen Langsung"
    return label.title()


def _category(value: Any) -> str:
    label = str(value).strip().casefold()
    aliases = {
        "kecil": "Kecil",
        "kurus": "Kecil",
        "sedang": "Sedang",
        "besar": "Besar",
        "gemuk": "Besar",
    }
    return aliases.get(label, "")


def regional_characteristics_comparison(args: Any) -> dict[str, Any]:
    source = pd.read_csv(CHARACTERISTICS_DATA_PATH)
    source["kecamatan"] = source["kecamatan"].fillna("").astype(str).str.strip()
    source["kabupaten"] = source["kabupaten"].fillna("").astype(str).str.strip()
    source["channel"] = source["pembeli"].fillna("").map(normalize_characteristics_channel)
    source["category"] = source["kategori_berat"].fillna("").map(_category)
    source["weight_kg"] = source["berat_rata_rata_kg"].map(parse_characteristics_number)
    source["price_per_kg"] = source["harga_jual_per_kg"].map(parse_characteristics_number)
    missing_category = source["category"].eq("")
    weight_category = pd.cut(
        source["weight_kg"],
        [-float("inf"), 30, 60, float("inf")],
        labels=CATEGORIES,
    ).astype(object)
    source.loc[missing_category, "category"] = weight_category[missing_category]

    regions = sorted(source.loc[source["kecamatan"].ne(""), "kecamatan"].unique().tolist())
    counties = sorted(source.loc[source["kabupaten"].ne(""), "kabupaten"].unique().tolist())
    channels = [channel for channel in CHANNELS if source["channel"].eq(channel).any()]

    region_a = str(args.get("region_a") or "")
    region_b = str(args.get("region_b") or "")
    channel = normalize_characteristics_channel(args.get("sales_channel")) if args.get("sales_channel") else ""
    data = source[source["price_per_kg"].gt(0)].copy()
    if channel:
        data = data[data["channel"] == channel]

    def summarize(region: str, category: str | None = None) -> dict[str, Any]:
        subset = data[data["kecamatan"] == region]
        if category:
            subset = subset[subset["category"] == category]
        if subset.empty:
            return {"average": None, "transactions": 0}
        return {
            "average": round(float(subset["price_per_kg"].mean())),
            "transactions": int(len(subset)),
        }

    region_a_overall = summarize(region_a)
    region_b_overall = summarize(region_b)
    average_a = region_a_overall["average"]
    average_b = region_b_overall["average"]
    if average_a is not None and average_b is not None:
        difference = abs(average_a - average_b)
        percentage = round(difference / average_b * 100, 1) if average_b else None
        higher_region = "Sama" if difference == 0 else region_a if average_a > average_b else region_b
    else:
        difference = None
        percentage = None
        higher_region = "Data tidak tersedia"

    category_comparison = {}
    for category in CATEGORIES:
        a = summarize(region_a, category)
        b = summarize(region_b, category)
        if a["average"] is not None and b["average"] is not None:
            higher = "Sama" if a["average"] == b["average"] else region_a if a["average"] > b["average"] else region_b
        else:
            higher = "Data tidak tersedia"
        category_comparison[category] = {"A": a, "B": b, "higher": higher}

    return {
        "regions": regions,
        "counties": counties,
        "channels": channels,
        "region_a": region_a,
        "region_b": region_b,
        "sales_channel": channel,
        "categories": CATEGORIES,
        "overall": {
            "A": region_a_overall,
            "B": region_b_overall,
            "difference": difference,
            "percentage": percentage,
            "higher": higher_region,
        },
        "category_comparison": category_comparison,
    }
