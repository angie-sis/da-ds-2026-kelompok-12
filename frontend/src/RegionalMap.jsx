
import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';

const locations = {
  Silaen: [2.3872, 99.2054],
  Laguboti: [2.35262, 99.12633],
  Balige: [2.3342, 99.06549],
  Porsea: [2.44479, 99.15607],
  'Siborong-borong': [2.2156, 99.0183],
  Sipahutar: [2.1151, 99.0879],
  Tarutung: [2.02079, 98.96702],
  Sipoholon: [2.0649, 98.9465],
};

const fmt = (value) =>
  new Intl.NumberFormat('id-ID').format(value);

const rupiah = (value) =>
  new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency: 'IDR',
    maximumFractionDigits: 0,
  }).format(value);

const metrics = {
  transaksi: 'Jumlah Transaksi',
  jumlah_ternak: 'Jumlah Ternak Terjual',
  harga_rata_rata: 'Harga Rata-rata/kg',
  total_pendapatan: 'Total Penjualan',
};

export default function RegionalMap() {
  const mapRef = useRef(null);
  const instanceRef = useRef(null);
  const markersRef = useRef(null);

  const [data, setData] = useState([]);
  const [metric, setMetric] = useState('transaksi');
  const [error, setError] = useState('');
  const [comparison, setComparison] = useState([]);

  useEffect(() => {
    const map = L.map(mapRef.current, {
      scrollWheelZoom: false,
    });

    const bounds = L.latLngBounds(
      Object.values(locations)
    );

    map.fitBounds(bounds, {
      padding: [25, 25],
    });

    L.tileLayer(
      'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
      {
        maxZoom: 19,
        attribution: '&copy; OpenStreetMap contributors',
      }
    ).addTo(map);

    instanceRef.current = map;

    markersRef.current = L.layerGroup().addTo(map);

    const section = document.getElementById('population');

    const observer = new MutationObserver(() => {
      if (section.classList.contains('active')) {
        requestAnimationFrame(() => {
          map.invalidateSize();

          map.fitBounds(bounds, {
            padding: [25, 25],
          });

          setComparison([
            document.getElementById('wilayah1')?.value,
            document.getElementById('wilayah2')?.value,
          ]);
        });
      }
    });

    observer.observe(section, {
      attributes: true,
      attributeFilter: ['class'],
    });

    return () => {
      observer.disconnect();
      map.remove();
    };
  }, []);

  useEffect(() => {
    let controller;

    async function loadData() {
      controller?.abort();

      controller = new AbortController();

      const query = new URLSearchParams();

      const filters = [
        ['start', 'start'],
        ['end', 'end'],
        ['jalur_penjualan', 'jenis_pembeli'],
      ];

      filters.forEach(([id, parameter]) => {
        const value = document.getElementById(id)?.value;

        if (value) {
          query.set(parameter, value);
        }
      });

      setError('');

      try {
        const response = await fetch(
          '/api/regional-analysis?' + query.toString(),
          { signal: controller.signal }
        );

        if (!response.ok) {
          throw new Error('Gagal mengambil data wilayah.');
        }

        const result = await response.json();

        setData(result);

      } catch (err) {
        if (err.name !== 'AbortError') {
          setData([]);
          setError(err.message);
        }
      }
    }

    function handleChange(event) {
      const id = event.target.id;

      if (
        ['start', 'end', 'jalur_penjualan'].includes(id)
      ) {
        loadData();
      }

      if (['wilayah1', 'wilayah2'].includes(id)) {
        setComparison([
          document.getElementById('wilayah1')?.value,
          document.getElementById('wilayah2')?.value,
        ]);
      }
    }

    const reset = () => queueMicrotask(loadData);

    document.addEventListener('change', handleChange);

    document
      .getElementById('reset')
      ?.addEventListener('click', reset);

    loadData();

    return () => {
      controller?.abort();

      document.removeEventListener(
        'change',
        handleChange
      );

      document
        .getElementById('reset')
        ?.removeEventListener('click', reset);
    };
  }, []);

  useEffect(() => {
    if (!markersRef.current) return;

    markersRef.current.clearLayers();

    const maximum = Math.max(
      1,
      ...data.map((item) => Number(item[metric]) || 0)
    );

    Object.entries(locations).forEach(([name, coords]) => {
      const row = data.find(
        (item) => item.kecamatan === name
      );

      const value = Number(row?.[metric]) || 0;

      const selectedIndex = comparison.indexOf(name);

      const color =
        selectedIndex === 0
          ? '#0d9488'
          : selectedIndex === 1
          ? '#f59e0b'
          : row
          ? '#64748b'
          : '#cbd5e1';

      const marker = L.circleMarker(coords, {
        radius: row
          ? 8 + 18 * Math.sqrt(value / maximum)
          : 6,
        fillColor: color,
        color: '#ffffff',
        weight: 2,
        fillOpacity: 0.85,
      }).addTo(markersRef.current);

      const popup = document.createElement('div');

      const title = document.createElement('strong');
      title.textContent = name;
      popup.appendChild(title);

      const details = [
        `Transaksi: ${fmt(row?.transaksi || 0)}`,
        `Ternak terjual: ${fmt(row?.jumlah_ternak || 0)} ekor`,
        `Harga rata-rata/kg: ${
          row ? rupiah(row.harga_rata_rata) : 'Tidak ada data'
        }`,
        `Total penjualan: ${rupiah(row?.total_pendapatan || 0)}`,
      ];

      details.forEach((detail) => {
        const paragraph = document.createElement('p');
        paragraph.textContent = detail;
        popup.appendChild(paragraph);
      });

      marker.bindPopup(popup);

      marker.bindTooltip(name);
    });
  }, [data, metric, comparison]);

  return (
    <article className="card regional-map-card">

      <div className="regional-map-heading">

        <div>
          <h3>Peta Persebaran Transaksi Peternakan</h3>

          <p>
            Persebaran transaksi berdasarkan kecamatan
            di Kabupaten Toba dan Tapanuli Utara.
          </p>
        </div>

        <label>
          Visualisasi berdasarkan

          <select
            className="form-select"
            value={metric}
            onChange={(event) =>
              setMetric(event.target.value)
            }
          >
            {Object.entries(metrics).map(([key, label]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </select>
        </label>

      </div>

      <div
        ref={mapRef}
        className="regional-map-canvas"
      />

      <div className="regional-map-legend">

        <span>
          <i style={{ background: '#0d9488' }} />
          Wilayah 1
        </span>

        <span>
          <i style={{ background: '#f59e0b' }} />
          Wilayah 2
        </span>

        <span>
          <i style={{ background: '#64748b' }} />
          Wilayah lainnya
        </span>

      </div>

      <p className="regional-map-note">
        Klik titik kecamatan untuk melihat informasi
        transaksi, jumlah ternak, dan harga jual.
        Titik merupakan lokasi representatif kecamatan,
        bukan lokasi pasti peternakan.
      </p>

      {error && (
        <p className="text-danger">{error}</p>
      )}

    </article>
  );
}
