
from pathlib import Path
import json

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor,
)

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    mean_absolute_percentage_error,
    r2_score,
)

from xgboost import XGBRegressor


# =========================================================
# 1. CONFIGURATION
# =========================================================

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = (
    ROOT / "data" / "preprocessed" / "active_dataset.csv"
)

TUNING_DIR = (
    ROOT / "models" / "experiments" / "tuning_v2"
)

OUTPUT_DIR = ROOT / "models" / "experiments" / "evaluation_v2_historical"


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


# =========================================================
# 2. LOAD DATASET
# =========================================================

def load_dataset():

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {DATA_PATH}"
        )

    df = pd.read_csv(DATA_PATH)

    required_columns = [
        "tanggal_penjualan",
        TARGET,
        "id_transaksi",
        *NUMERIC_FEATURES[:3],
        *CATEGORICAL_FEATURES,
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Kolom dataset tidak ditemukan: {missing_columns}"
        )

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

    if df.empty:
        raise ValueError(
            "Dataset kosong setelah proses validasi."
        )

    return df.sort_values(
        "tanggal_penjualan"
    ).reset_index(drop=True)


# =========================================================
# 3. FEATURE ENGINEERING
# =========================================================

def prepare_features(df):

    result = df.copy()

    result["bulan"] = (
        result["tanggal_penjualan"].dt.month
    )

    day = (
        result["tanggal_penjualan"].dt.dayofyear
    )

    days_in_year = np.where(
        result["tanggal_penjualan"].dt.is_leap_year,
        366,
        365,
    )

    result["hari_dalam_tahun_sin"] = np.sin(
        2 * np.pi * day / days_in_year
    )

    result["hari_dalam_tahun_cos"] = np.cos(
        2 * np.pi * day / days_in_year
    )

    return result[FEATURES]


# =========================================================
# 4. PREPROCESSING PIPELINE
# =========================================================

def build_preprocessor():

    numeric_pipeline = Pipeline([
        (
            "imputer",
            SimpleImputer(strategy="median"),
        ),
    ])

    categorical_pipeline = Pipeline([
        (
            "imputer",
            SimpleImputer(strategy="most_frequent"),
        ),
        (
            "encoder",
            OneHotEncoder(handle_unknown="ignore"),
        ),
    ])

    return ColumnTransformer([
        (
            "numeric",
            numeric_pipeline,
            NUMERIC_FEATURES,
        ),
        (
            "categorical",
            categorical_pipeline,
            CATEGORICAL_FEATURES,
        ),
    ])


def build_pipeline(model):

    return Pipeline([
        ("preprocessor", build_preprocessor()),
        ("model", model),
    ])

def add_historical_features(df):

    result = df.copy()

    daily_prices = (
        result.groupby("tanggal_penjualan")[TARGET]
        .mean()
        .sort_index()
    )

    previous_day = daily_prices.shift(1)

    rolling_mean = (
        daily_prices.shift(1)
        .rolling(window=7, min_periods=1)
        .mean()
    )

    rolling_std = (
        daily_prices.shift(1)
        .rolling(window=7, min_periods=2)
        .std()
    )

    result["previous_day_mean"] = (
        result["tanggal_penjualan"].map(previous_day)
    )

    result["rolling_7_mean"] = (
        result["tanggal_penjualan"].map(rolling_mean)
    )

    result["rolling_7_std"] = (
        result["tanggal_penjualan"].map(rolling_std)
    )

    return result

# =========================================================
# 5. DEFAULT MODELS
# =========================================================

def build_default_models():

    return {
        "Multiple Linear Regression": (
            LinearRegression()
        ),

        "Random Forest Default": (
            RandomForestRegressor(
                n_estimators=300,
                min_samples_leaf=2,
                random_state=RANDOM_STATE,
                n_jobs=-1,
            )
        ),

        "Gradient Boosting Default": (
            GradientBoostingRegressor(
                n_estimators=100,
                learning_rate=0.05,
                max_depth=3,
                random_state=RANDOM_STATE,
            )
        ),

        "XGBoost Default": (
            XGBRegressor(
                n_estimators=300,
                max_depth=4,
                learning_rate=0.03,
                subsample=0.9,
                colsample_bytree=0.9,
                objective="reg:squarederror",
                random_state=RANDOM_STATE,
                n_jobs=-1,
            )
        ),
    }


# =========================================================
# 6. LOAD BEST PARAMETERS
# =========================================================

def load_best_parameters():

    path = TUNING_DIR / "tuning_summary.json"

    if not path.exists():
        raise FileNotFoundError(
            f"tuning_summary.json tidak ditemukan: {path}"
        )

    with open(
        path,
        "r",
        encoding="utf-8",
    ) as file:

        summary = json.load(file)

    if "best_parameters" not in summary:
        raise KeyError(
            "Key best_parameters tidak ditemukan "
            "dalam tuning_summary.json."
        )

    return summary["best_parameters"]


# =========================================================
# 7. METRICS
# =========================================================

def calculate_metrics(actual, predicted):

    return {
        "MAE": round(
            float(
                mean_absolute_error(
                    actual,
                    predicted,
                )
            ),
            2,
        ),

        "RMSE": round(
            float(
                np.sqrt(
                    mean_squared_error(
                        actual,
                        predicted,
                    )
                )
            ),
            2,
        ),

        "MAPE": round(
            float(
                mean_absolute_percentage_error(
                    actual,
                    predicted,
                ) * 100
            ),
            2,
        ),

        "R2": round(
            float(
                r2_score(
                    actual,
                    predicted,
                )
            ),
            4,
        ),
    }


# =========================================================
# 8. TUNED MODELS
# =========================================================

def build_tuned_models(best_parameters):

    required_parameters = [
        "Random Forest Tuned",
        "Gradient Boosting Tuned",
        "XGBoost Tuned",
    ]

    for name in required_parameters:

        if name not in best_parameters:
            raise KeyError(
                f"Parameter {name} tidak ditemukan "
                "dalam tuning_summary.json."
            )

    return {
        "Random Forest Tuned": (
            RandomForestRegressor(
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
            best_parameters["Random Forest Tuned"],
        ),

        "Gradient Boosting Tuned": (
            GradientBoostingRegressor(
                random_state=RANDOM_STATE,
            ),
            best_parameters["Gradient Boosting Tuned"],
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


# =========================================================
# 9. RUN EVALUATION
# =========================================================

def run_evaluation():

    if OUTPUT_DIR.exists() and any(OUTPUT_DIR.iterdir()):
        raise FileExistsError(
            f"Folder output tidak kosong: {OUTPUT_DIR}. "
            "Gunakan folder eksperimen baru agar hasil lama tidak tertimpa."
        )

    df = load_dataset()
    df = add_historical_features(df)
    

    best_parameters = load_best_parameters()

    models = build_default_models()

    tuned_models = build_tuned_models(
        best_parameters
    )

    prediction_records = []

    evaluation_year = (
        df["tanggal_penjualan"].dt.year.max()
    )

    print("=" * 60)
    print("MODEL EVALUATION")
    print("=" * 60)

    print("DATASET:", len(df), "baris")

    print(
        "Rentang tanggal:",
        df["tanggal_penjualan"].min().date(),
        "sampai",
        df["tanggal_penjualan"].max().date(),
    )

    print("Tahun evaluasi:", evaluation_year)

    print("\nMULAI EVALUASI JUNI-NOVEMBER")

    # -----------------------------------------------------
    # TIME-BASED EVALUATION
    # -----------------------------------------------------

    for month in MONTHS:

        period_start = pd.Timestamp(
            year=evaluation_year,
            month=month,
            day=1,
        )

        period_end = (
            period_start + pd.offsets.MonthBegin(1)
        )

        train_df = df[
            df["tanggal_penjualan"] < period_start
        ].copy()

        test_df = df[
            (
                df["tanggal_penjualan"] >= period_start
            )
            &
            (
                df["tanggal_penjualan"] < period_end
            )
        ].copy()

        if train_df.empty or test_df.empty:

            print(
                f"Bulan {month} dilewati "
                "karena data tidak mencukupi."
            )

            continue

        X_train = prepare_features(train_df)
        X_test = prepare_features(test_df)

        y_train = train_df[TARGET]
        y_test = test_df[TARGET]

        print(
            f"\nBulan {month} | "
            f"Train: {len(train_df)} | "
            f"Test: {len(test_df)}"
        )

                # -------------------------------------------------
        # MEAN BASELINE
        # -------------------------------------------------

        baseline_prediction = np.full(
            len(test_df),
            y_train.mean(),
        )

        for index, (_, row) in enumerate(
            test_df.iterrows()
        ):

            prediction_records.append({
                "bulan": month,
                "id_transaksi": row["id_transaksi"],
                "model": "Mean Baseline",
                "aktual": float(y_test.iloc[index]),
                "prediksi": float(
                    baseline_prediction[index]
                ),
            })

        # -------------------------------------------------
        # PREVIOUS-DAY MEAN BASELINE
        # -------------------------------------------------

        for index, (_, row) in enumerate(
            test_df.iterrows()
        ):

            prediction_records.append({
                "bulan": month,
                "id_transaksi": row["id_transaksi"],
                "model": "Previous-Day Mean",
                "aktual": float(y_test.iloc[index]),
                "prediksi": float(
                    row["previous_day_mean"]
                ),
            })

        # -------------------------------------------------
        # ROLLING-7 MEAN BASELINE
        # -------------------------------------------------

        for index, (_, row) in enumerate(
            test_df.iterrows()
        ):

            prediction_records.append({
                "bulan": month,
                "id_transaksi": row["id_transaksi"],
                "model": "Rolling-7 Mean",
                "aktual": float(y_test.iloc[index]),
                "prediksi": float(
                    row["rolling_7_mean"]
                ),
            })
            
        # -------------------------------------------------
        # DEFAULT MODELS
        # -------------------------------------------------

        for model_name, estimator in models.items():

            pipeline = build_pipeline(
                estimator
            )

            pipeline.fit(
                X_train,
                y_train,
            )

            predictions = pipeline.predict(
                X_test
            )

            for index, (_, row) in enumerate(
                test_df.iterrows()
            ):

                prediction_records.append({
                    "bulan": month,
                    "id_transaksi": row["id_transaksi"],
                    "model": model_name,
                    "aktual": float(y_test.iloc[index]),
                    "prediksi": float(predictions[index]),
                })

        # -------------------------------------------------
        # TUNED MODELS
        # -------------------------------------------------

        for model_name, (
            estimator,
            params,
        ) in tuned_models.items():

            pipeline = build_pipeline(
                estimator
            )

            pipeline.set_params(
                **params
            )

            pipeline.fit(
                X_train,
                y_train,
            )

            predictions = pipeline.predict(
                X_test
            )

            for index, (_, row) in enumerate(
                test_df.iterrows()
            ):

                prediction_records.append({
                    "bulan": month,
                    "id_transaksi": row["id_transaksi"],
                    "model": model_name,
                    "aktual": float(y_test.iloc[index]),
                    "prediksi": float(predictions[index]),
                })

    # =====================================================
    # 10. COMPILE PREDICTION RESULTS
    # =====================================================

    predictions_df = pd.DataFrame(
        prediction_records
    )

    if predictions_df.empty:

        raise ValueError(
            "Tidak ada hasil prediksi. "
            "Periksa periode evaluasi dan dataset."
        )

    predictions_df["absolute_error"] = (
        predictions_df["aktual"]
        - predictions_df["prediksi"]
    ).abs()

    predictions_df["squared_error"] = (
        predictions_df["aktual"]
        - predictions_df["prediksi"]
    ) ** 2

    # =====================================================
    # 11. OVERALL METRICS
    # =====================================================

    overall_results = []

    for model_name, group in predictions_df.groupby(
        "model"
    ):

        metrics = calculate_metrics(
            group["aktual"],
            group["prediksi"],
        )

        overall_results.append({
            "Model": model_name,
            "Jumlah Data": len(group),
            **metrics,
        })

    overall_df = pd.DataFrame(
        overall_results
    ).sort_values(
        "MAE"
    ).reset_index(drop=True)

    # =====================================================
    # 12. MONTHLY METRICS
    # =====================================================

    monthly_results = []

    for (
        month,
        model_name,
    ), group in predictions_df.groupby(
        ["bulan", "model"]
    ):

        monthly_results.append({
            "Bulan": month,
            "Model": model_name,
            "Jumlah Data": len(group),
            **calculate_metrics(
                group["aktual"],
                group["prediksi"],
            ),
        })

    monthly_df = pd.DataFrame(
        monthly_results
    )

    # =====================================================
    # 13. SAVE RESULTS
    # =====================================================

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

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

    # =====================================================
    # 14. DISPLAY RESULTS
    # =====================================================

    print(
        "\n=== HASIL EVALUASI KESELURUHAN ==="
    )

    print(
        overall_df.to_string(
            index=False
        )
    )

    print(
        "\n=== HASIL EVALUASI PER BULAN ==="
    )

    print(
        monthly_df.sort_values(
            ["Bulan", "MAE"]
        ).to_string(
            index=False
        )
    )

    print(
        "\nHasil tersimpan di:",
        OUTPUT_DIR,
    )


if __name__ == "__main__":

    run_evaluation()
