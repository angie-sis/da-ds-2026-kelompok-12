from pathlib import Path
import json
import time
import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"
OUTPUT_DIR = ROOT / "models" / "experiments"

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

def load_dataset():
    df = pd.read_csv(DATA_PATH)

    df["tanggal_penjualan"] = pd.to_datetime(
        df["tanggal_penjualan"],
        dayfirst=True,
        errors="raise",
    )

    df = df.sort_values("tanggal_penjualan").reset_index(drop=True)

    return df


def prepare_features(df):
    result = df.copy()

    result["bulan"] = result["tanggal_penjualan"].dt.month

    day_of_year = result["tanggal_penjualan"].dt.dayofyear

    result["hari_dalam_tahun_sin"] = np.sin(
        2 * np.pi * day_of_year / 365.25
    )

    result["hari_dalam_tahun_cos"] = np.cos(
        2 * np.pi * day_of_year / 365.25
    )

    return result[FEATURES]

def split_by_time(df):
    unique_dates = sorted(
        df["tanggal_penjualan"].dt.date.unique()
    )

    split_index = int(len(unique_dates) * 0.8)

    train_dates = set(unique_dates[:split_index])
    test_dates = set(unique_dates[split_index:])

    train_df = df[
        df["tanggal_penjualan"].dt.date.isin(train_dates)
    ].copy()

    test_df = df[
        df["tanggal_penjualan"].dt.date.isin(test_dates)
    ].copy()

    return train_df, test_df

def build_preprocessor():
    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])

    return ColumnTransformer([
        ("numeric", numeric_pipeline, NUMERIC_FEATURES),
        ("categorical", categorical_pipeline, CATEGORICAL_FEATURES),
    ])


def build_models():
    return {
        "Linear Regression": LinearRegression(),

        "Random Forest": RandomForestRegressor(
            n_estimators=300,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        ),

        "XGBoost": XGBRegressor(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.03,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="reg:squarederror",
            random_state=42,
            n_jobs=-1,
        ),
    }

def run_experiment():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = load_dataset()

    train_df, test_df = split_by_time(df)

    X_train = prepare_features(train_df)
    X_test = prepare_features(test_df)

    y_train = train_df[TARGET]
    y_test = test_df[TARGET]

    results = {}
    predictions = {}

    for name, estimator in build_models().items():

        pipeline = Pipeline([
            ("preprocessor", build_preprocessor()),
            ("model", estimator),
        ])

        print(f"\nMelatih {name}...")

        start_time = time.perf_counter()

        pipeline.fit(X_train, y_train)

        end_time = time.perf_counter()
        training_time = end_time - start_time

        print(f"Waktu training: {training_time:.4f} detik")

        y_pred = pipeline.predict(X_test)

        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)

        results[name] = {
            "mae": round(float(mae), 2),
            "rmse": round(float(rmse), 2),
            "r2": round(float(r2), 4),
        }

        predictions[name] = {
            "actual": y_test.astype(float).tolist(),
            "predicted": np.asarray(y_pred).astype(float).tolist(),
        }

        model_filename = (
            name.lower().replace(" ", "_") + ".joblib"
        )

        joblib.dump(
            pipeline,
            OUTPUT_DIR / model_filename,
        )

        print(f"MAE  : Rp{mae:,.2f}")
        print(f"RMSE : Rp{rmse:,.2f}")
        print(f"R²   : {r2:.4f}")

    evaluation = {
        "target": TARGET,
        "total_rows": len(df),
        "train_rows": len(train_df),
        "test_rows": len(test_df),
        "train_start": str(train_df["tanggal_penjualan"].min().date()),
        "train_end": str(train_df["tanggal_penjualan"].max().date()),
        "test_start": str(test_df["tanggal_penjualan"].min().date()),
        "test_end": str(test_df["tanggal_penjualan"].max().date()),
        "features": FEATURES,
        "results": results,
        "predictions": predictions,
    }

    with open(
        OUTPUT_DIR / "evaluation_results.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(evaluation, file, indent=4)

    print("HASIL PERBANDINGAN MODEL")

    comparison = pd.DataFrame(results).T
    print(comparison.to_string())

    print("\nHasil tersimpan di:", OUTPUT_DIR)


if __name__ == "__main__":
    run_experiment()
