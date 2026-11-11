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
FEATURES = ["berat_kg", "umur_bulan", "jenis_kelamin", "kondisi_tubuh", "kategori_berat",
            "id_toke", "bulan", "populasi_babi_kecamatan_ekor", "produksi_babi_bulanan_ekor"]
CATEGORICAL = ["jenis_kelamin", "kondisi_tubuh", "kategori_berat", "id_toke"]

def feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    if "tanggal_jual" in result:
        result["bulan"] = result["tanggal_jual"].dt.month
    for column in FEATURES:
        if column not in result:
            result[column] = 1 if column == "bulan" else np.nan
    return result[FEATURES]

def train(df: pd.DataFrame) -> dict[str, Any]:
    ordered = df.sort_values("tanggal_jual").reset_index(drop=True)
    split = max(1, int(len(ordered) * .8))
    train_df, test_df = ordered.iloc[:split], ordered.iloc[split:]
    if test_df.empty:
        test_df = train_df.tail(1)
    numeric = [x for x in FEATURES if x not in CATEGORICAL]
    preprocessor = ColumnTransformer([("num", SimpleImputer(strategy="median"), numeric),
        ("cat", Pipeline([("fill", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), CATEGORICAL)])
    output = {}
    for name, estimator in {"Linear Regression": LinearRegression(),
                            "Random Forest": RandomForestRegressor(n_estimators=150, random_state=42, min_samples_leaf=2)}.items():
        pipe = Pipeline([("prep", preprocessor), ("model", estimator)])
        pipe.fit(feature_frame(train_df), train_df["harga_per_kg_rp"])
        predicted = pipe.predict(feature_frame(test_df))
        output[name] = {"mae": round(mean_absolute_error(test_df["harga_per_kg_rp"], predicted), 2),
                        "rmse": round(np.sqrt(mean_squared_error(test_df["harga_per_kg_rp"], predicted)), 2),
                        "r2": round(r2_score(test_df["harga_per_kg_rp"], predicted), 3),
                        "actual": test_df["harga_per_kg_rp"].round().astype(int).tolist(),
                        "predicted": np.round(predicted).astype(int).tolist()}
        if name == "Random Forest":
            MODEL_PATH.parent.mkdir(exist_ok=True)
            joblib.dump(pipe, MODEL_PATH)
    return {"models": output, "model_used": "Random Forest", "train_rows": len(train_df), "test_rows": len(test_df),
            "warning": "Prototipe eksperimen: 150 transaksi selama 10 bulan belum cukup membuktikan generalisasi jangka panjang."}

def predict(payload: dict[str, Any], df: pd.DataFrame) -> float:
    if not MODEL_PATH.exists():
        train(df)
    model = joblib.load(MODEL_PATH)
    return float(model.predict(feature_frame(pd.DataFrame([payload])))[0])
