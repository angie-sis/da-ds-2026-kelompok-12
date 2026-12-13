// ==========================================
// PRICE TREND ANALYSIS
// ==========================================

import { $, api, fmt, money, trendParams } from '../core/api.js';
import { chart, table } from '../core/charts.js';

export async function trends() {
    const data = await api('/api/price-trends?' + trendParams());

    document.querySelectorAll('[data-price-view]').forEach(button => {
        button.onclick = () => {
            document.querySelectorAll('[data-price-view]').forEach(item =>
                item.classList.toggle('active', item === button)
            );
            if (button.dataset.priceView === 'regional') {
                document.querySelector('nav a[data-page="population"]').click();
                return;
            }
            const target = button.dataset.priceView === 'calendar'
                ? $('dailyPriceCard')
                : document.querySelector('.price-trend-grid');
            target.scrollIntoView({behavior: 'smooth', block: 'start'});
        };
    });

    const finite = values => values.filter(value => value !== null && value !== undefined);
    const weeklyAverage = finite(data.weekly.average);
    const weeklyHighest = finite(data.weekly.highest);
    const weeklyLowest = finite(data.weekly.lowest);
    const prices = data.rows.map(row => Number(row.harga_jual_per_kg || 0)).filter(Boolean);
    const totalWeight = data.rows.reduce((sum, row) => sum + Number(row.total_berat_kg || 0), 0);
    const averagePrice = totalWeight
        ? Math.round(data.rows.reduce((sum, row) =>
            sum + Number(row.harga_jual_per_kg || 0) * Number(row.total_berat_kg || 0), 0
        ) / totalWeight)
        : weeklyAverage.length
            ? Math.round(weeklyAverage.reduce((sum, value) => sum + value, 0) / weeklyAverage.length)
            : 0;
    const highestPrice = prices.length ? Math.max(...prices) : (weeklyHighest.length ? Math.max(...weeklyHighest) : 0);
    const lowestPrice = prices.length ? Math.min(...prices) : (weeklyLowest.length ? Math.min(...weeklyLowest) : 0);
    const monthlyValues = data.monthly.average.filter(value => value !== null && value !== undefined);
    let monthlyChange = 0;
    if (monthlyValues.length > 1) {
        const previous = monthlyValues[monthlyValues.length - 2];
        monthlyChange = previous
            ? ((monthlyValues[monthlyValues.length - 1] - previous) / previous) * 100
            : 0;
    }

    $('priceStats').innerHTML = [
        ['bi-tag', 'Harga Rata-rata', `Rp ${fmt(averagePrice)}<small>/kg</small>`, 'periode terpilih'],
        ['bi-arrow-up-right', 'Harga Tertinggi', `Rp ${fmt(highestPrice)}<small>/kg</small>`, 'periode terpilih'],
        ['bi-arrow-down-right', 'Harga Terendah', `Rp ${fmt(lowestPrice)}<small>/kg</small>`, 'periode terpilih'],
        ['bi-calendar3', 'Perubahan Bulanan', `${monthlyChange >= 0 ? '+' : ''}${monthlyChange.toFixed(2)}%`, 'dibanding bulan sebelumnya']
    ].map(([icon, label, value, note], index) => `
        <article class="price-stat ${index === 3 ? `change ${monthlyChange < 0 ? 'negative' : ''}` : ''}">
            <span class="price-stat-icon"><i class="bi ${icon}"></i></span>
            <div class="price-stat-copy">
                <small>${label}</small>
                <strong>${value}</strong>
                <span>${note}</span>
            </div>
        </article>
    `).join('');

    renderCalendar(data.rows);

    const weeklyMonthValue = $('weeklyMonth').value
        || (data.rows[0]?.tanggal_penjualan || '').slice(0, 7);
    if (weeklyMonthValue) {
        $('weeklyMonth').value = weeklyMonthValue;
        $('weeklyChartMonth').value = weeklyMonthValue;
    }

    const monthlyYear = $('monthlyYear').value || String(
        data.monthly.year || data.years[data.years.length - 1] || ''
    );
    $('monthlyYear').innerHTML = data.years.map(year =>
        `<option value="${year}">${year}</option>`
    ).join('');
    $('monthlyYear').value = monthlyYear;

    const datasets = period => [
        {
            label: 'Rata-rata',
            data: period.average,
            borderColor: '#1683e8',
            backgroundColor: 'rgba(22,131,232,.16)',
            fill: true,
            tension: .25,
            pointRadius: 3
        },
        {
            label: 'Tertinggi',
            data: period.highest,
            borderColor: '#ef6b95',
            backgroundColor: 'rgba(239,107,149,.05)',
            tension: .25,
            pointRadius: 3
        },
        {
            label: 'Terendah',
            data: period.lowest,
            borderColor: '#f49a19',
            backgroundColor: 'rgba(244,154,25,.08)',
            tension: .25,
            pointRadius: 3
        }
    ];

    chart(
        'trendChart',
        'line',
        data.weekly.labels,
        datasets(data.weekly),
        {
            maintainAspectRatio: false,
            plugins: { legend: { position: 'bottom' } },
            scales: {
                y: { ticks: { callback: value => `Rp ${fmt(value)}` } },
                x: { grid: { display: false } }
            }
        }
    );

    chart(
        'trendMonthlyChart',
        'line',
        data.monthly.labels,
        datasets(data.monthly),
        {
            maintainAspectRatio: false,
            plugins: { legend: { position: 'bottom' } },
            scales: {
                y: { ticks: { callback: value => `Rp ${fmt(value)}` } },
                x: { grid: { display: false } }
            }
        }
    );

    table(
        'trendTable',
        ['Tanggal', 'Kecamatan', 'Jalur', 'Harga/kg', 'Berat'],
        data.rows.slice(-25).reverse().map(row => [
            row.tanggal_penjualan,
            row.kecamatan,
            row.jenis_pembeli || 'Belum tersedia',
            money(row.harga_jual_per_kg),
            `${fmt(row.total_berat_kg)} kg`
        ])
    );
}

function renderCalendar(rows) {
    const monthValue = $('weeklyMonth').value;
    const firstDate = monthValue
        ? new Date(`${monthValue}-01T00:00:00`)
        : rows.length
            ? new Date(`${rows[0].tanggal_penjualan}T00:00:00`)
            : new Date();
    const year = firstDate.getFullYear();
    const month = firstDate.getMonth();
    const daysInMonth = new Date(year, month + 1, 0).getDate();

    const dayRows = new Map();
    rows.forEach(row => {
        const date = row.tanggal_penjualan?.slice(0, 10);
        if (!date) return;
        if (!dayRows.has(date)) dayRows.set(date, []);
        dayRows.get(date).push(row);
    });

    const dayPrices = new Map();
    dayRows.forEach((items, date) => {
        const totalWeight = items.reduce((sum, row) => sum + Number(row.total_berat_kg || 0), 0);
        const weighted = totalWeight
            ? items.reduce((sum, row) => sum + Number(row.harga_jual_per_kg || 0) * Number(row.total_berat_kg || 0), 0) / totalWeight
            : items.reduce((sum, row) => sum + Number(row.harga_jual_per_kg || 0), 0) / items.length;
        dayPrices.set(date, Math.round(weighted));
    });

    const prices = [...dayPrices.values()].sort((a, b) => a - b);
    const low = prices.length ? prices[0] : 0;
    const high = prices.length ? prices[prices.length - 1] : 0;
    const lowBound = prices.length ? prices[Math.floor((prices.length - 1) / 3)] : 0;
    const highBound = prices.length ? prices[Math.floor((prices.length - 1) * 2 / 3)] : 0;

    $('priceCalendarLegend').innerHTML = [
        ['#c9eee2', `≤ ${fmt(lowBound)} (Rendah)`],
        ['#138e7e', `${fmt(lowBound + 1)} – ${fmt(highBound)} (Sedang)`],
        ['#006b5d', `> ${fmt(highBound)} (Tinggi)`]
    ].map(([color, label]) => `<span><i style="background:${color}"></i>${label}</span>`).join('');

    const names = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min'];
    const mondayOffset = (new Date(year, month, 1).getDay() + 6) % 7;
    let html = names.map(name => `<div class="price-calendar-day-name">${name}</div>`).join('');
    for (let i = 0; i < mondayOffset; i++) html += '<div class="price-calendar-day blank"></div>';

    for (let day = 1; day <= daysInMonth; day++) {
        const date = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
        const price = dayPrices.get(date);
        const count = dayRows.get(date)?.length || 0;
        const level = price === undefined ? '' : price <= lowBound ? 'low' : price <= highBound ? 'mid' : 'high';
        html += `<button type="button" class="price-calendar-day ${level}" ${price === undefined ? 'disabled' : ''}>
            <strong>${day}</strong>
            ${price === undefined ? '' : `<span>Rp ${fmt(price)}</span><small>${count} transaksi</small>`}
        </button>`;
    }
    $('priceCalendar').innerHTML = html;
}
