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
