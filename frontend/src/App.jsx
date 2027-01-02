import { useEffect } from 'react';
import { initializeDashboard } from './dashboardBridge.js';
import Categories from './pages/Categories.jsx';
import Market from './pages/Market.jsx';
import Overview from './pages/Overview.jsx';
import Population from './pages/Population.jsx';
import Prediction from './pages/Prediction.jsx';
import Quality from './pages/Quality.jsx';
import Sales from './pages/Sales.jsx';
import Trends from './pages/Trends.jsx';

export default function App() {

    useEffect(() => {

        initializeDashboard().catch(error => {

            const box = document.getElementById('error');

            if (box) {
                box.textContent = error.message;
                box.className = 'alert alert-danger';
            }

        });

    }, []);

    return (
    <div className="shell">

        <aside className="sidebar">

            <div className="brand">
                <i className="bi bi-activity"></i>

                <div>
                    <b>FarmScope</b>
                    <small>Data Intelligence</small>
                </div>
            </div>

            <nav id="nav" aria-label="Navigasi utama">

                <a data-page="overview" className="active">
                    <i className="bi bi-grid"></i>
                    <span>Dashboard</span>
                </a>

                <a data-page="trends">
                    <i className="bi bi-graph-up"></i>
                    <span>Analisis Harga</span>
                </a>

                <a data-page="population">
                    <i className="bi bi-geo-alt"></i>
                    <span>Analisis Wilayah</span>
                </a>

                <a data-page="sales">
                    <i className="bi bi-receipt"></i>
                    <span>Data Transaksi</span>
                </a>

                <a data-page="categories">
                    <i className="bi bi-pie-chart"></i>
                    <span>Karakteristik Ternak</span>
                </a>

                <a data-page="market">
                    <i className="bi bi-signpost-split"></i>
                    <span>Jenis Pembeli</span>
                </a>

                <a data-page="prediction">
                    <i className="bi bi-stars"></i>
                    <span>Prediksi Harga</span>
                </a>

                <a data-page="quality">
                    <i className="bi bi-shield-check"></i>
                    <span>Kualitas Data</span>
                </a>

            </nav>

            <footer>
                Cakupan data
                <br />
                <span id="coverageCounties">Memuat wilayah...</span>
            </footer>

        </aside>

        <main>

            <header id="pageHeader">

                <button
                    id="menu"
                    className="btn d-md-none"
                    type="button"
                    aria-label="Buka navigasi"
                >
                    <i className="bi bi-list"></i>
                </button>

                <div className="page-heading">
                    <small className="eyebrow">
                        
                    </small>

                    <h1 id="title">Ringkasan</h1>
                    <p id="pageSubtitle" className="page-subtitle d-none"></p>
                </div>

                <span className="badge-live">
                    <i></i>
                    Dataset aktif
                </span>

            </header>

            <section
                id="globalFilters"
                className="filters dashboard-filters"
                aria-label="Filter data"
            >

                <label htmlFor="start">
                    Mulai

                    <input
                        id="start"
                        type="date"
                        placeholder="Pilih tanggal mulai"
                        autoComplete="off"
                     />
                </label>

                <label htmlFor="end">
                    Sampai

                    <input
                        id="end"
                        type="date"
                        placeholder="Pilih tanggal akhir"
                        autoComplete="off"
                     />
                </label>

                <label id="kecamatanFilter" htmlFor="kecamatan">
                    Kecamatan

                    <select id="kecamatan">
                        <option value="">Semua wilayah</option>
                    </select>
                </label>

                <label id="salesChannelFilter" htmlFor="jalur_penjualan">
                    Jenis pembeli

                    <select id="jalur_penjualan">
                        <option value="">Semua jenis</option>
                    </select>
                </label>

                <button
                    id="applyFilters"
                    className="btn btn-success d-none"
                    type="button"
                >
                    <i className="bi bi-search"></i>
                    Terapkan
                </button>

                <button
                    id="reset"
                    className="btn btn-light"
                    type="button"
                >
                    <i className="bi bi-arrow-counterclockwise"></i>
                    Reset
                </button>

            </section>

            <div
                id="error"
                className="alert d-none"
                role="alert"
            ></div>

            <Overview />

            <Trends />

            <Population />

            <Sales />

            <Categories />

            <Market />

            <Prediction />

            <Quality />

        </main>

    </div>
    );
}
