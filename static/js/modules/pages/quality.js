// ==========================================
// DATA QUALITY
// ==========================================

import { api, fmt, $ } from '../core/api.js';
import { table } from '../core/charts.js';

export async function quality() {
    const data = await api('/api/data-quality');

    $('qualityCards').innerHTML = [
        ['Total baris', data.total_baris],
        ['Total temuan', data.total_masalah],
        ['Jalur tersedia', data.channel_available]
    ].map(item => `
        <div class="quality-card">
            <div class="kpi-value">${fmt(item[1])}</div>
            ${item[0]}
        </div>
    `).join('');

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
