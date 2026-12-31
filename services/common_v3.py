
"""Konfigurasi bersama tuning dan evaluasi FarmScope v3."""

from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer


# =====================================================
# CONFIGURATION
# =====================================================

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = (
    ROOT
    / "data"
    / "preprocessed"
    / "active_dataset.csv"
)

TARGET = "harga_jual_per_kg"

DATE_COLUMN = "tanggal_penjualan"

RANDOM_STATE = 42


# =====================================================
# FEATURE DEFINITIONS
# =====================================================

NUMERIC_FEATURES = [
    "jumlah_ternak",
    "umur_ternak(bulan)",
    "berat_rata_rata_kg",
    "bulan",
    "hari_dalam_tahun_sin",
    "hari_dalam_tahun_cos",
    "previous_day_mean",
    "rolling_7_mean",
    "rolling_7_std",
]

CATEGORICAL_FEATURES = [
    "kabupaten",
    "kecamatan",
    "jenis_pembeli",
    "jenis_kelamin",
    "ras_ternak",
]

FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

RAW_NUMERIC_COLUMNS = [
    "jumlah_ternak",
    "umur_ternak(bulan)",
    "berat_rata_rata_kg",
]


# =====================================================
# LOAD DATASET
# =====================================================

def load_dataset():

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {DATA_PATH}"
        )

    df = pd.read_csv(DATA_PATH)

    required_columns = [
        DATE_COLUMN,
        TARGET,
        *RAW_NUMERIC_COLUMNS,
        *CATEGORICAL_FEATURES,
    ]

    missing_columns = [
        col
        for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Kolom wajib tidak ditemukan: {missing_columns}"
        )

    # -------------------------------------------------
    # DATE VALIDATION
    # -------------------------------------------------

    df[DATE_COLUMN] = pd.to_datetime(
        df[DATE_COLUMN],
        dayfirst=True,
        errors="coerce"
    )

    # -------------------------------------------------
    # NUMERIC CONVERSION
    # -------------------------------------------------

    numeric_columns = [
        TARGET,
        *RAW_NUMERIC_COLUMNS,
    ]

    for column in numeric_columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

        df[column] = df[column].replace(
            [np.inf, -np.inf],
            np.nan
        )

    # -------------------------------------------------
    # TARGET VALIDATION
    # -------------------------------------------------

    df = df.dropna(
        subset=[
            DATE_COLUMN,
            TARGET
        ]
    ).copy()

    if df.empty:
        raise ValueError(
            "Dataset kosong setelah validasi tanggal dan target."
        )

    if not np.isfinite(
        df[TARGET].to_numpy(dtype=float)
    ).all():
        raise ValueError(
            "Target mengandung nilai tidak valid."
        )

    # -------------------------------------------------
    # DATA ORDERING
    # -------------------------------------------------

    df = (
        df.sort_values(
            DATE_COLUMN,
            kind="stable"
        )
        .reset_index(drop=True)
    )

    # -------------------------------------------------
    # HISTORICAL FEATURE ENGINEERING
    # -------------------------------------------------

    from historical_features_v3 import add_historical_features
    

    df = add_historical_features(df)

    # -------------------------------------------------
    # FINAL VALIDATION
    # -------------------------------------------------

    missing_features = [
        col
        for col in NUMERIC_FEATURES + CATEGORICAL_FEATURES
        if col not in df.columns
        and col not in [
            "bulan",
            "hari_dalam_tahun_sin",
            "hari_dalam_tahun_cos"
        ]
    ]

    if missing_features:
        raise ValueError(
            f"Fitur tidak tersedia: {missing_features}"
        )

    print("\n========== DATASET VALIDATION ==========")
    print("Jumlah baris:", len(df))
    print("Jumlah fitur mentah:", len(df.columns))
    print("Tanggal awal:", df[DATE_COLUMN].min().date())
    print("Tanggal akhir:", df[DATE_COLUMN].max().date())
    print(
        "Jumlah tanggal observasi:",
        df[DATE_COLUMN].nunique()
    )

    return df


# =====================================================
# FEATURE ENGINEERING
# =====================================================

def prepare_features(frame):

    if DATE_COLUMN not in frame.columns:
        raise ValueError(
            f"Kolom {DATE_COLUMN} tidak ditemukan."
        )

    x = frame.copy()

    dates = pd.to_datetime(
        x[DATE_COLUMN],
        errors="coerce"
    )

    if dates.isna().any():
        raise ValueError(
            "Tanggal tidak valid saat feature engineering."
        )

    # Month feature.
    x["bulan"] = dates.dt.month

    # Cyclical day-of-year features.
    day_of_year = dates.dt.dayofyear

    year_days = np.where(
        dates.dt.is_leap_year,
        366,
        365
    )

    x["hari_dalam_tahun_sin"] = np.sin(
        2 * np.pi * day_of_year / year_days
    )

    x["hari_dalam_tahun_cos"] = np.cos(
        2 * np.pi * day_of_year / year_days
    )

    missing_features = [
        col
        for col in FEATURES
        if col not in x.columns
    ]

    if missing_features:
        raise ValueError(
            f"Fitur untuk model tidak ditemukan: {missing_features}"
        )

    result = x[FEATURES].copy()

    # Ensure numeric features have numeric data types.
    for column in NUMERIC_FEATURES:

        result[column] = pd.to_numeric(
            result[column],
            errors="coerce"
        )

        result[column] = result[column].replace(
            [np.inf, -np.inf],
            np.nan
        )

    return result


# =====================================================
# PREPROCESSING PIPELINE
# =====================================================

def build_pipeline(estimator):

    # Numeric preprocessing.
    numeric_pipeline = Pipeline([
        (
            "imputer",
            SimpleImputer(
                strategy="median"
            )
        )
    ])

    # Categorical preprocessing.
    categorical_pipeline = Pipeline([
        (
            "imputer",
            SimpleImputer(
                strategy="most_frequent"
            )
        ),
        (
            "encoder",
            OneHotEncoder(
                handle_unknown="ignore"
            )
        )
    ])

    # Combine preprocessing.
    preprocessor = ColumnTransformer([
        (
            "numeric",
            numeric_pipeline,
            NUMERIC_FEATURES
        ),
        (
            "categorical",
            categorical_pipeline,
            CATEGORICAL_FEATURES
        )
    ])

    # Complete machine learning pipeline.
    pipeline = Pipeline([
        (
            "preprocessor",
            preprocessor
        ),
        (
            "model",
            estimator
        )
    ])

    return pipeline
