
import { api, fmt, updateExportLinks, $ } from './core/api.js';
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
    $('pageSubtitle').textContent = page === 'trends'
        ? 'Mengamati pola dan perubahan harga Sus scrofa berdasarkan waktu, wilayah, dan jenis pembeli.'
        : '';
    $('pageSubtitle').classList.toggle('d-none', page !== 'trends');
    $('globalFilters').classList.toggle('price-filters', page === 'trends');
    $('globalFilters').classList.toggle('dashboard-filters', page === 'overview');
    $('applyFilters').classList.toggle('d-none', page !== 'trends');
    document.querySelector('main').classList.toggle('price-page', page === 'trends');
    document.querySelector('.shell').classList.toggle('price-page', page === 'trends');

    $('pageHeader').classList.toggle('d-none', page === 'categories');

    $('globalFilters').classList.toggle(
        'd-none',
        page === 'categories' || page === 'prediction'
    );

    $('kecamatanFilter').classList.toggle(
        'd-none',
        page === 'population'
    );

    $('salesChannelFilter').classList.toggle(
        'd-none',
        page === 'market'
    );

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
        $('weeklyChartMonth').value = $('weeklyMonth').value;
        load('trends');
    }
};

$('weeklyChartMonth').onchange = () => {
    if ($('trends').classList.contains('active')) {
        $('weeklyMonth').value = $('weeklyChartMonth').value;
        load('trends');
    }
};

$('monthlyYear').onchange = () => {
    if ($('trends').classList.contains('active')) {
        load('trends');
    }
};

$('reset').onclick = () => {
    ['start', 'end', 'kecamatan', 'jalur_penjualan'].forEach(id => {
        $(id).value = '';
    });
    ['weeklyMonth', 'weeklyChartMonth'].forEach(id => {
        $(id).value = '';
    });
    $('monthlyYear').value = '';

    updateExportLinks();
    load(document.querySelector('.page.active').id);
};

$('applyFilters').onclick = () => {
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

function replaceOptions(select, placeholder, values) {
    const selected = select.value;
    select.replaceChildren(new Option(placeholder, ''));
    values.forEach(value => select.add(new Option(value, value)));
    if (values.includes(selected)) select.value = selected;
}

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
    const buyers = [
        ...new Set(
            rows.rows.map(row => row.jenis_pembeli).filter(Boolean)
        )
    ].sort((a, b) => a.localeCompare(b, 'id'));
    const counties = [
        ...new Set(
            rows.rows.map(row => row.kabupaten).filter(Boolean)
        )
    ].sort((a, b) => a.localeCompare(b, 'id'));
    const buyerFilter = $('jalur_penjualan');
    const selectedBuyer = buyerFilter.value;
    buyerFilter.replaceChildren(new Option('Semua jenis', ''));
    buyers.forEach(value => buyerFilter.add(new Option(value, value)));
    if (buyers.includes(selectedBuyer)) buyerFilter.value = selectedBuyer;

    replaceOptions(
        $('predictionKabupaten'),
        'Pilih kabupaten',
        counties
    );
    const populatePredictionDistricts = () => {
        const districts = [
            ...new Set(
                rows.rows
                    .filter(row => row.kabupaten === $('predictionKabupaten').value)
                    .map(row => row.kecamatan)
                    .filter(Boolean)
            )
        ].sort((a, b) => a.localeCompare(b, 'id'));
        replaceOptions(
            $('predictionKecamatan'),
            'Pilih kecamatan',
            districts
        );
    };
    $('predictionKabupaten').onchange = populatePredictionDistricts;
    populatePredictionDistricts();
    replaceOptions(
        $('predictionJenisPembeli'),
        'Pilih jenis pembeli',
        buyers
    );
    replaceOptions(
        $('predictionJenisKelamin'),
        'Pilih jenis kelamin',
        [...new Set(rows.rows.map(row => row.jenis_kelamin).filter(Boolean))]
            .sort((a, b) => a.localeCompare(b, 'id'))
    );
    replaceOptions(
        $('predictionRas'),
        'Pilih ras ternak',
        [...new Set(rows.rows.map(row => row.ras_ternak).filter(Boolean))]
            .sort((a, b) => a.localeCompare(b, 'id'))
    );

    regions.forEach(value => {
        $('kecamatan').insertAdjacentHTML(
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

    $('regionA').onchange = () => {
        if ($('regionA').value === $('regionB').value) {
            $('regionB').value =
                regionalData.regions.find(
                    value => value !== $('regionA').value
                ) || '';
        }

        categories();
    };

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

loadOptions().then(() => load('overview'));
