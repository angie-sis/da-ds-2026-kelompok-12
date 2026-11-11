from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "price_model.pkl"
PREDICTORS = ["tanggal_jual", "kecamatan", "jalur_penjualan", "berat_rata_rata_kg", "umur_rata_rata_bulan",
              "jenis_kelamin_dominan", "kondisi_tubuh_dominan", "populasi_babi_kecamatan_ekor",
              "produksi_babi_bulanan_kecamatan_ekor"]
CATEGORICAL = ["kecamatan", "jalur_penjualan", "jenis_kelamin_dominan", "kondisi_tubuh_dominan"]
NUMERIC = ["bulan", "minggu_ke", "berat_rata_rata_kg", "umur_rata_rata_bulan",
           "populasi_babi_kecamatan_ekor", "produksi_babi_bulanan_kecamatan_ekor"]


def feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    result["bulan"] = pd.to_datetime(result["tanggal_jual"]).dt.month
    result["minggu_ke"] = pd.to_datetime(result["tanggal_jual"]).dt.isocalendar().week.astype(int)
    return result[CATEGORICAL + NUMERIC]


def train(df: pd.DataFrame) -> dict[str, Any]:
    ordered = df.sort_values("tanggal_jual").reset_index(drop=True)
    split = max(1, int(len(ordered) * .8))
    train_df, test_df = ordered.iloc[:split], ordered.iloc[split:]
    if test_df.empty:
        test_df = train_df.tail(1)
    prep = ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), NUMERIC),
        ("cat", Pipeline([("fill", SimpleImputer(strategy="most_frequent")),
                          ("onehot", OneHotEncoder(handle_unknown="ignore"))]), CATEGORICAL),
    ])
    results = {}
    for name, estimator in {"Linear Regression": LinearRegression(),
                            "Random Forest": RandomForestRegressor(n_estimators=150, random_state=42, min_samples_leaf=2)}.items():
        model = Pipeline([("prep", prep), ("model", estimator)])
        model.fit(feature_frame(train_df), train_df["harga_per_kg_rp"])
        predicted = model.predict(feature_frame(test_df))
        results[name] = {"mae": round(mean_absolute_error(test_df["harga_per_kg_rp"], predicted), 2),
                         "rmse": round(np.sqrt(mean_squared_error(test_df["harga_per_kg_rp"], predicted)), 2),
                         "r2": round(r2_score(test_df["harga_per_kg_rp"], predicted), 3),
                         "actual": test_df["harga_per_kg_rp"].round().astype(int).tolist(),
                         "predicted": np.round(predicted).astype(int).tolist()}
        if name == "Random Forest":
            MODEL_PATH.parent.mkdir(exist_ok=True)
            joblib.dump(model, MODEL_PATH)
    return {"models": results, "model_used": "Random Forest", "train_rows": len(train_df), "test_rows": len(test_df),
            "warning": "Eksperimen time-split. Validasi lapangan dan generalisasi lintas kecamatan masih memerlukan data tambahan."}


def predict(payload: dict[str, Any], df: pd.DataFrame) -> float:
    model = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None
    expected = CATEGORICAL + NUMERIC
    existing_features = list(getattr(getattr(model, "named_steps", {}).get("prep"), "feature_names_in_", [])) if model else []
    if model is None or existing_features != expected:
        train(df)
        model = joblib.load(MODEL_PATH)
    row = pd.DataFrame([payload])
    return float(model.predict(feature_frame(row))[0])
