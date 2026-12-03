import os

import pandas as pd

from flask import Flask, jsonify, render_template, request

from services.data_service import load_data
from services.prediction_service import predict, train
=======
from services.data_service import filtered, load_data, prepare_data, records, save_active_data
from services.analytics_service import animal_categories, quality, price_trends, regional, regional_area_comparison, regional_comparison, sales_channels, summary
from services.prediction_service import MODEL_PATH, predict, train


app = Flask(__name__)


@app.get("/")
def home():

    api_base = os.environ.get("FARMSCOPE_API_BASE", "http://127.0.0.1:8080").rstrip("/")
    return render_template("index.html", api_base=api_base)

    return render_template("index.html")

@app.get("/api/summary")
def api_summary(): return jsonify(summary(DATA, request.args))

@app.get("/api/price-trends")
def api_price_trends(): return jsonify(price_trends(DATA, request.args))

@app.get("/api/regional-analysis")
def api_regional(): return jsonify(regional(DATA, request.args))

@app.get("/api/area-comparison")
def api_area_comparison():
    result = regional_area_comparison(DATA, request.args)

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)

@app.get("/api/regional-comparison")
def api_regional_comparison():
    result = regional_comparison(DATA, request.args)

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)

@app.get("/api/sales-channels")
def api_sales_channels(): return jsonify(sales_channels(DATA, request.args))



@app.get("/api/prediction-metrics")
def api_metrics():
    return jsonify(train(load_data()))


@app.post("/api/predict")
def api_predict():
    payload = request.get_json(silent=True) or {}
    required = (
        "tanggal_jual", "kecamatan", "jalur_penjualan", "berat_rata_rata_kg",
        "umur_rata_rata_bulan", "jenis_kelamin_dominan", "kondisi_tubuh_dominan",
    )
    missing = [key for key in required if payload.get(key) in (None, "")]
    if missing:
        return jsonify({"error": "Input wajib: " + ", ".join(missing)}), 400
    try:
        payload["berat_rata_rata_kg"] = float(payload["berat_rata_rata_kg"])
        payload["umur_rata_rata_bulan"] = float(payload["umur_rata_rata_bulan"])
        data = load_data()
        region_data = data[data["kecamatan"].astype(str) == str(payload["kecamatan"])]
        if region_data.empty:
            return jsonify({"error": "Kecamatan belum memiliki data."}), 400
        payload["populasi_babi_kecamatan_ekor"] = float(
            region_data["populasi_babi_kecamatan_ekor"].median()
        )
        payload["produksi_babi_bulanan_kecamatan_ekor"] = float(
            region_data["produksi_babi_bulanan_kecamatan_ekor"].median()
        )
        if payload["berat_rata_rata_kg"] <= 0 or payload["umur_rata_rata_bulan"] <= 0:
            raise ValueError("Berat dan umur harus lebih besar dari nol.")
        price = round(predict(payload, data))
        return jsonify({
            "prediksi_harga_per_kg": price,
            "estimasi_per_ekor": round(price * payload["berat_rata_rata_kg"]),
        })
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400


if __name__ == "__main__":
    app.run(debug=True)
