// ==========================================
// OVERVIEW DASHBOARD
// ==========================================

import { api, colors, fmt, money, params, $ } from '../core/api.js';
import { chart, horizontalChart } from '../core/charts.js';

function compactRupiah(value) {
    const amount = Number(value) || 0;
    if (amount >= 1_000_000_000) {
        return `Rp ${(amount / 1_000_000_000).toLocaleString('id-ID', {maximumFractionDigits: 2})} miliar`;
    }
    if (amount >= 1_000_000) {
        return `Rp ${(amount / 1_000_000).toLocaleString('id-ID', {maximumFractionDigits: 2})} juta`;
    }
    return money(amount);
}

function formatRupiahAxis(value) {
    if (value >= 1_000_000_000) {
        return `Rp ${(value / 1_000_000_000).toLocaleString('id-ID', {maximumFractionDigits: 1})} M`;
    }
    if (value >= 1_000_000) {
        return `Rp ${(value / 1_000_000).toLocaleString('id-ID', {maximumFractionDigits: 0})} jt`;
    }
    return `Rp ${fmt(value)}`;
}

function dashboardParams() {
    const query = params();
    query.delete('start');
    query.delete('end');
    return query;
}

function drilldownClick(selectionAtIndex) {
    return (_, elements, instance) => {
        const index = elements[0]?.index;
        if (index === undefined) return;
        const selection = selectionAtIndex(index, instance.data.labels[index]);
        openDashboardDrilldown(selection.title, selection.filter);
    };
}

function filterSelection(title, field) {
    return (index, label) => ({
        title: `${title} — ${label}`,
        filter: {field, value: label}
    });
}

function monthSelection(title, month) {
    const date = new Date(`${month}-01T00:00:00`);
    return {
        title: `${title} — ${date.toLocaleDateString('id-ID', {month: 'long', year: 'numeric'})}`,
        filter: {month}
    };
}

function escapeHTML(value) {
    return String(value ?? '—').replace(/[&<>"']/g, character => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    })[character]);
}

async function openDashboardDrilldown(title, filter) {
    const dialog = $('dashboardDrilldown');
    const query = dashboardParams();

    if (filter.month) {
        const [year, month] = filter.month.split('-').map(Number);
        const lastDay = new Date(year, month, 0).getDate();
        query.set('start', `${filter.month}-01`);
        query.set('end', `${filter.month}-${String(lastDay).padStart(2, '0')}`);
    } else {
        query.set(filter.field, filter.value);
    }

    $('drilldownTitle').textContent = title;
    $('drilldownDescription').textContent = 'Rincian transaksi dari data yang cocok dengan pilihan grafik.';
    $('drilldownError').className = 'alert d-none';
    $('drilldownSummary').innerHTML = '';
    $('drilldownTable').innerHTML = '';
    $('drilldownPagination').textContent = 'Memuat transaksi...';
    if (!dialog.open) dialog.showModal();

    try {
        const result = await api('/api/sales?' + query.toString());
        const rows = result.rows.sort((a, b) =>
            String(b.tanggal_penjualan).localeCompare(String(a.tanggal_penjualan))
        );
        const animals = rows.reduce((sum, row) => sum + Number(row.jumlah_ternak || 0), 0);
        const weight = rows.reduce((sum, row) => sum + Number(row.total_berat_kg || 0), 0);
        const revenue = rows.reduce((sum, row) => sum + Number(row.total_penjualan || 0), 0);
        const weightedPrice = weight
            ? rows.reduce((sum, row) =>
                sum + Number(row.harga_jual_per_kg || 0) * Number(row.total_berat_kg || 0), 0
            ) / weight
            : 0;
        const pageSize = 15;
        let currentPage = 1;

        $('drilldownSummary').innerHTML = [
            ['Transaksi', fmt(rows.length)],
            ['Ternak terjual', `${fmt(animals)} ekor`],
            ['Pendapatan', money(revenue)],
            ['Harga rata-rata/kg', money(weightedPrice)]
        ].map(([label, value]) => `
            <div class="drilldown-stat">
                <small>${label}</small>
                <strong>${value}</strong>
            </div>
        `).join('');

        const renderPage = () => {
            const pageCount = Math.max(1, Math.ceil(rows.length / pageSize));
            const start = (currentPage - 1) * pageSize;
            const pageRows = rows.slice(start, start + pageSize);
            $('drilldownTable').innerHTML = `
                <thead><tr>
                    <th>Tanggal</th><th>ID transaksi</th><th>Kecamatan</th>
                    <th>Jenis pembeli</th><th>Kategori</th><th>Ekor</th>
                    <th>Harga/kg</th><th>Pendapatan</th>
                </tr></thead>
                <tbody>${pageRows.length ? pageRows.map(row => `
                    <tr>
                        <td>${escapeHTML(row.tanggal_penjualan)}</td>
                        <td>${escapeHTML(row.id_transaksi)}</td>
                        <td>${escapeHTML(row.kecamatan)}</td>
                        <td>${escapeHTML(row.jenis_pembeli)}</td>
                        <td>${escapeHTML(row.kategori_berat)}</td>
                        <td>${fmt(row.jumlah_ternak)}</td>
                        <td>${money(row.harga_jual_per_kg)}</td>
                        <td>${money(row.total_penjualan)}</td>
                    </tr>
                `).join('') : '<tr><td colspan="8">Tidak ada transaksi yang cocok.</td></tr>'}</tbody>
            `;
            $('drilldownPagination').innerHTML = `
                <button id="drilldownPrevious" class="btn btn-light" ${currentPage === 1 ? 'disabled' : ''}>
                    <i class="bi bi-chevron-left" aria-hidden="true"></i> Sebelumnya
                </button>
                <span>${rows.length ? `${fmt(start + 1)}–${fmt(Math.min(start + pageSize, rows.length))} dari ${fmt(rows.length)} transaksi` : '0 transaksi'}</span>
                <button id="drilldownNext" class="btn btn-light" ${currentPage === pageCount ? 'disabled' : ''}>
                    Berikutnya <i class="bi bi-chevron-right" aria-hidden="true"></i>
                </button>
            `;
            $('drilldownPrevious').onclick = () => {
                currentPage--;
                renderPage();
            };
            $('drilldownNext').onclick = () => {
                currentPage++;
                renderPage();
            };
        };
        renderPage();
    } catch (error) {
        $('drilldownError').textContent = `Gagal memuat rincian transaksi: ${error.message}`;
        $('drilldownError').className = 'alert alert-danger';
        $('drilldownPagination').textContent = '';
    }
}

export async function overview() {
    const query = dashboardParams().toString();
    const queryString = query ? `?${query}` : '';
    const [
        summary,
        trends,
        regional,
        categories,
        channels,
        buyerTrends,
        quality
    ] = await Promise.all([
        api('/api/summary' + queryString),
        api('/api/price-trends' + queryString),
        api('/api/regional-analysis' + queryString),
        api('/api/animal-categories' + queryString),
        api('/api/sales-channels' + queryString),
        api('/api/sales-channel-trends' + queryString),
        api('/api/data-quality')
    ]);

    $('drilldownClose').onclick = () => $('dashboardDrilldown').close();
    $('dashboardDrilldown').onclick = event => {
        if (event.target === $('dashboardDrilldown')) {
            $('dashboardDrilldown').close();
        }
    };

    const cards = [
        ['bi-cash-stack', 'Pendapatan total', compactRupiah(summary.total_pendapatan), 'dari penjualan', money(summary.total_pendapatan)],
        ['bi-receipt', 'Total transaksi', fmt(summary.total_transaksi), 'transaksi tercatat'],
        ['bi-piggy-bank', 'Ternak terjual', fmt(summary.total_babi_terjual), 'ekor'],
        ['bi-tag', 'Rata-rata harga/kg', money(summary.rata_harga_kg), 'rata-rata tertimbang']
    ];

    $('kpis').innerHTML = cards.map(card => `
        <article class="kpi" ${card[4] ? `title="${card[4]}"` : ''}>
            <span class="kpi-icon"><i class="bi ${card[0]}" aria-hidden="true"></i></span>
            <div class="kpi-copy">
                <div class="kpi-label">${card[1]}</div>
                <div class="kpi-value">${card[2]}</div>
                <div class="kpi-sub">${card[3]}</div>
            </div>
        </article>
    `).join('');

    const monthLabels = {
        Jan: 'Jan', Feb: 'Feb', Mar: 'Mar', Apr: 'Apr',
        May: 'Mei', Jun: 'Jun', Jul: 'Jul', Aug: 'Agu',
        Sep: 'Sep', Oct: 'Okt', Nov: 'Nov', Dec: 'Des'
    };
    const trendYear = trends.monthly.year
        || buyerTrends[0]?.data[0]?.bulan.slice(0, 4)
        || String(new Date().getFullYear());
    const priceMonths = trends.monthly.labels.map((_, index) =>
        `${trendYear}-${String(index + 1).padStart(2, '0')}`
    );

    chart('priceChart', 'line', trends.monthly.labels.map(
        label => monthLabels[label] || label
    ), [
        {
            label: 'Rata-rata (Rp/kg)',
            data: trends.monthly.average,
            borderColor: '#1683e8',
            backgroundColor: 'rgba(22,131,232,.14)',
            fill: true,
            tension: 0.25,
            pointRadius: 3
        },
        {
            label: 'Tertinggi (Rp/kg)',
            data: trends.monthly.highest,
            borderColor: '#ef6b95',
            tension: 0.25,
            pointRadius: 3
        },
        {
            label: 'Terendah (Rp/kg)',
            data: trends.monthly.lowest,
            borderColor: '#f49a19',
            tension: 0.25,
            pointRadius: 3
        }
    ], {
        maintainAspectRatio: false,
        scales: {
            y: {ticks: {callback: value => `Rp ${fmt(value)}`}},
            x: {grid: {display: false}}
        },
        onClick: drilldownClick(index =>
            monthSelection('Harga per bulan', priceMonths[index])
        )
    });

    const sortedRegions = [...regional].sort(
        (a, b) => b.transaksi - a.transaksi
    );

    horizontalChart(
        'regionChart',
        'Transaksi',
        sortedRegions,
        'transaksi',
        fmt,
        {onClick: drilldownClick(filterSelection('Transaksi per kecamatan', 'kecamatan'))}
    );
    horizontalChart(
        'regionAnimalsChart',
        'Ternak terjual',
        sortedRegions,
        'jumlah_ternak',
        fmt,
        {onClick: drilldownClick(filterSelection('Ternak terjual per kecamatan', 'kecamatan'))}
    );
    horizontalChart(
        'regionRevenueChart',
        'Pendapatan',
        sortedRegions,
        'total_pendapatan',
        formatRupiahAxis,
        {onClick: drilldownClick(filterSelection('Pendapatan per kecamatan', 'kecamatan'))}
    );

    chart('catChart', 'doughnut', categories.labels, [
        {
            label: 'Babi terjual',
            data: categories.jumlah,
            backgroundColor: colors,
            borderWidth: 0,
            hoverOffset: 6
        }
    ], {onClick: drilldownClick(filterSelection('Kategori ternak', 'kategori_berat'))});

    const genders = Object.entries(categories.gender || {});
    chart('genderChart', 'doughnut', genders.map(([label]) => label), [
        {
            label: 'Ternak terjual',
            data: genders.map(([, count]) => count),
            backgroundColor: ['#0d9488', '#f59e0b'],
            borderWidth: 0,
            hoverOffset: 6
        }
    ], {onClick: drilldownClick(filterSelection('Jenis kelamin ternak', 'jenis_kelamin'))});

    const sortedChannels = [...channels].sort(
        (a, b) => b.jumlah_babi - a.jumlah_babi
    );
    chart('buyerChart', 'doughnut', sortedChannels.map(row => row.jenis_pembeli), [
        {
            label: 'Ternak terjual',
            data: sortedChannels.map(row => row.jumlah_babi),
            backgroundColor: ['#0d9488', '#1683e8', '#f59e0b', '#8b5cf6', '#ef6b95'],
            borderWidth: 0,
            hoverOffset: 6
        }
    ], {onClick: drilldownClick(filterSelection('Jenis pembeli', 'jenis_pembeli'))});

    const months = buyerTrends[0]?.data.map(row => row.bulan) || [];
    const monthlyTotals = new Map(months.map(month => [
        month,
        {transactions: 0, animals: 0}
    ]));
    buyerTrends.forEach(buyer => {
        buyer.data.forEach(row => {
            const totals = monthlyTotals.get(row.bulan);
            if (!totals) return;
            totals.transactions += Number(row.transaksi || 0);
            totals.animals += Number(row.jumlah_ternak || 0);
        });
    });
    const monthlyAxisLabels = months.map(month => {
        const date = new Date(`${month}-01T00:00:00`);
        return date.toLocaleDateString('id-ID', {month: 'short'});
    });

    const monthDrilldown = metric => drilldownClick(index =>
        monthSelection(metric, months[index])
    );

    chart('monthlyTransactionChart', 'bar', monthlyAxisLabels, [
        {
            label: 'Transaksi',
            data: months.map(month => monthlyTotals.get(month).transactions),
            backgroundColor: '#0d9488',
            borderRadius: 5
        }
    ], {
        maintainAspectRatio: false,
        onClick: monthDrilldown('Transaksi per bulan')
    });

    chart('monthlyAnimalsChart', 'bar', monthlyAxisLabels, [
        {
            label: 'Ternak terjual',
            data: months.map(month => monthlyTotals.get(month).animals),
            backgroundColor: '#f59e0b',
            borderRadius: 5
        }
    ], {
        maintainAspectRatio: false,
        onClick: monthDrilldown('Ternak terjual per bulan')
    });

    const buyerPriceRows = [...channels]
        .filter(row => row.harga_rata_rata !== null && row.harga_rata_rata !== undefined)
        .sort((a, b) => b.harga_rata_rata - a.harga_rata_rata)
        .map(row => ({
            kecamatan: row.jenis_pembeli,
            harga_rata_rata: row.harga_rata_rata
        }));
    horizontalChart(
        'buyerPriceChart',
        'Harga rata-rata/kg',
        buyerPriceRows,
        'harga_rata_rata',
        value => `Rp ${fmt(value)}`,
        {onClick: drilldownClick(filterSelection('Harga rata-rata per jenis pembeli', 'jenis_pembeli'))}
    );

    const validChecks = quality.checks.filter(
        check => check.status === 'Valid'
    ).length;
    const hasIssues = quality.total_masalah > 0;
    $('qualityMini').classList.toggle('has-issues', hasIssues);
    $('qualityMini').innerHTML = `
        <span class="overview-quality-icon">
            <i class="bi ${hasIssues ? 'bi-exclamation-triangle' : 'bi-shield-check'}" aria-hidden="true"></i>
        </span>
        <span class="overview-quality-copy">
            <strong>${hasIssues ? 'Dataset perlu ditinjau' : 'Dataset valid'}</strong>
            <small>${fmt(quality.total_baris)} baris data · ${fmt(quality.total_masalah)} temuan · ${validChecks}/${quality.checks.length} pemeriksaan valid</small>
        </span>
        <span class="overview-quality-link">Lihat kualitas data <i class="bi bi-arrow-right" aria-hidden="true"></i></span>
    `;
    $('qualityMini').onclick = event => {
        event.preventDefault();
        document.querySelector('nav a[data-page="quality"]').click();
    };
}
