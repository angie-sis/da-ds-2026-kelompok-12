from pathlib import Path
import pandas as pd

from etl.transformations.data_types import convert_numeric_types
from etl.transformations.inconsistent_categories import standardize_categories
from etl.transformations.correct_invalid_data import correct_invalid_data
from etl.transformations.missing_values import detect_missing_values
from etl.transformations.invalid_values import detect_invalid_values
from etl.transformations.duplicate_data import detect_duplicate_data
from etl.transformations.consistency_check import check_weight_consistency
from etl.transformations.outlier_detection import detect_outliers

# KONFIGURASI DATASET

ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = "_Dataset Prediksi Harga Sus Scrofa - data_transaksi (2).csv"

RAW_PATH = ROOT / "data" / "raw" / INPUT_FILE

OUTPUT_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"

REPORT_PATH = ROOT / "data" / "profiling_reports"


# FUNGSI MENYIMPAN LAPORAN
def save_report(data, filename):
    output_file = REPORT_PATH / filename

    data.to_csv(output_file, index=False)

    print(f"[SAVED] {filename} ({len(data)} temuan)")

def main():
    print("FARMSCOPE PREPROCESSING")

    # Buat folder output jika belum tersedia
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.mkdir(parents=True, exist_ok=True)

    # 1. Membaca dataset
    print("\n[1] Membaca dataset raw...")

    if not RAW_PATH.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {RAW_PATH}"
        )

    df = pd.read_csv(RAW_PATH)

    print(f"[INFO] Jumlah baris: {len(df)}")
    print(f"[INFO] Jumlah kolom: {len(df.columns)}")

    # 2. Konversi tipe data
    print("\n[2] Konversi tipe data...")
    df = convert_numeric_types(df)

    # 3. Standardisasi kategori
    print("\n[3] Standardisasi kategori...")
    df = standardize_categories(df)

    # 4. Koreksi kesalahan input
    print("\n[4] Koreksi data...")
    df, correction_log = correct_invalid_data(df)
    save_report(correction_log, "correction_log.csv")

    # 5. Pemeriksaan missing values
    print("\n[5] Pemeriksaan missing values...")
    missing_report = detect_missing_values(df)
    save_report(missing_report, "missing_values_report.csv")

    # 6. Pemeriksaan invalid values
    print("\n[6] Pemeriksaan invalid values...")
    invalid_report = detect_invalid_values(df)
    save_report(invalid_report, "invalid_values_report.csv")

    # 7. Pemeriksaan data duplikat
    print("\n[7] Pemeriksaan duplicate data...")
    duplicate_report = detect_duplicate_data(df)
    save_report(duplicate_report, "duplicate_report.csv")

    # 8. Pemeriksaan konsistensi berat
    print("\n[8] Pemeriksaan konsistensi berat...")
    consistency_report = check_weight_consistency(df)
    save_report(consistency_report, "consistency_report.csv")

    # 9. Deteksi outlier
    print("\n[9] Deteksi outlier...")
    outlier_report = detect_outliers(df)
    save_report(outlier_report, "outlier_report.csv")

    # 10. Menyimpan dataset
    print("\n[10] Menyimpan dataset...")
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"[SAVED] Dataset: {OUTPUT_PATH}")

    # RINGKASAN
    print("PREPROCESSING SUMMARY")

    print(f"Total data       : {len(df)}")
    print(f"Total kolom      : {len(df.columns)}")
    print(f"Data dikoreksi   : {len(correction_log)}")
    print(f"Missing values   : {len(missing_report)}")
    print(f"Invalid values   : {len(invalid_report)}")
    print(f"Duplicate data   : {len(duplicate_report)}")
    print(f"Inconsistency    : {len(consistency_report)}")
    print(f"Outlier findings : {len(outlier_report)}")

    print("\nPreprocessing selesai!")

if __name__ == "__main__":
    main()
