export default function Categories() {
  return (
<section id="categories" className="page">
  <div className="intro"><small className="eyebrow">KARAKTERISTIK TERNAK</small><h2>Perbandingan Rata-rata Harga Jual Berdasarkan Kategori Berat (Rp/kg)</h2><p>Bandingkan rata-rata harga jual babi pada setiap kategori berat ternak di dua kecamatan.</p></div>
  <article className="card regional-controls">
    <div className="region-selectors">
      <label>Pilih Wilayah A<select id="regionA"><option value="">Pilih kecamatan</option></select></label>
      <button id="swapRegions" className="swap-button" type="button" title="Tukar wilayah"><i className="bi bi-arrow-left-right"></i><span>Tukar</span></button>
      <label>Pilih Wilayah B<select id="regionB"><option value="">Pilih kecamatan</option></select></label>
      <label>Jalur penjualan<select id="comparisonChannel"><option value="">Semua jalur penjualan</option></select></label>
    </div>
  </article>
  <div id="comparisonSummary" className="comparison-summary"></div>
  <article className="card">
    <h3>Perbandingan Rata-rata Harga Jual Berdasarkan Kategori Berat (Rp/kg)</h3>
    <canvas id="regionalBar"></canvas>
  </article>
  <div id="categoryDataNote" className="category-data-note"></div>
</section>

  );
}
