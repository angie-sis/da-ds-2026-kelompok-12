
import { api, money, $ } from '../core/api.js';

export async function prediction() {
    const metrics = $('metrics');
    const form = $('predictForm');
    const result = $('predictionResult');

    // Menampilkan informasi model
    try {
        const data = await api('/api/prediction-metrics');

        metrics.innerHTML = `
            <div class="metric-row">
                <div class="metric">
                    <small>Model Prediksi</small>
                    <b>${data.model_used}</b>
                </div>
                <div class="metric">
                    <small>Status</small>
                    <b>${data.model_status}</b>
                </div>
                <div class="metric">
                    <small>Target Prediksi</small>
                    <b>Harga Jual per Kg</b>
                </div>
            </div>
        `;
    } catch (error) {
        metrics.innerHTML = `
            <p>Gagal memuat informasi model prediksi.</p>
        `;
        console.error(error);
    }

    if (!form) return;

    // Mengatur tanggal minimal menjadi besok
    const dateInput = form.elements.namedItem('tanggal_penjualan');

    if (dateInput) {
        const tomorrow = new Date();
        tomorrow.setDate(tomorrow.getDate() + 1);

        const minDate = [
            tomorrow.getFullYear(),
            String(tomorrow.getMonth() + 1).padStart(2, '0'),
            String(tomorrow.getDate()).padStart(2, '0')
        ].join('-');

        dateInput.min = minDate;

        if (!dateInput.value || dateInput.value < minDate) {
            dateInput.value = minDate;
        }
    }

    // Menangani pengiriman form prediksi
    form.onsubmit = async (event) => {
        event.preventDefault();

        const formData = new FormData(form);

        const payload = {
            tanggal_penjualan: formData.get('tanggal_penjualan'),
            jumlah_ternak: Number(formData.get('jumlah_ternak')),
            'umur_ternak(bulan)': Number(
                formData.get('umur_ternak(bulan)')
            ),
            berat_rata_rata_kg: Number(
                formData.get('berat_rata_rata_kg')
            ),
            kecamatan: formData.get('kecamatan'),
            jenis_pembeli: formData.get('jenis_pembeli'),
            jenis_kelamin: formData.get('jenis_kelamin'),
            ras_ternak: formData.get('ras_ternak')
        };

        const button = form.querySelector('button[type="submit"]');

        button.disabled = true;
        button.textContent = 'Menghitung...';

        result.innerHTML = '';

        try {
            const data = await api('/api/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            const hargaPerKg = Number(data.predicted_price_per_kg);
            const berat = payload.berat_rata_rata_kg;
            const hargaPerEkor = hargaPerKg * berat;

            result.innerHTML = `
                <div class="prediction-result">
                    <h3>Estimasi harga/kg</h3>
                    <h2>${money(hargaPerKg)}</h2>
                    <h3>Estimasi per ekor: ${money(hargaPerEkor)}</h3>
                    <small>
                        Model: ${data.model}<br>
                        Tanggal penjualan: ${data.tanggal_penjualan}
                    </small>
                </div>
            `;

        } catch (error) {
            result.innerHTML = `
                <div class="prediction-result">
                    <p>Prediksi gagal dilakukan.</p>
                    <p>${error.message || 'Terjadi kesalahan pada server.'}</p>
                </div>
            `;

            console.error('Prediction error:', error);

        } finally {
            button.disabled = false;
            button.textContent = 'Hitung estimasi';
        }
    };
}
