
"""Tuning temporal FarmScope v3: sequential next-observed-date."""

import json
import time
import joblib
import numpy as np
import pandas as pd

from sklearn.base import clone
from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor
)
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import ParameterSampler
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

from xgboost import XGBRegressor

from common_v3 import (
    ROOT,
    TARGET,
    RANDOM_STATE,
    load_dataset,
    prepare_features,
    build_pipeline
)

from historical_features_v3 import sequential_predict


# =====================================================
# CONFIGURATION
# =====================================================

OUTPUT_DIR = (
    ROOT
    / "models"
    / "experiments"
    / "tuning_v3_sequential_fixed"
)

TUNING_MONTHS = [6, 7, 8, 9, 10, 11]
HOLDOUT_MONTH = 12
N_ITER = 12


# =====================================================
# TEMPORAL VALIDATION
# =====================================================

def build_time_folds(df):

    year = int(df["tanggal_penjualan"].dt.year.max())
    folds = []

    for month in TUNING_MONTHS:

        start = pd.Timestamp(year=year, month=month, day=1)
        end = start + pd.offsets.MonthBegin(1)

        train = df[
            df["tanggal_penjualan"] < start
        ].copy()

        valid = df[
            (df["tanggal_penjualan"] >= start)
            & (df["tanggal_penjualan"] < end)
        ].copy()

        if not train.empty and not valid.empty:
            folds.append((month, train, valid))

    if not folds:
        raise ValueError(
            "Fold Juni-November tidak terbentuk. "
            "Periksa rentang tanggal dataset."
        )

    return folds


# =====================================================
# HYPERPARAMETER SEARCH SPACE
# =====================================================

def search_spaces():

    return {

        "Random Forest": (
            RandomForestRegressor(
                random_state=RANDOM_STATE,
                n_jobs=-1
            ),
            {
                "model__n_estimators": [200, 300, 500],
                "model__max_depth": [None, 8, 12, 20],
                "model__min_samples_split": [2, 5, 10],
                "model__min_samples_leaf": [1, 2, 4],
                "model__max_features": [1.0, "sqrt", 0.8],
            }
        ),

        "Gradient Boosting": (
            GradientBoostingRegressor(
                random_state=RANDOM_STATE
            ),
            {
                "model__n_estimators": [100, 200, 300],
                "model__learning_rate": [0.01, 0.03, 0.05, 0.1],
                "model__max_depth": [2, 3, 4],
                "model__min_samples_split": [2, 5, 10],
                "model__min_samples_leaf": [1, 2, 4],
                "model__subsample": [0.8, 0.9, 1.0],
            }
        ),

        "XGBoost": (
            XGBRegressor(
                objective="reg:squarederror",
                random_state=RANDOM_STATE,
                n_jobs=-1
            ),
            {
                "model__n_estimators": [200, 300, 500],
                "model__max_depth": [2, 3, 4, 5],
                "model__learning_rate": [0.01, 0.03, 0.05, 0.08],
                "model__subsample": [0.8, 0.9, 1.0],
                "model__colsample_bytree": [0.8, 0.9, 1.0],
                "model__min_child_weight": [1, 3, 5],
                "model__reg_lambda": [1, 3, 5],
            }
        )
    }


# =====================================================
# HYPERPARAMETER TUNING
# =====================================================

def tune_one(name, estimator, space, folds):

    records = []

    candidates = list(
        ParameterSampler(
            space,
            n_iter=N_ITER,
            random_state=RANDOM_STATE
        )
    )

    for i, params in enumerate(candidates, start=1):

        actual = []
        predicted = []

        try:

            for month, train, valid in folds:

                model = build_pipeline(clone(estimator))
                model.set_params(**params)

                model.fit(
                    prepare_features(train),
                    train[TARGET]
                )

                pred = sequential_predict(
                    model,
                    valid,
                    prepare_features
                )

                actual.extend(valid[TARGET].tolist())
                predicted.extend(np.asarray(pred).tolist())

            score = mean_absolute_error(actual, predicted)

            records.append({
                "model": name,
                "candidate": i,
                "mae": float(score),
                "parameters": params
            })

            print(
                f"{name}: kandidat {i}/{len(candidates)} "
                f"| MAE = Rp{score:,.2f}"
            )

        except Exception as exc:

            print(
                f"Kandidat {i} {name} gagal: "
                f"{type(exc).__name__}: {exc}"
            )

    if not records:
        raise RuntimeError(
            f"Semua kandidat tuning {name} gagal."
        )

    best = min(records, key=lambda row: row["mae"])

    return best, records


# =====================================================
# METRICS
# =====================================================

def calculate_metrics(y, pred):

    y = np.asarray(y, dtype=float)
    pred = np.asarray(pred, dtype=float)

    if len(y) != len(pred):
        raise ValueError(
            "Jumlah data aktual dan prediksi tidak sama."
        )

    if len(y) == 0:
        raise ValueError("Data evaluasi kosong.")

    if not np.isfinite(y).all():
        raise ValueError("Data aktual mengandung nilai tidak valid.")

    if not np.isfinite(pred).all():
        raise ValueError("Prediksi mengandung nilai tidak valid.")

    nonzero = y != 0

    mape = (
        np.mean(
            np.abs(
                (y[nonzero] - pred[nonzero]) / y[nonzero]
            )
        ) * 100
        if nonzero.any()
        else None
    )

    return {
        "MAE": round(
            float(mean_absolute_error(y, pred)), 2
        ),
        "RMSE": round(
            float(np.sqrt(mean_squared_error(y, pred))), 2
        ),
        "MAPE": round(
            float(mape), 2
        ) if mape is not None else None,
        "R2": round(
            float(r2_score(y, pred)), 4
        ) if len(y) > 1 else None
    }


# =====================================================
# BASELINE MODELS
# =====================================================

def calculate_baselines(train, test):

    required = [
        "previous_day_mean",
        "rolling_7_mean"
    ]

    missing = [
        col for col in required
        if col not in test.columns
    ]

    if missing:
        raise ValueError(
            f"Fitur baseline tidak ditemukan: {missing}"
        )

    predictions = {

        "Mean Baseline": np.full(
            len(test),
            train[TARGET].mean()
        ),

        "Previous-Day Mean": test[
            "previous_day_mean"
        ].to_numpy(dtype=float),

        "Rolling-7 Mean": test[
            "rolling_7_mean"
        ].to_numpy(dtype=float)
    }

    for name, pred in predictions.items():

        if not np.isfinite(pred).all():
            raise ValueError(
                f"{name} menghasilkan nilai kosong atau tidak valid. "
                "Periksa fitur historis."
            )

    return predictions


# =====================================================
# DEFAULT MODELS
# =====================================================

def default_models():

    return {

        "Multiple Linear Regression":
            LinearRegression(),

        "Random Forest Default":
            RandomForestRegressor(
                n_estimators=300,
                min_samples_leaf=2,
                random_state=RANDOM_STATE,
                n_jobs=-1
            ),

        "Gradient Boosting Default":
            GradientBoostingRegressor(
                n_estimators=200,
                learning_rate=0.05,
                max_depth=3,
                random_state=RANDOM_STATE
            ),

        "XGBoost Default":
            XGBRegressor(
                n_estimators=300,
                max_depth=4,
                learning_rate=0.03,
                subsample=0.9,
                colsample_bytree=0.9,
                objective="reg:squarederror",
                random_state=RANDOM_STATE,
                n_jobs=-1
            )
    }


def tuned_estimators():

    return {

        "Random Forest Tuned":
            RandomForestRegressor(
                random_state=RANDOM_STATE,
                n_jobs=-1
            ),

        "Gradient Boosting Tuned":
            GradientBoostingRegressor(
                random_state=RANDOM_STATE
            ),

        "XGBoost Tuned":
            XGBRegressor(
                objective="reg:squarederror",
                random_state=RANDOM_STATE,
                n_jobs=-1
            )
    }


# =====================================================
# MAIN
# =====================================================

def main():

    if OUTPUT_DIR.exists() and any(OUTPUT_DIR.iterdir()):
        raise FileExistsError(
            f"Folder output sudah berisi file. "
            f"Tidak akan ditimpa: {OUTPUT_DIR}"
        )

    df = load_dataset()

    folds = build_time_folds(df)

    year = int(df["tanggal_penjualan"].dt.year.max())

    print("\n========== DATASET ==========")
    print("Jumlah baris:", len(df))

    print(
        "Periode:",
        df["tanggal_penjualan"].min().date(),
        "sampai",
        df["tanggal_penjualan"].max().date()
    )

    print("\nProtokol:")
    print("- Expanding-window validation")
    print("- Hyperparameter tuning Juni-November")
    print("- Holdout Desember")
    print("- Model tetap selama periode pengujian")
    print("- Prediksi berurutan per tanggal observasi")

    # -------------------------------------------------
    # HYPERPARAMETER TUNING
    # -------------------------------------------------

    best_params = {}
    all_records = []

    for name, (estimator, space) in search_spaces().items():

        print(f"\n========== TUNING {name} ==========")

        winner, records = tune_one(
            name,
            estimator,
            space,
            folds
        )

        best_params[name + " Tuned"] = winner["parameters"]
        all_records.extend(records)

    # -------------------------------------------------
    # HOLDOUT DECEMBER
    # -------------------------------------------------

    start = pd.Timestamp(
        year=year,
        month=HOLDOUT_MONTH,
        day=1
    )

    end = start + pd.offsets.MonthBegin(1)

    train = df[
        df["tanggal_penjualan"] < start
    ].copy()

    test = df[
        (df["tanggal_penjualan"] >= start)
        & (df["tanggal_penjualan"] < end)
    ].copy()

    if train.empty or test.empty:
        raise ValueError(
            "Data training atau holdout Desember kosong."
        )

    if test[TARGET].isna().any():
        raise ValueError("Target holdout mengandung nilai kosong.")

    print("\n========== HOLDOUT ==========")
    print("Training rows:", len(train))
    print("Holdout rows:", len(test))
    print("Observed holdout dates:", test["tanggal_penjualan"].nunique())

    # -------------------------------------------------
    # CREATE OUTPUT DIRECTORY
    # -------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # -------------------------------------------------
    # SAVE TUNING RESULTS
    # -------------------------------------------------

    tuning_df = pd.DataFrame([
        {
            "model": row["model"],
            "candidate": row["candidate"],
            "mae": row["mae"],
            "parameters": json.dumps(
                row["parameters"],
                default=str
            )
        }
        for row in all_records
    ])

    tuning_df.to_csv(
        OUTPUT_DIR / "tuning_results.csv",
        index=False
    )

    # -------------------------------------------------
    # BASELINE EVALUATION
    # -------------------------------------------------

    holdout_metrics = {}
    prediction_frames = []

    baseline_predictions = calculate_baselines(
        train,
        test
    )

    for name, pred in baseline_predictions.items():

        holdout_metrics[name] = {
            **calculate_metrics(test[TARGET], pred),
            "training_seconds": 0.0
        }

        prediction_frames.append(
            pd.DataFrame({
                "tanggal_penjualan": test["tanggal_penjualan"].to_numpy(),
                "model": name,
                "aktual": test[TARGET].to_numpy(),
                "prediksi": pred
            })
        )

    # -------------------------------------------------
    # MODEL TRAINING AND HOLDOUT EVALUATION
    # -------------------------------------------------

    model_specs = [
        (name, estimator, None)
        for name, estimator in default_models().items()
    ]

    tuned = tuned_estimators()

    model_specs += [
        (name, tuned[name], params)
        for name, params in best_params.items()
    ]

    for name, estimator, params in model_specs:

        print(f"\nMelatih: {name}")

        model = build_pipeline(clone(estimator))

        if params:
            model.set_params(**params)

        started = time.perf_counter()

        model.fit(
            prepare_features(train),
            train[TARGET]
        )

        training_seconds = round(
            time.perf_counter() - started,
            4
        )

        pred = sequential_predict(
            model,
            test,
            prepare_features
        )

        pred = np.asarray(pred, dtype=float)

        holdout_metrics[name] = {
            **calculate_metrics(test[TARGET], pred),
            "training_seconds": training_seconds
        }

        prediction_frames.append(
            pd.DataFrame({
                "tanggal_penjualan": test["tanggal_penjualan"].to_numpy(),
                "model": name,
                "aktual": test[TARGET].to_numpy(),
                "prediksi": pred
            })
        )

        model_filename = (
            name.lower().replace(" ", "_") + ".joblib"
        )

        joblib.dump(
            model,
            OUTPUT_DIR / model_filename
        )

    # -------------------------------------------------
    # SAVE PREDICTIONS
    # -------------------------------------------------

    predictions_df = pd.concat(
        prediction_frames,
        ignore_index=True
    )

    predictions_df.to_csv(
        OUTPUT_DIR / "holdout_predictions.csv",
        index=False
    )

    # -------------------------------------------------
    # SAVE METRICS
    # -------------------------------------------------

    metrics_df = pd.DataFrame(
        holdout_metrics
    ).T

    metrics_df.index.name = "model"

    metrics_df.to_csv(
        OUTPUT_DIR / "holdout_metrics.csv"
    )

    # -------------------------------------------------
    # SAVE SUMMARY
    # -------------------------------------------------

    summary = {

        "protocol": (
            "Expanding-window tuning; model fitted once "
            "per holdout period; sequential "
            "next-observed-date prediction"
        ),

        "target": TARGET,
        "year": year,

        "dataset_rows": len(df),
        "training_rows": len(train),
        "holdout_rows": len(test),
        "holdout_observed_dates": int(
            test["tanggal_penjualan"].nunique()
        ),

        "training_start": str(
            train["tanggal_penjualan"].min().date()
        ),

        "training_end": str(
            train["tanggal_penjualan"].max().date()
        ),

        "holdout_start": str(
            test["tanggal_penjualan"].min().date()
        ),

        "holdout_end": str(
            test["tanggal_penjualan"].max().date()
        ),

        "tuning_months": TUNING_MONTHS,
        "holdout_month": HOLDOUT_MONTH,

        "tuning_iterations_per_algorithm": N_ITER,

        "historical_features": [
            "previous_day_mean",
            "rolling_7_mean",
            "rolling_7_std"
        ],

        "baseline_models": [
            "Mean Baseline",
            "Previous-Day Mean",
            "Rolling-7 Mean"
        ],

        "machine_learning_models": [
            "Multiple Linear Regression",
            "Random Forest Default",
            "Random Forest Tuned",
            "Gradient Boosting Default",
            "Gradient Boosting Tuned",
            "XGBoost Default",
            "XGBoost Tuned"
        ],

        "best_parameters": best_params,
        "holdout_metrics": holdout_metrics
    }

    (
        OUTPUT_DIR / "tuning_summary.json"
    ).write_text(
        json.dumps(
            summary,
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )

    # -------------------------------------------------
    # DISPLAY RESULTS
    # -------------------------------------------------

    print("\n========== HASIL HOLDOUT ==========")

    print(
        metrics_df.sort_values("MAE").to_string()
    )

    print("\nJumlah metode dievaluasi:", len(holdout_metrics))

    print("\nOutput tersimpan di:")
    print(OUTPUT_DIR)


if __name__ == "__main__":
    main()
