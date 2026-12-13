// ==========================================
// CHART CONFIGURATION
// ==========================================

import { $, fmt } from './api.js';

export const charts = {};

Chart.register({
    id: 'valueLabels',

    afterDatasetsDraw(chartInstance) {
        if (chartInstance.canvas.id !== 'regionalBar') return;

        const context = chartInstance.ctx;
        context.save();
        context.font = '700 11px Inter, sans-serif';
        context.textAlign = 'center';
        context.textBaseline = 'bottom';
        context.fillStyle = '#263b38';

        chartInstance.data.datasets.forEach((dataset, datasetIndex) => {
            const meta = chartInstance.getDatasetMeta(datasetIndex);

            meta.data.forEach((element, index) => {
                const value = dataset.data[index];

                if (value !== null && value !== undefined) {
                    context.fillText(
                        'Rp ' + fmt(value),
                        element.x,
                        element.y - 7
                    );
                }
            });
        });

        context.restore();
    }
});

export function chart(id, type, labels, datasets, options = {}) {
    if (charts[id]) charts[id].destroy();

    charts[id] = new Chart($(id), {
        type,
        data: {labels, datasets},
        options: {
            responsive: true,
            plugins: {
                legend: {position: 'bottom'}
            },
            scales: type === 'doughnut'
                ? {}
                : {
                    y: {
                        ticks: {
                            callback: value => fmt(value)
                        }
                    }
                },
            ...options
        }
    });
}

export function horizontalChart(
    id,
    label,
    rows,
    field,
    formatter = fmt,
    options = {}
) {
    if (charts[id]) charts[id].destroy();

    charts[id] = new Chart($(id), {
        type: 'bar',
        data: {
            labels: rows.map(row => row.kecamatan),
            datasets: [{
                label,
                data: rows.map(row => row[field]),
                backgroundColor: ['#0d9488', '#f59e0b'],
                borderRadius: 6
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {display: false}
            },
            scales: {
                x: {
                    beginAtZero: true,
                    ticks: {
                        callback: value => formatter(value)
                    }
                },
                y: {
                    grid: {display: false}
                }
            },
            ...options
        }
    });
}

export function table(id, heads, rows) {
    $(id).innerHTML = `
        <thead>
            <tr>${heads.map(head => `<th>${head}</th>`).join('')}</tr>
        </thead>
        <tbody>
            ${rows.map(row => `
                <tr>
                    ${row.map(value => `<td>${value ?? '-'}</td>`).join('')}
                </tr>
            `).join('')}
        </tbody>
    `;
}
