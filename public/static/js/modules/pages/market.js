
import { api, marketParams, fmt, money, $ } from '../core/api.js';

const marketCharts = {};

const buyerCategories = [
    'Konsumen',
    'Konsumen Langsung',
    'Pedagang',
    'Toke'
];

const buyerIcons = {
    'Konsumen': 'bi-people',
    'Konsumen Langsung': 'bi-person-check',
    'Pedagang': 'bi-shop',
    'Toke': 'bi-building'
};

function getValidPrice(value) {
    if (value === null || value === undefined || value === '') {
        return null;
    }

    const price = Number(value);

    return Number.isFinite(price) && price > 0 ? price : null;
}

function getPriceAxis(data) {
    const prices = data.flatMap(buyer =>
        buyer.data
            .map(row => getValidPrice(row.harga_rata_rata))
            .filter(price => price !== null)
    );

    if (!prices.length) {
        return { min: 0, max: 10000, step: 2000 };
    }

    const minPrice = Math.min(...prices);
    const maxPrice = Math.max(...prices);
    const padding = Math.max((maxPrice - minPrice) * 0.12, 1000);

    const min = Math.max(
        0,
        Math.floor((minPrice - padding) / 1000) * 1000
    );

    const max = Math.ceil(
        (maxPrice + padding) / 1000
    ) * 1000;

    const range = max - min;

    return {
        min,
        max: max > min ? max : min + 5000,
        step: Math.max(1000, Math.ceil(range / 5 / 1000) * 1000)
    };
}

function calculatePriceChanges(prices) {
    return prices.map((price, index) => {
        if (price === null || index === 0) {
            return null;
        }

        const previous = prices[index - 1];

        if (previous === null || previous <= 0) {
            return null;
        }

        return ((price - previous) / previous) * 100;
    });
}

function renderSummary(summary) {
    const container = $('marketSummary');

    if (!container) return;

    const rows = Array.isArray(summary) ? summary : [];

    container.innerHTML = buyerCategories.map(category => {
        const row = rows.find(
            item => item.jenis_pembeli === category
        );

        const transactions = Number(row?.transaksi) || 0;
        const animals = row?.jumlah_babi;
        const averagePrice = getValidPrice(row?.harga_rata_rata);

        return `
            <article class="market-summary-card">
                <div class="market-summary-heading">
                    <h3>${category}</h3>
                    <span class="market-summary-icon">
                        <i class="bi ${buyerIcons[category]}"></i>
                    </span>
                </div>

                <div class="market-summary-main">
                    <strong>${fmt(transactions)}</strong>
                    <span>Total transaksi</span>
                </div>

                <div class="market-summary-details">
                    <div>
                        <span>Ternak terjual</span>
                        <strong>
                            ${animals === null || animals === undefined
                                ? 'Data tidak tersedia'
                                : `${fmt(animals)} ekor`}
                        </strong>
                    </div>

                    <div>
                        <span>Rata-rata harga/kg</span>
                        <strong>
                            ${averagePrice === null
                                ? 'Data tidak tersedia'
                                : `${money(averagePrice)}/kg`}
                        </strong>
                    </div>
                </div>
            </article>
        `;
    }).join('');
}

function destroyMarketCharts() {
    Object.values(marketCharts).forEach(chart => {
        chart?.destroy();
    });

    Object.keys(marketCharts).forEach(key => {
        delete marketCharts[key];
    });
}

function renderCharts(data) {
    destroyMarketCharts();

    const container = $('marketSmallMultiples');

    if (!container) return;

    const hasData = data.some(buyer => buyer.data.length > 0);

    if (!hasData) {
        container.innerHTML = `
            <div class="market-empty">
                Tidak ada data penjualan untuk filter yang dipilih.
            </div>
        `;
        return;
    }

    container.innerHTML = data.map((buyer, index) => `
        <section class="market-panel">
            <div class="market-panel-heading">
                <h3>${buyer.jenis_pembeli}</h3>
                <span>${fmt(buyer.total_transaksi)} transaksi</span>
            </div>

            <div class="market-chart-container">
                ${buyer.data.length
                    ? `<canvas id="marketChart${index}"></canvas>`
                    : `<div class="market-empty">
                        Belum tersedia data harga untuk kategori ini.
                    </div>`
                }
            </div>
        </section>
    `).join('');

    const axis = getPriceAxis(data);

    data.forEach((buyer, index) => {
        const months = buyer.data;

        if (!months.length) return;

        const prices = months.map(row =>
            getValidPrice(row.harga_rata_rata)
        );

        const changes = calculatePriceChanges(prices);
        const canvas = $(`marketChart${index}`);

        if (!canvas) return;

        marketCharts[index] = new Chart(canvas, {
            type: 'line',

            data: {
                labels: months.map(row => row.bulan),

                datasets: [{
                    label: 'Rata-rata harga jual/kg',
                    data: prices,
                    changes,
                    borderColor: '#0d9488',
                    backgroundColor: 'rgba(13, 148, 136, 0.10)',
                    borderWidth: 2.5,
                    pointRadius: 4,
                    pointHoverRadius: 7,
                    pointBackgroundColor: '#0d9488',
                    pointBorderColor: '#ffffff',
                    pointBorderWidth: 2,
                    tension: 0.3,
                    fill: true,
                    spanGaps: false
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                interaction: {
                    mode: 'index',
                    intersect: false
                },

                plugins: {
                    legend: {
                        display: false
                    },

                    tooltip: {
                        backgroundColor: '#173b36',
                        titleColor: '#ffffff',
                        bodyColor: '#e2f6f2',
                        padding: 12,
                        cornerRadius: 9,
                        displayColors: false,

                        callbacks: {
                            label(context) {
                                const price = context.raw;
                                const change = context.dataset.changes[
                                    context.dataIndex
                                ];

                                if (price === null || price === undefined) {
                                    return 'Harga: Data tidak tersedia';
                                }

                                const changeText = change === null
                                    ? 'Perubahan: Tidak dapat dihitung'
                                    : `Perubahan: ${change > 0 ? '+' : ''}${change.toFixed(2)}%`;

                                return [
                                    `Harga: ${money(price)}/kg`,
                                    changeText
                                ];
                            }
                        }
                    }
                },

                scales: {
                    y: {
                        min: axis.min,
                        max: axis.max,

                        title: {
                            display: true,
                            text: 'Harga jual (Rp/kg)',
                            color: '#71807d',
                            font: {
                                size: 11,
                                weight: '600'
                            }
                        },

                        ticks: {
                            stepSize: axis.step,
                            color: '#71807d',
                            font: {
                                size: 10
                            },

                            callback(value) {
                                return money(value);
                            }
                        },

                        grid: {
                            color: 'rgba(148, 163, 184, 0.15)'
                        }
                    },

                    x: {
                        title: {
                            display: true,
                            text: 'Bulan',
                            color: '#71807d',
                            font: {
                                size: 11,
                                weight: '600'
                            }
                        },

                        ticks: {
                            color: '#71807d',
                            font: {
                                size: 10
                            }
                        },

                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    });
}

export async function market() {
    const params = marketParams();

    try {
        const [responseData, summary] = await Promise.all([
            api('/api/sales-channel-trends?' + params),
            api('/api/sales-channels?' + params)
        ]);

        const trends = Array.isArray(responseData) ? responseData : [];
        const summaries = Array.isArray(summary) ? summary : [];

        const data = buyerCategories.map(category => {
            const buyer = trends.find(
                row => row.jenis_pembeli === category
            );

            return {
                jenis_pembeli: category,
                total_transaksi: buyer?.total_transaksi ?? 0,
                data: Array.isArray(buyer?.data) ? buyer.data : []
            };
        });

        renderCharts(data);
        renderSummary(summaries);

    } catch (error) {
        destroyMarketCharts();

        const chartContainer = $('marketSmallMultiples');
        const summaryContainer = $('marketSummary');

        if (chartContainer) {
            chartContainer.innerHTML = `
                <div class="market-empty">
                    Gagal memuat data analisis penjualan.
                </div>
            `;
        }

        if (summaryContainer) {
            summaryContainer.innerHTML = '';
        }

        console.error('Market analysis error:', error);
        throw error;
    }
}
