// ==========================================
// PRICE TREND ANALYSIS
// ==========================================

import { api, money, trendParams } from '../core/api.js';
import { chart, table } from '../core/charts.js';

export async function trends() {
    const data = await api('/api/price-trends?' + trendParams());

    const datasets = period => [
        {
            label: 'Rata-rata',
            data: period.average,
            fill: true
        },
        {
            label: 'Tertinggi',
            data: period.highest
        },
        {
            label: 'Terendah',
            data: period.lowest
        }
    ];

    chart(
        'trendChart',
        'line',
        data.weekly.labels,
        datasets(data.weekly)
    );

    chart(
        'trendMonthlyChart',
        'line',
        data.monthly.labels,
        datasets(data.monthly)
    );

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
