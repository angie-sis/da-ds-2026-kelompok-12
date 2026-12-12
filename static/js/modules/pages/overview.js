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
        ['Total transaksi', fmt(summary.total_transaksi), 'transaksi tercatat'],
        ['Babi terjual', fmt(summary.total_babi_terjual), 'ekor'],
        ['Harga rata-rata/kg', money(summary.rata_harga_kg), 'rata-rata tertimbang'],
        ['Kecamatan', fmt(summary.jumlah_kecamatan), 'wilayah tersedia']
    ];

    $('kpis').innerHTML = cards.map(card => `
        <div class="kpi">
            <div class="kpi-label">${card[0]}</div>
            <div class="kpi-value">${card[1]}</div>
            <div class="kpi-sub">${card[2]}</div>
        </div>
    `).join('');

    const monthLabels = {
        Jan: 'Jan', Feb: 'Feb', Mar: 'Mar', Apr: 'Apr',
        May: 'Mei', Jun: 'Jun', Jul: 'Jul', Aug: 'Agu',
        Sep: 'Sep', Oct: 'Okt', Nov: 'Nov', Dec: 'Des'
    };

    chart('priceChart', 'line', trends.monthly.labels.map(
        label => monthLabels[label] || label
    ), [
        {
            label: 'Rata-rata (Rp/kg)',
            data: trends.monthly.average,
            borderColor: '#0d9488',
            backgroundColor: '#0d948822',
            fill: true,
            tension: 0.3
        },
        {
            label: 'Tertinggi (Rp/kg)',
            data: trends.monthly.highest,
            borderColor: '#f59e0b',
            borderDash: [6, 4],
            pointRadius: 2
        },
        {
            label: 'Terendah (Rp/kg)',
            data: trends.monthly.lowest,
            borderColor: '#4f46e5',
            borderDash: [6, 4],
            pointRadius: 2
        }
    ], {maintainAspectRatio: false});

    const sortedRegions = [...regional].sort(
        (a, b) => b.transaksi - a.transaksi
    );

    chart('regionChart', 'bar', sortedRegions.map(row => row.kecamatan), [
        {
            label: 'Transaksi',
            data: sortedRegions.map(row => row.transaksi),
            backgroundColor: '#0d9488',
            borderRadius: 5
        },
        {
            label: 'Babi terjual',
            data: sortedRegions.map(row => row.jumlah_ternak),
            backgroundColor: '#f59e0b',
            borderRadius: 5
        }
    ]);

    chart('catChart', 'doughnut', categories.labels, [
        {
            label: 'Babi terjual',
            data: categories.jumlah,
            backgroundColor: colors,
            borderWidth: 0,
            hoverOffset: 6
        }
    ]);

    const validChecks = quality.checks.filter(
        check => check.status === 'Valid'
    ).length;
    const checksNeedingReview = quality.checks.length - validChecks;

    chart('qualityChart', 'doughnut', [
        'Pemeriksaan valid',
        'Perlu pemeriksaan'
    ], [
        {
            data: [validChecks, checksNeedingReview],
            backgroundColor: ['#0d9488', '#ef6b6b'],
            borderWidth: 0,
            hoverOffset: 6
        }
    ], {maintainAspectRatio: false});

    $('qualityMini').innerHTML = `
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
        <p>${validChecks} dari ${quality.checks.length} pemeriksaan berstatus valid.</p>
        <p class="${quality.total_masalah ? 'status-check' : 'status-valid'}">
            ${quality.total_masalah ? 'Perlu pemeriksaan' : 'Dataset valid'}
        </p>
    `;
}
