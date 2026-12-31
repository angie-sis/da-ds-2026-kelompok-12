
from datetime import date, datetime, timedelta
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import joblib
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

TUNING_DIR = ROOT / "models" / "experiments" / "tuning_v2"

MODEL_PATH = TUNING_DIR / "random_forest_tuned.joblib"
METRICS_PATH = TUNING_DIR / "holdout_metrics.csv"
SUMMARY_PATH = TUNING_DIR / "tuning_summary.json"

TARGET = "harga_jual_per_kg"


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
        *CATEGORICAL_FEATURES,
    ]

    missing = [
        field
        for field in required
        if field not in payload
        or payload[field] in (None, "")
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
        ) from None

    minimum_date = get_tomorrow()

    if sale_date < minimum_date:
        raise ValueError(
            f"Tanggal penjualan minimal {minimum_date}."
        )

    try:
        jumlah_ternak = float(
            payload["jumlah_ternak"]
        )

        umur = float(
            payload["umur_ternak(bulan)"]
        )

        berat = float(
            payload["berat_rata_rata_kg"]
        )

    except (TypeError, ValueError):
        raise ValueError(
            "Jumlah ternak, umur, dan berat harus berupa angka."
        ) from None

    if not np.isfinite(
        [jumlah_ternak, umur, berat]
    ).all():

        raise ValueError(
            "Jumlah ternak, umur, dan berat harus valid."
        )

    if jumlah_ternak <= 0 or not jumlah_ternak.is_integer():
        raise ValueError(
            "Jumlah ternak harus berupa bilangan bulat positif."
        )

    if umur <= 0 or berat <= 0:
        raise ValueError(
            "Umur dan berat ternak harus lebih dari nol."
        )

    day_of_year = sale_date.timetuple().tm_yday

    days_in_year = (
        366
        if pd.Timestamp(sale_date).is_leap_year
        else 365
    )

    row = {
        "jumlah_ternak": jumlah_ternak,
        "umur_ternak(bulan)": umur,
        "berat_rata_rata_kg": berat,
        "bulan": sale_date.month,

        "hari_dalam_tahun_sin": np.sin(
            2 * np.pi * day_of_year / days_in_year
        ),

        "hari_dalam_tahun_cos": np.cos(
            2 * np.pi * day_of_year / days_in_year
        ),
    }

    row.update({
        field: str(payload[field]).strip()
        for field in CATEGORICAL_FEATURES
    })

    if any(
        not row[field]
        for field in CATEGORICAL_FEATURES
    ):
        raise ValueError(
            "Data kategorikal tidak boleh kosong."
        )

    return (
        pd.DataFrame(
            [row],
            columns=FEATURES,
        ),
        sale_date,
    )


def _historical_summary(data):

    if TARGET not in data:
        raise RuntimeError(
            f"Kolom {TARGET} tidak tersedia."
        )

    prices = pd.to_numeric(
        data[TARGET],
        errors="coerce",
    )

    prices = prices[
        np.isfinite(prices)
    ]

    if prices.empty:
        raise RuntimeError(
            "Tidak ada harga historis yang valid."
        )

    rows = data.loc[prices.index]

    dates = pd.to_datetime(
        rows["tanggal_penjualan"],
        errors="coerce",
    ).dropna()

    if dates.empty:
        raise RuntimeError(
            "Tanggal transaksi historis tidak tersedia."
        )

    return {
        "price": prices,
        "transactions": int(len(prices)),
        "start": dates.min().date().isoformat(),
        "end": dates.max().date().isoformat(),
    }


def predict_price(payload, history):

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Model Random Forest Tuned tidak ditemukan. "
            "Jalankan proses tuning terlebih dahulu."
        )

    input_data, sale_date = prepare_input(
        payload
    )

    model = joblib.load(
        MODEL_PATH
    )

    prediction = float(
        model.predict(input_data)[0]
    )

    baseline = _historical_summary(
        history
    )

    if not np.isfinite(prediction):
        raise RuntimeError(
            "Model menghasilkan prediksi yang tidak valid."
        )

    return {
        "model": "Random Forest Tuned",

        "tanggal_penjualan": sale_date.isoformat(),

        "predicted_price_per_kg": round(
            prediction
        ),

        "historical_baseline_price_per_kg": round(
            float(baseline["price"].mean())
        ),

        "reference_transactions": baseline["transactions"],

        "reference_start": baseline["start"],

        "reference_end": baseline["end"],

        "currency": "IDR",

        "unit": "per kg",
    }


def prediction_metrics(data):

    if not METRICS_PATH.exists():
        raise FileNotFoundError(
            "File metrik holdout tidak ditemukan."
        )

    if not SUMMARY_PATH.exists():
        raise FileNotFoundError(
            "File tuning summary tidak ditemukan."
        )

    metrics = pd.read_csv(
        METRICS_PATH,
        index_col=0,
    )

    with SUMMARY_PATH.open(
        encoding="utf-8"
    ) as file:

        summary = json.load(file)

    baseline = _historical_summary(
        data
    )

    baseline_mae = float(
        metrics.loc["Baseline", "mae"]
    )

    random_forest_mae = float(
        metrics.loc["Random Forest Tuned", "mae"]
    )

    if baseline_mae < random_forest_mae:
        model_status = (
            "Baseline memiliki MAE holdout lebih rendah "
            "daripada Random Forest Tuned."
        )
    elif random_forest_mae < baseline_mae:
        model_status = (
            "Random Forest Tuned memiliki MAE holdout "
            "lebih rendah daripada baseline."
        )
    else:
        model_status = (
            "Random Forest Tuned dan baseline memiliki "
            "MAE holdout yang sama."
        )

    return {
        "model_used": (
            "Random Forest Tuned + baseline historis"
        ),

        "model_status": model_status,

        "target": TARGET,

        "unit": "IDR/kg",

        "holdout_rows": summary["holdout_rows"],

        "holdout_start": summary["holdout_start"],

        "holdout_end": summary["holdout_end"],

        "baseline_mae": baseline_mae,

        "random_forest_mae": random_forest_mae,

        "historical_baseline_price_per_kg": round(
            float(baseline["price"].mean())
        ),

        "reference_transactions": baseline["transactions"],

        "reference_start": baseline["start"],

        "reference_end": baseline["end"],
    }
