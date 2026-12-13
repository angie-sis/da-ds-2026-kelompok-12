# MODEL CARD — FARMSCOPE
**Versi 1.0 | Desember 2026**

## 1. Tujuan Model
FarmScope menyajikan estimasi harga jual ternak *Sus scrofa domesticus* per kilogram dalam kondisi ternak hidup (*timbang hosa*). Halaman prediksi menerima karakteristik ternak dan rencana penjualan, lalu membandingkan estimasi Random Forest dengan rata-rata harga historis.

## 2. Data Evaluasi
Eksperimen machine learning menggunakan 700 transaksi dengan target `harga_jual_per_kg`.

- Data training: 677 transaksi (96,71%).
- Data holdout: 23 transaksi (3,29%).
- Periode training: 1 Januari–30 November 2026.
- Periode holdout: 1–7 Desember 2026.
- Cakupan wilayah: Kabupaten Toba dan Kabupaten Tapanuli Utara.
- Fitur Random Forest: jumlah ternak, umur ternak, berat rata-rata, bulan, representasi hari dalam setahun, kabupaten, kecamatan, jenis pembeli, jenis kelamin, dan ras ternak.

Pembagian data dilakukan berdasarkan urutan waktu, sehingga data pada periode Desember digunakan sebagai data holdout.

## 3. Performa Model
Halaman prediksi menampilkan dua angka:
- **Random Forest Tuned** menghasilkan estimasi khusus berdasarkan karakteristik yang diinput pengguna.
- **Baseline rata-rata historis** dihitung dari semua transaksi yang tersedia dan tidak membedakan karakteristik.

Keduanya ditampilkan sebagai pembanding; Random Forest belum terbukti lebih akurat dari baseline pada holdout.

Parameter Random Forest Tuned:
- `n_estimators`: 200
- `max_depth`: 8
- `min_samples_split`: 2
- `min_samples_leaf`: 4
- `max_features`: sqrt

Hasil Random Forest Tuned pada data holdout:

| Metrik | Hasil |
|---|---:|
| MAE | Rp733,98/kg |
| RMSE | Rp802,00/kg |
| R² | -1,0253 |

Baseline memperoleh MAE Rp604,65/kg, RMSE Rp662,07/kg, dan R² -0,3802; Random Forest Tuned memperoleh MAE Rp733,98/kg, RMSE Rp802,00/kg, dan R² -1,0253. Baseline dipakai untuk estimasi saat ini karena memberikan MAE lebih rendah pada holdout.

Baseline holdout menghitung rata-rata harga dari data training tanpa membedakan karakteristik ternak, pembeli, atau lokasi. Baseline yang ditampilkan sebagai pembanding pada halaman prediksi menggunakan rata-rata semua transaksi historis yang tersedia.

## 4. Keterbatasan Model
- Jumlah data masih terbatas, yaitu 700 transaksi.
- Data holdout hanya mencakup 23 transaksi pada periode 1–7 Desember 2026.
- Holdout hanya mencakup satu minggu, sehingga hasil belum membuktikan performa jangka panjang.
- Nilai R² negatif menunjukkan prediksi belum menjelaskan variasi harga dengan baik.
- Baseline menghasilkan angka konstan dan tidak menggunakan karakteristik ternak atau lokasi.
- Model belum dapat menjamin harga transaksi sebenarnya karena harga jual dapat dipengaruhi kondisi pasar dan faktor lain yang belum tercakup dalam dataset.

**Catatan penggunaan:** Hasil prediksi FarmScope merupakan estimasi harga jual per kilogram dan sebaiknya digunakan sebagai informasi pendukung, bukan sebagai penentu harga transaksi secara mutlak.