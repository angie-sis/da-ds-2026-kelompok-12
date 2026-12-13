
from pathlib import Path
import json

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    mean_absolute_percentage_error,
    r2_score,
)

from xgboost import XGBRegressor


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"
TUNING_DIR = ROOT / "models" / "experiments" / "tuning"
OUTPUT_DIR = ROOT / "models" / "experiments" / "evaluation"

TARGET = "harga_jual_per_kg"
MONTHS = [6, 7, 8, 9, 10, 11]
RANDOM_STATE = 42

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
        errors="coerce",
    )

    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")

    df = df.dropna(
        subset=["tanggal_penjualan", TARGET]
    ).copy()

    return df.sort_values("tanggal_penjualan").reset_index(drop=True)


def prepare_features(df):
    result = df.copy()

    result["bulan"] = result["tanggal_penjualan"].dt.month

    day = result["tanggal_penjualan"].dt.dayofyear

    result["hari_dalam_tahun_sin"] = np.sin(
        2 * np.pi * day / 365.25
    )

    result["hari_dalam_tahun_cos"] = np.cos(
        2 * np.pi * day / 365.25
    )

    return result[FEATURES]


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


def build_pipeline(model):
    return Pipeline([
        ("preprocessor", build_preprocessor()),
        ("model", model),
    ])


def build_default_models():
    return {
        "Linear Regression": LinearRegression(),

        "Random Forest Default": RandomForestRegressor(
            n_estimators=300,
            min_samples_leaf=2,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),

        "XGBoost Default": XGBRegressor(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.03,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="reg:squarederror",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
    }


def load_best_parameters():
    path = TUNING_DIR / "tuning_summary.json"

    if not path.exists():
        raise FileNotFoundError(
            "tuning_summary.json tidak ditemukan."
        )

    with open(path, "r", encoding="utf-8") as file:
        summary = json.load(file)

    return summary["best_parameters"]


def calculate_metrics(actual, predicted):
    return {
        "MAE": round(float(mean_absolute_error(actual, predicted)), 2),
        "RMSE": round(
            float(np.sqrt(mean_squared_error(actual, predicted))), 2
        ),
        "MAPE": round(
            float(mean_absolute_percentage_error(actual, predicted) * 100),
            2,
        ),
        "R2": round(float(r2_score(actual, predicted)), 4),
    }


def run_evaluation():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = load_dataset()
    best_parameters = load_best_parameters()

    models = build_default_models()

    tuned_models = {
        "Random Forest Tuned": (
            RandomForestRegressor(
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
            best_parameters["Random Forest Tuned"],
        ),
        "XGBoost Tuned": (
            XGBRegressor(
                objective="reg:squarederror",
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
            best_parameters["XGBoost Tuned"],
        ),
    }

    prediction_records = []

    print("DATASET:", len(df), "baris")
    print("\nMULAI EVALUASI JUNI-NOVEMBER")

    for month in MONTHS:
        train_df = df[
            df["tanggal_penjualan"].dt.month < month
        ].copy()

        test_df = df[
            df["tanggal_penjualan"].dt.month == month
        ].copy()

        if train_df.empty or test_df.empty:
            print(f"Bulan {month} dilewati.")
            continue

        X_train = prepare_features(train_df)
        X_test = prepare_features(test_df)

        y_train = train_df[TARGET]
        y_test = test_df[TARGET]

        print(
            f"\nBulan {month} | "
            f"Train: {len(train_df)} | Test: {len(test_df)}"
        )

        # Naive mean baseline
        baseline_prediction = np.full(
            len(test_df), y_train.mean()
        )

        for index, (_, row) in enumerate(test_df.iterrows()):
            prediction_records.append({
                "bulan": month,
                "id_transaksi": row.get("id_transaksi", index),
                "model": "Mean Baseline",
                "aktual": float(y_test.iloc[index]),
                "prediksi": float(baseline_prediction[index]),
            })

        # Default models
        for model_name, estimator in models.items():
            pipeline = build_pipeline(estimator)
            pipeline.fit(X_train, y_train)

            predictions = pipeline.predict(X_test)

            for index, (_, row) in enumerate(test_df.iterrows()):
                prediction_records.append({
                    "bulan": month,
                    "id_transaksi": row.get("id_transaksi", index),
                    "model": model_name,
                    "aktual": float(y_test.iloc[index]),
                    "prediksi": float(predictions[index]),
                })

        # Tuned models
        for model_name, (estimator, params) in tuned_models.items():
            pipeline = build_pipeline(estimator)
            pipeline.set_params(**params)
            pipeline.fit(X_train, y_train)

            predictions = pipeline.predict(X_test)

            for index, (_, row) in enumerate(test_df.iterrows()):
                prediction_records.append({
                    "bulan": month,
                    "id_transaksi": row.get("id_transaksi", index),
                    "model": model_name,
                    "aktual": float(y_test.iloc[index]),
                    "prediksi": float(predictions[index]),
                })

    predictions_df = pd.DataFrame(prediction_records)

    if predictions_df.empty:
        raise ValueError("Tidak ada hasil prediksi.")

    predictions_df["absolute_error"] = (
        predictions_df["aktual"] - predictions_df["prediksi"]
    ).abs()

    predictions_df["squared_error"] = (
        predictions_df["aktual"] - predictions_df["prediksi"]
    ) ** 2

    overall_results = []

    for model_name, group in predictions_df.groupby("model"):
        metrics = calculate_metrics(
            group["aktual"],
            group["prediksi"],
        )

        overall_results.append({
            "Model": model_name,
            "Jumlah Data": len(group),
            **metrics,
        })

    overall_df = pd.DataFrame(overall_results).sort_values("MAE")

    monthly_results = []

    for (month, model_name), group in predictions_df.groupby(
        ["bulan", "model"]
    ):
        monthly_results.append({
            "Bulan": month,
            "Model": model_name,
            "Jumlah Data": len(group),
            **calculate_metrics(group["aktual"], group["prediksi"]),
        })

    monthly_df = pd.DataFrame(monthly_results)

    overall_df.to_csv(
        OUTPUT_DIR / "overall_metrics.csv",
        index=False,
    )

    monthly_df.to_csv(
        OUTPUT_DIR / "monthly_metrics.csv",
        index=False,
    )

    predictions_df.to_csv(
        OUTPUT_DIR / "validation_predictions.csv",
        index=False,
    )

    print("\n=== HASIL EVALUASI KESELURUHAN ===")
    print(overall_df.to_string(index=False))

    print("\n=== HASIL EVALUASI PER BULAN ===")
    print(
        monthly_df.sort_values(["Bulan", "MAE"]).to_string(index=False)
    )

    print("\nHasil tersimpan di:", OUTPUT_DIR)


if __name__ == "__main__":
    run_evaluation()
