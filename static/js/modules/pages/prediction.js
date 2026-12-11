// ==========================================
// PRICE PREDICTION
// ==========================================

import { api, money, $ } from '../core/api.js';
import { chart } from '../core/charts.js';

export async function prediction() {
    const data = await api('/api/prediction-metrics');

    $('metrics').innerHTML = Object.entries(data.models)
        .map(([name, model]) => `
            <div class="metric-row">
                <div class="metric">
                    <small>${name}</small>
                    <b>MAE ${money(model.mae)}</b>
                </div>
                <div class="metric">
                    <small>RMSE</small>
                    <b>${money(model.rmse)}</b>
                </div>
                <div class="metric">
                    <small>R²</small>
                    <b>${model.r2}</b>
                </div>
            </div>
        `).join('') + `<small>${data.warning}</small>`;

    const model = data.models[data.model_used];

    chart(
        'modelChart',
        'line',
        model.actual.map((_, index) => index + 1),
        [
            {
                label: 'Aktual',
                data: model.actual,
                borderColor: '#0d9488'
            },
            {
                label: 'Prediksi',
                data: model.predicted,
                borderColor: '#f59e0b'
            }
        ]
    );
}
