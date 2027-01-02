import RegionalMap from '../RegionalMap.jsx';
export default function Population() {
  return (
<section id="population" className="page">
    <div className="intro">
        <small className="eyebrow">ANALISIS WILAYAH</small>
        <h2>Perbandingan Antar Kecamatan</h2>
        <p>
            Bandingkan harga jual, volume penjualan, pola pembeli, dan
            profil ternak dari dua kecamatan berdasarkan data transaksi.
        </p>
    </div>

    <article className="card">
        <h3>Pilih Wilayah yang Dibandingkan</h3>

        <div className="regional-filters">
            <label>
                Wilayah 1
                <select id="wilayah1">
                    <option value="">Pilih kecamatan</option>
                </select>
            </label>

            <label>
                Wilayah 2
                <select id="wilayah2">
                    <option value="">Pilih kecamatan</option>
                </select>
            </label>
        </div>

        <p className="muted">
            Filter tanggal dan jalur penjualan tetap mengikuti filter utama.
            Filter kecamatan utama tidak digunakan pada perbandingan ini.
        </p>
    </article>

    <RegionalMap />
<div id="regionalInsights" className="regional-insights"></div>

    <div id="regionalNotes" className="regional-notes d-none"></div>

    <div className="regional-charts">
        <article className="card regional-chart-card">
            <h3>Perbandingan Harga Jual</h3>
            <p>Harga jual rata-rata per kilogram, dibobot berat (Rp/kg).</p>
            <div className="regional-chart-wrap">
                <canvas id="priceCompareChart"></canvas>
            </div>
        </article>

        <article className="card regional-chart-card">
            <h3>Perbandingan Volume Penjualan</h3>
            <p>Jumlah transaksi dan ekor babi yang terjual.</p>
            <div className="regional-chart-wrap">
                <canvas id="volumeCompareChart"></canvas>
            </div>
        </article>

        <article className="card regional-chart-card regional-wide">
            <h3>Tren Harga Bulanan</h3>
            <p>
                Harga rata-rata per kg tiap bulan. Garis terputus berarti
                tidak ada transaksi pada bulan tersebut.
            </p>
            <div className="regional-chart-wrap regional-chart-tall">
                <canvas id="trendCompareChart"></canvas>
            </div>
        </article>

        <article id="buyerCard" className="card regional-chart-card">
            <h3>Komposisi Pembeli</h3>
            <p>Persentase transaksi menurut jenis pembeli.</p>
            <div className="regional-chart-wrap">
                <canvas id="buyerCompareChart"></canvas>
            </div>
        </article>

        <article className="card regional-chart-card">
            <h3>Komposisi Ras Ternak</h3>
            <p>Persentase ekor terjual menurut ras.</p>
            <div className="regional-chart-wrap">
                <canvas id="breedCompareChart"></canvas>
            </div>
        </article>
    </div>

        <article id="drillPanel" className="card regional-drill d-none">
        <h3 id="drillTitle">Rincian</h3>
        <p id="drillSubtitle"></p>
        <div className="regional-chart-wrap">
            <canvas id="drillChart"></canvas>
        </div>
        <div className="table-wrap">
            <table id="drillTable"></table>
        </div>
    </article>
    
    <article className="card">
        <h3>Ringkasan Perbandingan Wilayah</h3>
        <div className="table-wrap">
            <table id="popTable"></table>
        </div>
    </article>
</section>
  );
}
