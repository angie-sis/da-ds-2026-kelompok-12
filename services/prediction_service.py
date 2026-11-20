from typing import Any

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


CATEGORICAL = [
    "kecamatan",
    "jalur_penjualan",
    "jenis_kelamin_dominan",
    "kondisi_tubuh_dominan",
]

NUMERIC = [
    "bulan",
    "minggu_ke",
    "berat_rata_rata_kg",
    "umur_rata_rata_bulan",
    "populasi_babi_kecamatan_ekor",
    "produksi_babi_bulanan_kecamatan_ekor",
]

TARGET = "harga_per_kg_rp"


def feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    dates = pd.to_datetime(result["tanggal_jual"])

    result["bulan"] = dates.dt.month
    result["minggu_ke"] = dates.dt.isocalendar().week.astype(int)

    return result[CATEGORICAL + NUMERIC]


def build_models():
    preprocessor = ColumnTransformer([
        (
            "num",
            SimpleImputer(strategy="median"),
            NUMERIC,
        ),
        (
            "cat",
            Pipeline([
                ("fill", SimpleImputer(strategy="most_frequent")),
                ("onehot", OneHotEncoder(handle_unknown="ignore")),
            ]),
            CATEGORICAL,
        ),
    ])

    return {
        "Linear Regression": Pipeline([
            ("prep", preprocessor),
            ("model", LinearRegression()),
        ]),
        "Random Forest": Pipeline([
            ("prep", preprocessor),
            (
                "model",
                RandomForestRegressor(
                    n_estimators=150,
                    random_state=42,
                    min_samples_leaf=2,
                ),
            ),
        ]),
    }


def _metric(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    result = {
        "mae": round(float(mean_absolute_error(actual, predicted)), 2),
        "rmse": round(float(np.sqrt(mean_squared_error(actual, predicted))), 2),
        "r2": None,
        "samples": int(len(actual)),
    }

    if len(actual) >= 2 and np.unique(actual).size >= 2:
        result["r2"] = round(float(r2_score(actual, predicted)), 3)

    return result


def analyze(
    df: pd.DataFrame,
    kecamatan: str,
    jalur_penjualan: str,
) -> dict[str, Any]:

    if not kecamatan or not jalur_penjualan:
        raise ValueError("Pilih kecamatan dan jalur penjualan terlebih dahulu.")

    data = df.copy()
    data["tanggal_jual"] = pd.to_datetime(data["tanggal_jual"])
    data = data.sort_values("tanggal_jual").reset_index(drop=True)

    selected = data[
        (data["kecamatan"].astype(str) == str(kecamatan))
        & (data["jalur_penjualan"].astype(str) == str(jalur_penjualan))
    ].copy()

    if selected.empty:
        raise ValueError("Tidak ada transaksi untuk kombinasi pilihan tersebut.")

    if len(data) < 10:
        raise ValueError("Dataset belum memiliki cukup transaksi untuk evaluasi model.")

    # Pembagian data berdasarkan waktu, bukan pengacakan.
    split = max(1, int(len(data) * 0.8))
    train_df = data.iloc[:split].copy()
    test_df = data.iloc[split:].copy()

    if train_df.empty or test_df.empty:
        raise ValueError("Data latih dan data uji tidak mencukupi.")

    models = build_models()
    model_results = {}
    fitted_models = {}

    X_train = feature_frame(train_df)
    y_train = train_df[TARGET]

    for name, model in models.items():
        model.fit(X_train, y_train)
        fitted_models[name] = model

        # Evaluasi pada seluruh data uji.
        global_prediction = model.predict(feature_frame(test_df))
        global_metrics = _metric(
            test_df[TARGET],
            global_prediction,
        )

        # Evaluasi khusus kecamatan dan jalur terpilih.
        selected_test = test_df[
            (test_df["kecamatan"].astype(str) == str(kecamatan))
            & (test_df["jalur_penjualan"].astype(str) == str(jalur_penjualan))
        ]

        if selected_test.empty:
            selected_metrics = None
            selected_actual = []
            selected_predicted = []
        else:
            selected_prediction = model.predict(
                feature_frame(selected_test)
            )

            selected_metrics = _metric(
                selected_test[TARGET],
                selected_prediction,
            )

            selected_actual = (
                selected_test[TARGET].round().astype(int).tolist()
            )

            selected_predicted = (
                np.round(selected_prediction).astype(int).tolist()
            )

        model_results[name] = {
            "global": global_metrics,
            "selected": selected_metrics,
            "actual": selected_actual,
            "predicted": selected_predicted,
        }

    # Riwayat harga bulanan untuk kombinasi terpilih.
    monthly = (
        selected.assign(
            periode=selected["tanggal_jual"].dt.to_period("M")
        )
        .groupby("periode")
        .agg(
            harga_rata_rata=(TARGET, "mean"),
            jumlah_transaksi=(TARGET, "count"),
        )
        .reset_index()
    )

    monthly["periode"] = monthly["periode"].astype(str)
    monthly["harga_rata_rata"] = monthly["harga_rata_rata"].round(0)

    # Fitur prediksi bulan berikutnya berdasarkan karakteristik
    # median transaksi pada kelompok terpilih.
    latest_date = data["tanggal_jual"].max()
    next_month = (
        latest_date.to_period("M") + 1
    ).to_timestamp()

    recent = selected.tail(min(10, len(selected)))

    forecast_row = {
        "tanggal_jual": next_month,
        "kecamatan": kecamatan,
        "jalur_penjualan": jalur_penjualan,
    }

    for column in NUMERIC:
        if column in ("bulan", "minggu_ke"):
            continue

        median_value = recent[column].median()
        forecast_row[column] = (
            0.0 if pd.isna(median_value) else float(median_value)
        )

    for column in (
        "jenis_kelamin_dominan",
        "kondisi_tubuh_dominan",
    ):
        forecast_row[column] = (
            recent[column].mode().iloc[0]
            if not recent[column].mode().empty
            else "Belum tersedia"
        )

    forecast_input = pd.DataFrame([forecast_row])
    forecast_features = feature_frame(forecast_input)

    forecasts = {}

    for name, model in fitted_models.items():
        predicted_price = float(
            model.predict(forecast_features)[0]
        )

        forecasts[name] = {
            "harga_per_kg": round(max(0, predicted_price)),
            "estimasi_berat_kg": round(
                float(forecast_row["berat_rata_rata_kg"]), 1
            ),
            "estimasi_per_ekor": round(
                max(0, predicted_price)
                * float(forecast_row["berat_rata_rata_kg"])
            ),
        }

    selected_test_count = len(
        test_df[
            (test_df["kecamatan"].astype(str) == str(kecamatan))
            & (test_df["jalur_penjualan"].astype(str) == str(jalur_penjualan))
        ]
    )

    warnings = []

    if len(monthly) < 9:
        warnings.append(
            "Riwayat kelompok terpilih kurang dari 9 bulan. "
            "Hasil prediksi masih bersifat eksploratif."
        )

    if selected_test_count < 5:
        warnings.append(
            "Data uji kelompok terpilih kurang dari 5 transaksi. "
            "Perbandingan algoritma pada kelompok ini belum stabil."
        )

    if selected_test_count == 0:
        warnings.append(
            "Tidak ada transaksi kelompok terpilih pada periode data uji. "
            "Metrik khusus kelompok tidak dapat dihitung."
        )

    return {
        "filter": {
            "kecamatan": kecamatan,
            "jalur_penjualan": jalur_penjualan,
        },
        "dataset": {
            "total_transaksi": int(len(data)),
            "transaksi_kelompok": int(len(selected)),
            "jumlah_bulan": int(len(monthly)),
            "tanggal_awal": data["tanggal_jual"].min().strftime("%Y-%m-%d"),
            "tanggal_akhir": latest_date.strftime("%Y-%m-%d"),
        },
        "evaluation": {
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "selected_test_rows": int(selected_test_count),
            "models": model_results,
        },
        "monthly": {
            "labels": monthly["periode"].tolist(),
            "prices": monthly["harga_rata_rata"].astype(int).tolist(),
            "transactions": monthly["jumlah_transaksi"].astype(int).tolist(),
        },
        "forecast": {
            "periode": next_month.strftime("%Y-%m"),
            "models": forecasts,
            "basis": "Median karakteristik maksimal 10 transaksi terakhir pada kelompok terpilih.",
        },
        "warnings": warnings,
    }