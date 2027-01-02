export default function Trends() {
  return (
<section id="trends" className="page">
    <section id="priceStats" className="price-stats" aria-label="Ringkasan harga"></section>

    <section className="price-tabs" aria-label="Pilihan tampilan">
        <button type="button" className="price-tab" data-price-view="weekly">
            <i className="bi bi-graph-up-arrow"></i> Tren Harga
        </button>
        <button type="button" className="price-tab active" data-price-view="calendar">
            <i className="bi bi-calendar3"></i> Kalender Harga
        </button>
        <button type="button" className="price-tab" data-price-view="regional">
            <i className="bi bi-bar-chart-line"></i> Perbandingan Wilayah
        </button>
    </section>

    <article id="dailyPriceCard" className="card price-calendar-card">
        <div className="price-card-heading">
            <div>
                <h3><i className="bi bi-calendar3"></i> Kalender Harga Harian</h3>
                <p>Rata-rata harga per kg (Rp) berdasarkan tanggal transaksi.</p>
            </div>
            <label className="price-month-picker" htmlFor="weeklyMonth">
                Pilih Bulan dan Tahun
                <input type="month" id="weeklyMonth" className="form-control" />
            </label>
        </div>
        <div id="priceCalendarLegend" className="price-calendar-legend"></div>
        <div id="priceCalendar" className="price-calendar"></div>
    </article>

    <div className="price-trend-grid">
        <article className="card price-trend-card">
            <div className="price-card-heading">
                <div>
                    <h3><i className="bi bi-graph-up-arrow"></i> Tren Mingguan</h3>
                    <p>Perubahan harga per minggu pada periode terpilih.</p>
                </div>
                <label className="price-month-picker" htmlFor="weeklyChartMonth">
                    Pilih Bulan dan Tahun
                    <input type="month" id="weeklyChartMonth" className="form-control" />
                </label>
            </div>
            <div className="trend-chart-wrap"><canvas id="trendChart"></canvas></div>
        </article>

        <article className="card price-trend-card">
            <div className="price-card-heading">
                <div>
                    <h3><i className="bi bi-bar-chart-fill"></i> Tren Bulanan</h3>
                    <p>Perubahan harga per bulan dalam satu tahun.</p>
                </div>
                <label className="price-month-picker" htmlFor="monthlyYear">
                    Pilih Bulan dan Tahun
                    <select id="monthlyYear" className="form-control"></select>
                </label>
            </div>
            <div className="trend-chart-wrap"><canvas id="trendMonthlyChart"></canvas></div>
        </article>
    </div>

    <article className="card price-history-card">
        <div className="price-card-heading">
            <div>
                <h3>Riwayat Transaksi</h3>
                <p>25 transaksi terbaru sesuai filter aktif.</p>
            </div>
        </div>
        <div className="table-wrap"><table id="trendTable"></table></div>
    </article>
</section>

  );
}
