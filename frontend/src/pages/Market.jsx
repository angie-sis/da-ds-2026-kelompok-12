export default function Market() {
  return (
<section id="market" className="page">
    <div className="intro">
        <small className="eyebrow">JALUR PENJUALAN</small>
        <h2>Analisis Tren Harga Berdasarkan Jenis Pembeli</h2>
        <p>Perbandingan perubahan rata-rata harga jual per kg setiap bulan berdasarkan jenis pembeli.</p>
    </div>

    <div id="marketSummary" className="market-summary"></div>

    <article className="card">
        <div className="market-legend">
            <span>
                <i className="legend-dot price"></i>
                Rata-rata harga jual/kg
            </span>
        </div>

        <div id="marketSmallMultiples" className="market-small-multiples"></div>

        <p className="market-note">
            Harga ditampilkan dalam Rupiah per kg dan dihitung menggunakan rata-rata tertimbang berdasarkan total berat ternak. Perubahan persentase dihitung terhadap bulan sebelumnya.
        </p>
    </article>
</section>
  );
}
