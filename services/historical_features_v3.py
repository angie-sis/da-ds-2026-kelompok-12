
"""Fitur historis kausal untuk prediksi harga berurutan."""

import numpy as np
import pandas as pd


TARGET = "harga_jual_per_kg"

DATE_COLUMN = "tanggal_penjualan"

HISTORICAL_FEATURES = [
    "previous_day_mean",
    "rolling_7_mean",
    "rolling_7_std",
]


def add_historical_features(df):
    """
    Membentuk fitur historis berdasarkan tanggal observasi.

    Ketentuan:
    1. Fitur tanggal t hanya menggunakan harga aktual
       dari tanggal observasi sebelum t.
    2. Rolling 7 menggunakan maksimal tujuh tanggal
       observasi sebelumnya, bukan tujuh hari kalender.
    3. Semua transaksi pada tanggal yang sama memiliki
       fitur historis identik.
    """

    required_columns = [
        DATE_COLUMN,
        TARGET,
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Kolom wajib tidak ditemukan: {missing_columns}"
        )

    result = df.copy()

    # Memastikan tanggal memiliki format datetime.
    result[DATE_COLUMN] = pd.to_datetime(
        result[DATE_COLUMN],
        errors="coerce"
    )

    if result[DATE_COLUMN].isna().any():
        raise ValueError(
            "Kolom tanggal_penjualan mengandung tanggal tidak valid."
        )

    # Memastikan target berupa numerik.
    result[TARGET] = pd.to_numeric(
        result[TARGET],
        errors="coerce"
    )

    if result[TARGET].isna().any():
        raise ValueError(
            "Target harga_jual_per_kg mengandung nilai kosong "
            "atau tidak valid."
        )

    if not np.isfinite(result[TARGET].to_numpy(dtype=float)).all():
        raise ValueError(
            "Target harga_jual_per_kg mengandung nilai tidak finite."
        )

    # Menghitung rata-rata harga aktual setiap tanggal observasi.
    daily_prices = (
        result.groupby(DATE_COLUMN)[TARGET]
        .mean()
        .sort_index()
    )

    # Menggeser satu tanggal agar harga tanggal t
    # tidak digunakan untuk memprediksi tanggal t.
    previous_prices = daily_prices.shift(1)

    # Rata-rata maksimal tujuh tanggal observasi sebelumnya.
    rolling_mean = previous_prices.rolling(
        window=7,
        min_periods=1
    ).mean()

    # Standar deviasi maksimal tujuh tanggal sebelumnya.
    rolling_std = previous_prices.rolling(
        window=7,
        min_periods=2
    ).std()

    # Memetakan fitur historis ke seluruh transaksi.
    result["previous_day_mean"] = (
        result[DATE_COLUMN].map(previous_prices)
    )

    result["rolling_7_mean"] = (
        result[DATE_COLUMN].map(rolling_mean)
    )

    result["rolling_7_std"] = (
        result[DATE_COLUMN].map(rolling_std)
    )

    # Memastikan fitur pada tanggal yang sama identik.
    date_counts = (
        result.groupby(DATE_COLUMN)[HISTORICAL_FEATURES]
        .nunique(dropna=False)
    )

    if (date_counts > 1).any().any():
        raise AssertionError(
            "Fitur historis berbeda pada tanggal transaksi yang sama."
        )

    return result


def sequential_predict(model, frame, feature_builder):
    """
    Melakukan prediksi secara kronologis berdasarkan
    tanggal observasi.

    Model dilatih satu kali sebelum fungsi dipanggil
    dan tidak diperbarui selama periode pengujian.

    Fitur historis setiap tanggal harus sudah dibentuk
    menggunakan informasi dari tanggal sebelumnya.

    Seluruh transaksi pada tanggal yang sama diprediksi
    menggunakan fitur historis yang identik.
    """

    if frame.empty:
        return np.array([], dtype=float)

    if DATE_COLUMN not in frame.columns:
        raise ValueError(
            f"Kolom {DATE_COLUMN} tidak ditemukan."
        )

    if frame[DATE_COLUMN].isna().any():
        raise ValueError(
            "Tanggal pengujian mengandung nilai kosong."
        )

    ordered = frame.sort_values(
        DATE_COLUMN,
        kind="stable"
    )

    predictions = []

    for date, daily_frame in ordered.groupby(
        DATE_COLUMN,
        sort=True
    ):

        # Menyiapkan fitur untuk seluruh transaksi
        # pada tanggal observasi yang sama.
        X_day = feature_builder(daily_frame)

        daily_prediction = np.asarray(
            model.predict(X_day),
            dtype=float
        )

        if len(daily_prediction) != len(daily_frame):
            raise ValueError(
                f"Jumlah prediksi tidak sesuai pada tanggal {date}."
            )

        if not np.isfinite(daily_prediction).all():
            raise ValueError(
                f"Prediksi tidak valid pada tanggal {date}."
            )

        predictions.append(
            pd.Series(
                daily_prediction,
                index=daily_frame.index
            )
        )

    # Mengembalikan prediksi mengikuti urutan indeks
    # frame awal, bukan urutan hasil pengurutan.
    result = (
        pd.concat(predictions)
        .reindex(frame.index)
    )

    if result.isna().any():
        raise AssertionError(
            "Terdapat transaksi yang belum memperoleh prediksi."
        )

    return result.to_numpy(dtype=float)
