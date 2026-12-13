
from pathlib import Path
import json

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

from model_experiment import (
    prepare_features,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    TARGET
)

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"
OUTPUT_DIR = ROOT / "reports"

DATE_COLUMN = "tanggal_penjualan"
TEST_MONTHS = [6, 7, 8, 9, 10, 11, 12]


def create_preprocessor():
    return ColumnTransformer([
        (
            "num",
            SimpleImputer(strategy="median"),
            NUMERIC_FEATURES
        ),
        (
            "cat",
            Pipeline([
                ("fill", SimpleImputer(strategy="most_frequent")),
                ("onehot", OneHotEncoder(handle_unknown="ignore"))
            ]),
            CATEGORICAL_FEATURES
        )
    ])


def create_models():
    return {
        "Random Forest": RandomForestRegressor(
            n_estimators=300,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        ),
        "XGBoost": XGBRegressor(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.03,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="reg:squarederror",
            random_state=42,
            n_jobs=-1
        )
    }


def calculate_metrics(actual, predicted):
    return {
        "mae": round(mean_absolute_error(actual, predicted), 2),
        "rmse": round(np.sqrt(mean_squared_error(actual, predicted)), 2),
        "r2": round(r2_score(actual, predicted), 4)
        if len(actual) >= 2 else None
    }


def main():
    df = pd.read_csv(DATA_PATH)

    df[DATE_COLUMN] = pd.to_datetime(
        df[DATE_COLUMN],
        errors="coerce",
        dayfirst=True
    )

    df[TARGET] = pd.to_numeric(
        df[TARGET],
        errors="coerce"
    )

    df = df.dropna(subset=[DATE_COLUMN, TARGET])
    df = df.sort_values(DATE_COLUMN).reset_index(drop=True)

    print("=" * 60)
    print("EXPANDING WINDOW TIME SERIES VALIDATION")
    print("=" * 60)
    print(f"Total data: {len(df)}")
    print(
        f"Periode: {df[DATE_COLUMN].min().date()} "
        f"sampai {df[DATE_COLUMN].max().date()}"
    )

    fold_results = []
    all_predictions = {
        "Baseline": {"actual": [], "predicted": []},
        "Random Forest": {"actual": [], "predicted": []},
        "XGBoost": {"actual": [], "predicted": []}
    }

    for month in TEST_MONTHS:
        test_mask = df[DATE_COLUMN].dt.month == month

        test_df = df[test_mask].copy()
        train_df = df[df[DATE_COLUMN].dt.month < month].copy()

        if train_df.empty or test_df.empty:
            print(f"\nBulan {month}: dilewati karena data tidak cukup.")
            continue

        X_train = prepare_features(train_df)
        X_test = prepare_features(test_df)

        y_train = train_df[TARGET]
        y_test = test_df[TARGET]

        # Baseline: rata-rata harga dari data training
        baseline_pred = np.full(
            len(test_df),
            y_train.mean()
        )

        baseline_metrics = calculate_metrics(
            y_test,
            baseline_pred
        )

        fold_results.append({
            "bulan_test": month,
            "jumlah_train": len(train_df),
            "jumlah_test": len(test_df),
            "model": "Baseline",
            **baseline_metrics
        })

        all_predictions["Baseline"]["actual"].extend(y_test.tolist())
        all_predictions["Baseline"]["predicted"].extend(
            baseline_pred.tolist()
        )

        print(f"\nBulan pengujian: {month}")
        print(f"Data training: {len(train_df)}")
        print(f"Data testing : {len(test_df)}")
        print(
            f"Baseline     : MAE Rp{baseline_metrics['mae']:,.2f} | "
            f"RMSE Rp{baseline_metrics['rmse']:,.2f}"
        )

        for name, estimator in create_models().items():
            pipeline = Pipeline([
                ("prep", create_preprocessor()),
                ("model", estimator)
            ])

            pipeline.fit(X_train, y_train)
            predictions = pipeline.predict(X_test)

            metrics = calculate_metrics(
                y_test,
                predictions
            )

            fold_results.append({
                "bulan_test": month,
                "jumlah_train": len(train_df),
                "jumlah_test": len(test_df),
                "model": name,
                **metrics
            })

            all_predictions[name]["actual"].extend(y_test.tolist())
            all_predictions[name]["predicted"].extend(
                predictions.tolist()
            )

            print(
                f"{name:14}: MAE Rp{metrics['mae']:,.2f} | "
                f"RMSE Rp{metrics['rmse']:,.2f} | "
                f"R2 {metrics['r2']}"
            )

    results_df = pd.DataFrame(fold_results)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results_df.to_csv(
        OUTPUT_DIR / "time_validation_results.csv",
        index=False
    )

    # Evaluasi keseluruhan dari seluruh prediksi testing
    summary = {}

    print("\n" + "=" * 60)
    print("RINGKASAN KESELURUHAN")
    print("=" * 60)

    for name, values in all_predictions.items():
        metrics = calculate_metrics(
            values["actual"],
            values["predicted"]
        )

        summary[name] = metrics

        print(
            f"{name:14}: MAE Rp{metrics['mae']:,.2f} | "
            f"RMSE Rp{metrics['rmse']:,.2f} | "
            f"R2 {metrics['r2']}"
        )

    with open(
        OUTPUT_DIR / "time_validation_summary.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(summary, file, indent=4)

    print("\nHasil tersimpan di folder reports/")
    print("- time_validation_results.csv")
    print("- time_validation_summary.json")


if __name__ == "__main__":
    main()
