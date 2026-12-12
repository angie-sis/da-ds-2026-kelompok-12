-- 1. DIMENSI WAKTU
CREATE TABLE IF NOT EXISTS dim_waktu (
    waktu_key INTEGER PRIMARY KEY,
    tanggal DATE UNIQUE,
    hari INTEGER,
    bulan INTEGER,
    nama_bulan VARCHAR,
    kuartal INTEGER,
    tahun INTEGER
);

-- 2. DIMENSI PETERNAKAN
CREATE TABLE IF NOT EXISTS dim_peternakan (
    peternakan_key INTEGER PRIMARY KEY,
    id_peternakan VARCHAR UNIQUE,
    nama_peternakan VARCHAR,
    jumlah_ternak_saat_ini INTEGER,
    skala_peternakan VARCHAR
);

-- 3. DIMENSI LOKASI
CREATE TABLE IF NOT EXISTS dim_lokasi (
    lokasi_key INTEGER PRIMARY KEY,
    kabupaten VARCHAR,
    kecamatan VARCHAR,
    UNIQUE (kabupaten, kecamatan)
);

-- 4. DIMENSI TERNAK
CREATE TABLE IF NOT EXISTS dim_ternak (
    ternak_key INTEGER PRIMARY KEY,
    umur_ternak_bulan DOUBLE,
    jenis_kelamin VARCHAR,
    ras_ternak VARCHAR,
    kategori_berat VARCHAR,
    UNIQUE (
        umur_ternak_bulan,
        jenis_kelamin,
        ras_ternak,
        kategori_berat
    )
);

-- 5. DIMENSI PEMBELI
CREATE TABLE IF NOT EXISTS dim_pembeli (
    pembeli_key INTEGER PRIMARY KEY,
    jenis_pembeli VARCHAR UNIQUE
);

-- 6. FAKTA TRANSAKSI
CREATE TABLE IF NOT EXISTS fact_transaksi (
    id_transaksi VARCHAR PRIMARY KEY,

    waktu_key INTEGER,
    peternakan_key INTEGER,
    lokasi_key INTEGER,
    ternak_key INTEGER,
    pembeli_key INTEGER,

    jumlah_ternak INTEGER,
    total_berat_kg DOUBLE,
    berat_rata_rata_kg DOUBLE,

    harga_jual_per_kg DOUBLE,
    harga_jual_per_ekor DOUBLE,
    total_penjualan DOUBLE,

    faktor_perubahan_harga VARCHAR,

    FOREIGN KEY (waktu_key)
        REFERENCES dim_waktu(waktu_key),

    FOREIGN KEY (peternakan_key)
        REFERENCES dim_peternakan(peternakan_key),

    FOREIGN KEY (lokasi_key)
        REFERENCES dim_lokasi(lokasi_key),

    FOREIGN KEY (ternak_key)
        REFERENCES dim_ternak(ternak_key),

    FOREIGN KEY (pembeli_key)
        REFERENCES dim_pembeli(pembeli_key)
);
