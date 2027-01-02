export default function Sales() {
  return (
<section id="sales" className="page">
  <div className="intro"><small className="eyebrow">DATA TRANSAKSI</small><h2>Riwayat transaksi penjualan</h2><p>Tinjau jumlah ternak, berat, dan nilai penjualan berdasarkan filter aktif.</p></div>
  <div id="salesSummary" className="sales-summary" aria-live="polite"></div>
  <article className="card sales-card">
    <div className="toolbar sales-toolbar">
      <label className="sales-search"><i className="bi bi-search" aria-hidden="true"></i><input id="search" className="form-control" type="search" aria-label="Cari transaksi" placeholder="Cari ID transaksi, peternakan, pembeli, atau wilayah..." /></label>
      <div className="sales-actions"><span>Ekspor data</span><a className="btn btn-outline-success" href="/api/export/csv"><i className="bi bi-download" aria-hidden="true"></i> CSV</a><a className="btn btn-outline-success" href="/api/export/excel"><i className="bi bi-file-earmark-spreadsheet" aria-hidden="true"></i> Excel</a></div>
    </div>
    <div className="sales-table-heading"><strong>Daftar transaksi</strong><span id="salesResultCount" aria-live="polite"></span></div>
    <div className="table-wrap sales-table-wrap"><table id="salesTable" className="sales-table"></table></div>
    <div id="pagination" className="sales-pagination"></div>
  </article>
</section>

  );
}
