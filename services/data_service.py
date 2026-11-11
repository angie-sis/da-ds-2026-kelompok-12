from pathlib import Path
from typing import Any
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "dataset_farmscope_150_transaksi.csv"
NUMERIC = ["jumlah_babi", "berat_kg", "umur_bulan", "harga_per_kg_rp",
           "harga_jual_per_ekor_rp", "total_pendapatan_rp",
           "populasi_babi_kecamatan_ekor", "produksi_babi_bulanan_ekor"]

def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH)
    df["tanggal_jual"] = pd.to_datetime(df["tanggal_jual"], errors="coerce")
    for column in NUMERIC:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    return df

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
