from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

DB_PATH = ROOT / "warehouse" / "farmscope.duckdb"
TRANSACTION_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"
MASTER_PATH = ROOT / "warehouse" / "master_peternakan.csv"


def clean_records(df):
    """Mengubah nilai kosong menjadi None untuk DuckDB."""
    return df.astype(object).where(pd.notna(df), None)


def main():
    if not TRANSACTION_PATH.exists():
        raise FileNotFoundError(f"Dataset transaksi tidak ditemukan: {TRANSACTION_PATH}")

    if not MASTER_PATH.exists():
        raise FileNotFoundError(f"Data master tidak ditemukan: {MASTER_PATH}")

    transaksi = pd.read_csv(TRANSACTION_PATH)
    master = pd.read_csv(MASTER_PATH)

    if transaksi["id_transaksi"].duplicated().any():
        raise ValueError("Ditemukan id_transaksi duplikat.")

    unknown_ids = set(transaksi["id_peternakan"].dropna()) - set(master["id_peternakan"])
    if unknown_ids:
        raise ValueError(f"ID peternakan tidak ditemukan di master: {unknown_ids}")

    conn = duckdb.connect(str(DB_PATH))

    try:
        tables = [
            "dim_waktu",
            "dim_peternakan",
            "dim_lokasi",
            "dim_ternak",
            "dim_pembeli",
        ]

        existing = {
            table: conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            for table in tables
        }

        if any(existing.values()):
            raise RuntimeError(
                "Tabel dimensi sudah berisi data. "
                "Proses dihentikan agar tidak terjadi duplikasi."
            )

        tanggal = pd.to_datetime(
            transaksi["tanggal_penjualan"],
            dayfirst=True,
            errors="coerce"
        )

        if tanggal.isna().any():
            raise ValueError("Ada tanggal transaksi yang tidak valid.")

        waktu = pd.DataFrame({"tanggal": tanggal.dt.date}).drop_duplicates()
        waktu = waktu.sort_values("tanggal").reset_index(drop=True)
        waktu["waktu_key"] = waktu["tanggal"].apply(
            lambda x: int(x.strftime("%Y%m%d"))
        )
        waktu["hari"] = waktu["tanggal"].apply(lambda x: x.day)
        waktu["bulan"] = waktu["tanggal"].apply(lambda x: x.month)
        waktu["nama_bulan"] = waktu["tanggal"].apply(
            lambda x: x.strftime("%B")
        )
        waktu["kuartal"] = waktu["tanggal"].apply(
            lambda x: (x.month - 1) // 3 + 1
        )
        waktu["tahun"] = waktu["tanggal"].apply(lambda x: x.year)

        conn.executemany(
            """
            INSERT INTO dim_waktu
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            waktu[
                [
                    "waktu_key", "tanggal", "hari", "bulan",
                    "nama_bulan", "kuartal", "tahun"
                ]
            ].itertuples(index=False, name=None)
        )

        peternakan = master[
            [
                "id_peternakan",
                "nama_peternakan",
                "jumlah_ternak",
                "skala_peternakan"
            ]
        ].drop_duplicates("id_peternakan").copy()

        peternakan = peternakan.sort_values(
            "id_peternakan"
        ).reset_index(drop=True)

        peternakan.insert(
            0, "peternakan_key", range(1, len(peternakan) + 1)
        )

        conn.executemany(
            "INSERT INTO dim_peternakan VALUES (?, ?, ?, ?, ?)",
            clean_records(peternakan).itertuples(index=False, name=None)
        )

        lokasi = (
            transaksi[["kabupaten", "kecamatan"]]
            .drop_duplicates()
            .sort_values(["kabupaten", "kecamatan"])
            .reset_index(drop=True)
        )

        lokasi.insert(0, "lokasi_key", range(1, len(lokasi) + 1))

        conn.executemany(
            "INSERT INTO dim_lokasi VALUES (?, ?, ?)",
            clean_records(lokasi).itertuples(index=False, name=None)
        )

        ternak_columns = [
            "umur_ternak(bulan)",
            "jenis_kelamin",
            "ras_ternak",
            "kategori_berat"
        ]

        ternak = (
            transaksi[ternak_columns]
            .drop_duplicates()
            .sort_values(ternak_columns, na_position="last")
            .reset_index(drop=True)
        )

        ternak.insert(0, "ternak_key", range(1, len(ternak) + 1))
        ternak = ternak.rename(
            columns={"umur_ternak(bulan)": "umur_ternak_bulan"}
        )

        conn.executemany(
            "INSERT INTO dim_ternak VALUES (?, ?, ?, ?, ?)",
            clean_records(ternak).itertuples(index=False, name=None)
        )

        # ----------------------------------
        # 5. DIMENSI PEMBELI
        # ----------------------------------
        pembeli = (
            transaksi[["jenis_pembeli"]]
            .drop_duplicates()
            .sort_values("jenis_pembeli", na_position="last")
            .reset_index(drop=True)
        )

        pembeli.insert(0, "pembeli_key", range(1, len(pembeli) + 1))

        conn.executemany(
            "INSERT INTO dim_pembeli VALUES (?, ?)",
            clean_records(pembeli).itertuples(index=False, name=None)
        )

        print("\nDimension loading berhasil!")

        for table in tables:
            total = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            print(f"{table}: {total} baris")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
