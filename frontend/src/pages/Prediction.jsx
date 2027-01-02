export default function Prediction() {
  return (

<section id="prediction" className="page">
    <div className="intro">
        <small className="eyebrow">PREDIKSI HARGA</small>
        <h2>Estimasi harga berdasarkan karakteristik</h2>
        <p>
            Pilih karakteristik ternak dan rencana penjualan. Grafik membandingkan
            estimasi Random Forest dengan rata-rata harga historis.
        </p>
    </div>

    <div className="two">
        <article className="card">
            <h3>Input karakteristik</h3>
            <form id="predictForm" className="form-grid">
                <label>
                    Tanggal penjualan
                    <input
                        name="tanggal_penjualan"
                        id="predictionDate"
                        type="date"
                        required
                     />
                </label>

                <label>
                    Kabupaten
                    <select id="predictionKabupaten" name="kabupaten" required>
                        <option value="">Pilih kabupaten</option>
                    </select>
                </label>

                <label>
                    Kecamatan
                    <select id="predictionKecamatan" name="kecamatan" required>
                        <option value="">Pilih kecamatan</option>
                    </select>
                </label>

                <label>
                    Jenis pembeli
                    <select id="predictionJenisPembeli" name="jenis_pembeli" required>
                        <option value="">Pilih jenis pembeli</option>
                    </select>
                </label>

                <label>
                    Jumlah ternak (ekor)
                    <input name="jumlah_ternak" type="number" min="1" step="1" required />
                </label>

                <label>
                    Berat rata-rata (kg)
                    <input name="berat_rata_rata_kg" type="number" min="0.1" step="0.1" required />
                </label>

                <label>
                    Umur ternak (bulan)
                    <input name="umur_ternak(bulan)" type="number" min="0.1" step="0.1" required />
                </label>

                <label>
                    Jenis kelamin
                    <select id="predictionJenisKelamin" name="jenis_kelamin" required>
                        <option value="">Pilih jenis kelamin</option>
                    </select>
                </label>

                <label>
                    Ras ternak
                    <select id="predictionRas" name="ras_ternak" required>
                        <option value="">Pilih ras ternak</option>
                    </select>
                </label>

                <button className="btn btn-primary" type="submit">
                    Hitung estimasi
                </button>
            </form>
            <div id="predictionResult" aria-live="polite"></div>
        </article>

        <article className="card">
            <h3>Perbandingan estimasi harga/kg</h3>
            <div id="metrics"></div>
            <div className="prediction-chart">
                <canvas
                    id="modelChart"
                    aria-label="Grafik perbandingan estimasi Random Forest dan baseline historis"
                    role="img"
                ></canvas>
            </div>
            <p id="predictionChartHint" className="text-muted">
                Isi karakteristik lalu hitung estimasi untuk melihat perbandingan.
            </p>
            <p className="text-muted">
                Pada holdout, MAE Random Forest lebih tinggi daripada baseline.
                Gunakan perbandingan ini sebagai informasi, bukan jaminan harga.
            </p>
        </article>
    </div>
</section>

  );
}
