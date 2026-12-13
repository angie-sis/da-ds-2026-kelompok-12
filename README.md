# FarmScope – Pig Farming Data Intelligence

Dashboard FarmScope menggunakan Flask untuk tampilan dan model prediksi Python, serta Gin/Go untuk API analitik, transaksi, upload, dan ekspor di Kabupaten Toba.

## Menjalankan lokal (Windows / PowerShell)

FarmScope memerlukan Python untuk halaman web dan layanan prediksi, serta Go untuk API analitik. Jalankan keduanya di **dua terminal terpisah** dari folder utama project.

### 1. Jalankan halaman web dan layanan prediksi Python

Buka terminal pertama di folder utama project, lalu jalankan:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python app.py
```

Biarkan terminal ini tetap berjalan. Jika PowerShell menolak aktivasi virtual environment, izinkan script hanya untuk terminal saat ini, lalu aktifkan kembali:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 2. Jalankan API Go

Buka terminal PowerShell kedua di folder utama project. Go 1.25.2 atau yang lebih baru diperlukan.

```powershell
go version
Set-Location Backend
go run .
```

Biarkan terminal kedua tetap berjalan. Perintah pertama kali dapat mengunduh dependency Go yang tercantum di `Backend/go.mod`.

### 3. Buka dan periksa aplikasi

- Dashboard: <http://127.0.0.1:5000/>
- Pemeriksaan API Go: <http://127.0.0.1:8080/api/health>

Kedua terminal harus tetap berjalan agar dashboard dan API berfungsi. Flask menyajikan halaman dan menangani prediksi Python; API Go menangani analitik, transaksi, upload, dan ekspor. Untuk menghentikan layanan, tekan **Ctrl+C** pada masing-masing terminal.

Dataset utama berada di `data_transaksi_farmscope_revisi.csv` dan tidak diubah oleh aplikasi. Dataset ini berisi 250 transaksi dari Laguboti, Balige, Silaen, Siborong-borong, dan Porsea, dengan jalur Toke, Pedagang, dan Konsumen Langsung. Dataset baru dapat menggunakan `kecamatan` dan `jalur_penjualan` sebagai dimensi penelitian; aplikasi juga masih dapat membaca kolom lama melalui alias kompatibilitas. Model Random Forest dibuat saat endpoint metrik/prediksi pertama kali dipanggil dan disimpan di `models/price_model.pkl`.

Halaman **Karakteristik Ternak** dan **Jalur Penjualan** menggunakan sumber terpisah `data/characteristics_transactions.csv`. Perhitungan harga hanya memakai harga per kg yang terisi; nilai harga kosong tidak diperkirakan. Kategori `Kurus` dan `Gemuk` dipetakan ke `Kecil` dan `Besar`; kategori berat kosong dikelompokkan dari berat rata-rata aktual dengan batas 30 kg dan 60 kg. Kolom `pembeli` dari CSV digunakan sebagai pilihan jalur penjualan, dengan `Konsumen` dan `Konsumen Langsung` dikelompokkan menjadi `Konsumen Langsung`. Jalur Penjualan menampilkan semua jalur sekaligus; transaksi dan jumlah babi terjual memakai sumbu kiri, sedangkan harga/kg memakai sumbu kanan. Sumber terpisah ini tidak mengganti dataset utama untuk halaman lain.

## Mengganti dataset melalui website

Buka menu **Kualitas Data**, pilih file CSV, lalu klik **Upload & gunakan data**. File harus memiliki seluruh kolom dataset FarmScope, `id_transaksi` harus unik, tanggal harus valid, dan nilai berat serta harga harus lebih besar dari nol. Dataset yang lolos validasi disimpan sebagai `data/active_dataset.csv`; dataset awal tetap tidak berubah. Semua grafik, KPI, tabel, ekspor, dan model berikutnya langsung menggunakan dataset aktif.

Jika upload gagal, data aktif sebelumnya tetap digunakan. Model prediksi lama dihapus otomatis setelah upload berhasil agar dilatih ulang dengan dataset baru.

## Struktur

- `app.py`: halaman Flask dan layanan internal model prediksi Python.
- `Backend/`: API Gin untuk analitik, transaksi, upload dataset, dan ekspor.
- `services/`: pembacaan data serta model prediksi Python.
- `templates/index.html`: shell dashboard; halaman terpisah sebagai partial Jinja di `templates/pages/`.
- `public/static/css/style.css`: entry point stylesheet; aturan dasar, regional, transaksi/kualitas, dan responsive dipisahkan ke file CSS.
- `public/static/js/dashboard.js`: entry point ES module; utilitas bersama ada di `public/static/js/modules/core/`, sedangkan tiap halaman ada di `public/static/js/modules/pages/`.

API Go membaca dataset awal atau `data/active_dataset.csv`. Upload dataset melalui `/api/upload` mengganti dataset aktif dan menghapus model prediksi lama agar model dilatih kembali. Endpoint prediksi diakses melalui Gin, yang meneruskannya ke Flask pada `127.0.0.1:5000`.

Alamat layanan dapat disesuaikan dengan environment variable:

- `FARMSCOPE_API_BASE`: alamat API Gin yang dipakai halaman Flask.
- `FARMSCOPE_API_ADDR`: alamat bind API Gin, default `127.0.0.1:8080`.
- `FARMSCOPE_MODEL_URL`: alamat layanan Flask untuk prediksi, default `http://127.0.0.1:5000`.
- `FARMSCOPE_DATA_DIR`: direktori dataset, default terdeteksi dari lokasi project.
- `FARMSCOPE_WEB_ORIGINS`: origin halaman yang diizinkan CORS, dipisahkan koma. Default menerima `http://127.0.0.1:5000` dan `http://localhost:5000`.

## Deployment

### Vercel (Flask)

- Hubungkan repository ke Vercel dengan root directory di folder utama project. Vercel mendeteksi `app.py` sebagai entrypoint Flask.
- `.python-version` mematok Python 3.13. Vercel memasang dependensi runtime dari `requirements.txt`; dependensi analisis dan pengembangan lokal disimpan di `requirements-dev.txt`.
- Aset web berada di `public/static` agar disajikan Vercel sebagai file statis. Flask lokal menggunakan folder yang sama; saat Vercel berjalan, Flask tidak menangani route aset statis.
- `vercel.json` menyertakan template, dataset aktif, model Random Forest, dan file metrik yang dibaca saat runtime.
- Endpoint ekspor membuat file di memori. Dataset dan model hanya dibaca dari deployment; filesystem Vercel tidak dipakai untuk penyimpanan permanen. Upload dataset tetap dinonaktifkan.
- Deployment ini menjalankan Flask, bukan layanan Go di `Backend/`. Jika suatu saat halaman memakai endpoint yang hanya tersedia di API Go, deploy API Go secara terpisah dan atur alamat API-nya.

Untuk deployment di server sendiri, jalankan Flask dan API Go sebagai dua layanan. Jangan gunakan Flask debug server di production; gunakan WSGI server yang sesuai.

Model hanya merupakan prototipe eksperimen dengan time-split dan tidak menggunakan ID transaksi, ID peternak, atau ID pembeli sebagai prediktor. Dataset lama yang hanya memiliki satu kecamatan atau belum memiliki `jalur_penjualan` akan menampilkan “Belum tersedia”, bukan membuat data historis baru. Hasil belum cukup untuk menyimpulkan kemampuan generalisasi harga lapangan atau tren jangka panjang.