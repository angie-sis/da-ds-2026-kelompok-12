
import { createRoot } from 'react-dom/client';

import 'bootstrap/dist/css/bootstrap.min.css';
import 'bootstrap-icons/font/bootstrap-icons.css';
import 'flatpickr/dist/flatpickr.min.css';
import 'leaflet/dist/leaflet.css';

import '../../static/css/style.css';
import './regional-map.css';

import App from './App.jsx';

createRoot(document.getElementById('root')).render(
  <App />
);
