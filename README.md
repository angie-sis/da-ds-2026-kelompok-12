# FarmScope – Pig Farming Data Intelligence

Dashboard web Flask untuk analisis transaksi, harga, populasi, produksi, kualitas data, dan eksperimen prediksi harga babi lintas kecamatan di Kabupaten Toba.

## Menjalankan lokal

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Buka `http://127.0.0.1:5000` di browser.

Dataset utama berada di `data_transaksi_farmscope_revisi.csv` dan tidak diubah oleh aplikasi. Dataset ini berisi 250 transaksi dari Laguboti, Balige, Silaen, Siborong-borong, dan Porsea, dengan jalur Toke, Pedagang, dan Konsumen Langsung. Dataset baru dapat menggunakan `kecamatan` dan `jalur_penjualan` sebagai dimensi penelitian; aplikasi juga masih dapat membaca kolom lama melalui alias kompatibilitas. Model Random Forest dibuat saat endpoint metrik/prediksi pertama kali dipanggil dan disimpan di `models/price_model.pkl`.

Halaman **Karakteristik Ternak** dan **Jalur Penjualan** menggunakan sumber terpisah `data/characteristics_transactions.csv`. Perhitungan harga hanya memakai harga per kg yang terisi; nilai harga kosong tidak diperkirakan. Kategori `Kurus` dan `Gemuk` dipetakan ke `Kecil` dan `Besar`; kategori berat kosong dikelompokkan dari berat rata-rata aktual dengan batas 30 kg dan 60 kg. Kolom `pembeli` dari CSV digunakan sebagai pilihan jalur penjualan, dengan `Konsumen` dan `Konsumen Langsung` dikelompokkan menjadi `Konsumen Langsung`. Jalur Penjualan menampilkan semua jalur sekaligus; transaksi dan jumlah babi terjual memakai sumbu kiri, sedangkan harga/kg memakai sumbu kanan. Sumber terpisah ini tidak mengganti dataset utama untuk halaman lain.

## Mengganti dataset melalui website

Buka menu **Kualitas Data**, pilih file CSV, lalu klik **Upload & gunakan data**. File harus memiliki seluruh kolom dataset FarmScope, `id_transaksi` harus unik, tanggal harus valid, dan nilai berat serta harga harus lebih besar dari nol. Dataset yang lolos validasi disimpan sebagai `data/active_dataset.csv`; dataset awal tetap tidak berubah. Semua grafik, KPI, tabel, ekspor, dan model berikutnya langsung menggunakan dataset aktif.

Jika upload gagal, data aktif sebelumnya tetap digunakan. Model prediksi lama dihapus otomatis setelah upload berhasil agar dilatih ulang dengan dataset baru.

## Struktur

- `app.py`: Flask routes dan REST API.
- `services/`: pembacaan data, analitik, serta model prediksi.
- `templates/index.html`: satu halaman dashboard dengan navigasi sidebar.
- `static/css/style.css`: gaya responsif.
- `static/js/dashboard.js`: navigasi, filter, grafik, tabel, ekspor, dan formulir prediksi.

## Deployment

Gunakan hosting Python yang menyediakan filesystem untuk dataset dan dependensi. Pasang `requirements.txt`, salin dataset, kemudian jalankan:

```powershell
waitress-serve --listen=0.0.0.0:8000 app:app
```

Jika hosting menggunakan Gunicorn, gunakan `gunicorn app:app`. Jangan gunakan mode `debug` di production; ubah blok `app.run(debug=True)` menjadi `app.run()` bila menjalankan langsung di server.

Model hanya merupakan prototipe eksperimen dengan time-split dan tidak menggunakan ID transaksi, ID peternak, atau ID pembeli sebagai prediktor. Dataset lama yang hanya memiliki satu kecamatan atau belum memiliki `jalur_penjualan` akan menampilkan “Belum tersedia”, bukan membuat data historis baru. Hasil belum cukup untuk menyimpulkan kemampuan generalisasi harga lapangan atau tren jangka panjang.


Golang Backend

cd Backend
go get github.com/gin-gonic/gin
go mod tidy
go run .