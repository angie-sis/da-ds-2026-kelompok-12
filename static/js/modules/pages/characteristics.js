// ==========================================
// REGIONAL HEATMAP
// ==========================================

import { api, fmt, money, $ } from '../core/api.js';
import { chart, charts } from '../core/charts.js';

function drawHeatmap(data) {
    const nameA = data.region_a || 'Wilayah A';
    const nameB = data.region_b || 'Wilayah B';

    let html = '<div></div>' +
        `<div class="heatmap-header heatmap-a">${nameA}</div>` +
        `<div class="heatmap-header heatmap-b">${nameB}</div>`;

    data.heatmap.forEach(row => {
        html += `<div class="heatmap-label">${row.category}</div>`;

        [row.A, row.B].forEach((value, index) => {
            if (value === null) {
                html += `
                    <div class="heatmap-cell"
                        style="background:#eef2f1;color:#697873">
                        Data tidak tersedia
                    </div>
                `;
            } else {
                const rowValues = [row.A, row.B].filter(item => item !== null);
                const rowMin = Math.min(...rowValues);
                const rowMax = Math.max(...rowValues);

                const ratio = rowMax === rowMin
                    ? 0.5
                    : (value - rowMin) / (rowMax - rowMin);

                const style = index === 0
                    ? `background:rgb(${Math.round(219 - ratio * 55)},${Math.round(234 - ratio * 92)},${Math.round(254 - ratio * 35)});color:#172554`
                    : `background:rgb(${Math.round(254 - ratio * 15)},${Math.round(237 - ratio * 77)},${Math.round(213 - ratio * 91)});color:#7c2d12`;

                html += `
                    <div class="heatmap-cell" style="${style}">
                        Rp ${fmt(value)}
                        <small>${index === 0 ? nameA : nameB}</small>
                    </div>
                `;
            }
        });
    });

    $('regionalHeatmap').innerHTML = html;
}

// ==========================================
// REGIONAL BOXPLOT
// ==========================================

function drawBoxplot(data) {
    const svg = $('regionalBoxplot');
    const ns = 'http://www.w3.org/2000/svg';

    const create = (tag, attributes, text) => {
        const element = document.createElementNS(ns, tag);

        Object.entries(attributes).forEach(([key, value]) => {
            element.setAttribute(key, value);
        });

        if (text !== undefined) element.textContent = text;

        return element;
    };

    svg.replaceChildren();

    const allValues = data.boxplot.flatMap(row =>
        row.A_values.concat(row.B_values)
    );

    if (!allValues.length) {
        svg.appendChild(create(
            'text',
            {
                x: 360,
                y: 165,
                'text-anchor': 'middle',
                fill: '#697873',
                'font-size': 14
            },
            'Data tidak tersedia'
        ));
        return;
    }

    const rawMin = Math.min(...allValues);
    const rawMax = Math.max(...allValues);
    const padding = (rawMax - rawMin) * 0.08 || 1000;

    const min = rawMin - padding;
    const max = rawMax + padding;

    const left = 90;
    const right = 680;
    const bottom = 270;

    const xScale = value =>
        left + ((value - min) / (max - min)) * (right - left);

    svg.appendChild(create('line', {
        x1: left,
        y1: bottom,
        x2: right,
        y2: bottom,
        stroke: '#dfe9e6'
    }));

    for (let i = 0; i <= 4; i++) {
        const value = min + (max - min) * i / 4;
        const x = xScale(value);

        svg.appendChild(create('line', {
            x1: x,
            y1: bottom,
            x2: x,
            y2: bottom + 6,
            stroke: '#9bb1ac'
        }));

        svg.appendChild(create(
            'text',
            {
                x,
                y: bottom + 22,
                'text-anchor': 'middle',
                fill: '#71807d',
                'font-size': 10
            },
            'Rp ' + (value / 1000).toFixed(1) + 'k'
        ));
    }

    const boxColors = ['#2563eb', '#f97316'];

    data.boxplot.forEach((row, categoryIndex) => {
        const y = 95 + categoryIndex * 78;

        svg.appendChild(create('text', {
            x: 12,
            y: y + 8,
            fill: '#263b38',
            'font-size': 12,
            'font-weight': 700
        }, row.category));

        ['A', 'B'].forEach((side, sideIndex) => {
            const stats = row[side];

            if (!stats) {
                svg.appendChild(create(
                    'text',
                    {
                        x: 360,
                        y: y - 16 + sideIndex * 24,
                        'text-anchor': 'middle',
                        fill: '#697873',
                        'font-size': 10
                    },
                    `${side === 'A' ? data.region_a : data.region_b}: Data tidak tersedia`
                ));
                return;
            }

            const boxY = y - 16 + sideIndex * 24;
            const height = 18;

            const q1 = xScale(stats.q1);
            const median = xScale(stats.median);
            const q3 = xScale(stats.q3);
            const minimum = xScale(stats.minimum);
            const maximum = xScale(stats.maximum);

            const color = boxColors[sideIndex];

            svg.appendChild(create('line', {
                x1: minimum,
                y1: boxY + height / 2,
                x2: q1,
                y2: boxY + height / 2,
                stroke: color,
                'stroke-width': 2
            }));

            svg.appendChild(create('line', {
                x1: q3,
                y1: boxY + height / 2,
                x2: maximum,
                y2: boxY + height / 2,
                stroke: color,
                'stroke-width': 2
            }));

            svg.appendChild(create('line', {
                x1: minimum,
                y1: boxY + 4,
                x2: minimum,
                y2: boxY + height - 4,
                stroke: color,
                'stroke-width': 2
            }));

            svg.appendChild(create('line', {
                x1: maximum,
                y1: boxY + 4,
                x2: maximum,
                y2: boxY + height - 4,
                stroke: color,
                'stroke-width': 2
            }));

            svg.appendChild(create('rect', {
                x: q1,
                y: boxY,
                width: Math.max(q3 - q1, 2),
                height,
                fill: color,
                'fill-opacity': .72,
                stroke: color,
                'stroke-width': 2
            }));

            svg.appendChild(create('line', {
                x1: median,
                y1: boxY,
                x2: median,
                y2: boxY + height,
                stroke: '#111827',
                'stroke-width': 2
            }));

            stats.outliers.forEach(value => {
                svg.appendChild(create('circle', {
                    cx: xScale(value),
                    cy: boxY + height / 2,
                    r: 4,
                    fill: '#ef6b6b',
                    stroke: '#fff',
                    'stroke-width': 1
                }));
            });
        });
    });

    svg.appendChild(create('circle', {
        cx: left,
        cy: 315,
        r: 5,
        fill: '#2563eb'
    }));

    svg.appendChild(create('text', {
        x: left + 10,
        y: 319,
        fill: '#71807d',
        'font-size': 11
    }, data.region_a));

    svg.appendChild(create('circle', {
        cx: 245,
        cy: 315,
        r: 5,
        fill: '#f97316'
    }));

    svg.appendChild(create('text', {
        x: 255,
        y: 319,
        fill: '#71807d',
        'font-size': 11
    }, data.region_b));

    svg.appendChild(create('circle', {
        cx: 390,
        cy: 315,
        r: 4,
        fill: '#ef6b6b'
    }));

    svg.appendChild(create('text', {
        x: 400,
        y: 319,
        fill: '#71807d',
        'font-size': 11
    }, 'Outlier'));
}

// ==========================================
// REGIONAL CHARACTERISTICS COMPARISON
// ==========================================

const CATEGORY_WEIGHT_RANGES = {
    Prestarter: '8–20 kg',
    Starter: '>20–35 kg',
    Grower: '>35–55 kg',
    Finisher: '>55 kg'
};

function renderCategoryDataNote(data, regionA, regionB) {
    const note = $('categoryDataNote');
    note.replaceChildren();

    const rangeSection = document.createElement('section');
    const rangeHeading = document.createElement('h4');
    rangeHeading.className = 'category-data-heading';
    rangeHeading.textContent = 'Rentang kategori berat';

    const rangeList = document.createElement('ul');
    rangeList.className = 'category-data-range-list';

    data.categories.forEach(category => {
        const item = document.createElement('li');
        const name = document.createElement('span');
        const range = document.createElement('strong');

        name.textContent = category;
        range.textContent = CATEGORY_WEIGHT_RANGES[category];
        item.append(name, range);
        rangeList.appendChild(item);
    });

    rangeSection.append(rangeHeading, rangeList);
    note.appendChild(rangeSection);

    const missingByRegion = [
        {name: regionA || 'Wilayah A', side: 'A'},
        {name: regionB || 'Wilayah B', side: 'B'}
    ].map(region => ({
        ...region,
        categories: data.categories.filter(category =>
            data.category_comparison[category][region.side].transactions === 0
        )
    })).filter(region => region.categories.length);

    if (!missingByRegion.length) return;

    const missingSection = document.createElement('section');
    missingSection.className = 'category-data-missing';

    const missingHeading = document.createElement('h4');
    missingHeading.className = 'category-data-heading';
    missingHeading.textContent = 'Tidak ada data transaksi';

    const missingList = document.createElement('ul');
    missingList.className = 'category-data-missing-list';

    missingByRegion.forEach(region => {
        const item = document.createElement('li');
        const name = document.createElement('strong');
        const categories = document.createElement('span');

        name.textContent = region.name;
        categories.textContent = region.categories.map(category =>
            `${category} (${CATEGORY_WEIGHT_RANGES[category]})`
        ).join(', ');
        item.append(name, categories);
        missingList.appendChild(item);
    });

    missingSection.append(missingHeading, missingList);
    note.appendChild(missingSection);
}

export async function categories() {
    const regionA = $('regionA').value;
    const regionB = $('regionB').value;

    const query = new URLSearchParams({
        region_a: regionA,
        region_b: regionB
    });

    if ($('comparisonChannel').value) {
        query.set('sales_channel', $('comparisonChannel').value);
    }

    const data = await api('/api/regional-comparison?' + query);

    const overall = data.overall;
    const unavailableRegions = [
        overall.A.transactions === 0 ? regionA : null,
        overall.B.transactions === 0 ? regionB : null
    ].filter(Boolean);

    const noComparisonData = unavailableRegions.length
        ? `Tidak ada data transaksi untuk ${unavailableRegions.join(' dan ')}`
        : 'Data tidak tersedia';

    const displayAverage = summary => {
        if (summary.average !== null) return money(summary.average);
        return summary.transactions === 0
            ? 'Tidak ada data transaksi'
            : 'Data tidak tersedia';
    };

    const displayTransactions = summary =>
        summary.transactions === 0
            ? 'Tidak ada data transaksi'
            : `${fmt(summary.transactions)} transaksi`;

    $('comparisonSummary').innerHTML = [
        ['Rata-rata harga ' + regionA, displayAverage(overall.A)],
        ['Rata-rata harga ' + regionB, displayAverage(overall.B)],
        [
            'Selisih harga',
            overall.difference === null
                ? noComparisonData
                : money(overall.difference)
        ],
        [
            'Persentase perbedaan',
            overall.percentage === null
                ? noComparisonData
                : overall.percentage.toFixed(1) + '%'
        ],
        [
            'Wilayah dengan harga lebih tinggi',
            unavailableRegions.length ? noComparisonData : overall.higher
        ],
        [
            'Jumlah transaksi kedua wilayah',
            `${regionA}: ${displayTransactions(overall.A)} / ${regionB}: ${displayTransactions(overall.B)}`
        ]
    ].map(item => `
        <div class="comparison-card">
            <small>${item[0]}</small>
            <strong>${item[1]}</strong>
        </div>
    `).join('');

    chart('regionalBar', 'bar', data.categories, [
        {
            label: regionA,
            data: data.categories.map(category =>
                data.category_comparison[category].A.average
            ),
            backgroundColor: '#0d9488',
            borderRadius: 6,
            borderSkipped: false,
            transactions: data.categories.map(category =>
                data.category_comparison[category].A.transactions
            )
        },
        {
            label: regionB,
            data: data.categories.map(category =>
                data.category_comparison[category].B.average
            ),
            backgroundColor: '#f59e0b',
            borderRadius: 6,
            borderSkipped: false,
            transactions: data.categories.map(category =>
                data.category_comparison[category].B.transactions
            )
        }
    ]);

    charts.regionalBar.options.scales.x.ticks = {
        ...charts.regionalBar.options.scales.x.ticks,
        autoSkip: false,
        maxRotation: 0,
        minRotation: 0,
        font: {size: 11},
        callback(value) {
            const category = data.categories[value];
            const range = CATEGORY_WEIGHT_RANGES[category];

            return range
                ? [category, `(${range})`]
                : category;
        }
    };

    const prices = charts.regionalBar.data.datasets
        .flatMap(dataset => dataset.data)
        .filter(value => value !== null);

    const highestPrice = Math.max(...prices);

    if (Number.isFinite(highestPrice) && highestPrice > 0) {
        charts.regionalBar.options.scales.y.max = highestPrice * 1.2;
    }

    charts.regionalBar.options.scales.y.ticks.callback =
        value => money(value);

    charts.regionalBar.options.plugins.tooltip.callbacks = {
        title(items) {
            return `${items[0].dataset.label} - ${items[0].label}`;
        },

        label(item) {
            const count = item.dataset.transactions[item.dataIndex];

            return item.raw === null
                ? count === 0
                    ? 'Tidak ada data transaksi'
                    : 'Data tidak tersedia'
                : `${money(item.raw)} | ${fmt(count)} transaksi`;
        }
    };

    charts.regionalBar.update();
    renderCategoryDataNote(data, regionA, regionB);
}
