from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_DATA_PATH = ROOT / "data_transaksi_farmscope_revisi.csv"
ACTIVE_DATA_PATH = ROOT / "data" / "active_dataset.csv"

NUMERIC_COLUMNS = [
    "jumlah_babi", "berat_rata_rata_kg", "umur_rata_rata_bulan",
    "harga_per_kg_rp", "harga_jual_per_ekor_rp", "total_pendapatan_rp",
    "populasi_babi_kecamatan_ekor", "produksi_babi_bulanan_kecamatan_ekor",
]
REQUIRED_COLUMNS = [
    "id_transaksi", "tanggal_jual", "id_peternak", "kabupaten", "kecamatan",
    "jalur_penjualan", "jenis_pembeli", "id_pembeli", *NUMERIC_COLUMNS,
    "jenis_kelamin_dominan", "kondisi_tubuh_dominan",
]
ALIASES = {
    "berat_kg": "berat_rata_rata_kg",
    "umur_bulan": "umur_rata_rata_bulan",
    "jenis_kelamin": "jenis_kelamin_dominan",
    "kondisi_tubuh": "kondisi_tubuh_dominan",
    "produksi_babi_bulanan_ekor": "produksi_babi_bulanan_kecamatan_ekor",
    "id_toke": "id_pembeli",
}


def load_data(path: Path | None = None) -> pd.DataFrame:
    source = path or (ACTIVE_DATA_PATH if ACTIVE_DATA_PATH.exists() else ORIGINAL_DATA_PATH)
    return prepare_data(pd.read_csv(source))


def prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ValueError("File dataset tidak boleh kosong.")
    result = df.copy()
    for old, new in ALIASES.items():
        if new not in result.columns and old in result.columns:
            result[new] = result[old]
    if "jalur_penjualan" not in result:
        result["jalur_penjualan"] = pd.NA
    if "jenis_pembeli" not in result:
        result["jenis_pembeli"] = pd.NA
    if "id_pembeli" not in result:
        result["id_pembeli"] = pd.NA
    if "kabupaten" not in result:
        result["kabupaten"] = "Kabupaten Toba"
    missing = [column for column in REQUIRED_COLUMNS if column not in result.columns]
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {', '.join(missing)}")
    result = result[REQUIRED_COLUMNS].copy()
    for column in ("jalur_penjualan", "jenis_pembeli", "id_pembeli", "jenis_kelamin_dominan", "kondisi_tubuh_dominan"):
        result[column] = result[column].fillna("Belum tersedia")
    result["tanggal_jual"] = pd.to_datetime(result["tanggal_jual"], errors="coerce")
    if result["tanggal_jual"].isna().any():
        raise ValueError("Ada tanggal_jual yang tidak valid.")
    for column in NUMERIC_COLUMNS:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    required_numeric = ["jumlah_babi", "berat_rata_rata_kg", "umur_rata_rata_bulan", "harga_per_kg_rp", "harga_jual_per_ekor_rp", "total_pendapatan_rp"]
    if result[required_numeric].isna().any().any():
        raise ValueError("Ada nilai numerik transaksi kosong atau tidak valid.")
    if result["id_transaksi"].isna().any() or result["id_transaksi"].duplicated().any():
        raise ValueError("id_transaksi wajib terisi dan unik.")
    if (result["berat_rata_rata_kg"] <= 0).any() or (result["harga_per_kg_rp"] <= 0).any():
        raise ValueError("Berat dan harga per kg harus lebih besar dari nol.")
    return result


def save_active_data(df: pd.DataFrame) -> None:
    ACTIVE_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = ACTIVE_DATA_PATH.with_suffix(".tmp")
    df.to_csv(temporary_path, index=False)
    temporary_path.replace(ACTIVE_DATA_PATH)


def filtered(df: pd.DataFrame, args: Any) -> pd.DataFrame:
    result = df.copy()
    start = pd.to_datetime(args.get("start"), errors="coerce")
    end = pd.to_datetime(args.get("end"), errors="coerce")
    if pd.notna(start):
        result = result[result["tanggal_jual"] >= start]
    if pd.notna(end):
        result = result[result["tanggal_jual"] <= end]
    for column in ("kecamatan", "jalur_penjualan", "jenis_kelamin_dominan", "kondisi_tubuh_dominan", "id_peternak"):
        value = args.get(column)
        if value:
            result = result[result[column].fillna("").astype(str) == value]
    return result


def records(df: pd.DataFrame) -> list[dict[str, Any]]:
    result = df.copy()
    if "tanggal_jual" in result:
        result["tanggal_jual"] = result["tanggal_jual"].dt.strftime("%Y-%m-%d")
    return result.where(pd.notna(result), None).to_dict(orient="records")
