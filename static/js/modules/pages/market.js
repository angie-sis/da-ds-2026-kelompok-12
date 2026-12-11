// ==========================================
// SALES CHANNEL ANALYSIS
// ==========================================

import { api, marketParams, fmt, money, $ } from '../core/api.js';
import { charts, table } from '../core/charts.js';

export async function market() {
    const data = await api('/api/sales-channels?' + marketParams());

    if (charts.marketChart) {
        charts.marketChart.destroy();
    }

    charts.marketChart = new Chart($('marketChart'), {
        type: 'bar',

        data: {
            labels: data.map(row => row.jalur_penjualan),

            datasets: [
                {
                    type: 'bar',
                    label: 'Transaksi',
                    data: data.map(row => row.transaksi),
                    backgroundColor: '#f59e0b',
                    borderRadius: 6,
                    yAxisID: 'count'
                },
                {
                    type: 'bar',
                    label: 'Babi terjual',
                    data: data.map(row => row.jumlah_babi),
                    backgroundColor: '#0d9488',
                    borderRadius: 6,
                    yAxisID: 'count'
                },
                {
                    type: 'bar',
                    label: 'Rata-rata harga/kg',
                    data: data.map(row => row.harga_rata_rata),
                    backgroundColor: '#4f46e5',
                    borderRadius: 6,
                    yAxisID: 'price'
                }
            ]
        },

        options: {
            responsive: true,
            interaction: {
                mode: 'index',
                intersect: false
            },

            plugins: {
                legend: {
                    position: 'bottom'
                },

                tooltip: {
                    callbacks: {
                        label(context) {
                            const value = context.raw;

                            return context.dataset.yAxisID === 'price'
                                ? `${context.dataset.label}: ${money(value)}`
                                : `${context.dataset.label}: ${fmt(value)}`;
                        }
                    }
                }
            },

            scales: {
                count: {
                    type: 'linear',
                    position: 'left',
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Transaksi / ekor'
                    },
                    ticks: {
                        callback: value => fmt(value)
                    }
                },

                price: {
                    type: 'linear',
                    position: 'right',
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Harga per kg'
                    },
                    grid: {
                        drawOnChartArea: false
                    },
                    ticks: {
                        callback: value => money(value)
                    }
                }
            }
        }
    });

    table(
        'marketTable',
        [
            'Jalur penjualan',
            'Transaksi',
            'Babi terjual',
            'Rata-rata/kg'
        ],
        data.map(row => [
            row.jalur_penjualan,
            fmt(row.transaksi),
            row.jumlah_babi === null
                ? 'Data tidak tersedia'
                : fmt(row.jumlah_babi),
            row.harga_rata_rata === null
                ? 'Data tidak tersedia'
                : money(row.harga_rata_rata)
        ])
    );
}
