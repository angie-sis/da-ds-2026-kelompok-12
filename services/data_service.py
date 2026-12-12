
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ACTIVE_DATA_PATH = (
    ROOT / "data" / "preprocessed" / "active_dataset.csv"
)

NUMERIC_COLUMNS = [
    "jumlah_ternak",
    "umur_ternak(bulan)",
    "total_berat_kg",
    "berat_rata_rata_kg",
    "harga_jual_per_ekor",
    "total_penjualan",
    "harga_jual_per_kg",
]

REQUIRED_COLUMNS = [
    "id_transaksi",
    "tanggal_penjualan",
    "id_peternakan",
    "kabupaten",
    "kecamatan",
    "jenis_pembeli",
    "jumlah_ternak",
    "umur_ternak(bulan)",
    "jenis_kelamin",
    "ras_ternak",
    "total_berat_kg",
    "berat_rata_rata_kg",
    "kategori_berat",
    "harga_jual_per_ekor",
    "total_penjualan",
    "harga_jual_per_kg",
    "faktor_perubahan_harga",
]


def load_data(path: Path | None = None) -> pd.DataFrame:
    source = path or ACTIVE_DATA_PATH

    if not source.exists():
        raise FileNotFoundError(
            f"Dataset aktif tidak ditemukan: {source}"
        )

    return prepare_data(pd.read_csv(source))

def parse_dates(values: pd.Series) -> pd.Series:
    raw = values.astype("string").str.strip()

    parsed = pd.to_datetime(
        raw,
        format="%Y-%m-%d",
        errors="coerce",
    )

    remaining = parsed.isna()

    if remaining.any():
        parsed.loc[remaining] = pd.to_datetime(
            raw[remaining],
            format="%d/%m/%Y",
            errors="coerce",
        )

    return parsed

def prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ValueError("File dataset tidak boleh kosong.")

    result = df.copy()

    result = result.rename(columns={
        "harga_jual_per_ekor(kg)": "harga_jual_per_ekor",
    })
    
    missing = [
        column for column in REQUIRED_COLUMNS
        if column not in result.columns
    ]

    if missing:
        raise ValueError(
            f"Kolom wajib tidak ditemukan: {', '.join(missing)}"
        )
    result = result[REQUIRED_COLUMNS].copy()
    categorical_columns = [
        "id_transaksi",
        "id_peternakan",
        "kabupaten",
        "kecamatan",
        "jenis_pembeli",
        "jenis_kelamin",
        "ras_ternak",
        "kategori_berat",
        "faktor_perubahan_harga",
    ]

    for column in categorical_columns:
        result[column] = (
            result[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )
    result["tanggal_penjualan"] = parse_dates(
        result["tanggal_penjualan"]
    )

    if result["tanggal_penjualan"].isna().any():
        raise ValueError(
            "Ada tanggal_penjualan yang tidak valid."
        )

    for column in NUMERIC_COLUMNS:
        result[column] = pd.to_numeric(
            result[column],
            errors="coerce",
        )
    if (
        result["id_transaksi"].isna().any()
        or result["id_transaksi"].duplicated().any()
    ):
        raise ValueError(
            "id_transaksi wajib terisi dan unik."
        )

    required_numeric = [
        "jumlah_ternak",
        "total_berat_kg",
        "berat_rata_rata_kg",
        "harga_jual_per_kg",
    ]

    if result[required_numeric].isna().any().any():
        raise ValueError(
            "Ada nilai numerik wajib yang kosong atau tidak valid."
        )

    if (
        (result["jumlah_ternak"] <= 0).any()
        or (result["total_berat_kg"] <= 0).any()
        or (result["berat_rata_rata_kg"] <= 0).any()
        or (result["harga_jual_per_kg"] <= 0).any()
    ):
        raise ValueError(
            "Jumlah ternak, berat, dan harga harus lebih besar dari nol."
        )

    return result


def save_active_data(df: pd.DataFrame) -> None:
    """
    Fungsi ini tidak digunakan untuk menimpa dataset ETL.
    Dataset aktif dikelola melalui pipeline ETL.
    """
    raise NotImplementedError(
        "Dataset aktif dikelola oleh pipeline ETL. "
        "Upload melalui dashboard belum diaktifkan."
    )


def filtered(df: pd.DataFrame, args: Any) -> pd.DataFrame:
    result = df.copy()

    start = pd.to_datetime(
        args.get("start"),
        errors="coerce",
    )

    end = pd.to_datetime(
        args.get("end"),
        errors="coerce",
    )

    if pd.notna(start):
        result = result[
            result["tanggal_penjualan"] >= start
        ]

    if pd.notna(end):
        result = result[
            result["tanggal_penjualan"] <= end
        ]

    filter_columns = [
        "id_peternakan",
        "kabupaten",
        "kecamatan",
        "jenis_pembeli",
        "jenis_kelamin",
        "ras_ternak",
        "kategori_berat",
    ]

    for column in filter_columns:
        value = args.get(column)

        if value:
            result = result[
                result[column].astype("string") == str(value)
            ]

    return result


def records(df: pd.DataFrame) -> list[dict[str, Any]]:
    result = df.copy()

    if "tanggal_penjualan" in result.columns:
        result["tanggal_penjualan"] = (
            result["tanggal_penjualan"]
            .dt.strftime("%Y-%m-%d")
        )

    return (
        result.astype(object)
        .where(pd.notna(result), None)
        .to_dict(orient="records")
    )
