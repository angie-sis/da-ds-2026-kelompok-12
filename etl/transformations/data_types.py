import pandas as pd
import numpy as np
import re


NUMERIC_COLUMNS = [
    "jumlah_ternak",
    "umur_ternak(bulan)",
    "total_berat_kg",
    "berat_rata_rata_kg",
    "harga_jual_per_ekor",
    "total_penjualan",
    "harga_jual_per_kg"
]

def parse_number(value):
    if pd.isna(value):
        return np.nan

    if isinstance(value, (int, float, np.integer, np.floating)):
        return value

    value = str(value).strip()

    if not value:
        return np.nan

    value = re.sub(r"[^0-9,.-]", "", value)

    if not value:
        return np.nan

    if "," in value and "." in value:
        value = value.replace(".", "")
        value = value.replace(",", ".")

    elif "," in value:
        if value.count(",") > 1:
            value = value.replace(",", "")
        else:
            parts = value.split(",")

            if len(parts[1]) == 3:
                value = value.replace(",", "")
            else:
                value = value.replace(",", ".")

    elif "." in value:
        if value.count(".") > 1:
            value = value.replace(".", "")
        else:
            parts = value.split(".")

            if len(parts[1]) == 3:
                value = value.replace(".", "")

    return pd.to_numeric(value, errors="coerce")

def convert_numeric_types(df):

    df = df.copy()

    for column in NUMERIC_COLUMNS:

        if column not in df.columns:
            continue

        original = df[column].notna()

        converted = df[column].apply(parse_number)

        failed = original & converted.isna()

        if failed.any():
            print(
                f"[WARNING] {column}: "
                f"{failed.sum()} nilai gagal dikonversi"
            )

        df[column] = converted

    return df