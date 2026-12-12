from pathlib import Path
import pandas as pd
import numpy as np
import re

# 1. PATH CONFIGURATION

ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"
REPORT_DIR = ROOT / "data" / "profiling_reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

# 2. HELPER FUNCTIONS

def parse_number(value):
    """
    Membaca angka dengan format Indonesia.
    Contoh:
    72,0       -> 72.0
    Rp40.000   -> 40000
    Rp2.880.000 -> 2880000
    """

    if pd.isna(value):
        return np.nan

    value = str(value).strip()

    if not value:
        return np.nan

    value = re.sub(r"[^0-9,.-]", "", value)

    if not value:
        return np.nan

    if "," in value:
        value = value.replace(".", "")
        value = value.replace(",", ".")

    else:
        value = value.replace(".", "")

    return pd.to_numeric(value, errors="coerce")


def is_date_column(column):
    keywords = ["tanggal", "date", "waktu"]

    return any(
        keyword in column.lower()
        for keyword in keywords
    )


def is_numeric_candidate(column):
    """
    Menghindari kolom ID yang hanya berisi angka.
    """

    keywords = [
        "id",
        "kode",
        "nama",
        "jenis",
        "kategori",
        "kecamatan",
        "kabupaten",
        "ras",
        "faktor"
    ]

    return not any(
        keyword in column.lower()
        for keyword in keywords
    )

# 3. EXTRACT

def extract_data(file_path):

    df = pd.read_csv(file_path)

    print(f"\nMemeriksa: {file_path.name}")
    print(f"Jumlah baris : {len(df)}")
    print(f"Jumlah kolom : {len(df.columns)}")

    return df

# 4. DATA PROFILING

def profile_data(df):

    column_report = []
    category_report = []
    issue_report = []

    # A. Column information

    for column in df.columns:

        series = df[column]

        column_report.append({
            "kolom": column,
            "tipe_data": str(series.dtype),
            "jumlah_data": len(series),
            "missing_value": int(series.isna().sum()),
            "jumlah_unik": int(series.nunique()),
            "contoh_data": str(
                series.dropna().head(3).tolist()
            )
        })

        # Missing value
        if series.isna().any():
            issue_report.append({
                "kolom": column,
                "jenis_masalah": "Missing Value",
                "jumlah_temuan": int(series.isna().sum()),
                "keterangan": "Terdapat nilai kosong"
            })

        # B. Numeric candidate

        if (
            series.dtype == "object"
            and is_numeric_candidate(column)
            and not is_date_column(column)
        ):

            converted = series.apply(parse_number)

            original_filled = series.notna().sum()
            converted_valid = converted.notna().sum()

            failed = original_filled - converted_valid

            if converted_valid > 0:

                issue_report.append({
                    "kolom": column,
                    "jenis_masalah": "Tipe Data Numerik",
                    "jumlah_temuan": int(failed),
                    "keterangan":
                        "Kolom terbaca sebagai teks, "
                        "tetapi memiliki kandidat angka"
                })

                numeric_values = converted.dropna()

                column_report[-1].update({
                    "nilai_minimum": numeric_values.min(),
                    "nilai_maksimum": numeric_values.max(),
                    "nilai_rata_rata": numeric_values.mean(),
                    "nilai_median": numeric_values.median()
                })

        # C. Date candidate

        if is_date_column(column):

            converted_date = pd.to_datetime(
                series,
                dayfirst=True,
                errors="coerce"
            )

            invalid = (
                series.notna()
                & converted_date.isna()
            )

            if invalid.any():
                issue_report.append({
                    "kolom": column,
                    "jenis_masalah": "Format Tanggal",
                    "jumlah_temuan": int(invalid.sum()),
                    "keterangan":
                        "Nilai tanggal tidak berhasil dibaca"
                })

        # D. Category consistency

        if series.dtype == "object":

            values = series.dropna().astype(str)

            normalized = values.str.strip().str.lower()

            variations = (
                pd.DataFrame({
                    "nilai_asli": values,
                    "nilai_normalisasi": normalized
                })
                .groupby("nilai_normalisasi")["nilai_asli"]
                .agg(lambda x: sorted(set(x)))
            )

            for normalized_value, originals in variations.items():

                if len(originals) > 1:
                    category_report.append({
                        "kolom": column,
                        "kategori_normalisasi": normalized_value,
                        "variasi_penulisan": ", ".join(originals),
                        "jumlah_variasi": len(originals)
                    })

    # E. Duplicate rows

    duplicate_rows = df.duplicated().sum()

    if duplicate_rows > 0:
        issue_report.append({
            "kolom": "Seluruh Baris",
            "jenis_masalah": "Duplikasi Baris",
            "jumlah_temuan": int(duplicate_rows),
            "keterangan": "Terdapat baris yang identik"
        })

    # F. Duplicate transaction ID

    id_columns = [
        column for column in df.columns
        if column.lower() in [
            "id_transaksi",
            "transaction_id"
        ]
    ]

    for column in id_columns:

        duplicate_id = df[column].duplicated(
            keep=False
        ) & df[column].notna()

        if duplicate_id.any():
            issue_report.append({
                "kolom": column,
                "jenis_masalah": "ID Duplikat",
                "jumlah_temuan": int(duplicate_id.sum()),
                "keterangan": "ID transaksi tidak unik"
            })

    # G. Negative numeric values

    for column in df.select_dtypes(
        include=["number"]
    ).columns:

        negative = df[column] < 0

        if negative.any():
            issue_report.append({
                "kolom": column,
                "jenis_masalah": "Nilai Negatif",
                "jumlah_temuan": int(negative.sum()),
                "keterangan": "Ditemukan nilai di bawah nol"
            })

    return (
        pd.DataFrame(column_report),
        pd.DataFrame(category_report),
        pd.DataFrame(issue_report)
    )

def save_report(file_name, reports):

    base_name = Path(file_name).stem

    column_report, category_report, issue_report = reports

    column_report.to_csv(
        REPORT_DIR / f"{base_name}_columns.csv",
        index=False
    )

    category_report.to_csv(
        REPORT_DIR / f"{base_name}_categories.csv",
        index=False
    )

    issue_report.to_csv(
        REPORT_DIR / f"{base_name}_issues.csv",
        index=False
    )

    print(f"\nLaporan berhasil disimpan: {base_name}")

def run_profiling():

    files = sorted(RAW_DIR.glob("*.csv"))

    if not files:
        print("Tidak ada file CSV di folder data/raw/")
        return

    for file_path in files:

        try:
            df = extract_data(file_path)

            reports = profile_data(df)

            save_report(file_path.name, reports)

        except Exception as error:
            print(
                f"Gagal memproses {file_path.name}: {error}"
            )

    print("\n========== PROFILING SELESAI ==========")


if __name__ == "__main__":
    run_profiling()