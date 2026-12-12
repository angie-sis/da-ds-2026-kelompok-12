SELECT 'dim_waktu' AS tabel, COUNT(*) AS jumlah FROM dim_waktu
UNION ALL
SELECT 'dim_peternakan', COUNT(*) FROM dim_peternakan
UNION ALL
SELECT 'dim_lokasi', COUNT(*) FROM dim_lokasi
UNION ALL
SELECT 'dim_ternak', COUNT(*) FROM dim_ternak
UNION ALL
SELECT 'dim_pembeli', COUNT(*) FROM dim_pembeli
UNION ALL
SELECT 'fact_transaksi', COUNT(*) FROM fact_transaksi;

SELECT
    f.id_transaksi,
    w.tanggal,
    p.nama_peternakan,
    l.kecamatan,
    t.ras_ternak,
    t.kategori_berat,
    b.jenis_pembeli,
    f.jumlah_ternak,
    f.harga_jual_per_kg,
    f.total_penjualan
FROM fact_transaksi f
JOIN dim_waktu w ON f.waktu_key = w.waktu_key
JOIN dim_peternakan p ON f.peternakan_key = p.peternakan_key
JOIN dim_lokasi l ON f.lokasi_key = l.lokasi_key
JOIN dim_ternak t ON f.ternak_key = t.ternak_key
JOIN dim_pembeli b ON f.pembeli_key = b.pembeli_key
LIMIT 10;

SELECT
    COUNT(*) AS total_transaksi,
    SUM(jumlah_ternak) AS total_ternak_terjual,
    SUM(total_berat_kg) AS total_berat,
    SUM(total_penjualan) AS total_pendapatan,
    AVG(harga_jual_per_kg) AS rata_rata_harga_per_kg
FROM fact_transaksi;

SELECT
    l.kecamatan,
    COUNT(f.id_transaksi) AS total_transaksi,
    SUM(f.jumlah_ternak) AS total_ternak_terjual,
    SUM(f.total_penjualan) AS total_pendapatan
FROM fact_transaksi f
JOIN dim_lokasi l
    ON f.lokasi_key = l.lokasi_key
GROUP BY l.kecamatan
ORDER BY total_pendapatan DESC;

SELECT
    t.ras_ternak,
    COUNT(f.id_transaksi) AS total_transaksi,
    ROUND(AVG(f.harga_jual_per_kg), 2) AS rata_rata_harga_per_kg
FROM fact_transaksi f
JOIN dim_ternak t
    ON f.ternak_key = t.ternak_key
GROUP BY t.ras_ternak
ORDER BY rata_rata_harga_per_kg DESC;

SELECT
    p.jenis_pembeli,
    COUNT(f.id_transaksi) AS total_transaksi,
    SUM(f.jumlah_ternak) AS total_ternak_terjual,
    SUM(f.total_penjualan) AS total_pendapatan
FROM fact_transaksi f
JOIN dim_pembeli p
    ON f.pembeli_key = p.pembeli_key
GROUP BY p.jenis_pembeli
ORDER BY total_pendapatan DESC;

SELECT
    w.tahun,
    w.bulan,
    w.nama_bulan,
    COUNT(f.id_transaksi) AS total_transaksi,
    SUM(f.total_penjualan) AS total_pendapatan
FROM fact_transaksi f
JOIN dim_waktu w
    ON f.waktu_key = w.waktu_key
GROUP BY w.tahun, w.bulan, w.nama_bulan
ORDER BY w.tahun, w.bulan;

SELECT
    t.kategori_berat,
    COUNT(f.id_transaksi) AS total_transaksi,
    SUM(f.jumlah_ternak) AS total_ternak_terjual,
    SUM(f.total_berat_kg) AS total_berat,
    ROUND(AVG(f.harga_jual_per_kg), 2) AS rata_rata_harga_per_kg,
    SUM(f.total_penjualan) AS total_pendapatan
FROM fact_transaksi f
JOIN dim_ternak t
    ON f.ternak_key = t.ternak_key
GROUP BY t.kategori_berat
ORDER BY total_berat DESC;

SELECT
    p.id_peternakan,
    p.nama_peternakan,
    COUNT(f.id_transaksi) AS total_transaksi,
    SUM(f.jumlah_ternak) AS total_ternak_terjual,
    SUM(f.total_penjualan) AS total_pendapatan
FROM fact_transaksi f
JOIN dim_peternakan p
    ON f.peternakan_key = p.peternakan_key
GROUP BY p.id_peternakan, p.nama_peternakan
ORDER BY total_transaksi DESC;

SELECT
    COUNT(*) AS total_transaksi,

    SUM(
        CASE
            WHEN ABS(
                total_penjualan -
                (harga_jual_per_kg * total_berat_kg)
            ) > 1
            THEN 1 ELSE 0
        END
    ) AS transaksi_tidak_sesuai_harga_kg,

    SUM(
        CASE
            WHEN ABS(
                total_penjualan -
                (harga_jual_per_ekor * jumlah_ternak)
            ) > 1
            THEN 1 ELSE 0
        END
    ) AS transaksi_tidak_sesuai_harga_ekor,

    ROUND(
        SUM(total_penjualan) /
        NULLIF(SUM(total_berat_kg), 0),
        2
    ) AS rata_rata_harga_tertimbang

FROM fact_transaksi;

SELECT
    MIN(w.tanggal) AS tanggal_transaksi_pertama,
    MAX(w.tanggal) AS tanggal_transaksi_terakhir,
    COUNT(DISTINCT w.tanggal) AS jumlah_hari_transaksi
FROM dim_waktu w
JOIN fact_transaksi f
    ON w.waktu_key = f.waktu_key;


-- QUERY 12: VALIDASI FOREIGN KEY

SELECT
    'dim_waktu' AS nama_dimensi,
    COUNT(*) AS transaksi_tidak_terhubung
FROM fact_transaksi f
LEFT JOIN dim_waktu d
    ON f.waktu_key = d.waktu_key
WHERE d.waktu_key IS NULL

UNION ALL

SELECT
    'dim_peternakan',
    COUNT(*)
FROM fact_transaksi f
LEFT JOIN dim_peternakan d
    ON f.peternakan_key = d.peternakan_key
WHERE d.peternakan_key IS NULL

UNION ALL

SELECT
    'dim_lokasi',
    COUNT(*)
FROM fact_transaksi f
LEFT JOIN dim_lokasi d
    ON f.lokasi_key = d.lokasi_key
WHERE d.lokasi_key IS NULL

UNION ALL

SELECT
    'dim_ternak',
    COUNT(*)
FROM fact_transaksi f
LEFT JOIN dim_ternak d
    ON f.ternak_key = d.ternak_key
WHERE d.ternak_key IS NULL

UNION ALL

SELECT
    'dim_pembeli',
    COUNT(*)
FROM fact_transaksi f
LEFT JOIN dim_pembeli d
    ON f.pembeli_key = d.pembeli_key
WHERE d.pembeli_key IS NULL;

SELECT
    COUNT(*) AS jumlah_id_transaksi_duplikat
FROM (
    SELECT id_transaksi
    FROM fact_transaksi
    GROUP BY id_transaksi
    HAVING COUNT(*) > 1
) AS duplikasi;
