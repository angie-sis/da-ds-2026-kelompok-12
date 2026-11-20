// ======================================================
// DASHBOARD PETERNAKAN BABI - SCRIPT UTAMA
// ======================================================

const charts = {};

const $ = id => document.getElementById(id);

const setHtml = (id, html) => {
    const element = $(id);
    if (element) element.innerHTML = html;
};

const money = value =>
    new Intl.NumberFormat('id-ID', {
        style: 'currency',
        currency: 'IDR',
        maximumFractionDigits: 0
    }).format(value || 0);

const fmt = value =>
    new Intl.NumberFormat('id-ID').format(value || 0);

const r2Value = value =>
    value === null || value === undefined || Number.isNaN(Number(value))
        ? 'Tidak tersedia'
        : Number(value).toFixed(3);

const colors = ['#0d9488', '#f59e0b', '#4f46e5', '#ef6b6b'];

const FILTER_IDS = ['start', 'end', 'kecamatan', 'jalur_penjualan'];

// ======================================================
// FILTER PARAMETERS
// ======================================================

const params = () => {
    const result = new URLSearchParams();

    FILTER_IDS.forEach(id => {
        const element = $(id);
        if (element && element.value) {
            result.set(id, element.value);
        }
    });

    return result;
};

// ======================================================
// API REQUEST
// ======================================================

async function api(url, options) {
    const response = await fetch(url, options);
    const contentType = response.headers.get('content-type') || '';

    if (!contentType.includes('application/json')) {
        throw new Error(
            `Respons server bukan JSON (HTTP ${response.status}). Periksa terminal Flask.`
        );
    }

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || 'Permintaan gagal');
    }

    return data;
}

// ======================================================
// CHART FUNCTIONS
// ======================================================

function destroyChart(id) {
    if (charts[id]) {
        charts[id].destroy();
        delete charts[id];
    }
}

function chart(id, type, labels, datasets) {
    const canvas = $(id);

    if (!canvas) {
        console.error(`Canvas dengan ID "${id}" tidak ditemukan.`);
        return;
    }

    destroyChart(id);

    const isCircular = ['doughnut', 'pie', 'polarArea'].includes(type);

    charts[id] = new Chart(canvas, {
        type,
        data: {
            labels,
            datasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: true,
                    position: 'bottom'
                }
            },
            scales: isCircular ? {} : {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

function horizontalChart(id, label, rows, field, formatter = fmt) {
    const canvas = $(id);

    if (!canvas) {
        console.error(`Canvas dengan ID "${id}" tidak ditemukan.`);
        return;
    }

    destroyChart(id);

    charts[id] = new Chart(canvas, {
        type: 'bar',
        data: {
            labels: rows.map(row => row.kecamatan),
            datasets: [{
                label,
                data: rows.map(row => row[field]),
                backgroundColor: colors[0],
                borderRadius: 6
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    ticks: {
                        callback: value => formatter(value)
                    }
                },
                y: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

// ======================================================
// TABLE FUNCTION
// ======================================================

function table(id, heads, rows) {
    const element = $(id);

    if (!element) {
        console.error(`Tabel dengan ID "${id}" tidak ditemukan.`);
        return;
    }

    element.innerHTML = `
        <thead>
            <tr>
                ${heads.map(head => `<th>${head}</th>`).join('')}
            </tr>
        </thead>
        <tbody>
            ${rows.map(row => `
                <tr>
                    ${row.map(value => `<td>${value ?? '-'}</td>`).join('')}
                </tr>
            `).join('')}
        </tbody>
    `;
}

// ======================================================
// DASHBOARD OVERVIEW
// ======================================================

async function overview() {
    const [summary, trends, regional, categories, quality] =
        await Promise.all([
            api('/api/summary?' + params()),
            api('/api/price-trends?' + params()),
            api('/api/regional-analysis?' + params()),
            api('/api/animal-categories?' + params()),
            api('/api/data-quality')
        ]);

    const cards = [
        ['Total transaksi', fmt(summary.total_transaksi), 'transaksi'],
        ['Babi terjual', fmt(summary.total_babi_terjual), 'ekor'],
        ['Rata-rata harga/kg', money(summary.rata_harga_kg), 'tertimbang'],
        ['Jumlah kecamatan', fmt(summary.jumlah_kecamatan), 'wilayah tersedia'],
        ['Rata-rata populasi', fmt(summary.rata_populasi), 'ekor per wilayah']
    ];

    setHtml('summaryCards', cards.map(([title, value, desc]) => `
        <div class="stat-card">
            <span>${title}</span>
            <h3>${value}</h3>
            <small>${desc}</small>
        </div>
    `).join(''));

    // Tren harga bulanan
    chart(
        'priceChart',
        'line',
        trends.monthly.labels,
        [{
            label: 'Harga Rata-rata',
            data: trends.monthly.average,
            borderColor: colors[0],
            backgroundColor: '#0d948822',
            fill: true,
            tension: 0.35
        }]
    );

    // Harga rata-rata per kecamatan
    horizontalChart(
        'regionalChart',
        'Rata-rata harga/kg',
        regional,
        'rata_harga_kg',
        money
    );

    // Populasi & produksi per kecamatan (dipakai jika canvas popChart ada di HTML)
    chart(
        'popChart',
        'bar',
        regional.map(row => row.kecamatan),
        [
            {
                label: 'Populasi',
                data: regional.map(row => row.populasi),
                backgroundColor: colors[0]
            },
            {
                label: 'Produksi',
                data: regional.map(row => row.produksi),
                backgroundColor: colors[1]
            }
        ]
    );

    // Distribusi kategori berat.
    // Backend mengembalikan objek { labels, jumlah, rata_harga, gender }, bukan array.
    chart(
        'categoryChart',
        'doughnut',
        categories.labels,
        [{
            label: 'Jumlah transaksi',
            data: categories.jumlah,
            backgroundColor: colors
        }]
    );

    chart(
        'catChart',
        'doughnut',
        categories.labels,
        [{
            data: categories.jumlah,
            backgroundColor: colors
        }]
    );

    const qualityHtml = `
        <div class="quality-item">
            <span>Total baris</span>
            <strong>${fmt(quality.total_baris)}</strong>
        </div>
        <div class="quality-item">
            <span>Total temuan</span>
            <strong>${fmt(quality.total_masalah)}</strong>
        </div>
        <div class="quality-item">
            <span>Jalur tersedia</span>
            <strong>${fmt(quality.channel_available)}</strong>
        </div>
    `;

    setHtml('qualityInfo', qualityHtml);

    setHtml('qualityMini', `
        <div class="metric-row">
            <div class="metric">
                <small>Baris data</small>
                <b>${fmt(quality.total_baris)}</b>
            </div>
            <div class="metric">
                <small>Temuan</small>
                <b>${fmt(quality.total_masalah)}</b>
            </div>
        </div>
        <p class="${quality.total_masalah ? 'status-check' : 'status-valid'}">
            ${quality.total_masalah ? 'Perlu pemeriksaan' : 'Dataset valid'}
        </p>
    `);
}

// ======================================================
// PRICE TRENDS
// ======================================================

async function trends() {
    const data = await api('/api/price-trends?' + params());

    const datasets = period => [
        {
            label: 'Rata-rata',
            data: period.average,
            borderColor: colors[0],
            backgroundColor: '#0d948822',
            fill: true
        },
        {
            label: 'Tertinggi',
            data: period.highest,
            borderColor: colors[1]
        },
        {
            label: 'Terendah',
            data: period.lowest,
            borderColor: colors[2]
        }
    ];

    chart('trendChart', 'line', data.weekly.labels, datasets(data.weekly));
    chart('trendMonthlyChart', 'line', data.monthly.labels, datasets(data.monthly));

    table(
        'trendTable',
        ['Tanggal', 'Kecamatan', 'Jalur', 'Harga/kg', 'Berat'],
        data.rows.slice(-25).reverse().map(row => [
            row.tanggal_jual,
            row.kecamatan,
            row.jalur_penjualan || 'Belum tersedia',
            money(row.harga_per_kg_rp),
            row.berat_rata_rata_kg + ' kg'
        ])
    );
}

// ======================================================
// REGIONAL COMPARISON
// ======================================================

async function population() {
    const wilayah1 = $('wilayah1').value;
    const wilayah2 = $('wilayah2').value;

    if (!wilayah1 || !wilayah2) {
        throw new Error('Silakan pilih dua kecamatan terlebih dahulu.');
    }

    if (wilayah1 === wilayah2) {
        throw new Error('Pilih dua kecamatan yang berbeda.');
    }

    const query = new URLSearchParams();

    ['start', 'end', 'jalur_penjualan'].forEach(id => {
        const element = $(id);
        if (element && element.value) {
            query.set(id, element.value);
        }
    });

    query.set('wilayah1', wilayah1);
    query.set('wilayah2', wilayah2);

    const result = await api('/api/regional-comparison?' + query);
    const data = result.data;

    horizontalChart(
        'priceCompareChart',
        'Harga Jual Rata-rata',
        data,
        'harga_rata_rata',
        value => 'Rp ' + fmt(value)
    );

    horizontalChart(
        'populationCompareChart',
        'Populasi',
        data,
        'populasi',
        value => fmt(value) + ' ekor'
    );

    horizontalChart(
        'productionCompareChart',
        'Produksi Bulanan',
        data,
        'produksi',
        value => fmt(value) + ' ekor'
    );

    table(
        'popTable',
        ['Kecamatan', 'Transaksi', 'Harga Rata-rata/kg', 'Populasi', 'Produksi Bulanan'],
        data.map(row => [
            row.kecamatan,
            fmt(row.transaksi),
            money(row.harga_rata_rata),
            fmt(row.populasi),
            fmt(row.produksi)
        ])
    );
}

// ======================================================
// SALES TRANSACTIONS
// ======================================================

let salesRows = [];
let salesPage = 1;
const PAGE_SIZE = 25;

function renderSales() {
    const query = (($('search') && $('search').value) || '').toLowerCase();

    const rows = salesRows.filter(row =>
        [row.id_transaksi, row.id_peternak]
            .join(' ')
            .toLowerCase()
            .includes(query)
    );

    const start = (salesPage - 1) * PAGE_SIZE;

    table(
        'salesTable',
        ['ID', 'Tanggal', 'Peternak', 'Kecamatan', 'Jalur', 'Jumlah', 'Berat', 'Harga/kg', 'Harga/ekor'],
        rows.slice(start, start + PAGE_SIZE).map(row => [
            row.id_transaksi,
            row.tanggal_jual,
            row.id_peternak,
            row.kecamatan,
            row.jalur_penjualan || 'Belum tersedia',
            row.jumlah_babi,
            row.berat_rata_rata_kg + ' kg',
            money(row.harga_per_kg_rp),
            money(row.harga_jual_per_ekor_rp)
        ])
    );

    setHtml('pagination', `
        <button
            class="btn btn-sm btn-light"
            ${salesPage === 1 ? 'disabled' : ''}
            onclick="salesPage--;renderSales()"
        >
            Sebelumnya
        </button>

        <span class="mx-2">Halaman ${salesPage}</span>

        <button
            class="btn btn-sm btn-light"
            ${start + PAGE_SIZE >= rows.length ? 'disabled' : ''}
            onclick="salesPage++;renderSales()"
        >
            Berikutnya
        </button>
    `);
}

async function sales() {
    salesRows = (await api('/api/sales?' + params())).rows;
    salesPage = 1;
    renderSales();
}

// ======================================================
// ANIMAL CATEGORIES
// ======================================================

async function categories() {
    const data = await api('/api/animal-categories?' + params());

    chart(
        'catBar',
        'bar',
        data.labels,
        [
            {
                label: 'Jumlah',
                data: data.jumlah,
                backgroundColor: colors[0]
            },
            {
                label: 'Rata-rata harga/kg',
                data: data.rata_harga,
                backgroundColor: colors[1]
            }
        ]
    );

    chart(
        'gender',
        'doughnut',
        Object.keys(data.gender),
        [{
            data: Object.values(data.gender),
            backgroundColor: colors
        }]
    );
}

// ======================================================
// SALES CHANNELS
// ======================================================

async function market() {
    const data = await api('/api/sales-channels?' + params());

    chart(
        'marketChart',
        'bar',
        data.map(row => row.jalur_penjualan),
        [
            {
                label: 'Rata-rata harga/kg',
                data: data.map(row => row.harga_rata_rata),
                backgroundColor: colors[0]
            },
            {
                label: 'Transaksi',
                data: data.map(row => row.transaksi),
                backgroundColor: colors[1]
            }
        ]
    );

    table(
        'marketTable',
        ['Jalur penjualan', 'Transaksi', 'Babi terjual', 'Rata-rata/kg'],
        data.map(row => [
            row.jalur_penjualan,
            row.transaksi,
            row.jumlah_babi,
            money(row.harga_rata_rata)
        ])
    );
}

// ======================================================
// DATA QUALITY
// ======================================================

async function quality() {
    const data = await api('/api/data-quality');

    setHtml('qualityCards', [
        ['Total baris', data.total_baris],
        ['Total temuan', data.total_masalah],
        ['Jalur tersedia', data.channel_available]
    ].map(([label, value]) => `
        <div class="quality-card">
            <div class="kpi-value">${fmt(value)}</div>
            ${label}
        </div>
    `).join(''));

    table(
        'qualityTable',
        ['Pemeriksaan', 'Jumlah', 'Status'],
        data.checks.map(row => [
            row.nama,
            row.jumlah,
            `<span class="${row.jumlah ? 'status-check' : 'status-valid'}">${row.status}</span>`
        ])
    );
}

// ======================================================
// PRICE PREDICTION
// ======================================================

// Nama harus sama dengan key di evaluation.models dan forecast.models dari backend
const MODEL_NAMES = ['Linear Regression', 'Random Forest'];

const moneyOrNA = value =>
    value === null || value === undefined ? 'Tidak tersedia' : money(value);

function clearPrediction() {
    setHtml('predictionResult', `
        <div class="prediction-empty">
            <h3>Pilih kelompok transaksi</h3>
            <p>Pilih kecamatan dan jalur penjualan untuk melihat estimasi.</p>
        </div>
    `);
    setHtml('metrics', '<small>Silakan pilih kecamatan dan jalur penjualan terlebih dahulu.</small>');
    destroyChart('modelChart');
}

async function prediction() {
    const kecamatan = $('predictionKecamatan')?.value;
    const jalur = $('predictionJalur')?.value;

    if (!kecamatan || !jalur) {
        clearPrediction();
        return;
    }

    setHtml('predictionResult', '<div class="prediction-loading">Menghitung estimasi dan evaluasi model...</div>');
    setHtml('metrics', '<small>Memuat evaluasi model...</small>');

    try {
        const query = new URLSearchParams({
            kecamatan,
            jalur_penjualan: jalur
        });

        const data = await api('/api/prediction-analysis?' + query);

        renderPredictionMetrics(data);
        renderPredictionChart(data);
        renderPredictionResult(data);
    } catch (error) {
        console.error('Prediction error:', error);

        setHtml('predictionResult', `
            <div class="prediction-error">
                <h3>Prediksi gagal dimuat</h3>
                <p>${error.message}</p>
            </div>
        `);
        setHtml('metrics', '<p>Evaluasi model tidak tersedia.</p>');
        destroyChart('modelChart');
    }
}

function renderPredictionMetrics(data) {
    const models = data.evaluation?.models || {};

    const card = name => {
        const model = models[name] || {};
        const global = model.global || {};
        const selected = model.selected;

        return `
            <div class="prediction-metric">
                <h4>${name}</h4>
                <p>MAE (seluruh data uji): <strong>${moneyOrNA(global.mae)}</strong></p>
                <p>RMSE (seluruh data uji): <strong>${moneyOrNA(global.rmse)}</strong></p>
                <p>R² (seluruh data uji): <strong>${r2Value(global.r2)}</strong></p>
                <p>MAE (kelompok terpilih): <strong>${selected ? moneyOrNA(selected.mae) : 'Tidak tersedia'}</strong></p>
            </div>
        `;
    };

    const warnings = (data.warnings || []).map(warning => `
        <p class="prediction-warning">${warning}</p>
    `).join('');

    setHtml('metrics', `
        <div class="prediction-metric-grid">
            ${MODEL_NAMES.map(card).join('')}
        </div>
        ${warnings}
    `);
}

function renderPredictionChart(data) {
    const models = data.evaluation?.models || {};

    chart('modelChart', 'bar', MODEL_NAMES, [
        {
            label: 'MAE seluruh data uji',
            data: MODEL_NAMES.map(name => models[name]?.global?.mae ?? null),
            backgroundColor: colors[0],
            borderRadius: 6
        },
        {
            label: 'MAE kelompok terpilih',
            data: MODEL_NAMES.map(name => models[name]?.selected?.mae ?? null),
            backgroundColor: colors[1],
            borderRadius: 6
        }
    ]);
}

function renderPredictionResult(data) {
    const forecast = data.forecast || {};
    const models = forecast.models || {};

    const rows = MODEL_NAMES
        .filter(name => models[name])
        .map(name => {
            const item = models[name];
            return `
                <div class="metric-row">
                    <div class="metric">
                        <small>${name} — Estimasi harga/kg</small>
                        <b>${money(item.harga_per_kg)}</b>
                    </div>
                    <div class="metric">
                        <small>Estimasi per ekor (${item.estimasi_berat_kg} kg)</small>
                        <b>${money(item.estimasi_per_ekor)}</b>
                    </div>
                </div>
            `;
        }).join('');

    const warnings = (data.warnings || []).map(warning => `
        <p class="prediction-warning">${warning}</p>
    `).join('');

    setHtml('predictionResult', `
        <div class="prediction-result-content">
            <h3>Estimasi Harga ${forecast.periode ?? ''}</h3>
            ${rows}
            <small>${forecast.basis ?? ''}</small>
            ${warnings}
        </div>
    `);
}

// ======================================================
// PAGE LOADER
// ======================================================

const PAGE_LOADERS = {
    overview,
    trends,
    population,
    sales,
    categories,
    market,
    quality,
    prediction
};

function showError(message) {
    const element = $('error');
    if (!element) return;

    element.textContent = message;
    element.className = 'alert alert-danger';
}

async function load(page) {
    const loader = PAGE_LOADERS[page];
    if (!loader) return;

    try {
        await loader();
    } catch (error) {
        showError(error.message);
        console.error(`Error pada halaman ${page}:`, error);
    }
}

// ======================================================
// PAGE NAVIGATION
// ======================================================

function navigate(page) {
    document.querySelectorAll('.page').forEach(element => {
        element.classList.toggle('active', element.id === page);
    });

    document.querySelectorAll('nav a').forEach(element => {
        element.classList.toggle('active', element.dataset.page === page);
    });

    const selectedNav = document.querySelector(`nav a[data-page="${page}"]`);

    if (selectedNav && $('title')) {
        $('title').textContent = selectedNav.textContent.trim();
    }

    const errorElement = $('error');
    if (errorElement) {
        errorElement.className = 'alert d-none';
    }

    load(page);
}

// ======================================================
// EVENT BINDINGS
// ======================================================

function bindEvents() {
    document.querySelectorAll('nav a').forEach(anchor => {
        anchor.onclick = () => navigate(anchor.dataset.page);
    });

    // Filter global
    FILTER_IDS.forEach(id => {
        const element = $(id);
        if (element) {
            element.onchange = () => {
                load(document.querySelector('.page.active')?.id || 'overview');
            };
        }
    });

    // Filter perbandingan wilayah
    ['wilayah1', 'wilayah2'].forEach(id => {
        const element = $(id);
        if (element) {
            element.onchange = () => {
                if (document.querySelector('.page.active')?.id === 'population') {
                    load('population');
                }
            };
        }
    });

    // Filter prediksi
    $('predictionKecamatan')?.addEventListener('change', prediction);
    $('predictionJalur')?.addEventListener('change', prediction);

    // Reset filter
    if ($('reset')) {
        $('reset').onclick = () => {
            FILTER_IDS.forEach(id => {
                const element = $(id);
                if (element) element.value = '';
            });

            load('overview');
        };
    }

    // Pencarian transaksi
    if ($('search')) {
        $('search').oninput = renderSales;
    }

    // Sidebar mobile
    if ($('menu')) {
        $('menu').onclick = () => {
            document.querySelector('.sidebar')?.classList.toggle('open');
        };
    }
}

// ======================================================
// LOAD DROPDOWN OPTIONS
// ======================================================

function appendOptions(ids, values) {
    ids.forEach(id => {
        const element = $(id);
        if (!element) return;

        values.forEach(value => {
            const option = document.createElement('option');
            option.value = value;
            option.textContent = value;
            element.appendChild(option);
        });
    });
}

async function loadOptions() {
    const data = await api('/api/sales');

    const regions = [
        ...new Set(data.rows.map(row => row.kecamatan).filter(Boolean))
    ];

    const channels = [
        ...new Set(data.rows.map(row => row.jalur_penjualan).filter(Boolean))
    ];

    appendOptions(['kecamatan', 'predictionKecamatan', 'wilayah1', 'wilayah2'], regions);
    appendOptions(['jalur_penjualan', 'predictionJalur'], channels);

    // Pilihan awal untuk perbandingan wilayah
    if (regions.length > 0 && $('wilayah1')) {
        $('wilayah1').value = regions[0];
    }

    if (regions.length > 1 && $('wilayah2')) {
        $('wilayah2').value = regions[1];
    }
}

// ======================================================
// INITIALIZE DASHBOARD
// ======================================================

bindEvents();

loadOptions()
    .then(() => load('overview'))
    .catch(error => {
        showError(error.message);
        console.error('Gagal menginisialisasi dashboard:', error);
    });