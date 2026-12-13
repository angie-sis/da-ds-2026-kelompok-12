// ==========================================
// SALES DATA
// ==========================================

import { api, fmt, money, params, $ } from '../core/api.js';
import { table } from '../core/charts.js';

let salesRows = [];
let salesPage = 1;

const displayText = value => value === null || value === undefined || value === ''
    ? '—'
    : value;
const displayNumber = value => value === null || value === undefined
    ? '—'
    : Number(value).toLocaleString('id-ID', {maximumFractionDigits: 1});
const displayMoney = value => value === null || value === undefined
    ? '—'
    : money(value);

export function renderSales() {
    const query = ($('search').value || '').trim().toLocaleLowerCase();

    const rows = salesRows.filter(row =>
        [
            row.id_transaksi,
            row.tanggal_penjualan,
            row.id_peternakan,
            row.kabupaten,
            row.kecamatan,
            row.jenis_pembeli,
            row.jenis_kelamin,
            row.ras_ternak,
            row.kategori_berat
        ].some(value =>
            String(value ?? '').toLocaleLowerCase().includes(query)
        )
    );

    const pageSize = 25;
    const pageCount = Math.max(1, Math.ceil(rows.length / pageSize));
    salesPage = Math.min(salesPage, pageCount);
    const start = (salesPage - 1) * pageSize;
    const pageRows = rows.slice(start, start + pageSize);
    const totals = salesRows.reduce((result, row) => ({
        animals: result.animals + Number(row.jumlah_ternak || 0),
        weight: result.weight + Number(row.total_berat_kg || 0)
    }), {animals: 0, weight: 0});
    const averageWeight = totals.animals ? totals.weight / totals.animals : null;
    const regionCount = new Set(
        salesRows.map(row => row.kecamatan).filter(Boolean)
    ).size;

    $('salesSummary').innerHTML = [
        ['bi-receipt', 'Total transaksi', fmt(salesRows.length), 'Sesuai filter aktif'],
        ['bi-piggy-bank', 'Ternak terjual', fmt(totals.animals), 'ekor'],
        ['bi-speedometer2', 'Rata-rata berat', averageWeight === null ? '—' : `${displayNumber(averageWeight)} kg`, 'per ekor'],
        ['bi-geo-alt', 'Wilayah tercakup', fmt(regionCount), 'kecamatan']
    ].map(([icon, label, value, note]) =>
        `<article class="sales-stat"><span class="sales-stat-icon"><i class="bi ${icon}" aria-hidden="true"></i></span><div><small>${label}</small><strong>${value}</strong><span>${note}</span></div></article>`
    ).join('');

    table(
        'salesTable',
        [
            'ID transaksi',
            'Tanggal',
            'ID peternakan',
            'Kecamatan',
            'Jenis pembeli',
            'Jumlah ternak',
            'Berat total',
            'Harga/kg',
            'Total penjualan'
        ],
        pageRows.map(row => [
            displayText(row.id_transaksi),
            displayText(row.tanggal_penjualan),
            displayText(row.id_peternakan),
            displayText(row.kecamatan),
            displayText(row.jenis_pembeli),
            displayNumber(row.jumlah_ternak),
            row.total_berat_kg === null || row.total_berat_kg === undefined
                ? '—'
                : `${displayNumber(row.total_berat_kg)} kg`,
            displayMoney(row.harga_jual_per_kg),
            displayMoney(row.total_penjualan)
        ])
    );

    if (!pageRows.length) {
        $('salesTable').querySelector('tbody').innerHTML =
            '<tr><td class="sales-empty" colspan="9">Tidak ada transaksi yang cocok. Coba ubah kata pencarian atau filter.</td></tr>';
    }

    const shownStart = rows.length ? start + 1 : 0;
    $('salesResultCount').textContent =
        `Menampilkan ${fmt(shownStart)}–${fmt(Math.min(start + pageSize, rows.length))} dari ${fmt(rows.length)} transaksi${query ? ' ditemukan' : ''}`;
    $('pagination').innerHTML = `
        <button id="salesPrevious" class="btn btn-light" ${salesPage === 1 ? 'disabled' : ''}>
            <i class="bi bi-chevron-left" aria-hidden="true"></i> Sebelumnya
        </button>
        <span>Halaman ${fmt(salesPage)} dari ${fmt(pageCount)}</span>
        <button id="salesNext" class="btn btn-light" ${salesPage === pageCount ? 'disabled' : ''}>
            Berikutnya <i class="bi bi-chevron-right" aria-hidden="true"></i>
        </button>
    `;
    $('salesPrevious').onclick = () => {
        salesPage--;
        renderSales();
    };
    $('salesNext').onclick = () => {
        salesPage++;
        renderSales();
    };
}

export async function sales() {
    salesRows = (await api('/api/sales?' + params())).rows;
    salesPage = 1;
    renderSales();
}
