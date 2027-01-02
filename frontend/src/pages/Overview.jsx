export default function Overview() {
  return (
<section id="overview" className="page active">
    <div className="intro">
        <small className="eyebrow">DASHBOARD</small>
        <h2>Ringkasan peternakan</h2>
        <p>Pantau pendapatan, volume penjualan, harga, dan aktivitas pasar. Klik grafik untuk melihat rincian transaksi.</p>
    </div>
    <div id="kpis" className="kpis"></div>
    <a id="qualityMini" className="overview-quality-status" href="#" data-page="quality"></a>
    <div className="overview-grid">
        <article className="card overview-card overview-card-wide">
            <div className="overview-card-heading">
                <div>
                    <h3>Pergerakan harga</h3>
                    <span>Harga rata-rata, tertinggi, dan terendah per bulan</span>
                </div>
            </div>
            <div className="overview-chart">
                <canvas id="priceChart" aria-label="Grafik tren harga jual bulanan" role="img"></canvas>
            </div>
        </article>
        <article className="card overview-card">
            <div className="overview-card-heading">
                <div>
                    <h3>Jumlah transaksi per bulan</h3>
                    <span>Perubahan volume transaksi dari waktu ke waktu</span>
                </div>
            </div>
            <div className="overview-chart overview-chart-compact">
                <canvas id="monthlyTransactionChart" aria-label="Grafik jumlah transaksi per bulan" role="img"></canvas>
            </div>
        </article>
        <article className="card overview-card">
            <div className="overview-card-heading">
                <div>
                    <h3>Ternak terjual per bulan</h3>
                    <span>Jumlah ekor terjual setiap bulan</span>
                </div>
            </div>
            <div className="overview-chart overview-chart-compact">
                <canvas id="monthlyAnimalsChart" aria-label="Grafik jumlah ternak terjual per bulan" role="img"></canvas>
            </div>
        </article>
        <article className="card overview-card">
            <div className="overview-card-heading">
                <div>
                    <h3>Transaksi per kecamatan</h3>
                    <span>Jumlah transaksi di setiap wilayah</span>
                </div>
            </div>
            <div className="overview-chart overview-chart-compact">
                <canvas id="regionChart" aria-label="Grafik jumlah transaksi per kecamatan" role="img"></canvas>
            </div>
        </article>
        <article className="card overview-card">
            <div className="overview-card-heading">
                <div>
                    <h3>Ternak terjual per kecamatan</h3>
                    <span>Jumlah ekor terjual di setiap wilayah</span>
                </div>
            </div>
            <div className="overview-chart overview-chart-compact">
                <canvas id="regionAnimalsChart" aria-label="Grafik jumlah ternak terjual per kecamatan" role="img"></canvas>
            </div>
        </article>
        <article className="card overview-card">
            <div className="overview-card-heading">
                <div>
                    <h3>Pendapatan per kecamatan</h3>
                    <span>Total nilai penjualan di setiap wilayah</span>
                </div>
            </div>
            <div className="overview-chart overview-chart-compact">
                <canvas id="regionRevenueChart" aria-label="Grafik pendapatan penjualan per kecamatan" role="img"></canvas>
            </div>
        </article>
        <article className="card overview-card">
            <div className="overview-card-heading">
                <div>
                    <h3>Kategori ternak</h3>
                    <span>Bagian jumlah ternak terjual</span>
                </div>
            </div>
            <div className="overview-chart overview-chart-compact">
                <canvas id="catChart" aria-label="Diagram komposisi babi terjual per kategori" role="img"></canvas>
            </div>
        </article>
        <article className="card overview-card">
            <div className="overview-card-heading">
                <div>
                    <h3>Jenis kelamin ternak</h3>
                    <span>Distribusi jumlah ternak berdasarkan jenis kelamin</span>
                </div>
            </div>
            <div className="overview-chart overview-chart-compact">
                <canvas id="genderChart" aria-label="Diagram ternak terjual berdasarkan jenis kelamin" role="img"></canvas>
            </div>
        </article>
        <article className="card overview-card">
            <div className="overview-card-heading">
                <div>
                    <h3>Jenis pembeli</h3>
                    <span>Distribusi jumlah ternak per jenis pembeli</span>
                </div>
            </div>
            <div className="overview-chart overview-chart-compact">
                <canvas id="buyerChart" aria-label="Diagram distribusi ternak berdasarkan jenis pembeli" role="img"></canvas>
            </div>
        </article>
        <article className="card overview-card">
            <div className="overview-card-heading">
                <div>
                    <h3>Harga rata-rata per jenis pembeli</h3>
                    <span>Harga tertimbang per kilogram</span>
                </div>
            </div>
            <div className="overview-chart overview-chart-compact">
                <canvas id="buyerPriceChart" aria-label="Grafik harga rata-rata per jenis pembeli" role="img"></canvas>
            </div>
        </article>
    </div>

    <dialog id="dashboardDrilldown" className="dashboard-drilldown" aria-labelledby="drilldownTitle">
        <div className="drilldown-heading">
            <div>
                <h2 id="drilldownTitle">Rincian grafik</h2>
                <p id="drilldownDescription"></p>
            </div>
            <button id="drilldownClose" className="btn btn-light" type="button" aria-label="Tutup rincian">
                <i className="bi bi-x-lg" aria-hidden="true"></i>
            </button>
        </div>
        <div id="drilldownError" className="alert d-none" role="alert"></div>
        <div id="drilldownSummary" className="drilldown-summary"></div>
        <div className="table-wrap drilldown-table-wrap">
            <table id="drilldownTable" className="drilldown-table"></table>
        </div>
        <div id="drilldownPagination" className="drilldown-pagination"></div>
    </dialog>
</section>

  );
}
