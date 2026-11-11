from pathlib import Path
from typing import Any
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_DATA_PATH = ROOT / "dataset_farmscope_150_transaksi.csv"
ACTIVE_DATA_PATH = ROOT / "data" / "active_dataset.csv"
NUMERIC = ["jumlah_babi", "berat_kg", "umur_bulan", "harga_per_kg_rp",
           "harga_jual_per_ekor_rp", "total_pendapatan_rp",
           "populasi_babi_kecamatan_ekor", "produksi_babi_bulanan_ekor"]
REQUIRED_COLUMNS = [
    "id_transaksi", "tanggal_jual", "id_peternak", "id_toke", "kecamatan",
    *NUMERIC, "jenis_kelamin", "kondisi_tubuh", "kategori_berat",
]


def load_data(path: Path | None = None) -> pd.DataFrame:
    source = path or (ACTIVE_DATA_PATH if ACTIVE_DATA_PATH.exists() else ORIGINAL_DATA_PATH)
    df = pd.read_csv(source)
    return prepare_data(df)


def prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {', '.join(missing)}")
    if df.empty:
        raise ValueError("File dataset tidak boleh kosong.")
    if df["id_transaksi"].isna().any() or df["id_transaksi"].duplicated().any():
        raise ValueError("id_transaksi wajib terisi dan unik.")
    result = df[REQUIRED_COLUMNS].copy()
    result["tanggal_jual"] = pd.to_datetime(result["tanggal_jual"], errors="coerce")
    if result["tanggal_jual"].isna().any():
        raise ValueError("Ada tanggal_jual yang tidak valid.")
    for column in NUMERIC:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    if result[NUMERIC].isna().any().any():
        raise ValueError("Ada nilai numerik kosong atau tidak valid.")
    if (result["berat_kg"] <= 0).any() or (result["harga_per_kg_rp"] <= 0).any():
        raise ValueError("berat_kg dan harga_per_kg_rp harus lebih besar dari nol.")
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
    for column in ("id_peternak", "id_toke", "kategori_berat", "jenis_kelamin", "kondisi_tubuh"):
        value = args.get(column)
        if value:
            result = result[result[column].astype(str) == value]
    return result

def records(df: pd.DataFrame) -> list[dict[str, Any]]:
    result = df.copy()
    if "tanggal_jual" in result:
        result["tanggal_jual"] = result["tanggal_jual"].dt.strftime("%Y-%m-%d")
    return result.where(pd.notna(result), None).to_dict(orient="records")
