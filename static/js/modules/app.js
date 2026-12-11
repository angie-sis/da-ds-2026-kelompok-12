// ==========================================
// PAGE LOADING
// ==========================================

import { api, fmt, money, updateExportLinks, $ } from './core/api.js';
import { overview } from './pages/overview.js';
import { trends } from './pages/trends.js';
import { population } from './pages/population.js';
import { renderSales, sales } from './pages/sales.js';
import { categories } from './pages/characteristics.js';
import { market } from './pages/market.js';
import { quality } from './pages/quality.js';
import { prediction } from './pages/prediction.js';

async function load(page) {
    try {
        if (page === 'overview') await overview();
        if (page === 'trends') await trends();
        if (page === 'population') await population();
        if (page === 'sales') await sales();
        if (page === 'categories') await categories();
        if (page === 'market') await market();
        if (page === 'quality') await quality();
        if (page === 'prediction') await prediction();

    } catch (error) {
        $('error').textContent = error.message;
        $('error').className = 'alert alert-danger';
    }
}

// ==========================================
// NAVIGATION
// ==========================================

function navigate(page) {
    document.querySelectorAll('.page').forEach(element => {
        element.classList.toggle('active', element.id === page);
    });

    document.querySelectorAll('nav a').forEach(element => {
        element.classList.toggle('active', element.dataset.page === page);
    });

    const activeLink = document.querySelector(
        `nav a[data-page="${page}"]`
    );

    if (activeLink) {
        $('title').textContent = activeLink.textContent.trim();
    }

    $('pageHeader').classList.toggle('d-none', page === 'categories');
    $('globalFilters').classList.toggle('d-none', page === 'categories');
    $('kecamatanFilter').classList.toggle('d-none', page === 'population');
    $('salesChannelFilter').classList.toggle('d-none', page === 'market');

    $('error').className = 'alert d-none';

    load(page);
}

function closeMobileNav() {
    const sidebar = document.querySelector('.sidebar');
    sidebar.classList.remove('open');
    $('menu').setAttribute('aria-expanded', 'false');
}

document.querySelectorAll('nav a').forEach(anchor => {
    anchor.onclick = () => {
        closeMobileNav();
        navigate(anchor.dataset.page);
    };
});

// ==========================================
// FILTER EVENTS
// ==========================================

['start', 'end', 'kecamatan', 'jalur_penjualan'].forEach(id => {
    $(id).onchange = () => {
        updateExportLinks();
        load(document.querySelector('.page.active').id);
    };
});

$('wilayah1').onchange = () => load('population');
$('wilayah2').onchange = () => load('population');

$('weeklyMonth').onchange = () => {
    if ($('trends').classList.contains('active')) {
        load('trends');
    }
};

$('reset').onclick = () => {
    ['start', 'end', 'kecamatan', 'jalur_penjualan'].forEach(id => {
        $(id).value = '';
    });

    updateExportLinks();
    load(document.querySelector('.page.active').id);
};

$('search').oninput = renderSales;

$('menu').setAttribute('aria-label', 'Toggle navigation');
$('menu').setAttribute('aria-expanded', 'false');
$('menu').onclick = () => {
    const open = document.querySelector('.sidebar').classList.toggle('open');
    $('menu').setAttribute('aria-expanded', String(open));
};

document.addEventListener('keydown', event => {
    if (event.key === 'Escape') closeMobileNav();
});

// ==========================================
// PREDICTION FORM
// ==========================================

$('predictForm').onsubmit = async event => {
    event.preventDefault();

    try {
        const data = await api('/api/predict', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(
                Object.fromEntries(new FormData(event.target))
            )
        });

        $('predictionResult').innerHTML = `
            <div class="prediction-result">
                Estimasi harga/kg<br>
                ${money(data.prediksi_harga_per_kg)}
                <small class="d-block">
                    Estimasi per ekor: ${money(data.estimasi_per_ekor)}
                </small>
            </div>
        `;

    } catch (error) {
        $('predictionResult').innerHTML = `
            <div class="alert alert-danger">
                ${error.message}
            </div>
        `;
    }
};

// ==========================================
// LOAD FILTER OPTIONS
// ==========================================

async function loadOptions() {
    const [salesData, regionalData] = await Promise.all([
        api('/api/sales'),
        api('/api/regional-comparison')
    ]);

    const rows = salesData;

    const regions = [
        ...new Set(
            rows.rows.map(row => row.kecamatan).filter(Boolean)
        )
    ];

    const channels = [
        ...new Set(
            rows.rows.map(row => row.jalur_penjualan).filter(Boolean)
        )
    ];

    // Filter kecamatan dan prediksi
    regions.forEach(value => {
        $('kecamatan').insertAdjacentHTML(
            'beforeend',
            `<option value="${value}">${value}</option>`
        );

        $('predictionKecamatan').insertAdjacentHTML(
            'beforeend',
            `<option value="${value}">${value}</option>`
        );

        $('wilayah1').insertAdjacentHTML(
            'beforeend',
            `<option value="${value}">${value}</option>`
        );

        $('wilayah2').insertAdjacentHTML(
            'beforeend',
            `<option value="${value}">${value}</option>`
        );
    });

    if (regions.length > 1) {
        $('wilayah1').value = regions[0];

        $('wilayah2').value =
            regions.find(value => value !== regions[0]) || '';
    }

    // Filter jalur penjualan
    channels.forEach(value => {
        $('jalur_penjualan').insertAdjacentHTML(
            'beforeend',
            `<option>${value}</option>`
        );

        $('predictionJalur').insertAdjacentHTML(
            'beforeend',
            `<option>${value}</option>`
        );
    });

    // Data perbandingan karakteristik wilayah
    regionalData.regions.forEach(value => {
        $('regionA').insertAdjacentHTML(
            'beforeend',
            `<option value="${value}">${value}</option>`
        );

        $('regionB').insertAdjacentHTML(
            'beforeend',
            `<option value="${value}">${value}</option>`
        );
    });

    regionalData.channels.forEach(value => {
        $('comparisonChannel').insertAdjacentHTML(
            'beforeend',
            `<option value="${value}">${value}</option>`
        );
    });

    $('coverageCounties').textContent =
        (regionalData.counties || [])
            .map(value => value.replace(/^Kabupaten\s+/i, ''))
            .join(', ');

    if (regionalData.regions.length > 1) {
        $('regionA').value =
            regionalData.regions.includes('Silaen')
                ? 'Silaen'
                : regionalData.regions[0];

        $('regionB').value =
            regionalData.regions.includes('Laguboti')
                ? 'Laguboti'
                : regionalData.regions.find(
                    value => value !== $('regionA').value
                );
    }

    // Event perbandingan wilayah A
    $('regionA').onchange = () => {
        if ($('regionA').value === $('regionB').value) {
            $('regionB').value =
                regionalData.regions.find(
                    value => value !== $('regionA').value
                ) || '';
        }

        categories();
    };

    // Event perbandingan wilayah B
    $('regionB').onchange = () => {
        if ($('regionB').value === $('regionA').value) {
            $('regionA').value =
                regionalData.regions.find(
                    value => value !== $('regionB').value
                ) || '';
        }

        categories();
    };

    $('comparisonChannel').onchange = categories;

    // Tukar wilayah A dan B
    $('swapRegions').onclick = () => {
        const regionA = $('regionA').value;

        $('regionA').value = $('regionB').value;
        $('regionB').value = regionA;

        categories();
    };
}

$('datasetFile').onchange = () => {
    $('uploadFileName').textContent =
        $('datasetFile').files[0]?.name || 'Belum ada file dipilih';
};

$('uploadForm').onsubmit = async event => {
    event.preventDefault();
    const formData = new FormData();
    formData.append('file', $('datasetFile').files[0]);
    $('uploadStatus').textContent = 'Mengunggah dataset...';
    $('uploadStatus').className = 'upload-status is-loading';
    const submitButton = $('uploadForm').querySelector('button');
    submitButton.disabled = true;

    try {
        const result = await api('/api/upload', {
            method: 'POST',
            body: formData
        });
        await loadOptions();
        $('uploadStatus').textContent =
            `${result.message} (${fmt(result.rows)} baris).`;
        $('uploadStatus').className = 'upload-status is-success';
        $('datasetFile').value = '';
        $('uploadFileName').textContent = 'Belum ada file dipilih';
        await load('quality');
    } catch (error) {
        $('uploadStatus').textContent = error.message;
        $('uploadStatus').className = 'upload-status is-error';
    } finally {
        submitButton.disabled = false;
    }
};

// ==========================================
// INITIALIZE DASHBOARD
// ==========================================

loadOptions().then(() => load('overview'));
