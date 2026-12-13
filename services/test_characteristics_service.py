import unittest
from unittest.mock import patch

import pandas as pd

from services.characteristics_service import (
    regional_characteristics_comparison,
)


class RegionalCharacteristicsComparisonTests(unittest.TestCase):
    def setUp(self):
        self.source = pd.DataFrame([
            {
                "kecamatan": "Wilayah A",
                "kabupaten": "Kabupaten X",
                "jenis_pembeli": "Langsung",
                "kategori_berat": "Prestarter",
                "harga_jual_per_kg": 100,
                "total_berat_kg": 10,
            },
            {
                "kecamatan": "Wilayah A",
                "kabupaten": "Kabupaten X",
                "jenis_pembeli": "Langsung",
                "kategori_berat": "Prestarter",
                "harga_jual_per_kg": 200,
                "total_berat_kg": 10,
            },
            {
                "kecamatan": "Wilayah A",
                "kabupaten": "Kabupaten X",
                "jenis_pembeli": "Pasar",
                "kategori_berat": "Prestarter",
                "harga_jual_per_kg": 900,
                "total_berat_kg": 10,
            },
            {
                "kecamatan": "Wilayah B",
                "kabupaten": "Kabupaten Y",
                "jenis_pembeli": "Langsung",
                "kategori_berat": "Prestarter",
                "harga_jual_per_kg": 400,
                "total_berat_kg": 10,
            },
            {
                "kecamatan": "Wilayah B",
                "kabupaten": "Kabupaten Y",
                "jenis_pembeli": "Langsung",
                "kategori_berat": "Prestarter",
                "harga_jual_per_kg": 800,
                "total_berat_kg": 10,
            },
        ])

    @patch("services.characteristics_service.load_data")
    def test_applies_region_and_channel_filters(self, load_data):
        load_data.return_value = self.source.copy()

        result = regional_characteristics_comparison({
            "region_a": "Wilayah A",
            "region_b": "Wilayah B",
            "sales_channel": "Langsung",
        })

        self.assertEqual(result["overall"]["A"]["average"], 150)
        self.assertEqual(result["overall"]["B"]["average"], 600)
        self.assertEqual(result["overall"]["A"]["transactions"], 2)
        self.assertEqual(result["overall"]["B"]["transactions"], 2)
        self.assertEqual(
            result["category_comparison"]["Prestarter"]["A"]["average"],
            150,
        )

    @patch("services.characteristics_service.load_data")
    def test_missing_region_keeps_available_region_data(self, load_data):
        load_data.return_value = self.source.copy()

        result = regional_characteristics_comparison({
            "region_a": "Wilayah A",
            "region_b": "Wilayah B",
            "sales_channel": "Pasar",
        })

        self.assertEqual(result["overall"]["A"]["average"], 900)
        self.assertEqual(result["overall"]["A"]["transactions"], 1)
        self.assertIsNone(result["overall"]["B"]["average"])
        self.assertEqual(result["overall"]["B"]["transactions"], 0)
        self.assertIsNone(
            result["category_comparison"]["Starter"]["A"]["average"]
        )
        self.assertEqual(
            result["category_comparison"]["Prestarter"]["A"]["average"],
            900,
        )
        self.assertIsNone(
            result["category_comparison"]["Prestarter"]["B"]["average"]
        )


if __name__ == "__main__":
    unittest.main()
