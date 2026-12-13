
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

from xgboost import XGBRegressor

from model_experiment import (
    prepare_features,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    TARGET
)


# =========================================================
# KONFIGURASI
# =========================================================

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = ROOT / "data" / "preprocessed" / "active_dataset.csv"

OUTPUT_DIR = ROOT / "reports" / "farm_sensitivity"

DATE_COLUMN = "tanggal_penjualan"
FARM_COLUMN = "id_peternakan"
FACTOR_COLUMN = "faktor_perubahan_harga"

ASF_VALUE = "Gangguan pasokan akibat wabah ASF"

TEST_MONTHS = [6, 7, 8, 9, 10, 11, 12]

EXPERIMENTS = [
    "A_Dataset_Lengkap",
    "B_Tanpa_ASF",
    "C_Tanpa_PTN014",
    "D_PTN014_Tidak_Dikenal"
]


# =========================================================
# PREPROCESSING DAN MODEL
# =========================================================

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
                (
                    "onehot",
                    OneHotEncoder(handle_unknown="ignore")
                )
            ]),
            CATEGORICAL_FEATURES
        )
    ])


def create_models():

    return {
        "Linear Regression": LinearRegression(),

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


# =========================================================
# EVALUASI
# =========================================================

def calculate_metrics(actual, predicted):

    return {
        "mae": round(
            mean_absolute_error(actual, predicted), 2
        ),

        "rmse": round(
            np.sqrt(mean_squared_error(actual, predicted)), 2
        ),

        "r2": round(
            r2_score(actual, predicted), 4
        ) if len(actual) >= 2 else None
    }


# =========================================================
# KONDISI EKSPERIMEN
# =========================================================

def create_conditions(train_df, test_df):

    # A. Seluruh dataset
    yield (
        "A_Dataset_Lengkap",
        train_df.copy(),
        test_df.copy()
    )

    # B. Tanpa transaksi ASF
    train_no_asf = train_df[
        train_df[FACTOR_COLUMN] != ASF_VALUE
    ].copy()

    test_no_asf = test_df[
        test_df[FACTOR_COLUMN] != ASF_VALUE
    ].copy()

    yield (
        "B_Tanpa_ASF",
        train_no_asf,
        test_no_asf
    )

    # C. Tanpa PTN014 pada training dan testing
    train_no_farm = train_df[
        train_df[FARM_COLUMN] != "PTN014"
    ].copy()

    test_no_farm = test_df[
        test_df[FARM_COLUMN] != "PTN014"
    ].copy()

    yield (
        "C_Tanpa_PTN014",
        train_no_farm,
        test_no_farm
    )

    # D. PTN014 tidak masuk training,
    # tetapi tetap masuk testing
    yield (
        "D_PTN014_Tidak_Dikenal",
        train_no_farm.copy(),
        test_df.copy()
    )


# =========================================================
# MENJALANKAN SATU EKSPERIMEN
# =========================================================

def run_experiment(name, train_df, test_df):

    if train_df.empty or test_df.empty:

        print("Eksperimen dilewati: data training/testing kosong.")

        return [], {}

    X_train = prepare_features(train_df)
    X_test = prepare_features(test_df)

    y_train = train_df[TARGET]
    y_test = test_df[TARGET]

    fold_results = []

    predictions_result = {}

    # -----------------------------------------------------
    # BASELINE
    # -----------------------------------------------------

    baseline_pred = np.full(
        len(test_df),
        y_train.mean()
    )

    baseline_metrics = calculate_metrics(
        y_test,
        baseline_pred
    )

    fold_results.append({
        "eksperimen": name,
        "model": "Baseline",
        "jumlah_train": len(train_df),
        "jumlah_test": len(test_df),
        **baseline_metrics
    })

    predictions_result["Baseline"] = {
        "actual": y_test.tolist(),
        "predicted": baseline_pred.tolist()
    }

    print(
        f"  {'Baseline':18} "
        f"MAE: Rp{baseline_metrics['mae']:,.2f} | "
        f"RMSE: Rp{baseline_metrics['rmse']:,.2f} | "
        f"R2: {baseline_metrics['r2']}"
    )

    # -----------------------------------------------------
    # MODEL MACHINE LEARNING
    # -----------------------------------------------------

    for model_name, estimator in create_models().items():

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
            "eksperimen": name,
            "model": model_name,
            "jumlah_train": len(train_df),
            "jumlah_test": len(test_df),
            **metrics
        })

        predictions_result[model_name] = {
            "actual": y_test.tolist(),
            "predicted": predictions.tolist()
        }

        print(
            f"  {model_name:18} "
            f"MAE: Rp{metrics['mae']:,.2f} | "
            f"RMSE: Rp{metrics['rmse']:,.2f} | "
            f"R2: {metrics['r2']}"
        )

    return fold_results, predictions_result


# =========================================================
# PROGRAM UTAMA
# =========================================================

def main():

    # -----------------------------------------------------
    # 1. MEMUAT DATASET
    # -----------------------------------------------------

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

    df = df.dropna(
        subset=[
            DATE_COLUMN,
            TARGET,
            FARM_COLUMN
        ]
    )

    df = df.sort_values(
        DATE_COLUMN
    ).reset_index(drop=True)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 75)
    print("FARMSCOPE - FARM SENSITIVITY EXPERIMENT")
    print("=" * 75)

    print(f"Total data       : {len(df)}")
    print(f"Jumlah peternakan: {df[FARM_COLUMN].nunique()}")

    print(
        f"Periode          : {df[DATE_COLUMN].min().date()} "
        f"sampai {df[DATE_COLUMN].max().date()}"
    )

    # -----------------------------------------------------
    # 2. VALIDASI SETIAP BULAN
    # -----------------------------------------------------

    all_fold_results = []

    all_predictions = {}

    for month in TEST_MONTHS:

        # Testing menggunakan bulan yang sedang diuji
        test_df = df[
            df[DATE_COLUMN].dt.month == month
        ].copy()

        # Training hanya menggunakan bulan sebelumnya
        train_df = df[
            df[DATE_COLUMN].dt.month < month
        ].copy()

        if train_df.empty or test_df.empty:

            print(f"\nBulan {month}: dilewati.")

            continue

        print("\n" + "=" * 75)
        print(f"BULAN PENGUJIAN: {month}")
        print("=" * 75)

        print(f"Training awal: {len(train_df)}")
        print(f"Testing awal : {len(test_df)}")

        # Empat kondisi eksperimen
        for name, condition_train, condition_test in create_conditions(
            train_df,
            test_df
        ):

            print("\n" + "-" * 65)
            print(f"EKSPERIMEN: {name}")
            print("-" * 65)

            print(f"Jumlah training: {len(condition_train)}")
            print(f"Jumlah testing : {len(condition_test)}")

            results, predictions = run_experiment(
                name,
                condition_train,
                condition_test
            )

            all_fold_results.extend(results)

            if predictions:

                key = (name, month)

                all_predictions[key] = predictions

    # -----------------------------------------------------
    # 3. MENYIMPAN HASIL SETIAP FOLD
    # -----------------------------------------------------

    results_df = pd.DataFrame(all_fold_results)

    results_df.to_csv(
        OUTPUT_DIR / "fold_results.csv",
        index=False
    )

    fold_summary = (
    results_df.groupby(
        ["eksperimen", "model"]
    )
    .agg(
        jumlah_fold=("mae", "count"),
        rata_rata_MAE=("mae", "mean"),
        rata_rata_RMSE=("rmse", "mean"),
        rata_rata_R2=("r2", "mean")
    )
    .round(2)
    .reset_index()
)

    fold_summary.to_csv(
        OUTPUT_DIR / "fold_summary.csv",
        index=False
    )

    # -----------------------------------------------------
    # 5. EVALUASI KESELURUHAN
    # -----------------------------------------------------

    overall_results = []

    for experiment in EXPERIMENTS:

        experiment_folds = [
            values
            for (name, month), values in all_predictions.items()
            if name == experiment
        ]

        if not experiment_folds:
            continue

        for model_name in [
            "Baseline",
            "Linear Regression",
            "Random Forest",
            "XGBoost"
        ]:

            actual = []
            predicted = []

            for fold in experiment_folds:

                if model_name not in fold:
                    continue

                actual.extend(
                    fold[model_name]["actual"]
                )

                predicted.extend(
                    fold[model_name]["predicted"]
                )

            if not actual:
                continue

            metrics = calculate_metrics(
                actual,
                predicted
            )

            overall_results.append({
                "eksperimen": experiment,
                "model": model_name,
                "jumlah_test": len(actual),
                **metrics
            })

    overall_df = pd.DataFrame(overall_results)

    overall_df.to_csv(
        OUTPUT_DIR / "overall_results.csv",
        index=False
    )

    # -----------------------------------------------------
    # 6. MENAMPILKAN HASIL
    # -----------------------------------------------------

    print("\n" + "=" * 75)
    print("RINGKASAN RATA-RATA HASIL SETIAP FOLD")
    print("=" * 75)

    if not fold_summary.empty:
        print(
            fold_summary.to_string(index=False)
        )

    print("\n" + "=" * 75)
    print("HASIL EVALUASI KESELURUHAN")
    print("=" * 75)

    if not overall_df.empty:
        print(
            overall_df.to_string(index=False)
        )

    print("\n" + "=" * 75)
    print("EKSPERIMEN SELESAI")
    print("=" * 75)

    print(f"Hasil disimpan di: {OUTPUT_DIR}")

    print("\nFile yang dihasilkan:")
    print("- fold_results.csv")
    print("- fold_summary.csv")
    print("- overall_results.csv")


if __name__ == "__main__":
    main()
