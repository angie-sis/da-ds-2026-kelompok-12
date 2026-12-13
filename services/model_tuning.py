from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd
import time
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import ParameterSampler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from xgboost import XGBRegressor

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"
OUTPUT_DIR = ROOT / "models" / "experiments" / "tuning"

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

TUNING_MONTHS = [6, 7, 8, 9, 10, 11]

HOLDOUT_MONTH = 12

RANDOM_STATE = 42
N_ITER = 12

def load_dataset():
    df = pd.read_csv(DATA_PATH)

    required_columns = [
        "tanggal_penjualan",
        TARGET,
        *NUMERIC_FEATURES[:3],
        *CATEGORICAL_FEATURES,
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(f"Kolom tidak ditemukan: {missing}")

    df["tanggal_penjualan"] = pd.to_datetime(
        df["tanggal_penjualan"],
        dayfirst=True,
        errors="coerce",
    )

    df[TARGET] = pd.to_numeric(
        df[TARGET],
        errors="coerce",
    )

    df = df.dropna(
        subset=["tanggal_penjualan", TARGET]
    ).copy()

    df = df.sort_values(
        "tanggal_penjualan"
    ).reset_index(drop=True)

    print("Jumlah data:", len(df))
    print(
        "Rentang tanggal:",
        df["tanggal_penjualan"].min().date(),
        "sampai",
        df["tanggal_penjualan"].max().date(),
    )

    return df

def prepare_features(df):
    result = df.copy()

    result["bulan"] = (
        result["tanggal_penjualan"].dt.month
    )

    day_of_year = (
        result["tanggal_penjualan"].dt.dayofyear
    )

    result["hari_dalam_tahun_sin"] = np.sin(
        2 * np.pi * day_of_year / 365.25
    )

    result["hari_dalam_tahun_cos"] = np.cos(
        2 * np.pi * day_of_year / 365.25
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


def build_time_folds(df):
    folds = []

    for month in TUNING_MONTHS:
        train_df = df[
            df["tanggal_penjualan"].dt.month < month
        ].copy()

        valid_df = df[
            df["tanggal_penjualan"].dt.month == month
        ].copy()

        if train_df.empty or valid_df.empty:
            continue

        folds.append((month, train_df, valid_df))

    if not folds:
        raise ValueError(
            "Fold validasi tidak terbentuk. Periksa data dan bulan."
        )

    return folds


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


def get_parameter_spaces():

    random_forest = {
        "model__n_estimators": [200, 300, 500],
        "model__max_depth": [None, 8, 12, 20],
        "model__min_samples_split": [2, 5, 10],
        "model__min_samples_leaf": [1, 2, 4],
        "model__max_features": [1.0, "sqrt", 0.8],
    }

    xgboost = {
        "model__n_estimators": [200, 300, 500],
        "model__max_depth": [2, 3, 4, 5],
        "model__learning_rate": [0.01, 0.03, 0.05, 0.08],
        "model__subsample": [0.8, 0.9, 1.0],
        "model__colsample_bytree": [0.8, 0.9, 1.0],
        "model__min_child_weight": [1, 3, 5],
        "model__reg_lambda": [1, 3, 5],
    }

    return {
        "Random Forest": (
            RandomForestRegressor(
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
            random_forest,
        ),

        "XGBoost": (
            XGBRegressor(
                objective="reg:squarederror",
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
            xgboost,
        ),
    }


def tune_model(
    model_name,
    estimator,
    parameter_space,
    folds,
):
    candidates = list(
        ParameterSampler(
            parameter_space,
            n_iter=N_ITER,
            random_state=RANDOM_STATE,
        )
    )

    results = []

    print(f"\nMemulai tuning {model_name}...")
    print("Jumlah kombinasi:", len(candidates))

    for candidate_number, params in enumerate(
        candidates, start=1
    ):
        fold_actual = []
        fold_predictions = []

        for month, train_df, valid_df in folds:

            X_train = prepare_features(train_df)
            X_valid = prepare_features(valid_df)

            y_train = train_df[TARGET]
            y_valid = valid_df[TARGET]

            pipeline = build_pipeline(
                estimator.__class__(**estimator.get_params())
            )

            pipeline.set_params(**params)

            pipeline.fit(X_train, y_train)

            predictions = pipeline.predict(X_valid)

            fold_actual.extend(y_valid.tolist())
            fold_predictions.extend(predictions.tolist())

        mae = mean_absolute_error(
            fold_actual,
            fold_predictions,
        )

        results.append({
            "model": model_name,
            "candidate": candidate_number,
            "mae": float(mae),
            "parameters": params,
        })

        print(
            f"Kombinasi {candidate_number}/{len(candidates)} "
            f"| MAE: Rp{mae:,.2f}"
        )

    results.sort(key=lambda item: item["mae"])

    best_result = results[0]

    print(f"\nParameter terbaik {model_name}:")
    print(best_result["parameters"])
    print(f"MAE validasi: Rp{best_result['mae']:,.2f}")

    return best_result, results


def calculate_metrics(y_true, y_pred):
    return {
        "mae": round(
            float(mean_absolute_error(y_true, y_pred)), 2
        ),
        "rmse": round(
            float(np.sqrt(mean_squared_error(y_true, y_pred))), 2
        ),
        "r2": round(
            float(r2_score(y_true, y_pred)), 4
        ),
    }


def evaluate_holdout(
    df,
    models,
    best_parameters,
):
    train_df = df[
        df["tanggal_penjualan"].dt.month < HOLDOUT_MONTH
    ].copy()

    test_df = df[
        df["tanggal_penjualan"].dt.month == HOLDOUT_MONTH
    ].copy()

    if train_df.empty or test_df.empty:
        raise ValueError(
            "Data training atau holdout kosong. "
            "Periksa apakah data bulan Desember tersedia."
        )

    X_train = prepare_features(train_df)
    X_test = prepare_features(test_df)

    y_train = train_df[TARGET]
    y_test = test_df[TARGET]

    results = {}
    prediction_rows = []

    baseline_prediction = np.full(
        len(y_test),
        y_train.mean(),
    )

    results["Baseline"] = calculate_metrics(
        y_test,
        baseline_prediction,
    )

    prediction_rows.extend(
        make_prediction_rows(
            test_df,
            "Baseline",
            baseline_prediction,
        )
    )

    training_times = {"Baseline": None}

    # Evaluasi model default
    for model_name, estimator in models.items():
        pipeline = build_pipeline(estimator)

        print(f"\nEvaluasi {model_name}...")

        start_time = time.perf_counter()
        pipeline.fit(X_train, y_train)
        end_time = time.perf_counter()

        training_times[model_name] = round(
            end_time - start_time, 4
        )

        print(
            f"Waktu training: "
            f"{training_times[model_name]} detik"
        )

        predictions = pipeline.predict(X_test)

        results[model_name] = calculate_metrics(
            y_test,
            predictions,
        )

        prediction_rows.extend(
            make_prediction_rows(
                test_df,
                model_name,
                predictions,
            )
        )

    # Evaluasi model tuned
    tuned_models = [
        (
            "Random Forest Tuned",
            RandomForestRegressor(
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
        ),
        (
            "XGBoost Tuned",
            XGBRegressor(
                objective="reg:squarederror",
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
        ),
    ]

    for model_name, estimator in tuned_models:
        pipeline = build_pipeline(estimator)

        pipeline.set_params(
            **best_parameters[model_name]
        )

        print(f"\nEvaluasi {model_name}...")

        start_time = time.perf_counter()
        pipeline.fit(X_train, y_train)
        end_time = time.perf_counter()

        training_times[model_name] = round(
            end_time - start_time, 4
        )

        print(
            f"Waktu training: "
            f"{training_times[model_name]} detik"
        )

        predictions = pipeline.predict(X_test)

        results[model_name] = calculate_metrics(
            y_test,
            predictions,
        )

        prediction_rows.extend(
            make_prediction_rows(
                test_df,
                model_name,
                predictions,
            )
        )

        filename = (
            model_name.lower().replace(" ", "_") + ".joblib"
        )

        joblib.dump(
            pipeline,
            OUTPUT_DIR / filename,
        )

    return (
        results,
        pd.DataFrame(prediction_rows),
        train_df,
        test_df,
        training_times,
    )

def make_prediction_rows(df, model_name, predictions):
    return pd.DataFrame({
        "id_transaksi": (
            df["id_transaksi"].values
            if "id_transaksi" in df.columns
            else df.index
        ),
        "tanggal_penjualan": df["tanggal_penjualan"].values,
        "model": model_name,
        "harga_aktual": df[TARGET].values,
        "harga_prediksi": predictions,
        "absolute_error": np.abs(
            df[TARGET].values - predictions
        ),
    }).to_dict("records")


def run_tuning():
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    df = load_dataset()

    print("\nMembentuk validasi berbasis waktu...")
    folds = build_time_folds(df)

    for month, train_df, valid_df in folds:
        print(
            f"Bulan {month}: "
            f"train={len(train_df)}, "
            f"validasi={len(valid_df)}"
        )

    parameter_spaces = get_parameter_spaces()

    best_parameters = {}
    tuning_results = []

    for model_name, (estimator, parameter_space) in (
        parameter_spaces.items()
    ):
        best_result, all_results = tune_model(
            model_name,
            estimator,
            parameter_space,
            folds,
        )

        if model_name == "Random Forest":
            best_parameters["Random Forest Tuned"] = (
                best_result["parameters"]
            )

        elif model_name == "XGBoost":
            best_parameters["XGBoost Tuned"] = (
                best_result["parameters"]
            )

        tuning_results.extend(all_results)

    tuning_rows = []

    for result in tuning_results:
        tuning_rows.append({
            "model": result["model"],
            "candidate": result["candidate"],
            "mae": result["mae"],
            "parameters": json.dumps(
                result["parameters"],
                default=str,
            ),
        })

    pd.DataFrame(tuning_rows).to_csv(
        OUTPUT_DIR / "tuning_results.csv",
        index=False,
    )

    models = build_default_models()

    (
        holdout_results,
        predictions_df,
        train_df,
        test_df,
        training_times,
    ) = evaluate_holdout(
        df,
        models,
        best_parameters,
    )

    pd.DataFrame(holdout_results).T.to_csv(
        OUTPUT_DIR / "holdout_metrics.csv"
    )

    predictions_df.to_csv(
        OUTPUT_DIR / "holdout_predictions.csv",
        index=False,
    )

    summary = {
        "target": TARGET,
        "training_rows": len(train_df),
        "holdout_rows": len(test_df),
        "training_start": str(
            train_df["tanggal_penjualan"].min().date()
        ),
        "training_end": str(
            train_df["tanggal_penjualan"].max().date()
        ),
        "holdout_start": str(
            test_df["tanggal_penjualan"].min().date()
        ),
        "holdout_end": str(
            test_df["tanggal_penjualan"].max().date()
        ),
        "tuning_months": TUNING_MONTHS,
        "holdout_month": HOLDOUT_MONTH,
        "best_parameters": best_parameters,
        "holdout_results": holdout_results,
        "training_times_seconds": training_times,
    }

    with open(
        OUTPUT_DIR / "tuning_summary.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            summary,
            file,
            indent=4,
            default=str,
        )

    print("HASIL EVALUASI HOLDOUT DESEMBER")
    comparison = pd.DataFrame(
        holdout_results
    ).T.sort_values("mae")

    print(comparison.to_string())

    print("\nSemua hasil tersimpan di:")
    print(OUTPUT_DIR)


if __name__ == "__main__":
    run_tuning()
