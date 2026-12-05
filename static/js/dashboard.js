const charts = {};
const $ = id => document.getElementById(id);
const money = value => new Intl.NumberFormat('id-ID', {style: 'currency', currency: 'IDR', maximumFractionDigits: 0}).format(value || 0);
const fmt = value => new Intl.NumberFormat('id-ID').format(value || 0);
const colors = ['#0d9488', '#f59e0b', '#4f46e5', '#ef6b6b'];
const params = () => {
  const result = new URLSearchParams();
  ['start', 'end', 'kecamatan', 'jalur_penjualan'].forEach(id => { if ($(id).value) result.set(id, $(id).value); });
  return result;
};

function trendParams() {
    const result = new URLSearchParams();

    ['kecamatan', 'jalur_penjualan'].forEach(id => {
        if ($(id).value) {
            result.set(id, $(id).value);
        }
    });

    if ($('weeklyMonth').value) {
        result.set('weekly_month', $('weeklyMonth').value);
    }

    return result;
}

function marketParams() {
    const result = new URLSearchParams();
    ['start', 'end', 'kecamatan'].forEach(id => {
        if ($(id).value) result.set(id, $(id).value);
    });
    return result;
}

async function api(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw Error(data.error || 'Permintaan gagal');
  return data;
}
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
        if (value !== null && value !== undefined) context.fillText('Rp ' + fmt(value), element.x, element.y - 7);
      });
    });
    context.restore();
  }
});
function chart(id, type, labels, datasets) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart($(id), {type, data: {labels, datasets}, options: {responsive: true, plugins: {legend: {position: 'bottom'}}, scales: type === 'doughnut' ? {} : {y: {ticks: {callback: value => fmt(value)}}}}});
}

function horizontalChart(id, label, rows, field, formatter = fmt) {
    if (charts[id]) {
        charts[id].destroy();
    }

    charts[id] = new Chart($(id), {
        type: 'bar',
        data: {
            labels: rows.map(row => row.kecamatan),
            datasets: [{
                label: label,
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
                legend: {
                    display: false
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    ticks: {
                        callback: value => formatter(value)
                    }
                },
                y: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

function table(id, heads, rows) {
  $(id).innerHTML = `<thead><tr>${heads.map(head => `<th>${head}</th>`).join('')}</tr></thead><tbody>${rows.map(row => `<tr>${row.map(value => `<td>${value ?? '-'}</td>`).join('')}</tr>`).join('')}</tbody>`;
}
async function overview() {
  const [summary, trends, regional, categories, quality] = await Promise.all([
    api('/api/summary?' + params()), api('/api/price-trends?' + params()), api('/api/regional-analysis?' + params()),
    api('/api/animal-categories?' + params()), api('/api/data-quality')
  ]);
  const cards = [['Total transaksi', fmt(summary.total_transaksi), 'transaksi'], ['Babi terjual', fmt(summary.total_babi_terjual), 'ekor'], ['Rata-rata harga/kg', money(summary.rata_harga_kg), 'tertimbang'], ['Jumlah kecamatan', fmt(summary.jumlah_kecamatan), 'wilayah tersedia'], ['Rata-rata populasi', fmt(summary.rata_populasi), 'ekor per wilayah']];
  $('kpis').innerHTML = cards.map(card => `<div class="kpi"><div class="kpi-label">${card[0]}</div><div class="kpi-value">${card[1]}</div><div class="kpi-sub">${card[2]}</div></div>`).join('');
  chart('priceChart', 'line', trends.monthly.labels, [{label: 'Rata-rata', data: trends.monthly.average, borderColor: '#0d9488', backgroundColor: '#0d948822', fill: true}, {label: 'Tertinggi', data: trends.monthly.highest, borderColor: '#f59e0b'}, {label: 'Terendah', data: trends.monthly.lowest, borderColor: '#4f46e5'}]);
  chart('popChart', 'bar', regional.map(row => row.kecamatan), [{label: 'Populasi', data: regional.map(row => row.populasi), backgroundColor: '#0d9488'}, {label: 'Produksi', data: regional.map(row => row.produksi), backgroundColor: '#f59e0b'}]);
  chart('catChart', 'doughnut', categories.labels, [{data: categories.jumlah, backgroundColor: colors}]);
  $('qualityMini').innerHTML = `<div class="metric-row"><div class="metric"><small>Baris data</small><b>${quality.total_baris}</b></div><div class="metric"><small>Temuan</small><b>${quality.total_masalah}</b></div></div><p class="${quality.total_masalah ? 'status-check' : 'status-valid'}">${quality.total_masalah ? 'Perlu pemeriksaan' : 'Dataset valid'}</p>`;
}


async function trends() {
    const data = await api('/api/price-trends?' + trendParams());
    const datasets = period => [
        {
            label: 'Rata-rata',
            data: period.average,
            fill: true
        },
        {
            label: 'Tertinggi',
            data: period.highest
        },
        {
            label: 'Terendah',
            data: period.lowest
        }
    ];
    chart('trendChart', 'line', data.weekly.labels, datasets(data.weekly));
    chart('trendMonthlyChart', 'line', data.monthly.labels, datasets(data.monthly));

    table(
        'trendTable',
        ['Tanggal', 'Kecamatan', 'Jalur', 'Harga/kg', 'Berat'],
        data.rows.slice(-25).reverse().map(row => [
            row.tanggal_jual,
            row.kecamatan,
            row.jalur_penjualan || 'Belum tersedia',
            money(row.harga_per_kg_rp),
            row.berat_rata_rata_kg + ' kg'
        ])
    );
}

async function population() {
    const wilayah1 = $('wilayah1').value;
    const wilayah2 = $('wilayah2').value;

    if (!wilayah1 || !wilayah2) {
        throw new Error('Silakan pilih dua kecamatan terlebih dahulu.');
    }

    if (wilayah1 === wilayah2) {
        throw new Error('Pilih dua kecamatan yang berbeda.');
    }

    const query = new URLSearchParams();

    ['start', 'end', 'jalur_penjualan'].forEach(id => {
        if ($(id).value) {
            query.set(id, $(id).value);
        }
    });

    query.set('wilayah1', wilayah1);
    query.set('wilayah2', wilayah2);

    const result = await api('/api/area-comparison?' + query);
    const data = result.data;

    horizontalChart(
        'priceCompareChart',
        'Harga Jual Rata-rata',
        data,
        'harga_rata_rata',
        value => 'Rp ' + fmt(value)
    );

    horizontalChart(
        'populationCompareChart',
        'Populasi',
        data,
        'populasi',
        value => fmt(value) + ' ekor'
    );

    horizontalChart(
        'productionCompareChart',
        'Produksi Bulanan',
        data,
        'produksi',
        value => fmt(value) + ' ekor'
    );

    table(
        'popTable',
        ['Kecamatan', 'Transaksi', 'Harga Rata-rata/kg', 'Populasi', 'Produksi Bulanan'],
        data.map(row => [
            row.kecamatan,
            fmt(row.transaksi),
            money(row.harga_rata_rata),
            fmt(row.populasi),
            fmt(row.produksi)
        ])
    );
}

let salesRows = [], salesPage = 1;
function renderSales() {
  const query = ($('search').value || '').toLowerCase(), rows = salesRows.filter(row => [row.id_transaksi, row.id_peternak].join(' ').toLowerCase().includes(query)), start = (salesPage - 1) * 25;
  table('salesTable', ['ID', 'Tanggal', 'Peternak', 'Kecamatan', 'Jalur', 'Jumlah', 'Berat', 'Harga/kg', 'Harga/ekor'], rows.slice(start, start + 25).map(row => [row.id_transaksi, row.tanggal_jual, row.id_peternak, row.kecamatan, row.jalur_penjualan || 'Belum tersedia', row.jumlah_babi, row.berat_rata_rata_kg + ' kg', money(row.harga_per_kg_rp), money(row.harga_jual_per_ekor_rp)]));
  $('pagination').innerHTML = `<button class="btn btn-sm btn-light" ${salesPage === 1 ? 'disabled' : ''} onclick="salesPage--;renderSales()">Sebelumnya</button> <span class="mx-2">Halaman ${salesPage}</span><button class="btn btn-sm btn-light" ${start + 25 >= rows.length ? 'disabled' : ''} onclick="salesPage++;renderSales()">Berikutnya</button>`;
}
async function sales() { salesRows = (await api('/api/sales?' + params())).rows; salesPage = 1; renderSales(); }
async function categories() {
  const regionA = $('regionA').value;
  const regionB = $('regionB').value;
  const query = new URLSearchParams({region_a: regionA, region_b: regionB});
  if ($('comparisonChannel').value) query.set('sales_channel', $('comparisonChannel').value);
  const data = await api('/api/regional-comparison?' + query);

  const overall = data.overall;
  const displayPrice = value => value === null ? 'Data tidak tersedia' : money(value);
  $('comparisonSummary').innerHTML = [
    ['Rata-rata harga ' + regionA, displayPrice(overall.A.average)],
    ['Rata-rata harga ' + regionB, displayPrice(overall.B.average)],
    ['Selisih harga', displayPrice(overall.difference)],
    ['Persentase perbedaan', overall.percentage === null ? 'Data tidak tersedia' : overall.percentage.toFixed(1) + '%'],
    ['Wilayah dengan harga lebih tinggi', overall.higher],
    ['Jumlah transaksi kedua wilayah', `${regionA}: ${fmt(overall.A.transactions)} / ${regionB}: ${fmt(overall.B.transactions)}`]
  ].map(item => `<div class="comparison-card"><small>${item[0]}</small><strong>${item[1]}</strong></div>`).join('');

  chart('regionalBar', 'bar', data.categories, [
    {
      label: regionA,
      data: data.categories.map(category => data.category_comparison[category].A.average),
      backgroundColor: '#0d9488',
      borderRadius: 6,
      borderSkipped: false,
      transactions: data.categories.map(category => data.category_comparison[category].A.transactions)
    },
    {
      label: regionB,
      data: data.categories.map(category => data.category_comparison[category].B.average),
      backgroundColor: '#f59e0b',
      borderRadius: 6,
      borderSkipped: false,
      transactions: data.categories.map(category => data.category_comparison[category].B.transactions)
    }
  ]);
  const prices = charts.regionalBar.data.datasets.flatMap(dataset => dataset.data).filter(value => value !== null);
  const highestPrice = Math.max(...prices);
  if (Number.isFinite(highestPrice) && highestPrice > 0) {
    charts.regionalBar.options.scales.y.max = highestPrice * 1.2;
  }
  charts.regionalBar.options.scales.y.ticks.callback = value => money(value);
  charts.regionalBar.options.plugins.tooltip.callbacks = {
    title(items) {
      return `${items[0].dataset.label} - ${items[0].label}`;
    },
    label(item) {
      const count = item.dataset.transactions[item.dataIndex];
      return item.raw === null ? `Data tidak tersedia (${fmt(count)} transaksi)` : `${money(item.raw)} | ${fmt(count)} transaksi`;
    }
  };
  charts.regionalBar.update();

  $('categoryDataNote').textContent = 'Harga/kg kosong tidak diestimasi. Kategori Kurus digabung ke Kecil dan Gemuk ke Besar; kategori berat kosong dikelompokkan dari berat rata-rata aktual (Kecil <=30 kg, Sedang >30-60 kg, Besar >60 kg).';
}
async function market() {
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
            interaction: {mode: 'index', intersect: false},
            plugins: {legend: {position: 'bottom'}},
            scales: {
                count: {
                    type: 'linear',
                    position: 'left',
                    beginAtZero: true,
                    title: {display: true, text: 'Transaksi / ekor'},
                    ticks: {callback: value => fmt(value)}
                },
                price: {
                    type: 'linear',
                    position: 'right',
                    beginAtZero: true,
                    title: {display: true, text: 'Harga per kg'},
                    grid: {drawOnChartArea: false},
                    ticks: {callback: value => money(value)}
                }
            }
        }
    });
    table(
        'marketTable',
        ['Jalur penjualan', 'Transaksi', 'Babi terjual', 'Rata-rata/kg'],
        data.map(row => [
            row.jalur_penjualan,
            fmt(row.transaksi),
            row.jumlah_babi === null ? 'Data tidak tersedia' : fmt(row.jumlah_babi),
            row.harga_rata_rata === null ? 'Data tidak tersedia' : money(row.harga_rata_rata)
        ])
    );
}
async function quality() { const data = await api('/api/data-quality'); $('qualityCards').innerHTML = [['Total baris', data.total_baris], ['Total temuan', data.total_masalah], ['Jalur tersedia', data.channel_available]].map(item => `<div class="quality-card"><div class="kpi-value">${fmt(item[1])}</div>${item[0]}</div>`).join(''); table('qualityTable', ['Pemeriksaan', 'Jumlah', 'Status'], data.checks.map(row => [row.nama, row.jumlah, `<span class="${row.jumlah ? 'status-check' : 'status-valid'}">${row.status}</span>`])); }
async function prediction() { const data = await api('/api/prediction-metrics'); $('metrics').innerHTML = Object.entries(data.models).map(([name, model]) => `<div class="metric-row"><div class="metric"><small>${name}</small><b>MAE ${money(model.mae)}</b></div><div class="metric"><small>RMSE</small><b>${money(model.rmse)}</b></div><div class="metric"><small>R²</small><b>${model.r2}</b></div></div>`).join('') + `<small>${data.warning}</small>`; const model = data.models[data.model_used]; chart('modelChart', 'line', model.actual.map((_, index) => index + 1), [{label: 'Aktual', data: model.actual, borderColor: '#0d9488'}, {label: 'Prediksi', data: model.predicted, borderColor: '#f59e0b'}]); }
async function load(page) { try { if (page === 'overview') await overview(); if (page === 'trends') await trends(); if (page === 'population') await population(); if (page === 'sales') await sales(); if (page === 'categories') await categories(); if (page === 'market') await market(); if (page === 'quality') await quality(); if (page === 'prediction') await prediction(); } catch (error) { $('error').textContent = error.message; $('error').className = 'alert alert-danger'; } }
function navigate(page) {
    document.querySelectorAll('.page').forEach(element => element.classList.toggle('active', element.id === page));
    document.querySelectorAll('nav a').forEach(element => element.classList.toggle('active', element.dataset.page === page));
    $('title').textContent = document.querySelector(`nav a[data-page="${page}"]`).textContent.trim();
    $('pageHeader').classList.toggle('d-none', page === 'categories');
    $('globalFilters').classList.toggle('d-none', page === 'categories');
    $('kecamatanFilter').classList.toggle('d-none', page === 'population');
    $('salesChannelFilter').classList.toggle('d-none', page === 'market');
    $('error').className = 'alert d-none';
    load(page);
}
document.querySelectorAll('nav a').forEach(anchor => anchor.onclick = () => navigate(anchor.dataset.page));
['start', 'end', 'kecamatan', 'jalur_penjualan'].forEach(id => $(id).onchange = () => load(document.querySelector('.page.active').id));
$('wilayah1').onchange = () => load('population');
$('wilayah2').onchange = () => load('population');
$('reset').onclick = () => {
  ['start', 'end', 'kecamatan', 'jalur_penjualan'].forEach(id => $(id).value = '');
  load(document.querySelector('.page.active').id);
};
$('search').oninput = renderSales; $('menu').onclick = () => document.querySelector('.sidebar').classList.toggle('open');
$('predictForm').onsubmit = async event => { event.preventDefault(); try { const data = await api('/api/predict', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(Object.fromEntries(new FormData(event.target)))}); $('predictionResult').innerHTML = `<div class="prediction-result">Estimasi harga/kg<br>${money(data.prediksi_harga_per_kg)}<small class="d-block">Estimasi per ekor: ${money(data.estimasi_per_ekor)}</small></div>`; } catch (error) { $('predictionResult').innerHTML = `<div class="alert alert-danger">${error.message}</div>`; } };
async function loadOptions() {
  const [salesData, regionalData] = await Promise.all([api('/api/sales'), api('/api/regional-comparison')]);
  const rows = salesData;
  const regions = [...new Set(rows.rows.map(row => row.kecamatan).filter(Boolean))];
  const channels = [...new Set(rows.rows.map(row => row.jalur_penjualan).filter(Boolean))];
 
  regions.forEach(value => {
    $('kecamatan').insertAdjacentHTML('beforeend', `<option value="${value}">${value}</option>`);
    $('predictionKecamatan').insertAdjacentHTML('beforeend', `<option value="${value}">${value}</option>`);

    // Mengisi pilihan untuk perbandingan Analisis Wilayah
    $('wilayah1').insertAdjacentHTML('beforeend', `<option value="${value}">${value}</option>`);
    $('wilayah2').insertAdjacentHTML('beforeend', `<option value="${value}">${value}</option>`);
  });

  if (regions.length > 1) {
    $('wilayah1').value = regions[0];
    $('wilayah2').value = regions.find(value => value !== regions[0]) || '';
  }
  channels.forEach(value => {
    $('jalur_penjualan').insertAdjacentHTML('beforeend', `<option>${value}</option>`);
    $('predictionJalur').insertAdjacentHTML('beforeend', `<option>${value}</option>`);
  });

  regionalData.regions.forEach(value => {
    $('regionA').insertAdjacentHTML('beforeend', `<option value="${value}">${value}</option>`);
    $('regionB').insertAdjacentHTML('beforeend', `<option value="${value}">${value}</option>`);
  });
  regionalData.channels.forEach(value => $('comparisonChannel').insertAdjacentHTML('beforeend', `<option value="${value}">${value}</option>`));
  $('coverageCounties').textContent = regionalData.counties.map(value => value.replace(/^Kabupaten\s+/i, '')).join(', ');

  if (regionalData.regions.length > 1) {
    $('regionA').value = regionalData.regions.includes('Silaen') ? 'Silaen' : regionalData.regions[0];
    $('regionB').value = regionalData.regions.includes('Laguboti')
      ? 'Laguboti'
      : regionalData.regions.find(value => value !== $('regionA').value);
  }
  $('regionA').onchange = () => {
    if ($('regionA').value === $('regionB').value) {
      $('regionB').value = regionalData.regions.find(value => value !== $('regionA').value) || '';
    }
    categories();
  };
  $('regionB').onchange = () => {
    if ($('regionB').value === $('regionA').value) {
      $('regionA').value = regionalData.regions.find(value => value !== $('regionB').value) || '';
    }
    categories();
  };
  $('comparisonChannel').onchange = categories;
  $('swapRegions').onclick = () => {
    const regionA = $('regionA').value;
    $('regionA').value = $('regionB').value;
    $('regionB').value = regionA;
    categories();
  };
}
loadOptions().then(() => load('overview'));
