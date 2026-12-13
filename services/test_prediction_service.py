import unittest
from datetime import date
from unittest.mock import patch

import pandas as pd

from services.prediction_service import (
    predict_price,
    prepare_input,
)


class PredictionServiceTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "tanggal_penjualan": "2026-12-14",
            "jumlah_ternak": 2,
            "umur_ternak(bulan)": 6,
            "berat_rata_rata_kg": 40,
            "kabupaten": "Kabupaten Tapanuli Utara",
            "kecamatan": "Tarutung",
            "jenis_pembeli": "Pedagang",
            "jenis_kelamin": "Betina",
            "ras_ternak": "Duroc",
        }

    @patch("services.prediction_service.get_tomorrow", return_value=date(2026, 12, 13))
    def test_prepares_input_with_selected_county(self, _get_tomorrow):
        data, sale_date = prepare_input(self.payload)

        self.assertEqual(sale_date, date(2026, 12, 14))
        self.assertEqual(
            data.loc[0, "kabupaten"],
            "Kabupaten Tapanuli Utara",
        )
        self.assertEqual(data.loc[0, "kecamatan"], "Tarutung")

    @patch("services.prediction_service.joblib.load")
    @patch("services.prediction_service.get_tomorrow", return_value=date(2026, 12, 13))
    def test_returns_input_estimate_and_historical_baseline(
        self,
        _get_tomorrow,
        load_model,
    ):
        model = load_model.return_value
        model.predict.return_value = [47000]
        history = pd.DataFrame({
            "harga_jual_per_kg": [40000, 50000, None],
            "tanggal_penjualan": [
                "2026-01-01",
                "2026-01-03",
                "2026-01-05",
            ],
        })

        with patch("services.prediction_service.MODEL_PATH") as model_path:
            model_path.exists.return_value = True
            result = predict_price(self.payload, history)

        self.assertEqual(result["predicted_price_per_kg"], 47000)
        self.assertEqual(result["historical_baseline_price_per_kg"], 45000)
        self.assertEqual(result["reference_transactions"], 2)

    def test_requires_county(self):
        payload = self.payload.copy()
        payload.pop("kabupaten")

        with self.assertRaisesRegex(ValueError, "kabupaten"):
            prepare_input(payload)


if __name__ == "__main__":
    unittest.main()
