import { api, money, fmt, $ } from '../core/api.js';
import { chart } from '../core/charts.js';

function renderComparison(randomForestPrice, baselinePrice) {
    chart('modelChart', 'bar', [
        'Random Forest (input)',
        'Rata-rata historis'
    ], [{
        label: 'Estimasi harga/kg',
        data: [randomForestPrice, baselinePrice],
        backgroundColor: ['#0d9488', '#f59e0b'],
        borderRadius: 6
    }], {
        indexAxis: 'y',
        maintainAspectRatio: false,
        plugins: {
            legend: {display: false}
        },
        scales: {
            x: {
                beginAtZero: true,
                ticks: {
                    callback: value => money(value)
                }
            },
            y: {
                grid: {display: false}
            }
        }
    });
}

export async function prediction() {
    const metrics = await api('/api/prediction-metrics');

    $('metrics').innerHTML = `
        <div class="metric-row">
            <div class="metric">
                <small>MAE baseline</small>
                <b>${money(metrics.baseline_mae)}/kg</b>
            </div>
            <div class="metric">
                <small>MAE Random Forest</small>
                <b>${money(metrics.random_forest_mae)}/kg</b>
            </div>
        </div>
        <small>
            Holdout ${fmt(metrics.holdout_rows)} transaksi,
            ${metrics.holdout_start}–${metrics.holdout_end}.
        </small>
    `;

    renderComparison(
        null,
        metrics.historical_baseline_price_per_kg
    );
    $('predictionResult').innerHTML = `
        <p>
            Rata-rata historis saat ini:
            <strong>${money(metrics.historical_baseline_price_per_kg)}/kg</strong>
            dari ${fmt(metrics.reference_transactions)} transaksi.
        </p>
    `;

    const form = $('predictForm');
    const dateInput = form.elements.namedItem('tanggal_penjualan');
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    const minimumDate = [
        tomorrow.getFullYear(),
        String(tomorrow.getMonth() + 1).padStart(2, '0'),
        String(tomorrow.getDate()).padStart(2, '0')
    ].join('-');
    dateInput.min = minimumDate;
    if (!dateInput.value || dateInput.value < minimumDate) {
        dateInput.value = minimumDate;
    }

    form.onsubmit = async event => {
        event.preventDefault();
        const formData = new FormData(form);
        const payload = {
            tanggal_penjualan: formData.get('tanggal_penjualan'),
            kabupaten: formData.get('kabupaten'),
            kecamatan: formData.get('kecamatan'),
            jenis_pembeli: formData.get('jenis_pembeli'),
            jumlah_ternak: Number(formData.get('jumlah_ternak')),
            'umur_ternak(bulan)': Number(
                formData.get('umur_ternak(bulan)')
            ),
            berat_rata_rata_kg: Number(
                formData.get('berat_rata_rata_kg')
            ),
            jenis_kelamin: formData.get('jenis_kelamin'),
            ras_ternak: formData.get('ras_ternak')
        };
        const button = form.querySelector('button[type="submit"]');
        button.disabled = true;
        button.textContent = 'Menghitung...';

        try {
            const result = await api('/api/predict', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(payload)
            });
            const estimate = Number(result.predicted_price_per_kg);
            const baseline = Number(
                result.historical_baseline_price_per_kg
            );
            $('predictionResult').innerHTML = `
                <div class="prediction-result">
                    <h3>Estimasi Random Forest</h3>
                    <h2>${money(estimate)}/kg</h2>
                    <p>Per ekor (${fmt(payload.berat_rata_rata_kg)} kg): ${money(
                        estimate * payload.berat_rata_rata_kg
                    )}</p>
                    <small>Baseline historis: ${money(baseline)}/kg</small>
                </div>
            `;
            $('predictionChartHint').textContent =
                `Estimasi untuk ${payload.kecamatan}, ${payload.kabupaten}; ` +
                `${result.tanggal_penjualan}.`;
            renderComparison(estimate, baseline);
        } catch (error) {
            $('predictionResult').innerHTML = `
                <div class="prediction-result">
                    <p>Prediksi gagal dilakukan.</p>
                    <p>${error.message || 'Terjadi kesalahan pada server.'}</p>
                </div>
            `;
        } finally {
            button.disabled = false;
            button.textContent = 'Hitung estimasi';
        }
    };
}
