
"""Evaluasi temporal FarmScope v3 dengan protokol sequential."""

import json
import numpy as np
import pandas as pd

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    mean_absolute_percentage_error,
    r2_score
)

from sklearn.linear_model import LinearRegression

from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor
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

from historical_features_v3 import (
    sequential_predict,
    HISTORICAL_FEATURES
)


# =====================================================
# CONFIGURATION
# =====================================================

TUNING_DIR = (
    ROOT
    / "models"
    / "experiments"
    / "tuning_v3_sequential_fixed"
)

OUTPUT_DIR = (
    ROOT
    / "models"
    / "experiments"
    / "evaluation_v3_sequential"
)

MONTHS = [6, 7, 8, 9, 10, 11]


# =====================================================
# METRICS
# =====================================================

def calculate_metrics(y, pred):

    y = np.asarray(y)
    pred = np.asarray(pred)

    nonzero = y != 0

    if nonzero.any():

        mape = (
            mean_absolute_percentage_error(
                y[nonzero],
                pred[nonzero]
            ) * 100
        )

    else:
        mape = np.nan

    return {

        "MAE": round(
            float(mean_absolute_error(y, pred)),
            2
        ),

        "RMSE": round(
            float(
                np.sqrt(
                    mean_squared_error(y, pred)
                )
            ),
            2
        ),

        "MAPE": round(
            float(mape),
            2
        ),

        "R2": round(
            float(r2_score(y, pred)),
            4
        ) if len(y) > 1 else None
    }


# =====================================================
# MODEL SPECIFICATIONS
# =====================================================

def build_model_specs(best_parameters):

    default_models = {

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

    tuned_estimators = {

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

    specs = [
        (name, estimator, None)
        for name, estimator in default_models.items()
    ]

    for name, estimator in tuned_estimators.items():

        if name not in best_parameters:
            raise KeyError(
                f"Parameter {name} tidak ditemukan."
            )

        specs.append(
            (
                name,
                estimator,
                best_parameters[name]
            )
        )

    return specs


# =====================================================
# PREDICTION RECORDS
# =====================================================

def make_prediction_rows(
    frame,
    month,
    model_name,
    predictions
):

    return pd.DataFrame({

        "bulan": month,

        "id_transaksi": (
            frame["id_transaksi"].values
            if "id_transaksi" in frame.columns
            else frame.index
        ),

        "tanggal_penjualan":
            frame["tanggal_penjualan"].values,

        "model": model_name,

        "aktual":
            frame[TARGET].values,

        "prediksi":
            predictions
    })


# =====================================================
# MAIN EVALUATION
# =====================================================

def main():

    if (
        OUTPUT_DIR.exists()
        and any(OUTPUT_DIR.iterdir())
    ):

        raise FileExistsError(
            "Folder evaluasi v3 sudah berisi file. "
            "Output lama tidak akan ditimpa."
        )

    # ---------------------------------
    # LOAD TUNING RESULT
    # ---------------------------------

    summary_path = (
        TUNING_DIR / "tuning_summary.json"
    )

    if not summary_path.exists():

        raise FileNotFoundError(
            "Hasil tuning tidak ditemukan. "
            "Jalankan model_tuning_v3.py terlebih dahulu."
        )

    summary = json.loads(
        summary_path.read_text(
            encoding="utf-8"
        )
    )

    if (
        summary.get("historical_features")
        != list(HISTORICAL_FEATURES)
    ):

        raise ValueError(
            "Fitur historis tuning dan evaluasi tidak konsisten."
        )

    # ---------------------------------
    # LOAD DATASET
    # ---------------------------------

    df = load_dataset()

    year = int(
        df["tanggal_penjualan"].dt.year.max()
    )

    model_specs = build_model_specs(
        summary["best_parameters"]
    )

    prediction_parts = []

    print("\n========== DATASET ==========")

    print("Jumlah baris:", len(df))

    print(
        "Periode:",
        df["tanggal_penjualan"].min().date(),
        "sampai",
        df["tanggal_penjualan"].max().date()
    )

    # ---------------------------------
    # MONTHLY EVALUATION
    # ---------------------------------

    for month in MONTHS:

        start = pd.Timestamp(
            year=year,
            month=month,
            day=1
        )

        end = (
            start
            + pd.offsets.MonthBegin(1)
        )

        train = df[
            df["tanggal_penjualan"] < start
        ].copy()

        test = df[
            (df["tanggal_penjualan"] >= start)
            &
            (df["tanggal_penjualan"] < end)
        ].copy()

        if train.empty or test.empty:

            print(
                f"Bulan {month} dilewati: "
                "data training atau testing kosong."
            )

            continue

        print(
            f"\nBulan {month}: "
            f"train={len(train)}, "
            f"test={len(test)}, "
            f"tanggal observasi={test['tanggal_penjualan'].nunique()}"
        )

        # ---------------------------------
        # MEAN BASELINE
        # ---------------------------------

        mean_predictions = np.full(
            len(test),
            train[TARGET].mean()
        )

        prediction_parts.append(
            make_prediction_rows(
                test,
                month,
                "Mean Baseline",
                mean_predictions
            )
        )

        # ---------------------------------
        # HISTORICAL BASELINES
        # ---------------------------------

        historical_baselines = [

            (
                "previous_day_mean",
                "Previous-Day Mean"
            ),

            (
                "rolling_7_mean",
                "Rolling-7 Mean"
            )
        ]

        for feature, label in historical_baselines:

            if test[feature].isna().any():

                raise ValueError(
                    f"Nilai kosong pada {feature}, "
                    f"bulan {month}."
                )

            prediction_parts.append(
                make_prediction_rows(
                    test,
                    month,
                    label,
                    test[feature].to_numpy()
                )
            )

        # ---------------------------------
        # MACHINE LEARNING MODELS
        # ---------------------------------

        for name, estimator, parameters in model_specs:

            print("Melatih:", name)

            model = build_pipeline(
                estimator
            )

            if parameters is not None:

                model.set_params(
                    **parameters
                )

            model.fit(
                prepare_features(train),
                train[TARGET]
            )

            predictions = sequential_predict(
                model,
                test,
                prepare_features
            )

            prediction_parts.append(
                make_prediction_rows(
                    test,
                    month,
                    name,
                    predictions
                )
            )

    # ---------------------------------
    # COMBINE PREDICTIONS
    # ---------------------------------

    if not prediction_parts:

        raise ValueError(
            "Tidak ada hasil prediksi untuk dievaluasi."
        )

    predictions_df = pd.concat(
        prediction_parts,
        ignore_index=True
    )

    predictions_df["absolute_error"] = (
        predictions_df["aktual"]
        - predictions_df["prediksi"]
    ).abs()

    predictions_df["squared_error"] = (
        predictions_df["aktual"]
        - predictions_df["prediksi"]
    ) ** 2

    # ---------------------------------
    # OVERALL METRICS
    # ---------------------------------

    overall_results = []

    for name, group in predictions_df.groupby("model"):

        overall_results.append({

            "Model": name,

            "Jumlah Data": len(group),

            **calculate_metrics(
                group["aktual"],
                group["prediksi"]
            )
        })

    overall_df = pd.DataFrame(
        overall_results
    ).sort_values(
        "MAE"
    ).reset_index(drop=True)

    # ---------------------------------
    # MONTHLY METRICS
    # ---------------------------------

    monthly_results = []

    for (month, name), group in predictions_df.groupby(
        ["bulan", "model"]
    ):

        monthly_results.append({

            "Bulan": month,

            "Model": name,

            "Jumlah Data": len(group),

            **calculate_metrics(
                group["aktual"],
                group["prediksi"]
            )
        })

    monthly_df = pd.DataFrame(
        monthly_results
    ).sort_values(
        ["Bulan", "MAE"]
    ).reset_index(drop=True)

    # ---------------------------------
    # SAVE RESULTS
    # ---------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    overall_df.to_csv(
        OUTPUT_DIR / "overall_metrics.csv",
        index=False
    )

    monthly_df.to_csv(
        OUTPUT_DIR / "monthly_metrics.csv",
        index=False
    )

    predictions_df.to_csv(
        OUTPUT_DIR / "validation_predictions.csv",
        index=False
    )

    protocol = {

        "protocol": (
            "Expanding-window monthly refit; "
            "sequential next-observed-date prediction"
        ),

        "target": TARGET,

        "year": year,

        "months": MONTHS,

        "historical_features":
            list(HISTORICAL_FEATURES),

        "rolling_window": (
            "Up to 7 previous observed transaction dates, "
            "not calendar days"
        ),

        "same_date_target_used_as_feature": False,

        "model_retrained_each_test_date": False,

        "previous_test_date_actual_available_before_next_date": True,

        "interpretation": (
            "One-step-ahead sequential evaluation; "
            "not a one-shot forecast for the whole month."
        )
    }

    (
        OUTPUT_DIR / "evaluation_protocol.json"
    ).write_text(
        json.dumps(
            protocol,
            indent=2
        ),
        encoding="utf-8"
    )

    # ---------------------------------
    # DISPLAY RESULTS
    # ---------------------------------

    print("\n========== HASIL KESELURUHAN ==========")

    print(
        overall_df.to_string(
            index=False
        )
    )

    print("\n========== HASIL BULANAN ==========")

    print(
        monthly_df.to_string(
            index=False
        )
    )

    print("\nHasil tersimpan di:")

    print(OUTPUT_DIR)


if __name__ == "__main__":

    main()
