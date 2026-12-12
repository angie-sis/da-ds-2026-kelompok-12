// ==========================================
// REGIONAL COMPARISON (ANALISIS WILAYAH)
// ==========================================

import { fmt, money, pythonApi, $ } from '../core/api.js';
import { charts, table } from '../core/charts.js';

const REGION_COLORS = ['#0d9488', '#f59e0b'];

const BUYER_COLORS = {
    'Konsumen': '#0d9488',
    'Konsumen Langsung': '#14b8a6',
    'Pedagang': '#f59e0b',
    'Toke': '#4f46e5'
};

const BREED_COLORS = {
    'Durok': '#0d9488',
    'Landrace': '#4f46e5',
    'Lokal': '#f59e0b'
};

const FALLBACK_COLORS = ['#ef6b6b', '#64748b', '#a855f7', '#22c55e'];

const colorFor = (map, name, index) =>
    map[name] || FALLBACK_COLORS[index % FALLBACK_COLORS.length];

const escapeHtml = value => String(value).replace(
    /[&<>"']/g,
    char => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    }[char])
);

function drawChart(id, config) {
    if (charts[id]) charts[id].destroy();
    charts[id] = new Chart($(id), config);
}

const baseOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { position: 'bottom' } }
};

// ------------------------------------------
// Harga rata-rata (satu metrik, dua wilayah)
// ------------------------------------------
function priceChart(data) {
    drawChart('priceCompareChart', {
        type: 'bar',
        data: {
            labels: data.map(row => row.kecamatan),
            datasets: [{
                label: 'Harga rata-rata/kg',
                data: data.map(row => row.harga_rata_rata || null),
                backgroundColor: REGION_COLORS,
                borderRadius: 6
            }]
        },
        options: {
            ...baseOptions,
            indexAxis: 'y',
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label(item) {
                            const row = data[item.dataIndex];
                            return [
                                `Rata-rata: ${money(row.harga_rata_rata)}`,
                                `Median: ${money(row.harga_median)}`,
                                `Rentang: ${money(row.harga_min)} - ${money(row.harga_maks)}`,
                                `${fmt(row.transaksi)} transaksi`
                            ];
                        }
                    }
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    ticks: { callback: value => money(value) }
                },
                y: { grid: { display: false } }
            }
        }
    });
}

// ------------------------------------------
// Volume: transaksi dan ekor terjual
// ------------------------------------------
function volumeChart(data) {
    drawChart('volumeCompareChart', {
        type: 'bar',
        data: {
            labels: ['Transaksi', 'Ekor terjual'],
            datasets: data.map((row, index) => ({
                label: row.kecamatan,
                data: [row.transaksi, row.jumlah_ternak],
                backgroundColor: REGION_COLORS[index],
                borderRadius: 6
            }))
        },
        options: {
            ...baseOptions,
            plugins: {
                ...baseOptions.plugins,
                tooltip: {
                    callbacks: {
                        label: item =>
                            `${item.dataset.label}: ${fmt(item.raw)}`
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { callback: value => fmt(value) }
                }
            }
        }
    });
}

// ------------------------------------------
// Tren harga bulanan
// ------------------------------------------
function trendChart(data, monthly) {
    const names = [
        'Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun',
        'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'
    ];

    const labels = monthly.months.map(month => {
        const [year, number] = month.split('-');
        return `${names[Number(number) - 1]} ${year}`;
    });

    drawChart('trendCompareChart', {
        type: 'line',
        data: {
            labels,
            datasets: data.map((row, index) => ({
                label: row.kecamatan,
                data: monthly.series[row.kecamatan] || [],
                borderColor: REGION_COLORS[index],
                backgroundColor: REGION_COLORS[index],
                tension: 0.25,
                pointRadius: 4,
                spanGaps: false
            }))
        },
        options: {
            ...baseOptions,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                ...baseOptions.plugins,
                tooltip: {
                    callbacks: {
                        label(item) {
                            const counts =
                                monthly.transaksi[item.dataset.label] || [];
                            const total = counts[item.dataIndex] || 0;

                            return item.raw === null
                                ? `${item.dataset.label}: tidak ada transaksi`
                                : `${item.dataset.label}: ${money(item.raw)} (${fmt(total)} transaksi)`;
                        }
                    }
                }
            },
            scales: {
                y: {
                    title: { display: true, text: 'Rp/kg' },
                    ticks: { callback: value => money(value) }
                }
            }
        }
    });
}

// ------------------------------------------
// Komposisi 100% (pembeli / ras)
// ------------------------------------------
function shareChart(id, data, field, palette) {
    const names = [
        ...new Set(data.flatMap(row => Object.keys(row[field] || {})))
    ];

    drawChart(id, {
        type: 'bar',
        data: {
            labels: data.map(row => row.kecamatan),
            datasets: names.map((name, index) => ({
                label: name,
                data: data.map(row => row[field][name] || 0),
                backgroundColor: colorFor(palette, name, index)
            }))
        },
        options: {
            ...baseOptions,
            indexAxis: 'y',
            plugins: {
                ...baseOptions.plugins,
                tooltip: {
                    callbacks: {
                        label: item =>
                            `${item.dataset.label}: ${item.raw.toFixed(1)}%`
                    }
                }
            },
            scales: {
                x: {
                    stacked: true,
                    min: 0,
                    max: 100,
                    ticks: { callback: value => value + '%' }
                },
                y: { stacked: true, grid: { display: false } }
            }
        }
    });
}

// ------------------------------------------
// Kartu insight & catatan
// ------------------------------------------
function renderInsights(data, comparison) {
    const [first, second] = data;

    const price = row =>
        row.harga_rata_rata ? money(row.harga_rata_rata) : 'Tidak ada data';

    const cards = [
        [`Harga rata-rata ${first.kecamatan}`, price(first)],
        [`Harga rata-rata ${second.kecamatan}`, price(second)],
        [
            'Selisih harga',
            comparison
                ? `${money(comparison.selisih)} (${comparison.persen.toFixed(1)}%)`
                : 'Tidak tersedia'
        ],
        [
            'Harga lebih tinggi',
            comparison ? comparison.lebih_tinggi : 'Tidak tersedia'
        ]
    ];

    $('regionalInsights').innerHTML = cards.map(card => `
        <div class="regional-insight">
            <small>${escapeHtml(card[0])}</small>
            <strong>${escapeHtml(card[1])}</strong>
        </div>
    `).join('');
}

function renderNotes(notes) {
    const box = $('regionalNotes');

    if (!notes.length) {
        box.classList.add('d-none');
        box.innerHTML = '';
        return;
    }

    box.classList.remove('d-none');
    box.innerHTML = `
        <strong>Catatan membaca perbandingan</strong>
        <ul>${notes.map(note => `<li>${escapeHtml(note)}</li>`).join('')}</ul>
    `;
}

// ------------------------------------------
// Entry point
// ------------------------------------------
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

    ['start', 'end'].forEach(id => {
        if ($(id).value) query.set(id, $(id).value);
    });

    // Filter jalur penjualan di dashboard = kolom jenis_pembeli
    if ($('jalur_penjualan').value) {
        query.set('jenis_pembeli', $('jalur_penjualan').value);
    }

    query.set('wilayah1', wilayah1);
    query.set('wilayah2', wilayah2);

    const result = await pythonApi('/api/area-comparison?' + query);
    const data = result.data;

    renderInsights(data, result.comparison);
    renderNotes(result.notes || []);

    priceChart(data);
    volumeChart(data);
    trendChart(data, result.monthly);

    // Jika sudah difilter satu jenis pembeli, komposisinya selalu 100%
    $('buyerCard').classList.toggle('d-none', result.filtered_buyer);
    if (!result.filtered_buyer) {
        shareChart('buyerCompareChart', data, 'pembeli', BUYER_COLORS);
    }

    shareChart('breedCompareChart', data, 'ras', BREED_COLORS);

    const value = (row, field, formatter) =>
        row.transaksi ? formatter(row[field]) : '-';

    table(
        'popTable',
        [
            'Kecamatan',
            'Kabupaten',
            'Peternakan',
            'Transaksi',
            'Ekor terjual',
            'Ekor/transaksi',
            'Harga rata-rata/kg',
            'Median/kg',
            'Rentang harga/kg',
            'Berat rata-rata (kg)',
            'Umur rata-rata (bln)',
            'Total pendapatan'
        ],
        data.map(row => [
            escapeHtml(row.kecamatan),
            escapeHtml(row.kabupaten ?? '-'),
            fmt(row.peternakan),
            fmt(row.transaksi),
            fmt(row.jumlah_ternak),
            value(row, 'ternak_per_transaksi', v => v.toFixed(2)),
            value(row, 'harga_rata_rata', money),
            value(row, 'harga_median', money),
            row.transaksi
                ? `${money(row.harga_min)} - ${money(row.harga_maks)}`
                : '-',
            value(row, 'berat_rata_rata', v => v.toFixed(1)),
            value(row, 'umur_rata_rata', v => v.toFixed(1)),
            money(row.total_pendapatan)
        ])
    );
}