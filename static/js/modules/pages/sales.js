// ==========================================
// SALES DATA
// ==========================================

import { api, fmt, money, params, $ } from '../core/api.js';
import { table } from '../core/charts.js';

let salesRows = [];
let salesPage = 1;

export function renderSales() {
    const query = ($('search').value || '').trim().toLocaleLowerCase();

    const rows = salesRows.filter(row =>
        [
            row.id_transaksi,
            row.id_peternak,
            row.id_pembeli,
            row.tanggal_jual,
            row.kecamatan,
            row.jalur_penjualan
        ].some(value =>
            String(value ?? '').toLocaleLowerCase().includes(query)
        )
    );

    const pageSize = 25;
    const pageCount = Math.max(1, Math.ceil(rows.length / pageSize));
    salesPage = Math.min(salesPage, pageCount);
    const start = (salesPage - 1) * pageSize;
    const pageRows = rows.slice(start, start + pageSize);
    const totalPigs = salesRows.reduce(
        (total, row) => total + Number(row.jumlah_babi || 0),
        0
    );
    const averageWeight = salesRows.length
        ? salesRows.reduce(
            (total, row) => total + Number(row.berat_rata_rata_kg || 0),
            0
        ) / salesRows.length
        : 0;
    const regionCount = new Set(
        salesRows.map(row => row.kecamatan).filter(Boolean)
    ).size;

    $('salesSummary').innerHTML = [
        ['bi-receipt', 'Total transaksi', fmt(salesRows.length), 'Sesuai filter aktif'],
        ['bi-piggy-bank', 'Babi terjual', fmt(totalPigs), 'ekor'],
        ['bi-speedometer2', 'Rata-rata berat', `${averageWeight.toLocaleString('id-ID', {maximumFractionDigits: 1})} kg`, 'per transaksi'],
        ['bi-geo-alt', 'Wilayah tercakup', fmt(regionCount), 'kecamatan']
    ].map(([icon, label, value, note]) =>
        `<article class="sales-stat"><span class="sales-stat-icon"><i class="bi ${icon}" aria-hidden="true"></i></span><div><small>${label}</small><strong>${value}</strong><span>${note}</span></div></article>`
    ).join('');

    table(
        'salesTable',
        [
            'ID',
            'Tanggal',
            'Peternak',
            'Kecamatan',
            'Jalur',
            'Jumlah',
            'Berat',
            'Harga/kg',
            'Harga/ekor'
        ],
        pageRows.map(row => [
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
