
import Chart from 'chart.js/auto';
import flatpickr from 'flatpickr';

import { Indonesian } from 'flatpickr/dist/l10n/id.js';

let initialization;

export function initializeDashboard() {
  if (initialization) {
    return initialization;
  }

  initialization = (async () => {
    window.Chart = Chart;

    await import('../../static/js/modules/app.js');

    const startPicker = flatpickr('#start', {
      locale: Indonesian,
      dateFormat: 'Y-m-d',
      altInput: true,
      altFormat: 'd/m/Y',
      disableMobile: true,

      onChange: (dates) => {
        endPicker.set('minDate', dates[0] || null);
      },
    });

    const endPicker = flatpickr('#end', {
      locale: Indonesian,
      dateFormat: 'Y-m-d',
      altInput: true,
      altFormat: 'd/m/Y',
      disableMobile: true,

      onChange: (dates) => {
        startPicker.set('maxDate', dates[0] || null);
      },
    });

    document
      .getElementById('reset')
      ?.addEventListener('click', () => {
        startPicker.clear();
        endPicker.clear();

        startPicker.set('maxDate', null);
        endPicker.set('minDate', null);
      });
  })();

  return initialization;
}
