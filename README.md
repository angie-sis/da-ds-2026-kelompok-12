# FarmScope – Pig Farming Data Intelligence

**FarmScope** merupakan aplikasi berbasis web yang dikembangkan untuk mendukung analisis data transaksi peternakan dan prediksi harga jual ternak babi hidup (*timbang hosa*) di Kabupaten Toba, Sumatera Utara.

Proyek ini menggabungkan pendekatan **Data Analytics dan Data Science** melalui tahapan pengumpulan dan pengolahan data, Exploratory Data Analysis (EDA), visualisasi, pengembangan model machine learning, evaluasi, hingga integrasi model ke dalam aplikasi web.

FarmScope dirancang untuk membantu pengguna memahami karakteristik transaksi peternakan serta memperoleh estimasi harga jual ternak per kilogram berdasarkan karakteristik ternak dan informasi transaksi.

---

## Daftar Isi

- [Latar Belakang](#latar-belakang)
- [Tujuan Proyek](#tujuan-proyek)
- [Fitur Utama](#fitur-utama)
- [Dataset](#dataset)
- [Metodologi](#metodologi)
- [Teknologi yang Digunakan](#teknologi-yang-digunakan)
- [Pengembangan Model](#pengembangan-model)
- [Hasil Evaluasi](#hasil-evaluasi-model)
- [Arsitektur Sistem](#arsitektur-sistem)
- [Menjalankan Aplikasi](#menjalankan-aplikasi-secara-lokal)
- [Mengganti Dataset](#mengganti-dataset)
- [Keterbatasan](#keterbatasan)
- [Tim Pengembang](#tim-pengembang)

---

## Latar Belakang

Data transaksi peternakan menyimpan informasi mengenai jumlah ternak, berat badan, umur, ras, jenis pembeli, serta harga jual yang disepakati antara peternak dan pembeli. Informasi tersebut dapat dimanfaatkan untuk memahami pola transaksi dan karakteristik harga jual ternak.

Namun, data transaksi perlu melalui proses pengolahan dan analisis sebelum dapat digunakan untuk menghasilkan informasi yang bermanfaat. Oleh karena itu, FarmScope dikembangkan sebagai aplikasi yang mengintegrasikan pengolahan data, visualisasi analitik, dan pemodelan machine learning dalam satu sistem.

Fokus utama proyek ini adalah memprediksi harga jual ternak hidup per kilogram berdasarkan transaksi *timbang hosa*, yaitu penjualan ternak dalam kondisi masih hidup berdasarkan berat timbangannya.

## Tujuan Proyek

1. Mengolah dan mempersiapkan data transaksi peternakan agar memiliki kualitas yang sesuai untuk analisis.
2. Mengidentifikasi pola, distribusi, dan hubungan antarvariabel melalui Exploratory Data Analysis.
3. Menyajikan informasi transaksi peternakan dalam bentuk dashboard dan visualisasi.
4. Mengembangkan model machine learning untuk memperkirakan harga jual ternak per kilogram.
5. Mengintegrasikan model prediksi ke dalam aplikasi web FarmScope.
6. Menyediakan informasi analitik yang dapat membantu pengguna memahami karakteristik transaksi peternakan.

## Fitur Utama

### 1. Dashboard Analitik

Menyajikan ringkasan informasi transaksi peternakan melalui KPI, grafik, tabel, dan visualisasi data.

### 2. Analisis Karakteristik Ternak

Menyediakan informasi mengenai karakteristik ternak berdasarkan data transaksi, seperti umur, berat badan, jenis kelamin, ras, dan kategori berat.

### 3. Analisis Jalur Penjualan

Menyajikan informasi transaksi berdasarkan jalur penjualan, seperti Toke, Pedagang, dan Konsumen Langsung, sesuai ketersediaan data.

### 4. Kualitas Data

Menyediakan informasi mengenai kualitas dataset dan mendukung proses penggantian dataset melalui fitur upload dengan validasi data.

### 5. Prediksi Harga Jual

Memungkinkan pengguna memasukkan karakteristik ternak dan informasi transaksi untuk memperoleh estimasi harga jual per kilogram menggunakan model Random Forest Tuned.

### 6. Pengelolaan dan Ekspor Data

Mendukung pengelolaan data transaksi melalui API serta penyediaan fitur ekspor data sesuai fungsi yang tersedia pada aplikasi.

## Dataset

Dataset yang digunakan dalam proses penelitian merupakan data transaksi peternakan yang telah melalui tahapan pemeriksaan dan preprocessing.

| Keterangan           | Informasi                                   |
| -------------------- | ------------------------------------------- |
| Jumlah data          | 700 transaksi                               |
| Periode data         | 1 Januari–7 Desember 2026                   |
| Wilayah penelitian   | Kabupaten Toba, Sumatera Utara              |
| Objek penelitian     | Ternak babi hidup (*Sus scrofa domesticus*) |
| Jenis transaksi      | Penjualan ternak hidup (*timbang hosa*)     |
| Target prediksi      | Harga jual per kilogram                     |
| Format dataset aktif | CSV                                         |

### Variabel Dataset

Dataset aktif memiliki 17 kolom, yaitu:

- `id_transaksi`
- `tanggal_penjualan`
- `id_peternakan`
- `kabupaten`
- `kecamatan`
- `jenis_pembeli`
- `jumlah_ternak`
- `umur_ternak(bulan)`
- `jenis_kelamin`
- `ras_ternak`
- `total_berat_kg`
- `berat_rata_rata_kg`
- `kategori_berat`
- `harga_jual_per_ekor`
- `total_penjualan`
- `harga_jual_per_kg`
- `faktor_perubahan_harga`

Target yang digunakan dalam pemodelan adalah `harga_jual_per_kg`, yaitu harga transaksi sebenarnya yang disepakati oleh peternak dan pembeli per kilogram berat ternak hidup.

## Metodologi

Pengembangan FarmScope melibatkan tahapan Data Analytics dan Data Science.

### 1. Data Analytics

Tahapan analisis data meliputi:

- **Data Acquisition:** Mengumpulkan dan mengintegrasikan data transaksi peternakan.
- **Data Preprocessing:** Melakukan pemeriksaan data, penanganan nilai kosong, duplikasi, ketidaksesuaian format, dan validasi nilai.
- **Exploratory Data Analysis (EDA):** Mengidentifikasi distribusi, pola, karakteristik, serta hubungan antarvariabel.
- **Data Visualization:** Menyajikan hasil analisis melalui grafik dan dashboard.
- **Data Documentation:** Mendokumentasikan proses pengolahan dan hasil analisis.

### 2. Data Science

Tahapan pengembangan model meliputi:

- **Feature Engineering:** Menyiapkan variabel yang relevan untuk pemodelan, termasuk fitur waktu.
- **Data Splitting:** Membagi dataset berdasarkan urutan waktu untuk menghindari penggunaan data masa depan dalam pelatihan.
- **Model Development:** Mengembangkan dan membandingkan beberapa algoritma regresi.
- **Hyperparameter Tuning:** Melakukan pencarian kombinasi parameter untuk meningkatkan performa model.
- **Model Evaluation:** Mengevaluasi model menggunakan MAE, RMSE, dan R².
- **Model Integration:** Mengintegrasikan model terpilih ke dalam aplikasi FarmScope.

## Teknologi yang Digunakan

| Komponen           | Teknologi             | Kegunaan                                    |
| ------------------ | --------------------- | ------------------------------------------- |
| Bahasa pemrograman | Python                | Pengolahan data dan pengembangan model      |
| Data processing    | Pandas, NumPy         | Preprocessing dan manipulasi data           |
| Machine Learning   | Scikit-learn, XGBoost | Pengembangan dan evaluasi model             |
| Model storage      | Joblib                | Penyimpanan dan pemuatan model              |
| Web framework      | Flask                 | Dashboard dan layanan prediksi Python       |
| Backend API        | Go, Gin               | API analitik, transaksi, upload, dan ekspor |
| Frontend           | HTML, CSS, JavaScript | Antarmuka dashboard                         |
| Template engine    | Jinja2                | Penyajian halaman web                       |
| Data storage       | CSV                   | Penyimpanan dataset                         |
| Version control    | Git, GitHub           | Pengelolaan kode dan kolaborasi tim         |

## Pengembangan Model

Pengembangan model dilakukan dengan membandingkan beberapa algoritma regresi untuk memprediksi harga jual ternak per kilogram.

Algoritma yang diuji:

1. Baseline (rata-rata target data latih).
2. Linear Regression.
3. Random Forest Default.
4. XGBoost Default.
5. Random Forest Tuned.
6. XGBoost Tuned.

### Model Terpilih

Model yang digunakan dalam aplikasi adalah **Random Forest Tuned**.

Parameter model:

| Parameter           | Nilai |
| ------------------- | ----: |
| `n_estimators`      |   200 |
| `max_depth`         |     8 |
| `min_samples_split` |     2 |
| `min_samples_leaf`  |     4 |
| `max_features`      |  sqrt |

Model disimpan menggunakan Joblib dan dimuat kembali oleh layanan prediksi Python ketika aplikasi dijalankan.

## Hasil Evaluasi Model

Evaluasi menggunakan pembagian data berbasis waktu (*time-based split*).

| Pembagian  | Jumlah Data | Periode                    |
| ---------- | ----------: | -------------------------- |
| Data latih |         677 | 1 Januari–30 November 2026 |
| Data uji   |          23 | 1–7 Desember 2026          |
| Total      |         700 | 1 Januari–7 Desember 2026  |

### Performa Random Forest Tuned

| Metrik |       Hasil |
| ------ | ----------: |
| MAE    | Rp733,98/kg |
| RMSE   | Rp802,00/kg |
| R²     |     -1,0253 |

### Perbandingan dengan Baseline

| Metrik | Baseline | Random Forest Tuned |
| ------ | -------: | ------------------: |
| MAE    | Rp604,65 |            Rp733,98 |
| RMSE   | Rp662,07 |            Rp802,00 |

Hasil evaluasi menunjukkan bahwa Random Forest Tuned memberikan performa terbaik di antara kandidat model machine learning yang diuji. Namun, model tersebut belum mampu mengungguli baseline berdasarkan nilai MAE dan RMSE.

Nilai R² yang negatif juga menunjukkan bahwa model belum mampu menjelaskan variasi harga pada data uji dengan baik. Oleh karena itu, model masih memerlukan pengembangan lebih lanjut dan hasil prediksi perlu digunakan sebagai estimasi awal, bukan sebagai harga transaksi yang pasti.

## Arsitektur Sistem

FarmScope menggunakan dua komponen backend yang saling terintegrasi:

- **Flask/Python:** Menyajikan halaman web dan menangani layanan prediksi machine learning.
- **Gin/Go:** Menangani API analitik, transaksi, upload dataset, dan ekspor data.

Alur kerja sistem:

1. Data transaksi diproses melalui tahapan ETL menggunakan Python dan Pandas.
2. Dataset hasil preprocessing disimpan dalam format CSV.
3. API Gin membaca dataset utama atau dataset aktif untuk kebutuhan analitik dan pengelolaan transaksi.
4. Flask menyajikan antarmuka dashboard melalui HTML, CSS, JavaScript, dan Jinja2.
5. Ketika pengguna melakukan prediksi, permintaan diteruskan melalui Gin ke layanan Flask.
6. Layanan Flask memproses masukan menggunakan model Random Forest Tuned.
7. Hasil prediksi harga jual per kilogram dikembalikan dan ditampilkan pada aplikasi.

### Rancangan Star Schema

Dalam perancangan data analitik, digunakan pendekatan Star Schema dengan satu tabel fakta dan lima tabel dimensi:

- `fact_transaksi`
- `dim_waktu`
- `dim_lokasi`
- `dim_peternakan`
- `dim_ternak`
- `dim_pembeli`

Grain tabel fakta adalah satu baris untuk satu transaksi. Star Schema digunakan sebagai rancangan konseptual untuk menggambarkan hubungan data analitik, bukan pernyataan bahwa seluruh tabel dimensi dan fakta telah diimplementasikan sebagai tabel database fisik.

## Menjalankan Aplikasi Secara Lokal

FarmScope dijalankan menggunakan dua layanan yang berjalan secara bersamaan, yaitu Flask/Python dan Gin/Go.

### Persyaratan

- Python sesuai versi yang didukung proyek.
- Go 1.25.2 atau lebih baru.
- Git.
- Seluruh dependensi Python dan Go yang diperlukan.

### 1. Clone Repository

```powershell
git clone <URL_REPOSITORY>
cd FarmScope
```

### 2. Jalankan Flask dan Layanan Prediksi Python

Buka terminal PowerShell pertama pada direktori utama proyek.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Jika PowerShell menolak aktivasi virtual environment:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Biarkan terminal pertama tetap berjalan.

### 3. Jalankan API Gin/Go

Buka terminal PowerShell kedua pada direktori utama proyek.

```powershell
go version
Set-Location Backend
go run .
```

Biarkan terminal kedua tetap berjalan.

### 4. Akses Aplikasi

- Dashboard FarmScope: [http://127.0.0.1:5000/](http://127.0.0.1:5000/)
- Pemeriksaan API: [http://127.0.0.1:8080/api/health](http://127.0.0.1:8080/api/health)

Kedua layanan harus tetap berjalan agar seluruh fungsi aplikasi dapat digunakan.

Untuk menghentikan layanan, tekan `Ctrl+C` pada masing-masing terminal.

## Mengganti Dataset

FarmScope menyediakan fitur penggantian dataset melalui halaman **Kualitas Data**.

Langkah penggunaan:

1. Buka menu Kualitas Data.
2. Pilih file dataset dalam format CSV.
3. Klik tombol **Upload & gunakan data**.
4. Sistem melakukan validasi terhadap struktur dan isi dataset.
5. Jika validasi berhasil, dataset disimpan sebagai `data/active_dataset.csv`.

Beberapa ketentuan validasi:

- Dataset harus memiliki seluruh kolom yang dipersyaratkan.
- `id_transaksi` harus unik.
- Tanggal transaksi harus valid.
- Nilai berat dan harga harus lebih besar dari nol.

Dataset awal tidak diubah ketika proses upload berhasil. Dataset aktif digunakan oleh API untuk kebutuhan analitik, sedangkan model prediksi lama dihapus agar proses pelatihan berikutnya dapat menggunakan dataset baru.

Jika proses upload gagal, dataset aktif sebelumnya tetap digunakan.

## Keterbatasan

Beberapa keterbatasan proyek FarmScope meliputi:

1. Dataset penelitian masih terbatas pada transaksi peternakan.
2. Jumlah data uji masih relatif kecil, yaitu 23 transaksi.
3. Performa model Random Forest Tuned belum mengungguli baseline.
4. Hasil prediksi merupakan estimasi awal dan tidak menjamin kesesuaian dengan harga transaksi aktual.
5. Model belum dapat disimpulkan mampu melakukan generalisasi terhadap wilayah lain atau menggambarkan tren harga jangka panjang.

Pengembangan selanjutnya dapat difokuskan pada penambahan data transaksi, peningkatan kualitas fitur, pengujian dengan data yang lebih beragam, serta penyempurnaan model prediksi.

## Tim Pengembang

| Nama                          | Peran                       |
| ----------------------------- | --------------------------- |
| Rosseva Aprilia Tamba         | Project Manager             |
| Andrey Silalahi               | ML Engineer                 |
| Angie Solitao Sitorus         | App/Deployment Enginnerr    |
| Gracesya Angelina Simanjuntak | Data Analyst                |
| Rima Mutiara Gultom           | Data Engineer               |

---

**FarmScope – Pig Farming Data Intelligence**

*Integrating Data Analytics and Data Science for Pig Farming Transaction Analysis and Price Prediction.*
