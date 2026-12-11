// ==========================================
// OVERVIEW DASHBOARD
// ==========================================

import { api, colors, fmt, money, params, $ } from '../core/api.js';
import { chart } from '../core/charts.js';

export async function overview() {
    const [
        summary,
        trends,
        regional,
        categories,
        quality
    ] = await Promise.all([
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

    $('kpis').innerHTML = cards.map(card => `
        <div class="kpi">
            <div class="kpi-label">${card[0]}</div>
            <div class="kpi-value">${card[1]}</div>
            <div class="kpi-sub">${card[2]}</div>
        </div>
    `).join('');

    chart('priceChart', 'line', trends.monthly.labels, [
        {
            label: 'Rata-rata',
            data: trends.monthly.average,
            borderColor: '#0d9488',
            backgroundColor: '#0d948822',
            fill: true
        },
        {
            label: 'Tertinggi',
            data: trends.monthly.highest,
            borderColor: '#f59e0b'
        },
        {
            label: 'Terendah',
            data: trends.monthly.lowest,
            borderColor: '#4f46e5'
        }
    ]);

    chart(
        'popChart',
        'bar',
        regional.map(row => row.kecamatan),
        [
            {
                label: 'Populasi',
                data: regional.map(row => row.populasi),
                backgroundColor: '#0d9488'
            },
            {
                label: 'Produksi',
                data: regional.map(row => row.produksi),
                backgroundColor: '#f59e0b'
            }
        ]
    );

    chart('catChart', 'doughnut', categories.labels, [
        {
            data: categories.jumlah,
            backgroundColor: colors
        }
    ]);

    $('qualityMini').innerHTML = `
        <div class="metric-row">
            <div class="metric">
                <small>Baris data</small>
                <b>${quality.total_baris}</b>
            </div>
            <div class="metric">
                <small>Temuan</small>
                <b>${quality.total_masalah}</b>
            </div>
        </div>
        <p class="${quality.total_masalah ? 'status-check' : 'status-valid'}">
            ${quality.total_masalah ? 'Perlu pemeriksaan' : 'Dataset valid'}
        </p>
    `;
}
