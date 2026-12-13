
from pathlib import Path
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import joblib
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = (
    ROOT / "models" / "experiments" / "tuning"
    / "random_forest_tuned.joblib"
)

NUMERIC_FEATURES = [
    "jumlah_ternak",
    "umur_ternak(bulan)",
    "berat_rata_rata_kg",
    "bulan",
    "hari_dalam_tahun_sin",
    "hari_dalam_tahun_cos",
]

CATEGORICAL_FEATURES = [
    "kabupaten",
    "kecamatan",
    "jenis_pembeli",
    "jenis_kelamin",
    "ras_ternak",
]

FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def get_tomorrow():
    today = datetime.now(
        ZoneInfo("Asia/Jakarta")
    ).date()

    return today + timedelta(days=1)


def prepare_input(payload):
    required = [
        "tanggal_penjualan",
        "jumlah_ternak",
        "umur_ternak(bulan)",
        "berat_rata_rata_kg",
        "kabupaten",
        "kecamatan",
        "jenis_pembeli",
        "jenis_kelamin",
        "ras_ternak",
    ]

    missing = [
        field for field in required
        if field not in payload or payload[field] in (None, "")
    ]

    if missing:
        raise ValueError(
            f"Input belum lengkap: {', '.join(missing)}"
        )

    try:
        sale_date = date.fromisoformat(
            str(payload["tanggal_penjualan"])
        )
    except ValueError:
        raise ValueError(
            "Format tanggal harus YYYY-MM-DD."
        )

    minimum_date = get_tomorrow()

    if sale_date < minimum_date:
        raise ValueError(
            f"Tanggal penjualan minimal {minimum_date}."
        )

    try:
        jumlah_ternak = float(payload["jumlah_ternak"])
        umur = float(payload["umur_ternak(bulan)"])
        berat = float(payload["berat_rata_rata_kg"])
    except (TypeError, ValueError):
        raise ValueError(
            "Jumlah ternak, umur, dan berat harus berupa angka."
        )

    if jumlah_ternak <= 0 or not jumlah_ternak.is_integer():
        raise ValueError(
            "Jumlah ternak harus berupa bilangan bulat positif."
        )

    if not np.isfinite(umur) or not np.isfinite(berat):
        raise ValueError("Umur dan berat harus berupa angka valid.")

    if umur <= 0 or berat <= 0:
        raise ValueError(
            "Umur dan berat ternak harus lebih dari nol."
        )

    day_of_year = sale_date.timetuple().tm_yday

    row = {
        "jumlah_ternak": jumlah_ternak,
        "umur_ternak(bulan)": umur,
        "berat_rata_rata_kg": berat,
        "bulan": sale_date.month,
        "hari_dalam_tahun_sin": np.sin(
            2 * np.pi * day_of_year / 365.25
        ),
        "hari_dalam_tahun_cos": np.cos(
            2 * np.pi * day_of_year / 365.25
        ),
        "kabupaten": str(payload["kabupaten"]).strip(),
        "kecamatan": str(payload["kecamatan"]).strip(),
        "jenis_pembeli": str(payload["jenis_pembeli"]).strip(),
        "jenis_kelamin": str(payload["jenis_kelamin"]).strip(),
        "ras_ternak": str(payload["ras_ternak"]).strip(),
    }

    if any(not row[field] for field in CATEGORICAL_FEATURES):
        raise ValueError(
            "Data kategorikal tidak boleh kosong."
        )

    return pd.DataFrame([row], columns=FEATURES), sale_date


def predict_price(payload):
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Model Random Forest Tuned tidak ditemukan."
        )

    model = joblib.load(MODEL_PATH)

    input_data, sale_date = prepare_input(payload)

    prediction = float(model.predict(input_data)[0])

    return {
        "model": "Random Forest Tuned",
        "tanggal_penjualan": sale_date.isoformat(),
        "predicted_price_per_kg": round(prediction),
        "currency": "IDR",
        "unit": "per kg",
    }
