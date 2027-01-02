export default function Quality() {
  return (
<section id="quality" className="page">
  <div className="intro"><small className="eyebrow">GOVERNANCE</small><h2>Kualitas data</h2><p>Pantau kelengkapan dataset dan tinjau temuan sebelum menggunakan data untuk analisis.</p></div>
  <article id="qualityOverview" className="quality-overview">
    <div className="quality-overview-icon"><i className="bi bi-shield-check" aria-hidden="true"></i></div>
    <div className="quality-overview-copy"><small>Status audit</small><h3 id="qualityStatus"></h3><p id="qualitySummary"></p></div>
    <span id="qualitySource" className="quality-source"></span>
  </article>
  <div id="qualityCards" className="quality-grid"></div>
  <article className="card quality-checks-card">
    <div className="quality-section-heading"><div><h3>Pemeriksaan dataset</h3><p>Ringkasan validasi pada dataset yang sedang digunakan.</p></div></div>
    <div className="table-wrap"><table id="qualityTable" className="quality-table"></table></div>
  </article>
  <article className="card upload-card">
    <div className="upload-copy"><span className="upload-icon"><i className="bi bi-cloud-arrow-up" aria-hidden="true"></i></span><div><h3>Perbarui dataset</h3><p>Unggah CSV dengan struktur kolom FarmScope. Dataset awal tetap tersimpan sebagai cadangan.</p></div></div>
    <form id="uploadForm" className="upload-form">
      <label className="upload-file"><i className="bi bi-filetype-csv" aria-hidden="true"></i><span id="uploadFileName">Belum ada file dipilih</span><input id="datasetFile" type="file" accept=".csv,text/csv" required /></label>
      <button className="btn btn-primary"><i className="bi bi-arrow-up-circle" aria-hidden="true"></i> Upload & gunakan data</button>
    </form>
    <div id="uploadStatus" className="upload-status" role="status" aria-live="polite"></div>
  </article>
</section>

  );
}
