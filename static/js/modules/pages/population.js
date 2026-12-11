// ==========================================
// REGIONAL / POPULATION COMPARISON
// ==========================================

import { fmt, money, pythonApi, $ } from '../core/api.js';
import { horizontalChart, table } from '../core/charts.js';

export async function population() {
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
        if ($(id).value) query.set(id, $(id).value);
    });

    query.set('wilayah1', wilayah1);
    query.set('wilayah2', wilayah2);

    const result = await pythonApi('/api/area-comparison?' + query);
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
        [
            'Kecamatan',
            'Transaksi',
            'Harga Rata-rata/kg',
            'Populasi',
            'Produksi Bulanan'
        ],
        data.map(row => [
            row.kecamatan,
            fmt(row.transaksi),
            money(row.harga_rata_rata),
            fmt(row.populasi),
            fmt(row.produksi)
        ])
    );
}
