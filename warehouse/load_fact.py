from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

DB_PATH = ROOT / "warehouse" / "farmscope.duckdb"
TRANSACTION_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"

def clean_text(value):
    if pd.isna(value):
        return None
    return str(value).strip()


def clean_number(value):
    if pd.isna(value):
        return None
    return float(value)


def clean_integer(value):
    if pd.isna(value):
        return None
    return int(value)


def clean_date(value):
    if pd.isna(value):
        return None

    result = pd.to_datetime(value, dayfirst=True, errors="coerce")

    if pd.isna(result):
        return None

    return result.date()

if not TRANSACTION_PATH.exists():
    raise FileNotFoundError(
        f"Dataset transaksi tidak ditemukan: {TRANSACTION_PATH}"
    )

df = pd.read_csv(TRANSACTION_PATH)

required_columns = [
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
    "faktor_perubahan_harga"
]

missing_columns = [
    col for col in required_columns if col not in df.columns
]

if missing_columns:
    raise ValueError(f"Kolom tidak ditemukan: {missing_columns}")

if df["id_transaksi"].duplicated().any():
    raise ValueError("Ditemukan id_transaksi yang duplikat!")

print(f"Jumlah transaksi yang dibaca: {len(df)}")

conn = duckdb.connect(str(DB_PATH))

dimension_tables = [
    "dim_waktu",
    "dim_peternakan",
    "dim_lokasi",
    "dim_ternak",
    "dim_pembeli"
]

for table in dimension_tables:
    count = conn.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    if count == 0:
        conn.close()
        raise ValueError(f"Tabel {table} masih kosong!")

fact_count = conn.execute(
    "SELECT COUNT(*) FROM fact_transaksi"
).fetchone()[0]

if fact_count > 0:
    conn.close()
    raise ValueError(
        "Fact table sudah berisi data. Loading dibatalkan agar tidak terjadi duplikasi."
    )


dim_waktu = conn.execute("""
    SELECT waktu_key, tanggal
    FROM dim_waktu
""").fetchall()

waktu_map = {
    pd.Timestamp(tanggal).date(): key
    for key, tanggal in dim_waktu
}

dim_peternakan = conn.execute("""
    SELECT peternakan_key, id_peternakan
    FROM dim_peternakan
""").fetchall()

peternakan_map = {
    clean_text(id_peternakan): key
    for key, id_peternakan in dim_peternakan
}

dim_lokasi = conn.execute("""
    SELECT lokasi_key, kabupaten, kecamatan
    FROM dim_lokasi
""").fetchall()

lokasi_map = {
    (clean_text(kabupaten), clean_text(kecamatan)): key
    for key, kabupaten, kecamatan in dim_lokasi
}

dim_ternak = conn.execute("""
    SELECT ternak_key, umur_ternak_bulan,
           jenis_kelamin, ras_ternak, kategori_berat
    FROM dim_ternak
""").fetchall()

ternak_map = {
    (
        clean_number(umur),
        clean_text(jenis_kelamin),
        clean_text(ras),
        clean_text(kategori)
    ): key
    for key, umur, jenis_kelamin, ras, kategori in dim_ternak
}

dim_pembeli = conn.execute("""
    SELECT pembeli_key, jenis_pembeli
    FROM dim_pembeli
""").fetchall()

pembeli_map = {
    clean_text(jenis_pembeli): key
    for key, jenis_pembeli in dim_pembeli
}

fact_records = []
errors = []

for _, row in df.iterrows():

    transaksi_id = clean_text(row["id_transaksi"])

    tanggal = clean_date(row["tanggal_penjualan"])
    id_peternakan = clean_text(row["id_peternakan"])

    kabupaten = clean_text(row["kabupaten"])
    kecamatan = clean_text(row["kecamatan"])

    umur = clean_number(row["umur_ternak(bulan)"])
    jenis_kelamin = clean_text(row["jenis_kelamin"])
    ras = clean_text(row["ras_ternak"])
    kategori = clean_text(row["kategori_berat"])
    jenis_pembeli = clean_text(row["jenis_pembeli"])

    waktu_key = waktu_map.get(tanggal)
    peternakan_key = peternakan_map.get(id_peternakan)
    lokasi_key = lokasi_map.get((kabupaten, kecamatan))
    ternak_key = ternak_map.get(
        (umur, jenis_kelamin, ras, kategori)
    )

    pembeli_key = pembeli_map.get(jenis_pembeli)

    keys = {
        "waktu_key": waktu_key,
        "peternakan_key": peternakan_key,
        "lokasi_key": lokasi_key,
        "ternak_key": ternak_key,
        "pembeli_key": pembeli_key
    }

    missing_keys = [
        name for name, value in keys.items()
        if value is None
    ]

    if missing_keys:
        errors.append({
            "id_transaksi": transaksi_id,
            "missing_keys": missing_keys
        })
        continue

    fact_records.append((
        transaksi_id,
        waktu_key,
        peternakan_key,
        lokasi_key,
        ternak_key,
        pembeli_key,
        clean_integer(row["jumlah_ternak"]),
        clean_number(row["total_berat_kg"]),
        clean_number(row["berat_rata_rata_kg"]),
        clean_number(row["harga_jual_per_kg"]),
        clean_number(row["harga_jual_per_ekor"]),
        clean_number(row["total_penjualan"]),
        clean_text(row["faktor_perubahan_harga"])
    ))

if errors:
    conn.close()

    print("\nLoading dibatalkan!")
    print(f"Jumlah transaksi dengan masalah: {len(errors)}")
    print("\nContoh masalah:")

    for error in errors[:10]:
        print(error)

    raise ValueError(
        "Terdapat transaksi yang tidak cocok dengan tabel dimensi."
    )

print(f"Transaksi lolos pencocokan dimensi: {len(fact_records)}")

insert_sql = """
    INSERT INTO fact_transaksi (
        id_transaksi,
        waktu_key,
        peternakan_key,
        lokasi_key,
        ternak_key,
        pembeli_key,
        jumlah_ternak,
        total_berat_kg,
        berat_rata_rata_kg,
        harga_jual_per_kg,
        harga_jual_per_ekor,
        total_penjualan,
        faktor_perubahan_harga
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

try:
    conn.execute("BEGIN TRANSACTION")

    conn.executemany(insert_sql, fact_records)

    conn.execute("COMMIT")

except Exception:
    conn.execute("ROLLBACK")
    conn.close()
    raise

total_fact = conn.execute(
    "SELECT COUNT(*) FROM fact_transaksi"
).fetchone()[0]

print("FACT LOADING BERHASIL!")
print(f"Total transaksi: {total_fact}")

conn.close()