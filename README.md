# FarmScope – Pig Farming Data Intelligence

Dashboard web Flask untuk analisis transaksi, harga, populasi, produksi, kualitas data, dan eksperimen prediksi harga babi di Kecamatan Silaen.

## Menjalankan lokal

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Buka `http://127.0.0.1:5000` di browser.

Dataset utama berada di `dataset_farmscope_150_transaksi.csv` dan tidak diubah oleh aplikasi. Model Random Forest dibuat saat endpoint metrik/prediksi pertama kali dipanggil dan disimpan di `models/price_model.pkl`.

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

Model hanya merupakan prototipe eksperimen dengan time-split. Dataset 150 transaksi selama 10 bulan belum cukup untuk menyimpulkan kemampuan generalisasi harga lapangan atau tren jangka panjang.
