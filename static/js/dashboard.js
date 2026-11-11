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
async function api(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw Error(data.error || 'Permintaan gagal');
  return data;
}
function chart(id, type, labels, datasets) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart($(id), {type, data: {labels, datasets}, options: {responsive: true, plugins: {legend: {position: 'bottom'}}, scales: type === 'doughnut' ? {} : {y: {ticks: {callback: value => fmt(value)}}}}});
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
  const data = await api('/api/price-trends?' + params());
  const datasets = period => [{label: 'Rata-rata', data: period.average, borderColor: '#0d9488', backgroundColor: '#0d948822', fill: true}, {label: 'Tertinggi', data: period.highest, borderColor: '#f59e0b'}, {label: 'Terendah', data: period.lowest, borderColor: '#4f46e5'}];
  chart('trendChart', 'line', data.weekly.labels, datasets(data.weekly)); chart('trendMonthlyChart', 'line', data.monthly.labels, datasets(data.monthly));
  table('trendTable', ['Tanggal', 'Kecamatan', 'Jalur', 'Harga/kg', 'Berat'], data.rows.slice(-25).reverse().map(row => [row.tanggal_jual, row.kecamatan, row.jalur_penjualan || 'Belum tersedia', money(row.harga_per_kg_rp), row.berat_rata_rata_kg + ' kg']));
}
async function population() {
  const data = await api('/api/regional-analysis?' + params());
  chart('popFullChart', 'bar', data.map(row => row.kecamatan), [{label: 'Harga/kg', data: data.map(row => row.harga_rata_rata), backgroundColor: '#4f46e5'}, {label: 'Populasi', data: data.map(row => row.populasi), backgroundColor: '#0d9488'}, {label: 'Produksi', data: data.map(row => row.produksi), backgroundColor: '#f59e0b'}]);
  table('popTable', ['Kecamatan', 'Transaksi', 'Harga/kg', 'Populasi', 'Produksi'], data.map(row => [row.kecamatan, row.transaksi, money(row.harga_rata_rata), fmt(row.populasi), fmt(row.produksi)]));
}
let salesRows = [], salesPage = 1;
function renderSales() {
  const query = ($('search').value || '').toLowerCase(), rows = salesRows.filter(row => [row.id_transaksi, row.id_peternak].join(' ').toLowerCase().includes(query)), start = (salesPage - 1) * 25;
  table('salesTable', ['ID', 'Tanggal', 'Peternak', 'Kecamatan', 'Jalur', 'Jumlah', 'Berat', 'Harga/kg', 'Harga/ekor'], rows.slice(start, start + 25).map(row => [row.id_transaksi, row.tanggal_jual, row.id_peternak, row.kecamatan, row.jalur_penjualan || 'Belum tersedia', row.jumlah_babi, row.berat_rata_rata_kg + ' kg', money(row.harga_per_kg_rp), money(row.harga_jual_per_ekor_rp)]));
  $('pagination').innerHTML = `<button class="btn btn-sm btn-light" ${salesPage === 1 ? 'disabled' : ''} onclick="salesPage--;renderSales()">Sebelumnya</button> <span class="mx-2">Halaman ${salesPage}</span><button class="btn btn-sm btn-light" ${start + 25 >= rows.length ? 'disabled' : ''} onclick="salesPage++;renderSales()">Berikutnya</button>`;
}
async function sales() { salesRows = (await api('/api/sales?' + params())).rows; salesPage = 1; renderSales(); }
async function categories() { const data = await api('/api/animal-categories?' + params()); chart('catBar', 'bar', data.labels, [{label: 'Jumlah', data: data.jumlah, backgroundColor: '#0d9488'}, {label: 'Rata-rata harga/kg', data: data.rata_harga, backgroundColor: '#f59e0b'}]); chart('gender', 'doughnut', Object.keys(data.gender), [{data: Object.values(data.gender), backgroundColor: colors}]); }
async function market() { const data = await api('/api/sales-channels?' + params()); chart('marketChart', 'bar', data.map(row => row.jalur_penjualan), [{label: 'Rata-rata harga/kg', data: data.map(row => row.harga_rata_rata), backgroundColor: '#0d9488'}, {label: 'Transaksi', data: data.map(row => row.transaksi), backgroundColor: '#f59e0b'}]); table('marketTable', ['Jalur penjualan', 'Transaksi', 'Babi terjual', 'Rata-rata/kg'], data.map(row => [row.jalur_penjualan, row.transaksi, row.jumlah_babi, money(row.harga_rata_rata)])); }
async function quality() { const data = await api('/api/data-quality'); $('qualityCards').innerHTML = [['Total baris', data.total_baris], ['Total temuan', data.total_masalah], ['Jalur tersedia', data.channel_available]].map(item => `<div class="quality-card"><div class="kpi-value">${fmt(item[1])}</div>${item[0]}</div>`).join(''); table('qualityTable', ['Pemeriksaan', 'Jumlah', 'Status'], data.checks.map(row => [row.nama, row.jumlah, `<span class="${row.jumlah ? 'status-check' : 'status-valid'}">${row.status}</span>`])); }
async function prediction() { const data = await api('/api/prediction-metrics'); $('metrics').innerHTML = Object.entries(data.models).map(([name, model]) => `<div class="metric-row"><div class="metric"><small>${name}</small><b>MAE ${money(model.mae)}</b></div><div class="metric"><small>RMSE</small><b>${money(model.rmse)}</b></div><div class="metric"><small>R²</small><b>${model.r2}</b></div></div>`).join('') + `<small>${data.warning}</small>`; const model = data.models[data.model_used]; chart('modelChart', 'line', model.actual.map((_, index) => index + 1), [{label: 'Aktual', data: model.actual, borderColor: '#0d9488'}, {label: 'Prediksi', data: model.predicted, borderColor: '#f59e0b'}]); }
async function load(page) { try { if (page === 'overview') await overview(); if (page === 'trends') await trends(); if (page === 'population') await population(); if (page === 'sales') await sales(); if (page === 'categories') await categories(); if (page === 'market') await market(); if (page === 'quality') await quality(); if (page === 'prediction') await prediction(); } catch (error) { $('error').textContent = error.message; $('error').className = 'alert alert-danger'; } }
function navigate(page) { document.querySelectorAll('.page').forEach(element => element.classList.toggle('active', element.id === page)); document.querySelectorAll('nav a').forEach(element => element.classList.toggle('active', element.dataset.page === page)); $('title').textContent = document.querySelector(`nav a[data-page="${page}"]`).textContent.trim(); $('error').className = 'alert d-none'; load(page); }
document.querySelectorAll('nav a').forEach(anchor => anchor.onclick = () => navigate(anchor.dataset.page));
['start', 'end', 'kecamatan', 'jalur_penjualan'].forEach(id => $(id).onchange = () => load(document.querySelector('.page.active').id));
$('reset').onclick = () => { ['start', 'end', 'kecamatan', 'jalur_penjualan'].forEach(id => $(id).value = ''); load('overview'); };
$('search').oninput = renderSales; $('menu').onclick = () => document.querySelector('.sidebar').classList.toggle('open');
$('predictForm').onsubmit = async event => { event.preventDefault(); try { const data = await api('/api/predict', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(Object.fromEntries(new FormData(event.target)))}); $('predictionResult').innerHTML = `<div class="prediction-result">Estimasi harga/kg<br>${money(data.prediksi_harga_per_kg)}<small class="d-block">Estimasi per ekor: ${money(data.estimasi_per_ekor)}</small></div>`; } catch (error) { $('predictionResult').innerHTML = `<div class="alert alert-danger">${error.message}</div>`; } };
async function loadOptions() {
  const rows = await api('/api/sales');
  const regions = [...new Set(rows.rows.map(row => row.kecamatan).filter(Boolean))];
  const channels = [...new Set(rows.rows.map(row => row.jalur_penjualan).filter(Boolean))];
  regions.forEach(value => {
    $('kecamatan').insertAdjacentHTML('beforeend', `<option>${value}</option>`);
    $('predictionKecamatan').insertAdjacentHTML('beforeend', `<option>${value}</option>`);
  });
  channels.forEach(value => {
    $('jalur_penjualan').insertAdjacentHTML('beforeend', `<option>${value}</option>`);
    $('predictionJalur').insertAdjacentHTML('beforeend', `<option>${value}</option>`);
  });
}
loadOptions().then(() => load('overview'));
