from pathlib import Path
from typing import Any
import re

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_DATA_PATH = ROOT / "data_transaksi_farmscope_revisi.csv"
ACTIVE_DATA_PATH = ROOT / "data" / "active_dataset.csv"

MONEY_COLUMNS = [
    "harga_per_kg_rp",
    "harga_jual_per_ekor_rp",
    "total_pendapatan_rp",
]

REQUIRED_NUMERIC = [
    "jumlah_babi",
    "berat_rata_rata_kg",
    "umur_rata_rata_bulan",
    *MONEY_COLUMNS,
]

OPTIONAL_NUMERIC = [
    "populasi_babi_kecamatan_ekor",
    "produksi_babi_bulanan_kecamatan_ekor",
]

NUMERIC_COLUMNS = REQUIRED_NUMERIC + OPTIONAL_NUMERIC

TEXT_COLUMNS = [
    "id_transaksi",
    "id_peternak",
    "kabupaten",
    "kecamatan",
    "jalur_penjualan",
    "jenis_pembeli",
    "id_pembeli",
    "jenis_kelamin_dominan",
    "kondisi_tubuh_dominan",
]

OUTPUT_COLUMNS = [
    "id_transaksi",
    "tanggal_jual",
    "id_peternak",
    "kabupaten",
    "kecamatan",
    "jalur_penjualan",
    "jenis_pembeli",
    "id_pembeli",
    *NUMERIC_COLUMNS,
    "jenis_kelamin_dominan",
    "kondisi_tubuh_dominan",
]

ALIASES = {
    "id_peternakan": "id_peternak",
    "berat_kg": "berat_rata_rata_kg",
    "umur_bulan": "umur_rata_rata_bulan",
    "jenis_kelamin": "jenis_kelamin_dominan",
    "kondisi_tubuh": "kondisi_tubuh_dominan",
    "produksi_babi_bulanan_ekor": "produksi_babi_bulanan_kecamatan_ekor",
    "id_toke": "id_pembeli",
}

# Nilai jenis_pembeli di data dipetakan ke tiga jalur penjualan di dashboard.
JALUR_MAP = {
    "toke": "Toke",
    "pedagang": "Pedagang",
    "konsumen": "Konsumen Langsung",
    "konsumen langsung": "Konsumen Langsung",
}


# =========================================================
# PEMBACAAN DATA
# =========================================================

def load_data(path: Path | None = None) -> pd.DataFrame:
    source = path or (ACTIVE_DATA_PATH if ACTIVE_DATA_PATH.exists() else ORIGINAL_DATA_PATH)
    return prepare_data(pd.read_csv(source))


# =========================================================
# UTILITAS PEMBERSIHAN
# =========================================================

def parse_rupiah(value):
    """Mengubah 'Rp 35,500' atau 35500 menjadi float. Mengembalikan None jika kosong."""
    if pd.isna(value):
        return None

    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()

    if re.fullmatch(r"-?\d+(\.\d+)?", text):
        return float(text)

    digits = re.sub(r"\D", "", text)
    return float(digits) if digits else None


def parse_tanggal(series: pd.Series) -> pd.Series:
    """
    Format utama dd/mm/yyyy. Format ISO (yyyy-mm-dd, hasil simpan ulang) juga diterima.
    Setiap format dicoba secara eksplisit tanpa dayfirst, supaya tanggal ISO
    tidak tertukar antara hari dan bulan.
    """
    text = series.astype(str).str.strip()

    result = pd.to_datetime(text, format="%d/%m/%Y", errors="coerce")

    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        result = result.where(result.notna(), pd.to_datetime(text, format=fmt, errors="coerce"))

    return result.astype("datetime64[ns]")


def clean_text(series: pd.Series, fallback: str = "Belum tersedia") -> pd.Series:
    cleaned = series.where(series.notna(), "").astype(str).str.strip()
    return cleaned.replace("", fallback)


# =========================================================
# VALIDASI DAN PERSIAPAN DATA
# =========================================================

def _skip_invalid(result: pd.DataFrame, mask: pd.Series, reason: str, raw: pd.Series | None = None) -> pd.DataFrame:
    """Membuang baris tidak valid dan mencetak isi aslinya ke terminal."""
    if not mask.any():
        return result

    for index in result.index[mask][:20]:
        value = raw.loc[index] if raw is not None else ""
        print(f"[data_service] Baris CSV {index + 2} dilewati ({reason}): {value}")

    print(f"[data_service] Total {int(mask.sum())} baris dilewati ({reason}).")

    return result[~mask].copy()


def prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ValueError("File dataset tidak boleh kosong.")

    result = df.copy().reset_index(drop=True)
    result.columns = [str(column).strip().lower() for column in result.columns]

    for old, new in ALIASES.items():
        if new not in result.columns and old in result.columns:
            result[new] = result[old]

    defaults = {
        "kabupaten": "Kabupaten Toba",
        "jalur_penjualan": None,
        "jenis_pembeli": None,
        "id_pembeli": None,
    }

    for column in OPTIONAL_NUMERIC:
        defaults[column] = None

    for column, value in defaults.items():
        if column not in result.columns:
            result[column] = value

    required = [
        "id_transaksi",
        "tanggal_jual",
        "id_peternak",
        "kecamatan",
        "jenis_kelamin_dominan",
        "kondisi_tubuh_dominan",
        *REQUIRED_NUMERIC,
    ]

    missing = [column for column in required if column not in result.columns]

    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {', '.join(missing)}")

    # Tanggal
    raw_dates = result["tanggal_jual"].astype(str)
    result["tanggal_jual"] = parse_tanggal(result["tanggal_jual"])
    result = _skip_invalid(result, result["tanggal_jual"].isna(), "tanggal tidak valid", raw_dates)

    # Angka
    for column in NUMERIC_COLUMNS:
        if column in MONEY_COLUMNS:
            values = result[column].map(parse_rupiah)
        else:
            values = result[column]

        result[column] = pd.to_numeric(values, errors="coerce")

    for column in REQUIRED_NUMERIC:
        result = _skip_invalid(result, result[column].isna(), f"{column} kosong/tidak valid")

    invalid_values = (result["berat_rata_rata_kg"] <= 0) | (result["harga_per_kg_rp"] <= 0)
    result = _skip_invalid(result, invalid_values, "berat atau harga tidak boleh nol")

    if result.empty:
        raise ValueError("Tidak ada baris dengan data valid di dataset.")

    # Jalur penjualan: pakai kolom jalur jika ada, jika tidak ambil dari jenis_pembeli.
    jalur_csv = clean_text(result["jalur_penjualan"], fallback="")
    jalur_dari_pembeli = (
        clean_text(result["jenis_pembeli"], fallback="")
        .str.lower()
        .map(JALUR_MAP)
    )

    result["jalur_penjualan"] = (
        jalur_csv.where(jalur_csv != "", jalur_dari_pembeli)
        .fillna("Belum tersedia")
    )

    # Teks lainnya
    for column in ("kabupaten", "kecamatan", "id_transaksi", "id_peternak", "jenis_pembeli", "id_pembeli"):
        result[column] = clean_text(result[column])

    for column in ("jenis_kelamin_dominan", "kondisi_tubuh_dominan"):
        result[column] = clean_text(result[column]).str.capitalize()

    for column in ("id_transaksi", "id_peternak", "kecamatan"):
        if (result[column] == "Belum tersedia").any():
            raise ValueError(f"Kolom {column} wajib terisi.")

    if result["id_transaksi"].duplicated().any():
        raise ValueError("id_transaksi wajib unik.")

    return result[OUTPUT_COLUMNS].copy()


def save_active_data(df: pd.DataFrame) -> None:
    ACTIVE_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = ACTIVE_DATA_PATH.with_suffix(".tmp")
    df.to_csv(temporary_path, index=False)
    temporary_path.replace(ACTIVE_DATA_PATH)


# =========================================================
# FILTER DAN KELUARAN
# =========================================================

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