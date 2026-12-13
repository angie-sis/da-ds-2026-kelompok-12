# MODEL CARD — FARMSCOPE
**Versi 1.0 | Desember 2026**

## 1. Tujuan Model
FarmScope menggunakan model machine learning untuk memprediksi harga jual ternak *Sus scrofa domesticus* per kilogram dalam kondisi ternak hidup (*timbang hosa*). Model dikembangkan sebagai informasi pendukung bagi peternak dalam memperkirakan harga jual berdasarkan karakteristik ternak, informasi transaksi, dan lokasi penjualan.

## 2. Data Latih
Dataset terdiri dari 700 transaksi penjualan ternak dengan target prediksi `harga_jual_per_kg`.

- Data training: 677 transaksi (96,71%).
- Data holdout: 23 transaksi (3,29%).
- Periode training: 1 Januari–30 November 2026.
- Periode holdout: 1–7 Desember 2026.
- Cakupan wilayah: Kabupaten Toba.
- Fitur yang digunakan: jumlah ternak, umur ternak, berat rata-rata, bulan, representasi hari dalam setahun, kabupaten, kecamatan, jenis pembeli, jenis kelamin, dan ras ternak.

Pembagian data dilakukan berdasarkan urutan waktu, sehingga data pada periode Desember digunakan sebagai data holdout.

## 3. Performa Model
Model machine learning yang dipilih untuk digunakan pada dashboard FarmScope adalah **Random Forest Tuned**. Model dipilih karena memperoleh hasil terbaik dibandingkan model machine learning lainnya setelah proses hyperparameter tuning.

Parameter model:
- `n_estimators`: 200
- `max_depth`: 8
- `min_samples_split`: 2
- `min_samples_leaf`: 4
- `max_features`: sqrt

Hasil evaluasi pada data holdout:

| Metrik | Hasil |
|---|---:|
| MAE | Rp733,98/kg |
| RMSE | Rp802,00/kg |
| R² | -1,0253 |

Sebagai pembanding, metode Baseline memperoleh MAE Rp604,65/kg, RMSE Rp662,07/kg, dan R² -0,3802. Dengan demikian, Random Forest Tuned merupakan model machine learning terbaik dalam pengujian, tetapi belum mengungguli Baseline.

## 4. Keterbatasan Model
- Jumlah data masih terbatas, yaitu 700 transaksi.
- Data holdout hanya mencakup 23 transaksi pada periode 1–7 Desember 2026.
- Nilai R² negatif menunjukkan bahwa model belum mampu memberikan prediksi yang lebih baik dibandingkan pendekatan rata-rata harga pada data holdout.
- Model belum dapat menjamin harga transaksi sebenarnya karena harga jual dapat dipengaruhi kondisi pasar dan faktor lain yang belum tercakup dalam dataset.

**Catatan penggunaan:** Hasil prediksi FarmScope merupakan estimasi harga jual per kilogram dan sebaiknya digunakan sebagai informasi pendukung, bukan sebagai penentu harga transaksi secara mutlak.