const API_BASE = document.querySelector('meta[name="api-base"]')?.content.trim()
    || window.location.origin;

export const $ = id => document.getElementById(id);
export const money = value => new Intl.NumberFormat('id-ID', {style: 'currency', currency: 'IDR', maximumFractionDigits: 0}).format(value || 0);
export const fmt = value => new Intl.NumberFormat('id-ID').format(value || 0);
export const colors = ['#0d9488', '#f59e0b', '#4f46e5', '#ef6b6b'];

const filterParameter = id =>
    id === 'jalur_penjualan' ? 'jenis_pembeli' : id;

export const params = () => {
    const result = new URLSearchParams();
    ['start', 'end', 'kecamatan', 'jalur_penjualan'].forEach(id => {
        if ($(id).value) result.set(filterParameter(id), $(id).value);
    });
    return result;
};

const exportLinks = [...document.querySelectorAll('a[href^="/api/export/"]')];
exportLinks.forEach(link => {
    link.dataset.apiPath = link.getAttribute('href');
});

export function updateExportLinks() {
    const query = params().toString();

    exportLinks.forEach(link => {
        link.href = API_BASE + link.dataset.apiPath + (query ? '?' + query : '');
    });
}

updateExportLinks();

export function trendParams() {
    const result = new URLSearchParams();

    ['kecamatan', 'jalur_penjualan'].forEach(id => {
        if ($(id).value) result.set(filterParameter(id), $(id).value);
    });

    if ($('weeklyMonth').value) {
        result.set('weekly_month', $('weeklyMonth').value);
    }
    if ($('monthlyYear').value) {
        result.set('monthly_year', $('monthlyYear').value);
    }

    return result;
}

export function marketParams() {
    const result = new URLSearchParams();

    ['start', 'end', 'kecamatan'].forEach(id => {
        if ($(id).value) result.set(id, $(id).value);
    });

    return result;
}

async function request(base, url, options) {
    const response = await fetch(base + url, options);
    const data = await response.json();

    if (!response.ok) {
        throw Error(data.error || 'Permintaan gagal');
    }

    return data;
}

export const api = (url, options) => request(API_BASE, url, options);
export const pythonApi = (url, options) =>
    request(window.location.origin, url, options);
;
